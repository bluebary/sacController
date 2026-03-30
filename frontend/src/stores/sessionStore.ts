import { create } from 'zustand'

export interface TerminalSession {
  sessionId: string
  serverId: string
  serverName: string
  protocol: 'ssh' | 'telnet' | 'rdp'
}

interface SessionState {
  sessions: TerminalSession[]
  activeKey: string | null
  addSession: (session: TerminalSession) => void
  removeSession: (sessionId: string) => void
  setActiveKey: (key: string) => void
}

export const useSessionStore = create<SessionState>((set) => ({
  sessions: [],
  activeKey: null,

  addSession: (session) =>
    set((state) => ({
      sessions: [...state.sessions, session],
      activeKey: session.sessionId,
    })),

  removeSession: (sessionId) =>
    set((state) => {
      const remaining = state.sessions.filter((s) => s.sessionId !== sessionId)
      return {
        sessions: remaining,
        activeKey: remaining.length > 0 ? remaining[remaining.length - 1].sessionId : null,
      }
    }),

  setActiveKey: (key) => set({ activeKey: key }),
}))
