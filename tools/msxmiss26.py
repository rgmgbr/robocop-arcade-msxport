#!/usr/bin/env python3
"""$25's homing missile (type $26, obj_26 $C24C, draw_26 $C3F2) and its launch flash in hardware sprites (sprite mode 2,
OR pairs as RoboCop's: tools/msxsprites.py), at 1:1 (a projectile: the world is not scaled).

The arcade (V: tools/enemy_frames.py on maincpu.bin; docs/dossiers/F12_map7.md 4):
- 32 frames of one 16 x 16 cell in palette 4: direction d (0 right, 4 down, 8 left, 12 up) is frame d + 1, its other
  flame d + 17 (draw_26: + 16 while bit 0 of the tick counter $FF800B is clear). Directions 5-11 are the mirrors of
  3-1, 15-13 (d and 8 - d, mod 16; 4 and 12 their own): 9 unique, the other 7 mirrored while loading here.
- The launch flash ($3ACE0: 4 frames, one every 2 ticks, at the launch spot), palette 4: 32 x 32, 32 x 32, 32 x 32 and
  16 x 32 boxes, cut here into the 16 x 16 cells that hold pixels.

The MSX: each 16 x 16 cell is two sprites, A and B (B right after A, its colours with CC = 40h): per line a colour p
for A's pixels, q for B's, p | q where both are set, chosen among map 7's entries (tools/m27.py PALETTES[7]) by the
user's rule's cost (tools/look67.py cost) over the line's pixels (each pixel taking the nearest of p, q, p | q, or
left out when a line has more colours than the pair holds: counted).

Writes <out>/miss26.bin (the blob: per unique direction and flame, then per flash cell: A's pattern (32), B's (32),
A's colours (16), B's colours (16, CC set)), miss26.inc (M26_* equates and the tables: by direction its unique
picture and whether it is mirrored; the flash's cells and places) and, with --preview PNG, the preview: the arcade's
frames beside the MSX's and the sprites a line in the worst case (RoboCop's 5, a missile's 2, the flash's, a shell).

usage: msxmiss26.py <set .zip> <maincpu.bin> <mame dir (stagepal7/)> <out dir> [--preview PNG]
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import look67  # noqa: E402
import m27  # noqa: E402
from enemy_frames import frame_set  # noqa: E402
from levelmap import palette  # noqa: E402
from msxenemies import picture  # noqa: E402
from msxsprites import CAP, pattern_bytes  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

TYPE = 0x26
FLASH = 0x3ACE0
UNIQUE = [0, 1, 2, 3, 4, 12, 13, 14, 15]        # the right half and the verticals; d and 8 - d mirrored
MIRROR_OF = {d: (8 - d) % 16 for d in range(16) if d not in UNIQUE}


def pair_line(arc_row: np.ndarray, msx: np.ndarray, cost_tab: dict):
    """A line's best (p, q) and each pixel's layers (bit 0 A, bit 1 B): arc_row is the line's arcade RGB (16 x 3,
    None where clear). Returns p, q, the layers, the line's cost and its pixels left out."""
    idx = [i for i in range(16) if arc_row[i] is not None]
    if not idx:
        return 0, 0, np.zeros(16, np.uint8), 0.0, 0
    cols = np.array([arc_row[i] for i in idx], np.int64)
    c = look67.cost(cols, msx)          # n x 16
    best = None
    for p in range(1, 16):
        for q in range(0, 16):
            opts = [(p, 1)] + ([(q, 2), (p | q, 3)] if q else [])
            cc = np.stack([c[:, e] for e, _ in opts], 1)
            k = cc.argmin(1)
            tot = float(cc[np.arange(len(idx)), k].sum())
            if best is None or tot < best[0]:
                best = (tot, p, q, [opts[j][1] for j in k])
    tot, p, q, lay = best
    layers = np.zeros(16, np.uint8)
    for i, l in zip(idx, lay):
        layers[i] = l
    return p, q, layers, tot, 0


