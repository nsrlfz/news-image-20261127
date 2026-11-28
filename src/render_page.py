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
        "UKRAINE": "EUROPE",
        "SPAIN": "EUROPE",
        "UK": "EUROPE",
        "FRANCE": "EUROPE",
        "GERMANY": "EUROPE",
        "SWITZERLAND": "EUROPE",
        "HONG KONG": "ASIA",
        "US": "AMERICAS",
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


def draw_grid_art(img, x, y, w, h, scene, rgb):
    band = (60, 125) if scene == "shopping" else None
    img.paste(render_art(scene, rgb, w, h, band=band), (x, y))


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
    d.text((x + pad, text_y + 8), item["kicker"], font=font(SANS_BOLD, 7), fill=shade(rgb, 0.24))
    d.line((x, text_y + 20, x + w, text_y + 20), fill=RULE, width=1)
    headline_size = 21
    lines = wrap(d, item["headline"], SERIF_BLACK, headline_size, w - 2 * pad)
    while len(lines) > 3:
        headline_size -= 1
        lines = wrap(d, item["headline"], SERIF_BLACK, headline_size, w - 2 * pad)
    paragraph(d, lines, (x + pad, text_y + 22), SERIF_BLACK, headline_size, INK, 22)
    deck_y = text_y + 22 + len(lines) * 26 + 5
    deck_lines = wrap(d, item["deck"], SANS, 10, w - 2 * pad, 3)
    paragraph(d, deck_lines, (x + pad, deck_y), SANS, 10, (58, 53, 46), 13)
    source_y = y + total_h - 16
    d.line((x, source_y - 6, x + w, source_y - 6), fill=RULE, width=1)
    d.text((x + pad, source_y), item["source"], font=font(SANS, 8), fill=MUTED)
    pw = d.textlength(item["status"], font=font(SANS_BOLD, 7)) + 14
    pill(d, x + w - pad - pw, source_y - 4, item["status"], rgb, WHITE, size=8, height=15, pad=7)
def draw_masthead(d, data):
    d.rectangle((0, 0, W, 24), fill=NAVY_DEEP)
    d.text((20, 8), "THE WORLD IN ONE DAY", font=font(SANS_BOLD, 8), fill=WHITE)
    d.text((805, 8), "THE GLOBAL PICTURE", font=font(SANS_BOLD, 8), fill=WHITE)
    d.rectangle((20, 31, 65, 35), fill=RED_BRIGHT)
    d.text((74, 27), "ONE PAGE  ·  ONE DAY  ·  EVERY STORY THAT MATTERED", font=font(SANS_BOLD, 7), fill=MUTED)
    d.text((950, 27), "N° 27", font=font(SERIF_BOLD, 11), fill=RED)
    date_ft = font(SERIF_BLACK, 84)
    d.text((20, 39), data["edition"]["date"], font=date_ft, fill=INK)
    d.rectangle((20, 141, 150, 144), fill=RED)
    d.rectangle((155, 141, 1004, 144), fill=NAVY)
    deck_ft = font(SERIF_DECK, 15)
    deck = data["edition"]["deck"]
    tw = d.textlength(deck, font=deck_ft)
    d.text(((W - tw) / 2, 151), deck, font=deck_ft, fill=RED)
    x = 20
    for region, count, color in data["regions"]:
        label = f"{region} {count}"
        pw = pill(d, x, 179, label, color, WHITE, size=8, height=17, pad=9)
        x += pw + 5


def draw_timeline(d, data):
    d.rectangle((0, 209, W, 245), fill=NAVY_DEEP)
    d.text((20, 219), "THE DAY IN UTC", font=font(SANS_BOLD, 8), fill=(122, 196, 214))
    x = 115
    for i, (stamp, label) in enumerate(data["edition"]["timeline"]):
        d.text((x, 219), stamp, font=font(SANS_BOLD, 8), fill=(247, 194, 88))
        d.text((x + 33, 219), label, font=font(SANS, 8), fill=WHITE)
        x += 33 + d.textlength(label, font=font(SANS, 8)) + 25
        if i < 3:
            d.ellipse((x - 15, 222, x - 11, 226), fill=(122, 196, 214))


