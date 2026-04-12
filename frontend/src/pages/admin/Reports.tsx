import { message } from '../../utils/message'
import { useState } from 'react'
import { Button, Card, Modal, Select, Space, Table, Tag, Typography } from 'antd'
import { DownloadOutlined, PlusOutlined } from '@ant-design/icons'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { listReports, generateReport, downloadReportUrl, type AuditReport } from '../../api/reports'
import type { ColumnsType } from 'antd/es/table'

const REPORT_TYPES = ['daily', 'weekly', 'monthly'] as const
const FORMATS = ['pdf', 'excel'] as const

export default function ReportsPage() {
  const qc = useQueryClient()
  const [genModal, setGenModal] = useState(false)
  const [reportType, setReportType] = useState<string>('monthly')
  const [format, setFormat] = useState<string>('pdf')

  const { data, isLoading } = useQuery({
    queryKey: ['audit-reports'],
    queryFn: listReports,
  })

  const generateMut = useMutation({
    mutationFn: () => generateReport(reportType, format),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['audit-reports'] })
      setGenModal(false)
      message.success('Report generated successfully')
    },
    onError: () => message.error('Failed to generate report'),
  })

  const handleDownload = (record: AuditReport) => {
    const token = localStorage.getItem('access_token')
    const url = downloadReportUrl(record.id)
    const a = document.createElement('a')
    a.href = `${url}?token=${token ?? ''}`
    a.download = `report_${record.report_type}_${record.generated_at.slice(0, 10)}.${record.format === 'excel' ? 'xlsx' : 'pdf'}`
    a.click()
  }

  const columns: ColumnsType<AuditReport> = [
    {
      title: 'Type',
      dataIndex: 'report_type',
      key: 'report_type',
      width: 100,
      render: (v: string) => {
        const colorMap: Record<string, string> = { daily: 'blue', weekly: 'green', monthly: 'purple' }
        return <Tag color={colorMap[v] ?? 'default'}>{v}</Tag>
      },
    },
    {
      title: 'Format',
      dataIndex: 'format',
      key: 'format',
      width: 80,
      render: (v: string) => <Tag color={v === 'pdf' ? 'red' : 'cyan'}>{v.toUpperCase()}</Tag>,
    },
    {
      title: 'Generated At',
      dataIndex: 'generated_at',
      key: 'generated_at',
      render: (v: string) => v.slice(0, 19),
    },
    {
      title: 'Actions',
      key: 'actions',
      width: 100,
      render: (_, record) => (
        <Button
          icon={<DownloadOutlined />}
          size="small"
          onClick={() => handleDownload(record)}
        >
          Download
        </Button>
      ),
    },
  ]

  return (
    <div>
      <Typography.Title level={2}>Audit Reports</Typography.Title>
      <Card>
        <Space style={{ marginBottom: 16 }}>
          <Button type="primary" icon={<PlusOutlined />} onClick={() => setGenModal(true)}>
            Generate Report
          </Button>
        </Space>
        <Table
          dataSource={data?.data ?? []}
          columns={columns}
          rowKey="id"
          loading={isLoading}
          size="small"
          pagination={{ pageSize: 50 }}
        />
      </Card>

      <Modal
        title="Generate Report"
        open={genModal}
        onCancel={() => setGenModal(false)}
        onOk={() => generateMut.mutate()}
        confirmLoading={generateMut.isPending}
        destroyOnClose
      >
        <Space direction="vertical" style={{ width: '100%' }}>
          <div>
            <Typography.Text>Report Type</Typography.Text>
            <Select
              value={reportType}
              onChange={setReportType}
              options={REPORT_TYPES.map((t) => ({ value: t, label: t.charAt(0).toUpperCase() + t.slice(1) }))}
              style={{ width: '100%', marginTop: 4 }}
            />
          </div>
          <div>
            <Typography.Text>Format</Typography.Text>
            <Select
              value={format}
              onChange={setFormat}
              options={FORMATS.map((f) => ({ value: f, label: f.toUpperCase() }))}
              style={{ width: '100%', marginTop: 4 }}
            />
          </div>
        </Space>
      </Modal>
    </div>
  )
}
