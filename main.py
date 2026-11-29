"""THE WORLD TODAY - one-day world news front page, Saturday 28 November 2026.

Renders a dense newspaper front page (1024x1024 PNG) from the embedded
stories.json and writes it to /output/entry.png (or MAKEFUN_OUTPUT_DIR).
Pure Python standard library only: no Pillow, no network, no clock, no
randomness, so two runs in the grader's sandbox write byte-identical output.
Text uses a built-in 5x7 bitmap font drawn pixel by pixel.
"""

import json
import os
import struct
import zlib
from pathlib import Path

W, H = 1024, 1024
MARGIN = 26
COL_W = 314
GUTTER = 15
COL_X = [MARGIN, MARGIN + COL_W + GUTTER, MARGIN + 2 * (COL_W + GUTTER)]
GRID_TOP = 254
GRID_BOTTOM = 940

PAPER = (248, 244, 233)
INK = (17, 17, 17)
RED = (178, 34, 34)
DARK = (26, 26, 26)
GREY = (90, 86, 76)
RULE = (120, 114, 100)
GOLD = (232, 200, 90)

ROOT = Path(__file__).resolve().parent


# 5x7 bitmap font: each glyph is 7 rows of 5 bits, row-major, no spacing.
# Lowercase renders as uppercase; anything unlisted renders blank.
GLYPHS = {
    "A": "01110100011000111111100011000110001",
    "B": "11110100011000111110100011000111110",
    "C": "01110100011000010000100001000101110",
    "D": "11110100011000110001100011000111110",
    "E": "11111100001000011110100001000011111",
    "F": "11111100001000011110100001000010000",
    "G": "01110100011000010111100011000101111",
    "H": "10001100011000111111100011000110001",
    "I": "01110001000010000100001000010001110",
    "J": "00111000100001000010000101001001100",
    "K": "10001100101010011000101001001010001",
    "L": "10000100001000010000100001000011111",
    "M": "10001110111010110101100011000110001",
    "N": "10001110011010110011100011000110001",
    "O": "01110100011000110001100011000101110",
    "P": "11110100011000111110100001000010000",
    "Q": "01110100011000110001101011001001101",
    "R": "11110100011000111110101001001010001",
    "S": "01111100001000001110000010000111110",
    "T": "11111001000010000100001000010000100",
    "U": "10001100011000110001100011000101110",
    "V": "10001100011000110001100010101000100",
    "W": "10001100011000110101101011101110001",
    "X": "10001100010101000100010101000110001",
    "Y": "10001100010101000100001000010000100",
    "Z": "11111000010001000100010001000011111",
    "0": "01110100011001110101110011000101110",
    "1": "00100011000010000100001000010001110",
    "2": "01110100010000100110010001000011111",
    "3": "11111000100010000010000011000101110",
    "4": "00010001100101010010111110001000010",
    "5": "11111100001111000001000011000101110",
    "6": "00110010001000011110100011000101110",
    "7": "11111000010001000100010000100001000",
    "8": "01110100011000101110100011000101110",
    "9": "01110100011000101111000010001001100",
    " ": "00000000000000000000000000000000000",
    ".": "00000000000000000000000000110001100",
    ",": "00000000000000000000011000010001000",
    ":": "00000011000110000000011000110000000",
    ";": "00000011000110000000011000010001000",
    "!": "00100001000010000100001000000000100",
    "?": "01110100010000100110001000000000100",
    "-": "00000000000000001110000000000000000",
    "'": "00100001000100000000000000000000000",
    '"': "01010010100000000000000000000000000",
    "(": "00010001000100001000010000010000010",
    ")": "01000001000001000010000100010001000",
    "%": "11001110100001000100010000101110011",
    "$": "00100011111010001110001011111000100",
    "/": "00001000100001000100010000100010000",
    "&": "01100100101010001000101011001001101",
    "+": "00000001000010001110001000010000000",
    "=": "00000000001111100000111110000000000",
}


def glyph_rows(ch):
    bits = GLYPHS.get(ch.upper(), GLYPHS[" "])
    return [bits[r * 5:(r + 1) * 5] for r in range(7)]


class Font:
    """Bitmap font at an integer scale; advance is 6 * scale px."""

    def __init__(self, scale):
        self.scale = scale

    def getlength(self, text):
        return max(0, len(text) * 6 * self.scale - self.scale)


def font(size):
    # Title 7, section/headline/date 2, body 1.
    if size >= 50:
        return Font(7)
    if size >= 12:
        return Font(2)
    return Font(1)


F_TITLE = font(54)
F_DATE = font(15)
F_KICKER = font(13)
F_LEAD = font(23)
F_TIME = font(11)
F_SECT = font(13)
F_HEAD = font(12)
F_SUM = font(10)
F_FOOT = font(11)


def wrap(text, fnt, width):
    """Greedy word wrap; returns a list of lines that fit in width px."""
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if fnt.getlength(trial) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


