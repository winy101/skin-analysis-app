# ============================================================
# ROUTES: MAIN (Homepage, Analysis)
# ============================================================

import os
import datetime
import cv2
import numpy as np
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.utils import secure_filename

from auth import login_required
from services.face_detection import contains_face, image_quality_check
from services.skin_analysis import (
    predict_skin_type, predict_conditions, predict_acne_type
)
from services.recommendations import get_recommendations
from services.skincare_routine import get_skincare_routine, get_skincare_tips, get_weather_tips
from database import save_analysis_to_db

main_bp = Blueprint('main', __name__)

# Configuration
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@main_bp.route('/')
def index():
    """Home page - upload image."""
    # If user is not logged in, redirect to login
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    return render_template('index.html')

@main_bp.route('/analyze', methods=['POST'])
def analyze():
    """Analyze uploaded image."""
    if 'user_id' not in session:
        flash('Please log in to analyze your skin.', 'warning')
        return redirect(url_for('auth.login'))
    
    if 'file' not in request.files:
        return render_template('index.html', 
                              error='No file uploaded. Please select an image.',
                              show_guidelines=True)

    file = request.files['file']
    if file.filename == '':
        return render_template('index.html', 
                              error='No file selected. Please choose an image.',
                              show_guidelines=True)

    filename = secure_filename(file.filename)
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    file.save(filepath)

    try:
        print("\n" + "=" * 60)
        print(f"📸 Analyzing: {filename}")
        print("=" * 60)

        # ============================================================
        # IMAGE QUALITY CHECKS (Face detection, blur, brightness)
        # ============================================================
        quality_passed, quality_message = image_quality_check(filepath)
        
        if not quality_passed:
            print(f"❌ Quality check failed: {quality_message}")
            return render_template('index.html',
                error=quality_message,
                show_guidelines=True,
                guidelines=[
                    '📸 Take a selfie in good lighting (natural light is best)',
                    '🧴 Face should be clean (no makeup or products)',
                    '📱 Hold the camera at eye level',
                    '🟡 Avoid harsh shadows or flash',
                    '🟢 Make sure your full face is visible'
                ],
                reference_image='/static/reference/sample.jpg'
            ), 400

        # ============================================================
        # AI PREDICTIONS
        # ============================================================

        skin_profile, all_preds = predict_skin_type(filepath)
        skin_type = skin_profile['primary']
        skin_conf = skin_profile['primary_score']
        second_best = skin_profile['secondary']
        second_conf = skin_profile['secondary_score'] if second_best else 0.0
        condition, cond_conf = predict_conditions(filepath)
        acne_type, acne_conf = predict_acne_type(filepath)

        primary_recs = get_recommendations(skin_type, condition, limit=5)
        alt_recs = []
        if second_best and second_best != 'Unknown':
            alt_recs = get_recommendations(second_best, condition, limit=3)

        routine = get_skincare_routine(skin_type)
        tips = get_skincare_tips(skin_type, condition)
        weather_tips = get_weather_tips()
        results = {
            'filename': filename,
            'skin_type': skin_type,
            'skin_profile': skin_profile['label'],
            'profile_certainty': skin_profile['certainty'],
            'profile_message': skin_profile['message'],
            'skin_confidence': round(skin_conf, 2),
            'condition': condition,
            'condition_confidence': round(cond_conf, 2),
            'acne_type': acne_type,
            'acne_confidence': round(acne_conf, 2),
            'primary_recommendations': primary_recs,
            'alternative_recommendations': alt_recs,
            'all_predictions': all_preds,
            'second_best': second_best,
            'second_best_confidence': round(second_conf, 2) if second_best else None,
            'routine': routine,
            'tips': tips,
            'weather_tips': weather_tips,
        }

        save_analysis_to_db(results, session.get('user_id'))

        print("\n✅ Analysis complete!")
        print(f"   Skin profile: {skin_profile['label']} ({skin_profile['certainty']} certainty)")
        if second_best:
            print(f"   Also: {second_best} ({second_conf:.2f}%)")
        print(f"   Condition: {condition} ({cond_conf:.2f}%)")
        print(f"   Acne: {acne_type} ({acne_conf:.2f}%)")

        return render_template('results.html', results=results)

    except Exception as e:
        print(f"❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return render_template('index.html',
                              error=f'Analysis error: {str(e)}',
                              show_guidelines=True), 500
