"""T3-7: 알림 시스템 통합 테스트"""
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = [pytest.mark.integration]


@pytest.mark.asyncio
async def test_create_alert_rule_email(admin_client: AsyncClient) -> None:
    resp = await admin_client.post("/api/alerts/rules", json={
        "event_type": "policy_violation",
        "channel": "email",
        "target": "admin@test.example",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["event_type"] == "policy_violation"
    assert data["channel"] == "email"


@pytest.mark.asyncio
async def test_create_alert_rule_webhook(admin_client: AsyncClient) -> None:
    resp = await admin_client.post("/api/alerts/rules", json={
        "event_type": "login_failure_threshold",
        "channel": "webhook",
        "target": "https://hooks.example.com/sac",
    })
    assert resp.status_code == 201


@pytest.mark.asyncio
async def test_create_alert_rule_invalid_event(admin_client: AsyncClient) -> None:
    resp = await admin_client.post("/api/alerts/rules", json={
        "event_type": "nonexistent_event",
        "channel": "email",
        "target": "admin@test.example",
    })
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_create_alert_rule_invalid_channel(admin_client: AsyncClient) -> None:
    resp = await admin_client.post("/api/alerts/rules", json={
        "event_type": "policy_violation",
        "channel": "slack",
        "target": "admin@test.example",
    })
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_list_alert_rules(admin_client: AsyncClient) -> None:
    await admin_client.post("/api/alerts/rules", json={
        "event_type": "command_blocked",
        "channel": "email",
        "target": "sec@test.example",
    })
    resp = await admin_client.get("/api/alerts/rules")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_delete_alert_rule(admin_client: AsyncClient) -> None:
    create = await admin_client.post("/api/alerts/rules", json={
        "event_type": "integrity_violation",
        "channel": "webhook",
        "target": "https://example.com/webhook",
    })
    rule_id = create.json()["id"]
    resp = await admin_client.delete(f"/api/alerts/rules/{rule_id}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_list_alert_history_empty(admin_client: AsyncClient) -> None:
    resp = await admin_client.get("/api/alerts/history")
    assert resp.status_code == 200
    data = resp.json()
    assert "total" in data
    assert "items" in data


@pytest.mark.asyncio
async def test_alert_rules_requires_admin(auth_client: AsyncClient) -> None:
    resp = await auth_client.get("/api/alerts/rules")
    assert resp.status_code == 403
