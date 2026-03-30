# SAC Frontend — Phase FD1: Session Audit Trails UI Redesign

> JobCode: 010_R5K2N8
> Date: 2026-03-30
> Reference: plan/plan-frontend.md, plan/design_guid.md
> Objective: Redesign the Audit Logs module to match the high-density, dark-theme "Session Audit Trails" design spec

---

## Summary

The existing `Logs.tsx` and `SessionMonitor.tsx` pages use default Ant Design styling and present data in a standard CRUD table pattern. This phase implements the `design_guid.md` specification, which calls for a unified **Session Audit Trails** view with:

- A compact **Advanced Filtering Bar** (Protocol, User/Asset, Status, Date Range)
- A **High-Density Data Table** (~40px rows, 15–20 entries visible, monospaced IDs)
- **Icon-only row actions** (PlayCircle, List, Info) with hover state
- A **Quick View Drawer** on row click
- A **redesigned Playback Modal** with Command Timeline sidebar
- Status dot indicators (pulsing green / solid Slate 500 / red shield)
- Pretendard font + Slate color token system

The existing `Logs.tsx` becomes the entry point for this redesign. The existing `Recordings.tsx` and `SessionMonitor.tsx` pages continue to operate independently; their data is surfaced within the new unified view.

---

## Target Files

| File | Action | Description |
|------|--------|-------------|
| `frontend/src/pages/Logs.tsx` | **Replace** | Becomes `SessionAuditPage` — unified session audit trail |
| `frontend/src/components/audit/AuditFilterBar.tsx` | **Create** | Advanced filtering bar |
| `frontend/src/components/audit/AuditTable.tsx` | **Create** | High-density data table |
| `frontend/src/components/audit/SessionQuickViewDrawer.tsx` | **Create** | Row-click metadata drawer |
| `frontend/src/components/audit/SessionPlaybackModal.tsx` | **Create** | Redesigned playback modal with Command Timeline |
| `frontend/src/components/audit/StatusDot.tsx` | **Create** | Animated status indicator |
| `frontend/src/styles/audit.css` | **Create** | Slate token system + Pretendard import + pulsing animation |
| `frontend/src/api/logs.ts` | **Extend** | Add `listSessionAudit()` combining session_start events + status |
| `frontend/index.html` | **Modify** | Add Pretendard Google Fonts import |

---

## Detailed Todo

> ✅ T1 ~ T10 모두 완료 (2026-03-30)

### T1. Font & Color Token Setup ✅

**File:** `frontend/index.html`

Add Pretendard font via CDN in `<head>`:
```html
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Pretendard:wght@400;500;600;700&display=swap" rel="stylesheet">
```

**File:** `frontend/src/styles/audit.css`

Define Slate design tokens and global audit styles:
```css
/* Slate color tokens matching Tailwind CSS Slate palette */
:root {
  --slate-50:  #f8fafc;
  --slate-100: #f1f5f9;
  --slate-200: #e2e8f0;
  --slate-300: #cbd5e1;
  --slate-400: #94a3b8;
  --slate-500: #64748b;
  --slate-600: #475569;
  --slate-700: #334155;
  --slate-800: #1e293b;
  --slate-900: #0f172a;
  --slate-950: #020617;
  --blue-600:  #2563eb;

  --audit-row-height: 40px;
  --audit-font-cell: 13px;
  --audit-font-header: 10px;
  --audit-font-mono: 'JetBrains Mono', 'Courier New', monospace;
}

/* Table header */
.audit-table .ant-table-thead > tr > th {
  font-family: 'Pretendard', system-ui, sans-serif;
  font-size: var(--audit-font-header);
  font-weight: 700;
  text-transform: uppercase;
  color: var(--slate-500);
  background: var(--slate-900);
  border-bottom: 1px solid var(--slate-700);
  padding: 8px 12px;
}

/* Table row */
.audit-table .ant-table-tbody > tr > td {
  font-family: 'Pretendard', system-ui, sans-serif;
  font-size: var(--audit-font-cell);
  color: var(--slate-200);
  background: var(--slate-900);
  border-bottom: 1px solid var(--slate-800);
  padding: 0 12px;
  height: var(--audit-row-height);
  line-height: var(--audit-row-height);
}

/* Row hover: Blue 600 at 5% opacity */
.audit-table .ant-table-tbody > tr:hover > td {
  background: rgba(37, 99, 235, 0.05) !important;
  cursor: pointer;
}

/* Monospace for IDs, IPs */
.audit-mono {
  font-family: var(--audit-font-mono);
  font-size: 12px;
  color: var(--slate-300);
}

/* Action icons */
.audit-action-icon {
  font-size: 16px;
  color: var(--slate-400);
  cursor: pointer;
  transition: color 0.15s;
}
.audit-action-icon:hover {
  color: #ffffff;
}

/* Pulsing green dot */
@keyframes pulse-green {
  0%, 100% { opacity: 1; transform: scale(1); }
  50%       { opacity: 0.5; transform: scale(1.3); }
}
.status-dot-active {
  display: inline-block;
  width: 8px; height: 8px;
  border-radius: 50%;
  background: #22c55e;
  animation: pulse-green 1.5s ease-in-out infinite;
}
.status-dot-completed {
  display: inline-block;
  width: 8px; height: 8px;
  border-radius: 50%;
  background: var(--slate-500);
}
```

