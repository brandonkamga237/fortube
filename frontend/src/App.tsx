import { useState, useCallback, useEffect, useRef } from 'react'
import { Header } from './components/layout/header'
import { Footer } from './components/layout/footer'
import { Hero } from './components/features/hero'
import { PreviewDialog } from './components/features/preview-dialog'
import { ErrorState } from './components/features/error-state'
import { useSSE } from './hooks/useSSE'
import type { DownloadState, DownloadResult, SSEProgressEvent } from './types'

function App() {
  const [url, setUrl] = useState('')
  const [state, setState] = useState<DownloadState>('idle')
  const [progress, setProgress] = useState(0)
  const [progressTitle, setProgressTitle] = useState<string | undefined>()
  const [progressFileSize, setProgressFileSize] = useState<number | undefined>()
  const [progressSpeed, setProgressSpeed] = useState<number | undefined>()
  const [progressEta, setProgressEta] = useState<number | null | undefined>()
  const [result, setResult] = useState<DownloadResult | null>(null)
  const [error, setError] = useState('')
  const [showPreview, setShowPreview] = useState(false)
  const [taskId, setTaskId] = useState<string | null>(null)
  const [totalDownloads, setTotalDownloads] = useState<number>(0)

  // Polling fallback ref
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null)
  const sseFailedRef = useRef(false)

  const stopPolling = () => {
    if (pollRef.current) {
      clearInterval(pollRef.current)
      pollRef.current = null
    }
  }

  // Fetch platform stats on mount and every 15 seconds
  useEffect(() => {
    const fetchStats = async () => {
      try {
        const res = await fetch('/api/stats')
        if (res.ok) {
          const data = await res.json()
          setTotalDownloads(data.totalDownloads ?? 0)
        }
      } catch {
        // Stats are non-critical; silently ignore
      }
    }

    fetchStats()
    const statsInterval = setInterval(fetchStats, 15_000)
    return () => clearInterval(statsInterval)
  }, [])

  // SSE: connects directly to backend (bypasses Vite proxy buffering).
  // useSSE connects to http://localhost:8000 in development automatically.
  useSSE({
    path: taskId ? `/api/download/stream/${taskId}` : '',
    enabled: !!taskId && state === 'loading',
    onMessage: (raw) => {
      const data = raw as SSEProgressEvent
      sseFailedRef.current = false
      stopPolling() // SSE works, stop any active polling

      setProgress(data.progress ?? 0)
      if (data.title) setProgressTitle(data.title)
      if (data.fileSize) setProgressFileSize(data.fileSize)
      if (data.speed != null) setProgressSpeed(data.speed)
      if (data.eta !== undefined) setProgressEta(data.eta)

      if (data.status === 'completed') {
        setResult({
          fileId: taskId!,
          filename: data.filename ?? 'video.mp4',
          thumbnail: data.thumbnail ?? '',
          title: data.title ?? '',
          uploader: data.uploader ?? '',
          duration: data.duration ?? 0,
          fileSize: data.fileSize,
        })
        setState('success')
        setShowPreview(true)
      }

      if (data.status === 'cancelled') {
        setState('idle')
        setTaskId(null)
        setProgress(0)
        setProgressSpeed(undefined)
        setProgressEta(undefined)
      }

      if (data.status === 'error') {
        setError(data.error ?? 'Download failed')
        setState('error')
      }
    },
    onError: () => {
      // SSE failed – fall back to polling after a short grace period
      if (!sseFailedRef.current && taskId && state === 'loading') {
        sseFailedRef.current = true
        startPolling(taskId)
      }
    },
  })

  const startPolling = useCallback((id: string) => {
    if (pollRef.current) return
    pollRef.current = setInterval(async () => {
      try {
        const res = await fetch(`/api/download/progress/${id}`)
        if (!res.ok) return
        const data: SSEProgressEvent = await res.json()

        setProgress(data.progress ?? 0)
        if (data.title) setProgressTitle(data.title)
        if (data.fileSize) setProgressFileSize(data.fileSize)

        if (data.status === 'completed') {
          stopPolling()
          const resultRes = await fetch(`/api/download/result/${id}`)
          const resultData = await resultRes.json()
          setResult({
            fileId: id,
            filename: resultData.filename ?? 'video.mp4',
            thumbnail: resultData.thumbnail ?? '',
            title: resultData.title ?? '',
            uploader: resultData.uploader ?? '',
            duration: resultData.duration ?? 0,
            fileSize: resultData.fileSize,
          })
          setState('success')
          setShowPreview(true)
        }

        if (data.status === 'cancelled') {
          stopPolling()
          setState('idle')
          setTaskId(null)
          setProgress(0)
        }

        if (data.status === 'error') {
          stopPolling()
          setError(data.error ?? 'Download failed')
          setState('error')
        }
      } catch {
        // Network hiccup – keep polling
      }
    }, 1000)
  }, [])

  // Cleanup on unmount
  useEffect(() => () => stopPolling(), [])

  const handleDownload = useCallback(async (formatId: string = 'best') => {
    setState('loading')
    setProgress(0)
    setProgressTitle(undefined)
    setProgressFileSize(undefined)
    setProgressSpeed(undefined)
    setProgressEta(undefined)
    setError('')
    setTaskId(null)
    sseFailedRef.current = false

    try {
      const res = await fetch('/api/download', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url: url.trim(), format_id: formatId }),
      })

      if (!res.ok) {
        const err = await res.json().catch(() => ({}))
        throw new Error(err.detail ?? 'Download failed')
      }

      const data = await res.json()
      setTaskId(data.taskId)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred')
      setState('error')
    }
  }, [url])

  const handleStop = useCallback(async () => {
    if (!taskId) return
    setState('stopping')
    stopPolling()

    try {
      await fetch(`/api/download/${taskId}`, { method: 'DELETE' })
    } catch {
      // Best-effort; proceed to reset regardless
    }

    setTaskId(null)
    setState('idle')
    setProgress(0)
    setProgressTitle(undefined)
    setProgressFileSize(undefined)
    setProgressSpeed(undefined)
    setProgressEta(undefined)
  }, [taskId])

  const handleRetry = () => {
    stopPolling()
    setTaskId(null)
    setState('idle')
    setError('')
    setProgress(0)
  }

  const handleClosePreview = () => {
    setShowPreview(false)
    setResult(null)
    setTaskId(null)
    setState('idle')
    setUrl('')
    stopPolling()
  }

  return (
    <div className="min-h-screen bg-[#080808] text-white flex flex-col">
      <Header />

      <main className="flex-1">
        {state === 'error' ? (
          <ErrorState message={error} onRetry={handleRetry} />
        ) : (
          <Hero
            url={url}
            setUrl={setUrl}
            onSubmit={handleDownload}
            onStop={handleStop}
            isLoading={state === 'loading'}
            isStopping={state === 'stopping'}
            progress={progress}
            progressTitle={progressTitle}
            progressFileSize={progressFileSize}
            progressSpeed={progressSpeed}
            progressEta={progressEta}
            error={error}
            setError={setError}
            totalDownloads={totalDownloads}
          />
        )}
      </main>

      <Footer />

      {result && (
        <PreviewDialog
          open={showPreview}
          onClose={handleClosePreview}
          result={result}
        />
      )}
    </div>
  )
}

export default App
