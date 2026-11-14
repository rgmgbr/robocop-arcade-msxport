#!/usr/bin/env python3
"""The pictures of map 2's van (type $0C), as draw_0c ($9E42) draws them through obj_draw ($7ABA).

draw_0c has its own records (not the frame sets at $38194): the body $3986E (list 3), the wheels
$3993C[+$38 - 1], the smoke $39996[+$3A - 1], the door $39978[+$39 - 1] (list 1), the window gunman
$398E8[low nibble of $FFB76D - 1] and his muzzle flash $39930[high nibble - 1] (list 3), in that
order. The LAST entry of the shown sprite list is on top (MAME's pictures against the dumped lists,
2026-11-13: 0 pixels differ that way, hundreds the other way), and sprites_build copies list 1
first: so the door is under the body, the wheels, smoke, gunman and flash are over the body in
that order, the passengers on their way out (list 2) are over the door and under the body, and
RoboCop is over all of it.

Prints each part's pieces and box from the van's (x, y); writes PNGs of the parts and of the van's
states with its boxes (hit $D59E, touch $CF3A), its muzzle ($6E8A) and its crew's places; with
--check, compares the entries it predicts with a sprite list dumped by tools/mamevan.lua
(spr_<n>.bin, the van's x and y given) and prints the differences.

usage: vanframes.py <set .zip> <maincpu.bin> <pal dump of tools/mamevan.lua (4096 bytes)> <out dir>
                    [--check spr.bin x y camx camy wheels smoke door gunbyte]
(the msxports venv: numpy and Pillow)
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from enemy_frames import entries, pieces, render  # noqa: E402
from levelmap import palette  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

BODY, WHEELS, SMOKE, DOOR, GUNMAN, FLASH = 0x3986E, 0x3993C, 0x39996, 0x39978, 0x398E8, 0x39930
OBJ_PAL = 1                      # the van's +$13 (van_spawn $9FDA: D2 = $010C)
HIT = (-52, -64, 4, 16)          # $D59E: dx, dy, half width, half height
TOUCH = (0, -42, 80, 42)         # $CF3A
MUZZLE = (-80, -48)              # $6E8A: the shell's start, direction 7, speed 22
RIDERS = ((-40, -80), (-16, -80))   # van_spawn: (1576, 655) and (1600, 655) against (1616, 735)
PASSENGER = (40, -24)            # obj_0c_unload $1D644: x + 40, y - 24, then 32 px right, then down


def long(prog: bytes, at: int) -> int:
    return struct.unpack_from(">I", prog, at)[0]


def parts(prog: bytes) -> dict[str, list[int]]:
    return {
        "body": [BODY],
        "wheels": [long(prog, WHEELS + 4 * k) for k in range(2)],
        "smoke": [long(prog, SMOKE + 4 * k) for k in range(4)],
        "door": [long(prog, DOOR + 4 * k) for k in range(2)],
        "gunman": [long(prog, GUNMAN + 4 * k) for k in range(2)],
        "flash": [long(prog, FLASH + 4 * k) for k in range(1)],
    }


def describe(prog: bytes, at: int) -> list[str]:
    out = []
    for flags, dy, code, colour, dx, pal in pieces(prog, at):
        h, w = 1 << ((flags >> 11) & 3), 1 << ((flags >> 9) & 3)
        left, low = -15 - dx, -15 - dy
        out.append(f"cell ${code:03X} {16 * w}x{16 * h} at x{left:+d}..{left + 16 * w - 1:+d}, y{low - 16 * (h - 1):+d}..{low + 15:+d}"
                   f" palette {OBJ_PAL if pal == 15 else pal}{' (the object\'s)' if pal == 15 else ''}"
                   f"{' flip x' if flags & 0x2000 else ''}{' flip y' if flags & 0x4000 else ''}")
    return out


def picture(prog, cells, arc, at, flash=False):
    r = render(entries(pieces(prog, at), False, OBJ_PAL), cells)
    pens, pals, left, top = r
    p = np.full_like(pals, 15) if flash else pals
    rgb = arc[256 + p.astype(np.int32) * 16 + pens.astype(np.int32)].astype(np.uint8)
    img = Image.fromarray(np.dstack([rgb, np.where(pens > 0, 255, 0).astype(np.uint8)]), "RGBA")
    return img, left, top, int((pens > 0).sum())


def compose(prog, cells, arc, P, wheels=1, smoke=0, door=0, gunman=1, flash=0, hitflash=False, scale=3, marks=True):
    """The van as the screen shows it: list 1 (the door) at the bottom, then list 3 as drawn."""
    W, H, ox, oy = 240, 150, 110, 125          # the van's (x, y) at (ox, oy)
    canvas = Image.new("RGBA", (W, H), (56, 56, 72, 255))
    order = []                                 # bottom to top
    if door:
        order.append(P["door"][door - 1])
    order.append(P["body"][0])
    if wheels:
        order.append(P["wheels"][wheels - 1])
    if smoke:
        order.append(P["smoke"][smoke - 1])
    if gunman:
        order.append(P["gunman"][gunman - 1])
    if flash:
        order.append(P["flash"][flash - 1])
    for at in order:
        img, left, top, _ = picture(prog, cells, arc, at, hitflash)
        canvas.paste(img, (ox + left, oy + top), img)
    canvas = canvas.resize((W * scale, H * scale), Image.NEAREST)
    if marks:
        d = ImageDraw.Draw(canvas)
        def box(b, colour):
            dx, dy, hw, hh = b
            d.rectangle([(ox + dx - hw) * scale, (oy + dy - hh) * scale, (ox + dx + hw) * scale - 1, (oy + dy + hh) * scale - 1], outline=colour)
        box(TOUCH, (255, 255, 0, 255))
        box(HIT, (255, 0, 0, 255))
        def dot(p, colour, r=3):
            d.ellipse([(ox + p[0]) * scale - r, (oy + p[1]) * scale - r, (ox + p[0]) * scale + r, (oy + p[1]) * scale + r], outline=colour)
        dot((0, 0), (255, 255, 255, 255), 4)           # the van's (x, y)
        dot(MUZZLE, (255, 128, 0, 255))
        for p in RIDERS:
            dot(p, (0, 255, 255, 255))
        dot(PASSENGER, (0, 255, 0, 255))
        d.line([(ox + PASSENGER[0]) * scale, (oy + PASSENGER[1]) * scale, (ox + PASSENGER[0] + 32) * scale, (oy + PASSENGER[1]) * scale,
                (ox + PASSENGER[0] + 32) * scale, oy * scale], fill=(0, 255, 0, 255))
    return canvas


def predicted(prog, x, y, camx, camy, wheels, smoke, door, gunbyte, P):
    """obj_draw's entries (w0, code, w2) by list, as draw_0c makes them."""
    lists = {1: [], 3: []}
    def emit(at, lst):
        for flags, dy, code, colour, dx, pal in pieces(prog, at):
            ys = (dy + camy + (~y & 0xFFFF) + 0x100) & 0x1FF
            if not (ys < 0x100 or ys > 0x17F):
                continue
            xs = (dx + camx + (~x & 0xFFFF) + 0x100) & 0x1FF
            if not (xs < 0x100 or xs > 0x1EF):
                continue
            p = OBJ_PAL if pal == 15 else pal
            lists[lst].append((0x8000 | (flags & 0xDE00) | ys, code, (p << 12) | colour | xs))
    emit(P["body"][0], 3)
    if wheels:
        emit(P["wheels"][wheels - 1], 3)
    if smoke:
        emit(P["smoke"][smoke - 1], 3)
    if door:
        emit(P["door"][door - 1], 1)
    if gunbyte & 0x0F:
        emit(P["gunman"][(gunbyte & 0x0F) - 1], 3)
    if gunbyte >> 4:
        emit(P["flash"][(gunbyte >> 4) - 1], 3)
    return lists


