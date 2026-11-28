#!/usr/bin/env python3
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "src" / "stories.json"
OUT_PATH = ROOT / "entry.png"

W = H = 1024
PAGE = (246, 239, 226)
INK = (25, 23, 20)
MUTED = (93, 85, 72)
NAVY = (18, 36, 57)
NAVY_DEEP = (12, 23, 38)
RED = (179, 43, 30)
RED_BRIGHT = (215, 57, 40)
RULE = (187, 170, 145)
WHITE = (255, 251, 243)
PALE = (235, 223, 202)
PILL = {
    "OFFICIAL": (31, 138, 91),
    "REPORTED": (33, 102, 165),
    "ON RECORD": (123, 63, 160),
    "CLAIM": (178, 58, 58),
}

FONT_DIR = Path("/usr/share/fonts/truetype")
SERIF_BLACK = str(FONT_DIR / "noto" / "NotoSerif-ExtraCondensedBlack.ttf")
SERIF_BOLD = str(FONT_DIR / "noto" / "NotoSerif-CondensedBlack.ttf")
SERIF_ITALIC = str(FONT_DIR / "noto" / "NotoSerif-CondensedBlackItalic.ttf")
SERIF_DECK = str(FONT_DIR / "noto" / "NotoSerif-CondensedItalic.ttf")
SANS_BOLD = str(FONT_DIR / "dejavu" / "DejaVuSans-Bold.ttf")
SANS = str(FONT_DIR / "dejavu" / "DejaVuSans.ttf")
SANS_COND = str(FONT_DIR / "noto" / "NotoSans-ExtraCondensedBold.ttf")

_regions = {}
_fonts = {}


def load_data():
    with DATA_PATH.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    for name, _count, color in data["regions"]:
        _regions[name] = color
    return data


def font(path, size):
    key = (path, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(path, size)
    return _fonts[key]


def region_color(region):
    aliases = {
        "UKRAINE": "E. EUROPE", "SPAIN": "EUROPE", "UK": "EUROPE", "FRANCE": "EUROPE",
        "GERMANY": "EUROPE", "SWITZERLAND": "EUROPE", "HONG KONG": "EAST ASIA", "US": "N. AMERICA",
        "MALI": "AFRICA", "DHAKA": "SOUTH ASIA", "KATHMANDU": "SOUTH ASIA",
        "NEW DELHI": "SOUTH ASIA", "JAKARTA": "SE ASIA",
    }
    value = _regions.get(region, _regions.get(aliases.get(region, ""), "#4a5568"))
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))


def tint(rgb, amount):
    return tuple(max(0, min(255, round(c + (255 - c) * amount))) for c in rgb)


def shade(rgb, amount):
    return tuple(max(0, min(255, round(c * (1 - amount)))) for c in rgb)


def text_fit(draw, value, path, max_size, min_size, width):
    for size in range(max_size, min_size - 1, -1):
        if draw.textlength(value, font=font(path, size)) <= width:
            return font(path, size)
    return font(path, min_size)


def wrap(draw, value, path, size, width, max_lines=None):
    ft = font(path, size)
    words = value.split()
    lines = []
    current = ""
    for word in words:
        trial = word if not current else current + " " + word
        if draw.textlength(trial, font=ft) <= width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    if max_lines is not None and len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        while last and draw.textlength(last + "…", font=ft) > width:
            last = last[:-1]
        lines[-1] = last.rstrip() + "…"
    return lines


def paragraph(draw, lines, xy, path, size, fill, leading):
    x, y = xy
    ft = font(path, size)
    for line in lines:
        draw.text((x, y), line, font=ft, fill=fill)
        y += leading
    return y


def fit_font_to_box(draw, text, path, width, height, max_size, min_size):
    best = font(path, min_size)
    for size in range(max_size, min_size - 1, -1):
        ft = font(path, size)
        lines = wrap(draw, text, path, size, width)
        ascent, descent = ft.getmetrics()
        if len(lines) * (ascent + descent) <= height:
            best = ft
            break
    return best


def dashed(draw, x1, y1, x2, y2, fill, dash=5, gap=4, width=1):
    total = max(abs(x2 - x1), abs(y2 - y1))
    if total == 0:
        return
    traveled = 0
    while traveled < total:
        start = traveled / total
        end = min(1.0, (traveled + dash) / total)
        draw.line(
            (
                round(x1 + (x2 - x1) * start),
                round(y1 + (y2 - y1) * start),
                round(x1 + (x2 - x1) * end),
                round(y1 + (y2 - y1) * end),
            ),
            fill=fill,
            width=width,
        )
        traveled += dash + gap


def outlined(draw, x, y, value, ft, fill, outline=WHITE, stroke=3):
    draw.text((x, y), value, font=ft, fill=fill, stroke_width=stroke, stroke_fill=outline)


