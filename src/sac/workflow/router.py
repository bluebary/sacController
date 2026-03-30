from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sac.auth.models import User
from sac.core.database import get_db
from sac.core.dependencies import get_current_user, require_roles
from sac.workflow.models import ApprovalRequest
from sac.workflow.service import approve_request, create_request, deny_request

router = APIRouter(prefix="/api/approvals", tags=["approvals"])


class ApprovalRequestCreate(BaseModel):
    request_type: str
    reason: str
    target_resource: str
    duration_minutes: int | None = None


class ApprovalAction(BaseModel):
    approver_reason: str
    duration_minutes: int | None = None


class ApprovalRequestOut(BaseModel):
    id: uuid.UUID
    request_type: str
    requester_id: uuid.UUID
    approver_id: uuid.UUID | None
    status: str
    reason: str
    approver_reason: str | None
    target_resource: str
    expires_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


@router.post("/request", response_model=ApprovalRequestOut, status_code=status.HTTP_201_CREATED)
async def request_approval(
    body: ApprovalRequestCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ApprovalRequest:
    if body.request_type not in ("access", "escalation"):
        raise HTTPException(status_code=400, detail="request_type must be access or escalation")
    return await create_request(
        db,
        requester_id=current_user.id,
        request_type=body.request_type,
        reason=body.reason,
        target_resource=body.target_resource,
        duration_minutes=body.duration_minutes,
    )


@router.get("/pending", response_model=list[ApprovalRequestOut])
async def list_pending(
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> list[ApprovalRequest]:
    result = await db.execute(
        select(ApprovalRequest)
        .where(ApprovalRequest.status == "pending")
        .order_by(ApprovalRequest.created_at)
    )
    return list(result.scalars().all())


@router.get("", response_model=list[ApprovalRequestOut])
async def list_requests(
    status_filter: str | None = Query(None, alias="status"),
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> list[ApprovalRequest]:
    q = select(ApprovalRequest).order_by(ApprovalRequest.created_at.desc())
    if status_filter:
        q = q.where(ApprovalRequest.status == status_filter)
    result = await db.execute(q)
    return list(result.scalars().all())


@router.get("/my", response_model=list[ApprovalRequestOut])
async def list_my_requests(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ApprovalRequest]:
    result = await db.execute(
        select(ApprovalRequest)
        .where(ApprovalRequest.requester_id == current_user.id)
        .order_by(ApprovalRequest.created_at.desc())
    )
    return list(result.scalars().all())


@router.post("/{request_id}/approve", response_model=ApprovalRequestOut)
async def approve(
    request_id: uuid.UUID,
    body: ApprovalAction,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> ApprovalRequest:
    try:
        return await approve_request(db, request_id, current_user.id, body.approver_reason, body.duration_minutes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{request_id}/deny", response_model=ApprovalRequestOut)
async def deny(
    request_id: uuid.UUID,
    body: ApprovalAction,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> ApprovalRequest:
    try:
        return await deny_request(db, request_id, current_user.id, body.approver_reason)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
