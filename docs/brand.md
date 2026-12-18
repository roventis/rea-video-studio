# Brand — rea-video Studio

Logo: play glyph built from discrete shot blocks inside a rounded film
frame. Blocks carry semantic colours (filmed/AI/coded/uncertain); frame
uses the safelight orange-to-amber gradient. Files in src/assets/:
logo-1024/512/256/48/32/16.png, logo-mono-light/dark.png,
logo-tray-16.png (simplified 2-block variant for 16px), app.ico
(16/24/32/48/64/128/256). Regenerate: python tools/make_logo.py.

Rules: clear space = height of one block on all sides; minimum size
16px digital / 6mm print; never stretch, rotate, recolour outside the
palette, add shadows, or place on busy imagery.

Palette (src/theme/tokens.py): ink navy #0a0d17, surfaces
#141927/#1c2236/#252c44, accent #ff6b3d -> #ffb03a, text #f2efe6,
muted #a3a8bd; light bg #f4f1ea, accent #c23a18.

## WCAG contrast (computed from tokens)
| Pair | Dark | Light | AA |
|---|---|---|---|
| text on bg | 16.87 | 15.54 | pass |
| text on surface | 15.24 | 17.25 | pass |
| muted on bg | 8.21 | 6.16 | pass |
| muted on surface | 7.42 | 6.84 | pass |
| accent_text on accent | 6.63 | 5.37 | pass |
| accent on bg | 6.85 | 4.76 | pass |
| filmed on bg | 8.51 | 5.68* | pass |
| ai on bg | 7.23 | 5.11 | pass |
| coded on bg | 8.41 | 4.59 | pass |
| uncertain on bg | 8.84 | 5.9* | pass |
| danger on bg | 5.77 | 4.63 | pass |
*after 2026-12-17 token darkening for AA (filmed #25703c, uncertain #8a5408).

## Block colour mapping (semantic, not decorative)
| Colour | Hex | Classification |
|---|---|---|
| Green | #5cc57a | Filmed |
| Violet | #a78bfa | AI-generated |
| Blue | #5ab4e8 | Coded |
| Bronze | #a87408 | Uncertain |
Frame gradient safelight orange #ff6b3d -> amber #ffb03a is brand accent.
Uncertain decision (option b, unified): logo and tokens.py both use
**#a87408** in dark and light. Amber #e3a33b clashed with the orange
frame; yellow #ffd43b failed light-background contrast (1.26:1).
#a87408 contrast: dark bg 4.77:1 (AA text pass), light bg 3.60:1
(AA large text / badge / graphic pass; not AA small body text on
light — uncertain is used as badge/label, never body copy).
No single yellow/amber can pass 4.5:1 on both backgrounds
(max achievable minimum ratio is ~4.1:1).
Tray variant: plain triangle + thick frame (simplified mark).

Canonical mark: owner-supplied SVG geometry in src/assets/logo-mark.svg
(2026-12-17); wordmark/mono/tray SVGs alongside. PNG/ICO regenerated
from the same geometry; dark semantic tokens match the SVG hex values.
