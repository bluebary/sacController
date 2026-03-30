import client from './client'

export interface Escalation {
  id: string
  user_id: string
  session_id: string
  server_id: string
  reason: string
  status: 'pending' | 'approved' | 'denied' | 'expired'
  approver_id: string | null
  approved_until: string | null
  created_at: string
}

export const listEscalations = () =>
  client.get<Escalation[]>('/api/escalations')

export const approveEscalation = (id: string, data: { duration_minutes: number; reason: string }) =>
  client.post(`/api/escalations/${id}/approve`, data)

export const denyEscalation = (id: string, data: { reason: string }) =>
  client.post(`/api/escalations/${id}/deny`, data)
