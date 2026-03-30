# Implement Plan: Phase F2 — Enhanced Frontend

> JobCode: 007_G8L2V6
> Phase: F2 (Enhanced Frontend)
> Date: 2026-03-27
> Objective: Add session replay, real-time monitoring, command filter management, escalation UI, SFTP, and alert configuration.

---

## Prerequisites

- Phase B2 completed + Phase F1 completed

---

## Todo List

### 1. Session recording replay UI ✅

**Target files**: `frontend/src/pages/Recordings.tsx`, `frontend/src/components/player/AsciiPlayer.tsx`, `frontend/src/components/player/GuacPlayer.tsx`

- Recording list page (admin only) with search/filter
- SSH/Telnet replay: custom Xterm.js-like playback from asciicast v2 data
- RDP replay: Guacamole SessionRecording + Display playback
- Timeline controls: play/pause, speed (0.5x-4x), seek

### 2. Real-time session monitoring dashboard ✅

**Target files**: `frontend/src/pages/SessionMonitor.tsx`, `frontend/src/components/monitor/SessionMirror.tsx`

- Active sessions list (WebSocket-fed real-time updates + 5s polling fallback)
- Click session → mirror view (read-only xterm terminal)
- Force kill button per session
- Admin-only access

### 3. Command filter management UI ✅

**Target file**: `frontend/src/pages/CommandFilters.tsx`

- Filter rules table (CRUD)
- Whitelist/blacklist toggle
- Regex pattern editor with test input field
- "Test" button: enter a command, see if it would be blocked
- Backend: added CommandFilter CRUD + test endpoints to `/api/policies/command-filters`

### 4. Privilege escalation request/approval UI ✅

**Target file**: `frontend/src/pages/Escalations.tsx`

- Admin view: pending requests list, approve/deny with duration picker and reason
- Tab-based filtering: pending / approved / denied / all
- 10s polling for real-time updates
- History/audit trail

### 5. SFTP file browser UI ✅

**Target file**: `frontend/src/pages/FileBrowser.tsx`

- Server selection → directory listing (Ant Design Table)
- Breadcrumb navigation
- Drag-and-drop upload zone
- Download button per file
- Transfer progress indicator
- Transfer log viewer (backend: added `/api/sftp/{server_id}/logs` endpoint)

### 6. Alert configuration UI ✅

**Target file**: `frontend/src/pages/Alerts.tsx`

- Alert rules list (CRUD)
- Event type selector, channel selector (email/webhook)
- Webhook URL configuration
- Alert history/log viewer

---

## Caveats

1. **asciinema-player**: Used custom DOM-based player instead of npm package (no type issues).
2. **Session mirror latency**: Real-time mirror depends on Redis Pub/Sub performance.

## Dependencies

- Requires Phase B2 + Phase F1
- Phase F3 depends on this
