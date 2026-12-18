"""Generate rea-video Studio logo set: play glyph from discrete shot
blocks inside a rounded film frame. Run: python tools/make_logo.py"""
from pathlib import Path
from PIL import Image, ImageDraw

A = Path("src/assets"); A.mkdir(parents=True, exist_ok=True)
ORANGE, AMBER = (255, 107, 61), (255, 176, 58)
# Semantic block colours (classification mapping in docs/brand.md):
# filmed green, AI violet, coded blue, uncertain yellow (was amber
# #e3a33b - clashed with safelight orange frame; changed to #ffd43b)
BLOCKS = [(95, 191, 122), (169, 139, 255), (90, 180, 230), (255, 212, 59)]


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def gradient(size):
    img = Image.new("RGB", (size, size))
    px = img.load()
    for y in range(size):
        for x in range(size):
            px[x, y] = lerp(ORANGE, AMBER, (x + y) / (2 * size))
    return img


def mark(size=1024, mono=None, tray=False):
    """Transparent mark. mono=(r,g,b) for single-colour version."""
    S = size * 4  # supersample
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    m = int(S * 0.06); r = int(S * 0.22); w = int(S * (0.11 if tray else 0.065))
    if mono:
        d.rounded_rectangle([m, m, S - m, S - m], r, outline=mono + (255,), width=w)
    else:
        mask = Image.new("L", (S, S), 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            [m, m, S - m, S - m], r, outline=255, width=w)
        img.paste(gradient(S), (0, 0), mask)
        d = ImageDraw.Draw(img)
    # Play triangle silhouette from discrete blocks: a grid clipped to
    # a triangle (wide at left, point at right) so it reads as "play".
    if tray:
        # 4 blocks, thick frame: 2 tall left, 1 mid, 1 point
        cells = [(0, 0), (0, 1), (1, 0), (2, 0)]
        gx, gy, gw, gh = S*0.30, S*0.28, S*0.46, S*0.44
        cw, ch = gw/3, gh/2
        for i, (cx, cy_) in enumerate(cells):
            y = gy + (cy_ * ch if cx == 0 else gh/2 - ch/2)
            d.rounded_rectangle([gx+cx*cw+4, y+4, gx+(cx+1)*cw-4, y+ch-4],
                radius=int(cw*0.16), fill=(mono or BLOCKS[i % 4]) + (255,))
    else:
        cols, rows = 5, 5
        gx, gy, gw, gh = S*0.31, S*0.27, S*0.44, S*0.46
        cw, ch = gw/cols, gh/rows; gap = cw*0.16; n = 0
        for cx in range(cols):
            # triangle: allowed half-height shrinks toward the point
            half = (rows/2) * (1 - cx/cols) + 0.5
            for ry in range(rows):
                if abs(ry - (rows-1)/2) < half:
                    col = mono or BLOCKS[n % 4]; n += 1
                    d.rounded_rectangle(
                        [gx+cx*cw+gap/2, gy+ry*ch+gap/2,
                         gx+(cx+1)*cw-gap/2, gy+(ry+1)*ch-gap/2],
                        radius=int(cw*0.18), fill=col + (255,))
    return img.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    mark(1024).save(A / "logo-1024.png")
    for s in (16, 32, 48, 256, 512):
        mark(s).save(A / f"logo-{s}.png")
    mark(64, tray=True).save(A / "logo-tray-16.png")  # rendered large, used at 16
    mark(256, mono=(242, 239, 230)).save(A / "logo-mono-light.png")
    mark(256, mono=(28, 25, 19)).save(A / "logo-mono-dark.png")
    ico = mark(256)
    ico.save(A / "app.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48),
                                   (64, 64), (128, 128), (256, 256)])
    print("logo set written")
