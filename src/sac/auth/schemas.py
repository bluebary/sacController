import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr


class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    mfa_email_enabled: bool = False


class RoleSimple(BaseModel):
    id: uuid.UUID
    name: str

    model_config = {"from_attributes": True}


class UserResponse(BaseModel):
    id: uuid.UUID
    username: str
    email: str
    is_active: bool
    mfa_totp_enabled: bool
    mfa_email_enabled: bool
    created_at: datetime
    roles: list[RoleSimple] = []

    model_config = {"from_attributes": True}


class LoginRequest(BaseModel):
    username: str
    password: str


class MFAChallengeResponse(BaseModel):
    mfa_required: bool
    mfa_type: str
    session_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TOTPSetupResponse(BaseModel):
    secret: str
    qr_image_b64: str
    provisioning_uri: str


class TOTPVerifyRequest(BaseModel):
    code: str
    session_token: str


class EmailMFAVerifyRequest(BaseModel):
    code: str
    session_token: str


class RefreshRequest(BaseModel):
    refresh_token: str


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str
