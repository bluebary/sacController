import { message } from '../utils/message'
import { useState } from 'react'
import {
  Badge, Button, Card, Form, Input, Modal, Popconfirm,
  Select, Space, Table, Tag, Typography,
} from 'antd'
import { PlusOutlined, EditOutlined, DeleteOutlined } from '@ant-design/icons'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { listUsers, createUser, updateUser, deleteUser, assignRole, removeRole, type User } from '../api/users'
import { listRoles } from '../api/roles'
import type { ColumnsType } from 'antd/es/table'

export default function UsersPage() {
  const qc = useQueryClient()
  const [search, setSearch] = useState('')
  const [modal, setModal] = useState<{ open: boolean; record?: User }>({ open: false })
  const [roleModal, setRoleModal] = useState<{ open: boolean; user?: User }>({ open: false })
  const [form] = Form.useForm()

  const { data, isLoading } = useQuery({
    queryKey: ['users', search],
    queryFn: () => listUsers({ search: search || undefined }),
  })

  const { data: rolesData } = useQuery({ queryKey: ['roles'], queryFn: listRoles })

  const createMut = useMutation({
    mutationFn: createUser,
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['users'] }); setModal({ open: false }); form.resetFields() },
    onError: () => message.error('Failed to create user'),
  })

  const updateMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<User> }) => updateUser(id, data),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['users'] }); setModal({ open: false }) },
    onError: () => message.error('Failed to update user'),
  })

  const deleteMut = useMutation({
    mutationFn: deleteUser,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['users'] }),
    onError: () => message.error('Failed to delete user'),
  })

  const assignMut = useMutation({
    mutationFn: ({ userId, roleId }: { userId: string; roleId: string }) => assignRole(userId, roleId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['users'] }),
  })

  const removeMut = useMutation({
    mutationFn: ({ userId, roleId }: { userId: string; roleId: string }) => removeRole(userId, roleId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['users'] }),
  })

  const handleSubmit = (values: { username: string; email: string; password: string }) => {
    if (modal.record) {
      updateMut.mutate({ id: modal.record.id, data: { is_active: true } })
    } else {
      createMut.mutate(values)
    }
  }

  const columns: ColumnsType<User> = [
    { title: 'Username', dataIndex: 'username', key: 'username' },
    { title: 'Email', dataIndex: 'email', key: 'email' },
    {
      title: 'Status', dataIndex: 'is_active', key: 'is_active',
      render: (v: boolean) => <Badge status={v ? 'success' : 'default'} text={v ? 'Active' : 'Inactive'} />,
    },
    {
      title: 'MFA', key: 'mfa',
      render: (_, r) => (
        <Space>
          {r.mfa_totp_enabled && <Tag color="green">TOTP</Tag>}
          {r.mfa_email_enabled && <Tag color="blue">Email</Tag>}
          {!r.mfa_totp_enabled && !r.mfa_email_enabled && <Tag>None</Tag>}
        </Space>
      ),
    },
    {
      title: 'Roles', dataIndex: 'roles', key: 'roles',
      render: (roles: User['roles']) => roles?.map((r) => <Tag key={r.id}>{r.name}</Tag>),
    },
    {
      title: 'Actions', key: 'actions',
      render: (_, record) => (
        <Space>
          <Button size="small" icon={<EditOutlined />} onClick={() => setRoleModal({ open: true, user: record })}>Roles</Button>
          <Popconfirm title="Delete user?" onConfirm={() => deleteMut.mutate(record.id)}>
            <Button icon={<DeleteOutlined />} size="small" danger />
          </Popconfirm>
        </Space>
      ),
    },
  ]

  return (
    <div>
      <Typography.Title level={2}>Users</Typography.Title>
      <Card>
        <Space style={{ marginBottom: 16 }}>
          <Input.Search placeholder="Search username" onSearch={setSearch} allowClear style={{ width: 240 }} />
          <Button type="primary" icon={<PlusOutlined />} onClick={() => { form.resetFields(); setModal({ open: true }) }}>
            Add User
          </Button>
        </Space>
        <Table dataSource={data?.data.items ?? []} columns={columns} rowKey="id" loading={isLoading}
          pagination={{ total: data?.data.total, pageSize: 20 }} />
      </Card>

      <Modal title="Create User" open={modal.open} onCancel={() => setModal({ open: false })}
        onOk={() => form.submit()} confirmLoading={createMut.isPending}>
        <Form form={form} layout="vertical" onFinish={handleSubmit}>
          <Form.Item name="username" label="Username" rules={[{ required: true }]}><Input /></Form.Item>
          <Form.Item name="email" label="Email" rules={[{ required: true, type: 'email' }]}><Input /></Form.Item>
          <Form.Item name="password" label="Password" rules={[{ required: true }]}><Input.Password /></Form.Item>
        </Form>
      </Modal>

      <Modal title={`Manage Roles — ${roleModal.user?.username}`} open={roleModal.open}
        onCancel={() => setRoleModal({ open: false })} footer={null}>
        {roleModal.user && (
          <div>
            <Typography.Text strong>Current Roles:</Typography.Text>
            <div style={{ marginBottom: 8 }}>
              {roleModal.user.roles.map((r) => (
                <Tag key={r.id} closable onClose={() => removeMut.mutate({ userId: roleModal.user!.id, roleId: r.id })}>{r.name}</Tag>
              ))}
            </div>
            <Select
              placeholder="Add role"
              style={{ width: '100%' }}
              onChange={(roleId: string) => assignMut.mutate({ userId: roleModal.user!.id, roleId })}
              options={rolesData?.data.filter((r) => !roleModal.user?.roles.find((ur) => ur.id === r.id))
                .map((r) => ({ value: r.id, label: r.name }))}
            />
          </div>
        )}
      </Modal>
    </div>
  )
}
