#!/usr/bin/env python3
"""The motorcycle drawn into the play field by the VDP (docs/ENGINE2_PLAN.md, "The motorcycle drawn by
the VDP at 90 %"): its pictures at 90 % of the arcade's, in the stage's colours, cut into slabs for
the VRAM the display pages leave unseen.

The pictures: draw_05's three records by picture (tools/msxenemies.py COMPOSITES: 1-2 riding, 3-4 the
wheelie, 5 the turn; the even/odd pairs differ in the wheels' spokes), both facings, scaled to SCALE
by msxenemies' scaled() (each pixel the area's mean, matched back to the picture's own pens), then
matched to the stage's palette as the play-field objects' are (tools/msxfield.py: the distance with
its lightness guard, never entry 0, which TIMP leaves out, nor 15, the hit flash's green). Until map
1's palette R3 (cf3a) the rider's olive trousers (pens 165-168, a hue the frozen palette lacked) went
to the greys 5, 6 and 7 by hand (TROUSERS; matched freely, their dark shades had gone to the dark
green 11 and their light ones to the greys, a speckle once scaled: the user's mock-up, 2026-11-10);
R3 holds the thugs' olive 221, and they are matched as the rest.

The engine shows one action's pictures at a time: the wheelie (3-4), the turn (5) or riding (1-2),
each in one facing. A set's pictures are cut into slabs of SLAB_H lines, each only as wide as its
lines' opaque pixels (their columns rounded out to even: the pictures are 31-52 % opaque, and LMMM
takes as long for a transparent pixel as for another), and packed in shelves into the bands the
display never shows: lines 0-31 of pages 0 and 1 (lines 32-33 are the column jobs' tile row 2; the
play field shows 34-233, the strip 234-245). A slab is drawn with one LMMM (TIMP). Every set fits page
0's band: on the vertical maps (rings that show every line) the engine moves that band to page 2's
lines 640-671, the tile cache's rows 8-9 (msx/bikevdp.asm BK_BY, F4b-2).

Writes <out>/bike.bin (per set and facing a section: its table, then its slabs' bytes, 2 pixels a
byte, a slab's rows one after another; the table: the section's index (2 x set + facing), the bytes'
offset in the bank (word), their count (word), the slabs' count, then per slab its VDP x, y (word),
width, height, first row in the picture, the picture and its first column; R12: the sections in their
order, as many to a bank as fit, each bank padded to 8 KiB: 2 banks, not 6), bike_tab.inc (bk_pics: per
picture and facing its set, width, height, anchor; bk_dir: per section its bank in the blob and its
table's offset there, msx/bikevdp.asm bk_seta), bike.npz (the pictures' entries
and anchors, for tools/checkframe.py) and bike.png (the pictures as the VDP will draw them, and the
bands' packing).

Maps 2-7 (--m27; tools/m27.py, docs/FULL_PORT_PLAN.md 8.6): no second blob. The ROM keeps stage 1's
bike.bin and the engine recolours its bytes while it loads them, through m27.BIKE_REMAP (stage 1's
entry -> maps 2-7's, 16 entries; docs/F5_DESIGN.md 2.4's load table). Given a maps 2-7 palette and
stage 1's conversions (<base dir>/bike.npz, stage1.show.pal; --base DIR, by default <out>'s parent),
writes <out>/bike_remap.inc (bk_remap: the 16 bytes), <out>/bike.npz (stage 1's pictures through the
table, for tools/checkframe.py) and <out>/bike.png (each picture three ways: the arcade's, stage 1's
bytes under the maps 2-7 palette without the table, and with it), and prints, per stage-1 entry, the
arcade's pixels on it and the allowed entry nearest to them (the table's rule), and the pictures'
mean dE against the arcade's each way. bike_tab.inc is stage 1's (the same pictures).

With --own (map 2's look, 2026-11-14: the option closest to the arcade's map 2), maps 2-7's bike is a
conversion of its own: each arcade pen on its nearest allowed entry (tools/m27.py ALLOWED, the
converters' distance), the rider's olive on the olive 221 and the golden 321 as the thugs' fatigues
(stage 1's rule put it on the greys the bike's metal uses: grey clothes). The same pictures (their
opaque pixels, sizes and anchors: checked against stage 1's), so the same slabs and stage 1's
bike_tab.inc (its bk_dir too: the same sections' sizes): <out>/bike.bin (2 banks, the blob BK27: msx/far4.asm x_map_set's bike bank),
<out>/bike.npz, <out>/bike_bands.png; the table is printed and measured beside it (bike_remap.inc not
written: the engine reads the blob).

usage: msxbike.py <set .zip> <maincpu.bin> <pal.bin> <palx.bin> <stage .pal> <out dir> [--m27 [--own] [--base DIR]]
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import m27  # noqa: E402
import msxenemies as me  # noqa: E402
from enemy_frames import OBJ_PALETTE  # noqa: E402
from levelmap import palette  # noqa: E402
from msxgrade import DEFAULT as GRADE_DEFAULT, grade_pal  # noqa: E402
from msxlevel import LAB_W, lab  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

SCALE = 0.9                     # the user's choice (2026-11-10)
SLAB_H = 16                     # a slab's lines (tight: about 30 % less to draw than 32 lines; 8 cut
                                # more, but each command waits for the feeder: test43's measures)
BAND_H = 32                     # a band's lines: 0-31 of a display page
BANDS = ((0, 0), (0, 256))      # the bands' VDP x and y: page 0's lines 0-31, page 1's (y 256-287)
BAND_W = 256
FLASH = 15
TROUSERS: dict = {}     # (the rider's olive, pens 165-168 of object palette 0, went to the greys 5-7 by hand
                        # until map 1's R3, cf3a: it has the olive 221 now, and each pen takes its nearest)
SETS = (("riding", (1, 2)), ("wheelie", (3, 4)), ("turn", (5,)))
BANK = 8192
SLAB_BYTES = 8                  # a slab's entry in its set's table


def colours(arc, raw):
    """Each arcade pen's stage entry, and the entries' RGB as shown (the default colour grade)."""
    g = grade_pal(raw, GRADE_DEFAULT)
    shown = (np.array([((g[2 * i] >> 4) & 7, g[2 * i + 1] & 7, g[2 * i] & 7) for i in range(16)]) * 255 // 7)
    la, lt = lab(arc[256:512].astype(np.float64)), lab(shown.astype(np.float64))
    d = (((la[:, None, :] - lt[None]) ** 2) * LAB_W).sum(-1)
    d += me.LIGHT_W * np.maximum(0.0, np.abs(la[:, None, 0] - lt[None, :, 0]) - me.LIGHT_TOL) ** 2
    for pen, e in me.MATCH_AS.items():
        d[16 * OBJ_PALETTE + pen] = (((lt[e][None] - lt) ** 2) * LAB_W).sum(-1)
    d[:, 0] = 1e9
    d[:, FLASH] = 1e9
    best = d.argmin(1)
    for pen, e in TROUSERS.items():
        best[pen] = e
    return best, shown


def pictures(prog, cells, arc, best):
    """{(picture, facing): (entries image (0 transparent), anchor x, anchor y)}, widths made even."""
    spec = me.COMPOSITES[0x05]
    spec["scale"] = SCALE
    out = {}
    for k, combo in enumerate(spec["pictures"], 1):
        for fc in (0, 1):
            img, ax, ay = me.composite(prog, cells, 0x05, combo, bool(fc), arc)
            ent = np.where(img > 0, best[img.astype(np.int32)], 0).astype(np.uint8)
            if ent.shape[1] % 2:                    # (even widths: the slabs' bytes)
                ent = np.pad(ent, ((0, 0), (0, 1)))
            out[(k, fc)] = (ent, ax, ay)
    return out


def pack(sizes):
    """Shelves of slabs (w, h) in the bands, tallest first: [(VDP x, y)] in the given order."""
    order = sorted(range(len(sizes)), key=lambda i: (-sizes[i][1], -sizes[i][0]))
    place = [None] * len(sizes)
    band, x, y, shelf = 0, 0, 0, 0
    for i in order:
        w, h = sizes[i]
        if x + w > BAND_W:
            x, y, shelf = 0, y + shelf, 0
        if y + h > BAND_H:
            band, x, y, shelf = band + 1, 0, 0, 0
        assert band < len(BANDS), f"the slabs do not fit the bands: {sizes}"
        place[i] = (BANDS[band][0] + x, BANDS[band][1] + y)
        x += w
        shelf = max(shelf, h)
    return place


def slabs_of(ent):
    """A picture's tight slabs: [(first row, height, first column, width)], its transparent ones left out."""
    out = []
    for r0 in range(0, ent.shape[0], SLAB_H):
        rows = ent[r0:r0 + SLAB_H]
        cols = np.where((rows > 0).any(0))[0]
        if len(cols):
            c0, c1 = int(cols[0]) & ~1, (int(cols[-1]) | 1) + 1
            out.append((r0, rows.shape[0], c0, c1 - c0))
    return out


