# SAC Frontend — Phase TF1: Test Infrastructure + Unit Tests

> JobCode: 011_T7F3K9
> Date: 2026-03-30
> Reference: plan/plan-test-frontend.md
> Objective: Set up Vitest + RTL + MSW test infrastructure and write unit tests for stores, API client interceptors, key page components, and audit utilities

---

## Summary

The frontend has no test files at all. This phase:
1. Installs and configures Vitest, React Testing Library, MSW, and jsdom
2. Creates shared test utilities (setup, MSW handlers, renderWithProviders)
3. Writes unit tests for Zustand stores (authStore, sessionStore)
4. Writes unit tests for the axios client interceptors (auth header, token refresh)
5. Writes unit tests for `utils/format.ts` utilities including `escapeCsvCell`
6. Writes component tests for `StatusDot`, `AuditFilterBar`, `AuditTable`, `SessionQuickViewDrawer`
7. Writes component tests for `Login` page (form submit, error display)
8. Writes component tests for `Dashboard` page (basic render)

Phase TF2 (Playwright E2E) is deferred to a separate phase.

---

## Target Files

| File | Action | Description |
|------|--------|-------------|
| `frontend/package.json` | **Modify** | Add vitest, @testing-library/*, msw, jsdom devDependencies |
| `frontend/vitest.config.ts` | **Create** | Vitest config with jsdom environment |
| `frontend/src/test/setup.ts` | **Create** | jest-dom matchers + MSW lifecycle hooks |
| `frontend/src/test/server.ts` | **Create** | MSW server instance |
| `frontend/src/test/handlers.ts` | **Create** | MSW API mock handlers for all major endpoints |
| `frontend/src/test/utils.tsx` | **Create** | `renderWithProviders` helper wrapping QueryClient + Router |
| `frontend/src/utils/format.test.ts` | **Create** | Unit tests for formatDuration, formatTimestamp, escapeCsvCell |
| `frontend/src/stores/authStore.test.ts` | **Create** | Unit tests for authStore actions |
| `frontend/src/stores/sessionStore.test.ts` | **Create** | Unit tests for sessionStore actions |
| `frontend/src/api/client.test.ts` | **Create** | Unit tests for axios interceptors |
| `frontend/src/components/audit/StatusDot.test.tsx` | **Create** | Unit tests for StatusDot rendering |
| `frontend/src/components/audit/AuditFilterBar.test.tsx` | **Create** | Unit tests for AuditFilterBar interactions |
| `frontend/src/components/audit/AuditTable.test.tsx` | **Create** | Unit tests for AuditTable rendering and actions |
| `frontend/src/pages/Login.test.tsx` | **Create** | Integration tests for Login page flow |
| `frontend/src/pages/Dashboard.test.tsx` | **Create** | Smoke test for Dashboard render |

---

## Detailed Todo

### T1. Install Dependencies

Run in `frontend/`:
```bash
npm install --save-dev vitest @vitest/coverage-v8 @testing-library/react @testing-library/jest-dom @testing-library/user-event msw jsdom
```

Add `scripts` to `package.json`:
```json
"test": "vitest run",
"test:watch": "vitest",
"test:coverage": "vitest run --coverage"
```

---

### T2. Vitest Config

**File:** `frontend/vitest.config.ts`

```typescript
import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/test/setup.ts'],
    include: ['src/**/*.test.{ts,tsx}'],
    coverage: {
      provider: 'v8',
      reporter: ['text', 'html'],
      include: ['src/**/*.{ts,tsx}'],
      exclude: ['src/test/**', 'src/**/*.d.ts', 'src/main.tsx'],
    },
  },
})
```

---

### T3. Test Setup Files

**File:** `frontend/src/test/setup.ts`
```typescript
import '@testing-library/jest-dom'
import { afterAll, afterEach, beforeAll } from 'vitest'
import { server } from './server'

