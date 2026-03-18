import { useEffect, useRef, useCallback } from 'react'

interface SSEOptions {
  /** Relative path, e.g. /api/download/stream/{taskId} */
  path: string
  enabled: boolean
  onMessage: (data: Record<string, unknown>) => void
  onError?: (event: Event) => void
}

/**
 * Subscribe to a Server-Sent Events stream.
 *
 * In development the EventSource connects directly to the backend
 * (http://localhost:8000) to bypass Vite's proxy, which buffers
 * streaming responses and breaks SSE.
 *
 * In production the relative path is used as-is.
 */
export function useSSE({ path, enabled, onMessage, onError }: SSEOptions) {
  const esRef = useRef<EventSource | null>(null)
  const onMessageRef = useRef(onMessage)
  const onErrorRef = useRef(onError)

  // Keep refs up-to-date without re-creating the EventSource on every render
  onMessageRef.current = onMessage
  onErrorRef.current = onError

  const disconnect = useCallback(() => {
    esRef.current?.close()
    esRef.current = null
  }, [])

  useEffect(() => {
    if (!enabled || !path) return

    // Bypass the Vite proxy in development – it buffers streaming responses.
    const base = import.meta.env.DEV ? 'http://localhost:8000' : ''
    const url = `${base}${path}`

    const es = new EventSource(url)
    esRef.current = es

    es.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        onMessageRef.current(data)
      } catch {
        // Ignore keep-alive comments or malformed data
      }
    }

    es.onerror = (event) => {
      onErrorRef.current?.(event)
      // EventSource will auto-reconnect on transient errors.
      // We rely on the stream closing server-side after completion.
    }

    return () => {
      es.close()
      esRef.current = null
    }
  }, [enabled, path])

  return { disconnect }
}