---

### T2. StatusDot Component

**File:** `frontend/src/components/audit/StatusDot.tsx`

```tsx
interface Props {
  status: 'active' | 'completed' | 'terminated'
}

export default function StatusDot({ status }: Props) {
  if (status === 'active') {
    return <span className="status-dot-active" title="Active" />
  }
  if (status === 'terminated') {
    // Red shield icon from @ant-design/icons
    return <SafetyOutlined style={{ color: '#ef4444', fontSize: 14 }} title="Terminated" />
  }
  return <span className="status-dot-completed" title="Completed" />
}
```

Dependencies: `SafetyOutlined` from `@ant-design/icons`.

---

### T3. AuditFilterBar Component

**File:** `frontend/src/components/audit/AuditFilterBar.tsx`

```tsx
export interface AuditFilter {
  protocols: string[]          // multi-select: ssh | rdp | telnet
  status: string               // 'all' | 'active' | 'completed' | 'terminated'
  search: string               // user or asset keyword
  dateRange: [string, string] | null
}

interface Props {
  value: AuditFilter
  onChange: (f: AuditFilter) => void
}
```

Layout: single horizontal row, height 44px, background `var(--slate-800)`, border `1px solid var(--slate-700)`, border-radius 6px, gap 8px.

Controls (left → right):
1. **DatePicker.RangePicker** — `showTime`, `size="small"`, `bordered` style with Slate outline
2. **Select (multi)** for Protocol — options: SSH, RDP, Telnet — placeholder "Protocol", `size="small"`, width 160px
3. **Input.Search** — placeholder "User or Asset", `size="small"`, width 200px
4. **Segmented** or **Radio.Group** — Status toggle: All / Active / Completed / Terminated — `size="small"`
5. **Button** `type="text"` — Reset filters on right edge

Theme override: use `ConfigProvider` locally to set select/input border color to `var(--slate-700)`, text to `var(--slate-200)`.

---

### T4. Extend `api/logs.ts` — Session Audit Data

**File:** `frontend/src/api/logs.ts`

Add new types and function:

```typescript
export interface SessionAuditEntry {
  session_id: string          // from detail field parsed or access log id
  status: 'active' | 'completed' | 'terminated'
  protocol: 'ssh' | 'rdp' | 'telnet'
  user_id: string | null
  user_name: string | null    // enriched if available
  server_id: string | null
  server_host: string | null  // enriched if available
  ip_address: string | null
  started_at: string
  ended_at: string | null
  duration_seconds: number | null
  raw_access_log: AccessLog   // original record
}

export interface SessionAuditParams {
  protocols?: string[]
  status?: string
  search?: string
  date_from?: string
  date_to?: string
  offset?: number
  limit?: number
}

// Fetches access logs filtered to session_start events and enriches them.
// status mapping: only session_start without matching session_end within 24h → 'active'
//                 session_end with result 'terminated' → 'terminated'
//                 normal session_end → 'completed'
export async function listSessionAudit(params: SessionAuditParams): Promise<PaginatedResponse<SessionAuditEntry>> {
  const resp = await client.get<PaginatedResponse<AccessLog>>('/api/audit/access-logs', {
    params: {
      action: 'session_start',
      ...params,
      protocols: params.protocols?.join(','),
    },
  })
  // Client-side enrichment: derive status, protocol, duration from detail field
  // detail field format example: "ssh session to 192.168.1.10 (server_id: ...)"
  const items: SessionAuditEntry[] = resp.data.items.map(log => ({
    session_id: log.id,
    status: deriveStatus(log),
    protocol: deriveProtocol(log),
    user_id: log.user_id,
    user_name: null,
    server_id: log.server_id,
    server_host: null,
    ip_address: log.ip_address,
    started_at: log.timestamp,
    ended_at: null,
    duration_seconds: null,
    raw_access_log: log,
  }))
  return { total: resp.data.total, items }
}

function deriveProtocol(log: AccessLog): 'ssh' | 'rdp' | 'telnet' {
  const d = (log.detail ?? '').toLowerCase()
  if (d.includes('rdp')) return 'rdp'
  if (d.includes('telnet')) return 'telnet'
  return 'ssh'
}

function deriveStatus(log: AccessLog): 'active' | 'completed' | 'terminated' {
  if (log.result === 'terminated') return 'terminated'
  // Sessions marked still active in Redis have no end event yet;
  // use result field: 'success'=completed, null/pending=active
  if (!log.result || log.result === 'active') return 'active'
  return 'completed'
}
```

