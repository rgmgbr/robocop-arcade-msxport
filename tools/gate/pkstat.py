#!/usr/bin/env python3
"""pkstat.py PK.txt...: tools/gate/pk.tcl logs summed: why each owner was masked again (its place moved or not, a new
composition or picture, the camera moved or still), and the time inside x_pc_mask a picture (emulated time, the
interrupts included)."""
import sys, re, collections
for path in sys.argv[1:]:
    n = 0; tot = 0.0; ev = collections.Counter(); camchg = 0; prev = None; mir = [0, 0]
    for line in open(path):
        f = line.split()
        if not f or f[0] != 'P': continue
        n += 1
        cam = (f[2], f[3]); cm = prev is not None and cam != prev; prev = cam; camchg += cm
        t = {k: int(v) for k, v in re.findall(r'(v|r|b1|b2)=(\d+)', line)}
        if 'b2' in t: tot += t['b2']
        if re.search(r' O12[89]', line): mir[0] += 1; mir[1] += t.get('b2', 0)
        for m in re.finditer(r'([RB])(\d+),(\d+)>(\d+),(\d+)(c?)', line):
            k, ox, oy, nx, ny, c = m.groups()
            same = (ox, oy) == (nx, ny)
            ev[(k, 'same' if same else 'moved', 'comp' if c else '-', 'cam' if cm else 'still')] += 1
        ev[('O', 'all')] += len(re.findall(r' O\d+', line))
    print(path.split('/')[-1], 'pictures', n, 'cam moved', camchg, 'mean us in x_pc_mask %.0f' % (tot / max(n, 1)),
          '; a mirrored block masked in %d: %.0f %% of the time' % (mir[0], 100 * mir[1] / max(tot, 1)))
    for k, v in sorted(ev.items(), key=lambda kv: -kv[1]): print('  ', k, v)
