# ============================================================
# SERVICES: SKIN ANALYSIS (AI Models)
# ============================================================

import os
import json
import numpy as np
from PIL import Image
import tensorflow as tf
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input

IMG_SIZE = 224

# Global variables (loaded once)
model_1 = None
model_2 = None
model_3 = None
SKIN_TYPES = None
MODEL_1_USES_MOBILENET_PREPROCESSING = False

# These are for your existing Model 2 and Model 3 (unchanged)
CONDITIONS = [
    'wrinkles', 'Redness', 'pores', 'pigmentation',
    'non inflammatory acne white heads',
    'non inflammatory acne black heads',
    'inflammatory acne', 'dark spots'
]
ACNE_TYPES = ['Cyst', 'Papules', 'Pustules', 'Whiteheads', 'Blackheads']


# ------------------------------------------------------------------
# 1. MODEL LOADING (Now prioritizes the new Candidate Model)
# ------------------------------------------------------------------
def load_models():
    """Load all AI models. Prioritizes the new candidate model."""
    global model_1, model_2, model_3, SKIN_TYPES, MODEL_1_USES_MOBILENET_PREPROCESSING
    
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    models_path = os.path.join(BASE_DIR, 'models')
    project_models_path = os.path.join(os.path.dirname(BASE_DIR), 'models')
    
    # --------------------------------------------------------------
    # MODEL 1: Skin Type (PRIORITIZE the new candidate model)
    # --------------------------------------------------------------
    # We check the new candidate model FIRST.
    candidate_model_path = os.path.join(project_models_path, 'skin_type_model_candidate.keras')
    candidate_map_path = os.path.join(project_models_path, 'skin_type_model_candidate_class_indices.json')
    
    # Fallback paths (your old models)
    old_model_path = os.path.join(models_path, 'skin_type_model_4classes_fixed.h5')
    old_map_path = os.path.join(models_path, 'skin_type_class_indices.json')

    class_indices_path = None

    # Try loading the new candidate first
    if os.path.exists(candidate_model_path) and os.path.exists(candidate_map_path):
        model_1 = tf.keras.models.load_model(candidate_model_path)
        class_indices_path = candidate_map_path
        MODEL_1_USES_MOBILENET_PREPROCESSING = True  # NEW model uses MobileNet preprocessing!
        print(f"✅ [NEW] Model 1 (Candidate) loaded from: {candidate_model_path}")
    # Fallback to the old model
    elif os.path.exists(old_model_path) and os.path.exists(old_map_path):
        model_1 = tf.keras.models.load_model(old_model_path)
        class_indices_path = old_map_path
        MODEL_1_USES_MOBILENET_PREPROCESSING = False
        print(f"✅ [OLD] Model 1 loaded from: {old_model_path}")
    else:
        raise Exception("No Skin Type Model 1 found!")

    # Load the class mapping for whichever model we picked
    if class_indices_path:
        with open(class_indices_path, 'r') as f:
            class_indices = json.load(f)
        idx_to_name = {v: k for k, v in class_indices.items()}
        SKIN_TYPES = [idx_to_name[i] for i in range(len(idx_to_name))]
        if model_1.output_shape[-1] != len(SKIN_TYPES):
            raise ValueError(
                f"Skin model has {model_1.output_shape[-1]} outputs but "
                f"its class map has {len(SKIN_TYPES)} labels."
            )
        print(f"✅ Loaded class mapping: {SKIN_TYPES}")
    else:
        raise Exception("class_indices.json not found!")

    # --------------------------------------------------------------
    # MODEL 2: Conditions (Unchanged)
    # --------------------------------------------------------------
    model_2_path = os.path.join(models_path, 'condition_model.h5')
    if os.path.exists(model_2_path):
        model_2 = tf.keras.models.load_model(model_2_path)
        print("✅ Model 2 (Conditions) loaded.")
    else:
        raise Exception("Model 2 not found!")
    
    # --------------------------------------------------------------
    # MODEL 3: AcneScan (Unchanged)
    # --------------------------------------------------------------
    model_3_path = os.path.join(models_path, 'acnescan_model.h5')
    if os.path.exists(model_3_path):
        model_3 = tf.keras.models.load_model(model_3_path)
        print("✅ Model 3 (AcneScan) loaded.")
    else:
        raise Exception("Model 3 not found!")
    
    return model_1, model_2, model_3, SKIN_TYPES


# ------------------------------------------------------------------
# 2. IMAGE PREPROCESSING
# ------------------------------------------------------------------
def preprocess_image(image_path):
    """Load and preprocess image for Model 2 & 3 (simple /255)."""
    img = Image.open(image_path)
    if img.mode != 'RGB':
        img = img.convert('RGB')
    
    img = img.resize((IMG_SIZE, IMG_SIZE), Image.Resampling.LANCZOS)
    img_array = np.array(img, dtype=np.float32) / 255.0
    img_array = np.expand_dims(img_array, axis=0)
    return img_array

def preprocess_skin_type_image(image_path):
    """Preprocess a selfie using the method paired with model_1."""
    img = Image.open(image_path).convert('RGB')
    img = img.resize((IMG_SIZE, IMG_SIZE), Image.Resampling.LANCZOS)
    img_array = np.array(img, dtype=np.float32)
    
    # The new candidate model uses MobileNet preprocessing (centering)
    # The old model used simple /255.0
    if MODEL_1_USES_MOBILENET_PREPROCESSING:
        img_array = preprocess_input(img_array)
    else:
        img_array /= 255.0
        
    return np.expand_dims(img_array, axis=0)


# ------------------------------------------------------------------
# 3. THE SAFE DIAGNOSTIC POLICY (NEW - Matches your terminal test)
# ------------------------------------------------------------------
def safe_diagnose(probabilities, labels):
    """
    Translates model probabilities into a safe, honest skin profile.
    Strictly follows the decision policy we validated in the terminal.
    """
    scores = {label: prob * 100 for label, prob in zip(labels, probabilities)}
    sorted_items = sorted(scores.items(), key=lambda x: x[1], reverse=True)

    primary_label, primary_score = sorted_items[0]
    secondary_label, secondary_score = sorted_items[1]

    # Default result structure
    result = {
        "label": "",
        "certainty": "",
        "message": "",
        "primary": primary_label,
        "primary_score": round(primary_score, 2),
        "secondary": secondary_label,
        "secondary_score": round(secondary_score, 2),
        "all_scores": {k: round(v, 2) for k, v in scores.items()},
    }

    # --- RULE 1: High Confidence (>= 60%) ---
    if primary_score >= 60.0:
        result["label"] = f"Dominant {primary_label.replace('-skin', '').capitalize()} tendency"
        result["certainty"] = "High" if primary_score >= 80.0 else "Moderate"
        result["message"] = "Profile is clear based on this image."

    # --- RULE 2: Mixed Dry-Oily Signals (Low Confidence) ---
    else:
        oily_score = scores.get("oily-skin", 0)
        dry_score = scores.get("dry-skin", 0)

        if oily_score >= 35.0 and dry_score >= 35.0 and abs(oily_score - dry_score) <= 10.0:
            result["label"] = "Mixed dry–oily signals"
            result["certainty"] = "Low"
            result["message"] = "The model sees similar dry and oily signals. Retake a clear selfie in natural light for a more reliable result."

        # --- RULE 3: Uncertain (Low Confidence) ---
        else:
            result["label"] = "Uncertain skin profile"
            result["certainty"] = "Low"
            result["message"] = "Lighting, makeup, or image quality may be affecting the estimate. Retake a clear selfie in natural light."

    # Optional warnings (if your app wants to display these)
    if scores.get("acne-prone-skin", 0) > 30:
        result["acne_warning"] = "Acne-prone score is elevated. Please use the dedicated acne model for accurate assessment."
    else:
        result["acne_warning"] = ""

    if scores.get("healthy", 0) > 60:
        result["healthy_warning"] = "Healthy score is high, but this is a general classifier. Do not use as a medical diagnosis."
    else:
        result["healthy_warning"] = ""

    return result


# ------------------------------------------------------------------
# 4. PREDICTION FUNCTIONS (UPDATED to use safe_diagnose)
# ------------------------------------------------------------------
def predict_skin_type(image_path):
    """Return a dry/oily skin-balance profile using Model 1 (New Safe Logic)."""
    global model_1, SKIN_TYPES
    
    img_array = preprocess_skin_type_image(image_path)
    predictions = model_1.predict(img_array, verbose=0)[0]
    
    if len(predictions) != len(SKIN_TYPES):
        raise ValueError('Skin model output does not match its class mapping.')
    
    # Print to console for debugging (like your terminal test)
    print(f"🔍 Model 1 Raw Predictions:")
    for i, name in enumerate(SKIN_TYPES):
        print(f"      {name}: {predictions[i] * 100:.2f}%")
    
    # --- USE THE NEW SAFE DIAGNOSTIC ---
    profile = safe_diagnose(predictions, SKIN_TYPES)
    
    # Build the all_predictions dict to pass to the frontend if needed
    all_predictions = {name: round(predictions[i] * 100, 2) for i, name in enumerate(SKIN_TYPES)}
    
    print(f"   → Result: {profile['label']} ({profile['certainty']} certainty)")
    return profile, all_predictions


# ------------------------------------------------------------------
# 5. CONDITION & ACNE PREDICTIONS (Unchanged)
# ------------------------------------------------------------------
def predict_conditions(image_path):
    """Predict conditions using Model 2."""
    global model_2, CONDITIONS
    
    img_array = preprocess_image(image_path)
    predictions = model_2.predict(img_array, verbose=0)[0]
    predicted_idx = int(np.argmax(predictions))
    confidence = float(np.max(predictions) * 100)
    result = CONDITIONS[predicted_idx] if predicted_idx < len(CONDITIONS) else f"Unknown_{predicted_idx}"
    print(f"   → Condition: {result} ({confidence:.2f}%)")
    return result, confidence

def predict_acne_type(image_path):
    """Predict acne sub-type using Model 3."""
    global model_3, ACNE_TYPES
    
    img_array = preprocess_image(image_path)
    predictions = model_3.predict(img_array, verbose=0)[0]
    predicted_idx = int(np.argmax(predictions))
    confidence = float(np.max(predictions) * 100)
    result = ACNE_TYPES[predicted_idx] if predicted_idx < len(ACNE_TYPES) else f"Unknown_{predicted_idx}"
    print(f"   → Acne Type: {result} ({confidence:.2f}%)")
    return result, confidence