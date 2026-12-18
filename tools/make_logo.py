"""Generate rea-video Studio logo set: play glyph from discrete shot
blocks inside a rounded film frame. Run: python tools/make_logo.py"""
from pathlib import Path
from PIL import Image, ImageDraw

A = Path("src/assets"); A.mkdir(parents=True, exist_ok=True)
ORANGE, AMBER = (255, 107, 61), (255, 176, 58)
BLOCKS = [(255, 107, 61), (95, 191, 122), (169, 139, 255), (90, 180, 230)]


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
    m = int(S * 0.06); r = int(S * 0.22); w = int(S * (0.085 if tray else 0.065))
    if mono:
        d.rounded_rectangle([m, m, S - m, S - m], r, outline=mono + (255,), width=w)
    else:
        mask = Image.new("L", (S, S), 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            [m, m, S - m, S - m], r, outline=255, width=w)
        img.paste(gradient(S), (0, 0), mask)
        d = ImageDraw.Draw(img)
    # play triangle from blocks: columns with shrinking height
    cols = 2 if tray else 4
    x0, x1 = S * 0.34, S * 0.72
    cy = S / 2; half = S * 0.24
    bw = (x1 - x0) / cols; gap = bw * 0.22
    for i in range(cols):
        t = i / cols
        h = half * (1 - t * 0.78)
        rows = 1 if tray else max(1, round(4 * (1 - t * 0.7)))
        bh = (2 * h) / rows
        for j in range(rows):
            y0 = cy - h + j * bh
            col = mono if mono else BLOCKS[(i + j) % len(BLOCKS)]
            d.rounded_rectangle(
                [x0 + i * bw + gap / 2, y0 + gap / 2,
                 x0 + (i + 1) * bw - gap / 2, y0 + bh - gap / 2],
                radius=int(bw * 0.18), fill=col + (255,))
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
