import { useState } from 'react'
import { Modal } from 'antd'
import { useQuery } from '@tanstack/react-query'
import type { SessionAuditEntry } from '../../api/logs'
import { listCommandLogsForSession } from '../../api/logs'
import AsciiPlayer from '../player/AsciiPlayer'

interface Props {
  entry: SessionAuditEntry | null
  open: boolean
  onClose: () => void
}

export default function SessionPlaybackModal({ entry, open, onClose }: Props) {
  const [seekTime, setSeekTime] = useState<number | undefined>(undefined)

  const { data: cmdData } = useQuery({
    queryKey: ['session-commands-modal', entry?.session_id],
    queryFn: () => listCommandLogsForSession(entry!.session_id),
    enabled: !!entry && open,
  })

  const commands = cmdData?.items ?? []
  const recordingUrl = entry
    ? `/api/audit/recordings?session_id=${entry.session_id}&format=raw`
    : ''

  return (
    <Modal
      open={open}
      onCancel={onClose}
      footer={null}
      width="90vw"
      style={{ top: 20 }}
      styles={{ content: { background: 'var(--slate-950)', padding: 0 }, header: { display: 'none' } }}
      destroyOnClose
    >
      <div style={{ display: 'flex', height: '80vh' }}>
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', background: 'var(--slate-950)', padding: 16 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
            <span style={{ color: 'var(--slate-400)', fontSize: 12, fontFamily: 'var(--audit-font-mono)' }}>
              {entry?.session_id}
            </span>
          </div>
          {entry && (
            <AsciiPlayer url={recordingUrl} externalSeek={seekTime} />
          )}
        </div>

        <div
          style={{
            width: 280,
            background: 'var(--slate-900)',
            borderLeft: '1px solid var(--slate-800)',
            display: 'flex',
            flexDirection: 'column',
          }}
        >
          <div style={{ color: 'var(--slate-500)', fontSize: 10, textTransform: 'uppercase', padding: '12px 12px 8px' }}>
            Command Timeline
          </div>
          <div style={{ flex: 1, overflowY: 'auto' }}>
            {commands.map((cmd) => (
              <div
                key={cmd.id}
                onClick={() => {
                  const t = new Date(cmd.timestamp).getTime() - new Date(entry!.started_at).getTime()
                  setSeekTime(Math.max(0, t / 1000))
                }}
                style={{
                  padding: '4px 12px',
                  cursor: 'pointer',
                  borderBottom: '1px solid var(--slate-800)',
                }}
                onMouseEnter={(e) => (e.currentTarget.style.background = 'var(--slate-800)')}
                onMouseLeave={(e) => (e.currentTarget.style.background = 'transparent')}
              >
                <div style={{ color: 'var(--slate-500)', fontSize: 10 }}>
                  {cmd.timestamp.slice(11, 19)}
                </div>
                <div className="audit-mono" style={{ fontSize: 12, color: 'var(--slate-200)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                  {cmd.command}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </Modal>
  )
}