def shown_rgb(raw: bytes, exact: bool = False) -> np.ndarray:
    """A palette file's 16 colours as the game shows them (the default colour grade), 8-bit RGB; exact:
    as floats, x 255 / 7 not floored (the measure of the maps 2-7 look's tables)."""
    g = grade_pal(raw, GRADE_DEFAULT)
    levels = np.array([((g[2 * i] >> 4) & 7, g[2 * i + 1] & 7, g[2 * i] & 7) for i in range(16)])
    return levels * 255 / 7 if exact else levels * 255 // 7


def main_m27(argv: list[str], base_dir: Path | None, own: bool = False) -> int:
    """Maps 2-7: stage 1's pictures through m27.BIKE_REMAP, or (own) a conversion of its own (see the
    docstring)."""
    m27.guard_out(argv[6])
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    arc = palette(Path(argv[3]).read_bytes(), Path(argv[4]).read_bytes())
    raw = Path(argv[5]).read_bytes()
    out = Path(argv[6])
    base_dir = base_dir if base_dir is not None else out.parent
    m27.check_core(raw, argv[5])
    table = np.array(m27.BIKE_REMAP, np.uint8)
    assert len(table) == 16 and table[0] == 0, "the table: 16 entries, the transparent 0 kept"
    assert all(int(v) in m27.ALLOWED or int(v) in (0, 15) for v in table), "the table: a map's own entry"
    st1 = np.load(base_dir / "bike.npz")
    show1 = base_dir / "stage1.show.pal"
    raw1 = (show1 if show1.exists() else base_dir / "stage1.pal").read_bytes()
    shown2 = shown_rgb(raw)
    la = lab(arc[256:512].astype(np.float64))
    l2 = lab(shown2.astype(np.float64))
    d2 = (((la[:, None, :] - l2[None]) ** 2) * LAB_W).sum(-1)      # the converters' distance: each arcade
    d2 += me.LIGHT_W * np.maximum(0.0, np.abs(la[:, None, 0] - l2[None, :, 0]) - me.LIGHT_TOL) ** 2   # pen
    for e in range(16):                                            # to maps 2-7's allowed entries
        if e not in m27.ALLOWED:
            d2[:, e] = 1e9
    spec = me.COMPOSITES[0x05]
    spec["scale"] = SCALE
    pens, new, use = {}, {}, {}
    for k, combo in enumerate(spec["pictures"], 1):
        for fc in (0, 1):
            img, _ax, _ay = me.composite(prog, cells, 0x05, combo, bool(fc), arc)
            if img.shape[1] % 2:
                img = np.pad(img, ((0, 0), (0, 1)))
            ent = st1[f"p{k}_{fc}"]
            assert img.shape == ent.shape and ((img > 0) == (ent > 0)).all(), f"picture {k} facing {fc}: not stage 1's"
            assert own or set(np.unique(ent).tolist()) <= set(m27.BIKE_USED), \
                f"picture {k} facing {fc}: an entry out of BIKE_USED"   # (the table's; --own: stage 1's R3 entries)
            pens[(k, fc)], new[(k, fc)] = img, table[ent]
            for e, p in zip(ent[ent > 0].tolist(), img[ent > 0].tolist()):
                use.setdefault(e, {}).setdefault(p, 0)
                use[e][p] += 1
    total = sum(sum(c.values()) for c in use.values())
    print("maps 2-7's bike: stage 1's pictures, their bytes recoloured while loading (stage 1's entry -> maps 2-7's): "
          + " ".join(str(int(v)) for v in table))
    names = m27.PALETTES[2].split()
    for e in sorted(use):
        ps = np.array(sorted(use[e]))
        w = np.array([use[e][p] for p in ps], np.float64)
        order = np.argsort((d2[ps] * w[:, None]).sum(0))
        de = np.sqrt(((la[ps][:, None, :] - lab(shown_rgb(raw, exact=True))[None]) ** 2).sum(-1))
        mean = lambda t: float((de[:, t] * w).sum() / w.sum())
        t, near = int(table[e]), int(order[0])
        top = sorted(use[e], key=lambda p: -use[e][p])[:3]
        print(f"  stage 1's entry {e:2}: {int(w.sum()):5} px ({100 * w.sum() / total:4.1f} %), the arcade's "
              + ", ".join("%02x%02x%02x" % tuple(int(v) for v in arc[256 + p]) for p in top)
              + f": -> {t} {names[t]} (mean dE {mean(t):.1f})"
              + ("" if near == t else f"; the nearest to the arcade's pixels would be {near} {names[near]} ({mean(near):.1f})"))

    def measure(pics, pal):
        ls = lab(shown_rgb(pal, exact=True))
        de = sw = n = 0
        for key, ent in pics.items():
            m = ent > 0
            a, b = la[pens[key][m]], ls[ent[m]]
            de += float(np.sqrt(((a - b) ** 2).sum(-1)).sum())
            ca, cb = np.hypot(a[:, 1], a[:, 2]), np.hypot(b[:, 1], b[:, 2])
            dh = np.abs((np.degrees(np.arctan2(b[:, 2], b[:, 1]) - np.arctan2(a[:, 2], a[:, 1])) + 180) % 360 - 180)
            sw += int(((np.abs(b[:, 0] - a[:, 0]) > 20) | ((ca > 12) & (cb > 12) & (dh > 45))).sum())
            n += int(m.sum())
        return de / n, 100 * sw / n, n
    old = {key: st1[f"p{key[0]}_{key[1]}"] for key in new}
    ways = (("stage 1, its own palette", old, raw1), ("maps 2-7 without the table", old, raw),
            ("maps 2-7 with the table", new, raw))
    if own:                                     # each pen on its nearest allowed entry: the same pictures
        pics2 = pictures(prog, cells, arc, d2.argmin(1))
        for key, (ent, ax, ay) in pics2.items():
            assert ((ent > 0) == (old[key] > 0)).all(), f"picture {key}: other opaque pixels than stage 1's"
        blob, sets_tab, previews, bdir = sets_blob(pics2)
        tab1 = [l for l in (base_dir / "bike_tab.inc").read_text().splitlines() if l.startswith("        db ")]
        assert [l for l in pics_lines(pics2, sets_tab) + dir_lines(bdir) if l.startswith("        db ")] == tab1, \
            "bk_pics or bk_dir: not stage 1's"
        own_new = {key: pics2[key][0] for key in pics2}
        ways += (("maps 2-7, its own conversion", own_new, raw),)
    print("its pixels against the arcade's (mean CIELAB dE76; swaps: lightness over 20 or hue over 45 degrees):")
    for name, pics, pal in ways:
        de, sw, n = measure(pics, pal)
        print(f"  {name:27} mean dE {de:5.2f}, swaps {sw:4.1f} % of {n} pixels")
    changed = sum(int((new[key] != old[key]).sum()) for key in new)
    print(f"  the table changes {changed} of {total} pixels ({100 * changed / total:.1f} %)")
    out.mkdir(parents=True, exist_ok=True)
    if own:
        (out / "bike.bin").write_bytes(bytes(blob))
        np.savez_compressed(out / "bike.npz", **{f"p{k}_{fc}": own_new[(k, fc)] for (k, fc) in own_new},
                            anchors=st1["anchors"])
        bands_png(out / "bike_bands.png", pics2, shown2, previews)
        print(f"{out / 'bike.bin'}: {len(blob)} bytes, the blob BK27 (stage 1's bike_tab.inc)")
        new = own_new                           # (the preview's last column: the conversion)
    else:
        np.savez_compressed(out / "bike.npz", **{f"p{k}_{fc}": new[(k, fc)] for (k, fc) in new}, anchors=st1["anchors"])
    (out / "bike_remap.inc").write_text(
        "; generated by tools/msxbike.py --m27 (tools/m27.py BIKE_REMAP): maps 2-7's motorcycle is stage 1's\n"
        "; blob BIKE, each pixel's entry through this table while its bytes load (stage 1's entry -> maps 2-7's)\n"
        "bk_remap:   db " + ",".join(str(int(v)) for v in table) + "\n")
    # the preview: each picture facing right, 3x: the arcade's | without the table | with it
    Z, gap = 3, 14
    cols = [max(new[(k, 0)].shape[1] for k in range(1, 6)) * Z + gap] * 3
    H = sum(new[(k, 0)].shape[0] * Z + gap for k in range(1, 6)) + 22
    im = Image.new("RGB", (sum(cols) + gap, H), (58, 58, 58))
    d = ImageDraw.Draw(im)
    for c, title in enumerate(("arcade", "no table", "its own conversion" if own else "with the table")):
        d.text((gap + sum(cols[:c]), 4), title, fill=(255, 220, 0))
    y = 22
    for k in range(1, 6):
        img, ent = pens[(k, 0)], st1[f"p{k}_0"]
        m = ent > 0
        for c, rgb in enumerate((arc[256 + img.astype(np.int32)], shown2[ent], shown2[new[(k, 0)]])):
            p = Image.fromarray(np.dstack([rgb.astype(np.uint8), np.where(m, 255, 0).astype(np.uint8)]), "RGBA")
            p = p.resize((p.width * Z, p.height * Z), Image.NEAREST)
            im.paste(p, (gap + sum(cols[:c]), y), p)
        y += ent.shape[0] * Z + gap
    im.save(out / "bike.png")
    return 0


