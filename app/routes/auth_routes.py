# ============================================================
# ROUTES: AUTHENTICATION
# ============================================================

from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from auth import (
    get_user_by_username, get_user_by_id, create_user,
    verify_password, is_first_user, login_user, logout_user
)

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """User login page."""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = get_user_by_username(username)
        
        if user and verify_password(password, user['password_hash']):
            login_user(user['id'], user['username'], user['is_admin'] == 1)
            
            flash('✅ Login successful! Welcome back, ' + username + '!', 'success')
            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)
            return redirect(url_for('main.index'))
        else:
            flash('❌ Invalid username or password.', 'danger')
    
    return render_template('login.html')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """User registration page."""
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if not username or len(username) < 3:
            flash('❌ Username must be at least 3 characters.', 'danger')
            return render_template('register.html')
        
        if not email or '@' not in email:
            flash('❌ Please enter a valid email address.', 'danger')
            return render_template('register.html')
        
        if not password or len(password) < 6:
            flash('❌ Password must be at least 6 characters.', 'danger')
            return render_template('register.html')
        
        if password != confirm_password:
            flash('❌ Passwords do not match.', 'danger')
            return render_template('register.html')
        
        existing = get_user_by_username(username)
        if existing:
            flash('❌ Username already taken.', 'danger')
            return render_template('register.html')
        
        is_admin = 1 if is_first_user() else 0
        
        if create_user(username, email, password, is_admin):
            if is_admin:
                flash('✅ Admin account created! Please log in.', 'success')
            else:
                flash('✅ Registration successful! Please log in.', 'success')
            return redirect(url_for('auth.login'))
        else:
            flash('❌ Registration failed. Please try again.', 'danger')
    
    return render_template('register.html')

@auth_bp.route('/logout')
def logout():
    """User logout."""
    logout_user()
    flash('✅ You have been logged out.', 'info')
    return redirect(url_for('auth.login'))