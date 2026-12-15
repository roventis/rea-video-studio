"""Windows-runner verification (Step 2). Real processes, no fakes for the
items marked verified; GUI-dialog items drive the real MainWindow offscreen
and are labelled as such in docs/verification-matrix.md."""
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

pytestmark = [pytest.mark.windows,
              pytest.mark.skipif(os.name != "nt", reason="Windows only")]


def test_priority_classes_real_process():
    psutil = pytest.importorskip("psutil")
    from core.performance import apply_priority
    expected = {"normal": psutil.NORMAL_PRIORITY_CLASS,
                "below_normal": psutil.BELOW_NORMAL_PRIORITY_CLASS,
                "idle": psutil.IDLE_PRIORITY_CLASS}
    for name, cls in expected.items():
        proc = subprocess.Popen([sys.executable, "-c",
                                 "import time; time.sleep(30)"])
        try:
            assert apply_priority(proc.pid, name)
            time.sleep(0.3)
            actual = psutil.Process(proc.pid).nice()
            print(f"priority {name}: expected={cls} actual={actual}")
            assert actual == cls
        finally:
            proc.kill(); proc.wait()


def test_memory_cap_cancels_real_job(tmp_path):
    """Cap far below engine use: job cancelled, message states cap."""
    from core.models import JobOptions
    from core.performance import PerfProfile, process_rss_bytes
    from core.runner import JobRunner
    from core.selfcheck import make_test_video
    video = make_test_video(tmp_path)
    profile = PerfProfile("cap-test", 2, "normal", 0.05)  # 50 MB cap
    opts = JobOptions(video=video, output_dir=tmp_path / "out",
                      no_stems=True, packaging=False,
                      perf=profile.to_dict())
    lines = []
    runner = JobRunner(opts, on_log=lines.append)
    code = runner.run()
    print("exit", code, "memory_exceeded", runner.memory_exceeded)
    assert runner.memory_exceeded
    assert any("cap exceeded" in l and "0.05" in l for l in lines)
    assert (tmp_path / "out" / "run.log").exists()


def test_thread_env_in_log_line(tmp_path):
    from core.models import JobOptions
    from core.performance import PerfProfile
    from core.runner import JobRunner
    from core.selfcheck import make_test_video
    video = make_test_video(tmp_path)
    profile = PerfProfile("threads", 3, "normal", 0)
    opts = JobOptions(video=video, output_dir=tmp_path / "out",
                      no_stems=True, packaging=False,
                      perf=profile.to_dict())
    lines = []
    assert JobRunner(opts, on_log=lines.append).run() == 0
    perf_lines = [l for l in lines if l.startswith("[perf]")]
    print(perf_lines)
    assert any("OMP_NUM_THREADS': '3'" in l or 'OMP_NUM_THREADS=3' in l
               or "'OMP_NUM_THREADS': '3'" in l for l in perf_lines)
    assert (tmp_path / "out" / "breakdown.json").exists()


def test_keep_intermediates(tmp_path):
    from core.models import JobOptions
    from core.runner import JobRunner
    from core.selfcheck import make_test_video
    video = make_test_video(tmp_path)
    for keep, expect_progress in ((True, True), (False, False)):
        out = tmp_path / f"out-{keep}"
        opts = JobOptions(video=video, output_dir=out, no_stems=True,
                          packaging=False, keep_intermediates=keep)
        assert JobRunner(opts).run() == 0
        assert (out / "progress.json").exists() == expect_progress


def test_diagnostics_no_key_leak(monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication, QDialog, QPlainTextEdit
    app = QApplication.instance() or QApplication([])
    from ui.main_window import MainWindow
    fake = "FAKE-KEY-DO-NOT-LEAK-12345"
    monkeypatch.setenv("GEMINI_API_KEY", fake)
    window = MainWindow()
    # capture dialog text without exec()
    captured = {}
    orig_exec = QDialog.exec
    def fake_exec(self):
        for w in self.findChildren(QPlainTextEdit):
            captured["text"] = w.toPlainText()
        return 0
    monkeypatch.setattr(QDialog, "exec", fake_exec)
    window.show_diagnostics()
    text = captured.get("text", "")
    print(text)
    assert fake not in text
    for field in ("rea-video Studio", "CPU:", "RAM:", "Keyring backend:"):
        assert field in text
    window.close(); app.processEvents()
