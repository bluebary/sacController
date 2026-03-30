"""T5: 세션 보안 테스트"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = [pytest.mark.security]


@pytest.mark.asyncio
async def test_password_hashed_with_argon2(db_session: AsyncSession) -> None:
    """비밀번호가 argon2id로 해싱되는지 확인."""
    from tests.factories import make_user
    from argon2 import PasswordHasher

    ph = PasswordHasher()
    user = await make_user(db_session, password="TestP@ss1!")
    await db_session.commit()

    # 평문 저장 아님
    assert user.password_hash != "TestP@ss1!"
    # argon2 형식 ($argon2id$...)
    assert user.password_hash.startswith("$argon2")
    # 검증 성공
    ph.verify(user.password_hash, "TestP@ss1!")


@pytest.mark.asyncio
async def test_password_reuse_rejected(client: AsyncClient, db_session: AsyncSession) -> None:
    """이전 비밀번호 재사용이 거부되는지 확인."""
    from tests.factories import make_user

    user = await make_user(db_session, password="TestP@ss1!")
    await db_session.commit()

    login = await client.post("/api/auth/login", json={"username": user.username, "password": "TestP@ss1!"})
    token = login.json()["access_token"]

    resp = await client.put(
        "/api/auth/password",
        json={"current_password": "TestP@ss1!", "new_password": "TestP@ss1!"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_concurrent_login_both_work(client: AsyncClient, db_session: AsyncSession) -> None:
    """같은 사용자가 동시 세션을 가질 수 있는지 확인 (미정책 — 현재 허용)."""
    from tests.factories import make_user

    user = await make_user(db_session)
    await db_session.commit()

    login1 = await client.post("/api/auth/login", json={"username": user.username, "password": "TestP@ss1!"})
    login2 = await client.post("/api/auth/login", json={"username": user.username, "password": "TestP@ss1!"})

    assert login1.status_code == 200
    assert login2.status_code == 200
    # 두 토큰은 서로 다름
    assert login1.json()["access_token"] != login2.json()["access_token"]


@pytest.mark.asyncio
async def test_locked_user_cannot_login(client: AsyncClient, db_session: AsyncSession) -> None:
    """잠긴 사용자는 로그인 불가."""
    from tests.factories import make_user
    from datetime import datetime, timedelta, timezone

    user = await make_user(db_session)
    user.failed_login_attempts = 10
    user.locked_until = datetime.now(timezone.utc) + timedelta(hours=1)
    await db_session.commit()

    resp = await client.post("/api/auth/login", json={"username": user.username, "password": "TestP@ss1!"})
    assert resp.status_code == 401
