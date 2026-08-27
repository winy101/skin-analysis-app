# ============================================================
# FACE CHECK - Standalone face detection
# ============================================================

import sys
import cv2
import numpy as np

def main():
    if len(sys.argv) != 2:
        print("Usage: python face_check.py <image_path>", file=sys.stderr)
        sys.exit(2)

    image_path = sys.argv[1]

    try:
        # Read image
        img = cv2.imread(image_path)
        if img is None:
            print("Could not read image", file=sys.stderr)
            sys.exit(2)

        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # Load face cascade
        cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        if cascade.empty():
            print("Cascade file failed to load", file=sys.stderr)
            sys.exit(2)

        # --- STRICT DETECTION (Large face, high confidence) ---
        faces = cascade.detectMultiScale(
            gray,
            scaleFactor=1.05,
            minNeighbors=8,      # Higher = more strict
            minSize=(100, 100)   # Minimum face size
        )

        if len(faces) > 0:
            print(f" Face detected: {len(faces)} faces")
            sys.exit(0)

        # --- FALLBACK DETECTION (Smaller face, less strict) ---
        faces = cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(60, 60)
        )

        if len(faces) > 0:
            print(f" Face detected: {len(faces)} faces")
            sys.exit(0)

        print(" No face detected")
        sys.exit(1)

    except Exception as e:
        print(f"Face check error: {e}", file=sys.stderr)
        sys.exit(2)

if __name__ == '__main__':
    main()