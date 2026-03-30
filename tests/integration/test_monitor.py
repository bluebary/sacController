"""T3-4: 실시간 세션 모니터링 통합 테스트

monitor_router 는 prefix="/ws" 로 등록되어 있으므로
실제 경로: /ws/api/sessions/{session_id}
"""
import pytest
from httpx import AsyncClient

pytestmark = [pytest.mark.integration]

_SESSION_URL = "/ws/api/sessions"


@pytest.mark.asyncio
async def test_delete_nonexistent_session(admin_client: AsyncClient) -> None:
    import uuid
    resp = await admin_client.delete(f"{_SESSION_URL}/{uuid.uuid4()}")
    assert resp.status_code in (404, 204)


@pytest.mark.asyncio
async def test_delete_session_requires_admin(auth_client: AsyncClient) -> None:
    resp = await auth_client.delete(f"{_SESSION_URL}/some-session-id")
    assert resp.status_code == 403
