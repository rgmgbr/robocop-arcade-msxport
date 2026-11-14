#!/usr/bin/env python3
"""speed.py [--ref REF] [--save REF] [tolerances] [--map N] [--end S] --run NAME LO HI TICKS PICS [--run ...]

The game's speed in a run's window [LO, HI) s, from its logs of logic ticks (TICKS: OUT/TAG_ticks.txt,
a line at each tk_go: the time, the VBL count, ED-209's phase, the camera's x, st_map, flow) and of
pictures shown (PICS: OUT/TAG_pics.txt, a line at each vh_applied):
  - the pictures and the ticks a second and the ticks a picture, over the time in play (a gap of more
    than 1 s between two pictures is left out of these rates only: tools/ticklen.py);
  - the longest gap between two pictures shown (ms), every gap counted: what the player sees as a stop;
  - the longest tick (tk_go to tk_go), every tick counted, in VBLs (the VBL count, unwrapped by the
    time) and ms;
  - the time without a picture: the gaps over 0.5 s summed (a stage's end, a text, a game over, a stop);
  - the window's end: the seconds from its last picture, and from its last tick, to the window's end
    (HI, or the run's end --end when sooner): a game that stops for good leaves a long one.
VBLs are counted from the game's own VBL count, so 50 and 60 Hz machines read alike.

The gate, against a reference run's rows (--ref REF, written by --save from a run that passed): for
each run and window,
  - the ticks a second at least the reference's less --tol-ticks % (5);
  - the pictures a second at least the reference's less --tol-pics % (10);
  - the longest gap at most the reference's plus --tol-gap ms (34: two VBLs at 60 Hz);
  - the longest tick at most the reference's plus --tol-tick VBLs (2);
  - the time without a picture, and each of the window's two end gaps, at most the reference's plus
    --tol-out s (0.5);
  - with --map N (report.py gives each run its scene's map): every tick of the window on map N with
    flow 0 (in play): a window of another map or another moment is not judged as this one;
  - a run and window the reference has no row for fails (a reference is whole or it is not one).
A FAIL means look: a real slowdown or stop, or a scene that changed (then explain it and save a new
reference). Without --ref nothing is judged: FAIL, unless --save makes the reference.

Prints a row a run and window with the reference's numbers beside, then "PASS|FAIL speed: ...".
"""
from __future__ import annotations

import argparse
import bisect
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gatelib import LONG, GateError, read_ticks, read_rows, ref_load, ref_need, ref_save, run_main, vbl_rate, vbls, verdict, window_fault  # noqa: E402

PAUSE = 1.0                         # s: a longer gap between pictures is left out of the rates
SAVED = ("ticks_s", "pics_s", "gap_ms", "tick_vbl", "tick_ms", "out_s", "end_s", "tend_s")


def measure(ticks: list, pics: list, lo: float, hi: float, end: float | None = None) -> dict | None:
    """ticks: [(time, VBL count, ...)], pics: [(time, VBL count)]; None with under two pictures in play."""
    p = [r for r in pics if lo <= r[0] < hi]
    tt = [r[0] for r in ticks]
    rate = vbl_rate(ticks)
    n_p = n_t = 0
    span = out = 0.0
    gap = (0.0, 0.0)
    for a, b in zip(p, p[1:]):
        g = b[0] - a[0]
        gap = max(gap, (g, b[0]))
        if g > LONG:
            out += g
        if g > PAUSE:
            continue
        n_t += bisect.bisect_right(tt, b[0]) - bisect.bisect_right(tt, a[0])
        n_p += 1
        span += g
    if not n_p:
        return None
    w = [r for r in ticks if lo <= r[0] < hi]
    tick = max(((b[0] - a[0], vbls(b[0] - a[0], b[1] - a[1], rate), b[0]) for a, b in zip(w, w[1:])), default=(0.0, 0, 0.0))
    stop = min(hi, end) if end else hi
    return dict(ticks_s=n_t / span, pics_s=n_p / span, tpp=n_t / n_p, gap_ms=1000 * gap[0], gap_at=gap[1],
                tick_vbl=tick[1], tick_ms=1000 * tick[0], tick_at=tick[2], out_s=out, end_s=max(0.0, stop - p[-1][0]),
                tend_s=max(0.0, stop - w[-1][0]) if w else stop - lo, last_pic=p[-1][0])


