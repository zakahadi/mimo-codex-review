import Link from "next/link";
import NavBar from "@/components/NavBar";
import Footer from "@/components/Footer";

export default function Home() {
  return (
    <>
      <NavBar />
      <main className="mx-auto max-w-6xl px-6">
        {/* Hero */}
        <section className="py-24 text-center">
          <div className="mb-3 inline-block rounded-full border border-border bg-card px-3 py-1 text-xs uppercase tracking-widest text-muted">
            Multi-agent AI Code Review · OpenAI-compatible
          </div>
          <h1 className="mt-4 text-4xl font-bold leading-tight sm:text-6xl">
            <span className="gradient-text">Decision-grade</span> reviews
            <br /> for every pull request.
          </h1>
          <p className="mx-auto mt-6 max-w-2xl text-lg text-muted">
            mimo-codex-review pipes a PR through four specialised agents — <b>Scout</b>,{" "}
            <b>Static</b>, <b>Review</b>, <b>Synthesis</b> — and produces a markdown brief
            with a band, score, and prioritised fix list. Every LLM call is tracked in a
            local SQLite DB.
          </p>
          <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
            <Link href="/builder" className="btn btn-primary">Try the demo →</Link>
            <Link href="/examples" className="btn btn-ghost">See real reviews</Link>
            <a
              href="https://github.com/zakahadi/mimo-codex-review"
              target="_blank"
              rel="noreferrer"
              className="btn btn-ghost"
            >
              View on GitHub
            </a>
          </div>
        </section>

        {/* MiMo banner */}
        <section className="card mt-2 px-6 py-6">
          <div className="flex flex-col items-start gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h3 className="text-lg font-semibold">
                Designed to run on Xiaomi <span className="gradient-text">MiMo</span>.
              </h3>
              <p className="mt-1 text-sm text-muted">
                Provider-agnostic. The reference run uses Anthropic Claude Opus, but you
                can switch to MiMo by changing two environment variables — no code edits.
              </p>
            </div>
            <pre className="w-full overflow-x-auto rounded-lg border border-border bg-bg p-4 text-xs text-muted sm:w-auto">
{`# .env — switch the provider
LLM_BASE_URL=https://platform.xiaomimimo.com/v1
LLM_MODEL=mimo-v2.5
LLM_API_KEY=mm-your-key`}
            </pre>
          </div>
        </section>

        {/* Pipeline */}
        <section className="py-20">
          <h2 className="text-center text-3xl font-bold">How the pipeline works</h2>
          <p className="mx-auto mt-3 max-w-2xl text-center text-muted">
            Two deterministic agents collect verified facts. Two LLM agents reason over
            typed Pydantic contracts — never raw diffs. The model is constrained to
            reason, not invent.
          </p>
          <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[
              {
                step: "1",
                name: "Scout",
                kind: "deterministic",
                blurb:
                  "Pulls git diff or GitHub PR. Detects language, lists files, extracts hunks. Runs zero LLM calls.",
              },
              {
                step: "2",
                name: "Static",
                kind: "deterministic",
                blurb:
                  "Runs ruff + bandit on Python files. Normalises issues into typed StaticFinding records.",
              },
              {
                step: "3",
                name: "Review",
                kind: "LLM",
                blurb:
                  "Reasons over the typed snapshot. Returns a band (clean / nits / block), score, and ranked issues.",
              },
              {
                step: "4",
                name: "Synthesis",
                kind: "LLM",
                blurb:
                  "Drafts a markdown brief in the voice of a senior reviewer: direct, evidence-led, ready to copy.",
              },
            ].map((a) => (
              <div key={a.step} className="card p-5">
                <div className="text-xs uppercase tracking-widest text-muted">
                  step {a.step} · {a.kind}
                </div>
                <h3 className="mt-2 text-xl font-semibold gradient-text">{a.name}</h3>
                <p className="mt-2 text-sm text-muted">{a.blurb}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Proof */}
        <section className="py-12">
          <h2 className="text-center text-3xl font-bold">Proof bundle</h2>
          <p className="mx-auto mt-3 max-w-2xl text-center text-muted">
            The repository ships with a populated tracker DB and six real markdown
            reviews. No mocks.
          </p>
          <div className="mt-8 grid gap-4 sm:grid-cols-3">
            <Stat label="LLM calls tracked" value="12" />
            <Stat label="Tokens consumed" value="14,214" />
            <Stat label="PRs reviewed" value="6" />
            <Stat label="Tests passing" value="29" />
            <Stat label="Average call latency" value="3.2s" />
            <Stat label="Average tokens / PR" value="2,369" />
          </div>
          <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
            <Link href="/examples" className="btn btn-primary">Open examples</Link>
            <a
              href="https://github.com/zakahadi/mimo-codex-review/raw/main/docs/Proof_bundle.zip"
              className="btn btn-ghost"
            >
              Download proof bundle (.zip)
            </a>
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="card p-5 text-center">
      <div className="text-3xl font-bold gradient-text">{value}</div>
      <div className="mt-1 text-xs uppercase tracking-widest text-muted">{label}</div>
    </div>
  );
}
