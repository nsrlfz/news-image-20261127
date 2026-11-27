#!/usr/bin/env python3
from __future__ import annotations

import json
import math
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent.parent
S = 2
W = H = 1024

CREAM = "#F8F1E2"
PAPER = "#FFFDF8"
INK = "#17202A"
NAVY = "#15233E"
DEEP = "#101B30"
RED = "#A72C31"
BRIGHT_RED = "#D84242"
MUTED = "#615B51"
RULE = "#9D978B"
PALE_BLUE = "#DCEAF1"

SERIF_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SERIF_ITALIC = "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"
SANS = "/usr/share/fonts/truetype/noto/NotoSans-Condensed.ttf"
SANS_BOLD = "/usr/share/fonts/truetype/noto/NotoSans-CondensedBold.ttf"
SANS_BLACK = "/usr/share/fonts/truetype/noto/NotoSans-CondensedBlack.ttf"


def sx(value: float) -> int:
    return int(round(value * S))


def box(rect: tuple[float, float, float, float]) -> tuple[int, int, int, int]:
    return tuple(sx(v) for v in rect)  # type: ignore[return-value]


@lru_cache(maxsize=None)
def font(path: str, size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, sx(size))


class Page:
    def __init__(self) -> None:
        self.img = Image.new("RGB", (W * S, H * S), CREAM)
        self.d = ImageDraw.Draw(self.img)
        self.text_boxes: list[tuple[tuple[int, int, int, int], str]] = []

    def rect(
        self,
        rect: tuple[float, float, float, float],
        fill: str | None = None,
        outline: str | None = None,
        width: float = 1,
    ) -> None:
        self.d.rectangle(box(rect), fill=fill, outline=outline, width=sx(width))

    def rounded(
        self,
        rect: tuple[float, float, float, float],
        radius: float,
        fill: str | None = None,
        outline: str | None = None,
        width: float = 1,
    ) -> None:
        self.d.rounded_rectangle(
            box(rect), radius=sx(radius), fill=fill, outline=outline, width=sx(width)
        )

    def line(
        self,
        points: list[tuple[float, float]],
        fill: str,
        width: float = 1,
    ) -> None:
        self.d.line([(sx(x), sx(y)) for x, y in points], fill=fill, width=sx(width))

    def polygon(
        self,
        points: list[tuple[float, float]],
        fill: str | None = None,
        outline: str | None = None,
        width: float = 1,
    ) -> None:
        self.d.polygon(
            [(sx(x), sx(y)) for x, y in points],
            fill=fill,
            outline=outline,
            width=sx(width),
        )

    def ellipse(
        self,
        rect: tuple[float, float, float, float],
        fill: str | None = None,
        outline: str | None = None,
        width: float = 1,
    ) -> None:
        self.d.ellipse(box(rect), fill=fill, outline=outline, width=sx(width))

    def text(
        self,
        pos: tuple[float, float],
        text: str,
        f: ImageFont.FreeTypeFont,
        fill: str,
        anchor: str | None = None,
    ) -> None:
        self.d.text((sx(pos[0]), sx(pos[1])), text, font=f, fill=fill, anchor=anchor)

    def register(self, rect: tuple[float, float, float, float], label: str) -> None:
        r = box(rect)
        for other, other_label in self.text_boxes:
            if r[0] < other[2] and r[2] > other[0] and r[1] < other[3] and r[3] > other[1]:
                raise AssertionError(f"text collision: {label!r} with {other_label!r}: {r} / {other}")
        self.text_boxes.append((r, label))

    def wrap(self, text: str, f: ImageFont.FreeTypeFont, max_width: float) -> list[str]:
        words = text.split()
        lines: list[str] = []
        current = ""
        for word in words:
            trial = f"{current} {word}".strip()
            if not current or self.d.textlength(trial, font=f) <= sx(max_width):
                current = trial
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines

    def fit(
        self,
        text: str,
        max_width: float,
        start: float,
        minimum: float,
        max_lines: int,
        font_path: str = SANS,
    ) -> tuple[float, ImageFont.FreeTypeFont, list[str]]:
        size = start
        while size >= minimum:
            f = font(font_path, size)
            lines = self.wrap(text, f, max_width)
            if len(lines) <= max_lines and all(
                self.d.textlength(line, font=f) <= sx(max_width) for line in lines
            ):
                return size, f, lines
            size -= 0.4
        f = font(font_path, minimum)
        return minimum, f, self.wrap(text, f, max_width)

    def single(
        self,
        text: str,
        max_width: float,
        start: float,
        minimum: float,
        font_path: str = SANS,
    ) -> tuple[float, ImageFont.FreeTypeFont]:
        size = start
        while size >= minimum:
            f = font(font_path, size)
            if self.d.textlength(text, font=f) <= sx(max_width):
                return size, f
            size -= 0.3
        return minimum, font(font_path, minimum)

    def paragraph(
        self,
        rect: tuple[float, float, float, float],
        text: str,
        *,
        start: float,
        minimum: float,
        max_lines: int,
        font_path: str = SERIF,
        color: str = INK,
        line_gap: float = 1.08,
        label: str = "paragraph",
        align: str = "left",
    ) -> float:
        x1, y1, x2, y2 = rect
        max_width = x2 - x1
        max_height = y2 - y1
        size, f, lines = self.fit(text, max_width, start, minimum, max_lines, font_path)
        line_height = size * line_gap
        total_height = line_height * len(lines)
        while total_height > max_height and size > minimum:
            size -= 0.3
            f = font(font_path, size)
            lines = self.wrap(text, f, max_width)
            line_height = size * line_gap
            total_height = line_height * len(lines)
        if total_height > max_height:
            raise AssertionError(f"paragraph overflow in {label}: {total_height:.1f} > {max_height}")
        self.register((x1, y1, x2, min(y2, y1 + total_height)), label)
        for index, line in enumerate(lines):
            y = y1 + index * line_height
            if align == "center":
                self.text(((x1 + x2) / 2, y), line, f, color, anchor="mt")
            else:
                self.text((x1, y), line, f, color)
        return y1 + total_height

    def save(self, path: Path) -> None:
        self.img.resize((W, H), Image.Resampling.LANCZOS).save(
            path, format="PNG", optimize=False, compress_level=9
        )


