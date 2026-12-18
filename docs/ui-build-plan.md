# v0.5.0 UI Build Plan (Tauri 2)
Logo approved (owner SVG). Repo note: owner made repo public
2026-12-17; this brief says keep private — visibility NOT changed
again pending owner clarification.
Order: tokens->CSS vars, components+gallery, pages Home/New/Running/
Result/Library/Settings/Wizard/Diagnostics/About, states/a11y, tests,
changelog, CI gate. CSP strict, no inline script, local assets only,
least-privilege capabilities (dialog open, core events; sidecar spawn
is Rust-side, no shell permission exposed to UI).
Tests: pywinauto harness (fits Tauri window; WebDriver needs extra
driver infra) + Rust keyring unit test. Limits: DPI>100%, first launch,
SmartScreen, clean-machine WebView2 = owner-side checks.
