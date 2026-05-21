"""Daily report renderer + Telegram delivery."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

from .config import Config
from .tracker import Tracker


def render_daily(tracker: Tracker, day: dt.date | None = None) -> str:
    day = day or dt.date.today()
    totals = tracker.totals()
    per_agent = tracker.per_agent()
    runs = tracker.recent_runs(limit=20)

    lines: list[str] = []
    lines.append(f"# mimo-codex-review · daily report · {day.isoformat()}")
    lines.append("")
    lines.append(f"- LLM calls: **{totals['calls']}**")
    lines.append(f"- Total tokens: **{totals['total_tokens']:,}**")
    lines.append(f"- Prompt tokens: {totals['prompt_tokens']:,}")
    lines.append(f"- Completion tokens: {totals['completion_tokens']:,}")
    lines.append(f"- PR runs recorded: **{totals['runs']}**")
    lines.append("")

    if per_agent:
        lines.append("## Per-agent breakdown")
        lines.append("")
        lines.append("| Agent | Calls | Tokens | Avg ms |")
        lines.append("|---|---:|---:|---:|")
        for r in per_agent:
            lines.append(
                f"| {r['agent']} | {r['n']} | {r['tokens']:,} | {int(r['avg_ms'])} |"
            )
        lines.append("")

    if runs:
        lines.append("## Recent runs")
        lines.append("")
        lines.append("| When (UTC) | Repo | Ref | Files | Issues | Band | Score |")
        lines.append("|---|---|---|---:|---:|---|---:|")
        for r in runs:
            ts = dt.datetime.utcfromtimestamp(r["ts"]).strftime("%Y-%m-%d %H:%M")
            lines.append(
                f"| {ts} | {r['repo'] or '-'} | {r['ref'] or '-'} | {r['files']} | "
                f"{r['issues']} | {r['band']} | {r['score']} |"
            )
        lines.append("")

    return "\n".join(lines)


def write_daily(tracker: Tracker, cfg: Config | None = None) -> Path:
    cfg = cfg or Config.load()
    out_dir = Path(cfg.reports_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    day = dt.date.today()
    body = render_daily(tracker, day)
    path = out_dir / f"daily-{day.isoformat()}.md"
    path.write_text(body)
    return path


def telegram_send(text: str, cfg: Config | None = None) -> bool:
    cfg = cfg or Config.load()
    if not cfg.telegram_bot_token or not cfg.telegram_chat_id:
        return False
    import httpx

    url = f"https://api.telegram.org/bot{cfg.telegram_bot_token}/sendMessage"
    try:
        r = httpx.post(
            url,
            data={
                "chat_id": cfg.telegram_chat_id,
                "text": text[:3500],
                "parse_mode": "Markdown",
            },
            timeout=15,
        )
        return r.status_code == 200
    except Exception:
        return False
