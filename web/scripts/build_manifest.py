"""Build a reports manifest the Next.js examples page can import."""
import json
import re
from pathlib import Path

reports = sorted(Path("public/examples").glob("*.md"))

def parse(path: Path):
    text = path.read_text(encoding="utf-8")
    # Title: first H1
    h1 = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    title = h1.group(1).strip() if h1 else path.stem
    # Band line e.g. "**Band:** clean"
    band = re.search(r"\*\*Band:\*\*\s*([a-zA-Z]+)", text)
    band_val = band.group(1).lower() if band else "review"
    # Score line e.g. "**Score:** 92"
    score = re.search(r"\*\*Score:\*\*\s*(\d+)", text)
    score_val = int(score.group(1)) if score else None
    # Issue count
    issues = len(re.findall(r"^###\s+", text, re.MULTILINE))
    # Stem -> repo + pr
    stem = path.stem  # e.g. django_django-PR-18900
    repo_part, _, pr = stem.partition("-PR-")
    owner, _, repo = repo_part.partition("_")
    return {
        "slug": stem,
        "title": title,
        "owner": owner,
        "repo": repo,
        "pr": pr,
        "band": band_val,
        "score": score_val,
        "issues": issues,
        "path": f"/examples/{path.name}",
    }

manifest = [parse(p) for p in reports]
out = Path("data/examples.json")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
print(f"wrote {out} with {len(manifest)} entries")
for m in manifest:
    print(f"  - {m['owner']}/{m['repo']} PR#{m['pr']} band={m['band']} score={m['score']}")
