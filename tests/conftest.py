"""
최상위 conftest.py — 단위 테스트 + 통합 테스트 공통 픽스처.
DB/Redis 픽스처는 환경변수가 없으면 단위 테스트에서 사용되지 않는다.
"""
from __future__ import annotations

import os
from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, patch

import pytest
import redis.asyncio as aioredis
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

import sac.core.redis as redis_module
from sac.app import create_app
from sac.auth import jwt as jwt_module
from sac.core.database import get_db

# ── 환경 변수 ────────────────────────────────────────────────────────────────
TEST_DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+asyncpg://sac_test:sac_test_password@localhost:15432/sac_test",
)
TEST_REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:16379/0")

# ── 테스트 전용 엔진 (NullPool — 이벤트 루프 충돌 방지) ─────────────────────
_test_engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)

# ── 단위 테스트용 기본 앱/클라이언트 픽스처 ──────────────────────────────────

@pytest.fixture
def app():
    return create_app()


# ── Redis 초기화 (함수 스코프) ────────────────────────────────────────────────
@pytest.fixture
async def _setup_test_redis() -> AsyncGenerator[None, None]:
    """테스트용 Redis 클라이언트를 전역 redis_module 에 주입."""
    client = aioredis.from_url(TEST_REDIS_URL, decode_responses=True)
    await client.ping()
    redis_module.redis_client = client
    yield
    await client.aclose()
    redis_module.redis_client = None


# ── DB 세션 픽스처 (트랜잭션 롤백 격리) ────────────────────────────────────
@pytest.fixture
async def db_session(_setup_test_redis: None) -> AsyncGenerator[AsyncSession, None]:
    """각 테스트마다 SAVEPOINT 트랜잭션으로 격리된 DB 세션."""
    async with _test_engine.connect() as conn:
        await conn.begin()
        nested = await conn.begin_nested()
        session = AsyncSession(conn, expire_on_commit=False)
        try:
            yield session
        finally:
            await session.close()
            try:
                if nested.is_active:
                    await nested.rollback()
            except Exception:
                pass
            try:
                await conn.rollback()
            except Exception:
                pass


# ── FastAPI 앱 + DB 오버라이드 ───────────────────────────────────────────────
@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """DB 의존성이 test session 으로 교체된 FastAPI 테스트 클라이언트."""
    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app = create_app()
    app.dependency_overrides[get_db] = _override_get_db

    with patch("sac.core.redis.init_redis", new=AsyncMock()):
        with patch("sac.core.redis.close_redis", new=AsyncMock()):
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as c:
                yield c

    app.dependency_overrides.clear()


# ── JWT 토큰 헬퍼 ──────────────────────────────────────────────────────────
def make_token(user_id: str, roles: list[str]) -> str:
    import uuid as _uuid
    return jwt_module.create_access_token(_uuid.UUID(user_id), roles)


# ── Admin 클라이언트 픽스처 ─────────────────────────────────────────────────
@pytest.fixture
async def admin_client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """super_admin + admin 권한의 테스트 클라이언트 (시드된 역할 재사용)."""
    from sqlalchemy import select
    from sac.rbac.models import Role
    from tests.factories import make_user

    result = await db_session.execute(select(Role).where(Role.name.in_(["super_admin", "admin"])))
    roles = list(result.scalars().all())
    role_names = {r.name for r in roles}
    if "super_admin" not in role_names:
        from tests.factories import make_permission, make_role
        perm = await make_permission(db_session, resource_type="*", action="*")
        role = await make_role(db_session, name="super_admin", is_system=True)
        role.permissions = [perm]
        roles.append(role)
    if "admin" not in role_names:
        from tests.factories import make_role
        role = await make_role(db_session, name="admin", is_system=True)
        roles.append(role)
    await db_session.flush()
    user = await make_user(db_session, roles=roles)
    await db_session.commit()

    token = make_token(str(user.id), ["super_admin", "admin"])

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app = create_app()
    app.dependency_overrides[get_db] = _override_get_db

    with patch("sac.core.redis.init_redis", new=AsyncMock()):
        with patch("sac.core.redis.close_redis", new=AsyncMock()):
            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test",
                headers={"Authorization": f"Bearer {token}"},
            ) as c:
                yield c

    app.dependency_overrides.clear()


# ── Auth 클라이언트 픽스처 (viewer) ────────────────────────────────────────
@pytest.fixture
async def auth_client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """일반 사용자 (viewer) 권한의 테스트 클라이언트."""
    from sqlalchemy import select
    from sac.rbac.models import Role
    from tests.factories import make_user

    result = await db_session.execute(select(Role).where(Role.name == "viewer"))
    role = result.scalar_one_or_none()
    if role is None:
        from tests.factories import make_permission, make_role
        perm = await make_permission(db_session, resource_type="server", action="read")
        role = await make_role(db_session, name="viewer")
        role.permissions = [perm]
        await db_session.flush()
    user = await make_user(db_session, roles=[role])
    await db_session.commit()

    token = make_token(str(user.id), [role.name])

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app = create_app()
    app.dependency_overrides[get_db] = _override_get_db

    with patch("sac.core.redis.init_redis", new=AsyncMock()):
        with patch("sac.core.redis.close_redis", new=AsyncMock()):
            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test",
                headers={"Authorization": f"Bearer {token}"},
            ) as c:
                yield c

    app.dependency_overrides.clear()
