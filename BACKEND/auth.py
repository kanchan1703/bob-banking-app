import functools

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash

from database.db import get_db

auth_bp = Blueprint('auth', __name__)

# ── Auth guard decorator ─────────────────────────────────────────────────────

def login_required(f):
    """Redirect to /login if the user has no active session."""
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('customer_id'):
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


# ── Login ────────────────────────────────────────────────────────────────────

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    # Already logged in → go straight to the dashboard
    if session.get('customer_id'):
        return redirect(url_for('account.dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        # ── Validation ───────────────────────────────────────────────────────
        if not username:
            flash('Please enter your username.', 'danger')
            return render_template('login.html'), 400

        if not password:
            flash('Please enter your password.', 'danger')
            return render_template('login.html'), 400

        # ── Credential check ─────────────────────────────────────────────────
        db = get_db()
        customer = db.execute(
            'SELECT id, password_hash, full_name FROM customers WHERE username = ?',
            (username,),
        ).fetchone()

        if customer is None or not check_password_hash(customer['password_hash'], password):
            # Generic message — do not reveal whether the username exists
            flash('Invalid username or password.', 'danger')
            return render_template('login.html'), 401

        # ── Create session ────────────────────────────────────────────────────
        session.clear()
        session['customer_id'] = customer['id']
        session['customer_name'] = customer['full_name']

        return redirect(url_for('account.dashboard'))

    return render_template('login.html')


# ── Logout ───────────────────────────────────────────────────────────────────

@auth_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login'))
