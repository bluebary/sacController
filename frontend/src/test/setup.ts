import '@testing-library/jest-dom'
import { afterAll, afterEach, beforeAll } from 'vitest'
import { server } from './server'

// Polyfill localStorage if the environment has a broken implementation
// (e.g. when Node is launched with --localstorage-file without a valid path)
if (typeof localStorage === 'undefined' || typeof localStorage.getItem !== 'function') {
  const _store: Record<string, string> = {}
  Object.defineProperty(global, 'localStorage', {
    value: {
      getItem: (k: string) => _store[k] ?? null,
      setItem: (k: string, v: string) => { _store[k] = v },
      removeItem: (k: string) => { delete _store[k] },
      clear: () => { Object.keys(_store).forEach((k) => delete _store[k]) },
      get length() { return Object.keys(_store).length },
      key: (i: number) => Object.keys(_store)[i] ?? null,
    },
    writable: true,
    configurable: true,
  })
}

// ResizeObserver is not available in jsdom
global.ResizeObserver = class ResizeObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
}

// matchMedia is not available in jsdom
Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: (query: string) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: () => {},
    removeListener: () => {},
    addEventListener: () => {},
    removeEventListener: () => {},
    dispatchEvent: () => false,
  }),
})

beforeAll(() => server.listen({ onUnhandledRequest: 'warn' }))
afterEach(() => server.resetHandlers())
afterAll(() => server.close())
