#!/usr/bin/env python3
"""Silhouette rectangles for BOBs: how much VDP work an exact rectangle cover saves (stage 4 of
docs/MSX_FEASIBILITY.md).

Takes the objects of one sprite palette (default 10, the common thugs) from the densest frames
`make stages` saved (build/mame/stage<N>/dense_*.bin: the sprite list on screen), renders each
distinct animation frame's silhouette from the set's graphics (MAME's layout), and splits its rows
into bands: each band is one rectangle from its leftmost to its rightmost opaque pixel. The bands
are chosen by dynamic programming to minimise (pixels covered + COST x rectangles), COST being one
command's setup in pixel-equivalents. Every opaque pixel stays covered, so the picture drawn with
LMMM TIMP over these rectangles is the same as with the whole box.

Prints, per distinct frame and on average: the box's pixels, the opaque pixels, the rectangles'
pixels and count. Writes the rectangles of the whole 32x64 frames (the thugs grouped right: 2
columns x 4 cells) as z80asm data, bobrects.inc (NFRAMES, a frame table, then per frame the count
and x, y, width, height bytes per rectangle), for msx/bench/bobrects.asm.

usage: bobrects.py <set .zip> <build/mame> <out dir> [palette] [cost]
"""
from __future__ import annotations

import struct
import sys
import zipfile
from pathlib import Path

SPRITE_FILES = [("ep07", 0), ("ep06", 0x10000), ("ep11", 0x20000), ("ep10", 0x30000),
                ("ep09", 0x40000), ("ep08", 0x50000), ("ep13", 0x60000), ("ep12", 0x70000)]


def load_region(zip_path: Path) -> bytes:
    region = bytearray(0x80000)
    with zipfile.ZipFile(zip_path) as z:
        for f, off in SPRITE_FILES:
            data = z.read(f)
            region[off:off + len(data)] = data
    return bytes(region)


def cell_mask(region: bytes, code: int) -> list[list[bool]]:
    q = len(region) // 4
    rows = []
    for row in range(16):
        bits = [False] * 16
        for quarter in range(4):
            base = quarter * q + code * 32
            for half, byte in ((0, base + 16 + row), (8, base + row)):
                v = region[byte]
                for x in range(8):
                    if v & (0x80 >> x):
                        bits[half + x] = True
        rows.append(bits)
    return rows


def objects(spr: list[int], palette: int) -> list[tuple]:
    """Sprite entries of one palette grouped into objects: entries side by side (x 16 apart) with
    the same y and height. Returns (columns' codes, height, flip x, flip y) per object."""
    entries, offs = [], 0
    while offs < 256:
        w0, w1, w2 = spr[offs * 4], spr[offs * 4 + 1], spr[offs * 4 + 2]
        if not w0 & 0x8000:
            offs += 1
            continue
        wd = 1 << ((w0 >> 9) & 3)
        for c in range(wd):
            code = spr[(offs + c) * 4 + 1] & 0x1FFF
            entries.append((w2 & 0x1FF, w0 & 0x1FF, 1 << ((w0 >> 11) & 3), code, w2 >> 12,
                            bool(w0 & 0x2000), bool(w0 & 0x4000), c))
        offs += wd
    out, cur = [], []
    for e in entries:
        if e[4] != palette:
            continue
        if cur and (e[1] != cur[-1][1] or e[2] != cur[-1][2] or abs(e[0] - cur[-1][0]) != 16):
            out.append(cur)
            cur = []
        cur.append(e)
    if cur:
        out.append(cur)
    return [(tuple(c[3] for c in o), o[0][2], o[0][5], o[0][6]) for o in out]


def render(region: bytes, codes: tuple, h: int, fx: bool, fy: bool) -> list[list[bool]]:
    """The object's mask, columns left to right as the screen shows them (column 0 is rightmost
    in MXC06 order), cells stacked upwards."""
    cols = []
    for code in codes:
        code &= ~(h - 1)
        cells = [cell_mask(region, code + r if fy else code + h - 1 - r) for r in range(h)]
        col = []
        for r in reversed(range(h)):  # row 0 is the top cell
            cell = cells[r]
            col.extend(row[::-1] if fx else row for row in (cell[::-1] if fy else cell))
        cols.append(col)
    cols.reverse()
    height = 16 * h
    return [sum((cols[c][y] for c in range(len(cols))), []) for y in range(height)]


