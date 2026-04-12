from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.asymmetric.types import PrivateKeyTypes

from sac.config import settings
from sac.core.redis import get_redis

ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_DAYS = 7
ALGORITHM = "RS256"

_private_key: PrivateKeyTypes | None = None
_public_key: Any = None


def _get_keys() -> tuple[PrivateKeyTypes, Any]:
    global _private_key, _public_key
    if _private_key is not None and _public_key is not None:
        return _private_key, _public_key

    if settings.jwt_private_key:
        pem_str = settings.jwt_private_key.replace("\\n", "\n")
        _private_key = serialization.load_pem_private_key(
            pem_str.encode(),
            password=None,
        )
        _public_key = _private_key.public_key()
    else:
        rsa_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
        )
        _private_key = rsa_key
        _public_key = rsa_key.public_key()

    return _private_key, _public_key


def _get_private_key_pem() -> bytes:
    private_key, _ = _get_keys()
    return private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.TraditionalOpenSSL,
        encryption_algorithm=serialization.NoEncryption(),
    )


def _get_public_key_pem() -> bytes:
    _, public_key = _get_keys()
    result: bytes = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return result


def create_access_token(user_id: uuid.UUID, roles: list[str]) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "roles": roles,
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(payload, _get_private_key_pem(), algorithm=ALGORITHM)


def create_refresh_token(user_id: uuid.UUID) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "type": "refresh",
        "iat": now,
        "exp": now + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(payload, _get_private_key_pem(), algorithm=ALGORITHM)


def verify_token(token: str) -> dict[str, Any]:
    try:
        payload: dict[str, Any] = jwt.decode(token, _get_public_key_pem(), algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise ValueError("Token has expired")
    except jwt.InvalidTokenError as e:
        raise ValueError(f"Invalid token: {e}")


async def blacklist_token(token: str) -> None:
    try:
        payload = verify_token(token)
    except ValueError:
        return
    jti = str(payload.get("jti", ""))
    exp = payload.get("exp")
    if not jti:
        return
    redis = get_redis()
    ttl = 0
    if isinstance(exp, (int, float)):
        ttl = int(exp - datetime.now(timezone.utc).timestamp())
    if ttl > 0:
        await redis.setex(f"blacklist:{jti}", ttl, "1")


async def is_token_blacklisted(token: str) -> bool:
    try:
        payload = verify_token(token)
    except ValueError:
        return True
    jti = str(payload.get("jti", ""))
    if not jti:
        return False
    redis = get_redis()
    result = await redis.exists(f"blacklist:{jti}")
    return bool(result)
