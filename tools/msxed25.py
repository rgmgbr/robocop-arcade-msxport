#!/usr/bin/env python3
"""Map 7's ED-209 with a missile pod (type $25, obj_25 $BA9C) for ED-209's engine (msx/ed209.asm, tools/msxed209.py),
at ED-209's 80 % (the user's rule of 2026-11-22: every ED-209 as map 1's).

The arcade (V: tools/enemy_frames.py, docs/dossiers/F12_map7.md 4): 8 body frames with the pod built in (palette 1),
ED-209's gun ($3AC0E, 3 frames at $BE06's place by body frame) and its smoke ($3BB9E, palette 4) drawn by draw_2c as
ED-209's. Map 7's palette 1 equals map 1's (tools/msxrobots.py checks it), so its colours are ED-209's.

The MSX:
- The bodies: drawn as obj_draw draws them, scaled about their anchor (tools/msxenemies.py scaled), each arcade
  colour matched by the user's rule (tools/look67.py match) to map 7's palette (tools/m27.py PALETTES[7]), never on
  entry 0 nor 15 (ED-209's flash). One facing (right) is stored: the left one is the same bytes mirrored while
  loading (a line read backwards, each byte's nibbles swapped: msx/ed25.asm e25_xlat), the arcade's flip.
- The gun and the smoke: map 1's ED-209 cells (the blob ED, tools/msxed209.py) shared, their stage 1 entries turned
  into map 7's while loading by a 16-entry table (docs/ROM_ROOM_PLAN.md B1: each ED entry to the map 7 entry that
  costs its pixels' map 7 colours least). The conflicts (a pixel the table gives another entry than its own match
  would) are counted.
- The cells' places in VRAM: tools/msxed209.py's packing (page 2 beside and under the cache and the scratch, and the
  free page's part), its box (body, gun and smoke at their places, both facings) and a stride.

Writes <out>/ed25.bin (the blob ED7: the right facing's 8 bodies, 4 bits a pixel, a line after another),
ed25.inc (E25_* equates), ed25_tab.inc (the cells, their sources and offsets, the remap table, the gun's, muzzle's,
tubes' and lob's places at 80 %), ed25.npz and ed25.png (the cells as loaded, both facings).
With --preview PNG [--snap MAME.png[,MAME2.png]]: the side by side preview (MAME's frame, the arcade's render, the MSX's at
80 % in both facings, map 1's ED-209 at 80 % for scale).

usage: msxed25.py <set .zip> <maincpu.bin> <mame dir (frame/, stagepal7/)> <ed209 conv dir> <out dir>
                  [--preview PNG] [--snap PNG]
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
from enemy_frames import frame_set  # noqa: E402
from levelmap import palette  # noqa: E402
from msxed209 import ED_SCALE, FREE, GUN_AT, GUNS, MUZZLE, SMOKE_DY, SMOKES, STRIDE, pack, sc  # noqa: E402
from msxenemies import picture, scaled  # noqa: E402
from msxlevel import STAGE1_PAL  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

TYPE = 0x25
PAL = 1
MAP = 7
TUBES = 0xBDB0          # v25_attack $BCF0: a $26's place from the gun's place by tube +$40 1-3 (dx mirrored, dy)
LOB = (-40, -34)        # v25_attack $BD74: the lob's place from the gun's place (dx mirrored, dy)
BANK = 8192


def opt(argv: list[str], name: str):
    if name in argv:
        i = argv.index(name)
        v = argv[i + 1]
        del argv[i:i + 2]
        return v
    return None


def crop_even(v: np.ndarray, ax: int, ay: int):
    """A picture cut to its opaque box (an even width, padded right), its anchor moved alike."""
    ys, xs = np.nonzero(v)
    v = v[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    if v.shape[1] & 1:
        v = np.hstack([v, np.zeros((v.shape[0], 1), v.dtype)])
    return v, int(ax - xs.min()), int(ay - ys.min())


def vpic(prog, cells, at, facing, pal, arc):
    """tools/msxed209.py's pic() before the colour match: the virtual pens at ED_SCALE, cropped, and the anchor."""
    img, ax, ay = picture(prog, at, facing, cells, pal)
    h0 = img.shape[0]
    img, sax, say = scaled(img, ax, ay, ED_SCALE, arc)
    ax, ay = int(ax * ED_SCALE), (say if ay == h0 - 1 else int(ay * ED_SCALE))
    return crop_even(img, ax, ay)


