import Link from "next/link";

export default function NavBar() {
  return (
    <header className="sticky top-0 z-30 border-b border-border bg-bg/80 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
        <Link href="/" className="flex items-center gap-2 font-bold">
          <span className="gradient-text">mimo-codex-review</span>
        </Link>
        <nav className="flex items-center gap-5 text-sm">
          <Link href="/" className="text-muted hover:text-fg">Home</Link>
          <Link href="/examples" className="text-muted hover:text-fg">Examples</Link>
          <Link href="/builder" className="text-muted hover:text-fg">Try Demo</Link>
          <Link href="/integration" className="text-muted hover:text-fg">MiMo Integration</Link>
          <a
            href="https://github.com/zakahadi/mimo-codex-review"
            className="rounded-full border border-border px-3 py-1 text-fg hover:bg-card"
            target="_blank"
            rel="noreferrer"
          >
            GitHub
          </a>
        </nav>
      </div>
    </header>
  );
}
