import { describe, expect, it } from 'vitest'
import { screen } from '@testing-library/react'
import { renderWithProviders } from '../test/utils'
import SessionAuditPage from './Logs'

describe('Logs page', () => {
  it('renders without crashing', () => {
    renderWithProviders(<SessionAuditPage />)
    expect(document.body).toBeInTheDocument()
  })

  it('renders filter bar search input', () => {
    renderWithProviders(<SessionAuditPage />)
    expect(screen.getByPlaceholderText('User or Asset')).toBeInTheDocument()
  })

  it('renders export button', () => {
    renderWithProviders(<SessionAuditPage />)
    expect(screen.getByRole('button', { name: /export/i })).toBeInTheDocument()
  })

  it('renders page title', () => {
    renderWithProviders(<SessionAuditPage />)
    expect(screen.getByText('Session Audit Trails')).toBeInTheDocument()
  })
})