def run(runs: list, ref: str | None = None, save: str | None = None, tol_ticks: float = 5.0, tol_pics: float = 10.0,
        tol_gap: float = 34.0, tol_tick: int = 2, tol_out: float = LONG, gate: str = "speed") -> tuple:
    """runs: [(name, lo, hi, ticks file, pics file[, the scene's map or None, the run's end s or None])]"""
    refd = ref_load(ref) if ref else {}
    out, rows, bad, judged = [], [], [], 0
    for r_ in runs:
        name, lo, hi, tf, pf = r_[:5]
        want, end = (tuple(r_[5:7]) + (None, None))[:2]
        for p in (tf, pf):
            if not os.path.exists(p):
                raise GateError("no log %s" % p)
        ticks = read_ticks(tf)
        m = measure(ticks, read_rows(pf, 2), float(lo), float(hi), end)
        window = "%g-%g" % (float(lo), float(hi))
        if m is None:
            out.append("%-8s %7s s: no game play" % (name, window))
            bad.append("%s %s: no game play" % (name, window))
            continue
        rows.append((name, window, {k: m[k] for k in SAVED}))
        line = "%-8s %7s s: %5.1f ticks/s, %5.1f pictures/s (%.2f ticks a picture), longest gap %3.0f ms at %.2f s, " \
               "longest tick %2d VBLs %3.0f ms at %.2f s, %.2f s without a picture, last picture %.2f s and last tick " \
               "%.2f s before the end" % (name, window, m["ticks_s"], m["pics_s"], m["tpp"], m["gap_ms"], m["gap_at"],
                                          m["tick_vbl"], m["tick_ms"], m["tick_at"], m["out_s"], m["end_s"], m["tend_s"])
        why = []
        if want is not None:
            f = window_fault(ticks, float(lo), float(hi), int(want))
            if f:
                why.append("not map %d in play: %s" % (int(want), f))
        r = refd.get((gate.split()[0], name, window))
        if r:
            judged += 1
            ref_need(r, SAVED, gate.split()[0], name, window)
            line += " | reference %.1f, %.1f, %.0f ms, %d VBLs, %.2f s, %.2f s, %.2f s" % (
                r["ticks_s"], r["pics_s"], r["gap_ms"], r["tick_vbl"], r["out_s"], r["end_s"], r["tend_s"])
            if m["ticks_s"] < r["ticks_s"] * (1 - tol_ticks / 100):
                why.append("ticks/s %.1f %% under" % (100 * (1 - m["ticks_s"] / r["ticks_s"])))
            if m["pics_s"] < r["pics_s"] * (1 - tol_pics / 100):
                why.append("pictures/s %.1f %% under" % (100 * (1 - m["pics_s"] / r["pics_s"])))
            if m["gap_ms"] > r["gap_ms"] + tol_gap:
                why.append("longest gap +%.0f ms (%.0f ms at %.2f s)" % (m["gap_ms"] - r["gap_ms"], m["gap_ms"], m["gap_at"]))
            if m["tick_vbl"] > r["tick_vbl"] + tol_tick:
                why.append("longest tick +%d VBLs (%d at %.2f s)" % (m["tick_vbl"] - r["tick_vbl"], m["tick_vbl"], m["tick_at"]))
            if m["out_s"] > r["out_s"] + tol_out:
                why.append("%.2f s more without a picture" % (m["out_s"] - r["out_s"]))
            if m["end_s"] > r["end_s"] + tol_out:
                why.append("the last picture %.2f s before the end (reference %.2f s): the game stopped" % (m["end_s"], r["end_s"]))
            if m["tend_s"] > r["tend_s"] + tol_out:
                why.append("the last tick %.2f s before the end (reference %.2f s)" % (m["tend_s"], r["tend_s"]))
        elif ref:
            line += " | no reference row"
            why.append("no reference row")
        if why:
            line += " | SLOWER OR ELSEWHERE: " + ", ".join(why)
            bad.append("%s %s: %s" % (name, window, ", ".join(why)))
        out.append(line)
    if save:
        ref_save(save, gate.split()[0], rows)
    tol = "tolerances %g %% ticks/s, %g %% pictures/s, +%g ms gap, +%d VBLs tick, +%g s without a picture or at the end" % (
        tol_ticks, tol_pics, tol_gap, tol_tick, tol_out)
    if not ref:
        ok = bool(save) and bool(rows) and not bad
        text = ("%d rows saved as the reference %s" % (len(rows), os.path.basename(save))) if save else \
            "%d rows measured, no reference to judge them (--ref)" % len(rows)
        if bad:
            text += "; " + "; ".join(bad[:6])
    else:
        ok = judged > 0 and not bad
        text = "%d of %d rows against %s: %s; %s" % (judged, len(runs), os.path.basename(ref),
                                                     "none slower, none elsewhere" if not bad else "; ".join(bad[:6]), tol)
    return ok, gate, text, out


def main(argv: list) -> bool:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ref")
    ap.add_argument("--save")
    ap.add_argument("--tol-ticks", type=float, default=5.0)
    ap.add_argument("--tol-pics", type=float, default=10.0)
    ap.add_argument("--tol-gap", type=float, default=34.0)
    ap.add_argument("--tol-tick", type=int, default=2)
    ap.add_argument("--tol-out", type=float, default=LONG)
    ap.add_argument("--map", type=int, help="the map every tick of the windows must show, in play")
    ap.add_argument("--end", type=float, help="the run's end (s), when it comes before a window's")
    ap.add_argument("--run", nargs=5, action="append", required=True, metavar=("NAME", "LO", "HI", "TICKS", "PICS"))
    a = ap.parse_args(argv)
    ok, gate, text, out = run([tuple(r) + (a.map, a.end) for r in a.run], a.ref, a.save, a.tol_ticks, a.tol_pics,
                              a.tol_gap, a.tol_tick, a.tol_out)
    print("\n".join(out))
    verdict(ok, gate, text)
    return ok


if __name__ == "__main__":
    run_main("speed", main)
