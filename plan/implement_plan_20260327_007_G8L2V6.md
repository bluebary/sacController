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

### 1. Session recording replay UI

**Target files**: `frontend/src/pages/Recordings.tsx`, `frontend/src/components/player/AsciiPlayer.tsx`, `frontend/src/components/player/GuacPlayer.tsx`

- Recording list page (admin only) with search/filter
- SSH/Telnet replay: asciinema-player library or custom Xterm.js playback from asciicast data
- RDP replay: Guacamole SessionRecording + Display playback
- Timeline controls: play/pause, speed (0.5x-4x), seek

### 2. Real-time session monitoring dashboard

**Target files**: `frontend/src/pages/SessionMonitor.tsx`, `frontend/src/components/monitor/SessionMirror.tsx`

- Active sessions list (WebSocket-fed real-time updates)
- Click session → mirror view (read-only terminal/RDP display)
- Force kill button per session
- Admin-only access

### 3. Command filter management UI

**Target file**: `frontend/src/pages/CommandFilters.tsx`

- Filter rules table (CRUD)
- Whitelist/blacklist toggle
- Regex pattern editor with test input field
- "Test" button: enter a command, see if it would be blocked

### 4. Privilege escalation request/approval UI

**Target file**: `frontend/src/pages/Escalations.tsx`

- User view: request form (server auto-filled from session, reason required)
- Admin view: pending requests list, approve/deny with duration picker and reason
- Real-time status updates (WebSocket or polling)
- History/audit trail

### 5. SFTP file browser UI

**Target file**: `frontend/src/pages/FileBrowser.tsx`

- Server selection → directory listing (Ant Design Table/Tree)
- Breadcrumb navigation
- Drag-and-drop upload zone
- Download button per file
- Transfer progress indicator
- Transfer log viewer

### 6. Alert configuration UI

**Target file**: `frontend/src/pages/Alerts.tsx`

- Alert rules list (CRUD)
- Event type selector, channel selector (email/webhook)
- Webhook URL configuration
- Alert history/log viewer

---

## Caveats

1. **asciinema-player**: Check npm package availability. May need to load as external script.
2. **Session mirror latency**: Real-time mirror depends on Redis Pub/Sub performance.

## Dependencies

- Requires Phase B2 + Phase F1
- Phase F3 depends on this
