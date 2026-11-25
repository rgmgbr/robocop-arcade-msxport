#!/usr/bin/env python3
"""BM3: the dome robots' bomb ($1C's type-4 projectile, maps 5-7) for the MSX, as the look (C) the main thread chose
(build/archive/m2/f10/bm2.md): the ball in flight as two hardware sprites with OR (CC = 1 on the second), the burst
drawn by the VDP at 2/3, as the crates' explosion is (msx/boom.asm, tools/msxboom.py).

The arcade's bomb (V: REA, bomb_poses $16CF2; tools/bomb1_preview.py reads it the same way): poses 0-1 the flight
(an 8 x 8 ball in a 16 x 16 cell, palette 4), poses 2-7 the burst (palette 4, up to 41 x 46), never mirrored.
- The ball: tools/msxsprites.py's Converter (msxenemies.base_converter, maps 2-7's entries only) lays each pose out
  in 16 x 16 boxes; the pose keeps its OR pair (A, then B with CC) whatever the gain, as BOMB1's preview row
  "SPRITES, 2 layers where it helps" shows it (both flight poses keep theirs there).
- The burst: msxenemies.scaled at 2/3 about the bomb's place (the crates' explosion's rule), then each pen to its
  entry by tools/msxrobot.py's colours (the robots' flame's map: CIELAB with the hue weighted and the lightness
  guard, ALLOWED entries only), as 4-bpp rows for LMMM with TIMP (entry 0 transparent).
Both in the map's palette (its .pal; maps 5-7 give the same bytes, as tools/msxrobot.py's pictures do).

Outputs in <out dir>:
- bomb<N>.bin, the blob BMB (one bank, mapped at 8000h when read):
    0     the ball's patterns: pose 0 layer A, pose 0 layer B, pose 1 A, pose 1 B (32 bytes each, the VDP's
          16 x 16 order: the left 8 columns' 16 rows, then the right 8);
    128   their colour rows (16 bytes each, the same order; layer B's with CC, bit 6);
    192   the burst's table, poses 2-7: x in the strip, width, height, anchor x, anchor y (5 bytes each);
    256   the burst's strip: BB_SW x BB_SH pixels, 4 bpp (BB_SW / 2 bytes a row), the six pictures side by side at
          their x (even), top-aligned, entry 0 around them;
- bomb<N>.inc: the offsets and the shapes as equates (mkrom puts the blobs' .inc files into rom.inc), BB_PY0 and
  BB_PYN the ball's rows with pixels in its box; bomb<N>_col.inc its colour rows as db lines (msx/bud_far.asm);
- bomb<N>.npz: for the checks (tools/checkframe.py): b<p> the ball pose p's look as the VDP shows it (16 x 16
  entries, the OR applied) and bd<p> its box's offset (dx, dy) from the bomb's place; p<k> burst pose k's entries
  and pa<k> its anchor (ax, ay);
- bomb<N>.png: the arcade's eight poses beside the MSX's (x 3).

usage: msxbomb.py <set .zip> <maincpu.bin> <frame_pal.bin> <frame_palx.bin> <map's .pal> <out dir> <map 5-7>
(numpy, Pillow; ~/.venvs/msxports/bin/python -I)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import m27  # noqa: E402
import msxenemies as me  # noqa: E402
import msxrobot as mr  # noqa: E402
import obj_frames as of  # noqa: E402
from bomb1_preview import bomb_pieces, crop, score  # noqa: E402
from levelmap import palette  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

NPOSE = 8
BANK = 8192
SPAT, SCOL, BTAB, STRIP = 0, 128, 192, 256
CC = 0x40
ZOOM = 3


def pattern(bits: np.ndarray) -> bytes:
    """A 16 x 16 box's bits in the VDP's order."""
    out = bytearray()
    for half in (0, 8):
        for r in range(16):
            v = 0
            for i in range(8):
                v = (v << 1) | int(bits[r, half + i])
            out.append(v)
    return bytes(out)


def shown(A, B, cA, cB) -> np.ndarray:
    """What sprite mode 2 shows of the pair (A, then B with CC on the same lines): A's colour, B's, A | B's."""
    look = np.zeros((16, 16), np.uint8)
    for k in range(16):
        for i in range(16):
            a = int(cA[k]) if A[k, i] else 0
            b = int(cB[k]) if B[k, i] else 0
            look[k, i] = a | b
    return look


