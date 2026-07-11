# Banking Web Application — Implementation Plan

> **Planning Level Document** — No schema, SQL, API contracts, or code-level detail included.

---

## 1. Solution Overview

### Objective
Build a simple, browser-based Banking Web Application that allows customers to securely log in, view their account balance, deposit funds, withdraw funds, and log out — served by a lightweight Python Flask backend persisting data in SQLite.

### Scope

| In Scope | Out of Scope |
|---|---|
| Customer login / logout | Admin portal |
| View account balance | Multi-currency support |
| Deposit funds | Third-party payment integration |
| Withdraw funds | Mobile/native applications |
| Session management | Email / SMS notifications |

### Users
- **Customer** — An individual account holder who authenticates and manages their own account balance through the browser.

### Functional Requirements

| ID | Requirement |
|---|---|
| FR-01 | A customer must be able to log in with a username and password. |
| FR-02 | An authenticated customer must see a personalised dashboard. |
| FR-03 | A customer must be able to view their current account balance. |
| FR-04 | A customer must be able to deposit a positive monetary amount. |
| FR-05 | A customer must be able to withdraw a positive monetary amount up to their available balance. |
| FR-06 | A customer must be able to log out and have their session terminated. |

### Non-Functional Requirements

| ID | Requirement |
|---|---|
| NFR-01 | Passwords must not be stored in plain text (hashed at rest). |
| NFR-02 | All balance-modifying operations must be guarded by server-side session checks. |
| NFR-03 | The UI must be responsive and usable on modern desktop browsers. |
| NFR-04 | The application must be runnable locally without external services. |

### Assumptions
- A single customer role exists; no admin or staff roles are needed at this stage.
- Each customer has exactly one account (one balance).
- SQLite is sufficient for local/demo workloads; no production scaling is required.
- Bootstrap CDN may be used for styling; no custom build tooling is required.
- Seed data (at least one test customer) will be loaded via a startup script.

---

## 2. High-Level Architecture

### Architecture Diagram

```
┌──────────────────────────────────────────────────────┐
│                     BROWSER                          │
│  ┌────────────────────────────────────────────────┐  │
│  │         FRONTEND  (FRONTEND/)                  │  │
│  │   HTML pages + Bootstrap CSS/JS components     │  │
│  │   Login · Dashboard · Deposit · Withdraw       │  │
│  └───────────────────┬────────────────────────────┘  │
└──────────────────────│───────────────────────────────┘
                       │  HTTP Request / Response
                       ▼
┌──────────────────────────────────────────────────────┐
│                  BACKEND  (BACKEND/)                 │
│   Python Flask Application                           │
│   ┌──────────────┐  ┌───────────────────────────┐   │
│   │  Auth Module │  │  Account / Transaction     │   │
│   │  login/logout│  │  Module  balance/deposit/  │   │
│   │  session mgmt│  │  withdraw                  │   │
│   └──────┬───────┘  └────────────┬──────────────┘   │
│          └───────────┬───────────┘                   │
│                      ▼                               │
│            Flask Route Dispatcher                    │
└──────────────────────┬───────────────────────────────┘
                       │  SQLite queries via ORM / raw SQL
                       ▼
┌──────────────────────────────────────────────────────┐
│               DATABASE  (BACKEND/database/)          │
│   SQLite file  (bank.db)                             │
│   Tables:  customers · accounts · transactions       │
└──────────────────────────────────────────────────────┘
```

### Frontend → Backend → Database Interaction

