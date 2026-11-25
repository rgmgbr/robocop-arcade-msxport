#!/usr/bin/env python3
"""Map 6's robots, $2C v2 and $2A v2, in sets of their own converted straight to map 6's palette (M6a5: the main
thread's decision on M6a4's preview; docs/dossiers/F11_map6.md 5).

- $2C is ED-209's type: its 8 bodies (frame set $2C) and 3 gun frames ($3AC0E), drawn as tools/msxed209.py draws them
  at ED_SCALE (80 %: every ED-209 as map 1's, the user's rule of 2026-11-22); no smoke (variant 1's only, msx/boss6.asm).
- $2A shares $2D's frame records (map 5's boss, tools/msxboss5.py): its 8 bodies at the same 80 %.
- Every pen is matched straight to map 6's palette (tools/m27.py PALETTES[6]) by the user's rule (tools/look67.py
  match: CIELAB, hue weighted, lightness guarded), never on entry 0 nor 15, from the arcade's colours at the fight:
  palette 1 from a dump at w2's tick 300 in <mame>/boss6pal when there; it equals the level-start dump (stagepal6)
  entry for entry (V, M6a4), which is used without it. The pictures are scaled in those colours too.
- M6a4's load-time tables (map 1's blob ED and map 5's BS5 put through 16-entry tables) are gone: BS5's one dark green
  could not spread onto map 6's olives, and $2A showed a flat grey (mean dE 13.2, 8.7 % over the lightness guard).
- One facing (right) is stored: the left one is the same bytes mirrored while loading (a line read backwards, each
  byte's nibbles swapped), the arcade's flip; each mirror's anchor is the one that best matches the arcade's own left
  render (tools/msxboss5.py's rule; the mismatched pixels are printed).

Writes, for M6c's pictures (the ROM holds the blobs with M6_ON=1; no code reads them yet):
- <out>/boss6c.bin, the blob B6C: $2C's 11 cells (bodies 1-8, guns 1-3), right facing, 4 bits a pixel, a line after
  another, a cell never across an 8 KB bank's end; boss6c.inc, its B6C_* equates;
- <out>/boss6a.bin, the blob B6A: $2A's 8 bodies in strips of STRIP lines (tools/msxboss5.py cut_strips: BS5's
  layout); boss6a.inc, its B6A_* equates;
- <out>/boss6_cells.inc: the cells' and strips' tables (sizes, places from the feet in both facings, the bytes'
  offsets). The VRAM homes are M6c's: both robots share the fight's VRAM;
- <out>/boss6.npz (the cells in both facings), boss6.txt (the colour shifts) and, with --preview, a sheet: the arcade
  at 80 % in the fight's colours, the new sets in both facings, and MAME's snapshots (--snap, repeatable).

usage: msxboss6.py <set.zip> <maincpu.bin> <mame dir (stagepal6/, boss6pal/)> <out dir> [--preview PNG] [--snap PNG]...
"""
from __future__ import annotations

import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import look67  # noqa: E402
import m27  # noqa: E402
from enemy_frames import frame_set  # noqa: E402
from levelmap import palette  # noqa: E402
from msxboss5 import STRIP, cut_strips  # noqa: E402
from msxed209 import GUNS  # noqa: E402
from msxed25 import cell_bytes, vpic  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

PAL = 1                 # palette 1 (the objects' 16 + 16 x 1)
BANK = 8192
DUMP = ("boss6pal", "t00300_pal.bin", "t00300_palx.bin")
NAMES = {"2c": "$2C v2 (ED-209's type: 8 bodies, 3 guns)", "2a": "$2A v2 ($2D's frames: 8 bodies)"}


def mirrored(pix, vl, axl, ayl, own):
    """The left facing as the right one's pixels mirrored: (pixels, ax, ay, mismatched pixels), its anchor the one
    that best matches the arcade's own left render vl (anchor axl, ayl), as tools/msxboss5.py chooses it."""
    pl = np.where(vl > 0, own[vl], 0).astype(np.uint8)
    m = pix[:, ::-1]
    best = None
    for s_ in (-1, 0, 1):
        a = np.zeros((max(m.shape[0], pl.shape[0]) + 4, max(m.shape[1], pl.shape[1]) + 4), np.uint8)
        b = a.copy()
        a[0:m.shape[0], 2 + s_:2 + s_ + m.shape[1]] = m
        b[0:pl.shape[0], 2:2 + pl.shape[1]] = pl
        bad = int(((a > 0) != (b > 0)).sum() + ((a != b) & (a > 0) & (b > 0)).sum())
        if best is None or bad < best[0]:
            best = (bad, axl - s_)
    return m, best[1], ayl, best[0]


