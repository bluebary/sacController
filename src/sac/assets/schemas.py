import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, model_validator
from typing_extensions import Self


class ServerGroupCreate(BaseModel):
    name: str
    description: str | None = None
    parent_id: uuid.UUID | None = None


class ServerGroupResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    parent_id: uuid.UUID | None
    created_at: datetime

    model_config = {"from_attributes": True}


class TagCreate(BaseModel):
    name: str


class TagResponse(BaseModel):
    id: uuid.UUID
    name: str

    model_config = {"from_attributes": True}


class ServerCreate(BaseModel):
    hostname: str
    ip_address: str
    port: int
    os_type: Literal["linux", "windows", "unix", "etc"]
    protocol: Literal["ssh", "telnet", "rdp"]
    description: str | None = None
    group_id: uuid.UUID | None = None
    tag_ids: list[uuid.UUID] = []


class ServerUpdate(BaseModel):
    hostname: str | None = None
    ip_address: str | None = None
    port: int | None = None
    os_type: str | None = None
    protocol: str | None = None
    description: str | None = None
    group_id: uuid.UUID | None = None
    tag_ids: list[uuid.UUID] | None = None


class ServerResponse(BaseModel):
    id: uuid.UUID
    hostname: str
    ip_address: str
    port: int
    os_type: str
    protocol: str
    description: str | None
    status: str
    group_id: uuid.UUID | None
    tags: list[TagResponse]
    created_at: datetime

    model_config = {"from_attributes": True}


class ServerAccountCreate(BaseModel):
    server_id: uuid.UUID
    username: str
    auth_type: Literal["password", "key", "vault"]
    credential: str | None = None
    vault_secret_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def validate_credential_or_vault(self) -> Self:
        if self.auth_type == "vault":
            if self.vault_secret_id is None:
                raise ValueError("vault_secret_id is required when auth_type is 'vault'")
        else:
            if not self.credential:
                raise ValueError("credential is required when auth_type is 'password' or 'key'")
        return self


class ServerAccountResponse(BaseModel):
    id: uuid.UUID
    server_id: uuid.UUID
    username: str
    auth_type: str
    vault_secret_id: uuid.UUID | None
    credential_updated_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ServerImportResponse(BaseModel):
    total: int
    created: int
    errors: list[str]


class UserAccountMappingRequest(BaseModel):
    user_id: uuid.UUID
    server_account_ids: list[uuid.UUID]


class ConnectionTestResponse(BaseModel):
    success: bool
    message: str
