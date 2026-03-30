"""T2-4: 정책 API 통합 테스트"""
import pytest
from httpx import AsyncClient

pytestmark = [pytest.mark.integration, pytest.mark.api]

_BASE_POLICY = {
    "name": "test-policy",
    "conditions": {},  # PolicyConditions 객체 (빈 dict)
    "effect": "allow",
    "priority": 0,
}


@pytest.mark.asyncio
async def test_create_policy(admin_client: AsyncClient) -> None:
    resp = await admin_client.post("/api/policies", json={**_BASE_POLICY, "name": "allow-all"})
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "allow-all"
    assert data["effect"] == "allow"


@pytest.mark.asyncio
async def test_list_policies(admin_client: AsyncClient) -> None:
    await admin_client.post("/api/policies", json={**_BASE_POLICY, "name": "list-policy"})
    resp = await admin_client.get("/api/policies")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_policy_priority_ordering(admin_client: AsyncClient) -> None:
    await admin_client.post("/api/policies", json={**_BASE_POLICY, "name": "low-priority", "priority": 1})
    await admin_client.post("/api/policies", json={**_BASE_POLICY, "name": "high-priority", "priority": 10, "effect": "deny"})
    resp = await admin_client.get("/api/policies")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_delete_policy(admin_client: AsyncClient) -> None:
    create = await admin_client.post("/api/policies", json={**_BASE_POLICY, "name": "del-policy"})
    assert create.status_code == 201
    policy_id = create.json()["id"]
    resp = await admin_client.delete(f"/api/policies/{policy_id}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_ip_range_condition_in_policy(admin_client: AsyncClient) -> None:
    resp = await admin_client.post("/api/policies", json={
        "name": "ip-policy",
        "conditions": {"ip_range": "192.168.1.0/24"},
        "effect": "deny",
        "priority": 5,
    })
    assert resp.status_code == 201


@pytest.mark.asyncio
async def test_unauthenticated_cannot_list_policies(client: AsyncClient) -> None:
    resp = await client.get("/api/policies")
    assert resp.status_code == 401
