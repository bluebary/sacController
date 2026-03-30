"""T2-3: RBAC API 통합 테스트"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = [pytest.mark.integration, pytest.mark.api]


@pytest.mark.asyncio
async def test_create_role(admin_client: AsyncClient) -> None:
    resp = await admin_client.post("/api/rbac/roles", json={"name": "test_operator", "description": "Operator"})
    assert resp.status_code == 201
    assert resp.json()["name"] == "test_operator"


@pytest.mark.asyncio
async def test_list_roles(admin_client: AsyncClient) -> None:
    await admin_client.post("/api/rbac/roles", json={"name": "list_role_test"})
    resp = await admin_client.get("/api/rbac/roles")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_delete_role(admin_client: AsyncClient) -> None:
    create = await admin_client.post("/api/rbac/roles", json={"name": "del_role_test"})
    role_id = create.json()["id"]
    resp = await admin_client.delete(f"/api/rbac/roles/{role_id}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_delete_nonexistent_role(admin_client: AsyncClient) -> None:
    import uuid
    resp = await admin_client.delete(f"/api/rbac/roles/{uuid.uuid4()}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_create_permission(admin_client: AsyncClient) -> None:
    resp = await admin_client.post("/api/rbac/permissions", json={
        "resource_type": "server", "action": "connect",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["resource_type"] == "server"
    assert data["action"] == "connect"


@pytest.mark.asyncio
async def test_list_permissions(admin_client: AsyncClient) -> None:
    resp = await admin_client.get("/api/rbac/permissions")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_assign_role_permissions(admin_client: AsyncClient) -> None:
    role_resp = await admin_client.post("/api/rbac/roles", json={"name": "assign_perm_role"})
    role_id = role_resp.json()["id"]

    perm_resp = await admin_client.post("/api/rbac/permissions", json={"resource_type": "server", "action": "read"})
    perm_id = perm_resp.json()["id"]

    resp = await admin_client.put(f"/api/rbac/roles/{role_id}/permissions", json={"permission_ids": [perm_id]})
    assert resp.status_code == 200
    # RoleResponse doesn't include permissions list — just check 200 returned
    assert resp.json()["id"] == role_id


@pytest.mark.asyncio
async def test_assign_user_roles(admin_client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_role, make_user

    role = await make_role(db_session, name="assign_user_role_test")
    user = await make_user(db_session)
    await db_session.commit()

    resp = await admin_client.put(f"/api/rbac/users/{user.id}/roles", json={"role_ids": [str(role.id)]})
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_non_admin_cannot_create_role(auth_client: AsyncClient) -> None:
    resp = await auth_client.post("/api/rbac/roles", json={"name": "hacker_role"})
    assert resp.status_code == 403
