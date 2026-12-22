#!/usr/bin/env python3
"""
Living ASCII - Termux edition.

Turns a photo into thousands of tiny coloured characters. The characters
fly in from all directions and assemble into your picture, then a soft
wave keeps passing through them so the portrait feels alive.

    python living_ascii.py /sdcard/Download/photo.jpg

Install once in Termux:
    pkg install python ffmpeg
    termux-setup-storage

Stop with Ctrl + C.

"""

import argparse
import json
import math
import os
import random
import shutil
import subprocess
import sys
import time

# ============================ SETTINGS ============================

IMAGE_PATH = "/sdcard/Download/photo.jpg"
WIDTH = 0              # 0 = full Termux screen
INTRO = 4.0            # seconds for characters to fly in
FPS = 20
COLOR = True
CHARS = " .:-=+*#%@"

# ===================================================================

def image_size(path):
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=width,height", "-of", "json", path],
            capture_output=True, text=True, timeout=15)
        s = json.loads(out.stdout)["streams"][0]
        return int(s["width"]), int(s["height"])
    except Exception:
        return 1, 1

def load_grid(path, wanted_width):
    """Decode the image with ffmpeg into a grid of RGB cells."""
    iw, ih = image_size(path)
    term = shutil.get_terminal_size((80, 24))
    aspect = iw / ih if ih else 1
    cols = max(10, min(wanted_width or term.columns - 2, term.columns - 2))
    rows = int(cols / (2 * aspect))
    if rows > term.lines - 2:
        rows = term.lines - 2
        cols = max(10, int(rows * 2 * aspect))
    rows = max(5, rows)
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path,
         "-vf", f"scale={cols}:{rows}:flags=area",
         "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True, timeout=30)
    data = proc.stdout
    if len(data) < cols * rows * 3:
        raise SystemExit("Could not read that image. Is the path correct?")
    cells = []
    for y in range(rows):
        for x in range(cols):
            i = (y * cols + x) * 3
            r, g, b = data[i], data[i + 1], data[i + 2]
            lum = (r * 299 + g * 587 + b * 114) // 1000
            if lum < 18:
                continue
            ch = CHARS[min(len(CHARS) - 1, lum * len(CHARS) // 256)]
            cells.append((x, y, ch, r, g, b))
    return cols, rows, cells


def draw_signature(out):
    """White RAFIxT box in the bottom-right corner."""
    term = shutil.get_terminal_size((80, 24))
    box = ["╭──────────╮", "│  RAFIxT  │", "╰──────────╯"]
    x = max(1, term.columns - len(box[0]))
    y = max(1, term.lines - 3)
    seq = "".join(
        f"\033[{y + i};{x}H\033[38;2;255;255;255m{line}"
        for i, line in enumerate(box))
    out.write((seq + "\033[0m").encode("utf-8"))


def main():
    ap = argparse.ArgumentParser(description="Living ASCII photo in Termux")
    ap.add_argument("image", nargs="?", default=IMAGE_PATH)
    ap.add_argument("--width", type=int, default=WIDTH)
    ap.add_argument("--intro", type=float, default=INTRO)
    ap.add_argument("--fps", type=float, default=FPS)
    ap.add_argument("--color", action=argparse.BooleanOptionalAction,
                    default=COLOR)
    ap.add_argument("--frames", type=int, default=0,
                    help="show only this many frames (for testing)")
    args = ap.parse_args()

    path = os.path.expandvars(os.path.expanduser(args.image))
    if not shutil.which("ffmpeg"):
        print("ffmpeg not found. In Termux run:\n"
              "    pkg install python ffmpeg", file=sys.stderr)
        return 1
    if not os.path.isfile(path):
        print(f"Image not found: {path}\n"
              "Run it like: python living_ascii.py /sdcard/Download/photo.jpg\n"
              "If phone storage is not visible, first run: termux-setup-storage",
              file=sys.stderr)
        return 1

    cols, rows, cells = load_grid(path, args.width)
    # Centre the picture on tall phone screens instead of
    # sticking it to the top with empty space underneath.
    _term = shutil.get_terminal_size((80, 24))
    pad_top = max(0, (_term.lines - rows) // 2)
    pad_left = max(0, (_term.columns - cols) // 2)
    rng = random.Random(7)
    # Each character starts at a random place and flies home.
    starts = [(rng.uniform(-cols * 0.3, cols * 1.3),
               rng.uniform(-rows, 0)) for _ in cells]
    delays = [rng.random() * 0.45 for _ in cells]

    out = sys.stdout.buffer
    is_tty = sys.stdout.isatty()
    frame_no = 0
    try:
        if is_tty:
            out.write(b"\033[?1049h\033[?25l")
        start = time.monotonic()
        while True:
            t = time.monotonic() - start
            grid = [[" "] * cols for _ in range(rows)]
            colours = [[None] * cols for _ in range(rows)]
            for (x, y, ch, r, g, b), (sx, sy), delay in zip(cells, starts, delays):
                p = 1.0 if args.intro <= 0 else (t / args.intro - delay) / (1 - delay)
                p = max(0.0, min(1.0, p))
                ease = 1 - (1 - p) ** 3
                cx = sx + (x - sx) * ease
                cy = sy + (y - sy) * ease
                if p >= 1.0:
                    # Gentle living wave through the finished portrait.
                    cx += math.sin(t * 1.6 + y * 0.35) * 0.6
                    cy += math.cos(t * 1.3 + x * 0.2) * 0.25
                ix, iy = int(round(cx)), int(round(cy))
                if 0 <= ix < cols and 0 <= iy < rows:
                    grid[iy][ix] = ch
                    colours[iy][ix] = (r, g, b)
            lines = []
            for y in range(rows):
                parts, last = [], None
                for x in range(cols):
                    c = colours[y][x]
                    if args.color and c and grid[y][x] != " ":
                        esc = f"\033[38;2;{c[0]};{c[1]};{c[2]}m"
                        if esc != last:
                            parts.append(esc)
                            last = esc
                    parts.append(grid[y][x])
                if args.color:
                    parts.append("\033[0m")
                lines.append("".join(parts))
            if pad_top or pad_left:
                lines = [""] * pad_top + [" " * pad_left + line
                                           for line in lines]
            if is_tty:
                out.write(b"\033[H")
            out.write("\r\n".join(lines).encode())
            if is_tty:
                draw_signature(out)
            if not is_tty:
                out.write(b"\n")
            out.flush()
            frame_no += 1
            if args.frames and frame_no >= args.frames:
                break
            delay = start + frame_no / args.fps - time.monotonic()
            if delay > 0:
                time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        if is_tty:
            out.write(b"\033[?25h\033[?1049l")
            out.flush()
    return 0

if __name__ == "__main__":
    sys.exit(main())
