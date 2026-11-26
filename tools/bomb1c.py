#!/usr/bin/env python3
"""The dome robots' bomb (the arcade's projectile type 4, maps 5-7): a model of the arcade's logic, checked tick by
tick against a MAME walk (tools/mamewalk.lua's trace.txt and raw.txt, MAMEWALK_RAW=1: walk1) and against the port's
same-logic RAM trace (msx/far23.asm x_dbm_tick, RBV=1). The bomb's sibling of tools/robot1c.py (the robots' model).

The arcade (REA on maincpu.bin, BM1 2026-11-24: bomb_tick, bomb_fly, bomb_explode, robot_bomb, proj_hit_robo
decompiled; bomb_boxes $CADA read; analysis/main_68k.sym for box_hit and ground_probe):
- robot_bomb $12598 (robot_open's step to state 5, with sound $14): the first free one of the 30 projectile slots
  ($FF983C, $28 bytes; none free: no bomb), cleared, then $12608's record: type 4, state 0, x the robot's, y its - 24
  (16.16, fractions 0), +$1D bit 2 (left) from $12614[+$40] (+$40 0: left, so a stop's first bomb goes right).
- bomb_tick $12886 (task_17; walk1's bombs fly once in their spawn tick): the state (+1: 0 bomb_fly, 1 bomb_explode);
  then, while the slot lives, pose_emit, and: while +$1C bit 0 is clear, ground_probe $1C32 at (x, y) (the cell's bit
  7: solid): +$1C bit 0, y - 24 (the integer word), state 1, no test of him; else, unless +$1C bit 1, proj_hit_robo
  $5B78 (box_hit $7DC2 of bomb_boxes $CADA by the pose, 0-1 (0, 0, 8, 8), 2-7 (0, 0, 24, 24), half sizes, against his
  body; a hit: +$1C bit 0 and player_loss) -> +$1C bit 1, state 1. A ground burst so tests him every tick to one hit.
- bomb_fly $1293A: its first call (+$1D bit 0 clear) +$22 $600 (6.0, 8.8), +$1E 2; P = +$22 x 240 (x 288 once +$1D
  bit 3, falling: muls.w); y -= P rising, += P falling (16.16); +$22 = P >> 8; P & $F0000 = 0 -> +$1D bit 3; x +-
  $16000 (1.375; - with +$1D bit 2); +$1E - 1, at 0: 2 and the pose +$12 ^ 1; freed (type 0, $FF983A - 1) when y -
  cam_y or x - cam_x ($FF8F7E, $FF8F7C) is 272 or more as unsigned words.
- bomb_explode $129EA: its first call (+$1D bit 1 clear) +$1D bit 1, +$1E 4, the pose 2, sound $25; then +$1E - 1,
  at 0 the pose + 1 and +$1E 4, past 7 freed: the pose 2 shows 3 calls, 3-7 4 each, freed at the 24th call.
- His body (msx/enemies.asm robo_body, $C92E): in the air y - 32, half 4 x 24; crouched y - 20, 4 x 20; else y - 26,
  4 x 26. box_hit: |dx| < wa + wb and |dy| < ha + hb.

usage: bomb1c.py --walk <trace.txt> <raw.txt> [-v]
  Each bomb of the walk from its spawn (a $1C whose state went 2 -> 5 that tick, in raw.txt) stepped by the model with
  the walk's camera and his body; x, y and the state compared every tick, the slot, the sounds ($14 at the spawn, $25
  at the burst's first call) and his energy at the hits. The ground is y >= 480 (map 5's street, where walk1's robots
  walk): any other ground shows as a mismatch.
usage: bomb1c.py --msx <OUT/TAG_ram.txt> <TRACE/TAG.ram> <ROM base> [--solids <solids.inc>] [--map 6 <maincpu.bin>] [-v]
  --solids: the ROM's own build's solids.inc (labrom.sh's OUTDIR copy), checked against the ROM's sd_tab (FIX30).
  The port's bombs (BM1b: their own slots, msx/ram.inc DBM_S0-DBM_S3; BM1: eb_tab's; +0 DBM_T, msx/far27.asm's layout) in a tools/gate/tr.tcl trace, read by the
  build's labels: each live slot's next tick against the model seeded from the slot, fed with the MSX's camera (cam_x
  + 256, cam_y), his body (rx, ry, r_state, r_dir) and the street (y >= 480); each new bomb against robot_bomb from the
  robot block that stepped 2 -> 5; the sfx ring's $14 and $25; his energy at the hits.
  --map 6 (M6S2f): map 6's ticks (st_map 6: the lab's climb, tools/gate/m6lab's tr6.tcl trace) instead of map 5's, with
  stage 6's ground: ground_probe's cell at (x, y) (tools/ground.py probe on the arcade's maincpu.bin; bit 7 solid), the
  street's y >= 480 being map 5's.
"""
from __future__ import annotations

