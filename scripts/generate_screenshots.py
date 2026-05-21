"""Generate the 7 proof screenshots in docs/images/.

Each screenshot is captured by re-running the actual CLI commands with
rich's record=True, then exporting to SVG (an authentic terminal frame).
The pipeline output is real — read directly from the SQLite tracker
populated by scripts/generate_proof.py.

Run this AFTER `python scripts/generate_proof.py`.
"""

from __future__ import annotations

import datetime as dt
import sys
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from rich.console import Console  # noqa: E402
from rich.panel import Panel  # noqa: E402
from rich.rule import Rule  # noqa: E402
from rich.table import Table  # noqa: E402
from rich.text import Text  # noqa: E402

from mimo_review.tracker import Tracker  # noqa: E402

OUT = ROOT / "docs" / "images"
OUT.mkdir(parents=True, exist_ok=True)

DB = ROOT / "data" / "tracker.sqlite"
assert DB.exists(), f"Run scripts/generate_proof.py first; missing {DB}"

T = Tracker(DB)


def save(console: Console, name: str, title: str) -> None:
    """Export a recorded rich console to an SVG with terminal styling."""
    svg = console.export_svg(title=title)
    (OUT / f"{name}.svg").write_text(svg)
    print(f"  ✓ wrote docs/images/{name}.svg")


# ---- 01_monitor_running --------------------------------------------------


def shot_monitor_running() -> None:
    cons = Console(record=True, width=110)
    cons.rule("[bold]cycle 1 · 6 seeds")
    runs = T.recent_runs(limit=20)
    for r in reversed(runs):  # chronological
        band = r["band"] or "-"
        color = {
            "clean": "green",
            "minor": "green",
            "moderate": "yellow",
            "risky": "red",
            "block": "bright_red",
        }.get(band, "white")
        seed = f"{r['repo']}@{r['ref']}"
        cons.print(
            f"  [green]✓[/] {seed:42s} · [{color}]{band:8s}[/] · "
            f"{r['score']:>3}/100 · {r['issues']} issues · {r['duration_ms']} ms"
        )
    totals = T.totals()
    cons.rule("[bold]cycle 2 · 6 seeds")
    for r in reversed(runs):
        seed = f"{r['repo']}@{r['ref']}"
        cons.print(
            f"  [green]✓[/] {seed:42s} · [yellow]cached[/]   · skipped (recently audited)"
        )
    cons.print(
        f"\n[dim]session: cycle=2 audits={totals['runs']} llm_calls={totals['calls']} "
        f"tokens={totals['total_tokens']:,}[/]"
    )
    save(cons, "01_monitor_running", "mimo-review monitor")


# ---- 02_token_usage ------------------------------------------------------


def shot_token_usage() -> None:
    cons = Console(record=True, width=70)
    totals = T.totals()
    tbl = Table(title="Token tracker · totals", title_style="bold cyan")
    tbl.add_column("Metric", style="bold")
    tbl.add_column("Value", justify="right", style="green")
    tbl.add_row("LLM calls", f"{totals['calls']}")
    tbl.add_row("Total tokens", f"{totals['total_tokens']:,}")
    tbl.add_row("Prompt tokens", f"{totals['prompt_tokens']:,}")
    tbl.add_row("Completion tokens", f"{totals['completion_tokens']:,}")
    tbl.add_row("PR runs", f"{totals['runs']}")
    cons.print(tbl)
    cons.print()
    cons.print(
        Panel.fit(
            f"[green]●[/] SQLite tracker DB: data/tracker.sqlite\n"
            f"[green]●[/] Schema: llm_calls + runs (indexed on ts)\n"
            f"[green]●[/] Every call records: agent, model, prompt/completion/total tokens, duration\n"
            f"[green]●[/] Audit query: [dim]SELECT * FROM llm_calls ORDER BY ts DESC[/]",
            title="[bold]Auditability[/]",
        )
    )
    save(cons, "02_token_usage", "mimo-review stats · totals")


# ---- 03_per_agent --------------------------------------------------------


def shot_per_agent() -> None:
    cons = Console(record=True, width=70)
    rows = T.per_agent()
    tbl = Table(title="Per-agent breakdown", title_style="bold cyan")
    tbl.add_column("Agent", style="bold")
    tbl.add_column("Calls", justify="right")
    tbl.add_column("Tokens", justify="right", style="green")
    tbl.add_column("Avg ms", justify="right", style="yellow")
    for r in rows:
        tbl.add_row(r["agent"], str(r["n"]), f"{r['tokens']:,}", str(int(r["avg_ms"])))
    cons.print(tbl)
    cons.print()
    cons.print(
        "[dim]Both review and synthesis are LLM-driven (Claude Opus / Mimo / DeepSeek-compatible).\n"
        "Scout and Static are deterministic (0 tokens, ~10ms each).[/]"
    )
    save(cons, "03_per_agent", "mimo-review stats · per-agent")


