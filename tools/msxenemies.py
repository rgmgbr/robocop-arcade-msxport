#!/usr/bin/env python3
"""The enemies in MSX hardware sprites (M3 of docs/PORT_PLAN.md): their frames (tools/enemy_frames.py,
as obj_draw draws them) cut like RoboCop's (tools/msxsprites.py's Converter, robocop2's method):

- bands of 16 lines ending on the object's position line (their feet), 16x16 boxes, one colour or
  an OR pair a box line, over the stage's whole frozen palette (pairs p, q with p|q any entry);
- at most BOB_CAP sprites on a line (RoboCop has 5 of the 8; docs/PORT_PLAN.md, "The sprite
  budget") and at most MAX_SPR in a picture (the 32-entry sprite table);
- both facings of each frame.

Writes <out>/enemies_<type>.npz (each picture's MSX look and anchor) and <out>/enemies.png (arcade |
MSX with the default colour grade, every picture), and prints the sprite counts.

usage: msxenemies.py <set .zip> <maincpu.bin> <pal.bin> <palx.bin> <stage .pal> <out dir> <type hex>...
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from enemy_frames import entries, frame_set, pieces, render  # noqa: E402
from levelmap import palette  # noqa: E402
from msxgrade import DEFAULT as GRADE_DEFAULT, grade_pal  # noqa: E402
from msxlevel import LAB_W, lab  # noqa: E402
from msxsprites import Converter  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

BOB_CAP = 3      # an enemy's sprites on a line, at most
MAX_SPR = 10     # an enemy's sprites in one picture, at most
MATCH_SHOWN = True   # the arcade's colours matched to the entries as the screen shows them (the
                     # default colour grade), not to the plain ones: new content, made to look right


def picture(prog: bytes, at: int, facing: bool, cells: np.ndarray):
    """A frame's virtual pens (16 x the sprite palette + the pen) and its anchor (x, y) in them."""
    pens, pals, left, top = render(entries(pieces(prog, at), facing), cells)
    img = np.where(pens > 0, pals.astype(np.int32) * 16 + pens, 0).astype(np.uint8)
    return img, -left, -top


def main(argv: list[str]) -> int:
    if len(argv) < 8:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    arc = palette(Path(argv[3]).read_bytes(), Path(argv[4]).read_bytes())
    raw = Path(argv[5]).read_bytes()
    msx = np.array([((raw[2 * i] >> 4) & 7, raw[2 * i + 1] & 7, raw[2 * i] & 7) for i in range(16)])
    g = grade_pal(raw, GRADE_DEFAULT)
    shown = (np.array([((g[2 * i] >> 4) & 7, g[2 * i + 1] & 7, g[2 * i] & 7) for i in range(16)]) * 255 // 7).astype(np.uint8)
    out = Path(argv[6])
    out.mkdir(parents=True, exist_ok=True)
    target = shown.astype(np.float64) if MATCH_SHOWN else msx * 255.0 / 7
    dpen = (((lab(arc[256:512].astype(np.float64))[:, None, :] - lab(target)[None]) ** 2) * LAB_W).sum(-1)
    conv = Converter(dpen, BOB_CAP)
    conv.wide = True
    sheet_items = []
    for t in argv[7:]:
        typ = int(t, 16)
        looks, anchors, counts, per_line = {}, [], [], []
        for k, at in enumerate(frame_set(prog, typ)):
            for facing in (False, True):
                img, ax, ay = picture(prog, at, facing, cells)
                lay = conv.layout(img, ay)
                n = sum(len(b) + sum(1 for x in b if x["has_b"]) for _, b in lay)
                look = np.zeros_like(img)
                for y, boxes in lay:
                    for b in boxes:
                        for r in range(16):
                            for c in range(16):
                                yy, xx = y + r, b["x"] + c
                                if 0 <= yy < look.shape[0] and 0 <= xx < look.shape[1] and b["look"][r, c] and not look[yy, xx]:
                                    look[yy, xx] = b["look"][r, c]
                name = f"f{k + 1}{'F' if facing else ''}"
                looks[name] = look
                anchors.append((ax, ay))
                counts.append(n)
                per_line.append(max(len(b) + sum(1 for x in b if x["has_b"]) for _, b in lay))
                sheet_items.append((f"{typ:02x}.{name[1:]}", img, look, ax, ay, n))
        np.savez_compressed(out / f"enemies_{typ:02x}.npz", **looks, anchors=np.array(anchors))
        over = sum(1 for n in counts if n > MAX_SPR)
        print(f"type {typ:02x}: {len(counts)} pictures; sprites a picture: max {max(counts)}, mean {np.mean(counts):.1f}"
              f" ({over} over {MAX_SPR}); most on a line {max(per_line)}")
    cw, ch, per = 150, 110, 8
    rows = -(-len(sheet_items) // per)
    sheet = Image.new("RGB", (cw * per, ch * rows), (40, 40, 60))
    dr = ImageDraw.Draw(sheet)
    for i, (name, img, look, ax, ay, n) in enumerate(sheet_items):
        cx, cy = (i % per) * cw, (i // per) * ch
        for src, dx in ((img, 0), (look, 72)):
            rgb = np.zeros(src.shape + (3,), np.uint8)
            m = src > 0
            rgb[m] = arc[256 + src[m].astype(np.int32)] if src is img else shown[src[m]]
            im = Image.fromarray(np.dstack([rgb, np.where(m, 255, 0).astype(np.uint8)]), "RGBA")
            sheet.paste(im, (cx + 36 + dx - ax, cy + 104 - ay), im)
        dr.text((cx + 2, cy + 2), f"{name} {n}", fill=(255, 255, 0))
    sheet.save(out / "enemies.png")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
