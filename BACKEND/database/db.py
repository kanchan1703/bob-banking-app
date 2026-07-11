import os
import sqlite3

from flask import g, current_app

# ── Database file path ───────────────────────────────────────────────────────
DB_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(DB_DIR, 'bank.db')


def get_db():
    """Return the SQLite connection for the current request.

    Opens a new connection if one has not been created yet for this request
    context, stores it on Flask's ``g`` object, and returns it.  Subsequent
    calls within the same request return the cached connection.
    """
    if 'db' not in g:
        g.db = sqlite3.connect(
            current_app.config.get('DATABASE', DB_PATH),
            detect_types=sqlite3.PARSE_DECLTYPES,
        )
        g.db.row_factory = sqlite3.Row  # access columns by name
        g.db.execute('PRAGMA foreign_keys = ON')
    return g.db


def close_db(e=None):
    """Close the database connection at the end of the request."""
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_db():
    """Create all tables if they do not already exist."""
    db = get_db()
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS customers (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT    UNIQUE NOT NULL,
            password_hash TEXT    NOT NULL,
            full_name     TEXT    NOT NULL
        );

        CREATE TABLE IF NOT EXISTS accounts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER UNIQUE NOT NULL REFERENCES customers(id),
            balance     REAL    NOT NULL DEFAULT 0.0
        );

        CREATE TABLE IF NOT EXISTS transactions (
            id         INTEGER   PRIMARY KEY AUTOINCREMENT,
            account_id INTEGER   NOT NULL REFERENCES accounts(id),
            type       TEXT      NOT NULL,
            amount     REAL      NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    db.commit()
