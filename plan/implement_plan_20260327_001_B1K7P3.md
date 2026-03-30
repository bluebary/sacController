# Implement Plan: Phase B1-1 — Infrastructure + Proxy POC

> JobCode: 001_B1K7P3
> Phase: B1-1 (Infrastructure + Proxy POC)
> Date: 2026-03-27
> Objective: Resolve technical uncertainty. Validate SSH/Telnet/RDP web proxy feasibility via WebSocket.

---

## Prerequisites

- Python 3.12 + uv (already configured)
- Docker Desktop installed (for PostgreSQL, Redis, guacd containers)
- A test Linux server accessible via SSH (for SSH proxy testing)
- A test Windows server accessible via RDP (for RDP proxy testing, can be deferred)

---

## Todo List

> Status: ✅ COMPLETED 2026-03-27

### 1. ✅ Add Phase 1 dependencies to pyproject.toml

**Target file**: `pyproject.toml`

```toml
[project]
name = "saccontroller"
version = "0.1.0"
description = "Secure Access Controller - Server access control and audit system"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.115",
    "uvicorn[standard]>=0.34",
    "sqlalchemy[asyncio]>=2.0",
    "asyncpg>=0.30",
    "alembic>=1.14",
    "redis[hiredis]>=5.2",
    "asyncssh>=2.18",
    "pydantic-settings>=2.7",
    "cryptography>=44.0",
]

[dependency-groups]
dev = [
    "pytest>=8.3",
    "pytest-asyncio>=0.25",
    "httpx>=0.28",
    "ruff>=0.9",
    "mypy>=1.14",
]
```

> Note: argon2-cffi, pyjwt, pyotp, qrcode are deferred to Phase B1-2. Keep B1-1 minimal.

Run: `uv sync` after editing.

### 2. Create project package structure

**Target files** (create all):
```
src/sac/__init__.py
src/sac/app.py
src/sac/config.py
src/sac/core/__init__.py
src/sac/core/database.py
src/sac/core/redis.py
src/sac/core/exceptions.py
src/sac/proxy/__init__.py
src/sac/proxy/ssh.py
src/sac/proxy/telnet.py
src/sac/proxy/rdp.py
src/sac/proxy/guacamole.py
src/sac/proxy/session.py
```

### 3. Implement Pydantic Settings configuration

**Target file**: `src/sac/config.py`

```python
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Application
    app_name: str = "SAC"
    debug: bool = False

    # Database
    database_url: str = "postgresql+asyncpg://sac:sac_dev_password@localhost:5432/sac"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Guacamole
    guacd_host: str = "localhost"
    guacd_port: int = 4822

    # Session
    session_idle_timeout: int = 900  # 15 minutes in seconds

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
```

### 4. Implement async database connection

**Target file**: `src/sac/core/database.py`

```python
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase

from sac.config import settings

engine = create_async_engine(settings.database_url, echo=settings.debug)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncSession:
    async with async_session() as session:
        yield session


async def init_db():
    # Import all models here so Alembic can detect them
    pass


async def close_db():
    await engine.dispose()
```

### 5. Implement async Redis connection

**Target file**: `src/sac/core/redis.py`

```python
import redis.asyncio as aioredis
from sac.config import settings

redis_client: aioredis.Redis | None = None


async def init_redis():
    global redis_client
    redis_client = aioredis.from_url(settings.redis_url, decode_responses=True)
    await redis_client.ping()


async def close_redis():
    global redis_client
    if redis_client:
        await redis_client.close()
        redis_client = None


def get_redis() -> aioredis.Redis:
    if redis_client is None:
        raise RuntimeError("Redis not initialized")
    return redis_client
```

### 6. Implement FastAPI app factory

**Target file**: `src/sac/app.py`

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI

from sac.core.database import init_db, close_db
from sac.core.redis import init_redis, close_redis
from sac.proxy.ssh import router as ssh_router
from sac.proxy.telnet import router as telnet_router
from sac.proxy.rdp import router as rdp_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await init_redis()
    yield
    await close_db()
    await close_redis()


