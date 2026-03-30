from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sac.alert.models import AlertHistory, AlertRule
from sac.alert.service import VALID_EVENT_TYPES
from sac.auth.models import User
from sac.core.database import get_db
from sac.core.dependencies import require_roles

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


class AlertRuleCreate(BaseModel):
    event_type: str
    channel: str
    target: str
    is_active: bool = True


class AlertRuleOut(BaseModel):
    id: uuid.UUID
    event_type: str
    channel: str
    target: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("/rules", response_model=list[AlertRuleOut])
async def list_rules(
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> list[AlertRule]:
    result = await db.execute(select(AlertRule).order_by(AlertRule.created_at.desc()))
    return list(result.scalars().all())


@router.post("/rules", response_model=AlertRuleOut, status_code=status.HTTP_201_CREATED)
async def create_rule(
    body: AlertRuleCreate,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> AlertRule:
    if body.event_type not in VALID_EVENT_TYPES:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"Invalid event_type. Valid: {VALID_EVENT_TYPES}")
    if body.channel not in ("email", "webhook"):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="channel must be 'email' or 'webhook'")
    rule = AlertRule(
        id=uuid.uuid4(),
        event_type=body.event_type,
        channel=body.channel,
        target=body.target,
        is_active=body.is_active,
    )
    db.add(rule)
    await db.commit()
    await db.refresh(rule)
    return rule


@router.put("/rules/{rule_id}", response_model=AlertRuleOut)
async def update_rule(
    rule_id: uuid.UUID,
    body: AlertRuleCreate,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> AlertRule:
    result = await db.execute(select(AlertRule).where(AlertRule.id == rule_id))
    rule = result.scalar_one_or_none()
    if rule is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found")
    rule.event_type = body.event_type
    rule.channel = body.channel
    rule.target = body.target
    rule.is_active = body.is_active
    await db.commit()
    await db.refresh(rule)
    return rule


@router.delete("/rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_rule(
    rule_id: uuid.UUID,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> None:
    result = await db.execute(select(AlertRule).where(AlertRule.id == rule_id))
    rule = result.scalar_one_or_none()
    if rule is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found")
    await db.delete(rule)
    await db.commit()


@router.get("/history")
async def list_history(
    event_type: str | None = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    from sqlalchemy import func
    q = select(AlertHistory)
    if event_type is not None:
        q = q.where(AlertHistory.event_type == event_type)
    count_result = await db.execute(select(func.count()).select_from(q.subquery()))
    total = count_result.scalar_one()
    rows = await db.execute(q.order_by(AlertHistory.sent_at.desc()).offset(offset).limit(limit))
    items = rows.scalars().all()
    return {
        "total": total,
        "items": [
            {
                "id": str(h.id),
                "rule_id": str(h.rule_id),
                "event_type": h.event_type,
                "payload": h.payload,
                "sent_at": h.sent_at.isoformat(),
                "success": h.success,
                "error_message": h.error_message,
            }
            for h in items
        ],
    }
