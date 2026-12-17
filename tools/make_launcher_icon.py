"""Draw the launcher icon: the PATO duck in an orbital ring.

    python tools/make_launcher_icon.py

Writes launcher/assets/pato.ico (16-256 px) and pato-<size>.png. The files are
committed, so a release build does not run this script. Sizes up to 24 px use
a simpler drawing with a thicker ring so the icon stays legible in the taskbar.
"""

import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

NAVY = (20, 34, 61, 255)  # --panel2
RIM = (44, 61, 94, 255)  # --line2
DEEP = (10, 17, 32, 255)  # --bg
YELLOW = (255, 216, 74, 255)  # --brand
BEAK = (255, 107, 74, 255)  # --alert
INK = (231, 237, 246, 255)  # --ink
TILT = math.radians(-22)
OUT = Path(__file__).resolve().parents[1] / "launcher/assets"
SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)


def ring(s, rx, ry, width, color, half=None, pad=0):
    """An elliptic ring on its own layer, tilted. half='near' keeps the front half."""
    layer = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    c = s / 2
    box = (c - rx - pad, c - ry - pad, c + rx + pad, c + ry + pad)
    d.ellipse(box, outline=color, width=round(width + 2 * pad))
    if half == "near":
        cut = Image.new("L", (s, s), 0)
        ImageDraw.Draw(cut).rectangle((0, c, s, s), fill=255)
        layer.putalpha(ImageChops.multiply(layer.getchannel("A"), cut))
    return layer.rotate(math.degrees(-TILT), resample=Image.BICUBIC, center=(c, c))


def satellite_xy(s, rx, ry, angle):
    c = s / 2
    x, y = rx * math.cos(angle), ry * math.sin(angle)
    return (
        c + x * math.cos(TILT) - y * math.sin(TILT),
        c + x * math.sin(TILT) + y * math.cos(TILT),
    )


def duck(draw, ox, oy, k, eye=True):
    """The duck of pato/web/duck.svg, its 0..60 drawing scaled by k at (ox, oy)."""

    def p(x, y):
        return ox + x * k, oy + y * k

    draw.polygon([p(8, 27), p(23, 33), p(15, 43)], fill=YELLOW)
    draw.ellipse([*p(11, 29.5), *p(51, 54.5)], fill=YELLOW)
    draw.ellipse([*p(30.5, 13.5), *p(51.5, 34.5)], fill=YELLOW)
    draw.polygon([p(49.5, 20.5), p(61, 25), p(49.5, 29.5)], fill=BEAK)
    if eye:
        draw.ellipse([*p(41.6, 19.1), *p(46.4, 23.9)], fill=DEEP)


def large(size):
    s = 1024
    c, rx, ry, w = s / 2, 470, 172, 56
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    # The far half of the ring passes behind the badge.
    img.alpha_composite(ring(s, rx, ry, w * 0.8, YELLOW[:3] + (170,)))
    d = ImageDraw.Draw(img)
    r = 344
    d.ellipse((c - r - 14, c - r - 14, c + r + 14, c + r + 14), fill=DEEP)
    d.ellipse((c - r, c - r, c + r, c + r), fill=NAVY, outline=RIM, width=18)
    duck(d, c - 330, c - 300, 10.6)
    # The near half crosses in front of it, with a small satellite on it.
    img.alpha_composite(ring(s, rx, ry, w, DEEP, "near", pad=14))
    img.alpha_composite(ring(s, rx, ry, w, YELLOW, "near"))
    d = ImageDraw.Draw(img)
    sx, sy = satellite_xy(s, rx, ry, 0.5)
    d.ellipse((sx - 64, sy - 64, sx + 64, sy + 64), fill=DEEP)
    d.ellipse((sx - 46, sy - 46, sx + 46, sy + 46), fill=INK)
    return img.resize((size, size), Image.LANCZOS)


def small(size):
    s = 512
    c, rx, ry, w = s / 2, 244, 64, 44
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = 212
    d.ellipse((c - r, c - r, c + r, c + r), fill=NAVY, outline=RIM, width=16)
    duck(d, c - 200, c - 214, 6.6, eye=size >= 20)
    # The ring runs low, under the duck's head, so both stay readable.
    low = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    low.alpha_composite(ring(s, rx, ry, w, DEEP, "near", pad=12))
    low.alpha_composite(ring(s, rx, ry, w, YELLOW, "near"))
    img.alpha_composite(low.transform((s, s), Image.AFFINE, (1, 0, 0, 0, 1, -70)))
    return img.resize((size, size), Image.LANCZOS)


def render(size):
    return small(size) if size <= 24 else large(size)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    images = {size: render(size) for size in SIZES}
    for size in (16, 24, 32, 48, 64, 128, 256):
        images[size].save(OUT / f"pato-{size}.png", optimize=True)
    big = images[256]
    big.save(
        OUT / "pato.ico",
        sizes=[(n, n) for n in SIZES],
        append_images=[images[n] for n in SIZES if n != 256],
    )
    print("wrote", OUT)


if __name__ == "__main__":
    main()