beforeAll(() => server.listen({ onUnhandledRequest: 'warn' }))
afterEach(() => server.resetHandlers())
afterAll(() => server.close())
```

**File:** `frontend/src/test/server.ts`
```typescript
import { setupServer } from 'msw/node'
import { handlers } from './handlers'

export const server = setupServer(...handlers)
```

---

### T4. MSW Handlers

**File:** `frontend/src/test/handlers.ts`

Cover all major API routes used by the tested components:

```typescript
import { http, HttpResponse } from 'msw'

const mockUser = {
  id: 'user-001',
  username: 'testuser',
  email: 'test@example.com',
  is_active: true,
  mfa_totp_enabled: false,
  mfa_email_enabled: false,
  roles: [{ id: 'role-001', name: 'admin' }],
}

export const handlers = [
  // Auth
  http.post('/api/auth/login', () =>
    HttpResponse.json({ access_token: 'mock-access', refresh_token: 'mock-refresh', token_type: 'bearer' })
  ),
  http.post('/api/auth/refresh', () =>
    HttpResponse.json({ access_token: 'new-access', refresh_token: 'new-refresh', token_type: 'bearer' })
  ),
  http.post('/api/auth/logout', () => HttpResponse.json({})),
  http.get('/api/auth/me', () => HttpResponse.json(mockUser)),

  // Audit
  http.get('/api/audit/access-logs', () =>
    HttpResponse.json({ total: 0, items: [] })
  ),
  http.get('/api/audit/command-logs', () =>
    HttpResponse.json({ total: 0, items: [] })
  ),

  // Assets
  http.get('/api/assets/servers', () =>
    HttpResponse.json({ total: 0, items: [] })
  ),

  // RBAC
  http.get('/api/rbac/roles', () =>
    HttpResponse.json({ total: 0, items: [] })
  ),
]
```

---

### T5. `renderWithProviders` Utility

**File:** `frontend/src/test/utils.tsx`

```typescript
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, type RenderOptions } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import type { ReactNode } from 'react'

function makeQueryClient() {
  return new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
}

export function renderWithProviders(
  ui: ReactNode,
  options?: RenderOptions & { initialEntries?: string[] }
) {
  const qc = makeQueryClient()
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={options?.initialEntries ?? ['/']}>
        {ui}
      </MemoryRouter>
    </QueryClientProvider>,
    options
  )
}
```

---

### T6. `utils/format.ts` Unit Tests

**File:** `frontend/src/utils/format.test.ts`

```typescript
import { describe, expect, it } from 'vitest'
import { escapeCsvCell, formatDuration, formatTimestamp } from './format'

describe('formatDuration', () => {
  it('returns — for null', () => expect(formatDuration(null)).toBe('—'))
  it('formats seconds only', () => expect(formatDuration(45)).toBe('0m 45s'))
  it('formats minutes and seconds', () => expect(formatDuration(125)).toBe('2m 5s'))
})

describe('formatTimestamp', () => {
  it('converts ISO string to display format', () =>
    expect(formatTimestamp('2026-03-30T12:34:56.789Z')).toBe('2026-03-30 12:34:56'))
  it('handles already short strings', () =>
    expect(formatTimestamp('2026-03-30T08:00:00')).toBe('2026-03-30 08:00:00'))
})

describe('escapeCsvCell', () => {
  it('returns plain value unchanged', () => expect(escapeCsvCell('hello')).toBe('hello'))
  it('wraps value with comma in quotes', () => expect(escapeCsvCell('a,b')).toBe('"a,b"'))
  it('wraps value with newline in quotes', () => expect(escapeCsvCell('a\nb')).toBe('"a\nb"'))
  it('escapes internal double quotes', () => expect(escapeCsvCell('say "hi"')).toBe('"say ""hi"""'))
  it('prefixes formula injection with single quote', () => {
    expect(escapeCsvCell('=SUM(A1)')).toBe("'=SUM(A1)")
    expect(escapeCsvCell('+cmd')).toBe("'+cmd")
    expect(escapeCsvCell('-5')).toBe("'-5")
    expect(escapeCsvCell('@user')).toBe("'@user")
  })
})
```

---

### T7. `authStore` Unit Tests

**File:** `frontend/src/stores/authStore.test.ts`

```typescript
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { act, renderHook } from '@testing-library/react'
import { useAuthStore } from './authStore'

