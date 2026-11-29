"""THE WORLD TODAY - the world's news of Saturday 28 November 2026, one page.

A program that paints a dense newspaper front page (1024 by 1024 PNG)
from the 45 dated stories in stories.json and drops it at
/output/entry.png (or $MAKEFUN_OUTPUT_DIR when set). It uses only the
Python standard library, reads nothing but its own directory, and never
touches the network or the clock, so a second run in the grader's sandbox
writes exactly the same bytes as the first. Letters come from a tiny
5-by-7 dot font drawn pixel by pixel.
"""

import json
import os
import struct
import zlib

PAGE_W, PAGE_H = 1024, 1024
EDGE = 26
COLUMN_W = 314
GAP = 15
COLUMN_X = [EDGE, EDGE + COLUMN_W + GAP, EDGE + 2 * (COLUMN_W + GAP)]
GRID_Y = 254
GRID_END = 940

SHEET = (248, 244, 233)
INKC = (17, 17, 17)
REDC = (178, 34, 34)
DARKC = (26, 26, 26)
GREYC = (90, 86, 76)
RULEC = (120, 114, 100)
GOLDC = (232, 200, 90)

HERE = os.path.dirname(os.path.abspath(__file__))


# Dot font: every letter is seven rows of five dots, top row first.
# Small letters print as capitals; a missing character prints blank.
BITMAPS = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11111", "00010", "00100", "00010", "00001", "10001", "01110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ",": ["00000", "00000", "00000", "00000", "01100", "00100", "01000"],
    ":": ["00000", "01100", "01100", "00000", "01100", "01100", "00000"],
    ";": ["00000", "01100", "01100", "00000", "01100", "00100", "01000"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    "?": ["01110", "10001", "00001", "00110", "00100", "00000", "00100"],
    "-": ["00000", "00000", "00000", "01110", "00000", "00000", "00000"],
    "'": ["00100", "00100", "01000", "00000", "00000", "00000", "00000"],
    '"': ["01010", "01010", "00000", "00000", "00000", "00000", "00000"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    "%": ["11001", "11010", "00010", "00100", "01000", "01011", "10011"],
    "$": ["00100", "01111", "10100", "01110", "00101", "11110", "00100"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    "+": ["00000", "00100", "00100", "01110", "00100", "00100", "00000"],
    "=": ["00000", "00000", "11111", "00000", "11111", "00000", "00000"],
}


def rows(ch):
    """The seven dot-rows for one character, upper-cased first."""
    return BITMAPS.get(ch.upper(), BITMAPS[" "])


class Typeface:
    """One dot size: every letter advances 6 dots times the scale."""

    def __init__(self, scale):
        self.scale = scale

    def width(self, text):
        return max(0, len(text) * 6 * self.scale - self.scale)


def typeface(size):
    """Pick a dot scale from a point size: big title, mid heads, small body."""
    if size >= 50:
        return Typeface(7)
    if size >= 12:
        return Typeface(2)
    return Typeface(1)


TITLE_FACE = typeface(54)
DATE_FACE = typeface(15)
KICKER_FACE = typeface(13)
LEAD_FACE = typeface(23)
TIME_FACE = typeface(11)
SECT_FACE = typeface(13)
HEAD_FACE = typeface(12)
SUM_FACE = typeface(10)
FOOT_FACE = typeface(11)


def fit_words(text, face, width):
    """Break text into as few lines as fit, word by word, left aligned."""
    words = text.split()
    lines, current = [], ""
    for word in words:
        trial = word if not current else current + " " + word
        if face.width(trial) <= width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


class PixelMap:
    """A flat RGB canvas, three bytes a dot, clipped to its edges."""

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * h))

    def put(self, x, y, color):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def box(self, x0, y0, x1, y1, color):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        for yy in range(max(0, y0), min(self.h, y1 + 1)):
            base = yy * self.w
            for xx in range(max(0, x0), min(self.w, x1 + 1)):
                i = (base + xx) * 3
                self.px[i:i + 3] = bytes(color)


