"""T5: 인증 우회 시도 보안 테스트"""
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = [pytest.mark.security]


@pytest.mark.asyncio
async def test_tampered_jwt_rejected(client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_user

    user = await make_user(db_session)
    await db_session.commit()

    login = await client.post("/api/auth/login", json={"username": user.username, "password": "TestP@ss1!"})
    token = login.json()["access_token"]

    # 서명 부분 변조
    parts = token.split(".")
    tampered = parts[0] + "." + parts[1] + ".invalidsignature"

    resp = await client.get("/api/assets/servers", headers={"Authorization": f"Bearer {tampered}"})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_expired_token_rejected(client: AsyncClient) -> None:
    import time
    from sac.auth import jwt as jwt_module

    user_id = uuid.uuid4()
    from datetime import datetime, timedelta, timezone
    from unittest.mock import patch

    # 만료된 토큰 직접 생성
    with patch("sac.auth.jwt.ACCESS_TOKEN_EXPIRE_MINUTES", -1):
        token = jwt_module.create_access_token(user_id, ["viewer"])

    resp = await client.get("/api/assets/servers", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_refresh_token_as_access_token_rejected(client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_user
    from sac.auth import jwt as jwt_module

    user = await make_user(db_session)
    await db_session.commit()

    refresh_token = jwt_module.create_refresh_token(user.id)

    # refresh 토큰을 access 토큰처럼 사용
    resp = await client.get("/api/assets/servers", headers={"Authorization": f"Bearer {refresh_token}"})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_blacklisted_token_rejected(client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_user
    from sac.auth import jwt as jwt_module

    user = await make_user(db_session)
    await db_session.commit()

    login = await client.post("/api/auth/login", json={"username": user.username, "password": "TestP@ss1!"})
    token = login.json()["access_token"]

    # 블랙리스트에 등록
    await jwt_module.blacklist_token(token)

    resp = await client.get("/api/assets/servers", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_no_token_rejected(client: AsyncClient) -> None:
    resp = await client.get("/api/assets/servers")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_malformed_authorization_header_rejected(client: AsyncClient) -> None:
    resp = await client.get("/api/assets/servers", headers={"Authorization": "NotBearer token"})
    assert resp.status_code == 401
