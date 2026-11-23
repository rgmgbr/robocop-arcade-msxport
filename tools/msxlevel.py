#!/usr/bin/env python3
"""A stage's joined play field converted for the MSX (M1 of docs/PORT_PLAN.md): SCREEN 5 tiles, map
and joint palette, in robocop2's formats (its tools/msxconv.py), for its tile and scroll engines.

Input: the joined picture of tools/levelmap.py (the front over the back, no parallax) and the
stage's palette RAM dump.

- The joint palette, fitted in CIELAB (the user's rule, 2026-11-06: no grotesque hue swaps):
  - RoboCop's colours sit at the OR-closed indices 1-7, the background may use all 16. The
    entries are optimised together: every entry moves to the weighted mean of the colours it
    serves, RoboCop's 15 sprite-palette pens (palette 0, 3 bits a channel) restricted to 1-7.
  - The picture's colours weigh the square root of their counts (COUNT_POWER), so small, vivid
    details keep an entry.
  - Swap refinement: a free entry is replaced by one of the worst-served colours whenever that
    lowers the total weighted error. This frees near-duplicate dark entries for hues such as the
    sky's. RoboCop's colours weigh ROBO_WEIGHT times his share of the screen; this will be refined
    with his frames in M2.
- Stage 1's palette is fixed: R3 (STAGE1_PAL; docs/CHARACTERS_FIRST.md, the user's decision of
  2026-11-15 on cf1's previews; cf3a builds it). RoboCop's entries 1-7 (ROBO_SET: his OR colours, the
  order a search over his 2882 distinct box lines found, 2026-11-07), the red 500 at 9 (his flash's,
  the shots', the explosions', the car light's), his flash's 430 and 443 at 13 and 14 and the hit
  flash's green 141 at 15 as before; entries 0, 8 and 10 for the characters (the dark red-brown 310,
  the thugs' dark olive 221 and their orange 421: cf1's greedy choice over their colours as the screen
  shows them); 11 and 12 fitted to the scenery with those fixed (cf1's joint_palette run: 344, 210).
  Before R3 the palette was the joint fit's with ROBO_SET and a near-black red at 10 (the frozen
  `110 000 321 555 012 111 222 333 344 500 100 010 210 430 443 330`, its 15 shown 141). The scenery
  is mapped as --pal maps it (the nearest of entries 0-14, the lightness guard of 20), but for
  STAGE1_ON15: the arcade colours the frozen palette put on 15 (the FOXY LADY sign's letters, the
  beads of MADE THE AMERICAN WAY, a few olive-green details: 0.4 % of the picture) keep entry 15, the
  hit flash's green, as before (the user's condition with R3: the letters keep their green).
- The props layers, when given (tools/levelprops.py: the stage's still objects, such as stage 1's
  police car; one for the V9938, one for the V9958), go over the picture after the palette is
  fitted: the palette is the scenery's alone (frozen), the props take its nearest colours. A
  prop's animated part (<props>_anim.png and .txt: stage 1's roof light) goes in its first phase;
  each phase's cells, converted the same way, go to <name>.anim (V9938) and <name>.anim58 (V9958): a
  line "col row cols rows ticks phases", then a line a phase, its cells' 128 bytes in hex.
- The map is the V9938's picture; the V9958's cells that differ (its props elsewhere) are listed in
  <name>.v58 ("col row tile" lines), their tiles added to the set: the engine patches its map in RAM.
  The stage's stacks of crates (<props>_crates.txt and .png, tools/levelprops.py): each state's cells,
  over the scenery and converted the same way, their tiles added to the set: <name>.crates ("stack c0
  r0 cols rows", "crate x y type becomes" lines, then "state s tiles..." in the cells' order).
  Maps 2-7's solids by object and cell (<props>_solids.txt and .png, tools/levelprops.py; F5's b4b):
  each cell's pictures over the scenery, converted the same way, their tiles added to the set:
  <name>.solids (the "obj" lines as they are, then "cell col row k1 k2 tiles..."). A solid's own greens
  keep their hue (solid_idx, F5's b4c): entry 15 when the palette's is green, a lightness move of up to
  30 rather than a hue swap (map 2's weapon 1 pickup and its crate's panel: the arcade's green frame).
- The picture is mapped to the palette (nearest colour, no dithering) and cut into 16x16 tiles;
  identical tiles are stored once.
- SHOW_SET: entries the MSX shows in another colour than the fit's (<name>.show.pal), every
  picture keeping its pixels on them (stage 1's 15, the hit flash's green: with R3 the palette holds
  it already, and stage1.show.pal equals stage1.pal; the file stays for its readers).
- --pal FILE (maps 2-7 for now, 2026-11-11: the enemies' and ED-209's pictures were converted against
  stage 1's 16 colours, so every map uses them until each map gets its own): no fit; all 16 entries
  are FILE's colours (a .pal, V9938 format), and the scenery's pixels take the nearest of entries
  0-14: never 15 (FLASH_ENTRY), which the MSX shows as the hit flash's green, and among them only
  those within 20 of its CIELAB lightness when there is one (--lguard N changes the 20, 0 turns
  it off): with stage 1's colours, map 6's olive walls went to a near-black olive (L 36 -> 14) and
  map 5's blue sky to a navy (L 43 -> 14) without it; with it they are greys. <name>.pal is FILE;
  FILE's sibling .show.pal, when there is one, becomes <name>.show.pal. The report adds the area
  whose lightness moves more than 20 (CIELAB L) and whose hue turns more than 45 degrees (both
  colours with a chroma over 12): the colour swaps to look at.
- --m27 N (maps 2-7's own palettes, tools/m27.py; docs/FULL_PORT_PLAN.md 8.6: option A with red): as
  --pal with map N's palette (m27.PALETTES[N]: <name>.pal is that palette, there is no .show.pal: its
  entry 15 is the hit flash's green already) and, where the map has a police car, the light's hand map
  (m27.LIGHT[N]; --light "R,G,B=E;R,G,B=E" gives one by hand): an arcade colour of the light's own
  pixels (the animated part's, in every phase) takes that entry instead of its nearest. The props
  layers must then be given, drawn with the map's own palette dump (tools/levelprops.py with
  build/mame/stagepal<N>): the conversion stops when a colour of the hand map is in none of the light's
  phases (stage 1's dump holds the middle red as (123, 0, 1), maps 2-7's as (123, 1, 0): with the wrong
  dump the hand map would do nothing). The report adds the scenery alone without its pure black (its
  mean dE, the area over 15 and 25, its tiles), the figures docs/FULL_PORT_PLAN.md 8.6 quotes.

Outputs in <out>:
- <name>.til: N x 128 bytes, 2 pixels a byte, high nibble = left pixel;
- <name>.map: rows x columns little-endian words, the tile index of each cell, row by row;
- <name>.pal: 16 colours in V9938 palette format (2 bytes: R<<4 | B, G; 3 bits each), the fit's;
- <name>.show.pal: the same as the MSX shows them (SHOW_SET), when the stage has any;
- <name>.png: the converted stage as the MSX would show it.

usage: msxlevel.py <joined.png> <pal.bin> <palx.bin> <out dir> <name> [props.png props58.png] [--pal FILE | --m27 N] [--lguard N] [--light R,G,B=E;...]    (needs numpy and Pillow)
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import m27  # noqa: E402


def to3(c: np.ndarray) -> np.ndarray:
    return np.rint(c.astype(np.float64) * 7 / 255).astype(np.int64)


def lab(rgb8: np.ndarray) -> np.ndarray:
    """sRGB (0-255) to CIELAB (D65)."""
    c = np.asarray(rgb8, np.float64) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ m.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


# Distances in CIELAB with hue and chroma (a, b) weighing more than lightness: a colour may come out a
# little lighter or darker, but its hue must hold (beige must not turn pink, green not black).
LAB_W = np.array([1.0, 1.6, 1.6])
GRID = np.array([(r, g, b) for r in range(8) for g in range(8) for b in range(8)], np.int64)
GRID_LAB = lab(GRID * 255.0 / 7)
ROBO_WEIGHT = 4  # RoboCop's colours count this many times his share of the screen (about 1/16)
ROBO_SET = {     # entries 1-7 in order (3-bit R, G, B): his OR colours, see the docstring
    "stage1": [(0, 0, 0), (3, 2, 1), (5, 5, 5), (0, 1, 2), (1, 1, 1), (2, 2, 2), (3, 3, 3)],
}
STAGE1_PAL = "310 000 321 555 012 111 222 333 221 500 421 344 210 430 443 141"   # R3, see the docstring
STAGE1_ON15 = {  # the arcade colours stage 1's frozen palette put on entry 15 (its olive 330, shown as
    (1, 123, 1), (90, 90, 1), (90, 104, 1), (104, 104, 17),        # the hit flash's green 141): they keep
    (104, 142, 1), (123, 123, 56), (142, 142, 56), (195, 195, 104),  # it under R3 (the FOXY LADY letters)
}
FLASH_ENTRY = 15  # the hit flash's entry (msx/equ.inc FLASH_COL) and its green (SHOW_SET's stage 1)
FLASH_GREEN = (1, 4, 1)
SHOW_SET = {     # entries shown in another colour than the fit's, the pictures' pixels kept on them
    # (<name>.show.pal; tools/mkrom.py and tools/checkframe.py take it, the sprite converters match
    # against the fit's .pal): stage 1's 15, the hit flash's entry (msx/equ.inc FLASH_COL), from the
    # olive 330 to the arcade's flash green, 141 (shown 151 under the default grade): the user's choice
    # on build/msx/ROBOCOP_ARCADE_flash_options.png, 2026-11-08; the scenery's olive details on it
    # (0.37 % of stage 1: the FOXY LADY sign's letters, the beads of MADE THE AMERICAN WAY) and a few
    # pixels of some enemies' pictures show it too
    "stage1": {15: (1, 4, 1)},
}
COUNT_POWER = 0.5  # the picture's colours weigh count ** COUNT_POWER (0.5: small vivid details count)


def dist(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Weighted squared CIELAB distances between colour sets a (n, 3) and b (m, 3), both in Lab."""
    return (((a[:, None, :] - b[None]) ** 2) * LAB_W).sum(-1)