def main(argv: list[str]) -> int:
    if len(argv) != 8:
        print(__doc__.strip().splitlines()[-2].strip(), file=sys.stderr)
        return 2
    mapn = int(argv[7])
    if mapn not in (5, 6, 7):
        print("map 5, 6 or 7", file=sys.stderr)
        return 2
    m27.guard_out(argv[6])
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    arc = palette(Path(argv[3]).read_bytes(), Path(argv[4]).read_bytes()).reshape(-1, 3).astype(np.int32)
    raw = Path(argv[5]).read_bytes()
    m27.check_core(raw, argv[5])
    out = Path(argv[6])
    conv, info = me.base_converter(arc, raw, True, argv[5])
    conv.cap = 99
    la, lt, shownrgb = info["la"], info["lt"], info["shown"]
    best = mr.colours(arc, raw)
    pcs = bomb_pieces(prog)
    blob = bytearray(BANK)
    npz, report, arcs, msxs = {}, [], [], []
    pics = []
    for k in range(NPOSE):
        pens, pals, left, top = of.render(pcs[k], cells)
        assert set(np.unique(pals[pens > 0]).tolist()) == {4}, f"pose {k}: palettes"
        v = np.where(pens > 0, pals.astype(np.int32) * 16 + pens, 0).astype(np.uint8)
        v, ax, ay = crop(v, -left, -top)
        arcs.append((v, ax, ay))
        if k < 2:                                       # the ball: one band, one box, its OR pair
            lay = conv.layout(v, v.shape[0])
            boxes = [(y0, b) for y0, bs in lay for b in bs]
            assert len(boxes) == 1, f"pose {k}: {len(boxes)} boxes"
            y0, b = boxes[0]
            A, B = b["A"].astype(bool), b["B"].astype(bool)
            cA, cB = b["cA"], b["cB"]
            look = shown(A, B, cA, cB)
            assert np.array_equal(look, b["look"]), f"pose {k}: the pair's look is not the converter's"
            blob[SPAT + 64 * k:SPAT + 64 * k + 32] = pattern(A)
            blob[SPAT + 64 * k + 32:SPAT + 64 * k + 64] = pattern(B)
            blob[SCOL + 32 * k:SCOL + 32 * k + 16] = bytes(int(c) & 15 for c in cA)
            blob[SCOL + 32 * k + 16:SCOL + 32 * k + 32] = bytes((int(c) & 15) | CC for c in cB)
            dx, dy = b["x"] - ax, y0 - ay
            npz[f"b{k}"], npz[f"bd{k}"] = look, np.array([dx, dy])
            full = np.zeros(v.shape, np.uint8)          # the look over the arcade's box, for the score
            for r in range(16):
                for i in range(16):
                    yy, xx = y0 + r, b["x"] + i
                    if 0 <= yy < v.shape[0] and 0 <= xx < v.shape[1]:
                        full[yy, xx] = look[r, i]
            dE, dl, empty = score(full, v, la, lt)
            report.append(f"flight {k + 1}: 2 sprites (B {'kept' if b['has_b'] else 'empty'}), box at ({dx}, {dy}), "
                          f"dE {dE}, {dl} % off in lightness, {empty} % empty")
            msxs.append((full, ax, ay))
        else:                                           # the burst at 2/3
            v2, ax2, ay2 = me.scaled(v, ax, ay, 2 / 3, arc)
            v2, ax2, ay2 = crop(v2, ax2, ay2)
            ent = np.where(v2 > 0, best[v2.astype(np.int32)], 0).astype(np.uint8)
            dE, dl, empty = score(ent, v2, la, lt)
            report.append(f"burst {k - 1}: {ent.shape[1]} x {ent.shape[0]}, anchor ({ax2}, {ay2}), dE {dE}, {dl} % off "
                          f"in lightness, entries {sorted(set(ent[ent > 0].tolist()))}")
            pics.append((ent, ax2, ay2))
            npz[f"p{k}"], npz[f"pa{k}"] = ent, np.array([ax2, ay2])
            msxs.append((ent, ax2, ay2))
    # the strip: the six pictures side by side at even x, top-aligned
    xs, x = [], 0
    for ent, _ax, _ay in pics:
        xs.append(x)
        x += ent.shape[1] + ent.shape[1] % 2
    sw, sh = x, max(e.shape[0] for e, _a, _b in pics)
    assert sw <= 128 and sw % 2 == 0, f"strip {sw} wide"
    strip = np.zeros((sh, sw), np.uint8)
    for j, ((ent, ax2, ay2), sx) in enumerate(zip(pics, xs)):
        strip[:ent.shape[0], sx:sx + ent.shape[1]] = ent
        i = BTAB + 5 * j
        assert max(ent.shape) < 256 and 0 <= ax2 < 256 and 0 <= ay2 < 256
        blob[i:i + 5] = bytes([sx, ent.shape[1], ent.shape[0], ax2, ay2])
    data = ((strip[:, 0::2] << 4) | strip[:, 1::2]).astype(np.uint8).tobytes()
    assert STRIP + len(data) <= BANK
    blob[STRIP:STRIP + len(data)] = data
    npz["strip"] = strip
    lines = [f"; generated by tools/msxbomb.py: map {mapn}'s dome robots' bomb (BM3, the look C): the blob BMB's offsets",
             "; (its bank mapped at 8000h): the ball's patterns and colour rows (pose 0 A, B, pose 1 A, B), the burst's",
             "; table (poses 2-7: strip x, width, height, anchor x, anchor y) and its strip (4 bpp); the patterns at 0",
             f"BB_SCOL:   equ {SCOL}", f"BB_BTAB:   equ {BTAB}", f"BB_STRIP:  equ {STRIP}",
             f"BB_SW:     equ {sw}", f"BB_SH:     equ {sh}",
             f"BB_DX0:    equ {int(npz['bd0'][0])}", f"BB_DY0:    equ {int(npz['bd0'][1])}",
             f"BB_DX1:    equ {int(npz['bd1'][0])}", f"BB_DY1:    equ {int(npz['bd1'][1])}"]
    assert npz["bd0"].tolist() == npz["bd1"].tolist(), "the ball's two poses' boxes differ"
    rows = np.nonzero((npz["b0"] > 0).any(1) | (npz["b1"] > 0).any(1))[0]
    lines += [f"BB_PY0:    equ {int(rows.min())}", f"BB_PYN:    equ {int(rows.max() - rows.min() + 1)}"]
    # (BM3b) the burst's table again as equates, for msx/far27.asm's copy (bu_tab: the drawer reads no bank at 8000h)
    for j in range(6):
        sx, w, h, ax, ay = blob[BTAB + 5 * j:BTAB + 5 * j + 5]
        lines += [f"BB_X{j + 2}:     equ {sx}", f"BB_W{j + 2}:     equ {w}", f"BB_H{j + 2}:     equ {h}",
                  f"BB_AX{j + 2}:    equ {ax}", f"BB_AY{j + 2}:    equ {ay}"]
    col = ["; generated by tools/msxbomb.py: the ball's colour rows (pose 0 A, B with CC, pose 1 A, B; msx/bud_far.asm bb_col)"]
    for q in range(4):
        col.append("        db " + ",".join(f"{v:03X}h" for v in blob[SCOL + 16 * q:SCOL + 16 * q + 16]))
    (out / f"bomb{mapn}_col.inc").parent.mkdir(parents=True, exist_ok=True)
    (out / f"bomb{mapn}_col.inc").write_text("\n".join(col) + "\n")
    out.mkdir(parents=True, exist_ok=True)
    (out / f"bomb{mapn}.bin").write_bytes(bytes(blob))
    (out / f"bomb{mapn}.inc").write_text("\n".join(lines) + "\n")
    np.savez_compressed(out / f"bomb{mapn}.npz", **npz)
    # the picture: the arcade's poses over the MSX's, x 3, each in a 50 x 52 cell around its anchor
    CW, CH, AX, AY = 50, 52, 25, 26
    img = np.zeros((2 * CH * ZOOM + 6, NPOSE * CW * ZOOM, 3), np.uint8)
    for k in range(NPOSE):
        for row, (pic, ax, ay), rgb in ((0, arcs[k], lambda p: arc[256 + p.astype(np.int32)]),
                                        (1, msxs[k], lambda p: shownrgb[p.astype(np.int32)])):
            cell = np.zeros((CH, CW, 3), np.uint8)
            h, w = pic.shape
            col = rgb(pic)
            for yy in range(h):
                for xx in range(w):
                    if pic[yy, xx]:
                        cy, cx = AY - ay + yy, AX - ax + xx
                        if 0 <= cy < CH and 0 <= cx < CW:
                            cell[cy, cx] = col[yy, xx]
            big = cell.repeat(ZOOM, 0).repeat(ZOOM, 1)
            y0 = row * (CH * ZOOM + 6)
            img[y0:y0 + CH * ZOOM, k * CW * ZOOM:(k + 1) * CW * ZOOM] = big
    Image.fromarray(img).save(out / f"bomb{mapn}.png")
    for r in report:
        print(r)
    print(f"{out / f'bomb{mapn}.bin'}: the blob BMB, strip {sw} x {sh} ({len(data)} bytes), table at {BTAB}; "
          f"bomb{mapn}.inc, .npz, .png")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
