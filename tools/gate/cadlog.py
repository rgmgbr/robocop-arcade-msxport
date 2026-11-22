#!/usr/bin/env python3
"""The cadence's log (F7u; probes.tcl cd_on): a short verdict per TAG_cd.txt.

usage: cadlog.py FILE [FROM TO] [--hz 60] [--top N]
A line a pass of main: time, the VBLs the pass took, the ticks planned, the ticks run, the burst's end
(P plan, M tk_more, F flow, H held), tk_x, b_state, cam_step. Prints the pace (ticks a second and its share
of the full pace, a tick per 2 VBLs), pictures a second, the longest gap between pictures (VBLs), the ticks
lost (due minus run) by the burst's end, and the commonest passes.
"""
import sys
from collections import Counter


def pace(path, lo=0.0, hi=1e9, hz=60):
    """(ticks a second, pictures a second, longest gap in VBLs) of a log over lo-hi s."""
    rows = [l.split() for l in open(path) if not l.startswith("#") and len(l.split()) >= 8]
    rows = [r for r in rows if lo <= float(r[0]) <= hi][1:]
    vb = sum(int(r[1]) for r in rows) or 1
    gap, longest = 0, 0
    for r in rows:
        gap += int(r[1])
        if r[4] != "H":
            longest, gap = max(longest, gap), 0
    return sum(int(r[3]) for r in rows) * hz / vb, sum(r[4] != "H" for r in rows) * hz / vb, longest


def main(argv):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("span", nargs="*", type=float)
    ap.add_argument("--hz", type=int, default=60)
    ap.add_argument("--top", type=int, default=6)
    o = ap.parse_args(argv)
    hz, top, args = o.hz, o.top, [o.file] + [str(x) for x in o.span]
    path = args[0]
    lo, hi = (float(args[1]), float(args[2])) if len(args) >= 3 else (0.0, 1e9)
    rows = []
    for line in open(path):
        f = line.split()
        if len(f) < 8 or line.startswith("#"):
            continue
        t, v, pl, ran, why = float(f[0]), int(f[1]), int(f[2]), int(f[3]), f[4]
        if lo <= t <= hi:
            rows.append((t, v, pl, ran, why, int(f[5]), int(f[6]), int(f[7]), int(f[8]) if len(f) > 8 else -1))
    if len(rows) < 2:
        print(f"{path}: no passes in {lo}-{hi}")
        return
    rows = rows[1:]  # the first line's pass began before the window
    vb = sum(r[1] for r in rows)
    ticks = sum(r[3] for r in rows)
    pics = sum(1 for r in rows if r[4] != "H")
    secs = vb / hz
    lost = Counter()
    gap, longest = 0, 0
    for r in rows:
        lost[r[4]] += r[1] / 2 - r[3]
        gap += r[1]
        if r[4] != "H":
            longest = max(longest, gap)
            gap = 0
    combo = Counter((r[1], r[2], r[3], r[4]) for r in rows)
    print(f"{path.split('/')[-1]} {rows[0][0]:.1f}-{rows[-1][0]:.1f}s: pace {ticks / secs:.2f} ticks/s "
          f"({100 * ticks / (vb / 2):.1f} % of full), {pics / secs:.2f} pictures/s, {ticks / max(pics, 1):.2f} "
          f"ticks a picture, longest gap {longest} VBLs")
    print("  lost ticks by end: " + ", ".join(f"{k} {v:.0f}" for k, v in sorted(lost.items())))
    mcut = Counter((r[6], r[7]) for r in rows if r[4] == "M")
    if mcut:
        print("  tk_more's cuts by (b_state, cam_step): " + ", ".join(f"{k} x{n}" for k, n in mcut.most_common(top)))
    print("  passes (VBLs,planned,run,end) x n: " + ", ".join(f"{k} x{n}" for k, n in combo.most_common(top)))


if __name__ == "__main__":
    main(sys.argv[1:])
