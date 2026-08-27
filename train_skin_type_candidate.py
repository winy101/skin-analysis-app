"""Train and evaluate a new four-class skin-type candidate model.

This script deliberately does not replace the Flask application's live model.
It writes a candidate model plus its class map and evaluation reports under
models/.  Promote it only after reviewing the test-set metrics.
"""

import json
import os
import random
from collections import Counter

import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf
from sklearn.metrics import ConfusionMatrixDisplay, classification_report, confusion_matrix
from tensorflow import keras
from tensorflow.keras import layers
from tensorflow.keras.applications.mobilenet_v2 import MobileNetV2, preprocess_input
from tensorflow.keras.preprocessing.image import ImageDataGenerator


SEED = 42
IMAGE_SIZE = 224
BATCH_SIZE = 16
EPOCHS = 30
EXPECTED_CLASSES = ["acne-prone-skin", "dry-skin", "healthy", "oily-skin"]

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data", "skin_types", "skin_dataset")
TRAIN_DIR = os.path.join(DATA_DIR, "train")
VALIDATION_DIR = os.path.join(DATA_DIR, "validation")
TEST_DIR = os.path.join(DATA_DIR, "test")
OUTPUT_DIR = os.path.join(BASE_DIR, "models")

MODEL_PATH = os.path.join(OUTPUT_DIR, "skin_type_model_candidate.keras")
BEST_MODEL_PATH = os.path.join(OUTPUT_DIR, "skin_type_model_candidate_best.keras")
CLASS_MAP_PATH = os.path.join(OUTPUT_DIR, "skin_type_model_candidate_class_indices.json")
METRICS_PATH = os.path.join(OUTPUT_DIR, "skin_type_model_candidate_metrics.json")
REPORT_PATH = os.path.join(OUTPUT_DIR, "skin_type_model_candidate_classification_report.txt")
CONFUSION_MATRIX_PATH = os.path.join(OUTPUT_DIR, "skin_type_model_candidate_confusion_matrix.png")
HISTORY_PATH = os.path.join(OUTPUT_DIR, "skin_type_model_candidate_history.png")


def set_seed():
    os.environ["PYTHONHASHSEED"] = str(SEED)
    random.seed(SEED)
    np.random.seed(SEED)
    tf.keras.utils.set_random_seed(SEED)


def image_count(directory, class_name):
    extensions = (".jpg", ".jpeg", ".png", ".bmp")
    class_dir = os.path.join(directory, class_name)
    return sum(
        filename.lower().endswith(extensions)
        for filename in os.listdir(class_dir)
        if os.path.isfile(os.path.join(class_dir, filename))
    )


def validate_dataset():
    print("Dataset split:")
    for split_name, directory in (
        ("train", TRAIN_DIR),
        ("validation", VALIDATION_DIR),
        ("test", TEST_DIR),
    ):
        if not os.path.isdir(directory):
            raise FileNotFoundError(f"Missing {split_name} directory: {directory}")

        actual_classes = sorted(
            name for name in os.listdir(directory)
            if os.path.isdir(os.path.join(directory, name))
        )
        if actual_classes != EXPECTED_CLASSES:
            raise ValueError(
                f"{split_name} classes must be {EXPECTED_CLASSES}, got {actual_classes}"
            )

        counts = {class_name: image_count(directory, class_name) for class_name in EXPECTED_CLASSES}
        if any(count == 0 for count in counts.values()):
            raise ValueError(f"{split_name} has an empty class: {counts}")
        print(f"  {split_name}: {counts} (total={sum(counts.values())})")


def build_model(number_of_classes):
    base_model = MobileNetV2(
        input_shape=(IMAGE_SIZE, IMAGE_SIZE, 3),
        include_top=False,
        weights="imagenet",
    )
    base_model.trainable = False

    model = keras.Sequential([
        base_model,
        layers.GlobalAveragePooling2D(),
        layers.Dropout(0.35),
        layers.Dense(128, activation="relu"),
        layers.Dropout(0.35),
        layers.Dense(number_of_classes, activation="softmax"),
    ])
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=1e-3),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


def save_history(history):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    axes[0].plot(history.history["accuracy"], label="train")
    axes[0].plot(history.history["val_accuracy"], label="validation")
    axes[0].set(title="Accuracy", xlabel="Epoch", ylabel="Accuracy")
    axes[0].legend()
    axes[1].plot(history.history["loss"], label="train")
    axes[1].plot(history.history["val_loss"], label="validation")
    axes[1].set(title="Loss", xlabel="Epoch", ylabel="Loss")
    axes[1].legend()
    fig.tight_layout()
    fig.savefig(HISTORY_PATH, dpi=160)
    plt.close(fig)


