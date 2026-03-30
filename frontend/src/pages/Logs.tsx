import { useState } from 'react'
import { Button, ConfigProvider, Typography, theme } from 'antd'
import { DownloadOutlined } from '@ant-design/icons'
import { useQuery } from '@tanstack/react-query'
import '../styles/audit.css'
import AuditFilterBar, { type AuditFilter } from '../components/audit/AuditFilterBar'
import AuditTable from '../components/audit/AuditTable'
import SessionQuickViewDrawer from '../components/audit/SessionQuickViewDrawer'
import SessionPlaybackModal from '../components/audit/SessionPlaybackModal'
import { listSessionAudit, type SessionAuditEntry } from '../api/logs'
import { escapeCsvCell } from '../utils/format'

const PAGE_SIZE = 20

const defaultFilter: AuditFilter = {
  protocols: [],
  status: 'all',
  search: '',
  dateRange: null,
}

function filterToParams(f: AuditFilter) {
  return {
    protocols: f.protocols.length ? f.protocols : undefined,
    status: f.status !== 'all' ? f.status : undefined,
    search: f.search || undefined,
    date_from: f.dateRange?.[0] ?? undefined,
    date_to: f.dateRange?.[1] ?? undefined,
  }
}

export default function SessionAuditPage() {
  const [filter, setFilter] = useState<AuditFilter>(defaultFilter)
  const [page, setPage] = useState(1)
  const [quickView, setQuickView] = useState<{ open: boolean; entry?: SessionAuditEntry }>({ open: false })
  const [playback, setPlayback] = useState<{ open: boolean; entry?: SessionAuditEntry }>({ open: false })

  const { data, isLoading } = useQuery({
    queryKey: ['sessionAudit', filter, page],
    queryFn: () => listSessionAudit({ ...filterToParams(filter), offset: (page - 1) * PAGE_SIZE, limit: PAGE_SIZE }),
  })

  function handleExport() {
    const rows = data?.items ?? []
    const csv = [
      ['Session ID', 'Status', 'Protocol', 'User', 'Target', 'Start Time', 'Duration'],
      ...rows.map(r => [
        r.session_id,
        r.status,
        r.protocol,
        r.user_id ?? '',
        r.server_host ?? r.ip_address ?? '',
        r.started_at,
        r.duration_seconds?.toString() ?? '',
      ]),
    ].map(row => row.map(escapeCsvCell).join(',')).join('\n')
    const blob = new Blob([csv], { type: 'text/csv' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'session_audit.csv'
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <ConfigProvider
      theme={{
        algorithm: theme.darkAlgorithm,
        token: {
          colorBgContainer: '#0f172a',
          colorBgElevated: '#1e293b',
          colorBorder: '#334155',
          colorText: '#e2e8f0',
          colorTextSecondary: '#94a3b8',
          fontFamily: "'Pretendard', system-ui, sans-serif",
        },
        components: {
          Table: {
            headerBg: '#020617',
            rowHoverBg: 'rgba(37,99,235,0.05)',
            borderColor: '#1e293b',
          },
          Drawer: {
            colorBgElevated: '#0f172a',
          },
          Modal: {
            contentBg: '#020617',
            headerBg: '#020617',
          },
        },
      }}
    >
      <div style={{ background: 'var(--slate-950)', minHeight: '100vh', padding: 16 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 12 }}>
          <Typography.Title level={4} style={{ color: '#fff', margin: 0 }}>
            Session Audit Trails
          </Typography.Title>
          <Button icon={<DownloadOutlined />} size="small" onClick={handleExport}>
            Export
          </Button>
        </div>

        <AuditFilterBar value={filter} onChange={f => { setFilter(f); setPage(1) }} />

        <div style={{ marginTop: 12 }}>
          <AuditTable
            data={data?.items ?? []}
            total={data?.total ?? 0}
            loading={isLoading}
            page={page}
            pageSize={PAGE_SIZE}
            onPageChange={setPage}
            onRowClick={entry => setQuickView({ open: true, entry })}
            onPlay={entry => setPlayback({ open: true, entry })}
            onCommandLog={entry => setQuickView({ open: true, entry })}
          />
        </div>

        <SessionQuickViewDrawer
          entry={quickView.entry ?? null}
          open={quickView.open}
          onClose={() => setQuickView({ open: false })}
          onPlay={() => {
            setPlayback({ open: true, entry: quickView.entry })
            setQuickView({ open: false })
          }}
        />

        <SessionPlaybackModal
          entry={playback.entry ?? null}
          open={playback.open}
          onClose={() => setPlayback({ open: false })}
        />
      </div>
    </ConfigProvider>
  )
}
