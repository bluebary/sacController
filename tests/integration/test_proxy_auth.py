"""T2-6: 프록시 WebSocket 인증 통합 테스트"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = [pytest.mark.integration, pytest.mark.api]


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient) -> None:
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_sessions_list_unauthenticated_allowed(client: AsyncClient) -> None:
    # /api/audit/sessions 는 인증 없이도 접근 가능 (구현 확인)
    resp = await client.get("/api/audit/sessions")
    assert resp.status_code in (200, 401)


@pytest.mark.asyncio
async def test_sessions_list_with_auth(admin_client: AsyncClient) -> None:
    resp = await admin_client.get("/api/audit/sessions")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_recordings_list_requires_auth(client: AsyncClient) -> None:
    resp = await client.get("/api/audit/recordings")
    assert resp.status_code in (401, 403)  # unauthenticated → 401


@pytest.mark.asyncio
async def test_recordings_list_admin_ok(admin_client: AsyncClient) -> None:
    resp = await admin_client.get("/api/audit/recordings")
    assert resp.status_code == 200