def main():
    set_seed()
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    validate_dataset()

    train_augmenter = ImageDataGenerator(
        preprocessing_function=preprocess_input,
        rotation_range=15,
        width_shift_range=0.10,
        height_shift_range=0.10,
        zoom_range=0.10,
        horizontal_flip=True,
        fill_mode="nearest",
    )
    evaluator = ImageDataGenerator(preprocessing_function=preprocess_input)

    train_data = train_augmenter.flow_from_directory(
        TRAIN_DIR,
        target_size=(IMAGE_SIZE, IMAGE_SIZE),
        batch_size=BATCH_SIZE,
        class_mode="categorical",
        shuffle=True,
        seed=SEED,
    )
    validation_data = evaluator.flow_from_directory(
        VALIDATION_DIR,
        target_size=(IMAGE_SIZE, IMAGE_SIZE),
        batch_size=BATCH_SIZE,
        class_mode="categorical",
        shuffle=False,
    )
    test_data = evaluator.flow_from_directory(
        TEST_DIR,
        target_size=(IMAGE_SIZE, IMAGE_SIZE),
        batch_size=BATCH_SIZE,
        class_mode="categorical",
        shuffle=False,
    )

    if train_data.class_indices != {name: index for index, name in enumerate(EXPECTED_CLASSES)}:
        raise ValueError(f"Unexpected Keras class mapping: {train_data.class_indices}")
    if validation_data.class_indices != train_data.class_indices or test_data.class_indices != train_data.class_indices:
        raise ValueError("Class mappings differ between train, validation, and test splits")

    with open(CLASS_MAP_PATH, "w", encoding="utf-8") as file:
        json.dump(train_data.class_indices, file, indent=2)

    class_counts = Counter(train_data.classes)
    total = sum(class_counts.values())
    class_weights = {
        index: total / (len(EXPECTED_CLASSES) * class_counts[index])
        for index in range(len(EXPECTED_CLASSES))
    }
    print(f"Class mapping: {train_data.class_indices}")
    print(f"Class weights: {class_weights}")

    model = build_model(len(EXPECTED_CLASSES))
    callbacks = [
        keras.callbacks.ModelCheckpoint(
            BEST_MODEL_PATH, monitor="val_loss", save_best_only=True, verbose=1
        ),
        keras.callbacks.EarlyStopping(
            monitor="val_loss", patience=8, restore_best_weights=True, verbose=1
        ),
        keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss", factor=0.5, patience=3, min_lr=1e-5, verbose=1
        ),
    ]
    history = model.fit(
        train_data,
        validation_data=validation_data,
        epochs=EPOCHS,
        class_weight=class_weights,
        callbacks=callbacks,
        verbose=2,
    )
    model.save(MODEL_PATH)
    save_history(history)

    test_data.reset()
    probabilities = model.predict(test_data, verbose=1)
    predicted = np.argmax(probabilities, axis=1)
    actual = test_data.classes
    test_loss, test_accuracy = model.evaluate(test_data, verbose=0)

    report = classification_report(
        actual, predicted, target_names=EXPECTED_CLASSES, digits=4, zero_division=0
    )
    matrix = confusion_matrix(actual, predicted, labels=range(len(EXPECTED_CLASSES)))
    print("\nTest classification report:\n" + report)
    print("Test confusion matrix (rows=true, columns=predicted):\n" + str(matrix))

    with open(REPORT_PATH, "w", encoding="utf-8") as file:
        file.write(report)
        file.write("\nConfusion matrix (rows=true, columns=predicted):\n")
        file.write(np.array2string(matrix))
        file.write("\n")

    display = ConfusionMatrixDisplay(matrix, display_labels=EXPECTED_CLASSES)
    fig, axis = plt.subplots(figsize=(8, 7))
    display.plot(ax=axis, cmap="Blues", colorbar=False, xticks_rotation=30)
    fig.tight_layout()
    fig.savefig(CONFUSION_MATRIX_PATH, dpi=160)
    plt.close(fig)

    metrics = {
        "test_loss": float(test_loss),
        "test_accuracy": float(test_accuracy),
        "class_indices": train_data.class_indices,
        "class_weights": {str(index): float(weight) for index, weight in class_weights.items()},
        "test_confusion_matrix": matrix.tolist(),
    }
    with open(METRICS_PATH, "w", encoding="utf-8") as file:
        json.dump(metrics, file, indent=2)

    print("\nCandidate artifacts written:")
    for path in (MODEL_PATH, BEST_MODEL_PATH, CLASS_MAP_PATH, METRICS_PATH, REPORT_PATH, CONFUSION_MATRIX_PATH, HISTORY_PATH):
        print(f"  {path}")


if __name__ == "__main__":
    main()
