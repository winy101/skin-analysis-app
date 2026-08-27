# ============================================================
# ROUTES: USER (Profile, History)
# ============================================================

from flask import Blueprint, render_template, session
from auth import login_required, get_user_by_id
from database import get_db_connection

user_bp = Blueprint('user', __name__, url_prefix='/user')

@user_bp.route('/profile')
@login_required
def profile():
    """User profile page with history."""
    user = get_user_by_id(session['user_id'])
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get user's analysis history
    cursor.execute('''
        SELECT * FROM analysis_history 
        WHERE user_id = ? 
        ORDER BY created_at DESC
    ''', (session['user_id'],))
    history = cursor.fetchall()
    
    # Get stats
    cursor.execute('''
        SELECT COUNT(*) as total,
               skin_type,
               COUNT(*) as count
        FROM analysis_history 
        WHERE user_id = ?
        GROUP BY skin_type
        ORDER BY count DESC
        LIMIT 1
    ''', (session['user_id'],))
    most_common = cursor.fetchone()
    
    cursor.execute('''
        SELECT COUNT(*) as total FROM analysis_history WHERE user_id = ?
    ''', (session['user_id'],))
    total_analyses = cursor.fetchone()['total']
    
    conn.close()
    
    return render_template('profile.html',
        user=user,
        history=history,
        total_analyses=total_analyses,
        most_common=most_common
    )

@user_bp.route('/history')
@login_required
def history():
    """User analysis history."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT * FROM analysis_history 
        WHERE user_id = ? 
        ORDER BY created_at DESC
    ''', (session['user_id'],))
    history = cursor.fetchall()
    
    conn.close()
    
    return render_template('history.html', history=history)