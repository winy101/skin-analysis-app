# ============================================================
# DATABASE MODULE - database.py (UPDATED)
# ============================================================

import os
import sqlite3
import hashlib
import secrets
import pandas as pd
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'skincare.db')

def get_db_connection():
    """Get database connection with row_factory for dict-like rows."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password):
    """Hash a password using SHA-256 with salt."""
    salt = secrets.token_hex(16)
    hash_obj = hashlib.sha256((salt + password).encode())
    return salt + ':' + hash_obj.hexdigest()

def init_db():
    """Create all tables if they don't exist."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE,
            password_hash TEXT NOT NULL,
            is_admin INTEGER DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Products table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            product_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            brand TEXT NOT NULL,
            skin_type TEXT NOT NULL,
            condition_treated TEXT,
            price INTEGER,
            rating REAL DEFAULT 4.0,
            image_name TEXT,
            description TEXT,
            usage_instructions TEXT,
            ingredients TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Analysis History table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS analysis_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            image_path TEXT,
            skin_type TEXT,
            skin_confidence REAL,
            condition_detected TEXT,
            condition_confidence REAL,
            acne_type TEXT,
            acne_confidence REAL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    
    # Reviews table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            product_id TEXT,
            rating INTEGER CHECK(rating >= 1 AND rating <= 5),
            review TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (product_id) REFERENCES products(product_id)
        )
    ''')
    
    # Feedback table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            analysis_id INTEGER,
            helpful BOOLEAN,
            comment TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (analysis_id) REFERENCES analysis_history(id)
        )
    ''')
    
    conn.commit()
    conn.close()
    print("✅ Database initialized with all tables!")

# ============================================================
# ADMIN SEEDING
# ============================================================

def seed_admin_user():
    """Create default admin user if it doesn't exist."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if admin exists
    cursor.execute('SELECT * FROM users WHERE email = ?', ('admin@admin.app',))
    admin = cursor.fetchone()
    
    if admin is None:
        # Create admin user
        password_hash = hash_password('adminapp')
        cursor.execute('''
            INSERT INTO users (username, email, password_hash, is_admin)
            VALUES (?, ?, ?, ?)
        ''', ('admin', 'admin@admin.app', password_hash, 1))
        conn.commit()
        print("✅ Admin user created: admin@admin.app / adminapp")
    else:
        print("✅ Admin user already exists: admin@admin.app")
    
    conn.close()

# ============================================================
# IMPORT FUNCTIONS
# ============================================================

def import_products_from_csv():
    """Import products from CSV to database."""
    csv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'products.csv')
    if not os.path.exists(csv_path):
        print("⚠️ products.csv not found. Skipping import.")
        return
    
    df = pd.read_csv(csv_path)
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if products table is empty
    cursor.execute('SELECT COUNT(*) as count FROM products')
    count = cursor.fetchone()['count']
    
    if count > 0:
        print(f"✅ Products already exist ({count} products). Skipping import.")
        conn.close()
        return
    
    for _, row in df.iterrows():
        cursor.execute('''
            INSERT OR REPLACE INTO products 
            (product_id, name, brand, skin_type, condition_treated, price, rating, image_name)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            row.get('product_id'),
            row.get('name'),
            row.get('brand'),
            row.get('skin_type'),
            row.get('condition_treated'),
            int(row.get('price', 0)),
            float(row.get('rating', 4.0)),
            row.get('image_name')
        ))
    
    conn.commit()
    conn.close()
    print(f"✅ Imported {len(df)} products from CSV")

def save_analysis_to_db(results, user_id=None):
    """Save analysis results to SQLite database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO analysis_history 
        (user_id, image_path, skin_type, skin_confidence, condition_detected, 
         condition_confidence, acne_type, acne_confidence)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        user_id,
        results.get('filename'),
        results.get('skin_type'),
        results.get('skin_confidence'),
        results.get('condition'),
        results.get('condition_confidence'),
        results.get('acne_type'),
        results.get('acne_confidence')
    ))
    
    conn.commit()
    conn.close()

def get_recent_analyses(limit=10):
    """Get recent analyses from database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT * FROM analysis_history 
        ORDER BY created_at DESC 
        LIMIT ?
    ''', (limit,))
    
    rows = cursor.fetchall()
    conn.close()
    return rows

def load_products_from_db():
    """Load products from database into DataFrame."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM products')
    rows = cursor.fetchall()
    conn.close()
    
    if len(rows) == 0:
        return None
    
    return pd.DataFrame([dict(row) for row in rows])

# ============================================================
# INITIALIZATION
# ============================================================

def init_app():
    """Initialize the database and run migrations."""
    init_db()
    seed_admin_user()
    import_products_from_csv()

if __name__ == '__main__':
    print("=" * 60)
    print("🗄️ DATABASE MODULE")
    print("=" * 60)
    init_app()
    print("✅ Database ready!")
    print("=" * 60)