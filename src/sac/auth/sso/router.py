from __future__ import annotations

import json
import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sac.auth.service import build_token_response
from sac.auth.sso.ldap import LDAPConfig, authenticate_ldap, provision_ldap_user
from sac.auth.sso.models import SSOProvider
from sac.auth.sso.oidc import OIDCConfig, build_authorization_url, exchange_code, extract_user_info, provision_oidc_user
from sac.auth.sso.saml import SAMLConfig, get_sp_metadata, process_saml_response, provision_saml_user
from sac.core.database import get_db
from sac.core.dependencies import require_roles
from sac.auth.models import User
from sac.vault.service import decrypt_secret, encrypt_secret


def _encrypt_provider_config(config: dict[str, Any]) -> str:
    """C8 fix: SSO 설정 전체를 AES-256-GCM으로 암호화하여 저장.
    LDAP bind 비밀번호, SAML 개인키, OIDC client_secret 등 민감 정보를 보호한다.
    """
    return encrypt_secret(json.dumps(config))


def _decrypt_provider_config(encrypted_config: str) -> dict[str, Any]:
    """C8 fix: 저장된 암호화 설정을 복호화."""
    try:
        # 신규 암호화 포맷 시도
        return json.loads(decrypt_secret(encrypted_config))  # type: ignore[no-any-return]
    except Exception:
        # 마이그레이션 전 평문 JSON fallback (하위 호환)
        return json.loads(encrypted_config)  # type: ignore[no-any-return]

router = APIRouter(prefix="/api/auth/sso", tags=["sso"])


class ProviderCreate(BaseModel):
    name: str
    provider_type: str
    is_active: bool = True
    config: dict[str, Any]


class ProviderOut(BaseModel):
    id: uuid.UUID
    name: str
    provider_type: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class ProviderUpdate(BaseModel):
    name: str | None = None
    is_active: bool | None = None
    config: dict[str, Any] | None = None


