import { beforeEach, describe, expect, it } from 'vitest'
import { act, renderHook } from '@testing-library/react'
import { useSessionStore } from './sessionStore'

const s1 = { sessionId: 's1', serverId: 'srv1', serverName: 'Server1', protocol: 'ssh' as const }
const s2 = { sessionId: 's2', serverId: 'srv2', serverName: 'Server2', protocol: 'rdp' as const }

beforeEach(() => {
  useSessionStore.setState({ sessions: [], activeKey: null })
})

describe('addSession', () => {
  it('adds session and sets it as active', () => {
    const { result } = renderHook(() => useSessionStore())
    act(() => result.current.addSession(s1))
    expect(result.current.sessions).toHaveLength(1)
    expect(result.current.activeKey).toBe('s1')
  })
})

describe('removeSession', () => {
  it('removes session and falls back to last remaining', () => {
    const { result } = renderHook(() => useSessionStore())
    act(() => { result.current.addSession(s1); result.current.addSession(s2) })
    act(() => result.current.removeSession('s2'))
    expect(result.current.sessions).toHaveLength(1)
    expect(result.current.activeKey).toBe('s1')
  })

  it('sets activeKey to null when last session removed', () => {
    const { result } = renderHook(() => useSessionStore())
    act(() => result.current.addSession(s1))
    act(() => result.current.removeSession('s1'))
    expect(result.current.sessions).toHaveLength(0)
    expect(result.current.activeKey).toBeNull()
  })
})

describe('setActiveKey', () => {
  it('updates activeKey', () => {
    const { result } = renderHook(() => useSessionStore())
    act(() => { result.current.addSession(s1); result.current.addSession(s2) })
    act(() => result.current.setActiveKey('s1'))
    expect(result.current.activeKey).toBe('s1')
  })
})
