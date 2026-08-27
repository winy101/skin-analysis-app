# ============================================================
# ROUTES: ADMIN
# ============================================================

import os
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.utils import secure_filename

from auth import admin_required, get_all_users, update_user_role, delete_user, get_user_by_id
from database import get_db_connection, load_products_from_db

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

# Configuration
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRODUCT_IMAGE_FOLDER = os.path.join(BASE_DIR, 'static', 'products')
os.makedirs(PRODUCT_IMAGE_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ============================================================
# ADMIN DASHBOARD
# ============================================================

@admin_bp.route('/')
@admin_required
def dashboard():
    """Admin Dashboard."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT COUNT(*) as count FROM products')
    total_products = cursor.fetchone()['count']
    
    cursor.execute('SELECT COUNT(*) as count FROM analysis_history')
    total_analyses = cursor.fetchone()['count']
    
    cursor.execute('SELECT COUNT(*) as count FROM users')
    total_users = cursor.fetchone()['count']
    
    cursor.execute('''
        SELECT skin_type, condition_detected, skin_confidence, created_at 
        FROM analysis_history 
        ORDER BY created_at DESC 
        LIMIT 10
    ''')
    recent = cursor.fetchall()
    
    conn.close()
    
    return render_template('admin/dashboard.html',
        total_products=total_products,
        total_analyses=total_analyses,
        total_users=total_users,
        avg_confidence=75,
        recent=recent,
        now=datetime.now().strftime("%Y-%m-%d %H:%M")
    )

# ============================================================
# PRODUCT MANAGEMENT
# ============================================================

@admin_bp.route('/products')
@admin_required
def products():
    """Manage products."""
    products_df = load_products_from_db()
    products = products_df.to_dict('records') if products_df is not None else []
    return render_template('admin/products.html', products=products)

@admin_bp.route('/products/add', methods=['GET', 'POST'])
@admin_required
def add_product():
    """Add new product with image upload."""
    if request.method == 'POST':
        try:
            product_id = request.form['product_id']
            name = request.form['name']
            brand = request.form['brand']
            skin_type = request.form['skin_type']
            condition_treated = request.form['condition_treated']
            price = int(request.form['price'])
            rating = float(request.form.get('rating', 4.0))
            description = request.form.get('description', '')
            usage_instructions = request.form.get('usage_instructions', '')
            ingredients = request.form.get('ingredients', '')
            
            # Handle image upload
            image_name = None
            if 'product_image' in request.files:
                file = request.files['product_image']
                if file and file.filename != '' and allowed_file(file.filename):
                    ext = file.filename.rsplit('.', 1)[1].lower()
                    new_filename = f"{product_id}.{ext}"
                    file_path = os.path.join(PRODUCT_IMAGE_FOLDER, new_filename)
                    file.save(file_path)
                    image_name = new_filename
                    print(f"✅ Image saved: {new_filename}")
            
            if not image_name:
                image_name = request.form.get('image_name', f"{product_id}.jpeg")
            
            new_product = {
                'product_id': product_id,
                'name': name,
                'brand': brand,
                'skin_type': skin_type,
                'condition_treated': condition_treated,
                'price': price,
                'rating': rating,
                'image_name': image_name,
                'description': description,
                'usage_instructions': usage_instructions,
                'ingredients': ingredients
            }
            
            # Save to database
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO products 
                (product_id, name, brand, skin_type, condition_treated, price, rating, image_name, description, usage_instructions, ingredients)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                new_product['product_id'],
                new_product['name'],
                new_product['brand'],
                new_product['skin_type'],
                new_product['condition_treated'],
                new_product['price'],
                new_product['rating'],
                new_product['image_name'],
                new_product['description'],
                new_product['usage_instructions'],
                new_product['ingredients']
            ))
            conn.commit()
            conn.close()
            
            flash('Product added successfully!', 'success')
            return redirect(url_for('admin.products'))
            
        except Exception as e:
            flash(f'Error: {e}', 'danger')
    
    return render_template('admin/add_product.html')

@admin_bp.route('/products/delete/<product_id>', methods=['POST'])
@admin_required
def delete_product(product_id):
    """Delete product."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM products WHERE product_id = ?', (product_id,))
        conn.commit()
        conn.close()
        flash('Product deleted!', 'success')
    except Exception as e:
        flash(f'Error: {e}', 'danger')
    return redirect(url_for('admin.products'))

# ============================================================
# USER MANAGEMENT
# ============================================================

@admin_bp.route('/users')
@admin_required
def users():
    """User management page."""
    all_users = get_all_users()
    return render_template('admin/users.html', users=all_users)

@admin_bp.route('/users/toggle-admin/<int:user_id>', methods=['POST'])
@admin_required
def toggle_admin(user_id):
    """Toggle admin status for a user."""
    # Prevent admin from removing their own admin status
    if user_id == session.get('user_id'):
        flash('❌ You cannot remove your own admin privileges.', 'danger')
        return redirect(url_for('admin.users'))
    
    user = get_user_by_id(user_id)
    if not user:
        flash('❌ User not found.', 'danger')
        return redirect(url_for('admin.users'))
    
    new_status = 0 if user['is_admin'] == 1 else 1
    update_user_role(user_id, new_status)
    
    status_text = 'granted' if new_status == 1 else 'revoked'
    flash(f'✅ Admin privileges {status_text} for {user["username"]}.', 'success')
    return redirect(url_for('admin.users'))

@admin_bp.route('/users/delete/<int:user_id>', methods=['POST'])
@admin_required
def delete_user(user_id):
    """Delete a user."""
    # Prevent admin from deleting themselves
    if user_id == session.get('user_id'):
        flash('❌ You cannot delete your own account.', 'danger')
        return redirect(url_for('admin.users'))
    
    user = get_user_by_id(user_id)
    if not user:
        flash('❌ User not found.', 'danger')
        return redirect(url_for('admin.users'))
    
    delete_user(user_id)
    flash(f'✅ User {user["username"]} deleted successfully.', 'success')
    return redirect(url_for('admin.users'))

# ============================================================
# ANALYTICS
# ============================================================

@admin_bp.route('/analytics')
@admin_required
def analytics():
    """Analytics dashboard with charts."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Total counts
    cursor.execute('SELECT COUNT(*) as count FROM users')
    total_users = cursor.fetchone()['count']
    
    cursor.execute('SELECT COUNT(*) as count FROM analysis_history')
    total_analyses = cursor.fetchone()['count']
    
    cursor.execute('SELECT COUNT(*) as count FROM products')
    total_products = cursor.fetchone()['count']
    
    # Skin type distribution
    cursor.execute('''
        SELECT skin_type, COUNT(*) as count 
        FROM analysis_history 
        GROUP BY skin_type 
        ORDER BY count DESC
    ''')
    skin_type_data = cursor.fetchall()
    
    # Condition distribution
    cursor.execute('''
        SELECT condition_detected, COUNT(*) as count 
        FROM analysis_history 
        WHERE condition_detected IS NOT NULL AND condition_detected != ''
        GROUP BY condition_detected 
        ORDER BY count DESC
        LIMIT 10
    ''')
    condition_data = cursor.fetchall()
    
    # Daily trends (last 30 days)
    cursor.execute('''
        SELECT DATE(created_at) as date, COUNT(*) as count 
        FROM analysis_history 
        WHERE created_at >= DATE('now', '-30 days')
        GROUP BY DATE(created_at) 
        ORDER BY date ASC
    ''')
    daily_data = cursor.fetchall()
    
    # Average confidence
    cursor.execute('''
        SELECT AVG(skin_confidence) as avg_conf 
        FROM analysis_history 
        WHERE skin_confidence IS NOT NULL
    ''')
    avg_conf = cursor.fetchone()['avg_conf'] or 0
    
    conn.close()
    
    # Format data for charts
    skin_labels = [row['skin_type'] for row in skin_type_data]
    skin_counts = [row['count'] for row in skin_type_data]
    
    condition_labels = [row['condition_detected'] for row in condition_data]
    condition_counts = [row['count'] for row in condition_data]
    
    daily_labels = [row['date'] for row in daily_data]
    daily_counts = [row['count'] for row in daily_data]
    
    return render_template('admin/analytics.html',
        total_users=total_users,
        total_analyses=total_analyses,
        total_products=total_products,
        avg_confidence=round(avg_conf, 2),
        skin_labels=skin_labels,
        skin_counts=skin_counts,
        condition_labels=condition_labels,
        condition_counts=condition_counts,
        daily_labels=daily_labels,
        daily_counts=daily_counts
    )