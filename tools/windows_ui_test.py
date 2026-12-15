"""Step 1: drive the PACKAGED exe on windows-latest via pywinauto (UIA).

Usage: python tools/windows_ui_test.py <exe> <outdir>
Screenshots + result.json + run.log copy land in <outdir>. Exit 1 on any
failed step, printing the last 50 lines of run.log if present.
This is a real GUI test; if UIA cannot see the Qt window it fails loudly
with the blocker instead of silently passing.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

EXE, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
result = {"steps": {}}


def shot(name):
    try:
        from PIL import ImageGrab
        ImageGrab.grab().save(OUT / f"{name}.png")
    except Exception as exc:
        print(f"screenshot {name} failed: {exc}")


def fail(step, msg):
    result["steps"][step] = f"FAIL: {msg}"
    (OUT / "result.json").write_text(json.dumps(result, indent=2))
    print(f"FAIL {step}: {msg}")
    for log in Path.home().glob("Documents/rea-video-breakdowns/*/run.log"):
        print("\n".join(log.read_text(errors="replace").splitlines()[-50:]))
    sys.exit(1)


def main():
    from pywinauto import Application
    # generated 5s test video
    video = OUT / "ui-test.mp4"
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi",
                    "-i", "testsrc=duration=5:size=320x240:rate=24",
                    "-pix_fmt", "yuv420p", str(video)],
                   check=True, capture_output=True)
    # Onefile exe spawns a child process; connect via Desktop, not the
    # launcher PID. First-run wizard is modal: dismiss it via Done.
    from pywinauto import Desktop
    subprocess.Popen([str(EXE)])
    desktop = Desktop(backend="uia")
    win = None
    deadline = time.time() + 90
    while time.time() < deadline:
        for w in desktop.windows():
            if "rea-video Studio" in (w.window_text() or ""):
                win = w
                break
        if win:
            break
        time.sleep(2)
    if win is None:
        shot("01-launch-failed")
        fail("launch", "main window not visible via UIA after 90s")
    result["steps"]["launch"] = "PASS"
    app = Application(backend="uia").connect(handle=win.handle)
    win = app.window(handle=win.handle)
    shot("01-main-window")
    time.sleep(2)
    try:
        done = win.child_window(title="Done", control_type="Button")
        if done.exists(timeout=5):
            done.click_input()
            result["steps"]["first_run_wizard"] = "PASS (dismissed)"
            time.sleep(1)
            shot("01b-after-wizard")
    except Exception as exc:
        print(f"wizard dismiss: {exc}")
    # New Breakdown nav
    try:
        win.child_window(title="New Breakdown", control_type="CheckBox").click_input()
        result["steps"]["nav_new_breakdown"] = "PASS"
    except Exception as exc:
        shot("02-nav-failed")
        try:
            titles = [(d.window_text(), d.element_info.control_type)
                      for d in win.descendants() if d.window_text()]
            print("UIA descendants:", titles[:60])
        except Exception as dump_exc:
            print(f"descendant dump failed: {dump_exc}")
        fail("nav", str(exc))
    shot("02-new-breakdown")
    # Browse -> native file dialog -> type path + Enter (keyboard is the
    # reliable route for the Windows common dialog)
    try:
        win.child_window(title_re="Browse.*", control_type="Button").click_input()
        time.sleep(3)
        shot("03-file-dialog")
        from pywinauto.keyboard import send_keys
        send_keys(str(video.resolve()), with_spaces=True)
        time.sleep(1)
        send_keys("{ENTER}")
        time.sleep(2)
        result["steps"]["file_dialog"] = "PASS"
    except Exception as exc:
        shot("03-file-dialog-failed"); fail("file_dialog", str(exc))
    shot("03-video-selected")
    # Run breakdown
    try:
        btn = win.child_window(title_re="Run breakdown.*", control_type="Button")
        btn.wrapper_object().invoke()  # UIA Invoke: works below the fold
        result["steps"]["run_clicked"] = "PASS"
    except Exception as exc:
        shot("04-run-failed"); fail("run", str(exc))
    deadline = time.time() + 420
    found = None
    while time.time() < deadline:
        for bd in list(Path.home().glob(
                "Documents/rea-video-breakdowns/*/breakdown.json")) + list(
                Path.home().glob("**/ui-test*/breakdown.json")):
            if (bd.parent / "report.html").exists():
                found = bd.parent
                break
        if found:
            break
        for w in Desktop(backend="uia").windows():
            if "Breakdown failed" in (w.window_text() or ""):
                shot("04-breakdown-failed-dialog")
                fail("breakdown_output",
                     "app showed 'Breakdown failed' dialog; see screenshot")
        time.sleep(5)
    shot("04-after-run")
    if not found:
        fail("breakdown_output", "breakdown.json/report.html not produced in 600s")
    result["steps"]["breakdown_output"] = f"PASS {found}"
    log = found / "run.log"
    if log.exists():
        (OUT / "run.log").write_text(log.read_text(errors="replace"))
    (OUT / "result.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
    win.close()


if __name__ == "__main__":
    main()
