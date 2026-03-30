from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel


class AccessLogOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID | None
    server_id: uuid.UUID | None
    action: str
    result: str
    detail: str | None
    ip_address: str | None
    user_agent: str | None
    timestamp: datetime

    model_config = {"from_attributes": True}


class CommandLogOut(BaseModel):
    id: uuid.UUID
    session_id: str
    user_id: uuid.UUID
    server_id: uuid.UUID
    command: str
    timestamp: datetime

    model_config = {"from_attributes": True}


class PaginatedAccessLogs(BaseModel):
    total: int
    items: list[AccessLogOut]


class PaginatedCommandLogs(BaseModel):
    total: int
    items: list[CommandLogOut]
