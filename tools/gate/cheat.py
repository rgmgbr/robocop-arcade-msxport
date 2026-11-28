#!/usr/bin/env python3
"""cheat.py --labels BASE [--maps 1,2,5,1] LOG...: the cheat build's F5 chain, from its logs
(OUT/TAG_cheat.txt, tools/gate/cheat.tcl ch_go: a state line every 0.25 s and "<time> NOTE <text>" at
each step and key).

The cheat build (make rom TAG=n CHEAT=1 INVULN=1) is the product with the play-test keys: F5 ends the
map, the energy never runs out. The gate, in each log:
  - in a game (a map 1-7 two seconds after it came, the clock running, not the attract's demo): the
    energy always ENERGY (the label), the lives always 3, never the dying state (6);
  - hits were taken (r_hurt seen) and the clock reached 0:00 and stayed there with no death;
  - each F5 press ends the map at once (flow set, the next round set (FIX39c), or the title, within 0.6 s; the
    bonus round, map 255: its map gone, F6);
  - the F5 held through the shutter skips one map only, ck_arm 0 until it is let go;
  - the chain went to its end (the note "map 1 in play again") through the maps --maps says were in
    play (by default the build's maps 1, 2, 4, 3 and 5, and map 6 (M6a2: round 8) in a build with it, M6_ON=1 (M6a5:
    its blob B6C's label B6C_BANK): 1,2,4,3,5,6,1, else 1,2,4,3,5,1; with map 7 too (F12a, M7_ON=1: its map blob's
    label M7_BANK) 1,2,4,3,5,6,7,1; since F6 the held F5's second press ends
    the bonus round; since F7a map 4, round 4, comes next, then map 3, each played before its own F5), the title
    after the last one;
  - (F9) both bonus rounds seen (map 255): round 3 after map 2, round 6 after map 3 (--bonus);
  - no VRAM access too fast.

BASE: the cheat ROM's path without its extension (its labels beside it).
Prints each log's maps, notes and faults, then "PASS|FAIL cheat: ...".
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gatelib import GateError, Labels, run_main, short, verdict  # noqa: E402

LIVES, DYING = 3, 6
BONUS = [3, 6]                                  # (F9) the bonus rounds the chain must pass through
INTS = ("round", "map", "flow", "energy", "lives", "state", "arm", "ed", "hurt", "demo", "musq", "run", "tf")


def parse(path: str) -> tuple:
    if not os.path.exists(path):
        raise GateError("no cheat log %s" % path)
    rows, notes = [], []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if " NOTE " in line:
                t, text = line.split(" NOTE ", 1)
                notes.append((float(t), text))
                continue
            p = line[4:].split() if line.startswith("END ") else line.split()
            if not p:
                continue
            row = {"t": float(p[0])}
            row.update(zip(p[1::2], p[2::2]))
            for k in INTS:
                row[k] = int(row[k])
            rows.append(row)
    return rows, notes


def check(path: str, energy: int, maps: list, bonus: list = BONUS) -> tuple:
    rows, notes = parse(path)
    faults, seq, hurt, played = [], [], 0, []
    last, t_change = None, 0.0
    for r in rows:
        key = (r["round"], r["map"])
        if key != last:
            last, t_change = key, r["t"]
            seq.append((r["t"],) + key)
        game = 1 <= r["map"] <= 7 and r["demo"] == 0 and r["round"] >= 1 and r["run"] == 1 and r["t"] - t_change >= 2.0
        if game:
            if r["energy"] != energy:
                faults.append("%.2f: energy %d" % (r["t"], r["energy"]))
            if r["lives"] != LIVES:
                faults.append("%.2f: lives %d" % (r["t"], r["lives"]))
            if r["state"] == DYING:
                faults.append("%.2f: dying" % r["t"])
            hurt += r["hurt"] > 0
        if r["tf"]:
            faults.append("%.2f: %d VRAM accesses too fast" % (r["t"], r["tf"]))
    played = [int(x.split()[1]) for _, x in notes if x.startswith("map ") and "in play" in x]
    # (UX1b2) samples in play only (flow 0): a round's end sets the next round (msx/far2.asm fg_next) some ticks
    # before the next map is loaded (msx/gameinit_far.asm), so a sample between them read round 4 with map 255
    seen = sorted({r["round"] for r in rows if r["map"] == 255 and r["flow"] == 0 and 1 <= r["round"] <= 9})   # (map 255 also: round 0 at a restart, 10 the ending)
    if seen != bonus:
        faults.append("the bonus rounds seen were %s, not %s" % (seen, bonus))
    f5 = [t for t, x in notes if x.startswith("F5 down")]
    up = [t for t, x in notes if x == "F5 up"]
    for t in f5:
        after = [r for r in rows if t <= r["t"] <= t + 0.6]
        m0 = ([r["map"] for r in rows if r["t"] < t] or [0])[-1]
        r0 = ([r["round"] for r in rows if r["t"] < t] or [0])[-1]
        # (FIX39c) or the next round set (msx/far2.asm fg_next): on the last map the ending (round 10, map 255) may come
        # within one 0.25 s sample of F5, flow 1 never sampled (fix39's e_ch: F5 at 128.30 s, round 10 at 128.50 s)
        if not any(r["flow"] == 1 or r["map"] == 0 or (m0 == 255 and r["map"] != 255) or (m0 != 255 and r["round"] != r0)
                   for r in after):
            faults.append("%.2f: F5 pressed, the map did not end within 0.6 s" % t)
    for t, u in zip(f5, up):
        if u - t > 1.0:                         # the held F5: to 7 s after its release, or the next press
            stop = min([u + 7.0] + [x for x in f5 if x > t])
            m = [r["map"] for r in rows if t <= r["t"] < stop]
            changes = sum(1 for a, b in zip(m, m[1:]) if a != b and b != 0)
            if changes != 1:
                faults.append("%.2f-%.2f: F5 held, %d map changes" % (t, u, changes))
            if any(r["arm"] for r in rows if t + 0.3 <= r["t"] < u):
                faults.append("%.2f-%.2f: F5 held, ck_arm set before its release" % (t, u))
    zero = sum(1 for r in rows if r["time"] == "0:00" and 1 <= r["map"] <= 7)
    if played != maps:
        faults.append("the maps in play were %s, not %s" % (played, maps))
    if not any(x == "the title" for _, x in notes):
        faults.append("no title after the last map")
    if not hurt:
        faults.append("no hit taken (r_hurt never set)")
    if not zero:
        faults.append("the clock never showed 0:00")
    out = ["%s: %d state lines, hurt in %d, at 0:00 in %d, F5 pressed %d times" % (short(path), len(rows), hurt, zero, len(f5)),
           "  maps (time: round/map): " + " ".join("%.1f:%d/%d" % s for s in seq),
           "  notes: " + "; ".join("%.2f %s" % n for n in notes),
           "  faults: " + ("none" if not faults else "")] + ["    " + f for f in faults[:20]]
    return faults, out, dict(rows=len(rows), hurt=hurt, zero=zero, f5=len(f5))


def run(lab: Labels, logs: list, maps: list | None = None, gate: str = "cheat", bonus: list | None = None) -> tuple:
    maps = maps or ([1, 2, 4, 3, 5, 6] + ([7] if "M7_BANK" in lab.by["main"] else []) + [1]   # (M6a5: M6_ON; F12a:
                    if "B6C_BANK" in lab.by["main"] else [1, 2, 4, 3, 5, 1])           # map 7 by its blob M7)
    bonus = BONUS if bonus is None else bonus
    out, nf = [], 0
    for p in logs:
        faults, o, _ = check(p, lab("ENERGY"), maps, bonus)
        out += o
        nf += len(faults)
    text = "%d chains through maps %s and bonus rounds %s: energy %d and %d lives throughout, each F5 one map, the " \
           "title, a new game; %d faults" % (len(logs), ", ".join(map(str, maps)), ", ".join(map(str, bonus)),
                                             lab("ENERGY"), LIVES, nf)
    return bool(logs) and nf == 0, gate, text, out


def main(argv: list) -> bool:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--labels", required=True)
    ap.add_argument("--maps", help="the maps in play, in order (1,2,5,1)")
    ap.add_argument("--bonus", help="the bonus rounds seen (3,6)")
    ap.add_argument("logs", nargs="+")
    a = ap.parse_args(argv)
    ok, gate, text, out = run(Labels(a.labels), a.logs, [int(x) for x in a.maps.split(",")] if a.maps else None,
                              bonus=[int(x) for x in a.bonus.split(",")] if a.bonus else None)
    print("\n".join(out))
    verdict(ok, gate, text)
    return ok


if __name__ == "__main__":
    run_main("cheat", main)
