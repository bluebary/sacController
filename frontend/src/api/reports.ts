import client from './client'

export interface AuditReport {
  id: string
  report_type: 'daily' | 'weekly' | 'monthly'
  format: 'pdf' | 'excel'
  generated_at: string
}

export const listReports = () =>
  client.get<AuditReport[]>('/api/audit/reports')

export const generateReport = (reportType: string, format: string) =>
  client.post<AuditReport>('/api/audit/reports/generate', null, {
    params: { report_type: reportType, format },
  })

export const downloadReportUrl = (id: string) =>
  `/api/audit/reports/${id}/download`
