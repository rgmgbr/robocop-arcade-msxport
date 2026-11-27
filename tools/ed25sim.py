#!/usr/bin/env python3
"""A tick model of map 7's ED-209 with a missile pod ($25) and its homing missile ($26), ported from the 68000 program
(REA, Ghidra on maincpu.bin; docs/dossiers/F12_map7.md 4), matched against MAME's logs of the set piece
(build/dossier/F12_map7/run4 and run6: log.txt every 2 frames, sound.txt).

$25 (obj_25 $BA9C, actions $BE94):
- 0 ($BABA): first tick +$12 1, +$14 1 (facing left), the gun (+$38 1) at (x + 35, y - 74), +$27 3, +$1A 48, the ENEMY
  bar; +$1A - 1 each tick, at 0 action 1.
- 1 ($BB22) and 2 ($BE32): their first tick +$1A 1 and +$3A = x (where the walk began). Each tick +$A 0; while no stomp
  stop (+$41 0): 208 px from +$3A (|dx| > 207) the other action, +$1A 0 and nothing else this tick; else when +$1C is 0
  a stride (+$A -16 or +16 for this tick, robot_stride5 $BF90: +$1C 4, the frame + 1 when the facing is the walk's
  way, else - 1, 1-8 round; FUN_B9BC: sound $20 on frames 1 and 5), else +$1C - 1. Then v25_attack.
- v25_attack ($BB84): the gun (+$42 0): +$46 from 48 down; at 32 the aim (obj_dir16 from (x, y - 80); $BDC6: the
  facing, the shells' direction, the gun frame) and a shell, at 28 and 24 a shell (proj_spawn type 5, speed 22, at the
  gun's place $BE06[frame] + the muzzle $BE26[gun frame], dx mirrored, + this tick's stride; sound $28: proj_spawn's).
  The stomp: +$41 0, +$1C 4 (a stride this tick) and $BDBC[frame] 0 (frames 1, 5): +$41 24; else +$41 - 1, and at 3:
  RoboCop 144 px or more away (or variant 2): +$40 1-3 round and a $26 (obj_new) at the gun's place + the tube
  $BDB0[+$40] (dx mirrored); nearer, a lob (proj_spawn type 7, speed 24, direction $B when he is left of it, else $D,
  at the gun's place + (-40, -34); sound $14).
- Its death (obj_step6 $4DAA, death_scripts $4FB8 + 4 x $25 -> $50BC): from the action the kill left, each pair
  (F2, t) an explosion and t + 1 ticks; FF the end.

$26 (obj_26 $C24C): first tick +$3E 12 (up), +$1A 1, the launch spot (+$3A, +$3C), sound $21; then when +$1A is 0
(+$1A 4: every 5 ticks) one sixteenth towards (RoboCop's x, y - 32) by obj_dir16 ($FFB249 4: y - 48; variant 2: the
launch-time spot), its speed 24 x proj_dirs ($70D2) in 16.16 a tick; the frame direction + 1, + 16 when the tick
counter's bit 0 is clear; it dies at 256 ticks (+$24) or on solid ground (ground_probe).

usage: ed25sim.py <run dir (log.txt, sound.txt)> [--maincpu maincpu.bin] [-v]
Prints one verdict line per check; exits 1 when a check fails.
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

# the program's tables (V: read from maincpu.bin by tools/ed25sim.py --maincpu; kept here so the model needs no set)
AIM = [(0, 1, 1), (0, 1, 1), (0, 2, 2), (0, 3, 3), (0, 3, 3), (1, 5, 3), (1, 6, 2), (1, 7, 1),
       (1, 7, 1), (1, 7, 1), (1, 7, 1), (1, 7, 1), (1, 7, 1), (0, 1, 1), (0, 1, 1), (0, 1, 1)]       # $BDC6
GUN_AT = [(35, -74), (35, -77), (35, -80), (35, -80), (35, -74), (35, -77), (35, -80), (35, -80)]   # $BE06
MUZZLE = [(18, 5), (9, 22), (-6, 38)]                                                                # $BE26
TUBES = [(-36, -14), (-46, -14), (-56, -14)]                                                         # $BDB0
STOMP = [1, 0, 1, 1, 1, 0, 1, 1, 1]                                                                  # $BDBC
LOB = (-40, -34)
DIRS = [(12288, 0), (11520, 6144), (8704, 11520), (6144, 15104), (0, 16384), (-4864, 15104), (-8704, 11520),
        (-11520, 6144), (-12288, 0), (-11520, -6144), (-8704, -11520), (-4864, -15104), (0, -16384),
        (4864, -15104), (8704, -11520), (11520, -6144)]                                              # $70D2
DEATH = [2, 2, 2, 2, 4, 2, 4, 2, 4, 2, 2, 2, 2, 4, 2, 2, 4, 2, 4, 2, 2, 4, 2, 4, 2, 2, 2, 2, 6, 2, 2, 4]  # $50BC
HP25 = 60       # (F12b5) spawn_25 $C75E's energy on Normal, 30 on Easy (msx/ed25.asm x_e25_init's A)
THR = (50, 171, 383, 1287)      # $7EC2
QUAD = (0, 12, 4, 8)            # $7ECC by (left, above)
SPEED26 = 24
LIFE26 = 256
FAR = 144


def check_tables(prog: bytes) -> list[str]:
    """The tables above against the program: the names of those that differ."""
    W = lambda a: struct.unpack_from(">h", prog, a)[0]
    bad = []
    if [tuple(prog[0xBDC6 + 4 * i:0xBDC6 + 4 * i + 3]) for i in range(16)] != AIM:
        bad.append("AIM $BDC6")
    for name, at, n, tab in (("GUN_AT $BE06", 0xBE06, 8, GUN_AT), ("MUZZLE $BE26", 0xBE26, 3, MUZZLE),
                             ("TUBES $BDB0", 0xBDB0, 3, TUBES)):
        if [(W(at + 4 * i), W(at + 4 * i + 2)) for i in range(n)] != tab:
            bad.append(name)
    if list(prog[0xBDBC:0xBDC5]) != STOMP:
        bad.append("STOMP $BDBC")
    if [(W(0x70D2 + 12 * i + 2), W(0x70D2 + 12 * i + 6)) for i in range(16)] != DIRS:
        bad.append("DIRS $70D2")
    if list(prog[0x50BD:0x50BD + 64:2]) != DEATH or prog[0x50BC + 64] != 0xFF:
        bad.append("DEATH $50BC")
    if [struct.unpack_from(">H", prog, 0x7EC2 + 2 * i)[0] for i in range(4)] != list(THR):
        bad.append("THR $7EC2")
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


class Missile:
    def __init__(self, x: int, y: int, variant: int, tick: int, rx: int, ry: int):
        self.x, self.y = x << 16, y << 16
        self.vx = self.vy = 0
        self.dir, self.cnt, self.age, self.alive = 12, 0, 0, True
        self.variant, self.born = variant, tick
        self.aim = (rx, ry)
        self.first = True
        self.frame = 0

    def tick(self, rx: int, ry: int, parity: int, crouch: bool = False):
        """One run of obj_26 and the mover: events (sounds)."""
        ev = []
        if self.first:
            self.first = False
            self.cnt = 1
            ev.append(0x21)
            turned = True
        elif self.cnt:
            self.cnt -= 1
            turned = False
        else:
            self.cnt = 4
            tx, ty = (self.aim if self.variant == 2 else (rx, ry - (48 if crouch else 32)))
            d = dir16(self.x >> 16, self.y >> 16, tx, ty)
            if d != self.dir:
                b = (((16 - self.dir) & 15) + d) & 0xFF
                self.dir = (self.dir + (-1 if b & 8 else 1)) & 15
            turned = True
        if turned:
            ux, uy = DIRS[self.dir]
            self.vx, self.vy = ux * SPEED26, uy * SPEED26
        self.frame = self.dir + 1 + (16 if parity == 0 else 0)
        self.x += self.vx
        self.y += self.vy
        self.age += 1
        return ev

    @property
    def pos(self):
        return self.x >> 16, self.y >> 16


class Boss:
    def __init__(self, x: int = 832, y: int = 479, variant: int = 1):
        self.x, self.y, self.variant = x, y, variant
        self.f, self.face, self.act, self.tk, self.str, self.x0 = 1, 0, 0, 0, 0, x
        self.gc, self.gf, self.sdir, self.stop, self.tube, self.lob = 0, 1, 0, 0, 0, 0
        self.vx = 0
        self.dying, self.dstep, self.dwait, self.gone = False, 0, 0, False
        self.hp = HP25

    def tick(self, rx: int, ry: int, cam=None):
        """One run of obj_25 (then the mover): events [(kind, data)]: ("snd", n), ("shell", (x, y, dir)),
        ("lob", (x, y, dir)), ("m26", (x, y))."""
        ev = []
        self.cam = cam
        if self.dying:
            return self.death_tick()
        self.vx = 0
        if self.act == 0:
            if self.tk == 0:
                self.act, self.f, self.face, self.gf, self.tk = 0, 1, 1, 1, 48
            self.tk -= 1
            if self.tk == 0:
                self.act = 1
            return ev
        if self.tk == 0:
            self.tk = 1
            self.x0 = self.x
        if self.stop == 0:
            if abs(self.x - self.x0) > 207:
                self.act = 2 if self.act == 1 else 1
                self.tk = 0
                return ev
            if self.str == 0:
                self.vx = -16 if self.act == 1 else 16
                self.stride(ev)
            else:
                self.str -= 1
        self.attack(rx, ry, ev)
        self.x += self.vx
        return ev

    def stride(self, ev):
        self.str = 4
        if self.face == (1 if self.vx < 0 else 0):
            self.f = self.f + 1 if self.f < 8 else 1
        else:
            self.f = self.f - 1 if self.f > 1 else 8
        if STOMP[self.f] == 0:
            ev.append(("snd", 0x20))

    def in_view(self, x: int, y: int) -> bool:
        """proj_spawn's gate: the muzzle in the view (camera x, y to + 255; V run4: 22 bursts and 30 lobs past
        camera x + 255 made no sound)."""
        return self.cam is None or (0 <= x - self.cam[0] < 256 and 0 <= y - self.cam[1] < 256)

    def gun_place(self):
        gx, gy = GUN_AT[self.f - 1]
        return gx, gy

    def attack(self, rx, ry, ev):
        if self.gc == 0:
            self.gc = 48
        self.gc -= 1
        if self.gc == 32:
            d = dir16(self.x, self.y - 80, rx, ry)
            self.face, self.sdir, self.gf = AIM[d]
        if self.gc in (32, 28, 24):
            gx, gy = self.gun_place()
            mx, my = MUZZLE[self.gf - 1]
            dx = gx + mx
            sx, sy = self.x + (-dx if self.face else dx) + self.vx, self.y + gy + my
            if self.in_view(sx, sy):
                ev.append(("shell", (sx, sy, self.sdir)))
                ev.append(("snd", 0x28))
        if self.stop == 0:
            if self.str == 4 and STOMP[self.f] == 0:
                self.stop = 24
            return
        self.stop -= 1
        if self.stop != 3:
            return
        gx, gy = self.gun_place()
        if self.variant != 2 and abs(rx - self.x) < FAR:
            self.lob = 24
            dx, dy = gx + LOB[0], gy + LOB[1]
            sx, sy = self.x + (-dx if self.face else dx) + self.vx, self.y + dy
            if self.in_view(sx, sy):
                ev.append(("lob", (sx, sy, 0xB if rx < self.x else 0xD)))
                ev.append(("snd", 0x14))
            return
        self.tube = self.tube + 1 if self.tube < 3 else 1
        tx, ty = TUBES[self.tube - 1]
        dx = gx + tx
        ev.append(("m26", (self.x + (-dx if self.face else dx) + self.vx, self.y + gy + ty)))

    def kill(self):
        """Its dying flag set (the kill): the death script from the action it was in (the arcade clears the action
        on a real kill, obj_damage_d7; MAME's forced kill of run6 did not)."""
        self.dying, self.dwait = True, 0

    def hit(self, cost: int):
        """(F12b5) A hit fed in (the port's: tools/ed25port.py): its cost off the energy; at 0 the kill, the action
        cleared (obj_damage_d7), so the death script runs from its first pair in this tick."""
        if self.dying:
            return
        self.hp = max(0, self.hp - cost)
        if self.hp == 0:
            self.act = 0
            self.kill()

    def death_tick(self):
        ev = []
        if self.dwait:
            self.dwait -= 1
            return ev
        if self.act >= len(DEATH):
            self.gone = True
            return ev
        ev.append(("snd", 0x25))
        self.dwait = DEATH[self.act]
        self.act += 1
        return ev


def _num(x: str, hexa: bool) -> int:
    try:
        return int(x, 16 if hexa else 10)
    except ValueError:
        return int(x, 16)


def load_log(path: Path):
    rows = {}
    for ln in path.read_text().splitlines():
        if ln.startswith("#") or "|" not in ln:
            continue
        a, b = ln.split("|", 1)
        f = a.split()
        objs = {}
        for t in b.split():
            k, v = t.split(":", 1)
            objs.setdefault(k, []).append(tuple(_num(x, i == 5) for i, x in enumerate(v.split(","))))
        rows[int(f[0])] = (int(f[3]), int(f[4]), objs, (int(f[1]), int(f[2])))
    return rows


def load_sound(path: Path):
    out = []
    for ln in path.read_text().splitlines():
        p = ln.split()
        if len(p) >= 3 and p[1] == "req":
            out.append((int(p[0]), int(p[2], 16)))
    return out


def run(rundir: Path, verbose: bool = False):
    """The model over a run's log: a dict of checks, each (passed, text)."""
    log = load_log(rundir / "log.txt")
    snd = load_sound(rundir / "sound.txt")
    frames = sorted(log)
    f0 = next(f for f in frames if "25" in log[f][2])
    boss = Boss()
    missiles: list[Missile] = []
    res = {}
    walk_bad, walk_n, model_snd = [], 0, []
    trk_bad, trk_n, trk_max = [], 0, 0
    life = []
    death_bad, death_n = [], 0
    killed_at = None
    tracks = {}         # missile id -> [(frame, model pos, frame no)]
    t = 0
    f = f0
    while f in log:
        rx, ry, objs, cam = log[f]
        o25 = objs.get("25", [None])[0]
        if o25 is not None and o25[3] >= 3 and not boss.dying:
            # the kill (run6's forced one): the death script from this action, its first step this tick
            boss.kill()
            boss.act = o25[3] - 1
            killed_at = f
        ev = boss.tick(rx, ry, cam)
        for kind, data in ev:
            if kind == "snd":
                model_snd.append((f, data))
            elif kind == "m26":
                missiles.append(Missile(data[0], data[1], boss.variant, t, rx, ry))
        parity = None
        for m in missiles:
            if not m.alive:
                continue
            for s in m.tick(rx, ry, 0 if (t - missiles[0].born) % 2 == 0 else 1):
                model_snd.append((f, s))
            tracks.setdefault(id(m), []).append((f, m.pos, m.dir, m.frame))
            if m.age >= LIFE26:
                m.alive = False
                life.append((f, m.age))
        # $25 against the log
        if o25 is not None and not boss.dying:
            walk_n += 1
            got = (o25[0], o25[2], o25[3])
            want = (boss.x, boss.f, boss.act)
            if got != want:
                walk_bad.append((f, want, got))
        if boss.dying and o25 is not None:
            death_n += 1
            if o25[3] != boss.act and not (boss.act >= len(DEATH)):
                death_bad.append((f, boss.act, o25[3]))
        # a logged missile gone (energy 0) ends the model's nearest one (ground or a shot)
        for o in objs.get("26", []):
            if o[4] == 0:
                live = [m for m in missiles if m.alive]
                if live:
                    m = min(live, key=lambda m: abs(o[0] - m.pos[0]) + abs(o[1] - m.pos[1]))
                    if abs(o[0] - m.pos[0]) + abs(o[1] - m.pos[1]) < 16:
                        m.alive = False
                        life.append((f, m.age, o[1]))
        # the missiles against the log: each live model missile to the nearest logged $26 alive (energy 1)
        logged = [o for o in objs.get("26", []) if o[4] > 0]
        for m in missiles:
            if not m.alive or not logged:
                continue
            mx, my = m.pos
            o = min(logged, key=lambda o: abs(o[0] - mx) + abs(o[1] - my))
            d = abs(o[0] - mx) + abs(o[1] - my)
            trk_n += 1
            trk_max = max(trk_max, d)
            if d or o[2] != m.frame:
                trk_bad.append((f, (mx, my, m.frame), o[:3]))
        t += 1
        f += 2
    end = f
    res["walk"] = (not walk_bad, f"$25's x, frame and action: {walk_n - len(walk_bad)} of {walk_n} ticks exact"
                   + (f"; first miss {walk_bad[0]}" if walk_bad else ""))
    # the sounds: the model's $20, $28, $14, $21 requests against sound.txt's, by frame (one offset fitted)
    for code, name in ((0x28, "the gun's $28"), (0x20, "the stomps' $20"), (0x21, "the missiles' $21"),
                       (0x14, "the lobs' $14")):
        lim = killed_at or end
        m = [fr for fr, c in model_snd if c == code and fr < lim]
        a = [fr for fr, c in snd if c == code and f0 <= fr < lim]
        offs = sorted({x - y for x, y in zip(a, m)}) if len(a) == len(m) and m else None
        ok = offs is not None and len(offs) == 1
        res[f"snd{code:02x}"] = (ok if m or a else True,
                                 f"{name}: model {len(m)}, MAME {len(a)}" + (f", MAME - model {offs} frames" if offs else
                                 f"; model {m[:6]} MAME {a[:6]}"))
    res["track"] = (not trk_bad, f"$26's track: {trk_n - len(trk_bad)} of {trk_n} ticks exact (x, y, frame)"
                    + (f"; first miss {trk_bad[0]}, worst |dx|+|dy| {trk_max}" if trk_bad else ""))
    res["life"] = (True, f"$26's ends: {life} (age 256 = its life; else ground or a shot)")
    if killed_at:
        res["death"] = (not death_bad, f"$25's death script from {killed_at}: {death_n - len(death_bad)} of "
                        f"{death_n} ticks with the action exact" + (f"; first miss {death_bad[0]}" if death_bad else ""))
    if verbose:
        for k, v in tracks.items():
            print("track", v[:3], "...", v[-2:])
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
    if len(argv) != 2:
        print(__doc__.strip().splitlines()[-2], file=sys.stderr)
        return 2
    ok = True
    if prog is not None:
        bad = check_tables(prog)
        print(f"tables against maincpu.bin: {'all equal' if not bad else 'DIFFER ' + ', '.join(bad)}")
        ok &= not bad
    for k, (passed, text) in run(Path(argv[1]), verbose).items():
        print(f"{'PASS' if passed else 'FAIL'} {k}: {text}")
        ok &= passed
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
