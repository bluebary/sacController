"""T3-5: SFTP 파일 전송 통합 테스트"""
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = [pytest.mark.integration]


@pytest.mark.asyncio
async def test_sftp_ls_nonexistent_server(admin_client: AsyncClient) -> None:
    resp = await admin_client.get(f"/api/sftp/{uuid.uuid4()}/ls")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_sftp_requires_auth(client: AsyncClient) -> None:
    resp = await client.get(f"/api/sftp/{uuid.uuid4()}/ls")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_sftp_logs_endpoint(admin_client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_server

    server = await make_server(db_session)
    await db_session.commit()

    resp = await admin_client.get(f"/api/sftp/{server.id}/logs")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
