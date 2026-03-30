"""T4-2: 승인 워크플로우 통합 테스트"""
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from sac.workflow.models import ApprovalRequest

pytestmark = [pytest.mark.integration]


@pytest.mark.asyncio
@pytest.mark.flaky  # Redis SSH 터널 불안정 시 간헐적 실패 가능
async def test_create_access_approval_request(admin_client: AsyncClient) -> None:
    # admin_client은 로그인된 사용자로 본인 요청 생성
    resp = await admin_client.post("/api/approvals/request", json={
        "request_type": "access",
        "reason": "Need access to production server for deployment",
        "target_resource": "server:prod-01",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "pending"
    assert data["request_type"] == "access"


@pytest.mark.asyncio
async def test_list_pending_approvals(admin_client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_user

    requester = await make_user(db_session)
    await db_session.commit()

    req = ApprovalRequest(
        request_type="access",
        requester_id=requester.id,
        reason="test pending",
        target_resource="server:test",
        status="pending",
    )
    db_session.add(req)
    await db_session.commit()

    resp = await admin_client.get("/api/approvals/pending")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
    pending_ids = [r["id"] for r in resp.json()]
    assert str(req.id) in pending_ids


@pytest.mark.asyncio
async def test_approve_request(admin_client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_user

    requester = await make_user(db_session)
    await db_session.commit()

    req = ApprovalRequest(
        request_type="access",
        requester_id=requester.id,
        reason="approve test",
        target_resource="server:web01",
        status="pending",
    )
    db_session.add(req)
    await db_session.commit()

    resp = await admin_client.post(f"/api/approvals/{req.id}/approve", json={
        "approver_reason": "Approved for maintenance window",
        "duration_minutes": 30,
    })
    assert resp.status_code == 200
    assert resp.json()["status"] == "approved"


@pytest.mark.asyncio
async def test_deny_request(admin_client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_user

    requester = await make_user(db_session)
    await db_session.commit()

    req = ApprovalRequest(
        request_type="escalation",
        requester_id=requester.id,
        reason="deny test",
        target_resource="server:db01",
        status="pending",
    )
    db_session.add(req)
    await db_session.commit()

    resp = await admin_client.post(f"/api/approvals/{req.id}/deny", json={
        "approver_reason": "Not authorized for this server",
    })
    assert resp.status_code == 200
    assert resp.status_code == 200
    assert resp.json()["status"] == "denied"


@pytest.mark.asyncio
async def test_approve_nonexistent_request(admin_client: AsyncClient) -> None:
    resp = await admin_client.post(f"/api/approvals/{uuid.uuid4()}/approve", json={"approver_reason": "n/a"})
    assert resp.status_code in (400, 404)  # ValueError → 400


@pytest.mark.asyncio
async def test_my_requests_list(auth_client: AsyncClient) -> None:
    resp = await auth_client.get("/api/approvals/my")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_non_admin_cannot_approve(auth_client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_user

    requester = await make_user(db_session)
    await db_session.commit()

    req = ApprovalRequest(
        request_type="access",
        requester_id=requester.id,
        reason="viewer approve attempt",
        target_resource="server:x",
        status="pending",
    )
    db_session.add(req)
    await db_session.commit()

    resp = await auth_client.post(f"/api/approvals/{req.id}/approve", json={"approver_reason": ""})
    assert resp.status_code == 403
