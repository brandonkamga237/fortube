import { useState, useRef } from 'react'
import { motion } from 'framer-motion'

interface LoginGateProps {
  onAuth: (key: string) => void
}

export function LoginGate({ onAuth }: LoginGateProps) {
  const [code, setCode] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (code.length !== 8) {
      setError('Access code must be exactly 8 characters')
      return
    }

    setLoading(true)
    setError('')

    try {
      const res = await fetch('/api/admin/overview', {
        headers: { 'X-Admin-Key': code },
      })
      if (res.ok) {
        onAuth(code)
      } else {
        setError('Invalid access code. Please try again.')
      }
    } catch {
      setError('Unable to connect to the server.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#080808] flex items-center justify-center px-4">
      {/* Ambient glow */}
      <div className="absolute inset-0 flex items-center justify-center pointer-events-none overflow-hidden">
        <div className="w-[500px] h-[400px] rounded-full bg-[#FF4500]/[0.05] blur-[140px]" />
      </div>

      <motion.div
        className="relative w-full max-w-sm"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
      >
        {/* Logo */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center gap-2 mb-6">
            <svg width="26" height="26" viewBox="0 0 28 28" fill="none">
              <rect width="28" height="28" rx="7" fill="#FF4500" />
              <path d="M11 9.5L19 14L11 18.5V9.5Z" fill="white" />
            </svg>
            <span className="text-[15px] font-semibold tracking-tight text-white">
              For<span className="text-[#FF4500]">Tube</span>
            </span>
          </div>
          <h1 className="text-xl font-semibold text-white mb-1">Admin Access</h1>
          <p className="text-sm text-zinc-500">Enter your 8-character access code</p>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="bg-[#111]/70 backdrop-blur-xl border border-white/[0.06] rounded-2xl p-1.5">
            <div className="px-3 pt-3 pb-2">
              <input
                type="password"
                value={code}
                onChange={(e) => { setCode(e.target.value); setError('') }}
                placeholder="Access code"
                maxLength={8}
                autoComplete="off"
                className="w-full bg-transparent text-white text-sm placeholder:text-zinc-600 focus:outline-none tracking-widest"
              />
            </div>
            <div className="h-px bg-white/[0.04] mx-3" />
            <div className="p-2">
              <button
                type="submit"
                disabled={loading || code.length !== 8}
                className={[
                  'w-full py-3 rounded-xl text-sm font-semibold transition-all duration-200',
                  'disabled:opacity-35 disabled:cursor-not-allowed',
                  code.length === 8
                    ? 'bg-gradient-to-r from-[#FF4500] to-[#FF6B35] text-white hover:brightness-110'
                    : 'bg-white/[0.04] text-zinc-500 border border-white/[0.06]',
                ].join(' ')}
              >
                {loading ? 'Verifying' : 'Access Dashboard'}
              </button>
            </div>
          </div>

          {error && (
            <motion.p
              className="text-xs text-red-400 text-center"
              initial={{ opacity: 0, y: -4 }}
              animate={{ opacity: 1, y: 0 }}
            >
              {error}
            </motion.p>
          )}
        </form>
      </motion.div>
    </div>
  )
}
