# Implement Plan: Phase F1 — MVP Frontend

> JobCode: 006_F4H9K1
> Phase: F1 (MVP Frontend)
> Date: 2026-03-27
> Objective: Build React+TypeScript web UI covering login/MFA, dashboard, server management, WebSSH/RDP, and log viewing.

---

## Prerequisites

- Phase B1-3 completed (all backend MVP APIs operational)
- Node.js 20+ installed

---

## Todo List

### 1. Initialize React + TypeScript + Vite project

**Target directory**: `frontend/`

```bash
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install antd @ant-design/icons react-router axios @tanstack/react-query zustand
npm install @xterm/xterm @xterm/addon-fit @xterm/addon-web-links guacamole-common-js
npm install -D @types/guacamole-common-js
```

Directory structure:
```
frontend/src/
├── main.tsx, App.tsx
├── api/ (client.ts, auth.ts, servers.ts, users.ts, roles.ts, logs.ts)
├── components/layout/ (Sidebar, Header, MainLayout)
├── components/terminal/ (XtermTerminal, TerminalTabs)
├── components/rdp/ (GuacamoleDisplay)
├── components/common/ (DataTable, SearchFilter)
├── pages/ (Login, MfaSetup, Dashboard, Servers, Users, Roles, Terminal, RemoteDesktop, Logs)
├── hooks/ (useAuth, useWebSocket, useTerminal)
├── stores/ (authStore, sessionStore)
```

### 2. Implement Axios client with JWT interceptor

**Target file**: `frontend/src/api/client.ts`

- Base URL from env variable
- Request interceptor: attach Authorization: Bearer {accessToken}
- Response interceptor: on 401, attempt token refresh, retry original request
- On refresh failure: redirect to login

### 3. Implement auth store and login flow

**Target files**: `frontend/src/stores/authStore.ts`, `frontend/src/pages/Login.tsx`, `frontend/src/pages/MfaSetup.tsx`

- Zustand store: user, tokens, isAuthenticated, login(), logout(), refreshToken()
- Login page: username/password form → API call → MFA challenge or success
- MFA step: TOTP input or email code input
- TOTP setup page: QR code display + verification

### 4. Implement main layout with Ant Design

**Target files**: `frontend/src/components/layout/MainLayout.tsx`, `Sidebar.tsx`, `Header.tsx`

- Ant Design Layout with Sider (collapsible sidebar)
- Menu items: Dashboard, Servers, Users, Roles, Terminal, RDP, Logs
- Header: user info, logout button
- React Router outlet for page content

### 5. Implement Dashboard page

**Target file**: `frontend/src/pages/Dashboard.tsx`

- Ant Design Statistic cards: active sessions, total servers, online servers
- Recent access logs table (top 10)
- Server status summary (online/offline/error counts)

### 6. Implement Server management pages

**Target file**: `frontend/src/pages/Servers.tsx`

- Ant Design Table with search, filter, sort
- Create/Edit server modal (Form)
- Server group tree (Tree component)
- Tag management
- Test connection button
- Account mapping drawer

### 7. Implement Users and Roles pages

**Target files**: `frontend/src/pages/Users.tsx`, `frontend/src/pages/Roles.tsx`

- User list table + CRUD modals
- Role assignment per user
- MFA status badge
- Role list + permission configuration

### 8. Implement Xterm.js terminal component

**Target file**: `frontend/src/components/terminal/XtermTerminal.tsx`

- Xterm.js Terminal with FitAddon
- WebSocket connection to /ws/ssh/{session_id} or /ws/telnet/{session_id}
- Binary data relay (ArrayBuffer)
- Auto-fit on window resize
- Cleanup on unmount

### 9. Implement terminal page with multi-tab support

**Target files**: `frontend/src/pages/Terminal.tsx`, `frontend/src/components/terminal/TerminalTabs.tsx`

- Server selection panel (list of accessible servers)
- Click server → create session via API → open terminal tab
- Ant Design Tabs for multiple simultaneous sessions
- Close tab = disconnect session

### 10. Implement Guacamole RDP display

**Target files**: `frontend/src/components/rdp/GuacamoleDisplay.tsx`, `frontend/src/pages/RemoteDesktop.tsx`

- guacamole-common-js Client + WebSocketTunnel
- Keyboard and Mouse event binding
- Display auto-scaling
- Server selection → session creation → RDP display

### 11. Implement Logs page

**Target file**: `frontend/src/pages/Logs.tsx`

- Tab view: Access Logs | Command Logs
- Ant Design Table with column filters
- Date range picker
- Search/keyword filter
- Pagination

### 12. Add routing and protected routes

**Target file**: `frontend/src/App.tsx`

- React Router routes for all pages
- ProtectedRoute wrapper: redirect to /login if not authenticated
- Role-based route guards (admin-only pages)

---

## Caveats

1. **guacamole-common-js types**: May need custom type declarations if @types package is incomplete.
2. **WebSocket auth**: Pass JWT as query parameter since browser WebSocket API doesn't support custom headers.
3. **Xterm.js v5 breaking changes**: Use `@xterm/xterm` namespace (not legacy `xterm`).
4. **CORS in development**: Vite proxy config to forward /api/* and /ws/* to backend during dev.

## Dependencies

- Requires Phase B1-3 (backend MVP)
- Phase F2 depends on this
