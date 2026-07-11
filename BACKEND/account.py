from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from auth import login_required
from database.db import get_db

account_bp = Blueprint('account', __name__)


# ── Amount validation helper (also used by unit tests) ──────────────────────

def validate_amount(value: str):
    """Validate a monetary amount string.

    Returns ``(True, amount_as_float)`` on success, or
    ``(False, error_message_string)`` on failure.
    """
    if not value or not value.strip():
        return False, 'Please enter an amount.'

    try:
        amount = float(value)
    except ValueError:
        return False, 'Please enter a valid number.'

    if amount <= 0:
        return False, 'Amount must be greater than zero.'

    # Guard against more than 2 decimal places (financial precision)
    if round(amount, 2) != amount:
        return False, 'Amount cannot have more than 2 decimal places.'

    return True, amount


# ── Dashboard ────────────────────────────────────────────────────────────────

@account_bp.route('/dashboard')
@login_required
def dashboard():
    customer_id = session['customer_id']
    db = get_db()
    row = db.execute(
        '''
        SELECT c.full_name, a.balance
          FROM customers c
          JOIN accounts a ON a.customer_id = c.id
         WHERE c.id = ?
        ''',
        (customer_id,),
    ).fetchone()

    return render_template(
        'dashboard.html',
        customer_name=row['full_name'],
        balance=row['balance'],
    )


# ── Deposit ──────────────────────────────────────────────────────────────────

@account_bp.route('/deposit', methods=['GET', 'POST'])
@login_required
def deposit():
    if request.method == 'POST':
        raw = request.form.get('amount', '')
        valid, result = validate_amount(raw)

        if not valid:
            flash(result, 'danger')
            return render_template('deposit.html'), 400

        amount = result
        customer_id = session['customer_id']
        db = get_db()

        account = db.execute(
            'SELECT id, balance FROM accounts WHERE customer_id = ?',
            (customer_id,),
        ).fetchone()

        new_balance = round(account['balance'] + amount, 2)
        db.execute(
            'UPDATE accounts SET balance = ? WHERE id = ?',
            (new_balance, account['id']),
        )
        db.execute(
            'INSERT INTO transactions (account_id, type, amount) VALUES (?, ?, ?)',
            (account['id'], 'deposit', amount),
        )
        db.commit()

        flash(f'Successfully deposited £{amount:.2f}. New balance: £{new_balance:.2f}.', 'success')
        return redirect(url_for('account.dashboard'))

    return render_template('deposit.html')


# ── Withdraw ─────────────────────────────────────────────────────────────────

@account_bp.route('/withdraw', methods=['GET', 'POST'])
@login_required
def withdraw():
    customer_id = session['customer_id']
    db = get_db()

    account = db.execute(
        'SELECT id, balance FROM accounts WHERE customer_id = ?',
        (customer_id,),
    ).fetchone()

    current_balance = account['balance']

    if request.method == 'POST':
        raw = request.form.get('amount', '')

        # Validation check 1: amount field must not be empty
        if not raw or not raw.strip():
            flash('Amount is required', 'danger')
            return render_template('withdraw.html', balance=current_balance), 400

        # Validation check 2: amount must be a positive number
        try:
            amount_value = float(raw)
        except ValueError:
            amount_value = 0
        if amount_value <= 0:
            flash('Amount must be greater than zero', 'danger')
            return render_template('withdraw.html', balance=current_balance), 400

        # Validation check 3: amount must not exceed current balance
        if amount_value > current_balance:
            flash('Insufficient funds', 'danger')
            return render_template('withdraw.html', balance=current_balance), 400

        valid, result = validate_amount(raw)

        if not valid:
            flash(result, 'danger')
            return render_template('withdraw.html', balance=current_balance), 400

        amount = result

        if amount > current_balance:
            flash(
                f'Insufficient funds. Your balance is £{current_balance:.2f}.',
                'danger',
            )
            return render_template('withdraw.html', balance=current_balance), 400

        new_balance = round(current_balance - amount, 2)
        db.execute(
            'UPDATE accounts SET balance = ? WHERE id = ?',
            (new_balance, account['id']),
        )
        db.execute(
            'INSERT INTO transactions (account_id, type, amount) VALUES (?, ?, ?)',
            (account['id'], 'withdrawal', amount),
        )
        db.commit()

        flash(f'Successfully withdrew £{amount:.2f}. New balance: £{new_balance:.2f}.', 'success')
        return redirect(url_for('account.dashboard'))

    return render_template('withdraw.html', balance=current_balance)