#!/usr/bin/env python3
"""Map 3's boss (F8c): the crane cab $16, its wrecking ball $14, the chain's link and the operator $01 v5 in map 3's colours.

The arcade (V, REA; docs/dossiers/F8_map3.md 5): the cab has one frame (obj_16 $A25E, its frame set's first record,
palettes 1 and 11, never turned), the ball one (obj_14 $A048, 32 x 32, its pieces' own palette 2), the chain's link is
cell $424 in palette 2 (draw_14 $A13E: a link every 8 px from the pivot), and the operator is $01 v5 with a submachine
gun (+$1E 2; frames 6, 7 and 8 in longboss, mostly 7 and 8) at the cab's (x - 8, y - 24), in the object palette 10 (I).
The operator is drawn after the cab (list 2, spawned after it: REA $A568; MAME shows him whole in front, F8c2): his
poses are whole and the job draws them after the cab (F8c3; F8c had cut them to what the cab leaves visible).

On the MSX (the dossier's proposal, the brief's F8c): the cab, the ball and the operator are VDP pictures drawn by the
boss's job on the page not shown (msx/crane.asm, the van's page flipping), their pieces in page 2; the chain is in
sprites (the link's 8 x 9 mask and one colour). The colours: each pen to map 3's nearest entry 1-14 in CIELAB with the
hue weighed double (tools/msxfront.py's dist), as tools/msxslab.py; no entry 0 (TIMP leaves it out) nor 15 (the hits'
green: the cab's flash is TNOT then TOR, every pixel 15, no VRAM of its own). (F8c3) Entry 10 (210, no pixel of the boss
view) is 420 during the fight (msx/crane.asm cr_pal: the main thread's choice, the cab's lower CIELAB error), so the
cab and the link take it; the operator keeps the thugs' entries (m27.ALLOWED) at the thugs' own costs (F8c4: tools/
msxenemies.py base_converter, the entries as the screen shows them, a lightness guard). The ball keeps the arcade's light: its
lightness (CIELAB L, scaled by BALL_L so the arcade's brightest pen meets entry 3's) over map 3's greys BALL_E with a
4 x 4 ordered dither between the two nearest, its highlight at the top left as the arcade's.

The VRAM home (page 2, from the boss's set-up: the tile cache is no longer used once the band is built):
  lines 576-717: the band's background, page lines BAND_Y0-BAND_Y1 (world y 322-463: the cab's lines and the ball's,
  its anchors y 396-448 in longboss) at the page line + 510, for the job's restore (the cab's box and the ball's,
  each its own copy): lines 66-125 from x 56 (the cab's only), 126-207 whole;
  lines 718-767, x 0-55 of 576-635 and x 0-255 of 512-575: the pieces (F8c3: map 3 has no field caches in page 2, they
  are there only with map 2's second atlas, msx/far4.asm x_map_set; its tile slots are free once the band is built).

Outputs in <out dir>:
- crane.bin (the blob CRN3): the pieces' rows, 4 bpp, no row across an 8 KB bank's end;
- crane.inc (into rom.inc with the blob): CRN_N, CP_CAB, CN_CAB, CP_BALL, CP_OP (pose p's piece at CP_OP + p - 1),
  BAND_Y0, BAND_Y1, BAND_HY, LINK_COL;
- crane_tab.inc (msx/far25.asm's, copied next to the ROM by tools/mkrom.py): crane_tab, a piece a row: blob offset
  (word), VRAM x, VRAM line (word), width, lines, dx, dy from its object's (x, y);
- crane.npz: the cab, the ball, each operator pose and the link as map 3's entries with their places (checkframe);
- crane.png: the arcade's crane beside the MSX's (3x), and MAME's own picture when given.

usage: msxcrane.py <set.zip> <maincpu.bin> <frame_pal.bin> <frame_palx.bin> <stage3.pal> <out dir> [mame.png]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from robocop_frames import sprite_cells  # noqa: E402
from levelmap import palette  # noqa: E402
from msxfront import lab, dist  # noqa: E402
import enemy_frames as ef  # noqa: E402
import m27  # noqa: E402
import msxenemies  # noqa: E402
from msxgrade import DEFAULT as GRADE_DEFAULT, grade_pal  # noqa: E402

BANK = 8192
CAB, BALL, OP = 0x16, 0x14, 0x01
LINK_CELL, LINK_PAL = 0x424, 2
OP_PAL, OP_GUN = 10, 2
BALL_E = (1, 3, 5, 6, 7, 8)        # (F8c2) the ball's entries: its greens to map 3's greys and pale teal, never a brown
BALL_L = 0.86                       # (F8c3) the ball's lightness scale: the arcade's pen 13 (L 86.8) to entry 3's (555, L 74)
E10_FIGHT = (4, 2, 0)               # (F8c3) entry 10 during the fight (the main thread's choice: 420)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32
OP_AT = (-8, -24)                   # the operator from the cab (boss3_spawn; longboss f728: 1844,407 against 1852,431)
CAB_Y = 431                         # the cab's y (boss3_spawn $A518), the ball's pivot (x - 36, y - 102)
BAND_Y0, BAND_Y1 = 66, 207          # page lines (world y - 256): the cab's top (431 - 109) to the ball's bottom (448 + 15)
BAND_HY = 576                       # its home's first line in page 2
SLICE = 10                          # the cab's pieces: 10 lines each, trimmed to their pixels
BAND_X0, BAND_YA = 56, 126         # lines BAND_Y0 to BAND_YA - 1 only from x BAND_X0 (the cab's least left: 1630 - 38 - 1536)
FREE = ((0, 718, 256, 50), (0, 512, 256, 64), (0, BAND_HY, BAND_X0, BAND_YA - BAND_Y0))


def sky_pack(pieces, regions):
    """(key, w, h) pieces into (x, line, w, h) regions, tallest first, each at the even x of the region whose skyline
    leaves it lowest: {key: (x, line)}. Every one must fit."""
    sky = [[0] * rw for _, _, rw, _ in regions]
    at = {}
    for key, w, h in sorted(pieces, key=lambda p: (-p[2], -p[1])):
        best = None
        for i, (rx, ry, rw, rh) in enumerate(regions):
            for x in range(0, rw - w + 1, 2):
                top = max(sky[i][x:x + w])
                if top + h <= rh and (best is None or top + h < best[0]):
                    best = (top + h, i, x, top)
        if best is None:
            raise SystemExit(f"msxcrane: piece {key} ({w} x {h}) fits no free place")
        _, i, x, top = best
        sky[i][x:x + w] = [top + h] * w
        at[key] = (regions[i][0] + x, regions[i][1] + top)
    return at


def main(argv):
    if len(argv) not in (7, 8):
        sys.exit(__doc__.rsplit("usage: ", 1)[1])
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    arc = np.asarray(palette(Path(argv[3]).read_bytes(), Path(argv[4]).read_bytes())).astype(int)
    raw = Path(argv[5]).read_bytes()
    msx = np.array([[(raw[2 * i] >> 4) & 7, raw[2 * i + 1] & 7, raw[2 * i] & 7] for i in range(16)]) * 255 // 7
    out = Path(argv[6])
    msx_f = msx.copy()
    msx_f[10] = np.array(E10_FIGHT) * 255 // 7
    mlab = lab(msx_f[1:15].astype(float))     # the fight's colours (entry 10 420)
    g = grade_pal(bytes(raw[:20]) + bytes((E10_FIGHT[0] << 4 | E10_FIGHT[2], E10_FIGHT[1])) + bytes(raw[22:32]),
                  GRADE_DEFAULT)
    shown_f = np.array([[(g[2 * i] >> 4) & 7, g[2 * i + 1] & 7, g[2 * i] & 7] for i in range(16)]) * 255 // 7
    # (F8c4) the operator's pens take the thugs' own costs (tools/msxenemies.py base_converter: palette 10's pens
    # against the entries as the screen shows them under the default grade, LAB_W's hue weight, a lightness move past
    # LIGHT_TOL costed). F8c3's plain hue-double match took 221 for the fatigues' light fold (8e8e5a, L 58: shown
    # L 30), 222/333 for their grey-blues and 421 for the skin's dark rim (5a0100): he came out darker than the thugs
    op_dpen = msxenemies.base_converter(arc, raw, True)[1]["dpen"]
    used = {}

    def conv(pens, pals, ents=tuple(range(1, 15))):
        pic = np.zeros(pens.shape, np.uint8)
        rgb = np.zeros(pens.shape + (3,), np.uint8)
        el = mlab[[e - 1 for e in ents]]
        for y, x in zip(*np.nonzero(pens)):
            c = arc[256 + 16 * int(pals[y, x]) + int(pens[y, x])]
            pic[y, x] = ents[int(np.argmin(dist(el, lab(c.astype(float)))))]
            rgb[y, x] = c
            k = (int(pals[y, x]), int(pens[y, x]), int(pic[y, x]))
            used[k] = used.get(k, 0) + 1
        return pic, rgb

    def op_conv(pens, pals):
        pic = np.zeros(pens.shape, np.uint8)
        rgb = np.zeros(pens.shape + (3,), np.uint8)
        for y, x in zip(*np.nonzero(pens)):
            k = 16 * int(pals[y, x]) + int(pens[y, x])
            e = int(np.argmin(op_dpen[k]))
            assert e in m27.ALLOWED
            pic[y, x], rgb[y, x] = e, arc[256 + k]
            used[(k >> 4, k & 15, e)] = used.get((k >> 4, k & 15, e), 0) + 1
        return pic, rgb

    def frame(typ, at_pal, facing=False, rec=None):
        rec = ef.frame_set(prog, typ)[0] if rec is None else rec
        return ef.render(ef.entries(ef.pieces(prog, rec), facing, at_pal), cells)

    cab_p, cab_g, cl, ct = frame(CAB, 10)
    cab, cab_rgb = conv(cab_p, cab_g)
    ball_p, ball_g, bl, bt = frame(BALL, 10)
    ball, ball_rgb = conv(ball_p, ball_g, BALL_E)
    grey = sorted(BALL_E, key=lambda e: mlab[e - 1][0])     # (F8c3) the lightness kept, dithered between two greys
    gl = np.array([mlab[e - 1][0] for e in grey])
    for y, x in zip(*np.nonzero(ball_p)):
        v = lab(ball_rgb[y, x][None].astype(float))[0][0] * BALL_L
        i = int(np.searchsorted(gl, v)) - 1
        if i < 0 or i >= len(grey) - 1:
            ball[y, x] = grey[0] if i < 0 else grey[-1]
        else:
            f = (v - gl[i]) / (gl[i + 1] - gl[i])
            ball[y, x] = grey[i + 1] if f > BAYER[(bt + y) % 4, (bl + x) % 4] else grey[i]
    link = cells[LINK_CELL]
    lk_pic, lk_rgb = conv(link, np.full(link.shape, LINK_PAL))
    vals, cnt = np.unique(lk_pic[lk_pic > 0], return_counts=True)
    link_col = int(vals[cnt.argmax()])
    # the operator's poses: frames 6-8 in both facings, body then gun, cut to what the cab leaves visible
    fset = ef.frame_set(prog, OP)
    ops = {}
    for p in range(1, 7):
        fr, face = 6 + (p - 1) % 3, bool((p - 1) // 3)
        pcs = ef.pieces(prog, fset[fr - 1])
        g = ef.gun(prog, OP, fr, OP_GUN)
        pcs = pcs + (ef.pieces(prog, g) if g is not None else [])
        pens, pals, left, top = ef.render(ef.entries(pcs, face, OP_PAL), cells)
        pic, rgb = op_conv(pens, pals)
        ox, oy = left + OP_AT[0], top + OP_AT[1]          # its place from the cab's (x, y)
        ops[p] = (pic, left, top, pic, rgb)     # (F8c3) whole, in front of the cab (the arcade's list 2 after it)
    # the pieces: (key, picture, dx, dy from its object's (x, y)), widths even and lefts even
    def trim(pic, left, top):
        ys, xs = np.nonzero(pic)
        if not len(ys):
            return None
        x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
        if (left + x0) & 1:
            x0 -= 1
        if (x1 - x0) & 1:
            x1 += 1
        pad = np.pad(pic, ((0, 0), (1, 1)))[:, 1:][:, :max(x1, pic.shape[1])]
        sub = np.zeros((y1 - y0, x1 - x0), np.uint8)
        for xx in range(x0, x1):
            if 0 <= xx < pic.shape[1]:
                sub[:, xx - x0] = pic[y0:y1, xx]
        del pad
        return sub, left + x0, top + y0
    parts = []
    for k in range(0, cab.shape[0], SLICE):
        t = trim(cab[k:k + SLICE], cl, ct + k)
        if t:
            parts.append((("cab", k // SLICE), *t))
    n_cab = len(parts)
    parts.append((("ball", 0), *trim(ball, bl, bt)))
    for p in range(1, 7):
        vis, left, top = ops[p][:3]
        t = trim(vis, left, top)
        parts.append((("op", p), *t))
    at = sky_pack([(q[0], q[1].shape[1], q[1].shape[0]) for q in parts], FREE)
    blob, rows = bytearray(), []
    for key, pic, dx, dy in parts:
        vx, vl = at[key]
        n, w = pic.shape
        assert vx % 2 == 0 and vx + w <= 256 and 512 <= vl and vl + n <= 768
        assert not (vl < BAND_HY + BAND_Y1 - BAND_Y0 + 1 and vl + n > BAND_HY) or (
            vx + w <= BAND_X0 and vl + n <= BAND_HY + BAND_YA - BAND_Y0), f"{key} in the band's home"
        if (len(blob) % BANK) + n * (w // 2) > BANK:
            blob += bytes(BANK - len(blob) % BANK)
        ofs = len(blob)
        for r in range(n):
            blob += bytes((int(pic[r, 2 * i]) << 4) | int(pic[r, 2 * i + 1]) for i in range(w // 2))
        assert -128 <= dx < 128 and -128 <= dy < 128
        rows.append((key, ofs, vx, vl, w, n, dx, dy))
    assert BAND_HY + BAND_Y1 - BAND_Y0 + 1 <= 718
    # the boxes the job restores: the cab's with its operator's poses (from the cab's (x, y)), the ball's
    cb = [(dx, dy, dx + pic.shape[1], dy + pic.shape[0] - 1) for (k, _), pic, dx, dy in parts if k == "cab"]
    cb += [(dx + OP_AT[0], dy + OP_AT[1], dx + OP_AT[0] + pic.shape[1], dy + OP_AT[1] + pic.shape[0] - 1)
           for (k, _), pic, dx, dy in parts if k == "op"]
    cab_box = (min(b[0] for b in cb), max(b[2] for b in cb), min(b[1] for b in cb), max(b[3] for b in cb))
    (_, _), bpic, bdx, bdy = next(q for q in parts if q[0][0] == "ball")
    ball_box = (bdx, bdx + bpic.shape[1], bdy, bdy + bpic.shape[0] - 1)
    assert 431 - 256 + cab_box[2] >= BAND_Y0 and 431 - 256 + cab_box[3] <= BAND_Y1
    assert 1630 - 1536 + cab_box[0] >= BAND_X0, "the cab's box left of the band's narrow part"
    assert 396 - 256 + ball_box[2] >= BAND_YA and 448 - 256 + ball_box[3] <= BAND_Y1, "the ball's lines (longboss)"
    from msxgrade import GRADES
    pairs = lambda c: bytes((c[0] << 4 | c[2], c[1]))
    e10m = bytes(raw[20:22])
    e10 = [grade_pal(pairs(E10_FIGHT), g) for g in range(len(GRADES))], [grade_pal(e10m, g) for g in range(len(GRADES))]
    sin = [int.from_bytes(prog[0xA496 + 2 * i:0xA498 + 2 * i], "big") for i in range(65)]
    assert sin[0] == 0 and sin[64] == 256
    first = {}
    for i, r in enumerate(rows):
        first.setdefault(r[0][0], i)
    inc = [f"; generated by tools/msxcrane.py: map 3's crane (msx/crane.asm), {len(rows)} rows of crane_tab",
           f"CRN_N:      equ {len(rows)}",
           f"CP_CAB:     equ {first['cab']}",
           f"CN_CAB:     equ {n_cab}",
           f"CP_BALL:    equ {first['ball']}",
           f"CP_OP:      equ {first['op']}       ; the operator's pose p at CP_OP + p - 1 (1 + frame - 6 + 3 x facing)",
           f"BAND_Y0:    equ {BAND_Y0}        ; the band's page lines (world y - 256) and its home's first line in page 2",
           f"BAND_Y1:    equ {BAND_Y1}",
           f"BAND_HY:    equ {BAND_HY}",
           f"BAND_X0:    equ {BAND_X0}        ; (lines BAND_Y0 to BAND_YA - 1 kept from x BAND_X0 only: the cab's)",
           f"BAND_YA:    equ {BAND_YA}",
           f"LINK_COL:   equ {link_col}         ; the chain's sprites' colour (map 3's entry)"]
    inc += [f"CAB_L:      equ {cab_box[0]}        ; the cab's box with its operator's poses from its (x, y): x CAB_L to CAB_R - 1,",
            f"CAB_R:      equ {cab_box[1]}        ;   lines CAB_T to CAB_B",
            f"CAB_T:      equ {cab_box[2]}",
            f"CAB_B:      equ {cab_box[3]}",
            f"BALL_L:     equ {ball_box[0]}        ; the ball's from its (x, y)",
            f"BALL_R:     equ {ball_box[1]}",
            f"BALL_T:     equ {ball_box[2]}",
            f"BALL_B:     equ {ball_box[3]}",
            f"OP_DX:      equ {OP_AT[0]}        ; the operator's (x, y) from the cab's",
            f"OP_DY:      equ {OP_AT[1]}"]
    tab = ["; generated by tools/msxcrane.py: crane_tab (msx/far25.asm, through tools/mkrom.py)",
           "crane_tab:                      ; blob offset, VRAM x, VRAM line (page 2), w, h, dx, dy"]
    for key, ofs, vx, vl, w, n, dx, dy in rows:
        tab.append(f"        dw {ofs}\n        db {vx}\n        dw {vl}\n        db {w}, {n}, {dx & 255}, {dy & 255}"
                   f"   ; {key[0]} {key[1]}")
    # the link's sprite mask (8 x 9 at the cell's x 8-15, y 7-15)
    ys, xs = np.nonzero(link)
    lmask = (link[ys.min():ys.max() + 1, xs.min():xs.max() + 1] > 0).astype(np.uint8)
    inc.append(f"LINK_L:     equ {int(xs.min()) - 15}        ; the link's mask's left and top from its draw place (cell $424)")
    inc.append(f"LINK_T:     equ {int(ys.min()) - 15}")
    assert lmask.shape[1] <= 8 and lmask.shape[0] <= 9, lmask.shape   # (F8c5: msx/crane.asm ch_col's 9 rows)
    lrows = [int("".join(str(int(v)) for v in r).ljust(8, "0"), 2) for r in lmask]
    lrows += [0] * (9 - len(lrows))
    tab.append("ch_link:                        ; (F8c5) the link's mask: 9 rows, bit 7 its left (msx/crane.asm ch_col)")
    tab.append("        db " + ", ".join(str(v) for v in lrows))
    tab.append("cr_e10:                         ; (F8c3) entry 10 under each grade: the fight's (420), then the map's own")
    for k in (0, 1):
        tab.append("        db " + ", ".join(str(b) for q in e10[k] for b in q))
    inc.append(f"CR_NG:      equ {len(GRADES)}         ; the grades (PAL_RAM's 32 bytes each)")
    tab.append("cr_sin:                         ; sin_cos $A456's table ($A496: 65 words, 256 x sin(i x pi / 128))")
    for k in range(0, 65, 13):
        tab.append("        dw " + ", ".join(str(v) for v in sin[k:k + 13]))
    (out / "crane.bin").write_bytes(bytes(blob))
    (out / "crane.inc").write_text("\n".join(inc) + "\n")
    (out / "crane_tab.inc").write_text("\n".join(tab) + "\n")
    np.savez(out / "crane.npz", cab=cab, cab_at=np.array([cl, ct]), ball=ball, ball_at=np.array([bl, bt]),
             link=lmask, link_col=link_col, link_lt=np.array([int(xs.min()) - 15, int(ys.min()) - 15]), sin=np.array(sin), op_at=np.array(OP_AT), e10=np.array(E10_FIGHT),
             **{f"op{p}": v[0] for p, v in ops.items()}, **{f"op{p}_at": np.array(v[1:3]) for p, v in ops.items()})
    total = sum(used.values())
    print(f"msxcrane: {len(rows)} pieces ({n_cab} the cab's), {len(blob)} bytes; the link's colour {link_col}; colours:")
    for (pal, pen, e), n in sorted(used.items(), key=lambda kv: -kv[1])[:16]:
        print(f"  pal {pal:2} pen {pen:2} -> {e:2} {n:5} px ({100 * n / total:4.1f} %)")
    # the preview: the crane at the cab's (1700, 431) with the ball 120 px below its pivot and 30 px left, the
    # chain's links, the operator's pose 2 (diagonal, facing right... 5: facing left); the arcade's colours, then the MSX's
    W, H, X0, Y0 = 200, 170, 140, 150
    def compose(rgbmode, pose):
        img = np.zeros((H, W, 3), np.uint8)
        img[:] = (110, 160, 160)
        def put(pic, rgb, left, top):
            for y, x in zip(*np.nonzero(pic)):
                yy, xx = Y0 + top + y, X0 + left + x
                if 0 <= yy < H and 0 <= xx < W:
                    img[yy, xx] = rgb[y, x] if rgbmode else shown_f[pic[y, x]]     # (F8c4) as the screen shows it
        vis, ol, ot, opic, orgb = ops[pose]
        put(cab, cab_rgb, cl, ct)
        put(opic, orgb, ol + OP_AT[0], ot + OP_AT[1])     # (F8c3) in front of the cab, as the job draws him
        px, py = -36, -102
        bx, by = px - 30, py + 116
        r = int(np.hypot(bx - px, by - py))
        for d in range(0, r - 8, 8):
            lx, ly = px + (bx - px) * d // r, py + (by - py) * d // r
            put(lk_pic, lk_rgb, lx - 15, ly - 15)
        put(ball, ball_rgb, bl + bx, bt + by)
        return Image.fromarray(img).resize((W * 3, H * 3), Image.NEAREST)
    panes = [compose(True, 5), compose(False, 5)]
    if len(argv) == 8:
        m = Image.open(argv[7]).convert("RGB")
        panes.insert(0, m.resize((m.width * 3 * 2 // 4, m.height * 3 * 2 // 4), Image.NEAREST)
                     if m.width < 400 else m)
    sheet = Image.new("RGB", (sum(p.width for p in panes) + 12 * len(panes), max(p.height for p in panes)), (20, 20, 20))
    x = 0
    for p in panes:
        sheet.paste(p, (x, 0))
        x += p.width + 12
    sheet.save(out / "crane.png")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
