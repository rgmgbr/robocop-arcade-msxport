#!/usr/bin/env python3
"""Checks a dumped MSX picture against what the conversions say it must show (zero glitches).

Takes a dump made where the VBL hook has just set a tick's display (tools/openmsx_game.tcl,
rg_dump_shown: VRAM, VDP registers, palette and RAM agree there), renders it with the VDP model
(tools/msxscreen.py, openMSX's logic: SP2, R#26/R#27, R#18, R#23, sprite mode 2 with the CC bit),
and builds the expected picture:

- the play field: the converted stage (build/conv/stage<N>.til and .map) at the camera in RAM
  (cam_x; lines from R#23), where the display shows it (V9958: right of the 8 masked pixels; V9938:
  within the page as R#18 shifts it);
- RoboCop (not on a tick a new life's blink hides him, r_hid): his composition's MSX look (tools/msxsprites.py, robocop_spr.npz) with its anchor at his
  position in RAM, one line higher when a sprite would have had y 216, cut at the edges of the
  display (V9958: the 8 masked pixels; V9938: the border R#18 uncovers), as the arcade's screen
  cuts him: nothing may come round to the other side;
- a hit's flash (r_hurt for him, en_flash for the enemy): the silhouette in FLASH_COL;
- the shots: each one's sprite (SHOTS kind by aim) centred on it, behind everything else (one the
  sprite budget left out this tick, shot_hid, is not drawn);
- the enemies' bullets (eb_tab): each one the engine keeps this tick (on the sprite plane, not left
  out by the budget), its sprite (EBULLETS kind by direction, the spark while it shows) where the
  engine placed it, behind RoboCop and the enemy;
- the enemies (M3, given the enemies' .npz), two slots: each one's picture's MSX look
  (tools/msxenemies.py, its draw block's DR_PIC) with its anchor at its position in RAM (its slot's
  block), in front of RoboCop (the attribute table: the slot up high, the street's, RoboCop,
  the bullets, the shots), its pairs the budget cut (en_cut from its DR_PB) in their
  one-layer versions, with its own 216 rule and the same cuts at the edges (not drawn on a tick its
  death's blink hides it, en_hid);
- a test build's tag (top left) is left out;
- the palette: the VDP's must be the stage's (build/conv/stage<N>.pal) under the colour grade in RAM
  (tools/msxgrade.py; a test build's keys 1-3 switch it).

Prints the pixels that differ (none: "exact") and writes PREFIX_diff.png (differences in magenta
over a darkened picture) when there are some.

usage: checkframe.py <dump prefix> <ROM .labels> <stage prefix (build/conv/stage1)> <robocop_spr.npz> [enemies_spr.npz]
(needs numpy and Pillow)
"""
from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msxgrade import GRADES, grade_pal  # noqa: E402
from msxscreen import render  # noqa: E402

VIEW_Y = 22
WORLD_X0 = 256
TAG_BOX = (0, 0, 96, 20)        # x0, y0, x1, y1 of a test build's tag (its text and his energy; up to 8 px
                                # further right on the V9938, R#18 moving the sprites)


def labels(path: Path) -> dict[str, int]:
    out = {}
    for line in path.read_text().splitlines():
        m = re.match(r"(\w+):\s+equ\s+\$([0-9a-fA-F]+)", line)
        if m:
            out[m.group(1)] = int(m.group(2), 16)
    return out


def stage_indices(prefix: Path) -> np.ndarray:
    til = prefix.with_suffix(".til").read_bytes()
    tmap = prefix.with_suffix(".map").read_bytes()
    n = len(til) // 128
    tiles = np.frombuffer(til, np.uint8).reshape(n, 16, 8)
    pix = np.zeros((n, 16, 16), np.uint8)
    pix[:, :, 0::2] = tiles >> 4
    pix[:, :, 1::2] = tiles & 15
    cells = np.array(struct.unpack(f"<{len(tmap) // 2}H", tmap))
    cols = len(cells) // 16
    cells = cells.reshape(16, cols)
    return pix[cells].transpose(0, 2, 1, 3).reshape(256, cols * 16)