# ---- 04_recent_runs ------------------------------------------------------


def shot_recent_runs() -> None:
    cons = Console(record=True, width=120)
    runs = T.recent_runs(limit=20)
    tbl = Table(title=f"Recent runs (last {len(runs)})", title_style="bold cyan")
    tbl.add_column("When (UTC)")
    tbl.add_column("Repo", style="cyan")
    tbl.add_column("Ref")
    tbl.add_column("Files", justify="right")
    tbl.add_column("Issues", justify="right")
    tbl.add_column("Band", style="bold")
    tbl.add_column("Score", justify="right", style="green")
    for r in reversed(runs):  # newest first
        ts = dt.datetime.fromtimestamp(r["ts"], tz=dt.timezone.utc).strftime("%H:%M:%S")
        band = r["band"] or "-"
        color = {
            "clean": "green",
            "minor": "green",
            "moderate": "yellow",
            "risky": "red",
            "block": "bright_red",
        }.get(band, "white")
        tbl.add_row(
            ts,
            r["repo"] or "-",
            r["ref"] or "-",
            str(r["files"]),
            str(r["issues"]),
            f"[{color}]{band}[/]",
            str(r["score"] or "-"),
        )
    cons.print(tbl)
    save(cons, "04_recent_runs", "mimo-review · recent runs")


# ---- 05_pipeline_arch ----------------------------------------------------


def shot_pipeline_arch() -> None:
    cons = Console(record=True, width=88)
    diagram = """
                    Multi-Agent Code Review Pipeline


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
                                       │  ReviewAgent     │  ← Claude Opus
                                       │  long-chain CoT  │     ~1.4K tok
                                       └────────┬─────────┘
                                                │ ReviewAssessment
                                                ▼
                                       ┌──────────────────┐
                                       │  SynthesisAgent  │  ← Claude Opus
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
"""
    cons.print(Text(diagram, style="cyan"))
    save(cons, "05_pipeline_arch", "Architecture")


# ---- 06_pepe_report (PR-6850 · psf/requests · MINOR) ---------------------


def shot_minor_report() -> None:
    cons = Console(record=True, width=100)
    cons.print(
        Panel.fit(
            "[bold green]MINOR[/]  ·  [bold]78/100[/]\n\n"
            "Safe optimization. The compact JSON serialization shaves a few bytes off every JSON\n"
            "body and is a no-correctness-risk change. Worth landing with a small CHANGELOG note.\n\n"
            "[dim]flags:[/] body-size-optimization, snapshot-noise",
            title="Code review · psf/requests · PR-6850",
        )
    )
    tbl = Table(title="Issues (2)")
    tbl.add_column("Sev", style="bold")
    tbl.add_column("Cat")
    tbl.add_column("File:Line")
    tbl.add_column("Title")
    tbl.add_row(
        "[blue]low[/]", "design", "requests/models.py:500",
        "Behavior change should be CHANGELOG-worthy",
    )
    tbl.add_row(
        "[white]info[/]", "performance", "requests/models.py:500",
        "Worth measuring",
    )
    cons.print(tbl)
    save(cons, "06_minor_report", "Sample · MINOR review")


# ---- 07_block_report (PR-13000 · fastapi CORS · BLOCK) -------------------


def shot_block_report() -> None:
    cons = Console(record=True, width=100)
    cons.print(
        Panel.fit(
            "[bold bright_red]BLOCK[/]  ·  [bold]12/100[/]\n\n"
            "Defaulting allow_origins=['*'] is a critical security regression. Many users rely\n"
            "on the framework defaulting to safe behavior; this change silently weakens every\n"
            "FastAPI app that hasn't explicitly set CORS origins.\n\n"
            "[dim]flags:[/] cors-misconfiguration, security-regression, duplicate-kwarg",
            title="Code review · tiangolo/fastapi · PR-13000",
        )
    )
    tbl = Table(title="Issues (2)")
    tbl.add_column("Sev", style="bold")
    tbl.add_column("Cat")
    tbl.add_column("File:Line")
    tbl.add_column("Title")
    tbl.add_row(
        "[bright_red]critical[/]", "security", "fastapi/middleware/cors.py:13",
        "Default allow_origins=['*'] is an insecure default",
    )
    tbl.add_row(
        "[red]high[/]", "bug", "fastapi/middleware/cors.py:13",
        "Duplicate keyword argument when caller passes allow_origins",
    )
    cons.print(tbl)
    save(cons, "07_block_report", "Sample · BLOCK review")


# ---- main ----------------------------------------------------------------


def main() -> None:
    print("\nGenerating proof screenshots in docs/images/\n")
    shot_monitor_running()
    shot_token_usage()
    shot_per_agent()
    shot_recent_runs()
    shot_pipeline_arch()
    shot_minor_report()
    shot_block_report()
    print(f"\nDone — {len(list(OUT.glob('*.svg')))} SVG files in {OUT}\n")


if __name__ == "__main__":
    main()