class Painter:
    """A tiny pen for the canvas: letters, strokes, boxes, ovals, dots."""

    def __init__(self, canvas):
        self.cv = canvas

    def show(self, xy, s, face, fill):
        x, y = xy
        scale = face.scale
        for ch in s:
            for r, row in enumerate(rows(ch)):
                for c, bit in enumerate(row):
                    if bit == "1":
                        self.cv.box(x + c * scale, y + r * scale,
                                    x + c * scale + scale - 1,
                                    y + r * scale + scale - 1, fill)
            x += 6 * scale

    def stroke(self, xy, fill, width=1):
        x0, y0, x1, y1 = xy
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err, x, y = dx - dy, x0, y0
        half = width // 2
        while True:
            self.cv.box(x - half, y - half, x - half + width - 1,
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

    def frame(self, xy, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = xy
        if fill is not None:
            self.cv.box(x0, y0, x1, y1, fill)
        if outline is not None:
            for w in range(width):
                self.cv.box(x0 + w, y0 + w, x1 - w, y0 + w, outline)
                self.cv.box(x0 + w, y1 - w, x1 - w, y1 - w, outline)
                self.cv.box(x0 + w, y0 + w, x0 + w, y1 - w, outline)
                self.cv.box(x1 - w, y0 + w, x1 - w, y1 - w, outline)

    def oval(self, xy, outline=None, fill=None, width=1):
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
                    self.cv.put(xx, yy, fill)
                elif outline is not None:
                    band = max(1.0 / rx, 1.0 / ry) * width
                    if abs(q - 1.0) <= band:
                        self.cv.put(xx, yy, outline)

    def dot(self, xy, fill):
        self.cv.put(xy[0], xy[1], fill)


def encode_png(cv):
    """Pack the canvas as a plain 8-bit RGB PNG, filter-0 rows, zlib 6."""
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    data = zlib.compress(bytes(raw), 6)

    def block(kind, payload):
        out = struct.pack(">I", len(payload)) + kind + payload
        return out + struct.pack(">I", zlib.crc32(kind + payload)
                                 & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + block(b"IHDR", ihdr)
            + block(b"IDAT", data) + block(b"IEND", b""))


def globe_scene(p, cx, cy, r):
    """A small world: round outline, meridians, parallels, red places."""
    p.oval([cx - r, cy - r, cx + r, cy + r], outline=INKC, width=2)
    p.oval([cx - r // 2, cy - r, cx + r // 2, cy + r], outline=INKC,
           width=1)
    p.oval([cx - r, cy - r // 3, cx + r, cy + r // 3], outline=INKC,
           width=1)
    p.stroke([cx - r, cy, cx + r, cy], fill=INKC, width=1)
    p.stroke([cx, cy - r, cx, cy + r], fill=INKC, width=1)
    for dx, dy in ((-14, -12), (10, -16), (16, 10), (-12, 14), (0, 0)):
        p.oval([cx + dx - 2, cy + dy - 2, cx + dx + 2, cy + dy + 2],
               fill=REDC)


def skyline_scene(p, y0, y1):
    """A lit city skyline running along the foot of the page."""
    p.frame([0, y0, PAGE_W, y1], fill=DARKC)
    heights = [26, 40, 18, 48, 32, 22, 44, 16, 36, 28, 52, 20, 38, 24,
               46, 30, 18, 42, 26, 34, 22, 48, 28, 36, 18, 40, 24, 30]
    x, i = 0, 0
    while x < PAGE_W:
        bw = 30 + (i * 7) % 18
        bh = heights[i % len(heights)]
        p.frame([x, y1 - bh, x + bw, y1], fill=(58, 58, 58))
        for wy in range(y1 - bh + 5, y1 - 4, 9):
            for wx in range(x + 5, x + bw - 4, 9):
                p.frame([wx, wy, wx + 3, wy + 4], fill=GOLDC)
        x += bw + 6
        i += 1


def arena_scene(p, x, y, w):
    """A little stadium: two tiers of stands over a pitch and a ball."""
    p.frame([x, y, x + w, y + 40], outline=INKC, width=2)
    p.stroke([x, y + 12, x + w, y + 12], fill=GREYC, width=1)
    p.stroke([x, y + 24, x + w, y + 24], fill=GREYC, width=1)
    for tx in range(x + 10, x + w - 8, 18):
        p.stroke([tx, y + 2, tx, y + 10], fill=GREYC, width=1)
        p.stroke([tx, y + 14, tx, y + 22], fill=GREYC, width=1)
    p.oval([x + w // 2 - 8, y + 27, x + w // 2 + 8, y + 39],
           outline=INKC, width=2)
    p.dot((x + w // 2, y + 33), fill=INKC)
    p.show((x, y + 46), "SPORT IN BRIEF", KICKER_FACE, INKC)


def ballot_scene(p, x, y, w):
    """A ballot box: the box, its slot, a slip going in, a red tick."""
    p.frame([x + 20, y + 14, x + w - 20, y + 40], outline=INKC, width=2)
    p.stroke([x + 30, y + 14, x + w - 30, y + 14], fill=INKC, width=2)
    p.frame([x + w // 2 - 4, y, x + w // 2 + 4, y + 16], fill=SHEET,
            outline=INKC, width=1)
    p.stroke([x + w // 2 - 3, y + 7, x + w // 2 - 1, y + 11], fill=REDC,
             width=2)
    p.stroke([x + w // 2 - 1, y + 11, x + w // 2 + 3, y + 4], fill=REDC,
             width=2)
    p.show((x, y + 46), "VOTERS DECIDE", KICKER_FACE, INKC)


def masthead(p, data):
    """Globe, big title, issue line and the date line under a rule."""
    globe_scene(p, 66, 50, 32)
    title = data["masthead"]
    tw = TITLE_FACE.width(title)
    p.show(((PAGE_W - tw) / 2, 14), title, TITLE_FACE, INKC)
    p.show((PAGE_W - EDGE - 168, 30), "No. 332", KICKER_FACE, GREYC)
    p.show((PAGE_W - EDGE - 168, 50), "PRICE: ONE DAY", KICKER_FACE,
           GREYC)
    p.stroke([EDGE, 96, PAGE_W - EDGE, 96], fill=INKC, width=2)
    dateline = data["dateline"]
    dw = DATE_FACE.width(dateline)
    p.show(((PAGE_W - dw) / 2, 104), dateline, DATE_FACE, INKC)
    p.stroke([EDGE, 128, PAGE_W - EDGE, 128], fill=INKC, width=1)


def lead_story(p, data):
    """The day's biggest story, full width under the masthead."""
    lead = data["lead"]
    p.show((EDGE, 138), lead["kicker"], KICKER_FACE, REDC)
    y = 158
    for line in fit_words(lead["headline"], LEAD_FACE, PAGE_W - 2 * EDGE):
        p.show((EDGE, y), line, LEAD_FACE, INKC)
        y += 27
    for line in fit_words(lead["summary"], SUM_FACE,
                          PAGE_W - 2 * EDGE)[:2]:
        p.show((EDGE, y + 2), line, SUM_FACE, INKC)
        y += 12
    p.stroke([EDGE, 208, PAGE_W - EDGE, 208], fill=INKC, width=1)


def timeline_band(p, data):
    """A dark strip with the day's five timed moments, in UTC."""
    p.frame([0, 216, PAGE_W, 244], fill=DARKC)
    parts = ["%s  %s" % (t, e) for t, e in data["timeline"]]
    strip = "  -  ".join(parts)
    sw = TIME_FACE.width(strip)
    p.show(((PAGE_W - sw) / 2, 223), strip, TIME_FACE,
           (248, 244, 233))


def story_grid(p, data):
    """Three columns of sections; each story is a head line plus a sum."""
    for ci, column in enumerate(data["columns"]):
        x = COLUMN_X[ci]
        y = GRID_Y
        for section in column["sections"]:
            p.show((x, y), section["name"], SECT_FACE, REDC)
            y += 17
            p.stroke([x, y, x + COLUMN_W, y], fill=RULEC, width=1)
            y += 6
            for story in section["stories"]:
                tag = story["tag"]
                head = (tag + " - " + story["headline"]
                        if tag else story["headline"])
                head_lines = fit_words(head, HEAD_FACE, COLUMN_W)[:2]
                sum_lines = fit_words(story["summary"], SUM_FACE,
                                      COLUMN_W)[:2]
                for line in head_lines:
                    p.show((x, y), line, HEAD_FACE, INKC)
                    y += 14
                for line in sum_lines:
                    p.show((x, y), line, SUM_FACE, (40, 40, 40))
                    y += 10
                y += 4
        if y > GRID_END:
            raise SystemExit("column %d overflows grid by %d px"
                             % (ci, y - GRID_END))
        if ci == 0 and y < GRID_END - 70:
            ballot_scene(p, x, y + 8, COLUMN_W)
        if ci == 2 and y < GRID_END - 70:
            arena_scene(p, x, y + 8, COLUMN_W)


def footer_band(p, data):
    """Skyline, then the date-check line centred underneath."""
    skyline_scene(p, 946, 978)
    foot_lines = fit_words(data["footer"], FOOT_FACE, PAGE_W - 2 * EDGE)
    y = 984
    for line in foot_lines:
        fw = FOOT_FACE.width(line)
        p.show(((PAGE_W - fw) / 2, y), line, FOOT_FACE, GREYC)
        y += 15


def render():
    """Read the stories, paint the page, save the PNG."""
    with open(os.path.join(HERE, "stories.json"), encoding="utf-8") as f:
        data = json.load(f)
    img = PixelMap(PAGE_W, PAGE_H, SHEET)
    p = Painter(img)
    masthead(p, data)
    lead_story(p, data)
    timeline_band(p, data)
    story_grid(p, data)
    footer_band(p, data)
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "entry.png"), "wb") as f:
        f.write(encode_png(img))


if __name__ == "__main__":
    render()
