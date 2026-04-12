import { message } from '../../utils/message'
import { useEffect } from 'react'
import { Button, Card, Form, Input, Space, Tag, Typography } from 'antd'
import { SaveOutlined } from '@ant-design/icons'
import { useQuery, useMutation } from '@tanstack/react-query'
import { getSiemConfig, updateSiemConfig, type SIEMConfig } from '../../api/siem'

interface FormValues {
  hosts: string
  username: string
  password: string
  api_key: string
  access_index_prefix: string
  command_index_prefix: string
}

export default function SiemSettingsPage() {
  const [form] = Form.useForm<FormValues>()

  const { data, isLoading } = useQuery({
    queryKey: ['siem-config'],
    queryFn: getSiemConfig,
  })

  useEffect(() => {
    form.setFieldsValue({
      hosts: 'http://localhost:9200',
      access_index_prefix: 'sac-access',
      command_index_prefix: 'sac-command',
    })
  }, [form])

  const updateMut = useMutation({
    mutationFn: (cfg: SIEMConfig) => updateSiemConfig(cfg),
    onSuccess: () => message.success('SIEM configuration saved'),
    onError: () => message.error('Failed to save SIEM configuration'),
  })

  const handleSubmit = (values: FormValues) => {
    const hosts = values.hosts
      .split(',')
      .map((h) => h.trim())
      .filter(Boolean)

    const cfg: SIEMConfig = {
      hosts,
      access_index_prefix: values.access_index_prefix,
      command_index_prefix: values.command_index_prefix,
    }
    if (values.username) cfg.username = values.username
    if (values.password) cfg.password = values.password
    if (values.api_key) cfg.api_key = values.api_key
    updateMut.mutate(cfg)
  }

  return (
    <div>
      <Typography.Title level={2}>SIEM Integration</Typography.Title>
      <Card loading={isLoading}>
        <Space style={{ marginBottom: 16 }}>
          <Typography.Text>Status:</Typography.Text>
          {data?.data.configured ? (
            <Tag color="green">Configured</Tag>
          ) : (
            <Tag color="default">Not Configured</Tag>
          )}
        </Space>

        <Form form={form} layout="vertical" onFinish={handleSubmit} style={{ maxWidth: 600 }}>
          <Form.Item
            name="hosts"
            label="Elasticsearch Hosts (comma-separated)"
            rules={[{ required: true }]}
            extra="e.g. http://localhost:9200,http://es2:9200"
          >
            <Input placeholder="http://localhost:9200" />
          </Form.Item>
          <Form.Item name="username" label="Username">
            <Input autoComplete="off" />
          </Form.Item>
          <Form.Item name="password" label="Password">
            <Input.Password autoComplete="new-password" />
          </Form.Item>
          <Form.Item name="api_key" label="API Key (alternative to username/password)">
            <Input.Password />
          </Form.Item>
          <Form.Item
            name="access_index_prefix"
            label="Access Log Index Prefix"
            rules={[{ required: true }]}
          >
            <Input />
          </Form.Item>
          <Form.Item
            name="command_index_prefix"
            label="Command Log Index Prefix"
            rules={[{ required: true }]}
          >
            <Input />
          </Form.Item>
          <Form.Item>
            <Button
              type="primary"
              htmlType="submit"
              icon={<SaveOutlined />}
              loading={updateMut.isPending}
            >
              Save Configuration
            </Button>
          </Form.Item>
        </Form>
      </Card>
    </div>
  )
}
