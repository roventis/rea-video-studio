"""End-to-end self-check: generated 5s video -> real breakdown -> verify."""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from .models import JobOptions
from .preflight import find_tool, run_preflight, failures
from .runner import JobRunner


def make_test_video(folder: Path, ffmpeg_dir: str = "") -> Path:
    ffmpeg = find_tool("ffmpeg", ffmpeg_dir)
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found")
    video = folder / "selfcheck-test.mp4"
    cmd = [str(ffmpeg), "-y", "-f", "lavfi",
           "-i", "testsrc=duration=5:size=320x240:rate=24",
           "-f", "lavfi", "-i", "sine=frequency=440:duration=5",
           "-shortest", "-pix_fmt", "yuv420p", str(video)]
    subprocess.run(cmd, check=True, capture_output=True, timeout=120)
    return video


def run_selfcheck(ffmpeg_dir: str = "", on_log=None) -> tuple[bool, str]:
    """Returns (passed, report). Tools-only, no stems: fast and offline."""
    log = on_log or (lambda _l: None)
    with tempfile.TemporaryDirectory(prefix="rea-selfcheck-") as tmp:
        folder = Path(tmp)
        try:
            video = make_test_video(folder, ffmpeg_dir)
        except Exception as exc:
            return False, f"FAIL step=generate-test-video: {exc}"
        out = folder / "out"
        opts = JobOptions(video=video, output_dir=out, language="en",
                          use_vlm=False, no_stems=True, packaging=False)
        bad = failures(run_preflight(opts, ffmpeg_dir))
        if bad:
            return False, "FAIL step=preflight: " + "; ".join(
                f"{c.name}: {c.message}" for c in bad)
        runner = JobRunner(opts, on_log=log, ffmpeg_dir=ffmpeg_dir)
        code = runner.run()
        if code != 0:
            return False, f"FAIL step=engine exit={code} (see run.log)"
        for name in ("breakdown.json", "report.html"):
            if not (out / name).exists():
                return False, f"FAIL step=verify missing {name}"
        return True, "PASS breakdown.json + report.html produced"
