from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from sac.audit.siem import configure_siem, get_es_client
from sac.auth.models import User
from sac.core.dependencies import require_roles

router = APIRouter(prefix="/api/settings/siem", tags=["siem"])


class SIEMConfig(BaseModel):
    hosts: list[str] = ["http://localhost:9200"]
    username: str | None = None
    password: str | None = None
    api_key: str | None = None
    access_index_prefix: str = "sac-access"
    command_index_prefix: str = "sac-command"


@router.get("")
async def get_siem_config(
    current_user: User = Depends(require_roles("admin")),
) -> dict[str, Any]:
    client = get_es_client()
    return {"configured": client is not None}


@router.put("")
async def update_siem_config(
    body: SIEMConfig,
    current_user: User = Depends(require_roles("admin")),
) -> dict[str, str]:
    configure_siem(body.model_dump(exclude_none=True))
    return {"status": "configured"}
