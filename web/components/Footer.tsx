export default function Footer() {
  return (
    <footer className="mt-24 border-t border-border">
      <div className="mx-auto flex max-w-6xl flex-col gap-2 px-6 py-8 text-sm text-muted sm:flex-row sm:justify-between">
        <p>
          mimo-codex-review · Built with Claude Opus, runs anywhere with an OpenAI-compatible API.
        </p>
        <p>
          <a href="https://github.com/zakahadi/mimo-codex-review" className="hover:text-fg">
            github.com/zakahadi/mimo-codex-review
          </a>
        </p>
      </div>
    </footer>
  );
}
