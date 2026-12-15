# Contributing

Thanks for helping improve rea-video Studio.

## Setup (Windows 10/11 x64, Python 3.11)

```powershell
git clone https://github.com/roventis/rea-video-studio
cd rea-video-studio
py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
winget install Gyan.FFmpeg
.\.venv\Scripts\python src\app\main.py
```

## Tests

```powershell
$env:QT_QPA_PLATFORM = "offscreen"; $env:PYTHONPATH = "src"
.\.venv\Scripts\python -m pytest -q tests
```

All tests must pass. Core logic (`src/core`) is Qt-free and unit-tested;
UI changes need at least the smoke test to stay green.

## Pull requests

- Branch from `main`, keep changes focused, describe what and why.
- Do not add WebView2, Qt WebEngine, or any embedded browser dependency —
  CI rejects bundles containing them.
- Never commit API keys or secrets. Keys belong in Windows Credential
  Manager at runtime.
- Update CHANGELOG.md under "Unreleased" for user-visible changes.
- Keep the rea-video attribution and Apache-2.0 notices intact.