def sprite_pair(img: np.ndarray, arc: np.ndarray, msx: np.ndarray):
    """A 16 x 16 picture of arcade pens (0 clear): A's and B's bits, their colours by line, and the MSX render."""
    a = np.zeros((16, 16), np.uint8)
    b = np.zeros((16, 16), np.uint8)
    ca, cb = np.zeros(16, np.uint8), np.zeros(16, np.uint8)
    shown = np.zeros((16, 16), np.uint8)
    for y in range(16):
        row = [arc[256 + int(img[y, x])] if img[y, x] else None for x in range(16)]
        p, q, lay, _, _ = pair_line(row, msx, {})
        a[y] = (lay & 1) > 0
        b[y] = (lay & 2) > 0
        ca[y], cb[y] = p, q
        shown[y] = np.where(lay == 3, p | q, np.where(lay == 1, p, np.where(lay == 2, q, 0)))
    return a, b, ca, cb, shown


def cell16(img: np.ndarray, ax: int, ay: int):
    """A picture cut into the 16 x 16 cells that hold pixels: [(cell, dx, dy)] (dx, dy: its top left from the anchor)."""
    h, w = img.shape
    hh, ww = -(-h // 16) * 16, -(-w // 16) * 16
    pad = np.zeros((hh, ww), img.dtype)
    pad[:h, :w] = img
    out = []
    for y in range(0, hh, 16):
        for x in range(0, ww, 16):
            c = pad[y:y + 16, x:x + 16]
            if c.any():
                out.append((c, x - ax, y - ay))
    return out


def main(argv: list[str]) -> int:
    argv = list(argv)
    preview = None
    if "--preview" in argv:
        i = argv.index("--preview")
        preview = argv[i + 1]
        del argv[i:i + 2]
    if len(argv) != 5:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    mame, out = Path(argv[3]), Path(argv[4])
    L = lambda a: struct.unpack_from(">I", prog, a)[0]
    arc = palette((mame / "stagepal7" / "frame_pal.bin").read_bytes(),
                  (mame / "stagepal7" / "frame_palx.bin").read_bytes()).astype(np.int64)
    msx = look67.pal_text(m27.PALETTES[7]).astype(np.int64)
    fs = frame_set(prog, TYPE)
    assert len(fs) == 32, len(fs)
    pics = [picture(prog, at, False, cells, 4) for at in fs]
    for img, ax, ay in pics:
        assert img.shape == (16, 16) and (ax, ay) == (7, 7), (img.shape, ax, ay)
    mir_ok = all(np.array_equal(pics[d][0], pics[MIRROR_OF[d]][0][:, ::-1])
                 and np.array_equal(pics[16 + d][0], pics[16 + MIRROR_OF[d]][0][:, ::-1]) for d in MIRROR_OF)
    blob = bytearray()
    shown = {}
    for fl in range(2):
        for d in UNIQUE:
            a, b, ca, cb, sh = sprite_pair(pics[fl * 16 + d][0], arc, msx)
            blob += pattern_bytes(a) + pattern_bytes(b) + bytes(ca) + bytes(int(v) | 0x40 for v in cb)
            shown[(fl, d)] = sh
    for d, s in MIRROR_OF.items():
        for fl in range(2):
            shown[(fl, d)] = shown[(fl, s)][:, ::-1]
    flash = [picture(prog, L(FLASH + 4 * k), False, cells, 4) for k in range(4)]
    fl_cells = []
    for k, (img, ax, ay) in enumerate(flash):
        for c, dx, dy in cell16(img, ax, ay):
            a, b, ca, cb, sh = sprite_pair(c, arc, msx)
            blob += pattern_bytes(a) + pattern_bytes(b) + bytes(ca) + bytes(int(v) | 0x40 for v in cb)
            fl_cells.append((k, dx, dy, sh, c))
    # sprites a line: the flash's frames (2 layers a cell) by line, RoboCop's CAP, a missile's 2, a shell's 1
    per_line = []
    for k in range(4):
        rows = {}
        for kk, dx, dy, sh, c in fl_cells:
            if kk != k:
                continue
            for y in range(16):
                if c[y].any():
                    rows[dy + y] = rows.get(dy + y, 0) + 2
        per_line.append(max(rows.values()))
    out.mkdir(parents=True, exist_ok=True)
    (out / "miss26.bin").write_bytes(bytes(blob))
    n_unique = 2 * len(UNIQUE)
    inc = ["; generated by tools/msxmiss26.py: $26 (the homing missile) and its launch flash, sprite mode 2 OR pairs",
           f"M26_LEN:    equ {len(blob)}             ; the blob's bytes",
           "M26_PIC:    equ 96              ; a picture: A's pattern, B's pattern, A's colours, B's colours (CC set)",
           f"M26_UNIQUE: equ {n_unique}              ; the missile's pictures: flame 0's 9 directions, then flame 1's",
           f"M26_FLASH:  equ {n_unique}              ; the flash's first cell (its cells after the missile's)",
           f"M26_FCELLS: equ {len(fl_cells)}",
           "m26_dirs:   ; by direction 0-15: its picture among the 9 (+ 9 for flame 1), bit 7: mirrored at load"]
    inc.append("        db " + ",".join(str(UNIQUE.index(d) if d in UNIQUE else 0x80 | UNIQUE.index(MIRROR_OF[d]))
                                        for d in range(16)))
    inc.append("m26_flash:  ; by flash frame 0-3: its first cell and count")
    starts = []
    for k in range(4):
        ks = [i for i, c in enumerate(fl_cells) if c[0] == k]
        starts.append(f"{ks[0]},{len(ks)}")
    inc.append("        db " + ", ".join(starts))
    inc.append("m26_fcell:  ; by flash cell: its top left from the launch spot (dx, dy)")
    inc += [f"        db {dx},{dy}" for k, dx, dy, sh, c in fl_cells]
    (out / "miss26.inc").write_text("\n".join(inc) + "\n")
    worst = CAP + 2 + 1
    print(f"miss26.bin: {len(blob)} bytes ({len(blob) / 8192:.2f} banks): {n_unique} missile pictures (9 unique "
          f"directions x 2 flames; 7 mirrored at load, the arcade's mirrors exact: {mir_ok}), {len(fl_cells)} flash "
          f"cells; VRAM patterns 16 x 2 x 2 + the flash's {2 * max(int(s.split(',')[1]) for s in starts)} at most")
    print(f"sprites a line: RoboCop {CAP} + a missile 2 + a shell 1 = {worst}; two missiles on his line "
          f"{CAP + 4} (a layer of theirs dropped, never his: his planes first); the flash's frames {per_line} a line "
          f"(+ RoboCop {CAP} = {[CAP + v for v in per_line]})")
    if preview:
        rows_arc, rows_msx, rows_arc2, rows_msx2, rows_fl = [], [], [], [], []
        for d in range(16):
            rows_arc.append((f"d{d}", look67.arc_rgb(pics[d][0], arc)))
            rows_msx.append((f"MSX d{d}" + ("m" if d in MIRROR_OF else ""), look67.rgb(shown[(0, d)], msx)))
            rows_arc2.append((f"d{d} fl2", look67.arc_rgb(pics[16 + d][0], arc)))
            rows_msx2.append((f"MSX fl2", look67.rgb(shown[(1, d)], msx)))
        for k, (img, ax, ay) in enumerate(flash):
            rows_fl.append((f"flash {k + 1} arcade", look67.arc_rgb(img, arc)))
            can = np.zeros(img.shape, np.uint8)
            for kk, dx, dy, sh, c in fl_cells:
                if kk == k:
                    y, x = dy + ay, dx + ax
                    hh, ww = min(16, img.shape[0] - y), min(16, img.shape[1] - x)
                    can[y:y + hh, x:x + ww] = np.where(sh[:hh, :ww] > 0, sh[:hh, :ww], can[y:y + hh, x:x + ww])
            rows_fl.append((f"MSX ({per_line[k]}/line)", look67.rgb(can, msx)))
        look67.sheet([rows_arc, rows_msx, rows_arc2, rows_msx2, rows_fl], zoom=4,
                     title="$26 the homing missile (16 directions x 2 flames; m: mirrored at load) and its launch "
                           "flash: arcade 1:1 above, MSX sprites (2 layers, OR) below, map 7's palette").save(preview)
        print(f"preview: {preview}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
