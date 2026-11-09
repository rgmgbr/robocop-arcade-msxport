#!/usr/bin/env python3
"""ED-209's body (type $2C, stage 1's boss) for the play field: its 8 frames at ED_SCALE (2/3: the
user asked for it smaller, docs/ENGINE2_PLAN.md "ED-209"), drawn by the VDP in all 16 colours.

Each frame is drawn as draw_2c draws its body (the $38194 frame set, palette 1: tools/msxenemies.py's
picture), scaled about its anchor (its feet: tools/msxenemies.py's scaled), its pixels matched to the
stage's frozen palette as the field objects' are (tools/msxfield.py: the shown colours, the lightness
guard), never on entry 0 (the VDP's TIMP copies leave 0 out) nor on 15 (the hit flash's green).

The atlas: one per facing (the VDP cannot mirror a copy), the 8 frames cropped to their pixels in two
rows of four, ED_LINES lines of 256 px; while ED-209 fights the camera stays at the map's end, and one
atlas at a time is in VRAM page 2 (the tile cache's lines, free then: msx/ed209.asm), the other
facing's loaded when it turns. Below it in page 2: the cache of the background under it (its
rectangle and a stride wide) and the scratch where a picture is composed (ED_BOX_W x ED_BOX_H each).

Writes <out>/ed209.bin (the two atlases, facing right then left, 128 bytes a line: the ROM's blob
ED), ed209.inc (ED_* equates), ed209_tab.inc (ed_tab: per facing and frame its atlas x, y, w, h and
its place from the anchor), ed209.npz (the atlases' indices and the table, for tools/checkframe.py)
and ed209.png (the atlases, x2).

usage: msxed209.py <set .zip> <maincpu.bin> <pal.bin> <palx.bin> <stage .pal> <out dir>
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from enemy_frames import frame_set  # noqa: E402
from levelmap import palette  # noqa: E402
from msxenemies import LIGHT_TOL, LIGHT_W, MATCH_SHOWN, picture, scaled  # noqa: E402
from msxgrade import DEFAULT as GRADE_DEFAULT, grade_pal  # noqa: E402
from msxlevel import LAB_W, lab  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

ED_SCALE = 2 / 3
ED_TYPE = 0x2C
ED_PAL = 1              # its frames' palette (the record's +$13; its pieces carry it too)
ATLAS_Y = 512           # VRAM page 2
STRIDE = 16             # its x moves 16 px a stride (the arcade's; the world is not scaled)
FLASH = 15
GUNS = 0x3AC0E          # draw_2c's gun records by +$38 (1 across, 2 diagonal, 3 down)
GUN_AT = 0xBE06         # FUN_B772: the gun's place from the anchor by body frame (dx mirrored, dy)


def sc(v: float) -> int:
    """A distance from the anchor at ED_SCALE."""
    return int(round(v * ED_SCALE))


def main(argv: list[str]) -> int:
    if len(argv) != 7:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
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
    dpen[:, 0] = 1e9
    dpen[:, FLASH] = 1e9
    best = dpen.argmin(1)
    fs = frame_set(prog, ED_TYPE)
    assert len(fs) == 8
    atlases, tab = [], []
    box_w = box_h = 0
    guns = []               # per facing: per gun frame (pixels, its anchor's x, y in them)
    for facing in (False, True):
        gl = []
        for g in range(3):
            at = struct.unpack_from(">I", prog, GUNS + 4 * g)[0]
            img, ax, ay = picture(prog, at, facing, cells, ED_PAL)
            img, ax, ay = scaled(img, ax, ay, ED_SCALE, arc)
            ys, xs = np.nonzero(img)
            img = img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            gl.append((np.where(img > 0, best[img], 0).astype(np.uint8), ax - xs.min(), ay - ys.min()))
        guns.append(gl)
    gun_at = [(sc(struct.unpack_from(">h", prog, GUN_AT + 4 * f)[0]), sc(struct.unpack_from(">h", prog, GUN_AT + 4 * f + 2)[0]))
              for f in range(8)]
    for facing in (False, True):
        pics = []
        for f, at in enumerate(fs, 1):
            img, ax, ay = picture(prog, at, facing, cells, ED_PAL)
            img, ax, ay = scaled(img, ax, ay, ED_SCALE, arc)
            ys, xs = np.nonzero(img)
            img = img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            ax, ay = ax - xs.min(), ay - ys.min()
            pics.append((f, np.where(img > 0, best[img], 0).astype(np.uint8), ax, ay))
        h_row = max(p[1].shape[0] for p in pics)
        atlas = np.zeros((2 * h_row, 256), np.uint8)
        x = 0
        for k, (f, pix, ax, ay) in enumerate(pics):
            row = k // 4
            if k % 4 == 0:
                x = 0
            h, w = pix.shape
            assert x + w <= 256, ("a row of four is too wide", f)
            atlas[row * h_row:row * h_row + h, x:x + w] = pix
            tab.append((x, ATLAS_Y + row * h_row, w, h, -ax, -ay))
            box_w, box_h = max(box_w, w), max(box_h, h)
            x += w
        atlases.append(atlas)
    lines = atlases[0].shape[0]
    assert atlases[1].shape[0] == lines
    # its box: the union of every body frame's and gun frame's rectangle from the anchor, per facing
    # (the gun at $BE06[frame] from the anchor, mirrored when it faces left)
    boxes = []
    for fi in range(2):
        x0 = y0 = 10 ** 6
        x1 = y1 = -10 ** 6
        for f in range(8):
            ax_, ay_, w, h, dx, dy = tab[fi * 8 + f]
            x0, y0, x1, y1 = min(x0, dx), min(y0, dy), max(x1, dx + w), max(y1, dy + h)
            gx, gy = gun_at[f]
            gx = -gx if fi else gx
            for pix, gax, gay in guns[fi]:
                gh, gw = pix.shape
                x0, y0 = min(x0, gx - gax), min(y0, gy - gay)
                x1, y1 = max(x1, gx - gax + gw), max(y1, gy - gay + gh)
        x0, x1 = x0 - (x0 & 1), x1 + (x1 & 1)   # (even: the HMMM copies move bytes, two pixels)
        boxes.append((x0, y0, x1 - x0, y1 - y0))
    box_w = max(b[2] for b in boxes) + STRIDE
    box_h = max(b[3] for b in boxes)
    cache_y = ATLAS_Y + lines
    assert cache_y + box_h <= ATLAS_Y + 256 and 2 * box_w <= 256, ("page 2 is full", lines, box_w, box_h)
    # the gun frames (both facings) in the column right of the cache and the scratch
    gx0 = 2 * box_w
    gun_tab = []
    for fi in range(2):
        x, y, col_w = gx0 + fi * 0, cache_y, 0
        for g, (pix, gax, gay) in enumerate(guns[fi]):
            gun_tab.append(pix)
    gun_cells = []
    x, y, row_h = gx0, cache_y, 0
    for k, pix in enumerate(gun_tab):
        h, w = pix.shape
        if x + w > 256:
            x, y, row_h = gx0, y + row_h, 0
        assert y + h <= ATLAS_Y + 256, ("no room for the gun frames", k)
        gun_cells.append((x, y, w, h))
        row_h = max(row_h, h)
        x += w
    out.mkdir(parents=True, exist_ok=True)
    # the gun frames go into the atlases' blob as their own rows (loaded with either atlas)
    gun_img = np.zeros((ATLAS_Y + 256 - cache_y, 256 - gx0), np.uint8)
    for (x, y, w, h), pix in zip(gun_cells, gun_tab):
        gun_img[y - cache_y:y - cache_y + h, x - gx0:x - gx0 + w] = pix
    gun_lines = max(y + h for x, y, w, h in gun_cells) - cache_y
    gun_img = gun_img[:gun_lines]
    pad = -(-lines * 128 // 1024) * 1024   # (each atlas from a 1 KiB step: msx/ed209.asm loads 1 KiB a
    blob = b"".join(((a[:, 0::2] << 4) | a[:, 1::2]).astype(np.uint8).tobytes().ljust(pad, b"\0")
                    for a in atlases)      # tick, never across a bank's end)
    gun_w = (256 - gx0) // 2 * 2
    blob += ((gun_img[:, 0:gun_w:2] << 4) | gun_img[:, 1:gun_w:2]).astype(np.uint8).tobytes()
    (out / "ed209.bin").write_bytes(blob)
    (out / "ed209.inc").write_text(       # (a blob's .inc: equates only, tools/mkrom.py puts it in rom.inc)
        "; generated by tools/msxed209.py: ED-209's body for the play field (VRAM page 2 in its fight)\n"
        f"ED_LINES:   equ {lines}             ; an atlas's lines (two in the blob: facing right, left)\n"
        f"ED_ATLAS_Y: equ {ATLAS_Y}\n"
        f"ED_PAD:     equ {pad}             ; an atlas's room in the blob (1 KiB steps); the guns after two\n"
        f"ED_CACHE_Y: equ {cache_y}           ; the background cache at x 0, the scratch at x ED_BOX_W\n"
        f"ED_BOX_W:   equ {box_w}             ; its rectangle (body and gun) and a stride\n"
        f"ED_BOX_H:   equ {box_h}\n"
        f"ED_GUN_X:   equ {gx0}             ; the gun frames' block (blob after the atlases: ED_GUN_W x\n"
        f"ED_GUN_W:   equ {gun_w}             ; ED_GUN_LINES, 4 bits a pixel) at (ED_GUN_X, ED_CACHE_Y)\n"
        f"ED_GUN_LINES: equ {gun_lines}\n"
        + "".join(f"ED_BOX{fi}_DX: equ {b[0]}\nED_BOX{fi}_DY: equ {b[1]}\nED_BOX{fi}_W: equ {b[2]}\n"
                  for fi, b in enumerate(boxes)))
    rows = ["; generated by tools/msxed209.py: per facing (right, left) and frame 1-8: its atlas x, y (VRAM),",
            "; w, h, and its top left from the anchor (dx, dy): 6 words", "ed_tab:"]
    for x, y, w, h, dx, dy in tab:
        rows.append(f"        dw {x},{y},{w},{h},{dx},{dy}")
    rows += ["ed_gun:  ; per facing (right, left) and gun frame 1-3: its x, y (VRAM), w, h, its top left from",
             ";         the gun's place (dx, dy)"]
    for k, (x, y, w, h) in enumerate(gun_cells):
        pix, gax, gay = guns[k // 3][k % 3]
        rows.append(f"        dw {x},{y},{w},{h},{-gax},{-gay}")
    rows += ["ed_gun_at:  ; by body frame 1-8: the gun's place from the anchor (dx facing right, dy) at ED_SCALE"]
    rows += [f"        dw {gx},{gy}" for gx, gy in gun_at]
    (out / "ed209_tab.inc").write_text("\n".join(rows) + "\n")
    np.savez_compressed(out / "ed209.npz", atlas0=atlases[0], atlas1=atlases[1], tab=np.array(tab),
                        guns=gun_img, gun_cells=np.array(gun_cells), gun_at=np.array(gun_at), boxes=np.array(boxes),
                        gun_off=np.array([(-g[1], -g[2]) for fl in guns for g in fl]), gun_x0=gx0, cache_y=cache_y)
    rgb = shown.astype(np.uint8)
    both = np.vstack([atlases[0], np.full((4, 256), 0, np.uint8), atlases[1]])
    im = Image.fromarray(rgb[both])
    im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(out / "ed209.png")
    print(f"{out / 'ed209.bin'}: 2 atlases of {lines} lines and the guns ({len(blob)} bytes); box {box_w} x "
          f"{box_h} {boxes}, cache at line {cache_y}, guns {gun_cells}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