def draw_numbers(d, data, x, y, w, h):
    d.rectangle((x, y, x + w, y + h), fill=NAVY_DEEP)
    d.rectangle((x, y + 7, x + w, y + 11), fill=RED_BRIGHT)
    d.text((x + 12, y + 22), "THE DAY IN NUMBERS", font=font(SERIF_BOLD, 20), fill=WHITE)
    d.text((x + 12, y + 44), "SIX FIGURES FROM THE FRIDAY FILE", font=font(SANS_BOLD, 6), fill=(153, 193, 210))
    d.line((x + 12, y + 55, x + w - 12, y + 55), fill=(58, 84, 103), width=1)
    row_h = (h - 71) / 6
    for i, (number, label) in enumerate(data["numbers"]):
        yy = y + 69 + i * row_h
        size = 27
        while size > 19 and d.textlength(number, font=font(SANS_BOLD, size)) > w - 28:
            size -= 1
        d.text((x + 12, yy - 1), number, font=font(SANS_BOLD, size), fill=(248, 195, 86))
        label_lines = wrap(d, label, SANS, 8, w - 28, 2)
        paragraph(d, label_lines, (x + 12, yy + size), SANS, 8, WHITE, 11)
        if i < 5:
            d.line((x + 12, yy + row_h - 1, x + w - 12, yy + row_h - 1), fill=(47, 72, 91), width=1)


def draw_map_polygon(d, points, base):
    d.polygon(points, fill=base, outline=shade(base, 0.2))
    left = min(p[0] for p in points)
    top = min(p[1] for p in points)
    right = max(p[0] for p in points)
    bottom = max(p[1] for p in points)
    for offset in range(16, int(right - left), 16):
        d.line((left + offset, top, left + offset - 16, bottom), fill=shade(base, 0.09), width=1)
