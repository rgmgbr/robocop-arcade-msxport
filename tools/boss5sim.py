#!/usr/bin/env python3
"""A tick model of map 5's boss $2D (the arcade's obj_2a $BFD2, variant 1), ported from the 68000 program (REA, Ghidra on
maincpu.bin; docs/dossiers/F10_map5.md 5) and matched against MAME's walk1 (build/dossier/F10_map5/walk1: trace.txt and
raw.txt every tick, sound.txt). msx/boss5.asm is the same logic in Z80.

$2D (actions $C1DC; +$16 dying stops them):
- 0 v2a_act0 ($BFF0): on its first tick (+$1A 0) +$12 1, +$14 1 (facing left), +$29 1, +$3A x, +$47 6, +$27 3,
  +$1A 120 (variant 1: 64), the ENEMY bar (hud_enemy_init); then +$1A - 1, at 0 action 1.
- 1 v2a_act1 ($C048) walks left, 2 v2a_act2 ($C162) right: on their first tick +$1A 1 and +$3A = x. Each tick +$A 0;
  while +$41 is 0 (never set for $2D: V walk1, the byte never changes): |x - +$3A| >= $C0C4[variant] (224) the other
  action, +$1A 0 and nothing else this tick; else when +$1C is 0 a stride (+$A -16 or +16 for this tick, then
  robot_stride5 $BF90: +$1C 4, the frame + 1 when +$14 is the stride's sign, else - 1, 1-8 round; FUN_B9BC: sound $20
  when $BDBC[frame] is 0, frames 1 and 5; variant 2: +$1C 8), else +$1C - 1. Then v2a_attack.
- v2a_attack ($C0CA): when +$1C is 4 and $BDBC[frame] is 0: +$14 = RoboCop's x ($FFB238) < x (he faces RoboCop);
  - action 1: obj_muzzle $6B4A (+$1E 8: the record $6F92[frame - 1]: (58, -52..-58), speed 64, direction 0, dx and
    direction mirrored when facing left) and proj_spawn $6FB2: a type-8 shot (sound $0A, proj_sounds);
  - action 2: proj_spawn of a type-7 lob ($718: speed 24) at x + this tick's +$A + ($BE06[frame - 1].x - 40, mirrored
    when facing left), y + $BE06[frame - 1].y - 34, direction 11 when RoboCop is left of it, else 13 (sound $14).
  proj_spawn makes nothing when the place is out of the view (camera x to x + 255, y to y + 255) or when its table's
  20 slots are all taken (V walk1 tick 975: 20 projectiles at 974, a lob not made; the port's cap is EB_N).
- The mover then adds +$A to x. Hits lower +$17; at 0 +$16 is set and obj_step6 runs the death script ($4FB8 + 4 x $2D
  -> $50BC, ED-209's: 32 pairs, each an explosion and t + 1 ticks).

usage: boss5sim.py <walk dir (trace.txt, raw.txt, sound.txt)> [--maincpu maincpu.bin] [-v]
Prints one verdict line per check; exits 1 when a check fails.
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

# the program's tables (V: read from maincpu.bin by --maincpu; kept here so the model needs no set)
GUN_AT = [(35, -74), (35, -77), (35, -80), (35, -80), (35, -74), (35, -77), (35, -80), (35, -80)]   # $BE06
STOMP = [1, 0, 1, 1, 1, 0, 1, 1, 1]                                                                  # $BDBC
TURN = [0, 224, 144]                                                                                 # $C0C4
SHOT8 = [(58, -52), (58, -55), (58, -58), (58, -58), (58, -52), (58, -55), (58, -58), (58, -58)]    # $6F92
SHOT8_SPEED, LOB_SPEED = 64, 24
LOB = (-40, -34)
DEATH = [2, 2, 2, 2, 4, 2, 4, 2, 4, 2, 2, 2, 2, 4, 2, 2, 4, 2, 4, 2, 2, 4, 2, 4, 2, 2, 2, 2, 6, 2, 2, 4]  # $50BC
ACT0 = {1: 64, 2: 120}
TYPE = 0x2D
PROJ_N = 20             # the arcade's projectile slots


def check_tables(prog: bytes) -> list[str]:
    W = lambda a: struct.unpack_from(">h", prog, a)[0]
    L = lambda a: struct.unpack_from(">I", prog, a)[0]
    B = lambda a: struct.unpack_from(">b", prog, a)[0]
    bad = []
    if [(W(0xBE06 + 4 * f), W(0xBE08 + 4 * f)) for f in range(8)] != GUN_AT:
        bad.append("$BE06")
    if list(prog[0xBDBC:0xBDBC + 9]) != STOMP:
        bad.append("$BDBC")
    if [W(0xC0C4 + 2 * i) for i in range(3)] != TURN:
        bad.append("$C0C4")
    rec = L(L(0x6BB6 + 4 * 7) + 4 * (TYPE - 1))
    if [(B(rec + 4 * f), B(rec + 4 * f + 1)) for f in range(8)] != SHOT8 or \
            {(prog[rec + 4 * f + 2], prog[rec + 4 * f + 3]) for f in range(8)} != {(SHOT8_SPEED, 0)}:
        bad.append("obj_muzzle $2D")
    d = L(0x4FB8 + 4 * TYPE)
    if [prog[d + 2 * i + 1] for i in range(32)] != DEATH or prog[d + 64] != 0xFF:
        bad.append("death script")
    return bad


class Boss:
    def __init__(self, x: int = 1856, y: int = 479, variant: int = 1, hp: int = 40):
        self.x, self.y, self.variant, self.hp = x, y, variant, hp
        self.f = self.face = self.act = self.tk = self.str = 0
        self.x0, self.vx = x, 0
        self.dying, self.dstep, self.dwait, self.gone = False, 0, 0, False

    def tick(self, rx: int, cam: tuple[int, int], busy: int = 0):
        """One run of obj_2a, then the mover: events [(kind, data)]: ("snd", n), ("shot", (x, y, dir)),
        ("lob", (x, y, dir)), ("bar", 0)."""
        ev = []
        if self.dying:
            return self.death_tick()
        if self.act == 0:
            if self.tk == 0:
                self.f, self.face, self.x0, self.tk = 1, 1, self.x, ACT0[self.variant]
                ev.append(("bar", 0))
            self.tk -= 1
            if self.tk == 0:
                self.act = 1
            return ev
        if self.tk == 0:
            self.tk, self.x0 = 1, self.x
        self.vx = 0
        if abs(self.x - self.x0) >= TURN[self.variant]:
            self.act, self.vx, self.tk = 3 - self.act, 0, 0
            return ev
        if self.str == 0:
            self.vx = -16 if self.act == 1 else 16
            self.str = 4
            if self.face == (1 if self.vx < 0 else 0):
                self.f = self.f + 1 if self.f < 8 else 1
            else:
                self.f = self.f - 1 if self.f > 1 else 8
            if STOMP[self.f] == 0:
                ev.append(("snd", 0x20))
            if self.variant == 2:
                self.str = 8
        else:
            self.str -= 1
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
            if 0 <= sx - cam[0] < 256 and 0 <= sy - cam[1] < 256 and busy < PROJ_N:
                ev.append((kind, (sx, sy, d)))
                ev.append(("snd", snd))
        self.x += self.vx
        return ev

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
    """Per tick: RoboCop's x, the camera, and the type-7/8 projectiles as (slot, type, start x, start y, dir, speed)."""
    out = {}
    for line in path.read_text().splitlines(True):
        if not line.startswith("T "):
            continue
        parts = line.rstrip("\n").split(" | ")
        t = int(parts[0].split()[1])
        d = {p[:1]: p[2:] for p in parts[1:] if p[:1] in "RPc" and (p[1:2] == " " or p == p[:1])}
        cam = next(p for p in parts if p.startswith("cam ")).split()
        rx = int(d["R"].split()[0])
        proj = []
        for rec in d.get("P", "").split(";"):
            f = rec.split()
            if len(f) >= 12 and f[1] in ("7", "8"):
                proj.append((int(f[0]), int(f[1]), int(f[10]), int(f[11]), int(f[5]), int(f[6])))
        g = next(p for p in parts if p.startswith("G ")).split()
        out[t] = (rx, (int(cam[1]), int(cam[2])), proj, int(g[g.index("np") + 1]))
    return out


