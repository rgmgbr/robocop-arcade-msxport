#!/usr/bin/env python3
"""Reads tools/mamevan.lua's log of map 2's boss fight (ticks.txt, sound.txt, snaps.txt in a run's
folder) and prints its timeline: the events with their tick (0 = the boss point), the van's path,
its shots, the hits it takes, its passengers, the stage's end, the sounds.

usage: vanlog.py RUNDIR [--van] [--events] [--objs FROM TO] [--sounds] [--robo FROM TO]
  (no option: --events; ticks.txt may be kept as ticks.txt.gz)
Stdlib only. The object fields are the arcade's (docs/ARCADE_ANALYSIS.md): +$02 x (16.16), +$06 y,
+$0A vx, +$0E vy, +$12 frame, +$13 palette, +$14 facing, +$16 dying, +$17 energy, +$18 action,
+$1A ticks, +$1E gun, +$23 kind bits, +$24 age, +$27 hit class, +$28 draw list, +$29 drawn,
+$2B flash, +$2C in the air, and the van's own +$38 wheels, +$39 door, +$3A smoke, +$3B state bits,
+$3C rocking point, +$3E/+$3F timers, +$40 its speed variable (16.16), +$46 unload timer, +$47 count.
"""
import gzip
import struct
import sys
from pathlib import Path


def s32(b, o):
    return struct.unpack_from('>i', b, o)[0]


def u16(b, o):
    return struct.unpack_from('>H', b, o)[0]


class Obj:
    def __init__(self, slot, raw):
        self.slot, self.raw = slot, raw
        self.type, self.var = raw[0], raw[1]
        self.x = s32(raw, 2) / 65536
        self.y = s32(raw, 6) / 65536
        self.vx = s32(raw, 0x0A) / 65536
        self.vy = s32(raw, 0x0E) / 65536
        self.frame, self.pal, self.facing = raw[0x12], raw[0x13], raw[0x14]
        self.dying, self.energy, self.action = raw[0x16], raw[0x17], raw[0x18]
        self.t1a = u16(raw, 0x1A)
        self.gun, self.b23, self.age = raw[0x1E], raw[0x23], u16(raw, 0x24)
        self.hit, self.lst, self.drawn, self.flash, self.air = raw[0x27], raw[0x28], raw[0x29], raw[0x2B], raw[0x2C]

    def short(self):
        return (f'{self.slot}:{self.type:02X}.{self.var} ({self.x:.2f},{self.y:.0f}) v({self.vx:+.3f},{self.vy:+.2f}) '
                f'f{self.frame} p{self.pal} fc{self.facing} d{self.dying} e{self.energy} a{self.action:02X} t{self.t1a} '
                f'g{self.gun} k{self.b23:02X} age{self.age} h{self.hit} l{self.lst} v{self.drawn} fl{self.flash} air{self.air}')


class Tick:
    pass


def read_text(path):
    """A log's text; a gzip copy (<name>.gz) serves when the plain file is not there."""
    path = Path(path)
    if path.exists():
        return path.read_text()
    with gzip.open(str(path) + '.gz', 'rt') as f:
        return f.read()


def parse(path):
    ticks, skips = [], []
    for line in read_text(path).splitlines():
        if line.startswith('X '):
            _, turn, frame, ms = line.split()
            skips.append((int(turn), int(frame), float(ms)))
            continue
        if not line.startswith('T '):
            continue
        f = [p.strip() for p in line.split(' | ')]
        h = f[0].split()
        t = Tick()
        t.tick, t.frame, t.held, t.ms = int(h[1]), int(h[2]), h[3], float(h[4])
        rec = bytes.fromhex(f[1][2:])                      # $FFB234-$FFB27F
        t.rec = rec
        t.flags = rec[2]
        t.rx = s32(rec, 4) / 65536
        t.ry = s32(rec, 8) / 65536
        t.state, t.energy_now = rec[0x0C], rec[0x0E]
        t.aim, t.weapon, t.ammo = rec[0x11], rec[0x13], rec[0x14]
        c = f[2][2:].split()
        t.camx, t.camy, t.lock, t.b540, t.fb9 = int(c[0]), int(c[1]), int(c[2], 16), int(c[3], 16), int(c[4], 16)
        g = bytes.fromhex(f[3][2:])                        # $FFB3C6-$FFB3D1
        t.b3c6, t.b3c7, t.b3ca, t.b3cc, t.b3cd, t.b3ce, t.b3cf, t.b3d0, t.b3d1 = g[0], g[1], g[4], g[6], g[7], g[8], g[9], g[10], g[11]
        b = bytes.fromhex(f[4][2:])                        # $FFB758-$FFB76F
        t.rider = (struct.unpack_from('>I', b, 0)[0], struct.unpack_from('>I', b, 4)[0])
        t.b76c, t.b76d, t.b76e, t.b76f = b[0x14], b[0x15], b[0x16], b[0x17]
        hh = f[5][2:].split()
        t.cells, t.unit, t.shown, t.b235, t.b54f = (int(v) for v in hh)
        m = dict(p.split('=') for p in f[6].split())
        t.score = int(m['SC'])                             # BCD digits read as decimal
        t.time = m['TM']
        t.en = int(m['EN'])
        t.rnd = int(m['RND'], 16)
        t.objs = [Obj(int(p.split(':')[0]), bytes.fromhex(p.split(':')[1])) for p in f[7][2:].split()]
        t.proj = [(int(p.split(':')[0]), bytes.fromhex(p.split(':')[1])) for p in f[8][2:].split()]
        t.shots = [(int(p.split(':')[0]), bytes.fromhex(p.split(':')[1])) for p in f[9][2:].split()] if len(f) > 9 else []
        t.van = next((o for o in t.objs if o.type == 0x0C), None)
        ticks.append(t)
    return ticks, skips