def draw_map(d, data, x=20, y=710, w=478, h=170):
    d.rounded_rectangle((x, y, x + w, y + h), radius=3, fill=(250, 244, 231), outline=NAVY, width=2)
    d.text((x + 12, y + 10), "WHERE IT HAPPENED", font=font(SERIF_BOLD, 18), fill=NAVY)
    d.text((x + w - 12, y + 14), "NUMBERED PINS", font=font(SANS_BOLD, 6), fill=MUTED, anchor="ra")
    mx, my, mw, mh = x + 10, y + 31, w - 20, 105
    water = tint((33, 107, 157), 0.55)
    d.rectangle((mx, my, mx + mw, my + mh), fill=water)
    for px in range(mx + 17, mx + mw, 38):
        d.arc((px, my + 65, px + 22, my + 77), 190, 350, fill=tint((33, 107, 157), 0.72), width=1)
    d.polygon([(mx, my + 44), (mx + 22, my + 40), (mx + 43, my + 52), (mx + 26, my + 63),
               (mx, my + 61)], fill=(137, 160, 164))
    d.polygon([(mx + 20, my + 84), (mx + 29, my + 76), (mx + 45, my + 81), (mx + 34, my + 94),
               (mx + 15, my + 97)], fill=(137, 160, 164))
    na_points = [(mx + 2, my + 8), (mx + 42, my + 3), (mx + 76, my + 7), (mx + 92, my + 17),
                 (mx + 73, my + 29), (mx + 86, my + 39), (mx + 60, my + 49), (mx + 65, my + 58),
                 (mx + 45, my + 62), (mx + 36, my + 53), (mx + 17, my + 41), (mx + 23, my + 30),
                 (mx + 8, my + 23)]
    draw_map_polygon(d, na_points, (194, 158, 92))
    sa_points = [(mx + 81, my + 63), (mx + 116, my + 60), (mx + 133, my + 73), (mx + 121, my + 92),
                 (mx + 104, my + 104), (mx + 91, my + 96), (mx + 86, my + 79)]
    draw_map_polygon(d, sa_points, (181, 144, 80))
    eu_points = [(mx + 178, my + 17), (mx + 201, my + 15), (mx + 221, my + 21), (mx + 211, my + 30),
                 (mx + 188, my + 28), (mx + 177, my + 23)]
    draw_map_polygon(d, eu_points, (205, 166, 97))
    af_points = [(mx + 170, my + 33), (mx + 215, my + 31), (mx + 238, my + 42), (mx + 231, my + 68),
                 (mx + 210, my + 90), (mx + 186, my + 77), (mx + 175, my + 56)]
    draw_map_polygon(d, af_points, (218, 175, 92))
    me_points = [(mx + 225, my + 37), (mx + 246, my + 35), (mx + 260, my + 44), (mx + 249, my + 49),
                 (mx + 230, my + 46)]
    draw_map_polygon(d, me_points, (201, 147, 71))
    asia_points = [(mx + 223, my + 12), (mx + 274, my + 5), (mx + 328, my + 10), (mx + 385, my + 5),
                   (mx + 447, my + 13), (mx + 458, my + 29), (mx + 415, my + 39), (mx + 351, my + 35),
                   (mx + 312, my + 47), (mx + 296, my + 42), (mx + 269, my + 51), (mx + 250, my + 37),
                   (mx + 230, my + 25)]
    draw_map_polygon(d, asia_points, (185, 154, 93))
    au_points = [(mx + 386, my + 67), (mx + 424, my + 60), (mx + 454, my + 68), (mx + 442, my + 88),
                 (mx + 407, my + 91), (mx + 384, my + 78)]
    draw_map_polygon(d, au_points, (174, 140, 77))
    d.polygon([(mx + 391, my + 59), (mx + 396, my + 56), (mx + 400, my + 61), (mx + 396, my + 64)],
              fill=(180, 147, 82))
    label_positions = {
        "NORTH AMERICA": (52, 87), "ATLANTIC": (139, 88), "EUROPE": (175, 8),
        "AFRICA": (238, 85), "MIDDLE EAST": (342, 71), "ASIA": (300, 6),
        "PACIFIC": (409, 90), "OCEANIA": (409, 99),
    }
    for label, _lx, _ly in data["map_labels"]:
        lx, ly = label_positions[label]
        d.text((mx + lx, my + ly), label, font=font(SANS_BOLD, 6), fill=(55, 98, 116))
    locations = {
        1: (252, 54), 2: (52, 18), 3: (230, 42), 4: (418, 22), 5: (348, 52),
        6: (370, 36), 7: (386, 20), 8: (432, 50), 9: (285, 56), 10: (400, 36),
        11: (72, 44), 12: (352, 22), 13: (322, 60),
    }
    for number, label in data["map_pins"]:
        px, py = locations[number]
        cx, cy = mx + px, my + py
        d.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=RED, outline=WHITE, width=2)
        d.ellipse((cx - 3, cy + 8, cx + 3, cy + 13), fill=RED)
        d.text((cx, cy - 4), str(number), font=font(SANS_BOLD, 8), fill=WHITE, anchor="ma")
        if number == 1:
            d.text((cx, cy + 14), label.upper(), font=font(SANS_BOLD, 6), fill=NAVY,
                   anchor="ma", stroke_width=2, stroke_fill=WHITE)
        elif number == 3:
            d.text((cx + 14, cy - 11), label.upper(), font=font(SANS_BOLD, 6), fill=NAVY,
                   anchor="la", stroke_width=2, stroke_fill=WHITE)
    d.ellipse((mx + mw - 22, my + mh - 22, mx + mw - 22 + 16, my + mh - 22 + 16), fill=(251, 239, 219))
    d.text((mx + mw - 14, my + mh - 19), "N", font=font(SANS_BOLD, 6), fill=NAVY, anchor="ma")
    d.polygon([(mx + mw - 13, my + mh - 16), (mx + mw - 10, my + mh - 10), (mx + mw - 16, my + mh - 10)], fill=RED)
    ix, iy, iw, ih = x + w - 183, y + h - 47, 171, 38
    d.rectangle((ix, iy, ix + iw, iy + ih), fill=(253, 247, 232), outline=RED, width=2)
    d.rectangle((ix, iy, ix + 77, iy + 13), fill=RED)
    d.text((ix + 5, iy + 4), "EUROPE INSET", font=font(SANS_BOLD, 6), fill=WHITE)
    d.rectangle((ix + 5, iy + 16, ix + iw - 5, iy + ih - 4), fill=(202, 228, 235))
    d.polygon([(ix + 8, iy + 22), (ix + 37, iy + 17), (ix + 57, iy + 21), (ix + 44, iy + 33),
               (ix + 15, iy + 32)], fill=(137, 173, 149))
    d.polygon([(ix + 49, iy + 17), (ix + 67, iy + 19), (ix + 61, iy + 33), (ix + 46, iy + 29)],
              fill=(155, 184, 153))
    for number, dx, dy in ((12, 30, 22), (6, 52, 27), (7, 74, 22), (10, 96, 27), (4, 118, 22),
                            (5, 140, 27)):
        d.ellipse((ix + dx - 5, iy + dy - 5, ix + dx + 5, iy + dy + 5), fill=RED, outline=WHITE, width=1)
        d.text((ix + dx, iy + dy - 3), str(number), font=font(SANS_BOLD, 5), fill=WHITE, anchor="ma")
    d.text((x + 11, y + h - 23), "Pin size not to scale", font=font(SANS, 5), fill=MUTED)
    d.text((x + 11, y + h - 15), "Letter and number codes refer to story number.", font=font(SANS, 5), fill=MUTED)


