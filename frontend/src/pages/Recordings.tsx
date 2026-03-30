import { useState } from 'react'
import { Button, Card, Input, Modal, Space, Table, Typography } from 'antd'
import { PlayCircleOutlined } from '@ant-design/icons'
import { useQuery } from '@tanstack/react-query'
import { listRecordings, streamRecordingUrl, type Recording } from '../api/recordings'
import type { ColumnsType } from 'antd/es/table'
import AsciiPlayer from '../components/player/AsciiPlayer'
import GuacPlayer from '../components/player/GuacPlayer'

const PAGE_SIZE = 50

export default function RecordingsPage() {
  const [sessionFilter, setSessionFilter] = useState('')
  const [page, setPage] = useState(1)
  const [playModal, setPlayModal] = useState<{ open: boolean; recording?: Recording }>({ open: false })

  const { data, isLoading } = useQuery({
    queryKey: ['recordings', sessionFilter, page],
    queryFn: () =>
      listRecordings({
        session_id: sessionFilter || undefined,
        offset: (page - 1) * PAGE_SIZE,
        limit: PAGE_SIZE,
      }),
  })

  const isAsciicast = (rec: Recording) => rec.file_path.endsWith('.cast') || rec.file_path.endsWith('.json')

  const columns: ColumnsType<Recording> = [
    { title: 'Session ID', dataIndex: 'session_id', key: 'session_id', ellipsis: true },
    {
      title: 'Size',
      dataIndex: 'file_size',
      key: 'file_size',
      width: 100,
      render: (v: number) => `${(v / 1024).toFixed(1)} KB`,
    },
    {
      title: 'Recorded At',
      dataIndex: 'recorded_at',
      key: 'recorded_at',
      width: 170,
      render: (v: string) => v.slice(0, 19),
    },
    {
      title: 'Actions',
      key: 'actions',
      width: 80,
      render: (_, record) => (
        <Button
          icon={<PlayCircleOutlined />}
          size="small"
          onClick={() => setPlayModal({ open: true, recording: record })}
        >
          Play
        </Button>
      ),
    },
  ]

  return (
    <div>
      <Typography.Title level={2}>Recordings</Typography.Title>
      <Card>
        <Space style={{ marginBottom: 16 }}>
          <Input.Search
            placeholder="Filter by session ID"
            allowClear
            style={{ width: 300 }}
            onSearch={(v) => { setSessionFilter(v); setPage(1) }}
          />
        </Space>
        <Table
          dataSource={data?.data.items ?? []}
          columns={columns}
          rowKey="id"
          loading={isLoading}
          size="small"
          pagination={{
            total: data?.data.total,
            pageSize: PAGE_SIZE,
            current: page,
            onChange: setPage,
          }}
        />
      </Card>

      <Modal
        title={`Replay: ${playModal.recording?.session_id ?? ''}`}
        open={playModal.open}
        onCancel={() => setPlayModal({ open: false })}
        footer={null}
        width={800}
        destroyOnClose
      >
        {playModal.recording && (
          isAsciicast(playModal.recording) ? (
            <AsciiPlayer url={streamRecordingUrl(playModal.recording.id)} />
          ) : (
            <GuacPlayer url={streamRecordingUrl(playModal.recording.id)} />
          )
        )}
      </Modal>
    </div>
  )
}
