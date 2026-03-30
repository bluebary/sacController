from __future__ import annotations

import asyncio
import json
import uuid

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status

from sac.auth import jwt as jwt_module
from sac.core.dependencies import get_current_user, require_roles
from sac.core.redis import get_redis
from sac.proxy.session import delete_session, get_session
from sac.auth.models import User

router = APIRouter()

_PUBSUB_PREFIX = "session_stdout:"
_KILL_PREFIX = "session_kill:"


def session_pubsub_channel(session_id: str) -> str:
    return f"{_PUBSUB_PREFIX}{session_id}"


async def publish_stdout(session_id: str, data: str) -> None:
    redis = get_redis()
    await redis.publish(session_pubsub_channel(session_id), data)


async def _verify_admin_ws(websocket: WebSocket) -> bool:
    """C4 fix: WebSocket 관리자 JWT 인증.
    query param ?token=<access_token> 으로 토큰을 전달받아 admin 역할을 검증한다.
    """
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4001, reason="Authentication required")
        return False

    if await jwt_module.is_token_blacklisted(token):
        await websocket.close(code=4001, reason="Token revoked")
        return False

    try:
        payload = jwt_module.verify_token(token)
    except ValueError:
        await websocket.close(code=4001, reason="Invalid token")
        return False

    if payload.get("type") != "access":
        await websocket.close(code=4001, reason="Invalid token type")
        return False

    roles: list[str] = payload.get("roles", [])
    if not {"admin", "super_admin"}.intersection(roles):
        await websocket.close(code=4003, reason="Admin role required")
        return False

    return True


@router.websocket("/admin/sessions")
async def admin_sessions_ws(
    websocket: WebSocket,
) -> None:
    await websocket.accept()
    if not await _verify_admin_ws(websocket):
        return
    redis = get_redis()
    try:
        while True:
            keys = await redis.keys("session:*")
            sessions = []
            for key in keys:
                if ":activity:" in key:
                    continue
                raw = await redis.get(key)
                if raw:
                    try:
                        sessions.append(json.loads(raw))
                    except (json.JSONDecodeError, TypeError):
                        pass
            await websocket.send_text(json.dumps(sessions))
            await asyncio.sleep(5)
    except WebSocketDisconnect:
        pass
    except Exception:
        pass


@router.websocket("/admin/mirror/{session_id}")
async def admin_mirror_ws(
    websocket: WebSocket,
    session_id: str,
) -> None:
    await websocket.accept()
    if not await _verify_admin_ws(websocket):
        return
    redis = get_redis()
    pubsub = redis.pubsub()
    await pubsub.subscribe(session_pubsub_channel(session_id))
    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                await websocket.send_text(message["data"])
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        await pubsub.unsubscribe(session_pubsub_channel(session_id))
        await pubsub.aclose()  # type: ignore[no-untyped-call]


@router.delete("/api/sessions/{session_id}")
async def force_kill_session(
    session_id: str,
    current_user: User = Depends(require_roles("admin")),
) -> dict[str, str]:
    session = await get_session(session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    redis = get_redis()
    await redis.publish(f"{_KILL_PREFIX}{session_id}", "kill")
    await delete_session(session_id)
    return {"status": "killed", "session_id": session_id}


async def watch_kill_signal(session_id: str, close_callback: asyncio.Event) -> None:
    redis = get_redis()
    pubsub = redis.pubsub()
    await pubsub.subscribe(f"{_KILL_PREFIX}{session_id}")
    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                close_callback.set()
                break
    except Exception:
        pass
    finally:
        await pubsub.unsubscribe(f"{_KILL_PREFIX}{session_id}")
        await pubsub.aclose()  # type: ignore[no-untyped-call]
