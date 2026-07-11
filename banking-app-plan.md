# Banking Web Application — Build Plan

> References: `STEP_BY_STEP_IMPLEMENTATION_GUIDE.md`, `IMPLEMENTATION_PLAN.md`

---

## Overview

Build a browser-based banking application end-to-end using:
- **Flask** (Python) as the web framework and backend
- **SQLite** as the local file-based database
- **Jinja2** for server-side HTML templating
- **Bootstrap 5 CDN** for styling — no build toolchain needed
- **Werkzeug** for password hashing (ships with Flask)

The application supports: customer login, personalised dashboard, deposit, withdraw, and logout. All business logic lives on the server. The frontend contains no JS logic — only HTML forms.

### Project Root Layout (after implementation)
```
banking-workshop/
├── FRONTEND/
│   ├── templates/
│   │   ├── base.html
│   │   ├── login.html
│   │   ├── dashboard.html
│   │   ├── deposit.html
│   │   └── withdraw.html
│   └── static/
│       └── styles.css
├── BACKEND/
│   ├── app.py
│   ├── auth.py
│   ├── account.py
│   ├── seed.py
│   ├── requirements.txt
│   └── database/
│       └── db.py
│       └── bank.db  (auto-created at runtime)
├── tests/
│   ├── test_validation.py
│   └── test_integration.py
└── banking-app-plan.md
```

---

## Sub-Tasks

---

### Sub-Task 1 — Project Scaffolding & Environment Setup

**Intent:**  
Establish the full folder structure, install dependencies, and verify Flask starts successfully before any feature code is written.

**Expected Outcomes:**
- `FRONTEND/templates/` and `FRONTEND/static/` folders exist
- `BACKEND/database/` folder exists
- `BACKEND/requirements.txt` lists Flask (and Werkzeug which ships with it)
- `BACKEND/app.py` contains a minimal Flask app with a `/health` route
- Running `python BACKEND/app.py` starts Flask on port 5000 without errors
- A `venv/` virtual environment exists at the project root with Flask installed

**Todo List:**
1. Create folder tree: `FRONTEND/templates/`, `FRONTEND/static/`, `BACKEND/database/`, `tests/`
2. Create `BACKEND/requirements.txt` with `Flask>=2.3` and `pytest` entries
3. Create `FRONTEND/static/styles.css` as an empty file (placeholder for overrides)
4. Create minimal `BACKEND/app.py` that:
   - Creates a Flask instance pointing `template_folder` at `../FRONTEND/templates` and `static_folder` at `../FRONTEND/static`
   - Sets a `SECRET_KEY` (hardcoded string for development; note it should be env-var in production)
   - Exposes a `/health` GET route returning `"OK"`
   - Runs the dev server when executed directly (`if __name__ == '__main__'`)

**Relevant Context:**
- Guide §2.1 covers `app.py` responsibilities
- Guide §4.1 covers the non-default `template_folder` / `static_folder` configuration
- Python's `os.path` should be used to build paths relative to `app.py`'s location so the app runs from any working directory

**Status:** [ ] pending

---

### Sub-Task 2 — Database Layer (Schema, Connection Helper & Seed Data)

**Intent:**  
Create the SQLite schema (customers, accounts, transactions tables), the request-scoped connection helper, and a seed script that inserts one test customer with a hashed password so login can be tested immediately.

**Expected Outcomes:**
- `BACKEND/database/db.py` exposes `get_db()`, a teardown hook, and `init_db()`
- `init_db()` creates all three tables using `CREATE TABLE IF NOT EXISTS`
- `BACKEND/seed.py` inserts one customer (`alice` / `password123`) with a hashed password and starting balance of `1000.00`; it does not duplicate on re-run
- Running `python BACKEND/seed.py` populates `BACKEND/database/bank.db` without error

**Todo List:**
1. Create `BACKEND/database/db.py` with:
   - `get_db()` — opens a connection to `bank.db` (stored at `BACKEND/database/bank.db`), sets `row_factory = sqlite3.Row`, stores on Flask `g`, returns it
   - `close_db(e=None)` — closes connection stored on `g`; registered with `app.teardown_appcontext`
   - `init_db()` — executes `CREATE TABLE IF NOT EXISTS` for all three tables inline (no separate `.sql` file needed)
2. Tables to create:
   - `customers(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, full_name TEXT NOT NULL)`
   - `accounts(id INTEGER PRIMARY KEY, customer_id INTEGER UNIQUE NOT NULL REFERENCES customers(id), balance REAL NOT NULL DEFAULT 0.0)`
   - `transactions(id INTEGER PRIMARY KEY, account_id INTEGER NOT NULL REFERENCES accounts(id), type TEXT NOT NULL, amount REAL NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)`
