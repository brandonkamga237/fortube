import { Icons } from '../icons'

export const Header = () => (
  <header className="fixed top-0 inset-x-0 z-50 h-14 flex items-center px-5">
    {/* Blur backdrop */}
    <div className="absolute inset-0 bg-[#080808]/80 backdrop-blur-md border-b border-white/[0.04]" />

    <div className="relative w-full max-w-5xl mx-auto flex items-center justify-between">
      <a href="/" className="flex items-center gap-2.5 group">
        <Icons.Logo size={26} />
        <span className="text-[15px] font-semibold tracking-tight text-white">
          For<span className="text-[#FF4500]">Tube</span>
        </span>
      </a>

      <a
        href="https://github.com"
        target="_blank"
        rel="noopener noreferrer"
        className="hidden sm:flex items-center gap-1.5 text-xs text-zinc-500 hover:text-zinc-300 transition-colors"
      >
        Open source
        <Icons.ArrowRight size={12} />
      </a>
    </div>
  </header>
)