def boss_tick(ticks):
    prev = 0
    for t in ticks:
        if t.b3d1 == 1 and prev == 0:
            return t.tick
        prev = t.b3d1
    return ticks[0].tick


def van_fields(v):
    r = v.raw
    return (f'x {v.x:8.3f} y {v.y:.0f} vx {v.vx:+.4f} e{v.energy} d{v.dying} h{v.hit} l{v.lst} fl{v.flash} age{v.age} '
            f'wh{r[0x38]} dr{r[0x39]} sm{r[0x3A]} st{r[0x3B]:02X} rock{u16(r, 0x3C)} t3e {r[0x3E]} t3f {r[0x3F]} '
            f'v40 {s32(r, 0x40) / 65536:+.4f} t46 {r[0x46]} n47 {r[0x47]} blk{r[0x2D]} k31 {r[0x31]:02X} t36 {r[0x36]}')


def events(ticks, skips, t0):
    out = []
    prev = None
    seen = {}
    for t in ticks:
        rel = t.tick - t0
        ev = []
        if prev is not None:
            for name in ('b3d1', 'b3cd', 'b3cc', 'b235', 'b540', 'lock', 'fb9', 'b76f', 'cells', 'unit', 'score', 'b3ca', 'b54f'):
                a, b = getattr(prev, name), getattr(t, name)
                if a != b and rel >= -2:
                    ev.append(f'{name} {a:x} -> {b:x}' if name in ('lock', 'b540', 'fb9', 'b3ca') else f'{name} {a} -> {b}')
            if prev.en != 56 or t.en != 56:
                if t.en < 56 and rel >= 0:
                    ev.append(f'RoboCop loses {56 - t.en} (state {t.state})')
            if t.van and not prev.van:
                ev.append('VAN spawned: ' + t.van.short())
            if t.van and prev.van:
                a, b = prev.van, t.van
                if a.energy != b.energy:
                    ev.append(f'van energy {a.energy} -> {b.energy}')
                if a.flash != b.flash:
                    ev.append(f'van flash {a.flash} -> {b.flash}')
                if a.hit != b.hit:
                    ev.append(f'van +$27 {a.hit} -> {b.hit}')
                if a.lst != b.lst:
                    ev.append(f'van +$28 {a.lst} -> {b.lst}')
                for off, nm in ((0x39, 'door'), (0x3B, 'state bits'), (0x47, 'passengers out')):
                    if a.raw[off] != b.raw[off]:
                        ev.append(f'van {nm} {a.raw[off]:02X} -> {b.raw[off]:02X}')
                if (a.vx > 0) != (b.vx > 0) and b.vx != 0 and a.vx != 0:
                    ev.append(f'van turns: vx {a.vx:+.3f} -> {b.vx:+.3f} at x {b.x:.2f}')
                if abs(s32(b.raw, 0x40) + s32(a.raw, 0x40) + 0x3000) <= 0x3000 and abs(s32(a.raw, 0x40)) > 0x8000 \
                        and (s32(a.raw, 0x40) > 0) != (s32(b.raw, 0x40) > 0) and b.x < u16(b.raw, 0x3C):
                    ev.append(f'van +$40 negated: {s32(a.raw, 0x40) / 65536:+.3f} -> {s32(b.raw, 0x40) / 65536:+.3f} (b76c {t.b76c})')
            if prev.b76d != t.b76d:
                ev.append(f'gunman/flash $FFB76D {prev.b76d:02X} -> {t.b76d:02X}')
            for o in t.objs:
                if o.type in (0x0C, 0x0A, 0x0B):
                    continue
                key = (o.slot, o.type)
                was = next((p for p in prev.objs if p.slot == o.slot), None)
                if was is None or was.type != o.type:
                    if rel >= -1:
                        ev.append('new object ' + o.short())
                else:
                    if was.dying != o.dying:
                        ev.append(f'object {o.slot}:{o.type:02X}.{o.var} dying {was.dying} -> {o.dying} at ({o.x:.1f},{o.y:.0f})')
                    if was.b23 != o.b23:
                        ev.append(f'object {o.slot}:{o.type:02X}.{o.var} +$23 {was.b23:02X} -> {o.b23:02X} at ({o.x:.1f},{o.y:.0f}) a{o.action:02X} h{o.hit} l{o.lst}')
            for p in prev.objs:
                if p.type in (0x0A, 0x0B):
                    continue
                now = next((o for o in t.objs if o.slot == p.slot), None)
                if (now is None or now.type != p.type) and rel >= 0:
                    ev.append(f'object gone {p.slot}:{p.type:02X}.{p.var} from ({p.x:.1f},{p.y:.0f}) d{p.dying} f{p.frame}')
            pslots = {s for s, _ in prev.proj}
            for s, raw in t.proj:
                if s not in pslots and rel >= 0:
                    ev.append(f'projectile {s}: type {raw[0]} at ({s32(raw, 2) / 65536:.1f},{s32(raw, 6) / 65536:.1f}) '
                              f'v({s32(raw, 0x0A) / 65536:+.4f},{s32(raw, 0x0E) / 65536:+.4f}) dir {raw[0x16]} speed {raw[0x17]}')
        if ev:
            out.append((rel, t, ev))
        prev = t
    return out


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    run = Path(args[0])
    ticks, skips = parse(run / 'ticks.txt')
    t0 = boss_tick(ticks)
    by = {t.tick: t for t in ticks}
    print(f'# {run}: {len(ticks)} ticks, {len(skips)} turns without tasks; boss point at tick {t0} (frame {by[t0].frame}); '
          f'ticks below are counted from it')
    opts = args[1:] or ['--events']
    if '--events' in opts:
        f0 = by[t0].frame
        for rel, t, ev in events(ticks, skips, t0):
            for e in ev:
                print(f'{rel:5d} (frame {t.frame - f0:5d}) {e}')
    if '--van' in opts:
        for t in ticks:
            if t.van:
                print(f'{t.tick - t0:5d} {van_fields(t.van)} | g76c {t.b76c} 76d {t.b76d:02X} 76e {t.b76e:02X} rnd {t.rnd & 1} | robo {t.rx:.1f},{t.ry:.0f} st{t.state} en{t.en} {t.held}')
    if '--objs' in opts:
        i = opts.index('--objs')
        a, b = int(opts[i + 1]), int(opts[i + 2])
        for t in ticks:
            if a <= t.tick - t0 <= b:
                print(f'{t.tick - t0:5d} robo ({t.rx:.1f},{t.ry:.0f}) st{t.state} fl{t.flags:02X} aim{t.aim} en{t.en} {t.held} cam {t.camx},{t.camy}')
                for o in t.objs:
                    if o.type not in (0x0A, 0x0B):
                        print('        ' + o.short())
                for s, raw in t.proj:
                    print(f'        proj {s}: type {raw[0]} ({s32(raw, 2) / 65536:.1f},{s32(raw, 6) / 65536:.1f}) '
                          f'v({s32(raw, 0x0A) / 65536:+.3f},{s32(raw, 0x0E) / 65536:+.3f}) {raw[0x10:0x28].hex()}')
                for s, raw in t.shots:
                    print(f'        shot {s}: {raw.hex()} ({s32(raw, 2) / 65536:.1f},{s32(raw, 6) / 65536:.1f})')
    if '--robo' in opts:
        i = opts.index('--robo')
        a, b = int(opts[i + 1]), int(opts[i + 2])
        for t in ticks:
            if a <= t.tick - t0 <= b:
                print(f'{t.tick - t0:5d} f{t.frame} robo ({t.rx:.2f},{t.ry:.2f}) st{t.state} fl{t.flags:02X} aim{t.aim} en{t.en} '
                      f'b3c6 {t.b3c6:02X} b3c7 {t.b3c7:02X} b3ca {t.b3ca:02X} lock {t.lock:x} {t.held} rec {t.rec.hex()}')
    if '--sounds' in opts:
        f0 = by[t0].frame
        names = {}
        for line in (run / 'sound.txt').read_text().splitlines():
            if line.startswith('#'):
                continue
            p = line.split()
            tk, fr, kind, val = int(p[0]), int(p[1]), p[2], p[3]
            if tk - t0 < -2:
                continue
            if kind == 'req':
                print(f'{tk - t0 + 1:5d} (frame {fr - f0:5d}) req ${val.upper()} pc ${p[5].upper()}')
            elif kind == 'rd':
                print(f'{tk - t0 + 1:5d} (frame {fr - f0:5d})     sound CPU reads ${val.upper()}')


if __name__ == '__main__':
    main()
