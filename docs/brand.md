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
