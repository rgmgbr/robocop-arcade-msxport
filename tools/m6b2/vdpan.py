#!/usr/bin/env python3
"""M6b2: the VDP's busy time per issuer on map 6's climb, from m6b2_vdp.tcl's log. usage: vdpan.py VDPLOG LABELDIR STEM [cat]"""
import bisect, re, sys, collections, statistics
log, ldir, stem = sys.argv[1:4]
mode = sys.argv[4] if len(sys.argv) > 4 else 'lab'
def labels(path):
    d = {}
    for ln in open(path):
        m = re.match(r'(\w+):\s+equ \$([0-9a-f]+)', ln)
        if m: d[m.group(1)] = int(m.group(2), 16)
    return d
main = labels(f'{ldir}/{stem}.labels')
banks = {v: k[:-5].lower() for k, v in main.items() if re.match(r'FAR\d*_BANK$', k)}
def table(d, lo, hi):
    s = sorted((a, n) for n, a in d.items() if lo <= a < hi and not n.isupper())
    return [a for a, _ in s], [n for _, n in s]
mt = table(main, 0x0100, 0x8000)
fts = {}
def name(a, ba):
    if a >= 0xA000 and a < 0xC000:
        f = banks.get(ba)
        if f is None: return f'bank{ba}:{a:04x}'
        if f not in fts:
            try: fts[f] = table(labels(f'{ldir}/{stem}.{f}.labels'), 0xA000, 0xC000)
            except OSError: fts[f] = ([], [])
        A, N = fts[f]; i = bisect.bisect_right(A, a) - 1
        return f'{f}:{N[i] if i >= 0 else "?"}'
    if a < 0x8000:
        i = bisect.bisect_right(mt[0], a) - 1
        return mt[1][i] if i >= 0 else '?'
    return f'b8:{a:04x}'
VDP = {'vdp_cmd_go', 'vdp_cmd', 'vdp_issue', 'vb_again', 'vdp_busy', 'vb_s2', 'cmd_kick', 'ck_redo'}
cmds, ticks, cur = [], [], None
last_owner = None
for ln in open(log):
    p = ln.split()
    if not p or p[0] == '#': continue
    if p[0] == 'T': ticks.append((float(p[1]), int(p[2]), int(p[3]), int(p[4]), int(p[5]))); continue
    if p[0] == 'I':
        t = float(p[1]); ba = int(p[2]) if p[2] != '-' else -1; edph = int(p[4])
        st = [int(x, 16) for x in p[6:12]]; c = [int(x, 16) for x in p[13:28]]
        n0 = name(st[0], ba)
        if n0 in ('vdp_cmd_go', 'vdp_cmd') or n0.startswith('vdp_cmd'):
            own = name(st[1], ba); kind = 'new'
        elif n0.startswith('vb_') or n0.startswith('vdp_busy') or n0.startswith('isr') or n0 in ('cmd_kick', 'ck_redo') or st[0] in (0x4338,):
            own = last_owner or '?'; kind = 'cont'
        else:
            own = n0; kind = 'new'
        if kind == 'new': last_owner = own
        cur = [t, None, own, edph, c, n0, kind]; cmds.append(cur); continue
    if p[0] == 'E' and cur is not None and cur[1] is None: cur[1] = float(p[1])
cmds = [c for c in cmds if c[1] is not None]
tot = collections.defaultdict(float); cnt = collections.Counter(); st0 = collections.Counter()
for t0, t1, own, edph, c, n0, kind in cmds:
    key = own + (f' ED{edph}' if edph else '')
    tot[key] += (t1 - t0) * 1000; cnt[key] += 1; st0[(n0, kind)] += 1
T0, T1 = ticks[0][0], ticks[-1][0]
print(f'ticks {len(ticks)}, {T0:.2f}-{T1:.2f} s, {len(ticks)/(T1-T0):.2f} ticks/s; commands {len(cmds)}, busy {sum(tot.values())/1000:.2f} s = {sum(tot.values())/10/(T1-T0):.1f} %')
print('issue points:', ', '.join(f'{a}/{k} {n}' for (a, k), n in st0.most_common(8)))
for k, v in sorted(tot.items(), key=lambda kv: -kv[1])[:40]:
    print(f'{v:9.1f} ms {cnt[k]:6d} cmds {v/len(ticks):6.2f} ms/tick  {k}')
