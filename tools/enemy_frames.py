#!/usr/bin/env python3
"""The enemies' sprite frames, read from the arcade's tables as obj_draw ($7ABA) draws them (M3).

An enemy's draw code (one per type, e.g. the thugs' around $BEC6) takes the frame set of its type,
sets[type - 1] in the table at $38194, then the frame record set[+$12 - 1], and calls obj_draw:

- a frame record: a count word, then per piece 6 bytes: a Y word (bits 15-9: flags, as the MXC06
  entry's word 0: $4000 flip Y, $2000 flip X, $1800 height, $0600 width; the low byte: dy, signed),
  the cell code, an X word (bits 15-12: the palette, 15 = the object's, +$13; bits 11-8: OR-ed into
  the entry's word 2, bit 11 being MXC06's flash; the low byte: dx, signed);
- the object's facing, +$14 bit 0 (ror.w #3 takes it to bit 13), flips X against each piece's own flip bit; a piece flipped in
  the end takes dx' = -dx - 16;
- Y = camera y + $FF - y + dy, X = camera x + $FF - x + dx' (9 bits); MXC06 draws an entry at
  240 - X, 240 - Y, a tall one's cells upwards and a wide one's columns leftwards, a wide entry
  taking the codes of the entries after it (MAME's deco_mxc06). On screen, from the object's x and
  y: a piece's left edge is at -15 - dx' and its lowest cell's top at -15 - dy.

As a tool: renders a type's frames in both facings into a contact sheet.

usage: enemy_frames.py <set .zip> <maincpu.bin> <pal.bin> <palx.bin> <out.png> <type, hex> [...]
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from levelmap import palette  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

SETS = 0x38194          # frame sets by type - 1
GUNS = 0x3848E          # the guns' records: by type - 1, frame - 1, then +$1E - 1 (longs)
ARMED = (0x01, 0x02, 0x08)  # the types drawn by $66F8 (the draw table at $5FFC by type - 1), which
                        # draws the frame, then, when +$1E is set, the gun's record over it
OBJ_PALETTE = 10        # the palette a piece of palette 15 takes (stage 1's thugs: +$13 = 10)


def s8(v: int) -> int:
    return v - 256 if v >= 128 else v


def frame_set(prog: bytes, typ: int) -> list[int]:
    """The frame records' addresses of a type: its pointer table runs up to its first record placed
    after it (a set may point back at another type's records: type $2B's frames 6-8, hit, falling
    and dead, are type $01's 10-12)."""
    t = struct.unpack_from(">I", prog, SETS + 4 * (typ - 1))[0]
    out: list[int] = []
    while True:
        after = [v for v in out if v > t]
        if after and t + 4 * len(out) >= min(after):
            break
        v = struct.unpack_from(">I", prog, t + 4 * len(out))[0]
        if not 0x10000 <= v < 0x40000 or len(out) > 200:
            break
        out.append(v)
    return out


def gun(prog: bytes, typ: int, frame: int, kind: int) -> int | None:
    """The gun's frame record that $66F8 draws after an armed type's frame (obj_draw's second call),
    by the record's +$1E (kind): 1 a pistol, 2-5 one gun (a submachine gun), 6 a tank on the back
    with a hose; frames without a gun point at an empty record (no pieces). None: no gun drawn."""
    if typ not in ARMED or not kind:
        return None
    t = struct.unpack_from(">I", prog, GUNS + 4 * (typ - 1))[0]
    t = struct.unpack_from(">I", prog, t + 4 * (frame - 1))[0]
    return struct.unpack_from(">I", prog, t + 4 * (kind - 1))[0]


def armed_pieces(prog: bytes, at: int, typ: int, frame: int, kind: int) -> list:
    """A frame's pieces as $66F8 draws them: the frame's, then its gun's (drawn after it, over it)."""
    g = gun(prog, typ, frame, kind)
    return pieces(prog, at) + (pieces(prog, g) if g is not None else [])


def pieces(prog: bytes, at: int) -> list[tuple[int, int, int, int, int]]:
    """A frame record's pieces: (flags, dy, code, colour bits, dx, palette)."""
    n = struct.unpack_from(">H", prog, at)[0]
    out = []
    for k in range(n):
        wy, code, wx = struct.unpack_from(">HHH", prog, at + 2 + 6 * k)
        out.append((wy & 0xFE00, s8(wy & 0xFF), code, wx & 0x0F00, s8(wx & 0xFF), wx >> 12))
    return out


def entries(pcs: list, facing: bool, obj_pal: int = OBJ_PALETTE) -> list[tuple[int, int, int, int, int]]:
    """obj_draw's entries from the object (x = y = 0, camera at 0): (flags, dy, dx', code, palette),
    flags with the final flip X; a piece of palette 15 takes the object's (+$13, obj_pal)."""
    out = []
    for flags, dy, code, colour, dx, pal in pcs:
        flip = bool(flags & 0x2000) ^ facing
        f = (flags & ~0x2000) | (0x2000 if flip else 0)
        out.append((f, dy, (-dx - 16) if flip else dx, code, obj_pal if pal == 15 else pal))
    return out


def render(ents: list, cells: np.ndarray):
    """(pens, palettes, left, top) of a frame's entries, from the object's position."""
    boxes, i = [], 0
    while i < len(ents):
        flags, dy, dx, code, pal = ents[i]
        h, w = 1 << ((flags >> 11) & 3), 1 << ((flags >> 9) & 3)
        fx, fy = bool(flags & 0x2000), bool(flags & 0x4000)
        for c in range(w):
            cc = ents[i + c][3] if i + c < len(ents) else code
            boxes.append((cc, -15 - dx - 16 * c, -15 - dy, h, fx, fy, pal))
        i += w
    if not boxes:
        return None
    left = min(b[1] for b in boxes)
    top = min(b[2] - 16 * (b[3] - 1) for b in boxes)
    right = max(b[1] + 16 for b in boxes)
    bottom = max(b[2] + 16 for b in boxes)
    pens = np.zeros((bottom - top, right - left), np.uint8)
    pals = np.zeros_like(pens)
    for code, x0, y_low, h, fx, fy, pal in boxes:
        base = code & ~(h - 1)
        for r in range(h):          # r = 0 the lowest cell
            cell = cells[(base + r) if fy else (base + h - 1 - r)]
            if fx:
                cell = cell[:, ::-1]
            if fy:
                cell = cell[::-1]
            ys, xs = y_low - 16 * r - top, x0 - left
            m = cell > 0
            pens[ys:ys + 16, xs:xs + 16][m] = cell[m]
            pals[ys:ys + 16, xs:xs + 16][m] = pal
    return pens, pals, left, top


def main(argv: list[str]) -> int:
    if len(argv) < 7:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    arc = palette(Path(argv[3]).read_bytes(), Path(argv[4]).read_bytes()).astype(np.int32)
    items = []
    for t in argv[6:]:
        typ = int(t, 16)
        fs = frame_set(prog, typ)
        print(f"type {typ:02x}: {len(fs)} frames")
        for facing in (False, True):
            for k, at in enumerate(fs):
                items.append((typ, k + 1, facing, at))
    cw, ch, per = 80, 110, 16
    rows = -(-len(items) // per)
    sheet = Image.new("RGB", (cw * per, ch * max(rows, 1)), (40, 40, 60))
    dr = ImageDraw.Draw(sheet)
    for n, (typ, k, facing, at) in enumerate(items):
        cx, cy = (n % per) * cw, (n // per) * ch
        r = render(entries(pieces(prog, at), facing), cells)
        if r:
            pens, pals, left, top = r
            rgb = arc[256 + pals.astype(np.int32) * 16 + pens.astype(np.int32)].astype(np.uint8)
            img = Image.fromarray(np.dstack([rgb, np.where(pens > 0, 255, 0).astype(np.uint8)]), "RGBA")
            ax, ay = cx + 40, cy + 100
            sheet.paste(img, (ax + left, ay + top), img)
            dr.point((ax, ay), fill=(255, 0, 0))
        dr.text((cx + 2, cy + 2), f"{typ:02x}.{k}{'F' if facing else ''}", fill=(255, 255, 0))
    sheet.save(argv[5])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
