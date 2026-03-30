export function formatDuration(seconds: number | null): string {
  if (seconds === null) return '—'
  const m = Math.floor(seconds / 60)
  const s = seconds % 60
  return `${m}m ${s}s`
}

export function formatTimestamp(ts: string): string {
  return ts.slice(0, 19).replace('T', ' ')
}

export function escapeCsvCell(value: string): string {
  const sanitized = /^[=+\-@]/.test(value) ? `'${value}` : value
  if (sanitized.includes('"') || sanitized.includes(',') || sanitized.includes('\n')) {
    return `"${sanitized.replace(/"/g, '""')}"`
  }
  return sanitized
}
