"""BM2's cost model: the bomb looks' Z80 and VDP time a tick (V inputs: walk1's bombs, BOMB1's shapes, RD1/RDF1's
VDP rates; I: the T-state counts and the command lists).
usage: model.py walk1_v.txt (BM1: tools/bomb1c.py --walk -v on walk1) prev.json (tools/bomb1_preview.py's JSON)"""
import json, re, sys
from collections import Counter
walk, prev = sys.argv[1], sys.argv[2]
P = json.load(open(prev))
H, L, ISS = 5.80e-3, 8.26e-3, 0.1092          # ms a byte (HMMM), a pixel (LMMM TIMP), a command's issue (V, RDF1 lab)
Z = 3579.545                                   # T a ms
PAT, COL, ROW = 676, 356, 300                  # T: a 32-byte pattern (outi32 576 + set-up), a 16-byte colour row, a SAT row + logic (I)
full = {p: tuple(P['pose%d' % p]['size']) for p in range(2, 8)}
s23 = {p: tuple(P['pose%d' % p]['s23']['size']) for p in range(2, 8)}
pats = {p: P['pose%d' % p]['s23']['boxes'] + P['pose%d' % p]['s23']['or_layers'] for p in range(2, 8)}
seq = [2] * 3 + [p for p in range(3, 8) for _ in range(4)]          # the burst's 23 shown calls, freed at the 24th
def box(w, h): return ((w + 1) // 2 + 1) * h                        # bytes of an even-aligned box
def upd_walk(prev_p, p, sz, copies):                               # window -> scratch, picture, scratch -> pages
    w = max(sz[q][0] for q in (prev_p, p) if q); h = max(sz[q][1] for q in (prev_p, p) if q)
    pic = sz[p][0] * sz[p][1] if p else 0
    return (1 + copies) * box(w, h) * H + pic * L + (2 + copies) * ISS, (2 + copies) * ISS + 1.0
def upd_fight(prev_p, p, sz):                                      # each page: the cache back, the picture (2 flips)
    w = max(sz[q][0] for q in (prev_p, p) if q); h = max(sz[q][1] for q in (prev_p, p) if q)
    pic = sz[p][0] * sz[p][1] if p else 0
    return 2 * (box(w, h) * H + pic * L + 2 * ISS), 2 * (2 * ISS + 0.5)
def life(kind, where):
    """VDP ms and Z80 ms of a burst's 24 ticks (B: full size, C: 2/3; A: sprites)."""
    v = z = 0.0; prevp = None
    for i in range(24):
        p = seq[i] if i < 23 else None
        if kind == 'A':
            n = pats[p] if p else 0
            z += n * (ROW + COL) / Z                                # its rows and colour rows every tick (I: upper bound)
            if p != prevp and p: z += 2 * n * PAT / Z              # the patterns into both sets
        elif p != prevp:
            sz = full if kind == 'B' else s23
            a, b = (upd_walk(prevp, p, sz, 1) if where == 'walk' else upd_fight(prevp, p, sz))
            v += a; z += b
        prevp = p
    return v, z
print('per burst life (24 ticks): VDP ms, Z80 ms; and a tick averaged over the life x 4 bursts')
for k in 'ABC':
    for w in ('walk', 'fight'):
        v, z = life(k, w)
        print(f'  {k} {w:5}: life VDP {v:6.1f} Z80 {z:5.1f} | 4 bursts a tick: VDP {4*v/24:5.1f} Z80 {4*z/24:4.1f}')
ball = 2 * (ROW + COL) / Z
print(f'ball (2 OR sprites, all candidates): Z80 {ball:.2f} ms a tick each, 4 balls {4*ball:.2f}; patterns 4 (2 poses x 2 layers)')
# walk1's bombs (V: bomb1c's model on the arcade's walk)
ev = []
for ln in open(walk):
    m = re.match(r'bomb slot (\d+) from (\d+) .*?: (ground|hit|\?)(?: at (\d+))?.*?(?:freed at (\d+)|out of the camera at (\d+))', ln)
    if m: ev.append((int(m[2]), int(m[4]) if m[4] else None, int(m[5] or m[6]), m[3]))
T0, T1 = min(e[0] for e in ev), max(e[2] for e in ev)
fl, bu, pn = Counter(), Counter(), Counter()
for t in range(T0, T1 + 1):
    f = sum(1 for s, g, e, _ in ev if s <= t < (g if g is not None else e))
    b = [seq[t - g] for s, g, e, _ in ev if g is not None and g <= t < g + 23]
    fl[t], bu[t] = f, len(b)
    pn[t] = sum(pats[p] for p in set(b)) + (4 if f else 0)
ticks = T1 - T0 + 1; bt = [t for t in bu if bu[t]]
print(f'walk1 {len(ev)} bombs, ticks {T0}-{T1} ({ticks}): bombs at once max {max(fl[t]+bu[t] for t in fl)}, bursts at once max {max(bu.values())}')
print(f'  ticks with a burst {len(bt)}; with 2+ bursts {sum(1 for t in bt if bu[t] >= 2)}; a burst and a ball {sum(1 for t in bt if fl[t])}; a burst alone {sum(1 for t in bt if bu[t] == 1 and not fl[t])}')
print(f'  (A) pattern slots needed at once: max {max(pn.values())}; ticks over 8: {sum(1 for t in pn if pn[t] > 8)}, over 14: {sum(1 for t in pn if pn[t] > 14)}, over 26: {sum(1 for t in pn if pn[t] > 26)}')
for k in 'ABC':
    for w in ('walk', 'fight'):
        v, z = life(k, w)
        print(f'  walk1 average a tick, {k} {w:5}: VDP {len(bt) and v*sum(bu.values())/23/ticks:5.2f} ms, Z80 {z*sum(bu.values())/23/ticks + ball*sum(fl.values())/ticks:5.2f} ms')
