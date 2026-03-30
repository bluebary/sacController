import uuid
from datetime import datetime

from pydantic import BaseModel


class RoleCreate(BaseModel):
    name: str
    description: str | None = None
    is_system: bool = False


class RoleResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    is_system: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class PermissionCreate(BaseModel):
    resource_type: str
    resource_id: str | None = None
    action: str


class PermissionResponse(BaseModel):
    id: uuid.UUID
    resource_type: str
    resource_id: str | None
    action: str

    model_config = {"from_attributes": True}


class RolePermissionsUpdate(BaseModel):
    permission_ids: list[uuid.UUID]


class UserRolesUpdate(BaseModel):
    role_ids: list[uuid.UUID]
