import { message } from '../utils/message'
import { useState } from 'react'
import { Button, Card, Form, Input, Modal, Popconfirm, Select, Space, Switch, Table, Tabs, Tag, Typography } from 'antd'
import { PlusOutlined, EditOutlined, DeleteOutlined } from '@ant-design/icons'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  listAlertRules, createAlertRule, updateAlertRule, deleteAlertRule, listAlertHistory,
  EVENT_TYPES, type AlertRule, type AlertRuleCreate, type AlertHistory,
} from '../api/alerts'
import type { ColumnsType } from 'antd/es/table'

const PAGE_SIZE = 50

export default function AlertsPage() {
  const qc = useQueryClient()
  const [activeTab, setActiveTab] = useState('rules')
  const [ruleModal, setRuleModal] = useState<{ open: boolean; record?: AlertRule }>({ open: false })
  const [histPage, setHistPage] = useState(1)
  const [histEventFilter, setHistEventFilter] = useState<string | undefined>()
  const [form] = Form.useForm<AlertRuleCreate>()

  const { data: rulesData, isLoading: rulesLoading } = useQuery({
    queryKey: ['alert-rules'],
    queryFn: listAlertRules,
  })

  const { data: histData, isLoading: histLoading } = useQuery({
    queryKey: ['alert-history', histEventFilter, histPage],
    queryFn: () =>
      listAlertHistory({
        event_type: histEventFilter,
        offset: (histPage - 1) * PAGE_SIZE,
        limit: PAGE_SIZE,
      }),
    enabled: activeTab === 'history',
  })

  const createMut = useMutation({
    mutationFn: createAlertRule,
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['alert-rules'] }); setRuleModal({ open: false }); form.resetFields() },
    onError: () => message.error('Failed to create rule'),
  })

  const updateMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: AlertRuleCreate }) => updateAlertRule(id, data),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['alert-rules'] }); setRuleModal({ open: false }) },
    onError: () => message.error('Failed to update rule'),
  })

  const deleteMut = useMutation({
    mutationFn: deleteAlertRule,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['alert-rules'] }),
    onError: () => message.error('Failed to delete rule'),
  })

  const openEdit = (record: AlertRule) => {
    form.setFieldsValue(record)
    setRuleModal({ open: true, record })
  }

  const handleSubmit = (values: AlertRuleCreate) => {
    if (ruleModal.record) {
      updateMut.mutate({ id: ruleModal.record.id, data: values })
    } else {
      createMut.mutate(values)
    }
  }

  const ruleColumns: ColumnsType<AlertRule> = [
    { title: 'Event Type', dataIndex: 'event_type', key: 'event_type' },
    { title: 'Channel', dataIndex: 'channel', key: 'channel', width: 90, render: (v: string) => <Tag color={v === 'email' ? 'blue' : 'purple'}>{v}</Tag> },
    { title: 'Target', dataIndex: 'target', key: 'target', ellipsis: true },
    { title: 'Active', dataIndex: 'is_active', key: 'is_active', width: 70, render: (v: boolean) => <Switch checked={v} disabled size="small" /> },
    { title: 'Created', dataIndex: 'created_at', key: 'created_at', width: 160, render: (v: string) => v.slice(0, 19) },
    {
      title: 'Actions',
      key: 'actions',
      width: 90,
      render: (_, record) => (
        <Space>
          <Button icon={<EditOutlined />} size="small" onClick={() => openEdit(record)} />
          <Popconfirm title="Delete rule?" onConfirm={() => deleteMut.mutate(record.id)}>
            <Button icon={<DeleteOutlined />} size="small" danger />
          </Popconfirm>
        </Space>
      ),
    },
  ]

  const histColumns: ColumnsType<AlertHistory> = [
    { title: 'Event Type', dataIndex: 'event_type', key: 'event_type' },
    { title: 'Rule', dataIndex: 'rule_id', key: 'rule_id', ellipsis: true },
    {
      title: 'Status',
      dataIndex: 'success',
      key: 'success',
      width: 80,
      render: (v: boolean) => <Tag color={v ? 'green' : 'red'}>{v ? 'OK' : 'FAIL'}</Tag>,
    },
    { title: 'Error', dataIndex: 'error_message', key: 'error_message', ellipsis: true, render: (v: string | null) => v ?? '—' },
    { title: 'Sent At', dataIndex: 'sent_at', key: 'sent_at', width: 160, render: (v: string) => v.slice(0, 19) },
  ]

  return (
    <div>
      <Typography.Title level={2}>Alerts</Typography.Title>
      <Card>
        <Tabs
          activeKey={activeTab}
          onChange={setActiveTab}
          items={[
            {
              key: 'rules',
              label: 'Alert Rules',
              children: (
                <>
                  <Space style={{ marginBottom: 16 }}>
                    <Button
                      type="primary"
                      icon={<PlusOutlined />}
                      onClick={() => { form.resetFields(); setRuleModal({ open: true }) }}
                    >
                      Add Rule
                    </Button>
                  </Space>
                  <Table
                    dataSource={rulesData?.data ?? []}
                    columns={ruleColumns}
                    rowKey="id"
                    loading={rulesLoading}
                    size="small"
                    pagination={{ pageSize: 50 }}
                  />
                </>
              ),
            },
            {
              key: 'history',
              label: 'Alert History',
              children: (
                <>
                  <Space style={{ marginBottom: 12 }}>
                    <Select
                      placeholder="Filter by event type"
                      allowClear
                      style={{ width: 200 }}
                      options={EVENT_TYPES.map((e) => ({ value: e }))}
                      onChange={(v) => { setHistEventFilter(v); setHistPage(1) }}
                    />
                  </Space>
                  <Table
                    dataSource={histData?.data.items ?? []}
                    columns={histColumns}
                    rowKey="id"
                    loading={histLoading}
                    size="small"
                    pagination={{
                      total: histData?.data.total,
                      pageSize: PAGE_SIZE,
                      current: histPage,
                      onChange: setHistPage,
                    }}
                  />
                </>
              ),
            },
          ]}
        />
      </Card>

      <Modal
        title={ruleModal.record ? 'Edit Alert Rule' : 'Add Alert Rule'}
        open={ruleModal.open}
        onCancel={() => setRuleModal({ open: false })}
        onOk={() => form.submit()}
        confirmLoading={createMut.isPending || updateMut.isPending}
        destroyOnClose
      >
        <Form form={form} layout="vertical" onFinish={handleSubmit} initialValues={{ is_active: true, channel: 'email' }}>
          <Form.Item name="event_type" label="Event Type" rules={[{ required: true }]}>
            <Select options={EVENT_TYPES.map((e) => ({ value: e }))} />
          </Form.Item>
          <Form.Item name="channel" label="Channel" rules={[{ required: true }]}>
            <Select options={[{ value: 'email', label: 'Email' }, { value: 'webhook', label: 'Webhook' }]} />
          </Form.Item>
          <Form.Item name="target" label="Target (email address or webhook URL)" rules={[{ required: true }]}>
            <Input placeholder="user@example.com or https://hooks.example.com/..." />
          </Form.Item>
          <Form.Item name="is_active" label="Active" valuePropName="checked">
            <Switch />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
