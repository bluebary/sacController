from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from typing import Any

from elasticsearch import AsyncElasticsearch
from sqlalchemy import select

from sac.audit.models import AccessLog, CommandLog
from sac.core.database import async_session


_es_client: AsyncElasticsearch | None = None
_siem_config: dict[str, Any] = {}


def configure_siem(config: dict[str, Any]) -> None:
    global _es_client, _siem_config
    _siem_config = config
    hosts = config.get("hosts", ["http://localhost:9200"])
    kwargs: dict[str, Any] = {"hosts": hosts}
    api_key = config.get("api_key")
    if api_key:
        kwargs["api_key"] = api_key
    username = config.get("username")
    password = config.get("password")
    if username and password:
        kwargs["basic_auth"] = (username, password)
    if _es_client:
        asyncio.get_event_loop().run_until_complete(_es_client.close())
    _es_client = AsyncElasticsearch(**kwargs)


def get_es_client() -> AsyncElasticsearch | None:
    return _es_client


def _index_name(prefix: str) -> str:
    now = datetime.now(timezone.utc)
    return f"{prefix}-{now.strftime('%Y.%m')}"


async def ship_access_logs(batch_size: int = 100) -> int:
    if _es_client is None:
        return 0

    async with async_session() as db:
        result = await db.execute(
            select(AccessLog)
            .where(AccessLog.shipped_to_siem == False)  # noqa: E712
            .limit(batch_size)
        )
        logs = result.scalars().all()
        if not logs:
            return 0

        index = _index_name(_siem_config.get("access_index_prefix", "sac-access"))
        operations: list[dict[str, Any]] = []
        for log in logs:
            operations.append({"index": {"_index": index, "_id": str(log.id)}})
            operations.append({
                "event_type": "access",
                "user_id": str(log.user_id) if log.user_id else None,
                "server_id": str(log.server_id) if log.server_id else None,
                "action": log.action,
                "result": log.result,
                "detail": log.detail,
                "ip_address": log.ip_address,
                "timestamp": log.timestamp.isoformat() if log.timestamp else None,
            })

        await _es_client.bulk(operations=operations)
        for log in logs:
            log.shipped_to_siem = True
        await db.commit()
        return len(logs)


async def ship_command_logs(batch_size: int = 500) -> int:
    if _es_client is None:
        return 0

    async with async_session() as db:
        result = await db.execute(
            select(CommandLog)
            .where(CommandLog.shipped_to_siem == False)  # noqa: E712
            .limit(batch_size)
        )
        logs = result.scalars().all()
        if not logs:
            return 0

        index = _index_name(_siem_config.get("command_index_prefix", "sac-command"))
        operations: list[dict[str, Any]] = []
        for log in logs:
            operations.append({"index": {"_index": index, "_id": str(log.id)}})
            operations.append({
                "event_type": "command",
                "session_id": str(log.session_id),
                "user_id": str(log.user_id),
                "server_id": str(log.server_id),
                "command": log.command,
                "timestamp": log.timestamp.isoformat() if log.timestamp else None,
            })

        await _es_client.bulk(operations=operations)
        for log in logs:
            log.shipped_to_siem = True
        await db.commit()
        return len(logs)


async def run_siem_shipper() -> None:
    while True:
        try:
            await ship_access_logs()
            await ship_command_logs()
        except Exception:
            pass
        await asyncio.sleep(60)