def art_kuwait(p: Page, r: tuple[float, float, float, float]) -> None:
    x1, y1, x2, y2 = r
    w, h = x2 - x1, y2 - y1
    p.rect(r, "#F09B3E")
    p.rect((x1, y1 + h * 0.46, x2, y1 + h * 0.72), "#F7C161")
    p.rect((x1, y1 + h * 0.72, x2, y2), "#C97935")
    p.ellipse((x1 + w * 0.68, y1 + h * 0.14, x1 + w * 0.84, y1 + h * 0.46), "#FFE3A0")
    for i in range(6):
        xx = x1 + 8 + i * (w - 16) / 5
        p.line([(xx, y1 + h * 0.75), (xx + 5, y1 + h * 0.62), (xx + 10, y1 + h * 0.75)], "#8F4C28", 1)
    p.rect((x1 + w * 0.10, y1 + h * 0.54, x1 + w * 0.38, y2), "#73513C")
    p.ellipse((x1 + w * 0.12, y1 + h * 0.30, x1 + w * 0.35, y1 + h * 0.60), "#F6E8C8")
    p.polygon([(x1 + w * 0.23, y1 + h * 0.30), (x1 + w * 0.17, y1 + h * 0.51), (x1 + w * 0.29, y1 + h * 0.51)], "#B43B31")
    p.line([(x1 + w * 0.23, y1 + h * 0.51), (x1 + w * 0.23, y2)], "#253C54", 2)
    p.polygon(
        [
            (x1 + w * 0.50, y1 + h * 0.22),
            (x1 + w * 0.68, y1 + h * 0.17),
            (x1 + w * 0.72, y1 + h * 0.27),
            (x1 + w * 0.58, y1 + h * 0.30),
        ],
        "#263544",
    )
    p.line([(x1 + w * 0.54, y1 + h * 0.28), (x1 + w * 0.57, y1 + h * 0.38)], "#263544", 1)
    p.polygon(
        [
            (x1 + w * 0.73, y1 + h * 0.39),
            (x1 + w * 0.79, y1 + h * 0.29),
            (x1 + w * 0.85, y1 + h * 0.39),
            (x1 + w * 0.82, y1 + h * 0.51),
            (x1 + w * 0.76, y1 + h * 0.51),
        ],
        "#E64A32",
    )
    p.polygon(
        [
            (x1 + w * 0.79, y1 + h * 0.31),
            (x1 + w * 0.77, y1 + h * 0.40),
            (x1 + w * 0.79, y1 + h * 0.47),
            (x1 + w * 0.81, y1 + h * 0.40),
        ],
        "#FFD359",
    )
    p.rect((x1 + w * 0.86, y1 + h * 0.54, x1 + w * 0.93, y2), "#425B66")


def art_storm(p: Page, r: tuple[float, float, float, float]) -> None:
    x1, y1, x2, y2 = r
    w, h = x2 - x1, y2 - y1
    p.rect(r, "#19395C")
    p.rect((x1, y1 + h * 0.52, x2, y2), "#0F2540")
    p.ellipse((x1 + w * 0.05, y1 + h * 0.05, x1 + w * 0.46, y1 + h * 0.35), "#C9D4D8")
    p.ellipse((x1 + w * 0.20, y1 - h * 0.02, x1 + w * 0.59, y1 + h * 0.31), "#AEBEC6")
    p.ellipse((x1 + w * 0.49, y1 + h * 0.03, x1 + w * 0.94, y1 + h * 0.36), "#D8E0E2")
    p.polygon([(x1 + w * 0.57, y1 + h * 0.28), (x1 + w * 0.47, y1 + h * 0.60), (x1 + w * 0.57, y1 + h * 0.58), (x1 + w * 0.49, y1 + h * 0.91), (x1 + w * 0.68, y1 + h * 0.51), (x1 + w * 0.58, y1 + h * 0.53)], "#FFD449")
    for i in range(14):
        xx = x1 + 5 + i * w / 14
        yy = y1 + h * (0.18 + (i % 4) * 0.06)
        p.line([(xx, yy + h * 0.32), (xx - 3, yy + h * 0.48)], "#8EC5E5", 1)
    for i, height in enumerate((0.28, 0.38, 0.23, 0.44, 0.31, 0.26, 0.41, 0.34, 0.24, 0.37)):
        xx = x1 + 3 + i * w / 10
        bw = w / 10 - 2
        top = y2 - h * height
        p.rect((xx, top, xx + bw, y2), "#101D31")
        for row in range(4):
            for col in range(2):
                if (row + col + i) % 3 != 1:
                    p.rect((xx + 3 + col * 6, top + 4 + row * 7, xx + 6 + col * 6, top + 7 + row * 7), "#FFD977")
    p.polygon([(x1 + w * 0.08, y1 + h * 0.62), (x1 + w * 0.12, y1 + h * 0.76), (x1 + w * 0.04, y1 + h * 0.76)], "#E54A4A")


def art_gaza(p: Page, r: tuple[float, float, float, float]) -> None:
    x1, y1, x2, y2 = r
    w, h = x2 - x1, y2 - y1
    p.rect(r, "#F7D9C4")
    p.rect((x1, y1 + h * 0.42, x2, y1 + h * 0.72), "#F2C1A6")
    p.rect((x1, y1 + h * 0.72, x2, y2), "#C98C6D")
    p.ellipse((x1 + w * 0.03, y1 + h * 0.16, x1 + w * 0.22, y1 + h * 0.57), "#FFF0AE")
    p.ellipse((x1 + w * 0.58, y1 + h * 0.20, x1 + w * 0.78, y1 + h * 0.46), "#E8A78A")
    for i, (bx, bh, c) in enumerate(
        ((0.18, 0.37, "#B66A4A"), (0.31, 0.54, "#D99772"), (0.46, 0.32, "#A85C42"), (0.59, 0.47, "#C57959"), (0.78, 0.38, "#9E563F"))
    ):
        xx = x1 + w * bx
        top = y2 - h * bh
        p.rect((xx, top, xx + w * 0.12, y2), c)
        for row in range(3):
            for col in range(2):
                p.rect((xx + 4 + col * 8, top + 6 + row * 8, xx + 8 + col * 8, top + 10 + row * 8), "#F5D7A9")
        if i % 2 == 0:
            p.rect((xx + 3, top - 3, xx + w * 0.08, top), "#765248")
    p.line([(x1 + w * 0.38, y2), (x1 + w * 0.38, y1 + h * 0.28)], "#5C4C43", 1)
    p.ellipse((x1 + w * 0.35, y1 + h * 0.24, x1 + w * 0.41, y1 + h * 0.30), "#5C4C43")
    p.ellipse((x1 + w * 0.40, y1 + h * 0.16, x1 + w * 0.57, y1 + h * 0.30), "#D8C6BE")
    p.ellipse((x1 + w * 0.48, y1 + h * 0.10, x1 + w * 0.66, y1 + h * 0.25), "#E5D9D1")
    p.rect((x1 + w * 0.88, y1 + h * 0.55, x1 + w * 0.91, y1 + h * 0.86), "#565D57")