def tail_region(kicker):
    city = kicker.split("·")[0].strip()
    return {
        "BRUSSELS": "EUROPE", "PARIS": "EUROPE", "HELSINKI": "EUROPE", "LONDON": "EUROPE",
        "GENEVA": "EUROPE", "DHAKA": "ASIA", "KATHMANDU": "ASIA", "JAKARTA": "ASIA",
        "NEW DELHI": "ASIA", "WASHINGTON": "AMERICAS", "ATLANTA": "AMERICAS",
        "NEW YORK": "AMERICAS", "WELLINGTON": "OCEANIA", "CHRISTCHURCH": "OCEANIA",
        "MOGADISHU": "AFRICA", "JUBA": "AFRICA", "BAMAKO": "AFRICA", "TEHRAN": "MIDDLE EAST",
    }.get(city, "WORLD")


def draw_tail(d, data, x, y, w=474, h=160):
    d.text((x, y + 1), "ALSO ON FRIDAY 27 NOVEMBER — 23 MORE STORIES", font=font(SERIF_BOLD, 16), fill=INK)
    d.rectangle((x, y + 22, x + w, y + 24), fill=NAVY)
    col_w = 236
    gap = 16
    start_y = y + 29
    prev_bottom = None
    for i, (kicker, headline) in enumerate(data["tail"], start=14):
        col = 0 if i <= 25 else 1
        idx = i - 14 if col == 0 else i - 26
        cx = x + col * (col_w + gap)
        cy = start_y + round(idx * 10.2)
        color = region_color(tail_region(kicker))
        number_ft = font(SANS_COND, 8 if i in (19, 31) else 9)
        kicker_ft = font(SANS_COND, 5 if i in (19, 22, 23, 24, 25) else 6)
        headline_ft = font(SANS_COND, 7 if i in (24, 25) else 8)
        d.text((cx, cy), f"{i:02d}", font=number_ft, fill=color)
        d.text((cx + 19, cy), kicker, font=kicker_ft, fill=color)
        head_x = cx + 19 + round(d.textlength(kicker, font=kicker_ft)) + 4
        room = cx + col_w - head_x - 6
        label = headline
        ellipsis_w = d.textlength("…", font=headline_ft) if d.textlength(label, font=headline_ft) > room else 0
        while room > 10 and d.textlength(label, font=headline_ft) + ellipsis_w > room:
            label = label[:-1]
        if label != headline:
            label = label.rstrip(" ,;") + "…"
        ink_top = min(d.textbbox((cx, cy), f"{i:02d}", font=number_ft)[1],
                      d.textbbox((cx + 19, cy), kicker, font=kicker_ft)[1],
                      d.textbbox((head_x, cy), label, font=headline_ft)[1])
        if prev_bottom is not None and col == 0 and cy + ink_top <= prev_bottom:
            cy = prev_bottom - ink_top + 1
        d.text((head_x, cy), label, font=headline_ft, fill=INK)
        prev_bottom = max(d.textbbox((cx, cy), f"{i:02d}", font=number_ft)[3],
                          d.textbbox((cx + 19, cy), kicker, font=kicker_ft)[3],
                          d.textbbox((head_x, cy), label, font=headline_ft)[3])


