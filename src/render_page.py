#!/usr/bin/env python3
"""Render the 27 November 2026 world-news front page, copy-only and deterministic."""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = json.loads((HERE / "stories.json").read_text(encoding="utf-8"))

W = H = 1024
CREAM = "#fbf4e4"
PAPER = "#fffaf0"
INK = "#17243c"
NAVY = "#18294b"
NAVY_2 = "#22375f"
RED = "#c03237"
RED_DARK = "#96252a"
GOLD = "#f0bf5b"
LINE = "#d8c8aa"
MUTED = "#5b5854"
WHITE = "#ffffff"
MAP_SEA = "#dceff2"
MAP_LAND = "#ead9b7"
MAP_COAST = "#c9b58e"

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
FONTS = {
    "serif": FONT_DIR / "DejaVuSerif.ttf",
    "serif_bold": FONT_DIR / "DejaVuSerif-Bold.ttf",
    "sans": FONT_DIR / "DejaVuSans.ttf",
    "sans_bold": FONT_DIR / "DejaVuSans-Bold.ttf",
    "mono_oblique": FONT_DIR / "DejaVuSansMono-Oblique.ttf",
}
for path in FONTS.values():
    if not path.exists():
        raise SystemExit(f"Missing font: {path}")

_font_cache: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def font(kind: str, size: float) -> ImageFont.FreeTypeFont:
    key = (kind, round(size * 2))
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(str(FONTS[kind]), round(size * 2) / 2)
    return _font_cache[key]


random.seed(27112026)
img = Image.new("RGB", (W, H), CREAM)
draw = ImageDraw.Draw(img)
text_boxes: list[dict[str, object]] = []
overflow_errors: list[str] = []
fit_notes: list[str] = []


def rect(x, y, w, h, fill, outline=None, width=1, d=None):
    (d or draw).rectangle((round(x), round(y), round(x + w), round(y + h)), fill=fill, outline=outline, width=width)


def rrect(x, y, w, h, radius, fill, outline=None, width=1, d=None):
    (d or draw).rounded_rectangle((round(x), round(y), round(x + w), round(y + h)), radius=radius, fill=fill, outline=outline, width=width)


def poly(points, fill, outline=None, width=1, d=None):
    pts = [(round(x), round(y)) for x, y in points]
    target = d or draw
    target.polygon(pts, fill=fill, outline=outline)
    if outline and width > 1:
        target.line(pts + [pts[0]], fill=outline, width=width, joint="curve")


def line(points, fill, width, d=None):
    (d or draw).line([(round(x), round(y)) for x, y in points], fill=fill, width=width, joint="curve")


def circle(cx, cy, radius, fill, outline=None, width=1, d=None):
    (d or draw).ellipse((round(cx - radius), round(cy - radius), round(cx + radius), round(cy + radius)), fill=fill, outline=outline, width=width)


def record_text(txt, bbox, box, color, size, kind, align):
    if not txt.strip():
        return
    left, top, right, bottom = box
    box = (left - 0.5, top, right + 1.0, bottom + 1.5)
    left, top, right, bottom = box
    if bbox[0] < left or bbox[1] < top or bbox[2] > right or bbox[3] > bottom:
        overflow_errors.append(
            f"OVERFLOW {txt[:44]!r}: ink={tuple(round(v, 1) for v in bbox)} "
            f"box={tuple(round(v, 1) for v in box)}"
        )
    text_boxes.append({
        "text": txt,
        "bbox": tuple(float(v) for v in bbox),
        "box": tuple(float(v) for v in box),
        "color": color,
        "size": size,
        "kind": kind,
        "align": align,
    })


def wrap_text(txt, fnt, max_width, max_lines):
    lines: list[str] = []
    for paragraph in txt.split("\n"):
        words = paragraph.split()
        current = ""
        for word in words:
            trial = word if not current else f"{current} {word}"
            if draw.textlength(trial, font=fnt) <= max_width or not current:
                current = trial
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
    if len(lines) > max_lines:
        return lines, False
    return lines, True


def draw_block(txt, kind, size, min_size, max_width, max_lines, box, color, y, leading, align="left", label=""):
    current = float(size)
    fnt = font(kind, current)
    lines, ok = wrap_text(txt, fnt, max_width, max_lines)
    while (not ok or any(draw.textlength(ln, font=fnt) > max_width + 0.1 for ln in lines)) and current > min_size:
        current = max(min_size, current - 0.5)
        fnt = font(kind, current)
        lines, ok = wrap_text(txt, fnt, max_width, max_lines)
    if not ok:
        overflow_errors.append(f"LINES {txt[:45]!r}: {len(lines)} > {max_lines} at {current}pt")
    for ln in lines:
        if draw.textlength(ln, font=fnt) > max_width + 0.1:
            overflow_errors.append(f"WIDTH {ln[:45]!r}: {draw.textlength(ln, font=fnt):.1f} > {max_width:.1f} at {current}pt")
    ink_heights = []
    for ln in lines:
        b = draw.textbbox((0, 0), ln, font=fnt)
        ink_heights.append(b[3] - b[1])
    lh = max(current + leading, (max(ink_heights) if ink_heights else 0) + 3.0)
    for ln in lines:
        width = draw.textlength(ln, font=fnt)
        if align == "center":
            x = box[0] + (box[2] - box[0] - width) / 2
        elif align == "right":
            x = box[2] - width
        else:
            x = box[0]
        bbox = draw.textbbox((x, y), ln, font=fnt)
        draw.text((x, y), ln, font=fnt, fill=color)
        record_text(ln, bbox, (min(box[0], bbox[0]), y, box[2], y + lh - 0.25), color, current, kind, align)
        y += lh
    if current < size - 0.01:
        fit_notes.append(f"{label or txt[:24]}: {size}->{current:g}pt")
    return y


