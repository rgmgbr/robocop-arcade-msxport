#!/usr/bin/env python3
"""A tick model of map 6's two robots, $2A v2 and $2C v2 (the arcade's boss6_spawn $C1E8, obj_2a $BFD2, obj_2c
$B606), ported from the 68000 program (REA, Ghidra on maincpu.bin; docs/dossiers/F11_map6.md 5) and matched against
MAME's w2 (build/dossier/F11_map6/w2: trace.txt every tick, sound.txt). msx/boss6.asm is the same logic in Z80.

boss6_spawn: $2A v2 at (735, 480), energy 50 (Hard); $2C v2 at (287, 480), energy 30; their first run the tick after.

$2A v2 (obj_2a, actions $C1DC; tools/boss5sim.py has variant 1, map 5's $2D):
- 0 ($BFF0): first tick (+$1A 0) frame 1, facing left, +$1A 120 (v1 64), the ENEMY bar; +$1A - 1, at 0 action 1.
- 1 ($C048) left, 2 ($C162) right: first tick +$1A 1, +$3A = x. +$A 0; |x - +$3A| >= $C0C4[2] (144): the other
  action, +$1A 0, nothing else this tick. Else +$1C 0: a stride (+$A -+16, robot_stride5 $BF90: the frame + 1 when the
  facing is the stride's way, else - 1, 1-8 round; sound $20 on frames 1 and 5 ($BDBC 0); v2: +$1C 8), else +$1C - 1.
- v2a_attack ($C0CA): +$1C 4 and $BDBC[frame] 0: it faces RoboCop; walking left a type-8 shot (speed 64) at the
  muzzle $6F92[frame] (dx mirrored), direction 0 or 8, sound $0A; walking right a type-7 lob (speed 24) at
  $BE06[frame] + (-40, -34) (dx mirrored) + this tick's stride, direction 11 when RoboCop is left of it, else 13,
  sound $14. proj_spawn makes nothing outside the view (camera x, y to + 255) or with its 20 slots taken.
$2C v2 (obj_2c; the smoke and the retreat are variant 1's only):
- 0 ($B688): first tick frame 1, facing = variant & 1 (v2: right), gun frame 1, +$1A 48, the ENEMY bar; at 0
  action = variant (2: it walks right first).
- 1 ($B6FC), 2 ($B888): as $2A's walk, range $B76C[2] = 144; the stride FUN_B956 (+$1C 8: every 9 ticks; the frame
  as robot_stride5; FUN_B9BC: sound $20 on frames 1 and 5), then the gun FUN_B772 (also on a stomp stop, +$41).
- The gun ($B772, +$42 0, no smoke): +$46 from 64 down; at 32 the aim (obj_dir16 from (x, y - 80) to RoboCop;
  $BDC6: the facing, the shells' direction, the gun frame); at 32, 28 and 24 a type-5 shell (speed 22) at the gun's
  place $BE06[frame] + the muzzle $BE26[gun frame] (dx mirrored) + this tick's stride, sound $28; none while v2
  walks left (action 1).

usage: boss6sim.py <walk dir (trace.txt, sound.txt)> [--maincpu maincpu.bin] [-v]
Prints one verdict line per check; exits 1 when a check fails.
"""
from __future__ import annotations

import struct
from collections import Counter
import sys
from pathlib import Path

# the program's tables (V: checked against maincpu.bin by --maincpu)
GUN_AT = [(35, -74), (35, -77), (35, -80), (35, -80), (35, -74), (35, -77), (35, -80), (35, -80)]   # $BE06
STOMP = [1, 0, 1, 1, 1, 0, 1, 1, 1]                                                                  # $BDBC
TURN_2A = [0, 224, 144]                                                                              # $C0C4
TURN_2C = [0, 208, 144]                                                                              # $B76C
SHOT8 = [(58, -52), (58, -55), (58, -58), (58, -58), (58, -52), (58, -55), (58, -58), (58, -58)]    # $6F92 ($2A)
MUZZLE = [(18, 5), (9, 22), (-6, 38)]                                                                # $BE26
AIM = [(0, 1, 1), (0, 1, 1), (0, 2, 2), (0, 3, 3), (0, 3, 3), (1, 5, 3), (1, 6, 2), (1, 7, 1),
       (1, 7, 1), (1, 7, 1), (1, 7, 1), (1, 7, 1), (1, 7, 1), (0, 1, 1), (0, 1, 1), (0, 1, 1)]       # $BDC6
