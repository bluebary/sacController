"""T5: 권한 상승 시도 보안 테스트"""
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = [pytest.mark.security]


@pytest.mark.asyncio
async def test_viewer_cannot_create_user(auth_client: AsyncClient) -> None:
    resp = await auth_client.post("/api/auth/register", json={
        "username": "attacker",
        "email": "attacker@evil.com",
        "password": "TestP@ss1!",
    })
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_viewer_cannot_create_role(auth_client: AsyncClient) -> None:
    resp = await auth_client.post("/api/rbac/roles", json={"name": "hacker_role"})
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_viewer_cannot_assign_own_role(auth_client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_role

    admin_role = await make_role(db_session, name="admin_to_steal")
    await db_session.commit()

    resp = await auth_client.put(f"/api/rbac/roles/{admin_role.id}/permissions", json={"permission_ids": []})
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_viewer_cannot_access_audit_reports(auth_client: AsyncClient) -> None:
    resp = await auth_client.get("/api/audit/reports")
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_viewer_cannot_access_vault(auth_client: AsyncClient) -> None:
    resp = await auth_client.get("/api/vault/secrets")
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_viewer_cannot_access_recordings(auth_client: AsyncClient) -> None:
    resp = await auth_client.get("/api/audit/recordings")
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_viewer_cannot_approve_escalation(auth_client: AsyncClient) -> None:
    resp = await auth_client.post(f"/api/escalations/{uuid.uuid4()}/approve", json={})
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_viewer_cannot_create_command_filter(auth_client: AsyncClient) -> None:
    resp = await auth_client.post("/api/policies/command-filters", json={
        "pattern": r"rm\s+-rf",
        "filter_type": "blacklist",
        "action": "block",
    })
    assert resp.status_code == 403
