# rea-video Studio

Native Windows desktop workbench for [rea-video](https://github.com/JuneYaooo/rea-video),
the open-source engine that reverse-engineers a video shot by shot — filmed,
AI-generated, or coded — and writes a breakdown report plus a `VIDEO.md` package.

**No WebView2.** The UI is fully native Qt widgets (PySide6). No Tauri, no
pywebview, no Qt WebEngine, no embedded browser anywhere. PDF export is
rendered natively with Qt, not by driving Chrome/Edge (which is what
upstream `rea-video pdf` does — a deliberate difference).

## Features

- Drag & drop / browse a video (mp4, mov, mkv, webm), including paths with
  spaces and Chinese characters
- Options: report language (English / 中文), tools-only offline mode or
  vision-model mode, highlights/magic-moment analysis (vision model only,
  matching upstream)
- API keys (Gemini, or OpenAI-compatible such as Doubao/Ark) stored in
  **Windows Credential Manager** via `keyring` — never in a file. Keys reach
  the engine only through the child process environment
- Live pipeline stages (split → check cuts → gather evidence → decide →
  plan remake) driven by upstream `progress.json`, cancel button that kills
  the whole process tree (no orphaned ffmpeg), collapsible log drawer
- Library + Home cards with thumbnails and dominant-production badges;
  result view with a zoomable, clickable shot timeline coloured by
  production type (filmed green, AI violet, coded blue, uncertain amber),
  shot list and evidence/remake detail pane
- Open `report.html` in your default browser, open the `VIDEO.md` folder,
  export PDF natively
- Settings: language, theme (dark/light), ffmpeg folder, output folder,
  model endpoint, reduce motion
- First-run setup wizard: checks ffmpeg, rea-video, Python and the audio
  models; can auto-download ffmpeg on Windows. UVR/BandIt models (~216 MB)
  download automatically on the first breakdown, as upstream does
- Failed/cancelled jobs are marked (`FAILED.txt`) and shown in the Library

## Run from source

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
winget install Gyan.FFmpeg   # then open a new terminal
.\.venv\Scripts\python src\app\main.py
```

## Build the portable exe + installer (Windows only)

PyInstaller cannot cross-compile, so packaging runs on Windows 10/11 x64:

```powershell
winget install JRSoftware.InnoSetup   # optional, for the installer
.\build.ps1
```

Outputs `dist\rea-video-studio.exe` (portable) and
`dist\rea-video-studio-setup.exe` (Inno Setup installer). The script fails
the build if any WebView2 reference appears in the exe.

## Getting a vision-model API key (optional)

- **Gemini:** create a key at <https://aistudio.google.com/apikey>, paste it
  in New Breakdown → API key. It is saved to Windows Credential Manager.
- **Doubao / other OpenAI-compatible:** choose that provider, enter the
  endpoint base URL (ending in `/v1`), the model name, and the key.
- No key? Tools-only mode runs fully offline for free; labels that need
  eyes on frames are marked uncertain instead of guessed.

## Troubleshooting

- **ffmpeg not found** — install it (`winget install Gyan.FFmpeg`), reopen
  the app, or set its folder in Settings. The setup wizard can also
  download a static build into `%APPDATA%\ReaVideoStudio\ffmpeg`.
- **rea-video not found** — `pip install "rea-video[ocr] @ git+https://github.com/JuneYaooo/rea-video"`.
  On Python ≤ 3.12, if OpenCV conflicts:
  `pip uninstall -y opencv-python && pip install --force-reinstall --no-deps "opencv-python-headless>=4.8,<5"`.
- **First run is slow** — audio separation models download once (~216 MB).
  A 30-second video takes about a minute offline after that.
- **VLM failed** — the report still completes offline; check the `VLM:`
  status in the result view and your key/endpoint.
- Settings live in `%APPDATA%\ReaVideoStudio\settings.json`; breakdowns in
  your chosen output folder (default `Documents\rea-video-breakdowns`).
  The app writes nowhere else.

## Tests

```bash
python -m pytest -q
```

Core wrapper tests (command building, env/key handling, breakdown parsing,
library scan, cancel kills the process tree) plus a main-window smoke test
and a no-WebEngine source check.

## License / attribution

Apache-2.0. Built on rea-video by JuneYaooo and contributors
(<https://github.com/JuneYaooo/rea-video>). Only remake content you have
the rights to.
