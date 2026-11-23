#!/usr/bin/env python3
"""Map 5's boss $2D (obj_2a $BFD2; docs/dossiers/F10_map5.md 5) for the MSX: its 8 bodies at ED-209's 80 % (the user's
rule of 2026-11-22: every ED-209 as map 1's), in map 5's palette (tools/m27.py PALETTES[5]).

The arcade (V: tools/enemy_frames.py frame_set): 8 body frames, palette 1 (map 5's dark green), no separate gun (the
type-8 shot leaves from obj_muzzle's records, the type-7 lob from $BE06's places: tools/boss5sim.py).

The MSX:
- Each body drawn as obj_draw draws it, scaled about its anchor (tools/msxenemies.py scaled, as tools/msxed25.py), each
  arcade colour matched by the user's rule (tools/look67.py match: CIELAB, hue weighted, lightness guarded) to map 5's
  palette with GREEN, never on entry 0 nor 15.
- GREEN: map 5's 16 colours have no green but the shared light 141, so its greens (52 % of its pixels) would take the
  olive 221 (a hue swap of about 50 degrees, mean dE 16.4). Map 5's own entry 10 (015, the deep blue: about 0.1 % of
  the arena's view in walk1's snapshots) turns into the dark green 021 at the boss point (msx/boss5.asm): mean dE 8.1,
  the hue kept. A look question for the user (the preview shows both).
- One facing (right) is stored: the left one is the same bytes mirrored while loading (a line read backwards, each
  byte's nibbles swapped), the arcade's flip; each mirror's anchor is the one that best matches the arcade's own left
  render (the mismatches are printed).

Writes <out>/boss5.bin (the blob BS5: the right facing's 8 bodies cut in strips of STRIP lines, 4 bits a pixel, a line
after another; F10d3), boss5.inc (B5_* equates), boss5_tab.inc (msx/far26.asm includes it through tools/mkrom.py: the
strips, their VRAM homes HOMES5 and places from the feet, the boxes), boss5_cells.inc (per facing and frame: w, h, dx,
dy from the feet; the shot's and the lob's places at 80 %), boss5.npz and boss5.png (the cells, both facings).
With --preview PNG [--snap MAME.png[,...]]: MAME's frames, the arcade's render, the MSX's at 80 % in both facings, and
map 1's ED-209 at 80 % for scale.

usage: msxboss5.py <set .zip> <maincpu.bin> <mame dir (frame/, stagepal5/)> <out dir> [--preview PNG] [--snap PNG]
"""
from __future__ import annotations

import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import look67  # noqa: E402
import m27  # noqa: E402
from boss5sim import GUN_AT, LOB, SHOT8  # noqa: E402
from enemy_frames import frame_set  # noqa: E402
from levelmap import palette  # noqa: E402
from msxed209 import ED_SCALE, GUNS, sc  # noqa: E402
from msxed25 import cell_bytes, compose, ed_match, opt, vpic  # noqa: E402
from msxenemies import picture  # noqa: E402
from msxlevel import STAGE1_PAL  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

TYPE = 0x2D
PAL = 1
MAP = 5
BANK = 8192
GREEN = (10, "021")     # (entry, RGB) written at the boss point


STRIP = 8
# (F10d3) the strips' VRAM homes from the boss set-up on (msx/boss5.asm): shelves of STRIP lines (page x, VRAM line,
# width). Page 2's lines 576-669 hold the band (x B5_BAND_X-255, the view's lines 130-223) and, left of it, x 0-43;
# its lines 670-765; pages 0 and 1's lines 0-31 and 246-253, which the display (R#23 34: the play field's lines 34-233,
# the HUD's 234-245) never shows
HOMES5 = ([(0, 576 + STRIP * i, 44) for i in range(11)] + [(0, 670 + STRIP * i, 256) for i in range(12)]
          + [(0, 256 * p + l, 256) for p in (0, 1) for l in (0, 8, 16, 24, 246)])