def draw_single(txt, kind, size, min_size, box, color, y=None, align="left", label=""):
    current = float(size)
    fnt = font(kind, current)
    while draw.textlength(txt, font=fnt) > box[2] - box[0] and current > min_size:
        current = max(min_size, current - 0.5)
        fnt = font(kind, current)
    width = draw.textlength(txt, font=fnt)
    if width > box[2] - box[0] + 0.1:
        overflow_errors.append(f"WIDTH {txt[:45]!r}: {width:.1f} > {box[2]-box[0]:.1f} at {current}pt")
    if y is None:
        y = (box[1] + box[3]) / 2 - (current * 0.72)
    if align == "center":
        x = box[0] + (box[2] - box[0] - width) / 2
    elif align == "right":
        x = box[2] - width
    else:
        x = box[0]
    bbox = draw.textbbox((x, y), txt, font=fnt)
    draw.text((x, y), txt, font=fnt, fill=color)
    record_text(txt, bbox, (min(box[0], bbox[0]), box[1], box[2], box[3]), color, current, kind, align)
    if current < size - 0.01:
        fit_notes.append(f"{label or txt[:24]}: {size}->{current:g}pt")
    return bbox


def pill(x, y, label, fill, text_color, h=13, pad=5, size=7.2, min_size=6.7):
    fnt = font("sans_bold", size)
    while draw.textlength(label, font=fnt) + pad * 2 > (76 if h < 15 else 82) and size > min_size:
        size -= 0.3
        fnt = font("sans_bold", size)
    w = draw.textlength(label, font=fnt) + pad * 2 + 4
    rrect(x, y, w, h, h / 2, fill)
    box = (x + pad, y - 1, x + w - pad, y + h + 1)
    draw_single(label, "sans_bold", size, min_size, box, text_color, align="center")


def badge(x, y, n, d=18, size=8.5):
    circle(x + d / 2, y + d / 2, d / 2, RED, WHITE, 1)
    draw_single(str(n), "sans_bold", size, size, (x + 1, y + 1, x + d - 1, y + d - 1), WHITE, align="center")


def art_canvas(w, h):
    layer = Image.new("RGB", (w, h), "#f8d47c")
    return layer, ImageDraw.Draw(layer)


def art_label(d, txt, kind, size, box, color):
    fnt = font(kind, size)
    width = d.textlength(txt, font=fnt)
    x = box[0] + (box[2] - box[0] - width) / 2
    y = box[1] + (box[3] - box[1]) / 2 - size * 0.64
    d.text((x, y), txt, font=fnt, fill=color)


def sky_bands(d, w, h, colors, count=9):
    band_h = h / count
    for i in range(count):
        d.rectangle((0, round(i * band_h), w, round((i + 1) * band_h + 1)), fill=colors[min(i, len(colors) - 1)])


def windows(d, x, y, w, h, color="#f9d476", cols=4, rows=7):
    gap_x = w / (cols + 1)
    gap_y = h / (rows + 1)
    for c in range(cols):
        for r in range(rows):
            if (c * 3 + r * 2) % 5 != 0:
                d.rectangle((round(x + gap_x * (c + 1) - 1.5), round(y + gap_y * (r + 1) - 2), round(x + gap_x * (c + 1) + 1.5), round(y + gap_y * (r + 1) + 2)), fill=color)


def art_kuwait(w, h):
    a, d = art_canvas(w, h)
    sky_bands(d, w, h, ["#f6c766", "#f7d17d", "#f9dc98", "#fae4af"], 8)
    circle(w * 0.72, h * 0.30, h * 0.12, "#ffe8a5", d=d)
    d.rectangle((0, h * 0.73, w, h), "#bf7546")
    d.rectangle((0, h * 0.88, w, h), "#9f5f3f")
    for bx, bw, bh in [(0.03, 0.13, 0.34), (0.17, 0.11, 0.47), (0.31, 0.16, 0.30), (0.50, 0.13, 0.51), (0.66, 0.17, 0.38), (0.85, 0.12, 0.54)]:
        poly([(w * bx, h), (w * bx, h * (1 - bh)), (w * (bx + bw * 0.2), h * (1 - bh) - h * 0.04), (w * (bx + bw), h * (1 - bh)), (w * (bx + bw), h)], "#e3bd86", INK, 2, d=d)
        windows(d, w * bx, h * (1 - bh), w * bw, h * bh, "#dfa35f", 3, 4)
    cx = w * 0.53
    d.rectangle((cx - 9, h * 0.37, cx + 9, h), INK)
    d.ellipse((cx - 22, h * 0.28, cx + 22, h * 0.46), fill="#f3dfbc", outline=INK, width=2)
    d.rectangle((cx - 3, h * 0.20, cx + 3, h * 0.37), INK)
    poly([(cx + 4, h * 0.185), (cx + 30, h * 0.245), (cx + 5, h * 0.285)], "#f8f1df", INK, 2, d=d)
    d.rectangle((0, h * 0.895, w, h), "#e9c786")
    dx, dy = w * 0.27, h * 0.20
    poly([(dx - 16, dy), (dx + 18, dy), (dx + 7, dy + 8), (dx - 3, dy + 8)], INK, d=d)
    line([(dx - 22, dy - 4), (dx + 24, dy - 4)], INK, 2, d=d)
    line([(dx - 14, dy - 7), (dx - 14, dy + 3)], INK, 2, d=d)
    line([(dx + 15, dy - 7), (dx + 15, dy + 3)], INK, 2, d=d)
    poly([(dx - 2, dy + 8), (dx + 6, dy + 21), (dx + 16, dy + 24), (dx + 10, dy + 10)], "#d84a34", d=d)
    circle(cx + 35, h * 0.53, 5, "#d94834", d=d)
    return a


