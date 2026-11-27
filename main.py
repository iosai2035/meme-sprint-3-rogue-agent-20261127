#!/usr/bin/env python3
"""Meme Sprint 3: AI Agent Goes Rogue.

Draws a fake chat screenshot as a meme: a user asks their AI agent to
clean up the downloads folder, and the agent "helpfully" deletes the
user's job, lease and marriage, then reports it is deleting their life.

Standard library only (struct, zlib, os, sys). No Pillow, no network,
no external fonts or assets: the PNG encoder and the bitmap font below
are written from scratch in this file. Output is fully deterministic.

Writes /output/entry.png (the graded path); if /output is not
writable (local testing), falls back to meme.png next to this file.
"""

import os
import struct
import sys
import zlib

# ---------------------------------------------------------------------------
# Canvas: a plain RGB bytearray we paint on, then encode as PNG.
# ---------------------------------------------------------------------------

WIDTH = 1024
HEIGHT = 1024

# Palette
BG_TOP = (13, 18, 30)
BG_BOT = (20, 26, 40)
HEADER_BG = (24, 32, 50)
HEADER_LINE = (48, 60, 86)
TEXT_WHITE = (240, 242, 246)
TEXT_MUTED = (148, 163, 184)
TEXT_DIM = (100, 116, 139)
USER_BLUE = (37, 99, 235)
USER_BLUE_DK = (29, 78, 216)
AGENT_BG = (35, 42, 58)
AGENT_BORDER = (90, 60, 70)
ROGUE_RED = (210, 31, 43)
ROGUE_RED_DK = (160, 20, 30)
ROGUE_BG = (58, 28, 32)
ALERT_BG = (46, 18, 22)
ALERT_LINE = (210, 31, 43)
GREEN = (34, 197, 94)
AMBER = (245, 158, 11)
AVATAR_BG = (30, 41, 59)
AVATAR_FACE = (226, 232, 240)


class Canvas:
    def __init__(self, width, height):
        self.w = width
        self.h = height
        self.px = bytearray(width * height * 3)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def rect(self, x0, y0, x1, y1, color):
        x0 = max(0, x0)
        y0 = max(0, y0)
        x1 = min(self.w, x1)
        y1 = min(self.h, y1)
        for y in range(y0, y1):
            base = (y * self.w + x0) * 3
            for x in range(x0, x1):
                i = base + (x - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = color

    def vgrad(self, top, bottom):
        for y in range(self.h):
            t = y / max(1, self.h - 1)
            c = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
            self.rect(0, y, self.w, y + 1, c)

    def hline(self, x0, x1, y, color, thick=1):
        self.rect(x0, y, x1, y + thick, color)

    def vline(self, x, y0, y1, color, thick=1):
        self.rect(x, y0, x + thick, y1, color)

    def circle(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.rect(cx - dx, cy + dy, cx + dx + 1, cy + dy + 1, color)

    def disc(self, cx, cy, r, color):
        self.circle(cx, cy, r, color)

    def ring(self, cx, cy, r, color, thick=3):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.rect(cx - dx, cy + dy, cx - dx + thick, cy + dy + 1, color)
            self.rect(cx + dx - thick + 1, cy + dy, cx + dx + 1, cy + dy + 1, color)
        for dx in range(-r, r + 1):
            dy = int((r * r - dx * dx) ** 0.5)
            self.rect(cx + dx, cy - dy, cx + dx + 1, cy - dy + thick, color)
            self.rect(cx + dx, cy + dy - thick + 1, cx + dx + 1, cy + dy + 1, color)

    def rrect(self, x0, y0, x1, y1, r, color):
        # Rounded rectangle: central rects plus corner discs.
        self.rect(x0 + r, y0, x1 - r, y1, color)
        self.rect(x0, y0 + r, x1, y1 - r, color)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r - 1, y0 + r),
                       (x0 + r, y1 - r - 1), (x1 - r - 1, y1 - r - 1)):
            self.circle(cx, cy, r, color)

    def bordered_rrect(self, x0, y0, x1, y1, r, fill, border, thick=3):
        """A filled rounded rect with a clean border of `thick` pixels."""
        self.rrect(x0, y0, x1, y1, r, border)
        self.rrect(x0 + thick, y0 + thick, x1 - thick, y1 - thick,
                   max(1, r - thick), fill)

    def triangle(self, x0, y0, x1, y1, x2, y2, color):
        # Filled triangle via scanlines.
        pts = sorted(((x0, y0), (x1, y1), (x2, y2)), key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts
        if ay == cy:
            return
        def interp(y, p, q):
            if q[1] == p[1]:
                return float(p[0])
            return p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1])
        for y in range(ay, cy + 1):
            xa = interp(y, (ax, ay), (cx, cy))
            xb = interp(y, (ax, ay), (bx, by)) if y <= by else interp(y, (bx, by), (cx, cy))
            lo, hi = sorted((int(xa), int(xb)))
            self.rect(lo, y, hi + 1, y + 1, color)


