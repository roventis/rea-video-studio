# v0.5.0 Plan — Tauri 2 (Rust + WebView2) + New Logo [REVISED]

Owner decision 2026-12-17: v0.5.0 UI is a **Tauri 2 shell (Rust +
WebView2)**. The no-WebView2 rule no longer applies to this app.
Python rea-video engine ships unchanged as sidecar.

## Sidecar
- Binary: `rea-engine-x86_64-pc-windows-msvc.exe` (Tauri target-triple
  suffix), declared in tauri.conf.json `bundle.externalBin` as
  `binaries/rea-engine`. CI `tauri` job stages it from the PyInstaller
  build artifact and runs `cargo tauri build`; the existing release job
  still builds/verifies the engine exe (integration+build+verify gate).
- Rust spawns sidecar with `--engine decompose ...`, streams log lines
  to the UI as events. No engine behaviour change.

## Transition
- PySide6 build **stays in the v0.5.0 release** (exe + installer) during
  transition; Tauri build ships alongside as its own artifact/installer.
  No PySide6 pages are redesigned further. Removal is a later owner call.

## WebView2 install mode
| Mode | Installer size impact | Internet needed |
|---|---|---|
| downloadBootstrapper | ~0 (tiny bootstrapper downloaded at install) | Yes, if runtime missing |
| **embedBootstrapper (chosen)** | ~+2 MB embedded bootstrapper | Yes, only if runtime missing; bootstrapper itself offline |
| offlineInstaller | ~+130 MB full runtime | No |
Chosen: embedBootstrapper — WebView2 Runtime is preinstalled on
Windows 11 and current Windows 10, so most installs need no download;
embedding avoids a fragile download-of-the-downloader while keeping the
installer lean. Sizes are Tauri-documented approximations, not measured
on this build yet.

## Logo checkpoint (gate)
Mark/wordmark on light+dark, mark at 16/32/256px, tray at 16px shown to
owner; components/pages beyond the initial scaffold wait for owner OK.

## Constraints
Repo made public 2026-12-17 (owner decision) · unsigned + disclosed · no speed/GPU/signing claims
· API keys only in Windows Credential Manager via Rust keyring, never
shown/logged · DPI 125/150/200% + first launch = owner-side checks.
