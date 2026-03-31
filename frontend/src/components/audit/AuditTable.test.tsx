import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import AuditTable from './AuditTable'
import type { SessionAuditEntry } from '../../api/logs'

const mockEntry: SessionAuditEntry = {
  session_id: 'abc12345-0000-0000-0000-000000000000',
  status: 'active',
  protocol: 'ssh',
  user_id: 'user-001',
  user_name: 'alice',
  server_id: 'srv-001',
  server_host: '10.0.0.1',
  ip_address: '192.168.1.1',
  started_at: '2026-03-30T10:00:00',
  ended_at: null,
  duration_seconds: null,
  raw_access_log: {
    id: 'abc12345-0000-0000-0000-000000000000',
    user_id: 'user-001',
    server_id: 'srv-001',
    action: 'session_start',
    result: 'active',
    detail: 'ssh session',
    ip_address: '192.168.1.1',
    timestamp: '2026-03-30T10:00:00',
  },
}

describe('AuditTable', () => {
  const baseProps = {
    data: [mockEntry],
    total: 1,
    loading: false,
    page: 1,
    pageSize: 20,
    onPageChange: vi.fn(),
    onRowClick: vi.fn(),
    onPlay: vi.fn(),
    onCommandLog: vi.fn(),
  }

  it('renders session ID (truncated)', () => {
    render(<AuditTable {...baseProps} />)
    expect(screen.getByText('abc12345…')).toBeInTheDocument()
  })

  it('renders user name', () => {
    render(<AuditTable {...baseProps} />)
    expect(screen.getByText('alice')).toBeInTheDocument()
  })

  it('renders target host', () => {
    render(<AuditTable {...baseProps} />)
    expect(screen.getByText('10.0.0.1')).toBeInTheDocument()
  })

  it('renders SSH protocol tag', () => {
    render(<AuditTable {...baseProps} />)
    expect(screen.getByText('SSH')).toBeInTheDocument()
  })

  it('calls onRowClick when row clicked', async () => {
    const onRowClick = vi.fn()
    render(<AuditTable {...baseProps} onRowClick={onRowClick} />)
    await userEvent.click(screen.getByText('alice'))
    expect(onRowClick).toHaveBeenCalledWith(mockEntry)
  })

  it('shows loading state', () => {
    const { container } = render(<AuditTable {...baseProps} loading={true} />)
    expect(container.querySelector('.ant-spin')).toBeInTheDocument()
  })

  it('shows empty table when no data', () => {
    render(<AuditTable {...baseProps} data={[]} total={0} />)
    expect(screen.getAllByText(/no data/i).length).toBeGreaterThan(0)
  })
})
