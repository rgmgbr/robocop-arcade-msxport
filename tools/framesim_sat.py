#!/usr/bin/env python3
"""RoboCop's 24 hardware sprites for msx/bench/framesim.asm, as z80asm data (satdata: 100 bytes):
4 bands of 16 lines x 2 columns x 3 OR layers at x 120, y 120 (the joint-palette prototype's
layout), then the Y = 216 end mark.

usage: framesim_sat.py > build/proto/framesim_sat.inc
"""
from __future__ import annotations


def sat() -> list[int]:
    out, n = [], 0
    for band in range(4):
        for col in range(2):
            for _layer in range(3):
                out += [(119 + 16 * band) & 0xFF, 120 + 16 * col, n * 4, 0]
                n += 1
    return out + [216, 0, 0, 0]


if __name__ == "__main__":
    data = sat()
    print("satdata:")
    for i in range(0, len(data), 16):
        print("        db " + ",".join(str(v) for v in data[i:i + 16]))
