"""Unit tests for amount validation and password hashing."""

import sys
import os

# Allow direct import of account.py from BACKEND/
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'BACKEND'))

import pytest
from werkzeug.security import check_password_hash, generate_password_hash

from account import validate_amount


class TestValidateAmount:
    """Unit tests for the validate_amount helper."""

    def test_empty_string_fails(self):
        ok, msg = validate_amount('')
        assert ok is False
        assert 'enter an amount' in msg.lower()

    def test_whitespace_only_fails(self):
        ok, msg = validate_amount('   ')
        assert ok is False

    def test_non_numeric_fails(self):
        ok, msg = validate_amount('abc')
        assert ok is False
        assert 'valid number' in msg.lower()

    def test_zero_fails(self):
        ok, msg = validate_amount('0')
        assert ok is False
        assert 'greater than zero' in msg.lower()

    def test_negative_fails(self):
        ok, msg = validate_amount('-5')
        assert ok is False
        assert 'greater than zero' in msg.lower()

    def test_too_many_decimals_fails(self):
        ok, msg = validate_amount('10.001')
        assert ok is False
        assert 'decimal' in msg.lower()

    def test_valid_integer_string(self):
        ok, amount = validate_amount('100')
        assert ok is True
        assert amount == 100.0

    def test_valid_two_decimal_places(self):
        ok, amount = validate_amount('50.00')
        assert ok is True
        assert amount == 50.0

    def test_valid_one_decimal_place(self):
        ok, amount = validate_amount('9.5')
        assert ok is True
        assert amount == 9.5

    def test_minimum_valid_amount(self):
        ok, amount = validate_amount('0.01')
        assert ok is True
        assert amount == pytest.approx(0.01)


class TestPasswordHashing:
    """Unit tests for Werkzeug password hashing."""

    def test_correct_password_verifies(self):
        hashed = generate_password_hash('mypassword')
        assert check_password_hash(hashed, 'mypassword') is True

    def test_wrong_password_fails(self):
        hashed = generate_password_hash('mypassword')
        assert check_password_hash(hashed, 'wrongpassword') is False

    def test_empty_password_fails(self):
        hashed = generate_password_hash('mypassword')
        assert check_password_hash(hashed, '') is False
