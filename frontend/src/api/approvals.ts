import client from './client'

export interface ApprovalRequest {
  id: string
  request_type: 'access' | 'escalation'
  requester_id: string
  approver_id: string | null
  status: 'pending' | 'approved' | 'denied' | 'expired'
  reason: string
  approver_reason: string | null
  target_resource: string
  expires_at: string | null
  created_at: string
  updated_at: string
}

export interface ApprovalRequestCreate {
  request_type: 'access' | 'escalation'
  reason: string
  target_resource: string
  duration_minutes?: number
}

export interface ApprovalAction {
  approver_reason: string
  duration_minutes?: number
}

export const createApprovalRequest = (data: ApprovalRequestCreate) =>
  client.post<ApprovalRequest>('/api/approvals/request', data)

export const listPendingApprovals = () =>
  client.get<ApprovalRequest[]>('/api/approvals/pending')

export const listAllApprovals = (status?: string) =>
  client.get<ApprovalRequest[]>('/api/approvals', { params: status ? { status } : {} })

export const listMyApprovals = () =>
  client.get<ApprovalRequest[]>('/api/approvals/my')

export const approveRequest = (id: string, data: ApprovalAction) =>
  client.post<ApprovalRequest>(`/api/approvals/${id}/approve`, data)

export const denyRequest = (id: string, data: ApprovalAction) =>
  client.post<ApprovalRequest>(`/api/approvals/${id}/deny`, data)
