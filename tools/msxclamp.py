#!/usr/bin/env python3
"""Map 3's clamp pair (type $13, obj_13 $48C0, obj_13_act $1D8CC; F8b5): its two frames as VDP pieces in map 3's colours.

The arcade (V, REA; docs/dossiers/F8_map3.md 4.4): type $13 has two frames (its frame set's records 0 and 1: frame 1 the
wheeled base with the arm leaning, frame 2 the arm up), drawn by obj_draw at the object's (x, y) in the object palette
of its record's +$13 (14 for map 3's four records, build/dossier/F8_map3/spawn3.txt); v2 shows v1's frames mirrored
(+$14 = the variant - 1). On the MSX they are drawn into the play field by the VDP with the slabs (msx/far17.asm), behind
RoboCop's sprites (the arcade's list 4 is in front: a written difference, the main thread's choice).

Each picture (frame 1 or 2, facing 0 or 1) is cut into the 16 x 16 cells of a grid (the origin with the fewest cells
holding pixels: the arcade's pieces); the cells alike are kept once, each cut to its pixels' box (even left and width),
and put each in a slot of the tile cache's row 7 (held on map 3: CP_Y below). The colours: each pen
to map 3's nearest entry 1-15 in CIELAB with the hue weighed double (tools/msxfront.py's dist), as tools/msxslab.py.

Outputs in <out dir>:
- clamppic.inc (msx/far17.asm includes it): CPK_W, CPK_H, CPK_L, CPK_T (by picture: frame 1 facing 0, frame 1
  facing 1, frame 2 facing 0, frame 2 facing 1): each picture's box and its left and top from the object's x and y;
  cp_pcs: by picture its pieces (count, then dx, dy, width, height, VRAM x, VRAM line - 512: 6 bytes each);
  cp_load: the cells' VRAM places and bytes (x / 2, line - 512, width / 2, height, then the rows), 0 the end;
- clamp.npz: the four pictures as map 3's entries (0: none) with their left and top, for tools/checkframe.py;
- clamp.png: the arcade's pictures beside the MSX's, x4.
usage: msxclamp.py <set.zip> <maincpu.bin> <frame_pal.bin> <frame_palx.bin> <stage3.pal> <out dir>
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
from robocop_frames import sprite_cells
from levelmap import palette
from msxfront import lab, dist
import enemy_frames as ef

TYPE = 0x13
OBJ_PAL = 14                    # map 3's records' +$13
CP_Y = 624                      # the cells' home: the tile cache's row 7 (slots 112 on, page 2's lines 624-639), held on
                                # map 3 (msx/far17.asm x_sb_load), a cell in a slot of its own


def grid_cells(pic):
    """the grid origin (ox, oy) with the fewest 16 x 16 cells holding pixels, and those cells (x0, y0, cell)"""
    best = None
    for oy in range(16):
        for ox in range(16):
            n = 0
            for y0 in range(-oy, pic.shape[0], 16):
                for x0 in range(-ox, pic.shape[1], 16):
                    if pic[max(y0, 0):y0 + 16, max(x0, 0):x0 + 16].any():
                        n += 1
            if best is None or n < best[0]:
                best = (n, ox, oy)
    _, ox, oy = best
    out = []
    for y0 in range(-oy, pic.shape[0], 16):
        for x0 in range(-ox, pic.shape[1], 16):
            c = np.zeros((16, 16), np.uint8)
            ys, xs = max(y0, 0), max(x0, 0)
            part = pic[ys:y0 + 16, xs:x0 + 16]
            c[ys - y0:ys - y0 + part.shape[0], xs - x0:xs - x0 + part.shape[1]] = part
            if c.any():
                out.append((x0, y0, c))
    return out


def crop(c):
    """a cell cut to its pixels' box, the left and width even: (dx, dy, piece)"""
    rows = np.where(c.any(axis=1))[0]
    cols = np.where(c.any(axis=0))[0]
    r0, r1, c0, c1 = int(rows[0]), int(rows[-1]) + 1, int(cols[0]) & ~1, int(cols[-1]) + 1
    c1 += (c1 - c0) & 1
    return c0, r0, c[r0:r1, c0:c1]


