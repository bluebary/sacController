"""T4-1: SSO 연동 통합 테스트"""
import uuid

import pytest
from httpx import AsyncClient

pytestmark = [pytest.mark.integration, pytest.mark.sso]


@pytest.mark.asyncio
async def test_list_sso_providers_empty(admin_client: AsyncClient) -> None:
    resp = await admin_client.get("/api/auth/sso/providers")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_create_sso_provider_ldap(admin_client: AsyncClient) -> None:
    resp = await admin_client.post("/api/auth/sso/providers", json={
        "name": "Corporate LDAP",
        "provider_type": "ldap",
        "config": {
            "url": "ldap://localhost:10389",
            "bind_dn": "cn=admin,dc=sac-test,dc=local",
            "bind_password": "admin_password",
            "base_dn": "dc=sac-test,dc=local",
            "user_filter": "(uid={username})",
            "group_role_mapping": {"cn=admins,dc=sac-test,dc=local": "admin"},
        },
        "is_active": True,
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["provider_type"] == "ldap"
    assert data["name"] == "Corporate LDAP"


@pytest.mark.asyncio
async def test_create_sso_provider_oidc(admin_client: AsyncClient) -> None:
    resp = await admin_client.post("/api/auth/sso/providers", json={
        "name": "Company OIDC",
        "provider_type": "oidc",
        "config": {
            "client_id": "sac-client",
            "client_secret": "client-secret",
            "discovery_url": "https://idp.example.com/.well-known/openid-configuration",
        },
        "is_active": True,
    })
    assert resp.status_code == 201
    assert resp.json()["provider_type"] == "oidc"


@pytest.mark.asyncio
async def test_delete_sso_provider(admin_client: AsyncClient) -> None:
    create = await admin_client.post("/api/auth/sso/providers", json={
        "name": "Del Provider",
        "provider_type": "ldap",
        "config": {"url": "ldap://localhost"},
        "is_active": False,
    })
    provider_id = create.json()["id"]
    resp = await admin_client.delete(f"/api/auth/sso/providers/{provider_id}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_sso_login_inactive_provider(client: AsyncClient, admin_client: AsyncClient) -> None:
    create = await admin_client.post("/api/auth/sso/providers", json={
        "name": "Inactive Provider",
        "provider_type": "ldap",
        "config": {"url": "ldap://localhost"},
        "is_active": False,
    })
    provider_id = create.json()["id"]
    resp = await client.post(f"/api/auth/sso/login/{provider_id}", json={"username": "user", "password": "pass"})
    assert resp.status_code in (400, 404)  # 비활성 프로바이더 거부


@pytest.mark.asyncio
async def test_sso_providers_requires_admin(auth_client: AsyncClient) -> None:
    resp = await auth_client.get("/api/auth/sso/providers")
    assert resp.status_code == 403
