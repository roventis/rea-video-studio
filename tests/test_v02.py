import os
import sys
from pathlib import Path

import pytest

from core.models import JobOptions
from core.performance import (MemoryWatchdog, PerfProfile, builtin_presets)
from core.preflight import run_preflight, failures
from core.runner import build_command, build_env, find_rea_video, log_tail


def opts(tmp_path, **kw):
    return JobOptions(video=tmp_path / "a b 影片.mp4",
                      output_dir=tmp_path / "out", **kw)


def test_frozen_command_uses_engine_flag(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", r"C:\Apps\rea-video-studio.exe")
    assert find_rea_video() == [r"C:\Apps\rea-video-studio.exe", "--engine"]
    cmd = build_command(opts(tmp_path))
    assert cmd[:3] == [r"C:\Apps\rea-video-studio.exe", "--engine", "decompose"]


def test_source_command_never_bare_exe(tmp_path, monkeypatch):
    monkeypatch.delattr(sys, "frozen", raising=False)
    prefix = find_rea_video()
    assert prefix != [sys.executable]
    assert prefix[-2:] == ["-m", "rea_video"] or "rea-video" in prefix[0]


def test_advanced_flags(tmp_path):
    cmd = build_command(opts(tmp_path, workers=4, no_ocr=True,
                             no_stems=True, no_asr=True, packaging=False),
                        prefix=["rea-video"])
    for flag in ("--workers", "4", "--no-ocr", "--no-stems", "--no-asr",
                 "--no-packaging"):
        assert flag in cmd


def test_perf_env_per_preset(tmp_path):
    for name, profile in builtin_presets().items():
        env = build_env(opts(tmp_path, perf=profile.to_dict()), None, base={})
        assert env["OMP_NUM_THREADS"] == str(profile.effective_threads())
        assert env["OPENBLAS_NUM_THREADS"] == env["OMP_NUM_THREADS"]
    low = builtin_presets()["Low resource"]
    assert low.threads == 2 and low.priority == "idle" and low.memory_cap_gb == 4.0


def test_preflight_missing_input_and_ffmpeg(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))  # no ffmpeg anywhere on PATH
    checks = run_preflight(opts(tmp_path), ffmpeg_dir=str(tmp_path / "nope"))
    bad = {c.name for c in failures(checks)}
    assert "Input video" in bad and "ffmpeg" in bad and "ffprobe" in bad
    for c in failures(checks):
        assert c.fix  # every failure explains the fix


def test_memory_watchdog_fake_process():
    hits = []
    wd = MemoryWatchdog(pid=1, cap_gb=1.0, on_exceed=hits.append,
                        rss_fn=lambda pid: 2 * 1024**3)
    assert wd.check_once() is True and hits
    wd2 = MemoryWatchdog(pid=1, cap_gb=4.0, on_exceed=hits.append,
                         rss_fn=lambda pid: 1024**3)
    assert wd2.check_once() is False


def test_preset_roundtrip_no_keys():
    p = PerfProfile("Mine", 3, "below_normal", 2.5)
    data = p.to_dict()
    assert PerfProfile.from_dict(data) == p
    assert not any("key" in k.lower() for k in data)


def test_log_tail(tmp_path):
    (tmp_path / "run.log").write_text(
        "\n".join(f"line {i}" for i in range(50)), encoding="utf-8")
    tail = log_tail(tmp_path, 30).splitlines()
    assert len(tail) == 30 and tail[-1] == "line 49"


@pytest.mark.integration
def test_selfcheck_end_to_end():
    from core.selfcheck import run_selfcheck
    ok, report = run_selfcheck()
    assert ok, report