import struct
import sys

M32 = 0xFFFFFFFF
GROUND_Y = 480


def new_bomb(x: int, y: int, left: bool) -> dict:
    return dict(st=0, x=(x & 0xFFFF) << 16, y=((y - 24) & 0xFFFF) << 16, spd=0, f1c=0, f1d=4 if left else 0, tmr=0,
                pose=0, k=0, live=True)


def s16(v: int) -> int:
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


def fly(b: dict, camx: int, camy: int) -> None:
    if not b["f1d"] & 1:
        b.update(spd=0x600, tmr=2)
        b["f1d"] |= 1
    p = (s16(b["spd"]) * (0x120 if b["f1d"] & 8 else 0xF0)) & M32
    b["y"] = (b["y"] + (p if b["f1d"] & 8 else -p)) & M32
    b["spd"] = (p >> 8) & 0xFFFF
    if not p & 0xF0000:
        b["f1d"] |= 8
    b["x"] = (b["x"] + (-0x16000 if b["f1d"] & 4 else 0x16000)) & M32
    b["tmr"] = (b["tmr"] - 1) & 0xFF
    if b["tmr"] == 0:
        b["tmr"] = 2
        b["pose"] = (b["pose"] + 1) & 1
    if ((b["y"] >> 16) - camy) & 0xFFFF > 0x10F or ((b["x"] >> 16) - camx) & 0xFFFF > 0x10F:
        b["live"] = False


def explode(b: dict, ev: list) -> None:
    if not b["f1d"] & 2:
        b["f1d"] |= 2
        b.update(tmr=4, pose=2)
        ev.append(0x25)
    b["k"] += 1
    b["tmr"] -= 1
    if b["tmr"] == 0:
        b["pose"] += 1
        b["tmr"] = 4
        if b["pose"] > 7:
            b["live"] = False


def body(rx: int, ry: int, air: bool, crouch: bool) -> tuple:
    if air:
        return rx, ry - 32, 4, 24
    if crouch:
        return rx, ry - 20, 4, 20
    return rx, ry - 26, 4, 26


def box_hit(a: tuple, b: tuple) -> bool:
    return abs(a[0] - b[0]) < a[2] + b[2] and abs(a[1] - b[1]) < a[3] + b[3]


def bomb_box(b: dict) -> tuple:
    h = 8 if b["pose"] < 2 else 24
    return s16(b["x"] >> 16), s16(b["y"] >> 16), h, h


def tick(b: dict, camx: int, camy: int, his: tuple, gnd: bool | None = None) -> list:
    """bomb_tick on b; his = his body box; gnd: the map's answer at (x, y) (None: the street, y >= GROUND_Y).
    Returns the events (0x25, 'ground', 'hit', 'gone')."""
    ev: list = []
    if b["st"] == 0:
        fly(b, camx, camy)
    else:
        explode(b, ev)
    if not b["live"]:
        return ev + ["gone"]
    if callable(gnd):                           # (M6S2f) the stage's cells at the point reached
        gnd = gnd(s16(b["x"] >> 16), s16(b["y"] >> 16))
    if not b["f1c"] & 1 and (s16(b["y"] >> 16) >= GROUND_Y if gnd is None else gnd):
        b["f1c"] |= 1
        b["y"] = (b["y"] - (24 << 16)) & M32
        b["st"] = 1
        return ev + ["ground"]
    if b["f1c"] & 2:
        return ev
    if box_hit(his, bomb_box(b)):
        b["f1c"] |= 3
        b["st"] = 1
        ev.append("hit")
    return ev


