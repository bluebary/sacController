# Implement Plan: Phase B3 — Enterprise Features

> JobCode: 005_E2T6J4
> Phase: B3 (Enterprise)
> Date: 2026-03-27
> Objective: Add SSO (LDAP/SAML/OIDC), approval workflows, password vault, SIEM integration, and automated audit reports.

---

## Prerequisites

- Phase B2 completed

---

## Todo List

### 1. Implement LDAP/AD authentication ✅

**Target file**: `src/sac/auth/sso/__init__.py`, `src/sac/auth/sso/ldap.py`

- Add `python-ldap` or `bonsai` (async LDAP) to dependencies ✅
- LDAP bind + search for user authentication ✅
- Map LDAP groups to SAC roles (configurable mapping table) ✅
- Auto-provision SAC user on first LDAP login ✅

### 2. Implement SAML 2.0 SP ✅

**Target file**: `src/sac/auth/sso/saml.py`

- Add `python3-saml` to dependencies ✅
- SP metadata generation endpoint ✅
- ACS (Assertion Consumer Service) endpoint ✅
- SLO (Single Logout) support ✅
- Attribute mapping (email, groups → roles) ✅

### 3. Implement OIDC Relying Party ✅

**Target file**: `src/sac/auth/sso/oidc.py`

- Add `authlib` to dependencies ✅
- Authorization code flow with PKCE ✅
- Token exchange, userinfo endpoint ✅
- Auto-provision user from OIDC claims ✅

### 4. SSO configuration API ✅

**Target file**: `src/sac/auth/sso/router.py`

- CRUD /api/auth/sso/providers — manage SSO provider configs ✅
- GET /api/auth/sso/providers/{id}/metadata — SAML metadata ✅
- POST /api/auth/sso/callback — unified callback endpoint ✅

### 5. Implement approval workflow ✅

**Target files**: `src/sac/workflow/__init__.py`, `src/sac/workflow/models.py`, `src/sac/workflow/service.py`, `src/sac/workflow/router.py`

ApprovalRequest model: id, type (access/escalation), requester_id, approver_id, status, reason, approver_reason, target_resource, expires_at, created_at. ✅
API: POST /api/approvals/request, GET /api/approvals/pending, POST /api/approvals/{id}/approve, POST /api/approvals/{id}/deny. ✅
Notify approvers via alert system. ✅

### 6. Implement CLI approval tool (sac-cli) ✅

**Target file**: `src/sac/cli.py` (new)

- `sac-cli escalate approve --request-id <id> --reason "..." --duration 60m` ✅
- `sac-cli escalate deny --request-id <id> --reason "..."` ✅
- `sac-cli escalate list --status pending` ✅
- Uses SAC REST API with admin JWT authentication ✅

### 7. Implement password vault ✅

**Target files**: `src/sac/vault/__init__.py`, `src/sac/vault/service.py`, `src/sac/vault/router.py`

- AES-256-GCM encryption for stored credentials ✅
- Master key from environment variable (or Vault/HSM integration) ✅
- Key rotation support (re-encrypt all credentials with new master key) ✅
- API: encrypted credential CRUD (admin only) ✅

### 8. Implement password auto-rotation ✅

**Target file**: `src/sac/vault/rotation.py`

- SSH to target server, execute passwd command sequence ✅
- Generate new random password, encrypt and store ✅
- RotationSchedule model: server_account_id, interval_days, last_rotated, next_rotation ✅
- Periodic scheduler task ✅
- Failure alerts via alert system ✅

### 9. Implement SIEM integration (ElasticSearch) ✅

**Target file**: `src/sac/audit/siem.py` (new)

- Add `elasticsearch[async]` to dependencies ✅
- Async log shipper: batch audit logs to ES ✅
- Configurable index naming (sac-access-YYYY.MM, sac-command-YYYY.MM) ✅
- CEF or JSON structured log format ✅
- API: /api/settings/siem — configure ES connection ✅

### 10. Implement automated audit reports ✅

**Target files**: `src/sac/audit/report.py` (new)

- Add `reportlab` (PDF) and `openpyxl` (Excel) to dependencies ✅
- Report templates: daily/weekly/monthly access summary ✅
- Content: login statistics, session counts, command highlights, policy violations ✅
- Periodic generation scheduler ✅
- API: GET /api/audit/reports, GET /api/audit/reports/{id}/download ✅

---

## Caveats

1. **LDAP dependency complexity**: python-ldap requires system-level libldap. Consider bonsai (pure Python async) for easier deployment.
2. **SAML complexity**: SAML is notoriously complex. Start with a single IdP (e.g., Azure AD) and expand.
3. **Password rotation failure**: If rotation fails mid-process, the old password may already be changed. Implement rollback or alert-and-manual-fix strategy.
4. **Master key management**: For production, integrate with HashiCorp Vault. Dev can use env var.

## Dependencies

- Requires Phase B2
- Phase F3 depends on this
