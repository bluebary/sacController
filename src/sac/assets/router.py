import asyncio
import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from sac.assets import service
from sac.assets.schemas import (
    ConnectionTestResponse,
    ServerAccountCreate,
    ServerAccountResponse,
    ServerCreate,
    ServerGroupCreate,
    ServerGroupResponse,
    ServerImportResponse,
    ServerResponse,
    ServerUpdate,
    TagCreate,
    TagResponse,
    UserAccountMappingRequest,
)
from sac.auth.models import User
from sac.core.database import get_db
from sac.core.dependencies import get_current_user, require_permission

router = APIRouter(prefix="/api/assets", tags=["assets"])


@router.post("/server-groups", response_model=ServerGroupResponse, status_code=status.HTTP_201_CREATED)
async def create_group(
    data: ServerGroupCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("server_group", "write")),
) -> ServerGroupResponse:
    group = await service.create_server_group(db, data)
    return ServerGroupResponse.model_validate(group)


@router.get("/server-groups", response_model=list[ServerGroupResponse])
async def list_groups(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("server_group", "read")),
) -> list[ServerGroupResponse]:
    groups = await service.get_server_groups(db)
    return [ServerGroupResponse.model_validate(g) for g in groups]


@router.delete("/server-groups/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_group(
    group_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("server_group", "write")),
) -> None:
    if not await service.delete_server_group(db, group_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group not found")


@router.post("/tags", response_model=TagResponse, status_code=status.HTTP_201_CREATED)
async def create_tag(
    data: TagCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("tag", "write")),
) -> TagResponse:
    tag = await service.create_tag(db, data)
    return TagResponse.model_validate(tag)


@router.get("/tags", response_model=list[TagResponse])
async def list_tags(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("tag", "read")),
) -> list[TagResponse]:
    tags = await service.get_tags(db)
    return [TagResponse.model_validate(t) for t in tags]


@router.delete("/tags/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tag(
    tag_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("tag", "write")),
) -> None:
    if not await service.delete_tag(db, tag_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tag not found")


@router.post("/servers/import", response_model=ServerImportResponse, status_code=status.HTTP_200_OK)
async def import_servers(
    file: UploadFile,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("server", "write")),
) -> ServerImportResponse:
    if not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No file provided")
    ext = file.filename.rsplit(".", 1)[-1].lower()
    if ext not in ("json", "csv", "xlsx"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported file type. Use json, csv, or xlsx.")
    content = await file.read()
    try:
        created, errors = await service.import_servers(db, content, file.filename)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    return ServerImportResponse(total=created + len(errors), created=created, errors=errors)


@router.post("/servers", response_model=ServerResponse, status_code=status.HTTP_201_CREATED)
async def create_server(
    data: ServerCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("server", "write")),
) -> ServerResponse:
    server = await service.create_server(db, data)
    return ServerResponse.model_validate(server)


@router.get("/servers")
async def list_servers(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("server", "read")),
) -> dict:
    servers = await service.get_servers(db)
    items = [ServerResponse.model_validate(s) for s in servers]
    return {"total": len(items), "items": [s.model_dump() for s in items]}


@router.get("/servers/{server_id}", response_model=ServerResponse)
async def get_server(
    server_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("server", "read")),
) -> ServerResponse:
    server = await service.get_server(db, server_id)
    if server is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Server not found")
    return ServerResponse.model_validate(server)


@router.put("/servers/{server_id}", response_model=ServerResponse)
async def update_server(
    server_id: uuid.UUID,
    data: ServerUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("server", "write")),
) -> ServerResponse:
    server = await service.update_server(db, server_id, data)
    if server is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Server not found")
    return ServerResponse.model_validate(server)


@router.delete("/servers/{server_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_server(
    server_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("server", "write")),
) -> None:
    if not await service.delete_server(db, server_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Server not found")


@router.post("/servers/{server_id}/test-connection", response_model=ConnectionTestResponse)
async def test_connection(
    server_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("server", "read")),
) -> ConnectionTestResponse:
    server = await service.get_server(db, server_id)
    if server is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Server not found")

    if server.protocol == "ssh":
        import asyncssh
        try:
            conn = await asyncio.wait_for(
                asyncssh.connect(
                    server.ip_address,
                    port=server.port,
                    known_hosts=None,
                    username="test",
                    password="",
                ),
                timeout=5.0,
            )
            conn.close()
            return ConnectionTestResponse(success=True, message="Connected successfully")
        except asyncssh.PermissionDenied:
            return ConnectionTestResponse(success=True, message="SSH reachable (auth required)")
        except Exception as e:
            return ConnectionTestResponse(success=False, message=str(e))

    try:
        _reader, writer = await asyncio.wait_for(
            asyncio.open_connection(server.ip_address, server.port),
            timeout=5.0,
        )
        writer.close()
        return ConnectionTestResponse(success=True, message="Port reachable")
    except Exception as e:
        return ConnectionTestResponse(success=False, message=str(e))


@router.get("/servers/{server_id}/accounts", response_model=list[ServerAccountResponse])
async def list_server_accounts(
    server_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("server_account", "read")),
) -> list[ServerAccountResponse]:
    accounts = await service.get_server_accounts(db, server_id)
    return [ServerAccountResponse.model_validate(a) for a in accounts]


@router.post("/server-accounts", response_model=ServerAccountResponse, status_code=status.HTTP_201_CREATED)
async def create_server_account(
    data: ServerAccountCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("server_account", "write")),
) -> ServerAccountResponse:
    account = await service.create_server_account(db, data)
    return ServerAccountResponse.model_validate(account)


@router.delete("/server-accounts/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_server_account(
    account_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("server_account", "write")),
) -> None:
    if not await service.delete_server_account(db, account_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")


@router.put("/user-account-mappings", status_code=status.HTTP_204_NO_CONTENT)
async def assign_user_accounts(
    data: UserAccountMappingRequest,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("user_account_mapping", "write")),
) -> None:
    try:
        await service.assign_user_accounts(db, data.user_id, data.server_account_ids)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
