import { message } from '../utils/message'
import { useState } from 'react'
import {
  Alert, Button, Card, Form, Input, Modal, Popconfirm,
  Select, Space, Switch, Table, Tag, Typography,
} from 'antd'
import { PlusOutlined, EditOutlined, DeleteOutlined, ExperimentOutlined } from '@ant-design/icons'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  listCommandFilters, createCommandFilter, updateCommandFilter, deleteCommandFilter, testCommandFilter,
  type CommandFilter, type CommandFilterCreate, type TestResult,
} from '../api/commandFilters'
import type { ColumnsType } from 'antd/es/table'

export default function CommandFiltersPage() {
  const qc = useQueryClient()
  const [filterModal, setFilterModal] = useState<{ open: boolean; record?: CommandFilter }>({ open: false })
  const [testInput, setTestInput] = useState('')
  const [testResult, setTestResult] = useState<TestResult | null>(null)
  const [form] = Form.useForm<CommandFilterCreate>()

  const { data, isLoading } = useQuery({
    queryKey: ['command-filters'],
    queryFn: listCommandFilters,
  })

  const createMut = useMutation({
    mutationFn: createCommandFilter,
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['command-filters'] }); setFilterModal({ open: false }); form.resetFields() },
    onError: () => message.error('Failed to create filter'),
  })

  const updateMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: CommandFilterCreate }) => updateCommandFilter(id, data),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['command-filters'] }); setFilterModal({ open: false }) },
    onError: () => message.error('Failed to update filter'),
  })

  const deleteMut = useMutation({
    mutationFn: deleteCommandFilter,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['command-filters'] }),
    onError: () => message.error('Failed to delete filter'),
  })

  const testMut = useMutation({
    mutationFn: testCommandFilter,
    onSuccess: (res) => setTestResult(res.data),
    onError: () => message.error('Test failed'),
  })

  const openEdit = (record: CommandFilter) => {
    form.setFieldsValue(record)
    setFilterModal({ open: true, record })
  }

  const handleSubmit = (values: CommandFilterCreate) => {
    if (filterModal.record) {
      updateMut.mutate({ id: filterModal.record.id, data: values })
    } else {
      createMut.mutate(values)
    }
  }

  const columns: ColumnsType<CommandFilter> = [
    { title: 'Pattern', dataIndex: 'pattern', key: 'pattern', ellipsis: true, render: (v: string) => <code>{v}</code> },
    {
      title: 'Type',
      dataIndex: 'filter_type',
      key: 'filter_type',
      width: 100,
      render: (v: string) => <Tag color={v === 'blacklist' ? 'red' : 'green'}>{v}</Tag>,
    },
    {
      title: 'Action',
      dataIndex: 'action',
      key: 'action',
      width: 80,
      render: (v: string) => <Tag color={v === 'block' ? 'red' : 'orange'}>{v}</Tag>,
    },
    {
      title: 'Active',
      dataIndex: 'is_active',
      key: 'is_active',
      width: 70,
      render: (v: boolean) => <Switch checked={v} disabled size="small" />,
    },
    { title: 'Created', dataIndex: 'created_at', key: 'created_at', width: 160, render: (v: string) => v.slice(0, 19) },
    {
      title: 'Actions',
      key: 'actions',
      width: 90,
      render: (_, record) => (
        <Space>
          <Button icon={<EditOutlined />} size="small" onClick={() => openEdit(record)} />
          <Popconfirm title="Delete filter?" onConfirm={() => deleteMut.mutate(record.id)}>
            <Button icon={<DeleteOutlined />} size="small" danger />
          </Popconfirm>
        </Space>
      ),
    },
  ]

  return (
    <div>
      <Typography.Title level={2}>Command Filters</Typography.Title>
      <Card style={{ marginBottom: 16 }}>
        <Typography.Title level={5}>Test Command</Typography.Title>
        <Space.Compact style={{ width: '100%' }}>
          <Input
            placeholder="Enter command to test (e.g. rm -rf /)"
            value={testInput}
            onChange={(e) => setTestInput(e.target.value)}
            onPressEnter={() => testInput && testMut.mutate(testInput)}
          />
          <Button
            icon={<ExperimentOutlined />}
            loading={testMut.isPending}
            onClick={() => testInput && testMut.mutate(testInput)}
          >
            Test
          </Button>
        </Space.Compact>
        {testResult && (
          <Alert
            style={{ marginTop: 8 }}
            type={testResult.blocked ? 'error' : 'success'}
            message={testResult.blocked ? 'Command would be BLOCKED' : 'Command would be ALLOWED'}
            description={
              testResult.matches.length > 0
                ? `Matched ${testResult.matches.length} filter(s): ${testResult.matches.map((m) => m.pattern).join(', ')}`
                : 'No filters matched'
            }
          />
        )}
      </Card>
      <Card>
        <Space style={{ marginBottom: 16 }}>
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={() => { form.resetFields(); setFilterModal({ open: true }) }}
          >
            Add Filter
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
        title={filterModal.record ? 'Edit Filter' : 'Add Filter'}
        open={filterModal.open}
        onCancel={() => setFilterModal({ open: false })}
        onOk={() => form.submit()}
        confirmLoading={createMut.isPending || updateMut.isPending}
        destroyOnClose
      >
        <Form form={form} layout="vertical" onFinish={handleSubmit} initialValues={{ action: 'block', filter_type: 'blacklist', is_active: true }}>
          <Form.Item name="pattern" label="Pattern (Regex)" rules={[{ required: true }]}>
            <Input.TextArea rows={2} placeholder="e.g. ^rm\s+-rf" />
          </Form.Item>
          <Form.Item name="filter_type" label="Type" rules={[{ required: true }]}>
            <Select options={[{ value: 'blacklist', label: 'Blacklist' }, { value: 'whitelist', label: 'Whitelist' }]} />
          </Form.Item>
          <Form.Item name="action" label="Action" rules={[{ required: true }]}>
            <Select options={[{ value: 'block', label: 'Block' }, { value: 'warn', label: 'Warn' }]} />
          </Form.Item>
          <Form.Item name="is_active" label="Active" valuePropName="checked">
            <Switch />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
