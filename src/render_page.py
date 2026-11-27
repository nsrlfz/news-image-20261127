#!/usr/bin/env python3
"""Deterministic 1024 px editorial page for the 27 November 2026 archive."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "entry.png"
W = H = 1024

PAPER = "#f7f1e7"
INK = "#17212b"
RED = "#c52b2b"
DEEP_RED = "#942021"
MUTED = "#5a6065"
RULE = "#263039"
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
FONT_FILES = {
    "regular": FONT_DIR / "DejaVuSans.ttf",
    "bold": FONT_DIR / "DejaVuSans-Bold.ttf",
    "serif": FONT_DIR / "DejaVuSerif-Bold.ttf",
    "serif_regular": FONT_DIR / "DejaVuSerif.ttf",
    "mono": FONT_DIR / "DejaVuSansMono.ttf",
}

IMAGE = Image.new("RGB", (W, H), PAPER)
DRAW = ImageDraw.Draw(IMAGE)
FONTS: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}
TEXT_RECORDS: list[dict] = []


def font(size: int, face: str = "regular") -> ImageFont.FreeTypeFont:
    key = (face, size)
    if key not in FONTS:
        FONTS[key] = ImageFont.truetype(str(FONT_FILES[face]), size)
    return FONTS[key]


def T(
    x: float,
    y: float,
    value: str,
    face: str,
    size: int,
    fill: str,
    *,
    anchor: str = "la",
    track: str,
) -> tuple[int, int, int, int]:
    selected = font(size, face)
    box = DRAW.textbbox((x, y), value, font=selected, anchor=anchor)
    DRAW.text((x, y), value, font=selected, fill=fill, anchor=anchor)
    TEXT_RECORDS.append({"track": track, "text": value, "box": box})
    return box


def wrap_text(value: str, selected: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    lines: list[str] = []
    for raw_word in value.split():
        word = raw_word
        if DRAW.textlength(word, font=selected) > max_width:
            chunk = ""
            for char in word:
                candidate = chunk + char
                if chunk and DRAW.textlength(candidate, font=selected) > max_width:
                    lines.append(chunk)
                    chunk = char
                else:
                    chunk = candidate
            if chunk:
                lines.append(chunk)
            continue
        if not lines:
            lines.append(word)
        elif DRAW.textlength(lines[-1] + " " + word, font=selected) <= max_width:
            lines[-1] += " " + word
        else:
            lines.append(word)
    return lines[:1] if lines and not lines[0] else lines


def fit_paragraph(
    value: str,
    max_width: int,
    max_height: int,
    max_lines: int,
    start_size: int,
    min_size: int,
    face: str,
    line_ratio: float,
) -> tuple[ImageFont.FreeTypeFont, list[str], float]:
    for size in range(start_size, min_size - 1, -1):
        selected = font(size, face)
        lines = wrap_text(value, selected, max_width)
        line_height = size * line_ratio
        if lines and len(lines) <= max_lines and len(lines) * line_height <= max_height:
            return selected, lines, line_height
    raise RuntimeError(f"Text does not fit: {value!r}")


def paragraph(
    x: int,
    y: int,
    value: str,
    max_width: int,
    max_height: int,
    max_lines: int,
    start_size: int,
    min_size: int,
    face: str,
    fill: str,
    *,
    track: str,
    line_ratio: float = 1.16,
) -> tuple[int, int]:
    selected, lines, line_height = fit_paragraph(
        value, max_width, max_height, max_lines, start_size, min_size, face, line_ratio
    )
    cursor = y
    for index, line in enumerate(lines):
        T(x, cursor, line, face, selected.size, fill, track=f"{track}#{index}")
        cursor += line_height
    bottom = int(cursor - line_height + selected.getbbox("Hg")[3])
    return int(cursor), bottom


def fit_single(
    value: str, max_width: int, start_size: int, min_size: int, face: str
) -> tuple[ImageFont.FreeTypeFont, str]:
    for size in range(start_size, min_size - 1, -1):
        if DRAW.textlength(value, font=font(size, face)) <= max_width:
            return font(size, face), value
    raise RuntimeError(f"Single line does not fit: {value!r}")


def single(
    x: int,
    y: int,
    value: str,
    max_width: int,
    start_size: int,
    min_size: int,
    face: str,
    fill: str,
    *,
    track: str,
    anchor: str = "la",
) -> tuple[int, int, int, int]:
    selected, fitted = fit_single(value, max_width, start_size, min_size, face)
    return T(x, y, fitted, face, selected.size, fill, anchor=anchor, track=track)


def check_group(start: int, label: str) -> None:
    group = TEXT_RECORDS[start:]
    for index, first in enumerate(group):
        for second in group[index + 1 :]:
            if first["track"] == second["track"]:
                continue
            a = first["box"]
            b = second["box"]
            overlap_x = min(a[2], b[2]) - max(a[0], b[0])
            overlap_y = min(a[3], b[3]) - max(a[1], b[1])
            if overlap_x > 0 and overlap_y > 0:
                raise RuntimeError(
                    f"Text collision in {label}: {first['text']!r} {a} / {second['text']!r} {b}"
                )
    for record in group:
        box = record["box"]
        if box[0] < 0 or box[1] < 0 or box[2] > W or box[3] > H:
            raise RuntimeError(f"Text outside canvas in {label}: {record}")


def rounded_panel(box: tuple[int, int, int, int], fill: str, outline: str, radius: int = 3, width: int = 2) -> None:
    DRAW.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def circle_icon(center: tuple[int, int], icon: str, color: str, radius: int = 10) -> None:
    cx, cy = center
    DRAW.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill="#213b54", outline="#587289", width=1)
    if icon == "bolt":
        DRAW.polygon(
            [(cx + 2, cy - 7), (cx - 5, cy + 1), (cx, cy + 1), (cx - 2, cy + 8), (cx + 6, cy - 2), (cx + 1, cy - 2)],
            fill="#ffe46a",
        )
    elif icon == "cross":
        DRAW.rectangle((cx - 1, cy - 6, cx + 1, cy + 6), fill=color)
        DRAW.rectangle((cx - 6, cy - 1, cx + 6, cy + 1), fill=color)
    elif icon == "drop":
        DRAW.polygon([(cx, cy - 7), (cx - 5, cy + 2), (cx - 3, cy + 6), (cx, cy + 7), (cx + 3, cy + 6), (cx + 5, cy + 2)], fill=color)
        DRAW.ellipse((cx - 4, cy, cx + 4, cy + 7), fill=color)
    elif icon == "euro":
        DRAW.arc((cx - 6, cy - 7, cx + 6, cy + 7), 35, 325, fill=color, width=2)
        DRAW.line((cx - 7, cy - 2, cx + 4, cy - 2), fill=color, width=2)
        DRAW.line((cx - 7, cy + 2, cx + 4, cy + 2), fill=color, width=2)
    elif icon == "plane":
        DRAW.polygon([(cx - 7, cy + 2), (cx + 7, cy - 4), (cx + 2, cy + 6), (cx, cy + 2), (cx - 4, cy + 4)], fill=color)
    elif icon == "virus":
        DRAW.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), outline=color, width=2)
        for dx, dy in ((-7, 0), (7, 0), (0, -7), (0, 7), (-5, -5), (5, 5)):
            DRAW.line((cx + dx * 0.55, cy + dy * 0.55, cx + dx, cy + dy), fill=color, width=1)
            DRAW.ellipse((cx + dx - 1, cy + dy - 1, cx + dx + 1, cy + dy + 1), fill=color)


def divider(x1: int, y: int, x2: int, color: str = RULE, width: int = 1) -> None:
    DRAW.line((x1, y, x2, y), fill=color, width=width)


def masthead(stories: dict) -> None:
    start = len(TEXT_RECORDS)
    DRAW.rectangle((16, 10, 1008, 14), fill=INK)
    single(16, 17, "FRIDAY 27 NOVEMBER 2026  ·  WORLD NEWS  ·  30 STORIES", 450, 9, 8, "bold", DEEP_RED, track="top-eyebrow")

    pill_x = 605
    for index, region in enumerate(stories["regions"]):
        label = f'{region["name"]} {region["count"]}'
        selected = font(7, "bold")
        pill_width = int(DRAW.textlength(label, font=selected)) + 12
        active = region["name"] == "AMERICAS"
        rounded_panel((pill_x, 15, pill_x + pill_width, 30), RED if active else "#efe4d6", DEEP_RED if active else "#9d8d7c", 7, 1)
        T(pill_x + 6, 19, label, "bold", 7, "#ffffff" if active else INK, track=f"region-{index}")
        pill_x += pill_width + 5

    T(16, 27, "THE WORLD IN ONE DAY", "serif", 44, INK, track="masthead")
    T(848, 36, "ONE PAGE / THIRTY DATELINES", "bold", 8, INK, track="colophon-1")
    T(848, 48, "REPORTED WORLD / DRAWN DESK", "regular", 7, MUTED, track="colophon-2")
    T(848, 59, "NOVEMBER 2026 / FINAL EDITION", "regular", 7, MUTED, track="colophon-3")

    T(
        16,
        73,
        "Thirty stories, one Friday: power, war, diplomacy and the small rituals that carried",
        "serif",
        12,
        RED,
        track="deck-line-1",
    )
    T(16, 90, "the world from dawn to dusk. This edition is a picture atlas of a single day.", "serif", 12, RED, track="deck-line-2")
    DRAW.rectangle((16, 108, 1008, 111), fill=INK)
    T(16, 114, "PICTURE EDIT / WORLD FILE", "bold", 7, INK, track="file-left")
    T(848, 114, "ALL TIMES UTC / 27 NOV 2026", "bold", 7, DEEP_RED, track="file-right")
    check_group(start, "masthead")


def storm_scene(x: int, y: int, w: int, h: int) -> None:
    for row in range(0, h, 9):
        mix = row / h
        color = (
            int(5 + 8 * mix),
            int(22 + 21 * mix),
            int(39 + 38 * mix),
        )
        DRAW.rectangle((x, y + row, x + w, y + row + 8), fill=color)
    DRAW.ellipse((x + 292, y + 52, x + 352, y + 112), fill="#f9e7a0")
    DRAW.ellipse((x + 306, y + 54, x + 354, y + 100), fill=(10, 38, 66))
    for cx, cy, rw, rh in ((40, 75, 100, 35), (160, 45, 130, 36), (280, 82, 85, 26)):
        DRAW.ellipse((x + cx - rw // 2, y + cy - rh // 2, x + cx + rw // 2, y + cy + rh // 2), fill="#173d63")
    for i in range(0, w, 19):
        rain_y = y + 8 + ((i * 37) % max(1, h - 42))
        DRAW.line((x + i, rain_y, x + i - 8, rain_y + 22), fill="#557a9a", width=1)
    DRAW.polygon(
        [
            (x + 215, y + 8),
            (x + 273, y + 132),
            (x + 243, y + 132),
            (x + 259, y + 205),
            (x + 187, y + 93),
            (x + 221, y + 93),
        ],
        fill="#ffe348",
        outline="#fff4a7",
    )
    DRAW.polygon(
        [(x + 216, y + 16), (x + 259, y + 125), (x + 238, y + 125), (x + 251, y + 179), (x + 198, y + 94), (x + 224, y + 94)],
        fill="#fff27a",
    )
    for i, (dx, pct) in enumerate(((8, 0.33), (52, 0.52), (100, 0.43), (148, 0.65), (197, 0.58), (246, 0.72), (298, 0.49), (347, 0.62))):
        building_w = 42 + (i % 3) * 8
        building_h = int(h * pct)
        left = x + dx
        top = y + h - building_h
        DRAW.rectangle((left, top, left + building_w, y + h), fill="#081a2a")
        if i in (1, 3, 5, 7):
            DRAW.rectangle((left + 17, top - 12, left + 21, top), fill="#081a2a")
        for wx in range(left + 7, left + building_w - 4, 13):
            for wy in range(top + 10, y + h - 8, 16):
                lit = ((wx + wy + i * 3) % 4) != 0
                DRAW.rectangle((wx, wy, wx + 5, wy + 7), fill="#f4c95f" if lit else "#1a3851")
    DRAW.line((x + 346, y + 58, x + 346, y + h - 35), fill="#0a1b2b", width=3)
    DRAW.line((x + 321, y + 63, x + 371, y + 63), fill="#0a1b2b", width=3)
    for yy in (72, 86, 100):
        DRAW.line((x + 325, yy, x + 367, yy + 8), fill="#0a1b2b", width=1)
    DRAW.line((x + 346, y + 55, x + 360, y + 24), fill="#0a1b2b", width=2)
    DRAW.line((x + 360, y + 24, x + 389, y + 31), fill="#0a1b2b", width=2)
    DRAW.line((x + 346, y + 55, x + 326, y + 26), fill="#0a1b2b", width=2)


def kuwait_scene(x: int, y: int, w: int, h: int) -> None:
    for row in range(0, h, 6):
        mix = row / h
        color = (int(239 - 19 * mix), int(166 - 48 * mix), int(75 - 38 * mix))
        DRAW.rectangle((x, y + row, x + w, y + row + 5), fill=color)
    DRAW.ellipse((x + w - 64, y + 26, x + w - 20, y + 70), fill="#ffe1a0")
    DRAW.rectangle((x, y + h - 15, x + w, y + h), fill="#b86526")
    for i in range(4):
        cx = x + 35 + i * 35
        tw = 14 + (i % 2) * 4
        DRAW.rectangle((cx, y + 33, cx + tw, y + h - 12), fill="#39232c")
    DRAW.rectangle((x + 122, y + 20, x + 130, y + h - 12), fill="#301e29")
    DRAW.ellipse((x + 109, y + 20, x + 143, y + 42), fill="#40303b")
    DRAW.ellipse((x + 113, y + 48, x + 139, y + 68), fill="#40303b")
    DRAW.rectangle((x + 126, y + 6, x + 127, y + 20), fill="#40303b")
    DRAW.polygon([(x + 112, y + h - 12), (x + 140, y + h - 12), (x + 132, y + 42), (x + 119, y + 42)], fill="#2f1e29")
    DRAW.polygon([(x + 48, y + h - 12), (x + 68, y + h - 12), (x + 65, y + 63), (x + 51, y + 63)], fill="#4a2c2b")
    DRAW.ellipse((x + 46, y + 55, x + 70, y + 73), fill="#4a2c2b")
    DRAW.line((x + 59, y + 61, x + 45, y + 36), fill="#e7c79d", width=1)
    for r in range(4):
        DRAW.arc((x + 35 - r * 3, y + 18 - r * 4, x + 79 + r * 2, y + 57), 186, 320, fill="#7d4b38", width=1)
    DRAW.ellipse((x + w - 78, y + 17, x + w - 22, y + 31), fill="#2d2631")
    DRAW.polygon([(x + w - 58, y + 23), (x + w - 4, y + 10), (x + w - 10, y + 25)], fill="#453542")
    DRAW.polygon([(x + w - 79, y + 24), (x + w - 105, y + 5), (x + w - 92, y + 29)], fill="#453542")
    DRAW.ellipse((x + w - 55, y + 36, x + w - 47, y + 42), fill="#392f3a")
    DRAW.ellipse((x + w - 56, y + 30, x + w - 50, y + 34), fill="#ffe8b1")


def gaza_scene(x: int, y: int, w: int, h: int) -> None:
    DRAW.rectangle((x, y, x + w, y + h), fill="#f0d9a0")
    DRAW.rectangle((x, y + 24, x + w, y + 56), fill="#f5dfa9")
    DRAW.ellipse((x + w - 77, y + 18, x + w - 35, y + 60), fill="#fff0bc")
    for cx, cy, rw, rh in ((35, 20, 115, 22), (177, 13, 80, 15)):
        DRAW.ellipse((x + cx - rw // 2, y + cy - rh // 2, x + cx + rw // 2, y + cy + rh // 2), fill="#efd49b")
    DRAW.rectangle((x, y + h - 10, x + w, y + h), fill="#d4b17d")
    buildings = (
        (4, 34, 41),
        (37, 28, 50),
        (65, 46, 39),
        (112, 31, 48),
        (146, 49, 34),
        (198, 39, 43),
        (235, 58, 29),
        (276, 34, 46),
        (310, 51, 37),
    )
    for index, (dx, bw, bh) in enumerate(buildings):
        fill = "#caa779" if index % 2 else "#d8ba89"
        DRAW.rectangle((x + dx, y + h - bh, x + dx + bw, y + h - 8), fill=fill)
        for wx in range(x + dx + 6, x + dx + bw - 3, 10):
            DRAW.rectangle((wx, y + h - bh + 8, wx + 3, y + h - bh + 12), fill="#8f7255")
    DRAW.rectangle((x + 130, y + h - 66, x + 136, y + h - 38), fill="#b89a70")
    DRAW.ellipse((x + 125, y + h - 74, x + 141, y + h - 60), fill="#b89a70")
    DRAW.polygon([(x + 136, y + h - 67), (x + 153, y + h - 76), (x + 152, y + h - 64)], fill="#b89a70")
    for r in range(4):
        DRAW.arc((x + 181 - r * 5, y + 20 - r * 3, x + 229 + r * 7, y + 67), 195, 325, fill="#b7a487", width=1)
    for r in range(3):
        DRAW.arc((x + 273 - r * 4, y + 40 - r * 2, x + 311 + r * 5, y + 79), 195, 320, fill="#beaa8d", width=1)


def draw_art(slug: str, x: int, y: int, w: int, h: int) -> None:
    if slug == "kyiv":
        DRAW.rectangle((x, y, x + w, y + h), fill="#79d4db")
        DRAW.rectangle((x, y + h - 20, x + w, y + h), fill="#2d8492")
        for dx, bh in ((0, 39), (20, 55), (38, 44), (52, 59)):
            DRAW.rectangle((x + dx, y + h - bh, x + dx + 17, y + h - 15), fill="#35516d")
            for wy in range(y + h - bh + 6, y + h - 22, 8):
                DRAW.rectangle((x + dx + 5, wy, x + dx + 8, wy + 3), fill="#ffd36e")
        DRAW.rectangle((x + w - 13, y + 6, x + w - 9, y + h - 14), fill="#8b3341")
        DRAW.polygon([(x + w - 13, y + 6), (x + w - 20, y + 19), (x + w - 9, y + 19)], fill="#8b3341")
        DRAW.polygon([(x + 35, y + 5), (x + 52, y + 35), (x + 40, y + 35), (x + 47, y + 54), (x + 23, y + 22), (x + 35, y + 22)], fill="#ffe553")
    elif slug == "ibiza":
        DRAW.rectangle((x, y, x + w, y + h), fill="#41c4cd")
        for row in range(y + 38, y + h, 12):
            DRAW.arc((x - 10, row, x + 25, row + 8), 190, 345, fill="#d7fbf5", width=1)
            DRAW.arc((x + 40, row + 3, x + 67, row + 11), 190, 345, fill="#d7fbf5", width=1)
        DRAW.polygon([(x + 8, y + 48), (x + 55, y + 39), (x + 58, y + 55), (x + 11, y + 59)], fill="#243b52")
        DRAW.polygon([(x + 8, y + 48), (x + 3, y + 11), (x + 55, y + 4), (x + 55, y + 39)], fill="#3e5366")
        for dx in (15, 31, 47):
            DRAW.rectangle((x + dx, y + 18, x + dx + 7, y + 28), fill="#db7b45")
        DRAW.rectangle((x + 1, y + 33, x + 62, y + 36), fill="#f4c66c")
        DRAW.ellipse((x + 20, y + h - 15, x + 41, y + h - 3), fill="#d2f4ef")
    elif slug == "migration":
        DRAW.rectangle((x, y, x + w, y + h), fill="#9fe0ea")
        DRAW.rectangle((x, y + 39, x + w, y + h), fill="#226d80")
        DRAW.polygon([(x + 20, y + 41), (x + 66, y + 41), (x + 66, y + h), (x + 12, y + h)], fill="#f2ead7")
        DRAW.line((x + 22, y + 31, x + 14, y + 7), fill="#c93434", width=1)
        DRAW.line((x + 47, y + 31, x + 30, y + 1), fill="#c93434", width=1)
        DRAW.line((x + 48, y + 32, x + 66, y + 4), fill="#c93434", width=1)
        DRAW.polygon([(x + 40, y + h - 13), (x + 52, y + h - 13), (x + 48, y + h - 7), (x + 43, y + h - 7)], fill="#f1d35c")
        for i, dy in enumerate((6, 17, 28, 39)):
            DRAW.ellipse((x + w - 16, y + dy, x + w - 6, y + dy + 10), outline="#ffffff", width=1)
            if i < 3:
                DRAW.line((x + w - 11, y + dy + 10, x + w - 11, y + dy + 16), fill="#ffffff", width=1)
    elif slug == "paris-trial":
        DRAW.rectangle((x, y, x + w, y + h), fill="#e4eef8")
        DRAW.polygon([(x + 5, y + 26), (x + 32, y + 8), (x + 59, y + 26)], fill="#ddd0c1")
        DRAW.rectangle((x + 7, y + 26, x + 57, y + h), fill="#f5eee3")
        for dx in (13, 25, 37, 49):
            DRAW.rectangle((x + dx, y + 28, x + dx + 4, y + h - 9), fill="#bcae9f")
        DRAW.rectangle((x + 7, y + h - 9, x + 57, y + h), fill="#a89786")
        DRAW.line((x + 31, y + 36, x + 31, y + 62), fill="#9f4937", width=2)
        DRAW.line((x + 18, y + 42, x + 44, y + 42), fill="#9f4937", width=2)
        DRAW.arc((x + 12, y + 42, x + 22, y + 60), 0, 180, fill="#9f4937", width=1)
        DRAW.arc((x + 40, y + 42, x + 50, y + 60), 0, 180, fill="#9f4937", width=1)
    elif slug == "hong-kong":
        DRAW.rectangle((x, y, x + w, y + h), fill="#ffe1a0")
        for dx, bh in ((0, 50), (17, 65), (34, 46), (49, 61)):
            DRAW.rectangle((x + dx, y + h - bh, x + dx + 17, y + h), fill="#334b5e")
            for wy in range(y + h - bh + 7, y + h - 4, 11):
                DRAW.rectangle((x + dx + 4, wy, x + dx + 8, wy + 4), fill="#ffd25f")
        for cx, cy in ((14, 26), (36, 17), (57, 30)):
            for petal in range(5):
                px = cx + (-4, -2, 3, 5, 0)[petal]
                py = cy + (-3, 3, -4, 2, 5)[petal]
                DRAW.ellipse((x + px - 5, y + py - 3, x + px + 5, y + py + 3), fill="#f6a15e")
            DRAW.ellipse((x + cx - 2, y + cy - 2, x + cx + 2, y + cy + 2), fill="#a84832")
    elif slug == "tube":
        DRAW.rectangle((x, y, x + w, y + h), fill="#e6414e")
        DRAW.rectangle((x, y + h - 25, x + w, y + h), fill="#aa2637")
        DRAW.ellipse((x + 12, y + 14, x + 55, y + 57), outline="#ffffff", width=4)
        DRAW.rectangle((x + 3, y + 30, x + 64, y + 42), fill="#ffffff")
        DRAW.rectangle((x + 15, y + h - 40, x + 54, y + h - 10), fill="#f4e9dc", outline="#142c47", width=2)
        DRAW.rectangle((x + 20, y + h - 35, x + 49, y + h - 24), fill="#88c9df")
        DRAW.ellipse((x + 20, y + h - 16, x + 27, y + h - 9), fill="#27313c")
        DRAW.ellipse((x + 42, y + h - 16, x + 49, y + h - 9), fill="#27313c")
    elif slug == "bamako":
        DRAW.rectangle((x, y, x + w, y + h), fill="#e9b85d")
        DRAW.rectangle((x, y + 47, x + w, y + h), fill="#c98745")
        for dx in (5, 28, 51):
            DRAW.rectangle((x + dx, y + 22, x + dx + 13, y + h), fill="#f4d795")
            DRAW.ellipse((x + dx + 6, y + 17, x + dx + 15, y + 27), fill="#f4d795")
        DRAW.polygon([(x + 19, y + 24), (x + 54, y + 9), (x + 54, y + 37)], fill="#5db36c")
        DRAW.polygon([(x + 19, y + 24), (x + 37, y + 9), (x + 54, y + 9), (x + 54, y + 37), (x + 37, y + 37)], fill="#e7503c")
        DRAW.rectangle((x + 22, y + 13, x + 52, y + 33), fill="#f3d65d")
    elif slug == "berlin":
        DRAW.rectangle((x, y, x + w, y + h), fill="#d9d5ef")
        DRAW.polygon([(x + 8, y + 22), (x + 34, y + 6), (x + 60, y + 22)], fill="#8076a7")
        DRAW.rectangle((x + 9, y + 22, x + 59, y + h), fill="#eeeaf8")
        DRAW.rectangle((x + 16, y + 40, x + 52, y + h - 10), fill="#b9add5")
        DRAW.polygon([(x + 34, y + 41), (x + 38, y + 48), (x + 46, y + 48), (x + 40, y + 53), (x + 42, y + 61), (x + 34, y + 56), (x + 26, y + 61), (x + 28, y + 53), (x + 22, y + 48), (x + 30, y + 48)], fill="#3d6fb1")
        for dx in (11, 55):
            DRAW.line((x + dx, y + 18, x + dx, y + h), fill="#8076a7", width=2)


def hero_storm(story: dict) -> None:
    start = len(TEXT_RECORDS)
    rounded_panel((16, 122, 416, 600), "#eaf2f8", DEEP_RED, 2, 3)
    DRAW.line((20, 20, 20, 10), fill=RED, width=0)
    DRAW.rectangle((16, 122, 416, 126), fill=RED)
    kuwait_y = 122
    storm_scene(24, 338, 384, 256)
    DRAW.rectangle((24, 338, 408, 342), fill=RED)
    T(30, 133, "01  LEAD STORY  /  NEW YORK", "bold", 9, DEEP_RED, track="storm-eyebrow")
    headline_end, _ = paragraph(
        30,
        154,
        story["headline"],
        368,
        97,
        2,
        38,
        34,
        "bold",
        INK,
        track="storm-headline",
        line_ratio=1.12,
    )
    deck_end, _ = paragraph(
        30,
        headline_end + 6,
        story["deck"],
        368,
        66,
        3,
        16,
        14,
        "regular",
        "#394652",
        track="storm-deck",
        line_ratio=1.18,
    )
    single(30, deck_end + 8, "REPORTED  ·  Reuters · poweroutage.us", 360, 9, 8, "bold", DEEP_RED, track="storm-meta")
    check_group(start, "storm hero")
    assert kuwait_y == 122


def hero_secondary(story: dict, x: int, y: int, w: int, h: int, fill: str, accent: str, scene) -> None:
    start = len(TEXT_RECORDS)
    rounded_panel((x, y, x + w, y + h), fill, accent, 2, 2)
    scene(x + 4, y + h - 70, w - 8, 66)
    DRAW.rectangle((x + 4, y + h - 70, x + w - 4, y + h - 67), fill=accent)
    T(x + 10, y + 8, f'{story["id"]:02d}  ·  {story["city"].upper()}  /  {story["region"]}', "bold", 8, accent, track=f's{story["id"]}-eyebrow')
    headline_end, headline_bottom = paragraph(
        x + 10,
        y + 23,
        story["headline"],
        w - 20,
        54,
        2,
        24,
        20,
        "bold",
        INK,
        track=f's{story["id"]}-headline',
        line_ratio=1.12,
    )
    deck_end, _ = paragraph(
        x + 10,
        headline_bottom + 4,
        story["deck"],
        w - 20,
        45,
        3,
        13,
        12,
        "regular",
        "#4a4642",
        track=f's{story["id"]}-deck',
        line_ratio=1.12,
    )
    single(
        x + 10,
        min(deck_end + 4, y + h - 82),
        f'{story["status"]}  ·  {story["sources"]}',
        w - 20,
        8,
        7,
        "bold",
        accent,
        track=f's{story["id"]}-meta',
    )
    check_group(start, f"secondary hero {story['id']}")


def numbers_panel(numbers: dict) -> None:
    start = len(TEXT_RECORDS)
    rounded_panel((672, 122, 996, 600), "#142431", "#3f5363", 2, 2)
    DRAW.rectangle((672, 122, 996, 128), fill="#e1bd53")
    T(690, 136, "THE DAY IN", "serif", 25, "#f5f0e6", track="numbers-title-1")
    T(690, 165, "NUMBERS", "serif", 25, "#f5f0e6", track="numbers-title-2")
    T(690, 200, "SIX FIGURES FROM THE FRIDAY FILE", "bold", 8, "#aab7c3", track="numbers-sub")
    T(887, 138, "↯", "bold", 32, "#f5d45d", track="numbers-bolt")

    for index, stat in enumerate(numbers["stats"]):
        top = 227 + index * 57
        if index:
            divider(690, top - 11, 978, "#3c4d5c")
        single(690, top, stat["value"], 160, 25, 18, "bold", "#ffe06a", track=f'num-{index}-value')
        paragraph(
            690,
            top + 25,
            stat["description"],
            194,
            34,
            2,
            12,
            11,
            "regular",
            "#e7edf2",
            track=f'num-{index}-desc',
            line_ratio=1.12,
        )
        circle_icon((967, top + 15), stat["icon"], "#ffe06a", 10)
    T(690, 582, "LIVETALLY  ·  27 NOV", "bold", 8, "#aab7c3", track="numbers-footer")
    check_group(start, "numbers panel")


def map_panel(pins: list[int]) -> None:
    start = len(TEXT_RECORDS)
    rounded_panel((16, 612, 372, 706), "#eaf4f7", "#75a7ad", 2, 1)
    T(24, 619, "WHERE IT HAPPENED", "bold", 11, "#174b58", track="map-title")
    T(257, 621, "13 PINNED STORIES", "bold", 7, "#527b82", track="map-count")
    DRAW.rectangle((24, 633, 364, 697), fill="#d8edf1")
    for gx in range(30, 365, 18):
        for gy in range(638, 697, 12):
            DRAW.ellipse((gx, gy, gx + 1, gy + 1), fill="#b6d6dc")
    DRAW.polygon([(32, 646), (61, 635), (91, 639), (110, 652), (103, 668), (72, 673), (54, 662), (36, 664)], fill="#9ec39c")
    DRAW.polygon([(72, 672), (87, 680), (92, 695), (78, 697), (69, 688)], fill="#9ec39c")
    DRAW.polygon([(117, 655), (137, 648), (153, 653), (155, 661), (138, 665), (123, 663)], fill="#b5cf9b")
    DRAW.polygon([(151, 658), (170, 647), (187, 652), (193, 666), (186, 686), (171, 695), (156, 687), (149, 672)], fill="#b5cf9b")
    DRAW.polygon([(188, 644), (211, 637), (240, 640), (275, 643), (300, 650), (318, 661), (334, 670), (330, 687), (306, 691), (282, 686), (264, 673), (235, 673), (211, 683), (194, 670)], fill="#b5cf9b")
    DRAW.polygon([(262, 684), (276, 682), (284, 690), (275, 695), (264, 693)], fill="#b5cf9b")
    DRAW.polygon([(319, 687), (334, 685), (340, 692), (327, 697)], fill="#b5cf9b")
    for ridge in ((45, 650, 80, 656), (163, 664, 180, 674), (210, 655, 250, 662), (288, 661, 317, 673)):
        DRAW.line(ridge, fill="#82ab87", width=1)
    pin_positions = {
        1: (96, 647),
        2: (232, 658),
        3: (219, 667),
        4: (205, 648),
        5: (174, 664),
        6: (162, 648),
        7: (173, 655),
        8: (302, 670),
        10: (156, 692),
        11: (189, 645),
        13: (106, 640),
        27: (251, 693),
        30: (216, 674),
    }
    for pin in pins:
        px, py = pin_positions[pin]
        DRAW.ellipse((px - 6, py - 6, px + 6, py + 6), fill=RED, outline="#ffffff", width=1)
        T(px, py - 3, str(pin), "bold", 6, "#ffffff", anchor="ma", track=f"pin-{pin}")
    check_group(start, "map")


def date_box(text: str) -> None:
    start = len(TEXT_RECORDS)
    rounded_panel((384, 612, 656, 706), "#fff8f0", RED, 2, 3)
    T(396, 621, "DATE CHECK", "bold", 10, DEEP_RED, track="date-title")
    DRAW.ellipse((616, 619, 636, 639), outline=RED, width=2)
    DRAW.line((620, 629, 625, 634, 632, 624), fill=RED, width=2)
    paragraph(
        396,
        636,
        text,
        244,
        63,
        4,
        14,
        11,
        "serif_regular",
        INK,
        track="date-body",
        line_ratio=1.16,
    )
    check_group(start, "date check")


def region_pills(regions: list[dict]) -> None:
    start = len(TEXT_RECORDS)
    x = 24
    for index, region in enumerate(regions):
        label = f'{region["name"]}  {region["count"]}'
        selected = font(7, "bold")
        width = int(DRAW.textlength(label, font=selected)) + 12
        rounded_panel((x, 683, x + width, 694), "#f7f1e7", "#9f806f", 5, 1)
        T(x + 6, 685, label, "bold", 7, "#6d3b35", track=f"map-region-{index}")
        x += width + 4
    check_group(start, "region pills")


def intro() -> None:
    start = len(TEXT_RECORDS)
    T(16, 711, "STORIES 04–11", "bold", 10, DEEP_RED, track="grid-title")
    T(108, 713, "THE FRIDAY BRIEFING  /  REPORTED AND ONGOING", "bold", 7, MUTED, track="grid-sub")
    T(899, 712, "FACTS / 27 NOV 2026", "bold", 7, MUTED, track="grid-right")
    DRAW.rectangle((16, 725, 1008, 728), fill=INK)
    check_group(start, "grid heading")


def card(story: dict, x: int, y: int, w: int, h: int) -> None:
    start = len(TEXT_RECORDS)
    accents = {
        "kyiv": ("#e9f4f8", "#286f86"),
        "ibiza": ("#e5f7f5", "#147176"),
        "migration": ("#f0f5e8", "#4f792d"),
        "paris-trial": ("#f8ece6", "#9c4738"),
        "hong-kong": ("#fff3cf", "#a95a29"),
        "tube": ("#fbe7e8", "#b3273c"),
        "bamako": ("#fbf0d8", "#98622c"),
        "berlin": ("#f1edf8", "#574892"),
    }
    fill, accent = accents[story["slug"]]
    art_w = 62
    DRAW.rounded_rectangle((x, y, x + w, y + h), radius=2, fill=fill, outline=INK, width=2)
    draw_art(story["slug"], x + w - art_w, y + 2, art_w - 2, h - 4)
    T(x + 6, y + 5, f'{story["id"]:02d}  {story["city"].upper()}  ·  {story["section"]}', "bold", 7, accent, track=f'card{story["id"]}-eyebrow')
    paragraph(
        x + 6,
        y + 16,
        story["headline"],
        w - art_w - 12,
        44,
        3,
        14,
        12,
        "bold",
        INK,
        track=f'card{story["id"]}-headline',
        line_ratio=1.1,
    )
    _, deck_bottom = paragraph(
        x + 6,
        y + 61,
        story["deck"],
        w - art_w - 12,
        16,
        2,
        7,
        5,
        "regular",
        "#46484a",
        track=f'card{story["id"]}-deck',
        line_ratio=1.1,
    )
    DRAW.rectangle((x, y + h, x + w, y + h + 11), fill="#152536")
    T(x + 6, y + h + 2, f'{story["status"]}  ·  {story["sources"]}', "bold", 7, "#ffe272", track=f'card{story["id"]}-status')
    check_group(start, f"card {story['id']}")


def grid(stories: list[dict]) -> None:
    x_values = (16, 258, 500, 742)
    for index, story in enumerate(stories):
        row = index // 4
        column = index % 4
        card(story, x_values[column], 737 + row * 96, 230, 84)


def tail(items: list[dict]) -> None:
    start = len(TEXT_RECORDS)
    T(16, 935, "ALSO ON FRIDAY 27 NOVEMBER", "bold", 9, DEEP_RED, track="tail-title")
    T(292, 937, "NINETEEN MORE DATELINES  /  WORLD BRIEFLY", "bold", 7, MUTED, track="tail-sub")
    DRAW.line((16, 946, 760, 946), fill=INK, width=1)
    for index, story in enumerate(items):
        column = 0 if index < 10 else 1
        row = index if index < 10 else index - 10
        x = 16 if column == 0 else 392
        y = 949 + row * 7
        T(x, y, f'{story["id"]:02d}', "bold", 8, RED, track=f'tail-{story["id"]}-n')
        T(x + 18, y, story["city"], "bold", 7, INK, track=f'tail-{story["id"]}-c')
        city_width = DRAW.textlength(story["city"], font=font(7, "bold"))
        T(int(x + 22 + city_width), y, f'—  {story["headline"]}', "regular", 7, INK, track=f'tail-{story["id"]}-h')
    check_group(start, "tail")


def timeline(items: list[dict]) -> None:
    start = len(TEXT_RECORDS)
    DRAW.rectangle((766, 923, 1008, 1020), fill="#7f2022")
    DRAW.rectangle((772, 923, 1008, 941), fill=DEEP_RED)
    T(780, 928, "THE DAY IN UTC", "bold", 9, "#ffffff", track="timeline-title")
    for index, item in enumerate(items):
        y = 946 + index * 9
        T(779, y, item["time"], "mono", 7, "#ffd76e", track=f'tl-{index}-t')
        T(815, y, item["text"], "bold", 7, "#ffffff", track=f'tl-{index}-x')
        if index < len(items) - 1:
            DRAW.line((779, y + 7, 1000, y + 7), fill="#a74849", width=1)
    T(779, 1003, "SIX MOMENTS / ONE FRIDAY", "bold", 6, "#f3c8a5", track="timeline-foot")
    check_group(start, "timeline")


def footer(text: str) -> None:
    start = len(TEXT_RECORDS)
    source_part, illustration_part = text.split(" — ")
    T(779, 1009, source_part, "regular", 4, "#ffe0bd", track="footer-sources")
    T(779, 1015, f"— {illustration_part}", "regular", 4, "#ffe0bd", track="footer-note")
    check_group(start, "footer")


def validate(data: dict) -> None:
    stories = data["heroes"] + data["grid"] + data["tail"]
    assert len(stories) == 30, len(stories)
    assert sorted(story["id"] for story in stories) == list(range(1, 31))
    assert sum(region["count"] for region in data["regions"]) == 30
    assert len(data["map_pins"]) == 13 and set(data["map_pins"]) <= set(range(1, 31))
    assert len(data["numbers"]["stats"]) == 6
    assert len(data["timeline"]) == 6


def render(data: dict) -> None:
    validate(data)
    masthead(data)
    hero_storm(data["heroes"][0])
    hero_secondary(data["heroes"][1], 428, 122, 244, 230, "#f6e7d4", "#9a3f24", kuwait_scene)
    hero_secondary(data["heroes"][2], 428, 364, 244, 236, "#f5edcf", "#8b6c31", gaza_scene)
    numbers_panel(data["numbers"])
    map_panel(data["map_pins"])
    date_box(data["date_check"])
    region_pills(data["regions"])
    intro()
    grid(data["grid"])
    tail(data["tail"])
    timeline(data["timeline"])
    footer(data["footer"])
    DRAW.rectangle((16, 1018, 1008, 1021), fill=INK)


def main() -> None:
    data = json.loads((ROOT / "src" / "stories.json").read_text())
    render(data)
    IMAGE.save(OUT, format="PNG", optimize=True)
    digest = hashlib.sha256(OUT.read_bytes()).hexdigest()
    manifest = {
        "sha256": digest,
        "bytes": OUT.stat().st_size,
        "story_count": 30,
        "text_runs": len(TEXT_RECORDS),
        "font_sha256": {
            face: hashlib.sha256(path.read_bytes()).hexdigest()
            for face, path in sorted(FONT_FILES.items())
        },
        "regions": [sum(1 for story in data["heroes"] + data["grid"] + data["tail"] if story.get("region") == region["name"]) for region in data["regions"]],
        "grid_gap": 12,
    }
    (ROOT / "src" / "render_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"{OUT} {IMAGE.size} {manifest['bytes']} bytes {digest}")


if __name__ == "__main__":
    main()
