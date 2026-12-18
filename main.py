#!/usr/bin/env python3
"""The world's most useless alarm clock vs. an extremely sleepy orange cat.

No text anywhere: the joke is told with shaking bells, sound waves, sweat
drops, and one blissfully unbothered cat. Standard library only; shapes are
rasterised at 2x, downsampled to 1024x1024, and PNG-encoded by hand.
"""
import math
import os
import struct
import zlib

SIZE = 1024
SS = 2


def rgb(s):
    return tuple(int(s[i:i + 2], 16) for i in (1, 3, 5))


class Painter:
    def __init__(self):
        self.n = SIZE * SS
        self.px = bytearray(self.n * self.n * 3)
        self._tables = {}

    def _row(self, y, x0, x1, col, alpha=255):
        if not 0 <= y < self.n:
            return
        x0, x1 = max(0, x0), min(self.n - 1, x1)
        if x1 < x0:
            return
        i = (y * self.n + x0) * 3
        cnt = x1 - x0 + 1
        if alpha >= 255:
            self.px[i:i + cnt * 3] = bytes(col) * cnt
        else:
            # per-channel 256-entry blend tables, applied at C speed
            key = (col, alpha)
            tables = self._tables.get(key)
            if tables is None:
                a = alpha / 255.0
                tables = [bytes(int(v * (1 - a) + col[ch] * a) for v in range(256))
                          for ch in range(3)]
                self._tables[key] = tables
            seg = bytes(self.px[i:i + cnt * 3])
            out = bytearray(cnt * 3)
            for ch in range(3):
                out[ch::3] = seg[ch::3].translate(tables[ch])
            self.px[i:i + cnt * 3] = out

    def backdrop(self, top, bottom):
        for y in range(self.n):
            t = y / (self.n - 1)
            self._row(y, 0, self.n - 1,
                      tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))

    def box(self, x, y, w, h, col, alpha=255, r=0):
        for yy in range(int(y * SS), int((y + h) * SS)):
            inset = 0.0
            if r:
                cy = yy / SS
                edge = (y + r) - cy if cy < y + r else cy - (y + h - r)
                if edge > 0:
                    inset = r - math.sqrt(max(0.0, r * r - edge * edge))
            self._row(yy, int((x + inset) * SS), int((x + w - inset) * SS) - 1, col, alpha)

    def oval(self, cx, cy, rx, ry, col, alpha=255):
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            t = ((yy / SS) - cy) / ry
            if abs(t) <= 1:
                dx = rx * math.sqrt(1 - t * t)
                self._row(yy, int((cx - dx) * SS), int((cx + dx) * SS), col, alpha)

    def disc(self, cx, cy, r, col, alpha=255):
        self.oval(cx, cy, r, r, col, alpha)

    def shape(self, pts, col, alpha=255):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            cy, xs = yy / SS, []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= cy < y2) or (y2 <= cy < y1):
                    xs.append(x1 + (cy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._row(yy, int(xs[i] * SS), int(xs[i + 1] * SS), col, alpha)

    def stroke(self, x1, y1, x2, y2, w, col, alpha=255):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS))
        for i in range(steps + 1):
            t = i / steps
            self.disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, col, alpha)

    def curve(self, pts, w, col, alpha=255):
        for i in range(len(pts) - 1):
            self.stroke(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, col, alpha)

    def arc(self, cx, cy, r, a0, a1, w, col, alpha=255):
        steps = max(10, int(abs(a1 - a0) * r))
        self.curve([(cx + r * math.cos(a0 + (a1 - a0) * i / steps),
                     cy + r * math.sin(a0 + (a1 - a0) * i / steps))
                    for i in range(steps + 1)], w, col, alpha)

    def sparkle(self, cx, cy, r, col, alpha=255):
        pts = []
        for i in range(8):
            a = i / 8 * math.tau - math.pi / 2
            rr = r if i % 2 == 0 else r * 0.32
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        self.shape(pts, col, alpha)

    def drop(self, cx, cy, s, col, alpha=255):
        self.shape([(cx, cy - s), (cx + s * 0.62, cy + s * 0.35),
                    (cx - s * 0.62, cy + s * 0.35)], col, alpha)
        self.disc(cx, cy + s * 0.35, s * 0.62, col, alpha)

    def export(self, path):
        raw = bytearray()
        for y in range(SIZE):
            raw.append(0)
            for x in range(SIZE):
                acc = [0, 0, 0]
                for dy in range(SS):
                    base = ((y * SS + dy) * self.n + x * SS) * 3
                    for dx in range(SS):
                        j = base + dx * 3
                        for ch in range(3):
                            acc[ch] += self.px[j + ch]
                raw += bytes(v // (SS * SS) for v in acc)

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data
                    + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

        blob = (b"\x89PNG\r\n\x1a\n"
                + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
                + chunk(b"IEND", b""))
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(blob)


NAVY, NAVY_L = rgb("#1e2a52"), rgb("#3d4f86")
FLOOR, RUG, RUG_D = rgb("#4a3560"), rgb("#7a4a72"), rgb("#5e3758")
CREAM, INK, WHITE = rgb("#fff3d6"), rgb("#23283d"), rgb("#ffffff")
RED, RED_D, GOLD = rgb("#e84a4a"), rgb("#b92f35"), rgb("#ffc94d")
ORANGE, ORANGE_D, ORANGE_L = rgb("#f59a3c"), rgb("#d97726"), rgb("#ffc078")
PINK, BLUE_DROP = rgb("#f6a08e"), rgb("#7fd4f2")


def bedroom(p):
    p.backdrop(NAVY, NAVY_L)
    # stars on the wall / through the window
    for sx, sy, sr in [(90, 90, 12), (210, 150, 9), (330, 80, 11), (470, 130, 8),
                       (590, 70, 10), (120, 300, 8), (430, 250, 7)]:
        p.sparkle(sx, sy, sr, rgb("#ffe9a8"), 200)
    # round window with moon, top right
    p.disc(812, 196, 138, rgb("#8a6a4a"))
    p.disc(812, 196, 120, rgb("#16224a"))
    for sx, sy in [(750, 130), (880, 120), (760, 260), (905, 235)]:
        p.sparkle(sx, sy, 10, rgb("#ffe9a8"))
    p.disc(848, 176, 52, rgb("#ffe9a8"))
    p.disc(826, 162, 46, rgb("#16224a"))  # crescent bite
    p.stroke(812, 76, 812, 316, 10, rgb("#8a6a4a"))
    p.stroke(692, 196, 932, 196, 10, rgb("#8a6a4a"))
    # picture frame knocked crooked by all the ringing
    p.shape([(408, 128), (552, 104), (572, 232), (428, 256)], rgb("#8a6a4a"))
    p.shape([(428, 142), (536, 124), (550, 216), (442, 234)], rgb("#2c3a6e"))
    p.disc(478, 168, 20, rgb("#ffe9a8"))
    p.shape([(440, 228), (496, 172), (546, 210), (548, 220)], rgb("#7a4a72"))
    # floor + big round rug
    p.box(0, 806, 1024, 218, FLOOR)
    p.oval(590, 884, 430, 104, RUG_D)
    p.oval(590, 876, 410, 96, RUG)
    p.oval(590, 876, 320, 70, rgb("#8a5a82"))
    p.oval(250, 892, 180, 34, rgb("#000000"), 45)   # clock shadow
    p.oval(660, 880, 330, 52, rgb("#000000"), 45)   # cat shadow


def sound_waves(p):
    # huge effort, zero effect: short arcs bursting off the bells
    for r, a in [(30, 240), (58, 180)]:
        p.arc(150, 372, r, math.pi * 0.85, math.pi * 1.45, 11, GOLD, a)
        p.arc(330, 372, r, math.pi * 1.55, math.pi * 2.15, 11, GOLD, a)


def alarm_clock(p):
    cx, cy = 228, 566
    # braced legs, leaning into the shout
    p.stroke(cx - 62, cy + 128, cx - 108, cy + 238, 30, RED_D)
    p.stroke(cx + 66, cy + 128, cx + 44, cy + 240, 30, RED_D)
    p.oval(cx - 116, cy + 248, 44, 17, INK)
    p.oval(cx + 42, cy + 250, 44, 17, INK)
    # bells, mid-shake, with motion arcs
    for bx, tilt in [(cx - 118, -1), (cx + 118, 1)]:
        p.stroke(cx + tilt * 52, cy - 128, bx, cy - 168, 16, INK)
        p.oval(bx, cy - 182, 66, 44, GOLD)
        p.oval(bx - 18, cy - 198, 26, 15, rgb("#ffe29a"))
        p.arc(bx, cy - 182, 80, math.pi * 1.22, math.pi * 1.68, 8, WHITE, 150)
    # hammer between bells, blurred by speed
    for off in (-26, 0, 26):
        p.stroke(cx + off * 0.4, cy - 140, cx + off, cy - 196, 10, INK, 120 if off else 255)
    p.disc(cx, cy - 200, 19, RED)
    # body
    p.disc(cx, cy, 162, RED)
    p.disc(cx, cy, 162, RED_D, 0)
    p.arc(cx, cy, 150, 0.5, 2.4, 14, RED_D, 160)  # lower rim shade
    p.disc(cx, cy, 132, CREAM)
    # tick dots (no numerals, no text)
    for i in range(12):
        a = i / 12 * math.tau
        big = i % 3 == 0
        p.disc(cx + 112 * math.cos(a), cy + 112 * math.sin(a), 9 if big else 5, INK)
    # squeezed-shut straining eyes
    p.stroke(cx - 66, cy - 44, cx - 30, cy - 26, 13, INK)
    p.stroke(cx - 66, cy - 8, cx - 30, cy - 26, 13, INK)
    p.stroke(cx + 66, cy - 44, cx + 30, cy - 26, 13, INK)
    p.stroke(cx + 66, cy - 8, cx + 30, cy - 26, 13, INK)
    # wide-open shouting mouth
    p.oval(cx, cy + 52, 40, 48, rgb("#7a2430"))
    p.oval(cx, cy + 76, 26, 20, rgb("#e86a7a"))
    p.box(cx - 30, cy + 8, 60, 15, WHITE, r=6)  # top teeth
    # clock hands, small, pointing up-ish (morning!)
    p.stroke(cx, cy - 96, cx + 34, cy - 122, 9, RED_D)
    p.disc(cx, cy - 96, 10, RED_D)
    # both arms flailing in exasperation
    p.stroke(cx - 140, cy + 40, cx - 196, cy - 30, 30, RED_D)
    p.disc(cx - 200, cy - 40, 26, GOLD)
    p.stroke(cx + 138, cy + 30, cx + 168, cy - 66, 30, RED_D)
    p.disc(cx + 172, cy - 76, 25, GOLD)
    # sweat flying off from the effort
    for dx, dy, s in [(-196, -150, 22), (-228, -70, 18), (120, -250, 18),
                      (-160, -228, 16), (-40, -262, 15)]:
        p.drop(cx + dx, cy + dy, s, BLUE_DROP, 235)


def sleepy_cat(p):
    # curled body
    p.oval(676, 686, 308, 196, ORANGE)
    p.oval(700, 716, 230, 140, ORANGE_L, 120)
    # back stripes
    for sx, sy, ln in [(760, 540, 90), (850, 580, 96), (910, 650, 84), (700, 522, 74)]:
        p.arc(sx, sy + 60, 62, math.pi * 1.18, math.pi * 1.72, 17, ORANGE_D, 210)
    # tail wrapped around the front, striped, tip flicking zero times
    tail = [(930, 760), (880, 836), (760, 876), (620, 880), (500, 856)]
    p.curve(tail, 62, ORANGE)
    for tx, ty in [(872, 828), (782, 862), (682, 874)]:
        p.stroke(tx, ty - 26, tx + 8, ty + 26, 15, ORANGE_D, 220)
    p.disc(492, 852, 30, ORANGE)
    # hind paw sticking out
    p.oval(884, 826, 74, 40, ORANGE)
    for i in range(3):
        p.stroke(918 + i * 4, 806 + i * 18, 944, 810 + i * 18, 7, ORANGE_D)
    # head resting on front paws, facing the noise, utterly unbothered
    hx_, hy_ = 540, 588
    p.shape([(hx_ - 118, hy_ - 84), (hx_ - 96, hy_ - 196), (hx_ - 18, hy_ - 122)], ORANGE)
    p.shape([(hx_ + 118, hy_ - 84), (hx_ + 100, hy_ - 196), (hx_ + 20, hy_ - 122)], ORANGE)
    p.shape([(hx_ - 100, hy_ - 104), (hx_ - 92, hy_ - 164), (hx_ - 44, hy_ - 118)], PINK)
    p.shape([(hx_ + 100, hy_ - 104), (hx_ + 92, hy_ - 164), (hx_ + 44, hy_ - 118)], PINK)
    p.disc(hx_, hy_, 148, ORANGE)
    p.oval(hx_, hy_ + 62, 92, 66, rgb("#ffe3c2"))  # muzzle / chin cream
    # forehead stripes
    for off in (-44, 0, 44):
        p.stroke(hx_ + off, hy_ - 138, hx_ + off * 0.8, hy_ - 92, 14, ORANGE_D, 220)
    # cheek stripes
    for sgn in (-1, 1):
        p.stroke(hx_ + sgn * 138, hy_ + 6, hx_ + sgn * 96, hy_ + 18, 12, ORANGE_D, 200)
        p.stroke(hx_ + sgn * 132, hy_ + 44, hx_ + sgn * 94, hy_ + 48, 12, ORANGE_D, 200)
    # blissfully closed eyes (downward curves)
    p.arc(hx_ - 58, hy_ - 26, 30, math.pi * 0.12, math.pi * 0.88, 12, INK)
    p.arc(hx_ + 58, hy_ - 26, 30, math.pi * 0.12, math.pi * 0.88, 12, INK)
    # tiny nose + contented mouth
    p.shape([(hx_ - 15, hy_ + 34), (hx_ + 15, hy_ + 34), (hx_, hy_ + 52)], rgb("#e86a7a"))
    p.arc(hx_ - 18, hy_ + 48, 19, math.pi * 0.05, math.pi * 0.95, 8, INK)
    p.arc(hx_ + 18, hy_ + 48, 19, math.pi * 0.05, math.pi * 0.95, 8, INK)
    p.oval(hx_ - 96, hy_ + 44, 28, 16, PINK, 200)
    p.oval(hx_ + 96, hy_ + 44, 28, 16, PINK, 200)
    # whiskers, perfectly still
    for sgn in (-1, 1):
        for dy in (-8, 10, 28):
            p.stroke(hx_ + sgn * 70, hy_ + 38 + dy, hx_ + sgn * 168, hy_ + 26 + dy * 1.6,
                     5, WHITE, 200)
    # front paws tucked under chin
    p.oval(hx_ - 66, hy_ + 148, 66, 34, ORANGE)
    p.oval(hx_ + 66, hy_ + 148, 66, 34, ORANGE)
    for sgn in (-1, 1):
        for i in (-1, 0, 1):
            p.stroke(hx_ + sgn * 66 + i * 26, hy_ + 128, hx_ + sgn * 66 + i * 26,
                     hy_ + 156, 7, ORANGE_D)
    # one paw draped over the ear nearest the clock: the final insult
    p.stroke(hx_ - 52, hy_ - 44, hx_ - 104, hy_ - 112, 54, ORANGE)
    p.oval(hx_ - 108, hy_ - 118, 42, 36, ORANGE)
    p.arc(hx_ - 108, hy_ - 118, 40, math.pi * 0.9, math.pi * 1.7, 8, ORANGE_D, 200)
    for i in (-1, 0, 1):
        p.stroke(hx_ - 108 + i * 20, hy_ - 140, hx_ - 108 + i * 20, hy_ - 120, 7, ORANGE_D)
    # a teal blanket tucked over the cat's back half, patterned with moons
    p.shape([(692, 604), (788, 548), (902, 576), (962, 678), (938, 798),
             (802, 844), (708, 788), (678, 690)], rgb("#2ea8a0"))
    p.curve([(692, 604), (788, 548), (902, 576), (962, 678)], 12, rgb("#7fd4c9"))
    for mx, my in [(800, 660), (890, 720), (770, 770)]:
        p.disc(mx, my, 24, rgb("#ffe9a8"), 220)
        p.disc(mx - 11, my - 7, 20, rgb("#2ea8a0"), 255)
    p.arc(830, 700, 150, math.pi * 0.15, math.pi * 0.85, 10, rgb("#1c6f6e"), 160)
    # tail tip and hind paw stay poking out from under the blanket
    p.disc(492, 852, 30, ORANGE)
    p.oval(884, 826, 74, 40, ORANGE)
    for i in range(3):
        p.stroke(918 + i * 4, 806 + i * 18, 944, 810 + i * 18, 7, ORANGE_D)
    # gentle sleep puffs from the nose (not letters, just breath)
    for px_, py_, pr, pa in [(hx_ - 150, hy_ + 66, 13, 150), (hx_ - 188, hy_ + 48, 18, 105),
                              (hx_ - 234, hy_ + 24, 24, 65)]:
        p.disc(px_, py_, pr, WHITE, pa)


def main():
    p = Painter()
    bedroom(p)
    sleepy_cat(p)
    sound_waves(p)
    alarm_clock(p)
    out = os.environ.get("MAKEFUN_OUTPUT_DIR")
    path = os.path.join(out, "entry.png") if out else "/output/entry.png"
    try:
        p.export(path)
    except OSError:
        p.export(os.path.join(os.getcwd(), "entry.png"))


if __name__ == "__main__":
    main()
