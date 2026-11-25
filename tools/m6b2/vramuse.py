#!/usr/bin/env python3
"""M6b2: VRAM lines 512-1023 (pages 2-3) touched by the VDP commands of a climb (m6b2_vdp.tcl's log): per 16-line row,
the 16-px columns read (SX/SY) or written (DX/DY), by job. usage: vramuse.py VDPLOG LABELDIR STEM"""
import collections, sys
_t = __file__.replace('vramuse.py', 'vdptick.py')
__file__ = _t
exec(open(_t).read().split("tt = [t[0] for t in ticks]")[0])
use = collections.defaultdict(lambda: collections.defaultdict(set))
for t0, t1, own, edph, c, n0, kind in cmds:
    sx, sy, dx, dy = c[0] | c[1] << 8, c[2] | (c[3] & 3) << 8, c[4] | c[5] << 8, c[6] | (c[7] & 3) << 8
    nx, ny, arg, op = (c[8] | c[9] << 8) or 512, (c[10] | (c[11] & 3) << 8) or 1024, c[13], c[14] >> 4
    up = -1 if arg & 8 else 1
    k = cat(own, edph, c)
    rects = [('W', dx, dy)] + ([('R', sx, sy)] if op in (0xD, 0x9, 0xE, 0xF) else [])
    for rw, x, y in rects:
        for l in range(y, y + up * ny, up):
            l &= 1023
            if l < 512: continue
            for col in range(x // 16, min(16, (x + nx + 15) // 16)):
                use[l // 16][col].add(f'{k}{rw}')
for r in range(32, 64):
    cols = use.get(r, {})
    s = ''.join(('w' if any(v.endswith('W') for v in cols[c]) else 'r') if c in cols else '.' for c in range(16))
    who = sorted({v for c in cols for v in cols[c]})
    print(f'lines {r*16:4d}-{r*16+15:4d} {s} {" ".join(who)}')