def art_kyiv(p: Page, r: tuple[float, float, float, float]) -> None:
    x1, y1, x2, y2 = r
    w, h = x2 - x1, y2 - y1
    p.rect(r, "#78B7D9")
    p.rect((x1, y1 + h * 0.50, x2, y2), "#346D91")
    p.ellipse((x1 + w * 0.68, y1 + h * 0.10, x1 + w * 0.88, y1 + h * 0.44), "#FFDE63")
    for i, bh in enumerate((0.23, 0.34, 0.18, 0.40, 0.26, 0.31)):
        xx = x1 + 3 + i * w / 6
        p.rect((xx, y2 - h * bh, xx + w / 6 - 4, y2), "#1D3B54")
    p.line([(x1 + w * 0.16, y1 + h * 0.20), (x1 + w * 0.16, y2)], "#3A3531", 2)
    p.line([(x1 + w * 0.48, y1 + h * 0.20), (x1 + w * 0.48, y2)], "#3A3531", 2)
    for yy in (0.30, 0.48, 0.66, 0.84):
        p.line([(x1 + w * 0.16, y1 + h * yy), (x1 + w * 0.48, y1 + h * yy)], "#413C37", 1)
        p.line([(x1 + w * 0.16, y1 + h * yy), (x1 + w * 0.32, y1 + h * (yy - 0.08))], "#413C37", 1)
        p.line([(x1 + w * 0.32, y1 + h * (yy - 0.08)), (x1 + w * 0.48, y1 + h * yy)], "#413C37", 1)
    p.polygon([(x1 + w * 0.34, y1 + h * 0.18), (x1 + w * 0.42, y1 + h * 0.31), (x1 + w * 0.36, y1 + h * 0.29), (x1 + w * 0.39, y1 + h * 0.43), (x1 + w * 0.30, y1 + h * 0.27), (x1 + w * 0.35, y1 + h * 0.28)], "#FFD34E")
    p.rect((x1, y2 - h * 0.08, x2, y2), "#2C5D7B")


def art_tanker(p: Page, r: tuple[float, float, float, float]) -> None:
    x1, y1, x2, y2 = r
    w, h = x2 - x1, y2 - y1
    p.rect(r, "#80C7CE")
    p.rect((x1, y1 + h * 0.56, x2, y2), "#197B8D")
    for i in range(6):
        yy = y1 + h * (0.65 + i * 0.06)
        p.line([(x1 + 6 + i * 12, yy), (x1 + 34 + i * 18, yy)], "#D6F0ED", 1)
    p.polygon([(x1 + w * 0.20, y1 + h * 0.52), (x1 + w * 0.77, y1 + h * 0.43), (x1 + w * 0.86, y1 + h * 0.57), (x1 + w * 0.27, y1 + h * 0.67)], "#C54B32")
    p.polygon([(x1 + w * 0.27, y1 + h * 0.67), (x1 + w * 0.86, y1 + h * 0.57), (x1 + w * 0.84, y1 + h * 0.66), (x1 + w * 0.29, y1 + h * 0.75)], "#253D54")
    p.rect((x1 + w * 0.58, y1 + h * 0.36, x1 + w * 0.74, y1 + h * 0.44), "#F1E6CF")
    p.rect((x1 + w * 0.62, y1 + h * 0.40, x1 + w * 0.70, y1 + h * 0.44), "#44515B")
    p.rect((x1 + w * 0.32, y1 + h * 0.56, x1 + w * 0.40, y1 + h * 0.63), "#F3C24E")
    p.polygon([(x1 + w * 0.08, y1 + h * 0.82), (x1 + w * 0.44, y1 + h * 0.85), (x1 + w * 0.75, y1 + h * 0.79), (x1 + w * 0.35, y1 + h * 0.91)], "#243D38")
    p.ellipse((x1 + w * 0.13, y1 + h * 0.14, x1 + w * 0.26, y1 + h * 0.27), "#CBD5D4")


def art_migration(p: Page, r: tuple[float, float, float, float]) -> None:
    x1, y1, x2, y2 = r
    w, h = x2 - x1, y2 - y1
    p.rect(r, "#CDE3E8")
    p.rect((x1, y1 + h * 0.48, x1 + w * 0.39, y2), "#F9F5E7")
    p.rect((x1, y1 + h * 0.67, x2, y2), "#246C91")
    p.polygon([(x1 + w * 0.38, y1 + h * 0.47), (x1 + w * 0.43, y1 + h * 0.30), (x1 + w * 0.47, y1 + h * 0.34), (x1 + w * 0.52, y1 + h * 0.19), (x1 + w * 0.57, y1 + h * 0.31), (x1 + w * 0.62, y1 + h * 0.28), (x1 + w * 0.67, y1 + h * 0.48)], "#F5EDD8")
    p.polygon([(x1 + w * 0.54, y1 + h * 0.78), (x1 + w * 0.76, y1 + h * 0.78), (x1 + w * 0.70, y1 + h * 0.88), (x1 + w * 0.59, y1 + h * 0.88)], "#B83E35")
    p.line([(x1 + w * 0.64, y1 + h * 0.78), (x1 + w * 0.64, y1 + h * 0.58)], "#493F36", 1)
    p.polygon([(x1 + w * 0.64, y1 + h * 0.58), (x1 + w * 0.76, y1 + h * 0.64), (x1 + w * 0.64, y1 + h * 0.68)], "#D8A237")
    p.polygon([(x1 + w * 0.81, y1 + h * 0.20), (x1 + w * 0.92, y1 + h * 0.40), (x1 + w * 0.84, y1 + h * 0.39), (x1 + w * 0.84, y1 + h * 0.63), (x1 + w * 0.78, y1 + h * 0.63), (x1 + w * 0.78, y1 + h * 0.39), (x1 + w * 0.70, y1 + h * 0.40)], "#A92C31")
    for i in range(5):
        p.line([(x1 + 8 + i * 17, y1 + h * 0.72), (x1 + 18 + i * 17, y1 + h * 0.72)], "#9BD5DC", 1)


