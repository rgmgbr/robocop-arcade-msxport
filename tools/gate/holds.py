#!/usr/bin/env python3
"""holds.py [--ref REF] [--save REF] [--tol-passes N] [--tol-longest N] [--max-passes N]
         [--max-longest N] --run NAME LO HI HOLD [--run ...]

The V9938's holds in a run's window [LO, HI) s, from the holds probe's log (HOLD: OUT/TAG_hold.txt,
tools/gate/probes.tcl hp_on: "T <time> vbl <count> b_state <n> fo_busy <n> cam <x>" at each pass of
`tick`, "G <time> vbl <count>" at each tk_go).

On the V9938 `tick` asks cam_ready38 first: while the page the camera needs is not built the pass is
held: no logic, no picture, the whole game stops (the user's "anda e para"). A held pass is a T with no
G before the next T; a hold is a row of them. A V9958 never holds. For each run: the holds, the passes
held, the longest hold (in passes and in VBLs, from the VBL count), the VBLs held in all, and b_state
(the page build's step) at the held passes.

The gate, against a reference run's rows (--ref REF): the passes held at most the reference's plus
--tol-passes (2), the longest hold at most the reference's plus --tol-longest passes (0). Or bounds of
its own: --max-passes N, --max-longest N. With neither nothing is judged: FAIL, unless --save makes
the reference.

Prints a row a run, then "PASS|FAIL holds: ...".
"""
from __future__ import annotations

import argparse
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gatelib import GateError, ref_load, ref_save, run_main, verdict  # noqa: E402


def measure(path: str, lo: float, hi: float) -> dict:
    if not os.path.exists(path):
        raise GateError("no holds log %s" % path)
    with open(path) as f:
        rows = [l.split() for l in f if l.strip()]
    rows = [r for r in rows if r[0] in "TG" and lo <= float(r[1]) < hi]
    holds, cur = [], None           # a hold: [its first time, passes, its first VBL count, VBLs, b_states]
    for i, r in enumerate(rows):
        if r[0] != "T":
            continue
        nxt = rows[i + 1] if i + 1 < len(rows) else None
        if nxt is not None and nxt[0] == "T":
            if cur is None:
                cur = [float(r[1]), 0, int(r[3]), 0, Counter()]
            cur[1] += 1
            cur[3] = (int(nxt[3]) - cur[2]) & 255
            cur[4][r[5]] += 1
        elif cur is not None:
            holds.append(cur)
            cur = None
    if cur is not None:
        holds.append(cur)
    states = Counter()
    for h in holds:
        states.update(h[4])
    return dict(passes_all=sum(1 for r in rows if r[0] == "T"), ticks=sum(1 for r in rows if r[0] == "G"),
                holds=len(holds), passes=sum(h[1] for h in holds), longest=max((h[1] for h in holds), default=0),
                longest_vbl=max((h[3] for h in holds), default=0), vbls=sum(h[3] for h in holds),
                by_len=dict(sorted(Counter(h[1] for h in holds).items())), b_state=dict(sorted(states.items())),
                at=[round(h[0], 2) for h in holds])


def run(runs: list, ref: str | None = None, save: str | None = None, tol_passes: int = 2, tol_longest: int = 0,
        max_passes: int | None = None, max_longest: int | None = None, gate: str = "holds") -> tuple:
    """runs: [(name, lo, hi, hold file)]"""
    refd = ref_load(ref) if ref else {}
    out, rows, bad, judged = [], [], [], 0
    tot = Counter()
    for name, lo, hi, path in runs:
        m = measure(path, float(lo), float(hi))
        window = "%g-%g" % (float(lo), float(hi))
        rows.append((name, window, {k: m[k] for k in ("holds", "passes", "longest", "longest_vbl", "vbls")}))
        tot.update({k: m[k] for k in ("holds", "passes")})
        tot["longest"] = max(tot["longest"], m["longest"])
        if not m["passes_all"]:
            bad.append("%s %s: no pass of `tick` in the log" % (name, window))
        line = "%-8s %7s s: %d holds, %d passes held (%d VBLs); the longest %d passes (%d VBLs); by length " \
               "(passes: holds) %s; b_state at the held passes %s; %d ticks" % (
                   name, window, m["holds"], m["passes"], m["vbls"], m["longest"], m["longest_vbl"], m["by_len"],
                   m["b_state"], m["ticks"])
        why = []
        r = refd.get((gate.split()[0], name, window))
        if r:
            judged += 1
            line += " | reference %d holds, %d passes, longest %d" % (r["holds"], r["passes"], r["longest"])
            if m["passes"] > r["passes"] + tol_passes:
                why.append("%d passes held more" % (m["passes"] - r["passes"]))
            if m["longest"] > r["longest"] + tol_longest:
                why.append("the longest hold %d passes longer" % (m["longest"] - r["longest"]))
        elif ref:
            line += " | no reference row"
        if max_passes is not None or max_longest is not None:
            judged += 1
            if max_passes is not None and m["passes"] > max_passes:
                why.append("%d passes held, over %d" % (m["passes"], max_passes))
            if max_longest is not None and m["longest"] > max_longest:
                why.append("a hold of %d passes (%d VBLs), over %d" % (m["longest"], m["longest_vbl"], max_longest))
        if why:
            line += " | HELD: " + ", ".join(why)
            bad.append("%s %s: %s" % (name, window, ", ".join(why)))
        out.append(line)
    if save:
        ref_save(save, gate.split()[0], rows)
    total = "%d holds, %d passes held, the longest %d passes in %d runs" % (tot["holds"], tot["passes"], tot["longest"], len(runs))
    if not judged:
        ok = bool(save) and bool(rows) and not bad
        text = total + ("; saved as the reference %s" % os.path.basename(save) if save else "; no reference nor bound to judge them")
    else:
        ok = not bad
        text = "%s; %s" % (total, "none over the reference or the bounds" if not bad else "; ".join(bad[:6]))
    return ok, gate, text, out


def main(argv: list) -> bool:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ref")
    ap.add_argument("--save")
    ap.add_argument("--tol-passes", type=int, default=2)
    ap.add_argument("--tol-longest", type=int, default=0)
    ap.add_argument("--max-passes", type=int)
    ap.add_argument("--max-longest", type=int)
    ap.add_argument("--run", nargs=4, action="append", required=True, metavar=("NAME", "LO", "HI", "HOLD"))
    a = ap.parse_args(argv)
    ok, gate, text, out = run(a.run, a.ref, a.save, a.tol_passes, a.tol_longest, a.max_passes, a.max_longest)
    print("\n".join(out))
    verdict(ok, gate, text)
    return ok


if __name__ == "__main__":
    run_main("holds", main)