def pack(pieces):
    """a slot each: {index: (x, line)}"""
    if len(pieces) > 16:
        sys.exit(f"msxclamp: {len(pieces)} cells, over row 7's 16 slots")
    return {i: (16 * i, CP_Y) for i in range(len(pieces))}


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
    recs = ef.frame_set(prog, TYPE)
    pics, arcs = [], []
    for frame in (0, 1):
        for facing in (False, True):
            pens, pals, left, top = ef.render(ef.entries(ef.pieces(prog, recs[frame]), facing, OBJ_PAL), cells)
            pic = np.zeros(pens.shape, np.uint8)
            a = np.full(pens.shape + (3,), (255, 0, 255), np.uint8)
            for y, x in zip(*np.nonzero(pens)):
                rgb = arc[256 + 16 * int(pals[y, x]) + int(pens[y, x])]
                pic[y, x] = 1 + int(np.argmin(dist(mlab, lab(rgb.astype(float)))))
                a[y, x] = rgb
            rows = np.where(pic.any(axis=1))[0]
            cols = np.where(pic.any(axis=0))[0]
            r0, r1, c0, c1 = int(rows[0]), int(rows[-1]) + 1, int(cols[0]), int(cols[-1]) + 1
            pics.append((pic[r0:r1, c0:c1], left + c0, top + r0))
            arcs.append(a[r0:r1, c0:c1])
    uniq, keys, lists = [], {}, []
    for pic, left, top in pics:
        pcs = []
        for x0, y0, c in grid_cells(pic):
            dx, dy, p = crop(c)
            k = (p.shape, p.tobytes())
            if k not in keys:
                keys[k] = len(uniq)
                uniq.append(p)
            px, py = x0 + dx, y0 + dy
            if px < 0 or py < 0:
                sys.exit("msxclamp: a piece left of or above its picture's box")
            pcs.append((px, py, keys[k]))
        lists.append(pcs)
    at = pack(uniq)
    # the drawn composition must give the picture back
    for (pic, left, top), pcs in zip(pics, lists):
        comp = np.zeros_like(pic)
        for px, py, u in pcs:
            p = uniq[u]
            view = comp[py:py + p.shape[0], px:px + p.shape[1]]
            m = p[:view.shape[0], :view.shape[1]] > 0
            view[m] = p[:view.shape[0], :view.shape[1]][m]
        if not np.array_equal(comp, pic):
            sys.exit("msxclamp: the pieces do not compose the picture")
    names = ["frame 1 facing 0", "frame 1 facing 1", "frame 2 facing 0", "frame 2 facing 1"]
    ln = ["; generated by tools/msxclamp.py: map 3's clamp pair ($13: its frames 1 and 2, both facings, object palette 14)",
          "; in map 3's colours, as pieces in page 3 (msx/far17.asm)",
          f"CP_CELLS:  equ {len(uniq)}               ; the cells kept",
          f"CP_BYTES:  equ {sum(p.size // 2 for p in uniq)}"]
    for nm, key in (("W", 1), ("H", 0)):
        ln.append(f"cpk_{nm.lower()}:  db " + ", ".join(str(p[0].shape[key]) for p in pics) + f"   ; by picture: {', '.join(names)}")
    ln.append("cpk_l:     dw " + ", ".join(str(p[1]) for p in pics) + "   ; its box's left from the object's x")
    ln.append("cpk_t:     dw " + ", ".join(str(p[2]) for p in pics) + "   ; its top from the object's y")
    ln.append("cp_pcs:    dw " + ", ".join(f"cp_p{i}" for i in range(4)))
    for i, pcs in enumerate(lists):
        ln.append(f"cp_p{i}:    db {len(pcs)}               ; {names[i]}: dx, dy, width, height, VRAM x, line - 512")
        for px, py, u in pcs:
            p = uniq[u]
            vx, vy = at[u]
            ln.append(f"        db {px}, {py}, {p.shape[1]}, {p.shape[0]}, {vx}, {vy - 512}")
    ln.append("cp_load:                        ; each cell: x / 2, line - 512, width / 2, height, then its rows (4 bpp); 0FFh the end")
    for u, p in enumerate(uniq):
        vx, vy = at[u]
        ln.append(f"        db {vx // 2}, {vy - 512}, {p.shape[1] // 2}, {p.shape[0]}")
        for r in range(p.shape[0]):
            ln.append("        db " + ",".join(str(int(p[r, 2 * i]) << 4 | int(p[r, 2 * i + 1])) for i in range(p.shape[1] // 2)))
    ln.append("        db 0FFh")
    (out / "clamppic.inc").write_text("\n".join(ln) + "\n")
    np.savez(out / "clamp.npz", **{f"pic{i}": p[0] for i, p in enumerate(pics)},
             left=np.array([p[1] for p in pics]), top=np.array([p[2] for p in pics]))
    H = max(p[0].shape[0] for p in pics)
    tiles = []
    for (pic, _, _), a in zip(pics, arcs):
        m = np.array([[msx[v] if v else (255, 0, 255) for v in row] for row in pic], np.uint8)
        for t in (a, m):
            pad = np.full((H, t.shape[1] + 4, 3), 40, np.uint8)
            pad[:t.shape[0], :t.shape[1]] = t
            tiles.append(pad)
    both = np.concatenate(tiles, 1)
    Image.fromarray(both).resize((both.shape[1] * 4, H * 4), Image.NEAREST).save(out / "clamp.png")
    print("clamp: " + "; ".join(f"{names[i]} {p[0].shape[1]} x {p[0].shape[0]} from ({p[1]}, {p[2]}), "
                                f"{len(lists[i])} pieces" for i, p in enumerate(pics))
          + f"; {len(uniq)} cells kept, {sum(p.size // 2 for p in uniq)} bytes; at {sorted(set(at.values()))}")


if __name__ == "__main__":
    main(sys.argv)
