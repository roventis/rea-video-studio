# Verification matrix

Evidence is filled from CI runs; nothing is marked PASS from unit tests
with fakes alone. Latest run: see Actions tab (build-windows workflow),
artifacts `windows-ui-verification` and `rea-video-studio-windows`.

| Item | Status | Evidence / measured values |
|---|---|---|
| Step 1 GUI: launch packaged exe, main window visible | NOT RUN yet | pending CI verify job |
| Step 1 GUI: New Breakdown + file dialog + Run -> report | NOT RUN yet | pending CI verify job |
| Step 1 GUI: Help -> Run self-check PASS | NOT RUN (GUI); self-check logic PASS in integration job | integration job, generated 5s video |
| Priority class Normal/Below/Idle (psutil read-back) | NOT RUN yet | tests/test_windows.py::test_priority_classes_real_process |
| Memory cap cancels cleanly, message states cap | NOT RUN yet | test_memory_cap_cancels_real_job (50 MB cap) |
| Thread env in child (log line) | NOT RUN yet | test_thread_env_in_log_line |
| ffmpeg -threads flag | NOT RUN — upstream builds its own ffmpeg commands; app cannot inject -threads without patching upstream | see gpu-findings style limitation; thread env is the mechanism |
| Batch queue 2 videos | NOT RUN on Windows GUI | code path shared with single job; UI status column implemented |
| Retry same options | NOT RUN on Windows GUI | _last_opts reuse; unit-level only |
| Keep intermediates on/off | NOT RUN yet | test_keep_intermediates |
| Dry run shows command, no engine starts | NOT RUN on Windows GUI | preflight+command shown in dialog; no process spawned by construction |
| Diagnostics fields, no key leak | NOT RUN yet | test_diagnostics_no_key_leak (fake key search) |
| Clean-machine first launch / SmartScreen | NOT RUN — no clean VM available; windows-latest is not clean and SmartScreen does not gate CI launches | README troubleshooting gives exact clicks |
| GPU provider | NOT AVAILABLE (evidence: docs/upstream/gpu-findings.md) | CPUExecutionProvider hardcoded upstream |