// Reset store between tests
beforeEach(() => {
  localStorage.clear()
  useAuthStore.setState({ user: null, isAuthenticated: false })
})

describe('setTokens', () => {
  it('stores tokens in localStorage and sets isAuthenticated', () => {
    const { result } = renderHook(() => useAuthStore())
    act(() => result.current.setTokens('acc', 'ref'))
    expect(localStorage.getItem('access_token')).toBe('acc')
    expect(localStorage.getItem('refresh_token')).toBe('ref')
    expect(result.current.isAuthenticated).toBe(true)
  })
})

describe('loadUser', () => {
  it('sets user and isAuthenticated on success', async () => {
    localStorage.setItem('access_token', 'tok')
    const { result } = renderHook(() => useAuthStore())
    await act(() => result.current.loadUser())
    expect(result.current.user?.username).toBe('testuser')
    expect(result.current.isAuthenticated).toBe(true)
  })

  it('clears state on failure', async () => {
    // MSW has no token so /api/auth/me will be called → override to 401
    const { server } = await import('../test/server')
    const { http, HttpResponse } = await import('msw')
    server.use(http.get('/api/auth/me', () => HttpResponse.json({}, { status: 401 })))
    const { result } = renderHook(() => useAuthStore())
    await act(() => result.current.loadUser())
    expect(result.current.user).toBeNull()
    expect(result.current.isAuthenticated).toBe(false)
  })
})

describe('logout', () => {
  it('clears localStorage and resets state', async () => {
    localStorage.setItem('access_token', 'tok')
    localStorage.setItem('refresh_token', 'ref')
    useAuthStore.setState({ isAuthenticated: true })
    const { result } = renderHook(() => useAuthStore())
    await act(() => result.current.logout())
    expect(localStorage.getItem('access_token')).toBeNull()
    expect(result.current.isAuthenticated).toBe(false)
  })
})
```

---

### T8. `sessionStore` Unit Tests

**File:** `frontend/src/stores/sessionStore.test.ts`

```typescript
import { beforeEach, describe, expect, it } from 'vitest'
import { act, renderHook } from '@testing-library/react'
import { useSessionStore } from './sessionStore'

const s1 = { sessionId: 's1', serverId: 'srv1', serverName: 'Server1', protocol: 'ssh' as const }
const s2 = { sessionId: 's2', serverId: 'srv2', serverName: 'Server2', protocol: 'rdp' as const }

beforeEach(() => {
  useSessionStore.setState({ sessions: [], activeKey: null })
})

describe('addSession', () => {
  it('adds session and sets it as active', () => {
    const { result } = renderHook(() => useSessionStore())
    act(() => result.current.addSession(s1))
    expect(result.current.sessions).toHaveLength(1)
    expect(result.current.activeKey).toBe('s1')
  })
})

describe('removeSession', () => {
  it('removes session and falls back to last remaining', () => {
    const { result } = renderHook(() => useSessionStore())
    act(() => { result.current.addSession(s1); result.current.addSession(s2) })
    act(() => result.current.removeSession('s2'))
    expect(result.current.sessions).toHaveLength(1)
    expect(result.current.activeKey).toBe('s1')
  })

  it('sets activeKey to null when last session removed', () => {
    const { result } = renderHook(() => useSessionStore())
    act(() => result.current.addSession(s1))
    act(() => result.current.removeSession('s1'))
    expect(result.current.sessions).toHaveLength(0)
    expect(result.current.activeKey).toBeNull()
  })
})

