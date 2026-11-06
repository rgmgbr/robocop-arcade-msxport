#!/usr/bin/env python3
"""Counts the graphics cells of the arcade set: all, non-empty, and distinct non-empty.

Layouts from MAME 0.289's dec0 driver (docs/ARCADE_ANALYSIS.md, "Video formats"): every region is
split in four quarters, one bit plane each. A char (8x8) takes 8 bytes of each quarter; a tile or
sprite cell (16x16) takes 32 bytes of each quarter. A cell is empty when all its bytes are zero.
"Distinct" compares the four planes' bytes, so flipped copies still count as different cells.

usage: gfxcount.py <set .zip>
"""
from __future__ import annotations

import sys
import zipfile

# region: (cell size in pixels, bytes per cell per quarter, [(file, offset)], region size)
REGIONS = {
    "char (text, 8x8)": (8, 8, [("ep23", 0), ("ep22", 0x10000)], 0x20000),
    "tiles1 (16x16)": (16, 32, [("ep20", 0), ("ep21", 0x10000), ("ep18", 0x20000), ("ep19", 0x30000)], 0x40000),
    "tiles2 (16x16)": (16, 32, [("ep14", 0), ("ep15", 0x8000), ("ep16", 0x10000), ("ep17", 0x18000)], 0x20000),
    "sprites (16x16)": (16, 32, [("ep07", 0), ("ep06", 0x10000), ("ep11", 0x20000), ("ep10", 0x30000),
                                 ("ep09", 0x40000), ("ep08", 0x50000), ("ep13", 0x60000), ("ep12", 0x70000)],
                        0x80000),
}


def count(region: bytes, per_quarter: int) -> tuple[int, int, int]:
    q = len(region) // 4
    n = q // per_quarter
    nonempty, distinct = 0, set()
    for i in range(n):
        key = b"".join(region[k * q + i * per_quarter:k * q + (i + 1) * per_quarter] for k in range(4))
        if any(key):
            nonempty += 1
            distinct.add(key)
    return n, nonempty, len(distinct)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    with zipfile.ZipFile(argv[1]) as z:
        files = {n: z.read(n) for n in z.namelist()}
    print("region             cells  non-empty  distinct  SCREEN 5 bytes (distinct, 4 bpp)")
    for name, (size, per_quarter, parts, total) in REGIONS.items():
        region = bytearray(total)
        for f, off in parts:
            region[off:off + len(files[f])] = files[f]
        n, nonempty, distinct = count(bytes(region), per_quarter)
        print(f"{name:18} {n:5}  {nonempty:9}  {distinct:8}  {distinct * size * size // 2:9}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
