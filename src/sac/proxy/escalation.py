from __future__ import annotations

import re
import uuid
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sac.core.database import async_session, get_db
from sac.core.dependencies import get_current_user, require_roles
from sac.core.redis import get_redis
from sac.policy.models import EscalationRequest
from sac.auth.models import User

ESCALATE_PATTERN = re.compile(r'^!escalate\s+--reason\s+"([^"]+)"$', re.IGNORECASE)

router = APIRouter(prefix="/api/escalations", tags=["escalations"])


def _escalation_redis_key(session_id: str) -> str:
    return f"escalation:{session_id}"


async def intercept_escalate(
    command: str,
    session_id: str,
    user_id: uuid.UUID,
    server_id: uuid.UUID,
) -> bool:
    m = ESCALATE_PATTERN.match(command.strip())
    if not m:
        return False
    reason = m.group(1)
    async with async_session() as db:
        req = EscalationRequest(
            id=uuid.uuid4(),
            user_id=user_id,
            session_id=session_id,
            server_id=server_id,
            reason=reason,
            status="pending",
        )
        db.add(req)
        await db.commit()
    redis = get_redis()
    await redis.set(f"escalation_pending:{session_id}", str(req.id), ex=3600)
    return True


async def is_escalated(session_id: str) -> bool:
    redis = get_redis()
    val = await redis.get(_escalation_redis_key(session_id))
    return val is not None


class ApproveRequest(BaseModel):
    duration_minutes: int = 30
    reason: str = ""


class DenyRequest(BaseModel):
    reason: str = ""


@router.get("")
async def list_escalations(
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> list[dict[str, object]]:
    result = await db.execute(
        select(EscalationRequest).order_by(EscalationRequest.created_at.desc())
    )
    reqs = result.scalars().all()
    return [
        {
            "id": str(r.id),
            "user_id": str(r.user_id),
            "session_id": r.session_id,
            "server_id": str(r.server_id),
            "reason": r.reason,
            "status": r.status,
            "approver_id": str(r.approver_id) if r.approver_id else None,
            "approved_until": r.approved_until.isoformat() if r.approved_until else None,
            "created_at": r.created_at.isoformat(),
        }
        for r in reqs
    ]


@router.post("/{escalation_id}/approve")
async def approve_escalation(
    escalation_id: uuid.UUID,
    body: ApproveRequest,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    result = await db.execute(select(EscalationRequest).where(EscalationRequest.id == escalation_id))
    req = result.scalar_one_or_none()
    if req is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Escalation request not found")
    if req.status != "pending":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Request is already {req.status}")

    approved_until = datetime.utcnow() + timedelta(minutes=body.duration_minutes)
    req.status = "approved"
    req.approver_id = current_user.id
    req.approved_until = approved_until
    await db.commit()

    redis = get_redis()
    ttl = body.duration_minutes * 60
    await redis.set(_escalation_redis_key(req.session_id), "1", ex=ttl)

    return {"status": "approved", "approved_until": approved_until.isoformat()}


@router.post("/{escalation_id}/deny")
async def deny_escalation(
    escalation_id: uuid.UUID,
    body: DenyRequest,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    result = await db.execute(select(EscalationRequest).where(EscalationRequest.id == escalation_id))
    req = result.scalar_one_or_none()
    if req is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Escalation request not found")
    if req.status != "pending":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Request is already {req.status}")

    req.status = "denied"
    req.approver_id = current_user.id
    await db.commit()
    return {"status": "denied"}