def cell_bytes(pix: np.ndarray) -> bytes:
    return ((pix[:, 0::2] << 4) | pix[:, 1::2]).astype(np.uint8).tobytes()


def ed_match(arc1: np.ndarray, raw1: bytes) -> np.ndarray:
    """tools/msxed209.py's colour match for stage 1 (its blob ED's entries), recomputed: the virtual pens' entries."""
    from msxed209 import LAB_W, LIGHT_TOL, LIGHT_W, MATCH_SHOWN, lab
    from msxgrade import DEFAULT, grade_pal
    msx = np.array([((raw1[2 * i] >> 4) & 7, raw1[2 * i + 1] & 7, raw1[2 * i] & 7) for i in range(16)])
    g = grade_pal(raw1, DEFAULT)
    shown = np.array([((g[2 * i] >> 4) & 7, g[2 * i + 1] & 7, g[2 * i] & 7) for i in range(16)]) * 255 // 7
    target = shown.astype(np.float64) if MATCH_SHOWN else msx * 255.0 / 7
    la, lt = lab(arc1[256:512].astype(np.float64)), lab(target)
    d = (((la[:, None, :] - lt[None]) ** 2) * LAB_W).sum(-1)
    d += LIGHT_W * np.maximum(0.0, np.abs(la[:, None, 0] - lt[None, :, 0]) - LIGHT_TOL) ** 2
    d[:, 0] = 1e9
    d[:, 15] = 1e9
    return d.argmin(1), shown.astype(np.uint8)


