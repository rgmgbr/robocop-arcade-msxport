#!/usr/bin/env python3
"""Each map's start, camera rules and end from the 68000 program, for the MSX's stage descriptors.

Read from the program's tables (REA, 2026-11-11):
- FUN_2358 (the stage's scroll init), by map - 1: the camera's start ($248A: x, y; the four layers
  drawn from $248E: x, y, scrolled back 16 px a step to it), RoboCop's start ($24FA: x, y), the
  layers' speed shifts ($24C2: front x, front y, back x, back y; -2 = a quarter of the camera's
  moves, 0 = 1:1; FUN_4312 and FUN_44D4), set only after the init (both layers start world-aligned).
- task_1B ($19344): the lifts RoboCop rides, their records by map ($19324), FUN_193FA's checkpoint
  levels ($196B6) and FUN_19388's step-back levels ($19466).
- player_camera ($18772): the camera keeps RoboCop's anchor y ((camera y + 256) - his y) at the
  byte $188B2[map & 7] (32 or 16; 192 while he jumps, as an upper bound) and his anchor x within
  120-136, at most 6 px a frame vertically. task_06 ($4170) stops a move whose new column or row
  of the 256 x 256 view would enter an empty block of the front block map ($20000; FUN_4688), and
  ORs in $FFB540 (the map's script locks). task_03 ($2CB2) ORs in the lock nibble of RoboCop's
  128 x 128 cell from $2D04[map] (16 bytes a 128-px row of world y, a byte a 256-px column, the high
  nibble for x mod 256 < 128): bit 0 no move right, 1 no move down, 2 no move left, 3 no move up.
- The spawn list: FUN_279E, $DB0C[map - 1] (tools/spawnlist.py).
- The end: task_02 ($93D6) runs the handler $942A[map] + 4 x the stage state $FFB235; state 0's
  handlers ($952A, $95EE, $9660, $96F6, $977A, $980E, $98B8) compare the camera with constants and
  then lock it ($FFB540), set $FFB3D1 = 1 (the music's fade, task_01) and bring the boss. Ghidra has
  not disassembled these handlers (reached only through the table): the constants below were
  decoded by hand from their bytes (each `cmpi.w #n,D0` after `move.w $FF8F7C,D0`), to be confirmed
  in REA once $952A-$98B8 are seeded as functions.

Writes <out>.json: by map, the box (block columns and rows of the front block map, world origin,
cells), the starts, the anchor, the layers' shifts, the used blocks, the lock grid over the box (a
nibble per 128 x 128 cell, rows from the box's top) and the end. Prints a summary.

usage: mapinfo.py <maincpu.bin> <out.json>
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

END = {  # hand-decoded from state 0's handlers (see above): camera condition, $FFB540 bits, boss
    1: {"handler": 0x952A, "camera_x_at_least": 0x600, "locks": 0x0F, "boss": "$2C ED-209 (ed209_spawn $B99A)"},
    2: {"handler": 0x95EE, "camera_x_at_least": 0x500, "locks": 0x04, "boss": "set piece via $9FDA; $FFB76F == 8 awaited"},
    3: {"handler": 0x9660, "camera_x_at_least": 0x600, "locks": 0x04, "boss": "$16 (crane cab) awaited"},
    4: {"handler": 0x96F6, "camera_x_at_least": 0x700, "locks": 0x0F, "boss": "$22 v1 and $22 v2 ($2201, $2202)"},
    5: {"handler": 0x977A, "camera_x_at_least": 0x600, "locks": 0x00, "boss": "$2D (front ED-209) awaited"},
    6: {"handler": 0x980E, "camera_x_at_least": 0x180, "camera_y_equals": 0x100, "locks": 0x0F,
        "boss": "$2A v2 and $2C v2 ($2A02, $2C02)"},
    7: {"handler": 0x98B8, "camera_x_at_least": 0x200, "locks": 0x0F,
        "boss": "$25 awaited; then $FFB540 = 4 and, at camera x 0x300, left locked: $27 and $28 (the president: "
                "$FFB242 cleared when he is gone)"},
}


def words(prog: bytes, at: int, n: int) -> list[int]:
    return list(struct.unpack_from(f">{n}h", prog, at))


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    prog = Path(argv[1]).read_bytes()
    maps = {}
    for m in range(1, 8):
        fb = struct.unpack_from(">I", prog, 0x20000 + 4 * (m - 1))[0]
        bmap = prog[fb:fb + 256]
        used = [(i % 16, i // 16) for i in range(256) if bmap[i]]
        c0, r0 = min(c for c, _ in used), min(r for _, r in used)
        c1, r1 = max(c for c, _ in used), max(r for _, r in used)
        cam = words(prog, 0x248A + 8 * (m - 1), 4)
        robo = words(prog, 0x24FA + 4 * (m - 1), 2)
        shifts = words(prog, 0x24C2 + 8 * (m - 1), 4)
        lock_at = struct.unpack_from(">I", prog, 0x2D04 + 4 * m)[0]
        locks = []
        for ry in range(2 * r0, 2 * (r1 + 1)):           # 128-px rows of the box
            row = prog[lock_at + 16 * ry:lock_at + 16 * ry + 16]
            locks.append("".join(f"{row[cx // 2] >> (0 if cx & 1 else 4) & 15:x}" for cx in range(2 * c0, 2 * (c1 + 1))))
        spawn = struct.unpack_from(">I", prog, 0xDB0C + 4 * (m - 1))[0]
        lifts = []                                      # task_1B's lifts (FUN_192CA: the records at
        at = struct.unpack_from(">I", prog, 0x19324 + 4 * (m - 1))[0]   # $19324 + 4 (map - 1), 5
        while struct.unpack_from(">H", prog, at)[0] != 0xFFFF:          # words each: flags, x, the
            f, x, bot, top, chk = struct.unpack_from(">5H", prog, at)   # bottom y, the top y, the
            lifts.append({"flags": f, "x": x, "bottom": bot, "top": top,  # checkpoint index (its high
                          "checkpoint": chk >> 8})                       # byte; FF none)
            at += 10
        maps[m] = {
            "blocks": {"col0": c0, "row0": r0, "cols": c1 - c0 + 1, "rows": r1 - r0 + 1,
                       "used": ["".join("1" if bmap[16 * r + c] else "0" for c in range(c0, c1 + 1)) for r in range(r0, r1 + 1)]},
            "world_origin": [256 * c0, 256 * r0], "cells": [16 * (c1 - c0 + 1), 16 * (r1 - r0 + 1)],
            "camera_start": cam[:2], "draw_from": cam[2:], "robocop_start": robo,
            "anchor_y": prog[0x188B2 + (m & 7)], "anchor_y_jumping": 0xC0,
            "camera_range": {"x": [256 * c0, 256 * c1], "y": [256 * r0, 256 * r1],
                             "note": "the view never enters an empty front block (task_06)"},
            "layer_shifts": {"front_x": shifts[0], "front_y": shifts[1], "back_x": shifts[2], "back_y": shifts[3]},
            "lock_table": f"${lock_at:X}", "locks_128px": locks,
            "spawn_list": f"${spawn:X}", "end": {k: (f"${v:X}" if k == "handler" else v) for k, v in END[m].items()},
            "lifts": lifts,
            "lift_levels": words(prog, 0x196B6, 4),     # FUN_193FA's checkpoint levels ($1942E -> $196B6)
            "lift_back": words(prog, 0x19466, 6),       # FUN_19388's step-back levels ($19466)
        }
        e = END[m]
        print(f"map {m}: {16 * (c1 - c0 + 1)} x {16 * (r1 - r0 + 1)} cells from ({256 * c0}, {256 * r0}); camera "
              f"({cam[0]}, {cam[1]}), RoboCop ({robo[0]}, {robo[1]}), anchor y {prog[0x188B2 + (m & 7)]}; back shifts "
              f"({shifts[2]}, {shifts[3]}); end at camera x >= {e['camera_x_at_least']}"
              + (f" and y == {e['camera_y_equals']}" if "camera_y_equals" in e else ""))
    Path(argv[2]).write_text(json.dumps(maps, indent=1) + "\n")
    print(f"-> {argv[2]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
