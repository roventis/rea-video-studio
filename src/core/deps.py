"""Dependency checks + first-run downloads (ffmpeg, model cache status)."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .runner import find_rea_video
from .settings import app_data_dir

FFMPEG_WIN_URL = ("https://github.com/BtbN/FFmpeg-Builds/releases/download/"
                  "latest/ffmpeg-master-latest-win64-gpl.zip")


@dataclass
class DepStatus:
    name: str
    ok: bool
    detail: str


def _version(cmd: list[str]) -> str:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        return (out.stdout or out.stderr).splitlines()[0][:90]
    except Exception as exc:  # noqa: BLE001 - status reporting
        return str(exc)


def app_ffmpeg_dir() -> Path:
    """Where the wizard downloads ffmpeg (%APPDATA%\ReaVideoStudio\ffmpeg)."""
    return app_data_dir() / "ffmpeg"


def check_all(ffmpeg_dir: str = "") -> list[DepStatus]:
    results: list[DepStatus] = []
    for tool in ("ffmpeg", "ffprobe"):
        path = None
        if ffmpeg_dir:
            cand = Path(ffmpeg_dir) / (tool + (".exe" if os.name == "nt" else ""))
            path = str(cand) if cand.exists() else None
        path = path or shutil.which(tool)
        results.append(DepStatus(
            tool, bool(path),
            _version([path, "-version"]) if path else "not found on PATH"))
    prefix = find_rea_video()
    results.append(DepStatus(
        "rea-video", bool(prefix),
        " ".join(prefix) if prefix else "not installed (pip install rea-video[ocr])"))
    results.append(DepStatus("python", sys.version_info >= (3, 10),
                             sys.version.split()[0]))
    cache = Path(os.environ.get("REA_VIDEO_MODELS",
                                 Path.home() / ".cache" / "rea-video" / "models"))
    models = list(cache.glob("*.onnx")) if cache.exists() else []
    results.append(DepStatus(
        "audio models (UVR + BandIt)", bool(models),
        f"{len(models)} model file(s) in {cache}" if models
        else "download automatically on first breakdown (~216 MB)"))
    return results


def download_ffmpeg(on_progress: Callable[[int, int], None] | None = None) -> Path:
    """Windows only: fetch a static ffmpeg build into the app-data dir."""
    if os.name != "nt":
        raise RuntimeError("Auto-download is Windows-only; install ffmpeg "
                           "with your package manager.")
    dest = app_data_dir() / "ffmpeg"
    dest.mkdir(parents=True, exist_ok=True)
    archive = dest / "ffmpeg.zip"

    def hook(blocks: int, block_size: int, total: int) -> None:
        if on_progress:
            on_progress(min(blocks * block_size, total), total)

    urllib.request.urlretrieve(FFMPEG_WIN_URL, archive, hook)  # noqa: S310
    with zipfile.ZipFile(archive) as zf:
        for name in zf.namelist():
            if name.endswith(("bin/ffmpeg.exe", "bin/ffprobe.exe")):
                target = dest / Path(name).name
                target.write_bytes(zf.read(name))
    archive.unlink(missing_ok=True)
    if not (dest / "ffmpeg.exe").exists():
        raise RuntimeError("ffmpeg.exe not found in the downloaded archive")
    return dest
