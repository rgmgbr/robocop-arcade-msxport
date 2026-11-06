#!/usr/bin/env python3
"""Aggregates a MAME trace of the MC68000 (tools/mametrace.lua) by routine.

Each traced instruction is charged to the routine whose entry is the nearest at or below its
address (build/rea/procedures.tsv from REA, names from analysis/main_68k.sym). The frame waits
(wait_vbl1 $17BA-$17E7, wait_vbl2 $17E8-$1815) are idle time. Prints the instruction share of the
busiest routines among the non-idle instructions.

usage: traceprof.py build/mame/trace68k.txt build/rea/procedures.tsv analysis/main_68k.sym [top]
"""
from __future__ import annotations

import bisect
import collections
import re
import sys
from pathlib import Path

IDLE = ((0x17BA, 0x17E8), (0x17E8, 0x1816))
LINE = re.compile(r"^\s*([0-9A-Fa-f]{1,8}):")


def load_entries(procs: Path, sym: Path) -> tuple[list[int], dict[int, str]]:
    names: dict[int, str] = {}
    for line in procs.read_text().splitlines():
        if line and not line.startswith("#"):
            a, n = line.split("\t")[:2]
            names[int(a, 16)] = n
    for line in sym.read_text().splitlines():
        s = line.strip()
        if s and not s.startswith(("#", "+")):
            parts = s.split(None, 2)
            names[int(parts[0], 16)] = parts[1]
    entries = sorted(names)
    return entries, names


def main(argv: list[str]) -> int:
    if len(argv) < 4:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    entries, names = load_entries(Path(argv[2]), Path(argv[3]))
    top = int(argv[4]) if len(argv) > 4 else 20
    per = collections.Counter()
    idle = total = 0
    with open(argv[1], errors="replace") as f:
        for line in f:
            m = LINE.match(line)
            if not m:
                continue
            pc = int(m.group(1), 16)
            total += 1
            if any(lo <= pc < hi for lo, hi in IDLE):
                idle += 1
                continue
            i = bisect.bisect_right(entries, pc) - 1
            per[entries[i] if i >= 0 else -1] += 1
    busy = total - idle
    print(f"instructions traced: {total}, idle (frame waits): {idle}, busy: {busy}")
    for a, n in per.most_common(top):
        print(f"{100 * n / busy:5.1f}%  {n:8d}  0x{a:05x}  {names.get(a, '?')}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
