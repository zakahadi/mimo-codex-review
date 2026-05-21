"""Static analysis agent — runs deterministic linters over changed files.

We invoke ruff (Python style + bug rules) and bandit (Python security) when
Python files are present. Output is normalized into typed StaticFinding rows
that the Review agent will reason over.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from ..models import ChangedFile, StaticFinding, StaticReport

RUFF_SEVERITY = {
    "E": "low",
    "W": "low",
    "F": "medium",
    "B": "medium",
    "S": "high",
    "PLE": "high",
}

BANDIT_SEVERITY = {
    "LOW": "low",
    "MEDIUM": "medium",
    "HIGH": "high",
}


def _ruff_severity(code: str) -> str:
    for prefix, sev in RUFF_SEVERITY.items():
        if code.startswith(prefix):
            return sev
    return "info"


def _write_files_to_temp(files: list[ChangedFile], src_root: str | None = None) -> tuple[Path, list[Path]]:
    """Materialize the changed Python files into a temp dir so the linters
    have something to scan. If a real source root is provided we copy from
    there; otherwise we reconstruct minimal stubs from the diff excerpt."""
    tmp = Path(tempfile.mkdtemp(prefix="mimo_static_"))
    py_paths: list[Path] = []
    for cf in files:
        if cf.language != "python":
            continue
        dst = tmp / cf.path
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src_root:
            src = Path(src_root) / cf.path
            if src.exists():
                dst.write_bytes(src.read_bytes())
                py_paths.append(dst)
                continue
        # Fallback: extract '+'-prefixed lines from the diff excerpt.
        added = []
        for ln in cf.diff_excerpt.splitlines():
            if ln.startswith("+") and not ln.startswith("+++"):
                added.append(ln[1:])
        if added:
            dst.write_text("\n".join(added))
            py_paths.append(dst)
    return tmp, py_paths


def _run_ruff(paths: list[Path]) -> list[StaticFinding]:
    if not paths or not shutil.which("ruff"):
        return []
    cmd = ["ruff", "check", "--output-format", "json", *map(str, paths)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if not proc.stdout.strip():
        return []
    try:
        rows = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return []
    out: list[StaticFinding] = []
    for r in rows:
        code = (r.get("code") or "").strip()
        out.append(
            StaticFinding(
                tool="ruff",
                severity=_ruff_severity(code) if code else "info",
                file=r.get("filename", ""),
                line=int(r.get("location", {}).get("row", 0)) if isinstance(r.get("location"), dict) else 0,
                rule=code,
                message=r.get("message", ""),
            )
        )
    return out


def _run_bandit(paths: list[Path]) -> list[StaticFinding]:
    if not paths or not shutil.which("bandit"):
        return []
    cmd = ["bandit", "-q", "-f", "json", *map(str, paths)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if not proc.stdout.strip():
        return []
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return []
    out: list[StaticFinding] = []
    for r in data.get("results", []):
        sev = BANDIT_SEVERITY.get((r.get("issue_severity") or "").upper(), "low")
        out.append(
            StaticFinding(
                tool="bandit",
                severity=sev,
                file=r.get("filename", ""),
                line=int(r.get("line_number", 0)),
                rule=r.get("test_id", ""),
                message=r.get("issue_text", ""),
            )
        )
    return out


def run_static(files: list[ChangedFile], src_root: str | None = None) -> StaticReport:
    """Top-level entry. Always returns a StaticReport — empty if no Python
    files or no tools installed; never raises."""
    tmp, py_paths = _write_files_to_temp(files, src_root=src_root)
    try:
        findings: list[StaticFinding] = []
        findings += _run_ruff(py_paths)
        findings += _run_bandit(py_paths)
    finally:
        # Best-effort cleanup; tempdir is throwaway anyway.
        try:
            shutil.rmtree(tmp, ignore_errors=True)
        except Exception:
            pass

    rules_triggered = len({f.rule for f in findings if f.rule})
    has_security = any(f.tool == "bandit" or f.severity in {"high", "critical"} for f in findings)
    return StaticReport(
        findings=findings,
        files_scanned=len(py_paths),
        rules_triggered=rules_triggered,
        has_security_findings=has_security,
    )
