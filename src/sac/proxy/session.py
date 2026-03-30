import asyncio
import json
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime

from sac.config import settings
from sac.core.redis import get_redis

SESSION_TTL = 86400  # 24 hours


@dataclass
class SessionInfo:
    session_id: str
    protocol: str
    target_host: str
    target_port: int
    username: str
    started_at: str
    user_id: str = ""
    server_id: str = ""
    last_activity: str = field(default_factory=lambda: datetime.utcnow().isoformat())


def generate_session_id() -> str:
    return str(uuid.uuid4())


def _session_key(session_id: str) -> str:
    return f"session:{session_id}"


def _activity_key(session_id: str) -> str:
    return f"session:activity:{session_id}"


async def create_session(
    protocol: str,
    target_host: str,
    target_port: int,
    username: str,
    user_id: uuid.UUID | None = None,
    server_id: uuid.UUID | None = None,
) -> SessionInfo:
    session_id = generate_session_id()
    now = datetime.utcnow().isoformat()
    info = SessionInfo(
        session_id=session_id,
        protocol=protocol,
        target_host=target_host,
        target_port=target_port,
        username=username,
        started_at=now,
        user_id=str(user_id) if user_id else "",
        server_id=str(server_id) if server_id else "",
        last_activity=now,
    )
    redis = get_redis()
    await redis.setex(_session_key(session_id), SESSION_TTL, json.dumps(asdict(info)))
    await redis.setex(_activity_key(session_id), SESSION_TTL, now)
    return info


async def get_session(session_id: str) -> SessionInfo | None:
    redis = get_redis()
    data = await redis.get(_session_key(session_id))
    if data is None:
        return None
    return SessionInfo(**json.loads(data))


async def touch_session(session_id: str) -> None:
    redis = get_redis()
    now = datetime.utcnow().isoformat()
    await redis.setex(_activity_key(session_id), SESSION_TTL, now)


async def get_last_activity(session_id: str) -> datetime | None:
    redis = get_redis()
    data = await redis.get(_activity_key(session_id))
    if data is None:
        return None
    return datetime.fromisoformat(data.decode() if isinstance(data, bytes) else data)


async def delete_session(session_id: str) -> None:
    redis = get_redis()
    await redis.delete(_session_key(session_id))
    await redis.delete(_activity_key(session_id))


async def idle_timeout_monitor(
    session_id: str,
    websocket_close_callback: "asyncio.Future[None]",
    warn_callback: "asyncio.coroutine",  # type: ignore[type-arg]
) -> None:
    timeout = settings.session_idle_timeout
    warn_sent = False

    while True:
        await asyncio.sleep(60)

        last = await get_last_activity(session_id)
        if last is None:
            break

        idle_seconds = (datetime.utcnow() - last).total_seconds()

        if idle_seconds >= timeout + 60 and warn_sent:
            websocket_close_callback.set_result(None)
            break
        elif idle_seconds >= timeout and not warn_sent:
            try:
                await warn_callback()
            except Exception:
                pass
            warn_sent = True
