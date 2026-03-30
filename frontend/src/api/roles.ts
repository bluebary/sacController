import client from './client'

export interface Permission {
  id: string
  resource_type: string
  action: string
}

export interface Role {
  id: string
  name: string
  description: string | null
  permissions: Permission[]
}

export const listRoles = () => client.get<Role[]>('/api/rbac/roles')

export const createRole = (data: { name: string; description?: string }) =>
  client.post<Role>('/api/rbac/roles', data)

export const updateRole = (id: string, data: Partial<Role>) =>
  client.patch<Role>(`/api/rbac/roles/${id}`, data)

export const deleteRole = (id: string) => client.delete(`/api/rbac/roles/${id}`)

export const addPermission = (roleId: string, data: Omit<Permission, 'id'>) =>
  client.post<Permission>(`/api/rbac/roles/${roleId}/permissions`, data)

export const removePermission = (roleId: string, permId: string) =>
  client.delete(`/api/rbac/roles/${roleId}/permissions/${permId}`)