def art_court(p: Page, r: tuple[float, float, float, float]) -> None:
    x1, y1, x2, y2 = r
    w, h = x2 - x1, y2 - y1
    p.rect(r, "#F4DFC2")
    p.rect((x1, y2 - h * 0.14, x2, y2), "#C9A57F")
    p.rect((x1 + w * 0.16, y1 + h * 0.19, x1 + w * 0.84, y1 + h * 0.34), "#D5B893")
    p.polygon([(x1 + w * 0.10, y1 + h * 0.34), (x1 + w * 0.50, y1 + h * 0.11), (x1 + w * 0.90, y1 + h * 0.34)], "#B64B3C")
    for i in range(5):
        xx = x1 + w * (0.20 + i * 0.15)
        p.rect((xx, y1 + h * 0.36, xx + w * 0.08, y1 + h * 0.80), "#7B6B5B")
    p.rect((x1 + w * 0.14, y1 + h * 0.78, x1 + w * 0.86, y2 - h * 0.08), "#D5B893")
    p.line([(x1 + w * 0.59, y1 + h * 0.55), (x1 + w * 0.59, y1 + h * 0.72)], "#25384A", 1)
    p.line([(x1 + w * 0.51, y1 + h * 0.60), (x1 + w * 0.67, y1 + h * 0.60)], "#25384A", 1)
    p.ellipse((x1 + w * 0.49, y1 + h * 0.62, x1 + w * 0.53, y1 + h * 0.66), "#25384A")
    p.ellipse((x1 + w * 0.65, y1 + h * 0.62, x1 + w * 0.69, y1 + h * 0.66), "#25384A")


def art_vigil(p: Page, r: tuple[float, float, float, float]) -> None:
    x1, y1, x2, y2 = r
    w, h = x2 - x1, y2 - y1
    p.rect(r, "#263C5A")
    p.rect((x1, y1 + h * 0.55, x2, y2), "#17283D")
    p.ellipse((x1 + w * 0.70, y1 + h * 0.12, x1 + w * 0.82, y1 + h * 0.27), "#F5D98E")
    for i, (bx, bh) in enumerate(((0.12, 0.57), (0.28, 0.72), (0.48, 0.49), (0.63, 0.66), (0.80, 0.55))):
        xx = x1 + w * bx
        top = y2 - h * bh
        p.rect((xx, top, xx + w * 0.14, y2 - h * 0.10), "#CAB68F")
        for row in range(4):
            for col in range(3):
                p.rect((xx + 3 + col * 5, top + 5 + row * 6, xx + 5 + col * 5, top + 7 + row * 6), "#5B4D3F")
    p.rect((x1, y2 - h * 0.10, x2, y2), "#3A4C42")
    for i in range(11):
        xx = x1 + 8 + i * w / 11
        p.line([(xx, y2 - h * 0.08), (xx, y2 - h * 0.02)], "#D4D0B9", 1)
        p.ellipse((xx - 2, y2 - h * 0.11, xx + 2, y2 - h * 0.07), "#F2E6CF" if i % 3 else "#CE4B43")


def art_tube(p: Page, r: tuple[float, float, float, float]) -> None:
    x1, y1, x2, y2 = r
    w, h = x2 - x1, y2 - y1
    p.rect(r, "#223A54")
    p.polygon([(x1, y1), (x1 + w * 0.42, y1), (x1 + w * 0.31, y2), (x1, y2)], "#182A40")
    p.rect((x1, y2 - h * 0.18, x2, y2), "#867564")
    p.rect((x1 + w * 0.18, y1 + h * 0.24, x1 + w * 0.88, y1 + h * 0.76), "#B83B35")
    p.rect((x1 + w * 0.22, y1 + h * 0.31, x1 + w * 0.84, y1 + h * 0.49), "#F2E8D4")
    p.rect((x1 + w * 0.26, y1 + h * 0.35, x1 + w * 0.43, y1 + h * 0.45), "#86B8CC")
    p.rect((x1 + w * 0.63, y1 + h * 0.35, x1 + w * 0.80, y1 + h * 0.45), "#86B8CC")
    p.ellipse((x1 + w * 0.31, y1 + h * 0.57, x1 + w * 0.39, y1 + h * 0.73), "#213244")
    p.ellipse((x1 + w * 0.67, y1 + h * 0.57, x1 + w * 0.75, y1 + h * 0.73), "#213244")
    p.ellipse((x1 + w * 0.54, y1 + h * 0.02, x1 + w * 0.68, y1 + h * 0.16), "#D9D7CC")
    p.rect((x1 + w * 0.56, y1 + h * 0.055, x1 + w * 0.66, y1 + h * 0.085), "#C63D3D")
    p.rect((x1 + w * 0.585, y1 + h * 0.02, x1 + w * 0.635, y1 + h * 0.16), "#C63D3D")
    for i in range(5):
        xx = x1 + 18 + i * 30
        p.ellipse((xx, y2 - h * 0.20, xx + 5, y2 - h * 0.10), "#2F3038")


def art_mali(p: Page, r: tuple[float, float, float, float]) -> None:
    x1, y1, x2, y2 = r
    w, h = x2 - x1, y2 - y1
    p.rect(r, "#E8B86B")
    p.rect((x1, y1 + h * 0.68, x2, y2), "#C98A42")
    p.polygon([(x1 + w * 0.10, y2), (x1 + w * 0.30, y1 + h * 0.41), (x1 + w * 0.46, y2)], "#8E5E33")
    p.polygon([(x1 + w * 0.28, y2), (x1 + w * 0.52, y1 + h * 0.51), (x1 + w * 0.70, y2)], "#A8723E")
    p.line([(x1 + w * 0.78, y1 + h * 0.22), (x1 + w * 0.78, y2)], "#57402E", 1)
    p.rect((x1 + w * 0.78, y1 + h * 0.22, x1 + w * 0.94, y1 + h * 0.40), "#F3EEE2")
    p.rect((x1 + w * 0.78, y1 + h * 0.40, x1 + w * 0.94, y1 + h * 0.52), "#2E5C9A")
    p.rect((x1 + w * 0.78, y1 + h * 0.52, x1 + w * 0.94, y1 + h * 0.64), "#C43B36")
    p.ellipse((x1 + w * 0.19, y1 + h * 0.44, x1 + w * 0.27, y1 + h * 0.57), "#394046")
    p.rect((x1 + w * 0.17, y1 + h * 0.55, x1 + w * 0.29, y1 + h * 0.81), "#56634A")
    p.line([(x1 + w * 0.22, y1 + h * 0.62), (x1 + w * 0.12, y1 + h * 0.79)], "#394046", 1)
    p.line([(x1 + w * 0.42, y1 + h * 0.66), (x1 + w * 0.49, y1 + h * 0.52)], "#2F3338", 2)
    p.polygon([(x1 + w * 0.37, y1 + h * 0.41), (x1 + w * 0.47, y1 + h * 0.57), (x1 + w * 0.39, y1 + h * 0.56)], "#2F3338")