def main(argv: list[str]) -> int:
    if len(argv) < 5:
        print(__doc__.strip().split("usage:")[1], file=sys.stderr)
        return 2
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    dump = Path(argv[3]).read_bytes()
    arc = palette(dump[:2048], dump[2048:4096]).astype(np.int32)
    out = Path(argv[4])
    out.mkdir(parents=True, exist_ok=True)
    P = parts(prog)
    for name, recs in P.items():
        for k, at in enumerate(recs):
            img, left, top, opaque = picture(prog, cells, arc, at)
            print(f"{name} {k + 1} at ${at:X}: {img.width}x{img.height} px, x{left:+d}..{left + img.width - 1:+d}, "
                  f"y{top:+d}..{top + img.height - 1:+d} from the van's (x, y); {opaque} opaque px")
            for line in describe(prog, at):
                print("    " + line)
            img.resize((img.width * 3, img.height * 3), Image.NEAREST).save(out / f"van_{name}_{k + 1}.png")
    states = {
        "van_alive_gunman1_wheels1": dict(wheels=1, gunman=1),
        "van_alive_gunman1_wheels2": dict(wheels=2, gunman=1),
        "van_firing_gunman2_flash": dict(wheels=1, gunman=2, flash=1),
        "van_after_shot_gunman2": dict(wheels=2, gunman=2),
        "van_hit_flash": dict(wheels=1, gunman=1, hitflash=True),
        "van_rolling_smoke1": dict(wheels=1, gunman=0, smoke=1),
        "van_rolling_smoke2": dict(wheels=2, gunman=0, smoke=2),
        "van_rolling_smoke3": dict(wheels=1, gunman=0, smoke=3),
        "van_rolling_smoke4": dict(wheels=2, gunman=0, smoke=4),
        "van_stopped_door1": dict(wheels=1, gunman=0, smoke=1, door=1),
        "van_stopped_door2": dict(wheels=1, gunman=0, smoke=2, door=2),
    }
    for name, kw in states.items():
        compose(prog, cells, arc, P, **kw).save(out / f"{name}.png")
        compose(prog, cells, arc, P, marks=False, scale=1, **kw).save(out / f"{name}_1x.png")
    if "--check" in argv:
        i = argv.index("--check")
        spr = Path(argv[i + 1]).read_bytes()
        x, y, camx, camy, wheels, smoke, door = (int(v) for v in argv[i + 2:i + 9])
        gunbyte = int(argv[i + 9], 16)
        shown = [struct.unpack_from(">4H", spr, 8 * k) for k in range(256)]
        live = [(w0, w1, w2) for w0, w1, w2, _ in shown if w0 & 0x8000]
        lists = predicted(prog, x, y, camx, camy, wheels, smoke, door, gunbyte, P)
        want = lists[1] + lists[3]
        missing = [e for e in want if e not in live]
        pos = [live.index(e) for e in want if e in live]
        print(f"check: {len(want)} entries predicted (list 1: {len(lists[1])}, list 3: {len(lists[3])}), "
              f"{len(want) - len(missing)} found in the shown list of {len(live)}; missing {[tuple(hex(v) for v in e) for e in missing]}")
        print("       their places in the shown list (the last place is drawn on top):", pos)
        robo = [k for k, (w0, w1, w2) in enumerate(live) if w2 >> 12 == 0]
        print("       RoboCop's entries (palette 0) at places:", robo)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
