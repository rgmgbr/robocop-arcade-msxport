#!/usr/bin/env python3
"""The play-field objects' frames (engine 2, docs/ENGINE2_PLAN.md 2.1): the enemies that stay put,
drawn into the play field by the VDP in all 16 colours (robocop2's decision 13).

The gunman up high (type $02) has the still frames 1-2 (up, aiming), 3 (hit), 6-7 (rising), and 3's
silhouette in the hit flash's entry 15 (FLASH_COL); his fall (4) and the dead frame (5) go to a
sprite slot (msx/field.asm). Frames 1-2 hold a gun, a record $66F8 draws over the frame by +$1E
(tools/enemy_frames.py gun): the single shots' pistol (+$1E 1), and in the slots of their unused
silhouettes the bursts' gun (+$1E 2; msx/field.asm fo_want's bit 4). Each frame is drawn as
obj_draw draws it (tools/msxenemies.py's picture: the object palette 10, as the sprites'), its
pixels matched to the stage's frozen palette as the sprites' are (the same distance, lightness
guard and hand-matched skin), never on entry 0 (the VDP's TIMP copies leave 0 out) nor on 15 (the
flash's green).

An object's rectangle: 36 x 64 from (x - 17, y - 31) of its anchor (the pictures' union). The
atlas: VRAM lines FIELD_Y0 on, 256 x FIELD_LINES, each picture cropped to its pixels, packed in
shelves. Writes <out>/field.bin (the atlas, 128 bytes a line, the ROM's blob FLD), field.inc
(FIELD_* equates), field_tab.inc (fld_tab: per frame 1-7, facing and alt, its atlas x, y, w, h and
its place in the rectangle; w 0: not a field frame), field.npz (the atlas's indices and the table, for tools/checkframe.py) and field.png.

Maps 2-7 (--m27; tools/m27.py, docs/FULL_PORT_PLAN.md 8.6: option A with red): the same pictures in the
object palette --opal N (10 by default; 8 is the second gang: map 2 shows both), matched to a maps 2-7
palette with maps 2-7's hand maps for every object palette and only the entries those maps share
(m27.ALLOWED). The atlas has stage 1's layout: writes <out>/field.bin, .npz and .png for palette 10,
field<N>.bin, .npz and .png for another, and no .inc: field.inc and field_tab.inc must equal stage 1's
(<base dir>/, --base DIR, by default <out>'s parent), which is checked: the engine assembles one of
each. Both facings are stored, as stage 1's (the one-facing atlas of docs/F5_DESIGN.md 2.4 needs its
loader's design first: even places and widths, a table of its own).

usage: msxfield.py <set .zip> <maincpu.bin> <pal.bin> <palx.bin> <stage .pal> <out dir> [--m27 [--opal N] [--base DIR]]
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from enemy_frames import frame_set, gun  # noqa: E402
from levelmap import palette  # noqa: E402
from msxenemies import LIGHT_TOL, LIGHT_W, MATCH_AS, MATCH_SHOWN, picture  # noqa: E402
from enemy_frames import OBJ_PALETTE  # noqa: E402
import m27  # noqa: E402
from msxgrade import DEFAULT as GRADE_DEFAULT, grade_pal  # noqa: E402
from msxlevel import LAB_W, lab  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

FIELD_Y0 = 768
FIELD_LINES = 96
# the rectangle: the union of the pictures' pixels, -17..18 across (frame 1's guns: the bursts' 26 px
# wide, out to 18 px on its side), -21..27 down; FO_DX odd as before (the gunmen's x are odd: their
# rectangles start on even pixels, the HMMM copies' bytes)
RECT_W, RECT_H, RECT_DX, RECT_DY = 36, 64, 17, 31
FLASH = 15
# (frame, facing, alt: 3's silhouette, 1-2's bursts' gun), each cropped to its pixels and packed into
# the atlas in shelves (tallest first)
PICTURES = [(f, fc, alt) for f in (1, 2, 3, 6, 7) for fc in (0, 1) for alt in (0, 1)
            if alt == 0 or f in (1, 2, 3)]


def main(argv: list[str]) -> int:
    argv = list(argv)
    maps27 = "--m27" in argv            # maps 2-7's atlas (tools/m27.py)
    if maps27:
        argv.remove("--m27")
    opal, base_dir, stray = OBJ_PALETTE, None, False
    for opt in ("--opal", "--base"):
        if opt in argv[:-1]:
            i = argv.index(opt)
            if opt == "--opal":
                opal = int(argv[i + 1])
            else:
                base_dir = Path(argv[i + 1])
            argv = argv[:i] + argv[i + 2:]
            stray = not maps27          # (maps 2-7's options only)
    if len(argv) != 7 or stray:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    if maps27:
        m27.guard_out(argv[6])
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    arc = palette(Path(argv[3]).read_bytes(), Path(argv[4]).read_bytes())
    raw = Path(argv[5]).read_bytes()
    msx = np.array([((raw[2 * i] >> 4) & 7, raw[2 * i + 1] & 7, raw[2 * i] & 7) for i in range(16)])
    g = grade_pal(raw, GRADE_DEFAULT)
    shown = (np.array([((g[2 * i] >> 4) & 7, g[2 * i + 1] & 7, g[2 * i] & 7) for i in range(16)]) * 255 // 7)
    target = shown.astype(np.float64) if MATCH_SHOWN else msx * 255.0 / 7
    la, lt = lab(arc[256:512].astype(np.float64)), lab(target)
    dpen = (((la[:, None, :] - lt[None]) ** 2) * LAB_W).sum(-1)
    dpen += LIGHT_W * np.maximum(0.0, np.abs(la[:, None, 0] - lt[None, :, 0]) - LIGHT_TOL) ** 2
    hand = [(OBJ_PALETTE, pen, e) for pen, e in (m27.MATCH_AS if maps27 else MATCH_AS).items()]
    if maps27:                          # maps 2-7: every object palette's hand map, the shared entries only
        m27.check_core(raw, argv[5])
        hand += [(p, pen, e) for p, m in m27.MATCH_AS_PAL.items() for pen, e in m.items()]
    for p, pen, e in hand:
        dpen[16 * p + pen] = (((lt[e][None] - lt) ** 2) * LAB_W).sum(-1)
    if maps27:
        for e in range(16):
            if e not in m27.ALLOWED:
                dpen[:, e] = 1e9
    dpen[:, 0] = 1e9                    # never 0 (TIMP) nor the flash's 15
    dpen[:, FLASH] = 1e9
    best = dpen.argmin(1)
    atlas = np.zeros((FIELD_LINES, 256), np.uint8)
    tab = {}
    fs = frame_set(prog, 0x02)
    pics = []
    for f, fc, alt in PICTURES:
        sil = alt and f == 3            # alt: frame 3's silhouette, frames 1-2's bursts' gun
        img, ax, ay = picture(prog, fs[f - 1], bool(fc), cells, opal, gun_at=gun(prog, 0x02, f, 2 if alt else 1))
        ys, xs = np.nonzero(img)
        img = img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        ax, ay = ax - xs.min(), ay - ys.min()
        h, w = img.shape
        ox, oy = RECT_DX - ax, RECT_DY - ay
        assert 0 <= ox and ox + w <= RECT_W and 0 <= oy and oy + h <= RECT_H, (f, fc, alt, ox, oy, w, h)
        pics.append(((f, fc, alt), np.where(img > 0, FLASH if sil else best[img], 0).astype(np.uint8), ox, oy))
    x = y = row_h = 0
    for key, pix, ox, oy in sorted(pics, key=lambda p: -p[1].shape[0]):
        h, w = pix.shape
        if x + w > 256:
            x, y, row_h = 0, y + row_h, 0
        row_h = max(row_h, h)
        assert y + h <= FIELD_LINES, ("the atlas is full", key)
        atlas[y:y + h, x:x + w] = pix
        tab[key] = (x, FIELD_Y0 + y, w, h, ox, oy)
        x += w
    out = Path(argv[6])
    out.mkdir(parents=True, exist_ok=True)
    name = "field" if opal == OBJ_PALETTE else f"field{opal}"
    packed = ((atlas[:, 0::2] << 4) | atlas[:, 1::2]).astype(np.uint8)
    rows = []
    for f in range(1, 8):
        for fc in (0, 1):
            for sil in (0, 1):
                rows.append(tab.get((f, fc, sil), (0, 0, 0, 0, 0, 0)))
    incs = {
        "field.inc":                      # (a blob's .inc: equates only, tools/mkrom.py puts it in rom.inc)
        "; generated by tools/msxfield.py: the play-field objects' frames (the gunman, type $02)\n"
        f"FIELD_Y0:   equ {FIELD_Y0}\n"
        f"FIELD_LINES: equ {FIELD_LINES}\n"
        f"FO_W:       equ {RECT_W}\n"
        f"FO_H:       equ {RECT_H}\n"
        f"FO_DX:      equ {RECT_DX}\n"
        f"FO_DY:      equ {RECT_DY}\n",
        "field_tab.inc":                  # (data: msx/game.asm includes it at the code's end)
        "fld_tab:    ; frames 1-7 x facing x alt (3: silhouette; 1-2: the bursts' gun): atlas x, y (word), w, h, rect x, rect y (8 bytes)\n"
        + "".join(f"        db {x}\n        dw {y}\n        db {w},{h},{ox},{oy},0\n" for x, y, w, h, ox, oy in rows)}
    for inc, text in incs.items():
        if not maps27:
            (out / inc).write_text(text)
        elif ((base_dir if base_dir is not None else out.parent) / inc).read_text() != text:
            raise SystemExit(f"maps 2-7's atlas (palette {opal}): its {inc} is not stage 1's: the engine assembles one")
    (out / f"{name}.bin").write_bytes(packed.tobytes())
    np.savez_compressed(out / f"{name}.npz", atlas=atlas, tab=np.array(rows, np.int32),
                        rect=np.array((RECT_W, RECT_H, RECT_DX, RECT_DY)), y0=np.array(FIELD_Y0))
    rgb = shown.astype(np.uint8)[atlas]
    rgb[atlas == 0] = (40, 40, 60)
    Image.fromarray(rgb).resize((512, 192), Image.NEAREST).save(out / f"{name}.png")
    print(f"field: {len(tab)} frames in a 256 x {atlas.shape[0]} atlas at VRAM line {FIELD_Y0}"
          + (f" (maps 2-7, object palette {opal}: {name}.bin, lines {int(np.nonzero(atlas.any(1))[0].max()) + 1} used)" if maps27 else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
