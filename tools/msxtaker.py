#!/usr/bin/env python3
"""The hostage taker ($03) drawn into the play field by the VDP (F5's b2; docs/F5_DESIGN.md 6.7, 7.1;
MAP2_TRUTH.md 5): his frames and the hostage's HELP bubble at 1:1, in maps 2-7's colours, cut into slabs
for msx/bikevdp.asm's class $03.

The pictures: type $03's frames 1, 3, 5, 6, 7 (the live set; 2 and 4 are frame 1's pixels) and 8, 9 (the
death set), his pieces in object palette 8 (the record's +$13 does not colour him), as obj_draw draws them
(tools/enemy_frames.py); and the bubble, record $3A3BA (palette 4), drawn at the hostage's place, which
is his while he shows himself (draw_04 $854A: 48 x 32 from x - 55, y - 87), never mirrored, over him.
The bubble shows only while he shows himself or in the 3 ticks of his skipped shows: with frames 5 and 7,
or 1 and 3 (walking): those four composites are pictures of their own (picture + 9).

Each arcade pen goes to its nearest entry of maps 2-7's allowed ones (tools/m27.py ALLOWED; the
converters' distance: CIELAB, hue weighted, a lightness guard), never 0 (transparent for TIMP) nor 15
(the hit flash's green), as the motorcycle's own conversion (tools/msxbike.py --own). His pieces have a
mapping of their own (OWN, F5's b3): palette 8's approved thug maps (tools/m27.py MATCH_AS_PAL) made his
skin and his orange vest one brown, 421; drawn by the VDP he needs no line's one colour, so his skin
takes the peach 654 (its light tan and highlight) and its shades (its shadows: the nearest of 321 and
211), and his vest the nearest of the orange 421, the red 500 and, for its darkest fold, 211. The bubble keeps palette 4's hand map (the fire's reds).

The hit flash (F5's b3): msx/bikevdp.asm draws a flashing picture's slabs with TNOT, then TOR (every
opaque pixel 15, the hits' green, as ED-209's), but for the bubble's entries of the composites (the
hostage's bubble does not flash with him): those carry bit 7 in their picture byte.

One facing is stored, the left one (+$14 1: he faces RoboCop, who is on his left in the walks); the other
is loaded mirrored by the engine (msx/bikevdp.asm ld_mir, docs/F5_DESIGN.md 2.4), each stored picture
mirrored being the arcade's other facing pixel for pixel (checked). A set's bank (8 KiB) holds a table
per facing (facing 0 at 8000h, facing 1 at 8200h) and the slabs' bytes from 8400h. A table: the set's
index, the bytes' offset (word: 0400h), K (its first K slabs loaded mirrored: the frames' in the facing
not stored), L (the slabs loaded: the frames', then the bubble's, plain), N (its entries), then per entry
(8 bytes, msx/bikevdp.asm BK_SLAB) its VDP x, y (word, in the band of 48 lines at page 2's line 624), width,
height, first row in its picture, the picture (0: loaded only, the bubble's own slabs) and its first
column in the picture. The entries after L draw slabs already loaded at another place of another picture
(the composites: the frame's slabs and the bubble's).

Writes <out>/taker.bin (the blob TK27: 2 banks), taker_tab.inc (tk_pics: per picture 1-16 and facing its
set and facing (2 x set + facing), width, height, anchor x and y), taker.npz (each picture's entries and
anchors, for tools/checkframe.py) and taker.png (the arcade's and the MSX's, magnified), and prints each
set's slabs and the pictures' mean dE against the arcade's.

usage: msxtaker.py <set .zip> <maincpu.bin> <pal.bin> <palx.bin> <maps 2-7 .pal> <out dir>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import m27  # noqa: E402
import msxenemies as me  # noqa: E402
from enemy_frames import entries, frame_set, pieces, render  # noqa: E402
from levelmap import palette  # noqa: E402
from msxbike import shown_rgb, slabs_of  # noqa: E402
from msxlevel import LAB_W, lab  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

TYPE = 0x03
PAL = 8                          # his pieces' palette
BUBBLE = 0x3A3BA                 # draw_04's bubble record (palette 4)
BUBBLE_AT = (-55, -87)           # its corner from the hostage's place (MAP2_TRUTH.md 5.2), checked
LIVE = (1, 3, 5, 6, 7)
DEATH = (8, 9)
WITH = (1, 3, 5, 7)              # the frames the bubble shows with: picture k + 9
STORED = 1                       # the facing stored: left
BANK = 8192
TAB1 = 0x200                     # facing 1's table
DATA = 0x400                     # the slabs' bytes
BAND_W, BAND_H = 256, 48         # page 2's lines 624-671 (msx/bikevdp.asm TK_BY)
CACHE_W, CACHE_H = 112, 96       # his home's cache (TK_W, TK_H)
NPIC = 16
OWN = (((3, 4), (9,)),                # his skin's light tan and highlight: the peach 654 (matched
                                       # freely the light tan dd8e47, his skin's main tone, took 321)
       ((1, 2), (2, 13)),              # its shadows: the golden 321 or the dark 211
       ((9, 10, 11, 12), (12, 11, 13)))  # his vest: the orange 421, the red 500, the dark 211 (its
                                       # darkest fold, 5a0100: L 16 against 421's 53 and 500's 46)
BUBBLE_BIT = 0x80                      # a composite's bubble entry: its picture byte's bit 7 (no flash)


def colours(arc: np.ndarray, raw: bytes) -> np.ndarray:
    """Each arcade pen (16 x palette + pen of the sprite palettes) to its entry."""
    shown = shown_rgb(raw)
    la = lab(arc[256:512].astype(np.float64))
    lt = lab(shown.astype(np.float64))
    d = (((la[:, None, :] - lt[None]) ** 2) * LAB_W).sum(-1)
    d += me.LIGHT_W * np.maximum(0.0, np.abs(la[:, None, 0] - lt[None, :, 0]) - me.LIGHT_TOL) ** 2
    for e in range(16):
        if e not in m27.ALLOWED:
            d[:, e] = 1e9
    for pens, ents in OWN:                  # (his own: the skin among the peach and its shades, the vest
        for pen in pens:                    # among the orange and the red)
            row = d[16 * PAL + pen]
            keep = row[list(ents)].copy()
            row[:] = 1e9
            row[list(ents)] = keep
    best = d.argmin(1)
    for pen, e in m27.MATCH_AS_PAL.get(4, {}).items():     # (the bubble: palette 4's hand map, the fire's
        best[16 * 4 + pen] = e                              # reds, tools/m27.py)
    return best


def arcade(prog, cells, at, facing, pal=PAL):
    """(virtual pens 16 x palette + pen, left, top) of a record as obj_draw draws it."""
    pens, pals, left, top = render(entries(pieces(prog, at), bool(facing), pal), cells)
    return np.where(pens > 0, pals.astype(np.int32) * 16 + pens, 0).astype(np.int32), left, top


def even(img: np.ndarray) -> np.ndarray:
    return np.pad(img, ((0, 0), (0, img.shape[1] % 2)))


def pack(sizes):
    """Shelves of slabs (w, h) in the band, tallest first: [(VDP x, y)] in the given order."""
    order = sorted(range(len(sizes)), key=lambda i: (-sizes[i][1], -sizes[i][0]))
    place = [None] * len(sizes)
    x = y = shelf = 0
    for i in order:
        w, h = sizes[i]
        if x + w > BAND_W:
            x, y, shelf = 0, y + shelf, 0
        assert y + h <= BAND_H, f"the slabs do not fit the band of {BAND_H} lines: {sizes}"
        place[i] = (x, y)
        x += w
        shelf = max(shelf, h)
    return place


def main(argv: list[str]) -> int:
    if len(argv) != 7:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    m27.guard_out(argv[6])
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    arc = palette(Path(argv[3]).read_bytes(), Path(argv[4]).read_bytes()).astype(np.int32)
    raw = Path(argv[5]).read_bytes()
    m27.check_core(raw, argv[5])
    out = Path(argv[6])
    best = colours(arc, raw)
    shown = shown_rgb(raw)
    frames = frame_set(prog, TYPE)
    # the frames: the stored facing's (even width, padded on its right) and the other one its mirror
    pics, virt = {}, {}                     # (picture, facing) -> (entries, ax, ay); the arcade's pens
    for k in LIVE + DEATH:
        v, left, top = arcade(prog, cells, frames[k - 1], STORED)
        vo, lo, to = arcade(prog, cells, frames[k - 1], 1 - STORED)
        assert top == to and (vo[:, ::-1] == v).all(), f"frame {k}: the other facing is not the mirror"
        v = even(v)
        w = v.shape[1]
        ent = np.where(v > 0, best[np.maximum(v, 0)], 0).astype(np.uint8)
        pics[(k, STORED)] = (ent, -left, -top)
        virt[(k, STORED)] = v
        ax_o = w - 2 - (-left)              # (the mirror about x + 0.5: obj_draw's flip, dx' = -dx - 16)
        assert -lo == ax_o - (w - vo.shape[1]), f"frame {k}: the mirrored anchor {-lo} against {ax_o}"
        pics[(k, 1 - STORED)] = (ent[:, ::-1].copy(), ax_o, -top)
        virt[(k, 1 - STORED)] = v[:, ::-1].copy()
    vb, bl, bt = arcade(prog, cells, BUBBLE, 0, 4)
    assert (bl, bt) == BUBBLE_AT and vb.shape == (32, 48), f"the bubble: {vb.shape} at {(bl, bt)}"
    bub = np.where(vb > 0, best[np.maximum(vb, 0)], 0).astype(np.uint8)
    # the composites: the frame, then the bubble over it, in the union of the two
    comp = {}                               # (picture + 9, facing) -> (entries, ax, ay, (frame dx, dy), (bubble dx, dy))
    comp_bub = {}                           # facing -> picture + 9 -> the bubble's opaque pixels
    for k in WITH:
        for fc in (0, 1):
            ent, ax, ay = pics[(k, fc)]
            l0, t0 = min(-ax, bl), min(-ay, bt)
            r0 = max(-ax + ent.shape[1], bl + 48)
            b0 = max(-ay + ent.shape[0], bt + 32)
            wd = (r0 - l0 + 1) & ~1
            img = np.zeros((b0 - t0, wd), np.uint8)
            vimg = np.zeros_like(img, dtype=np.int32)
            fx, fy, bx, by = -ax - l0, -ay - t0, bl - l0, bt - t0
            m = ent > 0
            img[fy:fy + ent.shape[0], fx:fx + ent.shape[1]][m] = ent[m]
            vimg[fy:fy + ent.shape[0], fx:fx + ent.shape[1]][m] = virt[(k, fc)][m]
            m = bub > 0
            img[by:by + 32, bx:bx + 48][m] = bub[m]
            vimg[by:by + 32, bx:bx + 48][m] = vb[m]
            assert img.shape[1] <= CACHE_W and img.shape[0] <= CACHE_H, f"picture {k} + bubble: {img.shape}"
            comp[(k + 9, fc)] = (img, -l0, -t0, (fx, fy), (bx, by))
            bm = np.zeros(img.shape, bool)
            bm[by:by + 32, bx:bx + 48] = m
            comp_bub.setdefault(fc, {})[k + 9] = bm
            virt[(k + 9, fc)] = vimg
    # the sets: their unique slabs (the stored facing's frames, then the bubble's), packed in the band
    blob = bytearray()
    tab_lines = []
    set_of = {}
    for s, members in enumerate((LIVE, DEATH)):
        uniq = []                           # (picture, r0, h, c0, w) in the stored facing; picture 0: the bubble
        for k in members:
            uniq += [(k, *sl) for sl in slabs_of(pics[(k, STORED)][0])]
            set_of[k] = s
        nframe = len(uniq)
        if s == 0:
            uniq += [(0, *sl) for sl in slabs_of(bub)]
            for k in WITH:
                set_of[k + 9] = s
        place = pack([(w, h) for _k, _r, h, _c, w in uniq])
        data = bytearray()
        for (k, r0, h, c0, w), (px, py) in zip(uniq, place):
            src = bub if k == 0 else pics[(k, STORED)][0]
            rows = src[r0:r0 + h, c0:c0 + w]
            data += bytes(((rows[:, 0::2] << 4) | rows[:, 1::2]).astype(np.uint8).ravel())
        bank = bytearray(BANK)
        for fc in (0, 1):
            ents = []
            for (k, r0, h, c0, w), (px, py) in zip(uniq, place):
                if k and fc != STORED:      # (a frame's slab in the mirrored picture)
                    c0 = pics[(k, fc)][0].shape[1] - c0 - w
                ents.append((px, py, w, h, r0, k, c0))
            for k in (WITH if s == 0 else ()):
                img, ax, ay, (fx, fy), (bx, by) = comp[(k + 9, fc)]
                for (kk, r0, h, c0, w), (px, py) in zip(uniq, place):
                    if kk == k:
                        c0f = c0 if fc == STORED else pics[(k, fc)][0].shape[1] - c0 - w
                        ents.append((px, py, w, h, r0 + fy, k + 9, c0f + fx))
                    elif kk == 0:
                        ents.append((px, py, w, h, r0 + by, (k + 9) | BUBBLE_BIT, c0 + bx))
            k_mir = nframe if fc != STORED else 0
            table = bytearray([s, DATA & 255, DATA >> 8, k_mir, len(uniq), len(ents)])
            for px, py, w, h, r0, k, c0 in ents:
                assert 0 <= c0 and c0 + w <= 255 and r0 + h <= 255
                table += bytes([px, py & 255, py >> 8, w, h, r0, k, c0])
            at = 0 if fc == 0 else TAB1
            assert len(table) <= (TAB1 if fc == 0 else DATA - TAB1), f"set {s} facing {fc}: a table of {len(table)} bytes"
            bank[at:at + len(table)] = table
        assert DATA + len(data) <= BANK, f"set {s}: {len(data)} bytes of slabs"
        bank[DATA:DATA + len(data)] = data
        blob += bank
        print(f"set {s}: {len(uniq)} slabs ({nframe} the frames'), {len(data)} bytes, band lines used "
              f"{max(py + h for (_k, _r, h, _c, _w), (_x, py) in zip(uniq, place))} of {BAND_H}")
    # the pictures' table: per picture 1-16 and facing (unused ones: picture 1's)
    allp = {**{key: v for key, v in pics.items()}, **{key: v[:3] for key, v in comp.items()}}
    lines = ["; generated by tools/msxtaker.py: the hostage taker's VDP pictures (msx/bikevdp.asm's class $03)",
             "tk_pics:                ; per picture 1-16 and facing 0-1: 2 x set + facing, width, height, anchor x and y"]
    npz = {}
    anchors = []
    for p in range(1, NPIC + 1):
        for fc in (0, 1):
            key = (p, fc) if (p, fc) in allp else (1, fc)
            ent, ax, ay = allp[key][:3]
            lines.append(f"        db {2 * set_of[key[0]] + fc}, {ent.shape[1]}, {ent.shape[0]}, {ax}, {ay}"
                         f"   ; picture {p} facing {fc}" + ("" if key[0] == p else " (unused: picture 1's)"))
            if key[0] == p:
                npz[f"p{p}_{fc}"] = ent
                anchors.append([p, fc, ax, ay])
                fl = ent > 0                # (flashing: these pixels 15; a composite's bubble keeps its own)
                if p in comp_bub.get(fc, {}):
                    fl = fl & ~comp_bub[fc][p]
                npz[f"fl{p}_{fc}"] = fl
    out.mkdir(parents=True, exist_ok=True)
    (out / "taker.bin").write_bytes(bytes(blob))
    (out / "taker_tab.inc").write_text("\n".join(lines) + "\n")
    np.savez_compressed(out / "taker.npz", anchors=np.array(anchors), **npz)
    # the measure (mean CIELAB dE76; swaps: lightness over 20 or hue over 45 degrees) and the preview
    la = lab(arc[256:512].astype(np.float64))
    ls = lab(shown_rgb(raw, exact=True))
    de = sw = n = 0
    for key in [k for k in npz if k.startswith("p")]:
        p, fc = int(key[1:].split("_")[0]), int(key.split("_")[1])
        ent, v = allp[(p, fc)][0], virt[(p, fc)]
        m = ent > 0
        a, b = la[v[m]], ls[ent[m]]
        de += float(np.sqrt(((a - b) ** 2).sum(-1)).sum())
        ca, cb = np.hypot(a[:, 1], a[:, 2]), np.hypot(b[:, 1], b[:, 2])
        dh = np.abs((np.degrees(np.arctan2(b[:, 2], b[:, 1]) - np.arctan2(a[:, 2], a[:, 1])) + 180) % 360 - 180)
        sw += int(((np.abs(b[:, 0] - a[:, 0]) > 20) | ((ca > 12) & (cb > 12) & (dh > 45))).sum())
        n += int(m.sum())
    print(f"the pictures against the arcade's: mean dE {de / n:.2f}, swaps {100 * sw / n:.1f} % of {n} pixels")
    pens = sorted(set(int(x) for key in npz if key.startswith("p")
                      for x in np.unique(virt[tuple(int(t) for t in key[1:].split('_'))])) - {0})
    names = m27.PALETTES[2].split()
    for pen in pens:
        print(f"  pen {pen // 16}:{pen % 16:2} %02x%02x%02x -> {int(best[pen]):2} {names[int(best[pen])]}" % tuple(int(c) for c in arc[256 + pen]))
    Z, gap = 3, 10
    keys = [(p, STORED) for p in (1, 3, 5, 6, 7, 8, 9, 14, 16)]
    H = max(allp[k][0].shape[0] for k in keys) * Z + 2 * gap + 20
    Wd = sum(allp[k][0].shape[1] * Z + gap for k in keys) + gap
    im = Image.new("RGB", (Wd, 2 * H), (58, 58, 58))
    d = ImageDraw.Draw(im)
    d.text((gap, 2), "arcade (palette 8, the bubble palette 4)", fill=(255, 220, 0))
    d.text((gap, H + 2), "MSX (maps 2-7's entries)", fill=(255, 220, 0))
    x = gap
    for k in keys:
        ent, v = allp[k][0], virt[k]
        m = ent > 0
        for row, rgb in ((0, arc[256 + np.maximum(v, 0)]), (1, shown[ent])):
            pim = Image.fromarray(np.dstack([rgb.astype(np.uint8), np.where(m, 255, 0).astype(np.uint8)]), "RGBA")
            pim = pim.resize((pim.width * Z, pim.height * Z), Image.NEAREST)
            im.paste(pim, (x, row * H + 18), pim)
        d.text((x, H - 14), f"{k[0]}", fill=(200, 200, 200))
        x += ent.shape[1] * Z + gap
    im.save(out / "taker.png")
    print(f"{out / 'taker.bin'}: {len(blob)} bytes, the blob TK27; {out / 'taker_tab.inc'}, taker.npz, taker.png")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
