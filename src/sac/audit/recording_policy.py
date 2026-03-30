from __future__ import annotations

import asyncio
import os
from datetime import datetime, timedelta

from sqlalchemy import delete, select

from sac.audit.models import RecordingFile, RecordingPolicy
from sac.core.database import async_session


async def cleanup_expired_recordings() -> int:
    deleted = 0
    async with async_session() as db:
        result = await db.execute(
            select(RecordingPolicy).where(RecordingPolicy.is_active == True)  # noqa: E712
        )
        policies = result.scalars().all()
        for policy in policies:
            cutoff = datetime.utcnow() - timedelta(days=policy.retention_days)
            old_result = await db.execute(
                select(RecordingFile).where(RecordingFile.recorded_at < cutoff)
            )
            old_files = old_result.scalars().all()
            for rec in old_files:
                try:
                    os.remove(rec.file_path)
                except OSError:
                    pass
                await db.delete(rec)
                deleted += 1
        await db.commit()
    return deleted


async def run_cleanup_scheduler(interval_hours: int = 24) -> None:
    while True:
        await asyncio.sleep(interval_hours * 3600)
        await cleanup_expired_recordings()
