#!/usr/bin/env python3
"""The big projectiles' VDP pictures (F10e): a projectile type's frames by direction and age, as task_14 draws them,
for a VDP mover of the play field (too wide for sprites): map 5's flame (type 6) and, later, map 4's growing
fireball (type 3), one blob each.

The arcade (REA task_14 $7410, task_17 $72A8; analysis/main_68k.sym proj_frames_3, proj_dirs):
- $3893E[type] is a list by the direction's picture class, proj_dirs' +$12 (1 across, 2-4 the slopes, 5 vertical;
  index 0 unused, the same list as 1); each class a list of six frame records by the age frame +$22 (type 6: + 1
  every 2 ticks, kept at 5; the others every 3): ages 0-2 by class, 3-5 shared (the round ball);
- proj_dirs ($70D2, 12 bytes a direction): +$12 the class, +$14 flip X (directions 5-11), +$15 flip Y (9-15);
- a frame record is obj_draw's (tools/enemy_frames.py): pieces of palette 4.

The colours: map 5's object entries through palette 4's hand map (tools/m27.py MATCH_AS_PAL[4]) on top of the
converters' CIELAB rule (hue weighted, lightness guard) over m27.ALLOWED, as F10c's preview
(build/msx/ROBOCOP_ARCADE_map5_flame_preview.png) made them. No entry 0: the pictures go over the scene by LMMM TIMP.

The blob (BPJ<type>, little-endian words), its layout in bpj<type>.inc:
- +0 BPJ_DIRS, 16 bytes by direction: the class's set (0 across, 1 slope, 2 vertical) in bits 0-1, bit 7 mirrored
  (flip X); FFh for a direction drawn flipped in Y (9-15: none of types 6 and 3's shooters fires upwards: refused
  here rather than drawn wrong);
- +16 BPJ_SETS, 3 sets x 6 ages: the picture;
- +34 BPJ_RECS, a record of 6 bytes a picture: width (px, even), lines, left and top (signed bytes, from the
  projectile's x and y in the arcade's screen terms: a picture's top left at x + left, y + top), its rows' offset
  in the blob (word);
- then the rows: width / 2 bytes each, 4 bpp, the left pixel in the high nibble, 0 transparent. A mirrored
  direction draws the same rows mirrored (the mover mirrors them as it uploads: left' = -left - width).

usage: msxbigproj.py <set .zip> <maincpu.bin> <stagepal dir> <msx .pal> <type> <out dir>
  -> out/bpj<type>.bin, .inc, .npz (the pictures in MSX entries, for the checks), .png (arcade over MSX)
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import enemy_frames as ef  # noqa: E402
import m27  # noqa: E402
import msxenemies as me  # noqa: E402
from levelmap import palette  # noqa: E402
from msxbike import shown_rgb  # noqa: E402
from msxlevel import LAB_W, lab  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

PROJ_FRAMES = 0x3893E
PROJ_DIRS = 0x70D2
OBJ_PAL = 4


def lw(prog: bytes, a: int) -> int:
    return struct.unpack_from(">I", prog, a)[0]


def colour_map(arc: np.ndarray, shown: np.ndarray) -> np.ndarray:
    """best[v]: the MSX entry of the arcade's object colour v (palette * 16 + pen): F10c's preview's rule."""
    la = lab(arc[256:512].astype(np.float64))
    lt = lab(shown.astype(np.float64))
    d = (((la[:, None, :] - lt[None]) ** 2) * LAB_W).sum(-1)
    d += me.LIGHT_W * np.maximum(0.0, np.abs(la[:, None, 0] - lt[None, :, 0]) - me.LIGHT_TOL) ** 2
    for e in range(16):
        if e not in m27.ALLOWED:
            d[:, e] = 1e9
    best = d.argmin(1)
    for pen, e in m27.MATCH_AS_PAL.get(OBJ_PAL, {}).items():
        best[OBJ_PAL * 16 + pen] = e
    return best


