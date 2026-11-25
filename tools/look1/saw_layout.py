"""LOOK1 study script (2026-11-24), kept as the prototype of the converter step that a later step builds into tools/freelay.py and
tools/msxenemies.py: free layouts at a scale under a per-line cap profile (3 sprites at dy <= -32 from the thug's line, 4 below, the leap flat 3), the twin frames searched jointly.
Run from a tree that holds arcade/robocop.zip and build/ (git-ignored data) with this repository's tools/ on its path; the first
argument is that tree. Output goes to the paths given, never into the tree. Not part of the build.
"""
"""Free layouts for the chainsaw thug at a scale (default 100 %), cap sprites a line, nmax a picture; frames that the
arcade draws alike (1/2, 3/4, 5/6, 7/8, 9/10, 11/12, 13/14) share one layout (found on the pair's union of errors).
Writes a JSON of layouts. Read-only in MAIN: runs on the clone."""
import json, math, sys, time
from pathlib import Path
import numpy as np
R = Path(sys.argv[1]); sys.path.insert(0, str(R / "tools"))
import freelay, m27
import msxenemies as me
out = Path(sys.argv[2]); scale = float(sys.argv[3]); PROFILE = sys.argv[4] == "P"; cap = 4 if PROFILE else int(sys.argv[4]); nmax = int(sys.argv[5])
iters = int(sys.argv[6]); seeds = int(sys.argv[7]); variant = sys.argv[8]
frames = [int(x) for x in sys.argv[9].split(",")] if len(sys.argv) > 9 else list(range(1, 20))
if variant == "dark":           # the suit's highlight 683800 as the dark brown 211 (lightness), not the orange 421
    m27.TYPE_PEN_AS[0x09] = {11: {8: 13}}
elif variant == "free":         # no hand map, no banned entry: each pen its nearest by the converter's distance
    m27.TYPE_PEN_AS.pop(0x09, None); m27.TYPE_NEVER.pop(0x09, None)
A = lambda p: Path(R / p)
conv, ctx = me.m27_converter(A("arcade/robocop.zip"), A("build/arcade/maincpu.bin"), A("build/mame/stagepal2/frame_pal.bin"),
                             A("build/mame/stagepal2/frame_palx.bin"), A("build/conv/m27/pal2.pal"), 9, f"*{scale}" if scale != 1 else "")
conv.cap = cap
fs = me.frame_set(ctx["prog"], 9)
pics = {}
for k, at in enumerate(fs):
    img, ax, ay = me.picture(ctx["prog"], at, False, ctx["cells"])
    img, ax, ay = me.scaled(img, ax, ay, scale, ctx["arc"])
    pics[k + 1] = (img, ax, ay)
class FreeP(freelay.Free):
    """Free with a cap by line: 3 where the thug's lines meet RoboCop's chest band on the street (his dy <= -32: RoboCop's
    -48..-33 from his anchor hold 4-5 sprites in 226 of his 252 compositions), 4 below (RoboCop's lowest 32 lines hold
    at most 4, but for 6 compositions on -32..-17)."""
    def __init__(self, conv, img, cap=3, nmax=10, ay=0, not_dy=(), gun=None, flat=None):
        super().__init__(conv, img, 4, nmax, ay, not_dy, gun)
        self.capv = np.array([(flat if flat else (3 if (y - 32 - ay) <= -32 else 4)) for y in range(self.H + 64)])
        self.cap = self.capv
    def faults(self, boxes, own=None):
        own = self.owners(boxes) if own is None else own
        save = self.cap
        self.cap = 99
        out = super().faults(boxes, own)
        self.cap = save
        lines = np.zeros(self.H + 64, np.int32)
        for x, y, p in boxes:
            lines[max(0, y + 32):max(0, y + 48)] += 1 + p
        if (lines > self.capv).any():
            out.append("over the line profile")
        return out