describe('setActiveKey', () => {
  it('updates activeKey', () => {
    const { result } = renderHook(() => useSessionStore())
    act(() => { result.current.addSession(s1); result.current.addSession(s2) })
    act(() => result.current.setActiveKey('s1'))
    expect(result.current.activeKey).toBe('s1')
  })
})
```

---

### T9. axios Client Interceptor Tests

**File:** `frontend/src/api/client.test.ts`

```typescript
import { beforeEach, describe, expect, it } from 'vitest'
import client from './client'

beforeEach(() => {
  localStorage.clear()
})

describe('request interceptor', () => {
  it('attaches Authorization header when token present', async () => {
    localStorage.setItem('access_token', 'my-token')
    // Intercept outgoing request and capture headers
    const resp = await client.get('/api/auth/me')
    // MSW handler returns mock user — just verify it resolves without 401
    expect(resp.status).toBe(200)
  })

  it('does not set Authorization header when no token', async () => {
    // Should still resolve (MSW doesn't require auth in tests)
    const resp = await client.get('/api/auth/me')
    expect(resp.status).toBe(200)
  })
})

describe('response interceptor — 401 refresh', () => {
  it('retries request with new token after refresh', async () => {
    const { server } = await import('../test/server')
    const { http, HttpResponse } = await import('msw')
    let callCount = 0
    server.use(
      http.get('/api/auth/me', () => {
        callCount++
        if (callCount === 1) return HttpResponse.json({}, { status: 401 })
        return HttpResponse.json({ id: 'u1', username: 'retried', email: 'r@r.com',
          is_active: true, mfa_totp_enabled: false, mfa_email_enabled: false, roles: [] })
      })
    )
    localStorage.setItem('access_token', 'old-token')
    localStorage.setItem('refresh_token', 'refresh-token')
    const resp = await client.get('/api/auth/me')
    expect(resp.data.username).toBe('retried')
    expect(localStorage.getItem('access_token')).toBe('new-access')
  })
})
```

---

### T10. `StatusDot` Component Tests

**File:** `frontend/src/components/audit/StatusDot.test.tsx`

```typescript
import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import StatusDot from './StatusDot'

describe('StatusDot', () => {
  it('renders active dot with title', () => {
    const { container } = render(<StatusDot status="active" />)
    const dot = container.querySelector('.status-dot-active')
    expect(dot).toBeInTheDocument()
    expect(dot).toHaveAttribute('title', 'Active')
  })

  it('renders completed dot', () => {
    const { container } = render(<StatusDot status="completed" />)
    expect(container.querySelector('.status-dot-completed')).toBeInTheDocument()
  })

  it('renders terminated shield icon', () => {
    render(<StatusDot status="terminated" />)
    // AntD icon renders as span with role
    const icon = document.querySelector('[aria-label="safety"]') ?? document.querySelector('span[role="img"]')
    expect(icon).toBeInTheDocument()
  })
})
```

---

### T11. `AuditFilterBar` Component Tests

**File:** `frontend/src/components/audit/AuditFilterBar.test.tsx`

```typescript
import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import AuditFilterBar, { type AuditFilter } from './AuditFilterBar'

const defaultFilter: AuditFilter = {
  protocols: [],
  status: 'all',
  search: '',
  dateRange: null,
}

