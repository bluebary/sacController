"""T2-2: 자산 관리 API 통합 테스트"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = [pytest.mark.integration, pytest.mark.api]

# ServerCreate requires Literal types
_SERVER_BASE = {
    "hostname": "test-server",
    "ip_address": "10.0.0.1",
    "port": 22,
    "os_type": "linux",
    "protocol": "ssh",
}


@pytest.mark.asyncio
async def test_create_server_group(admin_client: AsyncClient) -> None:
    resp = await admin_client.post("/api/assets/server-groups", json={"name": "prod-group"})
    assert resp.status_code == 201
    assert resp.json()["name"] == "prod-group"


@pytest.mark.asyncio
async def test_list_server_groups(admin_client: AsyncClient) -> None:
    await admin_client.post("/api/assets/server-groups", json={"name": "group-a"})
    resp = await admin_client.get("/api/assets/server-groups")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_delete_server_group(admin_client: AsyncClient) -> None:
    create = await admin_client.post("/api/assets/server-groups", json={"name": "temp-group"})
    group_id = create.json()["id"]
    resp = await admin_client.delete(f"/api/assets/server-groups/{group_id}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_create_tag(admin_client: AsyncClient) -> None:
    resp = await admin_client.post("/api/assets/tags", json={"name": "production"})
    assert resp.status_code == 201
    assert resp.json()["name"] == "production"


@pytest.mark.asyncio
async def test_list_tags(admin_client: AsyncClient) -> None:
    await admin_client.post("/api/assets/tags", json={"name": "dev-tag"})
    resp = await admin_client.get("/api/assets/tags")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_create_server(admin_client: AsyncClient) -> None:
    resp = await admin_client.post("/api/assets/servers", json={**_SERVER_BASE, "hostname": "web01"})
    assert resp.status_code == 201
    data = resp.json()
    assert data["hostname"] == "web01"
    assert data["protocol"] == "ssh"


@pytest.mark.asyncio
async def test_list_servers(admin_client: AsyncClient) -> None:
    await admin_client.post("/api/assets/servers", json={**_SERVER_BASE, "hostname": "list-server"})
    resp = await admin_client.get("/api/assets/servers")
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


@pytest.mark.asyncio
async def test_get_server(admin_client: AsyncClient) -> None:
    create = await admin_client.post("/api/assets/servers", json={**_SERVER_BASE, "hostname": "get-server"})
    assert create.status_code == 201
    server_id = create.json()["id"]
    resp = await admin_client.get(f"/api/assets/servers/{server_id}")
    assert resp.status_code == 200
    assert resp.json()["id"] == server_id


@pytest.mark.asyncio
async def test_get_server_not_found(admin_client: AsyncClient) -> None:
    import uuid
    resp = await admin_client.get(f"/api/assets/servers/{uuid.uuid4()}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_update_server(admin_client: AsyncClient) -> None:
    create = await admin_client.post("/api/assets/servers", json={**_SERVER_BASE, "hostname": "update-server"})
    assert create.status_code == 201
    server_id = create.json()["id"]
    resp = await admin_client.put(f"/api/assets/servers/{server_id}", json={
        **_SERVER_BASE, "hostname": "updated-server",
    })
    assert resp.status_code == 200
    assert resp.json()["hostname"] == "updated-server"


@pytest.mark.asyncio
async def test_delete_server(admin_client: AsyncClient) -> None:
    create = await admin_client.post("/api/assets/servers", json={**_SERVER_BASE, "hostname": "del-server"})
    assert create.status_code == 201
    server_id = create.json()["id"]
    resp = await admin_client.delete(f"/api/assets/servers/{server_id}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_create_server_account(admin_client: AsyncClient) -> None:
    create = await admin_client.post("/api/assets/servers", json={**_SERVER_BASE, "hostname": "acc-server"})
    assert create.status_code == 201
    server_id = create.json()["id"]
    # ServerAccountCreate uses "credential" not "encrypted_credential"
    resp = await admin_client.post("/api/assets/server-accounts", json={
        "server_id": server_id,
        "username": "deploy",
        "auth_type": "password",
        "credential": "secret_password",
    })
    assert resp.status_code == 201
    assert resp.json()["username"] == "deploy"


@pytest.mark.asyncio
async def test_viewer_cannot_create_server(auth_client: AsyncClient) -> None:
    resp = await auth_client.post("/api/assets/servers", json={**_SERVER_BASE, "hostname": "viewer-server"})
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_unauthenticated_cannot_list(client: AsyncClient) -> None:
    resp = await client.get("/api/assets/servers")
    assert resp.status_code == 401