@router.get("/providers", response_model=list[ProviderOut])
async def list_providers(
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> list[SSOProvider]:
    result = await db.execute(select(SSOProvider).order_by(SSOProvider.created_at))
    return list(result.scalars().all())


@router.post("/providers", response_model=ProviderOut, status_code=status.HTTP_201_CREATED)
async def create_provider(
    body: ProviderCreate,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> SSOProvider:
    if body.provider_type not in ("ldap", "saml", "oidc"):
        raise HTTPException(status_code=400, detail="provider_type must be ldap, saml, or oidc")
    provider = SSOProvider(
        name=body.name,
        provider_type=body.provider_type,
        is_active=body.is_active,
        config=_encrypt_provider_config(body.config),  # C8 fix
    )
    db.add(provider)
    await db.commit()
    await db.refresh(provider)
    return provider


@router.patch("/providers/{provider_id}", response_model=ProviderOut)
async def update_provider(
    provider_id: uuid.UUID,
    body: ProviderUpdate,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> SSOProvider:
    result = await db.execute(select(SSOProvider).where(SSOProvider.id == provider_id))
    provider = result.scalar_one_or_none()
    if provider is None:
        raise HTTPException(status_code=404, detail="Provider not found")
    if body.name is not None:
        provider.name = body.name
    if body.is_active is not None:
        provider.is_active = body.is_active
    if body.config is not None:
        provider.config = _encrypt_provider_config(body.config)  # C8 fix
    await db.commit()
    await db.refresh(provider)
    return provider


@router.delete("/providers/{provider_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_provider(
    provider_id: uuid.UUID,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> None:
    result = await db.execute(select(SSOProvider).where(SSOProvider.id == provider_id))
    provider = result.scalar_one_or_none()
    if provider is None:
        raise HTTPException(status_code=404, detail="Provider not found")
    await db.delete(provider)
    await db.commit()


@router.get("/providers/{provider_id}/metadata")
async def get_saml_metadata(
    provider_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    result = await db.execute(select(SSOProvider).where(SSOProvider.id == provider_id))
    provider = result.scalar_one_or_none()
    if provider is None or provider.provider_type != "saml":
        raise HTTPException(status_code=404, detail="SAML provider not found")
    cfg = SAMLConfig(_decrypt_provider_config(provider.config))
    metadata = get_sp_metadata(cfg)
    return {"metadata": metadata}


@router.post("/providers/{provider_id}/login/ldap")
async def ldap_login(
    provider_id: uuid.UUID,
    body: dict[str, str],
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    result = await db.execute(select(SSOProvider).where(SSOProvider.id == provider_id, SSOProvider.is_active == True))  # noqa: E712
    provider = result.scalar_one_or_none()
    if provider is None or provider.provider_type != "ldap":
        raise HTTPException(status_code=404, detail="LDAP provider not found")

    username = body.get("username", "")
    password = body.get("password", "")
    if not username or not password:
        raise HTTPException(status_code=400, detail="username and password required")

    config = _decrypt_provider_config(provider.config)  # C8 fix
    cfg = LDAPConfig(config)
    try:
        user_info = await authenticate_ldap(cfg, username, password)
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))

    user = await provision_ldap_user(db, user_info, cfg.group_role_map)
    return build_token_response(user)


@router.get("/providers/{provider_id}/login/oidc")
async def oidc_login_start(
    provider_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    result = await db.execute(select(SSOProvider).where(SSOProvider.id == provider_id, SSOProvider.is_active == True))  # noqa: E712
    provider = result.scalar_one_or_none()
    if provider is None or provider.provider_type != "oidc":
        raise HTTPException(status_code=404, detail="OIDC provider not found")
    cfg = OIDCConfig(_decrypt_provider_config(provider.config))  # C8 fix
    url, state, code_verifier = build_authorization_url(cfg)
    return {"authorization_url": url, "state": state, "code_verifier": code_verifier}


@router.post("/callback/oidc/{provider_id}")
async def oidc_callback(
    provider_id: uuid.UUID,
    body: dict[str, str],
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    result = await db.execute(select(SSOProvider).where(SSOProvider.id == provider_id, SSOProvider.is_active == True))  # noqa: E712
    provider = result.scalar_one_or_none()
    if provider is None or provider.provider_type != "oidc":
        raise HTTPException(status_code=404, detail="OIDC provider not found")
    cfg = OIDCConfig(_decrypt_provider_config(provider.config))  # C8 fix
    code = body.get("code", "")
    code_verifier = body.get("code_verifier", "")
    if not code:
        raise HTTPException(status_code=400, detail="code required")
    try:
        result_data = await exchange_code(cfg, code, code_verifier)
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))

    user_info = extract_user_info(cfg, result_data["claims"])
    user = await provision_oidc_user(db, user_info, cfg.group_role_map)
    return build_token_response(user)


@router.post("/callback/saml/{provider_id}")
async def saml_callback(
    provider_id: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    result = await db.execute(select(SSOProvider).where(SSOProvider.id == provider_id, SSOProvider.is_active == True))  # noqa: E712
    provider = result.scalar_one_or_none()
    if provider is None or provider.provider_type != "saml":
        raise HTTPException(status_code=404, detail="SAML provider not found")
    cfg = SAMLConfig(_decrypt_provider_config(provider.config))  # C8 fix

    form = await request.form()
    request_data: dict[str, Any] = {
        "https": "on" if request.url.scheme == "https" else "off",
        "http_host": request.headers.get("host", ""),
        "server_port": str(request.url.port or (443 if request.url.scheme == "https" else 80)),
        "script_name": request.url.path,
        "get_data": dict(request.query_params),
        "post_data": dict(form),
    }
    try:
        user_info = process_saml_response(cfg, request_data)
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))

    user = await provision_saml_user(db, user_info, cfg.group_role_map)
    return build_token_response(user)
