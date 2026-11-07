#!/usr/bin/env python3
"""A stage's spawn list, as task_07 ($27BC) reads it (M3 of docs/PORT_PLAN.md).

task_07 walks a list of 24-byte records from the pointer at $FF8DCC. A record is taken when its
trigger point comes within the camera's view: trigger x in [camera x, camera x + 256], trigger y
in [camera y, camera y + 256] and above camera y - 48. Records are in trigger order; a record with
type $FF is skipped. obj_spawn ($2822) copies one into a free object of the table at $FF8FC8:

  +0  type, +1 variant          -> object +0, +1
  +2  trigger x, +4 trigger y
  +6  dx, +8 dy                 -> object x = trigger x + dx, y = trigger y + dy
  +10 -> object +$1E, +11 -> +$20, +12 -> +$13, +13 -> +$17, +14 (word) -> +$1A,
  +16 -> +$18 (the first action), +17 -> +$28

The list's address is found by its first record (as logged in MAME, `make playerlog OBJS=1`):
stage 1's runs from $DB28 to its end mark at $DFC0 (trigger x $FFFF: never reached). Lists at
$DFD8 and $F748 start with the same first record (other rounds or stages: to be read).
Prints the records until the end mark.

usage: spawnlist.py <maincpu.bin> [address, hex; default DB28]
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

NAMES = {0x01: "thug", 0x02: "gunman up high", 0x05: "runner", 0x07: "window gunman", 0x19: "start object",
         0x1D: "(type 1D)", 0x2B: "street thug"}


def records(prog: bytes, at: int) -> list[dict]:
    out = []
    while at + 24 <= len(prog):
        r = prog[at:at + 24]
        t, v = r[0], r[1]
        tx, ty, dx, dy = struct.unpack_from(">hhhh", r, 2)
        if t == 0 and v == 0 and (tx == -1 or (tx == 0 and ty == 0)):
            break
        out.append({"at": at, "type": t, "variant": v, "trigger": (tx, ty), "spawn": (tx + dx, ty + dy),
                    "rest": r[10:]})
        at += 24
    return out


def main(argv: list[str]) -> int:
    if len(argv) not in (2, 3):
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    prog = Path(argv[1]).read_bytes()
    at = int(argv[2], 16) if len(argv) == 3 else 0xDB28
    recs = records(prog, at)
    for r in recs:
        print(f"{r['at']:#07x} type {r['type']:02x} ({NAMES.get(r['type'], '?')}) variant {r['variant']} "
              f"trigger {r['trigger'][0]},{r['trigger'][1]} spawn {r['spawn'][0]},{r['spawn'][1]} "
              f"action {r['rest'][6]} +$1E {r['rest'][0]:02x} +$20 {r['rest'][1]:02x} +$13 {r['rest'][2]:02x} "
              f"+$17 {r['rest'][3]:02x} +$1A {r['rest'][4]:02x}{r['rest'][5]:02x} +$28 {r['rest'][7]:02x}")
    types = {}
    for r in recs:
        types[r["type"]] = types.get(r["type"], 0) + 1
    print(f"{len(recs)} records; by type: " + ", ".join(f"{t:02x} x{n}" for t, n in sorted(types.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
