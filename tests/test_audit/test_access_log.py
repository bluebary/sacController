import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

pytestmark = pytest.mark.unit

from sac.audit.service import _write_access_log


@pytest.mark.asyncio
async def test_write_access_log_success() -> None:
    mock_db = AsyncMock()
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.__aenter__ = AsyncMock(return_value=mock_db)
    mock_db.__aexit__ = AsyncMock(return_value=False)

    with patch("sac.audit.service.async_session", return_value=mock_db):
        await _write_access_log(
            user_id=uuid.uuid4(),
            server_id=uuid.uuid4(),
            action="session_start",
            result="success",
            detail="SSH",
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
        )

    mock_db.add.assert_called_once()
    mock_db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_write_access_log_no_user() -> None:
    mock_db = AsyncMock()
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.__aenter__ = AsyncMock(return_value=mock_db)
    mock_db.__aexit__ = AsyncMock(return_value=False)

    with patch("sac.audit.service.async_session", return_value=mock_db):
        await _write_access_log(
            user_id=None,
            server_id=None,
            action="auth:login",
            result="failure",
            detail=None,
            ip_address="10.0.0.1",
            user_agent=None,
        )

    mock_db.add.assert_called_once()
    added = mock_db.add.call_args[0][0]
    assert added.user_id is None
    assert added.action == "auth:login"
    assert added.result == "failure"
