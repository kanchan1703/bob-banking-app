"""
seed.py — Inserts a test customer into the database.

Run once before the first login:
    python BACKEND/seed.py

Re-running is safe; it checks for the existing username first.
"""

import os
import sys

# Allow imports from BACKEND/ when run directly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from werkzeug.security import generate_password_hash
from app import app
from database.db import get_db

TEST_USERS = [
    {
        'username': 'alice',
        'password': 'password123',
        'full_name': 'Alice Johnson',
        'balance': 1000.00,
    },
    {
        'username': 'bob',
        'password': 'securepass',
        'full_name': 'Bob Smith',
        'balance': 500.00,
    },
]

with app.app_context():
    db = get_db()
    for user in TEST_USERS:
        existing = db.execute(
            'SELECT id FROM customers WHERE username = ?', (user['username'],)
        ).fetchone()
        if existing:
            print(f"[seed] User '{user['username']}' already exists — skipping.")
            continue

        password_hash = generate_password_hash(user['password'])
        cursor = db.execute(
            'INSERT INTO customers (username, password_hash, full_name) VALUES (?, ?, ?)',
            (user['username'], password_hash, user['full_name']),
        )
        customer_id = cursor.lastrowid
        db.execute(
            'INSERT INTO accounts (customer_id, balance) VALUES (?, ?)',
            (customer_id, user['balance']),
        )
        db.commit()
        print(f"[seed] Created user '{user['username']}' with balance £{user['balance']:.2f}")

print('[seed] Done.')
