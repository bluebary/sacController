import { message } from '../utils/message'
import { useState } from 'react'
import { Alert, Breadcrumb, Button, Card, Progress, Select, Space, Table, Tabs, Tag, Typography, Upload } from 'antd'
import { DownloadOutlined, FolderOutlined, FileOutlined, UploadOutlined } from '@ant-design/icons'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { listFiles, uploadFile, downloadFileUrl, listTransferLogs, type FileEntry, type TransferLog } from '../api/sftp'
import { listServers } from '../api/servers'
import type { ColumnsType } from 'antd/es/table'

const PAGE_SIZE = 100

export default function FileBrowserPage() {
  const qc = useQueryClient()
  const [serverId, setServerId] = useState<string | null>(null)
  const [path, setPath] = useState('/')
  const [uploadProgress, setUploadProgress] = useState<number | null>(null)
  const [activeTab, setActiveTab] = useState('browser')

  const { data: serversData } = useQuery({
    queryKey: ['servers'],
    queryFn: () => listServers(),
  })

  const { data: filesData, isLoading, error } = useQuery({
    queryKey: ['sftp-files', serverId, path],
    queryFn: () => listFiles(serverId!, path),
    enabled: !!serverId,
  })

  const { data: logsData, isLoading: logsLoading } = useQuery({
    queryKey: ['sftp-logs', serverId],
    queryFn: () => listTransferLogs(serverId!),
    enabled: !!serverId && activeTab === 'logs',
  })

  const uploadMut = useMutation({
    mutationFn: ({ file }: { file: File }) => {
      const remotePath = path.replace(/\/$/, '') + '/' + file.name
      return uploadFile(serverId!, remotePath, file, setUploadProgress)
    },
    onSuccess: () => {
      message.success('Upload complete')
      setUploadProgress(null)
      qc.invalidateQueries({ queryKey: ['sftp-files', serverId, path] })
    },
    onError: () => { message.error('Upload failed'); setUploadProgress(null) },
  })

  const pathParts = path.split('/').filter(Boolean)
  const breadcrumbs = [
    { title: <Button type="link" size="small" onClick={() => setPath('/')}>/</Button> },
    ...pathParts.map((part, i) => ({
      title: (
        <Button
          type="link"
          size="small"
          onClick={() => setPath('/' + pathParts.slice(0, i + 1).join('/'))}
        >
          {part}
        </Button>
      ),
    })),
  ]

  const fileColumns: ColumnsType<FileEntry> = [
    {
      title: 'Name',
      dataIndex: 'filename',
      key: 'filename',
      render: (name: string, record) => {
        const isDir = record.permissions !== null && (record.permissions & 0o040000) !== 0
        return (
          <Space>
            {isDir ? <FolderOutlined style={{ color: '#faad14' }} /> : <FileOutlined />}
            {isDir ? (
              <Button
                type="link"
                size="small"
                style={{ padding: 0 }}
                onClick={() => setPath(path.replace(/\/$/, '') + '/' + name)}
              >
                {name}
              </Button>
            ) : name}
          </Space>
        )
      },
    },
    {
      title: 'Size',
      dataIndex: 'size',
      key: 'size',
      width: 100,
      render: (v: number | null, r) => {
        const isDir = r.permissions !== null && (r.permissions & 0o040000) !== 0
        return isDir || v === null ? '—' : `${(v / 1024).toFixed(1)} KB`
      },
    },
    {
      title: 'Modified',
      dataIndex: 'mtime',
      key: 'mtime',
      width: 160,
      render: (v: number | null) => v ? new Date(v * 1000).toISOString().slice(0, 19) : '—',
    },
    {
      title: 'Permissions',
      dataIndex: 'permissions',
      key: 'permissions',
      width: 110,
      render: (v: number | null) => v ? `0${(v & 0o777).toString(8)}` : '—',
    },
    {
      title: 'Actions',
      key: 'actions',
      width: 80,
      render: (_, record) => {
        const isDir = record.permissions !== null && (record.permissions & 0o040000) !== 0
        return !isDir && serverId ? (
          <Button
            icon={<DownloadOutlined />}
            size="small"
            href={downloadFileUrl(serverId, path.replace(/\/$/, '') + '/' + record.filename)}
            target="_blank"
          />
        ) : null
      },
    },
  ]

  const logColumns: ColumnsType<TransferLog> = [
    { title: 'Direction', dataIndex: 'direction', key: 'direction', width: 90, render: (v: string) => <Tag color={v === 'upload' ? 'blue' : 'green'}>{v}</Tag> },
    { title: 'Path', dataIndex: 'remote_path', key: 'remote_path', ellipsis: true },
    { title: 'Size', dataIndex: 'file_size', key: 'file_size', width: 100, render: (v: number) => `${(v / 1024).toFixed(1)} KB` },
    { title: 'Time', dataIndex: 'timestamp', key: 'timestamp', width: 160, render: (v: string) => v.slice(0, 19) },
  ]

  return (
    <div>
      <Typography.Title level={2}>File Browser</Typography.Title>
      <Card>
        <Space style={{ marginBottom: 16 }}>
          <Select
            placeholder="Select server"
            style={{ width: 280 }}
            options={serversData?.data.items.map((s) => ({ value: s.id, label: `${s.hostname} (${s.ip_address})` })) ?? []}
            onChange={(v) => { setServerId(v); setPath('/') }}
          />
        </Space>

        <Tabs
          activeKey={activeTab}
          onChange={setActiveTab}
          items={[
            {
              key: 'browser',
              label: 'Files',
              children: serverId ? (
                <>
                  <Breadcrumb items={breadcrumbs} style={{ marginBottom: 8 }} />
                  <Upload.Dragger
                    showUploadList={false}
                    multiple={false}
                    customRequest={({ file }) => uploadMut.mutate({ file: file as File })}
                    style={{ marginBottom: 8 }}
                  >
                    <p><UploadOutlined /> Drop files here or click to upload</p>
                  </Upload.Dragger>
                  {uploadProgress !== null && (
                    <Progress percent={uploadProgress} style={{ marginBottom: 8 }} />
                  )}
                  {error && <Alert type="error" message="Failed to list files" style={{ marginBottom: 8 }} />}
                  <Table
                    dataSource={filesData?.data ?? []}
                    columns={fileColumns}
                    rowKey="filename"
                    loading={isLoading}
                    size="small"
                    pagination={{ pageSize: PAGE_SIZE, hideOnSinglePage: true }}
                  />
                </>
              ) : (
                <Alert type="info" message="Select a server to browse files" />
              ),
            },
            {
              key: 'logs',
              label: 'Transfer Logs',
              children: serverId ? (
                <Table
                  dataSource={logsData?.data ?? []}
                  columns={logColumns}
                  rowKey="id"
                  loading={logsLoading}
                  size="small"
                  pagination={{ pageSize: 50 }}
                />
              ) : (
                <Alert type="info" message="Select a server to view transfer logs" />
              ),
            },
          ]}
        />
      </Card>
    </div>
  )
}