Add `export async function listCommandLogsForSession(sessionId: string)` — calls existing `listCommandLogs` with `session_id` filter.

---

### T5. AuditTable Component

**File:** `frontend/src/components/audit/AuditTable.tsx`

```tsx
interface Props {
  data: SessionAuditEntry[]
  total: number
  loading: boolean
  page: number
  pageSize: number
  onPageChange: (page: number) => void
  onRowClick: (entry: SessionAuditEntry) => void
  onPlay: (entry: SessionAuditEntry) => void
  onCommandLog: (entry: SessionAuditEntry) => void
}
```

**Columns:**

| Column | Width | Render |
|--------|-------|--------|
| Status | 48px | `<StatusDot status={entry.status} />` |
| Session ID | 160px | `<span className="audit-mono">{id.slice(0,8)}…</span>` |
| Requester | 140px | `<Avatar size={20} />{user_name ?? user_id?.slice(0,8)}` |
| Target Asset | 180px | `<span className="audit-mono">{server_host ?? ip_address}</span>` |
| Protocol | 72px | `<Tag color={colorMap[protocol]}>{protocol.toUpperCase()}</Tag>` |
| Start Time | 140px | formatted timestamp (YYYY-MM-DD HH:mm:ss) |
| Duration | 80px | formatted `{N}m {s}s` or `—` if null |
| Actions | 80px | icon buttons: PlayCircleOutlined, UnorderedListOutlined, InfoCircleOutlined |

Protocol colors: SSH=#0891b2, RDP=#7c3aed, Telnet=#d97706.

Action icons render with `className="audit-action-icon"` and `e.stopPropagation()` to prevent drawer trigger.

Table props:
- `className="audit-table"`
- `rowKey="session_id"`
- `size="small"`
- `pagination={{ pageSize, current: page, total, showSizeChanger: false, showTotal: (n) => \`${n} sessions\` }}`
- `onRow={(record) => ({ onClick: () => onRowClick(record) })}`
- `scroll={{ y: 'calc(100vh - 240px)' }}` — ensures 15-20 rows visible

---

### T6. SessionQuickViewDrawer Component

**File:** `frontend/src/components/audit/SessionQuickViewDrawer.tsx`

```tsx
interface Props {
  entry: SessionAuditEntry | null
  open: boolean
  onClose: () => void
  onPlay: () => void
}
```

Drawer props: `width={480}`, placement `right`, `closeIcon`, background `var(--slate-900)`.

**Content sections:**
1. **Header** — Status dot + session ID (monospace full) + copy button
2. **Metadata grid** — `Descriptions` component, 2 columns, `size="small"`, dark label style:
   - Requester, Target Asset, IP Address, Protocol, Start Time, Duration, Status
3. **Command Timeline preview** — last 5 commands from `listCommandLogsForSession(session_id)`:
   - Each row: timestamp (gray, 10px) + command (monospace, 12px, Slate 200)
   - "View all commands →" link
4. **Action buttons** row at bottom:
   - `<Button icon={<PlayCircleOutlined />}>Play Recording</Button>`
   - `<Button icon={<UnorderedListOutlined />}>All Commands</Button>`

Uses `useQuery` internally to fetch command logs for the selected session, `enabled: !!entry`.

---

### T7. SessionPlaybackModal Component (Redesigned)