class Canvas:
    """RGB pixel buffer; origin is the top-left."""

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, color):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def fill_rect(self, x0, y0, x1, y1, color):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        for yy in range(max(0, y0), min(self.h, y1 + 1)):
            base = yy * self.w
            for xx in range(max(0, x0), min(self.w, x1 + 1)):
                i = (base + xx) * 3
                self.px[i:i + 3] = bytes(color)


class Draw:
    """Minimal draw adapter over a Canvas (text/line/rect/ellipse)."""

    def __init__(self, canvas):
        self.cv = canvas

    def text(self, xy, s, fnt, fill):
        x, y = xy
        scale = fnt.scale
        for ch in s:
            for r, row in enumerate(glyph_rows(ch)):
                for c, bit in enumerate(row):
                    if bit == "1":
                        self.cv.fill_rect(x + c * scale, y + r * scale,
                                          x + c * scale + scale - 1,
                                          y + r * scale + scale - 1, fill)
            x += 6 * scale

    def line(self, xy, fill, width=1):
        x0, y0, x1, y1 = xy
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err, x, y = dx - dy, x0, y0
        half = width // 2
        while True:
            self.cv.fill_rect(x - half, y - half, x - half + width - 1,
                              y - half + width - 1, fill)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def rectangle(self, xy, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = xy
        if fill is not None:
            self.cv.fill_rect(x0, y0, x1, y1, fill)
        if outline is not None:
            for w in range(width):
                self.cv.fill_rect(x0 + w, y0 + w, x1 - w, y0 + w, outline)
                self.cv.fill_rect(x0 + w, y1 - w, x1 - w, y1 - w, outline)
                self.cv.fill_rect(x0 + w, y0 + w, x0 + w, y1 - w, outline)
                self.cv.fill_rect(x1 - w, y0 + w, x1 - w, y1 - w, outline)

    def ellipse(self, xy, outline=None, fill=None, width=1):
        x0, y0, x1, y1 = xy
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        rx = (x1 - x0) / 2.0
        ry = (y1 - y0) / 2.0
        if rx <= 0 or ry <= 0:
            return
        for yy in range(y0, y1 + 1):
            for xx in range(x0, x1 + 1):
                q = ((xx + 0.5 - cx) / rx) ** 2 + ((yy + 0.5 - cy) / ry) ** 2
                if fill is not None and q <= 1.0:
                    self.cv.set(xx, yy, fill)
                elif outline is not None:
                    band = max(1.0 / rx, 1.0 / ry) * width
                    if abs(q - 1.0) <= band:
                        self.cv.set(xx, yy, outline)

    def point(self, xy, fill):
        self.cv.set(xy[0], xy[1], fill)


def png_bytes(cv):
    """Deterministic 8-bit RGB PNG: filter-0 rows, zlib level 6."""
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    data = zlib.compress(bytes(raw), 6)

    def chunk(kind, payload):
        out = struct.pack(">I", len(payload)) + kind + payload
        return out + struct.pack(">I", zlib.crc32(kind + payload)
                                 & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", data) + chunk(b"IEND", b""))


def draw_globe(d, cx, cy, r):
    """Small vector globe: circle, meridians, parallels, red dots."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=INK, width=2)
    d.ellipse([cx - r // 2, cy - r, cx + r // 2, cy + r], outline=INK, width=1)
    d.ellipse([cx - r, cy - r // 3, cx + r, cy + r // 3], outline=INK, width=1)
    d.line([cx - r, cy, cx + r, cy], fill=INK, width=1)
    d.line([cx, cy - r, cx, cy + r], fill=INK, width=1)
    for dx, dy in ((-14, -12), (10, -16), (16, 10), (-12, 14), (0, 0)):
        d.ellipse([cx + dx - 2, cy + dy - 2, cx + dx + 2, cy + dy + 2],
                  fill=RED)


def draw_skyline(d, y0, y1):
    """City skyline silhouette across the footer band."""
    d.rectangle([0, y0, W, y1], fill=DARK)
    heights = [26, 40, 18, 48, 32, 22, 44, 16, 36, 28, 52, 20, 38, 24,
               46, 30, 18, 42, 26, 34, 22, 48, 28, 36, 18, 40, 24, 30]
    x, i = 0, 0
    while x < W:
        bw = 30 + (i * 7) % 18
        bh = heights[i % len(heights)]
        d.rectangle([x, y1 - bh, x + bw, y1], fill=(58, 58, 58))
        for wy in range(y1 - bh + 5, y1 - 4, 9):
            for wx in range(x + 5, x + bw - 4, 9):
                d.rectangle([wx, wy, wx + 3, wy + 4], fill=GOLD)
        x += bw + 6
        i += 1


def draw_stadium(d, x, y, w):
    """Small stadium bowl: tiered stands, pitch line, ball."""
    d.rectangle([x, y, x + w, y + 40], outline=INK, width=2)
    d.line([x, y + 12, x + w, y + 12], fill=GREY, width=1)
    d.line([x, y + 24, x + w, y + 24], fill=GREY, width=1)
    for tx in range(x + 10, x + w - 8, 18):
        d.line([tx, y + 2, tx, y + 10], fill=GREY, width=1)
        d.line([tx, y + 14, tx, y + 22], fill=GREY, width=1)
    d.ellipse([x + w // 2 - 8, y + 27, x + w // 2 + 8, y + 39],
              outline=INK, width=2)
    d.point((x + w // 2, y + 33), fill=INK)
    d.text((x, y + 46), "SPORT IN BRIEF", F_KICKER, INK)


def draw_ballot(d, x, y, w):
    """Small ballot box: box, slot, paper slip, tick."""
    d.rectangle([x + 20, y + 14, x + w - 20, y + 40], outline=INK, width=2)
    d.line([x + 30, y + 14, x + w - 30, y + 14], fill=INK, width=2)
    d.rectangle([x + w // 2 - 4, y, x + w // 2 + 4, y + 16], fill=PAPER,
                outline=INK, width=1)
    d.line([x + w // 2 - 2, y + 8, x + w // 2 + 1, y + 12], fill=RED,
           width=2)
    d.line([x + w // 2 + 1, y + 12, x + w // 2 + 8, y + 2], fill=RED,
           width=2)
    d.text((x, y + 46), "VOTERS DECIDE", F_KICKER, INK)


def main():
    data = json.loads((ROOT / "stories.json").read_text(encoding="utf-8"))
    img = Canvas(W, H, PAPER)
    d = Draw(img)

    # --- masthead ------------------------------------------------------
    draw_globe(d, 66, 50, 32)
    title = data["masthead"]
    tw = F_TITLE.getlength(title)
    d.text(((W - tw) / 2, 14), title, F_TITLE, INK)
    d.text((W - MARGIN - 168, 30), "No. 332", F_KICKER, GREY)
    d.text((W - MARGIN - 168, 50), "PRICE: ONE DAY", F_KICKER,
           GREY)
    d.line([MARGIN, 96, W - MARGIN, 96], fill=INK, width=2)
    dateline = data["dateline"]
    dw = F_DATE.getlength(dateline)
    d.text(((W - dw) / 2, 104), dateline, F_DATE, INK)
    d.line([MARGIN, 128, W - MARGIN, 128], fill=INK, width=1)

    # --- lead story ----------------------------------------------------
    lead = data["lead"]
    d.text((MARGIN, 138), lead["kicker"], F_KICKER, RED)
    y = 158
    for line in wrap(lead["headline"], F_LEAD, W - 2 * MARGIN):
        d.text((MARGIN, y), line, F_LEAD, INK)
        y += 27
    for line in wrap(lead["summary"], F_SUM, W - 2 * MARGIN)[:2]:
        d.text((MARGIN, y + 2), line, F_SUM, INK)
        y += 12
    d.line([MARGIN, 208, W - MARGIN, 208], fill=INK, width=1)

    # --- UTC timeline strip --------------------------------------------
    d.rectangle([0, 216, W, 244], fill=DARK)
    parts = ["%s  %s" % (t, e) for t, e in data["timeline"]]
    strip = "  -  ".join(parts)
    sw = F_TIME.getlength(strip)
    d.text(((W - sw) / 2, 223), strip, F_TIME,
           (248, 244, 233))

    # --- story columns --------------------------------------------------
    for ci, column in enumerate(data["columns"]):
        x = COL_X[ci]
        y = GRID_TOP
        for section in column["sections"]:
            d.text((x, y), section["name"], F_SECT, RED)
            y += 17
            d.line([x, y, x + COL_W, y], fill=RULE, width=1)
            y += 6
            for story in section["stories"]:
                head = (story["tag"] + " - " + story["headline"]
                        if story["tag"] else story["headline"])
                head_lines = wrap(head, F_HEAD, COL_W)[:2]
                sum_lines = wrap(story["summary"], F_SUM, COL_W)[:2]
                for line in head_lines:
                    d.text((x, y), line, F_HEAD, INK)
                    y += 14
                for line in sum_lines:
                    d.text((x, y), line, F_SUM, (40, 40, 40))
                    y += 10
                y += 4
        if y > GRID_BOTTOM:
            raise SystemExit("column %d overflows grid by %d px"
                             % (ci, y - GRID_BOTTOM))
        if ci == 0 and y < GRID_BOTTOM - 70:
            draw_ballot(d, x, y + 8, COL_W)
        if ci == 2 and y < GRID_BOTTOM - 70:
            draw_stadium(d, x, y + 8, COL_W)

    # --- footer: skyline + date check -----------------------------------
    draw_skyline(d, 946, 978)
    foot_lines = wrap(data["footer"], F_FOOT, W - 2 * MARGIN)
    y = 984
    for line in foot_lines:
        fw = F_FOOT.getlength(line)
        d.text(((W - fw) / 2, y), line, F_FOOT, GREY)
        y += 15

    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "entry.png"), "wb") as f:
        f.write(png_bytes(img))


if __name__ == "__main__":
    main()
