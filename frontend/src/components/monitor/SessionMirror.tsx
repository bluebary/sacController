import { useEffect, useRef } from 'react'
import { Terminal } from '@xterm/xterm'
import { FitAddon } from '@xterm/addon-fit'
import '@xterm/xterm/css/xterm.css'

interface Props {
  sessionId: string
}

const WS_BASE = import.meta.env.VITE_WS_BASE_URL ?? ''

export default function SessionMirror({ sessionId }: Props) {
  const containerRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!containerRef.current) return

    const term = new Terminal({ disableStdin: true, theme: { background: '#1a1a1a' } })
    const fitAddon = new FitAddon()
    term.loadAddon(fitAddon)
    term.open(containerRef.current)
    fitAddon.fit()

    const token = localStorage.getItem('access_token') ?? ''
    const ws = new WebSocket(`${WS_BASE}/ws/admin/mirror/${sessionId}?token=${encodeURIComponent(token)}`)
    ws.onmessage = (ev) => {
      term.write(typeof ev.data === 'string' ? ev.data : new Uint8Array(ev.data as ArrayBuffer))
    }
    ws.onerror = () => term.write('\r\n[Mirror connection error]\r\n')
    ws.onclose = () => term.write('\r\n[Session ended]\r\n')

    return () => {
      ws.close()
      term.dispose()
    }
  }, [sessionId])

  return (
    <div
      ref={containerRef}
      style={{ width: '100%', height: 400, background: '#1a1a1a', borderRadius: 4 }}
    />
  )
}
