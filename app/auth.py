# ============================================================
# AUTHENTICATION MODULE - auth.py
# ============================================================
# This module handles all user authentication functionality:
# - Password hashing and verification
# - User CRUD operations
# - Login/Registration logic
# - Session management
# - Decorators for protected routes
# ============================================================

import sqlite3
import hashlib
import secrets
from functools import wraps
from flask import session, flash, redirect, url_for, request
from database import get_db_connection

# ============================================================
# PASSWORD FUNCTIONS
# ============================================================

def hash_password(password):
    """
    Hash a password using SHA-256 with salt.
    
    Args:
        password (str): Plain text password
        
    Returns:
        str: Salted hash in format "salt:hash"
    """
    salt = secrets.token_hex(16)
    hash_obj = hashlib.sha256((salt + password).encode())
    return salt + ':' + hash_obj.hexdigest()

def verify_password(password, hashed):
    """
    Verify a password against a stored hash.
    
    Args:
        password (str): Plain text password to verify
        hashed (str): Stored hash in format "salt:hash"
        
    Returns:
        bool: True if password matches, False otherwise
    """
    if ':' not in hashed:
        return False
    salt, original_hash = hashed.split(':')
    hash_obj = hashlib.sha256((salt + password).encode())
    return hash_obj.hexdigest() == original_hash

# ============================================================
# USER DATABASE FUNCTIONS
# ============================================================

def get_user_by_username(username):
    """
    Get a user by username.
    
    Args:
        username (str): Username to look up
        
    Returns:
        dict or None: User record or None if not found
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
    user = cursor.fetchone()
    conn.close()
    return user

def get_user_by_email(email):
    """
    Get a user by email.
    
    Args:
        email (str): Email to look up
        
    Returns:
        dict or None: User record or None if not found
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
    user = cursor.fetchone()
    conn.close()
    return user

def get_user_by_id(user_id):
    """
    Get a user by ID.
    
    Args:
        user_id (int): User ID to look up
        
    Returns:
        dict or None: User record or None if not found
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
    user = cursor.fetchone()
    conn.close()
    return user

def create_user(username, email, password, is_admin=0):
    """
    Create a new user.
    
    Args:
        username (str): Unique username
        email (str): Unique email
        password (str): Plain text password (will be hashed)
        is_admin (int): 1 for admin, 0 for regular user
        
    Returns:
        bool: True if created successfully, False if username/email exists
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    password_hash = hash_password(password)
    try:
        cursor.execute('''
            INSERT INTO users (username, email, password_hash, is_admin)
            VALUES (?, ?, ?, ?)
        ''', (username, email, password_hash, is_admin))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        conn.close()
        return False

def update_user(user_id, username=None, email=None, password=None):
    """
    Update user information.
    
    Args:
        user_id (int): User ID to update
        username (str, optional): New username
        email (str, optional): New email
        password (str, optional): New password (will be hashed)
        
    Returns:
        bool: True if updated successfully, False otherwise
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    updates = []
    params = []
    
    if username:
        updates.append('username = ?')
        params.append(username)
    if email:
        updates.append('email = ?')
        params.append(email)
    if password:
        updates.append('password_hash = ?')
        params.append(hash_password(password))
    
    if not updates:
        conn.close()
        return False
    
    params.append(user_id)
    query = f"UPDATE users SET {', '.join(updates)} WHERE id = ?"
    
    try:
        cursor.execute(query, params)
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        conn.close()
        return False

def delete_user(user_id):
    """
    Delete a user.
    
    Args:
        user_id (int): User ID to delete
        
    Returns:
        bool: True if deleted successfully
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM users WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()
    return True

def get_all_users():
    """
    Get all users.
    
    Returns:
        list: List of all user records
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT id, username, email, is_admin, created_at FROM users ORDER BY created_at DESC')
    users = cursor.fetchall()
    conn.close()
    return users

def get_user_count():
    """
    Get total number of users.
    
    Returns:
        int: Total user count
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) as count FROM users')
    count = cursor.fetchone()['count']
    conn.close()
    return count

def is_first_user():
    """
    Check if this is the first user (becomes admin).
    
    Returns:
        bool: True if no users exist
    """
    return get_user_count() == 0

# ============================================================
# DECORATORS FOR PROTECTED ROUTES
# ============================================================

