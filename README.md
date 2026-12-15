<div align="center">

<img src="src/assets/logo-256.png" width="128" alt="rea-video Studio logo">

# rea-video Studio

**Reverse-engineer any video, shot by shot — filmed, AI-generated, or coded.**

A native Windows desktop app wrapping the open-source
[rea-video](https://github.com/JuneYaooo/rea-video) engine (Apache-2.0).

[![Latest release](https://img.shields.io/github/v/release/roventis/rea-video-studio)](https://github.com/roventis/rea-video-studio/releases/latest)
[![Build](https://github.com/roventis/rea-video-studio/actions/workflows/build-windows.yml/badge.svg)](https://github.com/roventis/rea-video-studio/actions/workflows/build-windows.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11%20x64-lightgrey)](#quick-start)
[![No WebView2](https://img.shields.io/badge/WebView2-none-success)](#why-this-is-different)

### [Download the latest release](https://github.com/roventis/rea-video-studio/releases/latest) · [Build from source](#build-from-source)

</div>

![Result view](docs/screenshots/result.png)

*Result view with a sample breakdown: shot timeline coloured by production type, evidence and remake notes per shot.*

## What it does

Drop in a video; rea-video Studio splits it into shots, gathers evidence for
each one, decides how it was most likely made, and writes a report plus a
`VIDEO.md` remake package.

| Feature | Details |
|---|---|
| Shot breakdown | Every shot labelled filmed / AI-generated / coded / uncertain, with confidence and evidence |
| Two modes | Tools-only (fully offline, free) or vision-model (Gemini, Doubao, or any OpenAI-compatible endpoint) |
| Highlights | Optional magic-moment analysis (vision-model mode) |
| Reports | HTML report, `VIDEO.md` package, native PDF export |
| Library | Past breakdowns with thumbnails and dominant-type badges |
| Languages | Report in English or 中文 |
| Live pipeline | Stage progress (split → evidence → decide → remake plan), cancel, log drawer |

## Quick start

1. **Download** `rea-video-studio.exe` (portable) or the installer from the
   [latest release](https://github.com/roventis/rea-video-studio/releases/latest).
   No Python, no WebView2, no Visual C++ Redistributable needed. The exe is
   unsigned, so Windows SmartScreen may warn on first launch
   ("More info → Run anyway"); verify it against `SHA256SUMS.txt`.
2. **Run it.** The first-run wizard checks ffmpeg and can download it for
   you. Audio models (~216 MB) download automatically on the first breakdown.
3. **Drop a video** (mp4, mov, mkv, webm) onto the window, pick a mode, and
   run the breakdown.

## Screenshots

| New Breakdown | Library |
|---|---|
| ![New Breakdown](docs/screenshots/new-breakdown.png) | ![Library](docs/screenshots/library.png) |

| Result | Settings |
|---|---|
| ![Result](docs/screenshots/result.png) | ![Settings](docs/screenshots/settings.png) |

Screenshots are real renders of the app (offscreen Qt capture); the Result
view shows a sample breakdown.

## Why this is different

- **Fully native UI** (PySide6 / Qt Widgets). No browser engine, no
  WebView2, no Qt WebEngine, no localhost server — the build fails in CI if
  any WebView2/WebEngine file enters the bundle.
- **API keys stay in Windows Credential Manager** (via `keyring`), never in
  a file, and reach the engine only through the child process environment.
- **Offline by default.** Tools-only mode needs no account and no network.
- **PDF export is rendered natively** with Qt, not by driving Chrome/Edge.

## Build from source

Windows 10/11 x64, Python 3.11:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
winget install Gyan.FFmpeg
.\.venv\Scripts\python src\app\main.py
```

Portable exe + installer (PyInstaller + Inno Setup):

```powershell
.\build.ps1
```

Tests:

```powershell
$env:QT_QPA_PLATFORM = "offscreen"; $env:PYTHONPATH = "src"
.\.venv\Scripts\python -m pytest -q tests
```

## Documentation

- [User guide](docs/user-guide.md)
- [Architecture](docs/architecture.md)
- [Changelog](CHANGELOG.md)
- [Contributing](CONTRIBUTING.md) · [Code of Conduct](CODE_OF_CONDUCT.md) · [Security](SECURITY.md)

## License

Apache-2.0 — see [LICENSE](LICENSE) and [NOTICE](NOTICE). Built on
[rea-video](https://github.com/JuneYaooo/rea-video) by JuneYaooo and
contributors. Only remake content you have the rights to.
