#!/usr/bin/env python3
"""Draws the animated README header: assets/header-dark.gif and assets/header-light.gif.

A terminal runs a pipeline (plan, code, build, test, deploy) while a ring fills
beside it and turns green when everything has passed.

Needs Pillow:  pip install pillow
Run:           python scripts/make_header.py
"""
import math
import os
import sys
from dataclasses import dataclass, replace

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1200, 320  # output size in pixels
S = 2  # drawn at twice the size, then scaled down for smooth edges
FRAME_MS = 80
SPIN_FRAMES, CHECK_FRAMES = 7, 3
COMMAND = "ship --all"
STAGES = [
    ("plan", "requirements scoped"),
    ("code", "feature implemented"),
    ("build", "compiled successfully"),
    ("test", "all checks passed"),
    ("deploy", "live in production"),
]

THEMES = {
    "dark": {"page": "#0d1117", "panel": "#161b22", "bar": "#1c2128", "border": "#30363d",
             "text": "#e6edf3", "muted": "#8b949e", "accent": "#a78bfa", "ok": "#3fb950"},
    "light": {"page": "#ffffff", "panel": "#f6f8fa", "bar": "#eaeef2", "border": "#d0d7de",
              "text": "#1f2328", "muted": "#59636e", "accent": "#7c3aed", "ok": "#1a7f37"},
}
DOTS = ("#ff5f56", "#ffbd2e", "#27c93f")

# terminal (left) and ring (right) geometry, in output pixels
TERM_X, LINE_Y, LINE_GAP = 36, 66, 34
DIVIDER_X = 770
RING_X, RING_Y, RING_R, RING_W = 985, 176, 82, 16

FONT_DIRS = ["C:/Windows/Fonts", "/usr/share/fonts/truetype/dejavu", "/Library/Fonts",
             "/System/Library/Fonts/Supplemental", os.path.expanduser("~/Library/Fonts")]


def load_font(names: list[str], size: int) -> ImageFont.FreeTypeFont:
    for name in names:
        for folder in FONT_DIRS:
            path = os.path.join(folder, name)
            if os.path.exists(path):
                return ImageFont.truetype(path, size * S)
    sys.exit(f"None of these fonts were found: {', '.join(names)}")


MONO = load_font(["consola.ttf", "DejaVuSansMono.ttf", "Menlo.ttc"], 22)
MONO_BOLD = load_font(["consolab.ttf", "DejaVuSansMono-Bold.ttf", "Menlo.ttc"], 22)
TITLE = load_font(["consola.ttf", "DejaVuSansMono.ttf", "Menlo.ttc"], 16)
BIG = load_font(["segoeuib.ttf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf"], 44)
LABEL = load_font(["segoeuib.ttf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf"], 18)
CHAR_W = MONO.getlength("M") / S


@dataclass(frozen=True)
class Beat:
    """What one frame shows."""
    typed: int  # characters of COMMAND typed so far
    done: int  # stages finished
    spinning: int | None  # stage running now
    spin: int  # spinner phase
    progress: float  # ring, 0 to 1
    cursor: bool
    ms: int = FRAME_MS


def ease(x: float) -> float:
    return 1 - (1 - x) ** 2


def timeline() -> list[Beat]:
    n, full = len(STAGES), len(COMMAND)
    beats = [Beat(0, 0, None, 0, 0.0, i % 4 < 2) for i in range(6)]
    beats += [Beat(min(t, full), 0, None, 0, 0.0, True) for t in range(2, full + 2, 2)]
    beats += [Beat(full, 0, None, 0, 0.0, i % 4 < 2) for i in range(4)]
    for i in range(n):
        start = i / n
        for f in range(SPIN_FRAMES):
            p = start + 0.8 / n * ease((f + 1) / SPIN_FRAMES)
            beats.append(Beat(full, i, i, f, p, False))
        for c in range(CHECK_FRAMES):
            p = min(1.0, start + (0.8 + 0.2 * (c + 1) / CHECK_FRAMES) / n)
            beats.append(Beat(full, i + 1, None, 0, p, False))
    beats += [Beat(full, n, None, 0, 1.0, k % 2 == 0, ms=500) for k in range(4)]
    beats[-1] = replace(beats[-1], ms=900)
    return beats


def sc(*values: float) -> tuple[int, ...]:
    return tuple(round(v * S) for v in values)


def line_y(row: int) -> float:
    return LINE_Y + row * LINE_GAP


def draw_check(d: ImageDraw.ImageDraw, x: float, y: float, size: float, color: str) -> None:
    pts = [(x - size, y), (x - size * 0.3, y + size * 0.75), (x + size, y - size * 0.8)]
    d.line([sc(px, py) for px, py in pts], fill=color, width=round(size * 0.45 * S), joint="curve")


