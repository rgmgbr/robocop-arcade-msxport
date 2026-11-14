#!/usr/bin/env python3
"""A sampling profile of the game (tools/openmsx_game.tcl rg_sample), by routine.

rg_sample writes a sample a line: the PC in hex, then the A000h and 8000h banks the main program has
mapped (sh_a, sh_8; older files hold the PC alone). Each sample goes to the routine whose label
precedes its PC. Only "top" labels count, robocop2's rule: a label at a source line's start with a
blank or comment line right above it (msx/*.asm); local labels fold into their routine.
- 4000h-7FFFh: the fixed code (build/rom/game_TAG.labels).
- A000h-BFFFh: the far code of the bank sh_a names: FAR (.far.labels), FAR2 (.far2), FAR3 (.far3).
- 8000h-9FFFh: the sound's bank (.snd.labels): the VBL and the effects' line interrupts map it there.
- C000h on: RAM2/RAM3's code (.ram2.labels), the interrupt routines in RAM.
- 0000h-3FFFh: the BIOS.
Names are prefixed by their area (far:, far2:, far3:, snd:, ram:). With --files, the share of each
source file; with --from/--to (emulated seconds, the samples taken every --dt from --t0), a window.

usage: msxprof.py SAMPLES [--tag test74] [--top N] [--files] [--t0 S --dt S --from S --to S]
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


def labels(path: Path, top: dict[str, str], lo: int, hi: int) -> tuple[list[int], list[str]]:
    labs = []
    if path.exists():
        for line in path.read_text().splitlines():
            m = re.match(r"(\w+):\s+equ\s+\$([0-9a-fA-F]+)", line)
            if m and m.group(1) in top and lo <= int(m.group(2), 16) < hi:
                labs.append((int(m.group(2), 16), m.group(1)))
    labs.sort()
    return [a for a, _ in labs], [n for _, n in labs]


def equ(path: Path, name: str) -> int | None:
    m = re.search(rf"^{name}:\s+equ\s+\$([0-9a-fA-F]+)", path.read_text(), re.M)
    return int(m.group(1), 16) if m else None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("samples")
    ap.add_argument("--tag", default="", help="the build's tag (test74): build/rom/game_TAG.*labels")
    ap.add_argument("--top", type=int, default=30)
    ap.add_argument("--files", action="store_true")
    ap.add_argument("--t0", type=float, default=0.0)
    ap.add_argument("--dt", type=float, default=0.0)
    ap.add_argument("--from", dest="t_from", type=float, default=None)
    ap.add_argument("--to", dest="t_to", type=float, default=None)
    a = ap.parse_args()
    top = tops()
    stem = ROOT / "build/rom" / (f"game_{a.tag}" if a.tag else "game")
    main_l = labels(stem.with_suffix(".labels"), top, 0x4000, 0x8000)
    snd_l = labels(Path(str(stem) + ".snd.labels"), top, 0x8000, 0xA000)
    ram_l = labels(Path(str(stem) + ".ram2.labels"), top, 0xC000, 0x10000)
    far_l = {}
    for suffix, bank_name in ((".far.labels", "FAR_BANK"), (".far2.labels", "FAR2_BANK"), (".far3.labels", "FAR3_BANK"),
                              (".far4.labels", "FAR4_BANK"), (".far5.labels", "FAR5_BANK")):
        b = equ(stem.with_suffix(".labels"), bank_name)
        if b is not None:
            far_l[b] = (suffix[1:-7], labels(Path(str(stem) + suffix), top, 0xA000, 0xC000))

    def name(lab: tuple[list[int], list[str]], pc: int, area: str) -> str:
        i = bisect.bisect_right(lab[0], pc) - 1
        return (area + lab[1][i]) if i >= 0 else f"{area}?{pc:04x}"

    hits: Counter = Counter()
    for k, line in enumerate(Path(a.samples).read_text().splitlines()):
        if not line.strip():
            continue
        if a.dt and (a.t_from is not None or a.t_to is not None):
            t = a.t0 + k * a.dt
            if (a.t_from is not None and t < a.t_from) or (a.t_to is not None and t >= a.t_to):
                continue
        f = line.split()
        pc = int(f[0], 16)
        sh_a = int(f[1]) if len(f) > 1 else None
        if pc < 0x4000:
            n = "(BIOS)"
        elif pc < 0x8000:
            n = name(main_l, pc, "")
        elif pc < 0xA000:
            n = name(snd_l, pc, "snd:")
        elif pc < 0xC000:
            if sh_a in far_l:
                area, lab = far_l[sh_a]
                n = name(lab, pc, area + ":")
            else:
                n = f"(A000h, bank {sh_a})"
        else:
            n = name(ram_l, pc, "ram:")
        hits[n] += 1
    n = sum(hits.values())
    if not n:
        print("no samples")
        return 1
    if a.files:
        files: Counter = Counter()
        for k, v in hits.items():
            files[top.get(k.split(":")[-1], k.split(":")[0] if ":" in k else k)] += v
        for k, v in files.most_common():
            print(f"{100 * v / n:5.1f} %  {k}")
        return 0
    for k, v in hits.most_common(a.top):
        print(f"{100 * v / n:5.1f} %  {k:28} {top.get(k.split(':')[-1], '')}")
    print(f"{n} samples")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