def art_berlin(p: Page, r: tuple[float, float, float, float]) -> None:
    x1, y1, x2, y2 = r
    w, h = x2 - x1, y2 - y1
    p.rect(r, "#E9DDBF")
    p.rect((x1, y2 - h * 0.16, x2, y2), "#B8A27D")
    p.rect((x1 + w * 0.11, y1 + h * 0.35, x1 + w * 0.89, y1 + h * 0.45), "#283D53")
    for i in range(6):
        xx = x1 + w * (0.18 + i * 0.11)
        p.rect((xx, y1 + h * 0.44, xx + w * 0.065, y1 + h * 0.84), "#D7C6A3")
    p.rect((x1 + w * 0.10, y1 + h * 0.82, x1 + w * 0.90, y2 - h * 0.06), "#D7C6A3")
    p.rect((x1 + w * 0.42, y1 + h * 0.22, x1 + w * 0.58, y1 + h * 0.36), "#385D68")
    p.polygon([(x1 + w * 0.42, y1 + h * 0.22), (x1 + w * 0.50, y1 + h * 0.06), (x1 + w * 0.58, y1 + h * 0.22)], "#385D68")
    p.polygon([(x1 + w * 0.50, y1 + h * 0.07), (x1 + w * 0.53, y1 + h * 0.14), (x1 + w * 0.47, y1 + h * 0.14)], "#F4D06A")
    p.polygon([(x1 + w * 0.50, y1 + h * 0.17), (x1 + w * 0.53, y1 + h * 0.10), (x1 + w * 0.47, y1 + h * 0.10)], "#F4D06A")


def art_chess(p: Page, r: tuple[float, float, float, float]) -> None:
    x1, y1, x2, y2 = r
    w, h = x2 - x1, y2 - y1
    p.rect(r, "#E9DDC5")
    p.rect((x1 + w * 0.12, y1 + h * 0.19, x1 + w * 0.88, y1 + h * 0.88), "#C4A97E")
    cell_w = w * 0.76 / 6
    cell_h = h * 0.69 / 4
    for row in range(4):
        for col in range(6):
            if (row + col) % 2 == 0:
                p.rect((x1 + w * 0.12 + col * cell_w, y1 + h * 0.19 + row * cell_h, x1 + w * 0.12 + (col + 1) * cell_w, y1 + h * 0.19 + (row + 1) * cell_h), "#715A3D")
    p.ellipse((x1 + w * 0.32, y1 + h * 0.40, x1 + w * 0.43, y1 + h * 0.56), "#1F6D66")
    p.rect((x1 + w * 0.34, y1 + h * 0.55, x1 + w * 0.41, y1 + h * 0.70), "#1F6D66")
    p.ellipse((x1 + w * 0.33, y1 + h * 0.68, x1 + w * 0.42, y1 + h * 0.73), "#1F6D66")
    p.ellipse((x1 + w * 0.57, y1 + h * 0.48, x1 + w * 0.67, y1 + h * 0.63), "#B0443D")
    p.rect((x1 + w * 0.59, y1 + h * 0.62, x1 + w * 0.65, y1 + h * 0.74), "#B0443D")
    p.ellipse((x1 + w * 0.58, y1 + h * 0.72, x1 + w * 0.66, y1 + h * 0.77), "#B0443D")
    p.rect((x1 + w * 0.68, y1 + h * 0.05, x1 + w * 0.91, y1 + h * 0.17), "#273D4C")
    p.text((x1 + w * 0.795, y1 + h * 0.06), "1:31", font(font_path := SANS_BOLD, 7.5), "#F7EBD4", anchor="mt")


def art_shopping(p: Page, r: tuple[float, float, float, float]) -> None:
    x1, y1, x2, y2 = r
    w, h = x2 - x1, y2 - y1
    p.rect(r, "#B63B36")
    p.rect((x1, y1 + h * 0.62, x2, y2), "#8E2928")
    p.rect((x1 + w * 0.08, y1 + h * 0.39, x1 + w * 0.59, y1 + h * 0.83), "#F4E5C8")
    for i in range(5):
        xx = x1 + w * (0.08 + i * 0.102)
        p.polygon([(xx, y1 + h * 0.39), (xx + w * 0.102, y1 + h * 0.39), (xx + w * 0.088, y1 + h * 0.53), (xx + w * 0.014, y1 + h * 0.53)], "#F8F2DF" if i % 2 else "#E6B248")
    p.rect((x1 + w * 0.14, y1 + h * 0.57, x1 + w * 0.53, y1 + h * 0.82), "#E8C77A")
    p.rect((x1 + w * 0.15, y1 + h * 0.68, x1 + w * 0.52, y1 + h * 0.72), "#B23B36")
    p.rect((x1 + w * 0.18, y1 + h * 0.61, x1 + w * 0.31, y1 + h * 0.67), "#7D3831")
    p.rect((x1 + w * 0.35, y1 + h * 0.61, x1 + w * 0.48, y1 + h * 0.67), "#336C65")
    p.rect((x1 + w * 0.69, y1 + h * 0.32, x1 + w * 0.90, y1 + h * 0.54), "#F7E4B0")
    p.text((x1 + w * 0.795, y1 + h * 0.35), "50%", font(SANS_BLACK, 17), "#A62E30", anchor="mt")
    p.line([(x1 + w * 0.73, y1 + h * 0.47), (x1 + w * 0.86, y1 + h * 0.35)], "#A62E30", 1)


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


