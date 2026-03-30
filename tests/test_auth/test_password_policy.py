import pytest

pytestmark = pytest.mark.unit
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

from sac.auth.password_policy import (
    MAX_AGE_DAYS,
    check_account_lockout,
    check_password_expiry,
    validate_password_complexity,
)


def make_user(**kwargs: object) -> MagicMock:
    user = MagicMock()
    user.failed_login_attempts = 0
    user.locked_until = None
    user.password_changed_at = None
    for k, v in kwargs.items():
        setattr(user, k, v)
    return user


def test_validate_password_complexity_valid() -> None:
    assert validate_password_complexity("SecureP@ss1") == []


def test_validate_password_complexity_too_short() -> None:
    errors = validate_password_complexity("Ab1!")
    assert any("8 characters" in e for e in errors)


def test_validate_password_complexity_no_uppercase() -> None:
    errors = validate_password_complexity("securepass1!")
    assert any("uppercase" in e for e in errors)


def test_validate_password_complexity_no_digit() -> None:
    errors = validate_password_complexity("SecurePass!")
    assert any("digit" in e for e in errors)


def test_validate_password_complexity_no_special() -> None:
    errors = validate_password_complexity("SecurePass1")
    assert any("special" in e for e in errors)


def test_check_password_expiry_no_change_date() -> None:
    user = make_user(password_changed_at=None)
    assert check_password_expiry(user) is True


def test_check_password_expiry_recent() -> None:
    user = make_user(password_changed_at=datetime.now(timezone.utc) - timedelta(days=10))
    assert check_password_expiry(user) is False


def test_check_password_expiry_expired() -> None:
    user = make_user(password_changed_at=datetime.now(timezone.utc) - timedelta(days=MAX_AGE_DAYS + 1))
    assert check_password_expiry(user) is True


def test_check_account_lockout_not_locked() -> None:
    user = make_user(locked_until=None)
    assert check_account_lockout(user) is False


def test_check_account_lockout_locked() -> None:
    user = make_user(locked_until=datetime.now(timezone.utc) + timedelta(minutes=15))
    assert check_account_lockout(user) is True


def test_check_account_lockout_expired() -> None:
    user = make_user(locked_until=datetime.now(timezone.utc) - timedelta(minutes=1))
    assert check_account_lockout(user) is False
