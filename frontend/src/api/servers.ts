import client from './client'

export interface Server {
  id: string
  hostname: string
  ip_address: string
  os_type: string
  description: string | null
  group_id: string | null
  tags: Array<{ id: string; name: string }>
  created_at: string
}

export interface ServerGroup {
  id: string
  name: string
  description: string | null
  parent_id: string | null
  children: ServerGroup[]
}

export interface ServerAccount {
  id: string
  server_id: string
  username: string
  auth_type: string
  vault_secret_id: string | null
  credential_updated_at: string | null
  created_at: string
}

export interface ServerImportResponse {
  total: number
  created: number
  errors: string[]
}

export interface SessionCreate {
  server_id: string
  server_account_id: string
  protocol: 'ssh' | 'telnet' | 'rdp'
}

export interface SessionOut {
  session_id: string
}

export const listServers = (params?: { search?: string; group_id?: string }) =>
  client.get<{ total: number; items: Server[] }>('/api/assets/servers', { params })

export const getServer = (id: string) => client.get<Server>(`/api/assets/servers/${id}`)

export const createServer = (data: Partial<Server>) =>
  client.post<Server>('/api/assets/servers', data)

export const updateServer = (id: string, data: Partial<Server>) =>
  client.patch<Server>(`/api/assets/servers/${id}`, data)

export const deleteServer = (id: string) => client.delete(`/api/assets/servers/${id}`)

export const listGroups = () => client.get<ServerGroup[]>('/api/assets/server-groups')

export const listAccounts = (serverId: string) =>
  client.get<ServerAccount[]>(`/api/assets/servers/${serverId}/accounts`)

export const createAccount = (serverId: string, data: Partial<ServerAccount>) =>
  client.post<ServerAccount>(`/api/assets/servers/${serverId}/accounts`, data)

export const deleteAccount = (serverId: string, accountId: string) =>
  client.delete(`/api/assets/servers/${serverId}/accounts/${accountId}`)

export const importServers = (file: File) => {
  const formData = new FormData()
  formData.append('file', file)
  return client.post<ServerImportResponse>('/api/assets/servers/import', formData)
}

export const createSession = (data: SessionCreate) =>
  client.post<SessionOut>('/api/proxy/session', data)
