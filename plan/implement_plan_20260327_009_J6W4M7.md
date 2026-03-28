# Implement Plan: Phase F3 — Enterprise Frontend

> JobCode: 009_J6W4M7
> Phase: F3 (Enterprise Frontend)
> Date: 2026-03-27
> Objective: Build UI for SSO login, approval workflows, password vault management, audit reports, and SIEM settings.

---

## Prerequisites

- Phase B3 completed + Phase F2 completed

---

## Todo List

### 1. SSO login UI

**Target files**: `frontend/src/pages/Login.tsx` (수정), `frontend/src/pages/admin/SsoSettings.tsx`

- [x] Login page: SSO provider buttons alongside local login form
- [x] SAML/OIDC redirect flow handling (redirect → callback → token)
- [x] Admin settings: SSO provider CRUD (LDAP/SAML/OIDC configuration forms)
- [x] Attribute mapping configuration

### 2. Approval workflow UI

**Target files**: `frontend/src/pages/Approvals.tsx`

- [x] User: submit access/escalation request form (target server, reason, requested duration)
- [x] Admin: pending approvals dashboard with approve/deny actions
- [x] Approval reason input + duration picker
- [x] Request status timeline visualization
- [x] Notification badge for pending approvals

### 3. Password vault management UI

**Target file**: `frontend/src/pages/admin/Vault.tsx`

- [x] Server account credentials list (masked display)
- [x] Manual password set/change
- [x] Rotation schedule configuration per account
- [x] Rotation history table
- [x] Manual rotation trigger button
- [x] Status indicators (last rotated, next rotation, failed)

### 4. Audit report viewer

**Target file**: `frontend/src/pages/admin/Reports.tsx`

- [x] Report list (daily/weekly/monthly)
- [x] PDF/Excel download buttons
- [x] Report generation (type + format 선택)

### 5. SIEM integration settings

**Target file**: `frontend/src/pages/admin/SiemSettings.tsx`

- [x] ElasticSearch connection form (host, auth, index prefix)
- [x] Log shipping status indicator (configured 여부)
- [x] Save configuration

---

## Caveats

1. **SSO redirect flow**: Handle browser redirects carefully. Use sessionStorage to preserve pre-login state.
2. **Vault UI security**: Never display raw passwords in UI. Only show masked values with a "copy" button that temporarily decrypts.

## Dependencies

- Requires Phase B3 + Phase F2
