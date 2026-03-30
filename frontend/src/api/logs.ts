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
