import { Card, Col, Row, Statistic, Table, Typography } from 'antd'
import { useQuery } from '@tanstack/react-query'
import { listAccessLogs } from '../api/logs'
import { listServers } from '../api/servers'
import type { ColumnsType } from 'antd/es/table'
import type { AccessLog } from '../api/logs'

export default function DashboardPage() {
  const { data: logsData } = useQuery({
    queryKey: ['access-logs', 'recent'],
    queryFn: () => listAccessLogs({ limit: 10, offset: 0 }),
  })

  const { data: serversData } = useQuery({
    queryKey: ['servers', 'summary'],
    queryFn: () => listServers(),
  })

  const columns: ColumnsType<AccessLog> = [
    { title: 'Time', dataIndex: 'timestamp', key: 'timestamp', render: (v: string) => v.slice(0, 19) },
    { title: 'Action', dataIndex: 'action', key: 'action' },
    { title: 'Result', dataIndex: 'result', key: 'result' },
    { title: 'IP', dataIndex: 'ip_address', key: 'ip_address' },
  ]

  return (
    <div>
      <Typography.Title level={2}>Dashboard</Typography.Title>
      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={8}>
          <Card>
            <Statistic title="Total Servers" value={serversData?.data.total ?? 0} />
          </Card>
        </Col>
        <Col span={8}>
          <Card>
            <Statistic title="Recent Access Events" value={logsData?.data.total ?? 0} />
          </Card>
        </Col>
        <Col span={8}>
          <Card>
            <Statistic title="Successful Logins (last 10)" value={
              logsData?.data.items.filter((l) => l.action === 'login' && l.result === 'success').length ?? 0
            } />
          </Card>
        </Col>
      </Row>
      <Card title="Recent Access Logs">
        <Table
          dataSource={logsData?.data.items ?? []}
          columns={columns}
          rowKey="id"
          pagination={false}
          size="small"
        />
      </Card>
    </div>
  )
}
