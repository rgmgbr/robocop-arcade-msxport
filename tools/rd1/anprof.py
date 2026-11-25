#!/usr/bin/env python3
"""RD1: where rb1's extra Z80 time a tick goes (ms a tick by bucket, rb1 minus rb0), and FAR23 split into the
robots' logic and their slab job (rbjob.inc's labels from x_rb_load on, I)."""
import bisect, collections, re
T0, T1 = 81.25, 91.0
def labels(path):
    return {m.group(1): int(m.group(2), 16) for m in (re.match(r'(\S+):\s+equ \$([0-9a-f]+)', l) for l in open(path)) if m}
lb = labels('roms/game_rb1.far23.labels'); f23 = lb['FAR23_BANK']
fx = sorted((a, k) for k, a in lb.items() if 0x4000 <= a < 0x8000 and not k.isupper()); fa = [a for a, k in fx]
g3 = sorted((a, k) for k, a in lb.items() if 0xA000 <= a < 0xC000 and not k.isupper()); ga = [a for a, k in g3]
jobstart = lb['x_rb_load']
out = {}
for tag, ms in (('r_j0', 76.8), ('r_j5', 141.3)):
    ps = [l.split() for l in open(f'runs/{tag}_ps.txt')]
    ps = [x for x in ps if T0 <= float(x[3]) < T1]
    c = collections.Counter()
    for x in ps:
        p, b = int(x[0], 16), int(x[1])
        if p >= 0xC000: k = 'RAM/BIOS'
        elif p >= 0xA000:
            k = f'bank{b:02x}' if b != f23 else ('FAR23 job' if p >= jobstart else 'FAR23 logic')
        elif p >= 0x8000: k = 'bank8000'
        else: k = fx[bisect.bisect_right(fa, p) - 1][1]
        c[k] += 1
    out[tag] = {k: ms * v / len(ps) for k, v in c.items()}
d = {k: out['r_j5'].get(k, 0) - out['r_j0'].get(k, 0) for k in set(out['r_j0']) | set(out['r_j5'])}
lines = [f"rb1 - rb0, ms a tick (rb0 76.8, rb1 141.3; total +64.5): " + ', '.join(f'{k} {v:+.1f}' for k, v in sorted(d.items(), key=lambda kv: -kv[1])[:16])]
lines.append(f"FAR23 job {out['r_j5'].get('FAR23 job', 0):.1f} ms a tick, logic {out['r_j5'].get('FAR23 logic', 0):.1f} ms a tick (x_rb_load {jobstart:04x} on = job, I)")
open('anprof.txt', 'w').write('\n'.join(lines) + '\n'); print('\n'.join(lines))
