"""The QuantLab mark: a Q drawn as a solid coin, split by a rising price line.

The coin is money, the line cut through it is a price chart, and the short tail
makes the shape a Q. It's drawn on a 32-unit grid so the page SVG and the
favicon PNG come from the same numbers.
"""

from __future__ import annotations

from pathlib import Path

# 32-unit grid
COIN = (15.0, 15.0, 8.8)  # centre x, centre y, radius
TAIL = ((21.0, 21.0), (24.8, 24.8))
TAIL_WIDTH = 3.6
CUT = [(4.0, 19.6), (10.2, 16.4), (13.4, 18.6), (18.4, 12.4), (20.8, 14.4), (26.0, 8.6)]  # the price line
CUT_WIDTH = 2.3
GRADIENT = ("#7b6cff", "#3f30cc")  # top to bottom, a little diagonal


def _path(points: list[tuple[float, float]]) -> str:
    return "M" + " L".join(f"{x:g} {y:g}" for x, y in points)


def mark_svg(size: int = 28) -> str:
    cx, cy, r = COIN
    (x0, y0), (x1, y1) = TAIL
    return (
        f'<svg class="ql-mark" width="{size}" height="{size}" viewBox="0 0 32 32" role="img" '
        f'aria-label="QuantLab" xmlns="http://www.w3.org/2000/svg">'
        f'<defs><linearGradient id="ql-mark-g" x1="0" y1="0" x2="9" y2="32" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{GRADIENT[0]}"/><stop offset="1" stop-color="{GRADIENT[1]}"/></linearGradient>'
        f'<mask id="ql-mark-cut" maskUnits="userSpaceOnUse" x="0" y="0" width="32" height="32">'
        f'<rect width="32" height="32" fill="#fff"/>'
        f'<path d="{_path(CUT)}" fill="none" stroke="#000" stroke-width="{CUT_WIDTH}" '
        f'stroke-linecap="round" stroke-linejoin="round"/></mask></defs>'
        f'<rect width="32" height="32" rx="9" fill="url(#ql-mark-g)"/>'
        f'<g mask="url(#ql-mark-cut)"><circle cx="{cx:g}" cy="{cy:g}" r="{r:g}" fill="#fff"/>'
        f'<path d="M{x0:g} {y0:g} L{x1:g} {y1:g}" stroke="#fff" stroke-width="{TAIL_WIDTH}" stroke-linecap="round"/></g>'
        f"</svg>"
    )


def lockup_html() -> str:
    """Mark, wordmark and a one-line description, for the top of the sidebar."""
    return (
        f'<div class="ql-brand">{mark_svg(32)}<div><div class="ql-brand-name">QuantLab</div>'
        f'<div class="ql-brand-tag">Test trading rules on real prices</div></div></div>'
    )


def write_favicon(path: Path, size: int = 64) -> Path:
    """Draw the mark as a PNG for the browser tab (Pillow, 8x supersampled)."""
    from PIL import Image, ImageChops, ImageDraw

    big = size * 8
    k = big / 32

    def rgb(h: str) -> tuple[int, int, int]:
        h = h.lstrip("#")
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

    a, b = rgb(GRADIENT[0]), rgb(GRADIENT[1])
    grad = Image.new("RGB", (big, big))
    px = grad.load()
    for y in range(big):
        for x in range(big):
            f = (x * 9 / 32 + y) / (big * (1 + 9 / 32))
            px[x, y] = tuple(round(a[i] + (b[i] - a[i]) * f) for i in range(3))
    tile = Image.new("L", (big, big), 0)
    ImageDraw.Draw(tile).rounded_rectangle([0, 0, big - 1, big - 1], radius=9 * k, fill=255)
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    img.paste(grad, (0, 0), tile)

    def stroke(draw: ImageDraw.ImageDraw, points, width: float) -> None:
        pts, w = [(x * k, y * k) for x, y in points], width * k
        draw.line(pts, fill=255, width=round(w), joint="curve")
        for x, y in pts:  # round caps and joins
            draw.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=255)

    shape = Image.new("L", (big, big), 0)
    draw = ImageDraw.Draw(shape)
    cx, cy, r = (v * k for v in COIN)
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    stroke(draw, TAIL, TAIL_WIDTH)
    cut = Image.new("L", (big, big), 0)
    stroke(ImageDraw.Draw(cut), CUT, CUT_WIDTH)
    shape = ImageChops.subtract(shape, cut)

    white = Image.new("RGBA", (big, big), (255, 255, 255, 255))
    img.paste(white, (0, 0), shape)
    img = img.resize((size, size), Image.LANCZOS)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return path
