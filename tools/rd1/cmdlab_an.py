#!/usr/bin/env python3
"""RD1 lab A analyser: each command's VDP time (its issue to the CE poll that found it ended) and the
Z80's issue time, per list, for the two runs (212 lines, then 192)."""
import collections
names = [l.split() for l in open('lists.txt')]
ev = [l.split() for l in open('lt.txt') if l[0] in 'mid']
n = len(names)
runs = [ev[:2 * n + 1], ev[2 * n + 1:]]
out = []
for r, e in zip(('212 lines', '192 lines'), runs):
    m = [float(x[1]) for x in e if x[0] == 'm']
    i = [float(x[1]) for x in e if x[0] == 'i']
    d = [float(x[1]) for x in e if x[0] == 'd'][0]
    ends = m[1:] + [d]
    vdp = [(ends[k] - i[k]) * 1e3 for k in range(n)]
    iss = [(i[k] - m[k]) * 1e6 for k in range(n)]
    out.append(f"== {r}: issue {min(iss):.1f}-{max(iss):.1f} us a command")
    lists = collections.OrderedDict()
    for k, (idx, ln, kind, size, units) in enumerate(names):
        lists.setdefault(ln, []).append((kind, size, int(units), vdp[k]))
    for ln, cl in lists.items():
        if ln == 'cal':
            for kind, size, u, t in cl:
                out.append(f"  cal {kind}MM {size}: {u} {'B' if kind == 'H' else 'px'} {t:.3f} ms = {t * 1e3 / u:.2f} us a unit")
            continue
        hb = sum(u for k, s, u, t in cl if k == 'H'); lp = sum(u for k, s, u, t in cl if k == 'L')
        tot = sum(t for *_, t in cl)
        out.append(f"  {ln}: {len(cl)} commands, HMMM {hb} B, LMMM {lp} px: VDP {tot:.2f} ms; Z80 issuing {len(cl) * sum(iss) / n / 1e3:.2f} ms")
open('an.txt', 'w').write('\n'.join(out) + '\n')
print('\n'.join(out))
