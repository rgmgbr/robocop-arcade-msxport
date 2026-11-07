#!/usr/bin/env python3
"""The objects' (enemies') sprite frames, read from the arcade's own tables (M3 of docs/PORT_PLAN.md).

`obj_sprite_one` ($127D4) draws an object's pose (+$12, and a second part from +$1F) through the
pose table at $16B0C (longs, PC-relative in the code) with the emitter at $1282C. A pose record is
a list of 12-byte pieces until the word $FFFF:

  w0 the MXC06 entry's first word (on, flips, height and width bits; its Y is added)
  w1 dy, w2 dx: Y = (camera y + 256 - the object's y) + dy, X = (camera x + 256 - its x) + dx
  w3 the entry's third word bits (palette; $F000, palette 15, while the object flashes, +$13)
  w4 the cell code, w5 the fourth word

As for RoboCop (tools/robocop_frames.py), MXC06 draws an entry at x = 240 - X, y = 240 - Y, its
cells upwards and its columns leftwards: with the object at the anchor, a piece's left edge is
anchor - 16 - dx and its lower cell's top anchor - 16 - dy.

Renders every pose into a contact sheet with the stage's sprite palettes.

usage: obj_frames.py <set .zip> <maincpu.bin> <pal.bin> <palx.bin> <out.png>   (numpy, Pillow)
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from levelmap import palette  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

POSE_TABLE = 0x16B0C


def poses(prog: bytes) -> list[list[tuple]]:
    """Each pose's pieces: (w0, dy, dx, w3, code)."""
    out = []
    i = 0
    while True:
        (at,) = struct.unpack_from(">I", prog, POSE_TABLE + 4 * i)
        if not 0x10000 <= at < 0x40000:
            break
        pieces, q = [], at
        while q + 12 <= len(prog):
            w0, dy, dx, w3, code, _ = struct.unpack_from(">HhhHHH", prog, q)
            if w0 == 0xFFFF or len(pieces) > 40:
                break
            pieces.append((w0, dy, dx, w3, code))
            q += 12
        out.append(pieces)
        i += 1
    return out


def render(pieces: list[tuple], cells: np.ndarray):
    """Pens and palettes of a pose, with its anchor at (left, top) offsets as robocop_frames."""
    boxes = []
    i = 0
    while i < len(pieces):      # a piece w columns wide takes the codes of the next w - 1 entries
        w0, dy, dx, w3, code = pieces[i]
        h = 1 << ((w0 >> 11) & 3)
        w = 1 << ((w0 >> 9) & 3)
        fx, fy = bool(w0 & 0x2000), bool(w0 & 0x4000)
        for c in range(w):
            cc = pieces[i + c][4] if i + c < len(pieces) else code
            boxes.append((cc, -16 - dx - 16 * c, -16 - dy, h, fx, fy, w3 >> 12))
        i += w
    if not boxes:
        return None
    left = min(b[1] for b in boxes)
    top = min(b[2] - 16 * (b[3] - 1) for b in boxes)
    right = max(b[1] + 16 for b in boxes)
    bottom = max(b[2] + 16 for b in boxes)
    pens = np.zeros((bottom - top, right - left), np.uint8)
    pals = np.zeros_like(pens)
    for code, x0, y_low, h, fx, fy, pal in boxes:
        base = code & ~(h - 1)
        for r in range(h):      # r = 0 the lower cell
            cell = cells[(base + r) if fy else (base + h - 1 - r)]
            if fx:
                cell = cell[:, ::-1]
            if fy:
                cell = cell[::-1]
            ys, xs = y_low - 16 * r - top, x0 - left
            m = cell > 0
            pens[ys:ys + 16, xs:xs + 16][m] = cell[m]
            pals[ys:ys + 16, xs:xs + 16][m] = pal
    return pens, pals, left, top


def main(argv: list[str]) -> int:
    if len(argv) != 6:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    pal = palette(Path(argv[3]).read_bytes(), Path(argv[4]).read_bytes())
    ps = poses(prog)
    cw, ch, per_row = 100, 110, 16
    rows = -(-len(ps) // per_row)
    sheet = Image.new("RGB", (cw * per_row, ch * rows), (40, 40, 60))
    d = ImageDraw.Draw(sheet)
    for n, pieces in enumerate(ps):
        cx, cy = (n % per_row) * cw, (n // per_row) * ch
        d.text((cx + 2, cy + 2), f"{n:02x}", fill=(255, 255, 0))
        r = render(pieces, cells)
        if r is None:
            continue
        pens, pals, left, top = r
        rgb = pal[256 + pals.astype(np.int32) * 16 + pens]
        img = Image.fromarray(np.dstack([rgb, np.where(pens > 0, 255, 0).astype(np.uint8)]), "RGBA")
        ax, ay = cx + 55, cy + 100
        img = img.crop((max(0, -(ax + left - cx)), max(0, -(ay + top - cy)), img.width, img.height))
        sheet.paste(img, (max(cx, ax + left), max(cy, ay + top)), img)
        d.point((ax, ay), fill=(255, 0, 0))
    sheet.save(argv[5])
    print(f"{len(ps)} poses -> {argv[5]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
