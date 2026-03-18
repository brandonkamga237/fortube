import { motion } from 'framer-motion'
import { Icons } from '../icons'

interface ErrorStateProps {
  message: string
  onRetry: () => void
}

export const ErrorState = ({ message, onRetry }: ErrorStateProps) => (
  <section className="min-h-screen flex items-center justify-center px-4 pt-14">
    <motion.div
      className="w-full max-w-sm text-center space-y-6"
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3, ease: [0.16, 1, 0.3, 1] }}
    >
      <div className="flex flex-col items-center gap-4">
        <div className="w-14 h-14 rounded-2xl bg-red-500/10 border border-red-500/20 flex items-center justify-center">
          <Icons.AlertCircle size={24} className="text-red-400" />
        </div>
        <div className="space-y-1.5">
          <p className="text-white font-semibold">Something went wrong</p>
          <p className="text-zinc-500 text-sm">{message}</p>
        </div>
      </div>

      <button
        onClick={onRetry}
        className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-zinc-900 border border-white/[0.08] text-sm text-zinc-300 hover:text-white hover:border-white/[0.14] transition-all"
      >
        <Icons.RefreshCw size={14} />
        Try again
      </button>
    </motion.div>
  </section>
)
