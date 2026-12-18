# rea-video Studio — Full Report (A to Z)

Version covered: **v0.4.0** (2026-12-17) · Repo: https://github.com/roventis/rea-video-studio (public since 2026-12-17, owner decision)
Release: https://github.com/roventis/rea-video-studio/releases/tag/v0.4.0

## 1. What it is
A native Windows desktop app (real software, own window) that wraps the
open-source **rea-video** engine: drop a reference video, get a shot-by-shot
breakdown — every shot classified filmed / AI-generated / coded / uncertain,
with storyboard frames, timeline, HTML report, VIDEO.md remake plan,
packaging/SFX/stems analysis, and optional vision-model (Gemini/Doubao)
highlights. Built for Roventis Technologies by Muse at Prajwal C's direction.

## 2. Where it came from (sources used)
| Source | What was taken |
|---|---|
| JuneYaooo/rea-video (GitHub, Apache-2.0) | The analysis engine itself, pinned at commit `c0270c4`; its CLI (`rea-video decompose`), flags, outputs, skill docs. Attribution in NOTICE/LICENSE. |
| User-supplied v2 zip | Starting Studio codebase (PySide6 shell, runner, settings, installer, first workflow). |
| Workspace design skills (installed from GitHub) | v0.4.0 redesign system — see §6. |
| PySide6 / Qt 6 | Native GUI toolkit. Qt WebEngine explicitly excluded. |
| PyInstaller | Portable onefile exe + onedir inspection build. |
| Inno Setup | Windows installer. |
| ffmpeg/ffprobe | External media tools (wizard-guided install, never bundled silently). |
| keyring | API keys in Windows Credential Manager only. |
| pywinauto + psutil + Pillow | CI GUI automation and measured Windows verification. |
| GitHub Actions windows-latest | Real Windows build + test machines. |

## 3. Hard rules honoured
- **No WebView2, no Qt WebEngine, no browser/localhost UI.** Verified by
  scanning the bundle in CI on every build.
- No Python or VC++ Redistributable needed on the user's PC (VC runtime
  DLLs bundled: vcruntime140, msvcp140 family).
- API keys only in Windows Credential Manager; never in logs, diagnostics,
  presets, screenshots or artifacts (tested with a fake key).
- Unsigned binaries disclosed as unsigned; no fake/self-signed certificate.
- No GPU or speed claims without measurement (GPU is unavailable: upstream
  hardcodes CPUExecutionProvider — docs/upstream/gpu-findings.md).
- Apache-2.0 + upstream attribution preserved.

## 4. Architecture
```
rea-video-studio.exe (PyInstaller onefile, windowed)
├── GUI process (PySide6)          src/ui/main_window.py
│   ├── Home / New Breakdown / Library / Result / Settings pages
│   ├── Performance card, Advanced options, Batch queue
│   └── Help → Diagnostics / Run self-check / About
├── --engine mode (same exe)       src/app/main.py
│   └── calls rea_video.cli.main() in-process as a child process
├── Core                           src/core/
│   ├── runner.py      job process, run.log, priority, memory watchdog
│   ├── performance.py presets, thread env, RSS, GPU detection
│   ├── preflight.py   input/ffmpeg/engine/output/disk/key checks
│   ├── selfcheck.py   generated-video end-to-end proof
│   ├── models/settings/deps/library
└── Theme                          src/theme/tokens.py (all design tokens)
```
Key bug history: v0.1.0 "Run breakdown" relaunched the GUI because the
frozen exe invoked `sys.executable -m rea_video`; fixed in v0.2.0 with the
`--engine` entry point (docs/bugs/run-breakdown.md). v0.2.0 exe also missed
engine data files (routing.yaml, rapidocr config.yaml); found by the GUI
test and fixed in v0.3.0 via PyInstaller `--collect-data`. Do not use v0.2.0.

## 5. Features
Drag-drop/browse (mp4/mov/mkv/webm) · English/Chinese reports · tools-only
offline or Gemini/Doubao vision model · highlights · live stages + log +
cancel · batch queue · retry · dry run (shows exact command) · performance
presets (Balanced/Fast/Low resource, threads, priority class, memory cap
with clean cancel) · advanced flags (workers, OCR language, no-OCR/stems/
ASR/packaging, keep intermediates) · library of past breakdowns · result
view with shot timeline · HTML report, VIDEO.md folder, native PDF export ·
settings + first-run wizard (ffmpeg/model guidance) · diagnostics dialog
(no secrets) · built-in self-check.

## 6. Design system (v0.4.0 "million-dollar" pass)
Skills applied, and what each contributed:
| Skill | Contribution |
|---|---|
| ui-design-system | Token architecture, 8pt spacing grid, type/radius scales |
| premium-frontend-ui | Strong identity: cinematic ink-navy edit bay, gradient accent, depth |
| better-ui | Concentric radius (outer = inner + padding), borders for structure, hover/pressed/focus states |
| ui-final-polish | Hierarchy first: hero title, eyebrow caption, anchored primary action |
| typography-first | One family (Segoe UI Variable), 11–34px scale, weight hierarchy |
| color-accessibility-guide | WCAG-checked pairs: body >12:1, muted >4.5:1, dark text on bright gradient |
| minimalist-ui / design-polish | Restraint: semantic colours never used as decoration |