def draw_masthead(p: Page, data: dict) -> None:
    p.rect((0, 0, 1024, 28), NAVY)
    p.text((16, 9), "THE WORLD IN ONE DAY", font(SANS_BLACK, 10.2), "#FFF7E8")
    p.text((1008, 9), "36 STORIES  ·  7 REGIONS  ·  ONE DAY", font(SANS_BOLD, 8.3), "#FFF7E8", anchor="ra")
    p.line([(16, 28), (1008, 28)], BRIGHT_RED, 1.3)

    _, f = p.single(data["edition"]["date"], 992, 75, 56, SERIF_BOLD)
    title = data["edition"]["date"]
    while p.d.textlength(title, font=f) > sx(992):
        title = data["edition"]["date"]
        f = font(SERIF_BOLD, f.size / S - 0.5)
    p.register((16, 31, 1008, 110), "masthead")
    p.text((512, 32), title, f, NAVY, anchor="ma")
    _, deck_f = p.single(data["edition"]["deck"], 966, 14.4, 10.2, SERIF_ITALIC)
    p.register((22, 113, 1002, 132), "deck")
    p.text((512, 113), data["edition"]["deck"], deck_f, RED, anchor="ma")


def draw_regions(p: Page, data: dict) -> None:
    region_font = font(SANS_BOLD, 9.2)
    widths = []
    for name, count, _ in data["regions"]:
        label = f"{name} {count}"
        widths.append(p.d.textlength(label, font=region_font) / S + 18)
    total = sum(widths) + 6 * (len(widths) - 1)
    x = (1024 - total) / 2
    for (name, count, color), width in zip(data["regions"], widths):
        p.rounded((x, 137, x + width, 157), 10, color)
        p.text((x + width / 2, 140.5), f"{name} {count}", region_font, "#FFF9EC", anchor="ma")
        x += width + 6

    p.rect((0, 163, 1024, 190), DEEP)
    p.register((12, 169, 1012, 185), "timeline")
    p.text((16, 172), "THE DAY IN UTC", font(SANS_BLACK, 7.8), "#F0C965")
    x = 86
    for index, (time_text, event) in enumerate(data["edition"]["timeline"]):
        p.text((x, 172), time_text, font(SANS_BLACK, 7.3), "#FFE2A5")
        p.text((x + 24, 172), event, font(SANS, 7.2), "#F8F1E2")
        x += 32 + p.d.textlength(event, font=font(SANS, 7.2)) / S
        if index < 3:
            p.text((x + 7, 172), "·", font(SANS_BOLD, 8), "#8CA0B4")
            x += 20


def draw_hero(p: Page, hero: dict, x: int, y: int, w: int, h: int) -> None:
    p.rect((x, y, x + w, y + h), PAPER, "#2C3540", 0.8)
    art_h = 91
    art_box = (x + 1, y + 1, x + w - 1, y + art_h)
    ART[hero["art"]](p, art_box)
    p.rect(art_box, outline="#2C3540", width=0.8)
    p.rounded((x + 6, y + 6, x + 23, y + 23), 9, RED)
    p.text((x + 14.5, y + 7.5), str(hero["no"]), font(SANS_BLACK, 10.5), "#FFF8E8", anchor="ma")
    p.text((x + 6, y + 97), hero["kicker"], font(SANS_BOLD, 6.7), RED)
    p.paragraph(
        (x + 6, y + 106, x + w - 6, y + 170),
        hero["headline"],
        start=19,
        minimum=14.2,
        max_lines=3,
        font_path=SERIF_BOLD,
        color=INK,
        line_gap=1.05,
        label=f"hero {hero['no']} headline",
    )
    p.paragraph(
        (x + 6, y + 172, x + w - 6, y + 202),
        hero["deck"],
        start=10.3,
        minimum=8.6,
        max_lines=2,
        font_path=SERIF,
        color="#3E3A34",
        line_gap=1.12,
        label=f"hero {hero['no']} deck",
    )
    p.text((x + 6, y + 214), hero["source"], font(SANS, 6.2), MUTED)
    status_color = "#D69A36" if hero["status"] == "REPORTED" else "#D43D3D"
    pill_w = p.d.textlength(hero["status"], font=font(SANS_BLACK, 6.2)) / S + 10
    status_x = x + w - 6 - pill_w
    p.rounded((status_x, y + 211, status_x + pill_w, y + 223), 6, status_color)
    p.text((status_x + pill_w / 2, y + 213), hero["status"], font(SANS_BLACK, 6.2), "#FFF9EB", anchor="ma")


def draw_numbers(p: Page, data: dict, x: int, y: int, w: int, h: int) -> None:
    p.rect((x, y, x + w, y + h), DEEP)
    p.rect((x, y, x + w, y + 3), BRIGHT_RED)
    p.text((x + 12, y + 10), "THE DAY IN NUMBERS", font(SANS_BLACK, 10.8), "#FFF6E4")
    p.text((x + 12, y + 25), "SIX FIGURES FROM THE FRIDAY FILE", font(SANS_BOLD, 5.5), "#BFD0DD")
    p.line([(x + 12, y + 35), (x + w - 12, y + 35)], "#52657B", 0.7)
    step = (h - 40) / 6
    for index, (number, caption) in enumerate(data["numbers"]):
        top = y + 39 + index * step
        number_font = font(SERIF_BOLD, 18.5)
        p.text((x + 12, top), number, number_font, "#FFF5DC")
        p.paragraph(
            (x + 12, top + 22, x + w - 12, top + step - 2),
            caption,
            start=6.2,
            minimum=4.9,
            max_lines=1,
            color="#E3EAF0",
            line_gap=1.0,
            label=f"number {index + 1}",
        )
        if index < 5:
            p.line([(x + 12, top + step - 3), (x + w - 12, top + step - 3)], "#3A4D63", 0.5)


