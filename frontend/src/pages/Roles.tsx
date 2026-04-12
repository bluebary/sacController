import { message } from '../utils/message'
import { useState } from 'react'
import {
  Button, Card, Form, Input, Modal, Popconfirm,
  Select, Space, Table, Tag, Typography,
} from 'antd'
import { PlusOutlined, DeleteOutlined } from '@ant-design/icons'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  listRoles, createRole, deleteRole, addPermission, removePermission,
  type Role, type Permission,
} from '../api/roles'
import type { ColumnsType } from 'antd/es/table'

const RESOURCE_TYPES = ['server', 'user', 'role', 'audit', 'session']
const ACTIONS = ['read', 'write', 'connect', 'delete', 'admin']

export default function RolesPage() {
  const qc = useQueryClient()
  const [modal, setModal] = useState(false)
  const [permModal, setPermModal] = useState<{ open: boolean; role?: Role }>({ open: false })
  const [form] = Form.useForm()
  const [permForm] = Form.useForm()

  const { data, isLoading } = useQuery({ queryKey: ['roles'], queryFn: listRoles })

  const createMut = useMutation({
    mutationFn: createRole,
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['roles'] }); setModal(false); form.resetFields() },
    onError: () => message.error('Failed to create role'),
  })

  const deleteMut = useMutation({
    mutationFn: deleteRole,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['roles'] }),
  })

  const addPermMut = useMutation({
    mutationFn: ({ roleId, data }: { roleId: string; data: Omit<Permission, 'id'> }) =>
      addPermission(roleId, data),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['roles'] }); permForm.resetFields() },
    onError: () => message.error('Failed to add permission'),
  })

  const removePermMut = useMutation({
    mutationFn: ({ roleId, permId }: { roleId: string; permId: string }) =>
      removePermission(roleId, permId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['roles'] }),
  })

  const columns: ColumnsType<Role> = [
    { title: 'Name', dataIndex: 'name', key: 'name' },
    { title: 'Description', dataIndex: 'description', key: 'description' },
    {
      title: 'Permissions', dataIndex: 'permissions', key: 'permissions',
      render: (perms: Permission[]) =>
        perms?.map((p) => <Tag key={p.id}>{p.resource_type}:{p.action}</Tag>),
    },
    {
      title: 'Actions', key: 'actions',
      render: (_, record) => (
        <Space>
          <Button size="small" onClick={() => setPermModal({ open: true, role: record })}>Permissions</Button>
          <Popconfirm title="Delete role?" onConfirm={() => deleteMut.mutate(record.id)}>
            <Button icon={<DeleteOutlined />} size="small" danger />
          </Popconfirm>
        </Space>
      ),
    },
  ]

  return (
    <div>
      <Typography.Title level={2}>Roles</Typography.Title>
      <Card>
        <Space style={{ marginBottom: 16 }}>
          <Button type="primary" icon={<PlusOutlined />} onClick={() => setModal(true)}>Add Role</Button>
        </Space>
        <Table dataSource={data?.data ?? []} columns={columns} rowKey="id" loading={isLoading} pagination={false} />
      </Card>

      <Modal title="Create Role" open={modal} onCancel={() => setModal(false)}
        onOk={() => form.submit()} confirmLoading={createMut.isPending}>
        <Form form={form} layout="vertical" onFinish={(v) => createMut.mutate(v)}>
          <Form.Item name="name" label="Name" rules={[{ required: true }]}><Input /></Form.Item>
          <Form.Item name="description" label="Description"><Input /></Form.Item>
        </Form>
      </Modal>

      <Modal title={`Permissions — ${permModal.role?.name}`} open={permModal.open}
        onCancel={() => setPermModal({ open: false })} footer={null} width={560}>
        {permModal.role && (
          <div>
            <Form form={permForm} layout="inline" style={{ marginBottom: 16 }}
              onFinish={(v) => addPermMut.mutate({ roleId: permModal.role!.id, data: v })}>
              <Form.Item name="resource_type" rules={[{ required: true }]}>
                <Select placeholder="Resource" style={{ width: 130 }}
                  options={RESOURCE_TYPES.map((r) => ({ value: r }))} />
              </Form.Item>
              <Form.Item name="action" rules={[{ required: true }]}>
                <Select placeholder="Action" style={{ width: 100 }}
                  options={ACTIONS.map((a) => ({ value: a }))} />
              </Form.Item>
              <Button type="primary" htmlType="submit" loading={addPermMut.isPending}>Add</Button>
            </Form>
            <div>
              {permModal.role.permissions.map((p) => (
                <Tag key={p.id} closable
                  onClose={() => removePermMut.mutate({ roleId: permModal.role!.id, permId: p.id })}>
                  {p.resource_type}:{p.action}
                </Tag>
              ))}
            </div>
          </div>
        )}
      </Modal>
    </div>
  )
}