Tokens: bg `#0a0d17` ink navy · surfaces `#141927/#1c2236/#252c44` layered ·
accent gradient safelight orange `#ff6b3d` → amber `#ffb03a` · text warm
paper `#f2efe6` · semantic filmed green / AI violet / coded blue /
uncertain amber. Light theme mirrors on warm paper. Radius 10/16/pill.
Styled: cards, pill nav with accent-tint selection, gradient primary
buttons/progress/checkboxes/sliders, scrollbars, menus, tooltips, tables,
group boxes, focus rings. All in `src/theme/tokens.py`; no colour lives
anywhere else.

## 7. Verification (backtest) — evidence, not claims
Release gate: `release` job needs `integration + build + verify`; a failed
or skipped gate means no release. Latest run 50236059410 (v0.4.0): all green.
- Unit tests: 17 passed (Windows CI).
- Integration: real end-to-end breakdown of a generated video on Windows.
- Packaged-exe GUI run (pywinauto/UIA): launch → wizard → New Breakdown →
  native file dialog → Run → `breakdown.json` + `report.html` produced,
  screenshots + run.log uploaded as artifacts. All steps PASS.
- Measured on Windows: priority classes read back exact (32/16384/64),
  50 MB memory cap cancels a real job with cap in message, thread env in
  log line, keep-intermediates both ways, diagnostics contains no key.
- Frozen-exe checks: `--selftest` exit 0 + marker, `--engine --help` works,
  no WebView2/WebEngine files, Qt platform plugin + VC DLLs present.
- Full matrix: docs/verification-matrix.md.

## 8. Releases
| Version | Date | Headline |
|---|---|---|
| v0.1.0 | 2026-12-15 | First release: exe + installer + source + checksums |
| v0.2.0 | 2026-12-15 | Run-breakdown fix, performance, preflight, diagnostics (exe has data-file bug — do not use) |
| v0.3.0 | 2026-12-15 | Windows GUI verification gate, GPU findings, signing evaluation |
| v0.4.0 | 2026-12-17 | Premium redesign, same gates green |

Each release: `rea-video-studio.exe` (~157 MB portable),
`rea-video-studio-setup.exe`, source zip, `SHA256SUMS.txt`.

## 9. Honest limits / not verified
- First launch on the owner's own PC + SmartScreen behaviour: NOT RUN
  (no clean VM; CI Windows is not a clean machine). Exe is unsigned:
  SmartScreen → More info → Run anyway.
- Batch/retry/dry-run via GUI: implemented, not GUI-automated yet.
- GPU: unavailable (upstream CPU-only); proposed upstream patch in
  docs/upstream/, not applied. No speed claims.
- Code signing: evaluated in docs/signing.md — SignPath Foundation free
  after repo goes public (recommended); Azure likely ineligible for an
  India individual; OV ~$100–400/yr; EV buys no SmartScreen advantage.
  Workflow signing step exists, disabled until secrets configured.
- Repo is private; public visibility is the owner's decision.
- ffmpeg is external (wizard guides install); audio models (~216 MB)
  download on first stem run.

## 10. How to use (owner PC)
1. Download `rea-video-studio.exe` from the v0.4.0 release.
2. SmartScreen: More info → Run anyway. First-run wizard → Done.
3. Help → Run self-check → expect PASS.
4. New Breakdown → Browse a video → Run breakdown.
5. Output + `run.log`: `Documents\rea-video-breakdowns\<video>\`.
   If anything fails, send that run.log + error-dialog screenshot.

## 11. Repo map
`src/` app+core+ui+theme · `tests/` unit/integration/windows ·
`tools/windows_ui_test.py` GUI backtest · `build.ps1` build+verify ·
`.github/workflows/build-windows.yml` 4-job gate ·
`installer/` Inno Setup · `docs/` architecture, user guide, bug report,
verification matrix, GPU findings, signing, screenshots.

## 12. v0.5.0 update (2026-12-17, owner decision)
- **Rust + WebView2 (Tauri 2)** shell added in `tauri/`, reversing the
  previous no-WebView2 rule for this app only, at the owner's explicit
  instruction. Web UI (Home/New/Library/Settings) in the same ink-navy +
  safelight-gradient design; Rust backend: preflight, run breakdown with
  live log streaming, library scan, API keys in Windows Credential
  Manager via Rust keyring (never displayed/logged).
- Python rea-video engine ships unchanged as sidecar `rea-engine.exe`
  (PyInstaller build, `--engine` mode). No behaviour change.
- New logo: play glyph from discrete shot blocks in a film frame;
  .ico 16-256, mono variants, tray variant; docs/brand.md with WCAG AA
  contrast table (light tokens darkened to pass AA).
- PySide6 build remains in the release during transition.
- Still unsigned, repo public since 2026-12-17, no speed/GPU claims. DPI 125/150/200%
  and first launch on the owner's PC remain owner-side checks.
  WebView2 Runtime is required by the Tauri build (preinstalled on
  Windows 11 / current Windows 10; installer can fetch it if missing).
