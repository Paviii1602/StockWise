from flask import Blueprint, render_template, redirect, url_for, request, session, flash
from functools import wraps
from app.models import User

auth_bp = Blueprint('auth', __name__)

def login_required(f):
    """
    Decorator to protect routes that require authentication.
    Checks if 'user_id' is stored in session; if not, redirects to login page.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for('auth.login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    # If already logged in, go straight to dashboard
    if 'user_id' in session:
        return redirect(url_for('dashboard.index'))
        
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            # Store credentials in session
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            
            flash(f"Welcome back, {username}!", "success")
            
            # Redirect to originally requested page, if any
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard.index'))
        
        flash("Invalid username or password.", "danger")
        
    return render_template('login.html')

@auth_bp.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out successfully.", "info")
    return redirect(url_for('auth.login'))