def main(argv: list[str]) -> int:
    argv = list(argv)
    preview = opt(argv, "--preview")
    snap = opt(argv, "--snap")
    if len(argv) != 6:
        print(__doc__.strip().splitlines()[-2].strip(), file=sys.stderr)
        return 2
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    mame, edd, out = Path(argv[3]), Path(argv[4]), Path(argv[5])
    W = lambda a: struct.unpack_from(">h", prog, a)[0]
    L = lambda a: struct.unpack_from(">I", prog, a)[0]
    arc1 = palette((mame / "frame" / "frame_pal.bin").read_bytes(), (mame / "frame" / "frame_palx.bin").read_bytes())
    arc7 = palette((mame / "stagepal7" / "frame_pal.bin").read_bytes(),
                   (mame / "stagepal7" / "frame_palx.bin").read_bytes())
    same_pal1 = bool((arc7[256 + 16 * PAL:256 + 16 * PAL + 16] == arc1[256 + 16 * PAL:256 + 16 * PAL + 16]).all())
    msx7 = look67.pal_text(m27.PALETTES[MAP])
    best7 = look67.match(arc7[256:512].astype(np.int64), msx7)
    raw1 = m27.to_bytes(m27.parse(STAGE1_PAL))
    best1, shown1 = ed_match(arc1, raw1)
    ed = np.load(edd / "ed209.npz")
    ed_anc = ed["anchors"]

    # every cell (body 1-8, gun 1-3, smoke 1-4): the right facing stored, the left one its mirror (the arcade's
    # left render compared); the smoke in map 7's palette 4
    fs = frame_set(prog, TYPE)
    assert len(fs) == 8, len(fs)
    srcs = [(at, PAL) for at in fs] + [(L(GUNS + 4 * k), PAL) for k in range(3)] + [(L(SMOKES + 4 * k), 4) for k in range(4)]
    bodies, lefts, mism = [], [], []
    for at, pal in srcs:
        v, ax, ay = vpic(prog, cells, at, False, pal, arc7)
        bodies.append((np.where(v > 0, best7[v], 0).astype(np.uint8), ax, ay, v))
        vl, axl, ayl = vpic(prog, cells, at, True, pal, arc7)
        pl = np.where(vl > 0, best7[vl], 0).astype(np.uint8)
        m = bodies[-1][0][:, ::-1]
        # the mirror's anchor: the one that best matches the arcade's left render (0 or 1 px off by the padding)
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
    # why the gun and the smoke are not map 1's cells remapped (docs/ROM_ROOM_PLAN.md B1): the table's conflicts
    ed_cells = [[ed[f"c{fi}_{k}"] for k in range(15)] for fi in range(2)]
    vpens = []          # their virtual pens (map 1's), to check the match and choose the remap
    for fi, facing in enumerate((False, True)):
        row = []
        for k in range(3):
            row.append(vpic(prog, cells, L(GUNS + 4 * k), facing, PAL, arc1)[0])
        for k in range(4):
            row.append(vpic(prog, cells, L(SMOKES + 4 * k), facing, 4, arc1)[0])
        vpens.append(row)
    same_ed = all(np.array_equal(np.where(vpens[fi][j] > 0, best1[vpens[fi][j]], 0), ed_cells[fi][8 + j])
                  for fi in range(2) for j in range(7))
    table = np.arange(16)
    allv = np.concatenate([v[v > 0] for row in vpens for v in row]).astype(int)
    alle = best1[allv]
    for e in range(1, 16):
        sel = allv[alle == e]
        if not len(sel):
            continue
        cnt = np.bincount(sel, minlength=256)
        used = np.nonzero(cnt)[0]
        c = look67.cost(arc7[256 + used].astype(np.int64), msx7[1:15]) * cnt[used][:, None]
        table[e] = 1 + int(c.sum(0).argmin())
    conflicts = int((table[alle] != best7[allv]).sum())
    gunv = np.concatenate([v[v > 0] for row in vpens for v in row[:3]]).astype(int)
    gun_conf = int((table[best1[gunv]] != best7[gunv]).sum())
    tc = look67.cost(arc7[256 + allv].astype(np.int64), msx7)
    worse = float((tc[np.arange(len(allv)), table[alle]] - tc[np.arange(len(allv)), best7[allv]]).mean())
    gsh = look67.pixel_shift(arc7[256 + allv][None], msx7[table[alle]][None], np.ones((1, len(allv)), bool))

    # the pictures by facing: (pix, ax, ay); body 1-8, gun 1-3, smoke 1-4 (ED's order)
    sets = [[(b[0], b[1], b[2]) for b in bodies], lefts]
    gun_at = [(sc(W(GUN_AT + 4 * f)), sc(W(GUN_AT + 4 * f + 2))) for f in range(8)]
    muzzle = [(sc(W(MUZZLE + 4 * k)), sc(W(MUZZLE + 4 * k + 2))) for k in range(3)]
    smoke_dy = [sc(W(SMOKE_DY + 2 * (f + 1))) for f in range(8)]
    tubes = [(sc(W(TUBES + 4 * k)), sc(W(TUBES + 4 * k + 2))) for k in range(3)]
    boxes = []
    for fi in range(2):
        x0 = y0 = 10 ** 6
        x1 = y1 = -10 ** 6
        for f in range(8):
            pix, ax, ay = sets[fi][f]
            x0, y0 = min(x0, -ax), min(y0, -ay)
            x1, y1 = max(x1, -ax + pix.shape[1]), max(y1, -ay + pix.shape[0])
            gx, gy = gun_at[f]
            gx = -gx if fi else gx
            for k in range(3):
                pix, ax, ay = sets[fi][8 + k]
                x0, y0 = min(x0, gx - ax), min(y0, gy - ay)
                x1, y1 = max(x1, gx - ax + pix.shape[1]), max(y1, gy - ay + pix.shape[0])
            for k in range(4):
                pix, ax, ay = sets[fi][11 + k]
                x0, y0 = min(x0, -ax), min(y0, smoke_dy[f] - ay)
                x1, y1 = max(x1, -ax + pix.shape[1]), max(y1, smoke_dy[f] - ay + pix.shape[0])
        x0, x1 = x0 - (x0 & 1), x1 + (x1 & 1)
        boxes.append((x0, y0, x1 - x0, y1 - y0))
    box_w = max(b[2] for b in boxes) + STRIDE
    top = min(b[1] for b in boxes)
    box_h = max(b[1] + b[3] for b in boxes) - top
    fits = 2 * box_w <= 256
    regions = [(2 * box_w, 512, 256 - 2 * box_w, box_h), (0, 512 + box_h, 256, 256 - box_h), FREE] if fits else []
    size = [(max(s[k][0].shape[1] for s in sets), max(s[k][0].shape[0] for s in sets)) for k in range(15)]
    places = pack(size, regions) if fits else None

    blob = b"".join(cell_bytes(b[0]) for b in bodies)
    offs = np.cumsum([0] + [len(cell_bytes(b[0])) for b in bodies[:14]])
    ed_set = ed_offsets(edd, 1)[0]
    banks = math.ceil(len(blob) / BANK)
    out.mkdir(parents=True, exist_ok=True)
    (out / "ed25.bin").write_bytes(blob)
    (out / "ed25.inc").write_text(
        "; generated by tools/msxed25.py: map 7's ED-209 with a missile pod ($25) for ED-209's engine\n"
        f"E25_SET:    equ {len(blob)}            ; the blob ED7: the right facing's 15 cells (the left: mirrored)\n"
        f"E25_BANKS:  equ {banks}\n"
        f"E25_BOX_W:  equ {box_w}             ; its box (body, gun and smoke) and a stride\n"
        f"E25_BOX_H:  equ {box_h}\n"
        f"E25_BOX_DY: equ {top}\n"
        f"E25_CELLS:  equ 15\n"
        + "".join(f"E25_BOX{fi}_DX: equ {b[0]}\nE25_BOX{fi}_W: equ {b[2]}\n" for fi, b in enumerate(boxes)))
    rows = ["; generated by tools/msxed25.py at ED_SCALE " + str(ED_SCALE) + " (ED-209's tables' layout, tools/msxed209.py)",
            "e25_tab:  ; per facing (right, left) and picture (body 1-8, gun 1-3, smoke 1-4): x, y (VRAM), w, h, dx, dy"]
    for s in sets:
        for k in range(15):
            pix, ax, ay = s[k]
            px, py = places[k] if places else (0, 0)
            rows.append(f"        dw {px},{py},{pix.shape[1]},{pix.shape[0]},{-int(ax)},{-int(ay)}")
    rows += ["e25_off:  ; by picture: its bytes' offset in ED7 (both facings: the left's lines read backwards, each",
             ";          byte's nibbles swapped while loading)",
             "        dw " + ",".join(str(int(v)) for v in offs)]
    rows += ["e25_gun_at:  ; by body frame 1-8: the gun's place from the anchor ($BE06 at 80 %: dx facing right, dy)"]
    rows += [f"        db {gx},{gy}" for gx, gy in gun_at]
    rows += ["e25_muzzle:  ; by gun frame 1-3: the muzzle from the gun's place ($BE26 at 80 %)"]
    rows += [f"        db {mx},{my}" for mx, my in muzzle]
    rows += ["e25_tubes:  ; by tube 1-3: a $26's place from the gun's place ($BDB0 at 80 %)"]
    rows += [f"        db {tx},{ty}" for tx, ty in tubes]
    rows += [f"E25_LOB_DX: equ {sc(LOB[0])}       ; the lob's place from the gun's place ($BD74 at 80 %)",
             f"E25_LOB_DY: equ {sc(LOB[1])}"]
    (out / "ed25_tab.inc").write_text("\n".join(rows) + "\n")
    np.savez_compressed(out / "ed25.npz", **{f"c{fi}_{k}": sets[fi][k][0] for fi in range(2) for k in range(15)},
                        places=np.array(places if places else []),
                        anchors=np.array([[(int(s[k][1]), int(s[k][2])) for k in range(15)] for s in sets]),
                        gun_at=np.array(gun_at), smoke_dy=np.array(smoke_dy), boxes=np.array(boxes), top=top,
                        box_w=box_w, box_h=box_h)
    sheet = np.zeros((256 + 4 + 234, 512 + 8), np.uint8)
    if places:
        for fi in range(2):
            for k in range(15):
                pix = sets[fi][k][0]
                px, py = places[k]
                yy = py - 512 if py < 1024 else 256 + 4 + py - 1024
                sheet[yy:yy + pix.shape[0], fi * 264 + px:fi * 264 + px + pix.shape[1]] = pix
    im = Image.fromarray(msx7.astype(np.uint8)[sheet])
    im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(out / "ed25.png")
    used = max([p[1] + size[k][1] - 1024 for k, p in enumerate(places) if p[1] >= 1024] or [0]) if places else -1
    print(f"ED7: {len(blob)} bytes, {banks} banks (one facing's 15 cells; map 1's blob ED holds two in {2 * ed_set}); "
          f"box {box_w} x {box_h} (top {top}) {boxes}, page 2 fits: {fits}, free page to line {used}")
    print(f"map 7's palette 1 = map 1's: {same_pal1}; ED's cells recomputed = blob ED's: {same_ed}; remap "
          f"{list(map(int, table))}, conflicts {conflicts} of {len(allv)} px (the gun's {gun_conf} of {len(gunv)}; "
          f"mean extra cost {worse:.1f}): own cells instead; mirror mismatches by cell {mism}")
    print(f"map 1's gun and smoke remapped would shift: {gsh['text']}")
    sh = look67.pixel_shift(arc7[256 + np.concatenate([b[3][b[3] > 0] for b in bodies[:8]]).astype(int)][None],
                            msx7[np.concatenate([b[0][b[0] > 0] for b in bodies[:8]]).astype(int)][None],
                            np.ones((1, sum(int((b[3] > 0).sum()) for b in bodies[:8])), bool))
    print(f"bodies' colour shift: {sh['text']}")
    if preview:
        make_preview(Path(preview), prog, cells, arc7, msx7, best7, bodies, lefts, sets, gun_at, snap, edd, shown1)
    return 0


