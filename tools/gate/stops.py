#!/usr/bin/env python3
"""stops.py [--ref REF] [--save REF] [--tol-stops N] [--tol-lost N] [--max-stops N]
         --run NAME LO HI TICKS PICS [--run ...]

The stops the player sees in a run's window [LO, HI) s, from its logs of logic ticks (TICKS:
OUT/TAG_ticks.txt) and of pictures shown (PICS: OUT/TAG_pics.txt): between two pictures shown, the VBLs
(from the game's VBL count) and the ticks run.

A stop is a picture that came 7 VBLs or more after the last one with one tick run: a freeze, then one
step (a burst of 2-3 ticks in a long picture is P7's cadence, the game keeping its pace, not a stop).
The VBLs lost in it are its gap less the 2 a picture takes. Gaps over 60 VBLs are a stage's end, left
out. Also printed: the pictures' gaps (VBLs: pictures) and the ticks a picture (the walk's rhythm).

The gate, against a reference run's rows (--ref REF): the stops at most the reference's plus
--tol-stops (2) and the VBLs lost at most the reference's plus --tol-lost (12). Or a bound of its own:
--max-stops N. With neither nothing is judged: FAIL, unless --save makes the reference.

Prints a row a run, then "PASS|FAIL stops: ...".
"""
from __future__ import annotations

import argparse
import bisect
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gatelib import GateError, read_rows, ref_load, ref_save, run_main, verdict  # noqa: E402

STOP_VBLS = 7                       # a picture this late with one tick run is a stop
END_VBLS = 60                       # a longer gap is no game play


def measure(ticks: list, pics: list, lo: float, hi: float) -> dict:
    tt = [r[0] for r in ticks]
    p = [r for r in pics if lo <= r[0] < hi]
    gaps, per = Counter(), Counter()
    stops = lost = n = 0
    for a, b in zip(p, p[1:]):
        gap = (b[1] - a[1]) & 255
        if gap > END_VBLS:
            continue
        k = bisect.bisect_left(tt, b[0]) - bisect.bisect_left(tt, a[0])
        n += 1
        gaps[gap] += 1
        per[k] += 1
        if gap >= STOP_VBLS and k == 1:
            stops += 1
            lost += gap - 2
    return dict(pictures=n, stops=stops, lost=lost, gaps=dict(sorted(gaps.items())), per=dict(sorted(per.items())))


def run(runs: list, ref: str | None = None, save: str | None = None, tol_stops: int = 2, tol_lost: int = 12,
        max_stops: int | None = None, gate: str = "stops") -> tuple:
    """runs: [(name, lo, hi, ticks file, pics file)]"""
    refd = ref_load(ref) if ref else {}
    out, rows, bad, judged = [], [], [], 0
    tot = Counter()
    for name, lo, hi, tf, pf in runs:
        for p in (tf, pf):
            if not os.path.exists(p):
                raise GateError("no log %s" % p)
        lo, hi = float(lo), float(hi)
        m = measure(read_rows(tf, 2), read_rows(pf, 2), lo, hi)
        window = "%g-%g" % (lo, hi)
        rows.append((name, window, {k: m[k] for k in ("stops", "lost", "pictures")}))
        tot.update({k: m[k] for k in ("stops", "lost")})
        line = "%-8s %7s s: %d pictures, %d stops (%.2f a second), %d VBLs lost (%.1f %% of the time); gaps " \
               "(VBLs: pictures) %s; ticks a picture %s" % (name, window, m["pictures"], m["stops"], m["stops"] / (hi - lo),
                                                           m["lost"], 100 * m["lost"] / 60 / (hi - lo), m["gaps"], m["per"])
        why = []
        if not m["pictures"]:
            why.append("no picture in the window")
        r = refd.get((gate.split()[0], name, window))
        if r:
            judged += 1
            line += " | reference %d stops, %d VBLs lost" % (r["stops"], r["lost"])
            if m["stops"] > r["stops"] + tol_stops:
                why.append("%d stops more" % (m["stops"] - r["stops"]))
            if m["lost"] > r["lost"] + tol_lost:
                why.append("%d VBLs lost more" % (m["lost"] - r["lost"]))
        elif ref:
            line += " | no reference row"
        if max_stops is not None:
            judged += 1
            if m["stops"] > max_stops:
                why.append("%d stops, over %d" % (m["stops"], max_stops))
        if why:
            line += " | STOPS: " + ", ".join(why)
            bad.append("%s %s: %s" % (name, window, ", ".join(why)))
        out.append(line)
    if save:
        ref_save(save, gate.split()[0], rows)
    total = "%d stops, %d VBLs lost in %d runs" % (tot["stops"], tot["lost"], len(runs))
    if not judged:
        ok = bool(save) and bool(rows) and not bad
        text = total + ("; saved as the reference %s" % os.path.basename(save) if save else "; no reference nor bound to judge them")
    else:
        ok = not bad
        text = "%s; %s" % (total, "none over the reference or the bound" if not bad else "; ".join(bad[:6]))
    return ok, gate, text, out


def main(argv: list) -> bool:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ref")
    ap.add_argument("--save")
    ap.add_argument("--tol-stops", type=int, default=2)
    ap.add_argument("--tol-lost", type=int, default=12)
    ap.add_argument("--max-stops", type=int)
    ap.add_argument("--run", nargs=5, action="append", required=True, metavar=("NAME", "LO", "HI", "TICKS", "PICS"))
    a = ap.parse_args(argv)
    ok, gate, text, out = run(a.run, a.ref, a.save, a.tol_stops, a.tol_lost, a.max_stops)
    print("\n".join(out))
    verdict(ok, gate, text)
    return ok


if __name__ == "__main__":
    run_main("stops", main)
