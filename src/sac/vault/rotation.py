from __future__ import annotations

import asyncio
import logging
import secrets
import string
from datetime import datetime, timedelta, timezone

import asyncssh
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sac.alert.service import fire_event
from sac.assets.models import ServerAccount
from sac.core.database import async_session
from sac.vault.models import RotationSchedule
from sac.vault.service import decrypt_secret, encrypt_secret

logger = logging.getLogger(__name__)

# C1 fix: 특수문자 제거 — 쉘 메타문자에 의한 커맨드 인젝션 방지
_CHARSET = string.ascii_letters + string.digits


def _generate_password(length: int = 32) -> str:
    return "".join(secrets.choice(_CHARSET) for _ in range(length))


async def rotate_account_password(db: AsyncSession, schedule: RotationSchedule) -> None:
    account = schedule.server_account
    server = account.server

    new_password = _generate_password()

    try:
        old_credential = decrypt_secret(account.encrypted_credential)
        connect_kwargs: dict[str, object] = {
            "host": server.ip_address,
            "port": getattr(server, "port", 22),
            "username": account.username,
            "known_hosts": None,
        }
        if account.auth_type == "password":
            connect_kwargs["password"] = old_credential
        else:
            # C7 fix: client_keys는 파일 경로가 아닌 키 객체를 받음
            connect_kwargs["client_keys"] = [asyncssh.import_private_key(old_credential)]

        async with asyncssh.connect(**connect_kwargs) as conn:
            # C1 fix: echo 쉘 확장 대신 input= 파라미터로 stdin 직접 전달
            result = await conn.run(
                f"passwd --stdin {account.username}",
                input=new_password + "\n",
                check=False,
            )
            if result.exit_status != 0:
                result2 = await conn.run(
                    "chpasswd",
                    input=f"{account.username}:{new_password}\n",
                    check=False,
                )
                if result2.exit_status != 0:
                    raise RuntimeError("Failed to change password on remote host")

        account.encrypted_credential = encrypt_secret(new_password)
        account.credential_updated_at = datetime.now(timezone.utc)
        schedule.last_rotated = datetime.now(timezone.utc)
        schedule.next_rotation = datetime.now(timezone.utc) + timedelta(days=schedule.interval_days)
        await db.commit()

    except Exception as exc:
        await fire_event(
            "policy_violation",
            {
                "event": "rotation_failure",
                "server_account_id": str(account.id),
                "server": server.hostname,
                "username": account.username,
                "error": str(exc),
            },
        )
        raise


async def run_rotation_scheduler() -> None:
    while True:
        try:
            async with async_session() as db:
                now = datetime.now(timezone.utc)
                result = await db.execute(
                    select(RotationSchedule)
                    .where(RotationSchedule.is_active == True, RotationSchedule.next_rotation <= now)  # noqa: E712
                )
                schedules = result.scalars().all()
                for schedule in schedules:
                    try:
                        await rotate_account_password(db, schedule)
                    except Exception as exc:
                        logger.error(
                            "Password rotation failed for schedule %s: %s",
                            schedule.id,
                            exc,
                        )
        except Exception as exc:
            logger.error("Rotation scheduler error: %s", exc)
        await asyncio.sleep(3600)
