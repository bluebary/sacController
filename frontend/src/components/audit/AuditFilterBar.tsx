import { Button, ConfigProvider, DatePicker, Input, Radio, Select, theme } from 'antd'

export interface AuditFilter {
  protocols: string[]
  status: string
  search: string
  dateRange: [string, string] | null
}

interface Props {
  value: AuditFilter
  onChange: (f: AuditFilter) => void
}

export default function AuditFilterBar({ value, onChange }: Props) {
  const reset = () =>
    onChange({ protocols: [], status: 'all', search: '', dateRange: null })

  return (
    <ConfigProvider
      theme={{
        algorithm: theme.darkAlgorithm,
        token: {
          colorBorder: '#334155',
          colorText: '#e2e8f0',
          colorBgContainer: '#1e293b',
        },
      }}
    >
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: 8,
          height: 44,
          background: 'var(--slate-800)',
          border: '1px solid var(--slate-700)',
          borderRadius: 6,
          padding: '0 12px',
        }}
      >
        <DatePicker.RangePicker
          showTime
          size="small"
          onChange={(_, s) =>
            onChange({ ...value, dateRange: s[0] && s[1] ? [s[0], s[1]] : null })
          }
        />
        <Select
          mode="multiple"
          placeholder="Protocol"
          size="small"
          style={{ width: 160 }}
          value={value.protocols}
          onChange={(v) => onChange({ ...value, protocols: v })}
          options={[
            { value: 'ssh', label: 'SSH' },
            { value: 'rdp', label: 'RDP' },
            { value: 'telnet', label: 'Telnet' },
          ]}
        />
        <Input.Search
          placeholder="User or Asset"
          size="small"
          style={{ width: 200 }}
          value={value.search}
          onChange={(e) => onChange({ ...value, search: e.target.value })}
          onSearch={(v) => onChange({ ...value, search: v })}
          allowClear
        />
        <Radio.Group
          size="small"
          value={value.status}
          onChange={(e) => onChange({ ...value, status: e.target.value as string })}
          optionType="button"
          options={[
            { value: 'all', label: 'All' },
            { value: 'active', label: 'Active' },
            { value: 'completed', label: 'Completed' },
            { value: 'terminated', label: 'Terminated' },
          ]}
        />
        <Button type="text" size="small" style={{ marginLeft: 'auto', color: 'var(--slate-400)' }} onClick={reset}>
          Reset
        </Button>
      </div>
    </ConfigProvider>
  )
}
