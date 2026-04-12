import { message } from '../../utils/message'
import { useState } from 'react'
import {
  Button, Card, Form, Input, Modal, Popconfirm, Select, Space, Switch, Table, Tag, Typography,
} from 'antd'
import { PlusOutlined, EditOutlined, DeleteOutlined } from '@ant-design/icons'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  listSSOProviders, createSSOProvider, updateSSOProvider, deleteSSOProvider,
  type SSOProvider, type SSOProviderCreate,
} from '../../api/sso'
import type { ColumnsType } from 'antd/es/table'

const PROVIDER_TYPES = ['ldap', 'saml', 'oidc'] as const

type ProviderType = (typeof PROVIDER_TYPES)[number]

interface FormValues {
  name: string
  provider_type: ProviderType
  is_active: boolean
  config_json: string
}

export default function SsoSettingsPage() {
  const qc = useQueryClient()
  const [modal, setModal] = useState<{ open: boolean; record?: SSOProvider }>({ open: false })
  const [form] = Form.useForm<FormValues>()

  const { data, isLoading } = useQuery({
    queryKey: ['sso-providers'],
    queryFn: listSSOProviders,
  })

  const createMut = useMutation({
    mutationFn: (values: SSOProviderCreate) => createSSOProvider(values),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['sso-providers'] })
      setModal({ open: false })
      form.resetFields()
    },
    onError: () => message.error('Failed to create provider'),
  })

  const updateMut = useMutation({
    mutationFn: ({ id, values }: { id: string; values: SSOProviderCreate }) =>
      updateSSOProvider(id, { name: values.name, is_active: values.is_active, config: values.config }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['sso-providers'] })
      setModal({ open: false })
    },
    onError: () => message.error('Failed to update provider'),
  })

  const deleteMut = useMutation({
    mutationFn: deleteSSOProvider,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['sso-providers'] }),
    onError: () => message.error('Failed to delete provider'),
  })

  const openCreate = () => {
    form.resetFields()
    form.setFieldsValue({ is_active: true, config_json: '{}' })
    setModal({ open: true })
  }

  const openEdit = (record: SSOProvider) => {
    form.setFieldsValue({
      name: record.name,
      provider_type: record.provider_type as ProviderType,
      is_active: record.is_active,
      config_json: '{}',
    })
    setModal({ open: true, record })
  }

  const handleSubmit = (values: FormValues) => {
    let config: Record<string, unknown>
    try {
      config = JSON.parse(values.config_json)
    } catch {
      message.error('Config must be valid JSON')
      return
    }
    const payload: SSOProviderCreate = {
      name: values.name,
      provider_type: values.provider_type,
      is_active: values.is_active,
      config,
    }
    if (modal.record) {
      updateMut.mutate({ id: modal.record.id, values: payload })
    } else {
      createMut.mutate(payload)
    }
  }

  const columns: ColumnsType<SSOProvider> = [
    { title: 'Name', dataIndex: 'name', key: 'name' },
    {
      title: 'Type',
      dataIndex: 'provider_type',
      key: 'provider_type',
      width: 90,
      render: (v: string) => {
        const colorMap: Record<string, string> = { ldap: 'blue', saml: 'green', oidc: 'purple' }
        return <Tag color={colorMap[v] ?? 'default'}>{v.toUpperCase()}</Tag>
      },
    },
    {
      title: 'Active',
      dataIndex: 'is_active',
      key: 'is_active',
      width: 80,
      render: (v: boolean) => <Switch checked={v} disabled size="small" />,
    },
    {
      title: 'Created',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 160,
      render: (v: string) => v.slice(0, 19),
    },
    {
      title: 'Actions',
      key: 'actions',
      width: 100,
      render: (_, record) => (
        <Space>
          <Button icon={<EditOutlined />} size="small" onClick={() => openEdit(record)} />
          <Popconfirm title="Delete provider?" onConfirm={() => deleteMut.mutate(record.id)}>
            <Button icon={<DeleteOutlined />} size="small" danger />
          </Popconfirm>
        </Space>
      ),
    },
  ]

  return (
    <div>
      <Typography.Title level={2}>SSO Settings</Typography.Title>
      <Card>
        <Space style={{ marginBottom: 16 }}>
          <Button type="primary" icon={<PlusOutlined />} onClick={openCreate}>
            Add Provider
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
        title={modal.record ? 'Edit SSO Provider' : 'Add SSO Provider'}
        open={modal.open}
        onCancel={() => setModal({ open: false })}
        onOk={() => form.submit()}
        confirmLoading={createMut.isPending || updateMut.isPending}
        destroyOnClose
      >
        <Form form={form} layout="vertical" onFinish={handleSubmit}>
          <Form.Item name="name" label="Name" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="provider_type" label="Provider Type" rules={[{ required: true }]}>
            <Select
              options={PROVIDER_TYPES.map((t) => ({ value: t, label: t.toUpperCase() }))}
              disabled={!!modal.record}
            />
          </Form.Item>
          <Form.Item name="is_active" label="Active" valuePropName="checked">
            <Switch />
          </Form.Item>
          <Form.Item
            name="config_json"
            label="Configuration (JSON)"
            rules={[{ required: true }]}
            extra="Provider-specific configuration in JSON format"
          >
            <Input.TextArea rows={6} style={{ fontFamily: 'monospace' }} />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
