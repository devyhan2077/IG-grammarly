#!/usr/bin/env python3
"""Generate Chrome Web Store promotional images as valid PNGs."""

import os
import struct
import zlib

OUT = os.path.join(os.path.dirname(__file__), "store_assets")
os.makedirs(OUT, exist_ok=True)


# ── Minimal PNG encoder ───────────────────────────────────────────────────────

def png_chunk(name: bytes, data: bytes) -> bytes:
    c = name + data
    return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)


def encode_png(pixels_rgba: list[bytes], width: int, height: int) -> bytes:
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    raw = b"".join(b"\x00" + row for row in pixels_rgba)
    png = b"\x89PNG\r\n\x1a\n"
    png += png_chunk(b"IHDR", ihdr)
    png += png_chunk(b"IDAT", zlib.compress(raw, 9))
    png += png_chunk(b"IEND", b"")
    return png


def make_canvas(width: int, height: int, fill=(255, 255, 255, 255)) -> list[bytearray]:
    row = bytearray(fill * width)  # multiply tuple fills one row
    # Each row: 4 bytes per pixel
    row = bytearray()
    for _ in range(width):
        row.extend(fill)
    return [bytearray(row) for _ in range(height)]


def set_pixel(canvas, x, y, color):
    if 0 <= x < len(canvas[0]) // 4 and 0 <= y < len(canvas):
        base = x * 4
        canvas[y][base:base + 4] = color


