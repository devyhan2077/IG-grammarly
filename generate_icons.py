#!/usr/bin/env python3
"""Generate simple PNG icons for the extension at required sizes."""

import os
import struct
import zlib

SIZES = [16, 32, 48, 128, 256]
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "Resources", "icons")

def make_png(size):
    """Create a minimal valid PNG: white circle with blue 'G' letter."""
    # Build raw RGBA pixel data
    pixels = []
    cx = cy = size / 2
    r = size / 2 * 0.9

    # Background: Instagram purple-ish gradient approximated as solid #833ab4
    bg = (131, 58, 180, 255)
    # Letter color: white
    fg = (255, 255, 255, 255)

    # Simple circle fill
    for y in range(size):
        row = []
        for x in range(size):
            dx = x - cx + 0.5
            dy = y - cy + 0.5
            dist = (dx * dx + dy * dy) ** 0.5
            if dist <= r:
                row.extend(bg)
            else:
                row.extend((0, 0, 0, 0))  # transparent
        pixels.append(bytes(row))

    # Draw a crude "G" letter using block pixels for small sizes
    font_size = max(int(size * 0.55), 6)
    ox = int(size * 0.22)
    oy = int(size * 0.22)
    draw_G(pixels, size, font_size, ox, oy, fg)

    # Encode as PNG
    def chunk(name, data):
        c = name + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)

    ihdr_data = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)

    raw = b""
    for row in pixels:
        raw += b"\x00" + row  # filter type none per row

    idat_data = zlib.compress(raw)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr_data)
    png += chunk(b"IDAT", idat_data)
    png += chunk(b"IEND", b"")
    return png

def draw_G(pixels, size, fsize, ox, oy, color):
    """Draw a blocky 'G' glyph into the pixel grid."""
    # Normalized G pattern (0=bg, 1=draw) in a 5x7 grid, scaled to fsize
    pattern = [
        "011110",
        "100001",
        "100000",
        "100111",
        "100001",
        "100001",
        "011110",
    ]
    rows = len(pattern)
    cols = len(pattern[0])

    pw = fsize / cols
    ph = fsize / rows

    for ry, row in enumerate(pattern):
        for cx2, cell in enumerate(row):
            if cell == "1":
                px0 = int(ox + cx2 * pw)
                py0 = int(oy + ry * ph)
                px1 = int(ox + (cx2 + 1) * pw)
                py1 = int(oy + (ry + 1) * ph)
                for py in range(py0, min(py1, size)):
                    for px in range(px0, min(px1, size)):
                        base = px * 4
                        row_bytes = bytearray(pixels[py])
                        row_bytes[base:base+4] = color
                        pixels[py] = bytes(row_bytes)

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    for size in SIZES:
        data = make_png(size)
        path = os.path.join(OUTPUT_DIR, f"icon-{size}.png")
        with open(path, "wb") as f:
            f.write(data)
        print(f"  Created {path}")

if __name__ == "__main__":
    main()
    print("Icons generated.")
