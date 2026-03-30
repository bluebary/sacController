import asyncio
import uuid

import asyncssh
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from sac.assets.service import decrypt_credential
from sac.audit import service as audit_service
from sac.core.database import async_session
from sac.policy.command_filter import FilterAction, evaluate_command
from sac.proxy.auth import verify_ws_auth
from sac.proxy.escalation import intercept_escalate, is_escalated
from sac.proxy.recording import AsciicastRecorder, save_recording_file
from sac.proxy.session import create_session, delete_session, touch_session

router = APIRouter()


class SSHSession:
    def __init__(
        self,
        websocket: WebSocket,
        conn: asyncssh.SSHClientConnection,  # type: ignore[type-arg]
        process: asyncssh.SSHClientProcess,  # type: ignore[type-arg]
        session_id: str,
        user_id: uuid.UUID,
        server_id: uuid.UUID,
        recorder: AsciicastRecorder | None = None,
    ) -> None:
        self.websocket = websocket
        self.conn = conn
        self.process = process
        self.session_id = session_id
        self.user_id = user_id
        self.server_id = server_id
        self.recorder = recorder
        self._cmd_buffer = ""

    async def relay_ws_to_ssh(self) -> None:
        try:
            while True:
                data = await self.websocket.receive_text()
                await touch_session(self.session_id)
                for ch in data:
                    if ch in ("\r", "\n"):
                        cmd = self._cmd_buffer.strip()
                        if cmd:
                            if await intercept_escalate(cmd, self.session_id, self.user_id, self.server_id):
                                await self.websocket.send_text("\r\n[SAC] Escalation request submitted. Awaiting admin approval.\r\n")
                                self._cmd_buffer = ""
                                continue
                            async with async_session() as db:
                                filter_result = await evaluate_command(cmd, db, self.session_id)
                            if filter_result.action == "block":
                                escalated = await is_escalated(self.session_id)
                                if not escalated:
                                    await self.websocket.send_text(f"\r\n[SAC] Command blocked by policy: {filter_result.matched_pattern}\r\n")
                                    audit_service.log_command(self.session_id, self.user_id, self.server_id, f"[BLOCKED] {cmd}")
                                    self._cmd_buffer = ""
                                    continue
                            elif filter_result.action == "warn":
                                audit_service.log_command(self.session_id, self.user_id, self.server_id, f"[WARN] {cmd}")
                            else:
                                audit_service.log_command(self.session_id, self.user_id, self.server_id, cmd)
                        self._cmd_buffer = ""
                    else:
                        self._cmd_buffer += ch
                self.process.stdin.write(data)
        except WebSocketDisconnect:
            pass
        except Exception:
            pass

    async def relay_ssh_to_ws(self) -> None:
        try:
            async for data in self.process.stdout:
                if self.recorder:
                    self.recorder.write_output(data)
                await self.websocket.send_text(data)
        except Exception:
            pass

    async def run(self) -> None:
        ws_to_ssh = asyncio.create_task(self.relay_ws_to_ssh())
        ssh_to_ws = asyncio.create_task(self.relay_ssh_to_ws())
        done, pending = await asyncio.wait(
            [ws_to_ssh, ssh_to_ws],
            return_when=asyncio.FIRST_COMPLETED,
        )
        for task in pending:
            task.cancel()


@router.websocket("/ssh/{server_id}")
async def ssh_proxy(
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

    credential = decrypt_credential(account.encrypted_credential)
    connect_kwargs: dict[str, object] = {
        "host": server.ip_address,
        "port": server.port,
        "username": account.username,
        "known_hosts": None,
    }
    if account.auth_type == "key":
        connect_kwargs["client_keys"] = [asyncssh.import_private_key(credential)]
    else:
        connect_kwargs["password"] = credential

    session = await create_session(
        protocol="ssh",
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
        detail=f"SSH to {server.ip_address}:{server.port}",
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
        async with asyncssh.connect(**connect_kwargs) as conn:
            process = await conn.create_process(
                term_type="xterm-256color",
                term_size=(80, 24),
            )
            handler = SSHSession(websocket, conn, process, session.session_id, user.id, server.id, recorder)
            await handler.run()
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
