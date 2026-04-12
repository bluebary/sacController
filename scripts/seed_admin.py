"""
어드민 계정 + 역할 시드 스크립트

사용법:
    uv run python scripts/seed_admin.py
"""

import asyncio
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

# 프로젝트 루트를 sys.path에 추가
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from dotenv import load_dotenv  # type: ignore

load_dotenv(".env", override=True)

from argon2 import PasswordHasher
from sqlalchemy import insert, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from sac.assets.models import Server, ServerAccount, Tag  # noqa: E402
from sac.auth.models import User  # noqa: E402
from sac.rbac.models import Permission, Role  # noqa: E402

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "123Qwe!@#"
ADMIN_ROLE_NAME = "admin"


async def seed() -> None:
    database_url = os.environ["DATABASE_URL"]
    engine = create_async_engine(database_url, echo=False)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    ph = PasswordHasher()
    password_hash = ph.hash(ADMIN_PASSWORD)

    async with session_factory() as db:
        # 1. admin 역할 생성 또는 조회
        result = await db.execute(select(Role).where(Role.name == ADMIN_ROLE_NAME))
        role = result.scalar_one_or_none()
        if role is None:
            role = Role(name=ADMIN_ROLE_NAME, description="시스템 관리자", is_system=True)
            db.add(role)
            await db.flush()
            print(f"[OK] Role '{ADMIN_ROLE_NAME}' 생성")
        else:
            print(f"[--] Role '{ADMIN_ROLE_NAME}' 이미 존재")

        # 2. 슈퍼 권한(* : *) 생성 또는 조회
        result = await db.execute(
            select(Permission).where(
                Permission.resource_type == "*",
                Permission.action == "*",
            )
        )
        perm = result.scalar_one_or_none()
        if perm is None:
            perm = Permission(resource_type="*", resource_id=None, action="*")
            db.add(perm)
            await db.flush()
            print("[OK] Permission '*:*' 생성")
        else:
            print("[--] Permission '*:*' 이미 존재")

        # 역할에 권한 연결 (Role.permissions은 lazy=selectin으로 이미 로드됨)
        if perm not in role.permissions:
            role.permissions.append(perm)
            print("[OK] admin 역할에 '*:*' 권한 연결")
        else:
            print("[--] admin 역할에 '*:*' 권한 이미 연결됨")

        await db.flush()

        # 3. admin 사용자 생성 또는 업데이트
        result = await db.execute(select(User).where(User.username == ADMIN_USERNAME))
        user = result.scalar_one_or_none()
        if user is None:
            user = User(
                username=ADMIN_USERNAME,
                email="admin@localhost",
                password_hash=password_hash,
                is_active=True,
                mfa_totp_enabled=False,
                mfa_email_enabled=False,
                password_changed_at=datetime.now(timezone.utc),
            )
            db.add(user)
            await db.flush()
            print(f"[OK] User '{ADMIN_USERNAME}' 생성 (비밀번호: {ADMIN_PASSWORD})")
        else:
            user.password_hash = password_hash
            user.is_active = True
            user.failed_login_attempts = 0
            user.locked_until = None
            await db.flush()
            print(f"[--] User '{ADMIN_USERNAME}' 이미 존재 — 비밀번호 및 잠금 초기화")

        # 4. user_roles 연결 — 직접 raw SQL (lazy load 문제 우회)
        existing = await db.execute(
            text("SELECT 1 FROM user_roles WHERE user_id = :uid AND role_id = :rid"),
            {"uid": str(user.id), "rid": str(role.id)},
        )
        if existing.first() is None:
            await db.execute(
                text("INSERT INTO user_roles (user_id, role_id) VALUES (:uid, :rid)"),
                {"uid": str(user.id), "rid": str(role.id)},
            )
            print(f"[OK] '{ADMIN_USERNAME}' 에 '{ADMIN_ROLE_NAME}' 역할 할당")
        else:
            print(f"[--] '{ADMIN_USERNAME}' 에 '{ADMIN_ROLE_NAME}' 역할 이미 할당됨")

        # 5. linux-target 테스트 서버 등록
        result = await db.execute(select(Server).where(Server.hostname == "linux-target"))
        server = result.scalar_one_or_none()
        if server is None:
            # 태그
            result = await db.execute(select(Tag).where(Tag.name == "test"))
            tag = result.scalar_one_or_none()
            if tag is None:
                tag = Tag(name="test")
                db.add(tag)
                await db.flush()

            server = Server(
                hostname="linux-target",
                ip_address="linux-target",  # docker 내부 서비스명으로 접근
                port=22,
                os_type="linux",
                protocol="ssh",
                status="unknown",
                description="docker-compose 테스트용 Ubuntu 22.04 컨테이너 (포트 13322)",
                tags=[tag],
            )
            db.add(server)
            await db.flush()

            account = ServerAccount(
                server_id=server.id,
                username="testuser",
                auth_type="password",
                encrypted_credential="testpassword",  # 실제 운영에서는 암호화 필요
            )
            db.add(account)
            await db.flush()
            print("[OK] Server 'linux-target' 및 계정 'testuser' 생성")
        else:
            print("[--] Server 'linux-target' 이미 존재")

        await db.commit()

    await engine.dispose()
    print("\n✓ 시드 완료")
    print(f"  URL:    http://localhost:5173")
    print(f"  계정:   {ADMIN_USERNAME} / {ADMIN_PASSWORD}")


if __name__ == "__main__":
    asyncio.run(seed())
