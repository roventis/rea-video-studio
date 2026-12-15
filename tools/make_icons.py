"""Render logo PNGs + multi-size ICO from the same geometry as logo.svg.
Uses Pillow only (no SVG rasteriser dependency at build time)."""
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "src" / "assets"


def draw(size: int) -> Image.Image:
    s = size / 256.0
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([18*s, 34*s, 238*s, 222*s], radius=26*s,
                        fill=(29, 32, 41, 255), outline=(139, 92, 246, 255),
                        width=max(1, int(10*s)))
    for x in (38, 200):
        for y in (58, 98, 138, 178):
            d.rounded_rectangle([x*s, y*s, (x+18)*s, (y+26)*s], radius=5*s,
                                fill=(242, 244, 248, 255))
    d.arc([76*s, 76*s, 180*s, 180*s], start=300, end=140,
          fill=(34, 197, 94, 255), width=max(1, int(15*s)))
    d.polygon([(150*s, 58*s), (172*s, 86*s), (140*s, 92*s)], fill=(34, 197, 94, 255))
    d.ellipse([111*s, 111*s, 145*s, 145*s], fill=(139, 92, 246, 255))
    return img


if __name__ == "__main__":
    for size in (16, 32, 48, 256, 512):
        draw(size).save(OUT / f"logo-{size}.png")
    draw(256).save(OUT / "app.ico",
                   sizes=[(16, 16), (32, 32), (48, 48), (256, 256)])
    draw(512).save(OUT / "splash.png")
    print("icons written to", OUT)