def tables(prog: bytes, typ: int):
    """(dirs, sets, frames): dirs[d] = (set, flip x) or None; sets[s][age] = a frame index; frames = addresses."""
    base = lw(prog, PROJ_FRAMES + 4 * typ)
    by_class = [lw(prog, base + 4 * c) for c in range(6)]
    if by_class[0] != by_class[1] or not (by_class[2] == by_class[3] == by_class[4]):
        raise SystemExit(f"type {typ}: classes 2-4 or 0-1 differ ({by_class}): a layout this tool does not know")
    lists = [by_class[1], by_class[2], by_class[5]]
    frames: list[int] = []
    sets = []
    for lst in lists:
        row = []
        for age in range(6):
            a = lw(prog, lst + 4 * age)
            if a not in frames:
                frames.append(a)
            row.append(frames.index(a))
        sets.append(row)
    dirs = []
    for d in range(16):
        rec = prog[PROJ_DIRS + 12 * d: PROJ_DIRS + 12 * d + 12]
        cls, fx, fy = rec[8], rec[10], rec[11]
        if fy:
            dirs.append(None)
            continue
        dirs.append(({1: 0, 2: 1, 3: 1, 4: 1, 5: 2}[cls], bool(fx)))
    return dirs, sets, frames


def main(argv: list[str]) -> int:
    if len(argv) != 7:
        print(__doc__)
        return 2
    zip_, cpu, pdir, msxpal, typ, out = argv[1], Path(argv[2]), Path(argv[3]), Path(argv[4]), int(argv[5]), Path(argv[6])
    prog = cpu.read_bytes()
    cells = sprite_cells(Path(zip_))
    arc = palette((pdir / 'frame_pal.bin').read_bytes(), (pdir / 'frame_palx.bin').read_bytes()).reshape(-1, 3)
    arc = arc.astype(np.int32)
    shown = shown_rgb(msxpal.read_bytes())
    best = colour_map(arc, shown)
    dirs, sets, frames = tables(prog, typ)
    pics, arcs, recs, rows = [], [], [], bytearray()
    head = 16 + 18 + 6 * len(frames)
    for a in frames:
        pens, pals, left, top = ef.render(ef.entries(ef.pieces(prog, a), False, OBJ_PAL), cells)
        m = pens > 0
        v = pals.astype(np.int32) * 16 + pens
        e = np.zeros(pens.shape, np.uint8)
        e[m] = best[v[m]]
        if (e[m] == 0).any():
            raise SystemExit(f"frame ${a:X}: a pixel maps to entry 0")
        ys, xs = np.nonzero(m)                       # trimmed to its pixels, an even width (two pixels a byte;
        x0 = xs.min()                                 # the mover's copies of a picture are pixel-exact, LMMM)
        x1 = xs.max() + 1
        x1 += (x1 - x0) & 1
        if x1 > e.shape[1]:
            e = np.pad(e, ((0, 0), (0, x1 - e.shape[1])))
            m = np.pad(m, ((0, 0), (0, x1 - m.shape[1])))
            v = np.pad(v, ((0, 0), (0, x1 - v.shape[1])))
        y0, y1 = ys.min(), ys.max() + 1
        pic = e[y0:y1, x0:x1]
        w, h = pic.shape[1], pic.shape[0]
        recs.append((w, h, left + int(x0), top + int(y0), head + len(rows)))
        for r in pic:
            rows += bytes((int(r[i]) << 4) | int(r[i + 1]) for i in range(0, w, 2))
        pics.append(pic)
        a3 = np.zeros(pic.shape + (3,), np.uint8)
        mm = m[y0:y1, x0:x1]
        a3[mm] = arc[256 + v[y0:y1, x0:x1][mm]]
        arcs.append(a3)
    blob = bytearray()
    for d in dirs:
        blob.append(0xFF if d is None else (d[0] | (0x80 if d[1] else 0)))
    for row in sets:
        blob += bytes(row)
    for w, h, left, top, off in recs:
        if not (-128 <= left < 128 and -128 <= top < 128 and w <= 64 and h <= 64):
            raise SystemExit(f"a picture out of the record's range: {w} x {h} at ({left}, {top})")
        blob += struct.pack('<BBbbH', w, h, left, top, off)
    blob += rows
    # the check: the rows decoded again are the pictures
    for k, (w, h, left, top, off) in enumerate(recs):
        raw = np.frombuffer(bytes(blob[off:off + w * h // 2]), np.uint8).reshape(h, w // 2)
        dec = np.stack([raw >> 4, raw & 15], -1).reshape(h, w)
        if not np.array_equal(dec, pics[k]):
            raise SystemExit(f"picture {k}: the blob's rows differ")
    out.mkdir(parents=True, exist_ok=True)
    name = f"bpj{typ}"
    (out / f"{name}.bin").write_bytes(bytes(blob))
    wmax = max(r[0] for r in recs)
    hmax = max(r[1] for r in recs)
    big = max(r[0] * r[1] // 2 for r in recs)
    inc = [f"; {name}.inc (tools/msxbigproj.py, type {typ}: $3893E[{typ}] = ${lw(prog, PROJ_FRAMES + 4 * typ):X}): "
           f"the blob BPJ{typ}'s layout",
           f"BPJ{typ}_PICS:  equ {len(recs)}", f"BPJ{typ}_WMAX:  equ {wmax}", f"BPJ{typ}_HMAX:  equ {hmax}",
           f"BPJ{typ}_BIG:   equ {big}               ; the largest picture's bytes",
           f"BPJ{typ}_LEN:   equ {len(blob)}",
           "BPJ_DIRS:  equ 0", "BPJ_SETS:  equ 16", "BPJ_RECS:  equ 34", "BPJ_RLEN:  equ 6", ""]
    (out / f"{name}.inc").write_text("\n".join(inc))
    np.savez_compressed(out / f"{name}.npz", recs=np.array(recs, np.int32), dirs=np.array(
        [-1 if d is None else d[0] | (128 if d[1] else 0) for d in dirs], np.int32), sets=np.array(sets, np.int32),
        **{f"p{k}": p for k, p in enumerate(pics)})
    from PIL import Image, ImageDraw
    S, gap = 3, 4
    W = sum(p.shape[1] + gap for p in pics) * S + 16
    H = (2 * hmax + 3 * gap) * S + 40
    img = Image.new('RGB', (W, H), (0, 0, 0))
    dr = ImageDraw.Draw(img)
    dr.text((8, 2), f"type {typ} ({len(recs)} pictures, {len(blob)} bytes): the arcade (top), the MSX's entries "
            f"(bottom), by picture", fill=(255, 255, 255))
    x = 8
    for k, p in enumerate(pics):
        a3 = arcs[k]
        b3 = np.zeros(p.shape + (3,), np.uint8)
        b3[p > 0] = shown[p[p > 0]]
        for row, im in ((0, a3), (1, b3)):
            bg = Image.new('RGB', (p.shape[1], p.shape[0]), (48, 48, 64))
            src = Image.fromarray(im)
            bg.paste(src, (0, 0), Image.fromarray(((p > 0) * 255).astype(np.uint8)))
            y = 16 + row * (hmax + gap) * S + (hmax - p.shape[0]) * S
            img.paste(bg.resize((p.shape[1] * S, p.shape[0] * S), Image.NEAREST), (x, y))
        x += (p.shape[1] + gap) * S
    img.save(out / f"{name}.png")
    sizes = ", ".join(f"{r[0]}x{r[1]}@({r[2]},{r[3]})" for r in recs)
    print(f"{name}: {len(recs)} pictures, {len(blob)} bytes (rows {len(rows)}); largest {wmax} x {hmax}; {sizes}")
    print(f"  dirs {' '.join('--' if d is None else ('%d%s' % (d[0], 'm' if d[1] else '')) for d in dirs)}; "
          f"sets {sets}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv))
