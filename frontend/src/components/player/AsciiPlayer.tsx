import { useEffect, useRef, useState } from 'react'
import { Button, Slider, Space } from 'antd'
import { PauseOutlined, PlayCircleOutlined } from '@ant-design/icons'

interface AsciiEvent {
  time: number
  type: string
  data: string
}

interface AsciicastV2 {
  version: number
  width: number
  height: number
  timestamp?: number
  events: AsciiEvent[]
}

interface Props {
  url: string
  onSeek?: (time: number) => void
  externalSeek?: number
}

export default function AsciiPlayer({ url, externalSeek }: Props) {
  const termRef = useRef<HTMLDivElement>(null)
  const [cast, setCast] = useState<AsciicastV2 | null>(null)
  const [playing, setPlaying] = useState(false)
  const [speed, setSpeed] = useState(1)
  const [progress, setProgress] = useState(0)
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const indexRef = useRef(0)
  const startTimeRef = useRef(0)
  const playingRef = useRef(false)
  const prevExternalSeek = useRef<number | undefined>(undefined)

  useEffect(() => {
    const token = localStorage.getItem('access_token') ?? ''
    fetch(url, { headers: { Authorization: `Bearer ${token}` } })
      .then((r) => r.text())
      .then((text) => {
        const lines = text.trim().split('\n')
        const header = JSON.parse(lines[0])
        const events: AsciiEvent[] = []
        for (let i = 1; i < lines.length; i++) {
          if (!lines[i].trim()) continue
          const [time, type, data] = JSON.parse(lines[i]) as [number, string, string]
          events.push({ time, type, data })
        }
        setCast({ ...header, events })
      })
      .catch(() => {})
  }, [url])

  const duration = cast?.events.at(-1)?.time ?? 0

  const writeToTerm = (text: string) => {
    if (!termRef.current) return
    const el = termRef.current
    const escaped = text
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
    el.innerHTML += `<span>${escaped}</span>`
    el.scrollTop = el.scrollHeight
  }

  const stopPlayback = () => {
    playingRef.current = false
    setPlaying(false)
    if (timerRef.current) clearTimeout(timerRef.current)
  }

  const scheduleNext = (events: AsciiEvent[], idx: number, wallStart: number) => {
    if (!playingRef.current || idx >= events.length) {
      setPlaying(false)
      playingRef.current = false
      return
    }
    const ev = events[idx]
    const wallNow = performance.now()
    const elapsed = (wallNow - wallStart) * speed
    const delay = Math.max(0, (ev.time * 1000 - elapsed) / speed)
    timerRef.current = setTimeout(() => {
      if (!playingRef.current) return
      if (ev.type === 'o') writeToTerm(ev.data)
      indexRef.current = idx + 1
      setProgress(ev.time)
      scheduleNext(events, idx + 1, wallStart)
    }, delay)
  }

  const play = () => {
    if (!cast) return
    stopPlayback()
    playingRef.current = true
    setPlaying(true)
    if (termRef.current) termRef.current.innerHTML = ''
    indexRef.current = 0
    startTimeRef.current = performance.now()
    scheduleNext(cast.events, 0, startTimeRef.current)
  }

  const pause = () => stopPlayback()

  useEffect(() => {
    if (!cast || externalSeek === undefined || externalSeek === prevExternalSeek.current) return
    prevExternalSeek.current = externalSeek
    stopPlayback()
    if (!termRef.current) return
    termRef.current.innerHTML = ''
    const eventsUpToSeek = cast.events.filter(ev => ev.type === 'o' && ev.time <= externalSeek)
    for (const ev of eventsUpToSeek) writeToTerm(ev.data)
    setProgress(externalSeek)
    const startIdx = cast.events.findIndex(ev => ev.time > externalSeek)
    if (startIdx === -1) return
    indexRef.current = startIdx
    playingRef.current = true
    setPlaying(true)
    startTimeRef.current = performance.now() - externalSeek * 1000 / speed
    scheduleNext(cast.events, startIdx, startTimeRef.current)
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [externalSeek, cast])

  return (
    <div>
      <div
        ref={termRef}
        style={{
          background: '#000',
          color: '#ccc',
          fontFamily: 'monospace',
          fontSize: 13,
          padding: 8,
          height: 320,
          overflowY: 'auto',
          whiteSpace: 'pre-wrap',
          borderRadius: 4,
        }}
      />
      <Space style={{ marginTop: 8, width: '100%' }} align="center">
        {playing ? (
          <Button icon={<PauseOutlined />} onClick={pause} />
        ) : (
          <Button icon={<PlayCircleOutlined />} onClick={play} disabled={!cast} />
        )}
        <Slider
          min={0}
          max={duration}
          step={0.1}
          value={progress}
          style={{ flex: 1, minWidth: 200 }}
          tooltip={{ formatter: (v) => `${(v ?? 0).toFixed(1)}s` }}
          onChange={() => {}}
        />
        <Space>
          {[0.5, 1, 2, 4].map((s) => (
            <Button
              key={s}
              size="small"
              type={speed === s ? 'primary' : 'default'}
              onClick={() => setSpeed(s)}
            >
              {s}x
            </Button>
          ))}
        </Space>
      </Space>
    </div>
  )
}
