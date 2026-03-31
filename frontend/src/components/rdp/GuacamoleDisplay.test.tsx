import { describe, expect, it, vi } from 'vitest'
import { render } from '@testing-library/react'
import GuacamoleDisplay from './GuacamoleDisplay'

vi.mock('guacamole-common-js', () => {
  class GuacClient {
    onstatechange: ((state: number) => void) | null = null
    onerror: ((status: object) => void) | null = null
    getDisplay() {
      return {
        getElement: () => document.createElement('canvas'),
        onresize: null,
        scale: (_s: number) => {},
      }
    }
    connect(_data: string) {}
    disconnect() {}
    sendMouseState(_state: object) {}
    sendKeyEvent(_pressed: number, _keysym: number) {}
    sendSize(_w: number, _h: number) {}
  }

  class WebSocketTunnel {
    onstatechange: ((state: number) => void) | null = null
    constructor(_url: string) {}
  }

  class Mouse {
    onEach(_events: string[], _handler: (evt: object) => void) {}
    constructor(_canvas: HTMLCanvasElement) {}
  }

  class Keyboard {
    onkeydown: ((keysym: number) => void) | null = null
    onkeyup: ((keysym: number) => void) | null = null
    constructor(_target: Document | HTMLElement) {}
  }

  return {
    default: {
      Client: GuacClient,
      WebSocketTunnel,
      Mouse,
      Keyboard,
      Tunnel: { State: { CLOSED: 3 } },
      Status: { Code: { SUCCESS: 0 } },
    },
  }
})

describe('GuacamoleDisplay', () => {
  it('mounts without crashing', () => {
    const { container } = render(
      <GuacamoleDisplay sessionId="rdp-001" />
    )
    expect(container).toBeInTheDocument()
  })

  it('renders a wrapper div', () => {
    const { container } = render(
      <GuacamoleDisplay sessionId="rdp-002" />
    )
    expect(container.querySelector('div')).toBeInTheDocument()
  })

  it('accepts onDisconnect prop without crashing', () => {
    const onDisconnect = vi.fn()
    const { container } = render(
      <GuacamoleDisplay sessionId="rdp-003" onDisconnect={onDisconnect} />
    )
    expect(container).toBeInTheDocument()
  })
})
