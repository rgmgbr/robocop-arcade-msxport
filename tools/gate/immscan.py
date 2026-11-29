#!/usr/bin/env python3
"""immscan.py LOG...: every write that acts at once (R#2, R#7, R#23, R#25, R#26, R#27, the palette) in
raster timing logs (tools/gate/tl.tcl), wherever it lands in the frame, not only in the split.

Each write is placed on the raster (gatelib's grid) and counted by where it lands:
  - the vertical blank (display lines 212-261) and the split's blank lines 200-202: never seen;
  - line 199 past its active area: never seen;
  - a shown line (0-198, 203-211) while R#1's display bit is off for that line (an R#1 write acts from
    the next line: the write's own line still has the old bit): not seen. The bit before the log's first
    R#1 write is the header's (tl.tcl writes R#1 as it was when the log began; b6k: a log begun inside a
    round change's set-up, the display off since fx_restart, had its set-up's writes counted as shown),
    on for a log without one;
  - A SHOWN LINE WITH THE DISPLAY ON (line 199 inside its active area included): a glitch. The gate fails
    on any; the first of each log are listed (frame, line, tick, the write).
Line 199 follows R#1's display bit as the other shown lines do (TRB1b): the split's display off lands in
line 199 and acts from line 200, so the split's own writes in line 199 still count as shown (the write's
line keeps the old bit). Until TRB1b line 199 counted as shown whatever the bit: on the FS-A1FX with the
Z80's turbo, map 2's set-up (FAR7 si_loop through wrreg, interrupts off, R#1 = 34 since the play exit's
VBL 74 frames before the next split) wrote R#7 = 1 (it was 1) at line 199/342, and was counted as shown.
The same write lands at lines 16-252 on the other machines, the display off there too.
A known limit (I): with the display off a line shows the border (R#7's colour); an R#7 or border palette
change there would show, and the log has no R#7 nor palette state at its start to tell.
The log's first frame is partial and left out. On a shown line the whole line counts as active.

Prints a line a log, then "PASS|FAIL immscan: N writes at once in a shown line with the display on ...".
"""
from __future__ import annotations

import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gatelib import BLANK, PLAY_END, active, h_of, is_at_once, run_main, short, tl_events, tl_map_fault, tl_start, verdict  # noqa: E402

SHOWN = "shown line, display on"
PLACES = ("vblank 212-261", "blank 200-202", "line 199 past its active area", "shown line, display off", SHOWN)


def analyse(path: str) -> tuple:
    evs, _, _, _ = tl_events(path)
    evs.sort(key=lambda e: e[6])
    r18 = 0
    bl0 = (tl_start(path).get(1, 64) >> 6) & 1
    bl_last, bl_prev, bl_at = bl0, bl0, (-1, -1)
    c, shown = Counter(), []
    for k, ln, x, kind, num, val, _ in evs:
        if kind == "R" and num == 18:
            r18 = int(val)
        if kind == "R" and num == 1:
            bl_prev, bl_last, bl_at = bl_last, (int(val) >> 6) & 1, (k, ln)
            continue
        if not is_at_once(kind, num) or k < 1:
            continue
        bl = bl_prev if (k, ln) == bl_at else bl_last
        if ln >= 212:
            c[PLACES[0]] += 1
        elif BLANK[0] <= ln <= BLANK[1]:
            c[PLACES[1]] += 1
        elif ln == PLAY_END and x >= active(h_of(r18))[1]:
            c[PLACES[2]] += 1
        elif bl:
            c[SHOWN] += 1
            shown.append((k, ln, x, "%s%s=%s" % (kind, num, val)))
        else:
            c[PLACES[3]] += 1
    return c, shown


def run(logs: list, gate: str = "immscan", maps: dict | None = None) -> tuple:
    """maps: {log: the map its scene shows} (gatelib.tl_map_fault)"""
    tot, out, wrong = Counter(), [], []
    for p in logs:
        c, shown = analyse(p)
        tot.update(c)
        out.append("%s: %s%s" % (short(p), ", ".join("%s %d" % (k, c[k]) for k in PLACES if c[k]),
                                 "; shown: %s" % shown[:6] if shown else ""))
        f = tl_map_fault(p, maps[p]) if maps and p in maps else None
        if f:
            wrong.append("%s: not map %d: %s" % (short(p), maps[p], f))
    text = "%d writes at once in a shown line with the display on (%d logs; %s)" % (
        tot[SHOWN], len(logs), ", ".join("%s %d" % (k, tot[k]) for k in PLACES[:4]))
    if wrong:
        text += "; " + "; ".join(wrong[:4])
    return bool(logs) and tot[SHOWN] == 0 and sum(tot.values()) > 0 and not wrong, gate, text, out + wrong


def main(argv: list) -> bool:
    if not argv:
        print(__doc__)
        return False
    ok, gate, text, out = run(argv)
    print("\n".join(out))
    verdict(ok, gate, text)
    return ok


if __name__ == "__main__":
    run_main("immscan", main)
