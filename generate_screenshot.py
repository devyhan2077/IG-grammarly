#!/usr/bin/env python3
"""Generate a Chrome Web Store screenshot (1280x800, 24-bit PNG, no alpha)."""

import struct
import zlib
import os

W, H = 1280, 800
OUT = os.path.join(os.path.dirname(__file__), "store_assets")
os.makedirs(OUT, exist_ok=True)

# ── Colors (R, G, B) — no alpha ──────────────────────────────────────────────

WHITE = (255, 255, 255)
BG = (250, 250, 250)
DARK = (38, 38, 38)
GRAY = (142, 142, 142)
LIGHT_GRAY = (219, 219, 219)
LIGHTER_GRAY = (239, 239, 239)
IG_BLUE = (0, 149, 246)
RED = (244, 67, 54)
GREEN = (46, 125, 50)
POPUP_BG = (255, 255, 255)
POPUP_SHADOW = (220, 220, 220)
PURPLE = (131, 58, 180)


# ── Canvas (24-bit RGB, no alpha) ────────────────────────────────────────────

def make_canvas(w, h, fill):
    row = bytearray()
    for _ in range(w):
        row.extend(fill)
    return [bytearray(row) for _ in range(h)]


def set_pixel(canvas, x, y, color):
    w = len(canvas[0]) // 3
    if 0 <= x < w and 0 <= y < len(canvas):
        base = x * 3
        canvas[y][base:base+3] = color


def fill_rect(canvas, x0, y0, x1, y1, color):
    h = len(canvas)
    w = len(canvas[0]) // 3
    for y in range(max(0, y0), min(h, y1)):
        for x in range(max(0, x0), min(w, x1)):
            base = x * 3
            canvas[y][base:base+3] = color


def fill_circle(canvas, cx, cy, r, color):
    for y in range(int(cy - r), int(cy + r) + 1):
        for x in range(int(cx - r), int(cx + r) + 1):
            if (x - cx)**2 + (y - cy)**2 <= r**2:
                set_pixel(canvas, x, y, color)


def fill_rounded_rect(canvas, x0, y0, x1, y1, r, color):
    fill_rect(canvas, x0 + r, y0, x1 - r, y1, color)
    fill_rect(canvas, x0, y0 + r, x1, y1 - r, color)
    fill_circle(canvas, x0 + r, y0 + r, r, color)
    fill_circle(canvas, x1 - r, y0 + r, r, color)
    fill_circle(canvas, x0 + r, y1 - r, r, color)
    fill_circle(canvas, x1 - r, y1 - r, r, color)


# ── Glyph patterns (5-wide, 7-tall) ─────────────────────────────────────────

GLYPHS = {
    "A": ["01110","10001","10001","11111","10001","10001","10001"],
    "B": ["11110","10001","10001","11110","10001","10001","11110"],
    "C": ["01110","10001","10000","10000","10000","10001","01110"],
    "D": ["11110","10001","10001","10001","10001","10001","11110"],
    "E": ["11111","10000","10000","11110","10000","10000","11111"],
    "F": ["11111","10000","10000","11110","10000","10000","10000"],
    "G": ["01110","10001","10000","10111","10001","10001","01110"],
    "H": ["10001","10001","10001","11111","10001","10001","10001"],
    "I": ["111","010","010","010","010","010","111"],
    "K": ["10001","10010","10100","11000","10100","10010","10001"],
    "L": ["10000","10000","10000","10000","10000","10000","11111"],
    "M": ["10001","11011","10101","10001","10001","10001","10001"],
    "N": ["10001","11001","10101","10011","10001","10001","10001"],
    "O": ["01110","10001","10001","10001","10001","10001","01110"],
    "P": ["11110","10001","10001","11110","10000","10000","10000"],
    "R": ["11110","10001","10001","11110","10100","10010","10001"],
    "S": ["01111","10000","10000","01110","00001","00001","11110"],
    "T": ["11111","00100","00100","00100","00100","00100","00100"],
    "U": ["10001","10001","10001","10001","10001","10001","01110"],
    "V": ["10001","10001","10001","10001","10001","01010","00100"],
    "W": ["10001","10001","10001","10101","10101","11011","10001"],
    "X": ["10001","01010","00100","00100","00100","01010","10001"],
    "Y": ["10001","10001","01010","00100","00100","00100","00100"],
    " ": ["000","000","000","000","000","000","000"],
    "-": ["00000","00000","00000","11111","00000","00000","00000"],
    ".": ["0","0","0","0","0","0","1"],
    "'": ["1","1","0","0","0","0","0"],
    ",": ["0","0","0","0","0","1","1"],
    "!": ["1","1","1","1","1","0","1"],
    "?": ["0110","1001","0001","0010","0100","0000","0100"],
}

