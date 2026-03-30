import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

pytestmark = pytest.mark.unit

from sac.audit.service import _write_command_log


@pytest.mark.asyncio
async def test_write_command_log_success() -> None:
    mock_db = AsyncMock()
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.__aenter__ = AsyncMock(return_value=mock_db)
    mock_db.__aexit__ = AsyncMock(return_value=False)

    with patch("sac.audit.service.async_session", return_value=mock_db):
        await _write_command_log(
            session_id="test-session-123",
            user_id=uuid.uuid4(),
            server_id=uuid.uuid4(),
            command="ls -la",
        )

    mock_db.add.assert_called_once()
    mock_db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_write_command_log_truncates_long_command() -> None:
    mock_db = AsyncMock()
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.__aenter__ = AsyncMock(return_value=mock_db)
    mock_db.__aexit__ = AsyncMock(return_value=False)

    long_cmd = "a" * 5000
    with patch("sac.audit.service.async_session", return_value=mock_db):
        await _write_command_log(
            session_id="s",
            user_id=uuid.uuid4(),
            server_id=uuid.uuid4(),
            command=long_cmd,
        )

    added = mock_db.add.call_args[0][0]
    assert len(added.command) == 4000