1. **Frontend** renders HTML pages (served by Flask's template engine or as static files). Bootstrap provides layout and form components.
2. **Backend** (Flask) exposes URL routes that handle form `POST` and `GET` requests. Each route validates the request, enforces session authentication, and delegates to a service/module.
3. **Database** (SQLite) stores customer credentials, account balances, and transaction history. The backend is the only layer that talks to the database.

### Request Lifecycle

```
Browser ──[POST /login]──► Flask Route
                               │
                          Validate form
                               │
                         Query DB: find customer
                               │
                      Verify password hash
                               │
                   Create server-side session
                               │
              ◄──[302 Redirect → /dashboard]── Flask
Browser ──[GET /dashboard]──►  Flask Route
                               │
                      Check session (auth guard)
                               │
                      Query DB: fetch balance
                               │
              ◄──[200 HTML dashboard page]───── Flask
```

---

## 3. Component Design

### Frontend Responsibilities (`FRONTEND/`)
- Render HTML pages for: Login, Dashboard, Deposit, Withdraw.
- Apply Bootstrap layout, grid, forms, buttons, and alert components for a clean, responsive UI.
- Submit user input to the backend via HTML form `POST` requests.
- Display feedback messages (success / error) returned by the backend.
- Contain **no business logic** — all validation and computation happens on the server.

### Backend Responsibilities (`BACKEND/`)
- Serve all HTML templates (via Flask's Jinja2 engine) and static assets.
- Define and expose URL routes for every user-facing action.
- Enforce authentication on every protected route using session checks.
- Implement business rules:
  - Reject withdrawals that exceed the available balance.
  - Reject zero or negative transaction amounts.
  - Hash passwords on registration; verify on login.
- Manage server-side sessions (Flask session / cookie).
- Execute all reads and writes against the SQLite database.

### Database Responsibilities (`BACKEND/database/`)
- Persist customer account data, credentials, balances, and transaction records.
- Act as the single source of truth for all financial state.
- Enforce referential integrity between customers, accounts, and transactions.
- Be entirely managed by the backend — the frontend never accesses the database directly.

---

## 4. Folder Structure

```
banking-workshop/
│
├── FRONTEND/                   # All browser-facing assets
│   ├── templates/              # Jinja2 HTML templates
│   │   ├── base.html           # Shared layout, Bootstrap CDN link, nav
│   │   ├── login.html          # Login form page
│   │   ├── dashboard.html      # Balance display + action links
│   │   ├── deposit.html        # Deposit form page
│   │   └── withdraw.html       # Withdraw form page
│   └── static/                 # Optional custom CSS / JS / images
│       └── styles.css          # Project-specific style overrides
│
├── BACKEND/                    # Python Flask application
│   ├── app.py                  # Flask app entry point; registers all routes
│   ├── auth.py                 # Authentication routes and logic (login/logout)
│   ├── account.py              # Account routes and logic (balance/deposit/withdraw)
│   ├── database/
│   │   ├── db.py               # DB connection helper and initialisation
│   │   └── bank.db             # SQLite database file (auto-created at startup)
│   ├── seed.py                 # One-time script to insert test customer data
│   └── requirements.txt        # Python dependencies (Flask, etc.)
│
├── docs/                       # Reference / supporting documentation
└── IMPLEMENTATION_PLAN.md      # This document
```

### Folder Responsibilities

| Path | Responsibility |
|---|---|
| `FRONTEND/templates/` | HTML pages rendered by Flask's Jinja2 engine |
| `FRONTEND/static/` | Static assets (CSS overrides, images) served directly by Flask |
| `BACKEND/app.py` | App factory / entry point; wires together all modules |
| `BACKEND/auth.py` | Session creation, login validation, logout |
| `BACKEND/account.py` | Balance reads, deposit and withdrawal business rules |
| `BACKEND/database/` | DB connection management and the SQLite file |
| `BACKEND/seed.py` | Development-time data seeding |
| `BACKEND/requirements.txt` | Dependency manifest for `pip install` |

---

## 5. Module Breakdown

### Authentication Module (`auth.py`)
**Purpose:** Control who can enter the application.

| Concern | Detail |
|---|---|
| Login | Accept username + password form submission; verify credentials against the database; create a session on success; redirect to dashboard. |
| Logout | Destroy the active session; redirect to the login page. |
| Auth Guard | A reusable check (decorator or helper) applied to every protected route; redirects unauthenticated users to login. |
| Password Security | Passwords stored as hashed values; plain-text comparison is never performed. |

---

### Dashboard Module (part of `account.py` / `dashboard.html`)
**Purpose:** Provide the customer with a personalised landing page after login.

| Concern | Detail |
|---|---|
| Balance Display | Read the customer's current balance from the database and render it on the page. |
| Navigation | Provide clear links/buttons to Deposit, Withdraw, and Logout. |
| Personalisation | Show the logged-in customer's name. |
| Access Control | Redirect to login if no valid session exists. |

---

### Account Management Module (`account.py`)
**Purpose:** Own all data reads related to the customer's account.

| Concern | Detail |
|---|---|
| Balance Retrieval | Query the database for the current balance associated with the session's customer. |
| Account Lookup | Map a logged-in session to the correct account record. |

---

### Transactions Module (`account.py`)
**Purpose:** Handle all balance-modifying operations.

| Concern | Detail |
|---|---|
| Deposit | Validate that amount > 0; increment balance in the database; record transaction. |
| Withdraw | Validate that amount > 0 and amount ≤ current balance; decrement balance; record transaction. |
| Feedback | Return a success or error message displayed on the frontend after each operation. |
| Atomicity | Ensure balance update and transaction record are written together (single DB operation). |

---

## 6. Implementation Roadmap

### Development Phases

#### Phase 1 — Project Scaffolding
**Goal:** Establish the folder structure, Flask app skeleton, and database connectivity so all subsequent phases have a working foundation.

| Step | Description | Depends On |
|---|---|---|
| 1.1 | Create `FRONTEND/` and `BACKEND/` folder trees | — |
| 1.2 | Initialise Flask app (`app.py`) with a health-check route | 1.1 |
| 1.3 | Set up SQLite connection helper (`db.py`) and database initialisation logic | 1.2 |
| 1.4 | Write `seed.py` to insert at least one test customer and account | 1.3 |
| 1.5 | Create `base.html` with Bootstrap CDN and shared navigation shell | 1.1 |

**Estimated Effort:** Small — infrastructure only, no business logic.
**Exit Criterion:** `flask run` starts without errors; DB file is created; `base.html` renders in browser.

---

#### Phase 2 — Authentication
**Goal:** Implement secure login and logout so protected routes can be built in later phases.

| Step | Description | Depends On |
|---|---|---|
| 2.1 | Build `login.html` form (username, password, submit button) | Phase 1 |
| 2.2 | Implement `POST /login` route: credential lookup + session creation | 2.1 |
| 2.3 | Implement `GET /logout` route: session teardown + redirect | 2.2 |
| 2.4 | Create auth guard helper and apply to all protected routes | 2.3 |

**Estimated Effort:** Small-Medium.
**Exit Criterion:** Login with correct credentials creates a session and redirects; wrong credentials show an error; logout destroys session.

---

#### Phase 3 — Dashboard & Balance View
**Goal:** Give authenticated customers a home page that shows their balance and navigation options.

| Step | Description | Depends On |
|---|---|---|
| 3.1 | Implement `GET /dashboard` route: fetch balance, render template | Phase 2 |
| 3.2 | Build `dashboard.html`: display balance, customer name, action buttons | 3.1 |

**Estimated Effort:** Small.
**Exit Criterion:** Logged-in customer sees their name and balance on `/dashboard`.

---

#### Phase 4 — Deposit & Withdraw
**Goal:** Allow customers to modify their balance through validated form submissions.

| Step | Description | Depends On |
|---|---|---|
| 4.1 | Build `deposit.html` form (amount input, submit) | Phase 3 |
| 4.2 | Implement `POST /deposit` route: validate → update balance → record transaction | 4.1 |
| 4.3 | Build `withdraw.html` form (amount input, submit) | Phase 3 |
| 4.4 | Implement `POST /withdraw` route: validate → update balance → record transaction | 4.3 |
| 4.5 | Surface success / error flash messages on all transaction pages | 4.2, 4.4 |

**Estimated Effort:** Medium.
**Exit Criterion:** Deposit increases balance; withdraw decreases balance; insufficient funds returns an error; both operations update the database correctly.

---

#### Phase 5 — Polish & Validation
**Goal:** Ensure the application is robust, visually consistent, and ready for demonstration.

| Step | Description | Depends On |
|---|---|---|
| 5.1 | Apply consistent Bootstrap styling across all pages using `base.html` | Phase 4 |
| 5.2 | Add server-side input validation (non-empty, numeric, positive) on all forms | Phase 4 |
| 5.3 | Manual end-to-end walkthrough of all user flows | 5.1, 5.2 |

**Estimated Effort:** Small.
**Exit Criterion:** All six features (login, dashboard, balance, deposit, withdraw, logout) work correctly in a browser walkthrough with no unhandled errors.

---

### Dependency Summary

```
Phase 1 (Scaffolding)
    └──► Phase 2 (Authentication)
              └──► Phase 3 (Dashboard)
                        └──► Phase 4 (Transactions)
                                    └──► Phase 5 (Polish)
```

Each phase is a prerequisite for the next; phases within a phase can be parallelised where step dependencies allow.

---

*End of Implementation Plan*
