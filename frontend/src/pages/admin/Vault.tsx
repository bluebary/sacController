import { message } from '../../utils/message'
import { useState } from 'react'
import {
  Button, Card, Form, Input, InputNumber, Modal, Popconfirm, Space, Table, Tabs, Tag, Tooltip, Typography,
} from 'antd'
import { PlusOutlined, DeleteOutlined, KeyOutlined, CopyOutlined, EyeOutlined } from '@ant-design/icons'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  listSecrets, createSecret, updateSecret, deleteSecret, getSecretValue,
  rotateKey, listRotationSchedules, createRotationSchedule, deleteRotationSchedule,
  type VaultSecret, type VaultSecretCreate, type RotationSchedule, type RotationScheduleCreate,
} from '../../api/vault'
import type { ColumnsType } from 'antd/es/table'

export default function VaultPage() {
  const qc = useQueryClient()
  const [secretModal, setSecretModal] = useState<{ open: boolean; record?: VaultSecret }>({ open: false })
  const [rotateKeyModal, setRotateKeyModal] = useState(false)
  const [scheduleModal, setScheduleModal] = useState(false)
  const [secretForm] = Form.useForm<VaultSecretCreate>()
  const [rotateForm] = Form.useForm<{ old_master_key: string; new_master_key: string }>()
  const [scheduleForm] = Form.useForm<RotationScheduleCreate>()

  const { data: secretsData, isLoading: secretsLoading } = useQuery({
    queryKey: ['vault-secrets'],
    queryFn: listSecrets,
  })

  const { data: schedulesData, isLoading: schedulesLoading } = useQuery({
    queryKey: ['rotation-schedules'],
    queryFn: listRotationSchedules,
  })

  const createMut = useMutation({
    mutationFn: createSecret,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['vault-secrets'] })
      setSecretModal({ open: false })
      secretForm.resetFields()
    },
    onError: () => message.error('Failed to create secret'),
  })

  const updateMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: VaultSecretCreate }) =>
      updateSecret(id, { value: data.value, description: data.description }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['vault-secrets'] })
      setSecretModal({ open: false })
    },
    onError: () => message.error('Failed to update secret'),
  })

  const deleteMut = useMutation({
    mutationFn: deleteSecret,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['vault-secrets'] }),
    onError: () => message.error('Failed to delete secret'),
  })

  const rotateKeyMut = useMutation({
    mutationFn: ({ old_master_key, new_master_key }: { old_master_key: string; new_master_key: string }) =>
      rotateKey(old_master_key, new_master_key),
    onSuccess: (res) => {
      message.success(`Key rotated. ${res.data.rotated} secrets re-encrypted.`)
      setRotateKeyModal(false)
      rotateForm.resetFields()
    },
    onError: () => message.error('Key rotation failed'),
  })

  const createScheduleMut = useMutation({
    mutationFn: createRotationSchedule,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['rotation-schedules'] })
      setScheduleModal(false)
      scheduleForm.resetFields()
    },
    onError: () => message.error('Failed to create schedule'),
  })

  const deleteScheduleMut = useMutation({
    mutationFn: deleteRotationSchedule,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['rotation-schedules'] }),
    onError: () => message.error('Failed to delete schedule'),
  })

  const handleReveal = async (id: string) => {
    try {
      const res = await getSecretValue(id)
      Modal.info({
        title: 'Secret Value',
        content: (
          <div>
            <Input.Password value={res.data.value} readOnly />
            <Button
              icon={<CopyOutlined />}
              size="small"
              style={{ marginTop: 8 }}
              onClick={() => {
                navigator.clipboard.writeText(res.data.value)
                message.success('Copied to clipboard')
              }}
            >
              Copy
            </Button>
          </div>
        ),
      })
    } catch {
      message.error('Failed to retrieve secret value')
    }
  }

  const secretColumns: ColumnsType<VaultSecret> = [
    { title: 'Name', dataIndex: 'name', key: 'name' },
    {
      title: 'Description',
      dataIndex: 'description',
      key: 'description',
      render: (v: string | null) => v ?? '—',
    },
    { title: 'Value', key: 'value', width: 100, render: () => <Tag>••••••••</Tag> },
    {
      title: 'Updated',
      dataIndex: 'updated_at',
      key: 'updated_at',
      width: 160,
      render: (v: string) => v.slice(0, 19),
    },
    {
      title: 'Actions',
      key: 'actions',
      width: 120,
      render: (_, record) => (
        <Space>
          <Tooltip title="Reveal value">
            <Button icon={<EyeOutlined />} size="small" onClick={() => handleReveal(record.id)} />
          </Tooltip>
          <Tooltip title="Edit">
            <Button
              icon={<KeyOutlined />}
              size="small"
              onClick={() => {
                secretForm.setFieldsValue({ name: record.name, description: record.description ?? undefined, value: '' })
                setSecretModal({ open: true, record })
              }}
            />
          </Tooltip>
          <Popconfirm title="Delete secret?" onConfirm={() => deleteMut.mutate(record.id)}>
            <Button icon={<DeleteOutlined />} size="small" danger />
          </Popconfirm>
        </Space>
      ),
    },
  ]

  const scheduleColumns: ColumnsType<RotationSchedule> = [
    { title: 'Account ID', dataIndex: 'server_account_id', key: 'server_account_id', ellipsis: true },
    { title: 'Interval (days)', dataIndex: 'interval_days', key: 'interval_days', width: 120 },
    {
      title: 'Last Rotated',
      dataIndex: 'last_rotated',
      key: 'last_rotated',
      width: 160,
      render: (v: string | null) => v ? v.slice(0, 19) : '—',
    },
    {
      title: 'Next Rotation',
      dataIndex: 'next_rotation',
      key: 'next_rotation',
      width: 160,
      render: (v: string) => v.slice(0, 19),
    },
    {
      title: 'Active',
      dataIndex: 'is_active',
      key: 'is_active',
      width: 70,
      render: (v: boolean) => <Tag color={v ? 'green' : 'red'}>{v ? 'Active' : 'Inactive'}</Tag>,
    },
    {
      title: 'Actions',
      key: 'actions',
      width: 80,
      render: (_, record) => (
        <Popconfirm title="Delete schedule?" onConfirm={() => deleteScheduleMut.mutate(record.id)}>
          <Button icon={<DeleteOutlined />} size="small" danger />
        </Popconfirm>
      ),
    },
  ]

  return (
    <div>
      <Typography.Title level={2}>Password Vault</Typography.Title>
      <Tabs
        items={[
          {
            key: 'secrets',
            label: 'Secrets',
            children: (
              <Card>
                <Space style={{ marginBottom: 16 }}>
                  <Button
                    type="primary"
                    icon={<PlusOutlined />}
                    onClick={() => { secretForm.resetFields(); setSecretModal({ open: true }) }}
                  >
                    Add Secret
                  </Button>
                  <Button icon={<KeyOutlined />} onClick={() => setRotateKeyModal(true)}>
                    Rotate Master Key
                  </Button>
                </Space>
                <Table
                  dataSource={secretsData?.data ?? []}
                  columns={secretColumns}
                  rowKey="id"
                  loading={secretsLoading}
                  size="small"
                  pagination={{ pageSize: 50 }}
                />
              </Card>
            ),
          },
          {
            key: 'schedules',
            label: 'Rotation Schedules',
            children: (
              <Card>
                <Space style={{ marginBottom: 16 }}>
                  <Button
                    type="primary"
                    icon={<PlusOutlined />}
                    onClick={() => { scheduleForm.resetFields(); setScheduleModal(true) }}
                  >
                    Add Schedule
                  </Button>
                </Space>
                <Table
                  dataSource={schedulesData?.data ?? []}
                  columns={scheduleColumns}
                  rowKey="id"
                  loading={schedulesLoading}
                  size="small"
                  pagination={{ pageSize: 50 }}
                />
              </Card>
            ),
          },
        ]}
      />

      <Modal
        title={secretModal.record ? 'Update Secret' : 'Add Secret'}
        open={secretModal.open}
        onCancel={() => setSecretModal({ open: false })}
        onOk={() => secretForm.submit()}
        confirmLoading={createMut.isPending || updateMut.isPending}
        destroyOnClose
      >
        <Form
          form={secretForm}
          layout="vertical"
          onFinish={(values: VaultSecretCreate) => {
            if (secretModal.record) {
              updateMut.mutate({ id: secretModal.record.id, data: values })
            } else {
              createMut.mutate(values)
            }
          }}
        >
          <Form.Item name="name" label="Name" rules={[{ required: true }]}>
            <Input disabled={!!secretModal.record} />
          </Form.Item>
          <Form.Item name="description" label="Description">
            <Input />
          </Form.Item>
          <Form.Item name="value" label="Value" rules={[{ required: true }]}>
            <Input.Password placeholder="Enter secret value" />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="Rotate Master Key"
        open={rotateKeyModal}
        onCancel={() => setRotateKeyModal(false)}
        onOk={() => rotateForm.submit()}
        confirmLoading={rotateKeyMut.isPending}
        destroyOnClose
      >
        <Form
          form={rotateForm}
          layout="vertical"
          onFinish={(values: { old_master_key: string; new_master_key: string }) =>
            rotateKeyMut.mutate(values)
          }
        >
          <Form.Item name="old_master_key" label="Current Master Key" rules={[{ required: true }]}>
            <Input.Password />
          </Form.Item>
          <Form.Item name="new_master_key" label="New Master Key" rules={[{ required: true, min: 16 }]}>
            <Input.Password />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="Add Rotation Schedule"
        open={scheduleModal}
        onCancel={() => setScheduleModal(false)}
        onOk={() => scheduleForm.submit()}
        confirmLoading={createScheduleMut.isPending}
        destroyOnClose
      >
        <Form
          form={scheduleForm}
          layout="vertical"
          onFinish={(values: RotationScheduleCreate) => createScheduleMut.mutate(values)}
          initialValues={{ interval_days: 90 }}
        >
          <Form.Item
            name="server_account_id"
            label="Server Account ID"
            rules={[{ required: true }]}
          >
            <Input placeholder="UUID of the server account" />
          </Form.Item>
          <Form.Item name="interval_days" label="Interval (days)" rules={[{ required: true }]}>
            <InputNumber min={1} max={365} style={{ width: '100%' }} />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