def cut_strips(bodies, sets):
    """Each body (right facing) cut in strips of STRIP lines, each its pixels' even x range; packed into HOMES5 (the
    widest first); their bytes (right facing, a line after another) never across an 8 KB bank's end."""
    pieces = []
    for k, (pix, _, _, _) in enumerate(bodies):
        H, W = pix.shape
        for b0 in range(0, H, STRIP):
            q = pix[b0:b0 + STRIP]
            c = np.nonzero(q.any(0))[0]
            if len(c):
                x0, x1 = int(c[0]) & ~1, (int(c[-1]) + 2) & ~1
                pieces.append((k, b0, x0, x1, q.shape[0]))
    fill = [0] * len(HOMES5)
    place = {}
    for i in sorted(range(len(pieces)), key=lambda i: -(pieces[i][3] - pieces[i][2])):
        w = pieces[i][3] - pieces[i][2]
        for j, (hx, hl, hw) in enumerate(HOMES5):
            if fill[j] + w <= hw:
                place[i] = (hx + fill[j], hl)
                fill[j] += w
                break
        else:
            raise SystemExit(f"msxboss5: no VRAM home for strip {pieces[i]}")
    strips, blob = [], bytearray()
    for i, (k, b0, x0, x1, h) in enumerate(pieces):
        pix, W = bodies[k][0], bodies[k][0].shape[1]
        dxr, dyr = -int(sets[0][k][1]), -int(sets[0][k][2])
        dxl, dyl = -int(sets[1][k][1]), -int(sets[1][k][2])
        data = cell_bytes(pix[b0:b0 + h, x0:x1])
        if len(blob) // BANK != (len(blob) + len(data) - 1) // BANK:
            blob += bytes(BANK - len(blob) % BANK)
        assert dyr == dyl, (k, dyr, dyl)
        strips.append((k, place[i][0], place[i][1], x1 - x0, h, dxr + x0, dxl + W - x1, dyr + b0, len(blob)))
        blob += data
    return strips, bytes(blob)


