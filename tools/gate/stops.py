#!/usr/bin/env python3
"""stops.py [--ref REF] [--save REF] [--tol-stops N] [--tol-lost N] [--tol-pause N] [--max-stops N] [--map N]
         [--end S] --run NAME LO HI TICKS PICS [--run ...]

The stops the player sees in a run's window [LO, HI) s, from its logs of logic ticks (TICKS:
OUT/TAG_ticks.txt) and of pictures shown (PICS: OUT/TAG_pics.txt): between two pictures shown, the VBLs
(from the game's VBL count, unwrapped by the time) and the ticks run.

  - A stop is a picture that came 7 to 30 VBLs after the last one with one tick run: a freeze, then
    one step (a burst of 2-3 ticks in a long picture is P7's cadence, the game keeping its pace).
    The VBLs lost in it are its gap less the 2 a picture takes.
  - A pause is a gap of more than 30 VBLs (0.5 s), whatever ran in it: a stage's end, a text, a game
    over, or the game stopped. Their number and their VBLs are counted, none left out.
  - The window's end: the VBLs from its last picture to the window's end (HI, or the run's end --end
    when sooner): a game that stops for good leaves a long one.
Also printed: the pictures' gaps (VBLs: pictures) and the ticks a picture (the walk's rhythm).

The gate, against a reference run's rows (--ref REF): the stops at most the reference's plus
--tol-stops (2), the VBLs lost at most the reference's plus --tol-lost (12), the pauses no more than the
reference's, their VBLs and the end's at most the reference's plus --tol-pause (30); with --map N every
tick of the window on map N in play (flow 0); a run and window without a reference row fails. Or a
bound of its own: --max-stops N. With neither nothing is judged: FAIL, unless --save makes the
reference.

Prints a row a run, then "PASS|FAIL stops: ...".
"""
from __future__ import annotations

import argparse
import bisect
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gatelib import GateError, read_rows, read_ticks, ref_load, ref_need, ref_save, run_main, vbl_rate, vbls, verdict, window_fault  # noqa: E402

STOP_VBLS = 7                       # a picture this late with one tick run is a stop
PAUSE_VBLS = 30                     # a longer gap (0.5 s) is a pause
SAVED = ("stops", "lost", "pauses", "pause_vbls", "end_vbls", "pictures")


def measure(ticks: list, pics: list, lo: float, hi: float, end: float | None = None) -> dict:
    tt = [r[0] for r in ticks]
    rate = vbl_rate(pics)
    p = [r for r in pics if lo <= r[0] < hi]
    gaps, per = Counter(), Counter()
    stops = lost = n = pauses = pause_vbls = 0
    longest = (0, 0.0)
    for a, b in zip(p, p[1:]):
        gap = vbls(b[0] - a[0], b[1] - a[1], rate)
        if gap > PAUSE_VBLS:
            pauses += 1
            pause_vbls += gap
            longest = max(longest, (gap, a[0]))
            continue
        k = bisect.bisect_left(tt, b[0]) - bisect.bisect_left(tt, a[0])
        n += 1
        gaps[gap] += 1
        per[k] += 1
        if gap >= STOP_VBLS and k == 1:
            stops += 1
            lost += gap - 2
    stop = min(hi, end) if end else hi
    end_vbls = max(0, round((stop - (p[-1][0] if p else lo)) * rate))
    return dict(pictures=n, stops=stops, lost=lost, pauses=pauses, pause_vbls=pause_vbls, end_vbls=end_vbls,
                longest_pause=longest, gaps=dict(sorted(gaps.items())), per=dict(sorted(per.items())))


