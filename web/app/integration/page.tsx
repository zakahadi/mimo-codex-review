import NavBar from "@/components/NavBar";
import Footer from "@/components/Footer";

export default function IntegrationPage() {
  return (
    <>
      <NavBar />
      <main className="mx-auto max-w-3xl px-6 py-12">
        <h1 className="text-4xl font-bold">
          Run on <span className="gradient-text">Xiaomi MiMo</span>
        </h1>
        <p className="mt-3 text-muted">
          mimo-codex-review uses a single OpenAI-compatible client for every LLM call.
          Switching providers is a two-line config change — no code edits, no Python
          changes.
        </p>

        <h2 className="mt-10 text-2xl font-bold">1. Edit your .env</h2>
        <pre className="mt-3 overflow-x-auto rounded-lg border border-border bg-card p-4 text-sm">
{`# .env
LLM_BASE_URL=https://platform.xiaomimimo.com/v1
LLM_MODEL=mimo-v2.5
LLM_API_KEY=mm-your-key`}
        </pre>
        <p className="mt-3 text-sm text-muted">
          Variables consumed by{" "}
          <code className="rounded bg-card px-1">src/mimo_review/llm.py</code>. Anything
          that speaks the OpenAI v1 chat-completions protocol works.
        </p>

        <h2 className="mt-10 text-2xl font-bold">2. Run a review</h2>
        <pre className="mt-3 overflow-x-auto rounded-lg border border-border bg-card p-4 text-sm">
{`mimo-review review --pr https://github.com/<owner>/<repo>/pull/<n>`}
        </pre>

        <h2 className="mt-10 text-2xl font-bold">3. Inspect the run</h2>
        <pre className="mt-3 overflow-x-auto rounded-lg border border-border bg-card p-4 text-sm">
{`mimo-review stats        # tokens by agent / model / day
mimo-review report       # daily markdown summary`}
        </pre>

        <h2 className="mt-10 text-2xl font-bold">Other compatible providers</h2>
        <p className="mt-3 text-sm text-muted">
          Same code, different env. Tested combinations:
        </p>
        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          {[
            { name: "Xiaomi MiMo", base: "https://platform.xiaomimimo.com/v1", model: "mimo-v2.5" },
            { name: "DeepSeek", base: "https://api.deepseek.com/v1", model: "deepseek-chat" },
            { name: "OpenAI", base: "https://api.openai.com/v1", model: "gpt-4o-mini" },
            { name: "Together", base: "https://api.together.xyz/v1", model: "meta-llama/Llama-3.1-70B-Instruct-Turbo" },
            { name: "OpenRouter", base: "https://openrouter.ai/api/v1", model: "anthropic/claude-3.5-sonnet" },
            { name: "Local vLLM / llama.cpp", base: "http://localhost:8000/v1", model: "any-served-model" },
          ].map((p) => (
            <div key={p.name} className="card p-4 text-sm">
              <div className="font-semibold">{p.name}</div>
              <div className="mt-2 text-muted">
                <div>
                  <code className="rounded bg-bg px-1">{p.base}</code>
                </div>
                <div className="mt-1">
                  <code className="rounded bg-bg px-1">{p.model}</code>
                </div>
              </div>
            </div>
          ))}
        </div>

        <p className="mt-10 text-sm text-muted">
          Reference reviews in{" "}
          <a href="/examples" className="text-accent hover:underline">/examples</a>{" "}
          were generated using Anthropic Claude Opus. Re-running them on MiMo or any
          other provider does not require a code change.
        </p>
      </main>
      <Footer />
    </>
  );
}