def draw_window(d: ImageDraw.ImageDraw, c: dict) -> None:
    d.rounded_rectangle(sc(0, 0, W - 1, H - 1), radius=14 * S, fill=c["panel"],
                        outline=c["border"], width=2 * S)
    d.rounded_rectangle(sc(1, 1, W - 2, 42), radius=13 * S, fill=c["bar"],
                        corners=(True, True, False, False))
    d.line(sc(1, 42, W - 2, 42), fill=c["border"], width=S)
    d.line(sc(DIVIDER_X, 43, DIVIDER_X, H - 2), fill=c["border"], width=S)
    for i, color in enumerate(DOTS):
        d.ellipse(sc(22 + i * 22, 15, 34 + i * 22, 27), fill=color)
    d.text(sc(W / 2, 21), "~/project", font=TITLE, fill=c["muted"], anchor="mm")


def draw_prompt(d: ImageDraw.ImageDraw, c: dict, row: int, text: str, cursor: bool) -> None:
    y = line_y(row)
    d.text(sc(TERM_X, y), "$", font=MONO_BOLD, fill=c["accent"], anchor="lm")
    d.text(sc(TERM_X + 2 * CHAR_W, y), text, font=MONO, fill=c["text"], anchor="lm")
    if cursor:
        x = TERM_X + (2 + len(text)) * CHAR_W
        d.rectangle(sc(x, y - 12, x + CHAR_W, y + 12), fill=c["text"])


def draw_stage(d: ImageDraw.ImageDraw, c: dict, i: int, beat: Beat) -> None:
    y, name, note = line_y(i + 1), *STAGES[i]
    if i < beat.done:
        draw_check(d, TERM_X + 10, y, 7, c["ok"])
    else:
        start = beat.spin * 50
        d.arc(sc(TERM_X + 1, y - 9, TERM_X + 19, y + 9), start, start + 270,
              fill=c["accent"], width=3 * S)
    d.text(sc(TERM_X + 3 * CHAR_W, y), name, font=MONO_BOLD, fill=c["text"], anchor="lm")
    d.text(sc(TERM_X + 11 * CHAR_W, y), note, font=MONO,
           fill=c["text"] if i < beat.done else c["muted"], anchor="lm")


def draw_ring(d: ImageDraw.ImageDraw, c: dict, progress: float) -> None:
    finished = progress >= 0.999
    color = c["ok"] if finished else c["accent"]
    box = sc(RING_X - RING_R, RING_Y - RING_R, RING_X + RING_R, RING_Y + RING_R)
    d.arc(box, 0, 360, fill=c["border"], width=RING_W * S)
    if progress > 0:
        end = -90 + 360 * progress
        d.arc(box, -90, end, fill=color, width=RING_W * S)
        mid = RING_R - RING_W / 2
        for angle in (-90, end):
            px = RING_X + mid * math.cos(math.radians(angle))
            py = RING_Y + mid * math.sin(math.radians(angle))
            d.ellipse(sc(px - RING_W / 2, py - RING_W / 2, px + RING_W / 2, py + RING_W / 2),
                      fill=color)
    if finished:
        draw_check(d, RING_X, RING_Y, 22, c["ok"])
    else:
        d.text(sc(RING_X, RING_Y), f"{int(progress * 100)}%", font=BIG, fill=c["text"],
               anchor="mm")
    label, fill = ("deployed", c["ok"]) if finished else ("pipeline", c["muted"])
    d.text(sc(RING_X, RING_Y + RING_R + 28), label, font=LABEL, fill=fill, anchor="mm")


def render(theme: str, beat: Beat) -> Image.Image:
    c = THEMES[theme]
    img = Image.new("RGB", sc(W, H), c["page"])
    d = ImageDraw.Draw(img)
    draw_window(d, c)
    running = beat.typed < len(COMMAND) or beat.done + (beat.spinning is not None) == 0
    draw_prompt(d, c, 0, COMMAND[:beat.typed], beat.cursor and running)
    for i in range(beat.done + (beat.spinning is not None)):
        draw_stage(d, c, i, beat)
    if beat.done == len(STAGES):
        draw_prompt(d, c, len(STAGES) + 1, "", beat.cursor)
    draw_ring(d, c, beat.progress)
    return img.resize((W, H), Image.LANCZOS)


def save_gif(theme: str, beats: list[Beat]) -> str:
    frames = [render(theme, b) for b in beats]
    # one shared palette for every frame, so colours never flicker; the swatch row
    # guarantees every theme colour is in it exactly
    sample = frames[::6] + [frames[-1]]
    swatches = list(THEMES[theme].values()) + list(DOTS)
    sheet = Image.new("RGB", (W, H * len(sample) + 40), THEMES[theme]["page"])
    for i, frame in enumerate(sample):
        sheet.paste(frame, (0, H * i))
    sw = ImageDraw.Draw(sheet)
    for i, color in enumerate(swatches):
        sw.rectangle((i * 80, H * len(sample), i * 80 + 79, H * len(sample) + 39), fill=color)
    palette = sheet.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    indexed = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    path = os.path.join(ROOT, "assets", f"header-{theme}.gif")
    indexed[0].save(path, save_all=True, append_images=indexed[1:],
                    duration=[b.ms for b in beats], loop=0, optimize=False)
    return path


def main() -> None:
    os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
    beats = timeline()
    for theme in THEMES:
        path = save_gif(theme, beats)
        print(f"{path}: {len(beats)} frames, {os.path.getsize(path) // 1024} KB")


if __name__ == "__main__":
    main()