def run(runs: list, ref: str | None = None, save: str | None = None, tol_stops: int = 2, tol_lost: int = 12,
        max_stops: int | None = None, gate: str = "stops", tol_pause: int = PAUSE_VBLS) -> tuple:
    """runs: [(name, lo, hi, ticks file, pics file[, the scene's map or None, the run's end s or None])]"""
    refd = ref_load(ref) if ref else {}
    out, rows, bad, judged = [], [], [], 0
    tot = Counter()
    for r_ in runs:
        name, lo, hi, tf, pf = r_[:5]
        want, end = (tuple(r_[5:7]) + (None, None))[:2]
        for p in (tf, pf):
            if not os.path.exists(p):
                raise GateError("no log %s" % p)
        lo, hi = float(lo), float(hi)
        ticks = read_ticks(tf)
        m = measure(ticks, read_rows(pf, 2), lo, hi, end)
        window = "%g-%g" % (lo, hi)
        rows.append((name, window, {k: m[k] for k in SAVED}))
        tot.update({k: m[k] for k in ("stops", "lost", "pauses")})
        line = "%-8s %7s s: %d pictures, %d stops (%.2f a second), %d VBLs lost (%.1f %% of the time), %d pauses " \
               "(%d VBLs%s), %d VBLs from the last picture to the end; gaps (VBLs: pictures) %s; ticks a picture %s" % (
                   name, window, m["pictures"], m["stops"], m["stops"] / (hi - lo), m["lost"], 100 * m["lost"] / 60 / (hi - lo),
                   m["pauses"], m["pause_vbls"], ", the longest %d at %.2f s" % m["longest_pause"] if m["pauses"] else "",
                   m["end_vbls"], m["gaps"], m["per"])
        why = []
        if not m["pictures"]:
            why.append("no picture in the window")
        if want is not None:
            f = window_fault(ticks, lo, hi, int(want))
            if f:
                why.append("not map %d in play: %s" % (int(want), f))
        r = refd.get((gate.split()[0], name, window))
        if r:
            judged += 1
            ref_need(r, SAVED, gate.split()[0], name, window)
            line += " | reference %d stops, %d VBLs lost, %d pauses (%d VBLs), %d VBLs at the end" % (
                r["stops"], r["lost"], r["pauses"], r["pause_vbls"], r["end_vbls"])
            if m["stops"] > r["stops"] + tol_stops:
                why.append("%d stops more" % (m["stops"] - r["stops"]))
            if m["lost"] > r["lost"] + tol_lost:
                why.append("%d VBLs lost more" % (m["lost"] - r["lost"]))
            if m["pauses"] > r["pauses"]:
                why.append("%d pauses more (the longest %d VBLs at %.2f s)" % ((m["pauses"] - r["pauses"],) + m["longest_pause"]))
            if m["pause_vbls"] > r["pause_vbls"] + tol_pause:
                why.append("%d VBLs more in pauses" % (m["pause_vbls"] - r["pause_vbls"]))
            if m["end_vbls"] > r["end_vbls"] + tol_pause:
                why.append("the last picture %d VBLs before the end (reference %d): the game stopped" % (m["end_vbls"], r["end_vbls"]))
        elif ref:
            line += " | no reference row"
            why.append("no reference row")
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
    total = "%d stops, %d VBLs lost, %d pauses in %d runs" % (tot["stops"], tot["lost"], tot["pauses"], len(runs))
    if not judged:
        ok = bool(save) and bool(rows) and not bad
        text = total + ("; saved as the reference %s" % os.path.basename(save) if save else "; no reference nor bound to judge them")
        if bad:
            text += "; " + "; ".join(bad[:6])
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
    ap.add_argument("--tol-pause", type=int, default=PAUSE_VBLS)
    ap.add_argument("--max-stops", type=int)
    ap.add_argument("--map", type=int, help="the map every tick of the windows must show, in play")
    ap.add_argument("--end", type=float, help="the run's end (s), when it comes before a window's")
    ap.add_argument("--run", nargs=5, action="append", required=True, metavar=("NAME", "LO", "HI", "TICKS", "PICS"))
    a = ap.parse_args(argv)
    ok, gate, text, out = run([tuple(r) + (a.map, a.end) for r in a.run], a.ref, a.save, a.tol_stops, a.tol_lost,
                              a.max_stops, tol_pause=a.tol_pause)
    print("\n".join(out))
    verdict(ok, gate, text)
    return ok


if __name__ == "__main__":
    run_main("stops", main)
