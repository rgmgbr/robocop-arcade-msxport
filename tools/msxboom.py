#!/usr/bin/env python3
"""The crates' explosion for the play field (msx/boom.asm): the arcade's explosion $0E (draw_0e $54BA,
$39716 by type - $0D, its 6 steps +$12, palette 4) at 2/3, as the sprite explosions are (the user's
decision for the motorcycle's, 2026-11-09), drawn into the play field by the VDP: as sprites it gave
way to RoboCop and a thug on the same lines (8 a line), so a broken crate showed none (test31's
finding; the user's choice: draw it into the scenery).

The 6 pictures share one box (their union about the arcade's place, scaled about it, its middle kept
where the arcade's is), matched to the stage's frozen palette as the play-field objects are, never on
entry 0 (TIMP leaves it out) nor 15 (the hits' green). VRAM page 3's free lines (BM_Y on, below the
play-field objects' caches) hold them side by side, then the cache of the background under the box
and the scratch where a picture is composed: 8 boxes in the 256 pixels.

Writes <out>/boom.bin (the pictures side by side, a line after another, 4 bits a pixel: the ROM's
blob BM), boom.inc (BM_* equates), boom.npz (for tools/checkframe.py) and boom.png.

Maps 2-7 (--m27; tools/m27.py, docs/FULL_PORT_PLAN.md 8.6: option A with red): the same pictures matched
to a maps 2-7 palette with the fire's hand map (m27.MATCH_AS_PAL[4]: its reds on 500) and only the
entries those maps share (m27.ALLOWED). Writes boom.bin, .npz and .png and no .inc: boom.inc must equal
stage 1's (<base dir>/boom.inc, --base DIR, by default <out>'s parent), which is checked.

usage: msxboom.py <set .zip> <maincpu.bin> <pal.bin> <palx.bin> <stage .pal> <out dir> [--m27 [--base DIR]]
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from levelmap import palette  # noqa: E402
import m27  # noqa: E402
from msxenemies import EXPLOSIONS, LIGHT_TOL, LIGHT_W, MATCH_SHOWN, picture, scaled  # noqa: E402
from msxgrade import DEFAULT as GRADE_DEFAULT, grade_pal  # noqa: E402
from msxlevel import LAB_W, lab  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

SCALE = 2 / 3
PAL = 4                 # the explosions' palette
STEPS = 6
BM_Y = 928              # VRAM page 3's free lines: 928-959 (the objects' caches end at 927, the
FREE_H = 32             # sprites' tables start at 960)
FLASH = 15


def main(argv: list[str]) -> int:
    argv = list(argv)
    maps27 = "--m27" in argv            # maps 2-7's pictures (tools/m27.py)
    if maps27:
        argv.remove("--m27")
    base_dir = None
    if "--base" in argv[:-1] and maps27:
        i = argv.index("--base")
        base_dir = Path(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    if len(argv) != 7:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    if maps27:
        m27.guard_out(argv[6])
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    arc = palette(Path(argv[3]).read_bytes(), Path(argv[4]).read_bytes())
    raw = Path(argv[5]).read_bytes()
    out = Path(argv[6])
    msx = np.array([((raw[2 * i] >> 4) & 7, raw[2 * i + 1] & 7, raw[2 * i] & 7) for i in range(16)])
    g = grade_pal(raw, GRADE_DEFAULT)
    shown = (np.array([((g[2 * i] >> 4) & 7, g[2 * i + 1] & 7, g[2 * i] & 7) for i in range(16)]) * 255 // 7)
    target = shown.astype(np.float64) if MATCH_SHOWN else msx * 255.0 / 7
    la, lt = lab(arc[256:512].astype(np.float64)), lab(target)
    dpen = (((la[:, None, :] - lt[None]) ** 2) * LAB_W).sum(-1)
    dpen += LIGHT_W * np.maximum(0.0, np.abs(la[:, None, 0] - lt[None, :, 0]) - LIGHT_TOL) ** 2
    if maps27:                          # the fire's hand map, the shared entries only
        m27.check_core(raw, argv[5])
        for pen, e in m27.MATCH_AS_PAL[PAL].items():
            dpen[16 * PAL + pen] = (((lt[e][None] - lt) ** 2) * LAB_W).sum(-1)
        for e in range(16):
            if e not in m27.ALLOWED:
                dpen[:, e] = 1e9
    dpen[:, 0] = 1e9
    dpen[:, FLASH] = 1e9
    best = dpen.argmin(1)
    L = lambda a: struct.unpack_from(">I", prog, a)[0]
    table = L(EXPLOSIONS + 4 * (0x0E - 0x0D))
    big, small = [], []
    for k in range(STEPS):
        img, ax, ay = picture(prog, L(table + 4 * k), False, cells, PAL)
        big.append((img, ax, ay))
        small.append(scaled(img, ax, ay, SCALE, arc))

    def union(pics):
        x0 = y0 = 10 ** 6
        x1 = y1 = -10 ** 6
        for img, ax, ay in pics:
            ys, xs = np.nonzero(img)
            x0, x1 = min(x0, xs.min() - ax), max(x1, xs.max() + 1 - ax)
            y0, y1 = min(y0, ys.min() - ay), max(y1, ys.max() + 1 - ay)
        return x0, y0, x1, y1
    b0, s0 = union(big), union(small)
    # the arcade's middle kept: the scaled box moved by the middles' difference
    sx = round(((b0[0] + b0[2]) - (s0[0] + s0[2])) / 2)
    sy = round(((b0[1] + b0[3]) - (s0[1] + s0[3])) / 2)
    dx, dy = s0[0] + sx, s0[1] + sy
    dx -= dx & 1                                    # (an even left: copies by bytes)
    w = s0[2] + sx - dx
    w += w & 1
    h = s0[3] - s0[1]
    assert 8 * w <= 256 and h <= FREE_H, ("the pictures, cache and scratch do not fit", w, h)
    frames = np.zeros((STEPS, h, w), np.uint8)
    for k, (img, ax, ay) in enumerate(small):
        ys, xs = np.nonzero(img)
        for y, x in zip(ys, xs):
            frames[k, y - ay + sy - dy, x - ax + sx - dx] = best[img[y, x]]
    strip = np.hstack(list(frames))                 # (h, 6w)
    blob = ((strip[:, 0::2] << 4) | strip[:, 1::2]).astype(np.uint8).tobytes()
    out.mkdir(parents=True, exist_ok=True)
    inc = (
        "; generated by tools/msxboom.py: the crates' explosion for the play field (msx/boom.asm)\n"
        f"BM_W:       equ {w}              ; its box (the 6 pictures' union at 2/3)\n"
        f"BM_H:       equ {h}\n"
        f"BM_DX:      equ {dx}             ; the box's top left from the arcade's place (x, y + 24)\n"
        f"BM_DY:      equ {dy}\n"
        f"BM_Y:       equ {BM_Y}            ; VRAM: the pictures at x 0, BM_W, ...; the cache, the scratch\n"
        f"BM_CX:      equ {STEPS * w}\n"
        f"BM_SX:      equ {(STEPS + 1) * w}\n"
        f"BM_LINE:    equ {len(blob) // h}             ; the blob's bytes a line\n")
    if not maps27:
        (out / "boom.inc").write_text(inc)
    elif ((base_dir if base_dir is not None else out.parent) / "boom.inc").read_text() != inc:
        raise SystemExit("maps 2-7's explosion: its boom.inc is not stage 1's: the engine assembles one")
    (out / "boom.bin").write_bytes(blob)
    np.savez_compressed(out / "boom.npz", frames=frames, dx=dx, dy=dy)
    rgb = shown.astype(np.uint8)
    Image.fromarray(rgb[strip]).resize((strip.shape[1] * 4, h * 4), Image.NEAREST).save(out / "boom.png")
    print(f"{out / 'boom.bin'}: {STEPS} pictures of {w} x {h} ({len(blob)} bytes), box at ({dx}, {dy}) from "
          f"the arcade's place (1:1 union {b0}, 2/3 {s0})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
