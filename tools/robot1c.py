#!/usr/bin/env python3
"""The dome robot ($1C, maps 5-7) and its bomb (projectile type 4): a model of the arcade's logic, checked tick by
tick against a MAME walk's objects (tools/mamewalk.lua MAMEWALK_RAW=1: raw.txt). The model is the port's oracle for
the robot's states, as tools/boss5sim.py is for $2D's.

The arcade (REA, maincpu.bin; analysis/main_68k.sym):
- obj_1c $12400: dying (+$16 bit 0) -> state 4; robot_states $12446 by +$38; then +$13 15 while hit (+$2B bit 0), else
  0; then robot_random ($124D6) every tick but in state 4.
- robot_random $124D6: +$3C = $774B mod ((+$3C x $403) mod $774B).
- 0 robot_init $12462: +$29 1, +$27 7, state 3, facing (+$19 bit 0) 1 (left) when RoboCop's x ($FFB238) < its x,
  +$3E 96, +$3C $205.
- 3 robot_walk $12708: turned (+$19 bit 0 toggled) at a wall (+$2D bit 0) or where the ground probe at (x +- 16, y + 1)
  finds no ground; vx (+$A) +-2.0; +$3E - 2: at 0 (or below 2 before) state 2 with +$40 1, +$1C/+$1D 0, vx 0, +$1D 3;
  else on an even logic frame ($FF800A bit 0 clear) the pose +$12 toggles 0/1 ($127CE) and robot_face_in ($124A4: it
  faces left past camera x + 240, right before camera x + 16).
- 2 robot_open $1251E: +$1D - 1; at 0: +$1D 3, +$1C + 1; past 7: state 5, +$1D 2, +$1C 7, +$1F 0, +$21 0, robot_bomb
  and sound $14, the pose kept; else the pose robot_open_poses[+$1C] ($12588: 2 3 4 5 6 7 7 8).
- robot_bomb $12598: a type-4 projectile at (x, y - 24) ($12608: $0400, 0, -24, 0), +$1D bit 2 (left) by +$40
  ($12614: +$40 0 left, 1 right): the first bomb of a stop right, the second left.
- 5 robot_flame $12618: +$1D - 1; at 0: +$21 + 1, +$1D 2; +$21 below 4: the flame +$1F = 9 + +$21 ($1265E); else
  state 6, +$1D 3, +$1F 0, +$21 0. The flame (poses 9-12, 32 x 48, palette 4, drawn over the body by draw_1c) shows
  1, 2, 2 and 2 ticks: the burst of the bomb's launch from the open dome.
- 6 robot_close $12666: +$1D - 1; at 0: +$1D 3, +$1C - 1 (it was 0: the end); the pose robot_open_poses[+$1C].
  The end: +$40 - 1 (it was not 0: state 2 again, +$1C/+$1D 0, the pose 0, +$19 bit 1 clear, +$1D 3), else state 3,
  +$1C/+$1D 0, the pose 0, +$19 bit 1 clear, +$3A 30, +$3E = the random's low 7 bits (at least 16), the facing its bit 2.
- bomb_tick $12886 (task_17): by +1 (0 bomb_fly $1293A, 1 bomb_explode $129EA); while +$1C bit 0 is clear the ground
  probe: solid -> +$1C bit 0, y - 24, explode; unless +$1C bit 1, proj_hit_robo ($5B78: bomb_boxes $CADA against his
  body; his loss 1) -> +$1C bit 1, explode (so a burst on the ground can still hit him once).
- bomb_fly: x +- 1.375 a tick; the y speed +$22 (8.8, $600 at the start) x 240/256 a tick rising, x 288/256 falling
  (falling once a tick's rise is below 1 px); the pose 0/1 every 2 ticks; gone out of camera + [0, 272).
- bomb_explode: sound $25, poses 2-7 4 ticks each, then gone.

usage: robot1c.py <raw.txt> [--from T] [--to T] [-v]
Prints, for each robot seen, the ticks its next record matched the model in every checked field, and the
mismatches (with -v each); the turns at walls and edges are inputs (the model has no map), counted apart.
"""
from __future__ import annotations

import sys

OPEN_POSES = (2, 3, 4, 5, 6, 7, 7, 8)
FLAME_POSES = (9, 10, 11, 12)


def random_next(seed: int) -> int:
    """robot_random $124D6: r = (+$3C x $403) mod $774B, then +$3C = $774B mod r (two divu remainders; REA's
    pseudocode and main_68k.sym). r is 0 only after a seed of 0, which needs r = 1 the tick before ($774B = 30539 has
    no divisor below 175): the 68000 would take its divide-by-zero trap there (not modelled: I)."""
    r = (seed * 0x403) % 0x774B
    return 0x774B % r if r else seed