def anneal_graded(F, start, iters, seed, allow_unc=False):
    """freelay.Free.anneal with the hard rules as graded penalties (a start over them can walk back within them)."""
    import random
    rnd = random.Random(seed)
    def score(boxes):
        own = F.owners(boxes)
        unc = int((F.m & (own < 0)).sum())
        lines = np.zeros(F.H + 64, np.int32)
        ys = {}
        for x, y, p in boxes:
            lines[max(0, y + 32):y + 48] += 1 + p
            ys[y] = ys.get(y, 0) + 1
        over = int(np.maximum(0, lines - F.cap).sum())
        n = sum(1 + p for _x, _y, p in boxes)
        hard = (max(0, n - F.nmax) + max(0, sum(p for *_, p in boxes) - freelay.PAIRS) + max(0, len(ys) - freelay.TMAX)
                + max(0, max(ys.values()) - freelay.BAND_BOXES) + len(F.not_y & set(ys)))
        err = F.error(boxes, own)
        return err + 6000.0 * unc + 150000.0 * over + 1e6 * hard, (allow_unc or unc == 0) and over == 0 and hard == 0, err + 6000.0 * unc
    cur = [tuple(b) for b in start]
    cs, cv, ce = score(cur)
    okf = lambda b: not [x for x in F.faults(b) if not (allow_unc and "in no box" in x)]
    best, beste = (list(cur), ce) if cv and okf(cur) else (None, float("inf"))
    t0 = max(1.0, ce * 0.03)
    for it in range(iters):
        T = t0 * (1 - it / iters) ** 2 + 1e-6
        nb = list(cur); mv = rnd.random(); i = rnd.randrange(len(nb))
        if mv < 0.50:
            d = rnd.choice((1, 1, 1, 2, 2, 3, 4, 5, 6, 8, 12)); x, y, p = nb[i]; r = rnd.random()
            if r < 0.4: x += rnd.choice((-d, d))
            elif r < 0.8: y += rnd.choice((-d, d))
            else: x += rnd.choice((-d, d)); y += rnd.choice((-d, d))
            nb[i] = (x, y, p)
        elif mv < 0.68:
            x, y, p = nb[i]; nb[i] = (x, y, 1 - p)
        elif mv < 0.80 and len(nb) > 1:
            j = rnd.randrange(len(nb)); nb[i], nb[j] = nb[j], nb[i]
        elif mv < 0.90 and len(nb) > 1:
            del nb[i]
        else:
            x, y, p = nb[i]
            nb.insert(rnd.randrange(len(nb) + 1), (x + rnd.choice((-16, -12, -8, 0, 8, 12, 16)), y + rnd.choice((-16, -12, -8, 0, 8, 12, 16)), 0))
        sc, v, e = score(nb)
        if sc <= cs or rnd.random() < math.exp(-(sc - cs) / T):
            cur, cs = nb, sc
            if v and e < beste and okf(nb):
                best, beste = list(nb), e
    return best, beste
def greedy(F):
    """A cover of every pixel by boxes, top-down: the topmost uncovered line, its leftmost uncovered pixel in 16 lines."""
    cov = np.zeros_like(F.m); boxes = []
    while (F.m & ~cov).any():
        ys, xs = np.nonzero(F.m & ~cov); y = int(ys.min())
        win = (F.m & ~cov)[y:y + 16]; x = int(np.nonzero(win.any(0))[0].min())
        boxes.append((x, y, 0)); cov[y:y + 16, x:x + 16] = True
    return boxes
twin = {1: 2, 3: 4, 5: 6, 7: 8, 9: 10, 11: 12, 13: 14}
def crop3(img):
    """The pixels no 3 boxes of 16 can hold on their line, left out (each line's best 3 intervals)."""
    from functools import lru_cache
    out = img.copy()
    for y in range(img.shape[0]):
        pos = [int(x) for x in np.nonzero(img[y] > 0)[0]]
        if not pos:
            continue
        @lru_cache(None)
        def f(i, k):
            if i >= len(pos) or k == 0:
                return (0, ())
            j = i
            while j < len(pos) and pos[j] < pos[i] + 16:
                j += 1
            a = f(i + 1, k)
            b = f(j, k - 1)
            b = (b[0] + j - i, (pos[i],) + b[1])
            return max(a, b)
        n, starts = f(0, 3)
        if n < len(pos):
            keep = np.zeros(img.shape[1], bool)
            for x0 in starts:
                keep[x0:x0 + 16] = True
            out[y][~keep] = 0
    return out
