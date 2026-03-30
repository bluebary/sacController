from __future__ import annotations

import uuid

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from sac.audit import service as audit_service
from sac.auth import jwt as jwt_module

_AUTH_PATHS = {"/api/auth/login", "/api/auth/refresh", "/api/auth/logout"}
_AUDIT_STATUS_CODES = {401, 403}


class AuditMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)

        path = request.url.path
        ip = request.client.host if request.client else None
        user_agent = request.headers.get("user-agent")

        if path in _AUTH_PATHS:
            action = path.split("/")[-1]
            result = "success" if response.status_code < 400 else "failure"
            user_id = _extract_user_id(request)
            audit_service.log_access(
                user_id=user_id,
                server_id=None,
                action=f"auth:{action}",
                result=result,
                ip_address=ip,
                user_agent=user_agent,
            )
        elif response.status_code in _AUDIT_STATUS_CODES and path.startswith("/api/"):
            user_id = _extract_user_id(request)
            audit_service.log_access(
                user_id=user_id,
                server_id=None,
                action=f"api:{request.method}:{path}",
                result="denied",
                detail=f"HTTP {response.status_code}",
                ip_address=ip,
                user_agent=user_agent,
            )

        return response


def _extract_user_id(request: Request) -> uuid.UUID | None:
    auth = request.headers.get("authorization", "")
    if auth.startswith("Bearer "):
        token = auth[7:]
        try:
            payload = jwt_module.verify_token(token)
            return uuid.UUID(str(payload["sub"]))
        except Exception:
            pass
    return None