def art_storm(w, h):
    a, d = art_canvas(w, h)
    sky_bands(d, w, h, ["#32486f", "#3f5d87", "#52749c", "#6889aa"], 8)
    circle(w * 0.78, h * 0.16, h * 0.10, "#f3e3a2", d=d)
    for i in range(11):
        x = (i * 31 + 8) % w
        line([(x, h * 0.08), (x - 12, h * 0.46)], "#cfe7ee", 2, d=d)
    poly([(0, h * 0.69), (w * 0.18, h * 0.62), (w * 0.35, h * 0.67), (w * 0.54, h * 0.60), (w * 0.78, h * 0.67), (w, h * 0.61), (w, h), (0, h)], "#255a79", d=d)
    d.rectangle((0, h * 0.77, w, h), "#1c4868")
    for bx, bw, bh in [(0.01, 0.11, 0.27), (0.14, 0.13, 0.40), (0.29, 0.10, 0.32), (0.42, 0.15, 0.48), (0.60, 0.12, 0.36), (0.74, 0.13, 0.44), (0.89, 0.10, 0.31)]:
        d.rectangle((w * bx, h * (1 - bh), w * (bx + bw), h), fill="#142f4d")
        windows(d, w * bx, h * (1 - bh), w * bw, h * bh, "#ffd46c", 3, 5)
    sx, sy = w * 0.84, h * 0.37
    poly([(sx, sy), (sx + 7, sy + h * 0.14), (sx + 6, h * 0.68), (sx - 6, h * 0.68), (sx - 7, sy + h * 0.14)], "#95c4bd", INK, 2, d=d)
    poly([(sx - 6, sy + 4), (sx - 15, sy + 10), (sx - 8, sy + 17), (sx, sy + 11), (sx + 7, sy + 17), (sx + 15, sy + 10), (sx + 6, sy + 4)], "#95c4bd", INK, 1, d=d)
    line([(sx, sy), (sx, sy - 14)], INK, 2, d=d)
    poly([(w * 0.18, h * 0.14), (w * 0.25, h * 0.34), (w * 0.19, h * 0.34), (w * 0.27, h * 0.52), (w * 0.13, h * 0.31), (w * 0.20, h * 0.31)], "#ffe26e", "#e09b3c", 1, d=d)
    for i in range(9):
        d.arc((i * 29 - 12, h * 0.72, i * 29 + 35, h * 0.86), 195, 345, fill="#b9dce9", width=2)
    return a


def art_gaza(w, h):
    a, d = art_canvas(w, h)
    sky_bands(d, w, h, ["#f5b36b", "#f7c27f", "#f8d095", "#f9dda9"], 9)
    circle(w * 0.25, h * 0.25, h * 0.15, "#ffe39a", "#e89a62", 1, d=d)
    d.rectangle((0, h * 0.73, w, h), "#d7b67e")
    for bx, bw, bh in [(0.05, 0.19, 0.42), (0.27, 0.19, 0.30), (0.50, 0.16, 0.49), (0.69, 0.24, 0.35)]:
        top = h * (1 - bh)
        d.rectangle((w * bx, top, w * (bx + bw), h * 0.78), fill="#ead3a8", outline=INK, width=2)
        d.rectangle((w * (bx + 0.015), top + 7, w * (bx + 0.05), top + 15), fill="#8c6f50")
        d.rectangle((w * (bx + 0.07), top + 18, w * (bx + 0.10), top + 26), fill="#8c6f50")
        d.rectangle((w * (bx + 0.12), top + 9, w * (bx + 0.15), top + 17), fill="#8c6f50")
    poly([(w * 0.50, h * 0.26), (w * 0.54, h * 0.39), (w * 0.57, h * 0.75), (w * 0.51, h * 0.75), (w * 0.49, h * 0.46)], "#dcc195", INK, 1, d=d)
    poly([(w * 0.74, h * 0.48), (w * 0.78, h * 0.57), (w * 0.80, h * 0.78), (w * 0.75, h * 0.78)], "#c8a777", INK, 1, d=d)
    for x0, y0, x1, y1 in [(0.06, 0.31, 0.17, 0.21), (0.09, 0.38, 0.20, 0.29), (0.31, 0.48, 0.39, 0.37)]:
        line([(w * x0, h * y0), (w * x1, h * y1)], INK, 2, d=d)
    circle(w * 0.57, h * 0.50, 4, INK, d=d)
    poly([(w * 0.57, h * 0.45), (w * 0.61, h * 0.51), (w * 0.57, h * 0.50)], INK, d=d)
    for bx, by in [(0.21, 0.17), (0.35, 0.13), (0.62, 0.19), (0.82, 0.12)]:
        d.arc((w * bx - 5, h * by - 3, w * bx + 5, h * by + 3), 200, 340, fill=INK, width=1)
    return a


def art_kyiv(w, h):
    a, d = art_canvas(w, h)
    sky_bands(d, w, h, ["#193456", "#25476e", "#315b84", "#3e7099"], 7)
    circle(w * 0.78, h * 0.20, h * 0.105, "#f5d47a", d=d)
    poly([(0, h * 0.75), (w * 0.15, h * 0.68), (w * 0.30, h * 0.74), (w * 0.48, h * 0.65), (w * 0.66, h * 0.72), (w * 0.83, h * 0.66), (w, h * 0.71), (w, h), (0, h)], "#122c49", d=d)
    d.rectangle((0, h * 0.84, w, h), "#0e253e")
    for bx, bw, bh in [(0.03, 0.10, 0.22), (0.16, 0.12, 0.31), (0.31, 0.09, 0.20), (0.43, 0.15, 0.28), (0.61, 0.11, 0.24), (0.76, 0.15, 0.33), (0.93, 0.07, 0.19)]:
        d.rectangle((w * bx, h * (1 - bh), w * (bx + bw), h), fill="#0b2037")
        windows(d, w * bx, h * (1 - bh), w * bw, h * bh, "#e7ae58", 3, 4)
    tx, ty = w * 0.53, h * 0.24
    line([(tx - 24, h), (tx, ty), (tx + 24, h)], "#9cb3bc", 2, d=d)
    line([(tx - 13, h * 0.64), (tx + 13, h * 0.64)], "#9cb3bc", 2, d=d)
    line([(tx - 8, h * 0.46), (tx + 8, h * 0.46)], "#9cb3bc", 2, d=d)
    line([(tx - 18, ty + 7), (tx + 18, ty + 7)], "#9cb3bc", 2, d=d)
    for ox, oy in [(-18, -5), (7, -10), (22, 5), (-4, 13), (13, 20)]:
        circle(tx + ox, ty + oy, 2, "#ffd369", d=d)
    return a


