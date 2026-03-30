import re
import uuid
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sac.auth.models import PasswordHistory, User

_ph = PasswordHasher()

MAX_AGE_DAYS = 90
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 30
HISTORY_COUNT = 5


def validate_password_complexity(password: str) -> list[str]:
    errors: list[str] = []
    if len(password) < 8:
        errors.append("Password must be at least 8 characters long.")
    if not re.search(r"[A-Z]", password):
        errors.append("Password must contain at least one uppercase letter.")
    if not re.search(r"[a-z]", password):
        errors.append("Password must contain at least one lowercase letter.")
    if not re.search(r"\d", password):
        errors.append("Password must contain at least one digit.")
    if not re.search(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>\/?]", password):
        errors.append("Password must contain at least one special character.")
    return errors


async def check_password_reuse(
    db: AsyncSession,
    user_id: uuid.UUID,
    new_password: str,
    history_count: int = HISTORY_COUNT,
) -> bool:
    result = await db.execute(
        select(PasswordHistory)
        .where(PasswordHistory.user_id == user_id)
        .order_by(PasswordHistory.created_at.desc())
        .limit(history_count)
    )
    history = result.scalars().all()
    for record in history:
        try:
            _ph.verify(record.password_hash, new_password)
            return True
        except Exception:
            pass
    return False


def check_password_expiry(user: User) -> bool:
    if user.password_changed_at is None:
        return True
    changed_at = user.password_changed_at
    if changed_at.tzinfo is None:
        changed_at = changed_at.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc) > changed_at + timedelta(days=MAX_AGE_DAYS)


def check_account_lockout(user: User) -> bool:
    if user.locked_until is None:
        return False
    locked_until = user.locked_until
    if locked_until.tzinfo is None:
        locked_until = locked_until.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc) < locked_until


async def record_failed_attempt(db: AsyncSession, user: User) -> None:
    user.failed_login_attempts += 1
    if user.failed_login_attempts >= MAX_FAILED_ATTEMPTS:
        user.locked_until = datetime.now(timezone.utc) + timedelta(minutes=LOCKOUT_MINUTES)
    await db.commit()


async def reset_failed_attempts(db: AsyncSession, user: User) -> None:
    user.failed_login_attempts = 0
    user.locked_until = None
    await db.commit()
