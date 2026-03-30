import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

pytestmark = pytest.mark.unit

from sac.assets.service import get_server


@pytest.mark.asyncio
async def test_get_server_not_found() -> None:
    mock_db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db.execute = AsyncMock(return_value=mock_result)

    result = await get_server(mock_db, uuid.uuid4())
    assert result is None


@pytest.mark.asyncio
async def test_get_server_found() -> None:
    server = MagicMock()
    server.id = uuid.uuid4()
    server.hostname = "web01"

    mock_db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = server
    mock_db.execute = AsyncMock(return_value=mock_result)

    result = await get_server(mock_db, server.id)
    assert result is not None
    assert result.hostname == "web01"
