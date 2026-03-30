import { SafetyOutlined } from '@ant-design/icons'

interface Props {
  status: 'active' | 'completed' | 'terminated'
}

export default function StatusDot({ status }: Props) {
  if (status === 'active') {
    return <span className="status-dot-active" title="Active" />
  }
  if (status === 'terminated') {
    return <SafetyOutlined style={{ color: '#ef4444', fontSize: 14 }} title="Terminated" />
  }
  return <span className="status-dot-completed" title="Completed" />
}