3. Create `BACKEND/seed.py`:
   - Import `werkzeug.security.generate_password_hash`
   - Push a Flask app context so `get_db()` works
   - Check if `alice` already exists before inserting (idempotent)
   - Insert customer row, then account row with balance `1000.00`
4. Wire `init_db()` call into `app.py` (call it inside an `app.app_context()` block before `app.run`)

**Relevant Context:**
- Guide §2.2 covers `db.py` pattern (Flask `g`, teardown hook)
- Guide §2.3 covers `init_db` and `seed.py` requirements
- Guide §4.3 covers connecting Flask to SQLite and the `sqlite3.Row` row factory

**Status:** [ ] pending

---

### Sub-Task 3 — Authentication Module (`auth.py` + `login.html`)

**Intent:**  
Implement secure login and logout, create the auth-guard decorator, and build the login HTML page. After this sub-task, accessing protected routes while unauthenticated redirects to `/login`, and submitting correct credentials creates a session and redirects to `/dashboard`.

**Expected Outcomes:**
- `GET /login` renders the login page; if already logged in, redirects to `/dashboard`
- `POST /login` with correct credentials sets `session['customer_id']` and redirects to `/dashboard`
- `POST /login` with wrong credentials re-renders login page with a generic error message
- `GET /logout` clears the session and redirects to `/login`
- `login_required` decorator redirects anonymous users to `/login`
- `login.html` is a centred Bootstrap card with username and password fields

**Todo List:**
1. Create `BACKEND/auth.py` as a Flask Blueprint named `auth`:
   - `GET/POST /login` route:
     - GET: if `customer_id` in session, redirect to dashboard; else render `login.html`
     - POST: validate not-empty fields → query DB by username → verify hash → set session → redirect to `/dashboard`; on any failure flash a generic error and re-render
   - `GET /logout` route: `session.clear()`, redirect to `/login`
   - `login_required(f)` decorator function (using `functools.wraps`) — checks `session.get('customer_id')`, redirects to `/login` if absent
2. Register the auth blueprint in `app.py` (`app.register_blueprint(auth_bp)`)
3. Create `FRONTEND/templates/login.html`:
   - Extends `base.html`
   - Bootstrap `card` centred with `col-md-4 offset-md-4`
   - Card header: "Customer Login"
   - Two form-group inputs: `name="username"` (text) and `name="password"` (password)
   - Full-width `btn-primary` submit button "Login"
   - Form `action="/login"`, `method="POST"`

**Relevant Context:**
- Guide §2.4 covers login route logic step-by-step
- Guide §3.2 covers `login.html` layout requirements
- Guide §5.1 covers validation rules (empty check, generic error message for security)
- `werkzeug.security.check_password_hash` is the verification function

**Status:** [ ] pending

---

### Sub-Task 4 — Base Template (`base.html`)

**Intent:**  
Create the shared Jinja2 base template that all pages inherit from, providing the Bootstrap CDN link, responsive navbar, and a flash-messages display block.

**Expected Outcomes:**
- `FRONTEND/templates/base.html` exists with a working `{% block content %}` placeholder
- Bootstrap 5 CDN stylesheet is loaded on every page
- Navbar shows app name on left; shows "Logout" link when `session.customer_id` is set
- Flash messages render as Bootstrap `alert` components (green for success, red for danger)

**Todo List:**
1. Create `FRONTEND/templates/base.html`:
   - Full HTML5 document skeleton (`<!DOCTYPE html>`, `<html>`, `<head>`, `<body>`)
   - `<title>{% block title %}Banking App{% endblock %}</title>`
   - Bootstrap 5 CDN `<link>` tag in `<head>`
   - Link to `styles.css` via `url_for('static', filename='styles.css')`
   - Bootstrap `navbar` component: brand "My Bank" on left; Logout `<a href="/logout">` on right (only shown when `session.get('customer_id')`)
   - Main `<div class="container mt-4">` containing:
     - Flash messages loop: `{% with messages = get_flashed_messages(with_categories=true) %}` → Bootstrap `alert alert-{{ category }}` for each
     - `{% block content %}{% endblock %}`

**Relevant Context:**
- Guide §3.1 covers `base.html` requirements in detail
- Guide §4.4 covers how `get_flashed_messages(with_categories=true)` works with `flash(message, category)`
- Flash categories used by routes will be `"success"` and `"danger"`

