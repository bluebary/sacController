import client from './client'

export interface VaultSecret {
  id: string
  name: string
  description: string | null
  created_at: string
  updated_at: string
}

export interface VaultSecretCreate {
  name: string
  description?: string
  value: string
}

export interface VaultSecretUpdate {
  value: string
  description?: string
}

export interface RotationSchedule {
  id: string
  server_account_id: string
  interval_days: number
  last_rotated: string | null
  next_rotation: string
  is_active: boolean
}

export interface RotationScheduleCreate {
  server_account_id: string
  interval_days: number
}

export const listSecrets = () =>
  client.get<VaultSecret[]>('/api/vault/secrets')

export const createSecret = (data: VaultSecretCreate) =>
  client.post<VaultSecret>('/api/vault/secrets', data)

export const getSecretValue = (id: string) =>
  client.get<{ value: string }>(`/api/vault/secrets/${id}/value`)

export const updateSecret = (id: string, data: VaultSecretUpdate) =>
  client.put<VaultSecret>(`/api/vault/secrets/${id}`, data)

export const deleteSecret = (id: string) =>
  client.delete(`/api/vault/secrets/${id}`)

export const rotateKey = (oldKey: string, newKey: string) =>
  client.post<{ rotated: number }>('/api/vault/rotate-key', {
    old_master_key: oldKey,
    new_master_key: newKey,
  })

export const listRotationSchedules = () =>
  client.get<RotationSchedule[]>('/api/vault/rotation-schedules')

export const createRotationSchedule = (data: RotationScheduleCreate) =>
  client.post<RotationSchedule>('/api/vault/rotation-schedules', data)

export const deleteRotationSchedule = (id: string) =>
  client.delete(`/api/vault/rotation-schedules/${id}`)