CROPPED = {}
if cap == 3 and not PROFILE:
    u = np.where(pics[11][0] > 0, pics[11][0], pics[12][0])     # (one crop for the twins: their union's)
    keep = crop3(u) > 0
    for g in (11, 12):
        img, ax, ay = pics[g]
        c = np.where(keep, img, 0).astype(img.dtype)
        CROPPED[g] = int(((img > 0) & (c == 0)).sum())
        pics[g] = (c, ax, ay)
    print("cropped pixels (3 boxes a line):", CROPPED)
res = json.loads(out.read_text()) if out.exists() else {}
class Joint:
    """Two pictures of one shape (the arcade's twins: only the chain differs) scored as one: a layout valid on both,
    its error the sum."""
    def __init__(self, Fs): self.Fs = Fs
for f in frames:
    if (str(f) in res and res[str(f)] is not None) or f in twin.values():
        continue
    group = [f] + ([twin[f]] if f in twin else [])
    fcap = 4 if f == 18 and cap == 3 else cap       # (the dead pose on the street: 4 boxes on his lowest 16 lines,
                                                    #  beside RoboCop's lowest band of 4: the motorcycle's rule)
    t0 = time.time()
    Fs = []
    for g in group:
        img, ax, ay = pics[g]
        Fs.append((FreeP if PROFILE else freelay.Free)(conv, img, cap=fcap, nmax=nmax, ay=ay, not_dy=m27.FREE_NOT_DY.get(9, ())))
    if PROFILE and f == 19:                          # (the leap, in the air: its lines meet any of RoboCop's: 3 everywhere)
        Fs = [FreeP(conv, pics[19][0], nmax=nmax, ay=pics[19][2], not_dy=m27.FREE_NOT_DY.get(9, ()), flat=3)]
    F = Fs[0]
    img, ax, ay = pics[f]
    if len(group) == 2:         # the twins' shapes: same size and anchor (checked)
        assert pics[group[1]][0].shape == img.shape and pics[group[1]][1:] == (ax, ay)
        # anneal on the union mask's picture: frame f, plus its twin's own pixels where f has none
        img2 = pics[group[1]][0]
        u = np.where(img > 0, img, img2)
        F = (FreeP if PROFILE else freelay.Free)(conv, u, cap=fcap, nmax=nmax, ay=ay, not_dy=m27.FREE_NOT_DY.get(9, ()))
    best = freelay.best_phase(conv, F, F.img, ay)
    if best is None:            # (no band phase within the rules: their boxes as one layer each, the valid one of least error)
        for o in range(16):
            bx = [(x, y, 0) for x, y, _p in freelay.band_boxes(conv.layout(F.img, ay + 1 - o))]
            if not F.faults(bx):
                e = F.error(bx)
                if best is None or e < best[1]:
                    best = (bx, e, o)
    import os
    if os.environ.get("SEED_JSON"):                 # (start from the better of the band phases and stored layouts that are valid here)
        for sj in os.environ["SEED_JSON"].split(","):
            prev = json.loads(Path(sj).read_text()).get(str(f))
            if prev:
                bx = [(ax + dx, ay + dy, p) for dx, dy, p in prev["rel"]]
                if not F.faults(bx):
                    e = F.error(bx) + 6000.0 * int((F.m & (F.owners(bx) < 0)).sum())
                    if best is None or e < best[1]:
                        best = (bx, e, -1)
    start = best[0] if best else greedy(F)
    be = F.error(start) if best else math.inf
    bl = start if best else None
    for sd in range(1, seeds + 1):
        lay, e = (F.anneal(bl, iters, sd) if bl is not None else anneal_graded(F, start, iters, sd, allow_unc=f in (11, 18) and fcap == 3))
        if lay is not None and e < be:
            bl, be = lay, e
    for g, Fg in zip(group, Fs):
        if bl is None:
            res[str(g)] = None; continue
        bad = Fg.faults(bl)
        res[str(g)] = dict(rel=[(x - ax, y - ay, p) for x, y, p in bl], err=Fg.error(bl), px=int(Fg.m.sum()), faults=bad,
                           nspr=freelay.nspr(bl), cropped=CROPPED.get(g, 0), cap=fcap)
    print(f"frames {group}: {None if bl is None else freelay.nspr(bl)} sprites, err/px {be / max(1, F.m.sum()):.0f}, faults {[res[str(g)] and res[str(g)]['faults'] for g in group]}, {time.time() - t0:.0f} s", flush=True)
    out.write_text(json.dumps(res))
