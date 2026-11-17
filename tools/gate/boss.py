#!/usr/bin/env python3
"""boss.py LOG...: map 2's boss scene (tools/gate/boss.tcl, the cheat build): each run's OUT/TAG_bs.txt must end
"END clear <tick> map3 <tick>" with both reached (the van's fight, its fall and the passengers' way out end in the
clear, ED_PH 3, and map 3 follows). Ends with one line, PASS or FAIL boss: <numbers>. The pictures are frames.py's
(report.py: "Frames, map 2's boss")."""
from __future__ import annotations

import os
import re
import sys


def check(path: str) -> tuple:
    if not os.path.exists(path):
        return None, None, "%s: no log" % os.path.basename(path)
    end = None
    with open(path) as f:
        for line in f:
            m = re.match(r"END clear (-?\d+) map3 (-?\d+)", line)
            if m:
                end = int(m.group(1)), int(m.group(2))
    if end is None:
        return None, None, "%s: no END line (the run did not end)" % os.path.basename(path)
    return end[0], end[1], "%s: the clear at tick %d, map 3 at tick %d" % (os.path.basename(path)[:-7], end[0], end[1])


def run(logs: list, gate: str = "boss") -> tuple:
    out, bad = [], 0
    for p in logs:
        c, m, text = check(p)
        out.append(text)
        if c is None or c < 0 or m is None or m < 0:
            bad += 1
    text = "%d runs of map 2's boss point (cheat build) to the clear and map 3: %s; %d without" % (
        len(logs), "; ".join(out), bad)
    return bool(logs) and bad == 0, gate, text, out


def main(argv: list) -> bool:
    ok, gate, text, _ = run(argv[1:])
    print("%s %s: %s" % ("PASS" if ok else "FAIL", gate, text))
    return ok


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv) else 1)
