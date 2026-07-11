# Banking Web Application

A browser-based banking application built with Python Flask and SQLite.  
Customers can log in, view their account balance, deposit funds, withdraw funds, and log out.

---

## Prerequisites

- **Python 3.8 or newer** — verify with `python --version`
- **pip** — bundled with Python 3 (verify with `pip --version`)
- No external database installation required — SQLite ships with Python

---

## Quick Start

### 1. Clone / open the project

```
cd banking-workshop
```

### 2. Create and activate a virtual environment

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

Your terminal prompt should change to show `(venv)`.

### 3. Install dependencies

```bash
pip install -r BACKEND/requirements.txt
```

### 4. Seed the database (first run only)

```bash
python BACKEND/seed.py
```

This creates `BACKEND/database/bank.db` and inserts two test customers:

| Username | Password     | Starting Balance |
|----------|--------------|-----------------|
| alice    | password123  | £1,000.00        |
| bob      | securepass   | £500.00          |

> Running `seed.py` again is safe — it skips users that already exist.

### 5. Start the application

```bash
python BACKEND/app.py
```

You should see output like:
```
 * Running on http://127.0.0.1:5000
 * Debug mode: on
```

### 6. Open in a browser

Navigate to: **http://127.0.0.1:5000**

You will be redirected to the login page automatically.

---

## Project Structure

```
banking-workshop/
├── FRONTEND/
│   ├── templates/          # Jinja2 HTML templates
│   │   ├── base.html       # Shared layout, Bootstrap CDN, navbar
│   │   ├── login.html      # Login form
│   │   ├── dashboard.html  # Balance + action buttons
│   │   ├── deposit.html    # Deposit form
│   │   ├── withdraw.html   # Withdraw form
│   │   ├── 404.html        # Page not found
│   │   └── 500.html        # Server error
│   └── static/
│       └── styles.css      # Custom style overrides
│
├── BACKEND/
│   ├── app.py              # Flask app entry point
│   ├── auth.py             # Login / logout / auth guard
│   ├── account.py          # Dashboard, deposit, withdraw routes
│   ├── seed.py             # One-time test data seeding script
│   ├── requirements.txt    # Python dependencies
│   └── database/
│       ├── db.py           # SQLite connection helper & schema init
│       └── bank.db         # SQLite database file (auto-created)
│
├── tests/
│   ├── test_validation.py  # Unit tests for validation + password hashing
│   └── test_integration.py # Flask integration tests (25 scenarios)
│
└── README.md
```

---

## Running the Tests

```bash
python -m pytest tests/ -v
```

All 25 tests should pass. The integration tests use a temporary file-based database — they never touch `bank.db`.

---

## Application Routes

| Method | URL          | Description                              | Auth required |
|--------|--------------|------------------------------------------|---------------|
| GET    | `/`          | Redirect to `/dashboard`                 | No            |
| GET    | `/health`    | Health check — returns "OK"              | No            |
| GET    | `/login`     | Render login page                        | No            |
| POST   | `/login`     | Submit login credentials                 | No            |
| GET    | `/logout`    | Clear session, redirect to login         | Yes           |
| GET    | `/dashboard` | View balance and navigation              | Yes           |
| GET    | `/deposit`   | Render deposit form                      | Yes           |
| POST   | `/deposit`   | Submit deposit amount                    | Yes           |
| GET    | `/withdraw`  | Render withdraw form (shows balance)     | Yes           |
| POST   | `/withdraw`  | Submit withdrawal amount                 | Yes           |

---

## Development vs Production

| Concern       | Development (default)                        | Production                               |
|---------------|----------------------------------------------|------------------------------------------|
| Debug mode    | Enabled — shows tracebacks, auto-reloads     | Disable: `DEBUG=False`                   |
| Secret key    | Hardcoded fallback string                    | Set `SECRET_KEY` environment variable    |
| Server        | Flask built-in (`python BACKEND/app.py`)     | Use Gunicorn (Linux) or Waitress (Win)   |
| Database      | `BACKEND/database/bank.db`                   | SQLite fine for low traffic              |
| HTTPS         | Not needed locally                           | Required; use Nginx or a cloud proxy     |

To supply a proper secret key in production:

**Windows:**
```powershell
$env:SECRET_KEY = "your-long-random-secret-here"
```

**macOS / Linux:**
```bash
export SECRET_KEY="your-long-random-secret-here"
```

---

## Security Notes

- Passwords are **hashed** using Werkzeug's `pbkdf2:sha256` algorithm — never stored in plain text.
- The session cookie is cryptographically **signed** with the secret key.
- All protected routes require an active session — unauthenticated users are redirected to `/login`.
- Login errors use a **generic message** to prevent username enumeration.
- All validation runs **server-side** — client-side HTML attributes are UX only.

---

*Built for the IBM Banking Workshop*
