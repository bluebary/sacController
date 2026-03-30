import client from './client'

export interface ActiveSession {
  id: string
  user_id: string
  server_id: string
  detail: string | null
  ip_address: string | null
  started_at: string
}

export const listActiveSessions = (params?: {
  user_id?: string
  server_id?: string
  offset?: number
  limit?: number
}) => client.get<{ total: number; items: ActiveSession[] }>('/api/audit/sessions', { params })

export const forceKillSession = (sessionId: string) =>
  client.delete(`/api/sessions/${sessionId}`)