def load_raw(path: Path):
    """Per tick: $2D's record (72 bytes) or None."""
    out = {}
    for line in path.read_text().splitlines(True):
        if not line.startswith("T "):
            continue
        parts = line.rstrip("\n").split(" | ")
        t = int(parts[0].split()[1])
        o = next((p for p in parts if p.startswith("O")), "O ")
        for rec in o[2:].split():
            b = bytes.fromhex(rec.split(":")[1])
            if b[0] == TYPE:
                out[t] = b
    return out


def load_sound(path: Path):
    out = []
    for line in path.read_text().splitlines(True):
        if line.startswith("#"):
            continue
        f = line.split()
        if len(f) >= 4:
            out.append((int(f[2]), int(f[3], 16)))
    return out


def state(b: bytes):
    W = lambda o: struct.unpack_from(">h", b, o)[0]
    return dict(x=W(2), act=b[0x18], tk=W(0x1A), f=b[0x12], face=b[0x14], str=W(0x1C), vx=W(0xA), hp=b[0x17],
                dying=b[0x16])


def run(walk: Path, verbose: bool = False):
    tr, raw = load_trace(walk / "trace.txt"), load_raw(walk / "raw.txt")
    snd = load_sound(walk / "sound.txt")
    ticks = sorted(raw)
    t0 = ticks[0]
    s0 = state(raw[t0])
    boss = Boss(s0["x"], struct.unpack_from(">h", raw[t0], 6)[0], raw[t0][1], s0["hp"])
    res, bad_state, n_state, model_ev = {}, [], 0, []
    seen = {(p[0], p[2], p[3]) for p in tr[t0][2]}
    arc_proj = []
    death_at = None
    for t in ticks[1:]:
        rx, cam, proj, busy = tr[t - 1][0], tr[t][1], tr[t][2], tr[t - 1][3]
        s = state(raw[t])
        if s["hp"] < boss.hp and not boss.dying:
            boss.hit(boss.hp - s["hp"])
            if boss.dying:
                death_at = t
        ev = boss.tick(rx, cam, busy)
        model_ev += [(t, k, v) for k, v in ev]
        for p in proj:
            key = (p[0], p[2], p[3])
            if key not in seen:
                arc_proj.append((t, "shot" if p[1] == 8 else "lob", (p[2], p[3], p[4]), p[5]))
        seen = {(p[0], p[2], p[3]) for p in proj}
        if boss.dying:
            continue
        n_state += 1
        mine = dict(x=boss.x, act=boss.act, tk=boss.tk, f=boss.f, face=boss.face, str=boss.str, vx=boss.vx)
        diff = {k: (v, s[k]) for k, v in mine.items() if s[k] != v}
        if diff:
            bad_state.append((t, diff))
    res["state"] = (n_state - len(bad_state), n_state, bad_state[:5])
    mp = [(t, k, v) for t, k, v in model_ev if k in ("shot", "lob")]
    ap = [(t, k, v) for t, k, v, _ in arc_proj]
    res["proj"] = (sum(1 for e in mp if e in ap), len(mp), len(ap), [e for e in mp if e not in ap][:3],
                   [e for e in ap if e not in mp][:3], sorted({(k, sp) for _, k, _, sp in arc_proj}))
    for n in (0x20, 0x0A, 0x14):
        ms = sorted(t for t, k, v in model_ev if k == "snd" and v == n)
        arc = sorted(t for t, c in snd if c == n and ticks[0] < t <= ticks[-1])
        res[f"snd{n:02X}"] = (len(set(ms) & set(arc)), len(ms), len(arc))
    booms = [t for t, k, _ in model_ev if k == "boom"]
    arc25 = sorted(t for t, c in snd if c == 0x25 and death_at is not None and t >= death_at)
    res["death"] = (death_at, len(set(booms) & set(arc25)), len(booms), len(arc25), ticks[-1], boss.gone,
                   booms[-1] if booms else None)
    if verbose:
        for t, d in bad_state[:20]:
            print("  state", t, d)
    return res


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
    good, n, first = r["state"]
    print(f"$2D's state (x, action, +$1A, frame, facing, +$1C, +$A) while alive: {good} of {n} ticks"
          + ("" if good == n else f"; first differences {first}"))
    ok &= good == n
    hit, nm, na, mo, ao, kinds = r["proj"]
    print(f"shots and lobs (tick, place, direction): {hit} of {nm} model, {na} MAME; speeds {kinds}"
          + ("" if hit == nm == na else f"; model only {mo}, MAME only {ao}"))
    ok &= hit == nm == na
    for n in (0x20, 0x0A, 0x14):
        h, a, b = r[f"snd{n:02X}"]
        line = f"sound ${n:02X}: {h} of {a} model ticks in MAME's {b}"
        if n == 0x20:
            ok &= h == a == b
        else:
            line += " (proj_spawn's: MAME's include other objects' shots)"
            ok &= h == a
        print(line)
    da, hb, nb, na, last, gone, res_last = r["death"]
    print(f"death: energy 0 at tick {da}; explosions (sound $25) {hb} of {nb} model ticks in MAME's {na} (other deaths too); "
          f"the last at {res_last}; its record last at tick {last}, the script {'ended' if gone else 'running'}")
    ok &= da is not None and hb == nb == len(DEATH)
    print("verdict:", "exact" if ok else "DIFFERS")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
