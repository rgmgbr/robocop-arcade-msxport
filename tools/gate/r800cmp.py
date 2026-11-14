#!/usr/bin/env python3
"""r800cmp.py [--tol TICKS] REF_LOG LOG [REF_LOG LOG ...]
r800cmp.py [--tol TICKS] [--ref REF] [--save REF] --run NAME LOG [--run ...]

The R800's split (the turbo R) against a reference run's, in raster timing logs (tools/gate/tl.tcl).
The reference: that run's own logs (REF_LOG LOG pairs), or its slots as --save wrote them into a
reference file (--ref REF, rows by the run's NAME: tools/gate/ref_test92.tsv has test92's).

The R800's split is timed by instruction counts, not by an interrupt's latency: its writes land where
they did or the code changed. For each frame's split (from the sprites off, R#8 = 42, in display lines
190-229, to the next FH or R#19 write; frames with an R#0 write, a mode set-up, are left out) every
write is a slot: its order in the split and what it writes (R#1 and R#8 with their value). For each
slot of each log: the count and the raster place (line, tick) of its earliest, median and latest.

The gate: both logs have the same slots, and each slot's earliest, median and latest lie within --tol
VDP ticks (12 by default) of the reference's (test92 against test90: 6 ticks, a phase of the run;
a line is 1,368 ticks). Counts may differ (the runs' frames do). And the run's own log, frame by frame
(split.py's account, without its rules for the writes that act at once: the R800's last palette write
lands in line 203): every frame with the display on at line 199 has its one split, its display off
in line 199 after the latch, its display on before line 203's latch, no other display off and on in
the picture; the log has the VBLs its job asked (--frames) and, with --map N, is of map N.

Prints the slots side by side, then "PASS|FAIL r800cmp: N slots, the largest shift ... ticks".
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gatelib import TPL, ref_load, ref_save, run_main, short, tl_events, verdict  # noqa: E402
import split  # noqa: E402


def slots(path: str) -> dict:
    evs, _, _, _ = tl_events(path)
    fr = {}
    for e in evs:
        fr.setdefault(e[0], []).append(e)
    pos = {}
    for k in sorted(fr):
        ev = fr[k]
        if any(e[3] == "R" and e[4] == 0 for e in ev):
            continue
        st = [i for i, e in enumerate(ev) if e[3] == "R" and e[4] == 8 and e[5] == "42" and 190 <= e[1] < 230]
        if not st:
            continue
        for seq, e in enumerate(ev[st[0]:]):
            if e[3] == "H" or (e[3] == "R" and e[4] == 19):
                break
            key = "%02d %s%s%s" % (seq, e[3], e[4], "=" + e[5] if e[3] == "R" and e[4] in (1, 8) else "")
            pos.setdefault(key, []).append((e[1], e[2]))
    return {k: sorted(v) for k, v in pos.items()}


def summary(path: str) -> dict:
    """{slot: (count, earliest, median, latest)}, the places as ticks from the frame's line 0."""
    return {k: (len(l),) + tuple(l[i][0] * TPL + l[i][1] for i in (0, len(l) // 2, -1)) for k, l in slots(path).items()}


def frame_faults(path: str, frames: int | None, want: int | None) -> tuple:
    """split.py's frame by frame account of an R800 log: (its counts, its faults as text)."""
    st, bad, _, _ = split.account(path, at_once=False)
    kinds = {}
    for b in bad:
        kinds.setdefault(b[0], []).append(b[1])
    out = ["%s: %s %d (frames %s)" % (short(path), k, len(v), ", ".join(str(x) for x in v[:4])) for k, v in kinds.items()]
    out += ["%s: %s" % (short(path), w) for w in split.log_faults(path, st, frames, want)]
    return st, out


def run(pairs: list, tol: int = 12, gate: str = "r800cmp", runs: list | None = None, ref: str | None = None,
        save: str | None = None, frames: dict | None = None, maps: dict | None = None) -> tuple:
    """pairs: [(reference log, log)]; or runs: [(name, log)] against the reference file ref. frames, maps:
    {log: the VBLs its job asked, the map its scene shows}."""
    todo = [(short(r), summary(r), short(l), summary(l)) for r, l in pairs]
    acc, faults = [], []
    for log in [l for _, l in pairs] + [l for _, l in runs or []]:
        st, f = frame_faults(log, (frames or {}).get(log), (maps or {}).get(log))
        acc.append("%s: %d frames, %d with the display on at line 199, %d splits" % (
            short(log), st["frames"], st["frames with the display on at line 199"], st["splits"]))
        faults += f
    mine = {name: summary(log) for name, log in runs or []}
    if save:
        ref_save(save, gate.split()[0], [(name, slot, dict(n=v[0], lo=v[1], med=v[2], hi=v[3]))
                                         for name, d in mine.items() for slot, v in sorted(d.items())])
        if not ref and not pairs:
            return bool(mine) and all(mine.values()), gate, "%d runs' slots saved as the reference %s" % (
                len(mine), os.path.basename(save)), []
    refd = ref_load(ref) if ref else {}
    for name, log in runs or []:
        a = {k[2]: (int(v["n"]), int(v["lo"]), int(v["med"]), int(v["hi"])) for k, v in refd.items()
             if k[0] == gate.split()[0] and k[1] == name}
        todo.append(("%s of %s" % (name, os.path.basename(ref)) if ref else "no reference", a, short(log), mine[name]))
    out, n, worst, missing = [], 0, 0, []
    for ra, a, rb, b in todo:
        out.append("%s (the reference) | %s: slot, count and earliest / median / latest (line, tick)" % (ra, rb))
        if not a or not b:
            missing.append("no R800 split in %s" % (rb if a else ra))

        def cell(d, key):
            if key not in d:
                return "-"
            return "%4d %s" % (d[key][0], " ".join("(%d, %d)" % divmod(x, TPL) for x in d[key][1:]))
        for key in sorted(set(a) | set(b)):
            shift = ""
            if key in a and key in b:
                d = max(abs(x - y) for x, y in zip(a[key][1:], b[key][1:]))
                worst = max(worst, d)
                n += 1
                shift = "  shift %d%s" % (d, "  OVER" if d > tol else "")
            else:
                missing.append("%s only in %s" % (key, ra if key in a else rb))
            out.append("%-12s | %-42s | %-42s%s" % (key, cell(a, key), cell(b, key), shift))
    text = "%d write slots in %d logs, the largest shift %d VDP ticks (tolerance %d)%s; frame by frame: %s" % (
        n, len(todo), worst, tol, "; " + "; ".join(missing[:4]) if missing else "",
        "; ".join(faults[:4]) if faults else "every frame with the display on has its one split (%s)" % "; ".join(acc))
    return n > 0 and worst <= tol and not missing and not faults, gate, text, out + acc + faults


def main(argv: list) -> bool:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--tol", type=int, default=12)
    ap.add_argument("--ref")
    ap.add_argument("--save")
    ap.add_argument("--run", nargs=2, action="append", metavar=("NAME", "LOG"))
    ap.add_argument("logs", nargs="*", help="REF_LOG LOG pairs")
    a = ap.parse_args(argv)
    if len(a.logs) % 2 or not (a.logs or a.run):
        ap.error("REF_LOG LOG pairs, or --run NAME LOG with --ref or --save")
    ok, gate, text, out = run(list(zip(a.logs[0::2], a.logs[1::2])), a.tol, runs=a.run, ref=a.ref, save=a.save)
    print("\n".join(out))
    verdict(ok, gate, text)
    return ok


if __name__ == "__main__":
    run_main("r800cmp", main)
