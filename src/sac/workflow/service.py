from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sac.alert.service import fire_event
from sac.workflow.models import ApprovalRequest


async def create_request(
    db: AsyncSession,
    requester_id: uuid.UUID,
    request_type: str,
    reason: str,
    target_resource: str,
    duration_minutes: int | None = None,
) -> ApprovalRequest:
    expires_at = None
    if duration_minutes:
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=duration_minutes)

    req = ApprovalRequest(
        request_type=request_type,
        requester_id=requester_id,
        reason=reason,
        target_resource=target_resource,
        expires_at=expires_at,
    )
    db.add(req)
    await db.commit()
    await db.refresh(req)

    await fire_event(
        "escalation_request",
        {
            "request_id": str(req.id),
            "requester_id": str(requester_id),
            "request_type": request_type,
            "target_resource": target_resource,
            "reason": reason,
        },
    )
    return req


async def approve_request(
    db: AsyncSession,
    request_id: uuid.UUID,
    approver_id: uuid.UUID,
    approver_reason: str,
    duration_minutes: int | None = None,
) -> ApprovalRequest:
    result = await db.execute(select(ApprovalRequest).where(ApprovalRequest.id == request_id))
    req = result.scalar_one_or_none()
    if req is None:
        raise ValueError("Request not found")
    if req.status != "pending":
        raise ValueError(f"Request is already {req.status}")

    req.status = "approved"
    req.approver_id = approver_id
    req.approver_reason = approver_reason
    if duration_minutes:
        req.expires_at = datetime.now(timezone.utc) + timedelta(minutes=duration_minutes)

    await db.commit()
    await db.refresh(req)
    return req


async def deny_request(
    db: AsyncSession,
    request_id: uuid.UUID,
    approver_id: uuid.UUID,
    approver_reason: str,
) -> ApprovalRequest:
    result = await db.execute(select(ApprovalRequest).where(ApprovalRequest.id == request_id))
    req = result.scalar_one_or_none()
    if req is None:
        raise ValueError("Request not found")
    if req.status != "pending":
        raise ValueError(f"Request is already {req.status}")

    req.status = "denied"
    req.approver_id = approver_id
    req.approver_reason = approver_reason
    await db.commit()
    await db.refresh(req)
    return req


async def expire_stale_requests(db: AsyncSession) -> int:
    now = datetime.now(timezone.utc)
    result = await db.execute(
        select(ApprovalRequest).where(
            ApprovalRequest.status == "pending",
            ApprovalRequest.expires_at != None,  # noqa: E711
            ApprovalRequest.expires_at < now,
        )
    )
    requests = result.scalars().all()
    for req in requests:
        req.status = "expired"
    await db.commit()
    return len(requests)
