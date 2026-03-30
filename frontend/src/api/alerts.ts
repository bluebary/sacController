import client from './client'

export interface AlertRule {
  id: string
  event_type: string
  channel: 'email' | 'webhook'
  target: string
  is_active: boolean
  created_at: string
}

export interface AlertRuleCreate {
  event_type: string
  channel: 'email' | 'webhook'
  target: string
  is_active: boolean
}

export interface AlertHistory {
  id: string
  rule_id: string
  event_type: string
  payload: string
  sent_at: string
  success: boolean
  error_message: string | null
}

export const EVENT_TYPES = [
  'login_failure',
  'session_start',
  'session_end',
  'command_blocked',
  'escalation_requested',
  'escalation_approved',
  'file_transfer',
]

export const listAlertRules = () =>
  client.get<AlertRule[]>('/api/alerts/rules')

export const createAlertRule = (data: AlertRuleCreate) =>
  client.post<AlertRule>('/api/alerts/rules', data)

export const updateAlertRule = (id: string, data: AlertRuleCreate) =>
  client.put<AlertRule>(`/api/alerts/rules/${id}`, data)

export const deleteAlertRule = (id: string) =>
  client.delete(`/api/alerts/rules/${id}`)

export const listAlertHistory = (params?: { event_type?: string; offset?: number; limit?: number }) =>
  client.get<{ total: number; items: AlertHistory[] }>('/api/alerts/history', { params })