**File:** `frontend/src/components/audit/SessionPlaybackModal.tsx`

```tsx
interface Props {
  entry: SessionAuditEntry | null
  open: boolean
  onClose: () => void
}
```

**Layout:** `Modal` with `width="90vw"`, `style={{ top: 20 }}`, no default padding, background `var(--slate-950)`.

Two-column layout inside modal:
- **Left (flex 1):** Player area
  - `AsciiPlayer` or `GuacPlayer` based on recording file extension
  - Dark slate-950 background
  - **Progress bar** at bottom: custom `<input type="range">` styled in Slate colors
  - **Controls bar** below progress:
    - Play/Pause button (white icon)
    - Speed buttons: 0.5x / 1x / 2x / 4x — Slate 600 bg, white on active
    - Elapsed / Total duration display (monospace, Slate 400)
    - Close button top-right
- **Right (280px fixed):** Command Timeline sidebar
  - Header: "Command Timeline" uppercase, Slate 500, 10px
  - Scrollable list of commands from session:
    - Timestamp (Slate 500, 10px)
    - Command text (Slate 200, 12px monospace)
    - Hover: Slate 800 bg
    - Click: seeks player to that timestamp
  - Background: `var(--slate-900)`, border-left `1px solid var(--slate-800)`

**AsciiPlayer integration:** Pass `onSeek` callback so timeline clicks seek to matching event time.

Extend `AsciiPlayer.tsx` props:
```tsx
interface Props {
  url: string
  onSeek?: (time: number) => void  // called by command timeline
  externalSeek?: number             // set by timeline click
}
```
Expose `currentTime` state so parent can render progress.

---

### T8. Redesign `Logs.tsx` → `SessionAuditPage`

**File:** `frontend/src/pages/Logs.tsx`

**Replace the existing file completely.** The new page:

```tsx
export default function SessionAuditPage() {
  const [filter, setFilter] = useState<AuditFilter>(defaultFilter)
  const [page, setPage] = useState(1)
  const [quickView, setQuickView] = useState<{ open: boolean; entry?: SessionAuditEntry }>({ open: false })
  const [playback, setPlayback] = useState<{ open: boolean; entry?: SessionAuditEntry }>({ open: false })

  const { data, isLoading } = useQuery({
    queryKey: ['sessionAudit', filter, page],
    queryFn: () => listSessionAudit({ ...filterToParams(filter), offset: (page-1)*PAGE_SIZE, limit: PAGE_SIZE }),
  })

  return (
    <div style={{ background: 'var(--slate-950)', minHeight: '100vh', padding: 16 }}>
      {/* Page header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 12 }}>
        <Typography.Title level={4} style={{ color: '#fff', margin: 0 }}>
          Session Audit Trails
        </Typography.Title>
        <Button icon={<DownloadOutlined />} size="small" onClick={handleExport}>
          Export
        </Button>
      </div>

      {/* Filtering bar */}
      <AuditFilterBar value={filter} onChange={f => { setFilter(f); setPage(1) }} />

      {/* Data table */}
      <div style={{ marginTop: 12 }}>
        <AuditTable
          data={data?.items ?? []}
          total={data?.total ?? 0}
          loading={isLoading}
          page={page}
          pageSize={PAGE_SIZE}
          onPageChange={setPage}
          onRowClick={entry => setQuickView({ open: true, entry })}
          onPlay={entry => setPlayback({ open: true, entry })}
          onCommandLog={/* opens drawer to commands tab */}
        />
      </div>

      {/* Quick View drawer */}
      <SessionQuickViewDrawer
        entry={quickView.entry ?? null}
        open={quickView.open}
        onClose={() => setQuickView({ open: false })}
        onPlay={() => {
          setPlayback({ open: true, entry: quickView.entry })
          setQuickView({ open: false })
        }}
      />

      {/* Playback modal */}
      <SessionPlaybackModal
        entry={playback.entry ?? null}
        open={playback.open}
        onClose={() => setPlayback({ open: false })}
      />
    </div>
  )
}
```

Import `'../styles/audit.css'` at the top.

