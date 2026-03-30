import client from './client'

export interface AccessLog {
  id: string
  user_id: string | null
  server_id: string | null
  action: string
  result: string
  detail: string | null
  ip_address: string | null
  timestamp: string
}

export interface CommandLog {
  id: string
  session_id: string
  user_id: string
  server_id: string
  command: string
  timestamp: string
}

export interface PaginatedResponse<T> {
  total: number
  items: T[]
}

export const listAccessLogs = (params?: {
  user_id?: string
  server_id?: string
  action?: string
  result?: string
  date_from?: string
  date_to?: string
  offset?: number
  limit?: number
}) => client.get<PaginatedResponse<AccessLog>>('/api/audit/access-logs', { params })

export const listCommandLogs = (params?: {
  session_id?: string
  user_id?: string
  server_id?: string
  keyword?: string
  date_from?: string
  date_to?: string
  offset?: number
  limit?: number
}) => client.get<PaginatedResponse<CommandLog>>('/api/audit/command-logs', { params })

export interface SessionAuditEntry {
  session_id: string
  status: 'active' | 'completed' | 'terminated'
  protocol: 'ssh' | 'rdp' | 'telnet'
  user_id: string | null
  user_name: string | null
  server_id: string | null
  server_host: string | null
  ip_address: string | null
  started_at: string
  ended_at: string | null
  duration_seconds: number | null
  raw_access_log: AccessLog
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

function deriveProtocol(log: AccessLog): 'ssh' | 'rdp' | 'telnet' {
  const d = (log.detail ?? '').toLowerCase()
  if (d.includes('rdp')) return 'rdp'
  if (d.includes('telnet')) return 'telnet'
  return 'ssh'
}

function deriveStatus(log: AccessLog): 'active' | 'completed' | 'terminated' {
  if (log.result === 'terminated') return 'terminated'
  if (!log.result || log.result === 'active') return 'active'
  return 'completed'
}

export async function listSessionAudit(params: SessionAuditParams): Promise<PaginatedResponse<SessionAuditEntry>> {
  const resp = await client.get<PaginatedResponse<AccessLog>>('/api/audit/access-logs', {
    params: {
      action: 'session_start',
      ...params,
      protocols: params.protocols?.join(','),
    },
  })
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

export async function listCommandLogsForSession(sessionId: string): Promise<PaginatedResponse<CommandLog>> {
  const resp = await listCommandLogs({ session_id: sessionId, limit: 100 })
  return resp.data
}
