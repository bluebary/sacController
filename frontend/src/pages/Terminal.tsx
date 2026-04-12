import { message } from '../utils/message'
import { useState } from 'react'
import { Button, Card, Col, Row, Select, Space, Table, Typography } from 'antd'
import { CodeOutlined } from '@ant-design/icons'
import { useQuery, useMutation } from '@tanstack/react-query'
import { listServers, listAccounts, createSession, type Server } from '../api/servers'
import { useSessionStore } from '../stores/sessionStore'
import TerminalTabs from '../components/terminal/TerminalTabs'
import type { ColumnsType } from 'antd/es/table'

export default function TerminalPage() {
  const { addSession } = useSessionStore()
  const [selectedServer, setSelectedServer] = useState<Server | null>(null)
  const [selectedAccountId, setSelectedAccountId] = useState<string | null>(null)
  const [protocol, setProtocol] = useState<'ssh' | 'telnet'>('ssh')

  const { data: serversData } = useQuery({
    queryKey: ['servers'],
    queryFn: () => listServers(),
  })

  const { data: accountsData } = useQuery({
    queryKey: ['accounts', selectedServer?.id],
    queryFn: () => listAccounts(selectedServer!.id),
    enabled: !!selectedServer,
  })

  const connectMut = useMutation({
    mutationFn: () => createSession({
      server_id: selectedServer!.id,
      server_account_id: selectedAccountId!,
      protocol,
    }),
    onSuccess: (res) => {
      addSession({
        sessionId: res.data.session_id,
        serverId: selectedServer!.id,
        serverName: selectedServer!.hostname,
        protocol,
      })
    },
    onError: () => message.error('Failed to create session'),
  })

  const columns: ColumnsType<Server> = [
    { title: 'Hostname', dataIndex: 'hostname', key: 'hostname' },
    { title: 'IP', dataIndex: 'ip_address', key: 'ip_address' },
    { title: 'OS', dataIndex: 'os_type', key: 'os_type' },
    {
      title: 'Connect', key: 'connect',
      render: (_, record) => (
        <Button
          size="small"
          icon={<CodeOutlined />}
          type="link"
          onClick={() => setSelectedServer(record)}
        >
          Select
        </Button>
      ),
    },
  ]

  return (
    <div>
      <Typography.Title level={2}>Terminal</Typography.Title>
      <Row gutter={16}>
        <Col span={8}>
          <Card title="Available Servers" size="small">
            <Table
              dataSource={serversData?.data.items ?? []}
              columns={columns}
              rowKey="id"
              size="small"
              pagination={false}
              rowClassName={(r) => r.id === selectedServer?.id ? 'ant-table-row-selected' : ''}
            />
          </Card>
          {selectedServer && (
            <Card title={`Connect to ${selectedServer.hostname}`} size="small" style={{ marginTop: 8 }}>
              <Space direction="vertical" style={{ width: '100%' }}>
                <Select
                  placeholder="Select account"
                  style={{ width: '100%' }}
                  onChange={setSelectedAccountId}
                  options={accountsData?.data.map((a) => ({ value: a.id, label: a.username }))}
                />
                <Select
                  value={protocol}
                  style={{ width: '100%' }}
                  onChange={(v) => setProtocol(v as 'ssh' | 'telnet')}
                  options={[{ value: 'ssh', label: 'SSH' }, { value: 'telnet', label: 'Telnet' }]}
                />
                <Button
                  type="primary"
                  block
                  icon={<CodeOutlined />}
                  disabled={!selectedAccountId}
                  loading={connectMut.isPending}
                  onClick={() => connectMut.mutate()}
                >
                  Connect
                </Button>
              </Space>
            </Card>
          )}
        </Col>
        <Col span={16}>
          <Card bodyStyle={{ padding: 0 }}>
            <TerminalTabs />
          </Card>
        </Col>
      </Row>
    </div>
  )
}
