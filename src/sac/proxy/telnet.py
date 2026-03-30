import asyncio
import uuid

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from sac.assets.service import decrypt_credential
from sac.audit import service as audit_service
from sac.core.database import async_session
from sac.policy.command_filter import evaluate_command
from sac.proxy.auth import verify_ws_auth
from sac.proxy.escalation import intercept_escalate, is_escalated
from sac.proxy.recording import AsciicastRecorder, save_recording_file
from sac.proxy.session import create_session, delete_session, touch_session

router = APIRouter()

IAC = bytes([255])
WILL = bytes([251])
WONT = bytes([252])
DO = bytes([253])
DONT = bytes([254])


async def negotiate_telnet(
    reader: asyncio.StreamReader,
    writer: asyncio.StreamWriter,
) -> None:
    pass


async def relay_ws_to_telnet(
    websocket: WebSocket,
    writer: asyncio.StreamWriter,
    stop_event: asyncio.Event,
    session_id: str,
    user_id: uuid.UUID,
    server_id: uuid.UUID,
) -> None:
    cmd_buffer = ""
    try:
        while not stop_event.is_set():
            data = await websocket.receive_text()
            await touch_session(session_id)
            for ch in data:
                if ch in ("\r", "\n"):
                    cmd = cmd_buffer.strip()
                    if cmd:
                        if await intercept_escalate(cmd, session_id, user_id, server_id):
                            await websocket.send_text("\r\n[SAC] Escalation request submitted. Awaiting admin approval.\r\n")
                            cmd_buffer = ""
                            continue
                        async with async_session() as db:
                            filter_result = await evaluate_command(cmd, db, session_id)
                        if filter_result.action == "block":
                            escalated = await is_escalated(session_id)
                            if not escalated:
                                await websocket.send_text(f"\r\n[SAC] Command blocked by policy: {filter_result.matched_pattern}\r\n")
                                audit_service.log_command(session_id, user_id, server_id, f"[BLOCKED] {cmd}")
                                cmd_buffer = ""
                                continue
                        elif filter_result.action == "warn":
                            audit_service.log_command(session_id, user_id, server_id, f"[WARN] {cmd}")
                        else:
                            audit_service.log_command(session_id, user_id, server_id, cmd)
                    cmd_buffer = ""
                else:
                    cmd_buffer += ch
            writer.write(data.encode("utf-8"))
            await writer.drain()
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        stop_event.set()


async def relay_telnet_to_ws(
    reader: asyncio.StreamReader,
    websocket: WebSocket,
    stop_event: asyncio.Event,
    recorder: AsciicastRecorder | None = None,
) -> None:
    try:
        while not stop_event.is_set():
            data = await reader.read(4096)
            if not data:
                break
            i = 0
            output = bytearray()
            while i < len(data):
                if data[i : i + 1] == IAC and i + 2 < len(data):
                    cmd = data[i + 1 : i + 2]
                    if cmd in (WILL, WONT, DO, DONT):
                        i += 3
                        continue
                    i += 2
                    continue
                output.append(data[i])
                i += 1
            if output:
                text = output.decode("utf-8", errors="replace")
                if recorder:
                    recorder.write_output(text)
                await websocket.send_text(text)
    except Exception:
        pass
    finally:
        stop_event.set()


@router.websocket("/telnet/{server_id}")
async def telnet_proxy(
    websocket: WebSocket,
    server_id: uuid.UUID,
) -> None:
    await websocket.accept()

    ip = websocket.client.host if websocket.client else None
    user_agent = websocket.headers.get("user-agent")

    try:
        user, server, account = await verify_ws_auth(websocket, server_id, action="connect")
    except PermissionError as e:
        try:
            await websocket.send_text(f"\r\n[SAC] Access denied: {e}\r\n")
        except Exception:
            pass
        return

    session = await create_session(
        protocol="telnet",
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
        detail=f"Telnet to {server.ip_address}:{server.port}",
        ip_address=ip,
        user_agent=user_agent,
    )

    recorder = AsciicastRecorder(
        session_id=session.session_id,
        user=account.username,
        server=server.ip_address,
    )

    disconnect_reason = "user_disconnect"
    try:
        reader, writer = await asyncio.open_connection(server.ip_address, server.port)
        stop_event = asyncio.Event()
        ws_to_telnet = asyncio.create_task(
            relay_ws_to_telnet(websocket, writer, stop_event, session.session_id, user.id, server.id)
        )
        telnet_to_ws = asyncio.create_task(relay_telnet_to_ws(reader, websocket, stop_event, recorder))
        await asyncio.wait([ws_to_telnet, telnet_to_ws], return_when=asyncio.FIRST_COMPLETED)
        ws_to_telnet.cancel()
        telnet_to_ws.cancel()
        writer.close()
        await writer.wait_closed()
    except WebSocketDisconnect:
        pass
    except Exception as exc:
        disconnect_reason = "error"
        try:
            await websocket.send_text(f"\r\n[SAC] Connection error: {exc}\r\n")
        except Exception:
            pass
    finally:
        recorder.close()
        asyncio.create_task(save_recording_file(user.id, str(recorder.file_path), recorder.file_size()))
        audit_service.log_access(
            user_id=user.id,
            server_id=server.id,
            action="session_end",
            result="success",
            detail=disconnect_reason,
            ip_address=ip,
        )
        await delete_session(session.session_id)
        try:
            await websocket.close()
        except Exception:
            pass