def snap(lab_c: np.ndarray) -> np.ndarray:
    """The nearest MSX colours (3-bit grid indices into GRID) to Lab colours."""
    return dist(lab_c, GRID_LAB).argmin(1)


def robocop_colours(pal: bytes, palx: bytes) -> np.ndarray:
    """Sprite palette 0 (RoboCop's), pens 1-15, as 8-bit RGB."""
    main = struct.unpack(">1024H", pal)
    ext = struct.unpack(">1024H", palx)
    return np.array([(main[i] & 0xFF, main[i] >> 8, ext[i] & 0xFF) for i in range(257, 272)], np.float64)


def error(pal_g: np.ndarray, src: np.ndarray, w: np.ndarray, robo: np.ndarray, rw: np.ndarray) -> float:
    pl = GRID_LAB[pal_g]
    return float((dist(src, pl).min(1) * w).sum() + (dist(robo, pl[1:8]).min(1) * rw).sum())


def joint_palette(picture: np.ndarray, robo_rgb: np.ndarray, fixed: dict[int, int] | None = None) -> np.ndarray:
    """16 MSX colours (indices into GRID): RoboCop's 15 pens may only use entries 1-7, the
    picture's colours all 16. Weighted k-means in CIELAB (centres snapped to the MSX grid), then
    single-entry swaps over all 512 MSX colours while they lower the total error. Entries in
    `fixed` (index: GRID index) never move: the other stages keep stage 1's 1-7 (RoboCop's sprites
    shared) and the hit flash's 15."""
    fixed = fixed or {}
    cols, counts = np.unique(picture.reshape(-1, 3), axis=0, return_counts=True)
    src = lab(cols.astype(np.float64))
    w = counts ** COUNT_POWER
    robo = lab(robo_rgb)
    rw = np.full(len(robo), ROBO_WEIGHT * w.sum() / (16 * len(robo)))
    # start: RoboCop's entries from his colours, the others by farthest points over the picture
    pal_g = np.zeros(16, np.int64)
    rg = np.unique(snap(robo))
    pal_g[1:8] = np.resize(rg, 7)
    chosen = [int(np.argmax(w))]
    while len(chosen) < 9:
        d = dist(src, src[chosen]).min(1) * w
        chosen.append(int(np.argmax(d)))
    pal_g[[0] + list(range(8, 16))] = snap(src[chosen])
    for j, g in fixed.items():
        pal_g[j] = g
    for _ in range(40):
        pl = GRID_LAB[pal_g]
        lab_b = dist(src, pl).argmin(1)
        lab_r = dist(robo, pl[1:8]).argmin(1) + 1
        new = pal_g.copy()
        for j in range(16):
            if j in fixed:
                continue
            mb, mr = lab_b == j, lab_r == j
            ws = w[mb].sum() + rw[mr].sum()
            if ws:
                mean = ((src[mb] * w[mb, None]).sum(0) + (robo[mr] * rw[mr, None]).sum(0)) / ws
                new[j] = snap(mean[None])[0]
        if (new == pal_g).all():
            break
        pal_g = new
    best = error(pal_g, src, w, robo, rw)
    for _ in range(40):  # swaps: the single best change of one entry to any MSX colour
        trial = None
        for j in range(16):
            if j in fixed:
                continue
            for g in range(len(GRID)):
                if g == pal_g[j]:
                    continue
                cand = pal_g.copy()
                cand[j] = g
                e = error(cand, src, w, robo, rw)
                if e < best - 1e-6 and (trial is None or e < trial[0]):
                    trial = (e, cand)
        if trial is None:
            break
        best, pal_g = trial
    return pal_g


