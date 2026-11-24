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

The credits' colours (V, F13a: every MAME snapshot of state 4, 7-48, equals the table drawn with these pens, the
text at x 152-247 and the window's line L showing the column's line s + L, s = (f - 1119) / 2 - 192): pen 1
(34, 195, 90), pen 3 (0, 123, 34), pen 2 (230, 17, 56: the (R), (C) and "1988" glyphs), pen 6 (34, 195, 56), pen 4
and 0 black; no colour by row.

The MSX (SCREEN 5, 16 colours; F13a's refit): entry 0 black (the background and the car's windows, left out by
its TIMP copy); the credits' colours by the user's rule (pen 6 shares pen 1's entry); RoboCop's helmet ramp kept:
the car's low-chroma colours (C < 10) each to its own 3-bit grey by the rule, at most HELMET of them (the lightest,
its highlights, always kept); his face's browns (the car's colours of C >= 10, at most SKIN); the car's opaque blacks a second black entry (the TIMP copy leaves 0 out); the rest a
k-means fit (tools/msxfront.py kmeans_pal) of the colours the fixed entries do not hold: the car's, and the
skyline's over its whole strip (every place the slide shows). Each arcade colour then takes its entry by the
user's rule (tools/look67.py).

Writes <out>/ending.png (MAME's frames beside the MSX's at 2x: the picture and the credits' column at frames 1310
and 3290; the skyline strip), ending.txt (the palette, the colour shifts, the credits' check, the costs) and,
kept out of git with build/, credits.txt (the decoded rows). With --rom DIR, the ROM's data (msx/far13.asm):
DIR/ending.bin (blob END: the strip's two 256 x 128 halves, then the car and the glyph atlas, 144 x 160, 72 bytes
a line) and DIR/ending_tab.inc (the palette, the copies' slabs, the credits' rows). --portline "A|B" types up to
eight rows of 12 characters of the port's own after the arcade's credits, every other row ("" a blank one;
the Makefile's ENDING_PORTLINE: the fan-port line and the port's author, the user's choice of 2026-11-24).

usage: msxending.py <set.zip> <maincpu.bin> <pal.bin> <palx.bin> <ending snap dir> <out dir> [--rom DIR]
       [--portline TEXT]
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
PENS = {1: (34, 195, 90), 3: (0, 123, 34), 2: (230, 17, 56), 6: (34, 195, 56)}   # the credits' pens (V, F13a)
TEXT_X, WIN_Y, WIN_H = 152, 56, 128         # the text's x, the window's first line on MAME's frame, its lines
S0 = -192                                   # the column's line at the window's top when state 4 starts (V)
HELMET = 4                                  # RoboCop's helmet ramp: at most 4 greys
SKIN = 2                                    # his face: at most 2 browns
SNAP_PIC = "0007.png"
CHECKS = ((1310, "0007.png"), (3290, "0040.png"))   # the preview's frames (MAME snapshots of the dossier's run)
MSX_Y = -14                                 # MAME's line y shows on the MSX's line y - 14 (240 -> 212, centred)
CW = 12                                     # characters a row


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


def col_at(f: int) -> tuple[int, int]:
    """(s, sx) at arcade frame f of state 4 or 5: the credits' line at the window's top, the skyline's x (V)."""
    s = S0 + max(0, min(f, 3823) - 1119) // 2
    sx = max(0, min(f, 3950) - 1120) // 2
    return s, sx % 512


def rule3(c) -> tuple[int, int, int]:
    """An arcade colour's 3-bit colour by the user's rule."""
    grid = np.array([(r, g, b) for r in range(8) for g in range(8) for b in range(8)])
    return tuple(int(v) for v in grid[int(look67.cost(np.array([c]), grid * 255 // 7).argmin())])


def fit(car_cols, car_cnt, cols, counts, weight):
    """The 16 entries (3-bit RGB) and their roles: 0 black, the credits', the helmet's greys, the car's black, the
    k-means rest."""
    entries, roles = [(0, 0, 0)], ["black"]
    for p in (1, 3, 2):
        t = rule3(PENS[p])
        if t not in entries:
            entries.append(t)
            roles.append(f"credits pen {p}")
    L = look67.lab(car_cols.astype(float))
    chroma = np.hypot(L[:, 1], L[:, 2])
    grey = (chroma < 10) & (L[:, 0] >= 8)
    want = {}
    for c, n in zip(car_cols[grey], car_cnt[grey]):
        t = rule3(c)
        want[t] = want.get(t, 0) + int(n)
    light = max(want, key=lambda t: sum(t))
    keep = sorted(want, key=lambda t: (t != light, -want[t]))[:HELMET]
    for t in sorted(keep, key=sum):
        if t not in entries:
            entries.append(t)
            roles.append("helmet")
    skin = {}                                   # (his face: the car's warm colours, C >= 10, at most SKIN entries)
    for c, n, l_, ch in zip(car_cols, car_cnt, L, chroma):
        if ch >= 10 and l_[0] >= 8:
            t = rule3(c)
            skin[t] = skin.get(t, 0) + int(n)
    for t in sorted(skin, key=lambda t: -skin[t])[:SKIN]:
        if t not in entries:
            entries.append(t)
            roles.append("face")
    entries.append((0, 0, 0))
    roles.append("car black")
    fixed = np.array(entries) * 255 // 7
    la, lf = look67.lab(cols.astype(float)), look67.lab(fixed[1:].astype(float))
    near = np.sqrt(((la[:, None] - lf[None]) ** 2).sum(-1)).min(1) < 8
    rest = ~near
    km = kmeans_pal(np.repeat(cols[rest], np.minimum(counts[rest], 400), axis=0).astype(np.uint8), 16 - len(entries))
    nfix = len(entries)
    for t in km:
        if t in entries:
            continue
        entries.append(t)
        roles.append("fit")
    entries, roles = entries[:16], roles[:16]
    # then each fitted entry in turn the 3-bit colour that lowers the rule's cost most (the pixels as shown: the
    # strip's weighed by 144 / 512, the share of it the windows show at once), until none changes
    grid = [(r, g, b) for r in range(8) for g in range(8) for b in range(8)]
    cg = look67.cost(cols, np.array(grid) * 255 // 7)
    idx = [grid.index(t) for t in entries[1:]]
    for _ in range(6):
        moved = False
        for j in range(nfix - 1, len(idx)):
            others = cg[:, [k for n_, k in enumerate(idx) if n_ != j]].min(1)
            tot = (weight[:, None] * np.minimum(others[:, None], cg)).sum(0)
            tot[[k for n_, k in enumerate(idx) if n_ != j]] = np.inf
            tot[0] = np.inf
            b = int(tot.argmin())
            if b != idx[j] and tot[b] < tot[idx[j]] - 1e-6:
                idx[j], moved = b, True
        if not moved:
            break
    entries = entries[:1] + [grid[k] for k in idx]
    return entries, roles


def main(argv):
    rom_dir, portline = None, ""
    if "--rom" in argv:
        i = argv.index("--rom")
        rom_dir = Path(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    if "--portline" in argv:
        i = argv.index("--portline")
        portline = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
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

    # the car's place: its opaque pixels against MAME's frame
    best = None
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
    xs_all = (wx[None, :] + np.arange(512)[:, None]) % 512
    for sy in range(0, 256 - bh + 1):
        h = (sky[sy + wy[None, :], xs_all] == want[None]).all(-1).mean(1)
        i = int(h.argmax())
        if best is None or h[i] > best[0]:
            best = (float(h[i]), i, sy)
    _, sx, sy = best
    c = np.roll(sky[sy:sy + bh], -sx, axis=1)[:, :bw]
    hit2 = (c[win] == target[win]).all(-1).mean()
    rep.append(f"tile route vs MAME frame 1310 (x 0-143, y 56-183): the car's pixels {100 * hit:.1f} % equal at "
               f"page ({ox}, {oy}); the skyline's behind the windows {100 * hit2:.1f} % equal at x {sx}, y {sy} "
               f"(col_at(1310)'s x: {col_at(1310)[1]})")
    strip = sky[sy:sy + bh]
    win_rows = np.nonzero(win.any(1))[0]
    # the arcade's colours: the car, the skyline over every place it slides through
    pix = np.concatenate([car_c[car_m], strip[win_rows.min():win_rows.max() + 1].reshape(-1, 3)])
    pix = pix[(pix != 0).any(1)]
    cols, counts = np.unique(pix, axis=0, return_counts=True)
    car_cols, car_cnt = np.unique(car_c[car_m], axis=0, return_counts=True)
    rep.append(f"arcade colours: {len(cols)} in the car and the whole strip's window band (black left out), "
               f"+ the credits' pens {sorted(PENS)}")
    band_c = strip[win_rows.min():win_rows.max() + 1].reshape(-1, 3)
    weight = np.array([(car_c[car_m] == c).all(-1).sum() + (band_c == c).all(-1).sum() * 144 / 512 for c in cols])
    entries, roles = fit(car_cols, car_cnt, cols, counts, weight)
    msx = np.array(entries) * 255 // 7
    car_black = roles.index("car black")
    rep.append("MSX palette: " + " ".join(f"{r}{g}{b}" for r, g, b in entries) + "; roles: " +
               ", ".join(f"{i} {r}" for i, r in enumerate(roles)))
    pic_ok = [i for i in range(1, 16) if i != car_black]
    ent_of = lambda rgb_: look67.match(rgb_.reshape(-1, 3), msx, pic_ok).reshape(rgb_.shape[:2])
    near_black = lambda rgb_: look67.lab(rgb_.reshape(-1, 3).astype(float))[:, 0].reshape(rgb_.shape[:2]) < 3
    # the car: its opaque pixels (near-black ones to the car's black entry), the windows 0
    car_e = np.where(car_m, np.where(near_black(car_c), car_black, ent_of(car_c)), 0)
    strip_e = np.where((strip != 0).any(-1), ent_of(strip), 0)
    msx_pic = np.where(car_m, car_e, np.roll(strip_e, -sx, axis=1)[:, :bw])
    arc_pic = np.where(car_m[..., None], car_c, np.roll(strip, -sx, axis=1)[:, :bw])
    rep.append("the picture: " + look67.pixel_shift(arc_pic, msx[msx_pic], (arc_pic != 0).any(-1))["text"])
    rep.append("the car alone: " + look67.pixel_shift(car_c, msx[car_e], car_m)["text"])
    band = strip[win_rows.min():win_rows.max() + 1]
    rep.append(f"the strip's window band (512 x {len(band)}): " + look67.pixel_shift(
        band, msx[strip_e[win_rows.min():win_rows.max() + 1]], (band != 0).any(-1))["text"])
    helmet = [i for i, r in enumerate(roles) if r == "helmet"]
    grey_px = {i: int((car_e == i).sum()) for i in helmet}
    rep.append("the helmet's greys (entry: car pixels): " + ", ".join(
        f"{i} {''.join(map(str, entries[i]))}: {grey_px[i]}" for i in helmet))
    pen_e = {p: int(look67.match(np.array([PENS[p]]), msx, [i for i, r in enumerate(roles) if r.startswith("credits")])[0])
             for p in PENS}
    pen_e[4] = pen_e[0] = 0
    rep.append("the credits' pens: " + "; ".join(f"pen {p} {PENS[p]} -> {pen_e[p]} {''.join(map(str, entries[pen_e[p]]))}"
                                                  for p in sorted(PENS)))

    # the credits: rows, the port's line, the glyphs drawn with their pens
    rom = char_ROM(zip_path)
    rows = credits(prog)
    text = [("".join(show(ord(ch)) for ch in t), a) for t, a in rows]
    (out / "credits.txt").write_text("\n".join(f"{i:3d} {a:02X} |{t}|" for i, (t, a) in enumerate(text)) + "\n")
    H = 8 * len(rows)
    col_pen = np.zeros((H, 8 * CW), np.int64)
    for i, (t, a) in enumerate(rows):
        for j, ch in enumerate(t):
            col_pen[8 * i:8 * i + 8, 8 * j:8 * j + 8] = char_pens(rom, ord(ch))
    # the check: every MAME snapshot of state 4 against the table drawn (V when all are exact)
    log = {}
    logf = snaps.parent.parent / "log.txt"
    if logf.exists():
        for ln in logf.read_text().split("\n"):
            w = ln.split()
            if len(w) >= 4 and w[0] == "snap" and w[2] == "frame":
                log[int(w[1])] = int(w[3])
    lut = np.zeros((8, 3), np.int64)
    for p, cc in PENS.items():
        lut[p] = cc
    exact, tried, bad = 0, 0, []
    for n, f in sorted(log.items()):
        if not (1119 <= f <= 3950) or not (snaps / f"{n:04d}.png").exists():
            continue
        im = np.asarray(Image.open(snaps / f"{n:04d}.png").convert("RGB")).astype(np.int64)
        got = im[WIN_Y:WIN_Y + WIN_H, TEXT_X:TEXT_X + 8 * CW]
        s = col_at(f)[0]
        lines = np.arange(WIN_H) + s
        ok = (lines >= 0) & (lines < H)
        exp = np.zeros((WIN_H, 8 * CW, 3), np.int64)
        exp[ok] = lut[col_pen[lines[ok]]]
        tried += 1
        if (exp == got).all():
            exact += 1
        else:
            bad.append((f, int((exp != got).any(-1).sum())))
    rep.append(f"credits ({len(rows)} rows, {sum(1 for t, _ in rows if t)} with text) against MAME's snapshots of "
               f"states 4-5: {exact} of {tried} exact (s = (f - 1119) / 2 - 192){'; differing: ' + str(bad) if bad else ''}")
    # the port's line: up to three rows after the arcade's last name, before THE END (off by default)
    port_rows = portline.split("|")[:8] if portline else []     # (UX1b: "" a blank row between two groups)
    enc = lambda ch: (0x90 + ord(ch) - 97) if "a" <= ch <= "z" else ord(ch)
    if port_rows:
        end_row = next(i for i, (t, _) in enumerate(text) if t.strip() == "THE")
        last = max(i for i, (t, _) in enumerate(rows) if t and i < end_row)
        at = last + 1 + max(1, (end_row - last - 1 - 2 * len(port_rows) + 1) // 2)
        assert at + 2 * len(port_rows) - 2 < end_row, "the port's line reaches THE END"
        for k, r in enumerate(port_rows):
            if not r.strip():
                continue
            r = r[:CW].center(CW)
            assert not rows[at + 2 * k][0], "the port's line over a credit"
            rows[at + 2 * k] = ("".join(chr(enc(ch)) for ch in r), 0)
        rep.append(f"the port's line: rows {at}-{at + 2 * len(port_rows) - 2}: {port_rows}")
    else:
        rep.append("the port's line: none (--portline; the user's call)")
    glyphs = sorted({ch for t, _ in rows for ch in t if ch != " "})
    assert len(glyphs) <= 64, "the atlas holds 64 glyphs"
    atlas = np.zeros((32, 144), np.int64)
    for k, ch in enumerate(glyphs):
        g = np.array(char_pens(rom, ord(ch)))
        atlas[8 * (k // 16):8 * (k // 16) + 8, 8 * (k % 16):8 * (k % 16) + 8] = np.vectorize(pen_e.get)(g)

    # the copies (F13a, measured on openMSX's V9938, display on, sprites off: HMMM 4.6 us a byte, LMMM 6.3 us a
    # pixel; the Z80's set-up of a skyline copy about 280 us, of a car copy 110 us, a precomputed block): the skyline by HMMM in rectangles of window pixels (x even: bytes), then
    # the car's pixels those rectangles cover by LMMM TIMP; the rows in bands by a least-time partition, each
    # band's rectangles the union of its rows' window runs (gaps under GAP pixels bridged)
    US_B, US_P, US_C, US_T, GAP = 4.6, 6.3, 280.0, 110.0, 6
    y_lo = int(win_rows.min())
    nr = int(win_rows.max()) + 1 - y_lo
    assert list(win_rows) == list(range(y_lo, y_lo + nr)), "the window rows in one band"

    def spans(cols, gap):
        """Column intervals [a, b) of the True columns, gaps under gap bridged."""
        xs = np.nonzero(cols)[0]
        out = []
        for x in xs:
            if out and x - out[-1][1] < gap:
                out[-1][1] = x + 1
            else:
                out.append([x, x + 1])
        return out

    def band(i, j):
        """The rows i..j-1 (of the window band): (time in us, sky rects, car rects)."""
        rows_ = slice(y_lo + i, y_lo + j)
        sky_r, car_r, t = [], [], 0.0
        for a, b in spans(win[rows_].any(0), GAP):
            a, b = a & ~1, min(144, (b + 1) & ~1)
            sky_r.append((a, y_lo + i, b - a, j - i))
            t += US_C + (b - a) * (j - i) / 2 * US_B
            inside = car_m[rows_, a:b]
            for c0, c1 in spans(inside.any(0), GAP):
                ys = np.nonzero(inside[:, c0:c1].any(1))[0]
                car_r.append((a + c0, y_lo + i + int(ys.min()), c1 - c0, int(ys.max()) + 1 - int(ys.min())))
                t += US_T + (c1 - c0) * (ys.max() + 1 - ys.min()) * US_P
        return t, sky_r, car_r
    best_c = [0.0] + [float("inf")] * nr
    cut = [0] * (nr + 1)
    for j in range(1, nr + 1):
        for i in range(max(0, j - 48), j):
            c_ = best_c[i] + band(i, j)[0]
            if c_ < best_c[j]:
                best_c[j], cut[j] = c_, i
    sky_ops, car_ops, j = [], [], nr
    while j:
        _, a_, b_ = band(cut[j], j)
        sky_ops[:0], car_ops[:0] = a_, b_
        j = cut[j]
    cover = np.zeros_like(win)
    for x0, y0, w_, h_ in sky_ops:
        cover[y0:y0 + h_, x0:x0 + w_] = True
    fixed = np.zeros_like(win)
    for x0, y0, w_, h_ in car_ops:
        fixed[y0:y0 + h_, x0:x0 + w_] = True
    assert not (win & ~cover).any() and not (cover & car_m & ~fixed).any(), "the copies' cover"
    assert all(w_ <= 144 and w_ % 2 == 0 and x0 % 2 == 0 for x0, _, w_, _ in sky_ops)
    sky_b = sum(w_ * h_ // 2 for _, _, w_, h_ in sky_ops)
    timp = sum(w_ * h_ for _, _, w_, h_ in car_ops)
    est = best_c[nr] / 1000 + (US_C * 2 + WIN_H * 4 * CW * US_B) / 1000
    rep.append(f"the slide's copies: {len(sky_ops)} skyline rectangles over rows {y_lo}-{y_lo + nr - 1}, {sky_b} bytes "
               f"(HMMM; a second copy where the strip's x crosses 256 or 512), {len(car_ops)} car rectangles, {timp} "
               f"pixels (LMMM TIMP); the credits' window {WIN_H} x {4 * CW} bytes (HMMM from the ring): about "
               f"{est:.1f} ms a picture on the V9938 (I: openMSX's measured rates)")

    # the MSX's frames (what the ROM shows at frame f: the picture with the skyline at sx, the column at s)
    def msx_frame(f):
        s, sx_ = col_at(f)
        fr = np.zeros((240, 256), np.int64)
        fr[56:184, 0:144] = np.where(car_m, car_e, np.roll(strip_e, -sx_, axis=1)[:, :bw])
        lines = np.arange(WIN_H) + s
        ok = (lines >= 0) & (lines < H)
        colm = np.zeros((WIN_H, 8 * CW), np.int64)
        colm[ok] = np.vectorize(pen_e.get)(col_pen[lines[ok]])
        fr[WIN_Y:WIN_Y + WIN_H, TEXT_X:TEXT_X + 8 * CW] = colm
        return fr
    sheet_rows = []
    for f, sn in CHECKS:
        if (snaps / sn).exists():
            sheet_rows.append([(f"MAME frame {f}", np.asarray(Image.open(snaps / sn).convert("RGB"))),
                               (f"MSX (SCREEN 5, 16 colours) at frame {f}", look67.rgb(msx_frame(f), msx, (0, 0, 0)))])
    sheet_rows.append([("skyline strip, arcade", strip.astype(np.uint8))])
    sheet_rows.append([("skyline strip, MSX", look67.rgb(strip_e, msx, (0, 0, 0)))])
    sheet_rows.append([("MSX palette (" + " ".join(f"{r}{g}{b}" for r, g, b in entries) + ")",
                        np.repeat(np.repeat(msx[None].astype(np.uint8), 16, 0), 16, 1))])
    look67.sheet(sheet_rows, 2, "The ending (F13a's palette): MAME beside the MSX (x2)").save(out / "ending.png")

    # costs
    car_b = 72 * 160
    rep.append(f"ROM: the strip 32768 B, the car and the atlas 144 x 160 = {car_b} B: {(32768 + car_b) / 8192:.2f} "
               f"banks; the credits' rows in the far bank; VRAM: the strip in page 2, the car at page 3's lines 0-127, "
               f"the atlas at 128-159 ({len(glyphs)} glyphs), the credits' ring at x {TEXT_X}-{TEXT_X + 8 * CW - 1}")
    if rom_dir:
        rom_dir.mkdir(parents=True, exist_ok=True)
        nib = lambda a: bytes(int(a[y, x]) << 4 | int(a[y, x + 1]) for y in range(a.shape[0])
                              for x in range(0, a.shape[1], 2))
        blk = np.zeros((160, 144), np.int64)
        blk[:128] = car_e
        blk[128:] = atlas
        blob = nib(strip_e[:, :256]) + nib(strip_e[:, 256:]) + nib(blk)
        (rom_dir / "ending.bin").write_bytes(blob)
        gi = {ch: k for k, ch in enumerate(glyphs)}
        L_ = ["; generated by tools/msxending.py: the ending's tables (msx/far13.asm)",
              f"EN_CARB:   equ {32768}            ; the car and the atlas in blob END: 160 lines of 72 bytes",
              f"EN_SKY:    equ {len(sky_ops)}",
              f"EN_CARR:   equ {len(car_ops)}",
              f"EN_ROWS:   equ {len(rows)}",
              "nd_pal:                 ; the palette: (R << 4 | B, G) an entry",
              "        db " + ",".join(f"{r << 4 | b},{g}" for r, g, b in entries),
              "nd_slab:                ; the skyline's rectangles: x, line (of the picture), width, lines",
              ] + [f"        db {x0},{y0},{w_},{h_}" for x0, y0, w_, h_ in sky_ops] + [
              "nd_carb:                ; the car's: LMMM TIMP's R#32-R#46 from page 3 into page 0 (DY's high byte + the page)",
              ] + [f"        dw {x0},{768 + y0},{x0},{42 + y0},{w_},{h_}\n        db 0,0,098h" for x0, y0, w_, h_ in car_ops] + [
              "nd_txt:                 ; each row: 1 with text",
              "        db " + ",".join("1" if any(ch != " " for ch in t) else "0" for t, _ in rows),
              "nd_rowt:                ; the credits' rows: n glyphs, then n (x, the atlas index) pairs"]
        for t, _ in rows:
            g = [(8 * j, gi[ch]) for j, ch in enumerate(t) if ch != " "]
            L_.append("        db " + ",".join([str(len(g))] + [f"{x},{k}" for x, k in g]))
        (rom_dir / "ending_tab.inc").write_text("\n".join(L_) + "\n")
        rep.append(f"ROM data: {rom_dir / 'ending.bin'} {len(blob)} B, ending_tab.inc ({len(rows)} rows)")
    (out / "ending.txt").write_text("\n".join(rep) + "\n")
    print("\n".join(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
