#!/usr/bin/env python3
"""Draws the README hero: assets/hero-dark.png and assets/hero-light.png.

An ASCII-art landscape: layered hill-country ridges under a rising sun, with mist
in the valleys and stars in the sky. Every mark in the picture is a text
character from a monospace font.

Needs Pillow:  pip install pillow
Run:           python scripts/make_hero.py
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1200, 340  # output size in pixels
S = 2  # drawn at twice the size, then scaled down for smooth glyphs
FONT_PX, LINE_PX = 10, 11
SEED = 7  # change for a different (but repeatable) sky and ridgeline

THEMES = {
    "dark": {"page": "#0d1117", "border": "#30363d", "far": "#5a5f8a", "near": "#a78bfa",
             "mist": "#4b5563", "star": "#6e7681", "sun": "#f5b54a", "glow": "#7c5a2a"},
    "light": {"page": "#ffffff", "border": "#d0d7de", "far": "#b9a7f5", "near": "#6d28d9",
              "mist": "#c9d1d9", "star": "#afb8c1", "sun": "#d97706", "glow": "#f3c98b"},
}

# ridgelines, far to near: (base height as a share of H, list of (amplitude, frequency, phase))
RIDGES = [
    (0.46, [(0.16, 1.3, 0.6), (0.06, 3.7, 1.1), (0.015, 11.0, 2.0)]),
    (0.62, [(0.14, 1.1, 3.4), (0.05, 3.1, 0.2), (0.015, 9.0, 0.9)]),
    (0.80, [(0.09, 1.7, 5.0), (0.04, 4.6, 1.7), (0.012, 13.0, 0.4)]),
]
LAYER_RAMPS = [" .:-=+", " .:-=+*#", " .:-=+*#%@"]  # body shading, light to dense
SUN_X, SUN_Y, SUN_R = 0.66, 0.36, 58  # centre as shares of W/H, radius in pixels
SUN_RAMP = "-=+*#%@"
FADE = [0.22, 0.22, 0.26]  # how far below its crest (share of H) a ridge fades to mist
STAR_CHARS = ".'`*+"
STAR_CHANCE = 0.035

FONT_DIRS = ["C:/Windows/Fonts", "/usr/share/fonts/truetype/dejavu", "/Library/Fonts",
             "/System/Library/Fonts/Supplemental", os.path.expanduser("~/Library/Fonts")]


def load_font(names: list[str], size: int) -> ImageFont.FreeTypeFont:
    for name in names:
        for folder in FONT_DIRS:
            path = os.path.join(folder, name)
            if os.path.exists(path):
                return ImageFont.truetype(path, size * S)
    sys.exit(f"None of these fonts were found: {', '.join(names)}")


MONO = load_font(["consola.ttf", "DejaVuSansMono.ttf", "Menlo.ttc"], FONT_PX)
CELL_W = MONO.getlength("M") / S
COLS, ROWS = int(W // CELL_W), int(H // LINE_PX)
PAD_X = (W - COLS * CELL_W) / 2
PAD_Y = (H - ROWS * LINE_PX) / 2


def ridge_height(layer: int, x: float) -> float:
    """Height of a ridge at x (0..1) as a share of H, measured from the top."""
    base, waves = RIDGES[layer]
    return base - sum(a * math.sin(f * math.tau * x + p) for a, f, p in waves)


def mix(a: str, b: str, t: float) -> str:
    ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    cb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(ca, cb))


def pick(ramp: str, t: float) -> str:
    return ramp[min(len(ramp) - 1, max(0, int(t * len(ramp))))]


def ridge_char(layer: int, x: float) -> str:
    """The character for a ridge's top edge, following its slope."""
    dx = 1 / COLS
    slope = (ridge_height(layer, x + dx) - ridge_height(layer, x - dx)) * H / LINE_PX
    if slope < -0.35:
        return "/"
    if slope > 0.35:
        return "\\"
    left, right = ridge_height(layer, x - dx), ridge_height(layer, x + dx)
    here = ridge_height(layer, x)
    return "^" if here < left and here < right else "_"


def land_cell(col: int, row: int, x: float, y: float, c: dict) -> tuple[str, str] | None:
    """The nearest ridge covering this cell, if any, as (character, colour)."""
    for layer in reversed(range(len(RIDGES))):
        top = ridge_height(layer, x)
        if y < top:
            continue
        depth = layer / (len(RIDGES) - 1)
        color = mix(c["far"], c["near"], depth)
        if (y - top) * H < LINE_PX:
            return ridge_char(layer, x), color
        shade = 1.0 - (y - top) / FADE[layer] + 0.08 * ((col * 7 + row * 3) % 5 - 2)
        return pick(LAYER_RAMPS[layer], shade), color
    return None


def sky_cell(px: float, py: float, y: float, rng: random.Random, c: dict) -> tuple[str, str] | None:
    """The sun, its glow, valley mist or a star for an open-sky cell."""
    dist = math.hypot(px - SUN_X * W, (py - SUN_Y * H) * 1.0)
    if dist < SUN_R:
        return pick(SUN_RAMP, 1 - (dist / SUN_R) ** 2), c["sun"]
    if dist < SUN_R * 1.7 and rng.random() < 0.45 * (1 - (dist - SUN_R) / (SUN_R * 0.9)):
        return rng.choice(".:-~"), c["glow"]
    if y < 0.45 and rng.random() < STAR_CHANCE:
        return rng.choice(STAR_CHARS), c["star"]
    return None


def render(theme: str) -> Image.Image:
    c = THEMES[theme]
    rng = random.Random(SEED)  # same stars and mist in both themes
    img = Image.new("RGB", (W * S, H * S), c["page"])
    d = ImageDraw.Draw(img)
    for row in range(ROWS):
        for col in range(COLS):
            px = PAD_X + (col + 0.5) * CELL_W
            py = PAD_Y + (row + 0.5) * LINE_PX
            x, y = px / W, py / H
            sky = sky_cell(px, py, y, rng, c)  # always drawn, so the rng stays in step
            cell = land_cell(col, row, x, y, c) or sky
            if cell and cell[0] != " ":
                d.text((px * S, py * S), cell[0], font=MONO, fill=cell[1], anchor="mm")
    d.rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=12 * S, outline=c["border"],
                        width=2 * S)
    return img.resize((W, H), Image.LANCZOS)


def main() -> None:
    os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
    for theme in THEMES:
        path = os.path.join(ROOT, "assets", f"hero-{theme}.png")
        render(theme).save(path, optimize=True)
        print(f"{path}: {COLS}x{ROWS} characters, {os.path.getsize(path) // 1024} KB")


if __name__ == "__main__":
    main()
