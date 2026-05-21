"""mimo-review CLI."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from .config import Config
from .llm import LLMClient
from .monitor import run_monitor
from .pipeline import review_diff_text, review_github_pr, review_local_git
from .reports import render_daily, telegram_send, write_daily
from .tracker import Tracker

console = Console()


def _print_result(result, cfg: Config) -> None:
    r = result.review
    color = {
        "clean": "green",
        "minor": "green",
        "moderate": "yellow",
        "risky": "red",
        "block": "bright_red",
    }.get(r.overall_band, "white")
    console.print(
        Panel.fit(
            f"[bold {color}]{r.overall_band.upper()}[/]  ·  [bold]{r.overall_score}/100[/]\n\n"
            f"{r.rationale}\n\n[dim]flags:[/] {', '.join(r.flags) or '—'}",
            title=result.brief.title,
        )
    )

    if r.issues:
        tbl = Table(title=f"Issues ({len(r.issues)})", show_lines=False)
        tbl.add_column("Sev", style="bold")
        tbl.add_column("Cat")
        tbl.add_column("File:Line")
        tbl.add_column("Title")
        for issue in r.issues:
            sev_color = {
                "info": "white",
                "low": "blue",
                "medium": "yellow",
                "high": "red",
                "critical": "bright_red",
            }.get(issue.severity, "white")
            tbl.add_row(
                f"[{sev_color}]{issue.severity}[/]",
                issue.category,
                f"{issue.file}:{issue.line}" if issue.file else "—",
                issue.title,
            )
        console.print(tbl)

    console.print()
    console.print(Panel(result.brief.body_markdown, title="Brief"))


# ---- root ----------------------------------------------------------------


@click.group()
@click.version_option()
def cli() -> None:
    """mimo-codex-review · multi-agent AI code review bot."""


# ---- review commands -----------------------------------------------------


@cli.command()
@click.argument("target")
@click.option("--save", type=click.Path(path_type=Path), help="write brief to this path")
def review(target: str, save: Path | None) -> None:
    """Review a target. Accepts:

    \b
      owner/repo#123          GitHub PR number
      path/to/diff.patch      a unified diff file
      path/to/repo            local git repo (HEAD~1..HEAD)
    """
    cfg = Config.load()
    if "#" in target and "/" in target.split("#")[0]:
        repo, num = target.split("#", 1)
        result = review_github_pr(repo.strip(), int(num.strip()))
    else:
        p = Path(target)
        if p.is_file():
            result = review_diff_text(p.read_text(), repo=p.parent.name, ref=p.name)
        elif p.is_dir():
            result = review_local_git(str(p))
        else:
            console.print(f"[red]unknown target: {target}[/]")
            sys.exit(2)

    _print_result(result, cfg)
    if save:
        save.parent.mkdir(parents=True, exist_ok=True)
        save.write_text(
            f"# {result.brief.title}\n\n**Band:** {result.review.overall_band} · "
            f"**Score:** {result.review.overall_score}/100 · "
            f"**Issues:** {len(result.review.issues)}\n\n{result.brief.body_markdown}\n"
        )
        console.print(f"[green]wrote {save}[/]")


@cli.command()
@click.argument("seeds", default="seeds/default.txt")
@click.option("--max-cycles", type=int, default=None, help="stop after N cycles (default: forever)")
@click.option("--cycle-delay", type=float, default=60.0)
def monitor(seeds: str, max_cycles: int | None, cycle_delay: float) -> None:
    """24/7 autonomous monitor — cycles through a seed list of PRs."""
    run_monitor(seeds, max_cycles=max_cycles, cycle_delay=cycle_delay)


@cli.command()
def stats() -> None:
    """Print token usage from the SQLite tracker."""
    cfg = Config.load()
    t = Tracker(cfg.tracker_db)
    totals = t.totals()
    per_agent = t.per_agent()
    runs = t.recent_runs(limit=10)

    tbl = Table(title="Totals")
    tbl.add_column("Metric"); tbl.add_column("Value", justify="right")
    tbl.add_row("LLM calls", f"{totals['calls']}")
    tbl.add_row("Total tokens", f"{totals['total_tokens']:,}")
    tbl.add_row("Prompt tokens", f"{totals['prompt_tokens']:,}")
    tbl.add_row("Completion tokens", f"{totals['completion_tokens']:,}")
    tbl.add_row("Runs", f"{totals['runs']}")
    console.print(tbl)

    if per_agent:
        tbl2 = Table(title="Per-agent")
        tbl2.add_column("Agent"); tbl2.add_column("Calls", justify="right")
        tbl2.add_column("Tokens", justify="right"); tbl2.add_column("Avg ms", justify="right")
        for r in per_agent:
            tbl2.add_row(r["agent"], str(r["n"]), f"{r['tokens']:,}", str(int(r["avg_ms"])))
        console.print(tbl2)

    if runs:
        tbl3 = Table(title=f"Recent runs (last {len(runs)})")
        for col in ("when", "repo", "ref", "files", "issues", "band", "score"):
            tbl3.add_column(col)
        import datetime as dt
        for r in runs:
            tbl3.add_row(
                dt.datetime.utcfromtimestamp(r["ts"]).strftime("%H:%M:%S"),
                r["repo"] or "-",
                r["ref"] or "-",
                str(r["files"]),
                str(r["issues"]),
                r["band"] or "-",
                str(r["score"] or "-"),
            )
        console.print(tbl3)


@cli.command()
@click.option("--telegram", is_flag=True, help="also push the rendered report to Telegram")
def report(telegram: bool) -> None:
    """Generate the daily markdown report from the tracker DB."""
    cfg = Config.load()
    t = Tracker(cfg.tracker_db)
    path = write_daily(t, cfg)
    console.print(f"[green]wrote {path}[/]")
    if telegram:
        body = render_daily(t)
        ok = telegram_send(body, cfg)
        console.print("[green]sent to telegram[/]" if ok else "[yellow]telegram not configured[/]")


@cli.command()
@click.argument("target", default="seeds/default.txt")
def demo(target: str) -> None:
    """Smoke test — runs the deterministic agents only (no LLM, zero tokens)
    against the supplied diff path or seed list. Useful as a free check that
    git/static tooling is wired correctly before pointing at a real LLM."""
    from .agents import scout, static
    p = Path(target)
    if p.is_file() and p.suffix in {".patch", ".diff"}:
        target_obj, files = scout.scout_from_diff_text(p.read_text())
    elif p.is_dir():
        target_obj, files = scout.scout_from_local_git(str(p))
    else:
        console.print("[yellow]demo: provide a diff/patch file or a git repo path[/]")
        return
    rep = static.run_static(files)
    console.print(f"files: {len(files)} · static findings: {len(rep.findings)}")
    for f in files[:10]:
        console.print(f"  [cyan]{f.path}[/] ({f.language}, +{f.additions}/-{f.deletions})")


if __name__ == "__main__":
    cli()
