# Implement Plan: Phase B1-2 — Authentication + Asset Management + RBAC

> JobCode: 002_A9R2X5
> Phase: B1-2 (Authentication + Asset Management + RBAC)
> Date: 2026-03-27
> Objective: Implement user authentication (local + MFA), server asset management, RBAC, and integrate with proxy layer.

---

## Prerequisites

- Phase B1-1 completed (FastAPI scaffolding, DB/Redis connection, proxy POC working)
- SMTP server available for email MFA testing (can use MailHog for development)

---

## Status: ✅ COMPLETED (2026-03-27)

## Todo List

### ✅ 1. Add authentication dependencies

**Target file**: `pyproject.toml` (append to dependencies)

```toml
"argon2-cffi>=23.1",
"pyjwt[crypto]>=2.10",
"pyotp>=2.9",
"qrcode[pil]>=8.0",
"aiosmtplib>=3.0",
"python-multipart>=0.0.18",
```

Run `uv sync` after editing.

### 2. Create User and PasswordHistory models

**Target files**: `src/sac/auth/__init__.py`, `src/sac/auth/models.py`

User model fields: id (UUID PK), username, email, password_hash, is_active, mfa_totp_secret (encrypted), mfa_totp_enabled, mfa_email_enabled, failed_login_attempts, locked_until, password_changed_at, created_at, updated_at.

PasswordHistory model: id, user_id (FK), password_hash, created_at.

Relationship: User.roles (many-to-many via user_roles), User.password_history.

### 3. Implement password policy engine

**Target file**: `src/sac/auth/password_policy.py`

- validate_password_complexity(password) — min 8 chars, upper+lower+digit+special
- check_password_reuse(user_id, new_password, history_count=5) — compare against password_history
- check_password_expiry(user) — configurable max age (default 90 days)
- check_account_lockout(user) — 5 failed attempts → lock 30 minutes

### 4. Implement JWT token management

**Target file**: `src/sac/auth/jwt.py`

- create_access_token(user_id, roles) → JWT with RS256, 15min expiry
- create_refresh_token(user_id) → JWT with RS256, 7day expiry
- verify_token(token) → decoded payload or raise
- RSA key pair generation on first run (store in config/env)
- Redis blacklist for invalidated tokens

### 5. Implement MFA (TOTP + Email)

**Target file**: `src/sac/auth/mfa.py`

TOTP:
- generate_totp_secret() → base32 secret
- generate_qr_uri(secret, username) → otpauth:// URI
- verify_totp(secret, code) → bool (with ±1 window tolerance)
- generate_recovery_codes(count=10) → list of one-time codes

Email:
- generate_email_code() → 6-digit string
- store_email_code(user_id, code) → Redis with 5min TTL
- verify_email_code(user_id, code) → bool
- send_email_code(email, code) → via aiosmtplib

### 6. Implement auth API router

**Target file**: `src/sac/auth/schemas.py`, `src/sac/auth/service.py`, `src/sac/auth/router.py`

Endpoints:
- POST /api/auth/register — admin-only user creation
- POST /api/auth/login — ID/PW → check MFA → return JWT or MFA challenge
- POST /api/auth/mfa/totp/setup — generate TOTP secret + QR
- POST /api/auth/mfa/totp/verify — verify TOTP code, complete login
- POST /api/auth/mfa/email/verify — verify email code, complete login
- POST /api/auth/refresh — refresh token rotation
- POST /api/auth/logout — add token to Redis blacklist
- PUT /api/auth/password — change password (enforce policy)

### 7. Create Server and ServerGroup models

**Target files**: `src/sac/assets/__init__.py`, `src/sac/assets/models.py`

Server: id, hostname, ip_address, port, os_type (linux/windows), protocol (ssh/telnet/rdp), status, group_id (FK), created_at, updated_at.
ServerGroup: id, name, description, parent_id (self-referential for tree).
Tag: id, name. Server-Tag many-to-many via server_tags table.
ServerAccount: id, server_id, username, auth_type (password/key), encrypted_credential, created_at.
UserServerAccount: user_id, server_account_id (mapping table).

### 8. Implement asset management API