def art_ibiza(w, h):
    a, d = art_canvas(w, h)
    sky_bands(d, w, h, ["#84d7df", "#9de2e4", "#b9ebea"], 5)
    circle(w * 0.16, h * 0.17, h * 0.12, "#ffe07b", d=d)
    d.rectangle((0, h * 0.60, w, h), "#2398ad")
    for i in range(6):
        d.arc((-20 + i * 42, h * 0.56, 35 + i * 42, h * 0.72), 190, 350, fill="#74d4dc", width=2)
    poly([(0, h * 0.58), (w * 0.12, h * 0.49), (w * 0.22, h * 0.58), (w * 0.10, h * 0.68), (0, h * 0.65)], "#f3e4c8", INK, 2, d=d)
    tx, ty = w * 0.57, h * 0.42
    poly([(tx - 42, ty + 10), (tx + 42, ty - 8), (tx + 39, ty + 17), (tx - 37, ty + 31)], "#e74c3c", INK, 2, d=d)
    poly([(tx - 12, ty + 15), (tx + 5, ty + 11), (tx + 6, ty + 3), (tx - 3, ty + 2), (tx - 9, ty + 7)], "#f8eee0", INK, 1, d=d)
    line([(tx - 7, ty + 4), (tx - 2, ty - 14)], INK, 1, d=d)
    circle(tx + 27, ty + 2, 4, "#ffe8af", d=d)
    for i, yy in enumerate([0.75, 0.83, 0.91]):
        d.arc((w * (0.62 - i * 0.06), h * yy, w * (0.84 + i * 0.03), h * (yy + 0.09)), 190, 350, fill="#156a80", width=2)
    return a


def art_migration(w, h):
    a, d = art_canvas(w, h)
    sky_bands(d, w, h, ["#8fd9ed", "#a9e4f0", "#c5edf3"], 5)
    line([(w * 0.06, h * 0.14), (w * 0.62, h * 0.14)], WHITE, 4, d=d)
    poly([(w * 0.64, h * 0.10), (w * 0.76, h * 0.15), (w * 0.64, h * 0.19)], WHITE, INK, 1, d=d)
    d.rectangle((0, h * 0.66, w, h), "#2b87a9")
    poly([(0, h * 0.68), (w * 0.16, h * 0.52), (w * 0.40, h * 0.58), (w * 0.48, h * 0.80), (0, h * 0.85)], "#fff5d8", INK, 2, d=d)
    d.rectangle((0, h * 0.67, w * 0.35, h * 0.70), "#74c36a")
    poly([(w * 0.56, h * 0.72), (w * 0.72, h * 0.72), (w * 0.66, h * 0.82), (w * 0.61, h * 0.82)], "#e94f37", INK, 1, d=d)
    line([(w * 0.64, h * 0.72), (w * 0.64, h * 0.58)], INK, 2, d=d)
    poly([(w * 0.64, h * 0.58), (w * 0.73, h * 0.61), (w * 0.64, h * 0.64)], RED_DARK, d=d)
    for i in range(4):
        d.arc((w * 0.50 + i * 35, h * 0.84, w * 0.75 + i * 20, h * 0.95), 190, 350, fill="#8fd7e5", width=2)
    return a


def art_paris(w, h):
    a, d = art_canvas(w, h)
    sky_bands(d, w, h, ["#f6b7a4", "#f7c7b3", "#f9d9c5"], 6)
    circle(w * 0.79, h * 0.19, h * 0.12, "#ffe3a0", d=d)
    d.rectangle((0, h * 0.76, w, h), "#486b73")
    tx = w * 0.50
    line([(w * 0.38, h), (tx - 8, h * 0.28), (tx, h * 0.10), (tx + 8, h * 0.28), (w * 0.62, h)], INK, 3, d=d)
    for yy, span in [(0.32, 42), (0.48, 32), (0.66, 22)]:
        line([(tx - span, h * yy), (tx + span, h * yy)], INK, 2, d=d)
    line([(tx - 23, h * 0.32), (tx - 10, h * 0.48)], INK, 2, d=d)
    line([(tx + 23, h * 0.32), (tx + 10, h * 0.48)], INK, 2, d=d)
    line([(w * 0.04, h * 0.75), (w * 0.96, h * 0.75)], "#e9d6c1", 2, d=d)
    for i in range(4):
        x = w * (0.07 + i * 0.12)
        line([(x, h * 0.75), (x, h)], INK, 2, d=d)
        circle(x, h * 0.73, 3, "#fff1d9", d=d)
    line([(w * 0.06, h * 0.72), (w * 0.45, h * 0.69)], INK, 1, d=d)
    for i in range(6):
        poly([(w * (0.08 + i * 0.07), h * 0.72), (w * (0.11 + i * 0.07), h * 0.72), (w * (0.095 + i * 0.07), h * 0.78 - (i % 2) * 3)], [RED, WHITE, "#315b9d"][i % 3], d=d)
    return a


