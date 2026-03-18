export const Footer = () => (
  <footer className="py-8 px-5 border-t border-white/[0.04]">
    <div className="max-w-5xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-2">
      <p className="text-xs text-zinc-600">
        Powered by{' '}
        <span className="text-zinc-500">yt-dlp</span>
      </p>
      <a
        href="https://brandonkamga.com"
        target="_blank"
        rel="noopener noreferrer"
        className="text-xs text-zinc-600 hover:text-zinc-400 transition-colors"
      >
        Built by <span className="text-zinc-400">Brandon Kamga</span>
      </a>
    </div>
  </footer>
)