def main(argv: list[str]) -> int:
    if len(argv) not in (5, 6):
        print(__doc__.strip().splitlines()[-2], file=sys.stderr)
        return 2
    prefix = argv[1]
    vram = Path(prefix + ".vram").read_bytes()
    regs = [int(v) for v in Path(prefix + ".regs").read_text().split()]
    pal = [int(v) for v in Path(prefix + ".pal").read_text().split()]
    ram = Path(prefix + ".ram").read_bytes()
    lab = labels(Path(argv[2]))
    stage = stage_indices(Path(argv[3]))
    spr = np.load(argv[4])

    def ram_b(name: str) -> int:
        return ram[lab[name] - 0xE000]

    def ram_w(name: str) -> int:
        return struct.unpack_from("<H", ram, lab[name] - 0xE000)[0]

    w, h, rows = render(vram, regs, pal)
    shown = np.frombuffer(b"".join(rows), np.uint8).reshape(h, w, 3)
    rgb = np.array([((pal[2 * i] >> 4) * 255 // 7, (pal[2 * i + 1] & 7) * 255 // 7, (pal[2 * i] & 7) * 255 // 7)
                    for i in range(16)], np.uint8)

    v9958 = ram_b("is9958") != 0
    cam = ram_w("cam_x")
    exp_idx = np.zeros((h, w), np.int16)
    valid = np.zeros((h, w), bool)
    if v9958:
        x_lo, x_hi = 8, 256
    else:
        adj = ((regs[18] & 15) ^ 7) - 7
        x_lo, x_hi = max(0, adj), min(256, 256 + adj)
    for y in range(h):
        line = (VIEW_Y + y) & 255
        for x in range(x_lo, x_hi):
            if cam + x < stage.shape[1]:
                exp_idx[y, x] = stage[line, cam + x]
                valid[y, x] = True

    comp = ram_b("r_comp")
    look = spr[f"look{comp}"].copy()
    if "cut_mask" in lab:                # his pairs cut to their one-layer versions this picture
        cut = ram_w("cut_mask")
        a1, a1pos = spr[f"a1{comp}"], spr[f"a1pos{comp}"]
        for t in range(len(a1)):
            if cut >> t & 1:
                x0, y0 = (int(v) for v in a1pos[t])
                for r in range(16):
                    for q in range(16):
                        y, x = y0 + r, x0 + q
                        if a1[t][r, q] and 0 <= y < look.shape[0] and 0 <= x < look.shape[1]:
                            look[y, x] = a1[t][r, q]
    if "r_hid" in lab and ram_b("r_hid"):   # a new life's blink: he is not drawn this tick
        look = np.zeros_like(look)
    if "r_hurt" in lab and ram_b("r_hurt"):  # a hit's flash: his silhouette in FLASH_COL
        look = np.where(look > 0, lab["FLASH_COL"], 0).astype(look.dtype)
    ax, ay = (int(v) for v in spr["anchors"][comp])
    dys = spr[f"dys{comp}"]
    rx, ry = ram_w("rx"), ram_w("ry")
    line_a = ry - 256
    up = 1 if any(((line_a + int(dy) - 1) & 255) == 216 for dy in dys) else 0
    xa = rx - WORLD_X0 - cam
    ya = line_a - VIEW_Y - up
    hh, ww = look.shape

    # his shots: behind everything else (last in the attribute table, after the bullets: MAME's shown list
    # holds his shot after his entries), where the engine draws them
    base = ram_w("cam_x") if v9958 else ram_w("d_base")
    sh = lab["shots"] - 0xE000
    kinds = [2, 3, 0, 0, 0, 1, 1, 4]
    adj = 0 if v9958 else ((regs[18] & 15) ^ 7) - 7
    for k in (2, 1, 0):                 # the first shot's row is in front
        aim = ram[sh + 8 * k]
        if aim == 0xFF or ("shot_hid" in lab and ram_b("shot_hid") >> k & 1):
            continue                    # (free, or left out this tick by the sprite budget)
        x = struct.unpack_from("<H", ram, sh + 8 * k + 2)[0] - WORLD_X0 - 8 - base
        if not 0 <= x < 256:
            continue
        ys = (ram[sh + 8 * k + 5] - 9) & 255
        if ys == 216:
            ys = 215
        shot = spr[f"shot{kinds[aim]}"]
        for v in range(16):
            for u in range(16):
                c = shot[v, u]
                sx, sy = x + adj + u, ys + 1 - VIEW_Y + v
                if c and x_lo <= sx < x_hi and 0 <= sy < h:
                    exp_idx[sy, sx] = c
                    valid[sy, sx] = True

    # the enemies' bullets: behind RoboCop and the enemy, in front of his shots (the attribute table:
    # the enemy, RoboCop, the bullets, the shots), the ones the engine keeps this tick (eb_tab +13:
    # bit 0 on the sprite plane, bit 1 left out, bit 7 EC)
    eb_note = ""
    if "eb_tab" in lab:
        eb = lab["eb_tab"] - 0xE000
        eb_kinds = [5, 7, 7, 7, 11, 8, 8, 8, 6, 9, 9, 9, 12, 10, 10, 10]
        drawn = 0
        for k in range(lab["EB_N"]):
            e = ram[eb + k * lab["EB_LEN"]:eb + (k + 1) * lab["EB_LEN"]]
            if not e[0] or e[13] & 3 != 1:
                continue
            kind = 13 if e[12] else eb_kinds[e[1] & 15]
            bul = spr[f"shot{kind}"]
            bx = e[15] - (32 if e[13] & 0x80 else 0)
            for v in range(16):
                for u in range(16):
                    c = bul[v, u]
                    sx, sy = bx + adj + u, e[14] + 1 - VIEW_Y + v
                    if c and x_lo <= sx < x_hi and 0 <= sy < h:
                        exp_idx[sy, sx] = c
                        valid[sy, sx] = True
            drawn += 1
        if drawn:
            eb_note = f", {drawn} bullet{'s' if drawn > 1 else ''}"

    for v in range(hh):
        for u in range(ww):
            c = look[v, u]
            x, y = xa - ax + u, ya - ay + v
            if c and x_lo <= x < x_hi and 0 <= y < h:
                exp_idx[y, x] = c
                valid[y, x] = True

    # the enemies: in front of RoboCop (before him in the attribute table, as the arcade draws them),
    # the slot up high (1) in front of the street's (0); each slot's pairs the budget cut (en_cut,
    # from its first pair DR_PB) show their one-layer versions
    enemy_note = ""
    if len(argv) == 6 and "sl_blk" in lab:
        ene = np.load(argv[5])
        cut = ram_w("en_cut")
        notes = []
        for s in (0, 1):
            lo = lab["sl_blk"] - 0xE000 + s * lab["SL_LEN"]
            do = lab["db_blk"] - 0xE000 + s * lab["DB_LEN"]
            if not ram[do + lab["DR_ON"]]:
                continue                # (free, blinking this tick, or no picture)
            pid = ram[do + lab["DR_PIC"]]
            elook = ene[f"look{pid}"].copy()
            ecut = cut >> ram[do + lab["DR_PB"]] & 0xFF
            a1, a1pos = ene[f"a1{pid}"], ene[f"a1pos{pid}"]
            for k in range(len(a1)):
                if ecut >> k & 1:
                    x0, y0 = (int(v) for v in a1pos[k])
                    for r in range(16):
                        for q in range(16):
                            y, x = y0 + r, x0 + q
                            if a1[k][r, q] and 0 <= y < elook.shape[0] and 0 <= x < elook.shape[1]:
                                elook[y, x] = a1[k][r, q]
            if ram[do + lab["DR_FLASH"]]:    # a hit's flash: its silhouette in FLASH_COL
                elook = np.where(elook > 0, lab["FLASH_COL"], 0).astype(elook.dtype)
            eax, eay = (int(v) for v in ene[f"anchor{pid}"])
            ex = struct.unpack_from("<H", ram, lo + lab["SL_X"])[0]
            ey = struct.unpack_from("<H", ram, lo + lab["SL_Y"])[0]
            line_e = ey - 256
            eup = 1 if any(((line_e + int(dy) - 1) & 255) == 216 for dy in ene[f"dys{pid}"]) else 0
            xe, ye = ex - WORLD_X0 - cam, line_e - VIEW_Y - eup
            for v, u in np.argwhere(elook):
                x, y = xe - eax + int(u), ye - eay + int(v)
                if x_lo <= x < x_hi and 0 <= y < h:
                    exp_idx[y, x] = elook[v, u]
                    valid[y, x] = True
            notes.append(f"slot {s}: picture {pid} at {ex},{ey}{' (up a line)' if eup else ''}"
                         f"{f', its pairs cut {ecut:02x}' if ecut else ''}")
        if notes:
            enemy_note = ", " + "; ".join(reversed(notes))

    x0, y0, x1, y1 = TAG_BOX
    valid[y0:y1, x0:x1] = False
    expected = rgb[exp_idx]
    bad = valid & (expected != shown).any(-1)
    n = int(bad.sum())
    pal_note, pal_bad = "", False
    if "grade" in lab:
        g = ram_b("grade")
        plain = Path(argv[3]).with_suffix(".pal").read_bytes()
        pal_bad = g >= len(GRADES) or bytes(pal) != grade_pal(plain, g)
        pal_note = f", palette {'NOT ' if pal_bad else ''}grade {g + 1}"
    print(f"{prefix}: {'V9958' if v9958 else 'V9938'}, camera {cam}, RoboCop at {rx},{ry} "
          f"(composition {comp}{', moved up a line (y 216)' if up else ''}{pal_note}{enemy_note}{eb_note}): "
          + ("exact" if n == 0 else f"{n} pixels differ"))
    if n:
        ys, xs = np.nonzero(bad)
        print(f"  differences within x {xs.min()}-{xs.max()}, y {ys.min()}-{ys.max()}")
        img = (shown // 3).copy()
        img[bad] = (255, 0, 255)
        Image.fromarray(img).save(prefix + "_diff.png")
    return 1 if n or pal_bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
