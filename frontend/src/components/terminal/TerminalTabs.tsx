import { Tabs } from 'antd'
import { useSessionStore, type TerminalSession } from '../../stores/sessionStore'
import XtermTerminal from './XtermTerminal'

export default function TerminalTabs() {
  const { sessions, activeKey, removeSession, setActiveKey } = useSessionStore()

  if (sessions.length === 0) {
    return (
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: 400, color: '#888' }}>
        Select a server to open a terminal session
      </div>
    )
  }

  const items = sessions.map((s: TerminalSession) => ({
    key: s.sessionId,
    label: `${s.serverName} (${s.protocol.toUpperCase()})`,
    children: (
      <div style={{ height: 'calc(100vh - 200px)' }}>
        <XtermTerminal
          sessionId={s.sessionId}
          protocol={s.protocol as 'ssh' | 'telnet'}
          onClose={() => removeSession(s.sessionId)}
        />
      </div>
    ),
    closable: true,
  }))

  return (
    <Tabs
      type="editable-card"
      activeKey={activeKey ?? undefined}
      onChange={setActiveKey}
      onEdit={(key, action) => {
        if (action === 'remove') removeSession(key as string)
      }}
      items={items}
      style={{ height: '100%' }}
    />
  )
}
