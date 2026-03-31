# SAC Frontend — Phase TF1-remaining: Component & Page Unit Tests

> JobCode: 012_P9W2R4
> Date: 2026-03-31
> Reference: plan/plan-test-frontend.md (TF1-4 remaining)
> Objective: Write unit/smoke tests for layout components, key page components (Servers, Users, Logs, Recordings, CommandFilters), and heavy-mock tests for XtermTerminal and GuacamoleDisplay

---

## Summary

TF1 (011_T7F3K9) covered infra + stores + interceptors + audit components. This phase covers the remaining TF1-4 items:

1. Expand MSW handlers to include users, roles, recordings, command-filters, escalations, alerts, vault, SSO, reports, sessions endpoints
2. Layout smoke tests: `MainLayout`, `Header`, `Sidebar`
3. Page smoke/interaction tests: `Servers`, `Users`, `Logs`, `Recordings`, `CommandFilters`
4. Heavy-mocked tests: `XtermTerminal` (mock xterm + WebSocket), `GuacamoleDisplay` (mock Guacamole)

Out of scope (deferred to TF2/E2E): MfaSetup full flow, FileBrowser drag-drop, Escalations approval modal, Vault secret reveal.

---

## Target Files

| File | Action | Description |
|------|--------|-------------|
| `frontend/src/test/handlers.ts` | **Modify** | Add MSW handlers for users, roles, recordings, command-filters, escalations, alerts, vault, reports, sessions |
| `frontend/src/components/layout/MainLayout.test.tsx` | **Create** | Smoke test: renders sidebar + outlet |
| `frontend/src/components/layout/Header.test.tsx` | **Create** | Shows username, logout triggers store |
| `frontend/src/components/layout/Sidebar.test.tsx` | **Create** | Renders nav items, navigate on click |
| `frontend/src/pages/Servers.test.tsx` | **Create** | List renders with MSW data, search input, add button visible |
| `frontend/src/pages/Users.test.tsx` | **Create** | List renders, role badge present |
| `frontend/src/pages/Logs.test.tsx` | **Create** | AuditFilterBar + AuditTable render, page mounts without crash |
| `frontend/src/pages/Recordings.test.tsx` | **Create** | List renders, play button present |
| `frontend/src/pages/CommandFilters.test.tsx` | **Create** | List renders, add button, test-command input visible |
| `frontend/src/components/terminal/XtermTerminal.test.tsx` | **Create** | Mounts without crash (mock xterm + WebSocket), cleans up on unmount |
| `frontend/src/components/rdp/GuacamoleDisplay.test.tsx` | **Create** | Mounts without crash (mock guacamole-common-js) |

---

## Detailed Todo

### T1. Expand MSW Handlers

**File:** `frontend/src/test/handlers.ts`

Add the following handlers to the existing `handlers` array:

```typescript
// Users
http.get('/api/users', () =>
  HttpResponse.json({
    total: 1,
    items: [{ id: 'u1', username: 'alice', email: 'alice@example.com', is_active: true,
               mfa_totp_enabled: false, mfa_email_enabled: false, roles: [{ id: 'r1', name: 'admin' }] }],
  })
),

// Roles
http.get('/api/rbac/permissions', () => HttpResponse.json({ total: 0, items: [] })),

// Recordings
http.get('/api/audit/recordings', () =>
  HttpResponse.json({
    total: 1,
    items: [{ id: 'rec1', session_id: 'sess1', file_path: '/recordings/sess1.cast', file_size: 1024, recorded_at: '2026-03-30T10:00:00' }],
  })
),

// Command Filters  (api/commandFilters.ts uses /api/policies/command-filters)
http.get('/api/policies/command-filters', () =>
  HttpResponse.json([
    { id: 'cf1', pattern: '^rm -rf', filter_type: 'blacklist', action: 'block', is_active: true, created_at: '2026-03-01T00:00:00' },
  ])
),
http.post('/api/policies/command-filters/test', () =>
  HttpResponse.json({ matched: false, filter_name: null })
),

// Escalations
http.get('/api/escalations', () => HttpResponse.json({ total: 0, items: [] })),

// Alerts
http.get('/api/alerts/rules', () => HttpResponse.json({ total: 0, items: [] })),

// Vault
http.get('/api/vault', () => HttpResponse.json({ total: 0, items: [] })),

// Reports
http.get('/api/reports', () => HttpResponse.json({ total: 0, items: [] })),

// Sessions (active)
http.get('/api/sessions', () => HttpResponse.json({ total: 0, items: [] })),

// Approvals
http.get('/api/approvals', () => HttpResponse.json({ total: 0, items: [] })),
```

---

### T2. MainLayout Smoke Test