**Target file**: `src/sac/assets/schemas.py`, `src/sac/assets/service.py`, `src/sac/assets/router.py`

Endpoints:
- CRUD /api/assets/servers
- CRUD /api/assets/server-groups
- CRUD /api/assets/tags
- CRUD /api/assets/server-accounts
- POST /api/assets/servers/{id}/test-connection — test SSH/Telnet/RDP connectivity
- GET /api/assets/servers/{id}/accounts — list accounts for a server
- PUT /api/assets/user-account-mappings — assign user to server accounts

### 9. Create RBAC models and seed data

**Target files**: `src/sac/rbac/__init__.py`, `src/sac/rbac/models.py`

Role: id, name, description, is_system.
Permission: id, resource_type, resource_id (nullable=all), action.
Association tables: user_roles, role_permissions.

Seed data (via Alembic data migration):
- super_admin: full access
- admin: manage servers/users, view logs
- operator: connect to assigned servers
- viewer: read-only access

### 10. Implement RBAC API and access verification

**Target file**: `src/sac/rbac/service.py`, `src/sac/rbac/router.py`

- CRUD /api/rbac/roles
- CRUD /api/rbac/permissions
- PUT /api/rbac/roles/{id}/permissions — assign permissions
- PUT /api/rbac/users/{id}/roles — assign roles
- check_permission(user_id, resource_type, resource_id, action) → bool
- FastAPI dependency: require_permission(resource_type, action)

### 11. Implement access policy engine

**Target files**: `src/sac/policy/__init__.py`, `src/sac/policy/models.py`, `src/sac/policy/engine.py`, `src/sac/policy/router.py`

Policy model: id, name, conditions (JSON: ip_range, server_group_id), effect (allow/deny), priority, is_active.
Engine: evaluate(user, server, client_ip) → allow/deny. Strategy: deny-first (any deny → blocked).
API: CRUD /api/policies

### 12. Implement auth middleware / dependencies

**Target file**: `src/sac/core/dependencies.py`

- get_current_user(token) — decode JWT, fetch user from DB, check active/locked
- require_roles(*roles) — check user has required role
- require_permission(resource_type, action) — check RBAC permission

### 13. Integrate authentication with proxy endpoints

**Target files**: `src/sac/proxy/ssh.py`, `src/sac/proxy/telnet.py`, `src/sac/proxy/rdp.py`

- Extract JWT from WebSocket query parameter or first message
- Verify user authentication + MFA completion
- Check RBAC permission for target server
- Evaluate access policies (IP check)
- Resolve server account mapping (User → ServerAccount)
- Store session state in Redis with user context

### 14. Create Alembic migrations

Run alembic revision for all new models:
- users, password_history
- servers, server_groups, tags, server_tags, server_accounts, user_server_accounts
- roles, permissions, user_roles, role_permissions
- policies

### 15. Write tests

**Target files**:
```
tests/test_auth/test_password_policy.py
tests/test_auth/test_jwt.py
tests/test_auth/test_mfa.py
tests/test_auth/test_login_flow.py
tests/test_rbac/test_permissions.py
tests/test_assets/test_servers.py
tests/test_policy/test_engine.py
```

---

## Caveats

1. **JWT RS256 key management**: For development, auto-generate RSA key pair and store in `.env`. For production, use external key management (Vault/HSM).
2. **TOTP secret encryption**: Store encrypted with app-level key (AES-256-GCM). The encryption key itself comes from environment variable.
3. **Email MFA in dev**: Use MailHog (Docker container) for development email testing without real SMTP.
4. **WebSocket auth**: JWT is passed as query parameter (`?token=xxx`) since WebSocket doesn't support custom headers in browser.
5. **Initial admin user**: Create a CLI command or startup script to bootstrap the first super_admin user.

## Dependencies

- Requires Phase B1-1 completion (FastAPI app, DB, Redis, proxy endpoints)
- Phase B1-3 depends on this phase (audit logging hooks into auth and proxy)

## Existing Code Patterns

- Database models use SQLAlchemy 2.0 mapped_column style (from plan-backend.md examples)
- All I/O is async/await
- FastAPI dependency injection for auth verification
- uv-only package management
