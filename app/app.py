# ============================================================
# AI SKIN ANALYSIS SYSTEM - FLASK WEB APP
# ============================================================
# This is the main Flask app that registers all blueprints.
# Each route group is in its own file in the routes/ folder.
# ============================================================

import os
from flask import Flask
from database import init_app as init_db
from services.skin_analysis import load_models

# ============================================================
# CREATE APP
# ============================================================

app = Flask(__name__)
app.secret_key = os.urandom(24)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ============================================================
# REGISTER BLUEPRINTS
# ============================================================

from routes.main import main_bp
from routes.auth_routes import auth_bp
from routes.admin_routes import admin_bp
from routes.product_routes import product_bp
from routes.user_routes import user_bp

app.register_blueprint(main_bp)
app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(product_bp)
app.register_blueprint(user_bp)

# ============================================================
# CONTEXT PROCESSOR (Make user available in all templates)
# ============================================================

from auth import inject_user
app.context_processor(inject_user)

# ============================================================
# INITIALIZE DATABASE & MODELS
# ============================================================

print("=" * 60)
print(" AI Skin Analysis System")
print("=" * 60)

# Initialize database
init_db()
print("Database ready")

# Load AI models
load_models()
print(" AI models ready")

# ============================================================
# RUN APP
# ============================================================

if __name__ == '__main__':
    print("=" * 60)
    print(" Starting Flask Web App...")
    print(" URL: http://localhost:5000")
    print(" Upload a selfie to analyze your skin!")
    print("=" * 60)
    app.run(debug=True, use_reloader=False, host='0.0.0.0', port=5000)