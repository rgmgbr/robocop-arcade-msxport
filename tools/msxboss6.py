#!/usr/bin/env python3
"""Map 6's robots, $2C v2 and $2A v2, in map 6's colours by load-time tables (docs/dossiers/F11_map6.md 5; LK67's
plan: no new pictures for them).

- $2C is ED-209: map 1's blob ED (tools/msxed209.py: 8 bodies and 3 gun frames at 80 %, stage 1's entries) is loaded
  through a 16-entry table into map 6's palette.
- $2A shares $2D's frame records: map 5's blob BS5 (tools/msxboss5.py: 8 bodies at 80 %, map 5's entries with entry 10
  as 021, its boss-point colour) is loaded through a second table.
- The arcade's colours at the fight: palette 1 from a dump at w2's tick 300 (M6a4: the dossier's mamewalk6.lua with
  w2's pins, the palette RAM $310000/$314000 dumped with the snapshot) in <mame>/boss6pal when there; it equals the
  level-start dump (stagepal6) entry for entry (V), which is used without it.
- Each table entry: the map 6 entry that costs the source entry's pixels least (their map 6 colours, matched by the
  user's rule, tools/look67.py: CIELAB, hue weighted, lightness guarded), never 0 or 15. A conflict is a source
  entry whose pixels would each go to different map 6 entries: the pixels that lose are counted and shown.

Writes <out>/boss6_tab.inc (b6_t2c, b6_t2a: 16 bytes each, msx/boss6.asm), <out>/boss6.txt (the colour shifts and the
conflicts) and, with --preview, a sheet: the arcade at 100 % in the fight's colours, the ideal 80 % conversion straight
into map 6's palette, and the shipped one (the reused set through its table), both facings for $2A, beside MAME's
snapshots (--snap, repeatable).

usage: msxboss6.py <set.zip> <maincpu.bin> <mame dir (frame/, stagepal5/, boss6pal/)> <out dir> [--preview PNG] [--snap PNG]...
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import look67  # noqa: E402
import m27  # noqa: E402
from enemy_frames import frame_set  # noqa: E402
from levelmap import palette  # noqa: E402
from msxed209 import GUNS  # noqa: E402
from msxed25 import ed_match, vpic  # noqa: E402
from msxlevel import STAGE1_PAL  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

PAL = 1                 # palette 1 (the objects' 16 + 16 x 1)
GREEN5 = (10, "021")    # tools/msxboss5.py: map 5's entry 10 at its boss point (BS5's entries assume it)
DUMP = ("boss6pal", "t00300_pal.bin", "t00300_palx.bin")


def pens_ed(prog, cells, arc1):
    """Map 1's blob ED: its 8 bodies and 3 guns as virtual pens at 80 %, and the pens' stage 1 entries."""
    import struct
    L = lambda a: struct.unpack_from(">I", prog, a)[0]
    best1, _ = ed_match(arc1, m27.to_bytes(m27.parse(STAGE1_PAL)))
    ats = list(frame_set(prog, 0x2C)) + [L(GUNS + 4 * k) for k in range(3)]
    return [vpic(prog, cells, at, False, PAL, arc1)[0] for at in ats], best1


def pens_bs5(prog, cells, arc5):
    """Map 5's blob BS5 ($2D's 8 bodies at 80 %), its entries as tools/msxboss5.py makes them."""
    pal = m27.PALETTES[5].split()
    pal[GREEN5[0]] = GREEN5[1]
    best5 = look67.match(arc5[256:512].astype(np.int64), look67.pal_text(" ".join(pal)))
    return [vpic(prog, cells, at, False, PAL, arc5)[0] for at in frame_set(prog, 0x2D)], best5


def table_for(pens, src, arc6, tgt6):
    """The load-time table and its conflicts [(source entry, pixels, pixels whose own best differs, dE mean)]."""
    v = np.concatenate([p[p > 0].ravel() for p in pens]).astype(int)
    e = src[v]
    own = look67.match(arc6[256:512].astype(np.int64), tgt6)
    table, conf = np.arange(16), []
    for k in range(1, 16):
        sel = v[e == k]
        if not len(sel):
            continue
        cnt = np.bincount(sel, minlength=256)
        used = np.nonzero(cnt)[0]
        c = look67.cost(arc6[256 + used].astype(np.int64), tgt6[1:15]) * cnt[used][:, None]
        table[k] = 1 + int(c.sum(0).argmin())
        lose = int(sum(cnt[u] for u in used if own[u] != table[k]))
        if lose:
            conf.append((k, len(sel), lose, sorted({int(own[u]) for u in used if own[u] != table[k]})))
    return table, conf, own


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
    arc1 = rd("frame", "frame_pal.bin", "frame_palx.bin")
    arc5 = rd("stagepal5", "frame_pal.bin", "frame_palx.bin")
    arc6s = rd("stagepal6", "frame_pal.bin", "frame_palx.bin")
    fight = (mame / DUMP[0] / DUMP[1]).exists()
    arc6 = rd(*DUMP) if fight else arc6s
    msx6 = look67.pal_text(m27.PALETTES[6])
    o = 256 + 16 * PAL
    rep = [f"map 6's palette 1 from {'w2 tick 300 (boss6pal)' if fight else 'the level start (stagepal6; no boss6pal)'}",
           f"  the same as the level-start dump (stagepal6): {bool((arc6[o:o + 16] == arc6s[o:o + 16]).all())}; "
           f"entries differing: {[i for i in range(16) if (arc6[o + i] != arc6s[o + i]).any()]}"]
    inc = ["; generated by tools/msxboss6.py: map 6's robots' load-time colour tables (source entry -> map 6 entry)"]
    sets = {}
    for name, (pens, src) in (("2c", pens_ed(prog, cells, arc1)), ("2a", pens_bs5(prog, cells, arc5))):
        table, conf, own = table_for(pens, src, arc6, msx6)
        sets[name] = (pens, src, table, own)
        allp = np.concatenate([p.ravel() for p in pens]).astype(int)
        m = allp > 0
        shipped = look67.pixel_shift(arc6[256 + allp][None], msx6[table[src[allp]]][None], m[None])
        ideal = look67.pixel_shift(arc6[256 + allp][None], msx6[own[allp]][None], m[None])
        rep.append(f"${name.upper()} ({'map 1 ED' if name == '2c' else 'map 5 BS5'}): table "
                   f"{dict((k, int(v)) for k, v in enumerate(table) if k)}")
        rep.append(f"  shipped (through the table): {shipped['text']}")
        rep.append(f"  ideal (each pen straight to map 6): {ideal['text']}")
        lost = sum(c[2] for c in conf)
        rep.append(f"  conflicts: {len(conf)} source entries, {lost} of {int(m.sum())} px "
                   f"({100 * lost / max(1, int(m.sum())):.1f} %) not on their own best entry: "
                   + "; ".join(f"entry {k}: {lo} of {n} px would rather be {w}" for k, n, lo, w in conf))
        inc.append(f"b6_t{name}:   db " + ",".join(f"{int(v)}" for v in table))
    (out / "boss6_tab.inc").write_text("\n".join(inc) + "\n")
    (out / "boss6.txt").write_text("\n".join(rep) + "\n")
    print("\n".join(rep))
    if preview:
        rows = []
        for name, frames in (("2c", (0, 2, 4)), ("2a", (0, 2, 4))):
            pens, src, table, own = sets[name]
            row = []
            for f in frames:
                p = pens[f]
                row.append((f"${name.upper()} f{f + 1} arcade colours 80 %", look67.arc_rgb(p, arc6)))
                row.append(("straight to map 6", look67.rgb(np.where(p > 0, own[p], 0), msx6)))
                e = np.where(p > 0, table[src[p]], 0)
                row.append(("shipped (table)", look67.rgb(e, msx6)))
                if name == "2a" and f == 0:
                    row.append(("shipped, left (mirrored)", look67.rgb(e[:, ::-1], msx6)))
            rows.append(row)
        if name == "2a":
            pass
        gun = [(f"$2C gun {k + 1} shipped", look67.rgb(np.where(sets["2c"][0][8 + k] > 0,
                                                                  sets["2c"][2][sets["2c"][1][sets["2c"][0][8 + k]]], 0),
                                                         msx6)) for k in range(3)]
        rows.append(gun)
        if snaps:
            rows.append([(f"MAME {s.name}", Image.open(s)) for s in snaps if s.exists()])
        look67.sheet(rows, 2, "Map 6's robots at 80 %: the arcade's fight colours (w2 tick 300), straight, and as "
                              "shipped (map 1's ED and map 5's BS5 through load-time tables)").save(preview)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
