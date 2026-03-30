import uuid

import pytest

pytestmark = pytest.mark.unit

from sac.auth.jwt import (
    create_access_token,
    create_refresh_token,
    verify_token,
)


def test_create_and_verify_access_token() -> None:
    user_id = uuid.uuid4()
    token = create_access_token(user_id, ["admin"])
    payload = verify_token(token)
    assert payload["sub"] == str(user_id)
    assert payload["type"] == "access"
    assert "admin" in payload["roles"]


def test_create_and_verify_refresh_token() -> None:
    user_id = uuid.uuid4()
    token = create_refresh_token(user_id)
    payload = verify_token(token)
    assert payload["sub"] == str(user_id)
    assert payload["type"] == "refresh"


def test_verify_invalid_token_raises() -> None:
    with pytest.raises(ValueError):
        verify_token("not.a.valid.token")


def test_token_has_jti() -> None:
    user_id = uuid.uuid4()
    token = create_access_token(user_id, [])
    payload = verify_token(token)
    assert "jti" in payload
    assert payload["jti"]
