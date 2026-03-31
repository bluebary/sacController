import { describe, expect, it } from 'vitest'
import { escapeCsvCell, formatDuration, formatTimestamp } from './format'

describe('formatDuration', () => {
  it('returns — for null', () => expect(formatDuration(null)).toBe('—'))
  it('formats seconds only', () => expect(formatDuration(45)).toBe('0m 45s'))
  it('formats minutes and seconds', () => expect(formatDuration(125)).toBe('2m 5s'))
})

describe('formatTimestamp', () => {
  it('converts ISO string to display format', () =>
    expect(formatTimestamp('2026-03-30T12:34:56.789Z')).toBe('2026-03-30 12:34:56'))
  it('handles already short strings', () =>
    expect(formatTimestamp('2026-03-30T08:00:00')).toBe('2026-03-30 08:00:00'))
})

describe('escapeCsvCell', () => {
  it('returns plain value unchanged', () => expect(escapeCsvCell('hello')).toBe('hello'))
  it('wraps value with comma in quotes', () => expect(escapeCsvCell('a,b')).toBe('"a,b"'))
  it('wraps value with newline in quotes', () => expect(escapeCsvCell('a\nb')).toBe('"a\nb"'))
  it('escapes internal double quotes', () => expect(escapeCsvCell('say "hi"')).toBe('"say ""hi"""'))
  it('prefixes formula injection with single quote', () => {
    expect(escapeCsvCell('=SUM(A1)')).toBe("'=SUM(A1)")
    expect(escapeCsvCell('+cmd')).toBe("'+cmd")
    expect(escapeCsvCell('-5')).toBe("'-5")
    expect(escapeCsvCell('@user')).toBe("'@user")
  })
})
