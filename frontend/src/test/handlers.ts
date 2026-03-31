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
]
