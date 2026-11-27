import { API_BASE_URL } from '@/api/client'
import { getAccessToken } from '@/lib/supabase'
import type { TaskEventOut } from '@/types/api'

export interface TaskEventStreamOptions {
  taskId: string
  afterSeq?: number
  onEvent: (event: TaskEventOut) => void
  onStatusChange?: (status: 'connecting' | 'open' | 'reconnecting' | 'closed') => void
  onError?: (error: Error) => void
}

/**
 * Fetch-based SSE client supporting `Authorization: Bearer <token>` and `Last-Event-ID` replay.
 */
export function subscribeToTaskEvents({
  taskId,
  afterSeq = 0,
  onEvent,
  onStatusChange,
  onError,
}: TaskEventStreamOptions): () => void {
  let closed = false
  let lastEventId: number = afterSeq
  let abortController: AbortController | null = null
  let reconnectTimer: ReturnType<typeof setTimeout> | null = null
  let attempt = 0

  async function connect() {
    if (closed) return
    abortController = new AbortController()
    onStatusChange?.(attempt === 0 ? 'connecting' : 'reconnecting')

    try {
      const token = await getAccessToken()
      const headers = new Headers({
        Accept: 'text/event-stream',
        'Cache-Control': 'no-cache',
      })
      if (token) {
        headers.set('Authorization', `Bearer ${token}`)
      }
      if (lastEventId > 0) {
        headers.set('Last-Event-ID', String(lastEventId))
      }

      const url = `${API_BASE_URL}/tasks/${encodeURIComponent(taskId)}/events${
        lastEventId > 0 ? `?after_seq=${lastEventId}` : ''
      }`

      const res = await fetch(url, {
        method: 'GET',
        headers,
        signal: abortController.signal,
      })

      if (!res.ok || !res.body) {
        throw new Error(`SSE connection failed with HTTP ${res.status}`)
      }

      attempt = 0
      onStatusChange?.('open')

      const reader = res.body.getReader()
      const decoder = new TextDecoder('utf-8')
      let buffer = ''

      while (!closed) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const frames = buffer.split(/\r?\n\r?\n/)
        buffer = frames.pop() ?? ''

        for (const frame of frames) {
          if (!frame.trim() || frame.startsWith(':')) {
            continue
          }
          let idStr: string | null = null
          const dataLines: string[] = []
          for (const line of frame.split(/\r?\n/)) {
            if (line.startsWith(':')) continue
            if (line.startsWith('id:')) {
              idStr = line.slice(3).trim()
            } else if (line.startsWith('data:')) {
              dataLines.push(line.slice(5).trimStart())
            }
          }

          if (dataLines.length > 0) {
            try {
              const parsed = JSON.parse(dataLines.join('\n')) as TaskEventOut
              const seqNum = idStr ? Number(idStr) : parsed.seq
              if (!Number.isNaN(seqNum) && seqNum > lastEventId) {
                lastEventId = seqNum
              }
              onEvent(parsed)
            } catch {
              // ignore malformed JSON frames
            }
          }
        }
      }

      if (!closed) {
        scheduleReconnect()
      }
    } catch (err) {
      if (closed || (err instanceof DOMException && err.name === 'AbortError')) {
        return
      }
      onError?.(err instanceof Error ? err : new Error('SSE stream error'))
      scheduleReconnect()
    }
  }

  function scheduleReconnect() {
    if (closed) return
    attempt += 1
    const delay = Math.min(1000 * Math.pow(1.6, attempt - 1), 10000)
    onStatusChange?.('reconnecting')
    reconnectTimer = setTimeout(() => {
      void connect()
    }, delay)
  }

  void connect()

  return () => {
    closed = true
    if (reconnectTimer) clearTimeout(reconnectTimer)
    abortController?.abort()
    onStatusChange?.('closed')
  }
}
