import client from './client'

export interface Recording {
  id: string
  session_id: string
  file_path: string
  file_size: number
  recorded_at: string
}

export const listRecordings = (params?: { session_id?: string; offset?: number; limit?: number }) =>
  client.get<{ total: number; items: Recording[] }>('/api/audit/recordings', { params })

export const streamRecordingUrl = (id: string) =>
  `${client.defaults.baseURL ?? ''}/api/audit/recordings/${id}/stream`
