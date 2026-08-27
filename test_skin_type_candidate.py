#!/usr/bin/env python3
"""Safe skin profile analyzer (no forced medical labels).
   
   Uses a strict decision policy to prevent misinterpreting low-confidence
   softmax outputs as combination skin or acne severity.
"""

import argparse
import json
import os

import numpy as np
import tensorflow as tf
from PIL import Image
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input

# -----------------------------------------------------------------------------
# Constants & Helpers
# -----------------------------------------------------------------------------
IMAGE_SIZE = 224
SUPPORTED_EXTENSIONS = {".bmp", ".jpeg", ".jpg", ".png", ".webp"}


def load_image(path):
    image = Image.open(path).convert("RGB")
    image = image.resize((IMAGE_SIZE, IMAGE_SIZE), Image.Resampling.LANCZOS)
    array = np.asarray(image, dtype=np.float32)
    array = preprocess_input(array)
    return np.expand_dims(array, axis=0)


def find_images(directory):
    return sorted(
        os.path.join(root, filename)
        for root, _, filenames in os.walk(directory)
        for filename in filenames
        if os.path.splitext(filename)[1].lower() in SUPPORTED_EXTENSIONS
    )


# -----------------------------------------------------------------------------
# The Safe Diagnostic Policy (as advised by the other AI)
# -----------------------------------------------------------------------------
def safe_diagnose(probabilities, labels):
    """
    Translates model probabilities into a safe, honest skin profile.

    Decision policy:
      1. If top score >= 60%  -> High confidence, show dominant label.
      2. Else if Oily & Dry are both >= 35% and differ by <= 10% -> Mixed signals.
      3. Else -> Uncertain profile.
    """
    scores = {label: prob * 100 for label, prob in zip(labels, probabilities)}
    sorted_items = sorted(scores.items(), key=lambda x: x[1], reverse=True)

    primary_label, primary_score = sorted_items[0]
    secondary_label, secondary_score = sorted_items[1]

    # Default result
    result = {
        "primary_label": primary_label,
        "primary_score": primary_score,
        "secondary_label": secondary_label,
        "secondary_score": secondary_score,
        "all_scores": scores,
        "display_type": "",
        "confidence": "",
        "recommendation": "",
        "acne_warning": "",
    }

    # --- RULE 1: High Confidence (>= 60%) ---
    if primary_score >= 60.0:
        result["display_type"] = f"Predominant: {primary_label}"
        result["confidence"] = "High"
        result["recommendation"] = "Profile is clear based on this image."

    # --- RULE 2: Mixed Dry-Oily Signals (Low Confidence) ---
    else:
        oily_score = scores.get("oily-skin", 0)
        dry_score = scores.get("dry-skin", 0)

        if oily_score >= 35.0 and dry_score >= 35.0 and abs(oily_score - dry_score) <= 10.0:
            result["display_type"] = "Mixed dry–oily signals"
            result["confidence"] = "Low"
            result["recommendation"] = "Retake a clear selfie under natural lighting."

        # --- RULE 3: Uncertain (Low Confidence) ---
        else:
            result["display_type"] = "Uncertain skin profile"
            result["confidence"] = "Low"
            result["recommendation"] = "Retake a clear selfie under natural lighting. Ensure good focus and even lighting."

    # --- Explicit Warnings (do NOT claim acne/healthy status) ---
    if scores.get("acne-prone-skin", 0) > 30:
        result["acne_warning"] = (
            "Acne-prone score is elevated, but this model is NOT calibrated for acne severity. "
            "Please use the dedicated acne model for accurate assessment."
        )
    if scores.get("healthy", 0) > 60:
        result["healthy_warning"] = (
            "Healthy score is high, but this model is a general classifier. "
            "Do not use this as a medical clean-bill-of-health."
        )
    else:
        result["healthy_warning"] = ""

    return result


# -----------------------------------------------------------------------------
# Main Entry Point
# -----------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="Analyze selfies with a safe skin-profile policy (no forced labels)."
    )
    parser.add_argument(
        "test_directory",
        help="Directory containing new selfies (never seen during training).",
    )
    parser.add_argument(
        "--model",
        default="models/skin_type_model_candidate.keras",
        help="Path to the candidate .keras model.",
    )
    parser.add_argument(
        "--class-map",
        default="models/skin_type_model_candidate_class_indices.json",
        help="Path to its class-index JSON file.",
    )
    args = parser.parse_args()

    # --- Validate files ---
    if not os.path.isdir(args.test_directory):
        raise SystemExit(f"Test directory not found: {args.test_directory}")
    if not os.path.isfile(args.model) or not os.path.isfile(args.class_map):
        raise SystemExit("Candidate model or class-map JSON file was not found.")

    # --- Load class map ---
    with open(args.class_map, encoding="utf-8") as f:
        class_indices = json.load(f)
    labels = [None] * len(class_indices)
    for label, index in class_indices.items():
        labels[index] = label
    if any(l is None for l in labels):
        raise SystemExit(f"Class map has non-contiguous indices: {class_indices}")

    # --- Load model ---
    model = tf.keras.models.load_model(args.model)
    if model.output_shape[-1] != len(labels):
        raise SystemExit(
            f"Model has {model.output_shape[-1]} outputs but class map has {len(labels)} labels."
        )

    # --- Find images ---
    images = find_images(args.test_directory)
    if not images:
        raise SystemExit("No supported image files were found.")

    # --- Run analysis ---
    print(f"\n🔬 Analyzing {len(images)} image(s) using SAFE DIAGNOSTIC POLICY")
    print("=" * 80)

    for path in images:
        probabilities = model.predict(load_image(path), verbose=0)[0]
        diagnosis = safe_diagnose(probabilities, labels)

        rel_path = os.path.relpath(path, args.test_directory)

        print(f"\n📷 Image: {rel_path}")
        print("-" * 60)
        print(f"  🧪 Profile: {diagnosis['display_type']}")
        print(f"  📊 Dominant: {diagnosis['primary_label']} ({diagnosis['primary_score']:.2f}%)")
        print(f"  📉 Secondary: {diagnosis['secondary_label']} ({diagnosis['secondary_score']:.2f}%)")
        print(f"  ⚡ Confidence: {diagnosis['confidence']}")

        if diagnosis["acne_warning"]:
            print(f"  ⚠️  {diagnosis['acne_warning']}")
        if diagnosis["healthy_warning"]:
            print(f"  ⚠️  {diagnosis['healthy_warning']}")

        print(f"  💡 Suggestion: {diagnosis['recommendation']}")

        # Raw scores for transparency
        prob_str = " | ".join(
            f"{l}={diagnosis['all_scores'][l]:.2f}%" for l in labels
        )
        print(f"  🔢 Raw Scores: {prob_str}")

    print("\n" + "=" * 80)
    print("⚠️  DISCLAIMER: This is a general skin-profile analysis, NOT a medical diagnosis.")
    print("   Acne severity and healthy status should be evaluated by a dedicated model.")
    print("   If you have skin concerns, consult a dermatologist.")


if __name__ == "__main__":
    main()