THR = (50, 171, 383, 1287)      # $7EC2
QUAD = (0, 12, 4, 8)            # $7ECC by (left, above)
LOB = (-40, -34)
DEATH = [2, 2, 2, 2, 4, 2, 4, 2, 4, 2, 2, 2, 2, 4, 2, 2, 4, 2, 4, 2, 2, 4, 2, 4, 2, 2, 2, 2, 6, 2, 2, 4]  # $50BC
PROJ_N = 20
SPAWN = {0x2A: (735, 480, 2, 50), 0x2C: (287, 480, 2, 30)}          # boss6_spawn, Hard


def check_tables(prog: bytes) -> list[str]:
    W = lambda a: struct.unpack_from(">h", prog, a)[0]
    L = lambda a: struct.unpack_from(">I", prog, a)[0]
    B = lambda a: struct.unpack_from(">b", prog, a)[0]
    bad = []
    if [(W(0xBE06 + 4 * f), W(0xBE08 + 4 * f)) for f in range(8)] != GUN_AT:
        bad.append("$BE06")
    if list(prog[0xBDBC:0xBDBC + 9]) != STOMP:
        bad.append("$BDBC")
    if [W(0xC0C4 + 2 * i) for i in range(3)] != TURN_2A:
        bad.append("$C0C4")
    if [W(0xB76C + 2 * i) for i in range(3)] != TURN_2C:
        bad.append("$B76C")
    if [(W(0xBE26 + 4 * i), W(0xBE28 + 4 * i)) for i in range(3)] != MUZZLE:
        bad.append("$BE26")
    if [tuple(prog[0xBDC6 + 4 * i:0xBDC6 + 4 * i + 3]) for i in range(16)] != AIM:
        bad.append("$BDC6")
    rec = L(L(0x6BB6 + 4 * 7) + 4 * (0x2A - 1))
    if [(B(rec + 4 * f), B(rec + 4 * f + 1)) for f in range(8)] != SHOT8:
        bad.append("obj_muzzle $2A")
    for t in (0x2A, 0x2C):
        d = L(0x4FB8 + 4 * t)
        if [prog[d + 2 * i + 1] for i in range(32)] != DEATH or prog[d + 64] != 0xFF:
            bad.append(f"death script ${t:02X}")
    return bad


