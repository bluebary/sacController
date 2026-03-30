import { useEffect, useRef } from 'react'
import Guacamole from 'guacamole-common-js'

interface Props {
  sessionId: string
  onDisconnect?: () => void
}

const WS_BASE = import.meta.env.VITE_WS_BASE_URL ?? ''

export default function GuacamoleDisplay({ sessionId, onDisconnect }: Props) {
  const containerRef = useRef<HTMLDivElement>(null)
  const clientRef = useRef<Guacamole.Client | null>(null)

  useEffect(() => {
    if (!containerRef.current) return

    const token = localStorage.getItem('access_token') ?? ''
    const wsUrl = `${WS_BASE}/ws/rdp/${sessionId}?token=${encodeURIComponent(token)}`
    const tunnel = new Guacamole.WebSocketTunnel(wsUrl)
    const client = new Guacamole.Client(tunnel)
    clientRef.current = client

    const display = client.getDisplay()
    const canvas = display.getElement()
    containerRef.current.appendChild(canvas)

    const mouse = new Guacamole.Mouse(canvas)
    mouse.onEach(['mousedown', 'mouseup', 'mousemove'], (evt: Guacamole.Mouse.Event) => {
      client.sendMouseState(evt.state)
    })

    const keyboard = new Guacamole.Keyboard(document)
    keyboard.onkeydown = (keysym: number) => client.sendKeyEvent(1, keysym)
    keyboard.onkeyup = (keysym: number) => client.sendKeyEvent(0, keysym)

    client.onerror = () => onDisconnect?.()
    tunnel.onstatechange = (state: number) => {
      if (state === Guacamole.Tunnel.State.CLOSED) onDisconnect?.()
    }

    const { width, height } = containerRef.current.getBoundingClientRect()
    client.connect(`width=${Math.floor(width)}&height=${Math.floor(height)}`)

    const handleResize = () => {
      if (containerRef.current) {
        const { width: w, height: h } = containerRef.current.getBoundingClientRect()
        client.sendSize(Math.floor(w), Math.floor(h))
      }
    }
    window.addEventListener('resize', handleResize)

    return () => {
      window.removeEventListener('resize', handleResize)
      keyboard.onkeydown = null
      keyboard.onkeyup = null
      client.disconnect()
    }
  }, [sessionId, onDisconnect])

  return (
    <div
      ref={containerRef}
      style={{ width: '100%', height: '100%', overflow: 'hidden', background: '#000', cursor: 'none' }}
    />
  )
}
