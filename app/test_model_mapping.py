# ============================================================
# TEST MODEL MAPPING - FIND CORRECT CLASS ORDER
# ============================================================

import os
import numpy as np
import tensorflow as tf
from tensorflow.keras.preprocessing.image import load_img, img_to_array
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input

IMG_SIZE = 224

# Load model - FIX THE PATH!
model = tf.keras.models.load_model('models/skin_type_model_mobilenet.h5')
print("✅ Model loaded")

# Path to test images - use a test image you know the skin type for
test_images_path = '/home/winni/Desktop/PROJECT FINAL/data/skin condition/02_01+shutterphoto'

# Class names (actual skin types)
actual_classes = ['oily-skin', 'dry-skin', 'healthy', 'acne-prone-skin']

# Test one image from each class
for cls in actual_classes:
    cls_path = os.path.join(test_images_path, cls)
    if os.path.exists(cls_path):
        # Get first image
        images = [f for f in os.listdir(cls_path) 
                 if f.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp'))]
        if images:
            img_path = os.path.join(cls_path, images[0])
            
            # Load and preprocess
            img = load_img(img_path, target_size=(IMG_SIZE, IMG_SIZE))
            img_array = img_to_array(img)
            img_array = np.expand_dims(img_array, axis=0)
            img_array = preprocess_input(img_array)
            
            # Predict
            pred = model.predict(img_array, verbose=0)[0]
            predicted_idx = np.argmax(pred)
            
            print(f"\n📸 Actual: {cls}")
            print(f"   Predictions: {pred}")
            print(f"   → Predicted index: {predicted_idx}")
            print(f"   → Confidence: {np.max(pred):.2%}")