def art_hongkong(w, h):
    a, d = art_canvas(w, h)
    sky_bands(d, w, h, ["#82cfce", "#9adcda", "#b6e8e4"], 5)
    circle(w * 0.76, h * 0.19, h * 0.13, "#ffdc85", d=d)
    d.rectangle((0, h * 0.76, w, h), "#215c68")
    for bx, bw, bh in [(0.02, 0.13, 0.51), (0.16, 0.14, 0.35), (0.32, 0.11, 0.60), (0.45, 0.15, 0.44), (0.62, 0.12, 0.64), (0.76, 0.15, 0.41), (0.92, 0.08, 0.55)]:
        d.rectangle((w * bx, h * (1 - bh), w * (bx + bw), h * 0.78), fill="#e0efe8", outline=INK, width=2)
        windows(d, w * bx, h * (1 - bh), w * bw, h * bh * 0.9, "#317d87", 3, 6)
    for fx, fy, c in [(0.26, 0.83, WHITE), (0.31, 0.88, "#f26a6d"), (0.36, 0.84, WHITE), (0.41, 0.89, "#f26a6d")]:
        circle(w * fx, h * fy, 5, c, "#d2a44c", 1, d=d)
        for ang in range(0, 360, 72):
            line([(w * fx, h * fy), (w * fx + math.cos(math.radians(ang)) * 9, h * fy + math.sin(math.radians(ang)) * 9)], "#2c8a55", 1, d=d)
    return a


def art_tube(w, h):
    a, d = art_canvas(w, h)
    d.rectangle((0, 0, w, h), "#f2b84b")
    d.ellipse((-w * 0.12, -h * 0.38, w * 0.70, h * 0.98), fill="#7e3c2d")
    d.ellipse((-w * 0.08, -h * 0.30, w * 0.60, h * 0.86), fill="#432b34")
    poly([(w * 0.10, h * 0.86), (w * 0.12, h * 0.44), (w * 0.27, h * 0.28), (w * 0.56, h * 0.31), (w * 0.67, h * 0.53), (w * 0.69, h * 0.88)], "#d54033", INK, 2, d=d)
    d.rounded_rectangle((w * 0.20, h * 0.40, w * 0.59, h * 0.59), radius=8, fill="#eef8f7", outline=INK, width=2)
    circle(w * 0.29, h * 0.80, 8, INK, d=d)
    circle(w * 0.57, h * 0.80, 8, INK, d=d)
    circle(w * 0.82, h * 0.24, h * 0.18, "#20509e", WHITE, 3, d=d)
    d.rectangle((w * 0.73, h * 0.22, w * 0.91, h * 0.27), fill="#d83a32")
    art_label(d, "TUBE", "sans_bold", 8, (w * 0.73, h * 0.18, w * 0.91, h * 0.35), WHITE)
    return a


def art_bamako(w, h):
    a, d = art_canvas(w, h)
    sky_bands(d, w, h, ["#f4c568", "#f6d17e", "#f8db96"], 5)
    circle(w * 0.17, h * 0.19, h * 0.13, "#ffe18e", d=d)
    d.rectangle((0, h * 0.71, w, h), "#cc9152")
    for bx, bw, bh in [(0.03, 0.23, 0.34), (0.31, 0.29, 0.47), (0.65, 0.31, 0.29)]:
        btop = h * (1 - bh)
        bbottom = h * 0.83
        d.rectangle((w * bx, btop, w * (bx + bw), bbottom), fill="#ecc98f", outline=INK, width=2)
        for k in range(3):
            ax = w * (bx + 0.04 + k * 0.06)
            dtop = btop + max(2, (bbottom - btop) * 0.35)
            d.rectangle((ax, dtop, ax + w * 0.035, bbottom), fill="#8f5937")
            d.ellipse((ax, dtop - 3, ax + w * 0.035, dtop + 3), fill="#8f5937")
    mx = w * 0.48
    d.rectangle((mx - 6, h * 0.20, mx + 6, h * 0.75), "#efd4a0", INK, 2)
    circle(mx, h * 0.20, 7, "#efd4a0", INK, 2, d=d)
    line([(mx, h * 0.18), (mx, h * 0.09)], INK, 2, d=d)
    poly([(mx, h * 0.10), (mx + 19, h * 0.14), (mx, h * 0.19)], "#39a34c", d=d)
    d.rectangle((0, h * 0.86, w, h), "#b47440")
    circle(w * 0.83, h * 0.79, 5, "#e84b34", INK, 1, d=d)
    return a


def art_berlin(w, h):
    a, d = art_canvas(w, h)
    sky_bands(d, w, h, ["#9fcfe8", "#b4dced", "#c9e7f2"], 5)
    circle(w * 0.17, h * 0.16, h * 0.11, "#ffe39b", d=d)
    d.rectangle((0, h * 0.77, w, h), "#75958a")
    base_y = h * 0.74
    d.rectangle((w * 0.18, h * 0.30, w * 0.82, h * 0.34), "#f1e9d8", INK, 2)
    for i in range(6):
        x = w * (0.23 + i * 0.105)
        d.rectangle((x, h * 0.34, x + w * 0.055, base_y), "#f1e9d8", INK, 2)
    d.rectangle((w * 0.12, h * 0.75, w * 0.88, h * 0.84), "#e4d8c2", INK, 2)
    poly([(w * 0.38, h * 0.26), (w * 0.62, h * 0.26), (w * 0.66, h * 0.33), (w * 0.34, h * 0.33)], "#e8dcc3", INK, 2, d=d)
    poly([(w * 0.41, h * 0.20), (w * 0.59, h * 0.20), (w * 0.60, h * 0.27), (w * 0.40, h * 0.27)], "#d8be95", INK, 1, d=d)
    circle(w * 0.86, h * 0.23, 14, "#e84c3d", WHITE, 1, d=d)
    circle(w * 0.86, h * 0.23, 8, "#e84c3d", WHITE, 1, d=d)
    line([(w * 0.86, h * 0.14), (w * 0.86, h * 0.08)], INK, 2, d=d)
    return a


