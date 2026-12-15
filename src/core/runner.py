"""Job runner: rea-video as a subprocess, streamed, cancellable.

Qt-free so it is unit-testable. The UI wraps it in a QThread.
Keys are passed to the child process via environment only.
"""
from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Callable

from .models import JobOptions

# progress.json steps written by upstream rea_video.util.progress()
STAGES = ["survey", "cut_check", "local", "look", "finish"]
STAGE_LABELS = {
    "survey": "Split into shots",
    "cut_check": "Check cuts",
    "local": "Gather evidence (offline tools)",
    "look": "Decide production method (vision model)",
    "finish": "Plan remake + write report",
}


def find_rea_video() -> list[str] | None:
    """Command prefix for rea-video: console script, else `python -m rea_video`."""
    exe = shutil.which("rea-video")
    if exe:
        return [exe]
    try:
        import rea_video  # noqa: F401
        return [sys.executable, "-m", "rea_video"]
    except ImportError:
        return None


def build_command(opts: JobOptions, prefix: list[str] | None = None) -> list[str]:
    prefix = prefix or find_rea_video() or ["rea-video"]
    cmd = [*prefix, "decompose", str(opts.video),
           "-o", str(opts.output_dir), "--lang", opts.language]
    if opts.use_vlm:
        cmd += ["--vlm", "--max-vlm-shots", str(opts.max_vlm_shots)]
        if not opts.highlights:
            cmd.append("--no-moments")
    else:
        cmd.append("--no-vlm")
    if opts.ocr_lang:
        cmd += ["--ocr-lang", opts.ocr_lang]
    if not opts.packaging:
        cmd.append("--no-packaging")
    return cmd


def build_env(opts: JobOptions, api_key: str | None,
              base: dict | None = None) -> dict:
    env = dict(os.environ if base is None else base)
    env["PYTHONUTF8"] = "1"          # Chinese filenames / output on Windows
    env["PYTHONIOENCODING"] = "utf-8"
    if opts.use_vlm and api_key:
        if opts.provider == "gemini":
            env["GEMINI_API_KEY"] = api_key
            if opts.model:
                env["REA_GEMINI_MODEL"] = opts.model
        else:  # OpenAI-compatible endpoint, e.g. Doubao / Ark
            env["REA_VLM_API_KEY"] = api_key
            if opts.endpoint:
                env["REA_VLM_BASE_URL"] = opts.endpoint
            if opts.model:
                env["REA_VLM_MODEL"] = opts.model
    return env


class JobRunner:
    """Runs one breakdown. Callbacks fire from worker threads."""

    def __init__(self, opts: JobOptions, api_key: str | None = None,
                 on_log: Callable[[str], None] | None = None,
                 on_stage: Callable[[str, int | None, int | None], None] | None = None):
        self.opts = opts
        self.api_key = api_key
        self.on_log = on_log or (lambda _line: None)
        self.on_stage = on_stage or (lambda *_a: None)
        self._proc: subprocess.Popen | None = None
        self._cancelled = threading.Event()

    # -- lifecycle ------------------------------------------------------
    def run(self) -> int:
        """Blocking. Returns the child exit code (-1 if cancelled)."""
        self.opts.output_dir.mkdir(parents=True, exist_ok=True)
        cmd = build_command(self.opts)
        self.on_log("$ " + subprocess.list2cmdline(cmd))
        kwargs: dict = dict(
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace",
            env=build_env(self.opts, self.api_key),
        )
        if os.name == "nt":
            kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            kwargs["start_new_session"] = True
        self._proc = subprocess.Popen(cmd, **kwargs)
        watcher = threading.Thread(target=self._watch_progress, daemon=True)
        watcher.start()
        assert self._proc.stdout is not None
        for line in self._proc.stdout:
            self.on_log(line.rstrip("\n"))
        code = self._proc.wait()
        return -1 if self._cancelled.is_set() else code

    def cancel(self) -> None:
        """Kill the whole process tree so no ffmpeg orphans survive."""
        self._cancelled.set()
        proc = self._proc
        if proc is None or proc.poll() is not None:
            return
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                           capture_output=True)
        else:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
                proc.wait(timeout=5)
            except (ProcessLookupError, subprocess.TimeoutExpired):
                try:
                    os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                except ProcessLookupError:
                    pass

    # -- progress -------------------------------------------------------
    def _watch_progress(self) -> None:
        path = self.opts.output_dir / "progress.json"
        last: tuple | None = None
        while self._proc is not None and self._proc.poll() is None:
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                key = (data.get("step"), data.get("done"), data.get("total"))
                if key != last and key[0] in STAGES:
                    last = key
                    self.on_stage(key[0], key[1], key[2])
            except (OSError, json.JSONDecodeError):
                pass
            time.sleep(0.5)


def mark_failed(output_dir: Path, reason: str) -> Path:
    """Crash/cancel recovery marker the library can surface."""
    output_dir.mkdir(parents=True, exist_ok=True)
    marker = output_dir / "FAILED.txt"
    marker.write_text(reason, encoding="utf-8")
    return marker


def failed_reason(output_dir: Path) -> str | None:
    marker = Path(output_dir) / "FAILED.txt"
    if marker.exists() and not (Path(output_dir) / "breakdown.json").exists():
        return marker.read_text(encoding="utf-8", errors="replace")
    return None
