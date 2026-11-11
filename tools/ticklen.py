#!/usr/bin/env python3
"""The ticks' lengths from tools/openmsx_game.tcl rg_ticks (a line a tick: time, VBL count, ED-209's
phase, camera x): per window of emulated seconds and per ED-209 phase, the ticks a second, the
lengths in VBLs (a histogram) and the longest ticks. A tick's length is the time to the next tick's
start; the VBLs come from the VBL count (vbl_count), so 50 and 60 Hz machines read alike.

usage: ticklen.py TICKS [--window S] [--hz 60] [--long N]
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("ticks", nargs="+")
    ap.add_argument("--window", type=float, default=10.0, help="seconds a window")
    ap.add_argument("--long", type=int, default=5, help="the longest ticks listed")
    a = ap.parse_args()
    for path in a.ticks:
        rows = []
        for line in Path(path).read_text().splitlines():
            f = line.split()
            if len(f) >= 4:
                rows.append((float(f[0]), int(f[1]), int(f[2]), int(f[3])))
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
