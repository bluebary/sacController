# Implement Plan: Phase B2 — Core Enhancement

> JobCode: 004_D7N3Q8
> Phase: B2 (Core Enhancement)
> Date: 2026-03-27
> Objective: Add session recording, command filtering, privilege escalation, real-time monitoring, SFTP, log integrity, and alerting.

---

## Prerequisites

- Phase B1-3 completed (Backend MVP with auth, proxy, audit logging)

---

## Todo List

### ✅ 1. Implement session recording — SSH/Telnet (asciicast v2)

**Target file**: `src/sac/proxy/recording.py` (new)

- Capture stdout stream from proxy relay and write to asciicast v2 format file
- File naming: `{session_id}_{timestamp}.cast`
- Configurable storage path (local directory or NFS mount)
- Recording metadata: session_id, user, server, start_time

### ✅ 2. Implement session recording — RDP (Guacamole recording)

**Target file**: `src/sac/proxy/rdp.py` (modify)

- Pass recording parameters to guacd during handshake (`recording-path`, `recording-name`)
- guacd natively writes Guacamole session recording files

### ✅ 3. Implement recording policy management

**Target files**: `src/sac/audit/recording_policy.py`, `src/sac/audit/models.py` (extend)

RecordingPolicy model: id, storage_path, retention_days, is_active.
RecordingFile model: id, session_id, file_path, file_size, recorded_at.
Cleanup scheduler: periodic task deletes recordings older than retention_days.

### ✅ 4. Implement session replay API

**Target file**: `src/sac/audit/router.py` (extend)

- GET /api/audit/recordings — list recordings (admin only)
- GET /api/audit/recordings/{id}/stream — stream recording file for replay
- Admin role check via RBAC dependency

### ✅ 5. Implement command filtering engine

**Target file**: `src/sac/policy/command_filter.py` (new), `src/sac/policy/models.py` (extend)

CommandFilter model: id, pattern (regex), filter_type (whitelist/blacklist), action (block/warn), is_active, created_at.
Seed dangerous commands: `rm -rf /`, `dd if=`, `mkfs`, `shutdown`, `reboot`, `halt`, `init 0`.
evaluate_command(command, filters) → allow/block/warn.

### ✅ 6. Integrate command filter into proxy stream

**Target files**: `src/sac/proxy/ssh.py`, `src/sac/proxy/telnet.py`

- Before forwarding stdin to server, check against command filters
- If blocked: send warning message to client, log to audit, do NOT forward
- If warn: log to audit, forward anyway

### ✅ 7. Implement privilege escalation system

**Target files**: `src/sac/proxy/escalation.py` (new), models in `src/sac/policy/models.py`

EscalationRequest model: id, user_id, session_id, server_id, reason, status (pending/approved/denied/expired), approver_id, approved_until, created_at.
- Intercept `!escalate --reason "..."` in proxy stdin stream
- Create EscalationRequest, store in DB + Redis
- Admin API: POST /api/escalations/{id}/approve (with duration), POST /api/escalations/{id}/deny
- Redis key `escalation:{session_id}` with TTL = approved duration
- Command filter checks Redis before blocking sudo commands

### ✅ 8. Implement real-time session monitoring + force kill

**Target file**: `src/sac/proxy/monitor.py` (new)

- Admin WebSocket endpoint: /ws/admin/sessions — broadcasts active session list
- Session mirror endpoint: /ws/admin/mirror/{session_id} — relay stdout to admin viewer
- Redis Pub/Sub channel per session for stdout broadcast
- DELETE /api/sessions/{session_id} — force terminate session

### ✅ 9. Add time-based access control to policy engine

**Target file**: `src/sac/policy/engine.py` (modify), `src/sac/policy/models.py` (extend)

Policy conditions JSON: add `time_ranges` field (e.g., `[{"days": [1,2,3,4,5], "start": "09:00", "end": "18:00"}]`).
Timezone handling via user/server timezone config.

### ✅ 10. Implement Web SFTP file transfer

**Target files**: `src/sac/proxy/sftp.py` (new)

- asyncssh SFTP client wrapped in REST API
- POST /api/sftp/{server_id}/upload — multipart file upload
- GET /api/sftp/{server_id}/download?path=... — file download
- GET /api/sftp/{server_id}/ls?path=... — directory listing
- File size limit (configurable, default 100MB)
- FileTransferLog model + logging every transfer

### ✅ 11. Implement log integrity (chain hashing)

**Target file**: `src/sac/audit/integrity.py` (new)

- On each AccessLog/CommandLog insert, compute SHA-256 hash including previous entry's hash
- Store hash in a `log_hash` column
- Periodic verification batch job: validate entire hash chain
- Alert on integrity violation

### ✅ 12. Implement alerting system

**Target files**: `src/sac/alert/__init__.py`, `src/sac/alert/models.py`, `src/sac/alert/service.py`, `src/sac/alert/router.py`

AlertRule model: id, event_type, channel (email/webhook), target, is_active.
Event types: policy_violation, session_force_kill, escalation_request, login_failure_threshold.
Channels: email (aiosmtplib), webhook (httpx POST).
API: CRUD /api/alerts/rules, GET /api/alerts/history.

---

## Caveats

1. **Command filter bypass**: Regex matching cannot prevent all bypass techniques (encoding, aliasing, scripts). Compensate with audit logging + monitoring.
2. **Session recording storage**: Large RDP recordings. Plan for NFS/object storage. Monitor disk usage.
3. **Escalation race condition**: Use Redis atomic operations (SETNX) for escalation state to prevent double-approval.
4. **Chain hashing performance**: Hash computation adds latency to log inserts. Consider async background hashing with eventual consistency.

## Dependencies

- Requires Phase B1-3
- Phase F2 depends on this
- Internal ordering: command filtering (5-6) must precede escalation (7) since sudo control depends on filter infrastructure
