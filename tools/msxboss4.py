#!/usr/bin/env python3
"""Map 4's boss set (F7f): the two $22 tracked crane vehicles, their arms $23, claws $24 and riders $1D v2, as VDP
pieces at 100 % in map 4's colours (msx/boss4.asm draws them, as msx/van.asm draws the van).

The arcade's parts (V, REA; docs/ARCADE_ANALYSIS.md "Map 4: two $22"): each frame as obj_draw renders it from the
object's (x, y) (tools/enemy_frames.py): $22's two frames (112 x 144: one body of 120 rows over the tracks' two
phases, rows 120-143), the arm $23 (32 x 96), the claws $24 (frames 1 and 2, 32 x 32), the riders' throw (type $1D,
frames 4-8, its pieces in palette 12). Group 1 ($22 v1 and its parts, +$14 0) is drawn as the frames are; group 2
(v2, +$14 1) mirrored about each object's x (pixel p to 1 - p, the arcade's rule). Each pixel's arcade colour (map
4's palette dump, build/mame/stagepal4) takes map 4's nearest entry 1-15 in CIELAB with the hue weighed double
(tools/msxlift.py's way): never entry 0, the sky, which the VDP's TIMP copies leave out.

Each frame is cut into pieces the job copies one LMMM each: the body in 40-row bands, the arm in 32-row bands, the
tracks, the claws and each rider's frame whole, each band cut to its opaque columns (an even VRAM width).

The VRAM home (from the boss point the camera never moves: the tile cache is no longer used, msx/boss4.asm's
set-up): page 2's lines 512-607 hold the arena's scenery band (world y 512-607 at the camera's last place, built
from the tile cache), 608-619 the HUD strip (kept), and the pieces go into page 2's lines 624-767, then into the
street actors' slabs in page 3 (x 0-145 of 768-839 and x 146-235 of 768-799, around item D's pictures and caches:
msx/pvdp.asm), free from the set-up on (no mover comes then), and page 3's field-cache lines map 4 does not use (x
0-145 of 896-927, x 160-215 of 864-895; x 0-79 of 864-895, the lift's picture and cache: no lift in the arena). Not the display pages' lines out of the view: the
vertical maps' ring holds map rows there, and a row job draws them (F7f's lab: the tracks overwritten).

Outputs in <out dir>:
- boss4.bin (the blob BOSS4): the pieces' rows one after another, 4 bpp (the left pixel in the high nibble), no row
  across an 8 KB bank's end (padded);
- boss4.inc (equates, into rom.inc with the blob): B4_N, each part's first piece and pieces;
- boss4_tab.inc (msx/far11.asm's): b4_tab, a piece a row of 9 bytes: the blob offset (word), the VRAM x, the VRAM
  line (word, 0-1023), its width and lines, its place from the object's (x, y): dx (signed) and the lines above
  (dy up: its top is y - dy up, unsigned);
- boss4.npz: each piece's picture in map 4's entries (0: none) and its place, for tools/checkframe.py;
- boss4.png: the arcade's group beside the MSX's, both facings, x2.

usage: msxboss4.py <set.zip> <maincpu.bin> <frame_pal.bin> <frame_palx.bin> <stage4.pal> <out dir>
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from enemy_frames import entries, frame_set, pieces, render  # noqa: E402
from levelmap import palette  # noqa: E402
from msxfront import dist, lab  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

BANK = 8192
# (part, type, frame, object palette, band lines, first row, rows): the parts in the order the job draws a group
PARTS = (("body", 0x22, 1, 10, 40, 0, 120), ("trk1", 0x22, 1, 10, 24, 120, 24), ("trk2", 0x22, 2, 10, 24, 120, 24),
         ("arm", 0x23, 1, 10, 32, 0, 96), ("claw1", 0x24, 1, 10, 32, 0, 32), ("claw2", 0x24, 2, 10, 32, 0, 32),
         ("r4", 0x1D, 4, 12, 64, 0, 64), ("r5", 0x1D, 5, 12, 64, 0, 64), ("r6", 0x1D, 6, 12, 64, 0, 64),
         ("r7", 0x1D, 7, 12, 64, 0, 64), ("r8", 0x1D, 8, 12, 64, 0, 64))
# the free VRAM rectangles, in the order they are filled: (x, first line, width, lines)
HOMES = ((0, 624, 256, 144), (0, 768, 146, 72), (146, 768, 90, 32), (0, 896, 146, 32), (160, 864, 56, 32),
         (0, 864, 80, 32))
# boss4_spawn's group 1 ($B3CA): (type, frame, x, y) from the vehicle's (2127, 607): for the preview
GROUP1 = ((0x22, 1, 0, 0), (0x23, 1, -48, -64), (0x24, 1, -32, -48), (0x24, 2, -64, -48), (0x1D, 5, 0, -40),
          (0x1D, 5, 40, -48))


def cut(pens, left, top, band, r0, nr):
    """The pieces of rows r0..r0+nr-1 of a frame, in bands: (dx, dy_up, w, h, pens) with w even."""
    out = []
    for b0 in range(r0, r0 + nr, band):
        b = pens[b0:min(b0 + band, r0 + nr)]
        if not b.any():
            continue
        rr = np.nonzero(b.any(axis=1))[0]
        cc = np.nonzero(b.any(axis=0))[0]
        c0, c1 = int(cc.min()), int(cc.max())
        w = c1 - c0 + 1
        w += w & 1
        pic = np.zeros((int(rr.max() - rr.min() + 1), w), np.uint8)
        part = b[rr.min():rr.max() + 1, c0:c1 + 1]
        pic[:, :part.shape[1]] = part
        y_top = top + b0 + int(rr.min())         # its top line from the object's y (negative)
        out.append((left + c0, -y_top, pic))
    return out


def mirror(dx, pic):
    """The piece mirrored about the object's x (pixel p to 1 - p); its even width kept."""
    w = pic.shape[1]
    q = pic[:, ::-1]
    # its opaque columns were dx .. dx + w - 1 (the last maybe padding): mirrored 2 - dx - w .. 1 - dx
    return 2 - dx - w, q


