import asyncio
import uuid

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from sac.assets.service import decrypt_credential
from sac.audit import service as audit_service
from sac.config import settings
from sac.proxy.auth import verify_ws_auth
from sac.proxy.guacamole import GuacamoleClient, GuacamoleInstruction
from sac.proxy.session import create_session, delete_session
from pathlib import Path

router = APIRouter()


async def relay_ws_to_guacd(
    websocket: WebSocket,
    client: GuacamoleClient,
    stop_event: asyncio.Event,
) -> None:
    try:
        while not stop_event.is_set():
            data = await websocket.receive_text()
            instruction = GuacamoleInstruction.decode(data)
            await client.send(instruction)
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        stop_event.set()


async def relay_guacd_to_ws(
    client: GuacamoleClient,
    websocket: WebSocket,
    stop_event: asyncio.Event,
) -> None:
    try:
        while not stop_event.is_set():
            instruction = await client.receive()
            await websocket.send_text(instruction.encode())
    except Exception:
        pass
    finally:
        stop_event.set()


@router.websocket("/rdp/{server_id}")
async def rdp_proxy(
    websocket: WebSocket,
    server_id: uuid.UUID,
    width: int = 1024,
    height: int = 768,
    domain: str = "",
) -> None:
    await websocket.accept()

    ip = websocket.client.host if websocket.client else None
    user_agent = websocket.headers.get("user-agent")

    try:
        user, server, account = await verify_ws_auth(websocket, server_id, action="connect")
    except PermissionError as e:
        try:
            await websocket.send_text(f"5.error,{len(str(e))}.{e},13.0;")
        except Exception:
            pass
        return

    credential = decrypt_credential(account.encrypted_credential)

    session = await create_session(
        protocol="rdp",
        target_host=server.ip_address,
        target_port=server.port,
        username=account.username,
        user_id=user.id,
        server_id=server.id,
    )

    audit_service.log_access(
        user_id=user.id,
        server_id=server.id,
        action="session_start",
        result="success",
        detail=f"RDP to {server.ip_address}:{server.port}",
        ip_address=ip,
        user_agent=user_agent,
    )

    client = GuacamoleClient(settings.guacd_host, settings.guacd_port)
    disconnect_reason = "user_disconnect"
    try:
        recording_dir = Path(settings.recording_storage_path)
        recording_dir.mkdir(parents=True, exist_ok=True)
        recording_name = f"{session.session_id}"
        await client.connect()
        await client.handshake(
            "rdp",
            {
                "hostname": server.ip_address,
                "port": str(server.port),
                "username": account.username,
                "password": credential,
                "domain": domain,
                "width": str(width),
                "height": str(height),
                "dpi": "96",
                "recording-path": str(recording_dir),
                "recording-name": recording_name,
            },
        )
        stop_event = asyncio.Event()
        ws_to_guacd = asyncio.create_task(relay_ws_to_guacd(websocket, client, stop_event))
        guacd_to_ws = asyncio.create_task(relay_guacd_to_ws(client, websocket, stop_event))
        await asyncio.wait([ws_to_guacd, guacd_to_ws], return_when=asyncio.FIRST_COMPLETED)
        ws_to_guacd.cancel()
        guacd_to_ws.cancel()
    except WebSocketDisconnect:
        pass
    except Exception as exc:
        disconnect_reason = "error"
        try:
            await websocket.send_text(f"5.error,{len(str(exc))}.{exc},13.0;")
        except Exception:
            pass
    finally:
        audit_service.log_access(
            user_id=user.id,
            server_id=server.id,
            action="session_end",
            result="success",
            detail=disconnect_reason,
            ip_address=ip,
        )
        await client.close()
        await delete_session(session.session_id)
        try:
            await websocket.close()
        except Exception:
            pass
