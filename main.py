#!/usr/bin/env python3
"""Sum up 6 December 2026's world news in one image.

A pure-stdlib Python program: it rasterises a newspaper front page
(masthead, six story panels, footer) onto a 1024x1024 canvas and writes
it as a PNG with a small hand-rolled encoder (zlib + struct only).
No network, no files read, no randomness: every run writes identical bytes.
"""
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- font
# 5x7 bitmap font. Each glyph is 7 rows of 5 cells; '#' is ink, '.' blank.
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    ':': ("00000", "01100", "00000", "00000", "01100", "00000", "00000"),
    ';': ("00000", "01100", "00000", "01100", "01100", "00100", "01000"),
    '#': ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    '@': ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    '*': ("00000", "00100", "10101", "01110", "10101", "00100", "00000"),
}

# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg) * (w * h)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = c

    def rect(self, x, y, w, h, c):
        for yy in range(max(0, y), min(self.h, y + h)):
            base = (yy * self.w + max(0, x)) * 3
            for xx in range(max(0, x), min(self.w, x + w)):
                self.px[base:base + 3] = c
                base += 3

    def circle(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, c)

    def ring(self, cx, cy, r, t, c):
        for yy in range(cy - r - t, cy + r + t + 1):
            for xx in range(cx - r - t, cx + r + t + 1):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if r - t <= d <= r:
                    self.set(xx, yy, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = x1 - x0, y1 - y0
        steps = max(abs(dx), abs(dy), 1)
        for i in range(steps + 1):
            x = round(x0 + dx * i / steps)
            y = round(y0 + dy * i / steps)
            for a in range(-(t // 2), t // 2 + 1):
                for b in range(-(t // 2), t // 2 + 1):
                    self.set(x + a, y + b, c)

    def tri(self, ax, ay, bx, by, cx, cy, c):
        minx, maxx = max(0, min(ax, bx, cx)), min(self.w - 1, max(ax, bx, cx))
        miny, maxy = max(0, min(ay, by, cy)), min(self.h - 1, max(ay, by, cy))
        def sign(x1, y1, x2, y2, x3, y3):
            return (x1 - x3) * (y2 - y3) - (x2 - x3) * (y1 - y3)
        d = sign(ax, ay, bx, by, cx, cy)
        if d == 0:
            return
        for yy in range(miny, maxy + 1):
            for xx in range(minx, maxx + 1):
                s1 = sign(xx, yy, ax, ay, bx, by)
                s2 = sign(xx, yy, bx, by, cx, cy)
                s3 = sign(xx, yy, cx, cy, ax, ay)
                neg = (d < 0)
                if (s1 <= 0 if neg else s1 >= 0) and \
                   (s2 <= 0 if neg else s2 >= 0) and \
                   (s3 <= 0 if neg else s3 >= 0):
                    self.set(xx, yy, c)

    def text(self, x, y, s, scale, c):
        cx = x
        for ch in s:
            g = FONT.get(ch.upper(), FONT[' '])
            for row in range(7):
                for col in range(5):
                    if g[row][col] == '1':
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, c)
            cx += 6 * scale
        return cx

    def text_w(self, s, scale):
        return len(s) * 6 * scale - scale

    def wrap(self, s, scale, max_w):
        words, lines, cur = s.split(' '), [], ''
        for wd in words:
            trial = (cur + ' ' + wd).strip()
            if self.text_w(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        return lines

    def para(self, x, y, s, scale, c, max_w, leading):
        yy = y
        for ln in self.wrap(s, scale, max_w):
            self.text(x, yy, ln, scale, c)
            yy += leading
        return yy

# ---------------------------------------------------------------- colours
WHITE = bytes((255, 255, 255))
PAPER = bytes((250, 248, 242))
INK = bytes((20, 24, 34))
GREY = bytes((90, 96, 110))
NAVY = bytes((20, 33, 61))
GOLD = bytes((252, 163, 17))
RED = bytes((192, 57, 43))
TEAL = bytes((17, 122, 101))
PURPLE = bytes((125, 60, 152))
AMBER = bytes((185, 119, 14))
STEEL = bytes((46, 90, 136))
LIGHT = bytes((232, 236, 242))
ORANGE = bytes((230, 126, 34))
YELLOW = bytes((241, 196, 15))
BLUE = bytes((41, 128, 185))
GREEN = bytes((39, 174, 96))

# ---------------------------------------------------------------- pictograms
def pic_court(cv, cx, cy, c):
    # Courthouse: pediment triangle, three columns, base.
    cv.tri(cx - 34, cy - 6, cx + 34, cy - 6, cx, cy - 38, c)
    for dx in (-24, 0, 24):
        cv.rect(cx + dx - 5, cy - 4, 10, 34, c)
    cv.rect(cx - 38, cy + 32, 76, 7, c)
    cv.rect(cx - 30, cy - 44, 60, 6, c)

def pic_flame(cv, cx, cy):
    # Tunnel arch + flame.
    cv.ring(cx, cy + 6, 40, 6, GREY)
    cv.rect(cx - 46, cy + 6, 92, 6, GREY)
    cv.tri(cx - 16, cy + 30, cx + 16, cy + 30, cx, cy - 34, ORANGE)
    cv.tri(cx - 9, cy + 30, cx + 9, cy + 30, cx, cy - 12, YELLOW)
    cv.tri(cx - 26, cy + 30, cx - 4, cy + 30, cx - 15, cy - 8, RED)

def pic_mountain(cv, cx, cy, c):
    # Two peaks + a pickaxe.
    cv.tri(cx - 42, cy + 30, cx - 2, cy + 30, cx - 22, cy - 26, c)
    cv.tri(cx - 14, cy + 30, cx + 42, cy + 30, cx + 14, cy - 34, GREY)
    cv.tri(cx + 6, cy - 26, cx + 22, cy - 26, cx + 14, cy - 34, WHITE)
    cv.line(cx - 30, cy - 30, cx + 26, cy + 26, AMBER, 4)
    cv.line(cx - 30, cy - 30, cx - 44, cy - 16, AMBER, 4)
    cv.line(cx - 30, cy - 30, cx - 16, cy - 44, AMBER, 4)

def pic_jet(cv, cx, cy):
    # Jet flying right over three waves.
    cv.tri(cx - 40, cy - 6, cx - 40, cy + 6, cx + 34, cy, STEEL)
    cv.tri(cx - 8, cy, cx + 6, cy, cx - 2, cy - 22, STEEL)
    cv.tri(cx - 8, cy, cx + 6, cy, cx - 2, cy + 22, STEEL)
    cv.tri(cx - 40, cy - 6, cx - 28, cy, cx - 40, cy + 6, NAVY)
    cv.tri(cx - 40, cy - 6, cx - 30, cy - 18, cx - 34, cy - 2, NAVY)
    for wy in (cy + 30, cy + 38):
        for k in range(3):
            x0 = cx - 42 + k * 30
            cv.line(x0, wy, x0 + 10, wy - 6, BLUE, 3)
            cv.line(x0 + 10, wy - 6, x0 + 20, wy, BLUE, 3)

def pic_burst(cv, cx, cy):
    # Explosion starburst in yellow/orange with a blue shield below.
    import math
    for k in range(12):
        a = math.pi * 2 * k / 12
        r = 40 if k % 2 == 0 else 18
        a2 = math.pi * 2 * (k + 1) / 12
        r2 = 40 if (k + 1) % 2 == 0 else 18
        cv.tri(cx, cy - 6,
               round(cx + r * math.cos(a)), round(cy - 6 + r * math.sin(a)),
               round(cx + r2 * math.cos(a2)), round(cy - 6 + r2 * math.sin(a2)),
               YELLOW if k % 2 == 0 else ORANGE)
    cv.circle(cx, cy - 6, 12, RED)
    cv.rect(cx - 26, cy + 22, 52, 16, BLUE)
    cv.tri(cx - 26, cy + 38, cx + 26, cy + 38, cx, cy + 52, BLUE)

def pic_podium(cv, cx, cy, c):
    # Podium with microphone and a star above.
    cv.tri(cx - 30, cy + 34, cx + 30, cy + 34, cx + 18, cy - 6, c)
    cv.tri(cx - 30, cy + 34, cx + 30, cy + 34, cx - 18, cy - 6, c)
    cv.rect(cx - 30, cy + 34, 60, 6, NAVY)
    cv.line(cx, cy - 6, cx, cy - 26, INK, 3)
    cv.circle(cx, cy - 30, 6, INK)
    import math
    for k in range(5):
        a = -math.pi / 2 + k * 2 * math.pi / 5
        a2 = -math.pi / 2 + (k + 0.5) * 2 * math.pi / 5
        cv.tri(cx, cy - 52,
               round(cx + 12 * math.cos(a)), round(cy - 52 + 12 * math.sin(a)),
               round(cx + 5 * math.cos(a2)), round(cy - 52 + 5 * math.sin(a2)),
               GOLD)

# ---------------------------------------------------------------- stories
# Each story: (kicker, kicker colour, headline, summary, pictogram)
STORIES = [
    ("UNITED STATES", NAVY,
     "FORT HOOD SHOOTER EXECUTED",
     "Nidal Hasan, who killed 13 people in 2009, is executed by firing "
     "squad at Fort Hood, Texas.",
     lambda cv, x, y: pic_court(cv, x, y, NAVY)),
    ("CHINA", RED,
     "TUNNEL FIRE KILLS 26",
     "A truck catches fire inside a Fujian expressway tunnel; 26 people "
     "die in the blaze.",
     lambda cv, x, y: pic_flame(cv, x, y)),
    ("PAKISTAN", PURPLE,
     "MINE ATTACK KILLS 8",
     "Militants storm the Reko Diq mine; eight are killed, including three "
     "foreigners.",
     lambda cv, x, y: pic_mountain(cv, x, y, PURPLE)),
    ("THE GULF", TEAL,
     "US JET DOWN NEAR HORMUZ",
     "A US F-16 sends a distress call over the Strait of Hormuz and diverts "
     "to the UAE; the pilot is safe.",
     lambda cv, x, y: pic_jet(cv, x, y)),
    ("UKRAINE", AMBER,
     "RUSSIAN DEAD TOP 600,000",
     "Britain's MI6 chief says over 600,000 Russian troops have been "
     "killed; Russian strikes kill 25 in Ukraine.",
     lambda cv, x, y: pic_burst(cv, x, y)),
    ("WASHINGTON", STEEL,
     "WALTZ TO BE PRESS SECRETARY",
     "Trump names UN ambassador Mike Waltz as White House press secretary, "
     "starting 1 January.",
     lambda cv, x, y: pic_podium(cv, x, y, STEEL)),
]

# ---------------------------------------------------------------- layout
def draw():
    cv = Canvas(W, H, PAPER)
    # Masthead.
    cv.rect(0, 0, W, 148, NAVY)
    cv.rect(0, 148, W, 6, GOLD)
    title = "THE WORLD IN ONE IMAGE"
    tw = cv.text_w(title, 6)
    cv.text((W - tw) // 2, 26, title, 6, WHITE)
    sub = "SUNDAY 6 DECEMBER 2026"
    sw = cv.text_w(sub, 4)
    cv.text((W - sw) // 2, 96, sub, 4, GOLD)
    # Story grid: 2 columns x 3 rows.
    px, py, pw, ph, gap = 16, 170, 488, 258, 16
    for i, (kick, kcol, head, summ, pic) in enumerate(STORIES):
        x = px + (i % 2) * (pw + gap)
        y = py + (i // 2) * (ph + gap)
        cv.rect(x, y, pw, ph, WHITE)
        cv.rect(x, y, pw, 4, kcol)
        cv.rect(x, y + 4, pw, 30, kcol)
        cv.text(x + 14, y + 11, kick, 2, WHITE)
        # Pictogram in a tinted circle.
        cx, cy = x + 76, y + 148
        cv.circle(cx, cy, 56, LIGHT)
        cv.ring(cx, cy, 56, 3, kcol)
        pic(cv, cx, cy)
        # Headline + summary to the right of the pictogram.
        tx = x + 150
        tw2 = pw - 150 - 16
        yy = y + 48
        for ln in cv.wrap(head, 3, tw2):
            cv.text(tx, yy, ln, 3, INK)
            yy += 26
        yy += 6
        cv.para(tx, yy, summ, 2, GREY, tw2, 19)
    # Footer.
    fy = py + 3 * ph + 2 * gap + 8
    cv.rect(16, fy, W - 32, 3, NAVY)
    foot = "REPORTED 6 DECEMBER 2026 - REUTERS - AP - BBC - AL JAZEERA - CNN"
    fw = cv.text_w(foot, 2)
    cv.text((W - fw) // 2, fy + 12, foot, 2, GREY)
    return cv

# ---------------------------------------------------------------- PNG encode
def png_bytes(cv):
    raw = bytearray()
    for yy in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[yy * cv.w * 3:(yy + 1) * cv.w * 3]
    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))

def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(draw())
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes, %dx%d)" % (path, len(data), W, H))

if __name__ == "__main__":
    main()