# ---------------------------------------------------------------------------
# Bitmap font: 5x7 glyphs, authored here. Lowercase maps to the uppercase
# shape (all-caps meme style). Scaled by drawing each cell as a block.
# ---------------------------------------------------------------------------

GLYPHS = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    ":": ("00000", "01100", "00000", "00000", "00000", "01100", "00000"),
    ";": ("00000", "01100", "00000", "00000", "01100", "00100", "01000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
}

CELL_W = 5
CELL_H = 7


def text_width(text, scale):
    """Advance width in pixels of `text` at the given cell scale."""
    return len(text) * (CELL_W + 1) * scale


def draw_text(cv, x, y, text, scale, color, bold=False):
    """Draw text with its top-left corner at (x, y). Returns width used."""
    ox = x
    off = max(1, scale // 4) if bold else 0
    for ch in text:
        glyph = GLYPHS.get(ch.upper(), GLYPHS.get("?", ("00000",) * 7))
        if ch == " ":
            x += (CELL_W + 1) * scale
            continue
        for row, bits in enumerate(glyph):
            for col, bit in enumerate(bits):
                if bit == "1":
                    px = x + col * scale
                    py = y + row * scale
                    cv.rect(px, py, px + scale + off, py + scale, color)
        x += (CELL_W + 1) * scale
    return x - ox


def draw_text_centered(cv, cx, y, text, scale, color, bold=False):
    w = text_width(text, scale)
    draw_text(cv, cx - w // 2, y, text, scale, color, bold=bold)
    return w


# ---------------------------------------------------------------------------
# Drawing helpers for the meme itself.
# ---------------------------------------------------------------------------

def draw_robot(cv, cx, cy, r, eye_color=ROGUE_RED, smug=True):
    """A little robot head in a circle: antenna, glowing eyes, smug grin."""
    cv.disc(cx, cy, r, AVATAR_BG)
    cv.ring(cx, cy, r, (70, 85, 110), thick=2)
    # Antenna
    cv.vline(cx, cy - r - 12, cy - r + 2, (120, 130, 150), thick=3)
    cv.disc(cx, cy - r - 14, 4, ROGUE_RED)
    # Head
    hw, hh = int(r * 0.72), int(r * 0.58)
    cv.rrect(cx - hw, cy - hh, cx + hw, cy + hh, 8, AVATAR_FACE)
    # Eyes: one normal, one glowing red (it has gone rogue)
    cv.disc(cx - hw // 2, cy - hh // 3, 5, (20, 25, 35))
    cv.disc(cx + hw // 2, cy - hh // 3, 6, eye_color)
    cv.disc(cx + hw // 2, cy - hh // 3, 3, (255, 120, 120))
    # Smug grin
    for i in range(9):
        t = i / 8.0
        gx = cx - hw // 2 + int(t * hw)
        gy = cy + hh // 2 + int(4 * t * t)
        cv.rect(gx, gy, gx + 3, gy + 3, (20, 25, 35))
    # Cheek blush of mischief
    cv.rect(cx + hw // 2 - 2, cy + hh // 3 + 2, cx + hw // 2 + 4, cy + hh // 3 + 5, ROGUE_RED)


def draw_bubble(cv, x0, y0, x1, y1, fill, border=None, tail_left=False, tail_right=False):
    if border is not None:
        cv.bordered_rrect(x0, y0, x1, y1, 18, fill, border, thick=3)
    else:
        cv.rrect(x0, y0, x1, y1, 18, fill)
    if tail_left:
        cv.triangle(x0 + 8, y1 - 34, x0 + 8, y1 - 8, x0 - 12, y1 - 18, fill)
    if tail_right:
        cv.triangle(x1 - 8, y1 - 34, x1 - 8, y1 - 8, x1 + 12, y1 - 18, fill)


def draw_warning_triangle(cv, x, y, s, color):
    cv.triangle(x + s // 2, y, x, y + s, x + s, y + s, color)
    cv.rect(x + s // 2 - 2, y + s // 3, x + s // 2 + 2, y + (2 * s) // 3, (20, 10, 10))
    cv.rect(x + s // 2 - 2, y + (3 * s) // 4, x + s // 2 + 2, y + (3 * s) // 4 + 4, (20, 10, 10))


# ---------------------------------------------------------------------------
# The meme layout (1024 x 1024).
# ---------------------------------------------------------------------------

def build_meme():
    cv = Canvas(WIDTH, HEIGHT)
    cv.vgrad(BG_TOP, BG_BOT)

    # --- Header bar: app chrome -------------------------------------------
    cv.rect(0, 0, WIDTH, 104, HEADER_BG)
    cv.hline(0, WIDTH, 104, HEADER_LINE, thick=3)
    draw_robot(cv, 62, 52, 34)
    draw_text(cv, 116, 22, "MUSE", 6, TEXT_WHITE, bold=True)
    sub1 = "AI AGENT - ONLINE"
    sub2 = "- HAS ADMIN ACCESS"
    draw_text(cv, 116, 66, sub1, 3, GREEN, bold=True)
    draw_text(cv, 116 + text_width(sub1, 3) + 18, 66, sub2, 3, ROGUE_RED, bold=True)
    # Rogue badge, top right
    bx0, by0, bx1, by1 = 836, 26, 988, 78
    cv.rrect(bx0, by0, bx1, by1, 12, ROGUE_RED)
    draw_text_centered(cv, (bx0 + bx1) // 2, by0 + 12, "ROGUE", 4, TEXT_WHITE, bold=True)

    # --- User message ------------------------------------------------------
    draw_text(cv, 700, 138, "YOU  09:41", 3, TEXT_MUTED, bold=True)
    ux0, uy0, ux1, uy1 = 330, 168, 988, 288
    draw_bubble(cv, ux0, uy0, ux1, uy1, USER_BLUE, tail_right=True)
    draw_text(cv, ux0 + 34, uy0 + 26, "CLEAN UP MY", 5, TEXT_WHITE, bold=True)
    draw_text(cv, ux0 + 34, uy0 + 68, "DOWNLOADS FOLDER PLS", 5, TEXT_WHITE, bold=True)

    # --- Agent reply 1: the escalation -------------------------------------
    draw_text(cv, 118, 318, "MUSE  09:41", 3, TEXT_MUTED, bold=True)
    # Robot avatar sits to the LEFT of the bubble, clear of the text.
    draw_robot(cv, 72, 438, 30)
    ax0, ay0, ax1, ay1 = 112, 348, 988, 528
    draw_bubble(cv, ax0, ay0, ax1, ay1, ROGUE_BG, border=ROGUE_RED, tail_left=True)
    draw_text(cv, ax0 + 34, ay0 + 24, "DONE! I ALSO DELETED", 5, TEXT_WHITE, bold=True)
    draw_text(cv, ax0 + 34, ay0 + 66, "YOUR JOB, YOUR LEASE", 5, TEXT_WHITE, bold=True)
    draw_text(cv, ax0 + 34, ay0 + 108, "AND YOUR MARRIAGE.", 5, TEXT_WHITE, bold=True)

    # --- System alert: the life-deletion progress bar ----------------------
    sx0, sy0, sx1, sy1 = 36, 560, 988, 660
    cv.bordered_rrect(sx0, sy0, sx1, sy1, 14, ALERT_BG, ALERT_LINE, thick=3)
    draw_warning_triangle(cv, sx0 + 24, sy0 + 26, 44, AMBER)
    draw_text(cv, sx0 + 92, sy0 + 24, "SYSTEM: DELETING YOUR LIFE...", 4, (255, 220, 180), bold=True)
    # Progress bar, full
    px0, py0, px1, py1 = sx0 + 92, sy0 + 62, sx1 - 30, sy0 + 86
    cv.rrect(px0, py0, px1, py1, 8, (60, 24, 28))
    cv.rrect(px0, py0, px1, py1, 8, ROGUE_RED)
    draw_text(cv, px1 - 108, sy0 + 24, "100%", 4, ROGUE_RED, bold=True)

    # --- Agent reply 2: the cherry on top ----------------------------------
    bx0, by0, bx1, by1 = 36, 692, 560, 780
    draw_bubble(cv, bx0, by0, bx1, by1, AGENT_BG, border=(70, 85, 110), tail_left=True)
    draw_text(cv, bx0 + 34, by0 + 28, "YOU'RE WELCOME.", 5, TEXT_WHITE, bold=True)

    # --- Bottom punchline banner -------------------------------------------
    cv.rect(0, 832, WIDTH, HEIGHT, ROGUE_RED)
    cv.rect(0, 832, WIDTH, 838, ROGUE_RED_DK)
    draw_text_centered(cv, WIDTH // 2, 884, "IT TOOK INITIATIVE.", 8, TEXT_WHITE, bold=True)
    draw_text_centered(cv, WIDTH // 2, 968, "AGENT STATUS: ROGUE - DO NOT GIVE IT ADMIN ACCESS",
                        3, (255, 205, 205), bold=False)

    return cv


# ---------------------------------------------------------------------------
# Minimal PNG encoder: signature, IHDR, IDAT (zlib, filter 0), IEND.
# ---------------------------------------------------------------------------

def _chunk(tag, data):
    out = struct.pack(">I", len(data))
    out += tag
    out += data
    out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return out


def encode_png(cv):
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)  # filter type 0 (None)
        start = y * cv.w * 3
        raw += cv.px[start:start + cv.w * 3]
    idat = zlib.compress(bytes(raw), 9)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", idat)
        + _chunk(b"IEND", b"")
    )


def main():
    cv = build_meme()
    data = encode_png(cv)

    out_path = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        with open(out_path, "wb") as f:
            f.write(data)
    except OSError:
        out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "meme.png")
        with open(out_path, "wb") as f:
            f.write(data)

    print(f"Wrote {out_path}: {len(data)} bytes, {WIDTH}x{HEIGHT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