def ed_offsets(edd: Path, fi: int):
    """ED's ed_off row for facing fi (tools/msxed209.py's ed209_tab.inc)."""
    lines = (edd / "ed209_tab.inc").read_text().splitlines()
    i = next(n for n, t in enumerate(lines) if t.startswith("ed_off:"))
    return [int(v) for v in lines[i + 1 + fi].split("dw", 1)[1].split(",")]


def compose(parts):
    """(pix, ax, ay, dx, dy) pictures placed with their anchors at (dx, dy): the union, its anchor."""
    x0 = min(dx - ax for p, ax, ay, dx, dy in parts)
    y0 = min(dy - ay for p, ax, ay, dx, dy in parts)
    x1 = max(dx - ax + p.shape[1] for p, ax, ay, dx, dy in parts)
    y1 = max(dy - ay + p.shape[0] for p, ax, ay, dx, dy in parts)
    o = np.zeros((y1 - y0, x1 - x0), np.uint8)
    for p, ax, ay, dx, dy in parts:
        x, y = dx - ax - x0, dy - ay - y0
        m = p > 0
        o[y:y + p.shape[0], x:x + p.shape[1]][m] = p[m]
    return o, -x0, -y0


def make_preview(path, prog, cells, arc7, msx7, best7, bodies, lefts, sets, gun_at, snap, edd, shown1):
    W = lambda a: struct.unpack_from(">h", prog, a)[0]
    L = lambda a: struct.unpack_from(">I", prog, a)[0]
    rows = []
    if snap:
        rows.append([(f"MAME {Path(p).name}", Image.open(p).convert("RGB")) for p in snap.split(",") if Path(p).exists()])
    arc_row, msx_row, left_row = [], [], []
    for f, at in enumerate(frame_set(prog, TYPE)):
        img, ax, ay = picture(prog, at, False, cells, PAL)
        g, gax, gay = picture(prog, L(GUNS), False, cells, PAL)
        u, _, _ = compose([(img, ax, ay, 0, 0), (g, gax, gay, W(GUN_AT + 4 * f), W(GUN_AT + 4 * f + 2))])
        arc_row.append((f"arcade f{f + 1}", look67.arc_rgb(u, arc7)))
        for fi, row in ((0, msx_row), (1, left_row)):
            pix, bax, bay = sets[fi][f]
            gp, gx_, gy_ = sets[fi][8]
            gx, gy = gun_at[f]
            u, _, _ = compose([(pix, bax, bay, 0, 0), (gp, gx_, gy_, -gx if fi else gx, gy)])
            row.append((f"MSX 80 % f{f + 1}" + (" left (mirrored)" if fi else ""), look67.rgb(u, msx7)))
    rows += [arc_row, msx_row, left_row]
    # map 1's ED-209 at 80 % (its blob's cells in stage 1's colours as shown) beside $25 at 80 %, the same zoom
    e1 = np.load(edd / "ed209.npz")
    anc = e1["anchors"]
    ega = e1["gun_at"]
    u1, _, _ = compose([(e1["c0_0"], *anc[0][0], 0, 0), (e1["c0_8"], *anc[0][8], int(ega[0][0]), int(ega[0][1]))])
    pix, bax, bay = sets[0][0]
    gp, gx_, gy_ = sets[0][8]
    u7, _, _ = compose([(pix, bax, bay, 0, 0), (gp, gx_, gy_, gun_at[0][0], gun_at[0][1])])
    rows.append([("map 1 ED-209 80 %", look67.rgb(u1, shown1)), ("map 7 $25 80 %", look67.rgb(u7, msx7))])
    look67.sheet(rows, zoom=2, title="$25 (ED-209 with a missile pod), map 7: MAME, arcade 100 %, MSX 80 % "
                 "(right; left mirrored at load), map 1's ED-209 for scale").save(path)
    print(f"preview: {path}")


if __name__ == "__main__":
    sys.exit(main(sys.argv))
