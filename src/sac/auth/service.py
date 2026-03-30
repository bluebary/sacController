import uuid
from datetime import datetime, timezone

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sac.auth import jwt as jwt_module
from sac.auth.mfa import (
    generate_email_code,
    send_email_code,
    store_email_code,
)
from sac.auth.models import PasswordHistory, User
from sac.auth.password_policy import (
    check_account_lockout,
    check_password_reuse,
    record_failed_attempt,
    reset_failed_attempts,
    validate_password_complexity,
)
from sac.auth.schemas import UserCreate
from sac.core.redis import get_redis

_ph = PasswordHasher()

MFA_SESSION_TTL = 300  # 5 minutes


async def create_user(db: AsyncSession, data: UserCreate) -> User:
    errors = validate_password_complexity(data.password)
    if errors:
        raise ValueError("; ".join(errors))

    result = await db.execute(select(User).where(User.username == data.username))
    if result.scalar_one_or_none():
        raise ValueError("Username already exists")

    password_hash = _ph.hash(data.password)
    user = User(
        username=data.username,
        email=data.email,
        password_hash=password_hash,
        mfa_email_enabled=data.mfa_email_enabled,
        password_changed_at=datetime.now(timezone.utc),
    )
    db.add(user)
    await db.flush()

    history = PasswordHistory(user_id=user.id, password_hash=password_hash)
    db.add(history)
    await db.commit()
    await db.refresh(user)
    return user


async def authenticate_user(db: AsyncSession, username: str, password: str) -> User:
    result = await db.execute(select(User).where(User.username == username))
    user = result.scalar_one_or_none()
    if user is None:
        raise ValueError("Invalid credentials")

    if not user.is_active:
        raise ValueError("Account is disabled")

    if check_account_lockout(user):
        raise ValueError("Account is temporarily locked. Try again later.")

    try:
        _ph.verify(user.password_hash, password)
    except VerifyMismatchError:
        await record_failed_attempt(db, user)
        raise ValueError("Invalid credentials")

    await reset_failed_attempts(db, user)
    return user


async def store_mfa_session(user_id: uuid.UUID, mfa_type: str) -> str:
    session_token = str(uuid.uuid4())
    redis = get_redis()
    await redis.setex(f"mfa_session:{session_token}", MFA_SESSION_TTL, f"{user_id}:{mfa_type}")
    return session_token


async def resolve_mfa_session(session_token: str) -> tuple[uuid.UUID, str] | None:
    redis = get_redis()
    value = await redis.get(f"mfa_session:{session_token}")
    if value is None:
        return None
    parts = value.split(":", 1)
    if len(parts) != 2:
        return None
    return uuid.UUID(parts[0]), parts[1]


async def complete_mfa_session(session_token: str) -> None:
    redis = get_redis()
    await redis.delete(f"mfa_session:{session_token}")


async def get_user_by_id(db: AsyncSession, user_id: uuid.UUID) -> User | None:
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


async def change_password(db: AsyncSession, user: User, current_password: str, new_password: str) -> None:
    try:
        _ph.verify(user.password_hash, current_password)
    except VerifyMismatchError:
        raise ValueError("Current password is incorrect")

    errors = validate_password_complexity(new_password)
    if errors:
        raise ValueError("; ".join(errors))

    if await check_password_reuse(db, user.id, new_password):
        raise ValueError("Password was recently used. Choose a different password.")

    new_hash = _ph.hash(new_password)
    user.password_hash = new_hash
    user.password_changed_at = datetime.now(timezone.utc)

    history = PasswordHistory(user_id=user.id, password_hash=new_hash)
    db.add(history)
    await db.commit()


def build_token_response(user: User) -> dict[str, str]:
    role_names = [r.name for r in user.roles]
    access_token = jwt_module.create_access_token(user.id, role_names)
    refresh_token = jwt_module.create_refresh_token(user.id)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }
