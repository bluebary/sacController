from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

import bonsai
from sqlalchemy.ext.asyncio import AsyncSession

from sac.auth.models import User
from sac.core.database import async_session
from sac.rbac.models import Role
from sqlalchemy import select


class LDAPConfig:
    def __init__(self, config: dict[str, Any]) -> None:
        self.url: str = config["url"]
        self.bind_dn: str = config["bind_dn"]
        self.bind_password: str = config["bind_password"]
        self.base_dn: str = config["base_dn"]
        self.user_filter: str = config.get("user_filter", "(uid={username})")
        self.group_base_dn: str = config.get("group_base_dn", "")
        self.group_filter: str = config.get("group_filter", "(member={user_dn})")
        self.group_role_map: dict[str, str] = config.get("group_role_map", {})
        self.email_attr: str = config.get("email_attr", "mail")
        self.username_attr: str = config.get("username_attr", "uid")


async def authenticate_ldap(config: LDAPConfig, username: str, password: str) -> dict[str, Any]:
    client = bonsai.LDAPClient(config.url)
    client.set_credentials("SIMPLE", user=config.bind_dn, password=config.bind_password)

    async with client.connect(is_async=True) as conn:
        user_filter = config.user_filter.replace("{username}", bonsai.escape_filter_exp(username))
        results = await conn.search(config.base_dn, bonsai.LDAPSearchScope.SUB, user_filter)
        if not results:
            raise ValueError("User not found in LDAP")

        entry = results[0]
        user_dn = str(entry.dn)

        user_client = bonsai.LDAPClient(config.url)
        user_client.set_credentials("SIMPLE", user=user_dn, password=password)
        try:
            async with user_client.connect(is_async=True):
                pass
        except bonsai.AuthenticationError:
            raise ValueError("Invalid LDAP credentials")

        email_vals = entry.get(config.email_attr, [])
        email = str(email_vals[0]) if email_vals else f"{username}@ldap.local"

        groups: list[str] = []
        if config.group_base_dn:
            group_filter = config.group_filter.replace("{user_dn}", bonsai.escape_filter_exp(user_dn))
            group_results = await conn.search(config.group_base_dn, bonsai.LDAPSearchScope.SUB, group_filter)
            groups = [str(r.dn).split(",")[0].split("=", 1)[-1] for r in group_results]

        return {"username": username, "email": email, "groups": groups, "user_dn": user_dn}


async def provision_ldap_user(db: AsyncSession, user_info: dict[str, Any], group_role_map: dict[str, str]) -> User:
    result = await db.execute(select(User).where(User.username == user_info["username"]))
    user = result.scalar_one_or_none()

    if user is None:
        user = User(
            username=user_info["username"],
            email=user_info["email"],
            password_hash="!ldap",
            is_active=True,
            password_changed_at=datetime.now(timezone.utc),
        )
        db.add(user)
        await db.flush()

    role_names = {group_role_map[g] for g in user_info.get("groups", []) if g in group_role_map}
    if role_names:
        role_result = await db.execute(select(Role).where(Role.name.in_(role_names)))
        roles = list(role_result.scalars().all())
        user.roles = roles

    await db.commit()
    await db.refresh(user)
    return user
