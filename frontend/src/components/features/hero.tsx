import { useEffect, useRef, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Input } from '../ui/input-custom'
import { Icons } from '../icons'
import { FormatSelector } from './format-selector'

const YOUTUBE_PATTERNS = [
  /^https?:\/\/(?:www\.)?youtube\.com\/watch\?v=[\w-]+/,
  /^https?:\/\/(?:www\.)?youtube\.com\/shorts\/[\w-]+/,
  /^https?:\/\/youtu\.be\/[\w-]+/,
]

function isValidYouTubeUrl(url: string): boolean {
  return YOUTUBE_PATTERNS.some((p) => p.test(url))
}

function formatBytes(bytes: number): string {
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

function formatSpeed(bps: number): string {
  if (bps <= 0) return ''
  if (bps < 1024 * 1024) return `${(bps / 1024).toFixed(0)} KB/s`
  return `${(bps / (1024 * 1024)).toFixed(1)} MB/s`
}

function formatEta(seconds: number | null | undefined): string {
  if (seconds == null || seconds <= 0) return ''
  if (seconds < 60) return `${seconds}s`
  const m = Math.floor(seconds / 60)
  const s = seconds % 60
  return `${m}m ${s}s`
}

function formatCount(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}K`
  return n.toString()
}

function getProgressStage(progress: number, title?: string): string {
  if (progress === 0) return 'Connecting to YouTube'
  if (progress < 10) return title ? `Processing: ${title.slice(0, 40)}` : 'Retrieving video information'
  if (progress < 99) return `Downloading  ${progress}%`
  return 'Finalizing'
}

interface HeroProps {
  url: string
  setUrl: (v: string) => void
  onSubmit: (formatId: string) => void
  onStop: () => void
  isLoading: boolean
  isStopping: boolean
  progress: number
  progressTitle?: string
  progressFileSize?: number
  progressSpeed?: number
  progressEta?: number | null
  error?: string
  setError: (v: string) => void
  totalDownloads: number
}

const cardVariants = {
  initial: { opacity: 0, y: 6, scale: 0.98 },
  animate: { opacity: 1, y: 0, scale: 1, transition: { duration: 0.25, ease: [0.16, 1, 0.3, 1] } },
  exit:    { opacity: 0, y: -6, scale: 0.98, transition: { duration: 0.18 } },
}

function AnimatedCounter({ value }: { value: number }) {
  const [displayed, setDisplayed] = useState(value)
  const prevRef = useRef(value)

  useEffect(() => {
    const start = prevRef.current
    const end = value
    if (start === end) return
    const duration = 800
    const startTime = performance.now()
    const tick = (now: number) => {
      const t = Math.min((now - startTime) / duration, 1)
      const eased = 1 - Math.pow(1 - t, 3)
      setDisplayed(Math.round(start + (end - start) * eased))
      if (t < 1) requestAnimationFrame(tick)
    }
    requestAnimationFrame(tick)
    prevRef.current = end
  }, [value])

  return <>{formatCount(displayed)}</>
}

export const Hero = ({
  url, setUrl, onSubmit, onStop,
  isLoading, isStopping,
  progress, progressTitle, progressFileSize, progressSpeed, progressEta,
  error, setError,
  totalDownloads,
}: HeroProps) => {
  const [formatId, setFormatId] = useState('best')

  // Clipboard auto-detection on mount
  useEffect(() => {
    const tryClipboard = async () => {
      try {
        const text = await navigator.clipboard.readText()
        if (text && isValidYouTubeUrl(text.trim())) {
          setUrl(text.trim())
        }
      } catch {
        // Permission denied or API unavailable — silent failure
      }
    }
    tryClipboard()
  }, [])

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && !isLoading && isValidYouTubeUrl(url.trim())) onSubmit(formatId)
  }

  const handleChange = (v: string) => {
    setUrl(v)
    if (v !== url) setFormatId('best') // reset format when URL changes
    if (error) setError('')
  }

  const handleBlur = () => {
    if (url.trim() && !isValidYouTubeUrl(url.trim())) {
      setError('Please enter a valid YouTube URL')
    }
  }

  const isValid = isValidYouTubeUrl(url.trim())
  const speedStr = progressSpeed ? formatSpeed(progressSpeed) : ''
  const etaStr = progressEta != null ? formatEta(progressEta) : ''

  return (
    <section className="relative min-h-screen flex flex-col items-center justify-center px-4 pt-14 pb-10">
      <div className="absolute inset-0 flex items-center justify-center pointer-events-none overflow-hidden">
        <div className="w-[700px] h-[500px] rounded-full bg-[#FF4500]/[0.06] blur-[160px] animate-pulse-glow" />
      </div>

      <div className="relative w-full max-w-lg space-y-10">
        <motion.div
          className="text-center space-y-5"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
        >
          <h1 className="text-[2.75rem] sm:text-[3.5rem] font-bold leading-[1.05] tracking-tight text-white">
            Download any
            <br />
            <span className="bg-gradient-to-r from-[#FF4500] to-[#FF8C42] bg-clip-text text-transparent">
              YouTube video
            </span>
          </h1>
          <p className="text-zinc-400 text-base leading-relaxed">
            Paste a link. Your file is ready in seconds.
          </p>
        </motion.div>

        <motion.div
          className="bg-[#111]/70 backdrop-blur-xl border border-white/[0.06] rounded-2xl shadow-[0_0_0_1px_rgba(255,255,255,0.03),0_24px_80px_rgba(0,0,0,0.6)]"
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.1, ease: [0.16, 1, 0.3, 1] }}
        >
          <AnimatePresence mode="wait">
            {isLoading || isStopping ? (
              <motion.div
                key="loading"
                variants={cardVariants}
                initial="initial" animate="animate" exit="exit"
                className="p-6 space-y-5"
              >
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-xl bg-[#FF4500]/10 border border-[#FF4500]/20 flex items-center justify-center shrink-0">
                    {isStopping ? (
                      <div className="w-3 h-3 rounded-sm bg-[#FF4500]/70" />
                    ) : (
                      <motion.div
                        className="w-4 h-4 border-2 border-[#FF4500] border-t-transparent rounded-full"
                        animate={{ rotate: 360 }}
                        transition={{ repeat: Infinity, duration: 0.9, ease: 'linear' }}
                      />
                    )}
                  </div>
                  <div className="flex-1 min-w-0">
                    <AnimatePresence mode="wait">
                      <motion.p
                        key={isStopping ? 'stopping' : getProgressStage(progress, progressTitle)}
                        className="text-sm font-medium text-white truncate"
                        initial={{ opacity: 0, y: 4 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0, y: -4 }}
                        transition={{ duration: 0.2 }}
                      >
                        {isStopping ? 'Stopping download' : getProgressStage(progress, progressTitle)}
                      </motion.p>
                    </AnimatePresence>
                    {/* Speed + ETA row */}
                    {!isStopping && (speedStr || progressFileSize) && (
                      <p className="text-xs text-zinc-600 mt-0.5 flex items-center gap-2">
                        {progressFileSize && progressFileSize > 0 && (
                          <span>{formatBytes(progressFileSize)}</span>
                        )}
                        {speedStr && <span className="text-zinc-500">{speedStr}</span>}
                        {etaStr && <span>{etaStr} remaining</span>}
                      </p>
                    )}
                  </div>
                  {!isStopping && (
                    <span className="text-xs font-mono text-zinc-500 tabular-nums shrink-0">
                      {progress}%
                    </span>
                  )}
                </div>

                <div className="h-1.5 bg-white/[0.06] rounded-full overflow-hidden">
                  <motion.div
                    className="h-full rounded-full progress-shimmer"
                    initial={{ width: 0 }}
                    animate={{ width: isStopping ? `${progress}%` : `${Math.max(progress, 4)}%` }}
                    transition={{ duration: 0.4, ease: 'easeOut' }}
                    style={isStopping ? { opacity: 0.4 } : undefined}
                  />
                </div>

                {!isStopping && (
                  <div className="flex justify-center">
                    <button
                      onClick={onStop}
                      className="flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-medium text-zinc-500 hover:text-zinc-300 hover:bg-white/[0.04] border border-transparent hover:border-white/[0.06] transition-all duration-200"
                    >
                      <Icons.Stop size={10} />
                      Stop download
                    </button>
                  </div>
                )}
              </motion.div>
            ) : (
              <motion.div
                key="idle"
                variants={cardVariants}
                initial="initial" animate="animate" exit="exit"
                className="p-1.5"
              >
                <div className="px-3 pt-3 pb-2">
                  <Input
                    value={url}
                    onChange={handleChange}
                    placeholder="https://youtube.com/watch?v=..."
                    onKeyDown={handleKeyDown}
                    onBlur={handleBlur}
                    error={error}
                    disabled={isLoading}
                  />
                </div>

                {/* Format selector — appears when URL is valid */}
                {isValid && (
                  <FormatSelector
                    url={url.trim()}
                    selectedId={formatId}
                    onSelect={setFormatId}
                    disabled={isLoading}
                  />
                )}

                <div className="h-px bg-white/[0.04] mx-4" />

                <div className="p-3">
                  <button
                    onClick={() => onSubmit(formatId)}
                    disabled={!isValid}
                    className={[
                      'w-full flex items-center justify-center gap-2.5',
                      'py-3.5 rounded-xl font-semibold text-sm',
                      'transition-all duration-200 ease-out',
                      'disabled:opacity-35 disabled:cursor-not-allowed',
                      isValid
                        ? 'bg-gradient-to-r from-[#FF4500] to-[#FF6B35] text-white hover:brightness-110 hover:scale-[1.01] hover:shadow-[0_0_24px_rgba(255,69,0,0.4)] active:scale-[0.99]'
                        : 'bg-white/[0.04] text-zinc-500 border border-white/[0.06]',
                    ].join(' ')}
                  >
                    <Icons.Download size={16} />
                    Download video
                  </button>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </motion.div>

        <motion.div
          className="flex items-center justify-center gap-2 flex-wrap"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.5, delay: 0.3 }}
        >
          {['4K Resolution', 'Fast Processing', 'Secure Transfer'].map((label) => (
            <span
              key={label}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-white/[0.03] border border-white/[0.05] text-xs text-zinc-500 tracking-wide"
            >
              {label}
            </span>
          ))}
        </motion.div>

        {totalDownloads > 0 && (
          <motion.div
            className="flex items-center justify-center gap-2"
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.45 }}
          >
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-50" />
              <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500" />
            </span>
            <span className="text-xs text-zinc-500 tabular-nums">
              <span className="text-zinc-300 font-medium">
                <AnimatedCounter value={totalDownloads} />
              </span>
              {' '}videos downloaded
            </span>
          </motion.div>
        )}
      </div>
    </section>
  )
}