def step(r: dict, frame_even: bool) -> dict:
    """One logic tick of obj_1c on the fields of record r (the dict of the fields below); returns the new fields."""
    n = dict(r)
    st = n["st"]
    if n["dying"]:
        st = n["st"] = 4
    if st == 3:
        if n["turn"]:
            n["face"] ^= 1
        n["vx"] = -2 if n["face"] else 2
        old = n["walk"]
        n["walk"] = (old - 2) & 0xFFFF
        if old < 2 or n["walk"] == 0:
            n.update(st=2, bombs=1, c1c=0, c1d=3, vx=0)
        elif frame_even:
            n["pose"] = (n["pose"] + 1) & 1          # $127CE: 0, 1
            if n["x"] > n["camx"] + 240:
                n["face"] = 1
            elif n["x"] < n["camx"] + 16:
                n["face"] = 0
    elif st == 2:
        n["c1d"] = (n["c1d"] - 1) & 0xFF
        if n["c1d"] == 0:
            n["c1d"] = 3
            n["c1c"] += 1
            if n["c1c"] > 7:
                n.update(st=5, c1d=2, c1c=7, flame=0, c21=0)
                n["bomb"] = 0 if n["bombs"] & 0xFFFF else 4     # $12614 by +$40: 1 right (0), 0 left (4)
                return finish(n)
        n["pose"] = OPEN_POSES[n["c1c"]]
    elif st == 5:
        n["c1d"] = (n["c1d"] - 1) & 0xFF
        if n["c1d"] == 0:
            n["c21"] += 1
            n["c1d"] = 2
        if n["c21"] < 4:
            n["flame"] = FLAME_POSES[n["c21"]]
        else:
            n.update(st=6, c1d=3, flame=0, c21=0)
    elif st == 6:
        n["c1d"] = (n["c1d"] - 1) & 0xFF
        if n["c1d"] == 0:
            n["c1d"] = 3
            was = n["c1c"]
            n["c1c"] = (was - 1) & 0xFF
            if was == 0:
                b = n["bombs"]
                n["bombs"] = (b - 1) & 0xFFFF
                if b != 0:
                    n.update(st=2, c1c=0, c1d=3, pose=0)
                else:
                    w = n["seed"] & 0x7F
                    w = max(w, 16)
                    n.update(st=3, c1c=0, c1d=0, pose=0, walk=w, face=1 if w & 4 else 0)
                return finish(n)
        n["pose"] = OPEN_POSES[n["c1c"]]
    return finish(n)


def finish(n: dict) -> dict:
    if n["st"] != 4:
        n["seed"] = random_next(n["seed"])
    n["x"] = n["x"] + n["vx"]
    return n


def fields(b: bytes, camx: int) -> dict:
    w = lambda o: int.from_bytes(b[o:o + 2], "big")
    vx = int.from_bytes(b[0x0A:0x0E], "big", signed=True) >> 16
    return dict(x=w(2), y=w(6), vx=vx, pose=b[0x12], dying=b[0x16] & 1, face=b[0x19] & 1, c1c=b[0x1C], c1d=b[0x1D],
                flame=b[0x1F], c21=b[0x21], st=b[0x38], seed=w(0x3C), walk=w(0x3E), bombs=w(0x40), wall=b[0x2D] & 1,
                camx=camx, turn=0, bomb=None)


CHECK = ("x", "vx", "pose", "face", "c1c", "c1d", "flame", "c21", "st", "seed", "walk", "bombs")


def main(argv: list[str]) -> int:
    path = argv[1]
    lo = int(argv[argv.index("--from") + 1]) if "--from" in argv else 0
    hi = int(argv[argv.index("--to") + 1]) if "--to" in argv else 1 << 30
    verbose = "-v" in argv
    ticks: list[tuple[int, int, dict]] = []      # (tick, camera x, {slot: bytes of a $1C})
    for line in open(path):
        if not line.startswith("T "):
            continue
        parts = line.split(" | ")
        t = int(parts[0][2:])
        if t < lo or t > hi:
            continue
        camx = None
        objs = {}
        for p in parts[1:]:
            if p.startswith("O "):
                for item in p[2:].split():
                    s, hx = item.split(":")
                    b = bytes.fromhex(hx.strip())
                    if b[0] == 0x1C:
                        objs[int(s)] = b
        ticks.append((t, camx, objs))
    stats: dict[int, list[int]] = {}
    seeds_ok = seeds_n = 0
    for (t0, _, o0), (t1, _, o1) in zip(ticks, ticks[1:]):
        if t1 != t0 + 1:
            continue
        for s, b0 in o0.items():
            b1 = o1.get(s)
            if b1 is None or b0[0x38] == 0 and b1[0x38] == 0:
                continue
            f0, f1 = fields(b0, 0), fields(b1, 0)
            # raw.txt carries no camera x: robot_face_in's turns show as flips, taken as inputs as the walls' are
            f0["camx"] = f0["x"] - 128
            st = stats.setdefault(s, [0, 0, 0, 0])        # ticks, exact, turns, mismatches
            st[0] += 1
            if f0["st"] == 0:
                st[1] += 1
                continue
            best = None
            for even in (True, False):
                for turn in (0, 1):
                    g = dict(f0, turn=turn)
                    p = step(g, even)
                    bad = [k for k in CHECK if p[k] != f1[k] and not (k == "face" and f0["st"] == 3)]
                    if best is None or len(bad) < len(best[0]):
                        best = (bad, turn, even, p)
            bad, turn, even, p = best
            if f0["seed"]:
                seeds_n += 1
                seeds_ok += random_next(f0["seed"]) == f1["seed"] or f1["st"] == 4
            if not bad:
                st[1] += 1
                st[2] += turn
            else:
                st[3] += 1
                if verbose:
                    print(f"T{t1} slot {s} st {f0['st']}->{f1['st']}: " +
                          ", ".join(f"{k} {p[k]} (arcade {f1[k]})" for k in bad))
    for s, (n, ok, turns, bad) in sorted(stats.items()):
        print(f"slot {s}: {ok} of {n} ticks exact (turns taken as input: {turns}); {bad} mismatched")
    print(f"robot_random: {seeds_ok} of {seeds_n} ticks")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