def dir16(ox: int, oy: int, tx: int, ty: int) -> int:
    """obj_dir16 $7E2A: the direction (0 right, 4 down, 8 left, 12 up) from (ox, oy) to (tx, ty)."""
    dx, dy, c = tx - ox, ty - oy, 0
    if dx < 0:
        c |= 2
        dx = -dx
    if dy < 0:
        c |= 1
        dy = -dy
    if dx == 0:
        return 12 if c & 1 else 4
    ratio = min(0xFFFF, (dy << 8) // dx)
    k = 0
    for t in THR:
        if ratio > t:
            k += 1
        else:
            break
    if ((c >> 1) ^ c) & 1:
        k = 4 - k
    return (QUAD[c] + k) & 15


class Robot:
    """$2A (kind 0x2A) or $2C (kind 0x2C), variant 2."""

    def __init__(self, kind: int, x: int, y: int, variant: int, hp: int):
        self.kind, self.x, self.y, self.variant, self.hp = kind, x, y, variant, hp
        self.f = self.face = self.act = self.tk = self.str = 0
        self.x0, self.vx, self.gc, self.gf, self.sdir = x, 0, 0, 1, 0
        self.dying, self.dstep, self.dwait, self.gone = False, 0, 0, False

    def view(self, sx, sy, cam):
        return 0 <= sx - cam[0] < 256 and 0 <= sy - cam[1] < 256

    def tick(self, rx: int, ry: int, cam: tuple[int, int], busy: int = 0):
        ev = []
        if self.dying:
            return self.death_tick()
        if self.act == 0:
            if self.tk == 0:
                self.f, self.x0 = 1, self.x
                if self.kind == 0x2A:
                    self.face, self.tk = 1, 120
                else:
                    self.face, self.gf, self.tk = self.variant & 1, 1, 48
                ev.append(("bar", 0))
            self.tk -= 1
            if self.tk == 0:
                self.act = 1 if self.kind == 0x2A else self.variant
            return ev
        if self.tk == 0:
            self.tk, self.x0 = 1, self.x
        self.vx = 0
        turn = (TURN_2A if self.kind == 0x2A else TURN_2C)[self.variant]
        if abs(self.x - self.x0) >= turn:
            self.act, self.vx, self.tk = 3 - self.act, 0, 0
            return ev
        if self.str == 0:
            self.vx = -16 if self.act == 1 else 16
            self.str = 8 if (self.variant == 2 or self.kind == 0x2C) else 4
            if self.face == (1 if self.vx < 0 else 0):
                self.f = self.f + 1 if self.f < 8 else 1
            else:
                self.f = self.f - 1 if self.f > 1 else 8
            if STOMP[self.f] == 0:
                ev.append(("snd", 0x20))
        else:
            self.str -= 1
        if self.kind == 0x2A:
            self.attack_2a(rx, cam, busy, ev)
        else:
            self.gun_2c(rx, ry, cam, busy, ev)
        self.x += self.vx
        return ev

    def attack_2a(self, rx, cam, busy, ev):
        if self.str == 4 and STOMP[self.f] == 0:
            self.face = 1 if rx < self.x else 0
            if self.act == 1:
                dx, dy = SHOT8[self.f - 1]
                sx, sy, d = self.x + (-dx if self.face else dx), self.y + dy, (8 if self.face else 0)
                kind, snd = "shot", 0x0A
            else:
                gx, gy = GUN_AT[self.f - 1]
                dx = gx + LOB[0]
                sx, sy = self.x + (-dx if self.face else dx) + self.vx, self.y + gy + LOB[1]
                d, kind, snd = (0xB if rx < self.x else 0xD), "lob", 0x14
            if self.view(sx, sy, cam) and busy < PROJ_N:
                ev.append((kind, (sx, sy, d)))
                ev.append(("snd", snd))

    def gun_2c(self, rx, ry, cam, busy, ev):
        if self.gc == 0:
            self.gc = 64
        self.gc -= 1
        if self.gc == 32:
            d = dir16(self.x, self.y - 80, rx, ry)
            self.face, self.sdir, self.gf = AIM[d]
        if self.gc in (32, 28, 24) and not (self.variant == 2 and self.act == 1):
            gx, gy = GUN_AT[self.f - 1]
            mx, my = MUZZLE[self.gf - 1]
            dx = gx + mx
            sx, sy = self.x + (-dx if self.face else dx) + self.vx, self.y + gy + my
            if self.view(sx, sy, cam) and busy < PROJ_N:
                ev.append(("shell", (sx, sy, self.sdir)))
                ev.append(("snd", 0x28))

    def hit(self, loss: int):
        self.hp = max(0, self.hp - loss)
        if self.hp == 0:
            self.dying, self.dwait, self.dstep = True, 0, 0

    def death_tick(self):
        ev = []
        if self.dwait:
            self.dwait -= 1
            return ev
        if self.dstep >= len(DEATH):
            self.gone = True
            return ev
        ev.append(("boom", self.dstep))
        self.dwait = DEATH[self.dstep]
        self.dstep += 1
        return ev


def load_trace(path: Path):
    """Per tick: RoboCop (x, y), the camera, projectiles of types 5/7/8 (slot, type, start x, y, dir, speed), the
    projectiles' count, and the robots' records {kind: dict}."""
    out = {}
    for line in path.read_text().splitlines(True):
        if not line.startswith("T "):
            continue
        parts = line.rstrip("\n").split(" | ")
        t = int(parts[0].split()[1])
        get = lambda k: next((p for p in parts if p.startswith(k)), k)
        cam = get("cam ").split()
        r = get("R ").split()
        proj = []
        for rec in get("P ")[2:].split(";"):
            f = rec.split()
            if len(f) >= 12 and f[1] in ("5", "7", "8"):
                proj.append((int(f[0]), int(f[1]), int(f[10]), int(f[11]), int(f[5]), int(f[6])))
        g = get("G ").split()
        objs = {}
        for rec in get("O ")[2:].split(";"):
            f = rec.split()
            if len(f) >= 22 and f[1] in ("2a", "2c"):
                objs[int(f[1], 16)] = dict(x=int(f[3]), act=int(f[5], 16), tk=int(f[6], 16), f=int(f[7]),
                                           hp=int(f[9]), face=int(f[10]), dying=int(f[11]), vx=int(float(f[20])))
        out[t] = ((int(r[1]), int(r[2])), (int(cam[1]), int(cam[2])), proj, int(g[g.index("np") + 1]), objs)
    return out


def load_sound(path: Path):
    out = []
    for line in path.read_text().splitlines(True):
        if line.startswith("#"):
            continue
        f = line.split()
        if len(f) >= 4 and f[2] != "-1":
            out.append((int(f[2]), int(f[3], 16)))
    return out


def run(walk: Path, verbose: bool = False):
    tr, snd = load_trace(walk / "trace.txt"), load_sound(walk / "sound.txt")
    ticks = sorted(t for t in tr if tr[t][4])
    t0 = ticks[0]
    bots = {}
    for k, s in tr[t0][4].items():
        x, y, v, hp = SPAWN[k]
        assert (s["x"], s["hp"]) == (x, hp), (k, s)
        bots[k] = Robot(k, x, y, v, hp)
    res = {k: [0, 0, []] for k in bots}
    model_ev = []
    seen = {(p[0], p[2], p[3]) for p in tr[t0][2]}
    arc = []
    for t in ticks[1:]:
        (rx, ry), cam, proj, busy, objs = tr[t - 1][0], tr[t][1], tr[t][2], tr[t - 1][3], tr[t][4]
        for k, b in bots.items():
            s = objs.get(k)
            if s is None:
                continue
            if s["hp"] < b.hp and not b.dying:
                b.hit(b.hp - s["hp"])
            ev = b.tick(rx, ry, cam, busy)
            model_ev += [(t, k, e, v) for e, v in ev]
            if b.dying:
                continue
            mine = dict(x=b.x, act=b.act, tk=b.tk, f=b.f, face=b.face, vx=b.vx, hp=b.hp)
            diff = {q: (v, s[q]) for q, v in mine.items() if s[q] != v}
            res[k][1] += 1
            if diff:
                res[k][2].append((t, diff))
            else:
                res[k][0] += 1
        for p in proj:
            if (p[0], p[2], p[3]) not in seen:
                arc.append((t, {5: "shell", 7: "lob", 8: "shot"}[p[1]], (p[2], p[3], p[4]), p[5]))
        seen = {(p[0], p[2], p[3]) for p in proj}
    mp = [(t, e, v) for t, _, e, v in model_ev if e in ("shot", "lob", "shell")]
    ap = [(t, e, v) for t, e, v, _ in arc]
    out = {"state": res, "proj": (sum(1 for e in mp if e in ap), len(mp), len(ap),
                                  [e for e in mp if e not in ap][:3], [e for e in ap if e not in mp][:3],
                                  sorted({(e, sp) for _, e, _, sp in arc}))}
    for n in (0x20, 0x0A, 0x14, 0x28):
        ms = sorted(t for t, _, e, v in model_ev if e == "snd" and v == n)
        a = sorted(t for t, c in snd if c == n and t0 < t <= ticks[-1])
        out[f"snd{n:02X}"] = (sum((Counter(ms) & Counter(a)).values()), len(ms), len(a))
    energy = {k: (SPAWN[k][3], b.hp) for k, b in bots.items()}
    first = {k: next((t for t in ticks if tr[t][4].get(k, {}).get("hp", SPAWN[k][3]) < SPAWN[k][3]), None)
             for k in bots}
    out["energy"] = (energy, first, ticks[0], ticks[-1])
    xr = {k: (min(tr[t][4][k]["x"] for t in ticks if k in tr[t][4]), max(tr[t][4][k]["x"] for t in ticks if k in tr[t][4]))
          for k in bots}
    out["xr"] = xr
    if verbose:
        for k in bots:
            for t, d in res[k][2][:10]:
                print(f"  ${k:02X} state", t, d)
    return out


def main(argv: list[str]) -> int:
    argv = list(argv)
    verbose = "-v" in argv
    if verbose:
        argv.remove("-v")
    prog = None
    if "--maincpu" in argv:
        i = argv.index("--maincpu")
        prog = Path(argv[i + 1]).read_bytes()
        del argv[i:i + 2]
    if len(argv) != 1:
        print(__doc__.strip().splitlines()[-2].strip(), file=sys.stderr)
        return 2
    ok = True
    if prog is not None:
        bad = check_tables(prog)
        print("tables against maincpu.bin:", "exact" if not bad else "DIFFER " + ", ".join(bad))
        ok &= not bad
    r = run(Path(argv[0]), verbose)
    for k, (good, n, bad) in r["state"].items():
        print(f"${k:02X}'s state (x, action, +$1A, frame, facing, +$A, energy): {good} of {n} ticks"
              + ("" if good == n else f"; first differences {bad[:3]}"))
        ok &= good == n
    hit, nm, na, mo, ao, kinds = r["proj"]
    print(f"shots, lobs and shells (tick, place, direction): {hit} of {nm} model, {na} MAME; kinds and speeds {kinds}"
          + ("" if hit == nm == na else f"; model only {mo}, MAME only {ao}"))
    ok &= hit == nm == na
    for n in (0x20, 0x0A, 0x14, 0x28):
        h, a, b = r[f"snd{n:02X}"]
        line = f"sound ${n:02X}: {h} of {a} model sounds (by tick) in MAME's {b}"
        if n == 0x20:
            ok &= h == a == b
        else:
            line += " (proj_spawn's: MAME's include other objects' shots)"
            ok &= h == a
        print(line)
    (en, first, ta, tb), xr = r["energy"], r["xr"]
    print("energy (start, end):", {f"${k:02X}": v for k, v in en.items()}, "first loss:",
          {f"${k:02X}": v for k, v in first.items()}, f"ticks {ta}-{tb}; x ranges",
          {f"${k:02X}": v for k, v in xr.items()})
    print("verdict:", "exact" if ok else "DIFFERS")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
