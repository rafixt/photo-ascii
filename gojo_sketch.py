#!/usr/bin/env python3
"""
Terminal Sketch - Termux edition.

Draws any portrait photo as a full-colour ASCII sketch, stroke by stroke
like an artist: faint construction lines first, then the strongest edges
(face, eyes, hair), then the final shading. Bring your own image:

    python gojo_sketch.py /sdcard/Download/gojo.jpg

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

IMAGE_PATH = "/sdcard/Download/gojo.jpg"
WIDTH = 0              # 0 = full Termux screen
INTRO = 12.0           # seconds for the whole sketch to be drawn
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
            cells.append((x, y, ch, r, g, b, lum))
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
    ap = argparse.ArgumentParser(description="Draw a photo as a colour ASCII sketch in Termux")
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
              "Run it like: python gojo_sketch.py /sdcard/Download/gojo.jpg\n"
              "If phone storage is not visible, first run: termux-setup-storage",
              file=sys.stderr)
        return 1

    cols, rows, cells = load_grid(path, args.width)
    # Centre the picture on tall phone screens instead of
    # sticking it to the top with empty space underneath.
    _term = shutil.get_terminal_size((80, 24))
    pad_top = max(0, (_term.lines - rows) // 2)
    pad_left = max(0, (_term.columns - cols) // 2)
    # Stroke order: brightest / strongest parts are drawn first,
    # like an artist blocking in the face before shading.
    order = sorted(range(len(cells)), key=lambda i: -cells[i][6])
    rank = {idx: pos / max(1, len(cells) - 1) for pos, idx in enumerate(order)}

    out = sys.stdout.buffer
    is_tty = sys.stdout.isatty()
    frame_no = 0
    try:
        if is_tty:
            out.write(b"\033[?1049h\033[?25l")
        start = time.monotonic()
        while True:
            t = time.monotonic() - start
            progress = 1.0 if args.intro <= 0 else min(1.0, t / args.intro)
            grid = [[" "] * cols for _ in range(rows)]
            colours = [[None] * cols for _ in range(rows)]
            # Faint construction lines while the sketch is young.
            if progress < 0.25:
                for gx in range(0, cols, 10):
                    for gy in range(rows):
                        grid[gy][gx] = "."
                        colours[gy][gx] = (70, 80, 110)
                for gy in range(0, rows, 6):
                    for gx in range(cols):
                        grid[gy][gx] = "."
                        colours[gy][gx] = (70, 80, 110)
            for i, (x, y, ch, r, g, b, lum) in enumerate(cells):
                if rank[i] <= progress:
                    # The newest strokes glow a little brighter.
                    fresh = progress - rank[i] < 0.03
                    grid[y][x] = ch
                    colours[y][x] = (min(255, r + 60), min(255, g + 60),
                                     min(255, b + 60)) if fresh else (r, g, b)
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