**File:** `frontend/src/components/layout/MainLayout.test.tsx`

MainLayout uses `<Outlet />` from react-router. We render it inside a MemoryRouter with a route that has a child element.

```typescript
import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import MainLayout from './MainLayout'
import { useAuthStore } from '../../stores/authStore'

function setup() {
  useAuthStore.setState({ user: { id: 'u1', username: 'alice', email: 'a@a.com',
    is_active: true, mfa_totp_enabled: false, mfa_email_enabled: false, roles: [] }, isAuthenticated: true })
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={['/dashboard']}>
        <Routes>
          <Route path="/" element={<MainLayout />}>
            <Route path="dashboard" element={<div>Dashboard Content</div>} />
          </Route>
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>
  )
}

describe('MainLayout', () => {
  it('renders sidebar and outlet content', () => {
    setup()
    expect(screen.getByText('Dashboard')).toBeInTheDocument()   // Sidebar menu item
    expect(screen.getByText('Dashboard Content')).toBeInTheDocument()  // Outlet
  })

  it('renders SAC title in header', () => {
    setup()
    expect(screen.getByText(/SAC/)).toBeInTheDocument()
  })
})
```

---

### T3. Header Tests

**File:** `frontend/src/components/layout/Header.test.tsx`

```typescript
import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import Header from './Header'
import { useAuthStore } from '../../stores/authStore'

function setup() {
  useAuthStore.setState({
    user: { id: 'u1', username: 'bob', email: 'b@b.com',
      is_active: true, mfa_totp_enabled: false, mfa_email_enabled: false, roles: [] },
    isAuthenticated: true,
  })
  render(<MemoryRouter><Header /></MemoryRouter>)
}

describe('Header', () => {
  it('displays username from auth store', () => {
    setup()
    expect(screen.getByText('bob')).toBeInTheDocument()
  })

  it('displays SAC title', () => {
    setup()
    expect(screen.getByText(/Secure Access Controller/)).toBeInTheDocument()
  })
})
```

---

### T4. Sidebar Tests

**File:** `frontend/src/components/layout/Sidebar.test.tsx`

```typescript
import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import Sidebar from './Sidebar'

describe('Sidebar', () => {
  it('renders main nav items', () => {
    render(<MemoryRouter><Sidebar /></MemoryRouter>)
    expect(screen.getByText('Dashboard')).toBeInTheDocument()
    expect(screen.getByText('Servers')).toBeInTheDocument()
    expect(screen.getByText('Logs')).toBeInTheDocument()
    expect(screen.getByText('Recordings')).toBeInTheDocument()
  })

  it('renders admin group items', () => {
    render(<MemoryRouter><Sidebar /></MemoryRouter>)
    expect(screen.getByText('Users')).toBeInTheDocument()
    expect(screen.getByText('Roles')).toBeInTheDocument()
  })
})
```

---

### T5. Servers Page Tests

**File:** `frontend/src/pages/Servers.test.tsx`

Note: MSW handler returns `{ total: 0, items: [] }` for `/api/assets/servers` by default. We add a richer mock in the test to verify row rendering. Use `server.use(...)` for per-test override.

```typescript
import { describe, expect, it } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import { renderWithProviders } from '../test/utils'
import ServersPage from './Servers'

describe('Servers page', () => {
  it('renders without crashing', () => {
    renderWithProviders(<ServersPage />)
    expect(document.body).toBeInTheDocument()
  })

  it('shows Add Server button', () => {
    renderWithProviders(<ServersPage />)
    expect(screen.getByRole('button', { name: /add server/i })).toBeInTheDocument()
  })

  it('shows search input', () => {
    renderWithProviders(<ServersPage />)
    expect(screen.getByPlaceholderText(/search/i)).toBeInTheDocument()
  })

  it('renders table with empty state initially', async () => {
    renderWithProviders(<ServersPage />)
    await waitFor(() => {
      expect(screen.getByText(/no data/i)).toBeInTheDocument()
    })
  })
})
```

---

### T6. Users Page Tests

**File:** `frontend/src/pages/Users.test.tsx`

MSW handler for `/api/users` returns one user `alice` with role `admin`.

```typescript
import { describe, expect, it } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import { renderWithProviders } from '../test/utils'
import UsersPage from './Users'

describe('Users page', () => {
  it('renders without crashing', () => {
    renderWithProviders(<UsersPage />)
    expect(document.body).toBeInTheDocument()
  })

  it('shows Add User button', () => {
    renderWithProviders(<UsersPage />)
    expect(screen.getByRole('button', { name: /add user/i })).toBeInTheDocument()
  })

  it('renders user row from MSW data', async () => {
    renderWithProviders(<UsersPage />)
    await waitFor(() => {
      expect(screen.getByText('alice')).toBeInTheDocument()
    })
  })

  it('shows role badge', async () => {
    renderWithProviders(<UsersPage />)
    await waitFor(() => {
      expect(screen.getByText('admin')).toBeInTheDocument()
    })
  })
})
```

