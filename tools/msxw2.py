#!/usr/bin/env python3
"""Weapon 2's shot in MSX hardware sprites (F5's b4c; MAP2_TRUTH.md 4.9 and 2.11, W2-06).

The arcade draws his shot by its direction from shot_frames ($1583E: by weapon, by direction, by frame;
weapon 2's list $158CE, its frame the same in each of its four), palette 4, never animated:
- across, direction 4: cells $15C and $15D side by side (32 x 16): $15C from the shot's x - 16, $15D from
  its x; lines y - 8 to y + 7 (MAME's sprite RAM, build/m2/arcade/boss/stand_w2: $15D at X $1CE, $15C at
  $1DE: on screen $15C left of $15D);
- up, direction 0: the tall piece $156 over $157 (16 x 32), x - 8 to x + 7, y - 24 to y + 7;
- up-right, directions 1-3: the tall pieces $158 over $159 (from x - 16) and $15A over $15B (from x), y - 24
  to y + 7 (32 x 32: the diagonal and a few pixels of its thickness in $158 and $15B);
- the left ones (12, 13-15): the right ones' records with the cells swapped and flipped in place, which is
  their mirror about the shot's x (x - 1 | x), as weapon 0's mirrored sprites in tools/msxsprites.py.
Every record's pieces: word 0 (MXC06's, the height in bit 11), dy, dx, the palette word, the cell; a
piece's left edge at the shot's x - 16 - dx, its lower cell's top at y - 16 - dy (tools/robocop_frames.py).

On the MSX each picture is two 16 x 16 sprites (the shot's slots of a set: msx/solids.asm sd_w2draw puts
them in patterns 55 and 56, the grenade's frames 1-2, never shown since the grenade is drawn by the VDP),
one colour a line. Since b4e (W2-06) the line's colour follows the arcade's gradient, lightest at the head
(white, peach, orange) and darkest at the tail (dark red): each of palette 4's pens belongs to one of the
fire's four steps in maps 2-7's core (FIRE_STEPS: beige 654, orange 421, red 500, dark red 211; PEN_STEP),
and a line takes the step of its lightest part (line_colour: a third across, where its lines run along
the shot; a quarter up and on the diagonals, where they cross each beam and its core is one pixel of three
or four), so that the head keeps its light and the tail its dark. Across, the head's sprite
is light and the tail's dark; up and on the diagonals the colour changes row by row. (b4c chose by the
summed distance with his other shots' hand map m27.SHOTS_AS, which counts the orange and the peach as red:
a red head and a brown tail, the gradient reversed.) The two boxes are
placed where they cover the most of the picture's pixels, then on the fewest lines together (the VDP counts
a sprite on each of its 16 lines, its pixels or not: the 8-a-line limit), then hugging the pixels: all of
each picture's pixels are covered; across the two boxes share 7 lines (the shot's own), up and diagonal
none.

Outputs in <out dir>:
- w2_tab.inc (msx/solids.asm includes it): w2_tab, by kind (0 across right, 1 across left, 2 up, 3 up-right,
  4 up-left) 100 bytes: the two sprites' offsets from the shot (x, y: signed bytes; the sprite's top left,
  before the MSX's line), then their patterns (32 bytes each) and colour rows (16 each);
- w2_pv.inc (b4g, msx/solids.asm includes it): the ten pictures item D draws, 4 bpp, in msx/pvw2.inc's order
  and rows (d_rows), so that x_sd_w2pv copies them with OUTIs;
- w2.npz: the kinds' looks (palette indices) and offsets, for tools/checkframe.py;
- w2.png: each kind, the arcade's picture beside the MSX's, x6.

usage: msxw2.py <set .zip> <pal.bin> <palx.bin> <maps 2-7 .pal> <out dir>   (numpy, Pillow)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import m27  # noqa: E402
from levelmap import palette  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

PAL = 4                             # the fire's object palette
# the fire's steps in maps 2-7's core (m27.CORE), light to dark: beige 654, orange 421, red 500, dark red 211;
# palette 4's pens by step: white e6e6e6, peach e6d0b0 and e6b07b; orange e66800, dd3811; reds d01111,
# b00100; dark reds 7b0100, 470100 and the rim 220000 (b4e, W2-06)
FIRE_STEPS = (9, 12, 11, 13)
PEN_STEP = {11: 0, 10: 0, 9: 0, 8: 1, 7: 1, 6: 2, 5: 2, 4: 3, 3: 3, 2: 3, 1: 3}


def line_colour(pens: np.ndarray, part: int) -> int:
    """a sprite line's colour: the step of its lightest part (its pixels' steps light first, the one at
    1/part of them): a third across, where a line runs along the shot (its middle line red between dark
    rims in the tail's sprite), a quarter up and on the diagonals, where a line crosses each beam (its core,
    one pixel of three or four, the lightest)"""
    steps = sorted(PEN_STEP[int(p)] for p in pens)
    return FIRE_STEPS[steps[(len(steps) + part - 1) // part - 1]]
# the right-facing pictures: (cell, its top left from the shot: x, y); the left ones are their mirrors
PICTURES = {
    "across": [(0x15C, -16, -8), (0x15D, 0, -8)],
    "up": [(0x156, -8, -24), (0x157, -8, -8)],
    "upright": [(0x158, -16, -24), (0x159, -16, -8), (0x15A, 0, -24), (0x15B, 0, -8)],
}
KINDS = [("across", False), ("across", True), ("up", False), ("upright", False), ("upright", True)]
NAMES = ["across right", "across left", "up", "up-right", "up-left"]


def picture(cells: np.ndarray, name: str, mirror: bool):
    """pens (0 transparent) in a box from (x0, y0) relative to the shot"""
    parts = PICTURES[name]
    x0 = min(x for _, x, _ in parts)
    y0 = min(y for _, _, y in parts)
    w = max(x for _, x, _ in parts) + 16 - x0
    h = max(y for _, _, y in parts) + 16 - y0
    pens = np.zeros((h, w), np.uint8)
    for c, x, y in parts:
        pens[y - y0:y - y0 + 16, x - x0:x - x0 + 16] = cells[c]
    if mirror:                      # about the shot's x: column x becomes -1 - x
        pens = pens[:, ::-1]
        x0 = -(x0 + w)
    return pens, x0, y0


def cover(pens: np.ndarray):
    """two 16 x 16 boxes (top lefts in the picture's box) covering the most pixels, then sharing the
    fewest lines"""
    on = pens > 0
    h, w = on.shape
    best = None
    spots = [(x, y) for y in range(-15, h) for x in range(-15, w)]
    gain = {}
    for x, y in spots:
        m = np.zeros_like(on)
        m[max(y, 0):max(y + 16, 0), max(x, 0):max(x + 16, 0)] = True
        if (m & on).any():
            gain[(x, y)] = m & on
    keys = list(gain)
    ys, xs = np.nonzero(on)
    py0, py1, px0, px1 = ys.min(), ys.max(), xs.min(), xs.max()

    def outside(p):                 # a box's lines and columns beyond the pixels' bounding box
        return max(0, py0 - p[1]) + max(0, p[1] + 15 - py1) + max(0, px0 - p[0]) + max(0, p[0] + 15 - px1)
    def off(p, m):                  # its centre's distance to the centre of the pixels it covers (x2)
        yy, xx = np.nonzero(m)
        return abs(2 * p[0] + 15 - xx.min() - xx.max()) + abs(2 * p[1] + 15 - yy.min() - yy.max())
    for i, a in enumerate(keys):
        for b in keys[i:]:
            got = int((gain[a] | gain[b]).sum())
            share = max(0, min(a[1], b[1]) + 16 - max(a[1], b[1]))
            key = (got, -share, -outside(a) - outside(b), -off(a, gain[a]) - off(b, gain[b]))
            if best is None or key > best[0]:
                best = (key, a, b)
    (got, _, _, _), a, b = best
    return sorted([a, b], key=lambda p: (p[1], p[0])), got, int(on.sum())


def d_rows(recs: list[bytes]) -> str:
    """(b4g) w2_pv.inc: weapon 2's ten pictures for item D as 4-bpp rows, so that msx/solids.asm x_sd_w2pv
    copies them with OUTIs: picture 2 k + s (kind k's sprite s + 1), its rows with pixels in msx/pvw2.inc's
    order, 8 bytes a row (each pixel its colour row's colour, 0 none); the across kinds' sprite 2 without
    its columns 0-2, which sprite 1 covers (b4f's rule). Checks pvw2.inc's first rows and row counts, and
    that no picture crosses a 16 KB block of VRAM (the copy sets R#14 once a picture)."""
    places = [[int(v) for v in l.split(";")[0].split("db")[1].split(",")]
              for l in (Path(__file__).resolve().parent.parent / "msx" / "pvw2.inc").read_text().splitlines()
              if l.strip().startswith("db")]
    assert len(places) == 2 * len(recs) == 10, len(places)
    out = ["; generated by tools/msxw2.py: weapon 2's ten pictures for item D (msx/pvw2.inc's order and rows),",
           "; 4 bpp, 8 bytes a row: msx/solids.asm x_sd_w2pv copies them with OUTIs", "w2_pv:"]
    total = 0
    for p, (first, rows, x, line0) in enumerate(places):
        rec, s = recs[p // 2], p % 2
        pat, col = rec[4 + 32 * s:36 + 32 * s], rec[68 + 16 * s:84 + 16 * s]
        px = []
        for r in range(16):
            left = pat[r] & (0x1F if s == 1 and p // 2 < 2 else 0xFF)
            px.append([(col[r] & 15) if (left << 8 | pat[16 + r]) & (0x8000 >> u) else 0 for u in range(16)])
        used = [r for r in range(16) if any(px[r])]
        assert (used[0], used[-1] - used[0] + 1) == (first, rows), (p, used, first, rows)
        assert (line0 + first) // 128 == (line0 + first + rows - 1) // 128, p
        data = bytes(px[r][2 * i] << 4 | px[r][2 * i + 1] for r in range(first, first + rows) for i in range(8))
        out.append(f"        ; picture {p}: rows {first}-{first + rows - 1}, x {x}, lines {768 + line0 + first}-"
                   f"{768 + line0 + first + rows - 1}")
        out += ["        db " + ",".join(str(b) for b in data[i:i + 16]) for i in range(0, len(data), 16)]
        total += len(data)
    out.insert(2, f"W2PV_LEN:  equ {total}")
    return "\n".join(out) + "\n"


def main(argv: list[str]) -> int:
    if len(argv) != 6:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    cells = sprite_cells(Path(argv[1]))
    arc = palette(Path(argv[2]).read_bytes(), Path(argv[3]).read_bytes())
    raw = Path(argv[4]).read_bytes()
    msx = np.array([((raw[2 * i] >> 4) & 7, raw[2 * i + 1] & 7, raw[2 * i] & 7) for i in range(16)])
    m27.check_core(raw, argv[4])
    out = Path(argv[5])
    out.mkdir(parents=True, exist_ok=True)
    assert all(e in m27.ALLOWED for e in FIRE_STEPS)
    inc = ["; generated by tools/msxw2.py: weapon 2's shot, two sprites a picture (msx/solids.asm sd_w2draw)",
           "; by kind (0 across right, 1 across left, 2 up, 3 up-right, 4 up-left): the sprites' offsets from",
           "; the shot (x, y of each top left), their patterns (32 bytes each), their colour rows (16 each)",
           "W2_KLEN:   equ 100", "w2_tab:"]
    npz = {}
    looks = []
    recs = []
    for k, (name, mirror) in enumerate(KINDS):
        pens, x0, y0 = picture(cells, name, mirror)
        boxes, got, total = cover(pens)
        rec = bytearray()
        pats, cols, offs, msx_look = [], [], [], []
        for bx, by in boxes:
            sub = np.zeros((16, 16), np.uint8)
            ys, xs = slice(max(by, 0), by + 16), slice(max(bx, 0), bx + 16)
            part = pens[ys, xs]
            sub[ys.start - by:ys.start - by + part.shape[0], xs.start - bx:xs.start - bx + part.shape[1]] = part
            bits = (sub > 0).astype(np.uint8)
            col = bytearray(16)
            look = np.zeros((16, 16), np.uint8)
            for y in range(16):
                m = sub[y] > 0
                if m.any():
                    col[y] = line_colour(sub[y][m], 3 if name == "across" else 4)
                    look[y, m] = col[y]
            pat = bytes(int("".join(str(v) for v in bits[r, 8 * h:8 * h + 8]), 2) for h in (0, 1) for r in range(16))
            pats.append(pat)
            cols.append(bytes(col))
            offs.append((x0 + bx, y0 + by))
            msx_look.append(look)
        rec += bytes(v & 255 for o in offs for v in o) + pats[0] + pats[1] + cols[0] + cols[1]
        assert len(rec) == 100
        recs.append(bytes(rec))
        inc.append(f"        ; {NAMES[k]}: sprites at {offs[0]} and {offs[1]}, {got} of {total} pixels")
        inc += ["        db " + ",".join(str(b) for b in rec[i:i + 20]) for i in range(0, 100, 20)]
        npz[f"look{k}"] = np.stack(msx_look)
        npz[f"offs{k}"] = np.array(offs, np.int16)
        looks.append((pens, x0, y0, msx_look, offs))
        print(f"weapon 2, {NAMES[k]}: sprites at {offs[0]}, {offs[1]}; {got} of {total} pixels; colours "
              f"{list(cols[0])} | {list(cols[1])}")
    (out / "w2_tab.inc").write_text("\n".join(inc) + "\n")
    (out / "w2_pv.inc").write_text(d_rows(recs))
    np.savez_compressed(out / "w2.npz", **npz)
    # the preview: each kind, the arcade's picture (palette 4) beside the MSX's (the sprites over black)
    S, W = 6, 48
    rgb_a = arc[256 + 16 * PAL:256 + 16 * PAL + 16]
    rgb_m = (msx * 255 // 7).astype(np.uint8)
    im = Image.new("RGB", (2 * W * S + 3 * 12, len(KINDS) * (W * S + 24) + 8), (24, 24, 24))
    d = ImageDraw.Draw(im)
    for k, (pens, x0, y0, msx_look, offs) in enumerate(looks):
        top = 8 + k * (W * S + 24) + 16
        a = np.zeros((W, W, 3), np.uint8)
        m = np.zeros((W, W, 3), np.uint8)
        cx, cy = W // 2, W // 2 + 8
        h, w = pens.shape
        sub = a[cy + y0:cy + y0 + h, cx + x0:cx + x0 + w]
        sub[pens > 0] = rgb_a[pens[pens > 0]]
        for look, (ox, oy) in zip(msx_look[::-1], offs[::-1]):
            sub = m[cy + oy:cy + oy + 16, cx + ox:cx + ox + 16]
            sub[look > 0] = rgb_m[look[look > 0]]
        for col, pic in ((0, a), (1, m)):
            x = 12 + col * (W * S + 12)
            im.paste(Image.fromarray(pic).resize((W * S, W * S), Image.NEAREST), (x, top))
            d.text((x, top - 14), f"{'arcade' if col == 0 else 'MSX'}: {NAMES[k]}", fill=(220, 220, 220))
    im.save(out / "w2.png")
    print(f"{out / 'w2_tab.inc'}: {len(KINDS)} kinds, {100 * len(KINDS)} bytes; {out / 'w2.png'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