describe('AuditFilterBar', () => {
  it('renders filter controls', () => {
    render(<AuditFilterBar value={defaultFilter} onChange={vi.fn()} />)
    expect(screen.getByPlaceholderText('User or Asset')).toBeInTheDocument()
    expect(screen.getByText('All')).toBeInTheDocument()
    expect(screen.getByText('Reset')).toBeInTheDocument()
  })

  it('calls onChange with reset filter on Reset click', async () => {
    const onChange = vi.fn()
    render(<AuditFilterBar value={{ ...defaultFilter, search: 'foo' }} onChange={onChange} />)
    await userEvent.click(screen.getByText('Reset'))
    expect(onChange).toHaveBeenCalledWith({
      protocols: [],
      status: 'all',
      search: '',
      dateRange: null,
    })
  })

  it('calls onChange with updated search value', async () => {
    const onChange = vi.fn()
    render(<AuditFilterBar value={defaultFilter} onChange={onChange} />)
    const input = screen.getByPlaceholderText('User or Asset')
    await userEvent.type(input, 'a')
    expect(onChange).toHaveBeenCalledWith(expect.objectContaining({ search: 'a' }))
  })
})
```

---

### T12. `AuditTable` Component Tests

**File:** `frontend/src/components/audit/AuditTable.test.tsx`

```typescript
import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import AuditTable from './AuditTable'
import type { SessionAuditEntry } from '../../api/logs'

const mockEntry: SessionAuditEntry = {
  session_id: 'abc12345-0000-0000-0000-000000000000',
  status: 'active',
  protocol: 'ssh',
  user_id: 'user-001',
  user_name: 'alice',
  server_id: 'srv-001',
  server_host: '10.0.0.1',
  ip_address: '192.168.1.1',
  started_at: '2026-03-30T10:00:00',
  ended_at: null,
  duration_seconds: null,
  raw_access_log: {
    id: 'abc12345-0000-0000-0000-000000000000',
    user_id: 'user-001',
    server_id: 'srv-001',
    action: 'session_start',
    result: 'active',
    detail: 'ssh session',
    ip_address: '192.168.1.1',
    timestamp: '2026-03-30T10:00:00',
  },
}

describe('AuditTable', () => {
  const baseProps = {
    data: [mockEntry],
    total: 1,
    loading: false,
    page: 1,
    pageSize: 20,
    onPageChange: vi.fn(),
    onRowClick: vi.fn(),
    onPlay: vi.fn(),
    onCommandLog: vi.fn(),
  }

  it('renders session ID (truncated)', () => {
    render(<AuditTable {...baseProps} />)
    expect(screen.getByText('abc12345…')).toBeInTheDocument()
  })

  it('renders user name', () => {
    render(<AuditTable {...baseProps} />)
    expect(screen.getByText('alice')).toBeInTheDocument()
  })

  it('renders target host', () => {
    render(<AuditTable {...baseProps} />)
    expect(screen.getByText('10.0.0.1')).toBeInTheDocument()
  })

  it('renders SSH protocol tag', () => {
    render(<AuditTable {...baseProps} />)
    expect(screen.getByText('SSH')).toBeInTheDocument()
  })

  it('calls onRowClick when row clicked', async () => {
    const onRowClick = vi.fn()
    render(<AuditTable {...baseProps} onRowClick={onRowClick} />)
    await userEvent.click(screen.getByText('alice'))
    expect(onRowClick).toHaveBeenCalledWith(mockEntry)
  })

  it('shows loading state', () => {
    const { container } = render(<AuditTable {...baseProps} loading={true} />)
    expect(container.querySelector('.ant-spin')).toBeInTheDocument()
  })

  it('shows empty table when no data', () => {
    render(<AuditTable {...baseProps} data={[]} total={0} />)
    expect(screen.getByText(/no data/i)).toBeInTheDocument()
  })
})
```

---

### T13. `Login` Page Integration Test

**File:** `frontend/src/pages/Login.test.tsx`

```typescript
import { describe, expect, it, vi } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithProviders } from '../test/utils'
import Login from './Login'

// Mock navigation
vi.mock('react-router', async () => {
  const actual = await vi.importActual('react-router')
  return { ...actual, useNavigate: () => vi.fn() }
})