def login_required(f):
    """
    Decorator to require login for routes.
    
    Usage:
        @app.route('/profile')
        @login_required
        def profile():
            return "Only logged-in users can see this"
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash(' Please log in to access this page.', 'warning')
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """
    Decorator to require admin access for routes.
    
    Usage:
        @app.route('/admin')
        @admin_required
        def admin_dashboard():
            return "Only admins can see this"
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash(' Please log in to access this page.', 'warning')
            return redirect(url_for('login', next=request.url))
        if not session.get('is_admin', False):
            flash(' Access denied. Admin privileges required.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

# ============================================================
# CONTEXT PROCESSOR (Make user available in all templates)
# ============================================================

def inject_user():
    """
    Make the current user available in all templates.
    
    Returns:
        dict: Dictionary with 'current_user' key
    
    Usage in templates:
        {% if current_user %}
            Welcome, {{ current_user['username'] }}!
        {% endif %}
    """
    user = None
    if 'user_id' in session:
        user = get_user_by_id(session['user_id'])
    return dict(current_user=user)

# ============================================================
# SESSION HELPERS
# ============================================================

def login_user(user_id, username, is_admin=False):
    """
    Log in a user by setting session variables.
    
    Args:
        user_id (int): User ID
        username (str): Username
        is_admin (bool): Whether user is admin
    """
    session['user_id'] = user_id
    session['username'] = username
    session['is_admin'] = is_admin

def logout_user():
    """
    Log out the current user by clearing session.
    """
    session.clear()

def is_logged_in():
    """
    Check if a user is currently logged in.
    
    Returns:
        bool: True if logged in
    """
    return 'user_id' in session

def get_current_user():
    """
    Get the currently logged in user.
    
    Returns:
        dict or None: User record or None if not logged in
    """
    if 'user_id' in session:
        return get_user_by_id(session['user_id'])
    return None

def is_admin():
    """
    Check if the current user is an admin.
    
    Returns:
        bool: True if admin
    """
    return session.get('is_admin', False)

# ============================================================
# USER VALIDATION FUNCTIONS
# ============================================================

def validate_username(username):
    """
    Validate a username.
    
    Args:
        username (str): Username to validate
        
    Returns:
        tuple: (is_valid, error_message)
    """
    if not username or len(username) < 3:
        return False, 'Username must be at least 3 characters.'
    if len(username) > 30:
        return False, 'Username must be at most 30 characters.'
    if not username.isalnum() and '_' not in username:
        return False, 'Username can only contain letters, numbers, and underscores.'
    return True, None

def validate_email(email):
    """
    Validate an email address.
    
    Args:
        email (str): Email to validate
        
    Returns:
        tuple: (is_valid, error_message)
    """
    if not email:
        return False, 'Email is required.'
    if '@' not in email or '.' not in email:
        return False, 'Please enter a valid email address.'
    return True, None

def validate_password(password):
    """
    Validate a password.
    
    Args:
        password (str): Password to validate
        
    Returns:
        tuple: (is_valid, error_message)
    """
    if not password or len(password) < 6:
        return False, 'Password must be at least 6 characters.'
    return True, None

# ============================================================
# USER MANAGEMENT FUNCTIONS (for admin)
# ============================================================

def get_all_users():
    """Get all users."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT id, username, email, is_admin, created_at FROM users ORDER BY created_at DESC')
    users = cursor.fetchall()
    conn.close()
    return users

def update_user_role(user_id, is_admin):
    """Update a user's admin status."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE users SET is_admin = ? WHERE id = ?', (1 if is_admin else 0, user_id))
    conn.commit()
    conn.close()
    return True

def delete_user(user_id):
    """Delete a user."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM users WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()
    return True

def get_user_by_id(user_id):
    """Get user by ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
    user = cursor.fetchone()
    conn.close()
    return user
# ============================================================
# DATABASE INITIALIZATION (Users table)
# ============================================================

def init_users_table():
    """
    Create the users table if it doesn't exist.
    This is called by database.init_db().
    """
    conn = get_db_connection()
    cursor = conn.cursor()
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
    conn.commit()
    conn.close()
    print("Users table initialized!")

# ============================================================
# PRINT MODULE INFO
# ============================================================

if __name__ == '__main__':
    print("=" * 60)
    print("Authentication Module (auth.py)")
    print("=" * 60)
    print(" Available functions:")
    print("   - hash_password(password)")
    print("   - verify_password(password, hashed)")
    print("   - get_user_by_username(username)")
    print("   - get_user_by_email(email)")
    print("   - get_user_by_id(user_id)")
    print("   - create_user(username, email, password, is_admin=0)")
    print("   - update_user(user_id, username=None, email=None, password=None)")
    print("   - delete_user(user_id)")
    print("   - get_all_users()")
    print("   - get_user_count()")
    print("   - is_first_user()")
    print("   - login_required (decorator)")
    print("   - admin_required (decorator)")
    print("   - inject_user() (context processor)")
    print("   - login_user(user_id, username, is_admin=False)")
    print("   - logout_user()")
    print("   - is_logged_in()")
    print("   - get_current_user()")
    print("   - is_admin()")
    print("   - validate_username(username)")
    print("   - validate_email(email)")
    print("   - validate_password(password)")
    print("   - init_users_table()")
    print("=" * 60)
    print("auth.py is ready to use!")