def cover(mask: list[list[bool]], cost: int) -> list[tuple[int, int, int, int]]:
    """Optimal bands of rows (x, y, width, height) covering every opaque pixel."""
    spans = []
    for row in mask:
        xs = [x for x, v in enumerate(row) if v]
        spans.append((min(xs), max(xs)) if xs else None)
    n = len(spans)
    best = [0] + [None] * n
    choice = [0] * (n + 1)
    for j in range(1, n + 1):
        if spans[j - 1] is None and best[j - 1] is not None:
            best[j], choice[j] = best[j - 1], -1  # an empty row needs nothing
            continue
        lo, hi, top = 999, -1, None
        for i in range(j, 0, -1):
            if spans[i - 1] is not None:
                lo, hi = min(lo, spans[i - 1][0]), max(hi, spans[i - 1][1])
            if best[i - 1] is None or hi < 0:
                continue
            c = best[i - 1] + (hi - lo + 1) * (j - i + 1) + cost
            if best[j] is None or c < best[j]:
                best[j], choice[j] = c, i
    rects, j = [], n
    while j > 0:
        i = choice[j]
        if i == -1:
            j -= 1
            continue
        rows = [s for s in spans[i - 1:j] if s]
        lo, hi = min(s[0] for s in rows), max(s[1] for s in rows)
        rects.append((lo, i - 1, hi - lo + 1, j - i + 1))
        j = i - 1
    rects.reverse()
    for y, row in enumerate(mask):  # every opaque pixel is covered
        for x, v in enumerate(row):
            assert not v or any(rx <= x < rx + rw and ry <= y < ry + rh for rx, ry, rw, rh in rects)
    return rects


def main(argv: list[str]) -> int:
    if len(argv) < 4:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    region = load_region(Path(argv[1]))
    palette = int(argv[4]) if len(argv) > 4 else 10
    cost = int(argv[5]) if len(argv) > 5 else 24
    seen = {}
    for dump in sorted(Path(argv[2]).glob("stage*/dense_*.bin")):
        spr = list(struct.unpack(">1024H", dump.read_bytes()))
        for obj in objects(spr, palette):
            seen.setdefault(obj, dump.parent.name)
    rows = []
    for (codes, h, fx, fy), where in seen.items():
        mask = render(region, codes, h, fx, fy)
        box = len(mask) * len(mask[0])
        opaque = sum(map(sum, mask))
        rects = cover(mask, cost)
        area = sum(w * hh for _, _, w, hh in rects)
        rows.append((area / box, box, opaque, area, len(rects), rects, where, len(mask[0]), len(mask)))
    rows.sort(key=lambda r: r[0])
    print(f"palette {palette}: {len(rows)} distinct frames; command cost {cost} px")
    print("  box   opaque  rect px  rects  (rect px / box)  where")
    for share, box, opaque, area, n, _, where, w, h in rows:
        print(f"  {w}x{h}  {opaque:5}  {area:6}  {n:4}   {100 * share:5.1f} %  {where}")
    if rows:
        mean = sum(r[0] for r in rows) / len(rows)
        print(f"mean: rectangles cover {100 * mean:.1f} % of the box; opaque pixels "
              f"{100 * sum(r[2] / r[1] for r in rows) / len(rows):.1f} %; rectangles a frame "
              f"{sum(r[4] for r in rows) / len(rows):.1f}")
        whole = [r for r in rows if r[7] == 32 and r[8] == 64]  # whole thugs: 2 columns x 4 cells
        out = Path(argv[3])
        out.mkdir(parents=True, exist_ok=True)
        lines = [f"; {len(whole)} whole 32x64 frames of palette {palette} (command cost {cost} px):",
                 f"NFRAMES: equ {len(whole)}", "frames:"]
        lines += [f"        dw frame{i}" for i in range(len(whole))]
        for i, r in enumerate(whole):
            lines.append(f"frame{i}:  ; {r[4]} rectangles, {r[3]} of {r[1]} pixels ({r[6]})")
            lines.append(f"        db {len(r[5])}")
            lines += [f"        db {x},{y},{w},{h}" for x, y, w, h in r[5]]
        (out / "bobrects.inc").write_text("\n".join(lines) + "\n")
        if whole:
            print(f"whole 32x64 frames: {len(whole)}, rectangles cover {100 * sum(r[0] for r in whole) / len(whole):.1f} % "
                  f"of the box with {sum(r[4] for r in whole) / len(whole):.1f} rectangles on average: {out / 'bobrects.inc'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
