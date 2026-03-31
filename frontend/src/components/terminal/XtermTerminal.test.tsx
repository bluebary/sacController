import { describe, expect, it, vi } from 'vitest'
import { render } from '@testing-library/react'
import XtermTerminal from './XtermTerminal'

vi.mock('@xterm/xterm', () => {
  class Terminal {
    cols = 80
    rows = 24
    loadAddon(_addon: object) {}
    open(_container: HTMLElement) {}
    write(_data: string | Uint8Array) {}
    onData(_handler: (data: string) => void) {}
    onResize(_handler: (size: { cols: number; rows: number }) => void) {}
    dispose() {}
  }
  return { Terminal }
})

vi.mock('@xterm/addon-fit', () => {
  class FitAddon {
    fit() {}
    proposeDimensions() { return { cols: 80, rows: 24 } }
  }
  return { FitAddon }
})

vi.mock('@xterm/addon-web-links', () => {
  class WebLinksAddon {}
  return { WebLinksAddon }
})

vi.mock('@xterm/xterm/css/xterm.css', () => ({}))

const mockWsSend = vi.fn()
const mockWsClose = vi.fn()
class MockWebSocket {
  static CONNECTING = 0
  static OPEN = 1
  static CLOSING = 2
  static CLOSED = 3
  readyState = MockWebSocket.OPEN
  binaryType = 'blob'
  onopen: (() => void) | null = null
  onmessage: ((e: MessageEvent) => void) | null = null
  onerror: ((e: Event) => void) | null = null
  onclose: (() => void) | null = null
  send = mockWsSend
  close = mockWsClose
  constructor(_url: string) {
    setTimeout(() => this.onopen?.(), 0)
  }
}
vi.stubGlobal('WebSocket', MockWebSocket)

describe('XtermTerminal', () => {
  it('mounts without crashing', () => {
    const { container } = render(
      <XtermTerminal sessionId="sess-001" protocol="ssh" />
    )
    expect(container).toBeInTheDocument()
  })

  it('renders a container div', () => {
    const { container } = render(
      <XtermTerminal sessionId="sess-002" protocol="telnet" />
    )
    expect(container.querySelector('div')).toBeInTheDocument()
  })

  it('accepts onClose prop without crashing', () => {
    const onClose = vi.fn()
    const { container } = render(
      <XtermTerminal sessionId="sess-003" protocol="ssh" onClose={onClose} />
    )
    expect(container).toBeInTheDocument()
  })
})
