#!/usr/bin/env python3
"""The enemies' poses as the arcade shows them, from a MAME log (M3 of docs/PORT_PLAN.md).

`make playerlog OBJS=1` walks stage 1 and logs every 4 frames the object table ($FF8FC8, $48 bytes
an object, the type in byte 0, x at +2 and y at +6) and the shown sprite list's entries other than
RoboCop's (w0 = flags | Y, w1 = the cell code, w2 = palette << 12 | X). The pose emitters of the
68000 place an object's piece at X = dx + camera x + 256 - its x and Y = dy + camera y + 256 - its
y (9 bits): each entry is given to the object of the chosen types it fits best (|dx| + |dy|), and
an object's entries, as (w0's flags, dy, dx, palette, code), are its pose. The distinct poses are
kept with the object bytes they were seen with, to find the fields that choose them.

Outputs: <out>.png (a contact sheet: each type's distinct poses, rendered from the set's cells)
and <out>.txt (each pose: its type, how often seen, its pieces, the object's bytes once).

usage: enemyposes.py <objects.txt> <set .zip> <pal.bin> <palx.bin> <out prefix> [types, hex: 2b,01]
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from levelmap import palette  # noqa: E402
from obj_frames import render  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402


PALETTE = 10     # the thugs' sprite palette (stage 1's dense frames: palette 10 around each thug)


def s9(v: int) -> int:
    v &= 0x1FF
    return v - 0x200 if v >= 0x100 else v


def parse(path: Path, types: set[int]):
    """Yields (frame, camera x, camera y, objects {slot: bytes}, entries [(w0, w1, w2)])."""
    for line in path.read_text().splitlines():
        head, _, rest = line.partition(" | ")
        objs_part, _, spr_part = rest.partition(" | spr ")
        f = head.split()
        frame, cx, cy = int(f[0]), int(f[2]), int(f[3])
        objs = {}
        for item in objs_part.split():
            k, _, hexs = item.partition(":")
            b = bytes.fromhex(hexs)
            if b[0] in types:
                objs[int(k)] = b
        entries = [tuple(int(v, 16) for v in e.split(":")) for e in spr_part.split()]
        yield frame, cx, cy, objs, entries


def main(argv: list[str]) -> int:
    if len(argv) not in (6, 7):
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    types = {int(t, 16) for t in (argv[6] if len(argv) == 7 else "2b,01").split(",")}
    poses: dict[tuple, dict] = {}
    for frame, cx, cy, objs, entries in parse(Path(argv[1]), types):
        if not objs:
            continue
        mine: dict[int, list] = {k: [] for k in objs}
        for w0, w1, w2 in entries:
            if w2 >> 12 != PALETTE:
                continue
            best = None
            for k, b in objs.items():
                x, y = int.from_bytes(b[2:4], "big"), int.from_bytes(b[6:8], "big")
                dx = s9((w2 & 0x1FF) - (cx + 256 - x))
                dy = s9((w0 & 0x1FF) - (cy + 256 - y))
                if abs(dx) < 48 and abs(dy) < 96 and (best is None or abs(dx) + abs(dy) < best[0]):
                    best = (abs(dx) + abs(dy), k, dx, dy)
            if best:
                _, k, dx, dy = best
                mine[k].append((w0 & 0xFE00, dy, dx, w2 & 0xF000, w1))
        for k, pieces in mine.items():
            if not pieces:
                continue
            key = (objs[k][0], tuple(pieces))
            p = poses.setdefault(key, {"n": 0, "obj": objs[k], "frame": frame})
            p["n"] += 1
    cells = sprite_cells(Path(argv[2]))
    arc = palette(Path(argv[3]).read_bytes(), Path(argv[4]).read_bytes()).astype(np.int32)
    keys = sorted(poses, key=lambda k: (k[0], -poses[k]["n"]))
    out = Path(argv[5])
    with open(out.with_suffix(".txt"), "w") as t:
        for i, key in enumerate(keys):
            p = poses[key]
            t.write(f"{i} type {key[0]:02x} seen {p['n']} (frame {p['frame']}) obj {p['obj'].hex()} pieces "
                    + " ".join(f"{w0:04x}/{dy}/{dx}/{w3 >> 12}/{code:04x}" for w0, dy, dx, w3, code in key[1]) + "\n")
    cw, ch, per = 96, 120, 16
    rows = -(-len(keys) // per)
    sheet = Image.new("RGB", (cw * per, ch * max(rows, 1)), (40, 40, 60))
    dr = ImageDraw.Draw(sheet)
    for i, key in enumerate(keys):
        cxp, cyp = (i % per) * cw, (i // per) * ch
        r = render([(w0, dy, dx, w3, code & 0xFFF) for w0, dy, dx, w3, code in key[1]], cells)
        if r is not None:
            pens, pals, left, top = r
            rgb = arc[256 + pals.astype(np.int32) * 16 + pens.astype(np.int32)].astype(np.uint8)
            img = Image.fromarray(np.dstack([rgb, np.where(pens > 0, 255, 0).astype(np.uint8)]), "RGBA")
            ax, ay = cxp + 48, cyp + 112
            sheet.paste(img, (ax + left, ay + top), img)
            dr.point((ax, ay), fill=(255, 0, 0))
        dr.text((cxp + 2, cyp + 2), f"{i} {key[0]:02x} x{poses[key]['n']}", fill=(255, 255, 0))
    sheet.save(out.with_suffix(".png"))
    print(f"{len(keys)} distinct poses of types {sorted(f'{t:02x}' for t in types)} -> {out.with_suffix('.png')}, .txt")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
