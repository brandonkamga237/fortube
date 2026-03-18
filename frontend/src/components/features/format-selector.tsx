import { useEffect, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import type { FormatOption, FormatsResponse } from '../../types'

function formatBytes(bytes: number | null): string {
  if (!bytes) return ''
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(0)} MB`
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(1)} GB`
}

interface FormatSelectorProps {
  url: string
  selectedId: string
  onSelect: (id: string) => void
  disabled?: boolean
}

type LoadState = 'idle' | 'loading' | 'ready' | 'error'

export function FormatSelector({ url, selectedId, onSelect, disabled }: FormatSelectorProps) {
  const [formats, setFormats] = useState<FormatOption[]>([])
  const [loadState, setLoadState] = useState<LoadState>('idle')

  useEffect(() => {
    if (!url) return
    let cancelled = false
    setLoadState('loading')

    fetch(`/api/formats?url=${encodeURIComponent(url)}`)
      .then((r) => {
        if (!r.ok) throw new Error('fetch failed')
        return r.json() as Promise<FormatsResponse>
      })
      .then((data) => {
        if (cancelled) return
        setFormats(data.formats)
        setLoadState('ready')
      })
      .catch(() => {
        if (!cancelled) setLoadState('error')
      })

    return () => { cancelled = true }
  }, [url])

  if (loadState === 'idle') return null

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0, height: 0 }}
        animate={{ opacity: 1, height: 'auto' }}
        exit={{ opacity: 0, height: 0 }}
        transition={{ duration: 0.22, ease: [0.16, 1, 0.3, 1] }}
        className="overflow-hidden"
      >
        <div className="px-3 pb-2 pt-1">
          <div className="h-px bg-white/[0.04] mb-2" />
          {loadState === 'loading' && (
            <div className="flex items-center gap-2 py-1">
              <div className="w-3 h-3 border border-[#FF4500] border-t-transparent rounded-full animate-spin" />
              <span className="text-xs text-zinc-600">Fetching available formats</span>
            </div>
          )}
          {loadState === 'error' && (
            <p className="text-xs text-zinc-600 py-1">Format detection unavailable — downloading best quality.</p>
          )}
          {loadState === 'ready' && formats.length > 0 && (
            <div className="flex flex-wrap gap-1.5 py-1">
              {formats.map((f) => {
                const active = selectedId === f.id
                return (
                  <button
                    key={f.id}
                    onClick={() => !disabled && onSelect(f.id)}
                    disabled={disabled}
                    className={[
                      'flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-medium',
                      'transition-all duration-150 border',
                      active
                        ? 'bg-[#FF4500]/15 border-[#FF4500]/40 text-[#FF6B35]'
                        : 'bg-white/[0.02] border-white/[0.06] text-zinc-500 hover:text-zinc-300 hover:border-white/[0.10]',
                      disabled ? 'opacity-40 cursor-not-allowed' : 'cursor-pointer',
                    ].join(' ')}
                  >
                    <span>{f.label}</span>
                    {f.filesize && (
                      <span className={active ? 'text-[#FF6B35]/60' : 'text-zinc-700'}>
                        {formatBytes(f.filesize)}
                      </span>
                    )}
                  </button>
                )
              })}
            </div>
          )}
        </div>
      </motion.div>
    </AnimatePresence>
  )
}
