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

**Target files**: `frontend/src/pages/SsoLogin.tsx`, `frontend/src/pages/admin/SsoSettings.tsx`

- Login page: SSO provider buttons alongside local login form
- SAML/OIDC redirect flow handling (redirect → callback → token)
- Admin settings: SSO provider CRUD (LDAP/SAML/OIDC configuration forms)
- Attribute mapping configuration

### 2. Approval workflow UI

**Target files**: `frontend/src/pages/Approvals.tsx`

- User: submit access/escalation request form (target server, reason, requested duration)
- Admin: pending approvals dashboard with approve/deny actions
- Approval reason input + duration picker
- Request status timeline visualization
- Notification badge for pending approvals

### 3. Password vault management UI

**Target file**: `frontend/src/pages/admin/Vault.tsx`

- Server account credentials list (masked display)
- Manual password set/change
- Rotation schedule configuration per account
- Rotation history table
- Manual rotation trigger button
- Status indicators (last rotated, next rotation, failed)

### 4. Audit report viewer

**Target file**: `frontend/src/pages/admin/Reports.tsx`

- Report list (daily/weekly/monthly)
- Report preview (summary statistics, charts)
- PDF/Excel download buttons
- Report generation schedule configuration

### 5. SIEM integration settings

**Target file**: `frontend/src/pages/admin/SiemSettings.tsx`

- ElasticSearch connection form (host, port, auth, index prefix)
- Test connection button
- Log shipping status indicator (last synced, queue depth)
- Index management view

---

## Caveats

1. **SSO redirect flow**: Handle browser redirects carefully. Use sessionStorage to preserve pre-login state.
2. **Vault UI security**: Never display raw passwords in UI. Only show masked values with a "copy" button that temporarily decrypts.

## Dependencies

- Requires Phase B3 + Phase F2
