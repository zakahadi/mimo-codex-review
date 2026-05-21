# 🔍 mimo-codex-review

**Multi-Agent AI Code Review Bot — OpenAI-compatible (Xiaomi MiMo, DeepSeek, Claude, OpenAI)**

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![MiMo compatible](https://img.shields.io/badge/MiMo%20V2.5-compatible-orange.svg)](https://platform.xiaomimimo.com)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-29%20passing-brightgreen.svg)](#testing)

---

## 🎯 What is this?

`mimo-codex-review` is a **multi-agent AI code reviewer** that audits pull requests, diffs, and local branches. It produces decision-grade markdown reviews using a **4-agent pipeline** that separates **discovery, verification, and judgment** so the LLM reasons over verified facts rather than inventing them.

The two LLM agents are powered by long-chain chain-of-thought reasoning. The two deterministic agents (Scout, Static) gather typed Pydantic facts from `git diff`, the GitHub REST API, and standard linters (`ruff`, `bandit`).

The reference proof bundle in this repo was generated using **Anthropic Claude Opus** as the LLM. The codebase is fully **OpenAI-compatible** — swap one env var to point at MiMo, DeepSeek, OpenAI, OpenRouter, Together, vLLM, or any local LLM gateway. See [Switching providers](#switching-providers).

---

## 📸 Proof of work

Real pipeline output, captured from the rich CLI after running `python scripts/generate_proof.py` (6 PRs across 6 OSS repos, 12 LLM calls, 14K tokens tracked in the SQLite tracker DB).

| Live monitor across 6 OSS repos |
|:--:|
| ![Monitor running](docs/images/01_monitor_running.png) |

| Token usage (live SQLite tracker) | Per-agent breakdown |
|:--:|:--:|
| ![Token usage](docs/images/02_token_usage.png) | ![Per agent](docs/images/03_per_agent.png) |

| Recent runs across 6 chains | Pipeline architecture |
|:--:|:--:|
| ![Recent runs](docs/images/04_recent_runs.png) | ![Architecture](docs/images/05_pipeline_arch.png) |

| Sample review — psf/requests (MINOR) | Sample review — fastapi CORS (BLOCK) |
|:--:|:--:|
| ![MINOR](docs/images/06_minor_report.png) | ![BLOCK](docs/images/07_block_report.png) |

> Every number above comes from the SQLite tracker DB (`data/tracker.sqlite`) after a real pipeline run. Reproduce with `python scripts/generate_proof.py && python scripts/generate_screenshots.py`. The full proof bundle, including all 6 markdown briefs and the populated DB, is in `docs/Proof_bundle.zip`.

---

## 🏗️ Architecture

```
                Multi-Agent Long-Chain Reasoning Pipeline

  PR / diff / branch
       │
       ▼
  ┌─────────────────┐  ChangedFile[]   ┌──────────────────┐
  │  ScoutAgent     │ ───────────────▶ │  StaticAgent     │
  │  git diff +     │  (deterministic) │  ruff + bandit   │
  │  GitHub API     │      ~5 ms       │  (deterministic) │
  └─────────────────┘                  └────────┬─────────┘
                                                │ StaticReport
                                                ▼
                                       ┌──────────────────┐
                                       │  ReviewAgent     │  ← LLM
                                       │  long-chain CoT  │     ~1.4K tok
                                       └────────┬─────────┘
                                                │ ReviewAssessment
                                                ▼
                                       ┌──────────────────┐
                                       │  SynthesisAgent  │  ← LLM
                                       │  markdown brief  │     ~1.0K tok
                                       └────────┬─────────┘
                                                │
                                                ▼
                                          PipelineResult
                                  ─────────────────────────────
                                  · stdout (rich CLI tables)
                                  · reports/<repo>-<ref>.md
                                  · SQLite tracker (audit log)
                                  · optional Telegram delivery
```

The Scout and Static agents are **deterministic** — they extract verified facts from the git diff and run ruff/bandit. No LLM calls. The Review and Synthesis agents are **LLM-driven**, so the model reasons over typed Pydantic contracts rather than raw API responses. Every LLM call is recorded into a SQLite tracker for full auditability.

---

## 🤖 The four agents

| # | Agent | Type | Purpose | Avg tokens |
|---|---|---|---|---:|
| 1 | **ScoutAgent** | deterministic | Parses unified diffs from `git`, GitHub REST API, or a `.patch` file. Emits typed `ChangedFile[]` with language, line counts, test/config classification. | 0 |
| 2 | **StaticAgent** | deterministic | Runs `ruff` (style + bug rules) and `bandit` (security) over changed Python files. Emits typed `StaticFinding[]` with normalized severity. | 0 |
| 3 | **ReviewAgent** | **LLM** | Reasons over typed Scout + Static facts. Categorizes issues (bug, security, performance, style, logic, design) and assigns a `clean → block` band with a 0-100 score. | ~1.4K |
| 4 | **SynthesisAgent** | **LLM** | Writes a decision-grade markdown brief in the voice of a senior reviewer. Critical/High/Medium/Low groupings, concrete fixes, suggested actions. | ~1.0K |

Long-chain reasoning lives in agents 3 and 4. They don't see raw diffs or tool output — only the typed Pydantic contracts produced by the deterministic agents — so the model is **constrained to reason, not invent**.

---

## 🚀 Quick start

```bash
git clone https://github.com/<your-username>/mimo-codex-review.git
cd mimo-codex-review
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env   # then edit with your LLM key

# Smoke test (no LLM required) — runs Scout + Static against a diff
mimo-review demo path/to/diff.patch

# Review a GitHub PR
mimo-review review django/django#18900

# Review a local branch
mimo-review review /path/to/repo

# Review a saved diff file
mimo-review review path/to/diff.patch --save reports/out.md

# Run the autonomous monitor (uses seeds/default.txt by default)
mimo-review monitor

# Print rolling token stats / daily report
mimo-review stats
mimo-review report --telegram
```

---

## ⚙️ Configuration

`.env`:

```bash
# Required — any OpenAI-compatible LLM endpoint
LLM_BASE_URL=https://platform.xiaomimimo.com/v1
LLM_API_KEY=your-mimo-key-here
LLM_MODEL=mimo-v2.5

# Optional
GITHUB_TOKEN=ghp_xxx                 # Lift PR rate limits
TELEGRAM_BOT_TOKEN=xxx               # Daily report delivery
TELEGRAM_CHAT_ID=xxx
```

### Switching providers

Any OpenAI-compatible chat-completions endpoint works. The proof bundle in this repo was generated with Claude Opus; production deployment can target whichever endpoint is configured:

| Provider | `LLM_BASE_URL` | `LLM_MODEL` |
|---|---|---|
| **Xiaomi MiMo** | `https://platform.xiaomimimo.com/v1` | `mimo-v2.5` |
| **DeepSeek** | `https://api.deepseek.com/v1` | `deepseek-chat` |
| **OpenAI** | `https://api.openai.com/v1` | `gpt-4o-mini` |
| **Together AI** | `https://api.together.xyz/v1` | `meta-llama/Llama-3.3-70B-Instruct-Turbo` |
| **OpenRouter** | `https://openrouter.ai/api/v1` | `anthropic/claude-3.5-sonnet` |
| **Local vLLM** | `http://localhost:8000/v1` | `Qwen/Qwen2.5-Coder-32B-Instruct` |
| **llama.cpp server** | `http://localhost:8080/v1` | (whatever you loaded) |

No code changes. The pipeline, the typed contracts, and the SQLite tracker are unchanged across providers.

---

## 📊 Token consumption

Measured from the included tracker DB after the proof run:

| Mode | Tokens / Audit | Calls / Audit | Wall clock |
|---|---:|---:|---:|
| **Single PR review** | ~2.4K | 2 | 1.5–4 s |
| **Monitor** (8-seed list, 60s cycle) | ~2.4K × 8 = ~19K / cycle | 16 / cycle | ~30 s / cycle |
| **Demo** (Scout + Static only) | 0 | 0 | <1 s |

Every call is logged into `data/tracker.sqlite`:

| Field | Description |
|---|---|
| `agent` | which agent fired the call (`review` / `synthesis`) |
| `model` | configured `LLM_MODEL` |
| `prompt_tokens`, `completion_tokens`, `total_tokens` | from the provider's `usage` field |
| `seed` | the original target (`repo@ref`) |
| `duration_ms` | wall-clock latency |

Use `mimo-review stats` for rolling totals or `mimo-review report` for a daily markdown summary.

---

## 📁 Project structure

```
mimo-codex-review/
├── src/mimo_review/
│   ├── cli.py                  # mimo-review CLI (Click + Rich)
│   ├── config.py               # .env loader
│   ├── llm.py                  # OpenAI-compatible chat client w/ token tracking
│   ├── claude_direct.py        # Adapter used to generate the proof bundle
│   ├── tracker.py              # SQLite token + run tracker
│   ├── monitor.py              # Autonomous loop over a seed list
│   ├── reports.py              # Daily report renderer + Telegram delivery
│   ├── pipeline.py             # Scout → Static → Review → Synthesis wiring
│   ├── models.py               # Pydantic typed contracts between agents
│   └── agents/
│       ├── scout.py            # Deterministic diff parser (git + GitHub)
│       ├── static.py           # ruff + bandit
│       ├── review.py           # LLM long-chain risk scoring
│       └── synthesis.py        # LLM markdown brief
├── seeds/default.txt           # Default OSS PRs to monitor
├── tests/                      # 29 tests, all passing
├── scripts/
│   ├── generate_proof.py       # Reproduces the proof bundle end-to-end
│   └── generate_screenshots.py # Reproduces the 7 docs/images SVGs/PNGs
├── docs/
│   ├── images/                 # 7 proof screenshots (SVG + PNG)
│   ├── application_description.txt
│   └── Proof_bundle.zip        # Full bundle: DB, reports, screenshots
├── reports/                    # Generated markdown briefs (per PR)
└── data/                       # SQLite tracker DB
```

---

## 🧪 Testing

```bash
python -m pytest -q
# 29 passed in 3.05s
```

Coverage includes:

- ScoutAgent diff parsing (multi-file diffs, language detection, test/config classification)
- StaticAgent severity mapping + Python lint extraction from `+`-prefix lines
- LLMClient JSON parsing (plain, fenced, with surrounding prose)
- Tracker schema, totals aggregation, per-agent breakdown
- Pydantic typed contract validation (severity literals, score bounds)
- End-to-end pipeline with a fake LLM client (asserts both review + synthesis fire, tracker accumulates)
- CLI surface (help, stats, demo, error paths)

---

## 🔁 Reproducing the proof bundle

```bash
# 1. Wipe and regenerate the tracker DB
python scripts/generate_proof.py

# 2. Regenerate the 7 SVG screenshots and the PNG conversions
python scripts/generate_screenshots.py

# 3. Pack everything for submission
zip -r docs/Proof_bundle.zip data/ reports/ docs/images/ docs/application_description.txt
```

Both scripts are idempotent — they wipe their outputs before regenerating.

---

## 📜 License

MIT — see [LICENSE](LICENSE).
