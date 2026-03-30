# Implement Plan: Phase B1-3 — Audit Logging + Session Finalization + Integration

> JobCode: 003_C5M8W2
> Phase: B1-3 (Audit Logging + Integration = Backend MVP)
> Date: 2026-03-27
> Objective: Implement comprehensive audit logging, command capture, idle timeout, HTTPS tunneling, and complete the MVP.

---

## Prerequisites

- Phase B1-2 completed (auth, assets, RBAC, policy engine integrated with proxy)

---

## Todo List

### ✅ 1. Create AccessLog and CommandLog models

**Target file**: `src/sac/audit/__init__.py`, `src/sac/audit/models.py`

AccessLog: id (auto), user_id (FK nullable), server_id (FK nullable), action, result, detail, ip_address (45 chars for IPv6), user_agent, timestamp (indexed).

CommandLog: id (auto), session_id (indexed), user_id (FK), server_id (FK), command (4000 chars), timestamp (indexed).

Both tables marked as append-only via PostgreSQL triggers.

### ✅ 2. Create Append-Only triggers via Alembic migration

**Target file**: `alembic/versions/xxx_add_audit_tables.py`

SQL in migration:
```sql
CREATE OR REPLACE FUNCTION prevent_modify_audit_log()
RETURNS TRIGGER AS $$
BEGIN
  RAISE EXCEPTION 'Audit logs are append-only. UPDATE and DELETE are prohibited.';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER access_logs_no_modify BEFORE UPDATE OR DELETE ON access_logs
  FOR EACH ROW EXECUTE FUNCTION prevent_modify_audit_log();
CREATE TRIGGER command_logs_no_modify BEFORE UPDATE OR DELETE ON command_logs
  FOR EACH ROW EXECUTE FUNCTION prevent_modify_audit_log();
```

### ✅ 3. Implement audit service

**Target file**: `src/sac/audit/service.py`

- log_access(user_id, server_id, action, result, detail, ip, user_agent)
- log_command(session_id, user_id, server_id, command)
- Background task pattern: use FastAPI BackgroundTasks or asyncio.create_task to avoid blocking request flow.

### ✅ 4. Implement audit middleware for auth events

**Target file**: `src/sac/audit/middleware.py`

FastAPI middleware that logs:
- All login attempts (success/failure) with IP and user_agent
- All API access attempts that are denied by RBAC/policy

### ✅ 5. Integrate command logging into proxy stream

**Target files**: `src/sac/proxy/ssh.py`, `src/sac/proxy/telnet.py`

- Intercept stdin stream in proxy relay loop
- Buffer characters until Enter key (\\r or \\n) detected
- Parse accumulated buffer as a command
- Call audit.log_command() asynchronously
- Do NOT log for RDP sessions (no command-level capture possible at proxy level)

### ✅ 6. Implement idle session timeout

**Target file**: `src/sac/proxy/session.py` (extend)

- Track last_activity timestamp per session in Redis
- WebSocket ping/pong heartbeat (every 30s)
- Background task checks sessions every 60s
- If idle > configurable timeout (default 15min): send warning message → wait 60s → force close
- Log session_end event to AccessLog on timeout

### ✅ 7. Configure HTTPS / TLS termination

**Target file**: `docker/nginx.conf` (new), `docker/docker-compose.yml` (update)

Option A (recommended for dev): Nginx reverse proxy container with self-signed cert.
- Nginx listens on 443 (TLS)
- Proxy pass: /api/* → sac-backend:8000, /ws/* → sac-backend:8000 (WebSocket upgrade)
- Add nginx service to docker-compose.yml

Option B: Uvicorn with --ssl-keyfile/--ssl-certfile (simpler but less production-ready).

### ✅ 8. Configure CORS

**Target file**: `src/sac/app.py` (modify)

Add CORSMiddleware:
```python
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, ...)
```

Add `cors_origins: list[str]` to Settings.

### ✅ 9. Implement log query API

**Target file**: `src/sac/audit/schemas.py`, `src/sac/audit/router.py`

- GET /api/audit/access-logs — filter by user_id, server_id, date_from, date_to, action, result. Paginated.
- GET /api/audit/command-logs — filter by session_id, user_id, keyword, date_from, date_to. Paginated.
- GET /api/audit/sessions — list sessions with metadata. Paginated.

### ✅ 10. Add proxy session events to audit log

**Target files**: `src/sac/proxy/ssh.py`, `src/sac/proxy/telnet.py`, `src/sac/proxy/rdp.py`

Log to AccessLog:
- session_start: when proxy connection established
- session_end: when connection closed (with reason: user_disconnect, timeout, error, admin_force)

### ✅ 11. Write E2E integration tests

**Target files**:
```
tests/test_audit/test_access_log.py
tests/test_audit/test_command_log.py
tests/test_audit/test_append_only.py
tests/test_e2e/test_full_flow.py
```

test_full_flow: login → connect SSH → execute command → verify command log → disconnect → verify session log.
test_append_only: attempt UPDATE/DELETE on audit tables → expect error.

### ✅ 12. Security tests

**Target file**: `tests/test_e2e/test_security.py`

- Attempt proxy connection without JWT → expect 403
- Attempt proxy to unauthorized server → expect 403
- Attempt with expired token → expect 401
- Attempt from blocked IP → expect 403

---

## Caveats

1. **Command parsing accuracy**: Enter-key based splitting is approximate. Complex scenarios (multi-line commands, tab completion) may produce partial entries. Acceptable for audit purposes.
2. **RDP command logging**: Not possible at proxy level. RDP session activity is tracked only at session_start/session_end granularity. Keystroke logging would require guacd modification (out of scope).
3. **Nginx vs Uvicorn TLS**: Use Nginx for production-like setup. Uvicorn TLS is acceptable for local development only.
4. **Log volume**: Command logs can grow large. Consider table partitioning by month in a future optimization pass.

## Dependencies

- Requires Phase B1-2 completion
- Phase B2 depends on this (session recording hooks into proxy stream, similar to command logging)
- Phase F1 can start after this phase completes