def main(argv: list[str]) -> int:
    argv = list(argv)
    maps27 = "--m27" in argv            # maps 2-7: stage 1's pictures recoloured (tools/m27.py)
    if maps27:
        argv.remove("--m27")
    own = "--own" in argv and maps27    # (or a conversion of its own)
    if own:
        argv.remove("--own")
    base_dir = None
    if "--base" in argv[:-1] and maps27:
        i = argv.index("--base")
        base_dir = Path(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    if len(argv) != 7:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    if maps27:
        return main_m27(argv, base_dir, own)
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    arc = palette(Path(argv[3]).read_bytes(), Path(argv[4]).read_bytes())
    raw = Path(argv[5]).read_bytes()
    out = Path(argv[6])
    best, shown = colours(arc, raw)
    pics = pictures(prog, cells, arc, best)
    blob, sets_tab, previews, bdir = sets_blob(pics)
    out.mkdir(parents=True, exist_ok=True)
    (out / "bike.bin").write_bytes(bytes(blob))
    np.savez_compressed(out / "bike.npz", **{f"p{k}_{fc}": pics[(k, fc)][0] for (k, fc) in pics},
                        anchors=np.array([[k, fc, pics[(k, fc)][1], pics[(k, fc)][2]] for (k, fc) in pics]))
    lines = ["; generated by tools/msxbike.py: the motorcycle's VDP pictures (msx/bikevdp.asm)",
             f"BK_SCALE:   equ {round(SCALE * 100)}",
             f"BK_SETS:    equ {len(sets_tab)}       ; (a set and facing: its section, bk_dir's bank and table)",
             f"BK_SLAB:    equ {SLAB_BYTES}       ; (a slab's bytes in a set's table)"]
    lines += pics_lines(pics, sets_tab) + dir_lines(bdir)
    (out / "bike_tab.inc").write_text("\n".join(lines) + "\n")
    bands_png(out / "bike.png", pics, shown, previews)
    print(f"{out / 'bike.bin'}: {len(blob)} bytes; sets: "
          + ", ".join(f"{n}/{f} {b}b {len(sl)} slabs" for n, f, _bk, _a, b, sl in sets_tab)
          + "; banks: " + ", ".join(f"{a}: {bk}+{o}" for a, (bk, o) in enumerate(bdir)))
    return 0


def pics_lines(pics, sets_tab) -> list[str]:
    """bike_tab.inc's bk_pics: per picture and facing its set, width, height, anchor."""
    lines = ["bk_pics:                ; per picture 1-5 and facing 0-1: its set, width, height, anchor x and y"]
    for k in range(1, 6):
        for fc in (0, 1):
            ent, ax, ay = pics[(k, fc)]
            s = next(i for i, (name, f2, *_r) in enumerate(sets_tab) if f2 == fc and k in dict(SETS)[name])
            lines.append(f"        db {s}, {ent.shape[1]}, {ent.shape[0]}, {ax}, {ay}   ; picture {k} facing {fc}")
    return lines


def dir_lines(bdir) -> list[str]:
    """bike_tab.inc's bk_dir (R12): per section (2 x set + facing) its bank in the blob, its table's offset."""
    return (["bk_dir:                 ; per set and facing: its bank in the blob (from its first), its table's offset (word)"]
            + [f"        db {bk}, {o & 255}, {o >> 8}   ; set {a // 2} facing {a % 2}" for a, (bk, o) in enumerate(bdir)])


def sets_blob(pics):
    """The blob: a section per set and facing (its table, then its slabs' bytes), in their order, as many
    to a bank as fit (R12: three, 2 banks instead of 6), each bank padded to 8 KiB; the sets' table, the
    bands' packing (for the preview) and bk_dir (per section its bank and its table's offset)."""
    blob = bytearray()
    sets_tab, previews, bdir = [], [], []
    bank = bytearray()
    for s, (name, members) in enumerate(SETS):
        for fc in (0, 1):
            slabs = []                              # (picture, first row, height, first column, width)
            for k in members:
                slabs += [(k, *sl) for sl in slabs_of(pics[(k, fc)][0])]
            place = pack([(w, h) for _k, _r, h, _c, w in slabs])
            # (msx/bikevdp.asm moves page 0's band, lines 0-31, to BK_BY on the vertical maps: no slab in
            # page 1's band, F4b-2)
            assert all(by < BAND_H for _x, by in place), f"set {name} facing {fc}: past page 0's band"
            data = bytearray()
            for (k, r0, h, c0, w), (bx, by) in zip(slabs, place):
                rows = pics[(k, fc)][0][r0:r0 + h, c0:c0 + w]
                data += bytes(((rows[:, 0::2] << 4) | rows[:, 1::2]).astype(np.uint8).ravel())
            idx = len(sets_tab)
            size = 6 + SLAB_BYTES * len(slabs) + len(data)
            assert size <= BANK, f"set {name} facing {fc}: {size} bytes"
            if len(bank) + size > BANK:             # (the next bank)
                blob += bank + bytes(BANK - len(bank))
                bank = bytearray()
            base = len(bank)
            bdir.append((len(blob) // BANK, base))
            off = base + 6 + SLAB_BYTES * len(slabs)
            table = bytearray([idx, off & 255, off >> 8, len(data) & 255, len(data) >> 8, len(slabs)])
            for (k, r0, h, c0, w), (bx, by) in zip(slabs, place):
                table += bytes([bx, by & 255, by >> 8, w, h, r0, k, c0])
            bank += table + data
            sets_tab.append((name, fc, idx, off, len(data), list(zip(slabs, place))))
            previews.append((name, fc, slabs, place))
    blob += bank + bytes(BANK - len(bank))
    return blob, sets_tab, previews, bdir


def bands_png(path, pics, shown, previews) -> None:
    """The preview: each picture as drawn (3x), then the bands of each set."""
    Z = 3
    W = max(sum(pics[(k, fc)][0].shape[1] for k in range(1, 6)) for fc in (0, 1)) * Z + 6 * 12
    H = 2 * max(e.shape[0] for e, _a, _b in pics.values()) * Z + 60 + len(previews) * (BAND_H * 2 + 16)
    im = Image.new("RGB", (max(W, 512 * 2 + 20), H), (40, 40, 48))
    d = ImageDraw.Draw(im)
    y = 10
    for fc in (0, 1):
        x = 10
        hmax = max(pics[(k, fc)][0].shape[0] for k in range(1, 6))
        for k in range(1, 6):
            ent = pics[(k, fc)][0]
            rgb = np.where(ent[..., None] > 0, shown[ent], (142, 180, 180)).astype(np.uint8)
            p = Image.fromarray(rgb).resize((ent.shape[1] * Z, ent.shape[0] * Z), Image.NEAREST)
            im.paste(p, (x, y + (hmax - ent.shape[0]) * Z))
            x += p.width + 12
        y += hmax * Z + 20
    for name, fc, slabs, place in previews:
        band = np.zeros((BAND_H, 512), np.uint8)
        for (k, r0, h, c0, w), (bx, by) in zip(slabs, place):
            ent = pics[(k, fc)][0]
            vx = bx + (256 if by >= 256 else 0)
            band[by % 256:by % 256 + h, vx:vx + w] = ent[r0:r0 + h, c0:c0 + w]
        rgb = np.where(band[..., None] > 0, shown[band], (60, 60, 70)).astype(np.uint8)
        p = Image.fromarray(rgb).resize((1024, BAND_H * 2), Image.NEAREST)
        d.text((10, y), f"{name} facing {fc}: pages 0 | 1, lines 0-31", fill=(255, 220, 0))
        im.paste(p, (10, y + 12))
        y += BAND_H * 2 + 16
    im.save(path)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
