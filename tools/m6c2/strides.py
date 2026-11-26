"""M6c2 (decision 1): both robots' stride ticks in tools/boss6sim.py's model run on MAME's w2 (the model is exact
against w2: 2,516 of 2,516 ticks each, every stomp). Prints each robot's strides, the ticks on which both stride, and
how far $2C's nearest stride lies from each of $2A's.

usage: strides.py <tools dir> <w2 dir (trace.txt, sound.txt)>
"""
import sys, inspect, collections
sys.path.insert(0, sys.argv[1])
import boss6sim as B
cls = [c for _, c in inspect.getmembers(B, inspect.isclass) if hasattr(c, 'tick') and hasattr(c, 'gun_2c')][0]
log = []
orig = cls.tick
def tick(self, *a, **k):
    r = orig(self, *a, **k)
    log.append((self.kind, self.vx, self.x))
    return r
cls.tick = tick
import io, contextlib
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rc = B.run(B.Path(sys.argv[2]))
# group per robot: the n-th call of each kind is that robot's n-th tick
seq = collections.defaultdict(list)
for k, vx, x in log:
    seq[k].append((vx, x))
ks = sorted(seq)
print("kinds", [hex(k) for k in ks], "ticks", [len(seq[k]) for k in ks])
st = {k: [i for i, (vx, x) in enumerate(seq[k]) if vx] for k in ks}
for k in ks:
    s = st[k]
    print(hex(k), "strides", len(s), "first", s[:4], "gaps", sorted(collections.Counter(b - a for a, b in zip(s, s[1:])).items()))
a, c = set(st[ks[0]]), set(st[ks[1]])
n = min(len(seq[k]) for k in ks)
both = sorted(a & c); only = sorted((a ^ c))
print("same-tick strides", len(both), "strides of one alone", len(only), "first lone", only[:10])
import bisect
sc = sorted(st[ks[1]])
d = collections.Counter()
for t in st[ks[0]]:
    i = bisect.bisect_left(sc, t)
    best = min((abs(sc[j] - t), sc[j] - t) for j in (i - 1, i) if 0 <= j < len(sc))
    d[best[1]] += 1
print("$2A stride vs nearest $2C stride (ticks $2C - $2A):", sorted(d.items()))