def with_props(picture: np.ndarray, props_path: Path):
    """The picture under a props layer, its animated part in its first phase: (picture, anim); anim is
    (the box, each phase's cells as a picture, each phase's own pixels as a mask)."""
    props = np.asarray(Image.open(props_path).convert("RGBA"))
    picture = np.where(props[..., 3:] > 0, props[..., :3], picture)
    a_png = props_path.with_name(props_path.stem + "_anim.png")
    if not a_png.exists():
        return picture, None
    box = [int(v) for v in props_path.with_name(props_path.stem + "_anim.txt").read_text().split()]
    c0, r0, nc, nr, ticks, nph = box
    strip = np.asarray(Image.open(a_png).convert("RGBA"))
    ph_h = strip.shape[0] // nph
    ys, xs = slice(16 * r0, 16 * (r0 + nr)), slice(16 * c0, 16 * (c0 + nc))
    base = picture[ys, xs].copy()
    phase_pics = [np.where(strip[k * ph_h:(k + 1) * ph_h, :, 3:] > 0, strip[k * ph_h:(k + 1) * ph_h, :, :3], base)
                  for k in range(nph)]
    phase_masks = [strip[k * ph_h:(k + 1) * ph_h, :, 3] > 0 for k in range(nph)]
    picture = picture.copy()
    picture[ys, xs] = phase_pics[0]
    return picture, (box, phase_pics, phase_masks)


