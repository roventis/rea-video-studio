"""Pre-flight checks before a job starts: plain language + the fix."""
from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from . import deps
from .models import JobOptions


@dataclass
class Check:
    name: str
    ok: bool
    message: str
    fix: str = ""


def find_tool(name: str, configured_dir: str = "") -> Path | None:
    exe = name + (".exe" if os.name == "nt" else "")
    candidates = []
    if configured_dir:
        candidates.append(Path(configured_dir) / exe)
    candidates.append(deps.app_ffmpeg_dir() / exe)
    for c in candidates:
        if c.exists():
            return c
    found = shutil.which(name)
    return Path(found) if found else None


def run_preflight(opts: JobOptions, ffmpeg_dir: str = "",
                  api_key: str | None = None) -> list[Check]:
    checks: list[Check] = []
    video = Path(opts.video)
    if video.is_file() and os.access(video, os.R_OK):
        checks.append(Check("Input video", True, f"{video.name} is readable"))
    else:
        checks.append(Check("Input video", False,
                            f"Cannot read {video}",
                            "Check the file still exists and is not locked."))
    for tool in ("ffmpeg", "ffprobe"):
        found = find_tool(tool, ffmpeg_dir)
        checks.append(Check(
            tool, bool(found),
            f"{tool}: {found}" if found else f"{tool} not found",
            "" if found else
            "Install it (winget install Gyan.FFmpeg), set its folder in "
            "Settings, or use the setup wizard's download."))
    try:
        import rea_video  # noqa: F401
        checks.append(Check("rea-video engine", True, "engine importable"))
    except ImportError:
        checks.append(Check("rea-video engine", False,
                            "rea-video package not importable",
                            "Reinstall the app, or pip install rea-video "
                            "when running from source."))
    out_parent = Path(opts.output_dir).parent
    try:
        out_parent.mkdir(parents=True, exist_ok=True)
        probe = out_parent / ".rea-write-test"
        probe.write_text("x"); probe.unlink()
        checks.append(Check("Output folder", True, f"{out_parent} writable"))
    except OSError as exc:
        checks.append(Check("Output folder", False,
                            f"Cannot write to {out_parent}: {exc}",
                            "Choose another output folder in Settings."))
    try:
        free = shutil.disk_usage(out_parent).free
        need = max(2 * 1024**3, (video.stat().st_size * 4 if video.exists() else 0))
        checks.append(Check(
            "Disk space", free >= need,
            f"{free/1024**3:.1f} GB free (estimate needs ~{need/1024**3:.1f} GB)",
            "" if free >= need else "Free up disk space or pick another drive."))
    except OSError:
        checks.append(Check("Disk space", True, "could not measure; continuing"))
    if opts.use_vlm:
        checks.append(Check(
            "API key", bool(api_key),
            "vision-model key present" if api_key else "no API key saved",
            "" if api_key else "Paste a key on the New Breakdown page, or "
                               "switch to tools-only mode."))
    return checks


def failures(checks: list[Check]) -> list[Check]:
    return [c for c in checks if not c.ok]
