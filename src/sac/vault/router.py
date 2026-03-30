from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sac.auth.models import User
from sac.core.database import get_db
from sac.core.dependencies import require_roles
from sac.vault.models import RotationSchedule, VaultSecret
from sac.vault.service import decrypt_secret, encrypt_secret, rotate_master_key

router = APIRouter(prefix="/api/vault", tags=["vault"])


class SecretCreate(BaseModel):
    name: str
    description: str | None = None
    value: str


class SecretOut(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SecretUpdate(BaseModel):
    value: str
    description: str | None = None


class KeyRotateBody(BaseModel):
    old_master_key: str
    new_master_key: str


class RotationScheduleCreate(BaseModel):
    server_account_id: uuid.UUID
    interval_days: int = 90


class RotationScheduleOut(BaseModel):
    id: uuid.UUID
    server_account_id: uuid.UUID
    interval_days: int
    last_rotated: datetime | None
    next_rotation: datetime
    is_active: bool

    model_config = {"from_attributes": True}


@router.get("/secrets", response_model=list[SecretOut])
async def list_secrets(
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> list[VaultSecret]:
    result = await db.execute(select(VaultSecret).order_by(VaultSecret.name))
    return list(result.scalars().all())


@router.post("/secrets", response_model=SecretOut, status_code=status.HTTP_201_CREATED)
async def create_secret(
    body: SecretCreate,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> VaultSecret:
    encrypted = encrypt_secret(body.value)
    secret = VaultSecret(name=body.name, description=body.description, encrypted_value=encrypted)
    db.add(secret)
    await db.commit()
    await db.refresh(secret)
    return secret


@router.get("/secrets/{secret_id}/value")
async def get_secret_value(
    secret_id: uuid.UUID,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    result = await db.execute(select(VaultSecret).where(VaultSecret.id == secret_id))
    secret = result.scalar_one_or_none()
    if secret is None:
        raise HTTPException(status_code=404, detail="Secret not found")
    return {"value": decrypt_secret(secret.encrypted_value)}


@router.put("/secrets/{secret_id}", response_model=SecretOut)
async def update_secret(
    secret_id: uuid.UUID,
    body: SecretUpdate,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> VaultSecret:
    result = await db.execute(select(VaultSecret).where(VaultSecret.id == secret_id))
    secret = result.scalar_one_or_none()
    if secret is None:
        raise HTTPException(status_code=404, detail="Secret not found")
    secret.encrypted_value = encrypt_secret(body.value)
    if body.description is not None:
        secret.description = body.description
    await db.commit()
    await db.refresh(secret)
    return secret


@router.delete("/secrets/{secret_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_secret(
    secret_id: uuid.UUID,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> None:
    result = await db.execute(select(VaultSecret).where(VaultSecret.id == secret_id))
    secret = result.scalar_one_or_none()
    if secret is None:
        raise HTTPException(status_code=404, detail="Secret not found")
    await db.delete(secret)
    await db.commit()


@router.post("/rotate-key")
async def rotate_key(
    body: KeyRotateBody,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, int]:
    result = await db.execute(select(VaultSecret))
    secrets = result.scalars().all()
    encrypted_values = [s.encrypted_value for s in secrets]
    try:
        new_encrypted = rotate_master_key(body.old_master_key, body.new_master_key, encrypted_values)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    for secret, new_enc in zip(secrets, new_encrypted):
        secret.encrypted_value = new_enc
    await db.commit()
    return {"rotated": len(secrets)}


@router.get("/rotation-schedules", response_model=list[RotationScheduleOut])
async def list_schedules(
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> list[RotationSchedule]:
    result = await db.execute(select(RotationSchedule).order_by(RotationSchedule.next_rotation))
    return list(result.scalars().all())


@router.post("/rotation-schedules", response_model=RotationScheduleOut, status_code=status.HTTP_201_CREATED)
async def create_schedule(
    body: RotationScheduleCreate,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> RotationSchedule:
    from datetime import timezone
    from datetime import timedelta
    now = datetime.now(timezone.utc)
    schedule = RotationSchedule(
        server_account_id=body.server_account_id,
        interval_days=body.interval_days,
        next_rotation=now + timedelta(days=body.interval_days),
    )
    db.add(schedule)
    await db.commit()
    await db.refresh(schedule)
    return schedule


@router.delete("/rotation-schedules/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_schedule(
    schedule_id: uuid.UUID,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> None:
    result = await db.execute(select(RotationSchedule).where(RotationSchedule.id == schedule_id))
    schedule = result.scalar_one_or_none()
    if schedule is None:
        raise HTTPException(status_code=404, detail="Schedule not found")
    await db.delete(schedule)
    await db.commit()
