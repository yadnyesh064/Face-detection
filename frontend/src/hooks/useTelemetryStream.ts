import { useEffect, useRef, useState } from 'react'
import {
  EMPTY_TELEMETRY,
  type ConnectionStatus,
  type HeartRateDataPoint,
  type Telemetry,
  type ThreatDataPoint,
} from '../types'

export const WS_URL = import.meta.env.VITE_WS_URL ?? 'ws://127.0.0.1:8000/ws/video'

const HISTORY_LENGTH = 50
const HISTORY_INTERVAL_MS = 250
const MAX_BACKOFF_MS = 10_000

type Stream = {
  status: ConnectionStatus
  telemetry: Telemetry | null
  imageSrc: string | null
  hrHistory: HeartRateDataPoint[]
  threatHistory: ThreatDataPoint[]
}

const INITIAL: Stream = {
  status: 'CONNECTING',
  telemetry: null,
  imageSrc: null,
  hrHistory: [],
  threatHistory: [],
}

function push<T>(list: T[], item: T): T[] {
  const next = [...list, item]
  return next.length > HISTORY_LENGTH ? next.slice(next.length - HISTORY_LENGTH) : next
}

/** Connects to the backend WebSocket, reconnecting with backoff until unmounted. */
export function useTelemetryStream(url: string = WS_URL): Stream {
  const [stream, setStream] = useState<Stream>(INITIAL)
  const lastHistoryAt = useRef(0)

  useEffect(() => {
    let socket: WebSocket | null = null
    let timer: ReturnType<typeof setTimeout> | undefined
    let stopped = false
    let attempt = 0

    const open = () => {
      socket = new WebSocket(url)

      socket.onopen = () => {
        attempt = 0
        setStream((s) => ({ ...s, status: 'CONNECTED' }))
      }

      socket.onerror = () => socket?.close()

      socket.onclose = () => {
        setStream((s) => ({ ...s, status: 'DISCONNECTED', imageSrc: null }))
        if (stopped) return
        const delay = Math.min(1000 * 2 ** attempt, MAX_BACKOFF_MS)
        attempt += 1
        timer = setTimeout(() => {
          setStream((s) => ({ ...s, status: 'CONNECTING' }))
          open()
        }, delay)
      }

      socket.onmessage = (event) => {
        let data: { image?: string | null; telemetry?: Partial<Telemetry> | null }
        try {
          data = JSON.parse(event.data)
        } catch {
          return // ignore malformed frames
        }

        const telemetry: Telemetry | null = data.telemetry
          ? { ...EMPTY_TELEMETRY, ...data.telemetry }
          : null
        const now = Date.now()
        const addHistory = telemetry !== null && now - lastHistoryAt.current >= HISTORY_INTERVAL_MS
        if (addHistory) lastHistoryAt.current = now
        const time = new Date(now).toLocaleTimeString([], { hour12: false })

        setStream((s) => ({
          ...s,
          telemetry: telemetry ?? s.telemetry,
          imageSrc: data.image ? `data:image/jpeg;base64,${data.image}` : null,
          hrHistory:
            addHistory && telemetry
              ? push(s.hrHistory, {
                  time,
                  bpm: telemetry.heart_rate || s.hrHistory.at(-1)?.bpm || 60,
                })
              : s.hrHistory,
          threatHistory:
            addHistory && telemetry
              ? push(s.threatHistory, { time, score: telemetry.threat_score })
              : s.threatHistory,
        }))
      }
    }

    open()

    return () => {
      stopped = true
      clearTimeout(timer)
      socket?.close()
    }
  }, [url])

  return stream
}
