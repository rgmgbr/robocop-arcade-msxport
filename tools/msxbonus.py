#!/usr/bin/env python3
"""The shooting bonus round (round 3) for the MSX (step F6; msx/far9.asm): its screen, its pictures and the
arcade's tables, from MAME's capture (`make bonus BOT=0`: build/mame/bonus0) and the 68000 program.

The screen (SCREEN 5, 212 lines; the arcade's 240): the arcade's rows 24-215 (the range, 192 lines) on our
lines 8-199 (our y = the arcade's - 16); the two text rows above the range in one line of 8 (our 0-7: 1UP and
the score of row 3 left of x 96, HI of row 2 from x 96 on) and the two under it in one (our 200-207: TARGET
and POWER of row 29 left of x 160, TIME of row 28 from x 160 on); 208-211 black. The picture is MAME's frame
with no sprites (bonus.txt's "bg"), its live text cells (the score, HITS, TIME, TARGET, the POWER bar) blanked:
the port draws them.

Its palette (16 V9938 entries, 3 bits a channel): 0 black (transparent in the sprites and in the copies of
the atlas), 1 black again (the sprites' and glyphs' own black), 2-15 chosen greedily over the range's,
the texts' and the objects' colours by their pixels (CIELAB, the hue weighed double: tools/msxfront.py
dist), each colour then mapped to its nearest entry within a lightness guard (|dL| <= LGUARD when one is).

The objects (the 68000's pose tree bonus_target_poses $16EBA: family, frame, then facing; REA and MAME's
dasm of $1300C): every target (the floor targets, the plates, the window figures and the burst: families 0, 1,
2 and 4; F6c the plates, F6d 2026-11-19 the others: their lines have up to 7 colours, which F6's sprites, a
colour a line, lost) drawn by the VDP from an atlas in VRAM page 3 (LMMM with TIMP: 0 is transparent), each
pose cropped to its pixels, normal and again in palette 15 for the lock (bonus_target_sprites $1300C ORs $F000
into a piece's colour while +1 bit 6); the gun (family 3: idle, firing) and the glyphs in the same atlas. The
boxes (bonus_target_boxes $1794C, the same tree): dx, dy, half width, half height, word 4 (not 0: edge-on).

Writes <out>/bonus.bin (the blob BON: FORMAT below), bonus.inc (its equates), bonus_tab.inc (msx/far9.asm's
tables from the 68000 program: the spawners', the movers', the rules'), bonus_preview.png (MAME's frame
beside our picture as the converter models it, at 3x) and bonus_targets.png (every target's poses, normal
then locked, the arcade's beside the atlas's, 3x).

FORMAT (from the blob's start; banks of 8 KiB read at 8000h):
- BN_BG: the screen, 212 lines of 128 bytes;
- BN_ATL: the atlas, ATL_H lines of 128 bytes (the gun at (0, 0) 32x32 and (32, 0) 64x48, the glyphs from
  line 48, 32 a row; the plates' pictures beside the gun, x 96-255 of lines 0-47; the other targets' under the
  glyphs' last row, at most to line 191: the sprite tables' place);
- BN_TAB (within one bank, with the palette after it: read at 8000h): BN_BOX, the boxes, 6 bytes a pose of families 0-2 by pid (fam base
  + 2 frame + facing; dx, dy, half w, half h, edge-on, 0); BN_PT, the targets' pictures, 6 bytes by pid, then
  the 60 again locked: the atlas x, its line, width, lines, and dx, dy (signed: the picture's top left from the
  object's x and y).

usage: msxbonus.py <set .zip> <maincpu.bin> <bonus0 dir> <out dir>
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from levelmap import palette  # noqa: E402
from msxfront import dist, lab  # noqa: E402
from msxhud import char_ROM, char_pens  # noqa: E402
from obj_frames import render  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

POSES, BOXES = 0x16EBA, 0x1794C
NFRAMES = {0: 16, 1: 6, 2: 4, 3: 2, 4: 4}
FAM_BASE = {0: 0, 1: 32, 2: 44, 4: 52}          # pose ids: base + 2 frame + facing (60 in all)
NPOSES = 60
DY = 16                                         # our y = the arcade's - 16 in the range
# F6f (2026-11-22): the window figures' y 8 above the 68000's. Measured against MAME (the snapshots of a round
# with the crosshair parked), every object of the round (targets, crosshair, lock box) is drawn 8 lines lower
# than the arcade's against its screen: the poses' rows (tools/obj_frames.py, the MXC06's) count from the
# bitmap's line 0, MAME's frame (the screen's source) from its line 8, and both are mapped here with DY. In the
# windows' frames that shows (the user's report on test119: the figures out of their frames); the plates, the
# floor targets and the crosshair stay as they are (the user: "fora isso esta perfeito"). The figures' records
# (bt_rec2) carry y - WIN_DY, so their pictures, their bursts and their hit boxes move together into the
# arcade's places, and the crosshair locks them where they are seen.
WIN_DY = 8
LGUARD = 22
LOCK_PAL = 15                                   # the locked target's palette (the plates')
GL_ROWS = 5                                     # the glyphs' rows at most (32 a row, from line 48)
ATL_MAX = 192                                   # to the sprite tables' line (1E000h; the round shows no sprites)
BANK = 8192


def L(prog: bytes, a: int) -> int:
    return struct.unpack_from(">I", prog, a)[0]


def W(prog: bytes, a: int) -> int:
    return struct.unpack_from(">H", prog, a)[0]


def S(prog: bytes, a: int) -> int:
    return struct.unpack_from(">h", prog, a)[0]


def tree(prog: bytes, base: int, fam: int, frame: int, facing: int) -> int:
    return L(prog, L(prog, L(prog, base + 4 * fam) + 4 * frame) + 4 * facing)


def pieces(prog: bytes, at: int) -> list[tuple]:
    out = []
    while True:
        w0, dy, dx, w3, code, _ = struct.unpack_from(">HhhHHH", prog, at)
        if w0 == 0xFFFF or len(out) > 40:
            return out
        out.append((w0, dy, dx, w3, code))
        at += 12


def screen_from(bg: np.ndarray) -> np.ndarray:
    """Our 212 lines from the arcade's 240 (the layout above)."""
    out = np.zeros((212, 256, 3), np.uint8)
    out[0:8, :96] = bg[16:24, :96]
    out[0:8, 96:] = bg[8:16, 96:]
    out[8:200] = bg[24:216]
    out[200:208, :160] = bg[224:232, :160]
    out[200:208, 160:] = bg[216:224, 160:]
    return out