**Status:** [ ] pending

---

### Sub-Task 5 — Dashboard Module (`account.py` + `dashboard.html`)

**Intent:**  
Implement the authenticated dashboard route that reads the customer's name and balance from the database and renders it, along with navigation to deposit and withdraw.

**Expected Outcomes:**
- `GET /dashboard` is protected by `login_required`
- The template displays the logged-in customer's full name and current balance formatted as currency
- Buttons/links to `/deposit` and `/withdraw` are visible
- Unauthenticated access redirects to `/login`

**Todo List:**
1. Create `BACKEND/account.py` as a Flask Blueprint named `account`:
   - Import `login_required` from `auth.py`
   - `GET /dashboard` route (decorated with `@login_required`):
     - Read `customer_id` from `session`
     - Query: join `customers` and `accounts` on `customer_id` to get `full_name` and `balance`
     - Render `dashboard.html` passing `customer_name` and `balance`
2. Register the account blueprint in `app.py`
3. Add a root route `GET /` in `app.py` that redirects to `/dashboard`
4. Create `FRONTEND/templates/dashboard.html`:
   - Extends `base.html`; sets `{% block title %}Dashboard{% endblock %}`
   - Welcome heading: `Hello, {{ customer_name }}!`
   - Bootstrap `card` prominently showing balance: `£{{ "%.2f"|format(balance) }}`
   - Two Bootstrap buttons: "Deposit" (`href="/deposit"`, `btn-success`) and "Withdraw" (`href="/withdraw"`, `btn-warning`)

**Relevant Context:**
- Guide §2.5 "Dashboard Route" and Guide §3.3 cover these requirements
- The `login_required` decorator from Sub-Task 3 must be importable from `auth.py`

**Status:** [ ] pending

---

### Sub-Task 6 — Deposit & Withdraw (Routes + Templates)

**Intent:**  
Implement deposit and withdraw routes with server-side validation, database updates, transaction recording, and corresponding HTML pages. After this sub-task the full transaction flow works end-to-end.

**Expected Outcomes:**
- `GET /deposit` renders deposit form (auth-guarded)
- `POST /deposit` validates → updates balance → records transaction → flashes success → redirects to dashboard
- Invalid deposit input re-renders form with flash error
- `GET /withdraw` renders withdraw form, showing current balance as a hint
- `POST /withdraw` validates → checks sufficient funds → updates balance → records transaction → flashes success → redirects
- Insufficient funds re-renders withdraw form with "Insufficient funds" error
- `deposit.html` and `withdraw.html` both have "Back to Dashboard" links

**Todo List:**
1. Add deposit routes to `BACKEND/account.py`:
   - `GET /deposit`: render `deposit.html` (auth-guarded)
   - `POST /deposit`:
     - Validate: present → numeric (try/except) → positive → ≤ 2 decimal places
     - On failure: flash error with category `"danger"`, re-render `deposit.html`
     - On success: fetch account row, compute new balance, UPDATE accounts, INSERT into transactions (type="deposit"), commit, flash success with category `"success"`, redirect to `/dashboard`
2. Add withdraw routes to `BACKEND/account.py`:
   - `GET /withdraw`: fetch current balance, render `withdraw.html` passing `balance`
   - `POST /withdraw`:
     - Same numeric validation as deposit
     - Fetch current balance fresh from DB
     - Check `amount <= balance`; if not, flash "Insufficient funds. Your balance is £X." and re-render
     - On success: UPDATE accounts (subtract), INSERT transaction (type="withdrawal"), commit, flash success, redirect to `/dashboard`
3. Create `FRONTEND/templates/deposit.html`:
   - Bootstrap `card`, header "Deposit Funds"
   - `<input type="number" name="amount" min="0.01" step="0.01">` with label "Amount (£)"
   - Submit button "Deposit" (`btn-primary`)
   - "Back to Dashboard" link (`btn-outline-secondary`) below
   - Form `action="/deposit"`, `method="POST"`
4. Create `FRONTEND/templates/withdraw.html`:
   - Bootstrap `card`, header "Withdraw Funds"
   - Show current balance hint: `Available balance: £{{ "%.2f"|format(balance) }}`
   - Same amount input as deposit form
   - Submit button "Withdraw" (`btn-primary`)
   - "Back to Dashboard" link
   - Form `action="/withdraw"`, `method="POST"`

**Relevant Context:**
- Guide §2.5 "Deposit Route" and "Withdraw Route" for step-by-step logic
- Guide §3.4 and §3.5 for template layout
- Guide §5.3 for all validation rules and their order
- Guide §5.2 for insufficient-funds check and error message format