def pack(sizes):
    """Skyline packing (the lowest place first, then the earlier home) of (w, h) into HOMES: [(x, line)] by piece."""
    order = sorted(range(len(sizes)), key=lambda i: (-sizes[i][0] * sizes[i][1], -sizes[i][1]))
    sky = [[0] * hw for (_, _, hw, _) in HOMES]
    places = [None] * len(sizes)
    for i in order:
        w, h = sizes[i]
        best = None
        for k, (hx, h0, hw, hh) in enumerate(HOMES):
            for x in range(0, hw - w + 1, 2):
                top = max(sky[k][x:x + w])
                if top + h <= hh and (best is None or (top, k, x) < (best[2], best[0], best[1])):
                    best = (k, x, top)
        if best is None:
            raise SystemExit(f"msxboss4: no VRAM for piece {i} ({w} x {h})")
        k, x, top = best
        for c in range(x, x + w):
            sky[k][c] = top + h
        places[i] = (HOMES[k][0] + x, HOMES[k][1] + top)
    return places


def main(argv):
    if len(argv) != 7:
        sys.exit(__doc__.rsplit("usage: ", 1)[1])
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    arc = np.asarray(palette(Path(argv[3]).read_bytes(), Path(argv[4]).read_bytes())).astype(int)
    raw = Path(argv[5]).read_bytes()
    msx = np.array([[(raw[2 * i] >> 4) & 7, raw[2 * i + 1] & 7, raw[2 * i] & 7] for i in range(16)]) * 255 // 7
    out = Path(argv[6])
    mlab = lab(msx[1:].astype(float))
    cache = {}

    def entry(pal, pen):
        k = (pal, pen)
        if k not in cache:
            cache[k] = 1 + int(np.argmin(dist(mlab, lab(arc[256 + pal * 16 + pen].astype(float)))))
        return cache[k]

    def frame(typ, n, opal):
        pens, pals, left, top = render(entries(pieces(prog, frame_set(prog, typ)[n - 1]), False, opal), cells)
        ent = np.zeros(pens.shape, np.uint8)
        for (y, x) in zip(*np.nonzero(pens)):
            ent[y, x] = entry(int(pals[y, x]), int(pens[y, x]))
        return pens, pals, ent, left, top

    rows = []                               # (part, facing, dx, dy_up, pic)
    first = {}
    for facing in (0, 1):
        for name, typ, n, opal, band, r0, nr in PARTS:
            _, _, ent, left, top = frame(typ, n, opal)
            first[(name, facing)] = len(rows)
            for dx, dyu, pic in cut(ent, left, top, band, r0, nr):
                if facing:
                    dx, pic = mirror(dx, pic)
                rows.append((name, facing, dx, dyu, pic))
            first[(name, facing, "n")] = len(rows) - first[(name, facing)]
    places = pack([(r[4].shape[1], r[4].shape[0]) for r in rows])
    # the blob: each piece's rows one after another (w / 2 bytes a row), no piece across an 8 KB bank's end
    blob = bytearray()
    offs = []
    for (_, _, _, _, pic) in rows:
        bpr = pic.shape[1] // 2
        n = bpr * pic.shape[0]
        if len(blob) // BANK != (len(blob) + n - 1) // BANK:
            blob += bytes(BANK - len(blob) % BANK)
        offs.append(len(blob))
        for line in pic:
            blob += bytes((int(line[2 * i]) << 4) | int(line[2 * i + 1]) for i in range(bpr))
    out.mkdir(parents=True, exist_ok=True)
    (out / "boss4.bin").write_bytes(bytes(blob))
    inc = ["; generated by tools/msxboss4.py: map 4's boss set's pieces (b4_tab's rows)",
           f"B4_N:       equ {len(rows)}"]
    for name, *_ in PARTS:
        for facing in (0, 1):
            inc.append(f"B4P_{name.upper()}_{facing}: equ {first[(name, facing)]}")
            inc.append(f"B4N_{name.upper()}_{facing}: equ {first[(name, facing, 'n')]}")
    (out / "boss4.inc").write_text("\n".join(inc) + "\n")
    tab = ["; generated by tools/msxboss4.py: a piece a row: blob offset, VRAM x, VRAM line, width, lines, dx, dy up",
           "b4_tab:"]
    for i, (name, facing, dx, dyu, pic) in enumerate(rows):
        x, ln = places[i]
        assert -128 <= dx <= 127 and 0 <= dyu <= 255, (name, dx, dyu)
        tab.append(f"        dw {offs[i]}\n        db {x}\n        dw {ln}\n        db {pic.shape[1]}, {pic.shape[0]}, "
                   f"{dx & 255}, {dyu}          ; {i}: {name} {'mirrored' if facing else ''}")
    (out / "boss4_tab.inc").write_text("\n".join(tab) + "\n")
    np.savez_compressed(out / "boss4.npz", n=len(rows),
                        **{f"pic{i}": r[4] for i, r in enumerate(rows)},
                        meta=np.array([(r[2], r[3], places[i][0], places[i][1]) for i, r in enumerate(rows)], np.int32),
                        names=np.array([f"{r[0]}_{r[1]}" for r in rows]), pal=msx.astype(np.uint8))
    # the preview: group 1 and its mirror, the arcade's (left) beside the MSX's (right), x2
    W, H = 2 * 2 * 150 + 40, 2 * 2 * 190 + 40
    im = Image.new("RGB", (W, H), (40, 40, 56))
    d = ImageDraw.Draw(im)
    for facing in (0, 1):
        for side in (0, 1):
            canvas = np.full((190, 150, 3), msx[0], np.uint8)
            ox, oy = (95, 185) if not facing else (55, 185)
            for typ, n, gx, gy in GROUP1:
                opal = 12 if typ == 0x1D else 10
                pens, pals, ent, left, top = frame(typ, n, opal)
                for (y, x) in zip(*np.nonzero(pens)):
                    px = left + x
                    if facing:
                        px = 1 - px
                        gxx = -gx
                    else:
                        gxx = gx
                    cx, cy = ox + gxx + px, oy + gy + top + y
                    if 0 <= cx < 150 and 0 <= cy < 190:
                        canvas[cy, cx] = arc[256 + int(pals[y, x]) * 16 + int(pens[y, x])][:3] if side == 0 \
                            else msx[ent[y, x]]
            big = Image.fromarray(canvas).resize((300, 380), Image.NEAREST)
            im.paste(big, (10 + side * 310, 20 + facing * 390))
            d.text((10 + side * 310, 6 + facing * 390), ("arcade" if side == 0 else "MSX (map 4's entries)") +
                   (", group 2 (mirrored)" if facing else ", group 1"), fill=(255, 255, 0))
    im.save(out / "boss4.png")
    used = sum(r[4].shape[0] * r[4].shape[1] // 2 for r in rows)
    print(f"msxboss4: {len(rows)} pieces, {used} bytes in VRAM, blob {len(blob)} bytes, "
          f"last line {max(places[i][1] + rows[i][4].shape[0] for i in range(len(rows)))}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
