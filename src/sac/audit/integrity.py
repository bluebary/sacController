from __future__ import annotations

import hashlib
import uuid
from typing import Union

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from sac.audit.models import AccessLog, CommandLog

LogEntry = Union[AccessLog, CommandLog]


def _compute_hash(entry: LogEntry, prev_hash: str) -> str:
    if isinstance(entry, AccessLog):
        data = (
            f"{entry.id}{entry.user_id}{entry.server_id}{entry.action}"
            f"{entry.result}{entry.timestamp.isoformat()}{prev_hash}"
        )
    else:
        data = (
            f"{entry.id}{entry.session_id}{entry.user_id}{entry.server_id}"
            f"{entry.command}{entry.timestamp.isoformat()}{prev_hash}"
        )
    return hashlib.sha256(data.encode()).hexdigest()


async def stamp_access_log(db: AsyncSession, log: AccessLog) -> None:
    result = await db.execute(
        select(AccessLog.log_hash)
        .where(AccessLog.id != log.id)
        .order_by(AccessLog.timestamp.desc())
        .limit(1)
    )
    prev_hash = result.scalar_one_or_none() or "0" * 64
    log.log_hash = _compute_hash(log, prev_hash)


async def stamp_command_log(db: AsyncSession, log: CommandLog) -> None:
    result = await db.execute(
        select(CommandLog.log_hash)
        .where(CommandLog.id != log.id)
        .order_by(CommandLog.timestamp.desc())
        .limit(1)
    )
    prev_hash = result.scalar_one_or_none() or "0" * 64
    log.log_hash = _compute_hash(log, prev_hash)


async def verify_access_log_chain(db: AsyncSession) -> list[uuid.UUID]:
    result = await db.execute(
        select(AccessLog).order_by(AccessLog.timestamp.asc())
    )
    entries = list(result.scalars().all())
    broken: list[uuid.UUID] = []
    prev_hash = "0" * 64
    for entry in entries:
        expected = _compute_hash(entry, prev_hash)
        if entry.log_hash != expected:
            broken.append(entry.id)
        else:
            prev_hash = entry.log_hash or ""
    return broken


async def verify_command_log_chain(db: AsyncSession) -> list[uuid.UUID]:
    result = await db.execute(
        select(CommandLog).order_by(CommandLog.timestamp.asc())
    )
    entries = list(result.scalars().all())
    broken: list[uuid.UUID] = []
    prev_hash = "0" * 64
    for entry in entries:
        expected = _compute_hash(entry, prev_hash)
        if entry.log_hash != expected:
            broken.append(entry.id)
        else:
            prev_hash = entry.log_hash or ""
    return broken
