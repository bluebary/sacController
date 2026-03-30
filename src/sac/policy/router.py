import json
import re
import uuid
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sac.auth.models import User
from sac.core.database import get_db
from sac.core.dependencies import require_roles
from sac.policy.models import CommandFilter, Policy
from sac.policy.schemas import PolicyCreate, PolicyResponse, PolicyUpdate

router = APIRouter(prefix="/api/policies", tags=["policies"])


@router.post("", response_model=PolicyResponse, status_code=status.HTTP_201_CREATED)
async def create_policy(
    data: PolicyCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("super_admin", "admin")),
) -> PolicyResponse:
    policy = Policy(
        name=data.name,
        conditions=data.conditions.model_dump_json(),
        effect=data.effect,
        priority=data.priority,
        is_active=data.is_active,
    )
    db.add(policy)
    await db.commit()
    await db.refresh(policy)
    return _to_response(policy)


@router.get("", response_model=list[PolicyResponse])
async def list_policies(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("super_admin", "admin")),
) -> list[PolicyResponse]:
    result = await db.execute(select(Policy).order_by(Policy.priority.desc()))
    return [_to_response(p) for p in result.scalars().all()]


@router.get("/{policy_id}", response_model=PolicyResponse)
async def get_policy(
    policy_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("super_admin", "admin")),
) -> PolicyResponse:
    result = await db.execute(select(Policy).where(Policy.id == policy_id))
    policy = result.scalar_one_or_none()
    if policy is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Policy not found")
    return _to_response(policy)


@router.put("/{policy_id}", response_model=PolicyResponse)
async def update_policy(
    policy_id: uuid.UUID,
    data: PolicyUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("super_admin", "admin")),
) -> PolicyResponse:
    result = await db.execute(select(Policy).where(Policy.id == policy_id))
    policy = result.scalar_one_or_none()
    if policy is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Policy not found")

    if data.name is not None:
        policy.name = data.name
    if data.conditions is not None:
        policy.conditions = data.conditions.model_dump_json()
    if data.effect is not None:
        policy.effect = data.effect
    if data.priority is not None:
        policy.priority = data.priority
    if data.is_active is not None:
        policy.is_active = data.is_active

    policy.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(policy)
    return _to_response(policy)


@router.delete("/{policy_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_policy(
    policy_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("super_admin", "admin")),
) -> None:
    result = await db.execute(select(Policy).where(Policy.id == policy_id))
    policy = result.scalar_one_or_none()
    if policy is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Policy not found")
    await db.delete(policy)
    await db.commit()


class CommandFilterCreate(BaseModel):
    pattern: str
    filter_type: Literal["whitelist", "blacklist"]
    action: Literal["block", "warn"] = "block"
    is_active: bool = True


class CommandFilterOut(BaseModel):
    id: uuid.UUID
    pattern: str
    filter_type: str
    action: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("/command-filters", response_model=list[CommandFilterOut])
async def list_command_filters(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("super_admin", "admin")),
) -> list[CommandFilter]:
    result = await db.execute(select(CommandFilter).order_by(CommandFilter.created_at.desc()))
    return list(result.scalars().all())


@router.post("/command-filters", response_model=CommandFilterOut, status_code=status.HTTP_201_CREATED)
async def create_command_filter(
    data: CommandFilterCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("super_admin", "admin")),
) -> CommandFilter:
    try:
        re.compile(data.pattern)
    except re.error as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"Invalid regex: {exc}") from exc
    cf = CommandFilter(
        id=uuid.uuid4(),
        pattern=data.pattern,
        filter_type=data.filter_type,
        action=data.action,
        is_active=data.is_active,
    )
    db.add(cf)
    await db.commit()
    await db.refresh(cf)
    return cf


@router.put("/command-filters/{filter_id}", response_model=CommandFilterOut)
async def update_command_filter(
    filter_id: uuid.UUID,
    data: CommandFilterCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("super_admin", "admin")),
) -> CommandFilter:
    result = await db.execute(select(CommandFilter).where(CommandFilter.id == filter_id))
    cf = result.scalar_one_or_none()
    if cf is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Filter not found")
    try:
        re.compile(data.pattern)
    except re.error as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"Invalid regex: {exc}") from exc
    cf.pattern = data.pattern
    cf.filter_type = data.filter_type
    cf.action = data.action
    cf.is_active = data.is_active
    await db.commit()
    await db.refresh(cf)
    return cf


@router.delete("/command-filters/{filter_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_command_filter(
    filter_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("super_admin", "admin")),
) -> None:
    result = await db.execute(select(CommandFilter).where(CommandFilter.id == filter_id))
    cf = result.scalar_one_or_none()
    if cf is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Filter not found")
    await db.delete(cf)
    await db.commit()


@router.post("/command-filters/test")
async def test_command_filter(
    body: dict[str, str],
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("super_admin", "admin")),
) -> dict[str, object]:
    command = body.get("command", "")
    result = await db.execute(select(CommandFilter).where(CommandFilter.is_active == True))  # noqa: E712
    filters = result.scalars().all()
    matches = []
    for cf in filters:
        try:
            if re.search(cf.pattern, command):
                matches.append({"id": str(cf.id), "pattern": cf.pattern, "filter_type": cf.filter_type, "action": cf.action})
        except re.error:
            pass
    blocked = any(m["filter_type"] == "blacklist" and m["action"] == "block" for m in matches)
    return {"command": command, "blocked": blocked, "matches": matches}


def _to_response(policy: Policy) -> PolicyResponse:
    try:
        conditions: dict[str, object] = json.loads(policy.conditions)
    except (json.JSONDecodeError, TypeError):
        conditions = {}
    return PolicyResponse(
        id=policy.id,
        name=policy.name,
        conditions=conditions,
        effect=policy.effect,
        priority=policy.priority,
        is_active=policy.is_active,
        created_at=policy.created_at,
    )