def draw_grid_card(p: Page, story: dict, index: int, x: int, y: int, w: int, h: int) -> None:
    p.rect((x, y, x + w, y + h), PAPER, "#4D5660", 0.7)
    art_h = 31
    art_box = (x + 1, y + 1, x + w - 1, y + art_h)
    ART[story["art"]](p, art_box)
    p.rect(art_box, outline="#3D4651", width=0.6)
    p.rounded((x + 3, y + 3, x + 15, y + 15), 6, RED)
    badge_font = font(SANS_BLACK, 7.5)
    badge = str(index)
    p.text((x + 9, y + 4.1), badge, badge_font, "#FFF8E8", anchor="ma")
    status = story["status"]
    status_font = font(SANS_BLACK, 4.7)
    pill_w = p.d.textlength(status, font=status_font) / S + 6
    pill_x = x + 19
    pill_color = "#E3AC45" if story["status"] == "REPORTED" else "#E04B4B"
    p.rounded((pill_x, y + 4, pill_x + pill_w, y + 12), 4, pill_color)
    p.text((pill_x + pill_w / 2, y + 5.4), status, status_font, "#FFFDF4", anchor="ma")
    p.text((x + 4, y + 35), story["kicker"], font(SANS_BOLD, 5.7), RED)
    p.paragraph(
        (x + 4, y + 43, x + w - 4, y + 73),
        story["headline"],
        start=12.4,
        minimum=9.8,
        max_lines=2,
        font_path=SERIF_BOLD,
        line_gap=1.03,
        label=f"grid {index} headline",
    )
    p.paragraph(
        (x + 4, y + 75, x + w - 4, y + 96),
        story["deck"],
        start=7.8,
        minimum=6.8,
        max_lines=2,
        font_path=SERIF,
        color="#4A463F",
        line_gap=1.05,
        label=f"grid {index} deck",
    )
    _, source_font = p.single(story["source"], w - 8, 5.9, 4.8, SANS)
    p.register((x + 4, y + 98, x + w - 4, y + 104), f"grid {index} source")
    p.text((x + 4, y + 98), story["source"], source_font, MUTED)


def draw_grid(p: Page, data: dict) -> None:
    margin = 16
    gap = 5
    width = (1024 - margin * 2 - gap * 4) / 5
    for index, story in enumerate(data["grid"], start=4):
        col = (index - 4) % 5
        row = (index - 4) // 5
        x = margin + col * (width + gap)
        y = 431 + row * 114
        draw_grid_card(p, story, index, x, y, width, 108)


def draw_map(p: Page, data: dict) -> None:
    x, y, w, h = 16, 670, 450, 185
    p.rect((x, y, x + w, y + h), "#FBF6E9", RED, 1.2)
    p.text((x + 7, y + 5), "WHERE IT HAPPENED", font(SANS_BLACK, 8.5), NAVY)
    p.text((x + w - 7, y + 7), "numbered red pins", font(SANS, 5.4), MUTED, anchor="ra")
    p.rect((x + 1, y + 18, x + w - 1, y + h - 1), PALE_BLUE)

    ox, oy = x + 6, y + 27
    continents = [
        [(7, 12), (38, 2), (69, 8), (101, 1), (113, 18), (104, 35), (86, 34), (73, 49), (53, 61), (36, 48), (24, 31), (8, 29)],
        [(86, 70), (108, 65), (123, 82), (116, 110), (101, 126), (86, 118), (79, 94)],
        [(161, 10), (191, 4), (210, 12), (201, 28), (180, 31), (162, 23)],
        [(170, 38), (204, 34), (224, 46), (214, 82), (197, 110), (181, 92), (174, 64)],
        [(213, 1), (274, 0), (310, 18), (299, 40), (266, 48), (242, 38), (226, 54), (207, 36)],
        [(243, 53), (264, 51), (269, 69), (257, 85), (245, 69)],
        [(278, 79), (300, 82), (303, 98), (282, 105), (270, 92)],
        [(283, 108), (304, 105), (310, 124), (290, 131), (276, 120)],
        [(112, 8), (135, 4), (146, 17), (134, 31), (114, 25)],
    ]
    for shape in continents:
        p.polygon([(ox + px, oy + py) for px, py in shape], "#D8C9AB", "#B5A17F", 0.6)
    for label_text, lx, ly in (
        ("NORTH AMERICA", 25, 41), ("ATLANTIC", 130, 82), ("SOUTH AMERICA", 94, 96),
        ("AFRICA", 182, 93), ("ASIA", 250, 24), ("PACIFIC", 315, 80),
    ):
        p.text((ox + lx, oy + ly), label_text, font(SANS_BOLD, 4.3), "#647889")

    pins = {pin[0]: pin[1] for pin in data["map_pins"]}
    for number, px, py in ((2, 100, 43), (11, 111, 47), (9, 183, 77), (1, 242, 57), (8, 279, 59), (13, 248, 73)):
        cx, cy = ox + px, oy + py
        p.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), "#B32B2F", "#FFF6E6", 0.8)
        p.text((cx, cy - 3.1), str(number), font(SANS_BLACK, 4.9), "#FFFBED", anchor="ma")

    ex1, ey1, ex2, ey2 = 356, 698, 458, 793
    p.rect((ex1, ey1, ex2, ey2), "#FBF6E9", "#B5A17F", 0.7)
    p.rect((ex1 + 1, ey1 + 12, ex2 - 1, ey2 - 18), PALE_BLUE)
    p.text((ex1 + 5, ey1 + 3), "EUROPE · CLOSE-UP", font(SANS_BLACK, 5.2), NAVY)
    p.polygon([(ex1 + 6, ey1 + 36), (ex1 + 23, ey1 + 22), (ex1 + 44, ey1 + 18), (ex1 + 64, ey1 + 28), (ex1 + 87, ey1 + 19), (ex2 - 9, ey1 + 24), (ex2 - 6, ey1 + 48), (ex2 - 22, ey1 + 63), (ex2 - 35, ey1 + 58), (ex2 - 48, ey1 + 72), (ex2 - 64, ey1 + 60), (ex1 + 54, ey1 + 53), (ex1 + 32, ey1 + 58), (ex1 + 11, ey1 + 48)], "#D8C9AB", "#B5A17F", 0.6)
    p.polygon([(ex1 + 4, ey1 + 68), (ex1 + 18, ey1 + 62), (ex1 + 24, ey1 + 79), (ex1 + 10, ey1 + 87)], "#D8C9AB", "#B5A17F", 0.6)
    inset_pins = ((6, 25, 26), (7, 35, 42), (10, 64, 31), (12, 54, 38), (4, 81, 27), (5, 20, 72), (3, 86, 74))
    for number, px, py in inset_pins:
        cx, cy = ex1 + px, ey1 + py
        p.ellipse((cx - 5.3, cy - 5.3, cx + 5.3, cy + 5.3), "#B32B2F", "#FFF6E6", 0.7)
        p.text((cx, cy - 2.9), str(number), font(SANS_BLACK, 4.5), "#FFFBED", anchor="ma")
    p.text((ex1 + 4, ey2 - 16), "6 London · 7 Paris · 10 Berlin · 12 Brussels", font(SANS_BOLD, 4.15), "#4F6272")
    p.text((ex1 + 4, ey2 - 9), "4 Kyiv · 5 Ibiza · 3 Gaza", font(SANS_BOLD, 4.15), "#4F6272")

    p.text((x + 7, y + h - 14), "1 Kuwait · 2 East Coast · 3 Gaza · 4 Kyiv · 5 Ibiza · 6 London · 7 Paris", font(SANS_BOLD, 4.2), "#4F6272")
    p.text((x + 7, y + h - 7), "8 Hong Kong · 9 Bamako · 10 Berlin · 11 New York · 12 Brussels · 13 Dhaka", font(SANS_BOLD, 4.2), "#4F6272")
    _ = pins


