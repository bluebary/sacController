import { Button, Descriptions, Drawer, Typography } from 'antd'
import { PlayCircleOutlined, UnorderedListOutlined } from '@ant-design/icons'
import { useQuery } from '@tanstack/react-query'
import type { SessionAuditEntry } from '../../api/logs'
import { listCommandLogsForSession } from '../../api/logs'

interface Props {
  entry: SessionAuditEntry | null
  open: boolean
  onClose: () => void
  onPlay: () => void
}

function formatTimestamp(ts: string): string {
  return ts.slice(0, 19).replace('T', ' ')
}

function formatDuration(seconds: number | null): string {
  if (seconds === null) return '—'
  const m = Math.floor(seconds / 60)
  const s = seconds % 60
  return `${m}m ${s}s`
}

export default function SessionQuickViewDrawer({ entry, open, onClose, onPlay }: Props) {
  const { data: cmdData } = useQuery({
    queryKey: ['session-commands', entry?.session_id],
    queryFn: () => listCommandLogsForSession(entry!.session_id),
    enabled: !!entry,
  })

  const recentCommands = cmdData?.items.slice(-5) ?? []

  return (
    <Drawer
      open={open}
      onClose={onClose}
      width={480}
      placement="right"
      styles={{ body: { background: 'var(--slate-900)', padding: 16 }, header: { background: 'var(--slate-900)', borderBottom: '1px solid var(--slate-700)' } }}
      title={
        entry ? (
          <span style={{ display: 'flex', alignItems: 'center', gap: 8, color: '#e2e8f0' }}>
            <span className="audit-mono" style={{ fontSize: 13 }}>{entry.session_id}</span>
          </span>
        ) : null
      }
    >
      {entry && (
        <>
          <Descriptions
            size="small"
            column={2}
            labelStyle={{ color: 'var(--slate-400)', fontSize: 11 }}
            contentStyle={{ color: 'var(--slate-200)', fontSize: 12 }}
          >
            <Descriptions.Item label="Requester">{entry.user_name ?? entry.user_id ?? '—'}</Descriptions.Item>
            <Descriptions.Item label="Target Asset">{entry.server_host ?? entry.ip_address ?? '—'}</Descriptions.Item>
            <Descriptions.Item label="IP Address">{entry.ip_address ?? '—'}</Descriptions.Item>
            <Descriptions.Item label="Protocol">{entry.protocol.toUpperCase()}</Descriptions.Item>
            <Descriptions.Item label="Start Time">{formatTimestamp(entry.started_at)}</Descriptions.Item>
            <Descriptions.Item label="Duration">{formatDuration(entry.duration_seconds)}</Descriptions.Item>
            <Descriptions.Item label="Status" span={2}>{entry.status}</Descriptions.Item>
          </Descriptions>

          <div style={{ marginTop: 16 }}>
            <div style={{ color: 'var(--slate-500)', fontSize: 10, textTransform: 'uppercase', marginBottom: 8 }}>
              Command Timeline (last 5)
            </div>
            {recentCommands.length === 0 ? (
              <div style={{ color: 'var(--slate-500)', fontSize: 12 }}>No commands recorded</div>
            ) : (
              recentCommands.map((cmd) => (
                <div key={cmd.id} style={{ display: 'flex', gap: 8, marginBottom: 4 }}>
                  <span style={{ color: 'var(--slate-500)', fontSize: 10, whiteSpace: 'nowrap' }}>
                    {cmd.timestamp.slice(11, 19)}
                  </span>
                  <span className="audit-mono" style={{ fontSize: 12, color: 'var(--slate-200)' }}>
                    {cmd.command}
                  </span>
                </div>
              ))
            )}
            {(cmdData?.total ?? 0) > 5 && (
              <Typography.Link style={{ fontSize: 12 }}>View all commands →</Typography.Link>
            )}
          </div>

          <div style={{ display: 'flex', gap: 8, marginTop: 24 }}>
            <Button icon={<PlayCircleOutlined />} onClick={onPlay} size="small">
              Play Recording
            </Button>
            <Button icon={<UnorderedListOutlined />} size="small">
              All Commands
            </Button>
          </div>
        </>
      )}
    </Drawer>
  )
}