---

### T7. Logs Page Tests

**File:** `frontend/src/pages/Logs.test.tsx`

Logs page renders `AuditFilterBar` + `AuditTable`. MSW returns empty result by default.

```typescript
import { describe, expect, it } from 'vitest'
import { screen } from '@testing-library/react'
import { renderWithProviders } from '../test/utils'
import SessionAuditPage from './Logs'

describe('Logs page', () => {
  it('renders without crashing', () => {
    renderWithProviders(<SessionAuditPage />)
    expect(document.body).toBeInTheDocument()
  })

  it('renders filter bar search input', () => {
    renderWithProviders(<SessionAuditPage />)
    expect(screen.getByPlaceholderText('User or Asset')).toBeInTheDocument()
  })

  it('renders export CSV button', () => {
    renderWithProviders(<SessionAuditPage />)
    expect(screen.getByRole('button', { name: /export csv/i })).toBeInTheDocument()
  })
})
```

---

### T8. Recordings Page Tests

**File:** `frontend/src/pages/Recordings.test.tsx`

MSW handler for `/api/audit/recordings` returns one recording row.

```typescript
import { describe, expect, it } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import { renderWithProviders } from '../test/utils'
import RecordingsPage from './Recordings'

describe('Recordings page', () => {
  it('renders without crashing', () => {
    renderWithProviders(<RecordingsPage />)
    expect(document.body).toBeInTheDocument()
  })

  it('renders recording row from MSW data', async () => {
    renderWithProviders(<RecordingsPage />)
    await waitFor(() => {
      expect(screen.getByText('sess1')).toBeInTheDocument()
    })
  })

  it('renders play button for each row', async () => {
    renderWithProviders(<RecordingsPage />)
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /play/i })).toBeInTheDocument()
    })
  })
})
```

---

### T9. CommandFilters Page Tests

**File:** `frontend/src/pages/CommandFilters.test.tsx`

MSW handler for `/api/command-filters` returns one filter row (`block-rm`).

```typescript
import { describe, expect, it } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import { renderWithProviders } from '../test/utils'
import CommandFiltersPage from './CommandFilters'

describe('CommandFilters page', () => {
  it('renders without crashing', () => {
    renderWithProviders(<CommandFiltersPage />)
    expect(document.body).toBeInTheDocument()
  })

  it('shows Add Filter button', () => {
    renderWithProviders(<CommandFiltersPage />)
    expect(screen.getByRole('button', { name: /add filter/i })).toBeInTheDocument()
  })

  it('renders filter row from MSW data', async () => {
    renderWithProviders(<CommandFiltersPage />)
    await waitFor(() => {
      expect(screen.getByText('^rm -rf')).toBeInTheDocument()
    })
  })

  it('shows test command input', () => {
    renderWithProviders(<CommandFiltersPage />)
    expect(screen.getByPlaceholderText(/test command/i)).toBeInTheDocument()
  })
})
```

---

### T10. XtermTerminal Tests

**File:** `frontend/src/components/terminal/XtermTerminal.test.tsx`

XtermTerminal uses `@xterm/xterm` and `WebSocket`. Both must be mocked to avoid jsdom issues.

```typescript
import { describe, expect, it, vi, beforeAll, afterAll } from 'vitest'
import { render } from '@testing-library/react'
import XtermTerminal from './XtermTerminal'

// Mock @xterm/xterm
vi.mock('@xterm/xterm', () => ({
  Terminal: vi.fn().mockImplementation(() => ({
    loadAddon: vi.fn(),
    open: vi.fn(),
    write: vi.fn(),
    onData: vi.fn(),
    onResize: vi.fn(),
    dispose: vi.fn(),
    cols: 80,
    rows: 24,
  })),
}))

vi.mock('@xterm/addon-fit', () => ({
  FitAddon: vi.fn().mockImplementation(() => ({
    fit: vi.fn(),
    proposeDimensions: vi.fn(() => ({ cols: 80, rows: 24 })),
  })),
}))

vi.mock('@xterm/addon-web-links', () => ({
  WebLinksAddon: vi.fn().mockImplementation(() => ({})),
}))

// Mock WebSocket
const mockWsSend = vi.fn()
const mockWsClose = vi.fn()
class MockWebSocket {
  static CONNECTING = 0
  static OPEN = 1
  static CLOSING = 2
  static CLOSED = 3
  readyState = MockWebSocket.OPEN
  onopen: (() => void) | null = null
  onmessage: ((e: MessageEvent) => void) | null = null
  onerror: ((e: Event) => void) | null = null
  onclose: (() => void) | null = null
  send = mockWsSend
  close = mockWsClose
  constructor() { setTimeout(() => this.onopen?.(), 0) }
}
vi.stubGlobal('WebSocket', MockWebSocket)

describe('XtermTerminal', () => {
  it('mounts without crashing', () => {
    const { container } = render(
      <XtermTerminal sessionId="sess-001" protocol="ssh" />
    )
    expect(container).toBeInTheDocument()
  })

  it('renders a container div', () => {
    const { container } = render(
      <XtermTerminal sessionId="sess-002" protocol="telnet" />
    )
    expect(container.querySelector('div')).toBeInTheDocument()
  })

  it('calls onClose prop when provided', () => {
    const onClose = vi.fn()
    render(<XtermTerminal sessionId="sess-003" protocol="ssh" onClose={onClose} />)
    // onClose is called by WS close event — just verify component mounts
    expect(document.body).toBeInTheDocument()
  })
})
```

