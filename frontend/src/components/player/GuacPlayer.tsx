import { useEffect, useRef, useState } from 'react'
import { Button, Space, Slider, Alert } from 'antd'
import { PauseOutlined, PlayCircleOutlined } from '@ant-design/icons'
import Guacamole from 'guacamole-common-js'

interface Props {
  url: string
}

export default function GuacPlayer({ url }: Props) {
  const containerRef = useRef<HTMLDivElement>(null)
  const recordingRef = useRef<Guacamole.SessionRecording | null>(null)
  const [playing, setPlaying] = useState(false)
  const [progress, setProgress] = useState(0)
  const [duration, setDuration] = useState(0)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!containerRef.current) return

    const token = localStorage.getItem('access_token') ?? ''
    const tunnel = new Guacamole.StaticHTTPTunnel(url, false, {
      Authorization: `Bearer ${token}`,
    })
    const recording = new Guacamole.SessionRecording(tunnel)
    recordingRef.current = recording

    const display = recording.getDisplay()
    const canvas = display.getElement()
    containerRef.current.appendChild(canvas)

    recording.onprogress = (millis: number) => {
      setProgress(millis / 1000)
    }

    recording.onplay = () => setPlaying(true)
    recording.onpause = () => setPlaying(false)

    recording.connect('')

    recording.onloaded = () => {
      setDuration(recording.getDuration() / 1000)
    }

    tunnel.onerror = () => setError('Failed to load recording')

    return () => {
      recording.disconnect()
    }
  }, [url])

  const togglePlay = () => {
    const rec = recordingRef.current
    if (!rec) return
    if (playing) {
      rec.pause()
    } else {
      rec.play()
    }
  }

  const seek = (secs: number) => {
    recordingRef.current?.seek(secs * 1000)
    setProgress(secs)
  }

  if (error) return <Alert type="error" message={error} />

  return (
    <div>
      <div
        ref={containerRef}
        style={{ background: '#000', width: '100%', height: 360, overflow: 'hidden', borderRadius: 4 }}
      />
      <Space style={{ marginTop: 8, width: '100%' }} align="center">
        <Button icon={playing ? <PauseOutlined /> : <PlayCircleOutlined />} onClick={togglePlay} />
        <Slider
          min={0}
          max={duration}
          step={0.1}
          value={progress}
          style={{ flex: 1, minWidth: 200 }}
          tooltip={{ formatter: (v) => `${(v ?? 0).toFixed(1)}s` }}
          onChange={seek}
        />
      </Space>
    </div>
  )
}
