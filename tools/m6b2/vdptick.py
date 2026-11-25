#!/usr/bin/env python3
"""M6b2: the VDP's busy ms per tick by job on map 6's climb (vdpan.py's attribution). usage: vdptick.py VDPLOG LABELDIR STEM"""
import bisect, collections, sys
src = open(__file__.replace('vdptick.py', 'vdpan.py')).read()
exec(src.split("tot = collections.defaultdict(float)")[0])
def cat(own, edph, c=None):
    # the V9938's page build: HMMM 240 wide between pages 0 and 1 (its bands resume after a mover's job parked them,
    # so a band's issuer is not its owner: vb_park, msx/vdp.asm)
    if c is not None and (c[8] | c[9] << 8) == 240 and c[14] >> 4 == 0xD and (c[2] | (c[3] & 3) << 8) < 512 and (c[6] | (c[7] & 3) << 8) < 512:
        return 'cam_page'
    if own == 'vw_go': return 'cam_page'
    if own in ('far2:vr_iss', 'fo_t'): return 'cam_rows'
    if own.startswith('far21:') or own.startswith('far5:'): return 'step77' if edph == 77 else 'cages'
    if own.startswith('far28:'): return 'ff_cells'
    if own.startswith('far6:sdf'): return 'solids'
    if own.startswith('far4:'): return 'pv'
    return 'other'
CATS = ['cam_page', 'cam_rows', 'cages', 'step77', 'ff_cells', 'solids', 'pv', 'other']
tt = [t[0] for t in ticks]
per = [collections.defaultdict(float) for _ in ticks]
g5 = collections.Counter()
for t0, t1, own, edph, c, n0, kind in cmds:
    i = bisect.bisect_right(tt, t0) - 1
    if i < 0 or i >= len(ticks) - 1: continue
    k = cat(own, edph, c); per[i][k] += (t1 - t0) * 1000
    if own.startswith('far5:') and edph != 77: g5[edph] += 1
def q(v, p): v = sorted(v); return v[min(len(v) - 1, int(p * len(v)))]
n = len(ticks) - 1
lens = [(tt[i + 1] - tt[i]) * 1000 for i in range(n)]
ride = [i for i in range(n) if ticks[i][4] & 0x10]
cage = [i for i in range(n) if per[i]['cages'] + per[i]['step77'] > 0]
print(f'ticks {n}: tick ms mean {statistics.mean(lens):.1f} p50 {q(lens,.5):.1f} p90 {q(lens,.9):.1f} max {max(lens):.1f}; ride ticks {len(ride)}, ticks with a cage job {len(cage)}; far5 non-77 ED {dict(g5)}')
print(f'{"job":9s} {"mean":>6s} {"p50":>6s} {"p90":>6s} {"p99":>6s} {"max":>6s} | ride: {"mean":>6s} {"p90":>6s} {"max":>6s} | cage ticks: {"mean":>6s} {"p90":>6s} {"max":>6s}')
for k in CATS + ['ALL']:
    v = [sum(per[i].values()) if k == 'ALL' else per[i][k] for i in range(n)]
    r = [v[i] for i in ride] or [0]; cg = [v[i] for i in cage] or [0]
    print(f'{k:9s} {statistics.mean(v):6.2f} {q(v,.5):6.2f} {q(v,.9):6.2f} {q(v,.99):6.2f} {max(v):6.2f} | {statistics.mean(r):12.2f} {q(r,.9):6.2f} {max(r):6.2f} | {statistics.mean(cg):12.2f} {q(cg,.9):6.2f} {max(cg):6.2f}')
idle = [lens[i] - sum(per[i].values()) for i in range(n)]
print(f'VDP idle ms a tick: mean {statistics.mean(idle):.1f}, p10 {q(idle,.1):.1f}, min {min(idle):.1f}; ride mean {statistics.mean([idle[i] for i in ride]):.1f} p10 {q([idle[i] for i in ride],.1):.1f}')
print(f'share of ticks whose idle VDP time is under 17.9 ms: {sum(1 for x in idle if x < 17.9)/n*100:.1f} %, under 36.4 ms: {sum(1 for x in idle if x < 36.4)/n*100:.1f} %')