def create_app() -> FastAPI:
    app = FastAPI(
        title="SAC - Secure Access Controller",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.include_router(ssh_router, prefix="/ws", tags=["proxy"])
    app.include_router(telnet_router, prefix="/ws", tags=["proxy"])
    app.include_router(rdp_router, prefix="/ws", tags=["proxy"])

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    return app
```

**Target file**: `main.py` (replace existing)

```python
import uvicorn
from sac.app import create_app

app = create_app()

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
```

### 7. Implement WebSocket SSH proxy

**Target file**: `src/sac/proxy/ssh.py`

Full asyncssh-based bidirectional proxy:
- WebSocket endpoint at `/ssh/{session_id}`
- Accept WebSocket connection
- Use asyncssh to connect to target SSH server
- Create PTY process with xterm-256color terminal type
- Bidirectional relay: browser ↔ SAC ↔ target server
- Handle disconnection gracefully (both sides)
- Basic session lifecycle: store in Redis, cleanup on close

### 8. Implement WebSocket Telnet proxy

**Target file**: `src/sac/proxy/telnet.py`

Asyncio-based Telnet client:
- WebSocket endpoint at `/telnet/{session_id}`
- Use asyncio.open_connection for raw TCP Telnet connection
- Bidirectional relay similar to SSH proxy
- Handle Telnet protocol negotiation (IAC commands)

### 9. Implement Guacamole protocol handler

**Target file**: `src/sac/proxy/guacamole.py`

Minimal Guacamole protocol implementation:
- GuacamoleInstruction class (encode/decode length-prefixed text protocol)
- GuacamoleClient class:
  - TCP connection to guacd (port 4822)
  - Handshake: select protocol → send connection params → receive "ready"
  - Async read/write for instruction stream relay

### 10. Implement WebSocket RDP proxy

**Target file**: `src/sac/proxy/rdp.py`

WebSocket-to-Guacamole bridge:
- WebSocket endpoint at `/rdp/{session_id}`
- Create GuacamoleClient, connect to guacd with RDP protocol
- Relay Guacamole instructions between WebSocket and guacd
- Handle connection lifecycle

### 11. Implement session manager

**Target file**: `src/sac/proxy/session.py`

Session lifecycle management:
- SessionInfo dataclass (session_id, protocol, target_host, target_port, username, started_at)
- Store active sessions in Redis
- Create/get/delete session helpers
- Session ID generation (UUID-based)

### 12. Create Docker Compose configuration

**Target file**: `docker/docker-compose.yml`

Services: postgres:16-alpine, redis:7-alpine, guacamole/guacd:1.5.5
See plan-backend.md for exact YAML.

**Target file**: `docker/Dockerfile`

```dockerfile
FROM python:3.12-slim
WORKDIR /app
RUN pip install uv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen
COPY src/ ./src/
COPY main.py ./
CMD ["uv", "run", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 13. Initialize Alembic

Run: `uv run alembic init alembic`
Edit `alembic.ini` and `alembic/env.py` for async SQLAlchemy support.

### 14. Create .env.example and update .gitignore

**Target file**: `.env.example`

```
DATABASE_URL=postgresql+asyncpg://sac:sac_dev_password@localhost:5432/sac
REDIS_URL=redis://localhost:6379/0
GUACD_HOST=localhost
GUACD_PORT=4822
DEBUG=true
```

**Target file**: `.gitignore` (append)

```
.env
```

### 15. Set up test infrastructure

**Target files**:
```
tests/__init__.py
tests/conftest.py
tests/test_proxy/__init__.py
tests/test_proxy/test_ssh.py
tests/test_proxy/test_guacamole.py
```

`tests/conftest.py`: AsyncIO event loop fixture, test app fixture with httpx.AsyncClient.
`tests/test_proxy/test_guacamole.py`: Unit tests for GuacamoleInstruction encode/decode.

---

## Caveats

1. **asyncssh vs paramiko**: Start with asyncssh. If SSH server compatibility issues arise, switch to paramiko with `asyncio.to_thread()` wrapper.
2. **pyguacamole**: Evaluate before self-implementing GuacamoleClient. Check if it supports async. If usable, replace custom implementation.
3. **Telnet security**: SAC→target segment only uses Telnet. User→SAC is always WSS/HTTPS encrypted.
4. **guacd testing**: Requires actual RDP-capable target. If no Windows server available, test with VNC protocol first (guacd supports both).
5. **No authentication in this phase**: All proxy endpoints are open. Auth is added in B1-2.

## Dependencies

- No prior phase dependency (this is the first phase)
- Phase B1-2 depends on this phase completing successfully

## Existing Code Patterns (from research.md)

- Project uses `uv` exclusively for package management (never pip/poetry)
- Python 3.12 fixed via `.python-version`
- `pyproject.toml` is the sole dependency definition file
- Current codebase is a blank slate — no existing patterns to follow
