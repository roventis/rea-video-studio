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
from .performance import MemoryWatchdog, PerfProfile, apply_priority

# progress.json steps written by upstream rea_video.util.progress()
STAGES = ["survey", "cut_check", "local", "look", "finish"]
STAGE_LABELS = {
    "survey": "Split into shots",
    "cut_check": "Check cuts",
    "local": "Gather evidence (offline tools)",
    "look": "Decide production method (vision model)",
    "finish": "Plan remake + write report",
}


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def find_rea_video() -> list[str]:
    """Engine command prefix.

    Frozen exe: [exe, "--engine"] — sys.executable is the app itself, and
    "--engine" dispatches to rea_video.cli.main in-process (see app/main).
    Source: console script if present, else [python, "-m", "rea_video"].
    Never bare sys.executable without the frozen check: that was the
    v0.1.0 "Run breakdown does nothing" bug (docs/bugs/run-breakdown.md).
    """
    if is_frozen():
        return [sys.executable, "--engine"]
    exe = shutil.which("rea-video")
    if exe:
        return [exe]
    return [sys.executable, "-m", "rea_video"]


def build_command(opts: JobOptions, prefix: list[str] | None = None) -> list[str]:
    prefix = prefix or find_rea_video()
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
    if opts.workers:
        cmd += ["--workers", str(opts.workers)]
    if opts.no_ocr:
        cmd.append("--no-ocr")
    if opts.no_stems:
        cmd.append("--no-stems")
    if opts.no_asr:
        cmd.append("--no-asr")
    return cmd


def build_env(opts: JobOptions, api_key: str | None,
              base: dict | None = None, ffmpeg_dir: str = "") -> dict:
    env = dict(os.environ if base is None else base)
    env.update(PerfProfile.from_dict(opts.perf).env())
    if ffmpeg_dir:
        env["PATH"] = ffmpeg_dir + os.pathsep + env.get("PATH", "")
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

    last_command: list[str] = []

    def __init__(self, opts: JobOptions, api_key: str | None = None,
                 on_log: Callable[[str], None] | None = None,
                 on_stage: Callable[[str, int | None, int | None], None] | None = None,
                 ffmpeg_dir: str = ""):
        self.opts = opts
        self.api_key = api_key
        self.ffmpeg_dir = ffmpeg_dir
        self.memory_exceeded = False
        self.on_log = on_log or (lambda _line: None)
        self.on_stage = on_stage or (lambda *_a: None)
        self._proc: subprocess.Popen | None = None
        self._cancelled = threading.Event()

    # -- lifecycle ------------------------------------------------------
    def run(self) -> int:
        """Blocking. Returns the child exit code (-1 if cancelled)."""
        self.opts.output_dir.mkdir(parents=True, exist_ok=True)
        cmd = build_command(self.opts)
        JobRunner.last_command = cmd
        self._log_file = open(self.opts.output_dir / "run.log", "a",
                              encoding="utf-8", errors="replace")
        profile = PerfProfile.from_dict(self.opts.perf)
        self._emit("$ " + subprocess.list2cmdline(cmd))
        self._emit(f"[perf] preset={profile.name} threads="
                   f"{profile.effective_threads()} priority={profile.priority} "
                   f"memory_cap_gb={profile.memory_cap_gb or 'none'} "
                   f"env={profile.env()}")
        kwargs: dict = dict(
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace",
            env=build_env(self.opts, self.api_key, ffmpeg_dir=self.ffmpeg_dir),
        )
        if os.name == "nt":
            kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            kwargs["start_new_session"] = True
        self._proc = subprocess.Popen(cmd, **kwargs)
        profile = PerfProfile.from_dict(self.opts.perf)
        ok = apply_priority(self._proc.pid, profile.priority)
        self._emit(f"[perf] priority {profile.priority} applied={ok}")
        watchdog = None
        if profile.memory_cap_gb:
            watchdog = MemoryWatchdog(self._proc.pid, profile.memory_cap_gb,
                                      self._on_memory_exceed)
            watchdog.start()
        watcher = threading.Thread(target=self._watch_progress, daemon=True)
        watcher.start()
        assert self._proc.stdout is not None
        for line in self._proc.stdout:
            self._emit(line.rstrip("\n"))
        code = self._proc.wait()
        if watchdog:
            watchdog.stop()
        self._emit(f"[exit] code={code}")
        self._log_file.close()
        if not self.opts.keep_intermediates and code == 0:
            self._clean_intermediates()
        return -1 if self._cancelled.is_set() else code

    def _emit(self, line: str) -> None:
        self.on_log(line)
        try:
            self._log_file.write(line + "\n"); self._log_file.flush()
        except (OSError, ValueError, AttributeError):
            pass

    def _on_memory_exceed(self, rss: int) -> None:
        self.memory_exceeded = True
        cap = PerfProfile.from_dict(self.opts.perf).memory_cap_gb
        self._emit(f"[memory] cap exceeded: {rss/1024**3:.2f} GB > "
                   f"{cap} GB — cancelling job (app stays open)")
        self.cancel()

    def _clean_intermediates(self) -> None:
        # Only known temp artefacts, only after success.
        for name in ("progress.json",):
            try:
                (self.opts.output_dir / name).unlink()
            except OSError:
                pass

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


def log_tail(output_dir: Path, lines: int = 30) -> str:
    """Last N lines of run.log for the error dialog."""
    try:
        text = (Path(output_dir) / "run.log").read_text(
            encoding="utf-8", errors="replace")
    except OSError:
        return "(no run.log found)"
    return "\n".join(text.splitlines()[-lines:])
