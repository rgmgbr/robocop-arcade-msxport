#!/usr/bin/env python3
"""The characters-first study (cf1): the arcade's own line sharing, from MAME's walks (tools/mamewalk.lua's
trace.txt: each logic tick's camera, RoboCop, objects, enemy projectiles and his shots, read from the 68000's
RAM as MAME ran it).

Each thing on screen covers lines (its y is its lowest line, the arcade's own): RoboCop and the characters
their height above y (HEIGHT: the tallest frame of the type, from the conversions' anchors; I, a frame's own
height can be less), his shots and the projectiles 3 lines about y. Per tick, on the screen's lines
(cam y to cam y + 239) and columns (cam x - 16 to cam x + 271):
- whether RoboCop shares lines with an enemy character, with two, with a hostage; whether his shots or
  the projectiles are on a character's lines; the most characters on one line;
- the MSX's demand on its worst line as the port draws them today: RoboCop 5 sprites, a character 3, a
  shot or projectile 1 on 16 lines (centred on it); the ticks over 8.

usage: cf_arcade.py NAME TRACE [NAME TRACE ...]
"""
from __future__ import annotations

import sys
from collections import defaultdict

HEIGHT = {0x01: 64, 0x02: 64, 0x2B: 64, 0x1D: 64, 0x03: 64, 0x04: 64, 0x09: 72, 0x05: 62, 0x0F: 72}
HOSTAGE = 0x04
ROBO_H = 64
EFFECT_H = 3          # a shot's or projectile's lines about its y
SPR = {"robocop": 5, "char": 3, "effect": 1}


def parse(path: str):
    """[(tick, cam x, cam y, (rx, ry), [(type, x, y)], [(x, y)] projectiles, [(x, y)] shots)]"""
    out = []
    with open(path) as f:
        for text in f:
            if not text.startswith("T "):
                continue
            parts = [p.strip() for p in text.rstrip("\n").split(" | ")]
            tick = int(parts[0].split()[1])
            cam = parts[1].split()
            cx, cy = int(cam[1]), int(cam[2])
            r = parts[2].split()
            rx, ry = int(r[1]), int(r[2])
            objs, projs, shots = [], [], []
            for p in parts[3:]:
                tag, _, body = p.partition(" ")
                if tag == "O":
                    for e in body.split(";"):
                        f = e.split()
                        if len(f) > 5:
                            objs.append((int(f[1], 16), int(f[3]), int(f[4])))
                elif tag == "P":
                    for e in body.split(";"):
                        f = e.split()
                        if len(f) > 4:
                            projs.append((int(f[3]), int(f[4])))
                elif tag == "H":
                    for e in body.split(";"):
                        f = e.split()
                        if len(f) > 2:
                            shots.append((int(f[1]), int(f[2])))
            out.append((tick, cx, cy, (rx, ry), objs, projs, shots))
    return out


def on_screen(cx, cy, x, y, h):
    return cx - 16 <= x <= cx + 271 and y >= cy and y - h + 1 <= cy + 239


def overlap(a, b):
    return a[0] <= b[1] and b[0] <= a[1]


def measure(lines):
    a = defaultdict(int)
    hist = defaultdict(int)
    for tick, cx, cy, (rx, ry), objs, projs, shots in lines:
        a["ticks"] += 1
        robo = (ry - ROBO_H + 1, ry)
        chars = [(t, (y - HEIGHT[t] + 1, y)) for t, x, y in objs if t in HEIGHT and on_screen(cx, cy, x, y, HEIGHT[t])]
        effs = [(y - 1, y + 1) for x, y in projs + shots if on_screen(cx, cy, x, y, EFFECT_H)]
        mine = [(y - 1, y + 1) for x, y in shots if on_screen(cx, cy, x, y, EFFECT_H)]
        bul = [(y - 1, y + 1) for x, y in projs if on_screen(cx, cy, x, y, EFFECT_H)]
        enemies = [c for c in chars if c[0] != HOSTAGE]
        hostages = [c for c in chars if c[0] == HOSTAGE]
        if chars:
            a["chars"] += 1
        meet = [c for c in enemies if overlap(c[1], robo)]
        a["robo+1"] += len(meet) >= 1
        a["robo+2"] += len(meet) >= 2
        a["robo+hostage"] += any(overlap(c[1], robo) for c in hostages)
        a["shot_on_char"] += any(overlap(s, c[1]) for s in mine for c in chars)
        a["bullet_on_char_or_robo"] += any(overlap(s, c[1]) for s in bul for c in chars + [(0, robo)])
        a["3shots_one_line"] += any(sum(overlap(s, t) for t in mine) >= 3 for s in mine)
        # the most characters on one line, the demand on the worst line (16-line boxes for the effects)
        best_c = best_d = 0
        lo = cy
        for line in range(lo, lo + 240):
            cc = (robo[0] <= line <= robo[1]) + sum(1 for _, (u, v) in chars if u <= line <= v)
            d = (5 if robo[0] <= line <= robo[1] else 0) + 3 * sum(1 for _, (u, v) in chars if u <= line <= v)
            d += sum(1 for u, v in effs if u - 7 <= line <= v + 6)
            best_c, best_d = max(best_c, cc), max(best_d, d)
        a["most_chars"] = max(a["most_chars"], best_c)
        hist[best_d] += 1
        a["demand>8"] += best_d > 8
    return a, hist


def main(argv):
    if len(argv) < 3 or (len(argv) - 1) % 2:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    for k in range(1, len(argv), 2):
        name, path = argv[k], argv[k + 1]
        a, hist = measure(parse(path))
        n = a["ticks"] or 1
        pc = lambda key: f"{a[key]} ({100 * a[key] / n:.1f} %)"        # noqa: E731
        print(f"== {name}: {a['ticks']} ticks, a character on screen {pc('chars')}")
        print(f"   RoboCop shares lines with an enemy {pc('robo+1')}, with two or more {pc('robo+2')}, with a hostage "
              f"{pc('robo+hostage')}; his shots on a character's lines {pc('shot_on_char')}; a projectile on a "
              f"character's or his lines {pc('bullet_on_char_or_robo')}; three of his shots on one line {pc('3shots_one_line')}")
        print(f"   the most characters on one line {a['most_chars']}; the MSX demand today (RoboCop 5, a character 3, an "
              f"effect 1) over 8 on {pc('demand>8')}; demand by tick: "
              + " ".join(f"{d}:{hist[d]}" for d in sorted(hist)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