**Export handler:**
```typescript
function handleExport() {
  // Convert current filtered data to CSV and trigger download
  const rows = data?.items ?? []
  const csv = [
    ['Session ID', 'Status', 'Protocol', 'User', 'Target', 'Start Time', 'Duration'],
    ...rows.map(r => [r.session_id, r.status, r.protocol, r.user_id, r.server_host ?? r.ip_address, r.started_at, r.duration_seconds?.toString() ?? ''])
  ].map(row => row.join(',')).join('\n')
  const blob = new Blob([csv], { type: 'text/csv' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url; a.download = 'session_audit.csv'; a.click()
  URL.revokeObjectURL(url)
}
```

---

### T9. Ant Design ConfigProvider Dark Theme Override

**File:** `frontend/src/pages/Logs.tsx` (or a wrapping `AuditThemeProvider`)

Wrap the page content with a local `ConfigProvider` for the audit-specific dark theme:

```tsx
<ConfigProvider
  theme={{
    algorithm: theme.darkAlgorithm,
    token: {
      colorBgContainer: '#0f172a',   // slate-900
      colorBgElevated: '#1e293b',    // slate-800
      colorBorder: '#334155',        // slate-700
      colorText: '#e2e8f0',          // slate-200
      colorTextSecondary: '#94a3b8', // slate-400
      fontFamily: "'Pretendard', system-ui, sans-serif",
    },
    components: {
      Table: {
        headerBg: '#020617',         // slate-950
        rowHoverBg: 'rgba(37,99,235,0.05)',
        borderColor: '#1e293b',
      },
      Drawer: {
        colorBgElevated: '#0f172a',
      },
      Modal: {
        contentBg: '#020617',
        headerBg: '#020617',
      },
    },
  }}
>
  {/* ... page content */}
</ConfigProvider>
```

Import `theme` from `antd`.

---

### T10. Routing Update (if needed)

**File:** `frontend/src/App.tsx`

The `/logs` route already maps to `LogsPage` (which is `Logs.tsx`). No routing change is required since we're replacing the file in place.

Verify the route guard allows `viewer` role (not just `admin`) to access `/logs`, since audit trail viewing is needed by operators too. If currently guarded by admin only, relax to `viewer | operator | admin`.

---

## Caveats & Dependencies

1. **Backend data enrichment**: The `SessionAuditEntry` type includes `user_name` and `server_host` which the current `GET /api/audit/access-logs` does not return (only IDs). Initial implementation renders truncated UUIDs. Full name resolution can be added with a follow-up API change or client-side cache lookup using existing `/api/assets/servers` and `/api/rbac/users` data.

2. **Duration calculation**: `duration_seconds` requires matching a `session_end` AccessLog to each `session_start`. Since the API doesn't join these, the initial implementation shows `—` for duration. A dedicated `/api/audit/sessions/{id}` endpoint returning both start/end times would enable this cleanly.

3. **Recording availability**: The playback action is only meaningful if a `RecordingFile` exists for that session. The initial implementation shows the play icon for all rows; a follow-up can check recording existence via `/api/audit/recordings?session_id=...` and disable the icon if none found.

4. **Pretendard license**: Pretendard is an open-source font (OFL license) — safe to use via Google Fonts CDN.

5. **AsciiPlayer seek**: The current `AsciiPlayer.tsx` has no external seek API. Adding `externalSeek` prop requires minor refactor of the event scheduling loop but does not break existing usage.

6. **CSS isolation**: The new `audit.css` overrides Ant Design `ant-table-*` class names globally within `.audit-table` wrapper class. The `className="audit-table"` scoping prevents leaking to other tables.

7. **Existing `Recordings.tsx` and `SessionMonitor.tsx`**: These pages remain unchanged. The new `SessionAuditPage` surfaces the same data but provides a unified audit-focused view. Both old pages remain accessible via their existing routes.

---

## File Summary

```
frontend/src/
├── pages/
│   └── Logs.tsx                         ← Replace (SessionAuditPage)
├── components/
│   └── audit/
│       ├── AuditFilterBar.tsx           ← Create
│       ├── AuditTable.tsx               ← Create
│       ├── SessionQuickViewDrawer.tsx   ← Create
│       ├── SessionPlaybackModal.tsx     ← Create
│       └── StatusDot.tsx                ← Create
│   └── player/
│       └── AsciiPlayer.tsx              ← Extend (add seek support)
├── api/
│   └── logs.ts                          ← Extend (add SessionAuditEntry + listSessionAudit)
├── styles/
│   └── audit.css                        ← Create
└── (index.html)                         ← Modify (Pretendard font)
```

Total: 1 replacement, 5 new components, 1 CSS file, 1 API extension, 1 HTML modification.
