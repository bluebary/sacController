import client from './client'

export interface SIEMConfig {
  hosts: string[]
  username?: string
  password?: string
  api_key?: string
  access_index_prefix: string
  command_index_prefix: string
}

export interface SIEMStatus {
  configured: boolean
}

export const getSiemConfig = () =>
  client.get<SIEMStatus>('/api/settings/siem')

export const updateSiemConfig = (data: SIEMConfig) =>
  client.put<{ status: string }>('/api/settings/siem', data)