def art_chess(w, h):
    a, d = art_canvas(w, h)
    d.rectangle((0, 0, w, h), "#d9a441")
    circle(w * 0.16, h * 0.17, h * 0.11, "#ffe4a0", d=d)
    for r in range(4):
        for c in range(7):
            color = "#f5e5bb" if (r + c) % 2 == 0 else "#557583"
            d.rectangle((c * w / 7, h * 0.52 + r * h / 8, (c + 1) * w / 7, h * 0.52 + (r + 1) * h / 8), fill=color)
    b = "#f9f1de"
    d.rectangle((w * 0.20, h * 0.62, w * 0.30, h * 0.77), fill=b)
    d.rectangle((w * 0.23, h * 0.56, w * 0.27, h * 0.63), fill=b)
    circle(w * 0.25, h * 0.52, 5, b, d=d)
    poly([(w * 0.24, h * 0.42), (w * 0.26, h * 0.43), (w * 0.29, h * 0.49), (w * 0.28, h * 0.52), (w * 0.27, h * 0.54), (w * 0.24, h * 0.55), (w * 0.21, h * 0.54), (w * 0.22, h * 0.46)], b, INK, 1, d=d)
    b = "#202f3b"
    d.rectangle((w * 0.63, h * 0.64, w * 0.74, h * 0.79), fill=b)
    d.rectangle((w * 0.66, h * 0.58, w * 0.70, h * 0.65), fill=b)
    circle(w * 0.68, h * 0.54, 5, b, d=d)
    poly([(w * 0.67, h * 0.43), (w * 0.69, h * 0.44), (w * 0.72, h * 0.50), (w * 0.71, h * 0.53), (w * 0.70, h * 0.55), (w * 0.67, h * 0.56), (w * 0.64, h * 0.55), (w * 0.65, h * 0.47)], b, WHITE, 1, d=d)
    return a


def art_blackfriday(w, h):
    a, d = art_canvas(w, h)
    d.rectangle((0, 0, w, h), "#ee7b66")
    circle(w * 0.16, h * 0.19, h * 0.11, "#ffd06e", d=d)
    poly([(w * 0.12, h * 0.48), (w * 0.40, h * 0.48), (w * 0.46, h * 0.90), (w * 0.07, h * 0.90)], "#f7ead3", INK, 2, d=d)
    d.arc((w * 0.17, h * 0.38, w * 0.35, h * 0.58), 180, 360, fill=INK, width=2)
    d.rectangle((w * 0.52, h * 0.35, w * 0.85, h * 0.83), fill="#fff4d9", outline=INK, width=2)
    for i in range(5):
        line([(w * 0.57, h * (0.45 + i * 0.06)), (w * 0.80, h * (0.45 + i * 0.06))], "#c3a882", 2, d=d)
    art_label(d, "%", "serif_bold", 21, (w * 0.55, h * 0.34, w * 0.79, h * 0.75), RED)
    d.rectangle((w * 0.82, h * 0.53, w * 0.94, h * 0.83), fill="#f4c84b", outline=INK, width=2)
    circle(w * 0.88, h * 0.60, 3, INK, d=d)
    return a

ART = {
    "kuwait": art_kuwait,
    "storm": art_storm,
    "gaza": art_gaza,
    "kyiv": art_kyiv,
    "ibiza": art_ibiza,
    "migration": art_migration,
    "paris": art_paris,
    "hongkong": art_hongkong,
    "tube": art_tube,
    "bamako": art_bamako,
    "berlin": art_berlin,
    "chess": art_chess,
    "blackfriday": art_blackfriday,
}


def paste_art(kind, x, y, w, h, radius=3):
    layer = ART[kind](w, h)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=radius, fill=255)
    img.paste(layer, (x, y), mask)
    draw.rounded_rectangle((x, y, x + w, y + h), radius=radius, outline="#c9b895", width=1)


def score_texts():
    collisions = []
    for i, a in enumerate(text_boxes):
        for b in text_boxes[i + 1:]:
            ax1, ay1, ax2, ay2 = a["bbox"]
            bx1, by1, bx2, by2 = b["bbox"]
            dx = max(ax1, bx1) - min(ax2, bx2)
            dy = max(ay1, by1) - min(ay2, by2)
            if dx < 2 and dy < 2:
                collisions.append(
                    f"COLLISION {a['text'][:28]!r} / {b['text'][:28]!r} "
                    f"clearance=({dx:.1f}px, {dy:.1f}px)"
                )
    return collisions


