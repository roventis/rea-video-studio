# Verification matrix

Evidence run: https://github.com/roventis/rea-video-studio/actions/runs/49654701172
(artifacts `windows-ui-verification`, `rea-video-studio-windows`).
Nothing below is marked PASS from unit tests with fakes alone.

| Item | Status | Evidence / measured values |
|---|---|---|
| Step 1 GUI: launch packaged exe, main window | PASS | result.json launch=PASS, 01-main-window.png |
| Step 1 GUI: first-run wizard | PASS | dismissed via Done; wizard showed engine = exe --engine, ffmpeg found |
| Step 1 GUI: New Breakdown nav | PASS | UIA CheckBox selector |
| Step 1 GUI: Browse + file dialog select video | PASS | 03-file-dialog.png, 03-video-selected.png |
| Step 1 GUI: Run breakdown -> report | PASS | breakdown.json+report.html in Documents\rea-video-breakdowns\ui-test, engine done in 11.9s, exit 0 (run.log artifact) |
| Step 1 GUI: Help -> Run self-check | NOT RUN via GUI; same code PASS in integration job | integration job 1 passed |
| Priority Normal/Below/Idle read-back | PASS | psutil: 32 / 16384 / 64 exact |
| Memory cap cancels, message states cap | PASS | 50 MB cap, real job cancelled, memory_exceeded=True |
| Thread env in child log line | PASS | [perf] env OMP/MKL/OPENBLAS=2 in test; =1 Balanced in GUI run |
| ffmpeg -threads flag | NOT RUN — upstream builds its own ffmpeg commands; cannot inject without patching upstream | thread env is the mechanism |
| Batch queue 2 videos | NOT RUN on Windows GUI | shared job path; status column implemented |
| Retry same options | NOT RUN on Windows GUI | _last_opts reuse |
| Keep intermediates on/off | PASS | progress.json kept when on, removed after success when off |
| Dry run | NOT RUN on Windows GUI | dialog shows exact command; no process spawned by construction |
| Diagnostics fields, no key leak | PASS | fake key absent; WinVaultKeyring backend shown |
| Clean-machine first launch / SmartScreen | NOT RUN — no clean VM; windows-latest is not clean | README troubleshooting: More info -> Run anyway |
| GPU provider | NOT AVAILABLE | docs/upstream/gpu-findings.md (CPUExecutionProvider hardcoded) |

Bug found by Step 1 and fixed before release: packaged exe was missing
engine data files (rea_video/capabilities/routing.yaml,
rapidocr_onnxruntime/config.yaml) and exited code 2 on a real GUI
breakdown. build.ps1 now uses --collect-data for rea_video,
rapidocr_onnxruntime and rapidocr.
