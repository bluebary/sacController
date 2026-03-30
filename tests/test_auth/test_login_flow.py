import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

pytestmark = pytest.mark.unit

from sac.auth.service import authenticate_user, build_token_response


def _make_user(password: str = "TestP@ss1") -> tuple[MagicMock, str]:
    from argon2 import PasswordHasher
    ph = PasswordHasher()
    hashed = ph.hash(password)
    user = MagicMock()
    user.id = uuid.uuid4()
    user.username = "testuser"
    user.email = "test@example.com"
    user.password_hash = hashed
    user.is_active = True
    user.mfa_totp_enabled = False
    user.mfa_email_enabled = False
    user.failed_login_attempts = 0
    user.locked_until = None
    user.roles = []
    return user, password


@pytest.mark.asyncio
async def test_authenticate_user_success() -> None:
    user, password = _make_user()
    mock_db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = user
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()

    result = await authenticate_user(mock_db, user.username, password)
    assert result.username == user.username


@pytest.mark.asyncio
async def test_authenticate_user_wrong_password() -> None:
    user, _ = _make_user()
    mock_db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = user
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()

    with pytest.raises(ValueError, match="Invalid credentials"):
        await authenticate_user(mock_db, user.username, "wrongpassword")


@pytest.mark.asyncio
async def test_authenticate_user_not_found() -> None:
    mock_db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db.execute = AsyncMock(return_value=mock_result)

    with pytest.raises(ValueError, match="Invalid credentials"):
        await authenticate_user(mock_db, "nobody", "pass")


def test_build_token_response() -> None:
    user, _ = _make_user()
    tokens = build_token_response(user)
    assert "access_token" in tokens
    assert "refresh_token" in tokens
    assert tokens["token_type"] == "bearer"
