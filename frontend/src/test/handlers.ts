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
  http.post('/api/auth/login', () =>
    HttpResponse.json({ access_token: 'mock-access', refresh_token: 'mock-refresh', token_type: 'bearer' })
  ),
  http.post('/api/auth/refresh', () =>
    HttpResponse.json({ access_token: 'new-access', refresh_token: 'new-refresh', token_type: 'bearer' })
  ),
  http.post('/api/auth/logout', () => HttpResponse.json({})),
  http.get('/api/auth/me', () => HttpResponse.json(mockUser)),

  http.get('/api/audit/access-logs', () =>
    HttpResponse.json({ total: 0, items: [] })
  ),
  http.get('/api/audit/command-logs', () =>
    HttpResponse.json({ total: 0, items: [] })
  ),

  http.get('/api/assets/servers', () =>
    HttpResponse.json({ total: 0, items: [] })
  ),

  http.get('/api/rbac/roles', () =>
    HttpResponse.json({ total: 0, items: [] })
  ),

  http.get('/api/sso/providers', () =>
    HttpResponse.json([])
  ),

  http.get('/api/users', () =>
    HttpResponse.json({
      total: 1,
      items: [{
        id: 'u1', username: 'alice', email: 'alice@example.com', is_active: true,
        mfa_totp_enabled: false, mfa_email_enabled: false,
        roles: [{ id: 'r1', name: 'admin' }], created_at: '2026-03-01T00:00:00',
      }],
    })
  ),
  http.get('/api/rbac/permissions', () => HttpResponse.json({ total: 0, items: [] })),

  http.get('/api/audit/recordings', () =>
    HttpResponse.json({
      total: 1,
      items: [{ id: 'rec1', session_id: 'sess1', file_path: '/recordings/sess1.cast', file_size: 1024, recorded_at: '2026-03-30T10:00:00' }],
    })
  ),

  http.get('/api/policies/command-filters', () =>
    HttpResponse.json([
      { id: 'cf1', pattern: '^rm -rf', filter_type: 'blacklist', action: 'block', is_active: true, created_at: '2026-03-01T00:00:00' },
    ])
  ),
  http.post('/api/policies/command-filters/test', () =>
    HttpResponse.json({ matched: false, filter_name: null })
  ),

  http.get('/api/escalations', () => HttpResponse.json({ total: 0, items: [] })),
  http.get('/api/alerts/rules', () => HttpResponse.json({ total: 0, items: [] })),
  http.get('/api/vault', () => HttpResponse.json({ total: 0, items: [] })),
  http.get('/api/reports', () => HttpResponse.json({ total: 0, items: [] })),
  http.get('/api/sessions', () => HttpResponse.json({ total: 0, items: [] })),
  http.get('/api/approvals', () => HttpResponse.json({ total: 0, items: [] })),
]
