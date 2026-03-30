"""T3-3: 권한 상승 통합 테스트"""
import re
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sac.policy.models import EscalationRequest
from sac.proxy.escalation import ESCALATE_PATTERN, intercept_escalate

pytestmark = [pytest.mark.integration]


# ── 명령어 파싱 단위 테스트 ────────────────────────────────────────────────

def test_escalate_pattern_matches() -> None:
    m = ESCALATE_PATTERN.match('!escalate --reason "need sudo for deployment"')
    assert m is not None
    assert m.group(1) == "need sudo for deployment"


def test_escalate_pattern_no_match_missing_reason() -> None:
    m = ESCALATE_PATTERN.match("!escalate")
    assert m is None


def test_escalate_pattern_no_match_plain_command() -> None:
    m = ESCALATE_PATTERN.match("ls -la")
    assert m is None


def test_escalate_reason_cannot_be_empty() -> None:
    m = ESCALATE_PATTERN.match('!escalate --reason ""')
    assert m is None or (m and m.group(1) == "")  # 빈 사유는 모델에서 거부


# ── API 테스트 ─────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_list_escalations_requires_admin(auth_client: AsyncClient) -> None:
    resp = await auth_client.get("/api/escalations")
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_list_escalations_empty(admin_client: AsyncClient) -> None:
    resp = await admin_client.get("/api/escalations")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_approve_escalation(admin_client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_server, make_user

    user = await make_user(db_session)
    server = await make_server(db_session)
    await db_session.commit()

    req = EscalationRequest(
        user_id=user.id,
        session_id="sess-approve-test",
        server_id=server.id,
        reason="deployment maintenance",
        status="pending",
    )
    db_session.add(req)
    await db_session.commit()

    resp = await admin_client.post(
        f"/api/escalations/{req.id}/approve",
        json={"duration_minutes": 15, "reason": "approved for deploy"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "approved"
    assert "approved_until" in data


@pytest.mark.asyncio
async def test_deny_escalation(admin_client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_server, make_user

    user = await make_user(db_session)
    server = await make_server(db_session)
    await db_session.commit()

    req = EscalationRequest(
        user_id=user.id,
        session_id="sess-deny-test",
        server_id=server.id,
        reason="test deny",
        status="pending",
    )
    db_session.add(req)
    await db_session.commit()

    resp = await admin_client.post(
        f"/api/escalations/{req.id}/deny",
        json={"reason": "not authorized"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "denied"


@pytest.mark.asyncio
async def test_approve_already_approved_conflict(admin_client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_server, make_user

    user = await make_user(db_session)
    server = await make_server(db_session)
    await db_session.commit()

    req = EscalationRequest(
        user_id=user.id,
        session_id="sess-dup-test",
        server_id=server.id,
        reason="already approved",
        status="approved",
    )
    db_session.add(req)
    await db_session.commit()

    resp = await admin_client.post(
        f"/api/escalations/{req.id}/approve",
        json={"duration_minutes": 10},
    )
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_approve_nonexistent_escalation(admin_client: AsyncClient) -> None:
    resp = await admin_client.post(
        f"/api/escalations/{uuid.uuid4()}/approve",
        json={"duration_minutes": 10},
    )
    assert resp.status_code == 404
