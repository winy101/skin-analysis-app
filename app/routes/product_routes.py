# routes/product_routes.py

import os
import pandas as pd
from flask import Blueprint, render_template, request, jsonify, send_file
from database import get_db_connection, load_products_from_db
from services.recommendations import get_recommendations

product_bp = Blueprint('product', __name__, url_prefix='/product')

@product_bp.route('/<product_id>')
def detail(product_id):
    """Product detail page."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM products WHERE product_id = ?', (product_id,))
    product = cursor.fetchone()
    conn.close()
    
    if product is None:
        return render_template('error.html', error='Product not found'), 404
    
    # Get similar products
    products_df = load_products_from_db()
    similar = []
    if products_df is not None:
        similar = products_df[
            (products_df['skin_type'] == product['skin_type']) & 
            (products_df['product_id'] != product_id)
        ].head(4).to_dict('records')
    
    return render_template('product_detail.html', product=product, similar=similar)

@product_bp.route('/search')
def search():
    """Search products."""
    query = request.args.get('q', '')
    skin_type = request.args.get('skin_type', '')
    min_price = request.args.get('min_price', type=int)
    max_price = request.args.get('max_price', type=int)
    min_rating = request.args.get('min_rating', type=float)
    
    products_df = load_products_from_db()
    if products_df is None:
        return render_template('product_search.html', products=[], query=query)
    
    # Filter
    if query:
        products_df = products_df[
            products_df['name'].str.contains(query, case=False, na=False) |
            products_df['brand'].str.contains(query, case=False, na=False)
        ]
    
    if skin_type:
        products_df = products_df[products_df['skin_type'] == skin_type]
    
    if min_price:
        products_df = products_df[products_df['price'] >= min_price]
    
    if max_price:
        products_df = products_df[products_df['price'] <= max_price]
    
    if min_rating:
        products_df = products_df[products_df['rating'] >= min_rating]
    
    products = products_df.to_dict('records')
    return render_template('product_search.html', products=products, query=query)

@product_bp.route('/compare', methods=['POST'])
def compare():
    """Compare selected products."""
    data = request.get_json()
    product_ids = data.get('product_ids', [])
    
    if len(product_ids) < 2:
        return jsonify({'error': 'Select at least 2 products'}), 400
    
    products_df = load_products_from_db()
    if products_df is None:
        return jsonify({'error': 'No products found'}), 404
    
    products = products_df[products_df['product_id'].isin(product_ids)]
    return jsonify(products.to_dict('records'))

# ============================================================
# PRODUCT IMAGE ROUTE — FIXED!
# ============================================================

@product_bp.route('/image/<image_name>')
def image(image_name):
    """Serve product image from static/products/ or beautyproducts/images/"""
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    # Clean the image name
    if not image_name.endswith(('.jpeg', '.jpg', '.png', '.gif', '.webp')):
        for ext in ['.jpeg', '.jpg', '.png']:
            test_path = os.path.join(BASE_DIR, 'static', 'products', f"{image_name}{ext}")
            if os.path.exists(test_path):
                return send_file(test_path, mimetype=f'image/{ext[1:]}')
    
    # Try multiple paths
    paths = [
        os.path.join(BASE_DIR, 'static', 'products', image_name),
        os.path.join(BASE_DIR, 'beautyproducts', 'images', image_name)
    ]
    
    for path in paths:
        if os.path.exists(path):
            ext = path.rsplit('.', 1)[1].lower() if '.' in path else 'jpeg'
            mimetype = 'image/jpeg' if ext in ['jpg', 'jpeg'] else f'image/{ext}'
            return send_file(path, mimetype=mimetype)
    
    # SVG placeholder
    svg = '''<svg xmlns="http://www.w3.org/2000/svg" width="200" height="200">
        <rect fill="#f0f0f0" width="200" height="200"/>
        <text x="100" y="100" font-family="Arial" font-size="20" text-anchor="middle" fill="#999">No Image</text>
    </svg>'''
    return svg, 200, {'Content-Type': 'image/svg+xml'}