# Lowercase maps to uppercase for simplicity
for c in "abcdefghijklmnopqrstuvwxyz":
    GLYPHS[c] = GLYPHS.get(c.upper(), GLYPHS[" "])


def draw_text(canvas, text, x, y, cell_w, cell_h, color):
    cursor = x
    for char in text:
        pat = GLYPHS.get(char)
        if pat is None:
            cursor += cell_w + 2
            continue
        rows = len(pat)
        cols = max(len(r) for r in pat)
        pw = cell_w / cols
        ph = cell_h / rows
        for ry, row in enumerate(pat):
            for cx2, cell in enumerate(row):
                if cell == "1":
                    fill_rect(canvas,
                              int(cursor + cx2 * pw), int(y + ry * ph),
                              int(cursor + (cx2+1) * pw), int(y + (ry+1) * ph),
                              color)
        cursor += cell_w + 2
    return cursor


# ── PNG encoder (24-bit, no alpha) ───────────────────────────────────────────

def png_chunk(name, data):
    c = name + data
    return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)


def encode_png_rgb(canvas, w, h):
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)  # 2 = RGB
    raw = b"".join(b"\x00" + bytes(row) for row in canvas)
    png = b"\x89PNG\r\n\x1a\n"
    png += png_chunk(b"IHDR", ihdr)
    png += png_chunk(b"IDAT", zlib.compress(raw, 9))
    png += png_chunk(b"IEND", b"")
    return png


# ── Build the screenshot ─────────────────────────────────────────────────────

