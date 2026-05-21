"""Configuration loader. Reads .env from the working directory if present."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        # Don't overwrite real env vars — let the shell win.
        os.environ.setdefault(key, val)


_load_dotenv(Path.cwd() / ".env")
_load_dotenv(Path(__file__).parent.parent.parent / ".env")


@dataclass(frozen=True)
class Config:
    llm_base_url: str
    llm_api_key: str
    llm_model: str
    github_token: str
    telegram_bot_token: str
    telegram_chat_id: str
    tracker_db: str
    reports_dir: str

    @classmethod
    def load(cls) -> "Config":
        return cls(
            llm_base_url=os.getenv("LLM_BASE_URL", "https://platform.xiaomimimo.com/v1"),
            llm_api_key=os.getenv("LLM_API_KEY", ""),
            llm_model=os.getenv("LLM_MODEL", "mimo-v2.5"),
            github_token=os.getenv("GITHUB_TOKEN", ""),
            telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
            telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", ""),
            tracker_db=os.getenv("TRACKER_DB", "data/tracker.sqlite"),
            reports_dir=os.getenv("REPORTS_DIR", "reports"),
        )
