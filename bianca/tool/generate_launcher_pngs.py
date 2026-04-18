"""
Generate launcher PNGs for API < 26: Bianca (heart) + Eric (block E).
Requires: pip install pillow
Run from bianca/: python tool/generate_launcher_pngs.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw
except ImportError:
    print("Install Pillow: pip install pillow", file=sys.stderr)
    sys.exit(1)

BG = (13, 13, 13, 255)
BIANCA = (225, 29, 72, 255)
ERIC = (6, 182, 212, 255)

DENSITIES = {
    "mipmap-mdpi": 48,
    "mipmap-hdpi": 72,
    "mipmap-xhdpi": 96,
    "mipmap-xxhdpi": 144,
    "mipmap-xxxhdpi": 192,
}


def heart_points(cx: float, cy: float, scale: float) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    for i in range(360):
        t = math.radians(i)
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * scale, cy + y * scale))
    return pts


def render_bianca(out_px: int) -> Image.Image:
    supersample = 4
    s = out_px * supersample
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    radius = int(s * 0.20)
    draw.rounded_rectangle([0, 0, s - 1, s - 1], radius=radius, fill=BG)
    scale = s * 0.018
    pts = heart_points(s * 0.5, s * 0.52, scale)
    draw.polygon(pts, fill=BIANCA)
    return img.resize((out_px, out_px), Image.Resampling.LANCZOS)


def draw_block_e(draw: ImageDraw.ImageDraw, s: int) -> None:
    """Block E in ERIC cyan (matches adaptive vector layout)."""
    k = s / 108.0
    draw.rectangle([32 * k, 26 * k, 40 * k, 82 * k], fill=ERIC)
    draw.rectangle([40 * k, 26 * k, 76 * k, 34 * k], fill=ERIC)
    draw.rectangle([40 * k, 50 * k, 70 * k, 58 * k], fill=ERIC)
    draw.rectangle([40 * k, 74 * k, 76 * k, 82 * k], fill=ERIC)


def render_eric(out_px: int) -> Image.Image:
    supersample = 4
    s = out_px * supersample
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    radius = int(s * 0.20)
    draw.rounded_rectangle([0, 0, s - 1, s - 1], radius=radius, fill=BG)
    draw_block_e(draw, s)
    return img.resize((out_px, out_px), Image.Resampling.LANCZOS)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    res = root / "android" / "app" / "src" / "main" / "res"
    for folder, px in DENSITIES.items():
        d = res / folder
        d.mkdir(parents=True, exist_ok=True)
        render_bianca(px).save(d / "launcher_icon_bianca.png", format="PNG")
        render_eric(px).save(d / "launcher_icon_eric.png", format="PNG")
        print(f"Wrote {folder}/launcher_icon_bianca.png + launcher_icon_eric.png")


if __name__ == "__main__":
    main()
