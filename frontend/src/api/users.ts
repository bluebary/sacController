import client from './client'

export interface User {
  id: string
  username: string
  email: string
  is_active: boolean
  mfa_totp_enabled: boolean
  mfa_email_enabled: boolean
  created_at: string
  roles: Array<{ id: string; name: string }>
}

export interface UserCreate {
  username: string
  email: string
  password: string
  mfa_email_enabled?: boolean
}

export const listUsers = (params?: { search?: string; offset?: number; limit?: number }) =>
  client.get<{ total: number; items: User[] }>('/api/users', { params })

export const createUser = (data: UserCreate) => client.post<User>('/api/auth/register', data)

export const updateUser = (id: string, data: Partial<User>) =>
  client.patch<User>(`/api/users/${id}`, data)

export const deleteUser = (id: string) => client.delete(`/api/users/${id}`)

export const assignRole = (userId: string, roleId: string) =>
  client.post(`/api/users/${userId}/roles`, { role_id: roleId })

export const removeRole = (userId: string, roleId: string) =>
  client.delete(`/api/users/${userId}/roles/${roleId}`)
