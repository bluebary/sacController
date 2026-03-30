import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from sac.alert.router import router as alert_router
from sac.audit.middleware import AuditMiddleware
from sac.audit.recording_policy import run_cleanup_scheduler
from sac.audit.router import router as audit_router
from sac.audit.siem import run_siem_shipper
from sac.audit.siem_router import router as siem_router
from sac.auth.router import router as auth_router
from sac.auth.sso.router import router as sso_router
from sac.assets.router import router as assets_router
from sac.config import settings
from sac.core.database import close_db, init_db
from sac.core.redis import close_redis, init_redis
from sac.policy.router import router as policy_router
from sac.proxy.escalation import router as escalation_router
from sac.proxy.monitor import router as monitor_router
from sac.proxy.rdp import router as rdp_router
from sac.proxy.sftp import router as sftp_router
from sac.proxy.ssh import router as ssh_router
from sac.proxy.telnet import router as telnet_router
from sac.rbac.router import router as rbac_router
from sac.vault.rotation import run_rotation_scheduler
from sac.vault.router import router as vault_router
from sac.workflow.router import router as workflow_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    await init_db()
    await init_redis()
    cleanup_task = asyncio.create_task(run_cleanup_scheduler())
    siem_task = asyncio.create_task(run_siem_shipper())
    rotation_task = asyncio.create_task(run_rotation_scheduler())
    yield
    cleanup_task.cancel()
    siem_task.cancel()
    rotation_task.cancel()
    await close_db()
    await close_redis()


def create_app() -> FastAPI:
    app = FastAPI(
        title="SAC - Secure Access Controller",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(AuditMiddleware)

    app.include_router(auth_router)
    app.include_router(sso_router)
    app.include_router(assets_router)
    app.include_router(rbac_router)
    app.include_router(policy_router)
    app.include_router(audit_router)
    app.include_router(alert_router)
    app.include_router(siem_router)
    app.include_router(escalation_router)
    app.include_router(sftp_router)
    app.include_router(vault_router)
    app.include_router(workflow_router)
    app.include_router(ssh_router, prefix="/ws", tags=["proxy"])
    app.include_router(telnet_router, prefix="/ws", tags=["proxy"])
    app.include_router(rdp_router, prefix="/ws", tags=["proxy"])
    app.include_router(monitor_router, prefix="/ws", tags=["monitor"])

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
