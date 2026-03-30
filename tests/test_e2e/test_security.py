"""
Security tests: proxy access control.
"""
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

pytestmark = pytest.mark.unit

from sac.proxy.auth import verify_ws_auth


def _make_websocket(token: str | None = None, host: str = "127.0.0.1") -> MagicMock:
    ws = MagicMock()
    ws.query_params = {"token": token} if token else {}
    ws.client = MagicMock()
    ws.client.host = host
    ws.close = AsyncMock()
    return ws


@pytest.mark.asyncio
async def test_no_token_raises_permission_error() -> None:
    ws = _make_websocket(token=None)
    with pytest.raises(PermissionError, match="No token provided"):
        await verify_ws_auth(ws, uuid.uuid4())


@pytest.mark.asyncio
async def test_invalid_token_raises_permission_error() -> None:
    ws = _make_websocket(token="not.a.valid.jwt")

    with patch("sac.proxy.auth.jwt_module.is_token_blacklisted", new=AsyncMock(return_value=False)):
        with patch("sac.proxy.auth.jwt_module.verify_token", side_effect=ValueError("bad token")):
            with pytest.raises(PermissionError, match="Invalid token"):
                await verify_ws_auth(ws, uuid.uuid4())


@pytest.mark.asyncio
async def test_revoked_token_raises_permission_error() -> None:
    ws = _make_websocket(token="revoked.token.here")

    with patch("sac.proxy.auth.jwt_module.is_token_blacklisted", new=AsyncMock(return_value=True)):
        with pytest.raises(PermissionError, match="Token revoked"):
            await verify_ws_auth(ws, uuid.uuid4())


@pytest.mark.asyncio
async def test_wrong_token_type_raises_permission_error() -> None:
    ws = _make_websocket(token="valid.refresh.token")

    with patch("sac.proxy.auth.jwt_module.is_token_blacklisted", new=AsyncMock(return_value=False)):
        with patch("sac.proxy.auth.jwt_module.verify_token", return_value={"sub": str(uuid.uuid4()), "type": "refresh"}):
            with pytest.raises(PermissionError, match="Invalid token type"):
                await verify_ws_auth(ws, uuid.uuid4())


@pytest.mark.asyncio
async def test_inactive_user_raises_permission_error() -> None:
    ws = _make_websocket(token="valid.token")
    user_id = uuid.uuid4()

    inactive_user = MagicMock()
    inactive_user.id = user_id
    inactive_user.is_active = False
    inactive_user.roles = []

    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = inactive_user
    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.__aenter__ = AsyncMock(return_value=mock_db)
    mock_db.__aexit__ = AsyncMock(return_value=False)

    with patch("sac.proxy.auth.jwt_module.is_token_blacklisted", new=AsyncMock(return_value=False)):
        with patch("sac.proxy.auth.jwt_module.verify_token", return_value={"sub": str(user_id), "type": "access"}):
            with patch("sac.proxy.auth.async_session", return_value=mock_db):
                with pytest.raises(PermissionError, match="User not found or inactive"):
                    await verify_ws_auth(ws, uuid.uuid4())
