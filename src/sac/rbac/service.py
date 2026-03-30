import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sac.rbac.models import Permission, Role, role_permissions
from sac.rbac.schemas import PermissionCreate, RoleCreate


async def create_role(db: AsyncSession, data: RoleCreate) -> Role:
    role = Role(**data.model_dump())
    db.add(role)
    await db.commit()
    await db.refresh(role)
    return role


async def get_roles(db: AsyncSession) -> list[Role]:
    result = await db.execute(select(Role))
    return list(result.scalars().all())


async def get_role(db: AsyncSession, role_id: uuid.UUID) -> Role | None:
    result = await db.execute(select(Role).where(Role.id == role_id))
    return result.scalar_one_or_none()


async def delete_role(db: AsyncSession, role_id: uuid.UUID) -> bool:
    role = await get_role(db, role_id)
    if role is None:
        return False
    await db.delete(role)
    await db.commit()
    return True


async def create_permission(db: AsyncSession, data: PermissionCreate) -> Permission:
    perm = Permission(**data.model_dump())
    db.add(perm)
    await db.commit()
    await db.refresh(perm)
    return perm


async def get_permissions(db: AsyncSession) -> list[Permission]:
    result = await db.execute(select(Permission))
    return list(result.scalars().all())


async def get_permission(db: AsyncSession, perm_id: uuid.UUID) -> Permission | None:
    result = await db.execute(select(Permission).where(Permission.id == perm_id))
    return result.scalar_one_or_none()


async def delete_permission(db: AsyncSession, perm_id: uuid.UUID) -> bool:
    perm = await get_permission(db, perm_id)
    if perm is None:
        return False
    await db.delete(perm)
    await db.commit()
    return True


async def assign_role_permissions(
    db: AsyncSession, role_id: uuid.UUID, permission_ids: list[uuid.UUID]
) -> Role | None:
    role = await get_role(db, role_id)
    if role is None:
        return None

    perms_result = await db.execute(select(Permission).where(Permission.id.in_(permission_ids)))
    role.permissions = list(perms_result.scalars().all())
    await db.commit()
    await db.refresh(role)
    return role


async def assign_user_roles(
    db: AsyncSession, user_id: uuid.UUID, role_ids: list[uuid.UUID]
) -> None:
    from sac.auth.models import User, user_roles
    user_result = await db.execute(select(User).where(User.id == user_id))
    user = user_result.scalar_one_or_none()
    if user is None:
        raise ValueError("User not found")

    roles_result = await db.execute(select(Role).where(Role.id.in_(role_ids)))
    user.roles = list(roles_result.scalars().all())
    await db.commit()


def check_permission(
    user_id: uuid.UUID,
    resource_type: str,
    resource_id: str | None,
    action: str,
    roles: list[Role],
) -> bool:
    for role in roles:
        for perm in role.permissions:
            if perm.resource_type == "*" and perm.action == "*":
                return True
            if perm.resource_type != resource_type and perm.resource_type != "*":
                continue
            if perm.action != action and perm.action != "*":
                continue
            if perm.resource_id is not None and resource_id is not None:
                if perm.resource_id != resource_id:
                    continue
            return True
    return False