def draw_date_check(d, data, x, y, w, h):
    d.rectangle((x, y, x + w, y + h), fill=(252, 246, 234), outline=RED, width=3)
    d.rectangle((x, y, x + 100, y + h), fill=(252, 236, 225))
    d.line((x + 100, y, x + 100, y + h), fill=RED, width=2)
    d.text((x + 12, y + 15), "DATE", font=font(SERIF_BLACK, 19), fill=RED)
    d.text((x + 11, y + 37), "CHECK", font=font(SERIF_BLACK, 19), fill=RED)
    d.text((x + 11, y + 64), "27/11/2026", font=font(SANS_BOLD, 8), fill=NAVY)
    d.text((x + 119, y + 15), "Every story on this page happened on Friday 27 November 2026.",
           font=font(SERIF_BOLD, 13), fill=INK)
    d.text((x + 119, y + 36), "LEFT OUT (other days, deliberately omitted):", font=font(SANS_BOLD, 7), fill=MUTED)
    xx = x + 119
    yy = y + 48
    per_row = 3
    for index, item in enumerate(data["left_out"]):
        if index and index % per_row == 0:
            xx = x + 119
            yy += 16
        item_w = 253
        d.rounded_rectangle((xx, yy, xx + item_w, yy + 13), radius=6, fill=WHITE, outline=RED, width=1)
        d.text((xx + 7, yy + 3), item, font=font(SANS, 7), fill=(91, 63, 56))
        xx += item_w + 5
    d.text((x + 514, y + 13), "Sources: " + data["sources"], font=font(SANS, 7), fill=MUTED)

def draw_footer(d, data):
    d.rectangle((0, 978, W, 1000), fill=NAVY_DEEP)
    d.text((20, 988), "FRIDAY 27 NOVEMBER 2026  ·  36 STORIES  ·  7 REGIONS", font=font(SANS_BOLD, 7), fill=WHITE)
    d.text((1004, 988), "THE WORLD IN ONE DAY", font=font(SANS_BOLD, 7), fill=WHITE, anchor="ra")
    d.rectangle((0, 1001, W, 1002), fill=RED)
    d.text((512, 1009), "ONE PAGE  ·  ONE DAY  ·  EVERY STORY THAT MATTERED", font=font(SANS, 6), fill=MUTED, anchor="ma")


def render():
    data = load_data()
    img = Image.new("RGB", (W, H), PAGE)
    d = ImageDraw.Draw(img)
    draw_masthead(d, data)
    draw_timeline(d, data)

    hero_y = 259
    hero_gap = 11
    hero_w = 208
    art_h = 126
    hero_h = 303
    for index, hero in enumerate(data["heroes"]):
        x = 20 + index * (hero_w + hero_gap)
        draw_hero_page(img, d, hero, x, hero_y, hero_w, art_h, hero_h)
        d.rectangle((x, hero_y, x + hero_w, hero_y + hero_h), outline=NAVY, width=1)
        d.rectangle((x, hero_y, x + hero_w, hero_y + 4), fill=region_color(hero["region"]))
    nx = 20 + 3 * (hero_w + hero_gap)
    draw_numbers(d, data, nx, hero_y, W - 20 - nx, hero_h)

    grid_y = 570
    grid_gap = 11
    grid_w = 191
    grid_h = 76
    row_stride = 80
    for i, item in enumerate(data["grid"]):
        col, row = i % 5, i // 5
        x = 20 + col * (grid_w + grid_gap)
        y = grid_y + row * row_stride
        draw_grid_art(img, x, y, grid_w, 25, item["art"], region_color(item["region"]))
        d.rectangle((x, y, x + grid_w, y + 25), outline=NAVY, width=1)
        d.ellipse((x + 4, y + 4, x + 18, y + 18), fill=RED, outline=WHITE, width=2)
        d.text((x + 11, y + 5.5), str(i + 4), font=font(SANS_BOLD, 8), fill=WHITE, anchor="ma")
        d.rectangle((x, y + 25, x + grid_w, y + 29), fill=region_color(item["region"]))
        ty = y + 32
        d.text((x, ty), item["region"], font=font(SANS_BOLD, 7), fill=region_color(item["region"]))
        ty += 8
        lines = wrap(d, item["headline"], SERIF_BOLD, 12, grid_w - 1, 2)
        paragraph(d, lines, (x, ty), SERIF_BOLD, 12, INK, 13)
        d.line((x, y + grid_h, x + grid_w, y + grid_h), fill=RULE, width=1)

    map_y = 730
    draw_map(d, data, 20, map_y, 462, 152)
    draw_tail(d, data, 494, map_y, 490, 152)
    draw_date_check(d, data, 20, 889, 984, 73)
    draw_footer(d, data)
    img.save(OUT_PATH, format="PNG", optimize=False, compress_level=6)


if __name__ == "__main__":
    render()