# ------------------------------------------------------------------------------------------------ the MAME walk
def parse_walk(tpath: str, rpath: str):
    tr = {}
    for line in open(tpath):
        if not line.startswith("T "):
            continue
        parts = line.rstrip("\n").split(" | ")
        t = int(parts[0].split()[1])
        d = dict(p={}, snd=[])
        for p in parts[1:]:
            if p.startswith("cam "):
                c = p.split()
                d["cam"] = (int(c[1]), int(c[2]))
            elif p.startswith("R "):
                r = p.split()
                d["his"] = dict(x=int(r[1]), y=int(r[2]), st=int(r[4]), d=int(r[6]), en=r[10])
            elif p.startswith("P "):
                for e in p[2:].split(";"):
                    f = e.split()
                    if len(f) >= 5:
                        d["p"][int(f[0])] = (int(f[1], 16), int(f[2]), int(f[3]), int(f[4]))
            elif p.startswith("G "):
                d["g"] = int(p.split()[2])
            elif p.startswith("S"):
                d["snd"] = [int(s, 16) for s in p[1:].split()]
        tr[t] = d
    robots = {}
    for line in open(rpath):
        if not line.startswith("T "):
            continue
        parts = line.split(" | ")
        t = int(parts[0][2:])
        rb = {}
        for p in parts[1:]:
            if p.startswith("O "):
                for item in p[2:].split():
                    s, hx = item.split(":")
                    b = bytes.fromhex(hx.strip())
                    if b[0] == 0x1C:
                        w = lambda o: int.from_bytes(b[o:o + 2], "big")
                        rb[int(s)] = dict(x=w(2), y=w(6), st=b[0x38], bombs=w(0x40))
        robots[t] = rb
    return tr, robots


