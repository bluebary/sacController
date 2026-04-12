import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel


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
    auth_type: Literal["password", "key"]
    credential: str


class ServerAccountResponse(BaseModel):
    id: uuid.UUID
    server_id: uuid.UUID
    username: str
    auth_type: str
    created_at: datetime

    model_config = {"from_attributes": True}


class UserAccountMappingRequest(BaseModel):
    user_id: uuid.UUID
    server_account_ids: list[uuid.UUID]


class ConnectionTestResponse(BaseModel):
    success: bool
    message: str
