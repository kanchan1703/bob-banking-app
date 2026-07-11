import os
from flask import Flask, redirect, url_for

# ── Path helpers ────────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, '..', 'FRONTEND')
TEMPLATE_DIR = os.path.join(FRONTEND_DIR, 'templates')
STATIC_DIR = os.path.join(FRONTEND_DIR, 'static')

# ── Application factory ──────────────────────────────────────────────────────
app = Flask(
    __name__,
    template_folder=TEMPLATE_DIR,
    static_folder=STATIC_DIR,
)

# Secret key — replace with a random env-var value in production
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')

# ── Database initialisation ──────────────────────────────────────────────────
from database.db import init_db, close_db

app.teardown_appcontext(close_db)

with app.app_context():
    init_db()

# ── Blueprint registration ───────────────────────────────────────────────────
from auth import auth_bp
from account import account_bp

app.register_blueprint(auth_bp)
app.register_blueprint(account_bp)

# ── Error handlers ───────────────────────────────────────────────────────────
from flask import render_template

@app.errorhandler(404)
def not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def server_error(e):
    return render_template('500.html'), 500

# ── Root redirect ────────────────────────────────────────────────────────────
@app.route('/')
def index():
    return redirect(url_for('account.dashboard'))

# ── Health check ─────────────────────────────────────────────────────────────
@app.route('/health')
def health():
    return 'OK'

# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == '__main__':
    app.run(debug=True)
