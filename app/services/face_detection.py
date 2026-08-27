# ============================================================
# FACE DETECTION SERVICE
# ============================================================

import os
import subprocess
import sys
import cv2
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FACE_CHECK_SCRIPT = os.path.join(BASE_DIR, 'face_check.py')

def contains_face(image_path):
    """Return True if at least one face is detected in the image."""
    try:
        # Run face_check.py as subprocess
        result = subprocess.run(
            [sys.executable, FACE_CHECK_SCRIPT, image_path],
            capture_output=True,
            text=True,
            timeout=15
        )
        return result.returncode == 0

    except Exception as e:
        print(f"   ⚠️ Face detection error: {e}")
        return False

def is_blurry(image_path, threshold=40):   # <-- Changed from 100 to 40
    """
    Check if image is blurry using Laplacian variance.
    Lower threshold = more lenient (allows slightly blurry images).
    """
    try:
        img = cv2.imread(image_path)
        if img is None:
            return True
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        variance = cv2.Laplacian(gray, cv2.CV_64F).var()
        print(f"   🔍 Blur score: {variance:.2f} (threshold: {threshold})")
        return variance < threshold
    except Exception as e:
        print(f"   ⚠️ Blur detection error: {e}")
        return True  # If we can't check, reject to be safe

def is_too_dark(image_path, threshold=50):
    """
    Check if image is too dark.
    Lower threshold = more strict (requires brighter images).
    """
    try:
        img = cv2.imread(image_path)
        if img is None:
            return True
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        brightness = np.mean(gray)
        print(f"    Brightness: {brightness:.2f} (threshold: {threshold})")
        return brightness < threshold
    except Exception as e:
        print(f"   Brightness detection error: {e}")
        return True

def is_too_small(image_path, min_face_size=100):
    """
    Check if the face is too small in the image.
    """
    try:
        img = cv2.imread(image_path)
        if img is None:
            return True
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        faces = cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(min_face_size, min_face_size)
        )
        return len(faces) == 0
    except Exception as e:
        print(f"    Face size detection error: {e}")
        return True

def image_quality_check(image_path):
    """
    Run all quality checks and return (pass, message).
    """
    print("\n Running image quality checks...")
    
    # Check 1: Face detected
    if not contains_face(image_path):
        return False, "No face detected in this image."
    
    # Check 2: Not blurry
    if is_blurry(image_path):
        return False, "Image is too blurry. Please take a clearer photo."
    
    # Check 3: Not too dark
    if is_too_dark(image_path):
        return False, "Image is too dark. Please take a photo in better lighting."
    
    print("All quality checks passed!")
    return True, "Image quality is good."