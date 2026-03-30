import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from sac.auth.models import User
from sac.core.database import get_db
from sac.core.dependencies import require_roles
from sac.rbac import service
from sac.rbac.schemas import (
    PermissionCreate,
    PermissionResponse,
    RoleCreate,
    RolePermissionsUpdate,
    RoleResponse,
    UserRolesUpdate,
)

router = APIRouter(prefix="/api/rbac", tags=["rbac"])


@router.post("/roles", response_model=RoleResponse, status_code=status.HTTP_201_CREATED)
async def create_role(
    data: RoleCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("super_admin")),
) -> RoleResponse:
    role = await service.create_role(db, data)
    return RoleResponse.model_validate(role)


@router.get("/roles", response_model=list[RoleResponse])
async def list_roles(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("super_admin", "admin")),
) -> list[RoleResponse]:
    roles = await service.get_roles(db)
    return [RoleResponse.model_validate(r) for r in roles]


@router.delete("/roles/{role_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_role(
    role_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("super_admin")),
) -> None:
    if not await service.delete_role(db, role_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")


@router.post("/permissions", response_model=PermissionResponse, status_code=status.HTTP_201_CREATED)
async def create_permission(
    data: PermissionCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("super_admin")),
) -> PermissionResponse:
    perm = await service.create_permission(db, data)
    return PermissionResponse.model_validate(perm)


@router.get("/permissions", response_model=list[PermissionResponse])
async def list_permissions(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("super_admin", "admin")),
) -> list[PermissionResponse]:
    perms = await service.get_permissions(db)
    return [PermissionResponse.model_validate(p) for p in perms]


@router.delete("/permissions/{perm_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_permission(
    perm_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("super_admin")),
) -> None:
    if not await service.delete_permission(db, perm_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Permission not found")


@router.put("/roles/{role_id}/permissions", response_model=RoleResponse)
async def assign_role_permissions(
    role_id: uuid.UUID,
    data: RolePermissionsUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("super_admin")),
) -> RoleResponse:
    role = await service.assign_role_permissions(db, role_id, data.permission_ids)
    if role is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")
    return RoleResponse.model_validate(role)


@router.put("/users/{user_id}/roles", status_code=status.HTTP_204_NO_CONTENT)
async def assign_user_roles(
    user_id: uuid.UUID,
    data: UserRolesUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("super_admin", "admin")),
) -> None:
    try:
        await service.assign_user_roles(db, user_id, data.role_ids)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
