import uuid

from fastapi import WebSocket
from sqlalchemy.ext.asyncio import AsyncSession

from sac.auth import jwt as jwt_module
from sac.auth.models import User
from sac.assets.models import Server, ServerAccount, user_server_accounts
from sac.assets.service import decrypt_credential
from sac.core.database import async_session
from sac.policy import engine as policy_engine
from sac.rbac.service import check_permission
from sqlalchemy import select


async def verify_ws_auth(
    websocket: WebSocket,
    server_id: uuid.UUID,
    action: str = "connect",
) -> tuple[User, Server, ServerAccount]:
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4001)
        raise PermissionError("No token provided")

    if await jwt_module.is_token_blacklisted(token):
        await websocket.close(code=4001)
        raise PermissionError("Token revoked")

    try:
        payload = jwt_module.verify_token(token)
    except ValueError:
        await websocket.close(code=4001)
        raise PermissionError("Invalid token")

    if payload.get("type") != "access":
        await websocket.close(code=4001)
        raise PermissionError("Invalid token type")

    async with async_session() as db:
        user_id = uuid.UUID(str(payload["sub"]))
        user_result = await db.execute(select(User).where(User.id == user_id))
        user = user_result.scalar_one_or_none()

        if user is None or not user.is_active:
            await websocket.close(code=4003)
            raise PermissionError("User not found or inactive")

        if not check_permission(user.id, "server", str(server_id), action, user.roles):
            await websocket.close(code=4003)
            raise PermissionError("Permission denied")

        server_result = await db.execute(select(Server).where(Server.id == server_id))
        server = server_result.scalar_one_or_none()
        if server is None:
            await websocket.close(code=4004)
            raise PermissionError("Server not found")

        client_ip = websocket.client.host if websocket.client else "0.0.0.0"
        allowed = await policy_engine.evaluate(db, user, server, client_ip)
        if not allowed:
            await websocket.close(code=4003)
            raise PermissionError("Access denied by policy")

        account_result = await db.execute(
            select(ServerAccount)
            .join(user_server_accounts, ServerAccount.id == user_server_accounts.c.server_account_id)
            .where(
                user_server_accounts.c.user_id == user.id,
                ServerAccount.server_id == server_id,
            )
            .limit(1)
        )
        account = account_result.scalar_one_or_none()
        if account is None:
            await websocket.close(code=4003)
            raise PermissionError("No server account mapped for this user")

        db.expunge_all()
        return user, server, account
