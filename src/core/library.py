"""Library: scan a folder of breakdown output directories."""
from __future__ import annotations

from pathlib import Path

from .models import Breakdown, parse_breakdown
from .runner import failed_reason


def scan_library(root: Path) -> list[Breakdown]:
    root = Path(root)
    if not root.exists():
        return []
    found: list[Breakdown] = []
    candidates = [root, *[p for p in root.iterdir() if p.is_dir()]]
    for folder in candidates:
        bd = parse_breakdown(folder)
        if bd is not None:
            found.append(bd)
    found.sort(key=lambda b: b.folder.stat().st_mtime, reverse=True)
    return found


def failed_jobs(root: Path) -> list[tuple[Path, str]]:
    root = Path(root)
    if not root.exists():
        return []
    out = []
    for folder in root.iterdir():
        if folder.is_dir():
            reason = failed_reason(folder)
            if reason:
                out.append((folder, reason))
    return out


def unique_output_dir(root: Path, video: Path) -> Path:
    stem = Path(video).stem or "video"
    candidate = Path(root) / stem
    n = 2
    while candidate.exists() and any(candidate.iterdir()):
        candidate = Path(root) / f"{stem}-{n}"
        n += 1
    return candidate
