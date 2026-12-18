# v0.5.0 Redesign Plan — Professional UI + New Logo

Status: AWAITING OWNER APPROVAL (no large changes until approved)

## Logo concept (chosen)
**Play glyph built from discrete blocks, one per shot**, inside a rounded
film-frame outline. Rationale:
- Reads instantly as video (play) + breakdown (discrete blocks = shots).
- The four blocks can carry the semantic classification colours in the
  full-colour version (filmed green / AI violet / coded blue / uncertain
  amber) with the safelight orange-to-amber gradient as the frame/lead
  block — meaning, not decoration.
- Geometric blocks stay legible at 16 px; aperture blades and film-strip
  perforations turn to mush at tray size (rejected for that reason).
- Not a generic AI/circuit/sparkle mark.
Deliverables: logo-mark.svg, logo-wordmark.svg, mono light/dark variants,
1024px PNG, multi-size .ico (16–256), 16px tray variant (simplified:
frame + 2 blocks), docs/brand.md (clear-space = height of one block,
min size 16px digital / 6mm print, palette from tokens.py, misuse rules,
WCAG AA contrast table computed from token pairs).

## Component list (shared, built before pages)
Tokens (extend only: status badge colours, stepper states, drop-zone
states) → buttons (primary/secondary/ghost/danger, all states) → cards →
drop zone → stage stepper → status badges (PASS/FAIL/WARN) → filmstrip →
shot timeline (colour-coded segments) → empty state → collapsible section
→ monospace command block with copy → search/filter bar.
Icons: stroke-based, drawn as inline SVG paths in code (no new dependency,
no licence burden beyond our own NOTICE entry), 16/20/24px.

## Order of work (small commits)
1. This plan (approval gate).
2. Tokens extension + contrast table in docs/brand.md.
3. Logo + icon set (.ico wired into PyInstaller --icon and Inno Setup).
4. Shared components.
5. Pages in brief order: Home → New Breakdown → Running → Result →
   Library → Settings → Wizard → Diagnostics/Self-check.
6. DPI/min-size/keyboard/truncation pass (1000x680 minimum, logical tab
   order, Enter = primary action, ellipsis + tooltip for long paths).
7. Before (v0.4.0, already captured) / after screenshots, light + dark,
   every page, into docs/screenshots/.
8. CHANGELOG v0.5.0 (visual changes only), version bump everywhere,
   full CI gate (integration + build + verify GUI), release with
   regenerated SHA256SUMS.txt.

## Constraints carried through
No WebView2/WebEngine/browser UI (CI bundle scan) · QSS + PySide6 only ·
all colours/radii/spacing/type from tokens.py · accessible/object names
preserved for tools/windows_ui_test.py (or test updated same commit) ·
17 unit tests + 4-job gate green · Apache-2.0/NOTICE unchanged ·
no speed/GPU/signing claims · no fake certificate · behaviour unchanged
(engine, runner, preflight, settings, keyring, installer logic).

## Known risks / honest limits
- QSS has no real shadows/blur; elevation faked with borders + surface
  steps (floating layers only get border emphasis).
- DPI scaling verified by layout rules + CI screenshots at 100%;
  125/150/200% cannot be rendered in CI — owner PC check still needed.
- Enter-as-primary-action must not fire while typing in text fields.
