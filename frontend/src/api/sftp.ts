import client from './client'

export interface FileEntry {
  filename: string
  size: number | null
  mtime: number | null
  permissions: number | null
}

export interface TransferLog {
  id: string
  direction: 'upload' | 'download'
  remote_path: string
  file_size: number
  timestamp: string
}

export const listFiles = (serverId: string, path: string) =>
  client.get<FileEntry[]>(`/api/sftp/${serverId}/ls`, { params: { path } })

export const uploadFile = (serverId: string, remotePath: string, file: File, onProgress?: (pct: number) => void) => {
  const form = new FormData()
  form.append('file', file)
  return client.post(`/api/sftp/${serverId}/upload`, form, {
    params: { remote_path: remotePath },
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: onProgress
      ? (e) => { if (e.total) onProgress(Math.round((e.loaded / e.total) * 100)) }
      : undefined,
  })
}

export const downloadFileUrl = (serverId: string, path: string) => {
  const base = client.defaults.baseURL ?? ''
  return `${base}/api/sftp/${serverId}/download?path=${encodeURIComponent(path)}`
}

export const listTransferLogs = (serverId: string) =>
  client.get<TransferLog[]>(`/api/sftp/${serverId}/logs`)
