import { message } from '../utils/message'
import { useEffect, useState } from 'react'
import { Button, Card, Form, InputNumber, Modal, Space, Table, Tag, Tabs, Typography, Input } from 'antd'
import { CheckOutlined, CloseOutlined } from '@ant-design/icons'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  listEscalations, approveEscalation, denyEscalation, type Escalation,
} from '../api/escalations'
import type { ColumnsType } from 'antd/es/table'

const STATUS_COLOR: Record<string, string> = {
  pending: 'orange',
  approved: 'green',
  denied: 'red',
  expired: 'default',
}

export default function EscalationsPage() {
  const qc = useQueryClient()
  const [activeTab, setActiveTab] = useState('pending')
  const [approveModal, setApproveModal] = useState<{ open: boolean; id?: string }>({ open: false })
  const [denyModal, setDenyModal] = useState<{ open: boolean; id?: string }>({ open: false })
  const [approveForm] = Form.useForm<{ duration_minutes: number; reason: string }>()
  const [denyForm] = Form.useForm<{ reason: string }>()

  const { data, isLoading } = useQuery({
    queryKey: ['escalations'],
    queryFn: listEscalations,
    refetchInterval: 10000,
  })

  useEffect(() => {
    qc.invalidateQueries({ queryKey: ['escalations'] })
  }, [activeTab, qc])

  const approveMut = useMutation({
    mutationFn: ({ id, values }: { id: string; values: { duration_minutes: number; reason: string } }) =>
      approveEscalation(id, values),
    onSuccess: () => {
      message.success('Escalation approved')
      qc.invalidateQueries({ queryKey: ['escalations'] })
      setApproveModal({ open: false })
      approveForm.resetFields()
    },
    onError: () => message.error('Failed to approve'),
  })

  const denyMut = useMutation({
    mutationFn: ({ id, values }: { id: string; values: { reason: string } }) => denyEscalation(id, values),
    onSuccess: () => {
      message.success('Escalation denied')
      qc.invalidateQueries({ queryKey: ['escalations'] })
      setDenyModal({ open: false })
      denyForm.resetFields()
    },
    onError: () => message.error('Failed to deny'),
  })

  const items = data?.data ?? []
  const filtered = activeTab === 'all' ? items : items.filter((e) => e.status === activeTab)

  const columns: ColumnsType<Escalation> = [
    { title: 'ID', dataIndex: 'id', key: 'id', ellipsis: true, width: 240 },
    { title: 'User', dataIndex: 'user_id', key: 'user_id', ellipsis: true },
    { title: 'Session', dataIndex: 'session_id', key: 'session_id', ellipsis: true },
    { title: 'Reason', dataIndex: 'reason', key: 'reason', ellipsis: true },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      width: 90,
      render: (v: string) => <Tag color={STATUS_COLOR[v] ?? 'default'}>{v}</Tag>,
    },
    {
      title: 'Approved Until',
      dataIndex: 'approved_until',
      key: 'approved_until',
      width: 160,
      render: (v: string | null) => v ? v.slice(0, 19) : '—',
    },
    { title: 'Requested', dataIndex: 'created_at', key: 'created_at', width: 160, render: (v: string) => v.slice(0, 19) },
    {
      title: 'Actions',
      key: 'actions',
      width: 100,
      render: (_, record) =>
        record.status === 'pending' ? (
          <Space>
            <Button
              icon={<CheckOutlined />}
              size="small"
              type="primary"
              onClick={() => setApproveModal({ open: true, id: record.id })}
            />
            <Button
              icon={<CloseOutlined />}
              size="small"
              danger
              onClick={() => setDenyModal({ open: true, id: record.id })}
            />
          </Space>
        ) : null,
    },
  ]

  return (
    <div>
      <Typography.Title level={2}>Privilege Escalations</Typography.Title>
      <Card>
        <Tabs
          activeKey={activeTab}
          onChange={setActiveTab}
          items={[
            { key: 'pending', label: `Pending (${items.filter((e) => e.status === 'pending').length})` },
            { key: 'approved', label: 'Approved' },
            { key: 'denied', label: 'Denied' },
            { key: 'all', label: 'All' },
          ]}
        />
        <Table
          dataSource={filtered}
          columns={columns}
          rowKey="id"
          loading={isLoading}
          size="small"
          pagination={{ pageSize: 50 }}
        />
      </Card>

      <Modal
        title="Approve Escalation"
        open={approveModal.open}
        onCancel={() => setApproveModal({ open: false })}
        onOk={() => approveForm.submit()}
        confirmLoading={approveMut.isPending}
        destroyOnClose
      >
        <Form form={approveForm} layout="vertical" initialValues={{ duration_minutes: 30, reason: '' }}
          onFinish={(v) => approveModal.id && approveMut.mutate({ id: approveModal.id, values: v })}>
          <Form.Item name="duration_minutes" label="Duration (minutes)" rules={[{ required: true }]}>
            <InputNumber min={1} max={480} style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item name="reason" label="Reason">
            <Input.TextArea rows={2} />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="Deny Escalation"
        open={denyModal.open}
        onCancel={() => setDenyModal({ open: false })}
        onOk={() => denyForm.submit()}
        confirmLoading={denyMut.isPending}
        destroyOnClose
      >
        <Form form={denyForm} layout="vertical" initialValues={{ reason: '' }}
          onFinish={(v) => denyModal.id && denyMut.mutate({ id: denyModal.id, values: v })}>
          <Form.Item name="reason" label="Reason">
            <Input.TextArea rows={2} />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
