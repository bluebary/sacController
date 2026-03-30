from __future__ import annotations

import secrets
from datetime import datetime, timezone
from typing import Any

from authlib.integrations.httpx_client import AsyncOAuth2Client  # type: ignore[import-untyped]
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sac.auth.models import User
from sac.rbac.models import Role


class OIDCConfig:
    def __init__(self, config: dict[str, Any]) -> None:
        self.client_id: str = config["client_id"]
        self.client_secret: str = config["client_secret"]
        self.issuer: str = config["issuer"]
        self.authorization_endpoint: str = config["authorization_endpoint"]
        self.token_endpoint: str = config["token_endpoint"]
        self.userinfo_endpoint: str = config["userinfo_endpoint"]
        self.redirect_uri: str = config["redirect_uri"]
        self.scopes: list[str] = config.get("scopes", ["openid", "email", "profile"])
        self.email_claim: str = config.get("email_claim", "email")
        self.username_claim: str = config.get("username_claim", "preferred_username")
        self.groups_claim: str = config.get("groups_claim", "groups")
        self.group_role_map: dict[str, str] = config.get("group_role_map", {})


def build_authorization_url(cfg: OIDCConfig) -> tuple[str, str, str]:
    code_verifier = secrets.token_urlsafe(64)
    state = secrets.token_urlsafe(32)

    client = AsyncOAuth2Client(
        client_id=cfg.client_id,
        client_secret=cfg.client_secret,
        scope=" ".join(cfg.scopes),
        redirect_uri=cfg.redirect_uri,
        code_challenge_method="S256",
    )
    url, _ = client.create_authorization_url(
        cfg.authorization_endpoint,
        state=state,
        code_verifier=code_verifier,
    )
    return url, state, code_verifier


async def exchange_code(cfg: OIDCConfig, code: str, code_verifier: str) -> dict[str, Any]:
    async with AsyncOAuth2Client(
        client_id=cfg.client_id,
        client_secret=cfg.client_secret,
        redirect_uri=cfg.redirect_uri,
    ) as client:
        token = await client.fetch_token(
            cfg.token_endpoint,
            code=code,
            code_verifier=code_verifier,
        )
        userinfo = await client.get(cfg.userinfo_endpoint)
        userinfo.raise_for_status()
        claims: dict[str, Any] = userinfo.json()
        return {"token": token, "claims": claims}


def extract_user_info(cfg: OIDCConfig, claims: dict[str, Any]) -> dict[str, Any]:
    email = claims.get(cfg.email_claim, "")
    username = claims.get(cfg.username_claim, claims.get("sub", ""))
    groups = claims.get(cfg.groups_claim, [])
    return {"username": username, "email": email, "groups": groups}


async def provision_oidc_user(db: AsyncSession, user_info: dict[str, Any], group_role_map: dict[str, str]) -> User:
    result = await db.execute(select(User).where(User.username == user_info["username"]))
    user = result.scalar_one_or_none()

    if user is None:
        user = User(
            username=user_info["username"],
            email=user_info["email"],
            password_hash="!oidc",
            is_active=True,
            password_changed_at=datetime.now(timezone.utc),
        )
        db.add(user)
        await db.flush()

    role_names = {group_role_map[g] for g in user_info.get("groups", []) if g in group_role_map}
    if role_names:
        role_result = await db.execute(select(Role).where(Role.name.in_(role_names)))
        user.roles = list(role_result.scalars().all())

    await db.commit()
    await db.refresh(user)
    return user
