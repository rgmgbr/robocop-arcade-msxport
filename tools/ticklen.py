#!/usr/bin/env python3
"""The ticks' lengths from tools/openmsx_game.tcl rg_ticks (a line a tick: time, VBL count, ED-209's
phase, camera x): per window of emulated seconds and per ED-209 phase, the ticks a second, the
lengths in VBLs (a histogram) and the longest ticks. A tick's length is the time to the next tick's
start; the VBLs come from the VBL count (vbl_count), so 50 and 60 Hz machines read alike.

With --pics FILE (rg_pics: a line a picture, time and VBL count; at vh_applied, the VBL that shows a
picture, or at the label picture), per window also the pictures a second, the ticks a picture (a
histogram: the ticks logged between two pictures; P7 runs 1-3) and the longest gap between two
pictures; a gap over 1 s (a stage's end, the round's texts) is no game play and is left out. rg_ticks at the label tk_go counts the logic's ticks only (the label tick also counted the
V9938's held passes before P7).

usage: ticklen.py TICKS [--window S] [--long N] [--pics PICS] [--from S --to S]
"""
from __future__ import annotations

import argparse
import bisect
from collections import Counter, defaultdict
from pathlib import Path


def read(path: str, n: int) -> list[tuple]:
    rows = []
    for line in Path(path).read_text().splitlines():
        f = line.split()
        if len(f) >= n:
            rows.append((float(f[0]),) + tuple(int(x) for x in f[1:n]))
    return rows


def pics_report(ticks: list[tuple], pics: list[tuple], lo: float, hi: float, pause: float = 1.0) -> str:
    """Pictures a second, ticks a picture and the longest gap between pictures shown in [lo, hi). A gap
    over PAUSE seconds is no game play (a stage's end, the round's texts): left out of the time and the
    gaps, its length reported."""
    p = [r for r in pics if lo <= r[0] < hi]
    if len(p) < 2:
        return "too few pictures"
    tt = [r[0] for r in ticks]
    hist = Counter()
    span = 0.0
    out = 0.0
    n_t = 0
    gaps = []
    for a, b in zip(p, p[1:]):
        g = b[0] - a[0]
        if g > pause:
            out += g
            continue
        k = bisect.bisect_right(tt, b[0]) - bisect.bisect_right(tt, a[0])
        hist[k] += 1
        n_t += k
        span += g
        gaps.append((g, b[0]))
    if not gaps:
        return "no game play"
    g, at = max(gaps)
    n_p = sum(hist.values())
    return (f"{n_p / span:5.1f} pictures/s, {n_t / span:5.1f} ticks/s, ticks a picture "
            + " ".join(f"{k}:{hist[k]}" for k in sorted(hist))
            + f" (mean {n_t / n_p:.2f}), longest gap {g * 1000:.0f} ms at {at:.2f} s"
            + (f" ({out:.1f} s without game play left out)" if out else ""))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("ticks", nargs="+")
    ap.add_argument("--window", type=float, default=10.0, help="seconds a window")
    ap.add_argument("--long", type=int, default=5, help="the longest ticks listed")
    ap.add_argument("--pics", help="rg_pics's file (vh_applied or picture) for the first TICKS file")
    ap.add_argument("--from", dest="lo", type=float, help="with --to: one window [from, to) for --pics")
    ap.add_argument("--to", dest="hi", type=float)
    a = ap.parse_args()
    for path in a.ticks:
        rows = read(path, 4)
        if len(rows) < 2:
            print(f"{path}: too few ticks")
            continue
        ticks = []
        for (t, v, ph, cam), (t2, v2, _, _) in zip(rows, rows[1:]):
            ticks.append((t, (v2 - v) & 255, t2 - t, ph, cam))
        print(f"{Path(path).name}: {len(ticks)} ticks, {rows[0][0]:.1f}-{rows[-1][0]:.1f} s")
        groups = defaultdict(list)
        for tk in ticks:
            groups[("window", int(tk[0] // a.window) * a.window)].append(tk)
            groups[("phase", tk[3])].append(tk)
        for key in sorted(groups, key=lambda k: (k[0] != "window", k[1])):
            g = groups[key]
            secs = sum(x[2] for x in g)
            hist = Counter(x[1] for x in g)
            label = f"{key[1]:.0f}-{key[1] + a.window:.0f} s" if key[0] == "window" else f"phase {key[1]}"
            print(f"  {label:>12}: {len(g) / secs:5.1f} ticks/s, VBLs a tick "
                  + " ".join(f"{k}:{hist[k]}" for k in sorted(hist))
                  + f", longest {max(x[2] for x in g) * 1000:.0f} ms")
        for t, v, d, ph, cam in sorted(ticks, key=lambda x: -x[2])[:a.long]:
            print(f"    long tick at {t:.2f} s: {d * 1000:.0f} ms ({v} VBLs), phase {ph}, camera {cam}")
        if a.pics and path == a.ticks[0]:
            pics = read(a.pics, 2)
            print(f"  pictures ({Path(a.pics).name}):")
            if a.lo is not None and a.hi is not None:
                print(f"  {a.lo:.0f}-{a.hi:.0f} s: " + pics_report(rows, pics, a.lo, a.hi))
            else:
                t0, t1 = rows[0][0], rows[-1][0]
                w = int(t0 // a.window) * a.window
                while w < t1:
                    print(f"  {w:.0f}-{w + a.window:.0f} s: " + pics_report(rows, pics, w, w + a.window))
                    w += a.window
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