def convert(prog, cells, ats, arc6, own):
    """Each picture at 80 %: the right facing (pixels, ax, ay, the virtual pens), the left one mirrored, the mirrors'
    mismatched pixels, and the arcade's own left renders (virtual pens)."""
    right, left, bad, arcl = [], [], [], []
    for at in ats:
        v, ax, ay = vpic(prog, cells, at, False, PAL, arc6)
        pix = np.where(v > 0, own[v], 0).astype(np.uint8)
        vl, axl, ayl = vpic(prog, cells, at, True, PAL, arc6)
        m, lax, lay, n = mirrored(pix, vl, axl, ayl, own)
        right.append((pix, int(ax), int(ay), v))
        left.append((m, int(lax), int(lay)))
        bad.append(n)
        arcl.append(vl)
    return right, left, bad, arcl


def main(argv: list[str]) -> int:
    argv = list(argv)
    snaps, preview = [], None
    while "--snap" in argv:
        i = argv.index("--snap")
        snaps.append(Path(argv[i + 1]))
        del argv[i:i + 2]
    if "--preview" in argv:
        i = argv.index("--preview")
        preview = Path(argv[i + 1])
        del argv[i:i + 2]
    if len(argv) != 4:
        print(__doc__.rsplit("usage: ", 1)[1], file=sys.stderr)
        return 2
    cells = sprite_cells(Path(argv[0]))
    prog = Path(argv[1]).read_bytes()
    mame, out = Path(argv[2]), Path(argv[3])
    out.mkdir(parents=True, exist_ok=True)
    rd = lambda d, a, b: palette((mame / d / a).read_bytes(), (mame / d / b).read_bytes()).astype(np.int64)
    arc6s = rd("stagepal6", "frame_pal.bin", "frame_palx.bin")
    fight = (mame / DUMP[0] / DUMP[1]).exists()
    arc6 = rd(*DUMP) if fight else arc6s
    msx6 = look67.pal_text(m27.PALETTES[6])
    own = look67.match(arc6[256:512], msx6)
    o = 256 + 16 * PAL
    L = lambda a: struct.unpack_from(">I", prog, a)[0]
    rep = [f"map 6's palette 1 from {'w2 tick 300 (boss6pal)' if fight else 'the level start (stagepal6; no boss6pal)'}"
           f", the same as the level-start dump: {bool((arc6[o:o + 16] == arc6s[o:o + 16]).all())}",
           f"palette 1 -> map 6 entries {[int(own[16 * PAL + i]) for i in range(16)]}"]
    ats = {"2c": list(frame_set(prog, 0x2C)) + [L(GUNS + 4 * k) for k in range(3)], "2a": list(frame_set(prog, 0x2D))}
    assert len(ats["2c"]) == 11 and len(ats["2a"]) == 8, {k: len(v) for k, v in ats.items()}
    sets = {name: convert(prog, cells, a, arc6, own) for name, a in ats.items()}
    for name, (right, left, bad, _) in sets.items():
        arcp = np.concatenate([r[3][r[3] > 0] for r in right]).astype(int)
        sh = look67.pixel_shift(arc6[256 + arcp][None], msx6[own[arcp]][None], np.ones((1, len(arcp)), bool))
        used = sorted({int(e) for r in right for e in np.unique(r[0][r[0] > 0])})
        rep += [f"${name.upper()}: {NAMES[name]}: entries used {used}",
                f"  straight to map 6: {sh['text']}",
                f"  mirror mismatches by picture: {bad}"]
    # B6C: $2C's 11 cells, right facing, a cell never across a bank's end
    right, left, _, _ = sets["2c"]
    blob_c, offs = bytearray(), []
    for pix, *_ in right:
        data = cell_bytes(pix)
        if len(blob_c) // BANK != (len(blob_c) + len(data) - 1) // BANK:
            blob_c += bytes(BANK - len(blob_c) % BANK)
        offs.append(len(blob_c))
        blob_c += data
    # B6A: $2A's 8 bodies in BS5's strips (cut_strips places them in map 5's homes only to check they fit one boss's
    # room; map 6's homes are M6c's)
    ra, la, _, _ = sets["2a"]
    strips, blob_a = cut_strips(ra, [[(p, ax, ay) for p, ax, ay, _ in ra], la])
    banks_c, banks_a = math.ceil(len(blob_c) / BANK), math.ceil(len(blob_a) / BANK)
    (out / "boss6c.bin").write_bytes(bytes(blob_c))
    (out / "boss6a.bin").write_bytes(blob_a)
    (out / "boss6c.inc").write_text(
        "; generated by tools/msxboss6.py: map 6's $2C v2 at 80 %, straight to map 6's palette (the blob B6C)\n"
        f"B6C_SET:    equ {len(blob_c)}            ; the right facing's 11 cells (the left: mirrored while loading)\n"
        f"B6C_BANKS:  equ {banks_c}\nB6C_CELLS:  equ 11\n")
    (out / "boss6a.inc").write_text(
        "; generated by tools/msxboss6.py: map 6's $2A v2 at 80 %, straight to map 6's palette (the blob B6A)\n"
        f"B6A_SET:    equ {len(blob_a)}            ; the right facing's 8 bodies in strips (the left: mirrored)\n"
        f"B6A_BANKS:  equ {banks_a}\nB6A_NSTR:   equ {len(strips)}\nB6A_STRIP:  equ {STRIP}\n")
    rows = ["; generated by tools/msxboss6.py (M6a5): map 6's robots' own sets, for M6c's pictures (VRAM homes: M6c's)",
            "b6c_tab:  ; $2C's cells 1-11 (bodies 1-8, guns 1-3) per facing (right, left): w, h, dx, dy (top left from "
            "the feet)"]
    for s in (right, left):
        rows += [f"        db {c[0].shape[1]},{c[0].shape[0]},{-c[1]},{-c[2]}" for c in s]
    rows += ["b6c_off:  ; by cell: its bytes' offset in B6C", "        dw " + ",".join(str(v) for v in offs),
             "b6a_sb:   ; $2A's bodies 1-8: its first strip, its strips"]
    first = 0
    for k in range(8):
        n = sum(1 for st in strips if st[0] == k)
        rows.append(f"        db {first},{n}")
        first += n
    rows.append("b6a_st:   ; a strip: w, h, dx right, dx left, dy (from the feet), its bytes' offset in B6A (word)")
    rows += [f"        db {w},{h},{dxr},{dxl},{dy}\n        dw {off}" for _, _, _, w, h, dxr, dxl, dy, off in strips]
    (out / "boss6_cells.inc").write_text("\n".join(rows) + "\n")
    np.savez_compressed(out / "boss6.npz", **{f"c{name}_{fi}_{k}": s[fi][k][0] for name, s in sets.items()
                                             for fi in range(2) for k in range(len(s[0]))},
                        **{f"anchors_{name}": np.array([[(c[1], c[2]) for c in s[fi]] for fi in range(2)])
                           for name, s in sets.items()})
    rep.append(f"B6C: {len(blob_c)} bytes, {banks_c} banks (11 cells, one facing); B6A: {len(blob_a)} bytes with the "
               f"bank pads, {banks_a} banks ({len(strips)} strips of up to {STRIP} lines, one facing)")
    (out / "boss6.txt").write_text("\n".join(rep) + "\n")
    print("\n".join(rep))
    if preview:
        sheet = []
        for name, frames in (("2c", (0, 2, 4, 6)), ("2a", (0, 2, 4, 6))):
            right, left, bad, arcl = sets[name]
            row = []
            for f in frames:
                row.append((f"${name.upper()} f{f + 1}: arcade 80 %", look67.arc_rgb(right[f][3], arc6)))
                row.append(("new set", look67.rgb(right[f][0], msx6)))
                row.append(("left, mirrored", look67.rgb(left[f][0], msx6)))
                if bad[f]:
                    row.append((f"arcade's left ({bad[f]} px differ)", look67.arc_rgb(arcl[f], arc6)))
            sheet.append(row)
        right = sets["2c"][0]
        sheet.append([(f"$2C gun {k - 7}: arcade", look67.arc_rgb(right[k][3], arc6)) for k in range(8, 11)]
                     + [(f"gun {k - 7}: new set", look67.rgb(right[k][0], msx6)) for k in range(8, 11)])
        if snaps:
            sheet.append([(f"MAME {s.parent.parent.name} {s.name}", Image.open(s).convert("RGB")) for s in snaps
                          if s.exists()])
        look67.sheet(sheet, 2, "Map 6's robots at 80 %: the arcade's fight colours (w2 tick 300), their own sets "
                               "straight to map 6's palette (one facing stored, the other mirrored), MAME").save(preview)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
