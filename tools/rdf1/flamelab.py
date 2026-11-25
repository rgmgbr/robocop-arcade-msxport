#!/usr/bin/env python3
"""RDF1: map 5's flame drawer candidates, timed on the Expert by command shape (build/archive/m2/f10/rdf1.md).

  flamelab.py gen OUT                  the candidates' per-tick lists (OUT/scen.json), the distinct command shapes
                                       (OUT/shapes.txt), the timing routine and its table (OUT/cmdlab.asm, .bin,
                                       assembled at A000h) and OUT/lab_run.tcl (the breakpoints' addresses)
  flamelab.py an OUT                   each shape's VDP time from OUT/lt.txt (RD1's lab A method: a command issued
                                       when S#2's CE is 0; mark/issued/done logged), each scenario's VDP time and
                                       commands a tick (OUT/an.txt)
  flamelab.py sim OUT FP TK T0 T1      each scenario's lists fed at a run's feed calls (FP: tools/rd1/rd1.tcl's
                                       TAG_fp.txt, TK: the gate's TAG_ticks.txt), one list a tick, the rest drained
                                       at the tick's end (OUT/sim.txt)

The flame (type 6): its pictures' boxes from build/conv/m27/bpj6.npz (recs: w, h, dx, dy; sets by direction), the
frame by age as f10e2.md 1 (0 for ages 0-4, then min(5, (age - 3) // 2)), the velocities as f10e2.tcl's FQ_V
(8.8 px a tick). A life: ticks 0-15 drawn, removed at tick 16.

The candidates (rdf1.md 1):
  A  clean windows (the robots' drawer, msx/rbjob.inc): a window per flame (96 x 64 across, 80 x 80 on a slope, 64 x 96
     down), placed ahead of the motion and refilled whole from 16 x 16 tile cells when the union leaves it; an update:
     the window's part into the scratch (HMMM; flames that meet: one part per flame), the pictures (LMMM TIMP), the
     copies (HMMM: the page being built while a build passes, the page shown);
  B  tile cells: the union's cells, each clipped to it, into the scratch at every update, then the pictures, copies;
  C  the parked drawer (f10e2.md 3) on the robots' channel: the page shown under the union into the scratch, the old
     boxes restored from their caches, the new boxes' background saved, the pictures, the copies; a picture uploaded
     by OTIR when it changes (Z80 time only).
Flames whose unions meet are composed as one union (all three candidates).
"""
import json
import subprocess
import sys
from pathlib import Path

HMMM, LMMM_TIMP = 0xD0, 0x98
V = {0: (-1536, 0), 2: (-748, 991), 4: (0, 1024), 6: (748, 991), 8: (1536, 0)}
WIN = {0: (96, 64), 8: (96, 64), 2: (80, 80), 6: (80, 80), 4: (64, 96)}
FQ_R = [(0, 0, 8), (2, 2, 6), (4, 4, 0), (6, 6, 2), (8, 8, 4)]
OTIR_US = 22 / 3.579545          # an OTIR byte (21 T + the M1 wait)
ISS_US = 109.2                   # RD1's issue time (V: lab A), checked again by `an`


def agef(a):
    return 0 if a <= 4 else min(5, (a - 3) // 2)


def load_flame():
    import numpy as np
    z = np.load(Path(__file__).resolve().parents[2] / 'build/conv/m27/bpj6.npz', allow_pickle=True)
    recs = [tuple(int(v) for v in r[:4]) for r in z['recs']]
    return recs, [int(d) for d in z['dirs']], [[int(p) for p in s] for s in z['sets']]


def boxes(fl, d, x0, y0):
    recs, dirs, sets = fl
    vx, vy = V[d]
    s = sets[dirs[d]]
    out = []
    for t in range(16):
        x, y = x0 + (vx * t) // 256, y0 + (vy * t) // 256
        p = s[agef(t)]
        w, h, dx, dy = recs[p]
        out.append((x + dx, y + dy, x + dx + w, y + dy + h, p))
    return out


def ev(b):                       # even-aligned (HMMM's byte)
    return (b[0] & ~1, b[1], (b[2] + 1) & ~1, b[3])


def bbox(bs):
    return (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))