**Status:** [ ] pending

---

### Sub-Task 7 — Error Handlers & Custom Error Pages

**Intent:**  
Register Flask error handlers for 404 and 500 so users see friendly pages instead of raw tracebacks in production.

**Expected Outcomes:**
- Navigating to a non-existent URL returns a 404 page (not a traceback)
- A simulated 500 shows a friendly error page
- Both error pages extend `base.html`

**Todo List:**
1. Create `FRONTEND/templates/404.html` — extends `base.html`, message "Page not found"
2. Create `FRONTEND/templates/500.html` — extends `base.html`, message "Something went wrong"
3. In `BACKEND/app.py` register two error handlers using `@app.errorhandler(404)` and `@app.errorhandler(500)` that render the respective templates

**Relevant Context:**
- Guide §2.7 covers error handler registration

**Status:** [ ] pending

---

### Sub-Task 8 — Tests (Unit + Integration)

**Intent:**  
Add unit tests for validation helpers and integration tests for the Flask routes using Flask's test client, covering the scenarios listed in the implementation guide.

**Expected Outcomes:**
- `tests/test_validation.py` contains unit tests for validation logic (empty, non-numeric, zero, negative, valid)
- `tests/test_integration.py` covers the ten scenarios from Guide §6.2 table
- Running `pytest tests/` from the project root passes all tests
- Tests use an in-memory SQLite DB so they never touch real data

**Todo List:**
1. Extract amount validation into a standalone helper function `validate_amount(value: str) -> tuple[bool, str]` inside `account.py` (returns `(True, "")` on success, `(False, error_message)` on failure) — this enables unit testing without a running Flask app
2. Create `tests/test_validation.py`:
   - Test `validate_amount` with: empty string, `"abc"`, `"0"`, `"-5"`, `"100.001"`, `"50.00"` — assert correct `(bool, str)` outcomes
   - Test Werkzeug hash round-trip: hash a password and verify it; verify a wrong password returns False
3. Create `tests/test_integration.py`:
   - `conftest`-style fixture (or `setUp`) that creates the Flask app in testing mode with an in-memory SQLite DB, seeds one test user, and provides a test client
   - Write one test per scenario from Guide §6.2 table (10 tests total)
4. Add `pytest` to `requirements.txt` if not already present

**Relevant Context:**
- Guide §6.1 and §6.2 list exactly what to test
- Flask testing mode: `app.config['TESTING'] = True`; use `app.test_client()` for HTTP simulation
- In-memory DB: pass `:memory:` as the database path in the test app config

**Status:** [ ] pending

---

### Sub-Task 9 — Startup Documentation & Final Validation

**Intent:**  
Create a clear `README.md` with local startup instructions, verify the app runs end-to-end in a browser, and confirm all six functional requirements are met.

**Expected Outcomes:**
- `README.md` explains: prerequisites, venv setup, `pip install`, `seed.py` run, `flask run`, and browser URL
- App starts without errors with `python BACKEND/app.py`
- Manual checklist from Guide §6.3 can be walked through without any failures
- All six FRs from `IMPLEMENTATION_PLAN.md` are satisfied

**Todo List:**
1. Create `README.md` at the project root with:
   - Prerequisites (Python 3.8+, pip)
   - `python -m venv venv` + activation commands (Windows and macOS/Linux)
   - `pip install -r BACKEND/requirements.txt`
   - `python BACKEND/seed.py` (first run only)
   - `python BACKEND/app.py` to start the server
   - Browser URL: `http://127.0.0.1:5000`
   - Test credentials: `alice` / `password123`
2. Verify that `BACKEND/app.py` can be run directly from any directory and resolves all paths correctly
3. Confirm `FLASK_ENV` / `DEBUG` guidance is mentioned (development vs production)

**Relevant Context:**
- Guide §7.1 "Running the Application Locally" step-by-step
- Guide §7.2 development vs production comparison table

**Status:** [ ] pending

---

## Implementation Sequence

```
Sub-Task 1 (Scaffolding)
    └──► Sub-Task 2 (Database)
              └──► Sub-Task 3 (Auth)
                        ├──► Sub-Task 4 (Base Template)  ← can be done alongside Sub-Task 3
                        └──► Sub-Task 5 (Dashboard)
                                  └──► Sub-Task 6 (Deposit/Withdraw)
                                            ├──► Sub-Task 7 (Error Handlers)
                                            └──► Sub-Task 8 (Tests)
                                                      └──► Sub-Task 9 (Docs + Validation)
```
