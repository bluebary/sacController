import { message } from '../utils/message'
import { useState } from 'react'
import {
  Button, Card, Drawer, Form, Input, InputNumber, Modal, Popconfirm,
  Select, Space, Table, Tag, Typography, Upload,
} from 'antd'
import { PlusOutlined, EditOutlined, DeleteOutlined, ApiOutlined, UploadOutlined } from '@ant-design/icons'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  listServers, createServer, updateServer, deleteServer,
  listAccounts, createAccount, deleteAccount, listGroups, importServers,
  type Server, type ServerAccount,
} from '../api/servers'
import { listSecrets } from '../api/vault'
import type { ColumnsType } from 'antd/es/table'

export default function ServersPage() {
  const qc = useQueryClient()
  const [search, setSearch] = useState('')
  const [serverModal, setServerModal] = useState<{ open: boolean; record?: Server }>({ open: false })
  const [accountDrawer, setAccountDrawer] = useState<{ open: boolean; serverId?: string }>({ open: false })
  const [importModal, setImportModal] = useState(false)
  const [serverForm] = Form.useForm()
  const [accountForm] = Form.useForm()

  const { data, isLoading } = useQuery({
    queryKey: ['servers', search],
    queryFn: () => listServers({ search: search || undefined }),
  })

  const { data: groupsData } = useQuery({
    queryKey: ['groups'],
    queryFn: listGroups,
  })

  const { data: accountsData } = useQuery({
    queryKey: ['accounts', accountDrawer.serverId],
    queryFn: () => listAccounts(accountDrawer.serverId!),
    enabled: !!accountDrawer.serverId,
  })

  const { data: vaultSecretsData } = useQuery({
    queryKey: ['vaultSecrets'],
    queryFn: listSecrets,
  })

  const createMut = useMutation({
    mutationFn: createServer,
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['servers'] }); setServerModal({ open: false }); serverForm.resetFields() },
    onError: () => message.error('Failed to save server'),
  })

  const updateMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<Server> }) => updateServer(id, data),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['servers'] }); setServerModal({ open: false }) },
    onError: () => message.error('Failed to update server'),
  })

  const deleteMut = useMutation({
    mutationFn: deleteServer,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['servers'] }),
    onError: () => message.error('Failed to delete server'),
  })

  const createAccountMut = useMutation({
    mutationFn: ({ serverId, data }: { serverId: string; data: Partial<ServerAccount> }) =>
      createAccount(serverId, data),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['accounts'] }); accountForm.resetFields() },
    onError: () => message.error('Failed to create account'),
  })

  const importServersMut = useMutation({
    mutationFn: importServers,
    onSuccess: (res) => {
      qc.invalidateQueries({ queryKey: ['servers'] })
      setImportModal(false)
      message.success(`Imported ${res.data.created} servers. Total errors: ${res.data.errors.length}`)
      if (res.data.errors.length > 0) {
        console.error('Import Errors:', res.data.errors)
      }
    },
    onError: () => message.error('Failed to import servers'),
  })

  const deleteAccountMut = useMutation({
    mutationFn: ({ serverId, accountId }: { serverId: string; accountId: string }) =>
      deleteAccount(serverId, accountId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['accounts'] }),
  })

  const openEdit = (record: Server) => {
    serverForm.setFieldsValue(record)
    setServerModal({ open: true, record })
  }

  const handleServerSubmit = (values: Partial<Server> & { port?: number, protocol?: string }) => {
    let port = 22;
    let protocol = 'ssh';

    if (values.os_type === 'windows') {
      port = 3389;
      protocol = 'rdp';
    } else if (values.os_type === 'unix') {
      port = 23;
      protocol = 'telnet';
    }

    const payload = { ...values, port, protocol };

    if (serverModal.record) {
      updateMut.mutate({ id: serverModal.record.id, data: payload })
    } else {
      createMut.mutate(payload)
    }
  }

  const columns: ColumnsType<Server> = [
    { title: 'Hostname', dataIndex: 'hostname', key: 'hostname' },
    { title: 'IP Address', dataIndex: 'ip_address', key: 'ip_address' },
    { title: 'OS', dataIndex: 'os_type', key: 'os_type' },
    {
      title: 'Tags', dataIndex: 'tags', key: 'tags',
      render: (tags: Server['tags']) => tags?.map((t) => <Tag key={t.id}>{t.name}</Tag>),
    },
    {
      title: 'Actions', key: 'actions',
      render: (_, record) => (
        <Space>
          <Button icon={<EditOutlined />} size="small" onClick={() => openEdit(record)} />
          <Button icon={<ApiOutlined />} size="small" onClick={() => setAccountDrawer({ open: true, serverId: record.id })} />
          <Popconfirm title="Delete server?" onConfirm={() => deleteMut.mutate(record.id)}>
            <Button icon={<DeleteOutlined />} size="small" danger />
          </Popconfirm>
        </Space>
      ),
    },
  ]

  const accountColumns: ColumnsType<ServerAccount> = [
    { title: 'Username', dataIndex: 'username', key: 'username' },
    { title: 'Auth Type', dataIndex: 'auth_type', key: 'auth_type' },
    { title: 'Last Changed', dataIndex: 'credential_updated_at', key: 'credential_updated_at', render: val => val ? new Date(val).toLocaleString() : '-' },
    {
      title: 'Actions', key: 'actions',
      render: (_, record) => (
        <Popconfirm title="Delete account?" onConfirm={() =>
          deleteAccountMut.mutate({ serverId: accountDrawer.serverId!, accountId: record.id })
        }>
          <Button icon={<DeleteOutlined />} size="small" danger />
        </Popconfirm>
      ),
    },
  ]

  return (
    <div>
      <Typography.Title level={2}>Servers</Typography.Title>
      <Card>
        <Space style={{ marginBottom: 16 }}>
          <Input.Search
            placeholder="Search hostname or IP"
            onSearch={setSearch}
            allowClear
            style={{ width: 280 }}
          />
          <Button icon={<UploadOutlined />} onClick={() => setImportModal(true)}>
            Import Server
          </Button>
          <Button type="primary" icon={<PlusOutlined />} onClick={() => { serverForm.resetFields(); setServerModal({ open: true }) }}>
            Add Server
          </Button>
        </Space>
        <Table
          dataSource={data?.data.items ?? []}
          columns={columns}
          rowKey="id"
          loading={isLoading}
          pagination={{ total: data?.data.total, pageSize: 20 }}
        />
      </Card>

      <Modal title="Import Servers" open={importModal} onCancel={() => setImportModal(false)} footer={null}>
        <Typography.Paragraph>JSON, CSV, XLSX 파일을 업로드하여 서버를 일괄 등록합니다.</Typography.Paragraph>
        <Upload
          accept=".json,.csv,.xlsx"
          beforeUpload={(file) => {
            importServersMut.mutate(file)
            return false
          }}
          showUploadList={false}
        >
          <Button icon={<UploadOutlined />} loading={importServersMut.isPending}>Select File</Button>
        </Upload>
      </Modal>

      <Modal
        title={serverModal.record ? 'Edit Server' : 'Add Server'}
        open={serverModal.open}
        onCancel={() => setServerModal({ open: false })}
        onOk={() => serverForm.submit()}
        confirmLoading={createMut.isPending || updateMut.isPending}
      >
        <Form form={serverForm} layout="vertical" onFinish={handleServerSubmit}>
          <Form.Item name="hostname" label="Hostname" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="group_id" label="Group">
            <Select
              allowClear
              placeholder="Select a group"
              options={groupsData?.data.map(g => ({ value: g.id, label: g.name }))}
            />
          </Form.Item>
          <Form.Item name="ip_address" label="IP Address" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="os_type" label="OS Type" rules={[{ required: true }]}>
            <Select options={[
              { value: 'linux', label: 'Linux' },
              { value: 'windows', label: 'Windows' },
              { value: 'unix', label: 'Unix' },
              { value: 'etc', label: 'Etc' }
            ]} />
          </Form.Item>
          <Form.Item name="description" label="Description">
            <Input.TextArea rows={2} />
          </Form.Item>
        </Form>
      </Modal>

      <Drawer
        title="Server Accounts"
        open={accountDrawer.open}
        onClose={() => setAccountDrawer({ open: false })}
        size="large"
      >
        <Form form={accountForm} layout="inline" style={{ marginBottom: 16 }}
          onFinish={(vals) => createAccountMut.mutate({ serverId: accountDrawer.serverId!, data: vals })}>
          <Form.Item name="username" rules={[{ required: true }]}>
            <Input placeholder="Username" />
          </Form.Item>
          <Form.Item name="auth_type" rules={[{ required: true }]}>
            <Select placeholder="Auth type" style={{ width: 120 }}
              options={[{ value: 'password', label: 'Password' }, { value: 'key', label: 'SSH Key' }, { value: 'vault', label: 'Vault Secret' }]} />
          </Form.Item>
          <Form.Item noStyle dependencies={['auth_type']}>
            {({ getFieldValue }) => {
              const authType = getFieldValue('auth_type')
              return authType === 'vault' ? (
                <Form.Item name="vault_secret_id" rules={[{ required: true }]}>
                  <Select placeholder="Select Vault Secret" style={{ width: 180 }}>
                    {vaultSecretsData?.data.map(secret => (
                      <Select.Option key={secret.id} value={secret.id}>{secret.name}</Select.Option>
                    ))}
                  </Select>
                </Form.Item>
              ) : (
                <Form.Item name="credential" rules={[{ required: true }]}>
                  <Input.Password placeholder="Password / Key" />
                </Form.Item>
              )
            }}
          </Form.Item>
          <Button type="primary" htmlType="submit" icon={<PlusOutlined />} loading={createAccountMut.isPending}>Add</Button>
        </Form>
        <Table
          dataSource={accountsData?.data ?? []}
          columns={accountColumns}
          rowKey="id"
          size="small"
          pagination={false}
        />
      </Drawer>
    </div>
  )
}