TAIL_CITY_REGION = {
    "BRUSSELS": "EUROPE", "PARIS": "EUROPE", "HELSINKI": "EUROPE",
    "LONDON": "EUROPE", "GENEVA": "EUROPE",
    "DHAKA": "ASIA", "KATHMANDU": "ASIA", "JAKARTA": "ASIA",
    "NEW DELHI": "ASIA", "HONG KONG": "ASIA",
    "WASHINGTON": "AMERICAS", "ATLANTA": "AMERICAS", "NEW YORK": "AMERICAS",
    "WELLINGTON": "OCEANIA", "CHRISTCHURCH": "OCEANIA",
    "MOGADISHU": "AFRICA", "JUBA": "AFRICA", "BAMAKO": "AFRICA",
    "TEHRAN": "MIDDLE EAST",
}


def draw_tail(p: Page, data: dict) -> None:
    x, y, w, h = 477, 670, 531, 185
    p.text((x, y + 3), "ALSO ON FRIDAY 27 NOVEMBER — 23 MORE STORIES", font(SANS_BLACK, 8.4), NAVY)
    p.line([(x, y + 15), (x + w, y + 15)], NAVY, 0.8)
    col_w = (w - 15) / 2
    per_col = 12
    region_colors = {name: color for name, _, color in data["regions"]}
    for index, (label, headline_text) in enumerate(data["tail"], start=14):
        col = 0 if index - 14 < per_col else 1
        row = index - 14 if col == 0 else index - 14 - per_col
        tx = x + col * (col_w + 15)
        ty = y + 20 + row * 14.3
        number_text = str(index)
        number_font = font(SERIF_BOLD, 8.8)
        label_font = font(SANS_BOLD, 6.3)
        headline_font = font(SANS, 7.3)
        cursor = tx
        p.register((tx, ty, tx + col_w, ty + 13.0), f"tail {index}")
        city = label.split("·")[0].strip()
        number_color = region_colors.get(TAIL_CITY_REGION.get(city), RED)
        p.text((cursor, ty - 1.2), number_text, number_font, number_color)
        cursor += p.d.textlength(number_text, font=number_font) / S + 3
        p.text((cursor, ty), label, label_font, "#496174")
        cursor += p.d.textlength(label, font=label_font) / S + 3
        remaining = tx + col_w - cursor
        _, headline_font = p.single(headline_text, remaining, 7.3, 5.8, SANS)
        p.text((cursor, ty), headline_text, headline_font, INK)


def draw_date_check(p: Page, data: dict) -> None:
    x, y, w, h = 16, 862, 992, 61
    p.rect((x, y, x + w, y + h), "#FFF8EE", RED, 2)
    p.rect((x + 1, y + 1, x + 92, y + h - 1), "#F6E1D8")
    p.line([(x + 92, y + 1), (x + 92, y + h - 1)], RED, 1)
    p.text((x + 46, y + 8), "DATE", font(SANS_BLACK, 13.5), RED, anchor="ma")
    p.text((x + 46, y + 26), "CHECK", font(SANS_BLACK, 13.5), RED, anchor="ma")
    p.text((x + 46, y + 47), "27/11/2026", font(SANS_BOLD, 6.1), RED, anchor="ma")
    p.paragraph(
        (x + 102, y + 8, x + w - 9, y + 27),
        "Every story on this page happened or was first reported on Friday 27 November 2026.",
        start=8.6,
        minimum=7.2,
        max_lines=1,
        font_path=SANS_BOLD,
        line_gap=1.0,
        label="date check",
    )
    p.text((x + 102, y + 31), "LEFT OUT (other days, deliberately not on this page):", font(SANS_BOLD, 6.2), RED)
    left_out = "  ·  ".join(data["left_out"])
    p.paragraph(
        (x + 102, y + 40, x + w - 9, y + 56),
        left_out,
        start=6.4,
        minimum=5.5,
        max_lines=2,
        color="#63352E",
        line_gap=1.0,
        label="left out",
    )


def draw_footer(p: Page, data: dict) -> None:
    p.line([(16, 930), (1008, 930)], RULE, 0.6)
    p.register((16, 935, 1008, 945), "sources")
    p.text((16, 935), f"Sources: {data['sources']}.  Scenes are flat illustrations, not photographs.", font(SANS, 5.9), MUTED)
    p.rect((0, 958, 1024, 982), NAVY)
    p.text((16, 966), "FRIDAY 27 NOVEMBER 2026  ·  36 STORIES  ·  7 REGIONS", font(SANS_BOLD, 7.2), "#FFF4DD")
    p.text((1008, 966), "THE WORLD IN ONE DAY", font(SANS_BLACK, 7.2), "#FFF4DD", anchor="ra")
    p.rect((0, 982, 1024, 1024), CREAM)
    p.text((512, 991), "ONE PAGE  ·  ONE DAY  ·  EVERY STORY DATED", font(SANS_BOLD, 6.1), MUTED, anchor="ma")


def render(output: Path) -> None:
    data = json.loads((Path(__file__).parent / "stories.json").read_text())
    assert len(data["heroes"]) == 3
    assert len(data["grid"]) == 10
    assert len(data["tail"]) == 23
    assert len(data["regions"]) == 7
    assert sum(item[1] for item in data["regions"]) == 36

    p = Page()
    draw_masthead(p, data)
    draw_regions(p, data)

    hero_y, hero_h = 196, 229
    hero_w, hero_gap = 248, 7
    for i, hero in enumerate(data["heroes"]):
        draw_hero(p, hero, 16 + i * (hero_w + hero_gap), hero_y, hero_w, hero_h)
    draw_numbers(p, data, 786, hero_y, 222, hero_h)
    draw_grid(p, data)
    draw_map(p, data)
    draw_tail(p, data)
    draw_date_check(p, data)
    draw_footer(p, data)
    p.save(output)


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "entry.png"
    render(target)
    print(target)
