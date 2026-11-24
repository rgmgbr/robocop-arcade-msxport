#!/usr/bin/env python3
"""RD1: the walk on the Expert (m5j, 81.25-91 s), main (rb0) against F10f4c4's slab job (rb1): pace, pictures,
the feed points (pump, feed_step) and the VDP's state there, the VDP's busy share, and the profile by function."""
import bisect, collections, re, sys
T0, T1 = 81.25, 91.0
def labels(path):
    out = {}
    for l in open(path):
        m = re.match(r'(\S+):\s+equ \$([0-9a-f]+)', l)
        if m: out[m.group(1)] = int(m.group(2), 16)
    return out
res = []
for tag, rom in (('r_j0', 'rb0'), ('r_j5', 'rb1')):
    lb = labels(f'roms/game_{rom}.far23.labels' if rom == 'rb1' else f'roms/game_{rom}.labels')
    tk = [float(l.split()[0]) for l in open(f'runs/{tag}_ticks.txt') if T0 <= float(l.split()[0]) < T1]
    pc = [float(l.split()[0]) for l in open(f'runs/{tag}_pics.txt') if T0 <= float(l.split()[0]) < T1]
    gaps = [b - a for a, b in zip(tk, tk[1:])]
    res.append(f"== {tag} ({rom}): {len(tk)} ticks, {len(pc)} pictures in {T1 - T0:.2f} s: {1e3 * (T1 - T0) / len(tk):.1f} ms a tick, "
               f"{len(tk) / len(pc):.2f} ticks a picture, longest tick {1e3 * max(gaps):.0f} ms")
    fp = [l.split() for l in open(f'runs/{tag}_fp.txt')]
    n = collections.Counter(x[0] for x in fp); idle = collections.Counter(x[0] for x in fp if x[2] == '0')
    res.append(f"  feed points a tick: pump {n['p'] / len(tk):.1f} ({idle['p'] / len(tk):.1f} with the VDP idle), "
               f"feed_step {n['f'] / len(tk):.1f} ({idle['f'] / len(tk):.1f} idle)")
    ft = sorted(float(x[1]) for x in fp)
    g = sorted(b - a for a, b in zip(ft, ft[1:]))
    q = lambda p: 1e3 * g[min(len(g) - 1, int(p * len(g)))]
    res.append(f"  gaps between feed points: median {q(.5):.2f} ms, 90 % {q(.9):.2f}, 99 % {q(.99):.2f}, max {1e3 * g[-1]:.1f}; "
               f"time in gaps over 5 ms: {100 * sum(x for x in g if x > .005) / (T1 - T0):.0f} %")
    ps = [l.split() for l in open(f'runs/{tag}_ps.txt')]
    ps = [x for x in ps if T0 <= float(x[3]) < T1]
    busy = sum(1 for x in ps if x[4] == '1') / len(ps)
    res.append(f"  VDP busy (CE) {100 * busy:.0f} % of {len(ps)} samples (1 ms)")
    # the profile by function: the nearest label below the PC (fixed code and the bank at A000h as mapped)
    names = sorted((a, k) for k, a in lb.items() if 0x4000 <= a < 0xC000 and not k.isupper())
    addrs = [a for a, k in names]
    prof = collections.Counter()
    for x in ps:
        p = int(x[0], 16); b = int(x[1])
        if p >= 0xC000: key = 'RAM/BIOS'
        elif p >= 0xA000: key = f'bank{b:02x}:' + (names[bisect.bisect_right(addrs, p) - 1][1] if rom == 'rb1' and b == lb.get('FAR23_BANK', -1) else 'A000+')
        elif p >= 0x8000: key = 'bank8000'
        else: key = names[bisect.bisect_right(addrs, p) - 1][1] if p >= addrs[0] else 'low'
        prof[key] += 1
    res.append('  top: ' + ', '.join(f'{k} {100 * v / len(ps):.1f}%' for k, v in prof.most_common(14)))
    if rom == 'rb1':
        f23 = {k: v for k, v in prof.items() if k.startswith(f"bank{lb['FAR23_BANK']:02x}:")}
        res.append(f"  FAR23 ({lb['FAR23_BANK']:02x}) {100 * sum(f23.values()) / len(ps):.1f} %: " +
                   ', '.join(f'{k.split(":")[1]} {100 * v / len(ps):.1f}%' for k, v in sorted(f23.items(), key=lambda kv: -kv[1])[:12]))
open('anwalk.txt', 'w').write('\n'.join(res) + '\n')
print('\n'.join(res))
