import { message } from '../utils/message'
import { useEffect, useRef, useState } from 'react'
import { Button, Card, Drawer, Popconfirm, Space, Table, Tag, Typography } from 'antd'
import { EyeOutlined, StopOutlined } from '@ant-design/icons'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { listActiveSessions, forceKillSession, type ActiveSession } from '../api/sessions'
import type { ColumnsType } from 'antd/es/table'
import SessionMirror from '../components/monitor/SessionMirror'

const WS_BASE = import.meta.env.VITE_WS_BASE_URL ?? ''

export default function SessionMonitorPage() {
  const qc = useQueryClient()
  const [mirrorDrawer, setMirrorDrawer] = useState<{ open: boolean; sessionId?: string }>({ open: false })
  const wsRef = useRef<WebSocket | null>(null)

  const { data, isLoading } = useQuery({
    queryKey: ['active-sessions'],
    queryFn: () => listActiveSessions({ limit: 200 }),
    refetchInterval: 5000,
  })

  useEffect(() => {
    const token = localStorage.getItem('access_token') ?? ''
    const ws = new WebSocket(`${WS_BASE}/ws/admin/sessions?token=${encodeURIComponent(token)}`)
    wsRef.current = ws
    ws.onmessage = () => {
      qc.invalidateQueries({ queryKey: ['active-sessions'] })
    }
    return () => ws.close()
  }, [qc])

  const killMut = useMutation({
    mutationFn: forceKillSession,
    onSuccess: () => {
      message.success('Session terminated')
      qc.invalidateQueries({ queryKey: ['active-sessions'] })
    },
    onError: () => message.error('Failed to terminate session'),
  })

  const columns: ColumnsType<ActiveSession> = [
    { title: 'Session ID', dataIndex: 'id', key: 'id', ellipsis: true, width: 240 },
    { title: 'User', dataIndex: 'user_id', key: 'user_id', ellipsis: true },
    { title: 'Server', dataIndex: 'server_id', key: 'server_id', ellipsis: true },
    { title: 'IP', dataIndex: 'ip_address', key: 'ip_address', width: 140 },
    {
      title: 'Started',
      dataIndex: 'started_at',
      key: 'started_at',
      width: 160,
      render: (v: string) => v.slice(0, 19),
    },
    {
      title: 'Status',
      key: 'status',
      width: 90,
      render: () => <Tag color="green">Active</Tag>,
    },
    {
      title: 'Actions',
      key: 'actions',
      width: 120,
      render: (_, record) => (
        <Space>
          <Button
            icon={<EyeOutlined />}
            size="small"
            onClick={() => setMirrorDrawer({ open: true, sessionId: record.id })}
          />
          <Popconfirm title="Force terminate this session?" onConfirm={() => killMut.mutate(record.id)}>
            <Button icon={<StopOutlined />} size="small" danger />
          </Popconfirm>
        </Space>
      ),
    },
  ]

  return (
    <div>
      <Typography.Title level={2}>Session Monitor</Typography.Title>
      <Card>
        <Table
          dataSource={data?.data.items ?? []}
          columns={columns}
          rowKey="id"
          loading={isLoading}
          size="small"
          pagination={{ pageSize: 50 }}
        />
      </Card>

      <Drawer
        title={`Mirror: ${mirrorDrawer.sessionId ?? ''}`}
        open={mirrorDrawer.open}
        onClose={() => setMirrorDrawer({ open: false })}
        width={760}
        destroyOnClose
      >
        {mirrorDrawer.sessionId && <SessionMirror sessionId={mirrorDrawer.sessionId} />}
      </Drawer>
    </div>
  )
}
