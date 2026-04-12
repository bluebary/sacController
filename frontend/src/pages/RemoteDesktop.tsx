import { message } from '../utils/message'
import { useState } from 'react'
import { Button, Card, Col, Row, Select, Space, Table, Typography } from 'antd'
import { DesktopOutlined } from '@ant-design/icons'
import { useQuery, useMutation } from '@tanstack/react-query'
import { listServers, listAccounts, createSession, type Server } from '../api/servers'
import GuacamoleDisplay from '../components/rdp/GuacamoleDisplay'
import type { ColumnsType } from 'antd/es/table'

export default function RemoteDesktopPage() {
  const [selectedServer, setSelectedServer] = useState<Server | null>(null)
  const [selectedAccountId, setSelectedAccountId] = useState<string | null>(null)
  const [sessionId, setSessionId] = useState<string | null>(null)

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
      protocol: 'rdp',
    }),
    onSuccess: (res) => setSessionId(res.data.session_id),
    onError: () => message.error('Failed to create RDP session'),
  })

  const columns: ColumnsType<Server> = [
    { title: 'Hostname', dataIndex: 'hostname', key: 'hostname' },
    { title: 'IP', dataIndex: 'ip_address', key: 'ip_address' },
    {
      title: '', key: 'select',
      render: (_, record) => (
        <Button size="small" type="link" onClick={() => { setSelectedServer(record); setSessionId(null) }}>Select</Button>
      ),
    },
  ]

  return (
    <div>
      <Typography.Title level={2}>Remote Desktop</Typography.Title>
      {!sessionId ? (
        <Row gutter={16}>
          <Col span={8}>
            <Card title="Available Servers" size="small">
              <Table
                dataSource={serversData?.data.items ?? []}
                columns={columns}
                rowKey="id"
                size="small"
                pagination={false}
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
                  <Button
                    type="primary"
                    block
                    icon={<DesktopOutlined />}
                    disabled={!selectedAccountId}
                    loading={connectMut.isPending}
                    onClick={() => connectMut.mutate()}
                  >
                    Connect RDP
                  </Button>
                </Space>
              </Card>
            )}
          </Col>
        </Row>
      ) : (
        <div>
          <Space style={{ marginBottom: 8 }}>
            <Typography.Text>{selectedServer?.hostname} — RDP Session</Typography.Text>
            <Button danger size="small" onClick={() => setSessionId(null)}>Disconnect</Button>
          </Space>
          <div style={{ height: 'calc(100vh - 160px)', border: '1px solid #333' }}>
            <GuacamoleDisplay sessionId={sessionId} onDisconnect={() => setSessionId(null)} />
          </div>
        </div>
      )}
    </div>
  )
}
