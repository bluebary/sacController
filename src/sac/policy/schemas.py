import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class PolicyConditions(BaseModel):
    ip_range: str | None = None
    server_group_id: uuid.UUID | None = None
    roles: list[str] | None = None


class PolicyCreate(BaseModel):
    name: str
    conditions: PolicyConditions = PolicyConditions()
    effect: Literal["allow", "deny"]
    priority: int = 0
    is_active: bool = True


class PolicyUpdate(BaseModel):
    name: str | None = None
    conditions: PolicyConditions | None = None
    effect: Literal["allow", "deny"] | None = None
    priority: int | None = None
    is_active: bool | None = None


class PolicyResponse(BaseModel):
    id: uuid.UUID
    name: str
    conditions: dict[str, object]
    effect: str
    priority: int
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
