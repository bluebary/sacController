from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from sac.auth import jwt as jwt_module
from sac.auth import service
from sac.auth.mfa import (
    decrypt_totp_secret,
    encrypt_totp_secret,
    generate_email_code,
    generate_qr_image_b64,
    generate_totp_secret,
    send_email_code,
    store_email_code,
    verify_email_code,
    verify_totp,
)
from sac.auth.models import User
from sac.auth.schemas import (
    EmailMFAVerifyRequest,
    LoginRequest,
    MFAChallengeResponse,
    PasswordChangeRequest,
    RefreshRequest,
    TOTPSetupResponse,
    TOTPVerifyRequest,
    TokenResponse,
    UserCreate,
    UserResponse,
)
from sac.core.database import get_db
from sac.core.dependencies import get_current_user, require_roles

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    data: UserCreate,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(require_roles("super_admin", "admin")),
) -> User:
    try:
        user = await service.create_user(db, data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    return user


@router.post("/login")
async def login(
    data: LoginRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse | MFAChallengeResponse:
    try:
        user = await service.authenticate_user(db, data.username, data.password)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))

    if user.mfa_totp_enabled:
        session_token = await service.store_mfa_session(user.id, "totp")
        return MFAChallengeResponse(mfa_required=True, mfa_type="totp", session_token=session_token)

    if user.mfa_email_enabled:
        code = generate_email_code()
        await store_email_code(user.id, code)
        await send_email_code(user.email, code)
        session_token = await service.store_mfa_session(user.id, "email")
        return MFAChallengeResponse(mfa_required=True, mfa_type="email", session_token=session_token)

    tokens = service.build_token_response(user)
    return TokenResponse(**tokens)


@router.post("/mfa/totp/setup", response_model=TOTPSetupResponse)
async def totp_setup(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TOTPSetupResponse:
    secret = generate_totp_secret()
    # C6 fix: TOTP 시크릿을 AES-256-GCM으로 암호화하여 저장
    current_user.mfa_totp_secret = encrypt_totp_secret(secret)
    await db.commit()
    return TOTPSetupResponse(
        secret=secret,
        qr_image_b64=generate_qr_image_b64(secret, current_user.username),
        provisioning_uri=f"otpauth://totp/SAC:{current_user.username}?secret={secret}&issuer=SAC",
    )


@router.post("/mfa/totp/verify", response_model=TokenResponse)
async def totp_verify(
    data: TOTPVerifyRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    resolved = await service.resolve_mfa_session(data.session_token)
    if resolved is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired MFA session")

    user_id, mfa_type = resolved
    if mfa_type != "totp":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="MFA type mismatch")

    user = await service.get_user_by_id(db, user_id)
    if user is None or user.mfa_totp_secret is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    # C6 fix: DB에서 읽은 암호화된 시크릿을 복호화한 후 검증
    if not verify_totp(decrypt_totp_secret(user.mfa_totp_secret), data.code):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid TOTP code")

    if not user.mfa_totp_enabled:
        user.mfa_totp_enabled = True
        await db.commit()

    await service.complete_mfa_session(data.session_token)
    tokens = service.build_token_response(user)
    return TokenResponse(**tokens)


@router.post("/mfa/email/verify", response_model=TokenResponse)
async def email_mfa_verify(
    data: EmailMFAVerifyRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    resolved = await service.resolve_mfa_session(data.session_token)
    if resolved is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired MFA session")

    user_id, mfa_type = resolved
    if mfa_type != "email":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="MFA type mismatch")

    if not await verify_email_code(user_id, data.code):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired email code")

    user = await service.get_user_by_id(db, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    await service.complete_mfa_session(data.session_token)
    tokens = service.build_token_response(user)
    return TokenResponse(**tokens)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    data: RefreshRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    try:
        payload = jwt_module.verify_token(data.refresh_token)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))

    if payload.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")

    if await jwt_module.is_token_blacklisted(data.refresh_token):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has been revoked")

    await jwt_module.blacklist_token(data.refresh_token)

    import uuid as uuid_mod
    user_id = uuid_mod.UUID(str(payload["sub"]))
    user = await service.get_user_by_id(db, user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")

    tokens = service.build_token_response(user)
    return TokenResponse(**tokens)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    current_user: User = Depends(get_current_user),
) -> None:
    pass


@router.get("/me", response_model=UserResponse)
async def me(
    current_user: User = Depends(get_current_user),
) -> User:
    return current_user


@router.put("/password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    data: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    try:
        await service.change_password(db, current_user, data.current_password, data.new_password)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
