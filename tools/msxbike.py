#!/usr/bin/env python3
"""The motorcycle drawn into the play field by the VDP (docs/ENGINE2_PLAN.md, "The motorcycle drawn by
the VDP at 90 %"): its pictures at 90 % of the arcade's, in the stage's colours, cut into slabs for
the VRAM the display pages leave unseen.

The pictures: draw_05's three records by picture (tools/msxenemies.py COMPOSITES: 1-2 riding, 3-4 the
wheelie, 5 the turn; the even/odd pairs differ in the wheels' spokes), both facings, scaled to SCALE
by msxenemies' scaled() (each pixel the area's mean, matched back to the picture's own pens), then
matched to the stage's palette as the play-field objects' are (tools/msxfield.py: the distance with
its lightness guard, never entry 0, which TIMP leaves out, nor 15, the hit flash's green), but the
rider's olive trousers (pens 165-168, a hue the frozen palette lacks) on the greys 5, 6 and 7 by
their lightness: matched as the rest, their dark shades went to the dark green 11 and their light ones
to the greys, a speckle once scaled (the user's mock-up, 2026-11-10).

The engine shows one action's pictures at a time: the wheelie (3-4), the turn (5) or riding (1-2),
each in one facing. A set's pictures are cut into slabs of SLAB_H lines, each only as wide as its
lines' opaque pixels (their columns rounded out to even: the pictures are 31-52 % opaque, and LMMM
takes as long for a transparent pixel as for another), and packed in shelves into the bands the
display never shows: lines 0-31 of pages 0 and 1 (lines 32-33 are the column jobs' tile row 2; the
play field shows 34-233, the strip 234-245). A slab is drawn with one LMMM (TIMP). Every set fits page
0's band: on the vertical maps (rings that show every line) the engine moves that band to page 2's
lines 640-671, the tile cache's rows 8-9 (msx/bikevdp.asm BK_BY, F4b-2).

Writes <out>/bike.bin (per set and facing one bank, BIKE's first + 2 x set + facing: its table, then
its slabs' bytes, 2 pixels a byte, a slab's rows one after another; the table: the bank's index, the
bytes' offset in the bank (word), their count (word), the slabs' count, then per slab its VDP x, y
(word), width, height, first row in the picture, the picture and its first column), bike_tab.inc
(bk_pics: per picture and facing its set, width, height, anchor), bike.npz (the pictures' entries
and anchors, for tools/checkframe.py) and bike.png (the pictures as the VDP will draw them, and the
bands' packing).

usage: msxbike.py <set .zip> <maincpu.bin> <pal.bin> <palx.bin> <stage .pal> <out dir>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msxenemies as me  # noqa: E402
from enemy_frames import OBJ_PALETTE  # noqa: E402
from levelmap import palette  # noqa: E402
from msxgrade import DEFAULT as GRADE_DEFAULT, grade_pal  # noqa: E402
from msxlevel import LAB_W, lab  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

SCALE = 0.9                     # the user's choice (2026-11-10)
SLAB_H = 16                     # a slab's lines (tight: about 30 % less to draw than 32 lines; 8 cut
                                # more, but each command waits for the feeder: test43's measures)
BAND_H = 32                     # a band's lines: 0-31 of a display page
BANDS = ((0, 0), (0, 256))      # the bands' VDP x and y: page 0's lines 0-31, page 1's (y 256-287)
BAND_W = 256
FLASH = 15
TROUSERS = {165: 5, 166: 5, 167: 6, 168: 7}     # the rider's olive (pens of object palette 0) on greys
SETS = (("riding", (1, 2)), ("wheelie", (3, 4)), ("turn", (5,)))
BANK = 8192
SLAB_BYTES = 8                  # a slab's entry in its set's table


def colours(arc, raw):
    """Each arcade pen's stage entry, and the entries' RGB as shown (the default colour grade)."""
    g = grade_pal(raw, GRADE_DEFAULT)
    shown = (np.array([((g[2 * i] >> 4) & 7, g[2 * i + 1] & 7, g[2 * i] & 7) for i in range(16)]) * 255 // 7)
    la, lt = lab(arc[256:512].astype(np.float64)), lab(shown.astype(np.float64))
    d = (((la[:, None, :] - lt[None]) ** 2) * LAB_W).sum(-1)
    d += me.LIGHT_W * np.maximum(0.0, np.abs(la[:, None, 0] - lt[None, :, 0]) - me.LIGHT_TOL) ** 2
    for pen, e in me.MATCH_AS.items():
        d[16 * OBJ_PALETTE + pen] = (((lt[e][None] - lt) ** 2) * LAB_W).sum(-1)
    d[:, 0] = 1e9
    d[:, FLASH] = 1e9
    best = d.argmin(1)
    for pen, e in TROUSERS.items():
        best[pen] = e
    return best, shown


def pictures(prog, cells, arc, best):
    """{(picture, facing): (entries image (0 transparent), anchor x, anchor y)}, widths made even."""
    spec = me.COMPOSITES[0x05]
    spec["scale"] = SCALE
    out = {}
    for k, combo in enumerate(spec["pictures"], 1):
        for fc in (0, 1):
            img, ax, ay = me.composite(prog, cells, 0x05, combo, bool(fc), arc)
            ent = np.where(img > 0, best[img.astype(np.int32)], 0).astype(np.uint8)
            if ent.shape[1] % 2:                    # (even widths: the slabs' bytes)
                ent = np.pad(ent, ((0, 0), (0, 1)))
            out[(k, fc)] = (ent, ax, ay)
    return out


def pack(sizes):
    """Shelves of slabs (w, h) in the bands, tallest first: [(VDP x, y)] in the given order."""
    order = sorted(range(len(sizes)), key=lambda i: (-sizes[i][1], -sizes[i][0]))
    place = [None] * len(sizes)
    band, x, y, shelf = 0, 0, 0, 0
    for i in order:
        w, h = sizes[i]
        if x + w > BAND_W:
            x, y, shelf = 0, y + shelf, 0
        if y + h > BAND_H:
            band, x, y, shelf = band + 1, 0, 0, 0
        assert band < len(BANDS), f"the slabs do not fit the bands: {sizes}"
        place[i] = (BANDS[band][0] + x, BANDS[band][1] + y)
        x += w
        shelf = max(shelf, h)
    return place


def slabs_of(ent):
    """A picture's tight slabs: [(first row, height, first column, width)], its transparent ones left out."""
    out = []
    for r0 in range(0, ent.shape[0], SLAB_H):
        rows = ent[r0:r0 + SLAB_H]
        cols = np.where((rows > 0).any(0))[0]
        if len(cols):
            c0, c1 = int(cols[0]) & ~1, (int(cols[-1]) | 1) + 1
            out.append((r0, rows.shape[0], c0, c1 - c0))
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 7:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    arc = palette(Path(argv[3]).read_bytes(), Path(argv[4]).read_bytes())
    raw = Path(argv[5]).read_bytes()
    out = Path(argv[6])
    best, shown = colours(arc, raw)
    pics = pictures(prog, cells, arc, best)
    blob = bytearray()
    sets_tab, previews = [], []
    for s, (name, members) in enumerate(SETS):
        for fc in (0, 1):
            slabs = []                              # (picture, first row, height, first column, width)
            for k in members:
                slabs += [(k, *sl) for sl in slabs_of(pics[(k, fc)][0])]
            place = pack([(w, h) for _k, _r, h, _c, w in slabs])
            # (msx/bikevdp.asm moves page 0's band, lines 0-31, to BK_BY on the vertical maps: no slab in
            # page 1's band, F4b-2)
            assert all(by < BAND_H for _x, by in place), f"set {name} facing {fc}: past page 0's band"
            data = bytearray()
            for (k, r0, h, c0, w), (bx, by) in zip(slabs, place):
                rows = pics[(k, fc)][0][r0:r0 + h, c0:c0 + w]
                data += bytes(((rows[:, 0::2] << 4) | rows[:, 1::2]).astype(np.uint8).ravel())
            idx = len(sets_tab)
            off = 6 + SLAB_BYTES * len(slabs)
            table = bytearray([idx, off & 255, off >> 8, len(data) & 255, len(data) >> 8, len(slabs)])
            for (k, r0, h, c0, w), (bx, by) in zip(slabs, place):
                table += bytes([bx, by & 255, by >> 8, w, h, r0, k, c0])
            bank = bytes(table + data)
            assert len(bank) <= BANK, f"set {name} facing {fc}: {len(bank)} bytes"
            blob += bank + bytes(BANK - len(bank))
            sets_tab.append((name, fc, idx, off, len(data), list(zip(slabs, place))))
            previews.append((name, fc, slabs, place))
    out.mkdir(parents=True, exist_ok=True)
    (out / "bike.bin").write_bytes(bytes(blob))
    np.savez_compressed(out / "bike.npz", **{f"p{k}_{fc}": pics[(k, fc)][0] for (k, fc) in pics},
                        anchors=np.array([[k, fc, pics[(k, fc)][1], pics[(k, fc)][2]] for (k, fc) in pics]))
    lines = ["; generated by tools/msxbike.py: the motorcycle's VDP pictures (msx/bikevdp.asm)",
             f"BK_SCALE:   equ {round(SCALE * 100)}",
             f"BK_SETS:    equ {len(sets_tab)}       ; (a set and facing: bank BIKE_BANK + 2 x set + facing, its table at 8000h)",
             f"BK_SLAB:    equ {SLAB_BYTES}       ; (a slab's bytes in a set's table)"]
    lines.append("bk_pics:                ; per picture 1-5 and facing 0-1: its set, width, height, anchor x and y")
    for k in range(1, 6):
        for fc in (0, 1):
            ent, ax, ay = pics[(k, fc)]
            s = next(i for i, (name, f2, *_r) in enumerate(sets_tab) if f2 == fc and k in dict(SETS)[name])
            lines.append(f"        db {s}, {ent.shape[1]}, {ent.shape[0]}, {ax}, {ay}   ; picture {k} facing {fc}")
    (out / "bike_tab.inc").write_text("\n".join(lines) + "\n")
    # the preview: each picture as drawn (3x), then the bands of each set
    Z = 3
    W = max(sum(pics[(k, fc)][0].shape[1] for k in range(1, 6)) for fc in (0, 1)) * Z + 6 * 12
    H = 2 * max(e.shape[0] for e, _a, _b in pics.values()) * Z + 60 + len(previews) * (BAND_H * 2 + 16)
    im = Image.new("RGB", (max(W, 512 * 2 + 20), H), (40, 40, 48))
    d = ImageDraw.Draw(im)
    y = 10
    for fc in (0, 1):
        x = 10
        hmax = max(pics[(k, fc)][0].shape[0] for k in range(1, 6))
        for k in range(1, 6):
            ent = pics[(k, fc)][0]
            rgb = np.where(ent[..., None] > 0, shown[ent], (142, 180, 180)).astype(np.uint8)
            p = Image.fromarray(rgb).resize((ent.shape[1] * Z, ent.shape[0] * Z), Image.NEAREST)
            im.paste(p, (x, y + (hmax - ent.shape[0]) * Z))
            x += p.width + 12
        y += hmax * Z + 20
    for name, fc, slabs, place in previews:
        band = np.zeros((BAND_H, 512), np.uint8)
        for (k, r0, h, c0, w), (bx, by) in zip(slabs, place):
            ent = pics[(k, fc)][0]
            vx = bx + (256 if by >= 256 else 0)
            band[by % 256:by % 256 + h, vx:vx + w] = ent[r0:r0 + h, c0:c0 + w]
        rgb = np.where(band[..., None] > 0, shown[band], (60, 60, 70)).astype(np.uint8)
        p = Image.fromarray(rgb).resize((1024, BAND_H * 2), Image.NEAREST)
        d.text((10, y), f"{name} facing {fc}: pages 0 | 1, lines 0-31", fill=(255, 220, 0))
        im.paste(p, (10, y + 12))
        y += BAND_H * 2 + 16
    im.save(out / "bike.png")
    print(f"{out / 'bike.bin'}: {len(blob)} bytes; sets: "
          + ", ".join(f"{n}/{f} {b}b {len(sl)} slabs" for n, f, _bk, _a, b, sl in sets_tab))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