def meet(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def wh(b):
    return (b[2] - b[0], b[3] - b[1])


def cells(u):
    out = []
    for cy in range(u[1] // 16, (u[3] - 1) // 16 + 1):
        for cx in range(u[0] // 16, (u[2] - 1) // 16 + 1):
            c = (max(u[0], 16 * cx), max(u[1], 16 * cy), min(u[2], 16 * cx + 16), min(u[3], 16 * cy + 16))
            out.append(('H',) + wh(c))
    return out


def place(u, d):                 # a window ahead of the motion, on the 16 x 16 grid
    ww, wh_ = WIN[d]
    vx, vy = V[d]
    x = (u[0] // 16) * 16 if vx >= 0 else ((u[2] + 15) // 16) * 16 - ww
    y = (u[1] // 16) * 16 if vy >= 0 else ((u[3] + 15) // 16) * 16 - wh_
    if vx == 0:
        x = ((u[0] + u[2]) // 2 - ww // 2) // 16 * 16
    return (x, y, x + ww, y + wh_)


def inside(a, w):
    return w[0] <= a[0] and w[1] <= a[1] and a[2] <= w[2] and a[3] <= w[3]


def scenario(fl, flames, step=1):
    """flames: [(d, x0, y0, t0)]; a list per update tick: {cand: [(tag, kind, w, h)], 'up': bytes (C)}."""
    lives = [(d, t0, boxes(fl, d, x0, y0)) for d, x0, y0, t0 in flames]
    end = max(t0 for *_, t0 in flames) + 17
    win = [None] * len(lives)
    drawn = [None] * len(lives)          # (box, picture) drawn
    ticks = []
    for t in range(0, end + step, step):
        items = []
        for k, (d, t0, bs) in enumerate(lives):
            a = t - t0
            new = bs[a] if 0 <= a < 16 else None
            old = drawn[k]
            if new is None and old is None:
                continue
            u = ev(bbox([b for b in (old, new) if b]))
            items.append([k, d, old, new, u])
            drawn[k] = new
        groups = []
        for it in items:
            g = [it]
            for gg in groups[:]:
                if any(meet(it[4], o[4]) for o in gg):
                    g += gg
                    groups.remove(gg)
            groups.append(g)
        lst = {'A': [], 'B': [], 'C': [], 'up': 0, 'n': len(items)}
        for g in groups:
            u = ev(bbox([it[4] for it in g]))
            uw, uh = wh(u)
            news = [it[3] for it in g if it[3]]
            pics = [('pic', 'L') + wh(b) for b in news]
            cps = [('copyB', 'H', uw, uh), ('copyS', 'H', uw, uh)]
            # A
            for it in g:
                k, d = it[0], it[1]
                if win[k] is None or not inside(it[4], win[k]):
                    win[k] = place(it[4], d)
                    lst['A'] += [('refill', 'H', 16, 16)] * ((WIN[d][0] // 16) * (WIN[d][1] // 16))
            if len(g) == 1:
                lst['A'].append(('bg', 'H', uw, uh))
            else:
                xs = sorted(g, key=lambda it: it[4][0])
                cut = [u[0]] + [((xs[i][4][2] + xs[i + 1][4][0]) // 2) & ~1 for i in range(len(xs) - 1)] + [u[2]]
                for i in range(len(xs)):
                    if cut[i + 1] > cut[i]:
                        lst['A'].append(('bg', 'H', cut[i + 1] - cut[i], uh))
            lst['A'] += pics + cps
            # B
            lst['B'] += [('bg',) + c for c in cells(u)] + pics + cps
            # C
            lst['C'].append(('cap', 'H', uw, uh))
            lst['C'] += [('rest', 'H') + wh(ev(it[2])) for it in g if it[2]]
            lst['C'] += [('save', 'H') + wh(ev(it[3])) for it in g if it[3]]
            lst['C'] += pics + cps
            for it in g:
                if it[3] and (it[2] is None or it[2][4] != it[3][4]):
                    lst['up'] += ((it[3][2] - it[3][0] + 1) // 2) * (it[3][3] - it[3][1])
        if items:
            ticks.append(lst)
    return ticks


def scenarios(fl):
    sc = {}
    offs = [(0, 0), (5, 7), (10, 3), (13, 11)]
    for name, d in (('1x', 8), ('1s', 6), ('1y', 4)):
        for step in (1, 2):
            sc[f'{name}_s{step}'] = sum((scenario(fl, [(d, 1000 + ox, 340 + oy, 0)], step) for ox, oy in offs), [])
    for step in (1, 2):
        r = []
        for ds in FQ_R:
            r += scenario(fl, [(ds[0], 1200, 340, 0), (ds[1], 1224, 340, 0), (ds[2], 1060, 330, 0)], step)
        sc[f'3r_s{step}'] = r
        r = []
        for ds in FQ_R:      # three apart (no union shared): the most commands
            r += scenario(fl, [(ds[0], 1200, 300, 0), (ds[1], 1000, 360, 0), (ds[2], 1100, 420, 0)], step)
        sc[f'3a_s{step}'] = r
    return sc


def gen(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    fl = load_flame()
    sc = scenarios(fl)
    shapes = {('H', 16, 16): 0, ('L', 32, 32): 1, ('H', 32, 32): 2, ('H', 64, 32): 3}
    for ticks in sc.values():
        for lst in ticks:
            for c in 'ABC':
                for tag, kind, w, h in lst[c]:
                    shapes.setdefault((kind, min(w, 128), min(h, 96)), len(shapes))
    json.dump(sc, open(out / 'scen.json', 'w'))
    tab = []
    with open(out / 'shapes.txt', 'w') as f:
        for (kind, w, h), i in sorted(shapes.items(), key=lambda kv: kv[1]):
            f.write(f'{i} {kind} {w} {h}\n')
            sx, sy = (0, 560) if kind == 'H' else (0, 0)
            dx, dy = 128, 672
            op = HMMM if kind == 'H' else LMMM_TIMP
            tab.append([sx & 255, sx >> 8, sy & 255, sy >> 8, dx & 255, dx >> 8, dy & 255, dy >> 8,
                        w & 255, w >> 8, h & 255, h >> 8, 0, 0, op])
    assert len(tab) * 15 < 0x1800, len(tab)
    asm = f"""        org 0A000h
start:  di
        ld hl,table
        ld de,{len(tab)}
loop:   push de
wce:    ld a,2
        out (99h),a
        ld a,8Fh
        out (99h),a
        in a,(99h)
        rrca
        jr c,wce
mark:   ld a,32
        out (99h),a
        ld a,91h
        out (99h),a
        ld bc,0F9Bh
        otir
issued: pop de
        dec de
        ld a,d
        or e
        jr nz,loop
wend:   ld a,2
        out (99h),a
        ld a,8Fh
        out (99h),a
        in a,(99h)
        rrca
        jr c,wend
done:   xor a
        out (99h),a
        ld a,8Fh
        out (99h),a
        ei
        ret
table:
""" + ''.join('        db ' + ','.join(str(b) for b in t) + '\n' for t in tab)
    (out / 'cmdlab.asm').write_text(asm)
    with open(out / 'cmdlab.lbl', 'w') as f:      # z80asm -L writes the labels to its output
        subprocess.run(['z80asm', '-o', str(out / 'cmdlab.bin'), '-L', str(out / 'cmdlab.asm')], check=True, stdout=f,
                       stderr=subprocess.STDOUT)
    lab = {}
    for line in open(out / 'cmdlab.lbl'):
        p = line.replace(':', ' ').split()
        if len(p) >= 3 and p[1].lower() == 'equ':
            lab[p[0]] = int(p[2].lstrip('$').replace('0x', ''), 16)
    tcl = f"""# RDF1's lab (made by tools/rdf1/flamelab.py gen): {len(tab)} commands at A000h; m/i/d times into lt.txt
set f [open {{{out / 'cmdlab.bin'}}} rb]; fconfigure $f -translation binary; set d [read $f]; close $f
binary scan $d cu* bytes; set a 0xA000; foreach b $bytes {{ poke $a $b; incr a }}
set ::lt [open {{{out / 'lt.txt'}}} w]
puts $::lt "r9 [debug read {{VDP regs}} 9] r8 [debug read {{VDP regs}} 8] r1 [debug read {{VDP regs}} 1]"
set ::lbp [list [debug set_bp {lab['mark']} {{}} {{puts $::lt "m [machine_info time]"}}] \\
    [debug set_bp {lab['issued']} {{}} {{puts $::lt "i [machine_info time]"}}] \\
    [debug set_bp {lab['done']} {{}} {{puts $::lt "d [machine_info time]"; close $::lt; foreach b $::lbp {{debug remove_bp $b}}}}]]
"""
    (out / 'lab_run.tcl').write_text(tcl)
    print(len(tab), 'shapes;', ' '.join(f'{k}={len(v)} ticks' for k, v in sc.items()), lab)


def shape_times(out):
    """Each shape's VDP time (ms), the mean of every run logged in OUT/lt*.txt (each command starts at its own phase of
    the frame: a run's single figure varies by up to a third), and the issue times (us)."""
    out = Path(out)
    sh = [l.split() for l in open(out / 'shapes.txt')]
    n = len(sh)
    runs, cur = [], []
    for f in sorted(out.glob('lt*.txt')):
        for l in open(f):
            if l[0] in 'mi':
                cur.append((l[0], float(l.split()[1])))
            elif l[0] == 'd':
                runs.append((cur, float(l.split()[1])))
                cur = []
    acc, iss = {}, []
    for ev_, d in runs:
        m = [x for k, x in ev_ if k == 'm'][:n]
        i = [x for k, x in ev_ if k == 'i'][:n]
        if len(m) < n or len(i) < n:
            continue
        ends = m[1:] + [d]
        for j, (_, k, w, h) in enumerate(sh):
            acc.setdefault((k, int(w), int(h)), []).append((ends[j] - i[j]) * 1e3)
        iss += [(i[j] - m[j]) * 1e6 for j in range(n)]
    t = {k: sum(v) / len(v) for k, v in acc.items()}
    spread = sorted(max(v) / min(v) for v in acc.values() if min(v) > 0)
    print(f'{len(runs)} runs; per shape max/min {spread[len(spread) // 2]:.2f} median, {spread[-1]:.2f} largest')
    return t, sorted(iss)


def cost(lst, c, t, copies=2):
    cmds = [x for x in lst[c] if copies == 2 or x[0] != 'copyB']
    vdp = sum(t[(k, min(w, 128), min(h, 96))] for _, k, w, h in cmds)
    up = lst['up'] * OTIR_US / 1e3 if c == 'C' else 0.0
    return cmds, vdp, up


def an(out):
    out = Path(out)
    t, iss = shape_times(out)
    sc = json.load(open(out / 'scen.json'))
    o = [f'issue {iss[0]:.1f}-{iss[-1]:.1f} us a command (median {iss[len(iss) // 2]:.1f})',
         'calibration (RD1 an.txt: H16x16 0.600, L32x32 9.459, H32x32 3.279, H64x32 5.469 ms): ' +
         ', '.join(f'{k}{w}x{h} {t[(k, w, h)]:.3f}' for k, w, h in (('H', 16, 16), ('L', 32, 32), ('H', 32, 32), ('H', 64, 32))),
         'scenario cand: updates; a tick: commands mean/max, VDP ms mean/max (2 copies), VDP mean (1 copy), Z80 issue+upload '
         'ms mean (C: upload part)']
    for name, ticks in sc.items():
        step = int(name[-1])
        for c in [x for x in 'ABCS' if x in ticks[0]]:
            rows = [cost(l, c, t) for l in ticks]
            rows1 = [cost(l, c, t, 1) for l in ticks]
            nc = [len(r[0]) for r in rows]
            vd = [r[1] for r in rows]
            up = [r[2] for r in rows]
            z = [len(r[0]) * ISS_US / 1e3 + r[2] for r in rows]
            o.append(f'{name:6s} {c}: {len(ticks):3d} updates; per update cmds {sum(nc) / len(nc):5.1f}/{max(nc):3d}, '
                     f'VDP {sum(vd) / len(vd):5.1f}/{max(vd):5.1f} ms (1 copy {sum(r[1] for r in rows1) / len(rows1):5.1f}), '
                     f'Z80 {sum(z) / len(z):4.2f} ms (upload {sum(up) / len(up):4.2f}); a tick (step {step}): '
                     f'VDP {sum(vd) / len(vd) / step:5.1f} ms, Z80 {sum(z) / len(z) / step:4.2f} ms')
    (out / 'an.txt').write_text('\n'.join(o) + '\n')
    print('\n'.join(o))


def sim(out, fp, tk, t0, t1):
    out = Path(out)
    t, iss = shape_times(out)
    sc = json.load(open(out / 'scen.json'))
    t0, t1 = float(t0), float(t1)
    tks = [float(l.split()[0]) for l in open(tk) if l.strip() and t0 <= float(l.split()[0]) < t1]
    fps = sorted((float(x[1]), x[2] == '0') for x in (l.split() for l in open(fp)) if len(x) >= 3)
    iss_s = ISS_US / 1e6
    o = [f'{len(tks) - 1} ticks {t0}-{t1} s, mean {1e3 * (tks[-1] - tks[0]) / (len(tks) - 1):.1f} ms; '
         f'{len(fps)} feed calls ({sum(1 for f in fps if f[1])} with the VDP idle)']
    for name, ticks in sc.items():
        step = int(name[-1])
        for c in [x for x in 'ABCS' if x in ticks[0]]:
            for copies in (2, 1):
                lists = [[x for x in l[c] if copies == 2 or x[0] != 'copyB'] for l in ticks]
                ups = [l['up'] * OTIR_US / 1e6 if c == 'C' else 0 for l in ticks]
                ok, dr, z, j, nt = 0, [], [], 0, 0
                for k in range(len(tks) - 1):
                    a, b = tks[k], tks[k + 1]
                    if k % step:
                        z.append(0.0)
                        continue
                    li = lists[nt % len(lists)]
                    q = [t[(kk, min(w, 128), min(h, 96))] / 1e3 for _, kk, w, h in li]
                    n = len(q)
                    free = a + ups[nt % len(lists)]
                    nt += 1
                    while j < len(fps) and fps[j][0] < a:
                        j += 1
                    jj = j
                    while q and jj < len(fps) and fps[jj][0] < b:
                        tt, idle = fps[jj]
                        if idle and tt >= free:
                            free = tt + iss_s + q.pop(0)
                        jj += 1
                    if not q and free <= b:
                        ok += 1
                        d = 0.0
                    else:
                        d = max(0.0, free - b) + sum(q) + iss_s * len(q)
                    dr.append(d)
                    z.append(d + iss_s * n + ups[(nt - 1) % len(lists)])
                if not dr:
                    continue
                o.append(f'{name:6s} {c} {copies} copies: done by the feed calls {100 * ok / len(dr):3.0f} %, drain mean '
                         f'{1e3 * sum(dr) / len(dr):5.1f} max {1e3 * max(dr):5.1f} ms; Z80 a tick {1e3 * sum(z) / len(z):5.1f} ms')
    (out / 'sim.txt').write_text('\n'.join(o) + '\n')
    print('\n'.join(o))


STRIP = {'1x': 1.5, '1s': 2.1, '1y': 1.0, '3r': 4.9, '3a': 4.9}


def strip(out):
    """S, (a) with its window as a ring refilled by strips (I: a model, not run): B's lists with each union's cells
    replaced by one HMMM of the union from the window, plus the strips' 16 x 16 cells as the flames advance (a mean of
    STRIP cells an update: across 6/16 x 4, a slope about 2.1, down 4/16 x 4; three flames the rounds' mean)."""
    out = Path(out)
    sc = json.load(open(out / 'scen.json'))
    for name, ticks in sc.items():
        k, acc = STRIP[name[:2]] * int(name[-1]), 0.0
        for lst in ticks:
            acc += k
            n, acc = int(acc), acc - int(acc)
            rest = [x for x in lst['B'] if x[0] != 'bg']
            lst['S'] = [('bg', 'H', x[2], x[3]) for x in rest if x[0] == 'copyS'] + [('strip', 'H', 16, 16)] * n + rest
    json.dump(sc, open(out / 'scen.json', 'w'))


if __name__ == '__main__':
    {'gen': gen, 'an': an, 'sim': sim, 'strip': strip}[sys.argv[1]](*sys.argv[2:])