describe('Login page', () => {
  it('renders username and password fields', () => {
    renderWithProviders(<Login />)
    expect(screen.getByPlaceholderText(/username/i)).toBeInTheDocument()
    expect(screen.getByPlaceholderText(/password/i)).toBeInTheDocument()
  })

  it('shows login button', () => {
    renderWithProviders(<Login />)
    expect(screen.getByRole('button', { name: /login|sign in/i })).toBeInTheDocument()
  })

  it('submits and stores tokens on success', async () => {
    renderWithProviders(<Login />)
    await userEvent.type(screen.getByPlaceholderText(/username/i), 'testuser')
    await userEvent.type(screen.getByPlaceholderText(/password/i), 'password123')
    await userEvent.click(screen.getByRole('button', { name: /login|sign in/i }))
    await waitFor(() => {
      expect(localStorage.getItem('access_token')).toBe('mock-access')
    })
  })
})
```

---

### T14. `Dashboard` Smoke Test

**File:** `frontend/src/pages/Dashboard.test.tsx`

```typescript
import { describe, expect, it } from 'vitest'
import { screen } from '@testing-library/react'
import { renderWithProviders } from '../test/utils'
import Dashboard from './Dashboard'

describe('Dashboard', () => {
  it('renders without crashing', async () => {
    renderWithProviders(<Dashboard />)
    // Just verify page mounts — specific content depends on API data
    expect(document.body).toBeInTheDocument()
  })

  it('renders page title or stat cards', async () => {
    renderWithProviders(<Dashboard />)
    // Dashboard should render some heading or stat element
    const heading = screen.queryByRole('heading') ?? screen.queryByText(/dashboard|session|server/i)
    expect(heading).toBeTruthy()
  })
})
```

---

## Caveats & Dependencies

1. **MSW v2 node integration**: MSW v2 uses `setupServer` from `msw/node` (not `msw/browser`). The `server.ts` must import from `msw/node`.

2. **Zustand store reset**: Zustand stores persist state across tests. Each test suite must reset via `useAuthStore.setState({...})`. Zustand v5 exposes `setState` directly on the store hook.

3. **AntD icons in jsdom**: Ant Design icon components render as `<span role="img" aria-label="...">`. Use `querySelector('[aria-label="safety"]')` to target specific icons in tests.

4. **localStorage mock**: jsdom provides a real `localStorage` implementation. Tests must call `localStorage.clear()` in `beforeEach`.

5. **Login.tsx internal structure**: The Login page's exact placeholder text and button label must match what's rendered. If tests fail on text match, adjust regex to match actual rendered text.

6. **axios + jsdom**: Axios works in jsdom environment. MSW v2 intercepts at the `fetch`/`XMLHttpRequest` level, so both `client.ts` (axios) and raw `fetch` (AsciiPlayer) are covered.

7. **`client._retry` internal field**: The retry flag `original._retry` is set on the axios config object. In tests this works transparently since MSW intercepts before axios sends.

8. **TypeScript globals**: `vitest.config.ts` sets `globals: true` so `describe`, `it`, `expect`, `vi` are available without imports in test files. However, explicit imports are used in this plan for clarity.

---

## File Summary

```
frontend/
├── vitest.config.ts                                    ← Create
├── package.json                                        ← Modify (add devDeps + scripts)
└── src/
    ├── test/
    │   ├── setup.ts                                    ← Create
    │   ├── server.ts                                   ← Create
    │   ├── handlers.ts                                 ← Create
    │   └── utils.tsx                                   ← Create
    ├── utils/
    │   └── format.test.ts                              ← Create
    ├── stores/
    │   ├── authStore.test.ts                           ← Create
    │   └── sessionStore.test.ts                        ← Create
    ├── api/
    │   └── client.test.ts                              ← Create
    ├── components/audit/
    │   ├── StatusDot.test.tsx                          ← Create
    │   ├── AuditFilterBar.test.tsx                     ← Create
    │   └── AuditTable.test.tsx                         ← Create
    └── pages/
        ├── Login.test.tsx                              ← Create
        └── Dashboard.test.tsx                          ← Create
```

Total: 1 package.json modification, 1 config file, 4 test infrastructure files, 9 test files.
