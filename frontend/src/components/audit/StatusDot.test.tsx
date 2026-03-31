import { describe, expect, it } from 'vitest'
import { render } from '@testing-library/react'
import StatusDot from './StatusDot'

describe('StatusDot', () => {
  it('renders active dot with title', () => {
    const { container } = render(<StatusDot status="active" />)
    const dot = container.querySelector('.status-dot-active')
    expect(dot).toBeInTheDocument()
    expect(dot).toHaveAttribute('title', 'Active')
  })

  it('renders completed dot', () => {
    const { container } = render(<StatusDot status="completed" />)
    expect(container.querySelector('.status-dot-completed')).toBeInTheDocument()
  })

  it('renders terminated shield icon', () => {
    render(<StatusDot status="terminated" />)
    const icon = document.querySelector('[aria-label="safety"]') ?? document.querySelector('span[role="img"]')
    expect(icon).toBeInTheDocument()
  })
})
