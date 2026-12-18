# Changelog

All notable changes to rea-video Studio are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versioning follows [Semantic Versioning](https://semver.org/).

## [0.5.0] - 2026-12-17

### Changed
- New logo: play glyph from discrete shot blocks in a film frame;
  full icon set (.ico 16-256, mono variants, tray variant), docs/brand.md
  with WCAG AA contrast table; light-theme accent/semantic tokens
  darkened to meet AA.
- New Rust + WebView2 (Tauri 2) shell in tauri/ per owner decision
  2026-12-17, reversing the previous no-WebView2 rule for this app.
  Premium web UI (Home/New/Library/Settings), engine ships as sidecar,
  API keys in Windows Credential Manager via Rust keyring.
  The PySide6 build remains in the release during transition.
  Full professional UI: Home/New/Running/Result/Library/Settings/
  Wizard/Diagnostics/About, component gallery, light/dark themes,
  strict CSP (no inline script), least-privilege capabilities,
  dialog file picker, cancel, dry-run command, shot timeline.
  Unsigned; no speed/GPU claims. DPI 125/150/200% checks are for the
  owner's PC.

## [0.4.0] - 2026-12-17

### Changed
- Premium redesign ("million-dollar" pass) using the workspace design
  skills (ui-design-system, premium-frontend-ui, better-ui,
  ui-final-polish, typography-first, color-accessibility-guide):
  deep ink-navy edit bay, layered surfaces, safelight-to-amber gradient
  primary actions and progress, pill nav with accent-tint selected
  state, concentric radius scale, 8pt grid, larger type scale,
  styled scrollbars/menus/tooltips/sliders/tables/group boxes,
  visible focus rings. Functionality and automation selectors
  unchanged; verified by the same CI GUI run.

## [0.3.0] - 2026-12-15

### Added
- Windows verification gate: packaged-exe GUI run via pywinauto
  (launch, New Breakdown, file dialog, Run, report check, screenshots)
  plus Windows tests for priority class, memory cap, thread env,
  keep-intermediates and diagnostics key-leak. Release job now depends
  on integration + build + verify.
- docs/verification-matrix.md, docs/upstream/gpu-findings.md
  (GPU unavailable: upstream hardcodes CPUExecutionProvider; proposed
  upstream patch included, not applied), docs/signing.md.
- Upstream rea-video pinned to commit c0270c4 in requirements.txt.
- Signing step in workflow, disabled until secrets are configured;
  binaries remain unsigned and disclosed as such.

## [0.2.0] - 2026-12-15

### Fixed
- **Run breakdown produced no report in the packaged exe.** The runner
  launched `sys.executable -m rea_video`, which in the frozen exe
  re-launched the GUI and ignored the arguments. The exe now has a
  `--engine` entry point calling `rea_video.cli.main` in-process, and the
  runner uses it when frozen. See docs/bugs/run-breakdown.md.

### Added
- Pre-flight checks (video, ffmpeg/ffprobe, engine, output folder, disk
  space, API key) with plain-language fixes before a job starts.
- Live log saved to `run.log` in the job folder; failure dialog shows the
  last 30 lines with Copy log / Open log file.
- Performance section: CPU threads slider (OMP/MKL/OPENBLAS env), process
  priority (Windows priority class), memory cap watchdog, presets
  (Balanced/Fast/Low resource + user presets in settings.json, no keys),
  live resource panel. GPU shown as unavailable with reason: upstream
  hardcodes CPUExecutionProvider.
- Advanced options mapped to verified upstream flags: --max-vlm-shots,
  --workers, --ocr-lang, --no-packaging, --no-ocr, --no-stems, --no-asr;
  plus keep-intermediates, dry run, retry, batch queue.
- Help → Diagnostics and Help → Run self-check (real end-to-end breakdown
  on a generated 5-second video).
- CI: Windows integration job gates the release; packaged exe verified
  with `--engine --help`.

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
