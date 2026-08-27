# routes/__init__.py
# Import all route blueprints so they can be registered in app.py
from .main import main_bp
from .auth_routes import auth_bp
from .admin_routes import admin_bp
from .product_routes import product_bp
from .user_routes import user_bp