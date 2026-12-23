#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug: draw entry.png.

One square frame, instant story: a grey house cat sits upright and
wide-eyed beside a toppled coffee mug and its spill, paws neatly
together, halo of innocence practically visible. Drawn with a tiny
stdlib rasterizer — filled ellipses, polygons and thick strokes on
a supersampled canvas, box-downscaled, packed as PNG with zlib.
No assets, no randomness: two runs are byte-identical.
"""

import math
import os
import struct
import tempfile
import zlib

SIZE = 1024
SS = 2
W = SIZE * SS


class Canvas:
    def __init__(self, bg):
        self.px = bytearray(bytes(bg) * (W * W))

    def _set(self, x, y, color):
        if 0 <= x < W and 0 <= y < W:
            i = (y * W + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0 * SS), int(y1 * SS)):
            for x in range(int(x0 * SS), int(x1 * SS)):
                self._set(x, y, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for y in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            for x in range(int((cx - rx) * SS), int((cx + rx) * SS) + 1):
                dx = (x / SS - cx) / rx
                dy = (y / SS - cy) / ry
                if dx * dx + dy * dy <= 1.0:
                    self._set(x, y, color)

    def polygon(self, points, color):
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        for y in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            fy = y / SS
            nodes = []
            for i in range(len(points)):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % len(points)]
                if (y0 <= fy < y1) or (y1 <= fy < y0):
                    nodes.append(x0 + (fy - y0) / (y1 - y0) * (x1 - x0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                for x in range(int(nodes[i] * SS), int(nodes[i + 1] * SS) + 1):
                    self._set(x, y, color)

    def stroke(self, x0, y0, x1, y1, width, color):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * SS))
        for s in range(steps + 1):
            t = s / steps
            self.ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                         width / 2, width / 2, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color):
        steps = 90
        prev = None
        for s in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * s / steps)
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.stroke(prev[0], prev[1], p[0], p[1], width, color)
            prev = p

    def downscale(self):
        out = bytearray(SIZE * SIZE * 3)
        for y in range(SIZE):
            for x in range(SIZE):
                for ch in range(3):
                    total = 0
                    for dy in range(SS):
                        for dx in range(SS):
                            total += self.px[((y * SS + dy) * W + x * SS + dx) * 3 + ch]
                    out[(y * SIZE + x) * 3 + ch] = total // (SS * SS)
        return bytes(out)


def png_bytes(rgb):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + rgb[y * SIZE * 3:(y + 1) * SIZE * 3]
                   for y in range(SIZE))
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


# Palette: quiet kitchen, grey tabby, one very guilty spill.
WALL = (226, 234, 228)
TABLE = (168, 124, 84)
TABLE_DARK = (140, 100, 64)
FUR = (138, 144, 154)
FUR_DARK = (104, 110, 122)
FUR_LIGHT = (206, 210, 216)
CREAM = (250, 246, 238)
INK = (44, 42, 48)
PINK = (238, 160, 168)
COFFEE = (92, 54, 30)
COFFEE_LIGHT = (128, 80, 44)
MUG = (196, 64, 54)
MUG_DARK = (156, 46, 40)
GOLD = (244, 198, 84)


def draw():
    c = Canvas(WALL)
    # Kitchen wall: window light, a picture frame, skirting.
    c.rect(0, 0, 1024, 700, WALL)
    c.rect(716, 80, 952, 380, (196, 222, 232))
    c.rect(716, 80, 952, 380, (196, 222, 232))
    c.stroke(834, 80, 834, 380, 14, CREAM)
    c.stroke(716, 230, 952, 230, 14, CREAM)
    c.ellipse(886, 150, 40, 40, (252, 222, 130))
    c.rect(84, 110, 320, 330, (120, 92, 64))
    c.rect(102, 128, 302, 312, (238, 232, 214))
    c.ellipse(202, 205, 52, 44, FUR)  # portrait of a very good cat
    c.polygon([(162, 182), (172, 140), (200, 168)], FUR_DARK)
    c.polygon([(242, 182), (232, 140), (204, 168)], FUR_DARK)
    c.ellipse(184, 202, 7, 10, INK)
    c.ellipse(220, 202, 7, 10, INK)
    c.arc(202, 214, 20, 14, 20, 160, 6, INK)

    # Tabletop the crime scene sits on.
    c.rect(0, 700, 1024, 1024, TABLE)
    c.rect(0, 700, 1024, 728, TABLE_DARK)
    for x in range(60, 1024, 180):
        c.stroke(x, 740, x - 40, 1024, 5, TABLE_DARK)

    # Coffee spill first, so cat and mug sit in front of it.
    c.ellipse(700, 892, 268, 62, COFFEE)
    c.ellipse(620, 872, 150, 40, COFFEE_LIGHT)
    c.ellipse(868, 920, 96, 30, COFFEE)
    c.ellipse(470, 930, 60, 18, COFFEE)
    for dx, dy, r in ((392, 884, 14), (958, 862, 11), (820, 964, 13)):
        c.ellipse(dx, dy, r, r * 0.6, COFFEE)
    # One incriminating paw print in the spill.
    c.ellipse(560, 906, 26, 20, TABLE)
    for dx, dy in ((-34, -26), (-12, -36), (12, -36), (34, -26)):
        c.ellipse(560 + dx, 906 + dy, 10, 13, TABLE)

    # The mug, on its side, handle up, last drops escaping.
    c.polygon([(640, 742), (820, 700), (856, 852), (676, 894)], MUG)
    c.polygon([(640, 742), (820, 700), (832, 752), (652, 794)], MUG_DARK)
    c.ellipse(838, 776, 30, 78, CREAM)  # open mouth of the mug
    c.ellipse(838, 776, 20, 62, COFFEE)
    c.arc(700, 716, 52, 40, 180, 360, 22, MUG_DARK)  # handle
    c.ellipse(872, 848, 13, 20, COFFEE)
    c.ellipse(892, 884, 9, 14, COFFEE)

    # The suspect: upright, paws together, tail curled neatly round.
    c.arc(300, 880, 190, 74, 0, 180, 52, FUR)  # tail wrapped in front
    c.arc(300, 880, 190, 74, 0, 180, 52, FUR)
    for a in (25, 60, 95, 130, 160):
        rad = math.radians(a)
        x = 300 + 190 * math.cos(rad)
        y = 880 + 74 * math.sin(rad)
        c.stroke(x, y - 18, x, y + 18, 13, FUR_DARK)  # tail stripes
    c.ellipse(330, 700, 176, 216, FUR)  # body
    c.ellipse(330, 756, 104, 150, FUR_LIGHT)  # chest
    for i in range(3):  # tabby stripes on the shoulders
        c.stroke(196, 612 + i * 44, 252, 628 + i * 44, 15, FUR_DARK)
        c.stroke(464, 612 + i * 44, 408, 628 + i * 44, 15, FUR_DARK)
    # Front legs straight down, paws side by side: textbook innocence.
    c.stroke(292, 742, 292, 892, 54, FUR)
    c.stroke(368, 742, 368, 892, 54, FUR)
    c.ellipse(292, 902, 40, 24, FUR_LIGHT)
    c.ellipse(368, 902, 40, 24, FUR_LIGHT)
    for x in (278, 292, 306, 354, 368, 382):
        c.stroke(x, 892, x, 912, 5, FUR_DARK)  # toe lines

    # Head: ears up, enormous innocent eyes, tiny mouth.
    c.polygon([(196, 420), (214, 268), (308, 368)], FUR)
    c.polygon([(464, 420), (446, 268), (352, 368)], FUR)
    c.polygon([(222, 392), (234, 308), (284, 364)], PINK)
    c.polygon([(438, 392), (426, 308), (376, 364)], PINK)
    c.ellipse(330, 470, 168, 148, FUR)
    for dx in (-46, 0, 46):  # forehead stripes
        c.stroke(330 + dx, 338, 330 + dx, 386, 13, FUR_DARK)
    c.ellipse(330, 536, 84, 58, FUR_LIGHT)  # muzzle
    c.ellipse(262, 462, 40, 48, CREAM)  # wide eyes
    c.ellipse(398, 462, 40, 48, CREAM)
    c.ellipse(262, 468, 21, 30, (86, 140, 96))
    c.ellipse(398, 468, 21, 30, (86, 140, 96))
    c.ellipse(262, 468, 10, 20, INK)
    c.ellipse(398, 468, 10, 20, INK)
    c.ellipse(270, 452, 8, 10, CREAM)
    c.ellipse(406, 452, 8, 10, CREAM)
    c.arc(262, 404, 44, 26, 200, 340, 9, FUR_DARK)  # raised brows
    c.arc(398, 404, 44, 26, 200, 340, 9, FUR_DARK)
    c.polygon([(316, 516), (344, 516), (330, 534)], PINK)  # nose
    c.arc(330, 536, 30, 22, 20, 160, 7, INK)  # small, blameless mouth
    for side in (-1, 1):  # whiskers, perfectly symmetrical
        for i, dy in enumerate((-14, 2, 18)):
            c.stroke(330 + side * 56, 528 + dy,
                     330 + side * 168, 512 + dy * 2, 5, CREAM)
    c.ellipse(212, 524, 28, 16, (244, 188, 188))  # blush
    c.ellipse(448, 524, 28, 16, (244, 188, 188))
    # The halo. Case closed.
    c.arc(330, 252, 104, 30, 0, 360, 15, GOLD)
    return c


def main():
    data = png_bytes(draw().downscale())
    if len(data) > 1_048_576:
        raise ValueError(f"PNG is {len(data)} bytes, gate is at most 1 MiB")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=out_dir, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, os.path.join(out_dir, "entry.png"))
    except BaseException:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


if __name__ == "__main__":
    main()
