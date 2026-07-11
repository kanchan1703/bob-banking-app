"""Integration tests for the Banking Flask application."""

import sys
import os
import tempfile

# Allow imports from BACKEND/
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'BACKEND'))

import pytest
from werkzeug.security import generate_password_hash


# ── App fixture ──────────────────────────────────────────────────────────────

@pytest.fixture
def app_client():
    """Create a test Flask app wired to a temporary file-based SQLite database.

    Using a temp file (rather than :memory:) ensures every request shares
    the same database — each :memory: connection gets its own isolated DB.
    """
    db_fd, db_path = tempfile.mkstemp(suffix='.db')
    os.close(db_fd)

    from app import app

    app.config.update({
        'TESTING': True,
        'DATABASE': db_path,
        'SECRET_KEY': 'test-secret-key',
    })

    with app.app_context():
        from database.db import get_db, init_db
        init_db()

        # Seed one test user
        db = get_db()
        password_hash = generate_password_hash('password123')
        cursor = db.execute(
            'INSERT INTO customers (username, password_hash, full_name) VALUES (?, ?, ?)',
            ('alice', password_hash, 'Alice Johnson'),
        )
        customer_id = cursor.lastrowid
        db.execute(
            'INSERT INTO accounts (customer_id, balance) VALUES (?, ?)',
            (customer_id, 1000.00),
        )
        db.commit()

    with app.test_client() as client:
        yield client

    # Tear down: remove the temp DB file
    try:
        os.unlink(db_path)
    except OSError:
        pass


def login(client, username='alice', password='password123'):
    """Helper: log in and follow the redirect."""
    return client.post(
        '/login',
        data={'username': username, 'password': password},
        follow_redirects=True,
    )


# ── Tests ─────────────────────────────────────────────────────────────────────

class TestLoginPage:
    """GET /login when not logged in."""

    def test_get_login_returns_200(self, app_client):
        response = app_client.get('/login')
        assert response.status_code == 200
        assert b'Customer Login' in response.data


class TestLoginPost:
    """POST /login scenarios."""

    def test_correct_credentials_redirect_to_dashboard(self, app_client):
        response = app_client.post(
            '/login',
            data={'username': 'alice', 'password': 'password123'},
        )
        assert response.status_code == 302
        assert '/dashboard' in response.headers['Location']

    def test_wrong_password_returns_error(self, app_client):
        response = app_client.post(
            '/login',
            data={'username': 'alice', 'password': 'wrongpassword'},
            follow_redirects=True,
        )
        assert response.status_code == 401
        assert b'Invalid username or password' in response.data

    def test_unknown_username_returns_generic_error(self, app_client):
        response = app_client.post(
            '/login',
            data={'username': 'nobody', 'password': 'irrelevant'},
            follow_redirects=True,
        )
        assert response.status_code == 401
        assert b'Invalid username or password' in response.data


class TestDashboardAccess:
    """Dashboard access control and rendering."""

    def test_dashboard_redirects_when_not_logged_in(self, app_client):
        response = app_client.get('/dashboard')
        assert response.status_code == 302
        assert '/login' in response.headers['Location']

    def test_dashboard_shows_name_and_balance_when_logged_in(self, app_client):
        login(app_client)
        response = app_client.get('/dashboard')
        assert response.status_code == 200
        assert b'Alice Johnson' in response.data
        assert b'1000.00' in response.data


class TestDeposit:
    """Deposit route scenarios."""

    def test_valid_deposit_increases_balance(self, app_client):
        login(app_client)
        response = app_client.post(
            '/deposit',
            data={'amount': '200'},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b'1200.00' in response.data

    def test_zero_amount_deposit_returns_error(self, app_client):
        login(app_client)
        response = app_client.post(
            '/deposit',
            data={'amount': '0'},
            follow_redirects=False,
        )
        assert response.status_code == 400
        assert b'greater than zero' in response.data


class TestWithdraw:
    """Withdraw route scenarios."""

    def test_valid_withdrawal_decreases_balance(self, app_client):
        login(app_client)
        response = app_client.post(
            '/withdraw',
            data={'amount': '300'},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b'700.00' in response.data

    def test_overdraft_returns_insufficient_funds(self, app_client):
        login(app_client)
        response = app_client.post(
            '/withdraw',
            data={'amount': '9999'},
            follow_redirects=False,
        )
        assert response.status_code == 400
        assert b'Insufficient funds' in response.data


class TestLogout:
    """Logout clears session."""

    def test_logout_redirects_to_login(self, app_client):
        login(app_client)
        response = app_client.get('/logout')
        assert response.status_code == 302
        assert '/login' in response.headers['Location']

    def test_dashboard_inaccessible_after_logout(self, app_client):
        login(app_client)
        app_client.get('/logout')
        response = app_client.get('/dashboard')
        assert response.status_code == 302
        assert '/login' in response.headers['Location']
