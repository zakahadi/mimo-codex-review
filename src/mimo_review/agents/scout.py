"""Diff scout helpers (git + GitHub).

ScoutAgent gathers the verified facts the LLM agents will reason over —
which files changed, what language, how many lines, and a short excerpt
of the unified diff. No LLM calls.
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import httpx

from ..models import ChangedFile, PRTarget

LANG_BY_EXT = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".rs": "rust",
    ".go": "go",
    ".java": "java",
    ".kt": "kotlin",
    ".rb": "ruby",
    ".php": "php",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".hpp": "cpp",
    ".cs": "csharp",
    ".sh": "shell",
    ".sql": "sql",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".toml": "toml",
    ".json": "json",
    ".md": "markdown",
    ".html": "html",
    ".css": "css",
}

CONFIG_NAMES = {
    ".env",
    ".env.example",
    "Dockerfile",
    "docker-compose.yml",
    "Makefile",
    "package.json",
    "pyproject.toml",
    "requirements.txt",
    "Cargo.toml",
    "go.mod",
    "tsconfig.json",
}


def _is_test_path(path: str) -> bool:
    p = path.lower()
    return (
        "/test" in p
        or p.startswith("test/")
        or p.startswith("tests/")
        or "_test." in p
        or ".test." in p
        or "test_" in os.path.basename(p)
    )


def _is_config_path(path: str) -> bool:
    base = os.path.basename(path)
    if base in CONFIG_NAMES:
        return True
    if base.startswith(".env"):
        return True
    return False


def _lang_for(path: str) -> str:
    return LANG_BY_EXT.get(Path(path).suffix.lower(), "other")


def _summarize_diff(diff: str) -> ChangedFile | None:
    """Parse one file's section of a unified diff into a ChangedFile."""
    m = re.search(r"^diff --git a/(\S+) b/(\S+)$", diff, re.MULTILINE)
    if not m:
        return None
    path = m.group(2)
    additions = sum(1 for ln in diff.splitlines() if ln.startswith("+") and not ln.startswith("+++"))
    deletions = sum(1 for ln in diff.splitlines() if ln.startswith("-") and not ln.startswith("---"))
    excerpt = "\n".join(diff.splitlines()[:120])
    return ChangedFile(
        path=path,
        language=_lang_for(path),
        additions=additions,
        deletions=deletions,
        is_test=_is_test_path(path),
        is_config=_is_config_path(path),
        diff_excerpt=excerpt,
    )


def split_unified_diff(text: str) -> list[str]:
    """Split a multi-file unified diff at each `diff --git` boundary."""
    parts: list[str] = []
    current: list[str] = []
    for line in text.splitlines(keepends=True):
        if line.startswith("diff --git ") and current:
            parts.append("".join(current))
            current = [line]
        else:
            current.append(line)
    if current:
        parts.append("".join(current))
    return [p for p in parts if p.strip()]


# ---------- public API -----------------------------------------------------


def scout_from_diff_text(text: str, *, repo: str = "", ref: str = "") -> tuple[PRTarget, list[ChangedFile]]:
    files: list[ChangedFile] = []
    for chunk in split_unified_diff(text):
        cf = _summarize_diff(chunk)
        if cf:
            files.append(cf)
    target = PRTarget(
        source="diff",
        repo=repo,
        ref=ref,
        title=f"diff against {ref}" if ref else "local diff",
        files_changed=len(files),
        total_additions=sum(f.additions for f in files),
        total_deletions=sum(f.deletions for f in files),
    )
    return target, files


def scout_from_local_git(repo_path: str, base: str = "HEAD~1", head: str = "HEAD") -> tuple[PRTarget, list[ChangedFile]]:
    cmd = ["git", "-C", repo_path, "diff", "--no-color", f"{base}..{head}"]
    out = subprocess.check_output(cmd, text=True)
    target, files = scout_from_diff_text(out, repo=repo_path, ref=f"{base}..{head}")
    target.source = "branch"
    return target, files


def scout_from_github_pr(repo: str, pr_number: int, token: str = "") -> tuple[PRTarget, list[ChangedFile]]:
    """Pull a PR's unified diff via the GitHub REST API."""
    headers = {"Accept": "application/vnd.github.v3.diff"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    url = f"https://api.github.com/repos/{repo}/pulls/{pr_number}"
    diff_url = f"{url}.diff"
    with httpx.Client(timeout=30) as client:
        meta_resp = client.get(url, headers={"Accept": "application/vnd.github+json", **({"Authorization": f"Bearer {token}"} if token else {})})
        meta = meta_resp.json() if meta_resp.status_code == 200 else {}
        diff_resp = client.get(diff_url, headers=headers)
        diff_resp.raise_for_status()
        diff_text = diff_resp.text

    target, files = scout_from_diff_text(diff_text, repo=repo, ref=f"PR#{pr_number}")
    target.source = "pr"
    target.title = meta.get("title", target.title) if isinstance(meta, dict) else target.title
    target.author = (meta.get("user") or {}).get("login", "") if isinstance(meta, dict) else ""
    return target, files