def render():
    # Paper edge and section rule.
    rrect(0, 0, W, H, 5, CREAM, INK, 4)

    # 1. Top bar.
    rect(4, 4, W - 8, 24, NAVY)
    draw_single(DATA["paper"], "sans_bold", 8.2, 8.2, (15, 7, 380, 25), GOLD)
    draw_single(DATA["counts"], "sans_bold", 8.2, 8.2, (500, 7, 1014, 25), GOLD, align="right")

    # 2. Masthead and red deck.
    draw_block(DATA["date"], "serif_bold", 37, 30, 930, 1, (38, 29, 986, 80), INK, 31, 7, "center", "masthead")
    draw_block(DATA["deck"], "mono_oblique", 12.5, 11.2, 900, 1, (55, 79, 969, 100), RED, 80, 1, "center", "deck")

    # 3. Region pills.
    pill_font = font("sans_bold", 8.1)
    pill_specs = []
    for region in DATA["regions"]:
        label = f"{region['name']} {region['count']}"
        pill_specs.append((label, region["color"], draw.textlength(label, font=pill_font) + 21))
    total = sum(w for _, _, w in pill_specs) + 7 * (len(pill_specs) - 1)
    px = (W - total) / 2
    for label, color, pw in pill_specs:
        rrect(px, 104, pw, 19, 9.5, color)
        draw_single(label, "sans_bold", 8.1, 7.3, (px + 8, 105, px + pw - 8, 122), WHITE, align="center", y=106)
        px += pw + 7

    # 4. Timeline.
    rect(15, 130, W - 30, 24, NAVY)
    draw_single("THE DAY IN UTC", "sans_bold", 8.0, 8.0, (23, 132, 122, 151), GOLD, y=136)
    tx = 128
    available = 1004 - tx
    item_font = font("sans_bold", 7.2)
    item_widths = []
    for item in DATA["timeline"]:
        item_widths.append(draw.textlength(item["time"], font=item_font) + 5 + draw.textlength(item["text"], font=item_font))
    gap = max(6, (available - sum(item_widths)) / (len(item_widths) + 1))
    for item, iw in zip(DATA["timeline"], item_widths):
        if tx + iw > 1008:
            overflow_errors.append(f"TIMELINE overflow at {item['time']}")
        tw = draw.textlength(item["time"], font=item_font)
        draw_single(item["time"], "sans_bold", 7.2, 7.2, (tx, 132, tx + tw + 1, 151), GOLD, y=136)
        draw_single(item["text"], "sans", 7.2, 7.2, (tx + tw + 4, 132, tx + iw + 2, 151), WHITE, y=136)
        tx += iw + gap

    # 5. Heroes.
    hero_y, hero_w, hero_h, gapx = 165, 242, 275, 10
    hero_xs = [15, 15 + hero_w + gapx, 15 + 2 * (hero_w + gapx)]
    for story, hx in zip(DATA["heroes"], hero_xs):
        rect(hx, hero_y, hero_w, hero_h, PAPER, "#cfbfa2", 1)
        paste_art(story["art"], hx, hero_y, hero_w, 132, 3)
        rrect(hx + 7, hero_y + 8, hero_w - 14, 15, 2, INK)
        label = f"{story['place']} · {story['topic']}"
        draw_single(label, "sans_bold", 7.2, 6.8, (hx + 11, hero_y + 10, hx + hero_w - 34, hero_y + 21), WHITE, y=hero_y + 11)
        badge(hx + hero_w - 27, hero_y + 7, story["n"], 21, 10)
        draw_single(story["region"], "sans_bold", 6.8, 6.4, (hx + 9, hero_y + 137, hx + hero_w - 9, hero_y + 147), RED, y=hero_y + 137)
        headline_end = draw_block(story["headline"], "serif_bold", 20, 16.5, hero_w - 18, 2, (hx + 9, hero_y + 147, hx + hero_w - 6, hero_y + 208), INK, hero_y + 148, 1.1, "left", f"hero-H{story['n']}")
        deck_top = max(headline_end + 3.2, hero_y + 190)
        draw_block(story["deck"], "serif", 11, 9, hero_w - 18, 2, (hx + 9, deck_top, hx + hero_w - 9, hero_y + 241), MUTED, deck_top, 1.6, "left", f"hero-D{story['n']}")
        draw_single(story["source"], "sans", 8.4, 8.0, (hx + 9, hero_y + 245, hx + hero_w - 70, hero_y + 259), MUTED, y=hero_y + 246)
        pill(hx + hero_w - 63, hero_y + 243, story["status"], GOLD if story["status"] == "REPORTED" else RED, INK if story["status"] == "REPORTED" else WHITE, 14, 5, 7.1)

    # Numbers panel.
    nx, nw = 771, 238
    rect(nx, hero_y, nw, hero_h, NAVY)
    draw_single("THE DAY IN NUMBERS", "sans_bold", 10.5, 9.2, (nx + 12, hero_y + 10, nx + nw - 12, hero_y + 28), GOLD, y=hero_y + 11)
    rect(nx + 12, hero_y + 32, nw - 24, 2, RED)
    slot = (hero_h - 55) / 6
    for idx, item in enumerate(DATA["numbers"]):
        sy = hero_y + 42 + idx * slot
        draw_single(item["value"], "sans_bold", 17, 13.5, (nx + 11, sy, nx + nw - 11, sy + 22), WHITE, y=sy, label=f"num-{idx}")
        draw_single(item["caption"], "sans", 8.2, 7.4, (nx + 11, sy + 22, nx + nw - 11, sy + 34), "#e5e7ed", y=sy + 22, label=f"cap-{idx}")
    draw_single("LIVE TALLY · 27 NOV", "sans_bold", 6.7, 6.7, (nx + 12, hero_y + hero_h - 13, nx + nw - 12, hero_y + hero_h - 3), "#aebdd5", y=hero_y + hero_h - 12)

    # 6. Grid, two rows of five.
    card_w, card_h, gx, gy = 185, 148, 9, 96
    grid_x = [15 + i * (card_w + gx) for i in range(5)]
    grid_y = [452, 609]
    for story in DATA["grid"]:
        idx = story["n"] - 4
        x = grid_x[idx % 5]
        y = grid_y[idx // 5]
        rect(x, y, card_w, card_h, PAPER, "#d0c0a3", 1)
        paste_art(story["art"], x, y, card_w, 53, 2)
        rrect(x + 6, y + 6, card_w - 12, 13, 2, INK)
        draw_single(f"{story['place']} · {story['topic']}", "sans_bold", 7.0, 6.4, (x + 9, y + 8, x + card_w - 26, y + 18), WHITE, y=y + 8)
        badge(x + card_w - 23, y + 5, story["n"], 17, 7.8)
        end = draw_block(story["headline"], "serif_bold", 12, 9.5, card_w - 14, 2, (x + 7, y + 57, x + card_w - 7, y + 88), INK, y + 57, 0.2, "left", f"grid-H{story['n']}")
        draw_block(story["deck"], "serif", 9.5, 9, card_w - 14, 2, (x + 7, y + 90, x + card_w - 7, y + 122), MUTED, max(y + 90, end + 1), 1.0, "left", f"grid-D{story['n']}")
        draw_single(story["source"], "sans", 8.0, 8.0, (x + 7, y + 128, x + card_w - 55, y + 142), MUTED, y=y + 129)
        pill(x + card_w - 55, y + 126, story["status"], GOLD if story["status"] == "REPORTED" else RED, INK if story["status"] == "REPORTED" else WHITE, 13, 4, 6.7)

    # 7. Tail list and map.
    row_y = 768
    draw_single("ALSO ON FRIDAY 27 NOVEMBER", "sans_bold", 13, 10.5, (15, row_y, 410, row_y + 18), INK, y=row_y + 1)
    columns = [DATA["tail"][:9], DATA["tail"][9:]]
    for ci, chunk in enumerate(columns):
        cx = 15 + ci * 292
        for ri, item in enumerate(chunk):
            iy = row_y + 22 + ri * 15
            draw_single(str(item["n"]), "sans_bold", 9.0, 9.0, (cx, iy - 1, cx + 19, iy + 13), RED, y=iy)
            place_w = draw.textlength(item["place"] + " —", font=font("sans_bold", 8.3)) + 3
            draw_single(item["place"] + " —", "sans_bold", 8.3, 7.6, (cx + 20, iy - 1, cx + 20 + place_w, iy + 13), INK, y=iy)
            draw_single(item["text"], "sans", 8.3, 7.6, (cx + 22 + place_w, iy - 1, cx + 280, iy + 13), MUTED, y=iy)

    mx, mw = 584, 402
    rect(mx, row_y, mw, 174, MAP_SEA, NAVY, 2)
    rect(mx + 2, row_y + 2, mw - 4, 19, NAVY)
    draw_single("WHERE IT HAPPENED", "sans_bold", 9.3, 8.4, (mx + 10, row_y + 5, mx + 210, row_y + 18), GOLD, y=row_y + 5)
    draw_single("13 PINNED STORIES", "sans_bold", 7.0, 6.6, (mx + 220, row_y + 6, mx + mw - 8, row_y + 17), "#b9c7dc", y=row_y + 6, align="right")

    map_layer = Image.new("RGB", (mw - 4, 148), MAP_SEA)
    md = ImageDraw.Draw(map_layer)
    for gx in range(10, mw, 42):
        md.line((gx, 0, gx, 148), fill="#cfe6e9", width=1)
    for gy in range(8, 148, 30):
        md.line((0, gy, mw, gy), fill="#cfe6e9", width=1)
    md.polygon([(8, 25), (52, 12), (98, 18), (126, 40), (112, 61), (79, 66), (58, 86), (34, 72), (20, 48)], fill=MAP_LAND, outline=MAP_COAST)
    md.polygon([(94, 68), (123, 75), (134, 105), (118, 144), (98, 130), (90, 94)], fill=MAP_LAND, outline=MAP_COAST)
    md.polygon([(168, 12), (205, 10), (230, 27), (242, 52), (222, 66), (194, 49), (173, 31)], fill=MAP_LAND, outline=MAP_COAST)
    md.polygon([(169, 72), (204, 61), (227, 84), (221, 120), (200, 146), (180, 129), (164, 100)], fill=MAP_LAND, outline=MAP_COAST)
    md.polygon([(225, 9), (284, 7), (313, 24), (300, 45), (270, 37), (250, 52), (231, 34)], fill=MAP_LAND, outline=MAP_COAST)
    md.polygon([(241, 54), (268, 54), (278, 77), (262, 102), (245, 88)], fill=MAP_LAND, outline=MAP_COAST)
    md.polygon([(293, 28), (335, 10), (381, 20), (393, 52), (373, 75), (338, 66), (314, 79), (296, 51)], fill=MAP_LAND, outline=MAP_COAST)
    md.polygon([(309, 85), (337, 78), (356, 96), (351, 126), (377, 140), (360, 147), (326, 138), (313, 112)], fill=MAP_LAND, outline=MAP_COAST)
    md.polygon([(350, 40), (390, 32), (399, 60), (384, 87), (360, 78)], fill=MAP_LAND, outline=MAP_COAST)
    md.ellipse((270, 105, 312, 122), fill=MAP_LAND, outline=MAP_COAST)
    md.ellipse((292, 119, 320, 130), fill=MAP_LAND, outline=MAP_COAST)
    md.ellipse((397, 93, 402, 101), fill=MAP_LAND, outline=MAP_COAST)
    map_mask = Image.new("L", (mw - 4, 148), 0)
    ImageDraw.Draw(map_mask).rectangle((0, 0, mw - 5, 147), fill=255)
    img.paste(map_layer, (mx + 2, row_y + 22), map_mask)
    for pin in DATA["pins"]:
        pin_x = mx + 12 + pin["x"] * (mw - 26)
        pin_y = row_y + 29 + pin["y"] * 131
        circle(pin_x, pin_y, 8, RED, WHITE, 2)
        draw_single(str(pin["n"]), "sans_bold", 7.6, 7.6, (pin_x - 7, pin_y - 6, pin_x + 7, pin_y + 6), WHITE, align="center")
    draw_single("Pin numbers match the story list · scenes are illustrations", "sans", 7.2, 6.8, (mx + 8, row_y + 160, mx + mw - 8, row_y + 171), "#4d666b", y=row_y + 160)

    # 8. Date check.
    check_y = 949
    rect(15, check_y, W - 30, 37, "#fff0e9", RED, 2)
    draw_single("DATE CHECK", "serif_bold", 12, 11, (26, check_y + 8, 128, check_y + 29), RED_DARK, y=check_y + 9)
    line([(136, check_y + 9), (136, check_y + 29)], RED, 1)
    draw_single("Every story on this page happened on 27 November 2026 (in any time zone).", "sans_bold", 9.2, 8.4, (147, check_y + 10, 978, check_y + 28), INK, y=check_y + 11)

    # 9. Footer.
    draw_block("Sources: Reuters · BBC · AP · Guardian · ONS · Chess.com · poweroutage.us — Scenes are drawn illustrations, not photographs.", "sans", 8.0, 8.0, 940, 1, (35, 989, 989, 1006), MUTED, 991, 1.2, "center", "footer")

    collisions = score_texts()
    errors = overflow_errors + collisions
    print(f"text boxes: {len(text_boxes)}")
    print(f"fit adjustments: {len(fit_notes)}")
    for note in fit_notes:
        print("  fit", note)
    if errors:
        print(f"VALIDATION FAILED: {len(errors)} issue(s)")
        for err in errors:
            print(" ", err)
        return False
    out = ROOT / "entry.png"
    img.save(out, format="PNG", optimize=True)
    print(f"saved {out} ({out.stat().st_size} bytes)")
    print("text-fit validation: 0 collisions, 0 overflows")
    return True


if __name__ == "__main__":
    sys.exit(0 if render() else 1)
