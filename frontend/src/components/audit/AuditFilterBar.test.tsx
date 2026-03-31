import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import AuditFilterBar, { type AuditFilter } from './AuditFilterBar'

const defaultFilter: AuditFilter = {
  protocols: [],
  status: 'all',
  search: '',
  dateRange: null,
}

describe('AuditFilterBar', () => {
  it('renders filter controls', () => {
    render(<AuditFilterBar value={defaultFilter} onChange={vi.fn()} />)
    expect(screen.getByPlaceholderText('User or Asset')).toBeInTheDocument()
    expect(screen.getByText('All')).toBeInTheDocument()
    expect(screen.getByText('Reset')).toBeInTheDocument()
  })

  it('calls onChange with reset filter on Reset click', async () => {
    const onChange = vi.fn()
    render(<AuditFilterBar value={{ ...defaultFilter, search: 'foo' }} onChange={onChange} />)
    await userEvent.click(screen.getByText('Reset'))
    expect(onChange).toHaveBeenCalledWith({
      protocols: [],
      status: 'all',
      search: '',
      dateRange: null,
    })
  })

  it('calls onChange with updated search value', async () => {
    const onChange = vi.fn()
    render(<AuditFilterBar value={defaultFilter} onChange={onChange} />)
    const input = screen.getByPlaceholderText('User or Asset')
    await userEvent.type(input, 'a')
    expect(onChange).toHaveBeenCalledWith(expect.objectContaining({ search: 'a' }))
  })
})
