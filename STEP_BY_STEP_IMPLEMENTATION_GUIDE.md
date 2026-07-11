# Banking Web Application — Step-by-Step Implementation Guide

> **Plain English Instructions** — This guide explains *what to build*, *why each piece exists*, and *the logic behind each decision*. It does not contain copy-paste code.

---

## Table of Contents

1. [Environment Setup](#1-environment-setup)
2. [Backend Implementation](#2-backend-implementation)
3. [Frontend Implementation](#3-frontend-implementation)
4. [Integration Steps](#4-integration-steps)
5. [Validation Rules](#5-validation-rules)
6. [Testing](#6-testing)
7. [Deployment](#7-deployment)

---

## 1. Environment Setup

### 1.1 Prerequisites — What You Need Before Starting

Before writing a single line of application code, confirm that the following are installed on your machine:

- **Python 3.8 or newer** — Flask requires a modern Python version. Verify by running the Python version command in your terminal. If the output shows Python 2.x, install Python 3 instead.
- **pip** — Python's package manager, which comes bundled with Python 3. You will use it to install Flask and other libraries.
- **A code editor** — Any editor works (VS Code is recommended). You do not need an IDE.
- **A web browser** — Chrome or Firefox for manual testing.

No database installation is needed. SQLite is a file-based database that ships with Python's standard library.

---

### 1.2 Create a Virtual Environment

A virtual environment is an isolated Python workspace. It keeps the libraries you install for this project separate from your system-wide Python installation, preventing version conflicts.

**How to think about it:** Imagine each project having its own private toolbox. The virtual environment *is* that toolbox.

**Steps:**
1. Open your terminal and navigate to the root of the project folder (`banking-workshop/`).
2. Ask Python to create a new virtual environment folder inside the project. By convention, name it `venv`.
3. Once created, *activate* the virtual environment. Activation changes your terminal session so that all `python` and `pip` commands from this point forward operate inside the isolated toolbox, not your system.
   - On **Windows**, the activation script is inside `venv\Scripts\`.
   - On **macOS/Linux**, it is inside `venv/bin/`.
4. Your terminal prompt will change (usually showing `(venv)` as a prefix) to confirm the environment is active.
5. Always activate this environment at the start of every development session.

---

### 1.3 Install Dependencies

With the virtual environment active, install the required Python libraries.

**What to install and why:**

| Library | Purpose |
|---|---|
| `Flask` | The web framework — handles HTTP routing, templates, and session management |
| `Werkzeug` | Ships with Flask; provides the password hashing utilities you will use for secure credential storage |

Create a file named `requirements.txt` inside the `BACKEND/` folder. List each library name (and optionally its version) one per line. This file acts as a manifest so that any developer (or server) can reproduce your exact environment by running a single install command against it.

After writing `requirements.txt`, run pip's install command pointing at that file. pip reads each line and downloads + installs the matching package into your active virtual environment.

---

### 1.4 Verify Flask is Working

Before building anything, confirm that Flask installed correctly by starting a minimal Flask application — one that does nothing except respond with "OK" when the browser visits its address. If you see that response in the browser, your environment is fully functional and you can proceed.

---

## 2. Backend Implementation

The backend is the brain of the application. Every piece of business logic, every database operation, and every security check lives here. The frontend is purely a display layer that speaks to the backend through HTML forms.

---

### 2.1 Create the Flask Application Entry Point (`app.py`)

`app.py` is the single file that Flask reads when it starts. Think of it as the front door of the backend.

**What it needs to do:**
- Create a Flask application instance. This is the object that knows about your routes, your templates, and your configuration.
- Set a **secret key**. Flask uses this string to cryptographically sign session cookies. Without it, sessions cannot be created securely. Use a long, random string. Never commit a real production secret key to version control.
- Tell Flask where to find your HTML templates. Because your templates live in `FRONTEND/templates/` (outside the `BACKEND/` folder), you must explicitly tell Flask the path to that folder when creating the app instance.
- Tell Flask where to find your static files (CSS, images). Similarly, point it to `FRONTEND/static/`.
- Register the authentication and account blueprints (explained in the following sections).
- Call the database initialisation function so that the SQLite tables are created if they do not exist yet.
- Include a block that runs the Flask development server when you execute the file directly.

---

### 2.2 Database Connection Helper (`database/db.py`)

This file has one job: give the rest of the backend a reliable way to talk to the SQLite database.

**How SQLite works in Flask:**
SQLite stores everything in a single `.db` file on disk. Python's built-in `sqlite3` module can open that file and run SQL statements against it. However, you should not open a new connection on every function call, nor keep one connection open forever. The correct pattern is: open a connection at the start of each HTTP request, use it throughout that request, and close it when the request finishes.

**What to implement:**
- A function that returns the current database connection. If a connection for this request already exists (stored on Flask's `g` object, which is a request-scoped storage bag), return it. Otherwise, open a new connection to `bank.db` and store it on `g`.
- A function registered with Flask's `teardown_appcontext` hook. Flask calls this function automatically when a request ends. Inside it, close the database connection if one was opened.
- A function that reads the database initialisation logic and runs it. This is called once at startup to create the tables if they don't already exist.

**Why `g`?** Flask's `g` object is a temporary namespace that lasts exactly as long as one request. It is the idiomatic place to store things like database connections that need to be shared between functions during a single request but discarded afterwards.

---

### 2.3 Database Initialisation Logic

Write the logic that creates the three tables your application needs: one for customers (holding login credentials), one for accounts (holding the balance tied to each customer), and one for transactions (holding a record of every deposit and withdrawal).

The initialisation function should check whether each table already exists before trying to create it, so it is safe to call on every application startup without destroying existing data.

Separately, write a `seed.py` script that inserts one or two test customers with known usernames and hashed passwords. You will run this script once manually before your first test login. Hashing the password in the seed script is important — if you insert a plain-text password and then your login logic tries to verify against a hash, it will always fail.

---

### 2.4 Authentication Routes and Logic (`auth.py`)

Use Flask's **Blueprint** feature to group authentication-related routes into their own file. A Blueprint is simply a collection of routes that you register onto the main app in `app.py`. This keeps the codebase organised.

#### Login Route

There are two parts to the login route — a `GET` request and a `POST` request at the same URL (`/login`).

**GET /login:**
When a user navigates to the login page, Flask simply renders and returns the login HTML template. No logic needed beyond checking: if the user already has a valid session, redirect them straight to the dashboard (no need to log in again).

**POST /login:**
This is triggered when the user submits the login form.

The logic, step by step:
1. Extract the username and password that were submitted in the form.
2. Check that neither field is empty. If either is blank, send the user back to the login page with an error message.
3. Query the database for a customer record matching the submitted username.
4. If no record is found, send the user back with a generic "Invalid credentials" error. Do **not** say "username not found" — that leaks information about who has an account.
5. If a record is found, use Werkzeug's password verification function to compare the submitted password against the stored hash. If the verification fails, send back the same generic error.
6. If verification passes, write the customer's ID (and optionally their name) into Flask's `session` dictionary. The session is an encrypted cookie stored in the browser. From this point on, every request from this browser will carry that cookie, telling the server who the user is.
7. Redirect the user to the dashboard.

#### Logout Route

**GET /logout:**
Clear the session dictionary completely, then redirect to the login page. Once the session is cleared, subsequent requests from that browser carry no identity and are treated as anonymous.

#### Auth Guard (Login-Required Decorator)

Write a reusable function decorator that you will attach to every protected route. When a protected route is called, the decorator runs first. It checks whether `session` contains a customer ID. If yes, the actual route function runs normally. If no, the decorator immediately redirects the visitor to the login page without executing the route.

Attaching this decorator to every protected route means you never have to remember to write the session check manually inside each route — the guard handles it automatically.

---

### 2.5 Account and Transaction Routes (`account.py`)

Group these into a second Blueprint.

#### Dashboard Route

**GET /dashboard:**
1. The auth guard runs first (via the decorator).
2. Read the customer ID from the session.
3. Query the database to fetch the customer's name and their current account balance.
4. Pass that data into the dashboard template so the template can render it dynamically.

#### Deposit Route

**GET /deposit:**
Render the deposit form. No logic beyond auth guard + render.

**POST /deposit:**
1. Extract the submitted amount from the form.
2. Run validation (see Section 5).
3. If validation passes, retrieve the customer's current balance from the database.
4. Add the submitted amount to the current balance.
5. Update the balance in the database.
6. Insert a new record into the transactions table, recording the type ("deposit"), the amount, and the timestamp.
7. Flash a success message and redirect back to the dashboard.
8. If validation fails, flash an error message and re-render the deposit form.

#### Withdraw Route

**GET /withdraw:**
Render the withdraw form.

**POST /withdraw:**
1. Extract the submitted amount.
2. Run validation (see Section 5).
3. Retrieve the customer's current balance.
4. Check that the submitted amount does not exceed the current balance. If it does, this is a business-rule failure — flash "Insufficient funds" and re-render the form.
5. If the check passes, subtract the amount from the balance and update the database.
6. Insert a transaction record of type "withdrawal".
7. Flash a success message and redirect to the dashboard.

---

### 2.6 Session Management

Flask sessions work as follows: when you write a value into the `session` dictionary, Flask serialises it, signs it with the secret key, and sends it to the browser as a cookie. On every subsequent request, the browser sends that cookie back. Flask verifies the signature (to detect tampering) and deserialises the data back into the `session` dictionary.

**Key points:**
- The session cookie is signed but not encrypted by default. Do not store sensitive information (like passwords or full account details) in the session. Only store the minimum needed to identify the user — their customer ID is sufficient.
- Flask sessions expire when the browser is closed unless you explicitly configure a `PERMANENT_SESSION_LIFETIME`. For this project, browser-session lifetime (expire on close) is fine.
- Clearing the session on logout is as simple as calling the session's `clear()` method before redirecting.

---

### 2.7 Error Handling

Register custom error pages for the two most common HTTP errors:

**404 Not Found:** When a user navigates to a URL that doesn't exist, Flask should render a friendly "Page not found" page rather than showing Flask's default debug screen.

**500 Internal Server Error:** When something unexpected goes wrong in the backend code, render a friendly "Something went wrong" page. In development, you may prefer to leave Flask's debug mode on so you see the full traceback. In production, always show the friendly page instead.

To register these, use Flask's `@app.errorhandler` decorator. Point each error code at a function that renders the appropriate template.

---

## 3. Frontend Implementation

The frontend consists entirely of HTML files rendered by Flask's Jinja2 template engine. Bootstrap provides all layout and styling. There is no JavaScript framework — just HTML forms that submit to Flask routes.

---

### 3.1 Base Template (`base.html`)

Every page in the application shares common structure: the HTML `<head>` section (with the Bootstrap CDN link), a navigation bar, a main content area, and a footer. Rather than duplicating this structure in every template, create one `base.html` that defines it once.

**How Jinja2 template inheritance works:**
`base.html` defines *blocks* — named placeholders that child templates can fill in. For example, a block called `content` marks where page-specific content goes. A block called `title` lets each page set its own browser tab title.

Child templates (login, dashboard, deposit, withdraw) start by declaring that they extend `base.html`, then fill in the blocks. Jinja2 merges the child content into the parent layout at render time.

**What `base.html` should contain:**
- The full HTML document skeleton (`<html>`, `<head>`, `<body>`).
- A Bootstrap CDN `<link>` tag in the `<head>` so Bootstrap styles are available on every page.
- A navigation bar using Bootstrap's `navbar` component. Show the app name on the left. If a user is logged in (detectable via the session variable passed from Flask), show a "Logout" link on the right. If not logged in, show nothing (or a "Login" link).
- A Bootstrap container `<div>` that holds: first, the flash messages block, then the `content` block.
- The flash messages block should loop over any messages Flask has flashed and display each one as a Bootstrap `alert` component (green for success, red for danger/error).

---

### 3.2 Login Page (`login.html`)

This page extends `base.html` and fills the `content` block with a centered login form.

**What to include:**
- A Bootstrap `card` component to visually group the form.
- A card header labelled "Customer Login".
- Inside the card body: two Bootstrap `form-group` elements — one for username (a text input), one for password (a password input with `type="password"` so the characters are masked).
- A full-width Bootstrap submit button labelled "Login".
- The form's `action` attribute points to the `/login` URL; the `method` is `POST`.
- No client-side validation logic — the server handles all validation.

---

### 3.3 Dashboard Page (`dashboard.html`)

This is the home screen for logged-in customers.

**What to include:**
- A welcome heading that includes the customer's name, populated from the template variable Flask passes in (e.g., `Hello, {{ customer_name }}`).
- A prominent Bootstrap `card` or `jumbotron`-style panel displaying the current balance, formatted as currency.
- Two Bootstrap buttons or `card` links: one leading to the Deposit page, one to the Withdraw page.
- The logout link is already in the navbar from `base.html`, so no need to repeat it here.

**Logic note:** The balance displayed here is whatever Flask retrieved from the database and passed to this template. The template itself does no calculation — it only renders what it receives.

---

### 3.4 Deposit Page (`deposit.html`)

This page extends `base.html` and shows the deposit form.

**What to include:**
- A Bootstrap `card` with the header "Deposit Funds".
- A single form field: a numeric input labelled "Amount". Set the HTML `type` to `number` and set `min="0.01"` and `step="0.01"` so the browser's own number picker enforces positive decimal values. This is a UX convenience — server-side validation still runs independently.
- A "Deposit" submit button.
- A "Back to Dashboard" link below the button.
- The form `action` points to `/deposit`; method is `POST`.

---

### 3.5 Withdraw Page (`withdraw.html`)

Mirrors the deposit page in structure.

**What to include:**
- A Bootstrap `card` with the header "Withdraw Funds".
- Optionally, display the customer's current balance above the amount field as a helpful reminder of how much is available. Flask can pass this value to the template.
- The same numeric amount input as the deposit form.
- A "Withdraw" submit button.
- A "Back to Dashboard" link.
- Form action points to `/withdraw`; method is `POST`.

---

### 3.6 Bootstrap Layout Principles

Across all pages, apply these Bootstrap conventions:

- Use the **grid system** (`container`, `row`, `col-*`) to centre forms on the page. For login and transaction forms, a `col-md-6 offset-md-3` column gives a pleasant centred card on desktop and stacks full-width on mobile.
- Use **spacing utilities** (`mt-*`, `mb-*`, `p-*`) rather than writing custom CSS for margins and padding.
- Use Bootstrap **colour context classes** on buttons: `btn-primary` for the main action, `btn-secondary` or `btn-outline-secondary` for back/cancel links.
- Use Bootstrap **alert classes** for flash messages: `alert-success` for confirmations, `alert-danger` for errors.

A small `styles.css` in `FRONTEND/static/` can hold any minor overrides (custom colours, font tweaks) without needing a build tool.

---

## 4. Integration Steps

### 4.1 Telling Flask Where to Find Frontend Files

Because the templates and static files live in the `FRONTEND/` folder rather than Flask's default `templates/` and `static/` folders, you must configure Flask explicitly when creating the app instance:

- Pass the path to `FRONTEND/templates/` as the `template_folder` argument.
- Pass the path to `FRONTEND/static/` as the `static_folder` argument.

Use Python's `os.path` utilities to build these paths relative to the location of `app.py` so the paths work correctly regardless of which directory you launch Flask from.

---

### 4.2 Connecting HTML Forms to Flask Routes

An HTML form connects to a Flask route through two attributes:

- `action="/route-path"` — tells the browser which URL to send the form data to.
- `method="POST"` — tells the browser to send the data in the HTTP request body (not in the URL).

When the form is submitted, Flask receives the request and matches it to the route function decorated with `@blueprint.route('/route-path', methods=['POST'])`. Inside that function, `request.form` is a dictionary containing all the field values keyed by their `name` HTML attribute.

**Naming discipline:** The `name` attribute on each form `<input>` must exactly match what the Flask route expects when it reads from `request.form`. Decide on your field names (e.g., `"username"`, `"password"`, `"amount"`) and use them consistently in both the HTML and Python.

---

### 4.3 Connecting Flask to SQLite

The connection is established through the `db.py` helper described in Section 2.2. The integration works as follows:

1. When a Flask route function needs to read or write data, it calls `get_db()` (your connection helper) to obtain the current request's database connection.
2. It uses that connection to create a cursor and execute SQL statements.
3. For reads, it fetches the result rows and converts them into Python dictionaries or values.
4. For writes (INSERT, UPDATE), it commits the transaction so the changes are persisted to the `.db` file.
5. When the request ends, Flask's teardown hook closes the connection automatically.

**Row factory:** Configure the SQLite connection to return rows as dictionary-like objects (using `sqlite3.Row`). This lets you access columns by name (e.g., `row['balance']`) rather than by position (e.g., `row[0]`), making the code far more readable.

---

### 4.4 Passing Data from Flask to Templates

Flask's `render_template()` function accepts keyword arguments. Whatever keyword arguments you pass become variables available inside the Jinja2 template.

For example, when rendering the dashboard, pass the customer's name and balance as keyword arguments. Inside `dashboard.html`, reference them using Jinja2's `{{ variable_name }}` syntax.

For flash messages, use Flask's `flash()` function (called inside the route, before the redirect) and `get_flashed_messages()` (called inside the template, inside the flash messages block in `base.html`). Flask manages the storage and retrieval of these messages across the redirect automatically.

---

### 4.5 Blueprint Registration

After writing `auth.py` and `account.py` as Blueprints, register them in `app.py`. Registration tells Flask to include all the routes defined in those files. You can optionally assign a URL prefix (e.g., all account routes under `/account/...`), but for a small app like this, registering without a prefix is fine and keeps URLs short.

---

## 5. Validation Rules

Validation runs on the **server side** inside Flask route functions, before any database operation is attempted. Client-side HTML attributes (`min`, `required`, `type="number"`) are a UX enhancement only — they can be bypassed by anyone who crafts a raw HTTP request.

---

### 5.1 Login Validation

| Rule | What to check | Response on failure |
|---|---|---|
| Username not empty | `request.form['username']` must not be blank or whitespace-only | Re-render login page with error "Please enter your username" |
| Password not empty | `request.form['password']` must not be blank | Re-render login page with error "Please enter your password" |
| Credentials match | Query DB for username; verify password hash | Re-render login page with generic error "Invalid username or password" |

**Important:** Always use the same generic error message for both "username not found" and "wrong password". Separate messages would allow an attacker to enumerate valid usernames.

---

### 5.2 Balance Validation

Balance validation applies before any withdraw operation.

| Rule | What to check | Response on failure |
|---|---|---|
| Sufficient funds | `submitted_amount <= current_balance` | Re-render withdraw page with error "Insufficient funds. Your balance is £X." |

This check must happen **after** reading the current balance from the database and **before** issuing the UPDATE statement. Always read the balance fresh from the database rather than trusting any value passed in from the form or stored in the session — database is the single source of truth.

---

### 5.3 Deposit and Withdraw Amount Checks

These rules apply to both deposit and withdraw submissions.

| Rule | What to check | Response on failure |
|---|---|---|
| Amount present | The `amount` field must not be blank | Re-render form with error "Please enter an amount" |
| Amount is numeric | Converting the field value to a float must not raise an exception | Re-render form with error "Please enter a valid number" |
| Amount is positive | The converted value must be greater than zero | Re-render form with error "Amount must be greater than zero" |
| Amount has at most 2 decimal places | Round-trip the value to 2 decimal places and verify it matches | Re-render form with error "Amount cannot have more than 2 decimal places" (optional, but good practice for financial apps) |

**Validation order matters:** Check for presence first, then numeric conversion (wrapping in a try/except), then business rules. This way you only reach the business-rule checks when you already know the input is a valid number.

---

## 6. Testing

### 6.1 Unit Tests

Unit tests verify individual functions in isolation, without a running server or real database.

**What to unit test:**

- **Validation logic** — Write a helper function that contains the validation rules (not the Flask route itself). Test that function with edge cases: empty string, zero, negative number, non-numeric string, a value with more than 2 decimal places, and a valid value. Confirm the function returns the right outcome in each case.
- **Password hashing** — Test that hashing a password and then verifying the same password returns True. Test that verifying a different password returns False.
- **Balance calculation** — Write helper functions for "apply deposit" and "apply withdrawal" that take a current balance and an amount and return the new balance. Unit test these with normal cases and edge cases (depositing 0.01, withdrawing exactly the full balance).

Use Python's built-in `unittest` module or the popular `pytest` library. Place test files in a `tests/` folder. Name test files `test_*.py` so the test runner discovers them automatically.

---

### 6.2 Integration Tests

Integration tests verify that multiple components work together correctly — routing, session management, and database interaction.

**How to set up Flask integration tests:**
Flask provides a built-in test client. Configure your app to run in testing mode (which disables error catching so exceptions surface clearly) and point it at a **separate in-memory or temporary SQLite database** so tests never touch real data.

**What to integration test:**

| Scenario | Expected Result |
|---|---|
| GET `/login` when not logged in | Returns 200, renders login page |
| POST `/login` with correct credentials | Returns 302 redirect to `/dashboard`; session contains customer ID |
| POST `/login` with wrong password | Returns 200, renders login page with error message |
| GET `/dashboard` when not logged in | Returns 302 redirect to `/login` |
| GET `/dashboard` when logged in | Returns 200, renders dashboard with customer name and balance |
| POST `/deposit` with valid amount | Balance increases; returns 302 redirect to dashboard |
| POST `/deposit` with zero amount | Returns 200, renders deposit page with validation error |
| POST `/withdraw` within balance | Balance decreases; returns 302 redirect to dashboard |
| POST `/withdraw` exceeding balance | Returns 200, renders withdraw page with "Insufficient funds" error |
| GET `/logout` when logged in | Session cleared; returns 302 redirect to login |

---

### 6.3 Manual Testing Checklist

Run through this checklist in your browser before considering any phase complete.

#### Authentication Flow
- [ ] Navigate to `/` or `/dashboard` without being logged in — confirm you are redirected to login.
- [ ] Submit the login form with both fields empty — confirm an error appears.
- [ ] Submit with a valid username but wrong password — confirm the generic error appears.
- [ ] Submit with correct credentials — confirm redirect to dashboard and your name appears.
- [ ] Click Logout — confirm you are redirected to login and cannot navigate back to the dashboard by pressing the browser back button (the session should be gone).

#### Dashboard
- [ ] After login, confirm your name is displayed.
- [ ] Confirm the balance shown matches what is in the seed data (or the result of prior transactions in this session).
- [ ] Confirm the Deposit and Withdraw buttons are present and navigate correctly.

#### Deposit
- [ ] Submit the deposit form with no amount — confirm validation error.
- [ ] Submit with a negative number — confirm validation error.
- [ ] Submit with a valid amount (e.g., 100.00) — confirm the success message appears and the dashboard balance has increased by exactly that amount.
- [ ] Perform two consecutive deposits — confirm each one adds to the balance correctly.

#### Withdraw
- [ ] Submit the withdraw form with no amount — confirm validation error.
- [ ] Submit with an amount greater than the current balance — confirm "Insufficient funds" error.
- [ ] Submit with a valid amount within the balance — confirm success message and reduced balance on dashboard.
- [ ] Withdraw the exact remaining balance — confirm balance reaches zero (or whatever the minimum is) without error.

#### Cross-Page Consistency
- [ ] Navigate directly to `/deposit` and `/withdraw` without logging in — confirm redirect to login.
- [ ] Manually type a non-existent URL — confirm a 404 page (not a Python traceback).

---

## 7. Deployment

### 7.1 Running the Application Locally

**Step-by-step to start the app:**

1. Open a terminal and navigate to the project root.
2. Activate the virtual environment.
3. Navigate into the `BACKEND/` directory (or set your working directory appropriately so Flask can locate `app.py`).
4. If this is the first run, execute `seed.py` to populate the database with a test customer. You only need to do this once — running it again on an existing database may insert duplicate records unless the script checks first.
5. Set the `FLASK_APP` environment variable to point at `app.py`. On Windows, use `set`; on macOS/Linux, use `export`.
6. Optionally, set `FLASK_ENV=development` to enable Flask's debug mode. In debug mode, Flask auto-reloads when you save a file and displays detailed error pages. **Never use debug mode in production.**
7. Run `flask run`. Flask will start a development server on `http://127.0.0.1:5000` by default.
8. Open your browser and navigate to `http://127.0.0.1:5000/login`.

---

### 7.2 Development vs Production Mode

| Concern | Development | Production |
|---|---|---|
| Debug mode | Enabled — shows tracebacks, auto-reloads | Disabled — shows friendly error pages |
| Secret key | Can use a simple string for convenience | Must be a long, random, externally injected secret (environment variable) |
| Server | Flask's built-in development server | A production WSGI server (e.g., Gunicorn, Waitress) |
| Database | SQLite file in the project folder | SQLite is acceptable for low traffic; migrate to PostgreSQL for anything serious |
| HTTPS | Not needed locally | Required in production to protect session cookies and form data in transit |

---

### 7.3 Production Considerations

This section describes *what to think about*, not *how to deploy to a specific platform*.

**Use a production WSGI server.**
Flask's built-in server is single-threaded and not designed to handle concurrent requests safely. For any real-world use, wrap the Flask app with a WSGI server like Gunicorn (Linux/macOS) or Waitress (Windows). The WSGI server handles the network layer; your Flask app handles the logic.

**Externalise the secret key.**
Never hardcode the Flask secret key in your source code. Instead, read it from an environment variable at startup. On the production server, set that environment variable outside the codebase. This prevents the key from leaking via version control.

**Enable HTTPS.**
Session cookies must be transmitted over HTTPS to prevent session hijacking. Use a reverse proxy (Nginx, Caddy) in front of your WSGI server to terminate TLS. Many cloud platforms handle this automatically.

**Protect the database file.**
The SQLite `.db` file contains customer credentials and financial data. Ensure the file system permissions allow only the application process to read it. Do not expose the file via any public URL.

**Disable debug mode.**
Set `FLASK_ENV=production` and ensure `app.run(debug=False)` in production. Debug mode exposes an interactive Python console in the browser, which is a critical security vulnerability.

**Log errors.**
Configure Flask's logging so that unhandled exceptions are written to a log file or sent to a monitoring service. In production, you will not be watching the terminal — logs are the only way to know something went wrong.

**Consider session security flags.**
Set the `SESSION_COOKIE_HTTPONLY` configuration flag to `True` (Flask's default) so JavaScript cannot read the session cookie. Set `SESSION_COOKIE_SECURE` to `True` when running over HTTPS to prevent the cookie from being sent over plain HTTP.

---

*End of Step-by-Step Implementation Guide*