def main(argv: list[str]) -> int:
    argv = list(argv)
    preview = opt(argv, "--preview")
    snap = opt(argv, "--snap")
    if len(argv) != 5:
        print(__doc__.strip().splitlines()[-1].strip(), file=sys.stderr)
        return 2
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    mame, out = Path(argv[3]), Path(argv[4])
    arc5 = palette((mame / "stagepal5" / "frame_pal.bin").read_bytes(),
                   (mame / "stagepal5" / "frame_palx.bin").read_bytes())
    pal = m27.PALETTES[MAP].split()
    msx5a = look67.pal_text(" ".join(pal))
    pal[GREEN[0]] = GREEN[1]
    msx5 = look67.pal_text(" ".join(pal))
    best5a = look67.match(arc5[256:512].astype(np.int64), msx5a)
    best5 = look67.match(arc5[256:512].astype(np.int64), msx5)
    fs = frame_set(prog, TYPE)
    assert len(fs) == 8, len(fs)
    bodies, lefts, mism = [], [], []
    for at in fs:
        v, ax, ay = vpic(prog, cells, at, False, PAL, arc5)
        pix = np.where(v > 0, best5[v], 0).astype(np.uint8)
        bodies.append((pix, ax, ay, v))
        vl, axl, ayl = vpic(prog, cells, at, True, PAL, arc5)
        pl = np.where(vl > 0, best5[vl], 0).astype(np.uint8)
        m = pix[:, ::-1]
        best = None
        for s_ in (-1, 0, 1):
            canvas = np.zeros((max(m.shape[0], pl.shape[0]) + 4, max(m.shape[1], pl.shape[1]) + 4), np.uint8)
            c2 = canvas.copy()
            canvas[0:m.shape[0], 2 + s_:2 + s_ + m.shape[1]] = m
            c2[0:pl.shape[0], 2:2 + pl.shape[1]] = pl
            bad = int(((canvas > 0) != (c2 > 0)).sum() + ((canvas != c2) & (canvas > 0) & (c2 > 0)).sum())
            if best is None or bad < best[0]:
                best = (bad, -axl + s_, -ayl)
        lefts.append((m, -best[1], -best[2]))
        mism.append(best[0])
    sets = [[(b[0], b[1], b[2]) for b in bodies], lefts]
    boxes = []
    for fi in range(2):
        x0 = min(-ax for _, ax, _ in sets[fi])
        y0 = min(-ay for _, _, ay in sets[fi])
        x1 = max(-ax + p.shape[1] for p, ax, _ in sets[fi])
        y1 = max(-ay + p.shape[0] for p, _, ay in sets[fi])
        x0, x1 = x0 - (x0 & 1), x1 + (x1 & 1)
        boxes.append((x0, y0, x1 - x0, y1 - y0))
    strips, blob = cut_strips(bodies, sets)
    offs = np.cumsum([0] + [len(cell_bytes(b[0])) for b in bodies[:7]])
    banks = math.ceil(len(blob) / BANK)
    cw, ch = max(b[0].shape[1] for b in bodies), max(b[0].shape[0] for b in bodies)
    out.mkdir(parents=True, exist_ok=True)
    (out / "boss5.bin").write_bytes(blob)
    (out / "boss5.inc").write_text(
        "; generated by tools/msxboss5.py: map 5's boss $2D at ED-209's 80 % (the blob BS5)\n"
        f"B5_SET:     equ {len(blob)}            ; the right facing's 8 bodies (the left: mirrored while loading)\n"
        f"B5_BANKS:   equ {banks}\n"
        f"B5_CELL_W:  equ {cw}              ; the widest and tallest body\n"
        f"B5_CELL_H:  equ {ch}\n"
        f"B5_GREEN_E: equ {GREEN[0]}             ; map 5's entry turned dark green at the boss point (R#16, then\n"
        f"B5_GREEN_RB: equ {int(GREEN[1][0]) * 16 + int(GREEN[1][2])}            ; 0RRR0BBB and 00000GGG)\n"
        f"B5_GREEN_G: equ {int(GREEN[1][1])}\n"
        + "".join(f"B5_BOX{fi}_DX: equ {b[0]}\nB5_BOX{fi}_DY: equ {b[1]}\nB5_BOX{fi}_W:  equ {b[2]}\n"
                  f"B5_BOX{fi}_H:  equ {b[3]}\n" for fi, b in enumerate(boxes)))
    rows = [f"; generated by tools/msxboss5.py at ED_SCALE {ED_SCALE}",
            "b5_tab:  ; per facing (right, left) and body 1-8: w, h, dx, dy (its top left from the feet)"]
    for s in sets:
        rows += [f"        db {p.shape[1]},{p.shape[0]},{-int(ax)},{-int(ay)}" for p, ax, ay in s]
    rows += ["b5_off:  ; by body: its bytes' offset in BS5", "        dw " + ",".join(str(int(v)) for v in offs)]
    rows += ["b5_shot:  ; by body 1-8: the type-8 shot's place from the feet ($6F92 at 80 %; dx facing right, dy)"]
    rows += [f"        db {sc(dx)},{sc(dy)}" for dx, dy in SHOT8]
    rows += ["b5_lob:  ; by body 1-8: the type-7 lob's place from the feet ($BE06 - (40, 34) at 80 %)"]
    rows += [f"        db {sc(gx + LOB[0])},{sc(gy + LOB[1])}" for gx, gy in GUN_AT]
    (out / "boss5_cells.inc").write_text("\n".join(rows) + "\n")
    srows = ["; generated by tools/msxboss5.py: $2D's bodies in strips of up to STRIP lines (F10d3), their VRAM homes",
             f"B5_NSTR:   equ {len(strips)}", "B5_SL:     equ 10",
             f"B5_BXR:    equ {boxes[0][0]}", f"B5_BXL:    equ {boxes[1][0]}", f"B5_BOX_DY: equ {boxes[0][1]}",
             f"B5_BOX_W:  equ {boxes[0][2]}", f"B5_BOX_H:  equ {boxes[0][3]}",
             "b5_sb:   ; by body 1-8: its first strip, its strips"]
    first = 0
    for k in range(8):
        n = sum(1 for st in strips if st[0] == k)
        srows.append(f"        db {first},{n}")
        first += n
    srows.append("b5_st:   ; a strip (B5_SL bytes): home x, home line (word, 0-1023), w, h, dx right, dx left, dy (from "
                 "the feet), its bytes' offset in BS5 (word)")
    for k, hx, hl, w, h, dxr, dxl, dy, off in strips:
        srows.append(f"        db {hx}\n        dw {hl}\n        db {w},{h},{dxr},{dxl},{dy}\n        dw {off}")
    assert boxes[0][1:] == boxes[1][1:], boxes
    (out / "boss5_tab.inc").write_text("\n".join(srows) + "\n")
    print(f"BS5 strips: {len(strips)}, {len(blob)} bytes with the bank pads; homes {HOMES5}")
    np.savez_compressed(out / "boss5.npz", **{f"c{fi}_{k}": sets[fi][k][0] for fi in range(2) for k in range(8)},
                        anchors=np.array([[(int(s[k][1]), int(s[k][2])) for k in range(8)] for s in sets]),
                        boxes=np.array(boxes))
    sheet = np.zeros((ch * 2 + 4, cw * 8 + 28), np.uint8)
    for fi in range(2):
        for k in range(8):
            p = sets[fi][k][0]
            sheet[fi * (ch + 4):fi * (ch + 4) + p.shape[0], k * (cw + 4):k * (cw + 4) + p.shape[1]] = p
    im = Image.fromarray(msx5.astype(np.uint8)[sheet])
    im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(out / "boss5.png")
    used = sorted({int(e) for b in bodies for e in np.unique(b[0][b[0] > 0])})
    arcp = np.concatenate([b[3][b[3] > 0] for b in bodies]).astype(int)
    msxp = np.concatenate([b[0][b[0] > 0] for b in bodies]).astype(int)
    sh = look67.pixel_shift(arc5[256 + arcp][None], msx5[msxp][None], np.ones((1, len(arcp)), bool))
    print(f"BS5: {len(blob)} bytes, {banks} banks (8 bodies, one facing); cells up to {cw} x {ch}; boxes {boxes}; "
          f"mirror mismatches by body {mism}")
    print(f"entries used {used}; arcade palette 1 -> map 5 entries {[int(best5[16 * PAL + i]) for i in range(16)]}")
    print(f"bodies' colour shift (entry {GREEN[0]} = {GREEN[1]}): {sh['text']}")
    msxa = np.concatenate([np.where(b[3] > 0, best5a[b[3]], 0)[b[3] > 0] for b in bodies]).astype(int)
    sha = look67.pixel_shift(arc5[256 + arcp][None], msx5a[msxa][None], np.ones((1, len(arcp)), bool))
    print(f"bodies' colour shift in map 5's palette as it is: {sha['text']}")
    if preview:
        make_preview(Path(preview), prog, cells, arc5, msx5, sets, snap, mame,
                     [(np.where(b[3] > 0, best5a[b[3]], 0).astype(np.uint8)) for b in bodies], msx5a)
    return 0