def pill(draw, x, y, label, bg, fg, size=8, height=15, pad=8, border=None, bold=True):
    ft = font(SANS_BOLD if bold else SANS, size)
    width = round(draw.textlength(label, font=ft)) + pad * 2
    draw.rounded_rectangle((x, y, x + width, y + height), radius=height // 2, fill=bg, outline=border or bg,
                           width=1)
    draw.text((x + pad, y + (height - size) // 2 - 1), label, font=ft, fill=fg)
    return width


def status_pill(draw, x, y, status, size=7, height=14, pad=7, right=None):
    ft = font(SANS_BOLD, size)
    width = round(draw.textlength(status, font=ft)) + pad * 2
    if right is not None:
        x = right - width
    pill(draw, x, y, status, PILL[status], WHITE, size=size, height=height, pad=pad)
    return width


def art_label(draw, x, y, value, bg=NAVY_DEEP, fg=WHITE, size=12, pad=8, height=24):
    ft = font(SANS_BOLD, size)
    width = round(draw.textlength(value, font=ft)) + pad * 2
    draw.rounded_rectangle((x, y, x + width, y + height), radius=3, fill=bg, outline=WHITE, width=2)
    draw.text((x + pad, y + (height - size) // 2 - 1), value, font=ft, fill=fg)
    return width


def compass(draw, cx, cy, radius):
    draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=(255, 247, 228, 215),
                 outline=(253, 247, 228), width=2)
    draw.polygon([(cx, cy - radius + 3), (cx + 5, cy + 2), (cx, cy + 8), (cx - 5, cy + 2)],
                 fill=RED)
    draw.text((cx - 3, cy + 9), "N", font=font(SANS_BOLD, 6), fill=NAVY)
# Art primitives. Every scene is deliberately flat, saturated and editorial.
def art_kuwait(g, b, rgb):
    g.rectangle((0, 0, b[0], b[1]), fill=tint(rgb, 0.82))
    g.ellipse((-26, -34, 128, 92), fill=tint(rgb, 0.9))
    g.ellipse((140, -42, 262, 66), fill=tint(rgb, 0.88))
    g.polygon([(0, 112), (80, 84), (164, 112), (250, 92), (b[0], 112), (b[0], b[1]), (0, b[1])],
              fill=(242, 176, 67))
    g.polygon([(0, 134), (84, 112), (164, 134), (250, 118), (b[0], 138), (b[0], b[1]), (0, b[1])],
              fill=(229, 144, 52))
    for i, x in enumerate((18, 58, 130, 172, 226)):
        g.rectangle((x, 82 + (i % 2) * 8, x + 24, 134), fill=(251, 247, 232))
        g.polygon([(x - 3, 82 + (i % 2) * 8), (x + 12, 67 + (i % 2) * 8),
                   (x + 27, 82 + (i % 2) * 8)], fill=(238, 112, 74))
        for wy in (92, 105, 118):
            g.rectangle((x + 6, wy + (i % 2) * 8, x + 10, wy + 4 + (i % 2) * 8), fill=(55, 94, 115))
            g.rectangle((x + 16, wy + (i % 2) * 8, x + 20, wy + 4 + (i % 2) * 8), fill=(55, 94, 115))
    g.rectangle((86, 143, 181, 219), fill=(233, 222, 199))
    g.rectangle((86, 143, 181, 150), fill=(193, 68, 48))
    g.rectangle((96, 157, 124, 198), fill=(84, 132, 144))
    g.polygon([(96, 157), (110, 148), (124, 157)], fill=(56, 101, 119))
    g.rectangle((141, 158, 169, 198), fill=(84, 132, 144))
    g.polygon([(141, 158), (155, 149), (169, 158)], fill=(56, 101, 119))
    g.rectangle((0, min(212, b[1] - 1), b[0], b[1]), fill=(205, 108, 45))
    for x in (34, 116, 210):
        g.line((x, 220, x - 8, 238), fill=(252, 220, 164), width=2)
    g.ellipse((111, 50, 136, 75), fill=(112, 49, 43))
    g.polygon([(105, 51), (142, 51), (134, 57), (112, 57)], fill=(61, 51, 43))
    g.line((151, 56, 201, 30), fill=WHITE, width=3)
    g.polygon([(199, 30), (188, 29), (193, 35)], fill=RED_BRIGHT)
    g.line((161, 62, 213, 39), fill=(255, 228, 156), width=1)
    g.ellipse((218, 17, 226, 25), fill=WHITE, outline=RED, width=1)


def art_storm(g, b, rgb):
    g.rectangle((0, 0, b[0], b[1]), fill=(34, 70, 121))
    g.ellipse((-30, -22, 126, 104), fill=(60, 108, 162))
    g.ellipse((92, -40, 280, 88), fill=(49, 91, 144))
    g.rectangle((0, 152, b[0], b[1]), fill=(19, 46, 83))
    for x in range(0, b[0], 30):
        g.rectangle((x, 153 + (x // 30 % 3) * 5, x + 22, 171 + (x // 30 % 3) * 5), fill=(236, 179, 63))
    for x in range(9, b[0], 30):
        g.rectangle((x, 177, x + 4, 211), fill=(28, 62, 102))
        g.rectangle((x + 9, 177, x + 13, 211), fill=(28, 62, 102))
        g.rectangle((x + 2, 182, x + 11, 191), fill=(87, 142, 181))
    g.polygon([(0, 180), (49, 162), (94, 180), (151, 157), (206, 180), (252, 164), (256, 256), (0, 256)],
              fill=(39, 80, 117))
    for i, x in enumerate((15, 51, 147, 212)):
        g.rectangle((x, 141 - i * 3, x + 19, 214), fill=(25, 47, 76))
        g.polygon([(x - 4, 141 - i * 3), (x + 9, 128 - i * 3), (x + 23, 141 - i * 3)], fill=(172, 57, 44))
        g.rectangle((x + 5, 155 - i * 3, x + 8, 169 - i * 3), fill=(247, 198, 79))
        g.rectangle((x + 12, 174 - i * 3, x + 15, 188 - i * 3), fill=(247, 198, 79))
    for polygon in (
        [(108, -3), (129, -3), (121, 7), (140, 7), (113, 28), (123, 13), (103, 13)],
        [(55, 10), (72, 10), (67, 18), (80, 18), (59, 34), (66, 23), (51, 23)],
    ):
        g.polygon(polygon, fill=(252, 208, 74))
    pts = [(2, 7), (21, 12), (12, 2), (29, 22)]
    g.line(pts, fill=(238, 246, 247), width=2)
    g.ellipse((226, 37, 252, 63), fill=(249, 230, 157))
    for i, (x, y) in enumerate(((2, 35), (245, 110), (5, 126), (226, 20))):
        g.line((x, y, x + 9, y - 3), fill=(239, 247, 246), width=1)


def art_gaza(g, b, rgb):
    g.rectangle((0, 0, b[0], b[1]), fill=(248, 203, 109))
    g.ellipse((-36, -32, 122, 104), fill=(252, 224, 151))
    g.ellipse((142, -44, 306, 80), fill=(246, 189, 96))
    g.ellipse((212, 15, 247, 50), fill=(250, 232, 165))
    g.rectangle((0, 168, b[0], b[1]), fill=(210, 127, 78))
    for x, w, h in ((0, 44, 66), (39, 37, 52), (82, 60, 78), (139, 35, 49), (179, 54, 60), (226, 40, 73)):
        g.rectangle((x, 198 - h, x + w, 198), fill=(170, 83, 58))
    g.rectangle((99, 149, 126, 202), fill=(236, 221, 188))
    g.ellipse((104, 137, 121, 154), fill=(232, 197, 139))
    g.rectangle((114, 155, 118, 198), fill=(82, 98, 90))
    g.rectangle((0, min(198, b[1] - 1), b[0], b[1]), fill=(182, 91, 57))
    for x in (12, 52, 94, 188, 222):
        g.arc((x, 184, x + 35, 210), 185, 355, fill=(235, 195, 133), width=2)
    for x in (32, 145, 217):
        g.polygon([(x, 16), (x + 9, 32), (x, 39), (x - 9, 32)], fill=(255, 248, 220))
        g.line((x, 39, x, 55), fill=WHITE, width=1)
    for x, y in ((58, 77), (168, 61), (241, 84)):
        g.line((x, y, x + 17, y - 9), fill=(76, 75, 69), width=2)
    g.rectangle((60, 40, 90, 75), fill=(103, 96, 77))
    g.rectangle((60, 40, 90, 44), fill=(74, 68, 58))
    g.rectangle((65, 48, 72, 55), fill=(247, 223, 167))
    g.rectangle((215, 91, 235, 136), fill=(115, 100, 72))
    g.ellipse((218, 82, 233, 97), fill=(83, 95, 68))
def art_kyiv(g, b, rgb):
    g.rectangle((0, 0, b[0], b[1]), fill=(98, 157, 196))
    g.ellipse((-20, -20, 132, 88), fill=(150, 195, 218))
    g.ellipse((146, -33, 283, 69), fill=(126, 181, 210))
    g.polygon([(0, 95), (64, 70), (136, 98), (212, 73), (256, 90), (256, 144), (0, 144)],
              fill=(62, 112, 91))
    g.rectangle((0, 126, b[0], b[1]), fill=(208, 192, 152))
    g.rectangle((0, 209, b[0], b[1]), fill=(116, 145, 94))
    for x, h, w in ((10, 68, 35), (51, 100, 30), (94, 79, 45), (153, 111, 34), (197, 88, 44)):
        g.rectangle((x, 143 - h, x + w, 177), fill=(231, 217, 181))
        g.rectangle((x, 143 - h, x + w, 150), fill=(183, 103, 72))
        for wy in range(157, 167 + h // 3, 16):
            g.rectangle((x + 9, wy, x + 15, wy + 9), fill=(65, 94, 114))
            g.rectangle((x + 23, wy, x + 29, wy + 9), fill=(65, 94, 114))
    g.polygon([(107, 145), (127, 60), (147, 145)], fill=(88, 121, 98))
    g.rectangle((125, 91, 129, 159), fill=(89, 76, 58))
    g.polygon([(89, 195), (101, 161), (112, 195)], fill=(242, 178, 72))
    g.polygon([(152, 199), (179, 146), (185, 199)], fill=(239, 114, 62))
    g.polygon([(207, 195), (223, 175), (241, 195)], fill=(250, 191, 75))
    for x in (128, 139):
        g.line((x, 212, x, 233), fill=(107, 76, 57), width=2)
    g.line((89, 67, 202, 39), fill=NAVY, width=2)
    for x, y in ((25, 34), (77, 24), (200, 25), (232, 60), (166, 48)):
        dashed(g, x, y, x + 13, y + 7, (255, 247, 223), 3, 2)
        g.line((x + 13, y + 7, x + 21, y + 8), fill=(64, 65, 56), width=2)


def art_tanker(g, b, rgb):
    g.rectangle((0, 0, b[0], b[1]), fill=(132, 192, 216))
    g.ellipse((-25, 25, 110, 98), fill=(188, 219, 227))
    g.ellipse((148, -36, 304, 55), fill=(158, 207, 219))
    g.rectangle((0, 87, b[0], b[1]), fill=(41, 106, 154))
    for y in (105, 133, 166, 202):
        g.line((0, y, b[0], y - 10), fill=(136, 198, 214), width=2)
    g.polygon([(38, 105), (207, 105), (247, 126), (188, 178), (53, 165), (18, 129)],
              fill=(88, 122, 139))
    g.rectangle((82, 84, 163, 106), fill=(247, 247, 231))
    g.rectangle((91, 88, 154, 101), fill=(202, 54, 46))
    g.polygon([(114, 66), (133, 66), (130, 106), (118, 106)], fill=(62, 68, 75))
    g.line((0, 211, b[0], 190), fill=(244, 225, 166), width=3)
    for x, y in ((21, 202), (52, 213), (187, 191), (220, 180), (243, 204)):
        g.ellipse((x, y, x + 15, y + 5), fill=(224, 199, 141))
    g.polygon([(0, 137), (9, 127), (24, 139), (14, 148)], fill=(240, 177, 57))
    g.polygon([(16, 130), (28, 120), (45, 132), (33, 145)], fill=(238, 130, 62))
    g.polygon([(30, 141), (38, 134), (51, 145), (41, 154)], fill=(244, 196, 74))
    g.line((178, 50, 209, 41), fill=WHITE, width=2)
    g.polygon([(209, 41), (202, 39), (205, 44)], fill=(70, 77, 67))


def art_migration(g, b, rgb):
    g.rectangle((0, 0, b[0], b[1]), fill=(190, 220, 226))
    g.ellipse((-20, -20, 124, 84), fill=(215, 233, 233))
    g.ellipse((171, -30, 286, 62), fill=(207, 228, 229))
    g.rectangle((0, 111, b[0], b[1]), fill=(38, 129, 150))
    g.rectangle((0, 111, b[0], 124), fill=(246, 187, 83))
    for y in (139, 174, 211):
        g.line((0, y, b[0], y - 7), fill=(116, 182, 192), width=2)
    g.polygon([(0, 61), (19, 61), (19, 50), (114, 50), (127, 62), (157, 62), (157, 74),
               (0, 74)], fill=(235, 238, 229))
    g.rectangle((0, 66, 138, 78), fill=(34, 71, 91))
    g.rectangle((14, 52, 112, 66), fill=(245, 195, 80))
    for x in range(17, 109, 13):
        g.rectangle((x, 55, x + 7, 62), fill=(92, 142, 155))
    g.polygon([(0, 156), (92, 194), (134, 156), (181, 195), (256, 160), (256, 256), (0, 256)],
              fill=(243, 220, 162))
    for x, y, s in ((60, 112, 7), (178, 115, 9), (112, 140, 6), (219, 139, 8), (139, 103, 5)):
        g.ellipse((x, y, x + s, y + s), fill=(196, 55, 42))
    g.line((20, 205, 235, 229), fill=(192, 158, 99), width=3)
    g.line((23, 208, 22, 237), fill=(59, 89, 75), width=2)
    g.line((232, 231, 231, 205), fill=(59, 89, 75), width=2)
    g.line((141, 91, 188, 61), fill=(58, 75, 67), width=1)


def art_court(g, b, rgb):
    g.rectangle((0, 0, b[0], b[1]), fill=(237, 215, 172))
    g.rectangle((0, 0, 71, b[1]), fill=(225, 198, 152))
    g.rectangle((178, 0, b[0], b[1]), fill=(228, 200, 158))
    g.rectangle((0, 0, b[0], 40), fill=(200, 173, 130))
    g.rectangle((78, 30, 170, b[1]), fill=(246, 242, 216))
    g.rectangle((70, 25, 178, 34), fill=(83, 70, 52))
    for x in (78, 101, 124, 147, 164):
        g.rectangle((x, 39, x + 5, 213), fill=(181, 149, 106))
    for x in (79, 91, 103):
        g.rectangle((x, 210, x + 7, 242), fill=(180, 148, 105))
    g.rectangle((0, 183, b[0], 197), fill=(130, 104, 72))
    g.rectangle((0, min(211, b[1] - 1), b[0], b[1]), fill=(191, 161, 118))
    g.rectangle((34, 121, 63, 211), fill=(117, 91, 63))
    g.rectangle((31, 116, 66, 124), fill=(91, 72, 52))
    g.rectangle((35, 135, 44, 146), fill=(194, 160, 106))
    g.line((158, 105, 205, 92), fill=(215, 74, 46), width=3)
    g.ellipse((201, 86, 207, 92), fill=(215, 74, 46))
    g.text((191, 108), "♪", font=font(SERIF_BOLD, 20), fill=(176, 57, 42))
    g.ellipse((184, 29, 205, 50), fill=(93, 67, 51))
    g.polygon([(184, 29), (205, 29), (201, 34), (188, 34)], fill=(61, 45, 38))
def art_vigil(g, b, rgb):
    g.rectangle((0, 0, b[0], b[1]), fill=(32, 52, 92))
    g.ellipse((-26, -40, 149, 84), fill=(48, 78, 125))
    g.ellipse((134, -45, 300, 77), fill=(42, 67, 110))
    for x, y, s in ((23, 22, 3), (81, 46, 2), (158, 17, 2), (226, 51, 3), (110, 78, 2)):
        g.ellipse((x, y, x + s, y + s), fill=(243, 210, 124))
    g.rectangle((0, 120, b[0], b[1]), fill=(45, 67, 99))
    for x, w, h in ((0, 51, 104), (56, 40, 83), (105, 66, 133), (180, 48, 95), (232, 31, 74)):
        g.rectangle((x, 219 - h, x + w, 241), fill=(27, 38, 58))
        for wy in range(226 - h, 230, 18):
            for wx in range(x + 7, x + w - 6, 12):
                g.rectangle((wx, wy, wx + 3, wy + 4), fill=(220, 177, 97))
    g.rectangle((0, min(218, b[1] - 1), b[0], b[1]), fill=(23, 35, 52))
    for x, y in ((17, 199), (44, 211), (78, 190), (108, 207), (149, 189), (186, 203), (223, 194), (245, 216)):
        g.line((x, y, x + 2, y + 19), fill=(112, 151, 114), width=1)
        g.ellipse((x - 2, y + 8, x + 6, y + 17), fill=(248, 246, 224))
        g.ellipse((x - 7, y + 3, x + 3, y + 12), fill=(251, 249, 231))
        g.ellipse((x + 2, y + 1, x + 11, y + 10), fill=(248, 244, 218))
    for x in (37, 133, 218):
        g.ellipse((x, 173, x + 10, 183), fill=(235, 174, 67))
        g.ellipse((x + 3, 167, x + 7, 177), fill=(254, 224, 120))


def art_tube(g, b, rgb):
    g.rectangle((0, 0, b[0], b[1]), fill=(222, 219, 202))
    g.rectangle((0, 0, b[0], 138), fill=(217, 210, 190))
    for x in range(0, b[0], 37):
        g.rectangle((x, 0, x + 22, 137), fill=(229, 228, 217))
    g.rectangle((0, 138, b[0], b[1]), fill=(76, 74, 70))
    g.rectangle((0, 138, b[0], 146), fill=(236, 183, 56))
    g.rectangle((24, 104, 205, 139), fill=(54, 100, 144))
    g.rectangle((24, 104, 205, 111), fill=(245, 247, 225))
    g.rectangle((24, 130, 205, 139), fill=(178, 56, 44))
    g.rectangle((72, 51, 181, 104), fill=(247, 244, 221))
    g.rectangle((79, 58, 174, 77), fill=(31, 47, 60))
    g.text((86, 59), "TUBE", font=font(SANS_BOLD, 12), fill=(245, 225, 112))
    g.text((79, 81), "STRIKE", font=font(SANS_BOLD, 13), fill=(39, 66, 107))
    g.rectangle((133, 29, 136, 50), fill=(70, 76, 76))
    g.ellipse((93, 23, 189, 41), fill=(207, 57, 44))
    g.rectangle((92, 28, 190, 34), fill=(207, 57, 44))
    g.rectangle((86, 218, 234, 235), fill=(222, 220, 202))
    g.rectangle((122, 194, 147, 219), fill=(232, 174, 62))
    g.ellipse((127, 183, 142, 197), fill=(55, 54, 49))
    g.rectangle((151, 204, 186, 219), fill=(52, 51, 47))
    g.ellipse((152, 194, 166, 208), fill=(52, 51, 47))
    g.rectangle((175, 187, 207, 219), fill=(102, 65, 51))
    g.ellipse((181, 174, 199, 191), fill=(61, 49, 42))
    g.polygon([(218, 146), (225, 146), (222, 163), (227, 163), (215, 181), (219, 168), (213, 168)],
              fill=(248, 197, 57))
    g.line((31, 235, 233, 235), fill=(190, 187, 176), width=2)


def art_mali(g, b, rgb):
    g.rectangle((0, 0, b[0], b[1]), fill=(232, 174, 85))
    g.rectangle((0, 0, b[0], 42), fill=(45, 100, 69))
    g.rectangle((0, 42, b[0], 72), fill=(243, 204, 80))
    g.rectangle((0, 72, b[0], b[1]), fill=(178, 69, 46))
    g.ellipse((189, 12, 223, 46), fill=(252, 207, 75), outline=(251, 245, 214), width=2)
    g.ellipse((202, 12, 237, 47), fill=(45, 100, 69))
    g.rectangle((0, min(169, b[1] - 1), b[0], b[1]), fill=(218, 160, 86))
    for x, w, h in ((0, 53, 88), (60, 42, 65), (108, 49, 105), (164, 32, 71), (204, 49, 88)):
        g.rectangle((x, 190 - h, x + w, 210), fill=(160, 94, 58))
        g.rectangle((x + 7, 190 - h + 8, x + w - 7, 190 - h + 14), fill=(245, 205, 123))
    g.polygon([(0, 173), (75, 173), (91, 158), (118, 173), (182, 173), (204, 155), (256, 173),
               (256, 256), (0, 256)], fill=(197, 128, 69))
    g.rectangle((107, 157, 125, 201), fill=(239, 220, 174))
    g.ellipse((111, 145, 122, 157), fill=(94, 67, 50))
    for x in (16, 52, 88, 145, 221):
        g.line((x, 169, x, 199), fill=(71, 91, 57), width=2)
        g.ellipse((x - 6, 164, x + 6, 175), fill=(62, 118, 72))
    g.line((38, 105, 216, 85), fill=NAVY, width=2)
    g.polygon([(39, 105), (45, 100), (44, 108)], fill=NAVY)
    g.polygon([(215, 85), (209, 82), (211, 89)], fill=NAVY)


def art_berlin(g, b, rgb):
    g.rectangle((0, 0, b[0], b[1]), fill=(109, 157, 190))
    g.ellipse((-19, -17, 130, 89), fill=(153, 190, 209))
    g.ellipse((170, -33, 303, 67), fill=(134, 179, 201))
    g.rectangle((0, 142, b[0], b[1]), fill=(205, 198, 170))
    g.rectangle((0, 142, b[0], 151), fill=(236, 202, 114))
    g.rectangle((0, 151, b[0], 222), fill=(204, 197, 171))
    g.rectangle((23, 159, 233, 213), fill=(222, 217, 195))
    for x in range(31, 228, 23):
        g.rectangle((x, 170, x + 8, 205), fill=(104, 130, 139))
        g.line((x, 170, x + 4, 166), fill=(85, 101, 106), width=1)
    for x, w in ((0, 38), (43, 31), (217, 39)):
        g.rectangle((x, 123 - (x % 3) * 4, x + w, 170), fill=(166, 102, 67))
        g.polygon([(x - 2, 123), (x + w // 2, 102), (x + w + 2, 123)], fill=(155, 72, 53))
    g.rectangle((208, 72, 229, 152), fill=(204, 195, 161))
    g.ellipse((207, 64, 230, 82), fill=(79, 132, 94))
    for y in (160, 181, 202):
        g.rectangle((28, y, 228, y + 3), fill=(167, 156, 125))
    g.rectangle((116, 136, 136, 220), fill=(94, 79, 62))
    g.ellipse((116, 125, 136, 153), fill=(239, 198, 78))
    g.line((98, 214, 154, 214), fill=(77, 70, 55), width=2)
    g.ellipse((182, 156, 196, 170), fill=(111, 75, 55))
    g.rectangle((181, 167, 197, 187), fill=(49, 78, 104))
    g.rectangle((184, 187, 188, 199), fill=(48, 48, 44))
    g.rectangle((192, 187, 196, 199), fill=(48, 48, 44))


def art_chess(g, b, rgb):
    g.rectangle((0, 0, b[0], b[1]), fill=(199, 75, 60))
    g.rectangle((0, 0, b[0], 63), fill=(231, 183, 78))
    g.rectangle((0, 63, b[0], b[1]), fill=(230, 216, 188))
    for row in range(4):
        for col in range(8):
            if (row + col) % 2 == 0:
                g.rectangle((col * 32, 92 + row * 32, col * 32 + 31, 92 + row * 32 + 31),
                            fill=(60, 75, 72))
    g.rectangle((0, 92, b[0], 95), fill=(108, 88, 62))
    g.rectangle((0, min(218, b[1] - 1), b[0], b[1]), fill=(242, 227, 194))
    g.text((9, 69), "GAME 3", font=font(SANS_BOLD, 9), fill=(68, 48, 35))
    g.text((9, 80), "1.5 — 1.5", font=font(SERIF_BOLD, 10), fill=(122, 42, 32))
    g.ellipse((227, 11, 248, 25), fill=(238, 218, 153))
    for cx, top, width, base in ((77, 116, 37, 161), (145, 94, 47, 153)):
        g.rectangle((cx - width // 2, base - 16, cx + width // 2, base), fill=(243, 235, 211))
        g.rectangle((cx - width // 2 - 4, base - 22, cx + width // 2 + 4, base - 14), fill=(226, 211, 177))
        g.rectangle((cx - width // 2 + 2, top + 17, cx + width // 2 - 2, base - 20), fill=(247, 241, 220))
        g.polygon([(cx - width // 2 + 2, top + 18), (cx, top), (cx + width // 2 - 2, top + 18)],
                  fill=(246, 238, 213))
        g.ellipse((cx - 6, top - 6, cx + 6, top + 4), fill=(246, 238, 213))
        g.rectangle((cx - 7, top - 13, cx + 7, top - 9), fill=(225, 207, 171))
    g.ellipse((96, 142, 104, 148), fill=(176, 118, 64))
    g.ellipse((182, 139, 189, 145), fill=(82, 73, 62))
    g.line((31, 26, 74, 18), fill=WHITE, width=2)
    g.polygon([(31, 26), (37, 22), (36, 29)], fill=WHITE)
def art_shopping(g, b, rgb):
    g.rectangle((0, 0, b[0], b[1]), fill=(223, 106, 79))
    g.rectangle((0, 0, b[0], 44), fill=(182, 55, 47))
    g.rectangle((0, 44, b[0], 54), fill=(243, 189, 71))
    for x in range(9, b[0], 33):
        g.ellipse((x, 57, x + 14, 71), fill=(238, 167, 77))
    g.rectangle((0, min(184, b[1] - 1), b[0], b[1]), fill=(204, 177, 139))
    for x, y, w, h in ((13, 113, 64, 75), (88, 97, 79, 91), (179, 108, 63, 80)):
        g.rectangle((x, y, x + w, y + h), fill=(74, 79, 79))
        g.rectangle((x + 8, y + 8, x + w - 8, y + 38), fill=(247, 235, 199))
        g.text((x + 13, y + 16), "SALE", font=font(SANS_BOLD, 11), fill=(192, 55, 42))
        g.rectangle((x + 8, y + 48, x + w - 8, y + h - 8), fill=(65, 68, 69))
    g.rectangle((70, 75, 196, 113), fill=(249, 245, 226))
    g.rectangle((70, 75, 196, 82), fill=(184, 54, 42))
    g.text((73, 87), "BLACK FRIDAY", font=font(SANS_BOLD, 15), fill=(43, 43, 38))
    g.line((202, 31, 202, 159), fill=(73, 63, 51), width=3)
    g.ellipse((192, 30, 212, 45), outline=(247, 212, 108), width=4)
    g.ellipse((195, 33, 209, 42), outline=(63, 57, 48), width=3)
    g.line((184, 27, 220, 45), fill=(85, 71, 53), width=1)
    g.rectangle((81, 168, 125, 223), fill=(246, 225, 170))
    for x in (89, 101, 113):
        g.line((x, 177, x + 7, 179), fill=(128, 73, 56), width=1)
    g.ellipse((91, 145, 105, 159), fill=(87, 56, 44))
    g.rectangle((90, 158, 112, 193), fill=(46, 90, 117))
    g.rectangle((113, 160, 132, 220), fill=(53, 56, 56))
    g.rectangle((93, 193, 101, 221), fill=(37, 43, 45))
    g.rectangle((103, 193, 110, 221), fill=(37, 43, 45))
    g.rectangle((139, 175, 165, 220), fill=(246, 239, 210))


def art_storm_repeat(g, b, rgb):
    art_storm(g, b, rgb)


def art_kyiv_grid(g, b, rgb):
    g.rectangle((0, 0, b[0], b[1]), fill=(139, 197, 220))
    g.rectangle((0, 128, b[0], b[1]), fill=(218, 207, 170))
    for x in (31, 128, 214):
        g.line((x, 206, x + 2, 55), fill=(51, 72, 84), width=4)
        g.line((x + 2, 76, x - 32, 103), fill=(51, 72, 84), width=3)
        g.line((x + 2, 76, x + 36, 103), fill=(51, 72, 84), width=3)
        g.line((x - 32, 103, x - 25, 109), fill=(51, 72, 84), width=2)
        g.line((x + 36, 103, x + 29, 109), fill=(51, 72, 84), width=2)
        g.line((x - 4, 55, x - 14, 38), fill=(51, 72, 84), width=2)
        g.line((x + 6, 55, x + 16, 38), fill=(51, 72, 84), width=2)
    for x1, y1, x2, y2 in ((64, 169, 238, 193), (65, 174, 236, 199), (66, 179, 234, 205)):
        g.line((x1, y1, x2, y2), fill=(49, 62, 67), width=2)


def art_gaza_flat(g, b, rgb):
    g.rectangle((0, 0, b[0], b[1]), fill=(247, 199, 99))
    g.ellipse((184, 11, 226, 53), fill=(255, 232, 164))
    g.rectangle((0, 181, b[0], b[1]), fill=(213, 134, 84))
    for x, w, h in ((12, 39, 65), (57, 31, 41), (94, 55, 88), (155, 38, 55), (199, 45, 75)):
        g.rectangle((x, 184 - h, x + w, 184), fill=(160, 78, 59))
        g.rectangle((x + 8, 184 - h + 9, x + 13, 184 - h + 16), fill=(247, 219, 156))
        g.rectangle((x + 23, 184 - h + 9, x + 28, 184 - h + 16), fill=(247, 219, 156))
    for x, y in ((75, 60), (157, 42)):
        g.polygon([(x, y), (x + 7, y + 13), (x, y + 20), (x - 7, y + 13)], fill=(255, 245, 213))
        g.line((x, y + 20, x, y + 32), fill=WHITE, width=1)


def art_tanker_big(g, b, rgb):
    g.rectangle((0, 0, b[0], b[1]), fill=(117, 193, 221))
    g.rectangle((0, 54, b[0], b[1]), fill=(33, 110, 161))
    for y in (72, 100, 132, 166):
        g.line((0, y, b[0], y + 7), fill=(145, 208, 224), width=2)
    g.polygon([(29, 100), (187, 94), (240, 116), (208, 166), (65, 174), (16, 139)], fill=(84, 103, 109))
    g.rectangle((69, 78, 164, 101), fill=(247, 246, 230))
    g.rectangle((79, 83, 152, 96), fill=(190, 53, 45))
    g.polygon([(102, 55), (119, 55), (124, 100), (106, 106)], fill=(55, 60, 65))
    for x, y in ((26, 186), (60, 200), (182, 167), (218, 191)):
        g.ellipse((x, y, x + 18, y + 6), fill=(248, 218, 117))


def art_migration_chart(g, b, rgb):
    g.rectangle((0, 0, b[0], b[1]), fill=(190, 224, 228))
    g.rectangle((0, 138, b[0], b[1]), fill=(229, 220, 196))
    g.line((21, 27, 21, 194), fill=(49, 84, 96), width=2)
    g.line((21, 194, 232, 194), fill=(49, 84, 96), width=2)
    pts = [(32, 45), (61, 59), (88, 72), (114, 90), (142, 111), (176, 133), (211, 158)]
    g.line(pts, fill=(196, 54, 44), width=4)
    g.line((211, 158, 196, 171), fill=(196, 54, 44), width=4)
    g.line((211, 158, 218, 176), fill=(196, 54, 44), width=4)
    g.ellipse((206, 153, 216, 163), fill=(196, 54, 44))


def art_fire_tower(g, b, rgb):
    g.rectangle((0, 0, b[0], b[1]), fill=(244, 190, 100))
    g.rectangle((0, 176, b[0], b[1]), fill=(218, 155, 91))
    g.rectangle((74, 27, 169, 193), fill=(163, 95, 68))
    for y in range(42, 177, 25):
        for x in range(86, 158, 24):
            g.rectangle((x, y, x + 12, y + 14), fill=(250, 217, 146))
    for x, y, s in ((57, 91, 17), (165, 53, 21), (44, 136, 19)):
        g.polygon([(x, y + s), (x + 5, y + s // 2), (x + 2, y), (x + s, y + s)], fill=(211, 57, 38))
        g.polygon([(x + 4, y + s), (x + 8, y + s // 2 + 2), (x + 7, y + 6), (x + s - 3, y + s)], fill=(248, 173, 64))


def art_mali_doc(g, b, rgb):
    g.rectangle((0, 0, b[0], b[1]), fill=(235, 181, 87))
    g.rectangle((55, 15, 201, 212), fill=(253, 246, 220), outline=(146, 100, 58), width=2)
    g.rectangle((72, 33, 184, 42), fill=(48, 104, 71))
    for y in range(58, 163, 17):
        g.ellipse((71, y + 3, 78, y + 10), fill=(178, 70, 48))
        g.line((86, y + 6, 181, y + 6), fill=(145, 134, 106), width=2)
    g.rectangle((72, 177, 163, 194), fill=(48, 104, 71))
    g.text((80, 178), "349 NAMES", font=font(SANS_BOLD, 10), fill=WHITE)


def art_plot_court(g, b, rgb):
    g.rectangle((0, 0, b[0], b[1]), fill=(211, 224, 218))
    g.polygon([(31, 99), (128, 32), (225, 99)], fill=(111, 141, 132))
    g.rectangle((43, 98, 213, 186), fill=(242, 237, 212))
    for x in (66, 101, 136, 171, 196):
        g.rectangle((x, 113, x + 9, 184), fill=(162, 177, 154))
    g.polygon([(33, 183), (223, 183), (205, 205), (51, 205)], fill=(127, 109, 84))
    g.ellipse((116, 58, 140, 82), fill=(247, 211, 85), outline=(64, 66, 57), width=2)
    g.line((119, 62, 137, 78), fill=(59, 65, 61), width=2)


def art_chess_board(g, b, rgb):
    g.rectangle((0, 0, b[0], b[1]), fill=(236, 226, 199))
    g.rectangle((0, 0, b[0], 42), fill=(187, 71, 56))
    for row in range(5):
        for col in range(8):
            if (row + col) % 2 == 0:
                g.rectangle((col * 32, 92 + row * 27, col * 32 + 31, 92 + row * 27 + 26), fill=(60, 76, 72))
    g.rectangle((0, 227, b[0], b[1]), fill=(244, 230, 195))
    for cx, top, width in ((91, 112, 33), (151, 86, 44)):
        g.rectangle((cx - width // 2, 165, cx + width // 2, 184), fill=(246, 238, 213))
        g.rectangle((cx - width // 2 + 3, top + 18, cx + width // 2 - 3, 164), fill=(248, 242, 221))
        g.polygon([(cx - width // 2 + 3, top + 19), (cx, top), (cx + width // 2 - 3, top + 19)], fill=(248, 242, 221))
        g.ellipse((cx - 7, top - 6, cx + 7, top + 5), fill=(248, 242, 221))


def art_black_friday(g, b, rgb):
    g.rectangle((0, 0, b[0], b[1]), fill=(203, 64, 50))
    g.rectangle((0, 0, b[0], 30), fill=(159, 42, 37))
    g.rectangle((0, 187, b[0], b[1]), fill=(244, 222, 178))
    g.polygon([(31, 112), (187, 112), (214, 137), (187, 162), (31, 162), (12, 137)],
              fill=(250, 236, 190))
    g.ellipse((31, 127, 50, 146), fill=WHITE, outline=(171, 58, 45), width=2)
    g.text((66, 122), "%", font=font(SERIF_BLACK, 32), fill=(203, 64, 50))
    g.rectangle((66, 170, 96, 213), fill=(246, 239, 211))
    g.ellipse((73, 156, 89, 172), fill=(96, 60, 44))
    g.rectangle((70, 180, 92, 204), fill=(47, 93, 120))
    g.rectangle((105, 170, 132, 215), fill=(251, 245, 224))
    g.rectangle((139, 177, 174, 214), fill=(52, 55, 54))


ART = {
    "kuwait": art_kuwait,
    "storm": art_storm,
    "gaza": art_gaza,
    "kyiv": art_kyiv,
    "tanker": art_tanker,
    "migration": art_migration,
    "court": art_court,
    "vigil": art_vigil,
    "tube": art_tube,
    "mali": art_mali,
    "berlin": art_berlin,
    "chess": art_chess,
    "shopping": art_shopping,
    "kyiv_grid": art_kyiv_grid,
    "gaza_flat": art_gaza_flat,
    "tanker_big": art_tanker_big,
    "migration_chart": art_migration_chart,
    "fire_tower": art_fire_tower,
    "mali_doc": art_mali_doc,
    "plot_court": art_plot_court,
    "chess_board": art_chess_board,
    "black_friday": art_black_friday,
}


def render_art(scene, rgb, width, height, band=None):
    art = Image.new("RGB", (256, 256), WHITE)
    g = ImageDraw.Draw(art)
    ART[scene](g, (256, 256), rgb)
    wash = ImageDraw.Draw(art, "RGBA")
    wash.polygon([(0, 0), (256, 0), (256, 44), (0, 72)], fill=(255, 249, 233, 38))
    wash.rectangle((0, 246, 256, 256), fill=(255, 249, 233, 22))
    if band is not None:
        art = art.crop((0, band[0], 256, band[1]))
    if (width, height) != (256, 256):
        art = art.resize((width, height), Image.Resampling.LANCZOS)
    return art


def draw_hero_art(img, x, y, w, h, scene, rgb):
    img.paste(render_art(scene, rgb, w, h), (x, y))
    d = ImageDraw.Draw(img)
    label = {"kuwait": "DRONE STRIKE", "storm": "800,000 HOMES", "gaza_flat": "10 KILLED"}[scene]
    if scene == "kuwait":
        art_label(d, x + 9, y + 74, label, RED, WHITE, size=10, pad=7, height=21)
    elif scene == "storm":
        art_label(d, x + 9, y + 75, label, (18, 43, 77), WHITE, size=10, pad=7, height=21)
    else:
        art_label(d, x + w - 11 - round(d.textlength(label, font=font(SANS_BOLD, 10))) - 14,
                  y + 74, label, (151, 66, 42), WHITE, size=10, pad=7, height=21)


def draw_grid_art(img, x, y, w, h, scene, rgb):
    band = (60, 125) if scene == "shopping" else None
    img.paste(render_art(scene, rgb, w, h, band=band), (x, y))
    d = ImageDraw.Draw(img)
    labels = {
        "kyiv_grid": ("GRID STRIKES", 9), "tanker_big": ("7,000 TONNES", 8),
        "migration_chart": ("LOWEST SINCE 1997", 7), "court": ("RAPE TRIAL", 9),
        "fire_tower": ("168 VICTIMS", 9), "tube": ("8 DAYS", 9),
        "mali_doc": ("349", 12), "plot_court": ("PLOT", 9),
        "chess_board": ("60 MOVES", 9), "black_friday": ("BLACK FRIDAY", 9),
    }
    label, size = labels[scene]
    tw = round(d.textlength(label, font=font(SANS_BOLD, size)))
    lx = x + w - 8 - tw - 14
    art_label(d, lx, y + 20, label, RED if scene in ("black_friday", "tanker_big") else NAVY_DEEP,
              WHITE, size=size, pad=7, height=18)


def hero_badge(draw, x, y, number):
    draw.ellipse((x, y, x + 46, y + 46), fill=RED_BRIGHT, outline=WHITE, width=4)
    ft = font(SANS_BOLD, 22)
    tw = draw.textlength(str(number), font=ft)
    draw.text((x + 23 - tw / 2, y + 8), str(number), font=ft, fill=WHITE)


def draw_hero_page(img, d, item, x, y, w, art_h, total_h):
    rgb = region_color(item["region"])
    draw_hero_art(img, x, y, w, art_h, item["art"], rgb)
    hero_badge(d, x + 11, y + 11, item["no"])
    if item["art"] == "kuwait":
        d.text((x + w - 42, y + 14), "AP", font=font(SANS_BOLD, 7), fill=(49, 55, 58))
    text_y = y + art_h
    d.rectangle((x, text_y, x + w, text_y + 3), fill=rgb)
    d.rectangle((x, text_y + 3, x + w, text_y + 5), fill=WHITE)
    pad = 10
    d.text((x + pad, text_y + 8), item["kicker"], font=font(SANS_COND, 7.5), fill=shade(rgb, 0.24))
    d.line((x, text_y + 20, x + w, text_y + 20), fill=RULE, width=1)
    headline_size = 17
    source_y = y + total_h - 15
    bottom = source_y - 18
    while headline_size > 13:
        lines = wrap(d, item["headline"], SERIF_BLACK, headline_size, w - 2 * pad)
        deck_y = text_y + 22 + len(lines) * (headline_size + 1) + 2
        deck_lines = wrap(d, item["deck"], SANS_COND, 10, w - 2 * pad, 2)
        why_lines = wrap(d, item["why"], SANS_COND, 9.5, w - 2 * pad, 1)
        final = deck_y + len(deck_lines) * 11.5 + 3 + len(why_lines) * 11
        if len(lines) <= 2 and final <= bottom:
            break
        headline_size -= 1
    paragraph(d, lines, (x + pad, text_y + 22), SERIF_BLACK, headline_size, INK, headline_size + 1)
    paragraph(d, deck_lines, (x + pad, deck_y), SANS_COND, 10, (58, 53, 46), 11.5)
    why_y = deck_y + len(deck_lines) * 11.5 + 3
    paragraph(d, why_lines, (x + pad, why_y), SANS_COND, 10, RED, 11)
    d.line((x + pad, source_y - 1, x + w - pad, source_y - 1), fill=RULE, width=1)
    d.text((x + pad, source_y + 2), item["source"], font=font(SANS_COND, 8.5), fill=MUTED)
    status_pill(d, x, source_y - 4, item["status"], size=8, height=16, pad=8, right=x + w - pad)


def draw_grid_card(d, item, number, x, y, w, art_h, total_h):
    rgb = region_color(item["region"])
    d.rectangle((x, y, x + w, y + total_h), fill=WHITE, outline=RULE, width=1)
    draw_grid_art(d._image, x, y, w, art_h, item["art"], rgb)
    d.rectangle((x, y, x + w, y + art_h), outline=NAVY, width=1)
    d.ellipse((x + 5, y + 5, x + 20, y + 20), fill=rgb, outline=WHITE, width=2)
    d.text((x + 12.5, y + 6.5), str(number), font=font(SANS_BOLD, 8), fill=WHITE, anchor="ma")
    d.rectangle((x, y + art_h, x + w, y + art_h + 3), fill=rgb)
    ty = y + art_h + 4
    d.text((x + 6, ty), item["kicker"].split("·")[0].strip(), font=font(SANS_COND, 7.5),
           fill=shade(rgb, 0.24))
    status_pill(d, x, ty - 1, item["status"], size=7, height=14, pad=6, right=x + w - 5)
    ty += 11
    lines = wrap(d, item["headline"], SERIF_BOLD, 12, w - 12, 2)
    if len(lines) > 2:
        lines = wrap(d, item["headline"], SERIF_BOLD, 11, w - 12, 2)
    paragraph(d, lines, (x + 6, ty), SERIF_BOLD, 12 if len(lines) <= 2 else 11, INK, 12)
    ty += len(lines) * 12 + 1
    deck_size = 9.5
    deck_lines = wrap(d, item["deck"], SANS_COND, deck_size, w - 12, 2)
    while (len(deck_lines) * 10 > y + total_h - 20 - ty) and deck_size > 7.5:
        deck_size -= 0.5
        deck_lines = wrap(d, item["deck"], SANS_COND, deck_size, w - 12, 2)
    paragraph(d, deck_lines, (x + 6, ty), SANS_COND, deck_size, (70, 63, 54), 10)
    source_y = y + total_h - 8
    d.line((x + 6, source_y - 3, x + w - 6, source_y - 3), fill=RULE, width=1)
    d.text((x + 6, source_y), item["source"], font=font(SANS_COND, 6.5), fill=MUTED)
def draw_masthead(d, data):
    d.rectangle((0, 0, W, 24), fill=NAVY_DEEP)
    d.text((20, 8), "THE WORLD IN ONE DAY", font=font(SANS_BOLD, 8), fill=WHITE)
    d.text((805, 8), "THE GLOBAL PICTURE", font=font(SANS_BOLD, 8), fill=WHITE)
    d.rectangle((20, 31, 65, 35), fill=RED_BRIGHT)
    d.text((74, 27), "ONE PAGE  ·  ONE DAY  ·  EVERY STORY THAT MATTERED", font=font(SANS_BOLD, 7), fill=MUTED)
    d.text((950, 27), "N° 27", font=font(SERIF_BOLD, 11), fill=RED)
    date_ft = font(SERIF_BLACK, 76)
    d.text((20, 46), data["edition"]["date"], font=date_ft, fill=INK)
    d.rectangle((20, 146, 150, 149), fill=RED)
    d.rectangle((155, 146, 1004, 149), fill=NAVY)
    deck_ft = font(SERIF_DECK, 15)
    deck = data["edition"]["deck"]
    tw = d.textlength(deck, font=deck_ft)
    d.text(((W - tw) / 2, 155), deck, font=deck_ft, fill=RED)
    x = 20
    for region, count, color in data["regions"]:
        label = f"{region} {count}"
        pw = pill(d, x, 179, label, color, WHITE, size=8, height=17, pad=9)
        x += pw + 5


def draw_timeline(d, data):
    d.rectangle((0, 209, W, 245), fill=NAVY_DEEP)
    d.text((20, 219), "THE DAY IN UTC", font=font(SANS_BOLD, 8), fill=(122, 196, 214))
    x = 115
    stamp_ft = font(SANS_BOLD, 8)
    label_ft = font(SANS, 8)
    widths = [d.textlength(stamp, font=stamp_ft) + 6 + d.textlength(label, font=label_ft)
              for stamp, label in data["edition"]["timeline"]]
    gap = (W - 30 - x - sum(widths)) / (len(widths) - 1)
    for i, ((stamp, label), width) in enumerate(zip(data["edition"]["timeline"], widths)):
        d.text((x, 219), stamp, font=font(SANS_BOLD, 8), fill=(247, 194, 88))
        d.text((x + 33, 219), label, font=font(SANS, 8), fill=WHITE)
        x += width
        if i < len(widths) - 1:
            d.ellipse((x + gap / 2 - 2, 222, x + gap / 2 + 2, 226), fill=(122, 196, 214))
            x += gap


def draw_numbers(d, data, x, y, w, h):
    d.rectangle((x, y, x + w, y + h), fill=NAVY_DEEP)
    d.rectangle((x, y + 7, x + w, y + 11), fill=RED_BRIGHT)
    d.text((x + 12, y + 22), "THE DAY IN NUMBERS", font=font(SERIF_BOLD, 20), fill=WHITE)
    d.text((x + 12, y + 45), "SIX FIGURES FROM THE FRIDAY FILE", font=font(SANS_BOLD, 6.5), fill=(153, 193, 210))
    d.line((x + 12, y + 58, x + w - 12, y + 58), fill=(58, 84, 103), width=1)
    row_h = (h - 66) / 6
    for i, (number, label) in enumerate(data["numbers"]):
        yy = y + 65 + i * row_h
        size = 20
        while size > 17 and d.textlength(number, font=font(SANS_BOLD, size)) > w - 28:
            size -= 1
        d.text((x + 12, yy - 1), number, font=font(SANS_BOLD, size), fill=(248, 195, 86))
        label_lines = wrap(d, label, SANS, 8, w - 28, 2)
        paragraph(d, label_lines, (x + 12, yy + 18), SANS, 8, WHITE, 10.5)
        if i < 5:
            rule_y = yy + 31
            d.line((x + 12, rule_y, x + w - 12, rule_y), fill=(47, 72, 91), width=1)


def draw_map_polygon(d, points, base):
    d.polygon(points, fill=base, outline=shade(base, 0.2))
    left = min(p[0] for p in points)
    top = min(p[1] for p in points)
    right = max(p[0] for p in points)
    bottom = max(p[1] for p in points)
    for offset in range(16, int(right - left), 16):
        d.line((left + offset, top, left + offset - 16, bottom), fill=shade(base, 0.09), width=1)
def draw_map(d, data, x=642, y=799, w=362, h=137):
    d.rounded_rectangle((x, y, x + w, y + h), radius=3, fill=(250, 244, 231), outline=NAVY, width=2)
    d.text((x + 9, y + 4), "WHERE IT HAPPENED", font=font(SERIF_BOLD, 14), fill=NAVY)
    d.text((x + w - 8, y + 5), "NUMBERED PINS", font=font(SANS_BOLD, 6), fill=MUTED, anchor="ra")
    mx, my, mw, mh = x + 7, y + 19, w - 14, h - 24
    d.rectangle((mx, my, mx + mw, my + mh), fill=tint((33, 107, 157), 0.62))
    for px in range(mx + 12, mx + mw - 8, 28):
        d.arc((px, my + 30, px + 19, my + 38), 190, 350, fill=tint((33, 107, 157), 0.78), width=1)
    d.polygon([(mx, my + 28), (mx + 35, my + 12), (mx + 74, my + 17), (mx + 56, my + 40),
               (mx + 68, my + 61), (mx + 34, my + 68), (mx, my + 60)], fill=(191, 166, 109))
    d.polygon([(mx + 35, my + 66), (mx + 58, my + 60), (mx + 72, my + mh), (mx + 40, my + mh)],
              fill=(186, 160, 101))
    d.polygon([(mx + 118, my + 10), (mx + 200, my + 2), (mx + mw, my + 8), (mx + mw, my + 60),
               (mx + 240, my + 92), (mx + 150, my + 90), (mx + 118, my + 55)], fill=(184, 154, 94))
    d.polygon([(mx + mw - 14, my + 60), (mx + mw + 2, my + 54), (mx + mw + 6, my + mh),
               (mx + mw - 4, my + mh)], fill=(176, 145, 82))
    d.polygon([(mx + mw - 17, my + mh - 7), (mx + mw - 5, my + mh - 12), (mx + mw + 7, my + mh - 5),
               (mx + mw - 2, my + mh)], fill=(176, 145, 82))
    # All 13 pins directly on the map (no inset box): Europe cluster 4-7,10,12
    # sits on the right landmass, like #1. Pin centres are >=21px apart.
    pins = {1: (178, 42), 2: (58, 32), 3: (178, 68), 4: (228, 14), 5: (250, 14),
            6: (272, 14), 7: (228, 36), 8: (256, 58), 9: (132, 62), 10: (250, 36),
            11: (58, 56), 12: (272, 36), 13: (212, 78)}
    pin_regions = {item[0]: item[1] for item in data["map_pin_regions"]}
    for number, (px, py) in pins.items():
        cx, cy = mx + px, my + py
        color = region_color(pin_regions[number])
        d.polygon([(cx - 5, cy + 7), (cx + 5, cy + 7), (cx, cy + 14)], fill=color)
        d.ellipse((cx - 9, cy - 9, cx + 9, cy + 9), fill=color, outline=WHITE, width=2)
        d.text((cx, cy - 4.5), str(number), font=font(SANS_BOLD, 8), fill=WHITE, anchor="ma")
    d.text((mx + 125, my + 38), "KUWAIT", font=font(SANS_BOLD, 8), fill=NAVY,
           stroke_width=2, stroke_fill=WHITE)
    d.text((mx + 192, my + 64), "GAZA", font=font(SANS_BOLD, 8), fill=NAVY,
           stroke_width=2, stroke_fill=WHITE)
    d.text((mx + 170, my + 10), "EUROPE", font=font(SANS_BOLD, 8), fill=(55, 98, 116))
    d.text((mx + 225, my + 110), "ASIA", font=font(SANS_BOLD, 8), fill=(55, 98, 116))
    d.text((mx + 78, my + 55), "AFRICA", font=font(SANS_BOLD, 8), fill=(55, 98, 116))
    d.text((mx + 140, my + 115), "OCEANIA", font=font(SANS_BOLD, 8), fill=(55, 98, 116))
    d.text((mx + 95, my + 95), "ATLANTIC", font=font(SANS_BOLD, 8), fill=(55, 98, 116))
    d.ellipse((mx + mw - 24, my + mh - 24, mx + mw - 8, my + mh - 8), fill=(251, 239, 219))
    d.text((mx + mw - 16, my + mh - 21), "N", font=font(SANS_BOLD, 9), fill=NAVY, anchor="ma")
    d.text((x + 9, y + h - 9), "Pin size not to scale", font=font(SANS, 5.5), fill=MUTED)


def tail_region(kicker):
    city = kicker.split("·")[0].strip()
    return {
        "BRUSSELS": "EUROPE", "PARIS": "EUROPE", "HELSINKI": "EUROPE", "LONDON": "EUROPE",
        "GENEVA": "EUROPE", "DHAKA": "ASIA", "KATHMANDU": "ASIA", "JAKARTA": "ASIA",
        "NEW DELHI": "ASIA", "WASHINGTON": "AMERICAS", "ATLANTA": "AMERICAS",
        "NEW YORK": "AMERICAS", "WELLINGTON": "OCEANIA", "CHRISTCHURCH": "OCEANIA",
        "MOGADISHU": "AFRICA", "JUBA": "AFRICA", "BAMAKO": "AFRICA", "TEHRAN": "MIDDLE EAST",
    }.get(city, "WORLD")


def draw_tail(d, data, x, y, w=674, h=160):
    d.text((x, y), "ALSO ON FRIDAY 27 NOVEMBER — 23 MORE STORIES, BY REGION",
           font=font(SERIF_BOLD, 16), fill=INK)
    d.rectangle((x, y + 20, x + w, y + 22), fill=NAVY)
    rows = [(n, k, h, r) for n, (k, h, r) in enumerate(data["tail"], start=14)]
    region_order = [region for region, _count, _color in data["regions"]]
    grouped = []
    for region in region_order:
        grouped.extend(row for row in rows if row[3] == region)
    blocks = []
    for row in grouped:
        if not blocks or blocks[-1][0] != row[3]:
            blocks.append([row[3], []])
        blocks[-1][1].append(row)
    grouped_rows = [row for block in blocks for row in block[1]]
    columns = [grouped_rows[:9], grouped_rows[9:18], grouped_rows[18:]]
    widths = [222, 222, 214]
    for ci, column in enumerate(columns):
        cx = x + sum(widths[:ci]) + ci * 8
        col_w = widths[ci]
        region = column[0][3]
        cy = y + 24
        d.rectangle((cx, cy, cx + 4, cy + 8), fill=region_color(region))
        previous_region = None
        for number, kicker, headline, row_region in column:
            color = region_color(row_region)
            if previous_region is not None and row_region != previous_region:
                d.rectangle((cx, cy, cx + col_w - 5, cy), fill=color)
            previous_region = row_region
            kicker_ft = font(SANS_COND, 5.8)
            number_ft = font(SANS_COND, 10)
            head_size = 7.2
            badge_text = str(number)
            badge_w = round(d.textlength(badge_text, font=number_ft)) + 8
            d.rounded_rectangle((cx + 6, cy, cx + 6 + badge_w, cy + 13), radius=2, fill=color)
            d.text((cx + 10, cy + 1), badge_text, font=number_ft, fill=WHITE, anchor="ma")
            kx = cx + 6 + badge_w + 3
            city = kicker.split("·")[0].strip()
            d.text((kx, cy + 4), city, font=kicker_ft, fill=color)
            head_x = kx + round(d.textlength(city, font=kicker_ft)) + 4
            head_y = cy + 3
            label = headline
            room = cx + col_w - 5 - head_x
            while head_size > 5.8 and d.textlength(label, font=font(SANS_COND, head_size)) > room:
                head_size -= 0.2
            d.text((head_x, head_y), label, font=font(SANS_COND, head_size), fill=INK)
            cy += 15


def draw_date_check(d, data, x, y, w, h):
    d.rectangle((x, y, x + w, y + h), fill=(252, 246, 234), outline=RED, width=3)
    d.rectangle((x, y, x + 82, y + h), fill=(252, 236, 225))
    d.line((x + 82, y, x + 82, y + h), fill=RED, width=2)
    d.text((x + 7, y + 3), "DATE", font=font(SERIF_BLACK, 13), fill=RED)
    d.text((x + 7, y + 16), "CHECK", font=font(SERIF_BLACK, 13), fill=RED)
    d.text((x + 90, y + 3), "Every story on this page happened on Friday 27 November 2026.",
           font=font(SERIF_BOLD, 8.5), fill=INK)
    intro = "Left out, from an earlier day:  "
    intro_ft = font(SANS_BOLD, 7)
    d.text((x + 90, y + 15), intro, font=intro_ft, fill=RED)
    body = "  ·  ".join(data["left_out"])
    body_ft = font(SANS, 7)
    body_w = (x + w - 10) - (x + 90 + d.textlength(intro, font=intro_ft))
    lines = wrap(d, body, SANS, 7, body_w, 2)
    paragraph(d, lines, (x + 90 + d.textlength(intro, font=intro_ft), y + 15), SANS, 7,
              (91, 63, 56), 10)
    d.text((x + w - 10, y + 3), "Sources: " + data["sources"], font=font(SANS, 6),
           fill=MUTED, anchor="ra")

def draw_footer(d, data):
    d.rectangle((0, 982, W, 1009), fill=NAVY_DEEP)
    x = 20
    d.text((x, 985), "HOW SURE:  ", font=font(SANS_BOLD, 7.5), fill=WHITE)
    x += d.textlength("HOW SURE:  ", font=font(SANS_BOLD, 8))
    for label, desc in (("OFFICIAL", "an authority's own word or count"),
                        ("REPORTED", "carried by named outlets"),
                        ("ON RECORD", "a named person said it"),
                        ("CLAIM", "one side's word, unverified")):
        d.text((x, 985), label, font=font(SANS_BOLD, 7.5), fill=PILL[label])
        x += d.textlength(label, font=font(SANS_BOLD, 7.5)) + 3
        d.text((x, 985), desc, font=font(SANS, 7.5), fill=WHITE)
        x += d.textlength(desc, font=font(SANS, 7.5)) + 7
        if label != "CLAIM":
            d.text((x - 3, 984), "·", font=font(SANS_BOLD, 7.5), fill=(140, 169, 188))
            x += 5
    d.rectangle((0, 1008, W, 1009), fill=RED)
    d.text((20, 1009), "FRIDAY 27 NOVEMBER 2026  ·  36 STORIES  ·  9 REGIONS  ·  28 FIELDS",
           font=font(SANS_BOLD, 6.5), fill=NAVY)
    d.text((1004, 1009), "All 36 stories: Fri 27 Nov 2026, UTC. Drawn scenes, not photos.",
           font=font(SANS, 6.5), fill=MUTED, anchor="ra")
    d.text((512, 1013), "ONE PAGE  ·  ONE DAY  ·  EVERY STORY THAT MATTERED", font=font(SANS, 7.5), fill=MUTED, anchor="ma")


def render():
    data = load_data()
    img = Image.new("RGB", (W, H), PAGE)
    d = ImageDraw.Draw(img)
    draw_masthead(d, data)
    draw_timeline(d, data)

    hero_y = 251
    hero_gap = 11
    hero_w = 208
    art_h = 124
    hero_h = 282
    for index, hero in enumerate(data["heroes"]):
        x = 20 + index * (hero_w + hero_gap)
        draw_hero_page(img, d, hero, x, hero_y, hero_w, art_h, hero_h)
        d.rectangle((x, hero_y, x + hero_w, hero_y + hero_h), outline=NAVY, width=1)
        d.rectangle((x, hero_y, x + hero_w, hero_y + 4), fill=region_color(hero["region"]))
    nx = 20 + 3 * (hero_w + hero_gap)
    draw_numbers(d, data, nx, hero_y, W - 20 - nx, hero_h)

    grid_y = 542
    grid_gap = 8
    grid_w = 190
    grid_h = 117
    row_stride = 121
    for i, item in enumerate(data["grid"]):
        col, row = i % 5, i // 5
        x = 20 + col * (grid_w + grid_gap)
        y = grid_y + row * row_stride
        draw_grid_card(d, item, i + 4, x, y, grid_w, 48, grid_h)

    tail_y = 786
    draw_tail(d, data, 20, tail_y, 674, 160)
    draw_map(d, data, 710, 786, 294, 160)
    draw_date_check(d, data, 20, 950, 984, 30)
    draw_footer(d, data)
    img.save(OUT_PATH, format="PNG", optimize=False, compress_level=6)


if __name__ == "__main__":
    render()
