#!/usr/bin/env python3
"""A stage's ground for the MSX: the arcade's ground probe (`ground_probe`, $1C32) read over the stage.

The 68000 asks the ground at a world point (x, y): the stage's block map at $2008C (by stage: 16 x 16
bytes, a 256 x 256 px block a byte, 0 none) gives the block, the stage's attributes at $2001C give its
cell's byte (256 bytes a block: 16 x 16 cells of 16 px, row by row). Bit 7 set is solid ground; $81
is the street (task_17's bullets spark on it; obj_step6's thug killed elsewhere falls as a type
$02). The probe also looks at the moving platforms ($FFB3D6) when the cell is 0: none in stage 1.

Writes <out>.gnd: the stage's cells over the MSX map (96 columns from world x 256, 16 rows from world
y 256), a byte each, row by row (the engine reads it in the map's bank), and <out>_ground.png: the
stage with the solid cells outlined (red: $81, yellow: other solid, cyan: other non-zero), with the
attributes' counts on stdout.

usage: ground.py <maincpu.bin> <stage> <stage picture .png> <out prefix> [columns]
"""
from __future__ import annotations

import struct
import sys
from collections import Counter
from pathlib import Path


def probe(prog: bytes, stage: int, x: int, y: int) -> int:
    bmap = struct.unpack_from(">I", prog, 0x2008C + 4 * (stage - 1))[0]
    blk = prog[bmap + ((y >> 4) & 0xFFF0) + (x >> 8)]
    if blk == 0:
        return 0
    attrs = struct.unpack_from(">I", prog, 0x2001C + 4 * (stage - 1))[0]
    return prog[attrs + (blk - 1) * 256 + (y & 0xF0) + ((x >> 4) & 0xF)]


def main(argv: list[str]) -> int:
    if len(argv) not in (5, 6):
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    prog = Path(argv[1]).read_bytes()
    stage = int(argv[2])
    cols = int(argv[5]) if len(argv) == 6 else 96
    grid = bytearray()
    for row in range(16):
        for col in range(cols):
            grid.append(probe(prog, stage, 256 + 16 * col, 256 + 16 * row))
    out = Path(argv[4])
    out.with_suffix(".gnd").write_bytes(bytes(grid))
    counts = Counter(grid)
    print(f"stage {stage}: {cols} x 16 cells; attributes " + ", ".join(f"{k:02x}: {v}" for k, v in sorted(counts.items())))
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return 0
    im = Image.open(argv[3]).convert("RGB")
    d = ImageDraw.Draw(im)
    for row in range(16):
        for col in range(cols):
            a = grid[row * cols + col]
            if not a:
                continue
            colour = (255, 0, 0) if a == 0x81 else (255, 255, 0) if a & 0x80 else (0, 255, 255)
            d.rectangle((16 * col, 16 * row, 16 * col + 15, 16 * row + 15), outline=colour)
    im.save(str(out) + "_ground.png")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
