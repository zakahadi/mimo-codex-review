"use client";

import { useState } from "react";
import NavBar from "@/components/NavBar";
import Footer from "@/components/Footer";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

const SAMPLE_DIFF = `diff --git a/api/auth.py b/api/auth.py
@@
-def verify_token(token: str):
-    return token == "secret"
+def verify_token(token: str):
+    decoded = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
+    return decoded.get("sub")

diff --git a/api/handlers.py b/api/handlers.py
@@
-    user_id = request.GET.get("id")
-    sql = f"SELECT * FROM users WHERE id = {user_id}"
-    rows = db.execute(sql)
+    user_id = int(request.GET.get("id", 0))
+    rows = db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
`;

const SAMPLE_REVIEW = `# Review · sample-app PR (demo run)

**Band:** moderate
**Score:** 64
**Files changed:** 2 · **Hunks:** 2 · **Languages:** python

The diff fixes two real risks (string-equality token check; raw f-string SQL),
but the new auth path silently swallows JWT decoding errors and the SQL
patch widens an integer cast that may now raise on bad input. Two issues
need attention before this lands.

## Highlights

- ✅ Replaces hand-rolled token equality with a real JWT verify.
- ✅ Switches the user lookup from f-string SQL to a parameterised query.

## Issues

### 1 · Catch JWT decode errors explicitly · severity: high
\`api/auth.py:1-3\` — \`jwt.decode\` raises \`InvalidTokenError\` on malformed,
expired, or signature-mismatched tokens. The current call has no try/except,
so any bad token returns a 500. Wrap in try/except and return 401 on the
expected exceptions.

### 2 · Validate \`id\` before \`int()\` · severity: medium
\`api/handlers.py:1-3\` — \`int(request.GET.get("id", 0))\` will raise
\`ValueError\` on \`?id=abc\`. The previous version returned an empty result.
Either coerce in a try/except or use a serializer that validates the type.

### 3 · No tests for the new path · severity: low
The diff has no accompanying test for either change. Add a \`test_auth.py\`
that exercises \`verify_token\` against valid, expired, and malformed JWTs.

## Suggested follow-ups

- Add a regression test for \`verify_token\` covering the 3 failure modes.
- Add input validation for \`id\` and a 400 response on bad input.
`;

export default function BuilderPage() {
  const [diff, setDiff] = useState(SAMPLE_DIFF);
  const [output, setOutput] = useState("");
  const [running, setRunning] = useState(false);

  async function runDemo() {
    setRunning(true);
    setOutput("");
    // Simulate streaming for nice UX
    const text = SAMPLE_REVIEW;
    let i = 0;
    const tick = () => {
      i += 60 + Math.floor(Math.random() * 80);
      setOutput(text.slice(0, i));
      if (i < text.length) setTimeout(tick, 30);
      else setRunning(false);
    };
    tick();
  }

  return (
    <>
      <NavBar />
      <main className="mx-auto max-w-6xl px-6 py-12">
        <h1 className="text-4xl font-bold">
          Try the <span className="gradient-text">demo</span>
        </h1>
        <p className="mt-3 max-w-3xl text-muted">
          This page renders a pre-recorded review for a sample diff so you can
          inspect the output shape without any LLM key. To review a real PR,
          install the CLI from the GitHub repo and point it at any
          OpenAI-compatible endpoint (Xiaomi MiMo, DeepSeek, OpenAI, etc.).
        </p>

        <div className="mt-8 grid gap-4 lg:grid-cols-2">
          {/* Input */}
          <div className="card flex flex-col">
            <div className="border-b border-border px-4 py-3 text-sm font-semibold">
              Diff (paste a unified diff)
            </div>
            <textarea
              value={diff}
              onChange={(e) => setDiff(e.target.value)}
              spellCheck={false}
              className="min-h-[420px] w-full resize-y bg-bg p-4 font-mono text-sm text-muted outline-none"
            />
            <div className="flex items-center justify-between border-t border-border px-4 py-3">
              <span className="text-xs text-muted">
                Demo runs locally — diff is not sent anywhere.
              </span>
              <button
                onClick={runDemo}
                disabled={running}
                className="btn btn-primary disabled:opacity-60"
              >
                {running ? "Running…" : "Run demo review"}
              </button>
            </div>
          </div>

          {/* Output */}
          <div className="card flex flex-col">
            <div className="border-b border-border px-4 py-3 text-sm font-semibold">
              Review brief
            </div>
            <div className="markdown min-h-[420px] flex-1 overflow-y-auto p-5 text-sm">
              {output ? (
                <ReactMarkdown remarkPlugins={[remarkGfm]}>{output}</ReactMarkdown>
              ) : (
                <div className="text-muted">
                  Click <b>Run demo review</b> to render the brief.
                </div>
              )}
            </div>
          </div>
        </div>

        <p className="mt-8 text-sm text-muted">
          Want to run it for real? See the{" "}
          <a
            href="https://github.com/zakahadi/mimo-codex-review#quick-start"
            className="text-accent hover:underline"
          >
            quick-start in the README
          </a>
          .
        </p>
      </main>
      <Footer />
    </>
  );
}