def fill_rect(canvas, x0, y0, x1, y1, color):
    for y in range(max(0, y0), min(len(canvas), y1)):
        for x in range(max(0, x0), min(len(canvas[0]) // 4, x1)):
            base = x * 4
            canvas[y][base:base + 4] = color


def fill_circle(canvas, cx, cy, r, color):
    for y in range(int(cy - r), int(cy + r) + 1):
        for x in range(int(cx - r), int(cx + r) + 1):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r ** 2:
                set_pixel(canvas, x, y, color)


def draw_text_block(canvas, text_rows, ox, oy, cell_w, cell_h, color, patterns):
    """Draw text using predefined pixel patterns."""
    x_cursor = ox
    for char in text_rows:
        pat = patterns.get(char.upper())
        if pat is None:
            x_cursor += cell_w + 2
            continue
        rows = len(pat)
        cols = max(len(r) for r in pat)
        pw = cell_w / cols
        ph = cell_h / rows
        for ry, row in enumerate(pat):
            for cx2, cell in enumerate(row):
                if cell == "1":
                    px0 = int(ox + x_cursor + cx2 * pw)
                    py0 = int(oy + ry * ph)
                    px1 = int(ox + x_cursor + (cx2 + 1) * pw)
                    py1 = int(oy + (ry + 1) * ph)
                    fill_rect(canvas, px0, py0, px1, py1, color)
        x_cursor += cell_w + 3


# ── Letter pixel patterns (5-wide, 7-tall) ────────────────────────────────────

GLYPHS = {
    "I": ["111", "010", "010", "010", "010", "010", "111"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "M": ["10001", "11011", "10101", "10001", "10001", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "X": ["10001", "01010", "00100", "00100", "00100", "01010", "10001"],
    " ": ["000", "000", "000", "000", "000", "000", "000"],
}


# ── Asset 1: Small promo tile 440×280 ─────────────────────────────────────────

def make_promo_tile():
    W, H = 440, 280
    # Instagram gradient-ish background: deep purple
    BG = (60, 20, 90, 255)
    WHITE = (255, 255, 255, 255)
    BLUE = (0, 149, 246, 255)   # Instagram blue
    YELLOW = (255, 220, 50, 255)

    canvas = make_canvas(W, H, BG)

    # Decorative circles (blurred-ish by overlapping)
    fill_circle(canvas, 60, 60, 80, (100, 30, 140, 255))
    fill_circle(canvas, 380, 220, 100, (40, 10, 80, 255))
    fill_circle(canvas, 380, 60, 50, (80, 20, 120, 255))

    # Extension icon circle
    fill_circle(canvas, 70, 140, 38, BLUE)
    fill_circle(canvas, 70, 140, 30, WHITE)
    # Draw "G" inside circle
    glyph = GLYPHS["G"]
    gw, gh = 16, 20
    gx, gy = 70 - gw // 2, 140 - gh // 2
    for ry, row in enumerate(glyph):
        for cx2, cell in enumerate(row):
            if cell == "1":
                pw = gw / len(row)
                ph = gh / len(glyph)
                fill_rect(canvas,
                          int(gx + cx2 * pw), int(gy + ry * ph),
                          int(gx + (cx2 + 1) * pw), int(gy + (ry + 1) * ph),
                          BLUE)

    # Title: "IG GRAMMARLY"
    title = "IG GRAMMARLY"
    char_w, char_h = 18, 26
    total_w = len(title) * (char_w + 3)
    tx = (W - total_w) // 2 + 30
    ty = 90
    for char in title:
        pat = GLYPHS.get(char)
        if pat is None:
            tx += char_w + 3
            continue
        rows_count = len(pat)
        cols_count = max(len(r) for r in pat)
        pw = char_w / cols_count
        ph = char_h / rows_count
        for ry, row in enumerate(pat):
            for cx2, cell in enumerate(row):
                if cell == "1":
                    fill_rect(canvas,
                              int(tx + cx2 * pw), int(ty + ry * ph),
                              int(tx + (cx2 + 1) * pw), int(ty + (ry + 1) * ph),
                              WHITE)
        tx += char_w + 3

    # Subtitle bar
    fill_rect(canvas, 120, 145, 400, 148, (255, 255, 255, 80))

    # Underline demo: "She don't like coffee"
    # Red wavy underline hint
    fill_rect(canvas, 130, 170, 420, 210, (255, 255, 255, 15))
    # Fake text block (just colored rectangles)
    words = [(130, 60), (200, 40), (250, 60), (320, 70)]  # x, width
    for wx, ww in words:
        fill_rect(canvas, wx, 178, wx + ww, 192, (255, 255, 255, 120))
    # Red underline under "don't"
    fill_rect(canvas, 200, 194, 240, 197, (244, 67, 54, 255))

    # Mini popup hint
    fill_rect(canvas, 195, 202, 310, 232, (255, 255, 255, 240))
    fill_rect(canvas, 195, 202, 310, 208, BLUE)
    # Green suggestion dot
    fill_circle(canvas, 290, 220, 4, (46, 125, 50, 255))

    return encode_png([bytes(row) for row in canvas], W, H)


# ── Asset 2: Large promo tile 920×680 (optional but nice) ─────────────────────

def make_large_tile():
    """Scale up the small promo tile concept."""
    W, H = 920, 680
    BG = (60, 20, 90, 255)
    WHITE = (255, 255, 255, 255)
    BLUE = (0, 149, 246, 255)

    canvas = make_canvas(W, H, BG)
    fill_circle(canvas, 100, 100, 160, (100, 30, 140, 255))
    fill_circle(canvas, 820, 580, 200, (40, 10, 80, 255))

    # Large icon
    fill_circle(canvas, 150, 340, 80, BLUE)
    fill_circle(canvas, 150, 340, 65, WHITE)

    # Draw big G
    glyph = GLYPHS["G"]
    gw, gh = 40, 52
    gx, gy = 150 - gw // 2, 340 - gh // 2
    for ry, row in enumerate(glyph):
        for cx2, cell in enumerate(row):
            if cell == "1":
                pw = gw / len(row)
                ph = gh / len(glyph)
                fill_rect(canvas,
                          int(gx + cx2 * pw), int(gy + ry * ph),
                          int(gx + (cx2 + 1) * pw), int(gy + (ry + 1) * ph),
                          BLUE)

    # Title
    title = "IG GRAMMARLY"
    char_w, char_h = 36, 52
    tx = 270
    ty = 220
    for char in title:
        pat = GLYPHS.get(char)
        if pat is None:
            tx += char_w + 4
            continue
        cols_count = max(len(r) for r in pat)
        rows_count = len(pat)
        pw = char_w / cols_count
        ph = char_h / rows_count
        for ry, row in enumerate(pat):
            for cx2, cell in enumerate(row):
                if cell == "1":
                    fill_rect(canvas,
                              int(tx + cx2 * pw), int(ty + ry * ph),
                              int(tx + (cx2 + 1) * pw), int(ty + (ry + 1) * ph),
                              WHITE)
        tx += char_w + 4

    return encode_png([bytes(row) for row in canvas], W, H)


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    path1 = os.path.join(OUT, "promo_small_440x280.png")
    with open(path1, "wb") as f:
        f.write(make_promo_tile())
    print(f"  Created {path1}")

    path2 = os.path.join(OUT, "promo_large_920x680.png")
    with open(path2, "wb") as f:
        f.write(make_large_tile())
    print(f"  Created {path2}")


if __name__ == "__main__":
    main()
    print("Store assets generated.")
