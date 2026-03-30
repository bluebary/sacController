from __future__ import annotations

import uuid
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from sac.audit.models import AccessLog, CommandLog, RecordingFile
from sac.audit.schemas import PaginatedAccessLogs, PaginatedCommandLogs
from sac.auth.models import User
from sac.core.database import get_db
from sac.core.dependencies import require_roles

router = APIRouter(prefix="/api/audit", tags=["audit"])


@router.get("/access-logs", response_model=PaginatedAccessLogs)
async def list_access_logs(
    user_id: uuid.UUID | None = Query(None),
    server_id: uuid.UUID | None = Query(None),
    action: str | None = Query(None),
    result: str | None = Query(None),
    date_from: datetime | None = Query(None),
    date_to: datetime | None = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    current_user: User = Depends(require_roles("admin")),  # C3 fix
    db: AsyncSession = Depends(get_db),
) -> PaginatedAccessLogs:
    q = select(AccessLog)
    if user_id is not None:
        q = q.where(AccessLog.user_id == user_id)
    if server_id is not None:
        q = q.where(AccessLog.server_id == server_id)
    if action is not None:
        q = q.where(AccessLog.action == action)
    if result is not None:
        q = q.where(AccessLog.result == result)
    if date_from is not None:
        q = q.where(AccessLog.timestamp >= date_from)
    if date_to is not None:
        q = q.where(AccessLog.timestamp <= date_to)

    count_result = await db.execute(select(func.count()).select_from(q.subquery()))
    total = count_result.scalar_one()

    rows = await db.execute(q.order_by(AccessLog.timestamp.desc()).offset(offset).limit(limit))
    items = list(rows.scalars().all())
    return PaginatedAccessLogs(total=total, items=items)


@router.get("/command-logs", response_model=PaginatedCommandLogs)
async def list_command_logs(
    session_id: str | None = Query(None),
    user_id: uuid.UUID | None = Query(None),
    server_id: uuid.UUID | None = Query(None),
    keyword: str | None = Query(None),
    date_from: datetime | None = Query(None),
    date_to: datetime | None = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    current_user: User = Depends(require_roles("admin")),  # C3 fix
    db: AsyncSession = Depends(get_db),
) -> PaginatedCommandLogs:
    q = select(CommandLog)
    if session_id is not None:
        q = q.where(CommandLog.session_id == session_id)
    if user_id is not None:
        q = q.where(CommandLog.user_id == user_id)
    if server_id is not None:
        q = q.where(CommandLog.server_id == server_id)
    if keyword is not None:
        q = q.where(CommandLog.command.ilike(f"%{keyword}%"))
    if date_from is not None:
        q = q.where(CommandLog.timestamp >= date_from)
    if date_to is not None:
        q = q.where(CommandLog.timestamp <= date_to)

    count_result = await db.execute(select(func.count()).select_from(q.subquery()))
    total = count_result.scalar_one()

    rows = await db.execute(q.order_by(CommandLog.timestamp.desc()).offset(offset).limit(limit))
    items = list(rows.scalars().all())
    return PaginatedCommandLogs(total=total, items=items)


@router.get("/sessions")
async def list_sessions(
    user_id: uuid.UUID | None = Query(None),
    server_id: uuid.UUID | None = Query(None),
    date_from: datetime | None = Query(None),
    date_to: datetime | None = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    current_user: User = Depends(require_roles("admin")),  # C3 fix
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    q = select(AccessLog).where(AccessLog.action == "session_start")
    if user_id is not None:
        q = q.where(AccessLog.user_id == user_id)
    if server_id is not None:
        q = q.where(AccessLog.server_id == server_id)
    if date_from is not None:
        q = q.where(AccessLog.timestamp >= date_from)
    if date_to is not None:
        q = q.where(AccessLog.timestamp <= date_to)

    count_result = await db.execute(select(func.count()).select_from(q.subquery()))
    total = count_result.scalar_one()

    rows = await db.execute(q.order_by(AccessLog.timestamp.desc()).offset(offset).limit(limit))
    items = rows.scalars().all()
    return {
        "total": total,
        "items": [
            {
                "id": str(log.id),
                "user_id": str(log.user_id) if log.user_id else None,
                "server_id": str(log.server_id) if log.server_id else None,
                "detail": log.detail,
                "ip_address": log.ip_address,
                "started_at": log.timestamp.isoformat(),
            }
            for log in items
        ],
    }


@router.get("/recordings")
async def list_recordings(
    session_id: str | None = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    q = select(RecordingFile)
    if session_id is not None:
        q = q.where(RecordingFile.session_id == session_id)
    count_result = await db.execute(select(func.count()).select_from(q.subquery()))
    total = count_result.scalar_one()
    rows = await db.execute(q.order_by(RecordingFile.recorded_at.desc()).offset(offset).limit(limit))
    items = rows.scalars().all()
    return {
        "total": total,
        "items": [
            {
                "id": str(r.id),
                "session_id": r.session_id,
                "file_path": r.file_path,
                "file_size": r.file_size,
                "recorded_at": r.recorded_at.isoformat(),
            }
            for r in items
        ],
    }


@router.get("/recordings/{recording_id}/stream")
async def stream_recording(
    recording_id: uuid.UUID,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> FileResponse:
    result = await db.execute(select(RecordingFile).where(RecordingFile.id == recording_id))
    rec = result.scalar_one_or_none()
    if rec is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recording not found")
    path = Path(rec.file_path)
    if not path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recording file not found on disk")
    return FileResponse(str(path), media_type="application/octet-stream", filename=path.name)


@router.get("/reports")
async def list_audit_reports(
    current_user: User = Depends(require_roles("admin")),
) -> list[dict[str, object]]:
    from sac.audit.report import list_reports
    return [
        {
            "id": str(r.id),
            "report_type": r.report_type,
            "format": r.format,
            "generated_at": r.generated_at.isoformat(),
        }
        for r in list_reports()
    ]


@router.post("/reports/generate")
async def trigger_report_generation(
    report_type: str = "monthly",
    format: str = "pdf",
    current_user: User = Depends(require_roles("admin")),
) -> dict[str, object]:
    from sac.audit.report import generate_report
    try:
        report = await generate_report(report_type, format)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    return {
        "id": str(report.id),
        "report_type": report.report_type,
        "format": report.format,
        "generated_at": report.generated_at.isoformat(),
    }


@router.get("/reports/{report_id}/download")
async def download_report(
    report_id: uuid.UUID,
    current_user: User = Depends(require_roles("admin")),
) -> FileResponse:
    from sac.audit.report import get_report
    report = get_report(report_id)
    if report is None or not report.path.exists():
        raise HTTPException(status_code=404, detail="Report not found")
    media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" if report.format == "excel" else "application/pdf"
    return FileResponse(str(report.path), media_type=media_type, filename=report.path.name)


@router.get("/integrity/verify")
async def verify_integrity(
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    from sac.audit.integrity import verify_access_log_chain, verify_command_log_chain
    broken_access = await verify_access_log_chain(db)
    broken_command = await verify_command_log_chain(db)
    return {
        "access_log_violations": [str(i) for i in broken_access],
        "command_log_violations": [str(i) for i in broken_command],
        "ok": len(broken_access) == 0 and len(broken_command) == 0,
    }
