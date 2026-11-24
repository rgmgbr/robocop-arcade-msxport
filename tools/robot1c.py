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

usage: robot1c.py --msx <OUT/TAG_ram.txt> <TRACE/TAG.ram> <ROM base> [-v]
(F10f2) The port's robots (msx/far23.asm, RBV=1): a same-logic trace (tools/gate/tr.tcl: the RAM at each logic
tick's start) read by the build's labels (BASE.labels, BASE.far23.labels). Each live block's next tick is checked
against the model in every field above, the facing included, fed with the MSX's own inputs: RB_TK's bit 0 (the even
logic frame), the camera (cam_x + 256: its value at the next tick's start, else at this one's), his hits (en_dead).
The turns are inputs again (the map is not modelled), each listed with its x; a tick the model misses is a wall stop
(tm_wall kept x), the death, or a fault. Also lists the spawns, the hits on robots (energy, his weapon, the points)
and each robot's x range and openings.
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


def labels(base: str) -> dict:
    out = {}
    for suf in (".labels", ".far23.labels"):
        for line in open(base + suf):
            name, _, val = line.partition(":")
            val = val.strip()
            if val.startswith("equ $"):
                out.setdefault(name.strip(), int(val[5:], 16))
    return out


def msx_main(argv: list[str]) -> int:
    hdr, tpath, base = argv[argv.index("--msx") + 1:argv.index("--msx") + 4]
    verbose = "-v" in argv
    lab = labels(base)
    blks = [(int(p[1]), int(p[2])) for p in (ln.split() for ln in open(hdr)) if len(p) == 3 and not p[0].startswith("#")]
    size = sum(n for _, n in blks)
    data = open(tpath, "rb").read()
    frames = [data[i:i + size] for i in range(0, len(data) - size + 1, size)]

    def reader(fr: bytes):
        def rd(a: int, n: int = 1) -> int:
            o = 0
            for s, ln in blks:
                if s <= a and a + n <= s + ln:
                    return int.from_bytes(fr[o + a - s:o + a - s + n], "little")
                o += ln
            raise KeyError(hex(a))
        return rd
    off = {k: lab[k] - lab["en_on"] for k in lab if k.startswith("en_") and 0 <= lab[k] - lab["en_on"] < 41}
    nb = (lab["RB_TK"] - lab["RB_ON"])
    ticks = []
    for i, fr in enumerate(frames):
        rd = reader(fr)
        if rd(lab["st_map"]) != 5:
            continue
        sc = int(bytes(rd(lab["score"] + k) for k in range(4)).hex() or "0")
        g = dict(i=i, cam=rd(lab["cam_x"], 2), rx=rd(lab["rx"], 2), tk=rd(lab["RB_TK"]), score=sc,
                 hold=rd(lab["r_seq"]) & 3 and rd(lab["st_step"]) != 3,
                 wp=rd(lab["wp_cur"]), en=rd(lab["r_energy"]), rb={})
        for k in range(nb):
            if not rd(lab["RB_ON"] + k):
                continue
            b0 = lab["RB_BLK"] + k * 40 - 1          # (the block holds en_type to en_land)
            f = lambda n, w=1: rd(b0 + off[n], w)
            vx = f("en_vx", 2)
            g["rb"][k] = dict(x=f("en_x", 2), y=f("en_y", 2), vx=(vx - 65536 if vx & 0x8000 else vx) >> 8,
                              pose=f("en_frame") - 1, dying=f("en_dead"), face=f("en_face") & 1, c1c=f("en_ph"),
                              c1d=f("en_anim"), flame=f("en_f1e"), c21=f("en_fire"), st=f("en_act"),
                              seed=f("en_svx", 2), walk=f("en_ticks"), bombs=f("en_burst"), wall=f("en_nshot"),
                              hp=f("en_hp"), turn=0, bomb=None)
        ticks.append(g)
    st: dict = {}
    for g0, g1 in zip(ticks, ticks[1:]):
        if g1["i"] != g0["i"] + 1:
            continue
        for k, f1 in g1["rb"].items():
            if k not in g0["rb"]:
                left = 1 if g1["rx"] < f1["x"] else 0
                print(f"block {k} spawned by frame {g1['i']}: ({f1['x']}, {f1['y']}), energy {f1['hp']}, state {f1['st']}, "
                      f"walk {f1['walk']}, seed {f1['seed']} ({'=' if f1['seed'] == random_next(0x205) else '!='} "
                      f"robot_random($205)), facing {f1['face']} ({'as' if f1['face'] == left else 'NOT as'} robot_init "
                      f"by his x {g1['rx']})")
        for k, f0 in g0["rb"].items():
            f1 = g1["rb"].get(k)
            s = st.setdefault(k, dict(n=0, ok=0, cam0=0, turns=[], wall=0, death=0, init=0, fault=[], xs=[], opens=0,
                                      hits=[], held=0))
            if f1 is None:
                if f0["dying"]:
                    s["hits"].append(f"frame {g1['i']}: gone after its death")
                continue
            s["xs"].append(f1["x"])
            if f1["hp"] != f0["hp"] or f1["dying"] != f0["dying"]:
                s["hits"].append(f"frame {g1['i']}: energy {f0['hp']} -> {f1['hp']}, dying {f1['dying']}, his weapon "
                                 f"{g0['wp']}, score {g0['score']} -> {g1['score']}, his energy {g0['en']} -> {g1['en']}")
            if f0["st"] == 3 and f1["st"] == 2:
                s["opens"] += 1
            s["n"] += 1
            if f0["st"] == 0:
                left = 1 if g0["rx"] < f0["x"] else 0
                s["init"] += 1
                s["hits"].append(f"frame {g1['i']}: spawned at ({f0['x']}, {f0['y']}), energy {f0['hp']}, facing "
                                 f"{f1['face']} (his x {g0['rx']}: {'as' if f1['face'] == left else 'NOT as'} the arcade)")
                continue
            if f0["dying"] or f1["dying"]:
                s["death"] += 1
                continue
            if g1["hold"] and all(f1[c] == f0[c] for c in CHECK):
                s["held"] += 1                      # (en_wait: no object runs while he draws or holsters his gun)
                continue
            best = None
            for turn in (0, 1):
                for cam, cn in ((g1["cam"], 1), (g0["cam"], 0)):
                    p = step(dict(f0, turn=turn, camx=cam + 256), not (g1["tk"] & 1))
                    bad = [c for c in CHECK if (p[c] & 0xFF if c in ("walk", "bombs") else p[c]) != f1[c]]
                    if best is None or len(bad) < len(best[0]):
                        best = (bad, turn, cn, p)
            bad, turn, cn, p = best
            if not bad:
                s["ok"] += 1
                s["cam0"] += cn == 0
                if turn:
                    s["turns"].append((g1["i"], f0["x"], "wall" if f0["wall"] else "edge"))
            elif bad == ["x"] and f1["wall"] and f1["x"] == f0["x"]:
                s["wall"] += 1
            else:
                s["fault"].append(f"frame {g1['i']} st {f0['st']}->{f1['st']}: " +
                                  ", ".join(f"{c} {p[c]} (msx {f1[c]})" for c in bad))
    for k, s in sorted(st.items()):
        print(f"block {k}: {s['ok']} of {s['n'] - s['init'] - s['death'] - s['held']} ticks exact (the camera of the tick's start "
              f"{s['cam0']} times), {s['wall']} wall stops, {s['death']} dying, {s['init']} spawns; "
              f"{s['held']} held by en_wait; {len(s['fault'])} faults; turns {len(s['turns'])}; openings {s['opens']}; "
              f"x {min(s['xs'], default=0)}-{max(s['xs'], default=0)}")
        for line in s["hits"]:
            print("   ", line)
        if verbose:
            for t_ in s["turns"]:
                print(f"    turn frame {t_[0]} at x {t_[1]} ({t_[2]})")
        for line in s["fault"][:30 if verbose else 5]:
            print("    FAULT", line)
    print(f"map 5 frames: {len(ticks)}")
    return 0


if __name__ == "__main__":
    sys.exit(msx_main(sys.argv) if "--msx" in sys.argv else main(sys.argv))
