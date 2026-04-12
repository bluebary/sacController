import base64
import csv
import io
import json
import uuid
from datetime import datetime, timezone

import openpyxl
from cryptography.fernet import Fernet
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sac.assets.models import Server, ServerAccount, ServerGroup, Tag, user_server_accounts
from sac.assets.schemas import (
    ServerAccountCreate,
    ServerCreate,
    ServerGroupCreate,
    ServerUpdate,
    TagCreate,
)
from sac.auth.models import User
from sac.config import settings


# C5 fix: 키를 모듈 레벨에서 캐싱하여 호출마다 재생성되는 문제 방지.
# ENCRYPTION_KEY 미설정 시 RuntimeError로 명시적 실패 (서버 재시작마다 키가 달라져 데이터 손실 야기).
_fernet_cache: Fernet | None = None


def _get_fernet() -> Fernet:
    global _fernet_cache
    if _fernet_cache is not None:
        return _fernet_cache

    key = settings.encryption_key
    if not key:
        raise RuntimeError(
            "ENCRYPTION_KEY is not configured. "
            "Set ENCRYPTION_KEY environment variable (32-byte base64 string)."
        )

    key_bytes = key.encode()[:32].ljust(32, b"\x00")
    _fernet_cache = Fernet(base64.urlsafe_b64encode(key_bytes))
    return _fernet_cache


def encrypt_credential(credential: str) -> str:
    f = _get_fernet()
    return f.encrypt(credential.encode()).decode()


def decrypt_credential(encrypted: str) -> str:
    f = _get_fernet()
    return f.decrypt(encrypted.encode()).decode()


async def create_server_group(db: AsyncSession, data: ServerGroupCreate) -> ServerGroup:
    group = ServerGroup(**data.model_dump())
    db.add(group)
    await db.commit()
    await db.refresh(group)
    return group


async def get_server_groups(db: AsyncSession) -> list[ServerGroup]:
    result = await db.execute(select(ServerGroup))
    return list(result.scalars().all())


async def get_server_group(db: AsyncSession, group_id: uuid.UUID) -> ServerGroup | None:
    result = await db.execute(select(ServerGroup).where(ServerGroup.id == group_id))
    return result.scalar_one_or_none()


async def delete_server_group(db: AsyncSession, group_id: uuid.UUID) -> bool:
    group = await get_server_group(db, group_id)
    if group is None:
        return False
    await db.delete(group)
    await db.commit()
    return True


async def create_tag(db: AsyncSession, data: TagCreate) -> Tag:
    tag = Tag(name=data.name)
    db.add(tag)
    await db.commit()
    await db.refresh(tag)
    return tag


async def get_tags(db: AsyncSession) -> list[Tag]:
    result = await db.execute(select(Tag))
    return list(result.scalars().all())


async def delete_tag(db: AsyncSession, tag_id: uuid.UUID) -> bool:
    result = await db.execute(select(Tag).where(Tag.id == tag_id))
    tag = result.scalar_one_or_none()
    if tag is None:
        return False
    await db.delete(tag)
    await db.commit()
    return True


async def create_server(db: AsyncSession, data: ServerCreate) -> Server:
    tag_ids = data.tag_ids
    server_data = data.model_dump(exclude={"tag_ids"})
    server = Server(**server_data)

    if tag_ids:
        tags_result = await db.execute(select(Tag).where(Tag.id.in_(tag_ids)))
        server.tags = list(tags_result.scalars().all())

    db.add(server)
    await db.commit()
    await db.refresh(server)
    return server


async def get_servers(db: AsyncSession) -> list[Server]:
    result = await db.execute(select(Server))
    return list(result.scalars().all())


async def get_server(db: AsyncSession, server_id: uuid.UUID) -> Server | None:
    result = await db.execute(select(Server).where(Server.id == server_id))
    return result.scalar_one_or_none()


async def update_server(db: AsyncSession, server_id: uuid.UUID, data: ServerUpdate) -> Server | None:
    server = await get_server(db, server_id)
    if server is None:
        return None

    update_data = data.model_dump(exclude_none=True, exclude={"tag_ids"})
    for field, value in update_data.items():
        setattr(server, field, value)

    if data.tag_ids is not None:
        tags_result = await db.execute(select(Tag).where(Tag.id.in_(data.tag_ids)))
        server.tags = list(tags_result.scalars().all())

    server.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(server)
    return server


async def delete_server(db: AsyncSession, server_id: uuid.UUID) -> bool:
    server = await get_server(db, server_id)
    if server is None:
        return False
    await db.delete(server)
    await db.commit()
    return True


async def create_server_account(db: AsyncSession, data: ServerAccountCreate) -> ServerAccount:
    if data.auth_type == "vault":
        encrypted = ""
        vault_secret_id = data.vault_secret_id
    else:
        encrypted = encrypt_credential(data.credential or "")
        vault_secret_id = None

    account = ServerAccount(
        server_id=data.server_id,
        username=data.username,
        auth_type=data.auth_type,
        encrypted_credential=encrypted,
        vault_secret_id=vault_secret_id,
        credential_updated_at=datetime.now(timezone.utc),
    )
    db.add(account)
    await db.commit()
    await db.refresh(account)
    return account


