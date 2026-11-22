#!/usr/bin/env python3
"""The ending (round 10, $1C4C0) for SCREEN 5, as a preview (LK67; docs/dossiers/F9F13_bonus2_ending.md 4.1-4.2):
the picture (the car and RoboCop over the skyline), the skyline strip and the credits' rows, read from the set and
the program at build time.

The arcade (V: REA/MAME per the dossier; the tile route checked here against MAME's frame):
- The car and RoboCop: BAC06 #1's map copied from $37638 (one 16 x 16 block of 16-px tiles, tools/levelmap.py's
  format and its "tiles1" region); the skyline: BAC06 #2's two pages from $37838 and $37A38 ("tiles2"), 512 px wide,
  seen through the car's windows (pen 0 of BAC06 #1 is transparent). MAME's frame (ending/snap/robocop/0007.png,
  frame 1310) shows the picture at x 0-143, y 56-183; the skyline slides left 1 px every 2 frames.
- The credits: table $1CCC0, a row either a single 0 word (empty) or 12 words with the character in the high byte
  (small letters from $90) and an attribute in the low byte; $FFFF ends it. The story's font (the char ROM, as
  tools/msxfront.py story_font reads it). Their colours in MAME's frames: three greens on black (V: snaps 19, 59,
  95, x 144-255); the glyphs' foreground is pens 1 and 3 (the story font's rule), their green by row inferred
  (TITLE, NAME): the dump's text palettes hold the greens at pens 1, 5 and 6, which the glyphs do not all use.

The MSX (SCREEN 5, 16 colours): entry 0 black (the background, left out by the car's TIMP copy); the credits'
greens matched first (one entry each unless the picture's own entries are within dE 6); the rest a k-means fit
(tools/msxfront.py kmeans_pal) of the picture's colours: the car's, and the skyline's over its whole strip (every
place the slide shows). Each arcade colour then takes its entry by the user's rule (tools/look67.py).

Writes <out>/ending.png (MAME's frame, the tile route's picture, the MSX's; the skyline strip; the credits' column
against MAME's), ending.txt (the palette, the colour shifts, the costs) and, kept out of git with build/,
credits.txt (the decoded rows, for the check).

usage: msxending.py <set.zip> <maincpu.bin> <pal.bin> <palx.bin> <ending snap dir> <out dir>
"""
from __future__ import annotations

import struct
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import look67  # noqa: E402
from levelmap import REGIONS, decode_tiles, palette  # noqa: E402
from msxfront import kmeans_pal  # noqa: E402
from msxhud import char_ROM, char_pens  # noqa: E402

PF1, PF2 = 0x37638, (0x37838, 0x37A38)
CREDITS = 0x1CCC0
BOX = (0, 56, 144, 128)                     # the picture on MAME's frame: x, y, w, h
COLUMN = (144, 56, 112, 136)                # the credits' column (arcade lines 64-191 shown)
GREENS = {4: (0, 123, 34), 1: (34, 195, 56), 3: (34, 195, 90)}     # the credits' pens (I) and colours (V)
TITLE, NAME = (34, 195, 90), (34, 195, 56)    # (I) the rows of attribute $2C and the others; the dark green
                                               # (0, 123, 34) MAME shows too is not placed
SNAP_PIC, SNAP_CREDITS = "0007.png", ("0019.png", "0059.png", "0095.png")


def layer(prog, files, region, ats, pal):
    """The pages at ats (16 x 16 tiles of 16 px each) side by side: (RGB, pens)."""
    parts, size, base = REGIONS[region]
    raw = bytearray(size)
    for f, off in parts:
        raw[off:off + len(files[f])] = files[f]
    tiles = decode_tiles(bytes(raw)).astype(np.int64)
    pens = np.zeros((256, 256 * len(ats)), np.int64)
    pals = np.zeros_like(pens)
    for p, at in enumerate(ats):
        for k, w in enumerate(struct.unpack_from(">256H", prog, at)):
            ty, tx = divmod(k, 16)
            y, x = 16 * ty, 256 * p + 16 * tx
            pens[y:y + 16, x:x + 16] = tiles[(w & 0xFFF) % len(tiles)]
            pals[y:y + 16, x:x + 16] = w >> 12
    return pal[base + pals * 16 + pens], pens


