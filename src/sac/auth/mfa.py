import base64
import io
import secrets
import string
import uuid

import aiosmtplib
import pyotp
import qrcode
from email.mime.text import MIMEText

from sac.config import settings
from sac.core.redis import get_redis

EMAIL_CODE_TTL = 300  # 5 minutes


def generate_totp_secret() -> str:
    return pyotp.random_base32()


def generate_qr_uri(secret: str, username: str, issuer: str = "SAC") -> str:
    totp = pyotp.TOTP(secret)
    return totp.provisioning_uri(name=username, issuer_name=issuer)


def generate_qr_image_b64(secret: str, username: str) -> str:
    uri = generate_qr_uri(secret, username)
    img = qrcode.make(uri)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def verify_totp(secret: str, code: str) -> bool:
    totp = pyotp.TOTP(secret)
    return totp.verify(code, valid_window=1)


def generate_recovery_codes(count: int = 10) -> list[str]:
    alphabet = string.ascii_uppercase + string.digits
    return [
        "-".join("".join(secrets.choice(alphabet) for _ in range(5)) for _ in range(2))
        for _ in range(count)
    ]


def encrypt_totp_secret(secret: str) -> str:
    """C6 fix: TOTP 시크릿을 AES-256-GCM으로 암호화하여 DB에 저장."""
    from sac.vault.service import encrypt_secret
    return encrypt_secret(secret)


def decrypt_totp_secret(encrypted: str) -> str:
    """C6 fix: DB에서 읽은 암호화된 TOTP 시크릿을 복호화."""
    from sac.vault.service import decrypt_secret
    return decrypt_secret(encrypted)


def generate_email_code() -> str:
    return "".join(str(secrets.randbelow(10)) for _ in range(6))


def _email_code_key(user_id: uuid.UUID) -> str:
    return f"mfa:email:{user_id}"


async def store_email_code(user_id: uuid.UUID, code: str) -> None:
    redis = get_redis()
    await redis.setex(_email_code_key(user_id), EMAIL_CODE_TTL, code)


async def verify_email_code(user_id: uuid.UUID, code: str) -> bool:
    redis = get_redis()
    stored = await redis.get(_email_code_key(user_id))
    if stored is None:
        return False
    if stored == code:
        await redis.delete(_email_code_key(user_id))
        return True
    return False


async def send_email_code(email: str, code: str) -> None:
    msg = MIMEText(f"Your SAC verification code is: {code}\n\nThis code expires in 5 minutes.")
    msg["Subject"] = "SAC Verification Code"
    msg["From"] = settings.smtp_from
    msg["To"] = email

    smtp = aiosmtplib.SMTP(
        hostname=settings.smtp_host,
        port=settings.smtp_port,
        use_tls=settings.smtp_tls,
    )
    async with smtp:
        if settings.smtp_username and settings.smtp_password:
            await smtp.login(settings.smtp_username, settings.smtp_password)
        await smtp.send_message(msg)
