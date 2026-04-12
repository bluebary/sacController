import { message } from '../utils/message'
import { useState } from 'react'
import {
  Button, Card, Form, Input, InputNumber, Modal, Select, Space, Table, Tabs, Tag, Timeline, Typography,
} from 'antd'
import { CheckOutlined, CloseOutlined, PlusOutlined } from '@ant-design/icons'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  listAllApprovals, listMyApprovals, createApprovalRequest, approveRequest, denyRequest,
  type ApprovalRequest, type ApprovalRequestCreate, type ApprovalAction,
} from '../api/approvals'
import { useAuthStore } from '../stores/authStore'
import type { ColumnsType } from 'antd/es/table'

const STATUS_COLOR: Record<string, string> = {
  pending: 'orange',
  approved: 'green',
  denied: 'red',
  expired: 'default',
}

export default function ApprovalsPage() {
  const qc = useQueryClient()
  const { user } = useAuthStore()
  const isAdmin = user?.roles.some((r) => r.name === 'admin') ?? false

  const [activeTab, setActiveTab] = useState(isAdmin ? 'pending' : 'my')
  const [requestModal, setRequestModal] = useState(false)
  const [approveModal, setApproveModal] = useState<{ open: boolean; id?: string }>({ open: false })
  const [denyModal, setDenyModal] = useState<{ open: boolean; id?: string }>({ open: false })
  const [timelineModal, setTimelineModal] = useState<{ open: boolean; record?: ApprovalRequest }>({ open: false })

  const [requestForm] = Form.useForm<ApprovalRequestCreate>()
  const [approveForm] = Form.useForm<ApprovalAction>()
  const [denyForm] = Form.useForm<ApprovalAction>()

  const { data: adminData, isLoading: adminLoading } = useQuery({
    queryKey: ['approvals-admin', activeTab],
    queryFn: () => {
      if (activeTab === 'pending') return listAllApprovals('pending')
      if (activeTab === 'approved') return listAllApprovals('approved')
      if (activeTab === 'denied') return listAllApprovals('denied')
      return listAllApprovals()
    },
    enabled: isAdmin && activeTab !== 'my',
    refetchInterval: 10000,
  })

  const { data: myData, isLoading: myLoading } = useQuery({
    queryKey: ['approvals-my'],
    queryFn: listMyApprovals,
    enabled: activeTab === 'my',
    refetchInterval: 10000,
  })

  const createMut = useMutation({
    mutationFn: createApprovalRequest,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['approvals-my'] })
      setRequestModal(false)
      requestForm.resetFields()
      message.success('Request submitted')
    },
    onError: () => message.error('Failed to submit request'),
  })

  const approveMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: ApprovalAction }) => approveRequest(id, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['approvals-admin'] })
      setApproveModal({ open: false })
      approveForm.resetFields()
      message.success('Request approved')
    },
    onError: () => message.error('Failed to approve'),
  })

  const denyMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: ApprovalAction }) => denyRequest(id, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['approvals-admin'] })
      setDenyModal({ open: false })
      denyForm.resetFields()
      message.success('Request denied')
    },
    onError: () => message.error('Failed to deny'),
  })

  const adminColumns: ColumnsType<ApprovalRequest> = [
    {
      title: 'Type',
      dataIndex: 'request_type',
      key: 'request_type',
      width: 100,
      render: (v: string) => <Tag color={v === 'escalation' ? 'volcano' : 'blue'}>{v}</Tag>,
    },
    { title: 'Requester', dataIndex: 'requester_id', key: 'requester_id', ellipsis: true },
    { title: 'Target', dataIndex: 'target_resource', key: 'target_resource', ellipsis: true },
    { title: 'Reason', dataIndex: 'reason', key: 'reason', ellipsis: true },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      width: 90,
      render: (v: string) => <Tag color={STATUS_COLOR[v] ?? 'default'}>{v}</Tag>,
    },
    {
      title: 'Expires',
      dataIndex: 'expires_at',
      key: 'expires_at',
      width: 160,
      render: (v: string | null) => v ? v.slice(0, 19) : '—',
    },
    { title: 'Requested', dataIndex: 'created_at', key: 'created_at', width: 160, render: (v: string) => v.slice(0, 19) },
    {
      title: 'Actions',
      key: 'actions',
      width: 130,
      render: (_, record) => (
        <Space>
          {record.status === 'pending' && (
            <>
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
            </>
          )}
          <Button size="small" onClick={() => setTimelineModal({ open: true, record })}>
            Timeline
          </Button>
        </Space>
      ),
    },
  ]

  const myColumns: ColumnsType<ApprovalRequest> = [
    {
      title: 'Type',
      dataIndex: 'request_type',
      key: 'request_type',
      width: 100,
      render: (v: string) => <Tag color={v === 'escalation' ? 'volcano' : 'blue'}>{v}</Tag>,
    },
    { title: 'Target', dataIndex: 'target_resource', key: 'target_resource', ellipsis: true },
    { title: 'Reason', dataIndex: 'reason', key: 'reason', ellipsis: true },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      width: 90,
      render: (v: string) => <Tag color={STATUS_COLOR[v] ?? 'default'}>{v}</Tag>,
    },
    {
      title: 'Approver Note',
      dataIndex: 'approver_reason',
      key: 'approver_reason',
      ellipsis: true,
      render: (v: string | null) => v ?? '—',
    },
    {
      title: 'Expires',
      dataIndex: 'expires_at',
      key: 'expires_at',
      width: 160,
      render: (v: string | null) => v ? v.slice(0, 19) : '—',
    },
    { title: 'Requested', dataIndex: 'created_at', key: 'created_at', width: 160, render: (v: string) => v.slice(0, 19) },
    {
      title: 'Timeline',
      key: 'timeline',
      width: 90,
      render: (_, record) => (
        <Button size="small" onClick={() => setTimelineModal({ open: true, record })}>
          View
        </Button>
      ),
    },
  ]

  const tabItems = [
    ...(isAdmin
      ? [
          {
            key: 'pending',
            label: `Pending (${(adminData?.data ?? []).filter((r) => r.status === 'pending').length})`,
            children: (
              <Table
                dataSource={adminData?.data ?? []}
                columns={adminColumns}
                rowKey="id"
                loading={adminLoading}
                size="small"
                pagination={{ pageSize: 50 }}
              />
            ),
          },
          {
            key: 'approved',
            label: 'Approved',
            children: (
              <Table
                dataSource={adminData?.data ?? []}
                columns={adminColumns}
                rowKey="id"
                loading={adminLoading}
                size="small"
                pagination={{ pageSize: 50 }}
              />
            ),
          },
          {
            key: 'denied',
            label: 'Denied',
            children: (
              <Table
                dataSource={adminData?.data ?? []}
                columns={adminColumns}
                rowKey="id"
                loading={adminLoading}
                size="small"
                pagination={{ pageSize: 50 }}
              />
            ),
          },
          {
            key: 'all',
            label: 'All',
            children: (
              <Table
                dataSource={adminData?.data ?? []}
                columns={adminColumns}
                rowKey="id"
                loading={adminLoading}
                size="small"
                pagination={{ pageSize: 50 }}
              />
            ),
          },
        ]
      : []),
    {
      key: 'my',
      label: 'My Requests',
      children: (
        <Table
          dataSource={myData?.data ?? []}
          columns={myColumns}
          rowKey="id"
          loading={myLoading}
          size="small"
          pagination={{ pageSize: 50 }}
        />
      ),
    },
  ]

  return (
    <div>
      <Typography.Title level={2}>Approvals</Typography.Title>
      <Card>
        <Space style={{ marginBottom: 16 }}>
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={() => { requestForm.resetFields(); setRequestModal(true) }}
          >
            New Request
          </Button>
        </Space>
        <Tabs activeKey={activeTab} onChange={setActiveTab} items={tabItems} />
      </Card>

      <Modal
        title="New Approval Request"
        open={requestModal}
        onCancel={() => setRequestModal(false)}
        onOk={() => requestForm.submit()}
        confirmLoading={createMut.isPending}
        destroyOnClose
      >
        <Form
          form={requestForm}
          layout="vertical"
          onFinish={(values: ApprovalRequestCreate) => createMut.mutate(values)}
          initialValues={{ request_type: 'access' }}
        >
          <Form.Item name="request_type" label="Request Type" rules={[{ required: true }]}>
            <Select
              options={[
                { value: 'access', label: 'Server Access' },
                { value: 'escalation', label: 'Privilege Escalation' },
              ]}
            />
          </Form.Item>
          <Form.Item name="target_resource" label="Target Resource" rules={[{ required: true }]}>
            <Input placeholder="e.g. server ID or resource name" />
          </Form.Item>
          <Form.Item name="reason" label="Reason" rules={[{ required: true }]}>
            <Input.TextArea rows={3} />
          </Form.Item>
          <Form.Item name="duration_minutes" label="Requested Duration (minutes)">
            <InputNumber min={1} max={1440} style={{ width: '100%' }} placeholder="Optional" />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="Approve Request"
        open={approveModal.open}
        onCancel={() => setApproveModal({ open: false })}
        onOk={() => approveForm.submit()}
        confirmLoading={approveMut.isPending}
        destroyOnClose
      >
        <Form
          form={approveForm}
          layout="vertical"
          initialValues={{ duration_minutes: 60 }}
          onFinish={(values: ApprovalAction) =>
            approveModal.id && approveMut.mutate({ id: approveModal.id, data: values })
          }
        >
          <Form.Item name="approver_reason" label="Reason" rules={[{ required: true }]}>
            <Input.TextArea rows={2} />
          </Form.Item>
          <Form.Item name="duration_minutes" label="Duration (minutes)">
            <InputNumber min={1} max={1440} style={{ width: '100%' }} />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="Deny Request"
        open={denyModal.open}
        onCancel={() => setDenyModal({ open: false })}
        onOk={() => denyForm.submit()}
        confirmLoading={denyMut.isPending}
        destroyOnClose
      >
        <Form
          form={denyForm}
          layout="vertical"
          onFinish={(values: ApprovalAction) =>
            denyModal.id && denyMut.mutate({ id: denyModal.id, data: values })
          }
        >
          <Form.Item name="approver_reason" label="Reason" rules={[{ required: true }]}>
            <Input.TextArea rows={2} />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="Request Timeline"
        open={timelineModal.open}
        onCancel={() => setTimelineModal({ open: false })}
        footer={null}
      >
        {timelineModal.record && (
          <Timeline
            items={[
              {
                color: 'blue',
                children: (
                  <>
                    <b>Requested</b>
                    <div>{timelineModal.record.created_at.slice(0, 19)}</div>
                    <div>Reason: {timelineModal.record.reason}</div>
                    <div>Target: {timelineModal.record.target_resource}</div>
                  </>
                ),
              },
              ...(timelineModal.record.status !== 'pending'
                ? [
                    {
                      color: timelineModal.record.status === 'approved' ? 'green' : 'red',
                      children: (
                        <>
                          <b>{timelineModal.record.status === 'approved' ? 'Approved' : 'Denied'}</b>
                          <div>{timelineModal.record.updated_at.slice(0, 19)}</div>
                          {timelineModal.record.approver_reason && (
                            <div>Note: {timelineModal.record.approver_reason}</div>
                          )}
                          {timelineModal.record.expires_at && (
                            <div>Expires: {timelineModal.record.expires_at.slice(0, 19)}</div>
                          )}
                        </>
                      ),
                    },
                  ]
                : []),
            ]}
          />
        )}
      </Modal>
    </div>
  )
}
