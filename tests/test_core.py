import json
import os
import sys
from pathlib import Path

from core.library import scan_library, unique_output_dir
from core.models import JobOptions, parse_breakdown
from core.runner import build_command, build_env, failed_reason, mark_failed


def opts(tmp_path, **kw):
    return JobOptions(video=tmp_path / "a b 影片.mp4",
                      output_dir=tmp_path / "out", **kw)


def test_command_tools_only(tmp_path):
    cmd = build_command(opts(tmp_path), prefix=["rea-video"])
    assert cmd[:2] == ["rea-video", "decompose"]
    assert "--no-vlm" in cmd and "--lang" in cmd and "en" in cmd
    assert str(tmp_path / "a b 影片.mp4") in cmd  # spaces + non-ASCII intact


def test_command_vlm_highlights(tmp_path):
    cmd = build_command(opts(tmp_path, use_vlm=True, highlights=True,
                             language="zh"), prefix=["rea-video"])
    assert "--vlm" in cmd and "--no-moments" not in cmd and "zh" in cmd
    cmd2 = build_command(opts(tmp_path, use_vlm=True, highlights=False),
                         prefix=["rea-video"])
    assert "--no-moments" in cmd2


def test_env_keys_only_when_vlm(tmp_path):
    env = build_env(opts(tmp_path, use_vlm=True), "secret", base={})
    assert env["GEMINI_API_KEY"] == "secret"
    env2 = build_env(opts(tmp_path, use_vlm=False), "secret", base={})
    assert "GEMINI_API_KEY" not in env2
    env3 = build_env(opts(tmp_path, use_vlm=True, provider="openai",
                          endpoint="https://x/v1", model="doubao"),
                     "k", base={})
    assert env3["REA_VLM_BASE_URL"] == "https://x/v1"
    assert env3["REA_VLM_MODEL"] == "doubao"


def _write_breakdown(folder: Path):
    folder.mkdir(parents=True)
    (folder / "breakdown.json").write_text(json.dumps({
        "duration": 10,
        "summary": {"verdict": "mostly filmed", "vlm": {"status": "ok"}},
        "shots": [
            {"start": 0, "end": 6, "label": "live_action", "confidence": 0.9,
             "description": "street", "evidence": "sensor noise"},
            {"start": 6, "end": 10, "label": "ai_video", "confidence": 0.3},
        ],
    }), encoding="utf-8")
    (folder / "report.html").write_text("<html></html>", encoding="utf-8")


def test_parse_and_library(tmp_path):
    _write_breakdown(tmp_path / "clip1")
    bd = parse_breakdown(tmp_path / "clip1")
    assert bd and len(bd.shots) == 2
    assert bd.shots[0].bucket == "filmed"
    assert bd.shots[1].bucket == "uncertain"  # low confidence wins
    assert bd.dominant_bucket == "filmed"
    assert bd.vlm_status == "ok"
    assert [b.title for b in scan_library(tmp_path)] == ["clip1"]


def test_parse_missing_and_broken(tmp_path):
    assert parse_breakdown(tmp_path) is None
    (tmp_path / "breakdown.json").write_text("{nope", encoding="utf-8")
    assert parse_breakdown(tmp_path) is None


def test_unique_output_and_failed_marker(tmp_path):
    video = tmp_path / "clip.mp4"
    first = unique_output_dir(tmp_path, video)
    first.mkdir(); (first / "x").write_text("x")
    assert unique_output_dir(tmp_path, video).name == "clip-2"
    mark_failed(first, "cancelled")
    assert failed_reason(first) == "cancelled"
    (first / "breakdown.json").write_text("{}", encoding="utf-8")
    assert failed_reason(first) is None  # recovered run clears the failure


def test_cancel_kills_process_tree(tmp_path):
    from core.runner import JobRunner
    import threading, time
    runner = JobRunner(opts(tmp_path))
    # stand-in long job: python sleeping, via monkeypatched command builder
    import core.runner as runner_mod
    original = runner_mod.build_command
    runner_mod.build_command = lambda o, prefix=None: [
        sys.executable, "-c", "import time; time.sleep(60)"]
    try:
        result = {}
        thread = threading.Thread(
            target=lambda: result.setdefault("code", runner.run()))
        thread.start()
        time.sleep(1.0)
        runner.cancel()
        thread.join(timeout=10)
        assert not thread.is_alive()
        assert result["code"] == -1
    finally:
        runner_mod.build_command = original
