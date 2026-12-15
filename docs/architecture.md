# Architecture

```
src/
  app/     entry point, splash, --selftest
  ui/      native PySide6 widgets (main window, timeline)
  core/    Qt-free logic: runner, models, library, settings, deps, pdf
  theme/   design tokens -> QSS stylesheet (dark/light)
  assets/  logo SVG/PNG/ICO, splash
tests/     core unit tests + offscreen main-window smoke test
```

## Engine integration

rea-video Studio does not reimplement the analysis. It runs the upstream
[rea-video](https://github.com/JuneYaooo/rea-video) CLI as a subprocess:

```
rea-video decompose <video> -o <output> --lang en|zh [--vlm|--no-vlm]
```

- stdout/stderr stream into the log drawer.
- Progress comes from `<output>/progress.json`, whose stages map to the UI:
  `survey` (split into shots), `cut_check`, `local` (gather evidence),
  `look` (decide production method), `finish` (plan remake + report).
- Cancel kills the whole process tree (`taskkill /T` on Windows), so no
  orphaned ffmpeg is left behind. Failed/cancelled jobs get a
  `FAILED.txt` marker and appear in the Library.
- Results are parsed defensively from `breakdown.json`; shot labels map to
  filmed / AI-generated / coded / uncertain buckets for the timeline.
- Highlights use upstream "moments", which require a vision model.
- PDF export renders `report.md` natively with Qt instead of upstream's
  Chrome/Edge-driven `rea-video pdf`, keeping the app browser-engine-free.

## Packaging

`build.ps1` (Windows, also run by GitHub Actions) builds a PyInstaller
onedir bundle first for inspection, fails if any WebView2/WebEngine file is
present, verifies the Qt platform plugin (`qwindows.dll`) and bundled VC
runtime DLLs, then builds the onefile portable exe and the Inno Setup
installer, and self-tests the packaged exe.
