import { useRef } from 'react'
import { Icons } from '../icons'

interface InputProps {
  value: string
  onChange: (value: string) => void
  placeholder?: string
  onKeyDown?: (e: React.KeyboardEvent<HTMLInputElement>) => void
  onBlur?: () => void
  error?: string
  disabled?: boolean
}

export const Input = ({
  value,
  onChange,
  placeholder,
  onKeyDown,
  onBlur,
  error,
  disabled,
}: InputProps) => {
  const inputRef = useRef<HTMLInputElement>(null)

  return (
    <div className="w-full space-y-2">
      <div
        className={[
          'flex items-center gap-3 px-4 py-3.5',
          'bg-white/[0.03] rounded-xl',
          'border transition-all duration-200',
          error
            ? 'border-red-500/60 ring-2 ring-red-500/20'
            : 'border-white/[0.08] focus-within:border-[#FF4500]/60 focus-within:ring-2 focus-within:ring-[#FF4500]/15',
        ].join(' ')}
      >
        <Icons.Link size={16} className="text-zinc-600 shrink-0" />
        <input
          ref={inputRef}
          type="text"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder}
          onKeyDown={onKeyDown}
          onBlur={onBlur}
          disabled={disabled}
          className={[
            'flex-1 bg-transparent text-white text-sm',
            'placeholder:text-zinc-600',
            'focus:outline-none disabled:opacity-50',
          ].join(' ')}
        />
        {value && !disabled && (
          <button
            type="button"
            onClick={() => { onChange(''); inputRef.current?.focus() }}
            className="text-zinc-600 hover:text-zinc-400 transition-colors shrink-0"
          >
            <Icons.Close size={14} />
          </button>
        )}
      </div>
      {error && (
        <p className="flex items-center gap-1.5 text-xs text-red-400 px-1">
          <Icons.AlertCircle size={12} />
          {error}
        </p>
      )}
    </div>
  )
}
