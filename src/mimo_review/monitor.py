"""24/7 autonomous monitor.

Cycles through a seed list of `repo#prNumber` entries (one per line) and
runs the full review pipeline against each. Writes the markdown brief to
`reports/`. Designed to be looped indefinitely; CTRL-C exits cleanly.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Iterable

from rich.console import Console
from rich.live import Live
from rich.table import Table

from .config import Config
from .llm import LLMClient
from .pipeline import review_github_pr
from .tracker import Tracker


def _read_seeds(path: str | Path) -> list[str]:
    p = Path(path)
    if not p.exists():
        return []
    out: list[str] = []
    for raw in p.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        out.append(line)
    return out


def _parse_seed(seed: str) -> tuple[str, int] | None:
    """`owner/repo#123` → (`owner/repo`, 123)."""
    if "#" not in seed:
        return None
    repo, num = seed.split("#", 1)
    try:
        return repo.strip(), int(num.strip())
    except ValueError:
        return None


def run_monitor(
    seeds_path: str = "seeds/default.txt",
    *,
    max_cycles: int | None = None,
    cycle_delay: float = 60.0,
    out_dir: str = "reports",
) -> None:
    cfg = Config.load()
    tracker = Tracker(cfg.tracker_db)
    client = LLMClient(cfg=cfg, tracker=tracker)
    console = Console()
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    seeds = _read_seeds(seeds_path)
    if not seeds:
        console.print(f"[red]no seeds in {seeds_path}[/]")
        return

    cycle = 0
    audits = 0
    while True:
        cycle += 1
        console.rule(f"[bold]cycle {cycle} · {len(seeds)} seeds")
        for seed in seeds:
            parsed = _parse_seed(seed)
            if not parsed:
                console.print(f"[yellow]skip {seed!r} — not in owner/repo#N format[/]")
                continue
            repo, pr = parsed
            try:
                t0 = time.time()
                result = review_github_pr(repo, pr, client=client, tracker=tracker)
                ms = int((time.time() - t0) * 1000)
                audits += 1
                out_path = Path(out_dir) / f"{repo.replace('/', '_')}-PR{pr}.md"
                out_path.write_text(_render_brief(result))
                console.print(
                    f"  ✓ {repo}#{pr} · {result.review.overall_band} · "
                    f"{result.review.overall_score}/100 · {len(result.review.issues)} issues · "
                    f"{ms} ms"
                )
            except Exception as e:
                console.print(f"  [red]✗ {repo}#{pr} — {type(e).__name__}: {e}[/]")
        totals = tracker.totals()
        console.print(
            f"[dim]session: cycle={cycle} audits={audits} llm_calls={totals['calls']} "
            f"tokens={totals['total_tokens']:,}[/]"
        )
        if max_cycles is not None and cycle >= max_cycles:
            return
        try:
            time.sleep(cycle_delay)
        except KeyboardInterrupt:
            console.print("[yellow]interrupted by user[/]")
            return


def _render_brief(result) -> str:
    head = (
        f"# {result.brief.title}\n\n"
        f"**Band:** {result.review.overall_band} · "
        f"**Score:** {result.review.overall_score}/100 · "
        f"**Issues:** {len(result.review.issues)}\n\n"
    )
    return head + result.brief.body_markdown + "\n"
