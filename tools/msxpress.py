#!/usr/bin/env python3
"""Map 4's car-lift press ($1A, F7t2a): the arcade's pictures in map 4's colours, and a preview.
The arcade (V, REA): draw_1a ($9156) draws the moving part, type $1A's frame 1 ($381F8 -> $3A084 -> $3A088: 19
pieces, the platform $4E3-$4E5 under two rods of the cell $4E6 capped by $4E7), at the press's (x, y), then the gantry
($3A0FC -> $3A100: 15 pieces, two posts and a top beam) at (+$38, +$3A: x and the spawn y + 80) by
obj_draw_at. The gantry is drawn last, so it lies in front of the moving part, and both lie in front of RoboCop
(MAME's sprite lists, docs/dossiers/F7t2_map4_rest.md 4.2).
The colours: each (palette, pen) the pieces use, from map 4's dump (build/mame/stagepal4), to map 4's nearest entry
1-15 in CIELAB with the hue weighed double (tools/msxfront.py's dist), as tools/msxlift.py. Entry 0 is never used.
Outputs in <out dir>:
- press.npz: the moving part and the gantry as map 4's entries (0: none), each with its left and top from the
  object's (x, y), for the checks and the play field's cells (tools/levelprops.py draws the gantry from the arcade);
- press.png: the arcade's pictures beside the MSX's, x4;
- press_preview.png (with a MAME snapshot and its camera): MAME's picture beside the MSX's (map 4's converted
  scenery, the gantry and the moving part at the presses' y in that frame; RoboCop and the enemies left out).
usage: msxpress.py <set.zip> <maincpu.bin> <frame_pal.bin> <frame_palx.bin> <stage4.pal> <out dir>
       [<stage4.png> <snap.png> <camx> <camy> <y1> <y2>]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from enemy_frames import entries, pieces, render  # noqa: E402
from levelmap import palette  # noqa: E402
from msxfront import dist, lab  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

MOVING = 0x3A088            # type $1A's frame 1 (draw_big)
GANTRY = 0x3A100            # draw_1a's second list (obj_draw_at at +$38, +$3A)
PRESSES = ((807, 671), (919, 671))      # the spawn list's records 16 and 17 (x, spawn y)
WORLD = (256, 256)          # the map's first pixel in the world


def pic(prog, cells, at):
    pens, pals, left, top = render(entries(pieces(prog, at), False), cells)
    return pens, pals, left, top


def main(argv):
    if len(argv) not in (7, 13):
        sys.exit(__doc__.rsplit("usage: ", 1)[1])
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    arc = np.asarray(palette(Path(argv[3]).read_bytes(), Path(argv[4]).read_bytes())).astype(int)
    raw = Path(argv[5]).read_bytes()
    msx = np.array([[(raw[2 * i] >> 4) & 7, raw[2 * i + 1] & 7, raw[2 * i] & 7] for i in range(16)]) * 255 // 7
    out = Path(argv[6])
    mlab = lab(msx[1:].astype(float))
    parts = {}
    for name, at in (("moving", MOVING), ("gantry", GANTRY)):
        pens, pals, left, top = pic(prog, cells, at)
        rgb = arc[256 + 16 * pals.astype(int) + pens.astype(int)]
        ent = np.zeros(pens.shape, np.uint8)
        used = {}
        for (pl, pn) in sorted(set(zip(pals[pens > 0].tolist(), pens[pens > 0].tolist()))):
            e = 1 + int(np.argmin(dist(mlab, lab(arc[256 + 16 * pl + pn].astype(float)))))
            ent[(pals == pl) & (pens == pn)] = e
            used[(pl, pn)] = e
        parts[name] = (ent, rgb, pens > 0, left, top)
        print(f"press {name}: {pens.shape[1]} x {pens.shape[0]} from ({left}, {top}), "
              f"{int((pens > 0).sum())} px; (palette, pen) -> entry {used}")
    np.savez(out / "press.npz", moving=parts["moving"][0], moving_lt=parts["moving"][3:5],
             gantry=parts["gantry"][0], gantry_lt=parts["gantry"][3:5])
    write_inc(parts["moving"][0], parts["gantry"][0], out)
    rows = []
    for name in ("moving", "gantry"):
        ent, rgb, m, _, _ = parts[name]
        a = np.where(m[..., None], rgb, (255, 0, 255)).astype(np.uint8)
        b = np.where(m[..., None], msx[ent], (255, 0, 255)).astype(np.uint8)
        rows.append(np.concatenate([a, np.full((a.shape[0], 4, 3), 40, np.uint8), b], 1))
    w = max(r.shape[1] for r in rows)
    sheet = np.concatenate([np.pad(r, ((0, 4), (0, w - r.shape[1]), (0, 0))) for r in rows], 0)
    Image.fromarray(sheet).resize((sheet.shape[1] * 4, sheet.shape[0] * 4), Image.NEAREST).save(out / "press.png")
    if len(argv) == 13:
        preview(parts, msx, argv[7:], out)


def write_inc(mov, gan, out):
    """(F7t3b) presspic.inc, msx/pressvdp.asm's pictures (msx/far16.asm loads them into page 3 at the map's start):
    pm_plat, the moving part's platform (its rows 112-127, 80 px: 16 rows of 40 bytes, left half then right half
    as msx/equ.inc PM_PX/PM_PY place them); pm_capc, a rod's column (its rows 9-31, x 0-15: the cap over 16 rows of
    rod; both rods alike); pm_ovl, a post's three distinct cells (the gantry's rows 16-31, 80-95, 96-111, x 0-15:
    cell rows 1-4 alike, the two posts alike), the gantry laid over the moving part. 4 bpp, entry 0 none (LMMM TIMP).
    It checks the facts msx/pressvdp.asm builds on."""
    assert mov.shape == (128, 80) and gan.shape == (112, 80)
    assert (gan[16:112, 0:16] == gan[16:112, 64:80]).all(), "the posts differ"
    assert all((gan[16:32, 0:16] == gan[16 + 16 * k:32 + 16 * k, 0:16]).all() for k in range(4)), "cell rows 1-4"
    assert (gan[15:112, 16:64] == 0).all(), "the gantry's middle is not open"
    assert (gan[0:16, 2:14] != 0).all() and (gan[0:16, 66:78] != 0).all(), "the beam's row shows the rods"
    assert (mov[0:112, 0:16] == mov[0:112, 64:80]).all() and not mov[0:112, 16:64].any(), "the rods"
    assert all((mov[r, 0:16] == mov[16, 0:16]).all() for r in range(16, 112)), "the rod is not uniform"
    assert not mov[0:9].any() and mov[9].any(), "the caps' first row"

    def rows(a):
        return ["        db " + ",".join(str(int(a[r, 2 * i]) << 4 | int(a[r, 2 * i + 1])) for i in range(a.shape[1] // 2))
                for r in range(a.shape[0])]
    lines = ["; generated by tools/msxpress.py (F7t3b): map 4's press pictures for msx/pressvdp.asm, 4 bpp (0: none)",
             "pm_plat:                        ; the platform, rows 112-127: x 0-39, then x 40-79"]
    lines += rows(mov[112:128, 0:40]) + rows(mov[112:128, 40:80])
    lines += ["pm_capc:                        ; a rod's column, rows 9-31 (the cap, rows 9-15), x 0-15"]
    lines += rows(mov[9:32, 0:16])
    ovl = [gan[16:32, 0:16].copy(), gan[80:96, 0:16].copy(), gan[96:112, 0:16].copy()]
    sol, til = out / "stage4.solids", out / "stage4.til"
    if sol.exists() and til.exists():
        # the posts' opaque pixels as the map's own tiles hold them (tools/levelprops.py's gantry through the scenery's
        # conversion): the overlay then puts back exactly the tiles' pixels. Each cell's "with" tile (the solid's
        # state 1); every post cell of both presses checked against the first's
        tb = np.frombuffer(til.read_bytes(), np.uint8).reshape(-1, 16, 8)
        tiles = np.zeros((tb.shape[0], 16, 16), np.uint8)
        tiles[:, :, 0::2], tiles[:, :, 1::2] = tb >> 4, tb & 15
        objs = [ln.split() for ln in sol.read_text().splitlines() if ln.startswith("obj")]
        cells = {(int(f[1]), int(f[2]), int(f[3])): int(f[6]) for f in
                 (ln.split() for ln in sol.read_text().splitlines() if ln.startswith("cell"))}
        presses = [k for k, f in enumerate(objs) if int(f[1]) == 0x1A]
        bad = 0
        for k in presses:
            c0 = (int(objs[k][2]) - 39 - 256) // 16
            r0 = (671 - 31 - 256) // 16
            for pc in (c0, c0 + 4):
                for i, cr in enumerate((1, 2, 3, 4, 5, 6)):
                    t = tiles[cells[(pc, r0 + cr, k)]]
                    o = ovl[0 if cr <= 4 else cr - 4]
                    m = o != 0
                    if k == presses[0] and pc == c0 and cr in (1, 5, 6):
                        o[m] = t[m]
                    else:
                        bad += int((o[m] != t[m]).sum())
        print(f"press: the posts' cells from the map's tiles ({bad} opaque pixels of the other post cells differ)")
    lines += ["pm_ovl:                         ; a post's cells: the gantry's rows 16-31, 80-95, 96-111, x 0-15"]
    lines += rows(ovl[0]) + rows(ovl[1]) + rows(ovl[2])
    lines += ["pm_pend:"]
    (out / "presspic.inc").write_text("\n".join(lines) + "\n")


def preview(parts, msx, args, out):
    """MAME's frame beside the MSX's: the converted scenery, the gantry over the moving part at each press's y."""
    scen = np.asarray(Image.open(args[0]).convert("RGB"))
    snap = np.asarray(Image.open(args[1]).convert("RGB"))
    camx, camy, ys = int(args[2]), int(args[3]), (int(args[4]), int(args[5]))
    h, w = snap.shape[:2]
    best = None                         # the snapshot's place over the scenery: the best match near the camera
    g = snap.astype(int).sum(2)
    for oy in range(-24, 25):
        for ox in range(-8, 9):
            x0, y0 = camx + ox - WORLD[0], camy + oy - WORLD[1]
            if x0 < 0 or y0 < 0 or x0 + w > scen.shape[1] or y0 + h > scen.shape[0]:
                continue
            s = np.abs(scen[y0:y0 + h, x0:x0 + w].astype(int).sum(2) - g)[h // 4:3 * h // 4].mean()
            if best is None or s < best[0]:
                best = (s, x0, y0)
    _, x0, y0 = best
    view = scen[y0:y0 + h, x0:x0 + w].copy()
    for (px, _), y in zip(PRESSES, ys):
        for name, oy in (("moving", y), ("gantry", 751)):
            ent, _, m, left, top = parts[name]
            for v, u in zip(*np.nonzero(m)):
                X, Y = px + left + u - WORLD[0] - x0, oy + top + v - WORLD[1] - y0
                if 0 <= X < w and 0 <= Y < h:
                    view[Y, X] = msx[ent[v, u]]
    both = np.concatenate([snap, np.full((h, 8, 3), 255, np.uint8), view], 1)
    Image.fromarray(both).resize((both.shape[1] * 2, h * 2), Image.NEAREST).save(out / "press_preview.png")
    print(f"preview: the snapshot at world ({x0 + WORLD[0]}, {y0 + WORLD[1]}) (match {best[0]:.1f}), presses at y {ys}")


if __name__ == "__main__":
    main(sys.argv)