def walk_main(argv: list[str]) -> int:
    tpath, rpath = argv[argv.index("--walk") + 1:argv.index("--walk") + 3]
    verbose = "-v" in argv
    tr, robots = parse_walk(tpath, rpath)
    lives = []                                           # (slot, first tick)
    for t in sorted(tr):
        for s, e in tr[t]["p"].items():
            if e[0] == 4 and not (t - 1 in tr and tr[t - 1]["p"].get(s, (0,))[0] == 4):
                lives.append((s, t))
    tot = dict(lives=0, ticks=0, exact=0, spawn_ok=0, slot_ok=0, snd14=0, snd25=0, n25=0, ground=0, hit=0, gone=0,
               cam_prev=0, his_prev=0, full=0)
    faults: list = []
    inputs: list = []
    done = set()
    for s, t0 in lives:
        if (s, t0) in done:
            continue
        tot["lives"] += 1
        spawned = [(o, r) for o, r in robots.get(t0, {}).items()
                   if r["st"] == 5 and robots.get(t0 - 1, {}).get(o, {}).get("st") == 2]
        if not spawned:
            faults.append(f"slot {s} tick {t0}: no robot stepped 2 -> 5")
            continue
        tot["spawn_ok"] += 1
        o, r = spawned[0]
        free = [k for k in range(30) if tr[t0 - 1]["p"].get(k, (0,))[0] == 0 and k not in
                [q for q, e in tr[t0]["p"].items() if q != s and tr[t0 - 1]["p"].get(q, (0,))[0] == 0]]
        tot["slot_ok"] += bool(free) and free[0] == s
        tot["snd14"] += 0x14 in tr[t0]["snd"]
        b = new_bomb(r["x"], r["y"], r["bombs"] == 0)
        t = t0
        end = "?"
        burst_first = None
        while t in tr:
            best = None
            for ci, ct in ((0, t), (1, t - 1)):
                for hi, ht in ((0, t), (1, t - 1)):
                    if ct not in tr or ht not in tr:
                        continue
                    h = tr[ht]["his"]
                    g = dict(b)
                    ev = tick(g, tr[ct]["cam"][0], tr[ct]["cam"][1], body(h["x"], h["y"], h["st"] == 1, h["d"] == 4))
                    got = tr[t]["p"].get(s)
                    if "gone" in ev:
                        bad = [] if got is None or got[0] != 4 else ["live"]
                    else:
                        want = (4, g["st"], s16(g["x"] >> 16), s16(g["y"] >> 16))
                        bad = ["slot"] if got is None else [n for n, a, w in zip(("type", "st", "x", "y"), got, want)
                                                            if a != w]
                    if best is None or len(bad) < len(best[0]):
                        best = (bad, g, ev, ci, hi)
            bad, g, ev, ci, hi = best
            got = tr[t]["p"].get(s)
            if bad and not tr[t]["p"]:
                inputs.append(f"slot {s} life {t0} tick {t}: the projectile table cleared (all gone at once)")
                break
            if bad and got and got[0] == 4 and got[1:] == (b["st"], s16(b["x"] >> 16), s16(b["y"] >> 16)):
                inputs.append(f"slot {s} life {t0} tick {t}: held, no bomb_tick (G st {tr[t]['g']})")
                t += 1
                continue
            if bad:
                h = tr[t]["his"]
                g2 = dict(b)
                ev2 = tick(g2, tr[t]["cam"][0], tr[t]["cam"][1], body(h["x"], h["y"], h["st"] == 1, h["d"] == 4), True)
                if got and "ground" in ev2 and got[1:] == (g2["st"], s16(g2["x"] >> 16), s16(g2["y"] >> 16)):
                    inputs.append(f"slot {s} life {t0} tick {t}: ground off the street at ({s16(b['x'] >> 16)}.., "
                                  f"{s16(g2['y'] >> 16) + 24}) (the map's cell: an input)")
                    bad, g, ev = [], g2, ev2
            tot["ticks"] += 1
            tot["cam_prev"] += ci
            tot["his_prev"] += hi
            if bad:
                faults.append(f"slot {s} life {t0} tick {t}: {', '.join(bad)} model st {g['st']} ({s16(g['x'] >> 16)}, "
                              f"{s16(g['y'] >> 16)}) events {ev}, walk {tr[t]['p'].get(s)}")
                break
            tot["exact"] += 1
            if 0x25 in ev:
                tot["n25"] += 1
                tot["snd25"] += 0x25 in tr[t]["snd"]
                burst_first = t
            for k in ("ground", "hit"):
                if k in ev:
                    tot[k] += 1
                    end = f"{k} at {t} ({s16(g['x'] >> 16)}, {s16(g['y'] >> 16)})"
                    if k == "hit":
                        h0, h1 = tr[t - 1]["his"], tr[t]["his"]
                        end += f", his energy {h0['en']} -> {h1['en']}, his state {h1['st']} at ({h1['x']}, {h1['y']})"
            if "gone" in ev:
                tot["gone"] += 1
                if g["st"] == 0:
                    end += f"; out of the camera at {t}"
                else:
                    end += f"; freed at {t} ({t - burst_first + 1} burst calls)" if burst_first else f"; freed at {t}"
                    tot["full"] += burst_first is not None and t - burst_first + 1 == 24
                break
            b = g
            t += 1
        done.add((s, t0))
        if verbose:
            print(f"bomb slot {s} from {t0} (robot {o} at ({r['x']}, {r['y']}), {'left' if r['bombs'] == 0 else 'right'}): {end}")
    print(f"walk: {tot['lives']} bombs, {tot['spawn_ok']} spawned by a robot's 2 -> 5 that tick, {tot['slot_ok']} in the "
          f"first free slot; {tot['exact']} of {tot['ticks']} bomb ticks exact (x, y, state, freed); the camera of the "
          f"tick before {tot['cam_prev']} times, his body of the tick before {tot['his_prev']} times")
    print(f"ends: {tot['ground']} ground bursts, {tot['hit']} hits on him, {tot['gone']} freed ({tot['full']} after 24 burst "
          f"calls); sound $14 at {tot['snd14']} of {tot['spawn_ok']} spawns, $25 at {tot['snd25']} of {tot['n25']} bursts' "
          f"first calls")
    for f in inputs:
        print("  INPUT", f)
    for f in faults[:40 if verbose else 8]:
        print("  FAULT", f)
    print(f"inputs: {len(inputs)}; faults: {len(faults)}")
    return 0


# ------------------------------------------------------------------------------------------------ the MSX trace
def labels(base: str) -> dict:
    out: dict = {}
    for suf in (".labels", ".far23.labels"):
        for line in open(base + suf):
            name, _, val = line.partition(":")
            val = val.strip()
            if val.startswith("equ $"):
                out.setdefault(name.strip(), int(val[5:], 16))
    return out


