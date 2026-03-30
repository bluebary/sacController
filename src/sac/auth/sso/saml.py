from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from onelogin.saml2.auth import OneLogin_Saml2_Auth  # type: ignore[import-untyped]
from onelogin.saml2.settings import OneLogin_Saml2_Settings  # type: ignore[import-untyped]
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sac.auth.models import User
from sac.rbac.models import Role


class SAMLConfig:
    def __init__(self, config: dict[str, Any]) -> None:
        self.sp_entity_id: str = config["sp_entity_id"]
        self.sp_acs_url: str = config["sp_acs_url"]
        self.sp_slo_url: str = config.get("sp_slo_url", "")
        self.sp_private_key: str = config.get("sp_private_key", "")
        self.sp_certificate: str = config.get("sp_certificate", "")
        self.idp_entity_id: str = config["idp_entity_id"]
        self.idp_sso_url: str = config["idp_sso_url"]
        self.idp_slo_url: str = config.get("idp_slo_url", "")
        self.idp_certificate: str = config["idp_certificate"]
        self.email_attr: str = config.get("email_attr", "email")
        self.username_attr: str = config.get("username_attr", "uid")
        self.groups_attr: str = config.get("groups_attr", "groups")
        self.group_role_map: dict[str, str] = config.get("group_role_map", {})


def _build_saml_settings(cfg: SAMLConfig) -> dict[str, Any]:
    settings: dict[str, Any] = {
        "sp": {
            "entityId": cfg.sp_entity_id,
            "assertionConsumerService": {"url": cfg.sp_acs_url, "binding": "urn:oasis:names:tc:SAML:2.0:bindings:HTTP-POST"},
            "singleLogoutService": {"url": cfg.sp_slo_url, "binding": "urn:oasis:names:tc:SAML:2.0:bindings:HTTP-Redirect"},
            "x509cert": cfg.sp_certificate,
            "privateKey": cfg.sp_private_key,
        },
        "idp": {
            "entityId": cfg.idp_entity_id,
            "singleSignOnService": {"url": cfg.idp_sso_url, "binding": "urn:oasis:names:tc:SAML:2.0:bindings:HTTP-Redirect"},
            "singleLogoutService": {"url": cfg.idp_slo_url, "binding": "urn:oasis:names:tc:SAML:2.0:bindings:HTTP-Redirect"},
            "x509cert": cfg.idp_certificate,
        },
        "strict": True,
        "debug": False,
        "security": {
            "authnRequestsSigned": bool(cfg.sp_private_key),
            "wantMessagesSigned": True,
        },
    }
    return settings


def get_sp_metadata(cfg: SAMLConfig) -> str:
    settings_data = _build_saml_settings(cfg)
    saml_settings = OneLogin_Saml2_Settings(settings=settings_data, sp_validation_only=True)
    metadata = saml_settings.get_sp_metadata()
    return metadata.decode() if isinstance(metadata, bytes) else metadata


def get_login_url(cfg: SAMLConfig) -> str:
    settings_data = _build_saml_settings(cfg)
    saml_settings = OneLogin_Saml2_Settings(settings=settings_data, sp_validation_only=True)
    sso_url = cfg.idp_sso_url
    return sso_url


def process_saml_response(cfg: SAMLConfig, request_data: dict[str, Any]) -> dict[str, Any]:
    settings_data = _build_saml_settings(cfg)
    auth = OneLogin_Saml2_Auth(request_data, old_settings=settings_data)
    auth.process_response()
    errors = auth.get_errors()
    if errors:
        raise ValueError(f"SAML errors: {errors}")
    if not auth.is_authenticated():
        raise ValueError("SAML authentication failed")

    attrs = auth.get_attributes()
    name_id = auth.get_nameid()

    email_vals = attrs.get(cfg.email_attr, [])
    email = email_vals[0] if email_vals else name_id
    username_vals = attrs.get(cfg.username_attr, [])
    username = username_vals[0] if username_vals else name_id.split("@")[0]
    groups_vals = attrs.get(cfg.groups_attr, [])

    return {"username": username, "email": email, "groups": groups_vals}


async def provision_saml_user(db: AsyncSession, user_info: dict[str, Any], group_role_map: dict[str, str]) -> User:
    result = await db.execute(select(User).where(User.username == user_info["username"]))
    user = result.scalar_one_or_none()

    if user is None:
        user = User(
            username=user_info["username"],
            email=user_info["email"],
            password_hash="!saml",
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
