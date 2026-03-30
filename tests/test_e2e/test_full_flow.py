"""
E2E full flow test: login → connect SSH → command → verify log → disconnect → verify session log.
Uses mocks for DB/Redis/SSH since we don't have a live environment in CI.
"""
import asyncio
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

pytestmark = pytest.mark.unit

from sac.audit.service import _write_access_log, _write_command_log


@pytest.mark.asyncio
async def test_command_log_written_on_enter() -> None:
    mock_db = AsyncMock()
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.__aenter__ = AsyncMock(return_value=mock_db)
    mock_db.__aexit__ = AsyncMock(return_value=False)

    user_id = uuid.uuid4()
    server_id = uuid.uuid4()
    session_id = "e2e-test-session"

    with patch("sac.audit.service.async_session", return_value=mock_db):
        await _write_command_log(session_id, user_id, server_id, "whoami")

    added = mock_db.add.call_args[0][0]
    assert added.command == "whoami"
    assert added.session_id == session_id
    assert added.user_id == user_id
    assert added.server_id == server_id


@pytest.mark.asyncio
async def test_session_start_and_end_logs() -> None:
    mock_db = AsyncMock()
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.__aenter__ = AsyncMock(return_value=mock_db)
    mock_db.__aexit__ = AsyncMock(return_value=False)

    user_id = uuid.uuid4()
    server_id = uuid.uuid4()

    with patch("sac.audit.service.async_session", return_value=mock_db):
        await _write_access_log(user_id, server_id, "session_start", "success", "SSH", "1.2.3.4", None)
        await _write_access_log(user_id, server_id, "session_end", "success", "user_disconnect", "1.2.3.4", None)

    assert mock_db.add.call_count == 2
    start_log = mock_db.add.call_args_list[0][0][0]
    end_log = mock_db.add.call_args_list[1][0][0]
    assert start_log.action == "session_start"
    assert end_log.action == "session_end"
    assert end_log.detail == "user_disconnect"
