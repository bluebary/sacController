from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from datetime import datetime
from pathlib import PurePosixPath

import asyncssh
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from sac.assets.service import decrypt_credential
from sac.assets.models import Server, ServerAccount
from sac.auth.models import User
from sac.config import settings
from sac.core.database import Base, async_session, get_db
from sac.core.dependencies import get_current_user
from sac.rbac.service import check_permission


def _validate_remote_path(path: str) -> str:
    """C2 fix: 경로 탐색(path traversal) 공격 방지.
    '..' 컴포넌트를 포함하는 경로를 거부한다.
    """
    try:
        pure = PurePosixPath(path)
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid path")
    if ".." in pure.parts:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Path traversal not allowed")
    return path

router = APIRouter(prefix="/api/sftp", tags=["sftp"])


class FileTransferLog(Base):
    __tablename__ = "file_transfer_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    server_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("servers.id", ondelete="CASCADE"), nullable=False)
    direction: Mapped[str] = mapped_column(String(8), nullable=False)  # upload / download
    remote_path: Mapped[str] = mapped_column(String(2048), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False, index=True)


async def _get_server_and_account(
    server_id: uuid.UUID,
    user: User,
    db: AsyncSession,
) -> tuple[Server, ServerAccount]:
    from sqlalchemy import select
    result = await db.execute(
        select(Server).where(Server.id == server_id)
    )
    server = result.scalar_one_or_none()
    if server is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Server not found")
    acc_result = await db.execute(
        select(ServerAccount).where(ServerAccount.server_id == server_id)
    )
    account = acc_result.scalars().first()
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No account configured for server")
    return server, account


async def _log_transfer(
    user_id: uuid.UUID,
    server_id: uuid.UUID,
    direction: str,
    remote_path: str,
    file_size: int,
) -> None:
    async with async_session() as db:
        log = FileTransferLog(
            id=uuid.uuid4(),
            user_id=user_id,
            server_id=server_id,
            direction=direction,
            remote_path=remote_path,
            file_size=file_size,
            timestamp=datetime.utcnow(),
        )
        db.add(log)
        await db.commit()


@router.get("/{server_id}/ls")
async def sftp_ls(
    server_id: uuid.UUID,
    path: str = Query("/"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[dict[str, object]]:
    server, account = await _get_server_and_account(server_id, current_user, db)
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
    path = _validate_remote_path(path)
    async with asyncssh.connect(**connect_kwargs) as conn:
        async with conn.start_sftp_client() as sftp:
            entries = await sftp.readdir(path)
            return [
                {
                    "filename": e.filename,
                    "size": e.attrs.size,
                    "mtime": e.attrs.mtime,
                    "permissions": e.attrs.permissions,
                }
                for e in entries
            ]


@router.post("/{server_id}/upload")
async def sftp_upload(
    server_id: uuid.UUID,
    file: UploadFile,
    remote_path: str = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    content = await file.read()
    if len(content) > settings.sftp_max_file_size:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File exceeds size limit")
    remote_path = _validate_remote_path(remote_path)
    server, account = await _get_server_and_account(server_id, current_user, db)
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
    async with asyncssh.connect(**connect_kwargs) as conn:
        async with conn.start_sftp_client() as sftp:
            async with sftp.open(remote_path, "wb") as f:
                await f.write(content)
    import asyncio
    asyncio.create_task(_log_transfer(current_user.id, server_id, "upload", remote_path, len(content)))
    return {"status": "ok", "path": remote_path, "size": len(content)}


@router.get("/{server_id}/download")
async def sftp_download(
    server_id: uuid.UUID,
    path: str = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    path = _validate_remote_path(path)
    server, account = await _get_server_and_account(server_id, current_user, db)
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

    async def generate() -> AsyncIterator[bytes]:
        async with asyncssh.connect(**connect_kwargs) as conn:
            async with conn.start_sftp_client() as sftp:
                async with sftp.open(path, "rb") as f:
                    while True:
                        chunk = await f.read(65536)
                        if not chunk:
                            break
                        yield chunk if isinstance(chunk, bytes) else chunk.encode()

    import asyncio
    asyncio.create_task(_log_transfer(current_user.id, server_id, "download", path, 0))
    filename = path.split("/")[-1] or "file"
    return StreamingResponse(
        generate(),
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{server_id}/logs")
async def sftp_logs(
    server_id: uuid.UUID,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[dict[str, object]]:
    from sqlalchemy import select as sa_select
    q = sa_select(FileTransferLog).where(FileTransferLog.server_id == server_id)
    rows = await db.execute(q.order_by(FileTransferLog.timestamp.desc()).offset(offset).limit(limit))
    items = rows.scalars().all()
    return [
        {
            "id": str(r.id),
            "direction": r.direction,
            "remote_path": r.remote_path,
            "file_size": r.file_size,
            "timestamp": r.timestamp.isoformat(),
        }
        for r in items
    ]
