#!/usr/bin/env python3
"""speed.py [--ref REF] [--save REF] [tolerances] --run NAME LO HI TICKS PICS [--run ...]

The game's speed in a run's window [LO, HI) s, from its logs of logic ticks (TICKS: OUT/TAG_ticks.txt,
a line at each tk_go) and of pictures shown (PICS: OUT/TAG_pics.txt, a line at each vh_applied):
  - the pictures and the ticks a second and the ticks a picture, over the time in play (a gap of more
    than 1 s between two pictures is a stage's end or a round's text, left out: tools/ticklen.py);
  - the longest gap between two pictures shown (ms): what the player sees as a stop;
  - the longest tick (tk_go to tk_go, under 1 s) in VBLs and ms.
VBLs are counted from the game's own VBL count, so 50 and 60 Hz machines read alike.

The gate, against a reference run's rows (--ref REF, written by --save from a run that passed): for
each run and window the reference has,
  - the ticks a second at least the reference's less --tol-ticks % (5);
  - the pictures a second at least the reference's less --tol-pics % (10);
  - the longest gap at most the reference's plus --tol-gap ms (34: two VBLs at 60 Hz);
  - the longest tick at most the reference's plus --tol-tick VBLs (2).
A FAIL means look: a real slowdown, or a scene that changed (then explain it and save a new reference).
Without --ref nothing is judged: FAIL, unless --save makes the reference.

Prints a row a run and window with the reference's numbers beside, then "PASS|FAIL speed: ...".
"""
from __future__ import annotations

import argparse
import bisect
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gatelib import GateError, read_rows, ref_load, ref_save, run_main, verdict  # noqa: E402

PAUSE = 1.0                         # s: a longer gap between pictures is no game play


def measure(ticks: list, pics: list, lo: float, hi: float) -> dict | None:
    """ticks: [(time, VBL count, ...)], pics: [(time, VBL count)]; None with under two pictures in play."""
    p = [r for r in pics if lo <= r[0] < hi]
    tt = [r[0] for r in ticks]
    n_p = n_t = 0
    span = out = 0.0
    gap = (0.0, 0.0)
    for a, b in zip(p, p[1:]):
        g = b[0] - a[0]
        if g > PAUSE:
            out += g
            continue
        n_t += bisect.bisect_right(tt, b[0]) - bisect.bisect_right(tt, a[0])
        n_p += 1
        span += g
        gap = max(gap, (g, b[0]))
    if not n_p:
        return None
    w = [r for r in ticks if lo <= r[0] < hi]
    tick = max(((b[0] - a[0], (b[1] - a[1]) & 255, b[0]) for a, b in zip(w, w[1:]) if b[0] - a[0] < PAUSE),
               default=(0.0, 0, 0.0))
    return dict(ticks_s=n_t / span, pics_s=n_p / span, tpp=n_t / n_p, gap_ms=1000 * gap[0], gap_at=gap[1],
                tick_vbl=tick[1], tick_ms=1000 * tick[0], tick_at=tick[2], out_s=out)


def run(runs: list, ref: str | None = None, save: str | None = None, tol_ticks: float = 5.0, tol_pics: float = 10.0,
        tol_gap: float = 34.0, tol_tick: int = 2, gate: str = "speed") -> tuple:
    """runs: [(name, lo, hi, ticks file, pics file)]"""
    refd = ref_load(ref) if ref else {}
    out, rows, bad, judged = [], [], [], 0
    for name, lo, hi, tf, pf in runs:
        for p in (tf, pf):
            if not os.path.exists(p):
                raise GateError("no log %s" % p)
        m = measure(read_rows(tf, 2), read_rows(pf, 2), float(lo), float(hi))
        window = "%g-%g" % (float(lo), float(hi))
        if m is None:
            out.append("%-8s %7s s: no game play" % (name, window))
            bad.append("%s %s: no game play" % (name, window))
            continue
        rows.append((name, window, {k: m[k] for k in ("ticks_s", "pics_s", "gap_ms", "tick_vbl", "tick_ms")}))
        line = "%-8s %7s s: %5.1f ticks/s, %5.1f pictures/s (%.2f ticks a picture), longest gap %3.0f ms at %.2f s, " \
               "longest tick %2d VBLs %3.0f ms at %.2f s" % (name, window, m["ticks_s"], m["pics_s"], m["tpp"], m["gap_ms"],
                                                           m["gap_at"], m["tick_vbl"], m["tick_ms"], m["tick_at"])
        r = refd.get((gate.split()[0], name, window))
        if r:
            judged += 1
            line += " | reference %.1f, %.1f, %.0f ms, %d VBLs" % (r["ticks_s"], r["pics_s"], r["gap_ms"], r["tick_vbl"])
            why = []
            if m["ticks_s"] < r["ticks_s"] * (1 - tol_ticks / 100):
                why.append("ticks/s %.1f %% under" % (100 * (1 - m["ticks_s"] / r["ticks_s"])))
            if m["pics_s"] < r["pics_s"] * (1 - tol_pics / 100):
                why.append("pictures/s %.1f %% under" % (100 * (1 - m["pics_s"] / r["pics_s"])))
            if m["gap_ms"] > r["gap_ms"] + tol_gap:
                why.append("longest gap +%.0f ms" % (m["gap_ms"] - r["gap_ms"]))
            if m["tick_vbl"] > r["tick_vbl"] + tol_tick:
                why.append("longest tick +%d VBLs" % (m["tick_vbl"] - r["tick_vbl"]))
            if why:
                line += " | SLOWER: " + ", ".join(why)
                bad.append("%s %s: %s" % (name, window, ", ".join(why)))
        elif ref:
            line += " | no reference row"
        out.append(line)
    if save:
        ref_save(save, gate.split()[0], rows)
    tol = "tolerances %g %% ticks/s, %g %% pictures/s, +%g ms gap, +%d VBLs tick" % (tol_ticks, tol_pics, tol_gap, tol_tick)
    if not ref:
        ok = bool(save) and bool(rows)
        text = ("%d rows saved as the reference %s" % (len(rows), os.path.basename(save))) if save else \
            "%d rows measured, no reference to judge them (--ref)" % len(rows)
    else:
        ok = judged > 0 and not bad
        text = "%d of %d rows against %s: %s; %s" % (judged, len(runs), os.path.basename(ref),
                                                     "none slower" if not bad else "; ".join(bad[:6]), tol)
    return ok, gate, text, out


def main(argv: list) -> bool:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ref")
    ap.add_argument("--save")
    ap.add_argument("--tol-ticks", type=float, default=5.0)
    ap.add_argument("--tol-pics", type=float, default=10.0)
    ap.add_argument("--tol-gap", type=float, default=34.0)
    ap.add_argument("--tol-tick", type=int, default=2)
    ap.add_argument("--run", nargs=5, action="append", required=True, metavar=("NAME", "LO", "HI", "TICKS", "PICS"))
    a = ap.parse_args(argv)
    ok, gate, text, out = run(a.run, a.ref, a.save, a.tol_ticks, a.tol_pics, a.tol_gap, a.tol_tick)
    print("\n".join(out))
    verdict(ok, gate, text)
    return ok


if __name__ == "__main__":
    run_main("speed", main)
