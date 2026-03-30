import { useState } from 'react'
import { Card, DatePicker, Input, Select, Space, Table, Tabs, Typography } from 'antd'
import { useQuery } from '@tanstack/react-query'
import { listAccessLogs, listCommandLogs, type AccessLog, type CommandLog } from '../api/logs'
import type { ColumnsType } from 'antd/es/table'
import type { Dayjs } from 'dayjs'

const { RangePicker } = DatePicker

interface AccessFilter {
  action?: string
  result?: string
  keyword?: string
  dateRange?: [Dayjs, Dayjs] | null
  page: number
}

interface CommandFilter {
  keyword?: string
  dateRange?: [Dayjs, Dayjs] | null
  page: number
}

const PAGE_SIZE = 50

export default function LogsPage() {
  const [activeTab, setActiveTab] = useState('access')
  const [accessFilter, setAccessFilter] = useState<AccessFilter>({ page: 1 })
  const [commandFilter, setCommandFilter] = useState<CommandFilter>({ page: 1 })

  const { data: accessData, isLoading: accessLoading } = useQuery({
    queryKey: ['access-logs', accessFilter],
    queryFn: () => listAccessLogs({
      action: accessFilter.action,
      result: accessFilter.result,
      date_from: accessFilter.dateRange?.[0].toISOString(),
      date_to: accessFilter.dateRange?.[1].toISOString(),
      offset: (accessFilter.page - 1) * PAGE_SIZE,
      limit: PAGE_SIZE,
    }),
    enabled: activeTab === 'access',
  })

  const { data: commandData, isLoading: commandLoading } = useQuery({
    queryKey: ['command-logs', commandFilter],
    queryFn: () => listCommandLogs({
      keyword: commandFilter.keyword,
      date_from: commandFilter.dateRange?.[0].toISOString(),
      date_to: commandFilter.dateRange?.[1].toISOString(),
      offset: (commandFilter.page - 1) * PAGE_SIZE,
      limit: PAGE_SIZE,
    }),
    enabled: activeTab === 'command',
  })

  const accessColumns: ColumnsType<AccessLog> = [
    { title: 'Time', dataIndex: 'timestamp', key: 'timestamp', width: 160, render: (v: string) => v.slice(0, 19) },
    { title: 'Action', dataIndex: 'action', key: 'action', width: 120 },
    {
      title: 'Result', dataIndex: 'result', key: 'result', width: 100,
      render: (v: string) => <span style={{ color: v === 'success' ? '#52c41a' : '#ff4d4f' }}>{v}</span>,
    },
    { title: 'Detail', dataIndex: 'detail', key: 'detail', ellipsis: true },
    { title: 'IP', dataIndex: 'ip_address', key: 'ip_address', width: 140 },
  ]

  const commandColumns: ColumnsType<CommandLog> = [
    { title: 'Time', dataIndex: 'timestamp', key: 'timestamp', width: 160, render: (v: string) => v.slice(0, 19) },
    { title: 'Session', dataIndex: 'session_id', key: 'session_id', width: 200, ellipsis: true },
    { title: 'Command', dataIndex: 'command', key: 'command', ellipsis: true },
  ]

  return (
    <div>
      <Typography.Title level={2}>Logs</Typography.Title>
      <Card>
        <Tabs
          activeKey={activeTab}
          onChange={setActiveTab}
          items={[
            {
              key: 'access',
              label: 'Access Logs',
              children: (
                <>
                  <Space style={{ marginBottom: 12 }}>
                    <Select
                      placeholder="Action"
                      allowClear
                      style={{ width: 140 }}
                      onChange={(v) => setAccessFilter((f) => ({ ...f, action: v, page: 1 }))}
                      options={['login', 'logout', 'session_start', 'session_end'].map((a) => ({ value: a }))}
                    />
                    <Select
                      placeholder="Result"
                      allowClear
                      style={{ width: 120 }}
                      onChange={(v) => setAccessFilter((f) => ({ ...f, result: v, page: 1 }))}
                      options={['success', 'failure'].map((r) => ({ value: r }))}
                    />
                    <RangePicker showTime onChange={(v) => setAccessFilter((f) => ({ ...f, dateRange: v as [Dayjs, Dayjs] | null, page: 1 }))} />
                  </Space>
                  <Table
                    dataSource={accessData?.data.items ?? []}
                    columns={accessColumns}
                    rowKey="id"
                    loading={accessLoading}
                    size="small"
                    pagination={{
                      total: accessData?.data.total,
                      pageSize: PAGE_SIZE,
                      current: accessFilter.page,
                      onChange: (page) => setAccessFilter((f) => ({ ...f, page })),
                    }}
                  />
                </>
              ),
            },
            {
              key: 'command',
              label: 'Command Logs',
              children: (
                <>
                  <Space style={{ marginBottom: 12 }}>
                    <Input.Search
                      placeholder="Search command"
                      allowClear
                      style={{ width: 240 }}
                      onSearch={(v) => setCommandFilter((f) => ({ ...f, keyword: v || undefined, page: 1 }))}
                    />
                    <RangePicker showTime onChange={(v) => setCommandFilter((f) => ({ ...f, dateRange: v as [Dayjs, Dayjs] | null, page: 1 }))} />
                  </Space>
                  <Table
                    dataSource={commandData?.data.items ?? []}
                    columns={commandColumns}
                    rowKey="id"
                    loading={commandLoading}
                    size="small"
                    pagination={{
                      total: commandData?.data.total,
                      pageSize: PAGE_SIZE,
                      current: commandFilter.page,
                      onChange: (page) => setCommandFilter((f) => ({ ...f, page })),
                    }}
                  />
                </>
              ),
            },
          ]}
        />
      </Card>
    </div>
  )
}
