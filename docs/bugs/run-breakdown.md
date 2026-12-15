# Bug: "Run breakdown" produces no report in the packaged exe (v0.1.0)

## Observed behaviour
On Windows, user adds a video, clicks "Run breakdown", nothing useful
happens, no report is produced, no error is shown.

## Root cause (confirmed)
`src/core/runner.py::find_rea_video()` returned
`[sys.executable, "-m", "rea_video"]` whenever the `rea-video` console
script was not on PATH but the `rea_video` package was importable.
In the PyInstaller `--windowed` exe both conditions hold (engine is
bundled via `--collect-submodules rea_video`; no console script exists),
and `sys.executable` is `rea-video-studio.exe` itself — not a Python
interpreter. The "engine" child process therefore re-launched the GUI,
which ignored the `decompose ...` arguments (it only special-cases
`--selftest`), so no analysis ever ran. If the package had not been
importable, `build_command()` fell back to `["rea-video", ...]`, which is
also not on PATH in the packaged app. Either way the job could not run.
Compounding factors: no pre-flight ffmpeg check before starting, and a
windowed exe has no console, so any error was invisible; the job log was
not saved to disk.

## Evidence
- Code inspection: `find_rea_video()` / `build_command()` in v0.1.0
  `src/core/runner.py` (no `sys.frozen` check anywhere).
- Frozen simulation (sys.frozen=True, sys.executable=the exe):
  `build_command(...)` produced `['rea-video', 'decompose', ...]` locally
  (package not importable in the dev venv) and, with the bundled package
  importable as in the exe, `[<exe>, '-m', 'rea_video', 'decompose', ...]`
  — i.e. relaunching the GUI with ignored arguments.
- Upstream entry point verified in the installed package:
  `rea-video = "rea_video.cli:main"` (pyproject `[project.scripts]`),
  `rea_video/cli.py: def main(argv=None) -> int`, plus `rea_video/__main__.py`.
- A Windows debug (--console) build could not be run from the Linux dev
  VM; instead CI now runs the packaged exe with `--engine --help` and an
  end-to-end integration self-check on windows-latest, which is stronger
  evidence than a one-off debug run.

## Fix (v0.2.0)
- `--engine <args>` entry point in the exe: calls `rea_video.cli.main()`
  in-process, never starts the GUI, reopens stdout/stderr fds so output
  reaches the parent pipe despite `--windowed`.
- Runner: frozen -> `[sys.executable, "--engine", ...]`; source ->
  `[python, "-m", "rea_video", ...]` or console script. Never bare
  `sys.executable` without a frozen check.
- Pre-flight checks with plain-language failures, live log + `run.log`
  in the job folder, error dialog with last 30 log lines.
