"""T2-1: 인증 API 통합 테스트"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = [pytest.mark.integration, pytest.mark.api]


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_user

    user = await make_user(db_session, password="TestP@ss1!")
    await db_session.commit()

    resp = await client.post("/api/auth/login", json={"username": user.username, "password": "TestP@ss1!"})
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_user

    user = await make_user(db_session)
    await db_session.commit()

    resp = await client.post("/api/auth/login", json={"username": user.username, "password": "WrongPass1!"})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_login_nonexistent_user(client: AsyncClient) -> None:
    resp = await client.post("/api/auth/login", json={"username": "nobody", "password": "pass"})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_login_inactive_user(client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_user

    user = await make_user(db_session, is_active=False)
    await db_session.commit()

    resp = await client.post("/api/auth/login", json={"username": user.username, "password": "TestP@ss1!"})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_refresh_token(client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_user

    user = await make_user(db_session)
    await db_session.commit()

    login = await client.post("/api/auth/login", json={"username": user.username, "password": "TestP@ss1!"})
    assert login.status_code == 200
    refresh_token = login.json()["refresh_token"]

    resp = await client.post("/api/auth/refresh", json={"refresh_token": refresh_token})
    assert resp.status_code == 200
    assert "access_token" in resp.json()


@pytest.mark.asyncio
async def test_refresh_blacklisted_token(client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_user

    user = await make_user(db_session)
    await db_session.commit()

    login = await client.post("/api/auth/login", json={"username": user.username, "password": "TestP@ss1!"})
    refresh_token = login.json()["refresh_token"]

    # 첫 번째 갱신 — 토큰 블랙리스트에 등록됨
    await client.post("/api/auth/refresh", json={"refresh_token": refresh_token})

    # 두 번째 시도 — 거부되어야 함
    resp = await client.post("/api/auth/refresh", json={"refresh_token": refresh_token})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_register_requires_admin(client: AsyncClient) -> None:
    resp = await client.post("/api/auth/register", json={
        "username": "newuser",
        "email": "new@test.com",
        "password": "TestP@ss1!",
    })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_register_success(admin_client: AsyncClient) -> None:
    resp = await admin_client.post("/api/auth/register", json={
        "username": "brandnew_user",
        "email": "brandnew@test.example",
        "password": "TestP@ss1!",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["username"] == "brandnew_user"
    assert data["is_active"] is True


@pytest.mark.asyncio
async def test_register_weak_password(admin_client: AsyncClient) -> None:
    resp = await admin_client.post("/api/auth/register", json={
        "username": "weakpw_user",
        "email": "weakpw@test.example",
        "password": "weak",
    })
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_register_duplicate_username(admin_client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_user

    user = await make_user(db_session)
    await db_session.commit()

    resp = await admin_client.post("/api/auth/register", json={
        "username": user.username,
        "email": "another@test.example",
        "password": "TestP@ss1!",
    })
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_logout(client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_user

    user = await make_user(db_session)
    await db_session.commit()

    login = await client.post("/api/auth/login", json={"username": user.username, "password": "TestP@ss1!"})
    token = login.json()["access_token"]

    resp = await client.post(
        "/api/auth/logout",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_account_lockout(client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_user

    user = await make_user(db_session)
    await db_session.commit()

    # 5회 이상 실패 → 잠금
    for _ in range(6):
        await client.post("/api/auth/login", json={"username": user.username, "password": "WrongPass1!"})

    # 잠금 후 올바른 비밀번호로도 실패
    resp = await client.post("/api/auth/login", json={"username": user.username, "password": "TestP@ss1!"})
    assert resp.status_code == 401
