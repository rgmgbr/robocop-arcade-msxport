#!/usr/bin/env python3
"""idelay.py --labels BASE [--max T] LOG...: how long the Z80's split waits for its interrupt, in
raster timing logs (tools/gate/tl.tcl).

For every split (the display off, R#1 = 34, followed by the sprites off, R#8 = 42, within three
register writes):
  - the FH's own time from the grid: the end of display line 197, VDP tick 1282 + 4 (h - 7), h from
    the play field's R#18 in force (the V9958 keeps R#18 0);
  - rel = the display off's time less that, in VDP ticks (6 a Z80 T-state at 3,579,545 Hz);
  - the delay = rel less the log's least rel (the interrupt taken at once), in T-states: what a DI
    section of the main program cost;
  - the slack: line 200's R#1 latch is rel 2966 whatever h, so slack = 2966 - the least rel; the
    margin = slack - the worst delay;
  - a late display off: rel >= 2966 (line 200 would show the play field's page under the strip's
    scroll).
The gate: no late display off (and, with --max T, no delay over T T-states). Also listed: the longest
delays with the PC and IFF1 the FH's rise found (tl.tcl's H token), and the PCs where an FH rose with
the interrupts off outside the RAM the interrupt routines run in (MAPRAM to ERAM), named by the
labels: the DI sections that make the delay.

BASE: the ROM's path without its extension (its labels beside it).
Prints each log's numbers, then "PASS|FAIL idelay: N splits, worst delay ... T, least margin ... T".
"""
from __future__ import annotations

import argparse
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gatelib import TPL, Labels, active, h_of, latch, run_main, short, tl_events, verdict, tl_map_fault  # noqa: E402

FH_LINE = 197                                       # the split's FH: the end of this display line
LATCH_REL = 3 * TPL + latch(7) - active(7)[1]       # line 200's latch from line 197's end: 2966 ticks


def analyse(path: str, lab: Labels) -> tuple:
    evs, v0, period, spread = tl_events(path)
    evs.sort(key=lambda e: e[6])
    ram = (lab("MAPRAM"), lab("ERAM"))
    r18 = 0
    last_h = None
    splits, di_pcs, h_n = [], Counter(), 0
    for i, (k, ln, x, kind, num, val, t) in enumerate(evs):
        if kind == "R" and num == 18:
            r18 = int(val)
        if kind == "H":
            h_n += 1
            pc, iff, _, ba = val.split("/")
            last_h = (int(pc, 16), int(iff), int(ba, 16))
            if int(iff) == 0 and not ram[0] <= int(pc, 16) < ram[1]:
                di_pcs[(int(pc, 16), int(ba, 16))] += 1
            continue
        if kind == "R" and num == 1 and val == "34" and 190 <= ln < 262:
            nxt = [f for f in evs[i + 1:i + 6] if f[3] == "R"][:3]
            if not any(f[4] == 8 and f[5] == "42" for f in nxt):
                continue
            h = h_of(r18)
            t_fh = v0 + k * period + (FH_LINE - 212) * TPL + active(h)[1] - 202
            splits.append((t - t_fh, k, ln, x, h, last_h))
    if not splits:
        return None, ["%s: no splits" % short(path)]
    least = min(s[0] for s in splits)
    slack = LATCH_REL - least
    dl = sorted((s[0] - least) / 6.0 for s in splits)
    late = [s for s in splits if s[0] >= LATCH_REL]

    def where(lh):
        return "-" if lh is None else "%04x/%d %s" % (lh[0], lh[1], lab.pc_name(lh[0], lh[2]))
    out = ["%s: %d splits, grid spread %d; display off at once rel %d ticks; slack %d ticks = %.1f T" % (
        short(path), len(splits), spread, least, slack, slack / 6.0)]
    out.append("  delay T (min/50%%/99%%/99.9%%/max): %.1f / %.1f / %.1f / %.1f / %.1f; margin to the latch %.1f T; "
               "late display offs %d" % (dl[0], dl[len(dl) // 2], dl[len(dl) * 99 // 100], dl[len(dl) * 999 // 1000],
                                         dl[-1], slack / 6.0 - dl[-1], len(late)))
    hist = Counter(int(d // 10) * 10 for d in dl)
    out.append("  delay histogram (T, 10 T bins): " + " ".join("%d:%d" % kv for kv in sorted(hist.items())))
    out.append("  the longest delays (T, frame, line/tick, h, the FH's PC/IFF1):")
    for s in sorted(splits, key=lambda s: -s[0])[:8]:
        out.append("    %6.1f  f%-5d %d/%d h%d  %s" % ((s[0] - least) / 6.0, s[1], s[2], s[3], s[4], where(s[5])))
    out.append("  FH rises with the interrupts off outside the interrupt routines' RAM (%d of %d), by PC:" % (
        sum(di_pcs.values()), h_n))
    for (pc, ba), n in sorted(di_pcs.items(), key=lambda q: -q[1])[:12]:
        out.append("    %04x (bank %02x at A000h) %5d  %s" % (pc, ba, n, lab.pc_name(pc, ba)))
    return (dl, slack / 6.0, len(late)), out


def run(lab: Labels, logs: list, max_t: float | None = None, gate: str = "idelay", maps: dict | None = None) -> tuple:
    """maps: {log: the map its scene shows} (gatelib.tl_map_fault)"""
    out, n, worst, margin, late = [], 0, 0.0, None, 0
    alld, wrong = [], []
    for p in logs:
        r, o = analyse(p, lab)
        out += o
        f = tl_map_fault(p, maps[p]) if maps and p in maps else None
        if f:
            wrong.append("%s: not map %d: %s" % (short(p), maps[p], f))
        if r is None:
            wrong.append("%s: no split" % short(p))
            continue
        dl, slack, nl = r
        n += len(dl)
        alld += dl
        worst = max(worst, dl[-1])
        margin = slack - dl[-1] if margin is None else min(margin, slack - dl[-1])
        late += nl
    alld.sort()
    text = "%d splits in %d logs, worst interrupt delay %.1f T (99.9 %%: %.1f T), least margin to the latch %s T, " \
           "late display offs %d" % (n, len(logs), worst, alld[len(alld) * 999 // 1000] if alld else 0.0,
                                     "-" if margin is None else "%.1f" % margin, late)
    ok = n > 0 and late == 0 and not wrong
    if wrong:
        text += "; " + "; ".join(wrong[:4])
        out += wrong
    if max_t is not None:
        text += "; the bound %.1f T" % max_t
        ok = ok and worst <= max_t
    return ok, gate, text, out


def main(argv: list) -> bool:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--labels", required=True)
    ap.add_argument("--max", type=float, dest="max_t")
    ap.add_argument("logs", nargs="+")
    a = ap.parse_args(argv)
    ok, gate, text, out = run(Labels(a.labels), a.logs, a.max_t)
    print("\n".join(out))
    verdict(ok, gate, text)
    return ok


if __name__ == "__main__":
    run_main("idelay", main)