def credits(prog):
    """The credits' rows: [(text, attribute)] (an empty row: ("", 0))."""
    rows, a = [], CREDITS
    while True:
        w = struct.unpack_from(">H", prog, a)[0]
        if w == 0xFFFF:
            return rows
        if w == 0:
            rows.append(("", 0))
            a += 2
            continue
        ws = struct.unpack_from(">12H", prog, a)
        rows.append(("".join(chr(x >> 8) for x in ws), ws[0] & 0xFF))
        a += 24


def show(code: int) -> str:
    """A credits' character as text (small letters from $90; | (R), } (C), ~ a "1988" group)."""
    if 0x90 <= code < 0x90 + 26:
        return chr(97 + code - 0x90)
    return {0x7C: "(R)", 0x7D: "(C)", 0x7E: "~"}.get(code, chr(code) if 32 <= code < 127 else f"<{code:02X}>")


def main(argv):
    if len(argv) != 7:
        sys.exit(__doc__.rsplit("usage: ", 1)[1])
    zip_path, prog = argv[1], Path(argv[2]).read_bytes()
    pal = palette(Path(argv[3]).read_bytes(), Path(argv[4]).read_bytes()).astype(np.int64)
    snaps, out = Path(argv[5]), Path(argv[6])
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as z:
        files = {n: z.read(n) for n in z.namelist()}
    car, car_pens = layer(prog, files, "tiles1", [PF1], pal)
    sky, sky_pens = layer(prog, files, "tiles2", list(PF2), pal)
    snap = np.asarray(Image.open(snaps / SNAP_PIC).convert("RGB")).astype(np.int64)
    bx, by, bw, bh = BOX
    target = snap[by:by + bh, bx:bx + bw]
    rep = []

    # the car's place: its opaque pixels against MAME's frame (offsets around its opaque box)
    best = None                 # (every place in the page: the most opaque pixels equal to MAME's)
    for oy in range(0, 256 - bh + 1):
        for ox in range(0, 256 - bw + 1):
            m = car_pens[oy:oy + bh, ox:ox + bw] > 0
            n = int(((car[oy:oy + bh, ox:ox + bw] == target).all(-1) & m).sum())
            if best is None or n > best[0]:
                best = (n, ox, oy)
    _, ox, oy = best
    hit = (car[oy:oy + bh, ox:ox + bw] == target).all(-1)[car_pens[oy:oy + bh, ox:ox + bw] > 0].mean()
    car_c, car_m = car[oy:oy + bh, ox:ox + bw], car_pens[oy:oy + bh, ox:ox + bw] > 0
    # the skyline's place behind the windows (its x wraps at 512)
    best = None
    win = ~car_m
    wy, wx = np.nonzero(win)
    pick = np.linspace(0, len(wy) - 1, min(400, len(wy))).astype(int)
    wy, wx = wy[pick], wx[pick]
    want = target[wy, wx]
    xs_all = (wx[None, :] + np.arange(512)[:, None]) % 512            # (sx, sample)
    for sy in range(0, 256 - bh + 1):
        h = (sky[sy + wy[None, :], xs_all] == want[None]).all(-1).mean(1)
        i = int(h.argmax())
        if best is None or h[i] > best[0]:
            best = (float(h[i]), i, sy)
    _, sx, sy = best
    c = np.roll(sky[sy:sy + bh], -sx, axis=1)[:, :bw]
    hit2 = (c[win] == target[win]).all(-1).mean()
    rep.append(f"tile route vs MAME frame 1310 (x 0-143, y 56-183): the car's pixels {100 * hit:.1f} % equal at "
               f"page ({ox}, {oy}); the skyline's behind the windows {100 * hit2:.1f} % equal at x {sx}, y {sy}")
    strip = sky[sy:sy + bh]
    strip_rows = np.nonzero((sky_pens[sy:sy + bh] > 0).any(1))[0]
    arc_pic = np.where(car_m[..., None], car_c, np.roll(strip, -sx, axis=1)[:, :bw])
    # the arcade's colours: the car, the skyline over every place it slides through, the credits
    win_rows = np.nonzero(win.any(1))[0]
    pix = np.concatenate([car_c[car_m], strip[win_rows.min():win_rows.max() + 1].reshape(-1, 3)])
    pix = pix[(pix != 0).any(1)]
    cols, counts = np.unique(pix, axis=0, return_counts=True)
    rep.append(f"arcade colours: {len(np.unique(arc_pic.reshape(-1, 3), axis=0))} in MAME's picture, {len(cols)} "
               f"in the car and the whole strip's window band (black left out), + 3 greens in the credits")
    # the credits' colours: the dump's text palette whose pens show MAME's column
    rom = char_ROM(zip_path)
    rows = credits(prog)
    shown = set()
    for s in SNAP_CREDITS:
        if (snaps / s).exists():
            im = np.asarray(Image.open(snaps / s).convert("RGB"))
            shown |= {tuple(int(v) for v in c) for c in im[COLUMN[1]:COLUMN[1] + COLUMN[3],
                                                           COLUMN[0]:COLUMN[0] + COLUMN[2]].reshape(-1, 3)}
    gpens = sorted({q for t_, _ in rows for c in t_ for r in char_pens(rom, ord(c)) for q in r if q})
    ok = lambda c: tuple(int(v) for v in c) in shown or max(c) < 16          # (near black shows as black)
    score = lambda c: (0 if max(c) < 16 else 2) if ok(c) else -1            # (a green shown counts, a colour
    fits = [(sum(score(pal[16 * k + q]) for q in gpens), -k) for k in range(64)]   # not shown costs)
    nfit, kt = max(fits)
    kt = -kt
    rep.append(f"the credits' colours in MAME's column: {sorted(shown)}; the dump's palette {kt} shows "
               f"the glyph pens {gpens} as MAME shows them (score {nfit}): " +
               ", ".join(f"{q}: {tuple(int(v) for v in pal[16 * kt + q])}" for q in gpens))
    if nfit >= 2 and all(ok(pal[16 * kt + q]) for q in gpens):
        GREENS.clear()
        GREENS.update({q: tuple(int(v) for v in pal[16 * kt + q]) for q in gpens})
    # the MSX palette: 0 black, the credits' greens, a k-means fit of the rest
    greens = np.array(sorted({c for c in GREENS.values() if max(c) >= 16}))
    entries = [(0, 0, 0)]
    gsel = []
    for g in greens:                                    # the greens' 3-bit colours (the user's rule)
        grid = [(r, gg, b) for r in range(8) for gg in range(8) for b in range(8)]
        t = grid[int(look67.cost(g[None], np.array(grid) * 255 // 7).argmin())]
        if t not in gsel:
            gsel.append(t)
    km = kmeans_pal(np.repeat(cols, np.minimum(counts, 400), axis=0).astype(np.uint8), 15 - len(gsel))
    entries = [(0, 0, 0)] + km + gsel
    msx = np.array(entries[:16]) * 255 // 7
    rep.append("MSX palette: " + " ".join(f"{r}{g}{b}" for r, g, b in entries[:16]) +
               f" (0 black, 1-{len(km)} the picture's fit, {len(km) + 1}-{len(entries) - 1} the credits' greens)")
    ent_of = lambda rgb_: look67.match(rgb_.reshape(-1, 3), msx, range(1, 16)).reshape(rgb_.shape[:2])
    msx_pic = np.where((arc_pic != 0).any(-1), ent_of(arc_pic), 0)
    rep.append("the picture: " + look67.pixel_shift(arc_pic, msx[msx_pic], (arc_pic != 0).any(-1))["text"])
    band = strip[strip_rows.min():strip_rows.max() + 1]
    msx_band = np.where((band != 0).any(-1), ent_of(band), 0)
    rep.append(f"the strip (512 x {len(band)}): " + look67.pixel_shift(band, msx[msx_band], (band != 0).any(-1))["text"])
    gmap = {p: (int(look67.match(np.array([c]), msx, range(1, 16))[0]) if max(c) >= 16 else 0) for p, c in GREENS.items()}
    rep.append("the credits: " + "; ".join(f"pen {p} {GREENS[p]} -> {gmap[p]} {''.join(map(str, entries[gmap[p]]))}"
                                            for p in GREENS if max(GREENS[p]) >= 16))
    # the credits' column, the arcade's and the MSX's, from the table and the char ROM
    text = [("".join(show(ord(c)) for c in t), a) for t, a in rows]
    (out / "credits.txt").write_text("\n".join(f"{i:3d} {a:02X} |{t}|" for i, (t, a) in enumerate(text)) + "\n")
    cmap = {c: int(look67.match(np.array([c]), msx, range(1, 16))[0]) for c in (TITLE, NAME)}
    col_arc = np.zeros((8 * len(rows), 96, 3), np.int64)
    col_msx = np.zeros((8 * len(rows), 96), np.int64)
    used = set()
    for i, (t, a) in enumerate(rows):
        for j, ch in enumerate(t):
            g = char_pens(rom, ord(ch))
            for y in range(8):
                for x in range(8):
                    p = g[y][x]
                    if p:
                        used.add(p)
                    if p in (1, 3):     # (the story font's foreground: tools/msxfront.py story_font)
                        c = TITLE if a == 0x2C else NAME
                        col_arc[8 * i + y, 8 * j + x] = c
                        col_msx[8 * i + y, 8 * j + x] = cmap[c]
    text_rows = sum(1 for t, _ in rows if t)
    rep.append(f"credits: {len(rows)} rows ({text_rows} with text), pens used {sorted(used)}; glyphs "
               f"{len({c for t, _ in rows for c in t})} distinct")
    # costs (I: raw 4 bpp; the tile form would be smaller)
    car_b, band_b = bw * bh // 2, 512 * len(band) // 2
    rep.append(f"cost: the car {car_b} B (+ its mask: TIMP needs none), the strip 512 x {len(band)} = {band_b} B, the "
               f"credits' table {2 * len(rows) + 22 * text_rows} B and glyphs {8 * 4 * len({c for t, _ in rows for c in t})} B: "
               f"{(car_b + band_b) / 8192:.1f} banks raw; VRAM: the strip in pages 2-3 (2 x 256 x {len(band)}), the car "
               f"in a hidden page's {bw} x {bh}")
    # the sheet
    k = len(rows) // 4 + 1
    cols_a = [look67.rgb(np.zeros((1, 1), int), msx)]
    parts_a, parts_m = [], []
    for c in range(4):
        sl = slice(8 * k * c, 8 * k * (c + 1))
        parts_a.append((f"arcade rows {k * c}-{min(k * (c + 1), len(rows)) - 1}", col_arc[sl].astype(np.uint8)))
        parts_m.append(("MSX", look67.rgb(col_msx[sl], msx, (0, 0, 0))))
    mame_cols = [(f"MAME {s}", np.asarray(Image.open(snaps / s).convert("RGB"))[COLUMN[1]:COLUMN[1] + COLUMN[3],
                                                                                 COLUMN[0]:COLUMN[0] + COLUMN[2]])
                 for s in SNAP_CREDITS if (snaps / s).exists()]
    look67.sheet([[("MAME frame 1310", snap.astype(np.uint8)), ("arcade: the tile route", arc_pic.astype(np.uint8)),
                   ("MSX (SCREEN 5, 16 colours)", look67.rgb(msx_pic, msx, (0, 0, 0)))],
                  [("skyline strip, arcade", band.astype(np.uint8))],
                  [("skyline strip, MSX", look67.rgb(msx_band, msx, (0, 0, 0)))],
                  [("MSX palette", np.repeat(np.repeat(msx[None].astype(np.uint8), 16, 0), 16, 1))],
                  mame_cols + parts_a[:2] + parts_m[:2], parts_a[2:] + parts_m[2:]],
                 2, "The ending: the picture, the skyline strip, the credits (x2)").save(out / "ending.png")
    (out / "ending.txt").write_text("\n".join(rep) + "\n")
    print("\n".join(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