def from_msx(r: bytes) -> dict:
    """An eb_tab slot of type DBM_T (msx/far23.asm's layout) as the arcade's fields."""
    f, st = r[11], r[11] >> 7
    k = r[10] if st else 0
    b = dict(st=st, x=(int.from_bytes(r[3:5], "little") << 16) | r[2] << 8,
             y=(int.from_bytes(r[6:8], "little") << 16) | r[5] << 8 | (0 if st else r[10]),
             spd=int.from_bytes(r[8:10], "little"), f1c=(f >> 5) & 3, f1d=(f & 0x0D) | (2 if k else 0), k=k, live=True)
    if k:
        b.update(pose=2 + k // 4, tmr=4 - k % 4)
    else:
        b.update(pose=(f >> 1) & 1, tmr=(1 if f & 0x10 else 2) if f & 1 else 0)
    return b


def key(b: dict) -> tuple:
    y = b["y"] >> 8 if b["st"] else b["y"]                # (the burst keeps y's integer and its high fraction byte)
    return b["st"], b["x"] >> 8, y, b["spd"], b["f1c"], b["f1d"], b["pose"], b["tmr"], b["k"]


KEYN = ("st", "x", "y", "spd", "f1c", "f1d", "pose", "tmr", "k")


def sd_entry(rom: bytes, inc: str, mapn: int, base: str | None = None) -> tuple:
    """(FIX30) Map MAPN's sd_tab entry (bank, address) from the --solids file, checked against the ROM's own sd_tab
    (FAR19's, through BASE's labels) when the labels hold it. FIX29 gave an M6_ON 1 build's solids.inc (map 5's
    solids in bank 212) with the M6_ON 0 ROM (bank 205): the crate's box at x 1712 was read from another bank, and
    the port's burst on it (b5x, frame 783) was called a fault. Another build's file stops the check: exit 2."""
    vals = [int(ln.split()[1]) for ln in open(inc) if ln.split()[:1] in (["db"], ["dw"])]
    pairs = list(zip(vals[0::2], vals[1::2]))
    if base:
        try:
            lab, l19 = labels(base), {}
            for line in open(base + ".far19.labels"):
                name, _, val = line.partition(":")
                if val.strip().startswith("equ $"):
                    l19[name.strip()] = int(val.strip()[5:], 16)
        except OSError:
            lab, l19 = {}, {}
        if "sd_tab" in l19 and "FAR19_BANK" in lab:
            o = lab["FAR19_BANK"] * 8192 + l19["sd_tab"] - 0xA000
            own = [(rom[o + 3 * i], rom[o + 3 * i + 1] | rom[o + 3 * i + 2] << 8) for i in range(len(pairs))]
            if own != pairs:
                print(f"FAIL bomb1c: {inc} is another build's solids file: map {mapn}'s solids at {pairs[mapn - 2]}, "
                      f"the ROM's sd_tab says {own[mapn - 2]} (bank, address)")
                sys.exit(2)
    return pairs[mapn - 2]


def solid_boxes(rom: bytes, inc: str, mapn: int, base: str | None = None) -> list:
    """(BM3h) Map MAPN's solids' ground boxes (tools/mkrom.py solids_blob, found through the build's solids.inc: sd_tab's
    bank and address by map, maps 2-7): (x, y, half w, half h) of each kind 0 solid with a box. ground_probe ($1C32)
    answers $181 inside one (tools/ground.py; the port's gnd_probe gpb_air: 3 and H 82h), so a bomb bursts on a crate
    as on the street; without them the model's street (y >= GROUND_Y) calls that burst a fault."""
    bank, addr = sd_entry(rom, inc, mapn, base)
    if not bank:
        return []
    off = bank * 8192 + (addr & 0x1FFF)
    out = []
    for i in range(rom[off]):
        t, kind, nxt, gw, gh, x, y, pts = struct.unpack_from("<BBBBBHHH", rom, off + 2 + 11 * i)
        if kind == 0 and (gw or gh):
            out.append((x, y, gw, gh, i))
    return out


def solid_bars(rom: bytes, inc: str, mapn: int, base: str | None = None) -> list:
    """(M6S2g) Map MAPN's dropping bars (type $11, solids of kind 2 in tools/mkrom.py's blob): (index, x, y) each.
    ground_probe ($1C32) takes, for a 0 cell of a block that is not 0, the moving solids' boxes and then ground_objects
    ($2070: REA): each live object whose type has a box in ground_obj_boxes, by its frame +$12, both ends in. The bar's
    ($20FC) in frame k: (0, -56 + 8k, 8, 8k), so x - 8 <= x' <= x + 8 and y - 56 <= y' <= y - 56 + 16k. The port's
    gnd_probe (msx/ramx.asm sdi_f) takes it by the bar's state (H_BLK + SDO_ST + its index)."""
    bank, addr = sd_entry(rom, inc, mapn, base)
    if not bank:
        return []
    off = bank * 8192 + (addr & 0x1FFF)
    out = []
    for i in range(rom[off]):
        t, kind, nxt, gw, gh, x, y, pts = struct.unpack_from("<BBBBBHHH", rom, off + 2 + 11 * i)
        if kind == 2:
            out.append((i, x, y))
    return out


def msx_main(argv: list[str]) -> int:
    hdr, tpath, base = argv[argv.index("--msx") + 1:argv.index("--msx") + 4]
    verbose = "-v" in argv
    lab = labels(base)
    mapn, gnd0 = 5, None
    if "--map" in argv:                             # (M6S2f) map 6: stage 6's cells (ground_probe $1C32's bit 7)
        mapn = int(argv[argv.index("--map") + 1])
        sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
        import ground
        prog = open(argv[argv.index("--map") + 2], "rb").read()
        stage = {6: 6}[mapn]
        gnd0 = lambda x, y: bool(ground.probe(prog, stage, x & 0xFFFF, y & 0xFFFF) & 0x80)

        def cell0(x: int, y: int) -> bool:         # (M6S2g) ground_probe's 0 cell of a block that is not 0
            x, y = x & 0xFFFF, y & 0xFFFF
            bmap = struct.unpack_from(">I", prog, 0x2008C + 4 * (stage - 1))[0]
            return prog[bmap + ((y >> 4) & 0xFFF0) + (x >> 8)] != 0 and ground.probe(prog, stage, x, y) == 0
    blks = [(int(p[1]), int(p[2])) for p in (ln.split() for ln in open(hdr)) if len(p) == 3 and not p[0].startswith("#")]
    size = sum(n for _, n in blks)
    data = open(tpath, "rb").read()
    frames = [data[i:i + size] for i in range(0, len(data) - size + 1, size)]

    def reader(fr: bytes):
        def rd(a: int, n: int = 1) -> int:
            o = 0
            for s0, ln in blks:
                if s0 <= a and a + n <= s0 + ln:
                    return int.from_bytes(fr[o + a - s0:o + a - s0 + n], "little")
                o += ln
            raise KeyError(hex(a))
        return rd
    T = lab["DBM_T"]
    if "DBM_S0" in lab:                             # (BM1b) the bombs' own slots: free unless +0 is DBM_T
        SL, LB, own = [lab[f"DBM_S{k}"] for k in range(lab["DBM_N"])], lab["DBM_LEN"], True
    else:                                           # (BM1) eb_tab's, shared with the bullets: free when +0 is 0
        SL, LB, own = [lab["eb_tab"] + k * lab["EB_LEN"] for k in range(lab["EB_N"])], lab["EB_LEN"], False
    NB = len(SL)

    def free(s: bytes) -> bool:
        return s[0] != T if own else s[0] == 0
    off = {k: lab[k] - lab["en_on"] for k in lab if k.startswith("en_") and 0 <= lab[k] - lab["en_on"] < 41}
    nrb = lab["RB_TK"] - lab["RB_ON"]
    bars = (solid_bars(open(base + ".rom", "rb").read(), argv[argv.index("--solids") + 1], mapn, base)
            if gnd0 is not None and "--solids" in argv else [])
    ticks = []
    for i, fr in enumerate(frames):
        rd = reader(fr)
        if rd(lab["st_map"]) != mapn:
            continue
        g = dict(i=i, cam=(rd(lab["cam_x"], 2) + 256, rd(lab["cam_y"], 2)),
                 his=body(s16(rd(lab["rx"], 2)), s16(rd(lab["ry"], 2)), rd(lab["r_state"]) == 1, rd(lab["r_dir"]) == 4),
                 en=rd(lab["r_energy"]), hold=rd(lab["r_seq"]) & 3,
                 slots={k: bytes(rd(SL[k] + j) for j in range(LB)) for k in range(NB)}, rb={})
        try:
            g["sq"] = (rd(lab["sfx_qt"]), bytes(rd(lab["sfx_qb"] + j) for j in range(8)))
        except KeyError:
            g["sq"] = None
        for k in range(nrb):
            if rd(lab["RB_ON"] + k):
                b0 = lab["RB_BLK"] + k * 40 - 1
                g["rb"][k] = dict(x=rd(b0 + off["en_x"], 2), y=rd(b0 + off["en_y"], 2), st=rd(b0 + off["en_act"]),
                                  bombs=rd(b0 + off["en_burst"]))
        if bars:                                    # (M6S2g) the bars' frames (their states)
            g["bar"] = {i: rd(lab["H_BLK"] + lab["SDO_ST"] + i) for i, _, _ in bars}
        try:                                        # (FIX30) the solids' states, for live() (None: not traced)
            g["sd"] = bytes(rd(lab["H_BLK"] + lab["SDO_ST"] + i) for i in range(16))
        except KeyError:
            g["sd"] = None
        ticks.append(g)
    tot = dict(ticks=0, exact=0, held=0, spawns=0, spawn_ok=0, gone=0, ground=0, hit=0, n25=0, s25=0, s14=0, cam0=0,
               his0=0, full=0, drop=0, cleared=0)
    faults, notes = [], []

    def sounds(g0, g1):
        if g0["sq"] is None or g1["sq"] is None:
            return None
        a, b = g0["sq"][0] & 7, g1["sq"][0] & 7
        return [g1["sq"][1][(a + j) & 7] for j in range((b - a) & 7)]

    def live(i: int, g0: dict, g1: dict) -> bool:
        """(FIX30) ground_probe ($1C32, REA) takes a solid's box only while its entry's +0 has bit 7 (live); the port's
        sd_in while its state (H_BLK + SDO_ST + its index) is not 0: a crate gone is no ground (either tick's state)."""
        return any(gg["sd"] is None or gg["sd"][i] for gg in (g0, g1))

    boxes = solid_boxes(open(base + ".rom", "rb").read(), argv[argv.index("--solids") + 1], mapn, base) if "--solids" in argv else []

    def step(b, g0, g1):
        best = None
        for ci, cg in ((0, g1), (1, g0)):
            for hi, hg in ((0, g1), (1, g0)):
                m = dict(b)
                ev = tick(m, cg["cam"][0], cg["cam"][1], hg["his"], gnd0)
                yield m, ev, ci, hi
                if boxes and "ground" not in ev:     # (BM3h) the probe's point in a solid's ground box: a burst there
                    m2 = dict(b)
                    ev2 = tick(m2, cg["cam"][0], cg["cam"][1], hg["his"], True)
                    px, py = s16(m2["x"] >> 16), s16(m2["y"] >> 16) + 24
                    if "ground" in ev2 and any(abs(px - x) <= w and abs(py - y) <= h and live(i, g0, g1)
                                               for x, y, w, h, i in boxes):
                        m2["_solid"] = (px, py)
                        yield m2, ev2, ci, hi
                if bars and "ground" not in ev:     # (M6S2g) ground_objects: a bar's box by its frame (either tick's)
                    m3 = dict(b)
                    ev3 = tick(m3, cg["cam"][0], cg["cam"][1], hg["his"], True)
                    px, py = s16(m3["x"] >> 16), s16(m3["y"] >> 16) + 24
                    if "ground" in ev3 and cell0(px, py) and any(
                            gg["bar"][i] and x - 8 <= px <= x + 8 and y - 56 <= py <= y - 56 + 16 * gg["bar"][i]
                            for i, x, y in bars for gg in (g0, g1)):
                        m3["_solid"] = (px, py)
                        yield m3, ev3, ci, hi

    for g0, g1 in zip(ticks, ticks[1:]):
        if g1["i"] != g0["i"] + 1:
            continue
        snd = sounds(g0, g1)
        for k in range(NB):
            r0, r1 = g0["slots"][k], g1["slots"][k]
            if r0[0] == T:
                tot["ticks"] += 1
                if g0["hold"] and r0 == r1:
                    tot["held"] += 1
                    continue
                b0 = from_msx(r0)
                best = None
                for m, ev, ci, hi in step(b0, g0, g1):
                    if "gone" in ev:                # (freed; the slot may take another bullet in the same tick)
                        bad = [] if r1[0] != T or from_msx(r1)["f1d"] & 1 and r1[10] == 0 and False else ["live"]
                    else:
                        bad = ["type"] if r1[0] != T else [n for n, a, w in zip(KEYN, key(from_msx(r1)), key(m)) if a != w]
                    if best is None or len(bad) < len(best[0]):
                        best = (bad, m, ev, ci, hi)
                bad, m, ev, ci, hi = best
                if bad and all(free(g1["slots"][q]) for q in range(NB)):
                    tot["cleared"] += 1
                    notes.append(f"frame {g1['i']} slot {k}: the bullets' table cleared (every slot free at once)")
                    continue
                if bad:
                    faults.append(f"frame {g1['i']} slot {k}: {', '.join(bad)}; model {dict(zip(KEYN, key(m)))} events {ev}; "
                                  f"msx {dict(zip(KEYN, key(from_msx(r1)))) if r1[0] == T else r1.hex()}")
                    continue
                tot["exact"] += 1
                if m.get("_solid"):
                    notes.append(f"frame {g1['i']} slot {k}: a ground burst on a solid's ground box at {m['_solid']}")
                tot["cam0"] += ci
                tot["his0"] += hi
                for e in ("ground", "hit", "gone"):
                    tot[e] += e in ev
                if "hit" in ev:
                    notes.append(f"frame {g1['i']} slot {k}: a hit at ({s16(m['x'] >> 16)}, {s16(m['y'] >> 16)}), his "
                                 f"energy {g0['en']} -> {g1['en']}")
                if "gone" in ev and m["st"] == 1:
                    tot["full"] += m["k"] == 24
                if 0x25 in ev:
                    tot["n25"] += 1
                    tot["s25"] += snd is not None and 0x25 in snd
            if r1[0] == T and (r0[0] != T or "gone" in (best[2] if r0[0] == T and best else [])):
                tot["spawns"] += 1
                sp = [r for q, r in g1["rb"].items() if r["st"] == 5 and g0["rb"].get(q, {}).get("st") == 2]
                if not sp:
                    faults.append(f"frame {g1['i']} slot {k}: a bomb with no robot stepping 2 -> 5")
                    continue
                r = sp[0]
                bad = None
                for m, ev, ci, hi in step(new_bomb(r["x"], r["y"], r["bombs"] == 0), g0, g1):
                    b2 = [n for n, a, w in zip(KEYN, key(from_msx(r1)), key(m)) if a != w]
                    if bad is None or len(b2) < len(bad):
                        bad = b2
                lower = [q for q in range(k) if free(g0["slots"][q]) and free(g1["slots"][q])]
                if bad or lower:
                    faults.append(f"frame {g1['i']} slot {k}: the spawn {', '.join(bad) or 'exact'}"
                                  f"{'; free lower slots ' + str(lower) if lower else ''}")
                else:
                    tot["spawn_ok"] += 1
                tot["s14"] += snd is not None and 0x14 in snd
        # a robot that stepped 2 -> 5 with no new bomb: none free
        for q, r in g1["rb"].items():
            if r["st"] == 5 and g0["rb"].get(q, {}).get("st") == 2:
                new = [k for k in range(NB) if g1["slots"][k][0] == T and g0["slots"][k][0] != T]
                if not new:
                    tot["drop"] += 1
                    notes.append(f"frame {g1['i']}: robot block {q} opened with no new bomb (slots "
                                 f"{[g0['slots'][k][0] for k in range(NB)]})")
    print(f"msx: {tot['exact']} of {tot['ticks'] - tot['held']} live bomb ticks exact ({tot['held']} held by en_wait); the "
          f"camera of the tick's start {tot['cam0']} times, his body of the tick's start {tot['his0']} times")
    print(f"spawns: {tot['spawn_ok']} of {tot['spawns']} exact (robot_bomb + the first tick); {tot['drop']} openings with no "
          f"slot free; ends: {tot['ground']} ground bursts, {tot['hit']} hits on him, {tot['gone']} freed ({tot['full']} "
          f"after 24 burst calls), {tot['cleared']} by a table clear; sfx $14 at {tot['s14']} spawns, $25 at {tot['s25']} of "
          f"{tot['n25']} bursts")
    for n in notes[:30 if verbose else 10]:
        print("  ", n)
    for f in faults[:40 if verbose else 10]:
        print("  FAULT", f)
    print(f"map {mapn} frames: {len(ticks)}; faults: {len(faults)}")
    return 0


if __name__ == "__main__":
    sys.exit(walk_main(sys.argv) if "--walk" in sys.argv else msx_main(sys.argv) if "--msx" in sys.argv else
             print(__doc__) or 2)
