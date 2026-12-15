# Security Policy

## Reporting a vulnerability

Please report vulnerabilities privately via GitHub's private vulnerability
reporting (Security tab → "Report a vulnerability") if enabled, or open a
minimal issue asking for a private contact without disclosing details.
Do not post exploit details in a public issue first.

## Security model

- API keys are stored in Windows Credential Manager via `keyring`, never
  written to disk by the app, and passed to the rea-video subprocess only
  through its environment.
- The app runs the rea-video engine as a local subprocess. In vision-model
  mode, frames/prompts are sent to the endpoint **you** configure
  (Gemini/Doubao/OpenAI-compatible); tools-only mode is fully offline.
- The app writes only to your chosen output folder and
  `%APPDATA%\ReaVideoStudio`.
- No embedded browser engine: no WebView2, no Qt WebEngine. The HTML
  report opens in your default browser only when you click the button.

## Honest limits

- Release binaries are **unsigned** (no code-signing certificate), so
  SmartScreen may warn. Verify downloads against `SHA256SUMS.txt`.
- The app has not had an independent security audit.
- Anyone with access to your Windows user account can read Credential
  Manager entries for that account; protect the account itself.
- Video files and breakdown outputs are not encrypted.