def text_y(row: int, col: int) -> int:
    """Our line of a text-layer row (and the column for rows 2, 3, 28, 29)."""
    if row in (2, 3):
        return 0
    if row in (28, 29):
        return 200
    return 8 * row - 8 - DY


def main(argv: list[str]) -> int:
    if len(argv) != 5:
        print(__doc__, file=sys.stderr)
        return 2
    zip_path, prog = argv[1], Path(argv[2]).read_bytes()
    cap, out = Path(argv[3]), Path(argv[4])
    out.mkdir(parents=True, exist_ok=True)
    rom = char_ROM(zip_path)
    cells = sprite_cells(Path(zip_path))
    pal = palette((cap / "frame_pal.bin").read_bytes(), (cap / "frame_palx.bin").read_bytes())
    log = (cap / "bonus.txt").read_text().splitlines()
    snaps = {ln.split()[1]: ln for ln in log if ln.startswith("snap")}
    bg_n = next(int(ln.split()[1]) for ln in log if ln.startswith("snap") and "bg" in ln)
    bg = np.array(Image.open(cap / "snap" / "robocop" / f"{bg_n:04d}.png").convert("RGB"))

    tpal = pal[:256].astype(int).copy()
    tpal[4] = 0                                 # (palette 0's pen 4, the texts' shadow: black; MAME's dump
                                                # caught it red, a moment of TARGET's colour cycle)

    def text_rgb(code: int, p: int) -> np.ndarray:
        """A text-layer cell: RGBA-like (alpha 0 where pen 0)."""
        pens = np.array(char_pens(rom, code))
        rgb = tpal[p * 16 + pens]
        return np.dstack([rgb, (pens > 0).astype(int)])

    # the live cells blanked: the score (row 3, cols 3-10), HITS (rows 17-18, cols 3-4), TIME (row 28, cols
    # 27-28), TARGET (row 29, cols 2-7), the POWER bar (row 29, cols 13-22)
    clean = bg.copy()
    for row, c0, c1 in ((3, 3, 11), (17, 3, 5), (18, 3, 5), (28, 27, 29), (29, 2, 9), (29, 13, 23)):
        y = 8 * row - 8
        clean[y:y + 8, 8 * c0:8 * c1] = 0
    scr = screen_from(clean)

    # --- the objects' pictures (arcade RGB, alpha)
    poses = {}
    for fam, nf in NFRAMES.items():
        for fr in range(nf):
            for fc in (0, 1):
                pens, pals, left, top = render(pieces(prog, tree(prog, POSES, fam, fr, fc)), cells)
                rgb = pal[256 + pals.astype(np.int32) * 16 + pens].astype(int)
                poses[fam, fr, fc] = (rgb, pens > 0, left, top)

    # --- the glyphs: (palette, code) in the order the code asks them
    gl = []

    def glyph(p: int, code: int) -> int:
        if (p, code) not in gl:
            gl.append((p, code))
        return gl.index((p, code))

    def text(p: int, s: str) -> list[int]:
        return [glyph(p, ord(ch)) if ch != " " else 255 for ch in s]
    texts = {
        "PLAYER": (14, 12, text(5, "PLAYER 1")), "READY": (16, 11, text(5, "GET READY!")),
        "GO": (16, 15, text(5, "GO!")), "OVER": (16, 12, text(5, "TIME OVER")),
        "TGT": (12, 8, text(5, "TARGET")), "PCT": (12, 18, text(5, "% HIT")),
        "PTS": (18, 6, text(5, "BONUS POINTS =")), "PERF": (15, 8, text(5, "PERFECT SHOOTER!")),
        "TGTH": (29, 2, [glyph(0, W(prog, 0x1310E + 6 + 2 * k) & 0xFF) for k in range(7)]),
    }
    dig5 = [glyph(5, 0x30 + d) for d in range(10)]          # TIME's digits ($12CA6: palette 5)
    dig0 = [glyph(0, 0x30 + d) for d in range(10)]          # the score's and the points' ($1329E: palette 0)
    big0 = [glyph(0, 0xAC + k) for k in range(20)]          # HITS ($12D5C: top, bottom by digit)
    big2 = [glyph(2, 0xAC + k) for k in range(20)]          # the percent (palette 2)
    bar = [glyph(4, 0x8F)] + [glyph(4, 0x64 + 8 - r) for r in range(1, 8)] + [glyph(4, 0x64)]
    assert len(gl) <= 160, len(gl)

    # --- the palette: first an entry for each object's and text's own colour (the carts' teal,
    # the flash's orange and yellow, the texts' green, white, blue and red: each group's most
    # frequent colour, its nearest V9938 colour), then the rest greedily over the screen's pixels (the range and
    # the text rows)
    levels = [round(v * 255 / 7) for v in range(8)]
    cand = np.array([(r, g, b) for r in range(8) for g in range(8) for b in range(8)])
    cl = lab(np.array([[levels[c] for c in e] for e in cand], float))

    def top(rgbs: np.ndarray, n: int = 1, sat: bool = False) -> list[tuple]:
        cols, k = np.unique(rgbs.reshape(-1, 3), axis=0, return_counts=True)
        keep = [(c, kk) for c, kk in zip(map(tuple, cols), k) if c != (0, 0, 0)
                and (not sat or max(c) - min(c) > 60)]
        return [c for c, _ in sorted(keep, key=lambda t: -t[1])[:n]]
    groups = [np.concatenate([poses[0, f, 0][0][poses[0, f, 0][1]] for f in range(5)]),
              np.concatenate([poses[1, f, 0][0][poses[1, f, 0][1]] for f in (0, 2, 4)]),
              np.concatenate([poses[4, f, 0][0][poses[4, f, 0][1]] for f in range(4)]),
              poses[3, 1, 0][0][poses[3, 1, 0][1]]]
    seeds = top(groups[0], 1) + top(groups[3], 2, True) + [(230, 142, 0)]   # (the flash's orange)
    fl = scr[150:200].reshape(-1, 3)                       # (the near floor's tans: its pixels by lightness in
    fl = fl[fl.sum(1) > 0]                                 # three, each third's mean)
    fl = fl[np.argsort(lab(fl.astype(float))[:, 0])]
    seeds += [tuple(int(v) for v in part.mean(0)) for part in np.array_split(fl, 3)]
    for p_ in (0, 5, 4, 2):
        t = np.concatenate([text_rgb(c, pp)[..., :3][text_rgb(c, pp)[..., 3] > 0] for pp, c in gl if pp == p_])
        seeds += top(t, 2 if p_ == 2 else 1)              # (palette 2: its dark red and its red)
    chosen = [0]
    for c in seeds:
        k = int(np.argmin(dist(cl, lab(np.array(c, float)))))
        if k not in chosen:
            chosen.append(k)
    src: dict[tuple, float] = {}

    def add(rgbs: np.ndarray, w: float) -> None:
        cols, n = np.unique(rgbs.reshape(-1, 3), axis=0, return_counts=True)
        for c, k in zip(map(tuple, cols), n):
            src[c] = src.get(c, 0) + w * k
    add(scr[8:200], 1.0)
    add(np.concatenate([scr[0:8], scr[200:208]]).reshape(-1, 3), 2.0)
    src.pop((0, 0, 0), None)
    keys = list(src)
    sl = lab(np.array(keys, float))
    sw = np.array([src[k] for k in keys])
    d = dist(sl[:, None, :], cl[None, :, :])               # sources x candidates
    best = d[:, chosen].min(1)
    while len(chosen) < 15:
        gain = (sw[:, None] * np.maximum(best[:, None] - d, 0)).sum(0)
        k = int(np.argmax(gain))
        chosen.append(k)
        best = np.minimum(best, d[:, k])
    for p_, c in gl:
        t = text_rgb(c, p_)
        add(t[..., :3][t[..., 3] > 0], 1.0)
    for (fam, fr, fc), (rgb, m, _, _) in poses.items():
        add(rgb[m], 1.0)
    src.pop((0, 0, 0), None)
    keys = list(src)
    entries = [cand[0], cand[0]] + [cand[k] for k in chosen[1:]]
    ent_lab = lab(np.array([[levels[c] for c in e] for e in entries], float))

    def nearest(rgb) -> int:
        q = lab(np.array(rgb, float))
        dd = dist(ent_lab[2:], q)
        ok = np.abs(ent_lab[2:, 0] - q[0]) <= LGUARD
        if ok.any():
            dd = np.where(ok, dd, 1e9)
        k = int(np.argmin(dd)) + 2
        return 1 if (dist(ent_lab[1], q) < dd[k - 2]) else k
    memo: dict[tuple, int] = {}

    def idx(rgb) -> int:
        t = tuple(int(v) for v in rgb)
        if t not in memo:
            memo[t] = 1 if t == (0, 0, 0) else nearest(t)
        return memo[t]

    # --- the screen
    bgi = np.zeros((212, 256), np.uint8)
    for y in range(212):
        for x in range(256):
            c = tuple(int(v) for v in scr[y, x])
            bgi[y, x] = 0 if c == (0, 0, 0) else idx(c)
    bg_bytes = bytes(((bgi[:, 0::2] << 4) | bgi[:, 1::2]).astype(np.uint8).ravel())

    # --- the atlas: the gun (family 3 frames 0, 1; facing 0), the glyphs
    atl = np.zeros((ATL_MAX, 256), np.uint8)
    gun = []
    for fr, x0 in ((0, 0), (1, 32)):
        rgb, m, left, top = poses[3, fr, 0]
        h, w = m.shape
        for y in range(h):
            for x in range(w):
                if m[y, x]:
                    atl[y, x0 + x] = idx(rgb[y, x])
        gun.append((x0, w, h, left, top))
    for g, (p, code) in enumerate(gl):
        t = text_rgb(code, p)
        gx, gy = (g % 32) * 8, 48 + (g // 32) * 8
        for y in range(8):
            for x in range(8):
                if t[y, x, 3]:
                    atl[gy + y, gx + x] = idx(t[y, x, :3])
    # the targets (families 0, 1, 2 and 4: the plates F6c, the others F6d): each pose cropped to its pixels, normal
    # then locked (palette 15: bonus_target_sprites ORs $F000 into a piece's colour while +1 bit 6), equal pictures
    # merged; the plates' packed by height in shelves beside the gun (x 96-255 of lines 0-47) as F6c's, the others'
    # in the atlas's first free place, line by line (beside the last glyphs, under them), tallest first
    imgs: list[np.ndarray] = []
    pent: dict[int, tuple] = {}                            # pid + NPOSES x lock: (picture, dx, dy)
    for lock in (0, 1):
        for pid in range(NPOSES):
            fam = max(f for f, b in FAM_BASE.items() if b <= pid)
            fr, fc = divmod(pid - FAM_BASE[fam], 2)
            pens, pals, left, top = render(pieces(prog, tree(prog, POSES, fam, fr, fc)), cells)
            pp = np.full_like(pals, LOCK_PAL) if lock else pals
            rgb = pal[256 + pp.astype(np.int32) * 16 + pens].astype(int)
            ys, xs = np.nonzero(pens > 0)
            y0, x0 = ys.min(), xs.min()
            pic = np.zeros((ys.max() + 1 - y0, xs.max() + 1 - x0), np.uint8)
            for y, x in zip(ys, xs):
                pic[y - y0, x - x0] = idx(rgb[y, x])
            k = next((i for i, q in enumerate(imgs) if q.shape == pic.shape and (q == pic).all()), None)
            if k is None:
                imgs.append(pic)
                k = len(imgs) - 1
            pent[pid + NPOSES * lock] = (k, left + x0, top + y0)
    plate = {k for n, (k, _, _) in pent.items() if FAM_BASE[1] <= n % NPOSES < FAM_BASE[2]}
    assert len(gl) <= 32 * GL_ROWS
    y0 = 48 + 8 * ((len(gl) + 31) // 32)
    place = {}
    shelves: list[list[int]] = []                          # the plates: [x free, line, height]
    nxt = 0
    for i in sorted((i for i in range(len(imgs)) if i in plate), key=lambda i: (-imgs[i].shape[0], -imgs[i].shape[1])):
        h, w = imgs[i].shape
        sh = next((q for q in shelves if q[2] >= h and q[0] + w <= 256), None)
        if sh is None:
            assert nxt + h <= 48, "the plates do not fit beside the gun"
            sh = [96, nxt, h]
            nxt += h
            shelves.append(sh)
        place[i] = (sh[0], sh[1])
        sh[0] += w
    occ = np.zeros((ATL_MAX, 256), bool)                   # the others: the first free place, line by line, of
    occ[:48, :96] = True                                   # the atlas's free cells (the gun, the glyphs and the
    occ[:y0 - 8, :] = True                                 # plates kept where they were), tallest first
    occ[y0 - 8:y0, :8 * (len(gl) - 32 * ((len(gl) - 1) // 32))] = True
    occ[:48, 96:] = False
    for i, (x, y) in place.items():
        occ[y:y + imgs[i].shape[0], x:x + imgs[i].shape[1]] = True
    for i in sorted((i for i in range(len(imgs)) if i not in plate), key=lambda i: (-imgs[i].shape[0], -imgs[i].shape[1])):
        h, w = imgs[i].shape
        sat = np.zeros((ATL_MAX + 1, 257), np.int32)
        sat[1:, 1:] = occ.cumsum(0).cumsum(1)
        win = sat[h:, w:] - sat[:-h, w:] - sat[h:, :-w] + sat[:-h, :-w]
        ys, xs = np.nonzero(win == 0)
        assert len(ys), "the targets' pictures do not fit in the atlas"
        y, x = int(ys[0]), int(xs[0])
        place[i] = (x, y)
        occ[y:y + h, x:x + w] = True
    for i, (x, y) in place.items():
        atl[y:y + imgs[i].shape[0], x:x + imgs[i].shape[1]] = imgs[i]
    atl_h = max(y + imgs[i].shape[0] for i, (x, y) in place.items())
    ATL_H = atl_h
    atl = atl[:ATL_H]
    atl_bytes = bytes(((atl[:, 0::2] << 4) | atl[:, 1::2]).astype(np.uint8).ravel())

    boxes = b""
    for pid in range(FAM_BASE[4]):
        fam = max(f for f, b in FAM_BASE.items() if b <= pid)
        fr, fc = divmod(pid - FAM_BASE[fam], 2)
        if fr >= NFRAMES[fam]:
            boxes += bytes(6)
            continue
        a = tree(prog, BOXES, fam, fr, fc)
        bdx, bdy, hw, hh, edge = S(prog, a), S(prog, a + 2), W(prog, a + 4), W(prog, a + 6), W(prog, a + 8)
        if W(prog, a) == 0x5555:
            boxes += bytes([0, 0, 0, 0, 1, 0])
        else:
            boxes += struct.pack("<bbBBBB", bdx, bdy, hw, hh, 1 if edge else 0, 0)
    spr = boxes                                            # the boxes, then the pictures' table
    pt_at = len(spr)
    for n in range(2 * NPOSES):
        k, dx, dy = pent[n]
        spr += struct.pack("<BBBBbb", *place[k], imgs[k].shape[1], imgs[k].shape[0], dx, dy)

    blob = bg_bytes + atl_bytes
    if len(blob) // BANK != (len(blob) + len(spr) + 32 - 1) // BANK:
        blob += bytes(-len(blob) % BANK)                   # (the tables and the palette in one bank: read at 8000h)
    tab_at = len(blob)
    blob += spr
    pal_at = len(blob)
    blob += b"".join(bytes([(int(r) << 4) | int(b), int(g)]) for r, g, b in entries)
    (out / "bonus.bin").write_bytes(blob)

    def at(off: int) -> str:
        return f"{off // BANK}*256+{off % BANK // 256}"
    eq = ["; generated by tools/msxbonus.py: the bonus round's blob BON (msx/far9.asm; offsets from the blob's start)",
          f"BN_BG:    equ 0             ; the screen: 212 lines of 128 bytes",
          f"BN_ATL:   equ {len(bg_bytes)}         ; the atlas: {ATL_H} lines (VRAM page 3)",
          f"ATL_H:    equ {ATL_H}",
          f"BN_TAB:   equ {tab_at}         ; the boxes, then the pictures' table ({len(spr)} bytes)",
          f"BN_BOX:   equ {tab_at}",
          f"BN_PT:    equ {tab_at + pt_at}         ; the targets' {len(imgs)} pictures: 6 bytes by pid + 60 locked",
          f"BN_PAL:   equ {pal_at}",
          f"BN_LEN:   equ {len(blob)}"]
    # the crosshair's lines and the lock box (pose tree $173C6, two levels: family, frame; palette 15): the
    # vertical line (family 0, its object at y 128) one column left of x over rows y - 96 .. y + 95, the
    # horizontal one (family 1) one row above y over x - 128 .. x + 127, the box (family 2, frame 1: the
    # final size) rows and columns -9 .. 7 around the crosshair
    def xh(fam: int, fr: int):
        pens, pals, left, top = render(pieces(prog, L(prog, L(prog, 0x173C6 + 4 * fam) + 4 * fr)), cells)
        ys, xs = np.nonzero(pens)
        return xs.min() + left, xs.max() + left, ys.min() + top, ys.max() + top, int(pals[pens > 0][0])
    v0, v1, vy0, vy1, lpal = xh(0, 1)
    h0, h1, hy0, hy1, _ = xh(1, 1)
    b0x, b1x, b0y, b1y, _ = xh(2, 1)
    assert v0 == v1 and hy0 == hy1 and b1x - b0x == b1y - b0y, (v0, v1, hy0, hy1)
    eq += [f"CV_DX:    equ {v0}             ; the vertical line's column from the crosshair's x",
           f"CV_Y0:    equ {128 + vy0 - DY}            ; its first line (ours), y 128 + {vy0}",
           f"CH_DY:    equ {hy0}             ; the horizontal line's row from the crosshair's y",
           f"LB_D:     equ {b0x}             ; the lock box's corner from the crosshair, its side",
           f"LB_S:     equ {b1x - b0x + 1}",
           f"BN_GREEN: equ {idx(pal[lpal * 16 + 256 + 15])}            ; their entry (palette 15's brightest pen)"]
    for k, (x0, w, h, left, top) in enumerate(gun):
        eq += [f"GUN{k}_X: equ {x0}", f"GUN{k}_W: equ {w}", f"GUN{k}_H: equ {h}",
               f"GUN{k}_DX: equ {left}", f"GUN{k}_DY: equ {top}"]
    (out / "bonus.inc").write_text("\n".join(eq) + "\n")

    # --- the tables for msx/far9.asm (the 68000's, in Z80 byte order)
    def dw(vals) -> str:
        return "        dw " + ",".join(str(v & 0xFFFF) for v in vals)

    def db(vals) -> str:
        return "        db " + ",".join(str(v & 0xFF) for v in vals)
    tab = ["; generated by tools/msxbonus.py from the 68000 program: the bonus round's tables (msx/far9.asm)"]

    def recs16(a: int, n: int, name: str, dy: int = 0) -> None:
        tab.append(f"{name}:   ; ${a:X}: flags, x, y{f' {dy:+d} (WIN_DY)' if dy else ''}, family, frame, +$14, +$16, "
                   "+$22 (words)")
        for i in range(n):
            tab.append(dw([W(prog, a + 16 * i + 2 * k) + (dy if k == 2 else 0) for k in range(8)]))
    tab.append("bt_cnt0:   ; $13CC4: the floor targets' ticks"); tab.append(dw([W(prog, 0x13CC4 + 2 * i) for i in range(10)]))
    tab.append("bt_pat0:   ; $13CD8: the pattern by the random byte & 31"); tab.append(db([W(prog, 0x13CD8 + 2 * i) for i in range(32)]))
    recs16(0x13DF0, 8, "bt_rec0")
    tab.append("bt_cnt1:   ; $13EAC: the plates' ticks"); tab.append(dw([W(prog, 0x13EAC + 2 * i) for i in range(12)]))
    recs16(0x13F18, 6, "bt_rec1")
    tab.append("bt_msk1:   ; $13FFA"); tab.append(dw([W(prog, 0x13FFA + 2 * i) for i in range(3)]))
    recs16(0x1410C, 3, "bt_rec2", -WIN_DY)
    tab.append("bt_tim2:   ; $140AA: the figures' delays by the random byte & 3, then the window")
    for i in range(4):
        tab.append(dw([W(prog, L(prog, 0x140AA + 4 * i) + 2 * k) for k in range(3)]))
    # family 0's three paths: their steps' (dx, dy) 8.8, durations, frame lists and frame routines
    paths = ((0x14270, 0x14280, 0x1428A), (0x14424, 0x14434, 0x1443E), (0x1453E, 0x1454E, 0x14558))
    for p, (dxy, dur, fl) in enumerate(paths):
        tab.append(f"bt_p{p}dxy:   ; ${dxy:X}: dx, dy a step (8.8 px a tick)")
        tab.append(dw([S(prog, dxy + 2 * k) for k in range(8)]))
        tab.append(f"bt_p{p}dur:   ; ${dur:X}: each step's ticks (step 0 unused; FFFFh: gone)")
        tab.append(dw([W(prog, dur + 2 * k) for k in range(5)]))
        for s in range(4):
            fa = L(prog, fl + 4 * s)
            n = 15 if s == 2 else 2
            tab.append(f"bt_p{p}f{s}:   ; ${fa:X}")
            tab.append(db([W(prog, fa + 2 * k) for k in range(n)]))
    kinds = [0 if L(prog, 0x142EE + 4 * s) == 0x14306 else 1 for s in range(6)]
    tab.append("bt_fkind:   ; $142EE: a step's frame routine (0: two frames every 4 ticks, 1: the growth every 8)")
    tab.append(db(kinds))
    tab.append("bt_dx1:   ; $14686: the plates' dx by size (8.8)")
    tab.append(dw([S(prog, L(prog, 0x1467A + 4 * k)) for k in range(3)]))
    tab.append("bt_lim1:   ; $146A4"); tab.append(dw([W(prog, 0x146A4 + 2 * k) for k in range(3)]))
    tab.append("bt_mska:   ; $14692"); tab.append(dw([W(prog, 0x14692 + 2 * k) for k in range(3)]))
    tab.append("bt_mskb:   ; $14698"); tab.append(dw([W(prog, 0x14698 + 2 * k) for k in range(3)]))
    tab.append("bt_msks:   ; $1469E"); tab.append(dw([W(prog, 0x1469E + 2 * k) for k in range(3)]))
    tab.append("bt_face1:   ; $14744"); tab.append(db([W(prog, 0x14744 + 2 * k) for k in range(3)]))
    tab.append("bt_edge1:   ; $1474A"); tab.append(db([W(prog, 0x1474A + 2 * k) for k in range(3)]))
    tab.append("bt_stick:   ; $13924: dx, dy by the stick (x $300 / 65536 px)")
    tab.append(dw([S(prog, 0x13924 + 2 * k) for k in range(32)]))
    tab.append("bt_burst:   ; $13A70 ticks, $13A7C live")
    tab.append(db([W(prog, 0x13A70 + 2 * k) for k in range(6)] + [W(prog, 0x13A7C + 2 * k) for k in range(6)]))
    tab.append("bt_cap:   ; $13656: the capacity's gain by the percent's tens and hundreds (BCD & 1F0h) / 16")
    tab.append(db([W(prog, 0x13656 + 2 * k) for k in range(20)]))
    tab.append("bt_tens:   ; $13516: the points by the tens digit"); tab.append(dw([W(prog, 0x13516 + 2 * k) for k in range(10)]))
    tab.append("bt_units:   ; $1352E"); tab.append(dw([W(prog, 0x1352E + 2 * k) for k in range(10)]))
    tab.append("; the texts: their row's line, x, then glyphs (255 a blank), 0FEh ends")
    for name, (row, col, g) in texts.items():
        tab.append(f"bt_tx_{name}:")
        tab.append(db([text_y(row, col), 8 * col] + g + [0xFE]))
    tab.append("bt_dig5:"); tab.append(db(dig5))
    tab.append("bt_dig0:"); tab.append(db(dig0))
    tab.append("bt_big0:"); tab.append(db(big0))
    tab.append("bt_big2:"); tab.append(db(big2))
    tab.append("bt_bar:   ; empty, 1-7 points, full"); tab.append(db(bar))
    (out / "bonus_tab.inc").write_text("\n".join(tab) + "\n")

    # --- the preview: MAME's frame (snap "state 1.0"+ a play frame with plates) beside our model of it
    pick = next(ln for ln in log if ln.startswith("snap") and ln.endswith("play") and int(ln.split()[3]) > 1400)
    sn, sf = int(pick.split()[1]), int(pick.split()[3])
    arc = np.array(Image.open(cap / "snap" / "robocop" / f"{sn:04d}.png").convert("RGB"))
    b0 = int(next(ln for ln in log if ln.startswith("snap") and "state 0.0" in ln).split()[3]) - 2
    fl = next(ln for ln in log if ln.startswith(f"f {sf - b0 - 1} "))
    model = np.array([[levels[c] for c in e] for e in entries], np.uint8)[bgi]
    for tok in fl.split()[34:]:
        slot, rest = tok.split(":")
        famfr, pos = rest.split("@")
        fam, fr, fc = (int(v) for v in famfr.split("."))
        x, y = (int(v) for v in pos.split(","))
        if fam not in FAM_BASE or x > 400:
            continue
        rgb, m, left, top = poses[fam, fr, fc]
        if int(slot) < 3:                           # (a window figure or its burst: bt_rec2's y, WIN_DY)
            y -= WIN_DY
        for yy in range(m.shape[0]):
            for xx in range(m.shape[1]):
                py, px = y + top + yy - DY, x + left + xx
                if m[yy, xx] and 8 <= py < 200 and 0 <= px < 256:
                    model[py, px] = [levels[c] for c in entries[idx(rgb[yy, xx])]]
    cx, cy = int(fl.split()[25]), int(fl.split()[27])
    green = [levels[c] for c in entries[idx((0, 230, 0))]]
    model[8:200, cx] = green
    model[cy - DY] = green
    rgb, m, left, top = poses[3, 0, 0]
    for yy in range(m.shape[0]):
        for xx in range(m.shape[1]):
            py, px = 208 + top + yy - DY, cx + left + xx
            if m[yy, xx] and py < 200:
                model[py, px] = [levels[c] for c in entries[idx(rgb[yy, xx])]]
    a3 = np.kron(arc, np.ones((3, 3, 1), np.uint8))
    m3 = np.kron(model, np.ones((3, 3, 1), np.uint8))
    sheet = np.zeros((720, 256 * 6 + 12, 3), np.uint8)
    sheet[:, :768] = a3
    sheet[(720 - 636) // 2:(720 - 636) // 2 + 636, 780:] = m3
    Image.fromarray(sheet).save(out / "bonus_preview.png")

    # the targets' sheet: each pose (pid order), normal then locked: the arcade's (left) beside the atlas's, 3x
    cel = []
    for n in range(2 * NPOSES):
        pid, lock = n % NPOSES, n // NPOSES
        fam = max(f for f, b in FAM_BASE.items() if b <= pid)
        fr, fc = divmod(pid - FAM_BASE[fam], 2)
        pens, pals, left, top = render(pieces(prog, tree(prog, POSES, fam, fr, fc)), cells)
        pp = np.full_like(pals, LOCK_PAL) if lock else pals
        rgb = pal[256 + pp.astype(np.int32) * 16 + pens].astype(np.uint8)
        a = np.zeros((36, 36, 3), np.uint8)
        b = np.zeros((36, 36, 3), np.uint8)
        for y, x in zip(*np.nonzero(pens > 0)):
            a[top + y + 18, left + x + 18] = rgb[y, x]
        k, dx, dy = pent[n]
        for y, x in zip(*np.nonzero(imgs[k])):
            b[dy + y + 18, dx + x + 18] = [levels[c] for c in entries[imgs[k][y, x]]]
        cel.append(np.pad(np.concatenate([a, np.full((36, 1, 3), 90, np.uint8), b], 1), ((2, 2), (3, 3), (0, 0))))
    rows = [np.concatenate(cel[i:i + 16], 1) for i in range(0, len(cel), 16)]
    rows[-1] = np.pad(rows[-1], ((0, 0), (0, rows[0].shape[1] - rows[-1].shape[1]), (0, 0)))
    Image.fromarray(np.kron(np.concatenate(rows, 0), np.ones((3, 3, 1), np.uint8))).save(out / "bonus_targets.png")

    errs = sorted(((float(dist(lab(np.array(k, float)), ent_lab[idx(k)])), k, src[k]) for k in keys), reverse=True)
    print(f"{out}/bonus.bin {len(blob)} bytes ({(len(blob) + BANK - 1) // BANK} banks): screen {len(bg_bytes)}, atlas "
          f"{len(atl_bytes)} ({ATL_H} lines; {len(imgs)} target pictures), tables {len(spr)}, {len(gl)} glyphs; "
          f"palette " + " ".join(f"{r}{g}{b}" for r, g, b in entries))
    print("the largest colour errors (dE, colour, weight):", "; ".join(f"{e:.0f} {k} {w:.0f}" for e, k, w in errs[:8]))
    print(f"preview: MAME snap {sn} (frame {sf}) beside the model")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
