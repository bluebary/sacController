import { Avatar, Table, Tag } from 'antd'
import { InfoCircleOutlined, PlayCircleOutlined, UnorderedListOutlined } from '@ant-design/icons'
import type { ColumnsType } from 'antd/es/table'
import type { SessionAuditEntry } from '../../api/logs'
import StatusDot from './StatusDot'

interface Props {
  data: SessionAuditEntry[]
  total: number
  loading: boolean
  page: number
  pageSize: number
  onPageChange: (page: number) => void
  onRowClick: (entry: SessionAuditEntry) => void
  onPlay: (entry: SessionAuditEntry) => void
  onCommandLog: (entry: SessionAuditEntry) => void
}

const protocolColors: Record<string, string> = {
  ssh: '#0891b2',
  rdp: '#7c3aed',
  telnet: '#d97706',
}

function formatDuration(seconds: number | null): string {
  if (seconds === null) return '—'
  const m = Math.floor(seconds / 60)
  const s = seconds % 60
  return `${m}m ${s}s`
}

function formatTimestamp(ts: string): string {
  return ts.slice(0, 19).replace('T', ' ')
}

export default function AuditTable({
  data, total, loading, page, pageSize, onPageChange, onRowClick, onPlay, onCommandLog,
}: Props) {
  const columns: ColumnsType<SessionAuditEntry> = [
    {
      title: '',
      key: 'status',
      width: 48,
      render: (_, r) => <StatusDot status={r.status} />,
    },
    {
      title: 'Session ID',
      key: 'session_id',
      width: 160,
      render: (_, r) => (
        <span className="audit-mono">{r.session_id.slice(0, 8)}…</span>
      ),
    },
    {
      title: 'Requester',
      key: 'requester',
      width: 140,
      render: (_, r) => (
        <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <Avatar size={20}>{(r.user_name ?? r.user_id ?? '?')[0].toUpperCase()}</Avatar>
          {r.user_name ?? (r.user_id ? r.user_id.slice(0, 8) : '—')}
        </span>
      ),
    },
    {
      title: 'Target Asset',
      key: 'target',
      width: 180,
      render: (_, r) => (
        <span className="audit-mono">{r.server_host ?? r.ip_address ?? '—'}</span>
      ),
    },
    {
      title: 'Protocol',
      key: 'protocol',
      width: 72,
      render: (_, r) => (
        <Tag color={protocolColors[r.protocol]} style={{ margin: 0 }}>
          {r.protocol.toUpperCase()}
        </Tag>
      ),
    },
    {
      title: 'Start Time',
      key: 'started_at',
      width: 140,
      render: (_, r) => formatTimestamp(r.started_at),
    },
    {
      title: 'Duration',
      key: 'duration',
      width: 80,
      render: (_, r) => formatDuration(r.duration_seconds),
    },
    {
      title: 'Actions',
      key: 'actions',
      width: 80,
      render: (_, r) => (
        <span style={{ display: 'flex', gap: 8 }}>
          <PlayCircleOutlined
            className="audit-action-icon"
            onClick={(e) => { e.stopPropagation(); onPlay(r) }}
          />
          <UnorderedListOutlined
            className="audit-action-icon"
            onClick={(e) => { e.stopPropagation(); onCommandLog(r) }}
          />
          <InfoCircleOutlined
            className="audit-action-icon"
            onClick={(e) => { e.stopPropagation(); onRowClick(r) }}
          />
        </span>
      ),
    },
  ]

  return (
    <Table<SessionAuditEntry>
      className="audit-table"
      dataSource={data}
      columns={columns}
      rowKey="session_id"
      size="small"
      loading={loading}
      pagination={{
        pageSize,
        current: page,
        total,
        showSizeChanger: false,
        showTotal: (n) => `${n} sessions`,
        onChange: onPageChange,
      }}
      onRow={(record) => ({ onClick: () => onRowClick(record) })}
      scroll={{ y: 'calc(100vh - 240px)' }}
    />
  )
}