async def get_server_accounts(db: AsyncSession, server_id: uuid.UUID) -> list[ServerAccount]:
    result = await db.execute(select(ServerAccount).where(ServerAccount.server_id == server_id))
    return list(result.scalars().all())


async def get_server_account(db: AsyncSession, account_id: uuid.UUID) -> ServerAccount | None:
    result = await db.execute(select(ServerAccount).where(ServerAccount.id == account_id))
    return result.scalar_one_or_none()


async def delete_server_account(db: AsyncSession, account_id: uuid.UUID) -> bool:
    account = await get_server_account(db, account_id)
    if account is None:
        return False
    await db.delete(account)
    await db.commit()
    return True


def _parse_import_rows(content: bytes, filename: str) -> list[dict[str, str]]:
    ext = filename.rsplit(".", 1)[-1].lower()
    if ext == "json":
        data = json.loads(content.decode("utf-8"))
        if not isinstance(data, list):
            raise ValueError("JSON import must be an array of objects")
        return data
    if ext == "csv":
        text = content.decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
        return list(reader)
    if ext == "xlsx":
        wb = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        ws = wb.active
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return []
        headers = [str(h).strip() if h is not None else "" for h in rows[0]]
        return [dict(zip(headers, (str(v) if v is not None else "" for v in row))) for row in rows[1:]]
    raise ValueError(f"Unsupported file format: .{ext}. Use json, csv, or xlsx.")


async def _get_or_create_group(db: AsyncSession, name: str) -> ServerGroup:
    result = await db.execute(select(ServerGroup).where(ServerGroup.name == name))
    group = result.scalar_one_or_none()
    if group is None:
        group = ServerGroup(name=name)
        db.add(group)
        await db.flush()
    return group


async def _get_or_create_tag(db: AsyncSession, name: str) -> Tag:
    result = await db.execute(select(Tag).where(Tag.name == name))
    tag = result.scalar_one_or_none()
    if tag is None:
        tag = Tag(name=name)
        db.add(tag)
        await db.flush()
    return tag


async def import_servers(db: AsyncSession, content: bytes, filename: str) -> tuple[int, list[str]]:
    rows = _parse_import_rows(content, filename)
    errors: list[str] = []
    servers: list[Server] = []

    for idx, row in enumerate(rows, start=1):
        try:
            hostname = str(row.get("hostname", "")).strip()
            ip_address = str(row.get("ip_address", "")).strip()
            port_raw = str(row.get("port", "22")).strip()
            os_type = str(row.get("os_type", "")).strip().lower()
            protocol = str(row.get("protocol", "")).strip().lower()

            if not hostname or not ip_address:
                raise ValueError("hostname and ip_address are required")
            if os_type not in ("linux", "windows", "unix", "etc"):
                raise ValueError(f"os_type must be one of linux/windows/unix/etc, got '{os_type}'")
            if protocol not in ("ssh", "telnet", "rdp"):
                raise ValueError(f"protocol must be one of ssh/telnet/rdp, got '{protocol}'")

            port = int(port_raw)
            description = str(row.get("description", "")).strip() or None

            group_id = None
            group_name = str(row.get("group_name", "")).strip()
            if group_name:
                group = await _get_or_create_group(db, group_name)
                group_id = group.id

            tag_names_raw = str(row.get("tag_names", "")).strip()
            tags: list[Tag] = []
            if tag_names_raw:
                for t in tag_names_raw.split(","):
                    t = t.strip()
                    if t:
                        tags.append(await _get_or_create_tag(db, t))

            server = Server(
                hostname=hostname,
                ip_address=ip_address,
                port=port,
                os_type=os_type,
                protocol=protocol,
                description=description,
                group_id=group_id,
                tags=tags,
            )
            servers.append(server)
        except Exception as exc:
            errors.append(f"Row {idx}: {exc}")

    if servers:
        db.add_all(servers)
        await db.commit()

    return len(servers), errors


async def assign_user_accounts(
    db: AsyncSession,
    user_id: uuid.UUID,
    server_account_ids: list[uuid.UUID],
) -> None:
    user_result = await db.execute(select(User).where(User.id == user_id))
    user = user_result.scalar_one_or_none()
    if user is None:
        raise ValueError("User not found")

    accounts_result = await db.execute(
        select(ServerAccount).where(ServerAccount.id.in_(server_account_ids))
    )
    accounts = list(accounts_result.scalars().all())

    await db.execute(
        user_server_accounts.delete().where(user_server_accounts.c.user_id == user_id)
    )
    for account in accounts:
        await db.execute(
            user_server_accounts.insert().values(user_id=user_id, server_account_id=account.id)
        )

    await db.commit()
