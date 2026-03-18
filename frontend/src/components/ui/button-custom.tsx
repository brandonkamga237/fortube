import type { ReactNode } from 'react'

type Variant = 'primary' | 'secondary' | 'ghost' | 'danger'

interface ButtonProps {
  children: ReactNode
  onClick?: () => void
  variant?: Variant
  className?: string
  disabled?: boolean
  type?: 'button' | 'submit'
}

export const Button = ({
  children,
  onClick,
  variant = 'primary',
  className = '',
  disabled = false,
  type = 'button',
}: ButtonProps) => {
  const base = [
    'relative inline-flex items-center justify-center gap-2',
    'px-6 py-3 rounded-xl font-medium text-sm',
    'transition-all duration-200 ease-out',
    'disabled:opacity-40 disabled:cursor-not-allowed disabled:pointer-events-none',
    'overflow-hidden select-none',
  ].join(' ')

  const variants: Record<Variant, string> = {
    primary: [
      'text-white',
      'bg-gradient-to-r from-[#FF4500] to-[#FF6B35]',
      'shadow-[0_1px_0_0_rgba(255,255,255,0.1)_inset,0_0_0_1px_rgba(255,69,0,0.4)]',
      'hover:brightness-110 hover:scale-[1.02] hover:shadow-[0_0_20px_rgba(255,69,0,0.35)]',
      'active:scale-[0.99]',
    ].join(' '),
    secondary: [
      'text-zinc-300 bg-zinc-900',
      'border border-white/[0.08]',
      'hover:text-white hover:bg-zinc-800 hover:border-white/[0.14]',
    ].join(' '),
    ghost: [
      'text-zinc-400',
      'hover:text-white hover:bg-white/[0.05]',
    ].join(' '),
    danger: [
      'text-white bg-red-500/90',
      'hover:bg-red-500 hover:scale-[1.02]',
    ].join(' '),
  }

  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      className={`${base} ${variants[variant]} ${className}`}
    >
      {/* Shine on primary */}
      {variant === 'primary' && (
        <span className="absolute inset-0 overflow-hidden rounded-xl pointer-events-none">
          <span className="absolute -inset-y-px -left-4 w-1/3 h-full bg-gradient-to-r from-transparent via-white/20 to-transparent skew-x-[-15deg] group-hover:animate-shine" />
        </span>
      )}
      {children}
    </button>
  )
}
