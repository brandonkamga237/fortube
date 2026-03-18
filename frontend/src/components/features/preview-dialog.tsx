import { useState, useEffect, useRef } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Icons } from '../icons'
import type { DownloadResult } from '../../types'

interface PreviewDialogProps {
  open: boolean
  onClose: () => void
  result: DownloadResult
}

function formatDuration(seconds: number): string {
  const h = Math.floor(seconds / 3600)
  const m = Math.floor((seconds % 3600) / 60)
  const s = seconds % 60
  if (h > 0) return `${h}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
  return `${m}:${String(s).padStart(2, '0')}`
}

function formatBytes(bytes: number): string {
  if (!bytes) return ''
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export const PreviewDialog = ({ open, onClose, result }: PreviewDialogProps) => {
  const [saveStatus, setSaveStatus] = useState<'idle' | 'saving' | 'saved'>('idle')
  const [showPlayer, setShowPlayer] = useState(false)
  const videoRef = useRef<HTMLVideoElement>(null)

  // Auto-trigger save when dialog opens
  useEffect(() => {
    if (!open || !result?.fileId) return
    setSaveStatus('idle')
    setShowPlayer(false)
    handleSave()
  }, [open, result?.fileId])

  const handleSave = async () => {
    if (saveStatus === 'saving') return
    setSaveStatus('saving')
    try {
      const res = await fetch(`/api/stream/${result.fileId}`)
      if (!res.ok) throw new Error('Failed to fetch file')
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = result.filename
      document.body.appendChild(a)
      a.click()
      URL.revokeObjectURL(url)
      document.body.removeChild(a)
      setSaveStatus('saved')
    } catch {
      setSaveStatus('idle')
    }
  }

  const handleTogglePlayer = () => {
    setShowPlayer((v) => !v)
  }

  return (
    <AnimatePresence>
      {open && (
        <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-center p-0 sm:p-4">
          {/* Backdrop */}
          <motion.div
            className="absolute inset-0 bg-black/70 backdrop-blur-sm"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
          />

          {/* Card */}
          <motion.div
            className="relative z-10 w-full sm:max-w-md bg-[#111] border border-white/[0.08] sm:rounded-2xl overflow-hidden shadow-[0_0_0_1px_rgba(255,255,255,0.04),0_32px_100px_rgba(0,0,0,0.8)]"
            initial={{ opacity: 0, y: 40, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 40, scale: 0.96 }}
            transition={{ duration: 0.28, ease: [0.16, 1, 0.3, 1] }}
          >
            {/* Media header — video player or thumbnail */}
            <div className="relative aspect-video bg-zinc-950 overflow-hidden">
              <AnimatePresence mode="wait">
                {showPlayer ? (
                  <motion.div
                    key="player"
                    className="absolute inset-0"
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    transition={{ duration: 0.2 }}
                  >
                    <video
                      ref={videoRef}
                      src={`/api/preview/${result.fileId}`}
                      controls
                      autoPlay
                      className="w-full h-full object-contain bg-black"
                    />
                  </motion.div>
                ) : (
                  <motion.div
                    key="thumbnail"
                    className="absolute inset-0"
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    transition={{ duration: 0.2 }}
                  >
                    {result.thumbnail ? (
                      <img
                        src={result.thumbnail}
                        alt={result.title}
                        className="w-full h-full object-cover"
                      />
                    ) : (
                      <div className="absolute inset-0 bg-gradient-to-br from-zinc-900 to-zinc-950 flex items-center justify-center">
                        <Icons.Play size={40} className="text-zinc-700" />
                      </div>
                    )}

                    {/* Gradient overlay */}
                    <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-transparent to-transparent" />

                    {/* Play preview button */}
                    <button
                      onClick={handleTogglePlayer}
                      className="absolute inset-0 flex items-center justify-center group"
                      aria-label="Play preview"
                    >
                      <div className="w-12 h-12 rounded-full bg-black/60 backdrop-blur-sm border border-white/20 flex items-center justify-center group-hover:bg-black/80 group-hover:scale-105 transition-all duration-200">
                        <Icons.Play size={20} className="text-white ml-0.5" />
                      </div>
                    </button>
                  </motion.div>
                )}
              </AnimatePresence>

              {/* Duration badge (hidden when player is active) */}
              {!showPlayer && result.duration > 0 && (
                <div className="absolute bottom-2.5 right-2.5 flex items-center gap-1 px-2 py-0.5 rounded-md bg-black/70 text-white text-xs font-mono z-10">
                  <Icons.Clock size={10} className="text-zinc-400" />
                  {formatDuration(result.duration)}
                </div>
              )}

              {/* Close button */}
              <button
                onClick={onClose}
                className="absolute top-3 right-3 p-1.5 rounded-lg bg-black/50 text-zinc-400 hover:text-white hover:bg-black/80 transition-all z-10"
              >
                <Icons.Close size={16} />
              </button>

              {/* Success badge (hidden when player is active) */}
              {!showPlayer && (
                <div className="absolute top-3 left-3 flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-500/20 border border-emerald-500/30 text-emerald-400 text-xs font-medium z-10">
                  <Icons.Check size={12} />
                  Download complete
                </div>
              )}

              {/* Close player button (shown when player is active) */}
              {showPlayer && (
                <button
                  onClick={handleTogglePlayer}
                  className="absolute top-3 left-3 flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-black/60 border border-white/20 text-zinc-300 text-xs font-medium z-10 hover:bg-black/80 transition-all"
                >
                  <Icons.Close size={10} />
                  Close player
                </button>
              )}
            </div>

            {/* Metadata */}
            <div className="px-5 py-4 border-b border-white/[0.06]">
              <h3 className="text-white font-semibold text-sm leading-snug line-clamp-2 mb-2">
                {result.title || 'YouTube Video'}
              </h3>
              <div className="flex items-center gap-3 text-xs text-zinc-500">
                {result.uploader && (
                  <span className="flex items-center gap-1">
                    <Icons.User size={11} />
                    {result.uploader}
                  </span>
                )}
                {result.fileSize && result.fileSize > 0 && (
                  <span>{formatBytes(result.fileSize)}</span>
                )}
              </div>
            </div>

            {/* Actions */}
            <div className="p-4 space-y-2.5">
              {/* Save button */}
              <button
                onClick={handleSave}
                disabled={saveStatus === 'saving'}
                className={[
                  'w-full flex items-center justify-center gap-2 py-3 rounded-xl text-sm font-semibold',
                  'transition-all duration-200',
                  saveStatus === 'saved'
                    ? 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/20'
                    : saveStatus === 'saving'
                      ? 'bg-[#FF4500]/70 text-white cursor-wait'
                      : 'bg-gradient-to-r from-[#FF4500] to-[#FF6B35] text-white hover:brightness-110 hover:scale-[1.01] hover:shadow-[0_0_24px_rgba(255,69,0,0.35)]',
                ].join(' ')}
              >
                {saveStatus === 'saving' ? (
                  <>
                    <motion.div
                      className="w-4 h-4 border-2 border-white border-t-transparent rounded-full"
                      animate={{ rotate: 360 }}
                      transition={{ repeat: Infinity, duration: 0.9, ease: 'linear' }}
                    />
                    Saving
                  </>
                ) : saveStatus === 'saved' ? (
                  <>
                    <Icons.Check size={16} />
                    Saved to computer
                  </>
                ) : (
                  <>
                    <Icons.Download size={16} />
                    Save to computer
                  </>
                )}
              </button>

              {/* New download */}
              <button
                onClick={onClose}
                className="w-full flex items-center justify-center gap-2 py-2.5 rounded-xl text-sm text-zinc-500 hover:text-zinc-300 transition-colors"
              >
                <Icons.RefreshCw size={14} />
                Process another video
              </button>
            </div>
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  )
}
