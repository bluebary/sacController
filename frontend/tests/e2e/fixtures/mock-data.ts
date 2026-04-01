export const MOCK_USER = {
  id: 'user-001', username: 'testuser', email: 'test@example.com',
  is_active: true, mfa_totp_enabled: false, mfa_email_enabled: false,
  roles: [{ id: 'role-001', name: 'admin' }],
}

export const MOCK_VIEWER = {
  id: 'user-002', username: 'viewer', email: 'viewer@example.com',
  is_active: true, mfa_totp_enabled: false, mfa_email_enabled: false,
  roles: [{ id: 'role-002', name: 'viewer' }],
}

export const MOCK_SERVERS = [
  { id: 's1', hostname: 'web-01', ip_address: '10.0.0.1', os_type: 'linux', description: 'Web server', group_id: null, tags: [] },
  { id: 's2', hostname: 'db-01', ip_address: '10.0.0.2', os_type: 'linux', description: 'DB server', group_id: null, tags: [] },
]

export const MOCK_ROLES = [
  { id: 'role-001', name: 'admin', description: 'Administrator', permissions: [{ id: 'p1', resource_type: 'server', action: 'admin' }] },
  { id: 'role-002', name: 'viewer', description: 'Read only', permissions: [] },
]

export const MOCK_USERS = [
  { id: 'user-001', username: 'testuser', email: 'test@example.com', is_active: true, mfa_totp_enabled: true, mfa_email_enabled: false, roles: [{ id: 'role-001', name: 'admin' }] },
  { id: 'user-002', username: 'viewer', email: 'viewer@example.com', is_active: true, mfa_totp_enabled: false, mfa_email_enabled: false, roles: [] },
]

export const MOCK_ACCESS_LOGS = [
  { id: 'log-001', user_id: 'user-001', server_id: 's1', action: 'connect', timestamp: '2026-03-31T10:00:00', ip_address: '192.168.1.1', success: true, detail: '' },
]

export const MOCK_RECORDINGS = [
  { id: 'rec-001', session_id: 'sess-001', file_path: '/recordings/sess-001.cast', file_size: 10240, recorded_at: '2026-03-31T10:00:00' },
  { id: 'rec-002', session_id: 'sess-002', file_path: '/recordings/sess-002.guac', file_size: 20480, recorded_at: '2026-03-31T11:00:00' },
]

export const MOCK_ACTIVE_SESSIONS = [
  { id: 'sess-001', user_id: 'user-001', server_id: 's1', protocol: 'ssh', status: 'active', started_at: '2026-03-31T10:00:00', ip_address: '192.168.1.1' },
]

export const MOCK_COMMAND_FILTERS = [
  { id: 'cf-001', name: 'block-rm', pattern: 'rm -rf', filter_type: 'blacklist', is_active: true, description: 'Block rm -rf', created_at: '2026-03-31T10:00:00' },
]

export const MOCK_ESCALATIONS = [
  { id: 'esc-001', user_id: 'user-001', session_id: 'sess-001', reason: 'Need sudo', status: 'pending', requested_at: '2026-03-31T10:00:00', approved_at: null, created_at: '2026-03-31T10:00:00' },
]

export const MOCK_ALERTS = [
  { id: 'alert-001', name: 'Failed login', event_type: 'login_failed', channel: 'email', target: 'admin@example.com', is_active: true, created_at: '2026-03-31T10:00:00' },
]

export const MOCK_SSO_PROVIDERS = [
  { id: 'sso-001', name: 'Corp LDAP', provider_type: 'ldap', is_active: true, config: {}, created_at: '2026-03-31T10:00:00' },
]

export const MOCK_VAULT_SECRETS = [
  { id: 'sec-001', name: 'db-password', description: 'Database password', created_at: '2026-03-31T10:00:00', updated_at: '2026-03-31T10:00:00' },
]

export const MOCK_ROTATION_SCHEDULES = [
  { id: 'sched-001', secret_id: 'sec-001', interval_days: 30, last_rotated_at: '2026-03-01T00:00:00', next_rotation_at: '2026-03-31T00:00:00' },
]

export const MOCK_REPORTS = [
  { id: 'rep-001', report_type: 'monthly', format: 'pdf', generated_at: '2026-03-31T00:00:00', file_path: '/reports/monthly.pdf', generated_by: 'user-001' },
]

export const MOCK_APPROVALS = [
  { id: 'appr-001', requester_id: 'user-001', target_resource: 's1', reason: 'Maintenance', status: 'pending', request_type: 'access', expires_at: null, created_at: '2026-03-31T10:00:00' },
]

export const MOCK_ACCOUNTS = [
  { id: 'acc-001', server_id: 's1', username: 'root', credential_type: 'password' },
]
