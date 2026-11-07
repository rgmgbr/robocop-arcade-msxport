#!/usr/bin/env python3
"""RoboCop's sprite frames, read from the arcade's own tables (M2 of docs/PORT_PLAN.md).

The player's sprite emitter (player_put_frame, $191C0) takes a frame number and reads its record
through the pointer table at $196EA (docs/ARCADE_ANALYSIS.md, "RoboCop's frames"):

- word 0: one bit per piece, set when the piece is two cells tall (MXC06 height bit $0800); bit 15
  set: the frame is never mirrored;
- word 1: bits OR-ed into each entry's word 2 (bits 15-12: the palette);
- then per piece: the cell code (word), dx and dy (signed bytes), until the code $FFFF.

A piece's entry: X = $FFB25E + dx (mirrored: -16 - dx), Y = $FFB260 + $FFB252 + dy. MXC06 draws an
entry at x = 240 - X, y = 240 - Y, its upper cell 16 lines higher. On screen a piece's left edge is
therefore at (the anchor) - 16 - dx and its lower cell's top at (the anchor) - 16 - dy: dx grows to
the left, dy upwards.

This version renders every frame with the stage's sprite palette into a contact sheet, for reading.

usage: robocop_frames.py <set .zip> <maincpu.bin> <pal.bin> <palx.bin> <out.png>   (numpy, Pillow)
"""
from __future__ import annotations

import struct
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from levelmap import decode_tiles, palette  # noqa: E402

FRAME_TABLE = 0x196EA
SPRITE_FILES = [("ep07", 0), ("ep06", 0x10000), ("ep11", 0x20000), ("ep10", 0x30000),
                ("ep09", 0x40000), ("ep08", 0x50000), ("ep13", 0x60000), ("ep12", 0x70000)]


def sprite_cells(zip_path: Path) -> np.ndarray:
    region = bytearray(0x80000)
    with zipfile.ZipFile(zip_path) as z:
        for f, off in SPRITE_FILES:
            data = z.read(f)
            region[off:off + len(data)] = data
    return decode_tiles(bytes(region))


def frames(prog: bytes) -> list[dict]:
    """The frame records: flags, word-2 bits and pieces (code, dx, dy, tall)."""
    out = []
    i = 0
    while True:
        (at,) = struct.unpack_from(">I", prog, FRAME_TABLE + 4 * i)
        if not 0x19000 <= at < 0x20000:
            break
        flags, w2 = struct.unpack_from(">HH", prog, at)
        q, pieces = at + 4, []
        while True:
            (code,) = struct.unpack_from(">H", prog, q)
            if code == 0xFFFF:
                break
            dx, dy = struct.unpack_from(">bb", prog, q + 2)
            pieces.append((code, dx, dy, bool(flags >> len(pieces) & 1)))
            q += 4
        out.append({"n": i, "at": at, "flags": flags, "w2": w2, "pieces": pieces})
        i += 1
    return out


def render(fr: dict, cells: np.ndarray, mirror: bool = False):
    """The frame as pens (0 = transparent) and palettes, in a box whose origin is the anchor:
    returns (pens, pals, left, top), left/top being the box's offset from the anchor."""
    boxes = []
    for code, dx, dy, tall in fr["pieces"]:
        h = 2 if tall else 1
        if mirror:
            dx = -16 - dx
        x0, y_low = -16 - dx, -16 - dy
        boxes.append((code & ~(h - 1) if tall else code, x0, y_low - 16 * (h - 1), h))
    left = min(b[1] for b in boxes)
    top = min(b[2] for b in boxes)
    right = max(b[1] + 16 for b in boxes)
    bottom = max(b[2] + 16 * b[3] for b in boxes)
    pens = np.zeros((bottom - top, right - left), np.uint8)
    pals = np.zeros_like(pens)
    pal = fr["w2"] >> 12
    for code, x0, y0, h in boxes:
        for r in range(h):  # the upper cell holds the lower code
            cell = cells[code + r]
            if mirror:
                cell = cell[:, ::-1]
            ys, xs = y0 - top + 16 * r, x0 - left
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
    frs = frames(prog)
    cw, ch, per_row = 104, 120, 10
    rows = -(-len(frs) // per_row)
    sheet = Image.new("RGB", (cw * per_row, ch * rows), (40, 40, 60))
    d = ImageDraw.Draw(sheet)
    for fr in frs:
        pens, pals, left, top = render(fr, cells)
        rgb = pal[256 + pals.astype(np.int32) * 16 + pens]
        img = np.dstack([rgb, np.where(pens > 0, 255, 0).astype(np.uint8)])
        cx, cy = (fr["n"] % per_row) * cw, (fr["n"] // per_row) * ch
        ax, ay = cx + 60, cy + 100  # the anchor
        sheet.paste(Image.fromarray(img, "RGBA"), (ax + left, ay + top), Image.fromarray(img, "RGBA"))
        d.point((ax, ay), fill=(255, 0, 0))
        d.text((cx + 2, cy + 2), f"{fr['n']:02x}", fill=(255, 255, 0))
    sheet.save(argv[5])
    print(f"{len(frs)} frames -> {argv[5]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
