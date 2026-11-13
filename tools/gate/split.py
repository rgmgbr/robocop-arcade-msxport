#!/usr/bin/env python3
"""split.py LOG...: the Z80's HUD split in raster timing logs (tools/gate/tl.tcl), frame by frame.

A split is a display off (R#1 = 34) in display lines 190-261 and the display on (R#1 = 98) after it.
By openMSX 21's model (gatelib: R#1 acts from the next line's latch, R#2, R#7, R#23, R#25-R#27 and the
palette where the beam is) the gate wants, in every frame with a split:
  - one split only;
  - the display off after line 199's latch and before line 200's (earlier, line 199 is blanked;
    later, line 200 shows the play field's page with the strip's scroll);
  - the display on before line 203's latch (later, the glyphs' first line is lost);
  - between them no write that acts at once inside line 199's active area, nor in the strip's glyph
    lines 203-211 (64 ticks of margin on each side).
The play field's R#18 moves a line's latch and active area (h); the last R#18 written before the
split is the one in force.

Prints each log's counts and the display off, display on and first at-once write's places (line/tick:
min, 1 %, median, 99 %, max), then "PASS|FAIL split: N splits in M logs; ...".
"""
from __future__ import annotations

import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gatelib import BLANK, PLAY_END, STRIP, active, h_of, is_at_once, latch, pct, run_main, short, tl_events, verdict  # noqa: E402

OFF, ON = "34", "98"                # R#1 as the split writes it: the display off, on (msx/isrfar.asm)
BAD = ("double split", "early display off", "late display off", "late display on",
       "at once in line 199", "at once in the strip")


def analyse(path: str, lines: int = 262) -> tuple:
    evs, _, _, spread = tl_events(path, lines)
    evs.sort(key=lambda e: e[6])
    r18 = 0
    fr = {}
    for e in evs:
        if e[3] == "R" and e[4] == 18:
            r18 = int(e[5])
        fr.setdefault(e[0], []).append(e + (r18,))
    st, bad = Counter(), []
    offs, ons, first = [], [], []
    for k in sorted(fr):
        ev = fr[k]
        so = [i for i, e in enumerate(ev) if e[3] == "R" and e[4] == 1 and e[5] == OFF and 190 <= e[1] < 262]
        if not so:
            continue
        st["splits"] += 1
        if len(so) > 1:
            bad.append(("double split", k, [(ev[i][1], ev[i][2]) for i in so]))
        off = ev[so[0]]
        h = h_of(off[7])
        lb, rb = active(h)
        offs.append((off[1], off[2]))
        if (off[1], off[2]) >= (PLAY_END + 1, latch(h)):
            bad.append(("late display off", k, off[1], off[2], "h", h))
        if (off[1], off[2]) < (PLAY_END, latch(h)):
            bad.append(("early display off", k, off[1], off[2], "h", h))
        i1 = next((i for i in range(so[0] + 1, len(ev)) if ev[i][3] == "R" and ev[i][4] == 1 and ev[i][5] == ON), None)
        if i1 is None:
            st["splits without a display on in the frame"] += 1
            continue
        on = ev[i1]
        ons.append((on[1], on[2]))
        if (on[1], on[2]) >= (STRIP[0], latch(7)):
            bad.append(("late display on", k, on[1], on[2]))
        seen = False
        for e in ev[so[0] + 1:i1]:
            if not is_at_once(e[3], e[4]):
                continue
            if not seen:
                seen = True
                first.append((e[1], e[2]))
            if e[1] == PLAY_END and e[2] < rb:
                bad.append(("at once in line 199", k, e[3], e[4], e[5], e[1], e[2], "px", max(0, (e[2] - lb) // 4)))
            if STRIP[0] <= e[1] <= STRIP[1] and lb - 64 < e[2] < rb + 64:
                bad.append(("at once in the strip", k, e[3], e[4], e[1], e[2]))
    for b in bad:
        st[b[0]] += 1
    out = ["%s: grid spread %d" % (short(path), spread)]
    for key, n in sorted(st.items()):
        out.append("  %-28s %d" % (key, n))
    out.append("  display off (min, 1%%, median, 99%%, max): %s" % pct(offs))
    out.append("  display on  (min, 1%%, median, 99%%, max): %s" % pct(ons))
    out.append("  first write that acts at once: %s (the blank lines are %d-%d)" % (pct(first), BLANK[0], BLANK[1]))
    out += ["    %s" % (b,) for b in bad[:12]]
    return st, bad, out


def run(logs: list, gate: str = "split") -> tuple:
    tot, out = Counter(), []
    for p in logs:
        st, _, o = analyse(p)
        tot.update(st)
        out += o
    text = "%d splits in %d logs; %s" % (tot["splits"], len(logs), ", ".join("%s %d" % (b, tot[b]) for b in BAD))
    ok = tot["splits"] > 0 and not any(tot[b] for b in BAD)
    return ok, gate, text, out


def main(argv: list) -> bool:
    if not argv:
        print(__doc__)
        return False
    ok, gate, text, out = run(argv)
    print("\n".join(out))
    verdict(ok, gate, text)
    return ok


if __name__ == "__main__":
    run_main("split", main)
