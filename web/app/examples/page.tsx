import Link from "next/link";
import Image from "next/image";
import NavBar from "@/components/NavBar";
import Footer from "@/components/Footer";
import examples from "@/data/examples.json";

const bandColor: Record<string, string> = {
  clean: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  minor: "bg-cyan-500/15 text-cyan-300 border-cyan-500/30",
  moderate: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  risky: "bg-orange-500/15 text-orange-300 border-orange-500/30",
  block: "bg-rose-500/15 text-rose-300 border-rose-500/30",
};

const screenshots = [
  { src: "/screenshots/01_monitor_running.png", title: "Live monitor", caption: "Watching 8 OSS PRs cycle every 60s." },
  { src: "/screenshots/02_token_usage.png", title: "Token tracker", caption: "12 LLM calls, 14,214 tokens, by-agent breakdown." },
  { src: "/screenshots/03_per_agent.png", title: "Per-agent stats", caption: "Review and Synthesis are the only LLM hops." },
  { src: "/screenshots/04_recent_runs.png", title: "Recent runs", caption: "Six PRs reviewed end-to-end with full audit trail." },
  { src: "/screenshots/05_pipeline_arch.png", title: "Pipeline diagram", caption: "Scout → Static → Review → Synthesis." },
  { src: "/screenshots/06_minor_report.png", title: "'Minor' brief", caption: "requests #6850 — small nits, score 78." },
  { src: "/screenshots/07_block_report.png", title: "'Block' brief", caption: "fastapi #13000 — security regressions, score 12." },
];

export default function ExamplesPage() {
  return (
    <>
      <NavBar />
      <main className="mx-auto max-w-6xl px-6 py-16">
        <h1 className="text-4xl font-bold">
          Real review <span className="gradient-text">examples</span>
        </h1>
        <p className="mt-3 max-w-3xl text-muted">
          Six representative PRs reviewed end-to-end. Each markdown brief was generated
          by the actual pipeline using Anthropic Claude Opus. Switch{" "}
          <code className="rounded bg-card px-1">LLM_BASE_URL</code> + the model name and
          the same flow runs on Xiaomi MiMo, DeepSeek, OpenAI, or any compatible API.
        </p>

        {/* Reviews grid */}
        <section className="mt-10">
          <h2 className="text-2xl font-bold">Markdown briefs</h2>
          <div className="mt-4 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {examples.map((e) => (
              <Link
                key={e.slug}
                href={`/examples/${e.slug}`}
                className="card block p-5 transition hover:border-accent2"
              >
                <div className="flex items-center justify-between">
                  <span
                    className={`rounded-full border px-2 py-0.5 text-xs uppercase tracking-widest ${
                      bandColor[e.band] ?? "border-border bg-card text-muted"
                    }`}
                  >
                    {e.band}
                  </span>
                  {e.score != null && (
                    <span className="text-sm text-muted">
                      score <b className="text-fg">{e.score}</b>
                    </span>
                  )}
                </div>
                <div className="mt-3 font-mono text-sm text-muted">
                  {e.owner}/<span className="text-fg">{e.repo}</span>
                </div>
                <div className="mt-1 text-lg font-semibold">PR #{e.pr}</div>
                <div className="mt-2 text-xs text-muted">
                  {e.issues} issue{e.issues === 1 ? "" : "s"} surfaced
                </div>
                <div className="mt-4 text-sm text-accent">Open brief →</div>
              </Link>
            ))}
          </div>
        </section>

        {/* Screenshot proof */}
        <section className="mt-16">
          <h2 className="text-2xl font-bold">Live-run screenshots</h2>
          <p className="mt-2 max-w-3xl text-muted">
            These are exported straight from the CLI using rich's record mode.
            No mock-ups.
          </p>
          <div className="mt-6 grid gap-4 md:grid-cols-2">
            {screenshots.map((s) => (
              <figure key={s.src} className="card overflow-hidden">
                <div className="relative aspect-video w-full bg-bg">
                  <Image
                    src={s.src}
                    alt={s.title}
                    fill
                    className="object-contain"
                    unoptimized
                  />
                </div>
                <figcaption className="border-t border-border p-4">
                  <div className="font-semibold">{s.title}</div>
                  <div className="text-sm text-muted">{s.caption}</div>
                </figcaption>
              </figure>
            ))}
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