ALLOWED: np.ndarray | None = None   # with --pal: the entries the scenery may take (all but 15)
LGUARD = 0                          # with --pal: the largest lightness move allowed (0: none)


def nearest_entry(lab_c: np.ndarray, pal_g: np.ndarray) -> np.ndarray:
    """The nearest palette entry to each Lab colour (only ALLOWED ones when set; with LGUARD, only
    entries within LGUARD of its lightness, when there is one)."""
    pl = GRID_LAB[pal_g]
    d = dist(lab_c, pl)
    if ALLOWED is not None:
        d[:, ~ALLOWED] = np.inf
    if LGUARD:
        dg = np.where(np.abs(lab_c[:, None, 0] - pl[None, :, 0]) > LGUARD, np.inf, d)
        d = np.where(np.isfinite(dg).any(1)[:, None], dg, d)
    return d.argmin(1)


ON15: set = set()  # arcade colours put on FLASH_ENTRY by hand (stage 1: STAGE1_ON15)


def rgb_entries(cols: np.ndarray, pal_g: np.ndarray) -> np.ndarray:
    """The entry of each arcade colour (8-bit RGB rows): nearest_entry's, ON15's colours on 15."""
    near = nearest_entry(lab(cols.astype(np.float64)), pal_g)
    for k, c in enumerate(cols):
        if tuple(int(v) for v in c) in ON15:
            near[k] = FLASH_ENTRY
    return near


def to_idx(pic: np.ndarray, pal_g: np.ndarray) -> np.ndarray:
    pc, pinv = np.unique(pic.reshape(-1, 3), axis=0, return_inverse=True)
    return rgb_entries(pc, pal_g)[pinv.ravel()].reshape(pic.shape[:2])


GREEN_HUE = (115.0, 165.0)          # CIELAB hue angles taken as green (the arcade's greens: 135-145)
CHROMA_MIN = 12.0                   # a colour with more chroma has a hue to keep
HUE_TURN = 45.0                     # degrees: a turn past this is a colour swap (hue_report's too)
GREEN_LGUARD = 30.0                 # a green's lightness may move this far to keep its hue


