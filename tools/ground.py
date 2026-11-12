#!/usr/bin/env python3
"""A stage's ground for the MSX: the arcade's ground probe (`ground_probe`, $1C32) read over the stage.

The 68000 asks the ground at a world point (x, y): the stage's block map at $2008C (by stage: 16 x 16
bytes, a 256 x 256 px block a byte, 0 none) gives the block, the stage's attributes at $2001C give its
cell's byte (256 bytes a block: 16 x 16 cells of 16 px, row by row). The probe also looks at the
solids ($FFB3D6: crates, $181 inside one) and at the objects with a ground box ($20FC by type: $11
and $1A) when the cell is 0. The cells' bytes (REA: ground_probe, player_ground $188BA, obj_after
$76AE, obj_1e $A626, task_17 $7192):
- 0: nothing;
- bit 7 set: solid. $81 the street (task_17's bullets spark on it, a dead type $02 lands only on it,
  obj_step6 tells the street from a ledge by it), $82 a ledge or floor, $8C and $8D floors the
  grenade lands on as on $81; $84-$8B shaped cells: $85 and $89 a diagonal under a solid top row (a
  16-bit mask a pixel row at $18AD4, bit x set = solid; player_ground puts RoboCop back elsewhere),
  $87 and $8B handled with them ($0AA0's bits), the others plain solid;
- $10 and $11 (bit 7 clear: not solid for the objects): RoboCop's stairs, his y in the cell
  15 - (x & 15) on $10 and x & 15 on $11; $12 a stair's end (his y snapped to the cell, then $81).
The ground block map ($2008C) can hold blocks beyond the picture's (walls at the ends, e.g. stage 1's
block 7 at block columns 0 and 7): only the picture's box is written, as the probe never reaches
past the camera's locked edges with RoboCop.

Writes <out>.gnd: the stage's cells over the MSX map, the front layer's box (the picture of
tools/levelmap.py and tools/msxlevel.py: from block (column, row) (bx0, by0) of the front block map
$20000 to its last used block), a byte each (the arcade's own value), row by row: columns x rows
bytes, the map's cell (c, r) at r * columns + c, world (256 * bx0 + 16 c, 256 * by0 + 16 r) (stage 1:
96 x 16 from (256, 256), as tools/mkrom.py reads it). And <out>_ground.png: the stage with the
cells outlined (red: $81, yellow: other solid, cyan: the stairs $10-$12, magenta: other non-zero),
with the box, its size and the attributes' counts on stdout.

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


def front_box(prog: bytes, stage: int) -> tuple[int, int, int, int]:
    """The front block map's used blocks ($20000 by stage): (first column, first row, columns, rows)."""
    at = struct.unpack_from(">I", prog, 0x20000 + 4 * (stage - 1))[0]
    used = [(i % 16, i // 16) for i in range(256) if prog[at + i]]
    c0, r0 = min(c for c, _ in used), min(r for _, r in used)
    c1, r1 = max(c for c, _ in used), max(r for _, r in used)
    return c0, r0, c1 - c0 + 1, r1 - r0 + 1


def main(argv: list[str]) -> int:
    if len(argv) not in (5, 6):
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    prog = Path(argv[1]).read_bytes()
    stage = int(argv[2])
    bx0, by0, bcols, brows = front_box(prog, stage)
    cols = int(argv[5]) if len(argv) == 6 else 16 * bcols
    rows = 16 * brows
    x0, y0 = 256 * bx0, 256 * by0
    grid = bytearray()
    for row in range(rows):
        for col in range(cols):
            grid.append(probe(prog, stage, x0 + 16 * col, y0 + 16 * row))
    out = Path(argv[4])
    out.with_suffix(".gnd").write_bytes(bytes(grid))
    counts = Counter(grid)
    print(f"stage {stage}: {cols} x {rows} cells from world ({x0}, {y0}); attributes "
          + ", ".join(f"{k:02x}: {v}" for k, v in sorted(counts.items())))
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return 0
    im = Image.open(argv[3]).convert("RGB")
    d = ImageDraw.Draw(im)
    for row in range(rows):
        for col in range(cols):
            a = grid[row * cols + col]
            if not a:
                continue
            colour = ((255, 0, 0) if a == 0x81 else (255, 255, 0) if a & 0x80 else
                      (0, 255, 255) if 0x10 <= a <= 0x12 else (255, 0, 255))
            d.rectangle((16 * col, 16 * row, 16 * col + 15, 16 * row + 15), outline=colour)
    im.save(str(out) + "_ground.png")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