def main():
    c = make_canvas(W, H, BG)

    # ── Instagram-like sidebar (left panel) ──────────────────────────────────
    sidebar_w = 380
    fill_rect(c, 0, 0, sidebar_w, H, WHITE)
    fill_rect(c, sidebar_w - 1, 0, sidebar_w, H, LIGHT_GRAY)  # border

    # Sidebar header
    fill_rect(c, 0, 0, sidebar_w, 65, WHITE)
    draw_text(c, "MESSAGES", 30, 22, 10, 18, DARK)
    fill_rect(c, 0, 64, sidebar_w, 65, LIGHT_GRAY)

    # Chat list items
    chats = [
        ("ALICE", "Hey, how are you?", True),
        ("BOB", "Let me check...", False),
        ("CAROL", "Sounds great!", False),
        ("DAVID", "See you tomorrow", False),
    ]
    for i, (name, msg, active) in enumerate(chats):
        y0 = 65 + i * 80
        if active:
            fill_rect(c, 0, y0, sidebar_w, y0 + 80, LIGHTER_GRAY)
        # Avatar circle
        fill_circle(c, 50, y0 + 40, 22, IG_BLUE if active else LIGHT_GRAY)
        draw_text(c, name[0], 44, y0 + 30, 8, 14, WHITE)
        # Name and preview
        draw_text(c, name, 85, y0 + 18, 8, 14, DARK)
        draw_text(c, msg[:20], 85, y0 + 42, 6, 10, GRAY)
        fill_rect(c, 0, y0 + 79, sidebar_w, y0 + 80, LIGHTER_GRAY)

    # ── Chat area (right panel) ──────────────────────────────────────────────
    chat_x = sidebar_w
    chat_w = W - sidebar_w

    # Chat header
    fill_rect(c, chat_x, 0, W, 65, WHITE)
    fill_circle(c, chat_x + 40, 32, 18, IG_BLUE)
    draw_text(c, "A", chat_x + 34, 23, 8, 14, WHITE)
    draw_text(c, "ALICE", chat_x + 70, 15, 10, 16, DARK)
    draw_text(c, "ACTIVE NOW", chat_x + 70, 38, 5, 8, GREEN)
    fill_rect(c, chat_x, 64, W, 65, LIGHT_GRAY)

    # Chat messages
    # Received message (left-aligned, light gray bubble)
    msg_y = 120
    fill_rounded_rect(c, chat_x + 30, msg_y, chat_x + 380, msg_y + 45, 12, LIGHTER_GRAY)
    draw_text(c, "HEY! HOW IS YOUR", chat_x + 45, msg_y + 8, 7, 12, DARK)
    draw_text(c, "ENGLISH CLASS GOING?", chat_x + 45, msg_y + 24, 7, 12, DARK)

    # Sent message (right-aligned, blue bubble)
    msg_y = 200
    fill_rounded_rect(c, W - 420, msg_y, W - 30, msg_y + 45, 12, IG_BLUE)
    draw_text(c, "ITS GOING WELL!", W - 405, msg_y + 8, 7, 12, WHITE)
    draw_text(c, "I LEARN A LOT!", W - 405, msg_y + 24, 7, 12, WHITE)

    # Received
    msg_y = 280
    fill_rounded_rect(c, chat_x + 30, msg_y, chat_x + 350, msg_y + 35, 12, LIGHTER_GRAY)
    draw_text(c, "THAT IS AWESOME!", chat_x + 45, msg_y + 10, 7, 12, DARK)

    # ── Text input area with grammar error ───────────────────────────────────
    input_y = H - 120
    fill_rect(c, chat_x, input_y - 10, W, H, WHITE)
    fill_rect(c, chat_x, input_y - 11, W, input_y - 10, LIGHT_GRAY)

    # Input box
    fill_rounded_rect(c, chat_x + 25, input_y + 5, W - 80, input_y + 50, 20, LIGHTER_GRAY)

    # Typed text: "I goes to school yesterday"
    tx = chat_x + 45
    ty = input_y + 16
    cw, ch = 7, 12

    tx = draw_text(c, "I ", tx, ty, cw, ch, DARK)
    err_x0 = tx
    tx = draw_text(c, "GOES", tx, ty, cw, ch, DARK)
    err_x1 = tx
    tx = draw_text(c, " TO SCHOOL", tx, ty, cw, ch, DARK)

    # Red underline under "GOES"
    fill_rect(c, err_x0, ty + ch + 2, err_x1, ty + ch + 5, RED)

    # Send button
    fill_circle(c, W - 50, input_y + 27, 18, IG_BLUE)

    # ── Grammar popup (the key feature!) ─────────────────────────────────────
    popup_x = err_x0 - 10
    popup_y = input_y - 145
    popup_w = 280
    popup_h = 130

    # Shadow
    fill_rounded_rect(c, popup_x + 3, popup_y + 3, popup_x + popup_w + 3, popup_y + popup_h + 3, 10, POPUP_SHADOW)
    # Popup body
    fill_rounded_rect(c, popup_x, popup_y, popup_x + popup_w, popup_y + popup_h, 10, POPUP_BG)
    # Top accent bar
    fill_rect(c, popup_x + 10, popup_y, popup_x + popup_w - 10, popup_y + 4, IG_BLUE)

    # Header
    draw_text(c, "SUGGESTION", popup_x + 15, popup_y + 14, 5, 9, GRAY)

    # Original → suggestion
    ox = draw_text(c, "GOES", popup_x + 15, popup_y + 35, 7, 12, RED)
    # Strikethrough line over "GOES"
    fill_rect(c, popup_x + 15, popup_y + 41, ox, popup_y + 42, RED)
    ox = draw_text(c, " ", ox, popup_y + 35, 7, 12, GRAY)
    draw_text(c, "GO", ox, popup_y + 35, 7, 12, GREEN)

    # Explanation
    draw_text(c, "USE BASE FORM", popup_x + 15, popup_y + 60, 5, 9, GRAY)
    draw_text(c, "WITH PAST TENSE", popup_x + 15, popup_y + 74, 5, 9, GRAY)

    # Accept button
    fill_rounded_rect(c, popup_x + 15, popup_y + 95, popup_x + 100, popup_y + 118, 8, IG_BLUE)
    draw_text(c, "ACCEPT", popup_x + 25, popup_y + 100, 6, 10, WHITE)

    # Dismiss button
    fill_rounded_rect(c, popup_x + 110, popup_y + 95, popup_x + 200, popup_y + 118, 8, LIGHTER_GRAY)
    draw_text(c, "DISMISS", popup_x + 118, popup_y + 100, 6, 10, GRAY)

    # ── Extension badge (top right corner) ───────────────────────────────────
    badge_x = W - 60
    badge_y = 15
    fill_circle(c, badge_x, badge_y + 16, 16, PURPLE)
    draw_text(c, "G", badge_x - 5, badge_y + 8, 7, 12, WHITE)

    # ── Title banner at bottom ───────────────────────────────────────────────
    # Skip — Chrome Web Store displays screenshots cleanly without watermarks

    # ── Encode ───────────────────────────────────────────────────────────────
    path = os.path.join(OUT, "screenshot_1280x800.png")
    data = encode_png_rgb(c, W, H)
    with open(path, "wb") as f:
        f.write(data)
    print(f"Created {path} ({len(data):,} bytes)")


if __name__ == "__main__":
    main()
