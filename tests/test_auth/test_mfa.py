import uuid
from unittest.mock import AsyncMock, patch

import pytest

pytestmark = pytest.mark.unit

from sac.auth.mfa import (
    generate_email_code,
    generate_qr_uri,
    generate_recovery_codes,
    generate_totp_secret,
    verify_totp,
)


def test_generate_totp_secret() -> None:
    secret = generate_totp_secret()
    assert len(secret) == 32
    assert secret.isalpha() or secret.isalnum()


def test_generate_qr_uri() -> None:
    secret = generate_totp_secret()
    uri = generate_qr_uri(secret, "testuser")
    assert uri.startswith("otpauth://totp/")
    assert "testuser" in uri


def test_verify_totp_valid() -> None:
    import pyotp
    secret = generate_totp_secret()
    totp = pyotp.TOTP(secret)
    code = totp.now()
    assert verify_totp(secret, code) is True


def test_verify_totp_invalid() -> None:
    secret = generate_totp_secret()
    assert verify_totp(secret, "000000") is False


def test_generate_recovery_codes() -> None:
    codes = generate_recovery_codes(5)
    assert len(codes) == 5
    for code in codes:
        assert "-" in code


def test_generate_email_code() -> None:
    code = generate_email_code()
    assert len(code) == 6
    assert code.isdigit()


@pytest.mark.asyncio
async def test_store_and_verify_email_code() -> None:
    from sac.auth.mfa import store_email_code, verify_email_code

    user_id = uuid.uuid4()
    code = "123456"

    mock_redis = AsyncMock()
    mock_redis.get = AsyncMock(return_value=code)
    mock_redis.delete = AsyncMock()

    with patch("sac.auth.mfa.get_redis", return_value=mock_redis):
        mock_redis.setex = AsyncMock()
        await store_email_code(user_id, code)
        result = await verify_email_code(user_id, code)

    assert result is True


@pytest.mark.asyncio
async def test_verify_email_code_wrong() -> None:
    from sac.auth.mfa import verify_email_code

    user_id = uuid.uuid4()
    mock_redis = AsyncMock()
    mock_redis.get = AsyncMock(return_value="999999")

    with patch("sac.auth.mfa.get_redis", return_value=mock_redis):
        result = await verify_email_code(user_id, "000000")

    assert result is False