def hue_chroma(lab_c: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    return np.degrees(np.arctan2(lab_c[..., 2], lab_c[..., 1])) % 360, np.hypot(lab_c[..., 1], lab_c[..., 2])


def solid_idx(lay: np.ndarray, base: np.ndarray, pal_g: np.ndarray) -> np.ndarray:
    """A solid's cell (maps 2-7, F5's b4c): its pixels over the scenery's, converted as the scenery's
    (to_idx), but a green of the solid's own (GREEN_HUE, chroma over CHROMA_MIN) never loses its hue: it
    may take the palette's entry 15 when that entry is green (maps 2-7's own palettes: the hit flash's
    green), and where the nearest entry within the lightness guard turns its hue past HUE_TURN or has no
    chroma, it takes the nearest entry that keeps its hue within GREEN_LGUARD of its lightness. Without
    this, map 2's weapon 1 pickup and its crate's panel lost the arcade's green frame: (1, 123, 1) went
    to the olive grey 221, (0, 230, 0) to the beige 654 (b4b's preview). Every other pixel as before."""
    pic = np.where(lay[..., 3:] > 0, lay[..., :3], base)
    idx = to_idx(pic, pal_g)
    own = lay[..., 3] > 0
    if not own.any():
        return idx
    pl = GRID_LAB[pal_g]
    ph, pc = hue_chroma(pl)
    green15 = GREEN_HUE[0] <= ph[FLASH_ENTRY] <= GREEN_HUE[1] and pc[FLASH_ENTRY] > CHROMA_MIN
    cols, inv = np.unique(lay[..., :3][own], axis=0, return_inverse=True)
    cl = lab(cols.astype(np.float64))
    ch, cc = hue_chroma(cl)
    out = idx[own]
    inv = inv.ravel()
    for k, c in enumerate(cl):
        if not (GREEN_HUE[0] <= ch[k] <= GREEN_HUE[1] and cc[k] > CHROMA_MIN):
            continue
        allowed = np.ones(16, bool) if ALLOWED is None else ALLOWED.copy()
        allowed[FLASH_ENTRY] |= green15
        d = dist(c[None], pl)[0]
        d[~allowed] = np.inf
        dg = np.where(np.abs(pl[:, 0] - c[0]) > LGUARD, np.inf, d) if LGUARD else d
        e = int((dg if np.isfinite(dg).any() else d).argmin())
        turn = abs((ph[e] - ch[k] + 180) % 360 - 180)
        if pc[e] <= CHROMA_MIN or turn > HUE_TURN:
            keep = allowed & (pc > CHROMA_MIN) & (np.abs((ph - ch[k] + 180) % 360 - 180) <= HUE_TURN) \
                & (np.abs(pl[:, 0] - c[0]) <= GREEN_LGUARD)
            if keep.any():
                e = int(np.where(keep, d, np.inf).argmin())
        out[inv == k] = e
    idx = idx.copy()
    idx[own] = out
    return idx


def read_pal(path: Path) -> list[tuple[int, int, int]]:
    """A V9938 palette file's 16 colours as 3-bit (R, G, B)."""
    b = path.read_bytes()
    return [((b[2 * i] >> 4) & 7, b[2 * i + 1] & 7, b[2 * i] & 7) for i in range(16)]


def hue_report(cols: np.ndarray, pal: np.ndarray, idx_of: np.ndarray, share: np.ndarray) -> None:
    """The area whose lightness moves by more than 20 and whose hue turns by more than 45 degrees
    (both colours' chroma over 12), and the worst of them."""
    a = lab(cols.astype(np.float64))
    b = lab(pal[idx_of] * 255.0 / 7)
    dl = b[:, 0] - a[:, 0]
    ca, cb = np.hypot(a[:, 1], a[:, 2]), np.hypot(b[:, 1], b[:, 2])
    dh = np.abs((np.degrees(np.arctan2(b[:, 2], b[:, 1]) - np.arctan2(a[:, 2], a[:, 1])) + 180) % 360 - 180)
    turned = (ca > 12) & (cb > 12) & (dh > 45)
    lost = (ca > 12) & (cb <= 6)
    print(f"swaps: lightness moved over 20 on {100 * float(share[np.abs(dl) > 20].sum()):.2f} % of the area; "
          f"hue turned over 45 degrees on {100 * float(share[turned].sum()):.2f} %; "
          f"a coloured pixel turned grey on {100 * float(share[lost].sum()):.2f} %")
    worst = np.argsort(-(share * (np.abs(dl) > 20) + share * turned))[:6]
    for i in worst:
        if share[i] * ((abs(dl[i]) > 20) + turned[i]) == 0:
            break
        print(f"  {100 * share[i]:5.2f}%  {tuple(int(v) for v in cols[i])!s:16} -> {int(idx_of[i]):2} "
              f"{''.join(map(str, pal[idx_of[i]]))}  L {a[i, 0]:5.1f} -> {b[i, 0]:5.1f}, hue turned {dh[i]:5.1f}")


def packed(idx: np.ndarray, r: int, c: int) -> bytes:
    cell = idx[r * 16:(r + 1) * 16, c * 16:(c + 1) * 16]
    return ((cell[:, 0::2] << 4) | cell[:, 1::2]).astype(np.uint8).tobytes()


LIGHT_AS: dict = {}  # an animated prop's hand map (--m27 N, --light): {arcade (R, G, B): entry}, for the
                    # light's own pixels in every phase (maps 2-7's police car: tools/m27.py LIGHT)


def light_fix(pic: np.ndarray, idx: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """A phase's cells (their picture, their entries, the light's own pixels) with LIGHT_AS's colours
    on their hand-made entries."""
    if not LIGHT_AS:
        return idx
    idx = idx.copy()
    for rgb, e in LIGHT_AS.items():
        idx[mask & (pic == np.array(rgb)).all(-1)] = e
    return idx


def light_check(anim, name: str) -> None:
    """Stops unless every colour of LIGHT_AS is among the light's own pixels in one of its phases."""
    _box, phase_pics, phase_masks = anim
    have = {tuple(int(v) for v in c) for pic, m in zip(phase_pics, phase_masks) for c in pic[m]}
    for rgb in LIGHT_AS:
        if tuple(rgb) not in have:
            raise SystemExit(f"{name}: the light's hand map names {tuple(rgb)}, which none of its phases holds "
                             f"(they hold {sorted(have)}): were the props drawn with this map's own palette dump?")


def write_anim(path: Path, anim, pal_g: np.ndarray) -> None:
    path.unlink(missing_ok=True)
    if not anim:
        return
    box, phase_pics, phase_masks = anim
    c0, r0, nc, nr, ticks, nph = box
    lines = [" ".join(str(v) for v in box)]
    for pic, mask in zip(phase_pics, phase_masks):
        pidx = light_fix(pic, to_idx(pic, pal_g), mask)
        lines.append(" ".join(packed(pidx, r, c).hex() for r in range(nr) for c in range(nc)))
    path.write_text("\n".join(lines) + "\n")
    print(f"{path.name}: map cells {c0}-{c0 + nc - 1}, {r0}-{r0 + nr - 1}, {nph} phases of {ticks} ticks")


def light_cells(picture: np.ndarray, idx: np.ndarray, anim) -> np.ndarray:
    """The picture's entries with the animated prop's first phase through the light's hand map."""
    if not LIGHT_AS or not anim:
        return idx
    c0, r0, nc, nr = anim[0][:4]
    ys, xs = slice(16 * r0, 16 * (r0 + nr)), slice(16 * c0, 16 * (c0 + nc))
    idx = idx.copy()
    idx[ys, xs] = light_fix(picture[ys, xs], idx[ys, xs], anim[2][0])
    return idx


def scenery_report(scenery: np.ndarray, pal_g: np.ndarray, pal: np.ndarray) -> None:
    """The scenery alone (no props) without its pure black: its mean dE76 by area, the area over 15
    and 25, and its distinct tiles (the figures the palettes are compared by)."""
    cols, inv, counts = np.unique(scenery.reshape(-1, 3), axis=0, return_inverse=True, return_counts=True)
    near = nearest_entry(lab(cols.astype(np.float64)), pal_g)
    de = np.sqrt(((lab(cols.astype(np.float64)) - lab(pal[near] * 255.0 / 7)) ** 2).sum(-1))
    w = counts * ~(cols == 0).all(1)
    share = w / w.sum()
    idx = near[inv.ravel()].reshape(scenery.shape[:2])
    tiles = {packed(idx, r, c) for r in range(idx.shape[0] // 16) for c in range(idx.shape[1] // 16)}
    print(f"the scenery alone, its pure black left out: mean dE {float((de * share).sum()):.2f}; over 15: "
          f"{100 * float(share[de > 15].sum()):.2f} %, over 25: {100 * float(share[de > 25].sum()):.2f} %; "
          f"{len(tiles)} distinct tiles, {-(-len(tiles) // 16)} strips of 16")


def main(argv: list[str]) -> int:
    global ALLOWED, LGUARD
    argv = list(argv)
    fixed_pal = fixed_cols = car_map = None
    if "--pal" in argv:             # every entry fixed to that file's colours (maps 2-7 for now)
        i = argv.index("--pal")
        fixed_pal = Path(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
        LGUARD = 20
    if "--m27" in argv:             # map N's own palette and its police car's light (tools/m27.py)
        i = argv.index("--m27")
        if fixed_pal:
            raise SystemExit("--pal FILE or --m27 N, not both")
        fixed_cols = m27.pal_rgb(int(argv[i + 1]))
        LIGHT_AS.update(m27.LIGHT.get(int(argv[i + 1]), {}))
        car_map = int(argv[i + 1]) if int(argv[i + 1]) in m27.LIGHT else None
        argv = argv[:i] + argv[i + 2:]
        LGUARD = 20
    if "--lguard" in argv:          # (with --pal) the lightness guard, 0 to turn it off
        i = argv.index("--lguard")
        LGUARD = float(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    if "--light" in argv:           # a hand map for the animated prop's own pixels
        i = argv.index("--light")
        for item in argv[i + 1].split(";"):
            rgb, e = item.split("=")
            LIGHT_AS[tuple(int(v) for v in rgb.split(","))] = int(e)
        argv = argv[:i] + argv[i + 2:]
    if len(argv) not in (6, 8):
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    if car_map and len(argv) != 8:
        raise SystemExit(f"map {car_map} has a police car (tools/m27.py LIGHT): give its props layers "
                         "(tools/levelprops.py), or --pal FILE for the scenery alone")
    if fixed_cols:                  # (--m27: never over the folder the ROM's maps are read from)
        m27.guard_out(argv[4])
    if argv[5] == "stage1":         # stage 1: R3, fixed (see the docstring), its old greens on 15
        if fixed_pal or fixed_cols:
            raise SystemExit("stage1's palette is fixed (STAGE1_PAL): no --pal or --m27")
        fixed_cols = [tuple(int(v) for v in c) for c in STAGE1_PAL.split()]
        ON15.update(STAGE1_ON15)
        LGUARD = 20
    scenery = np.asarray(Image.open(argv[1]).convert("RGB"))
    robo = robocop_colours(Path(argv[2]).read_bytes(), Path(argv[3]).read_bytes())
    gid = {tuple(g): i for i, g in enumerate(GRID.tolist())}
    if fixed_pal:
        fixed_cols = read_pal(fixed_pal)
    if fixed_cols:                  # no fit: those 16 colours, the scenery off entry 15
        pal_g = np.array([gid[c] for c in fixed_cols], np.int64)
        ALLOWED = np.arange(16) != FLASH_ENTRY
    else:                           # the other stages: stage 1's 1-7 (his sprites shared), 15 the hit
        fixed = {k + 1: gid[c] for k, c in enumerate(ROBO_SET["stage1"])}    # flash's green, the
        fixed[FLASH_ENTRY] = gid[FLASH_GREEN]                                # rest fitted round them
        pal_g = joint_palette(scenery, robo, fixed)
    pal = GRID[pal_g]
    picture, anim = scenery, None
    picture58, anim58 = scenery, None
    if len(argv) == 8:              # the props over the scenery, after the palette's fit
        picture, anim = with_props(scenery, Path(argv[6]))
        picture58, anim58 = with_props(scenery, Path(argv[7]))
    if LIGHT_AS:                    # (the light's hand map needs its light, drawn with the right dump)
        for a, vdp in ((anim, "the V9938's layer"), (anim58, "the V9958's layer")):
            if not a:
                raise SystemExit(f"{argv[5]}: a hand map for the light, and no animated prop in {vdp}")
            light_check(a, f"{argv[5]}, {vdp}")
    cols, inv, counts = np.unique(picture.reshape(-1, 3), axis=0, return_inverse=True, return_counts=True)
    nearest = rgb_entries(cols, pal_g)
    h, w = picture.shape[:2]
    idx = nearest[inv.ravel()].reshape(h, w)
    idx = light_cells(picture, idx, anim)
    rows, ncols = h // 16, w // 16
    tiles: dict[bytes, int] = {}
    order: list[bytes] = []
    tmap = np.zeros((rows, ncols), np.int64)
    for r in range(rows):
        for c in range(ncols):
            t = packed(idx, r, c)
            if t not in tiles:
                tiles[t] = len(order)
                order.append(t)
            tmap[r, c] = tiles[t]
    n38 = len(order)
    idx58 = light_cells(picture58, to_idx(picture58, pal_g), anim58)
    patch = []
    for r in range(rows):
        for c in range(ncols):
            t = packed(idx58, r, c)
            if t not in tiles:
                tiles[t] = len(order)
                order.append(t)
            if tiles[t] != tmap[r, c]:
                patch.append((c, r, tiles[t]))
    out = Path(argv[4])
    out.mkdir(parents=True, exist_ok=True)
    name = argv[5]
    crate_lines = []
    ctxt = Path(argv[6]).with_name(Path(argv[6]).stem + "_crates.txt") if len(argv) == 8 else None
    if ctxt and ctxt.exists():      # the crates' states: their cells over the scenery, converted alike
        strip = np.asarray(Image.open(ctxt.with_suffix(".png")).convert("RGBA"))
        at, n0 = 0, len(order)
        for line in ctxt.read_text().splitlines():
            f = line.split()
            if f[0] == "crate":
                crate_lines.append(line)
                continue
            c0, r0, nc, nr = (int(v) for v in f[1:5])
            crate_lines.append(" ".join(f[:5]))
            for st in f[5:]:
                lay = strip[at:at + 16 * nr, :16 * nc]
                at += 16 * nr
                base = scenery[16 * r0:16 * (r0 + nr), 16 * c0:16 * (c0 + nc)]
                sidx = to_idx(np.where(lay[..., 3:] > 0, lay[..., :3], base), pal_g)
                ts = []
                for r in range(nr):
                    for c in range(nc):
                        t = packed(sidx, r, c)
                        if t not in tiles:
                            tiles[t] = len(order)
                            order.append(t)
                        ts.append(tiles[t])
                crate_lines.append(f"state {st} " + " ".join(str(t) for t in ts))
        print(f"{name}.crates: {sum(1 for l in crate_lines if l.startswith('stack'))} stacks of crates, "
              f"{len(order) - n0} more tiles")
    solid_lines = []
    stxt = Path(argv[6]).with_name(Path(argv[6]).stem + "_solids.txt") if len(argv) == 8 else None
    if stxt and stxt.exists():      # maps 2-7's solids: each cell's pictures over the scenery, converted alike
        strip = np.asarray(Image.open(stxt.with_suffix(".png")).convert("RGBA"))
        at, n0 = 0, len(order)
        runs = {}                   # (F10b) a fixed fighter's run (k2 64 on): its pictures' tiles in a row
        for line in stxt.read_text().splitlines():
            f = line.split()
            if f[0] in ("obj", "ff"):
                solid_lines.append(line)
                continue
            c, r, n = int(f[1]), int(f[2]), int(f[5])
            base = scenery[16 * r:16 * r + 16, 16 * c:16 * c + 16]
            ts = []
            for _ in range(n):
                lay = strip[at:at + 16, :16]
                at += 16
                sidx = solid_idx(lay, base, pal_g)
                t = packed(sidx, 0, 0)
                if int(f[4]) >= 64 and ts:          # (F10b) a run: its own tiles, shared only as a whole run
                    ts.append(t)
                    continue
                if t not in tiles:
                    tiles[t] = len(order)
                    order.append(t)
                ts.append(tiles[t])
            if int(f[4]) >= 64:                     # (F10b) the map's own tile, then the run's first tile
                key = tuple(ts[1:])
                if key not in runs:
                    runs[key] = len(order)
                    order.extend(key)
                ts = ts[:1] + [runs[key]]
            solid_lines.append(" ".join(f[:5] + [str(t) for t in ts]))
        print(f"{name}.solids: {sum(1 for l in solid_lines if l.startswith('obj'))} objects, "
              f"{sum(1 for l in solid_lines if l.startswith('cell'))} cells, {len(order) - n0} more tiles")
    (out / f"{name}.solids").unlink(missing_ok=True)
    if solid_lines:
        (out / f"{name}.solids").write_text("\n".join(solid_lines) + "\n")
    (out / f"{name}.crates").unlink(missing_ok=True)
    if crate_lines:
        (out / f"{name}.crates").write_text("\n".join(crate_lines) + "\n")
    (out / f"{name}.til").write_bytes(b"".join(order))
    (out / f"{name}.map").write_bytes(b"".join(struct.pack("<H", int(v)) for v in tmap.flat))
    (out / f"{name}.pal").write_bytes(bytes(int(b) for r, g, b_ in pal for b in ((r << 4) | b_, g)))
    (out / f"{name}.show.pal").unlink(missing_ok=True)
    show_src = fixed_pal.with_suffix(".show.pal") if fixed_pal else None     # (--m27: none, 15 is the green)
    if show_src and show_src.exists():      # (FILE's colours as the MSX shows them: stage 1's 15)
        (out / f"{name}.show.pal").write_bytes(show_src.read_bytes())
    elif name in SHOW_SET:
        show = pal.copy()
        for j, c in SHOW_SET[name].items():
            show[j] = c
        (out / f"{name}.show.pal").write_bytes(bytes(int(b) for r, g, b_ in show for b in ((r << 4) | b_, g)))
    Image.fromarray((pal[idx] * 255 // 7).astype(np.uint8)).save(out / f"{name}.png")
    (out / f"{name}.v58").unlink(missing_ok=True)
    if patch:
        (out / f"{name}.v58").write_text("".join(f"{c} {r} {t}\n" for c, r, t in patch))
        Image.fromarray((pal[idx58] * 255 // 7).astype(np.uint8)).save(out / f"{name}_58.png")
        print(f"{name}.v58: the V9958's map differs in {len(patch)} cells ({len(order) - n38} more tiles)")
    write_anim(out / f"{name}.anim", anim, pal_g)
    write_anim(out / f"{name}.anim58", anim58, pal_g)
    print(f"{name}: {ncols} x {rows} cells, {len(order)} distinct tiles ({len(order) * 128} bytes); "
          f"the stage uses {len(np.unique(idx))} of the 16 entries (RoboCop's at 1-7)")
    print("palette (3-bit R G B): " + " ".join(f"{i}:{r}{g}{b}" for i, (r, g, b) in enumerate(pal)))
    de = np.sqrt(((lab(cols.astype(np.float64)) - lab(pal[nearest] * 255.0 / 7)) ** 2).sum(-1))
    share = counts / counts.sum()
    print(f"perceptual error (CIELAB dE76), weighted by area: mean {float((de * share).sum()):.1f}; "
          f"area with dE over 15: {100 * float(share[de > 15].sum()):.1f} %, over 25: {100 * float(share[de > 25].sum()):.1f} %")
    for i in np.argsort(-counts)[:14]:
        print(f"  {100 * share[i]:5.1f}%  {tuple(int(v) for v in cols[i])!s:16} -> {int(nearest[i]):2} "
              f"{''.join(map(str, pal[nearest[i]]))}  dE {de[i]:5.1f}")
    if fixed_cols:
        hue_report(cols, pal, nearest, share)
        scenery_report(scenery, pal_g, pal)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
