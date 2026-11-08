#!/usr/bin/env python3
"""A sampling profile of the game (tools/openmsx_game.tcl rg_sample: a PC in hex a line), by routine.

Each sample goes to the routine whose label precedes its PC (build/rom/game.labels). Only "top"
labels count, robocop2's rule: a label at a source line's start with a blank or comment line right
above it (msx/*.asm); local labels fold into their routine. PCs outside the code banks (4000h-7FFFh)
are told by area: the BIOS (0000h-3FFFh), the 8000h-BFFFh windows, the RAM (C000h on: the IM 2
routine at ISR_RAM, the R800's at ISR8_AT). With --files, the share of each source file.

usage: msxprof.py SAMPLES [--labels build/rom/game.labels] [--top N] [--files]
"""
from __future__ import annotations

import argparse
import bisect
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def tops() -> dict[str, str]:
    """Top routine names -> their source file."""
    out = {}
    for src in sorted((ROOT / "msx").glob("*.asm")):
        lines = src.read_text().splitlines()
        for i, l in enumerate(lines):
            m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*):(?!\s*equ)", l)
            if m and (i == 0 or lines[i - 1].startswith(";") or not lines[i - 1].strip()):
                out[m.group(1)] = src.name
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("samples")
    ap.add_argument("--labels", default=str(ROOT / "build/rom/game.labels"))
    ap.add_argument("--top", type=int, default=30)
    ap.add_argument("--files", action="store_true")
    a = ap.parse_args()
    top = tops()
    labs = []
    for line in Path(a.labels).read_text().splitlines():
        m = re.match(r"(\w+):\s+equ\s+\$([0-9a-fA-F]+)", line)
        if m and m.group(1) in top and 0x4000 <= int(m.group(2), 16) < 0x8000:
            labs.append((int(m.group(2), 16), m.group(1)))
    labs.sort()
    addrs = [x for x, _ in labs]
    hits: Counter = Counter()
    for line in Path(a.samples).read_text().split():
        pc = int(line, 16)
        if pc < 0x4000:
            hits["(BIOS)"] += 1
        elif pc >= 0xC000:
            hits["(RAM: the interrupt routines)"] += 1
        elif pc >= 0x8000:
            hits["(8000h-BFFFh)"] += 1
        else:
            i = bisect.bisect_right(addrs, pc) - 1
            hits[labs[i][1] if i >= 0 else "(before the first label)"] += 1
    n = sum(hits.values())
    if a.files:
        files: Counter = Counter()
        for k, v in hits.items():
            files[top.get(k, k)] += v
        for k, v in files.most_common():
            print(f"{100 * v / n:5.1f} %  {k}")
        return 0
    for k, v in hits.most_common(a.top):
        print(f"{100 * v / n:5.1f} %  {k:24} {top.get(k, '')}")
    print(f"{n} samples")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
