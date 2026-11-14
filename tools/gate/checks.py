#!/usr/bin/env python3
"""checks.py RES...: the checks every run carries, from the queue's result files (OUT/NAME_res.txt,
tools/gate/queue.tcl; a line a run, gate.tcl gt_end).

  - too fast: VRAM accesses the VDP loses because the CPU made them too fast (openMSX's
    too_fast_vram_access; tf): none;
  - the VDP audit: the main program's port 99h pairs, status reads and palette writes that the
    interrupt routine could split (begun or made with the interrupts on; audit_non_bios, the BIOS's
    own at power-on left out): none;
  - the MSX Pico+ watch: reads of B800h-BFFFh while the SCC's bank is mapped (pico): none;
  - the harness: every run ended "ok" (no ERROR: a label, a debuggable, a machine, a timeout, a dump
    not made) with all the dumps it asked for.
A run counts for a check only when it made it (checks=tf,audit,pico; the cheat chain: tf only; the
same-logic runs: none).

The three watchers say nothing when all is well, and nothing when they are broken. The gate's list has
their positive control (probes.tcl wt_go: a routine that breaks all three rules on purpose; its result
line ends in "watchers=tf:<n>,audit:<n>,pico:<n>"): each must have counted, in one run at least, or
the checks above prove nothing and this gate fails. --no-watchers judges result files without it.

Prints the runs that fail, then "PASS|FAIL checks: N runs: too fast 0, ...".
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gatelib import GateError, run_main, verdict  # noqa: E402

WATCH = re.compile(r" watchers=tf:(\d+),audit:(\d+),pico:(\d+)")
LINE = re.compile(r"^(\S+) (ok|ERROR \{.*?\}) checks=(\S+)(?: tf=(\d+) pico=(\d+) \{(.*?)\} "
                  r"audit_non_bios=\{(.*?)\} dumps=(\d+)/(\d+))?")


def parse(paths: list) -> list:
    runs = []
    for p in paths:
        if not os.path.exists(p):
            raise GateError("no result file %s (the queue did not end)" % p)
        with open(p) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("END "):      # (the queue's end line: report.py's)
                    continue
                m = LINE.match(line)
                if not m:
                    runs.append(dict(tag=line.split()[0], error="a result line the gate cannot read: " + line[:120],
                                     checks=[], tf=0, pico=0, audit="", dumps=(0, 0), watchers=None))
                    continue
                tag, st, checks, tf, pico, _, audit, made, asked = m.groups()
                w = WATCH.search(line)
                runs.append(dict(tag=tag, error=None if st == "ok" else st[7:-1], checks=[] if checks == "none" else checks.split(","),
                                 tf=int(tf or 0), pico=int(pico or 0), audit=audit or "", dumps=(int(made or 0), int(asked or 0)),
                                 watchers=tuple(int(x) for x in w.groups()) if w else None))
    return runs


def run(paths: list, gate: str = "checks", watchers: bool = True) -> tuple:
    runs = parse(paths)
    out = []
    alive = [r for r in runs if r.get("watchers") and all(r["watchers"]) and not r["error"]]
    n = {c: sum(1 for r in runs if c in r["checks"]) for c in ("tf", "audit", "pico")}
    tf = sum(r["tf"] for r in runs if "tf" in r["checks"])
    pico = sum(r["pico"] for r in runs if "pico" in r["checks"])
    audit = [r for r in runs if "audit" in r["checks"] and r["audit"]]
    errors = [r for r in runs if r["error"]]
    dumps = [r for r in runs if r["dumps"][0] != r["dumps"][1]]
    for r in runs:
        if r["error"]:
            out.append("%s: ERROR %s" % (r["tag"], r["error"]))
        if "tf" in r["checks"] and r["tf"]:
            out.append("%s: %d VRAM accesses too fast" % (r["tag"], r["tf"]))
        if "pico" in r["checks"] and r["pico"]:
            out.append("%s: %d reads under the MSX Pico+ rule" % (r["tag"], r["pico"]))
        if "audit" in r["checks"] and r["audit"]:
            out.append("%s: the VDP audit: %s" % (r["tag"], r["audit"]))
    text = "%d runs: too fast %d (%d runs), VDP audit %s (%d runs), MSX Pico+ watch %d (%d runs), harness faults %d, " \
           "dumps %d of %d" % (len(runs), tf, n["tf"], "clean" if not audit else "%d runs with findings" % len(audit),
                               n["audit"], pico, n["pico"], len(errors),
                               sum(r["dumps"][0] for r in runs), sum(r["dumps"][1] for r in runs))
    ok = bool(runs) and not (tf or pico or audit or errors or dumps) and sum(n.values()) > 0
    if watchers:
        text += "; the watchers' positive control: " + (
            "%d runs, each watcher counted (%s)" % (len(alive), "; ".join("%s tf %d, audit %d, pico %d" % ((r["tag"],) + r["watchers"]) for r in alive))
            if alive else "NOT SEEN TO FIRE (no wt run that counted all three)")
        ok = ok and bool(alive)
    return ok, gate, text, out


def main(argv: list) -> bool:
    watchers = "--no-watchers" not in argv
    argv = [a for a in argv if a != "--no-watchers"]
    if not argv:
        print(__doc__)
        return False
    ok, gate, text, out = run(argv, watchers=watchers)
    if out:
        print("\n".join(out))
    verdict(ok, gate, text)
    return ok


if __name__ == "__main__":
    run_main("checks", main)
