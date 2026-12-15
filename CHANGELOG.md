# Changelog

All notable changes to rea-video Studio are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versioning follows [Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-12-15

### Added
- Native Windows desktop app (PySide6/Qt Widgets, no WebView2, no browser
  engine) wrapping the rea-video engine via subprocess.
- New Breakdown flow: drag & drop / browse (mp4, mov, mkv, webm), report
  language English/中文, tools-only offline mode or vision-model mode
  (Gemini or OpenAI-compatible endpoints such as Doubao), optional
  highlights/magic-moment analysis.
- API keys stored in Windows Credential Manager via keyring, never in files.
- Live pipeline stages from upstream progress.json (split, check cuts,
  gather evidence, decide, plan remake), cancel that kills the process
  tree, collapsible log drawer, failed-job marking.
- Home and Library views with thumbnails and dominant-production badges.
- Result view: zoomable shot timeline coloured by production type, shot
  list, evidence/remake detail, open HTML report, open VIDEO.md folder,
  native Qt PDF export.
- Settings (language, theme, ffmpeg folder, output folder, endpoint,
  reduce motion) and a first-run setup wizard with ffmpeg auto-download.
- Dark/light themes from design tokens, logo (SVG + ICO + splash).
- Windows packaging: PyInstaller onefile portable exe with bundled VC
  runtime and Qt platform plugins, Inno Setup installer, CI build with
  WebView2/WebEngine bundle check and packaged-exe self-test.
