from __future__ import annotations

import asyncio
import uuid
from datetime import datetime

from sac.audit.models import AccessLog, CommandLog
from sac.core.database import async_session


async def _write_access_log(
    user_id: uuid.UUID | None,
    server_id: uuid.UUID | None,
    action: str,
    result: str,
    detail: str | None,
    ip_address: str | None,
    user_agent: str | None,
) -> None:
    async with async_session() as db:
        log = AccessLog(
            id=uuid.uuid4(),
            user_id=user_id,
            server_id=server_id,
            action=action,
            result=result,
            detail=detail,
            ip_address=ip_address,
            user_agent=user_agent,
            timestamp=datetime.utcnow(),
        )
        db.add(log)
        await db.commit()


async def _write_command_log(
    session_id: str,
    user_id: uuid.UUID,
    server_id: uuid.UUID,
    command: str,
) -> None:
    async with async_session() as db:
        log = CommandLog(
            id=uuid.uuid4(),
            session_id=session_id,
            user_id=user_id,
            server_id=server_id,
            command=command[:4000],
            timestamp=datetime.utcnow(),
        )
        db.add(log)
        await db.commit()


def log_access(
    user_id: uuid.UUID | None,
    server_id: uuid.UUID | None,
    action: str,
    result: str,
    detail: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    asyncio.create_task(
        _write_access_log(user_id, server_id, action, result, detail, ip_address, user_agent)
    )


def log_command(
    session_id: str,
    user_id: uuid.UUID,
    server_id: uuid.UUID,
    command: str,
) -> None:
    asyncio.create_task(
        _write_command_log(session_id, user_id, server_id, command)
    )
