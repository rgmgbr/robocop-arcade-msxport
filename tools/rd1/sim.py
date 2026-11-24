#!/usr/bin/env python3
"""RD1: each candidate's list fed at main's own feed points (r_j0: pump and feed_step, the game's VDP idle there),
a new list every tick (both robots move each tick: the worst case), with the lab's measured command times; what is
left at the tick's end is drained (the Z80 waiting on the VDP). Prints the share of lists done within their tick by
the feed points alone, the mean and largest drain, and the Z80's cost a tick (issue + drain)."""
import collections
T0, T1, ISS = 81.25, 91.0, 0.000109
names = [l.split() for l in open('lab/lists.txt')]
ev = [l.split() for l in open('lab/lt.txt') if l[0] in 'mid']
n = len(names); e = ev[:2 * n + 1]
m = [float(x[1]) for x in e if x[0] == 'm']; i = [float(x[1]) for x in e if x[0] == 'i']
d = [float(x[1]) for x in e if x[0] == 'd'][0]
ends = m[1:] + [d]; dur = [ends[k] - i[k] for k in range(n)]
L = collections.OrderedDict()
for k, (idx, ln, kind, size, u) in enumerate(names): L.setdefault(ln, []).append(dur[k])
one = lambda cl, k: cl[:k] + cl[k + 1:]          # without the copy onto the page built
L['a1one'] = one(L['a1'], 5); L['c1one'] = one(L['c1'], 3); L['b1one'] = one(L['b1'], 8)
for c in 'acb': L[c + '2one'] = L[c + '1one'] * 2
tk = [float(l.split()[0]) for l in open('runs/r_j0_ticks.txt') if T0 <= float(l.split()[0]) < T1]
fp = sorted((float(x[1]), x[2] == '0') for x in (l.split() for l in open('runs/r_j0_fp.txt')))
out = []
for name in ('a1', 'b1', 'c1', 'a1one', 'b1one', 'c1one', 'a2', 'b2', 'c2', 'a2one', 'b2one', 'c2one', 'a2meet', 'c2meet'):
    cl = L[name]; ok = 0; dr = []; j = 0
    for k in range(len(tk) - 1):
        t0, t1 = tk[k], tk[k + 1]; q = list(cl); free = t0
        while j < len(fp) and fp[j][0] < t0: j += 1
        jj = j
        while q and jj < len(fp) and fp[jj][0] < t1:
            t, idle = fp[jj]
            if idle and t >= free: free = t + ISS + q.pop(0)
            jj += 1
        if not q and free <= t1: ok += 1; dr.append(0.0)
        else: dr.append(max(0.0, free - t1) + sum(q) + ISS * len(q))
    nt = len(tk) - 1
    out.append(f"{name:7s} {len(cl):2d} commands, VDP {1e3 * sum(cl):5.1f} ms: done by the feed points {100 * ok / nt:3.0f} %, "
               f"drain mean {1e3 * sum(dr) / nt:4.1f} ms, max {1e3 * max(dr):4.1f}; Z80 a tick {1e3 * (sum(dr) / nt + ISS * len(cl)):4.1f} ms "
               f"(burst instead: {1e3 * (sum(cl) + ISS * len(cl)):4.1f})")
open('sim.txt', 'w').write('\n'.join(out) + '\n'); print('\n'.join(out))
