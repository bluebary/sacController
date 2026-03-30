"""
테스트 데이터 팩토리 — 실제 DB 세션에 데이터를 생성하는 헬퍼 함수.
factory-boy가 아닌 async 함수 기반으로 구현 (SQLAlchemy async 세션과 호환).
"""
from __future__ import annotations

import uuid

from argon2 import PasswordHasher
from sqlalchemy.ext.asyncio import AsyncSession

from sac.assets.models import Server, ServerAccount, ServerGroup, Tag
from sac.auth.models import PasswordHistory, User
from sac.audit.models import AccessLog, CommandLog
from sac.policy.models import CommandFilter, Policy
from sac.rbac.models import Permission, Role

_ph = PasswordHasher()

DEFAULT_PASSWORD = "TestP@ss1!"


async def make_role(
    db: AsyncSession,
    *,
    name: str = "test_role",
    is_system: bool = False,
    description: str | None = None,
) -> Role:
    role = Role(name=name, is_system=is_system, description=description)
    db.add(role)
    await db.flush()
    await db.refresh(role)
    return role


async def make_permission(
    db: AsyncSession,
    *,
    resource_type: str = "*",
    action: str = "*",
    resource_id: str | None = None,
) -> Permission:
    perm = Permission(resource_type=resource_type, action=action, resource_id=resource_id)
    db.add(perm)
    await db.flush()
    await db.refresh(perm)
    return perm


async def make_user(
    db: AsyncSession,
    *,
    username: str | None = None,
    email: str | None = None,
    password: str = DEFAULT_PASSWORD,
    is_active: bool = True,
    roles: list[Role] | None = None,
) -> User:
    _id = str(uuid.uuid4())[:8]
    username = username or f"user_{_id}"
    email = email or f"{username}@test.example"
    password_hash = _ph.hash(password)
    user = User(
        username=username,
        email=email,
        password_hash=password_hash,
        is_active=is_active,
    )
    if roles:
        user.roles = roles
    db.add(user)
    await db.flush()

    history = PasswordHistory(user_id=user.id, password_hash=password_hash)
    db.add(history)
    await db.flush()
    await db.refresh(user)
    return user


async def make_admin_user(
    db: AsyncSession,
    *,
    username: str | None = None,
) -> User:
    perm = await make_permission(db, resource_type="*", action="*")
    role = await make_role(db, name=f"super_admin_{uuid.uuid4().hex[:6]}", is_system=True)
    role.permissions = [perm]
    await db.flush()
    return await make_user(db, username=username, roles=[role])


async def make_server_group(
    db: AsyncSession,
    *,
    name: str | None = None,
) -> ServerGroup:
    name = name or f"group_{uuid.uuid4().hex[:6]}"
    group = ServerGroup(name=name)
    db.add(group)
    await db.flush()
    await db.refresh(group)
    return group


async def make_server(
    db: AsyncSession,
    *,
    hostname: str | None = None,
    ip_address: str = "10.0.0.1",
    port: int = 22,
    os_type: str = "linux",
    protocol: str = "ssh",
    group_id: uuid.UUID | None = None,
) -> Server:
    hostname = hostname or f"server_{uuid.uuid4().hex[:6]}"
    server = Server(
        hostname=hostname,
        ip_address=ip_address,
        port=port,
        os_type=os_type,
        protocol=protocol,
        group_id=group_id,
    )
    db.add(server)
    await db.flush()
    await db.refresh(server)
    return server


async def make_server_account(
    db: AsyncSession,
    *,
    server: Server,
    username: str = "root",
    auth_type: str = "password",
    encrypted_credential: str = "enc_test_cred",
) -> ServerAccount:
    account = ServerAccount(
        server_id=server.id,
        username=username,
        auth_type=auth_type,
        encrypted_credential=encrypted_credential,
    )
    db.add(account)
    await db.flush()
    await db.refresh(account)
    return account


async def make_tag(
    db: AsyncSession,
    *,
    name: str | None = None,
) -> Tag:
    name = name or f"tag_{uuid.uuid4().hex[:6]}"
    tag = Tag(name=name)
    db.add(tag)
    await db.flush()
    await db.refresh(tag)
    return tag


async def make_policy(
    db: AsyncSession,
    *,
    name: str | None = None,
    conditions: str = "{}",
    effect: str = "allow",
    priority: int = 0,
    is_active: bool = True,
) -> Policy:
    name = name or f"policy_{uuid.uuid4().hex[:6]}"
    policy = Policy(
        name=name,
        conditions=conditions,
        effect=effect,
        priority=priority,
        is_active=is_active,
    )
    db.add(policy)
    await db.flush()
    await db.refresh(policy)
    return policy


async def make_command_filter(
    db: AsyncSession,
    *,
    pattern: str = r"rm\s+-rf",
    filter_type: str = "blacklist",
    action: str = "block",
    is_active: bool = True,
) -> CommandFilter:
    cf = CommandFilter(
        pattern=pattern,
        filter_type=filter_type,
        action=action,
        is_active=is_active,
    )
    db.add(cf)
    await db.flush()
    await db.refresh(cf)
    return cf


async def make_access_log(
    db: AsyncSession,
    *,
    user_id: uuid.UUID | None = None,
    server_id: uuid.UUID | None = None,
    action: str = "login",
    result: str = "success",
    ip_address: str = "127.0.0.1",
) -> AccessLog:
    log = AccessLog(
        user_id=user_id,
        server_id=server_id,
        action=action,
        result=result,
        ip_address=ip_address,
    )
    db.add(log)
    await db.flush()
    await db.refresh(log)
    return log


async def make_command_log(
    db: AsyncSession,
    *,
    session_id: str | None = None,
    user_id: uuid.UUID,
    server_id: uuid.UUID,
    command: str = "ls -la",
) -> CommandLog:
    session_id = session_id or str(uuid.uuid4())
    log = CommandLog(
        session_id=session_id,
        user_id=user_id,
        server_id=server_id,
        command=command,
    )
    db.add(log)
    await db.flush()
    await db.refresh(log)
    return log