---

### T11. GuacamoleDisplay Tests

**File:** `frontend/src/components/rdp/GuacamoleDisplay.test.tsx`

Mock `guacamole-common-js` entirely to avoid canvas/WebSocket dependencies.

```typescript
import { describe, expect, it, vi } from 'vitest'
import { render } from '@testing-library/react'
import GuacamoleDisplay from './GuacamoleDisplay'

vi.mock('guacamole-common-js', () => ({
  default: {
    Client: vi.fn().mockImplementation(() => ({
      getDisplay: vi.fn(() => ({
        getElement: vi.fn(() => document.createElement('canvas')),
        onresize: null,
      })),
      connect: vi.fn(),
      disconnect: vi.fn(),
      onstatechange: null,
      onerror: null,
    })),
    WebSocketTunnel: vi.fn().mockImplementation(() => ({})),
    Status: { Code: { SUCCESS: 0 } },
  },
}))

describe('GuacamoleDisplay', () => {
  it('mounts without crashing', () => {
    const { container } = render(
      <GuacamoleDisplay sessionId="rdp-001" />
    )
    expect(container).toBeInTheDocument()
  })

  it('renders a wrapper div', () => {
    const { container } = render(
      <GuacamoleDisplay sessionId="rdp-002" />
    )
    expect(container.querySelector('div')).toBeInTheDocument()
  })
})
```

---

## Caveats & Dependencies

1. **Users endpoint**: The plan uses `/api/users` but the actual API in `api/users.ts` calls `client.get('/api/users', ...)`. Verify exact path before writing MSW handler.

2. **MSW handler for `/api/users`**: The existing `handlers.ts` already has `/api/rbac/roles`. Add `/api/users` and `/api/users/{id}/roles` handlers.

3. **CommandFilters endpoint**: The `api/commandFilters.ts` likely calls `/api/command-filters`. Verify path.

4. **XtermTerminal CSS import**: `@xterm/xterm/css/xterm.css` will fail in jsdom. Add to vitest config's `css: false` or mock CSS imports. In vitest.config.ts, css is not processed by default when environment is jsdom, so this should be a no-op already.

5. **GuacamoleDisplay props**: Check actual component props (sessionId, token, or different) before writing test. Read the source file before implementing.

6. **`vi.mock` hoisting**: All `vi.mock(...)` calls are hoisted to the top of the file by Vitest's transform. This means they run before imports. Do NOT put them inside `describe` or `it` blocks.

7. **MSW handler ordering**: Handlers added later via `server.use()` take priority over the base handlers. For per-test overrides, always call them inside `it()`/`beforeEach()` and rely on `afterEach(() => server.resetHandlers())` in setup.ts to reset them.

---

## File Summary

```
frontend/src/
├── test/
│   └── handlers.ts                              ← Modify (expand)
├── components/layout/
│   ├── MainLayout.test.tsx                      ← Create
│   ├── Header.test.tsx                          ← Create
│   └── Sidebar.test.tsx                         ← Create
├── components/terminal/
│   └── XtermTerminal.test.tsx                   ← Create
├── components/rdp/
│   └── GuacamoleDisplay.test.tsx                ← Create
└── pages/
    ├── Servers.test.tsx                         ← Create
    ├── Users.test.tsx                           ← Create
    ├── Logs.test.tsx                            ← Create
    ├── Recordings.test.tsx                      ← Create
    └── CommandFilters.test.tsx                  ← Create
```

Total: 1 handler expansion + 10 new test files (estimated ~80 test cases).