def make_preview(path, prog, cells, arc5, msx5, sets, snap, mame, as_is, msx5a):
    rows = []
    if snap:
        rows.append([(f"MAME {Path(p).name}", Image.open(p).convert("RGB")) for p in snap.split(",") if Path(p).exists()])
    arc_row, msx_row, left_row = [], [], []
    for f, at in enumerate(frame_set(prog, TYPE)):
        img, ax, ay = picture(prog, at, False, cells, PAL)
        arc_row.append((f"arcade f{f + 1}", look67.arc_rgb(img, arc5)))
        for fi, row in ((0, msx_row), (1, left_row)):
            pix = sets[fi][f][0]
            row.append((f"MSX 80 % f{f + 1}" + (" left (mirrored)" if fi else ""), look67.rgb(pix, msx5)))
    rows += [arc_row, msx_row, left_row,
             [(f"map 5's palette as it is f{f + 1}", look67.rgb(p, msx5a)) for f, p in enumerate(as_is)]]
    # map 1's ED-209 at 80 % (body 1 and gun 1 in stage 1's colours as shown) beside $2D's body 1 at 80 %
    W = lambda a: struct.unpack_from(">h", prog, a)[0]
    L = lambda a: struct.unpack_from(">I", prog, a)[0]
    arc1 = palette((mame / "frame" / "frame_pal.bin").read_bytes(), (mame / "frame" / "frame_palx.bin").read_bytes())
    best1, shown1 = ed_match(arc1, m27.to_bytes(m27.parse(STAGE1_PAL)))
    vb, bax, bay = vpic(prog, cells, frame_set(prog, 0x2C)[0], False, PAL, arc1)
    vg, gax, gay = vpic(prog, cells, L(GUNS), False, PAL, arc1)
    u1, _, _ = compose([(np.where(vb > 0, best1[vb], 0), bax, bay, 0, 0),
                        (np.where(vg > 0, best1[vg], 0), gax, gay, sc(W(0xBE06)), sc(W(0xBE08)))])
    rows.append([("map 1 ED-209 80 %", look67.rgb(u1.astype(np.uint8), shown1)),
                 ("map 5 $2D 80 %", look67.rgb(sets[0][0][0], msx5))])
    look67.sheet(rows, zoom=2, title=f"$2D, map 5's boss: MAME, arcade 100 %, MSX 80 % with entry {GREEN[0]} = {GREEN[1]} "
                 "(right; left mirrored at load), in map 5's palette as it is (olive), map 1's ED-209 for scale").save(path)
    print(f"preview: {path}")


if __name__ == "__main__":
    sys.exit(main(sys.argv))
