# rea-video Studio — plan

Name: **rea-video Studio** — "Studio" because it is the workbench around the
rea-video engine: queue a breakdown, watch it, browse results, plan remakes.

## Architecture
- `src/core` — Qt-free: options/models, breakdown.json parsing, subprocess job
  runner (streaming, cancel = kill process tree, stage detection from
  `<out>/progress.json` steps survey|cut_check|local|look|finish), library
  scan, settings (JSON in %APPDATA%), secrets via keyring (Windows Credential
  Manager), dependency checks + ffmpeg auto-download, native PDF export.
- `src/ui` — PySide6 native widgets only (no Qt WebEngine, no WebView2):
  nav rail, Home / New Breakdown / Library / Settings pages, result view with
  zoomable clickable shot timeline, log drawer, first-run wizard, About.
- `src/theme` — design tokens (one file) + generated QSS, dark/light.
- Integration: rea-video as a subprocess (`python -m rea_video decompose ...`
  or `rea-video` on PATH). Keys reach the child only via environment
  (GEMINI_API_KEY / REA_VLM_*), never written to disk by this app.
  Highlights toggle maps to `--no-moments` off/on; moments need a VLM, so the
  UI disables it in tools-only mode (matches upstream behaviour).
- PDF: upstream `rea-video pdf` drives Chrome/Edge. This app instead renders
  report.md natively with QTextDocument/QPrinter — no browser engine at all.

## Screens
Home (recent cards) · New Breakdown (drop zone, options, live stages, cancel)
· Library (all breakdowns) · Result (timeline, shots, detail) · Settings ·
First-run wizard · About.

## Packaging reality
PyInstaller/Nuitka cannot cross-compile: the portable exe + Inno Setup
installer are produced by `build.ps1` on Windows 10/11 x64. This repo ships
everything that script needs; see README.
