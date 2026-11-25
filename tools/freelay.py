#!/usr/bin/env python3
"""Free sprite layouts for an enemy's pictures (F5's b4d: the chainsaw thug $09, tools/m27.py FREE_LAYOUT).

tools/msxsprites.py's Converter.layout cuts a picture into bands of 16 lines that end on the object's line,
every box of a band on the band's lines. A picture whose lines are narrow but whose bands are wide (the
chainsaw thug at 75 %: a diagonal saw beside his body, no line wider than 32 px in his walk, yet bands of
44 px) needs 3 boxes abreast there, and at 3 sprites a line it has no OR pair left: one colour a 16-px line,
his orange jumpsuit, grey arm, orange gloves and dark saw averaged into dark brown and grey blocks.

A free layout places each 16 x 16 box at its own (dx, dy) from the object's position; a pixel is drawn by
the first box in the layout's order that covers it (the others' patterns leave it out, so no two boxes of
the picture draw one pixel and no OR happens across boxes); a box is one colour a line, or an OR pair
(Converter.box's own choice of each line, the pair counting 2 sprites on each of its 16 lines). The rules
are the band layout's: at most CAP (3) sprites on any line, so that RoboCop's 5 beside them stay within the
VDP's 8 and the line budget cuts only the enemy's pairs (msx/budget.asm counts each band's rows on its own
16 lines, bands of any dy, overlapping or not); at most NMAX (10) sprites, 8 pairs, 8 distinct dy (the
budget's bands), 4 boxes on one dy (tools/sprblob.py BAND_BOXES); and no box on a dy of tools/m27.py
FREE_NOT_DY: the engine moves an enemy a line up when one of its rows would have the sprite y 216 (the table's
end), so a frame with a row there would stand a line higher than its neighbours on the street (a jitter
between frames that the band layout, every band ending on the object's line, never had). The engine needs
nothing new.

The layouts are found once, on the conversion's own colour error (Converter.box's: weighted CIELAB, the
lightness guard, the lines' smoothing), and stored in tools/m27.py: the converter applies a stored layout
and checks it (apply_layout); it never searches. The search: Converter.layout's bands at each of the 16
phases (bands of 16 lines ending on the object's line, or 1-15 lines below it: the band grid that best fits
the frame), then simulated annealing from the best of them, with the rules as penalties so that it can
cross invalid layouts (it keeps the best valid one, never worse than its start).

The entries (cf3b, docs/CHARACTERS_FIRST.md): RoboCop's rows and two enemies whole can pass the sprite table's 32
entries by themselves, and then an enemy's pairs are cut. With --entries W the search also counts each sprite of
the picture, W times the band layout's error each, under a ceiling: no layout whose colour error passes the band
layout's own is ever kept (a layout with fewer sprites but a worse picture is a lost layer by another name). It
keeps the layout of fewest sprites, and of those the least error (each count searched from the last one's
layout, down while one is found; the comment lists each count's error). --ceiling F: the ceiling F times the band
layout's error (a study of what fewer sprites would cost: 1, the rule, by default). --gun LO,HI: at most 2 sprites on the lines
LO..HI from the object's line (RoboCop's gun band beside a thug on the street: room for a shot or a bullet).
With --stage1 the type is stage 1's (tools/msxenemies.py without --m27: the stage .pal given, both facings
stored, the facing to the left the mirror of the stored layout, dx -> -14 - dx), printed for msxenemies.py's
FREE_LAYOUT1 by (type, object palette): TYPE[:PAL].

usage: freelay.py <set .zip> <maincpu.bin> <pal.bin> <palx.bin> <stage .pal> TYPE*SCALE [--seeds N] [--iters N] [--frames A,B..]
                  [--entries W] [--ceiling F] [--gun LO,HI] [--stage1]
       prints the type's FREE_LAYOUT entry for tools/m27.py (a frame's best of the phases and N seeds), or with
       --stage1 its FREE_LAYOUT1 entry for tools/msxenemies.py
       freelay.py --full <set .zip> <maincpu.bin> <pal.bin> <palx.bin> <maps 2-7 .pal> TYPE OUT.json [--iters N] [--seeds N]
                  [--rounds N] [--coh C]: THUG1, a tools/m27.py FREE_FULL type's layouts at 100 % (full_main)
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import numpy as np

CAP = 3          # sprites on a line, at most (tools/msxenemies.py BOB_CAP)
NMAX = 10        # sprites in a picture (tools/msxenemies.py MAX_SPR)
TMAX = 8         # distinct dy (the budget's bands: tools/sprblob.py MAX_BANDS)
PAIRS = 8        # pairs (en_cut's 8 bits: tools/sprblob.py MAX_TAIL)
BAND_BOXES = 4   # boxes on one dy (tools/sprblob.py BAND_BOXES)
GUN_CAP = 2      # sprites on RoboCop's gun lines (--gun), at most


class Free:
    """A picture of pens (H x W, 0 transparent) and a Converter: layouts as lists of (x, y, pair) boxes in
    the picture's own coordinates."""

    def __init__(self, conv, img: np.ndarray, cap: int = CAP, nmax: int = NMAX, ay: int = 0, not_dy=(), gun=None,
                 low=None):
        self.c, self.img, self.cap, self.nmax = conv, img, cap, nmax
        self.ay0, self.low = ay, low                # (THUG1: each line's cap, capv)
        self.not_y = {ay + d for d in not_dy}       # (boxes' tops on these lines: tools/m27.py FREE_NOT_DY)
        self.gun = (ay + gun[0], ay + gun[1]) if gun else None  # (the picture's lines with at most GUN_CAP)
        self.H, self.W = img.shape
        self.m = img > 0
        self.cache: dict = {}

    @property
    def capv(self) -> np.ndarray:
        """Each line's cap (cap_lines: cap, or low's on the lowest lines), indexed by the picture's line + 32."""
        return cap_lines(self.H, self.ay0, self.cap, self.low)
    @capv.setter
    def capv(self, v) -> None:          # (LOOK1's prototypes set a profile array)
        self.cap = v

    def owners(self, boxes) -> np.ndarray:
        """Each pixel's box: the first in the layout's order that covers it (-1: none)."""
        own = np.full((self.H, self.W), -1, np.int32)
        for i, (x, y, _p) in enumerate(boxes):
            y0, x0, y1, x1 = max(0, y), max(0, x), min(self.H, y + 16), min(self.W, x + 16)
            if y0 < y1 and x0 < x1:
                sub = own[y0:y1, x0:x1]
                sub[(sub < 0) & self.m[y0:y1, x0:x1]] = i
        return own

    def box(self, b, own: np.ndarray, i: int):
        """Converter.box of box i over the pixels it owns (None: it owns none)."""
        x, y = b[0], b[1]
        part = np.where(own == i, self.img, 0).astype(self.img.dtype)
        y0, x0 = max(0, y), max(0, x)
        win = part[y0:max(y0, y + 16), x0:max(x0, x + 16)]
        key = (x, y, win.shape, win.tobytes())
        if key not in self.cache:
            self.cache[key] = self.c.box(part, x, y)
        return self.cache[key]

    def faults(self, boxes, own: np.ndarray | None = None) -> list[str]:
        """What breaks the rules (none: [])."""
        own = self.owners(boxes) if own is None else own
        out = []
        if (self.m & (own < 0)).any():
            out.append(f"{int((self.m & (own < 0)).sum())} pixels in no box")
        lines: dict[int, int] = {}
        ys: dict[int, int] = {}
        for x, y, p in boxes:
            for k in range(16):
                lines[y + k] = lines.get(y + k, 0) + 1 + p
            ys[y] = ys.get(y, 0) + 1
        capv = self.capv
        if lines and any(n > capv[min(max(k + 32, 0), len(capv) - 1)] for k, n in lines.items()):
            out.append(f"{max(lines.values())} sprites on a line")
        if self.gun and any(n > GUN_CAP for k, n in lines.items() if self.gun[0] <= k <= self.gun[1]):
            out.append(f"over {GUN_CAP} sprites on the gun lines")
        nspr = sum(1 + p for _x, _y, p in boxes)
        if nspr > self.nmax:
            out.append(f"{nspr} sprites")
        if sum(p for _x, _y, p in boxes) > PAIRS:
            out.append("over 8 pairs")
        if len(ys) > TMAX:
            out.append(f"{len(ys)} distinct dy")
        if ys and max(ys.values()) > BAND_BOXES:
            out.append(f"{max(ys.values())} boxes on one dy")
        if self.not_y & set(ys):
            out.append("a box on a dy the 216 rule moves (tools/m27.py FREE_NOT_DY)")
        for i, b in enumerate(boxes):
            bb = self.box(b, own, i)
            if bb is None:
                out.append(f"box {i} draws nothing")
            elif b[2] and not bb["has_b"]:
                out.append(f"box {i} is a pair with no line of two colours")
        return out

    def error(self, boxes, own: np.ndarray | None = None) -> float:
        """The layout's colour error (each box's lines, its pair's or its one layer's)."""
        own = self.owners(boxes) if own is None else own
        tot = 0.0
        for i, b in enumerate(boxes):
            bb = self.box(b, own, i)
            if bb is None:
                tot += 1e5
            elif b[2]:
                tot += bb["e_one"] - bb["gain"] if bb["has_b"] else bb["e_one"] + 1e5
            else:
                tot += bb["e_one"]
        return tot

    def anneal(self, start, iters: int = 40000, seed: int = 1, pen_px: float = 6000.0,
               pen_line: float = 150000.0, w_n: float = 0.0, ceil: float = math.inf):
        """Simulated annealing from the layout start: (the best valid layout found, its error). With w_n, each
        sprite costs w_n too, and the best is the valid layout of fewest sprites, then least error, whose error
        is within ceil (a layout over it costs 4 times its excess in the search and is never kept)."""
        rnd = random.Random(seed)
        gun = self.gun

        def score(boxes):
            own = self.owners(boxes)
            unc = int((self.m & (own < 0)).sum())
            lines = np.zeros(self.H + 64, np.int32)
            ys: dict[int, int] = {}
            for x, y, p in boxes:
                lines[max(0, y + 32):y + 48] += 1 + p
                ys[y] = ys.get(y, 0) + 1
            over = int(np.maximum(0, lines - self.capv).sum())
            if gun:
                over += int(np.maximum(0, lines[gun[0] + 32:gun[1] + 33] - GUN_CAP).sum())
            hard = (sum(1 + p for _x, _y, p in boxes) > self.nmax or sum(p for _x, _y, p in boxes) > PAIRS
                    or len(ys) > TMAX or max(ys.values()) > BAND_BOXES or bool(self.not_y & set(ys)))
            err = self.error(boxes, own)
            n = sum(1 + p for _x, _y, p in boxes)
            s = err + pen_px * unc + pen_line * over + (1e7 if hard else 0) + w_n * n + 4 * max(0.0, err - ceil)
            return s, unc == 0 and over == 0 and not hard and err <= ceil, (n if w_n else 0, err)

        cur = [tuple(b) for b in start]
        cs, cv, ce = score(cur)
        best, beste = (list(cur), ce) if cv and not self.faults(cur) else (None, (99, float("inf")))
        t0 = max(1.0, ce[1] * 0.03)
        for it in range(iters):
            T = t0 * (1 - it / iters) ** 2 + 1e-6
            nb = list(cur)
            mv = rnd.random()
            i = rnd.randrange(len(nb))
            if mv < 0.50:
                d = rnd.choice((1, 1, 1, 2, 2, 3, 4, 5, 6, 8, 12))
                x, y, p = nb[i]
                r = rnd.random()
                if r < 0.4:
                    x += rnd.choice((-d, d))
                elif r < 0.8:
                    y += rnd.choice((-d, d))
                else:
                    x += rnd.choice((-d, d))
                    y += rnd.choice((-d, d))
                nb[i] = (x, y, p)
            elif mv < 0.68:
                x, y, p = nb[i]
                nb[i] = (x, y, 1 - p)
            elif mv < 0.80 and len(nb) > 1:
                j = rnd.randrange(len(nb))
                nb[i], nb[j] = nb[j], nb[i]
            elif mv < 0.90 and len(nb) > 1:
                del nb[i]
            else:
                x, y, p = nb[i]
                nb.insert(rnd.randrange(len(nb) + 1), (x + rnd.choice((-16, -12, -8, 0, 8, 12, 16)),
                                                        y + rnd.choice((-16, -12, -8, 0, 8, 12, 16)), 0))
            s, v, e = score(nb)
            if s <= cs or rnd.random() < math.exp(-(s - cs) / T):
                cur, cs = nb, s
                if v and e < beste and not self.faults(nb):
                    best, beste = list(nb), e
        return best, beste[1]


def nspr(boxes) -> int:
    """A layout's sprites (a pair counts 2)."""
    return sum(1 + p for _x, _y, p in boxes)


def drops(boxes):
    """The layouts one step smaller: each pair as one layer, each box left out (the search's sure candidates)."""
    out = []
    for i, (x, y, p) in enumerate(boxes):
        if p:
            out.append(boxes[:i] + [(x, y, 0)] + boxes[i + 1:])
        out.append(boxes[:i] + boxes[i + 1:])
    return out


def mirrored(rel):
    """A stored layout (dx, dy, pair) for the other facing: the arcade's other facing is the mirror about the
    object's x (a pixel at dx at 1 - dx), so a box at dx goes to -14 - dx, in the same order."""
    return tuple((-14 - dx, dy, p) for dx, dy, p in rel)


def best_phase(conv, F: Free, img: np.ndarray, ay: int, w_n: float = 0.0, ceil: float = math.inf):
    """Converter.layout's bands at the 16 phases (the last band ending o lines below the object's line ay):
    (the valid one of least error, or with w_n of fewest sprites within ceil, then least error, as boxes, its
    error, o); None when none is valid."""
    best = None
    for o in range(16):
        boxes = band_boxes(conv.layout(img, ay + 1 - o))
        if F.faults(boxes):
            continue
        e = F.error(boxes)
        if w_n and e > ceil:
            continue
        key = (nspr(boxes) if w_n else 0, e)
        if best is None or key < best[3]:
            best = (boxes, e, o, key)
    return best[:3] if best else None


def band_boxes(lay) -> list[tuple[int, int, int]]:
    """A band layout (Converter.layout's) as a free one: its boxes in order, (x, y, pair)."""
    return [(b["x"], y, 1 if b["has_b"] else 0) for y, bs in lay for b in bs]


def apply_layout(conv, img: np.ndarray, boxes, what: str = "a picture", ay: int = 0, not_dy=(), cap=CAP, nmax: int = NMAX,
                 low=None):
    """A stored free layout made into Converter.layout's form, [(y, [box dicts])] by dy, each box over the
    pixels it owns (a box without a pair keeps its one-layer lines); SystemExit when it breaks a rule."""
    F = Free(conv, img, cap=cap, nmax=nmax, ay=ay, not_dy=not_dy, low=low)
    boxes = [tuple(b) for b in boxes]
    own = F.owners(boxes)
    bad = F.faults(boxes, own)
    if bad:
        raise SystemExit(f"{what}: its free layout breaks the rules: {'; '.join(bad)}")
    by_y: dict[int, list] = {}
    for i, b in enumerate(boxes):
        bb = dict(F.box(b, own, i))
        if not b[2]:
            bb.update({"A": bb["A1"], "cA": bb["cA1"], "B": np.zeros_like(bb["B"]), "cB": np.zeros_like(bb["cB"]),
                       "look": bb["look1"], "has_b": False, "gain": 0.0})
        by_y.setdefault(b[1], []).append(bb)
    return [(y, by_y[y]) for y in sorted(by_y)]


# ---- THUG1 (2026-11-24): pictures at 100 % that never lose a colour beside RoboCop (tools/m27.py FREE_FULL) ----
# RoboCop takes up to 5 sprites a line and 8 fit a line, so such a type takes at most 3 on every line (a pair counts 2).
# LOOK1's prototypes (tools/look1/) built in: the per-line cap (cap_lines), the frames the arcade draws alike searched as
# one layout (Group), the poses shown in a row searched together (search_full: a pixel the arcade keeps from one pose to
# the next costs w_coh when its colour changes), and the line colours chosen across poses at build time (coherent_lines).


UNC_COST = 20000.0   # (a crop frame's pixel left out, in the searches' error units)


def cap_lines(H: int, ay: int, cap, low=None) -> np.ndarray:
    """Each line's cap, indexed by the picture's line + 32 (the searches' line counts): cap on every line, or with
    low = (dy0, n), n on the lines from dy0 (from the object's line ay) down; (THUG3) low = (dy0, dy1, n), n on the lines
    dy0 to dy1 (a FREE_FULL entry's band: every frame without a low of its own). An array cap is taken as it is."""
    if isinstance(cap, np.ndarray):
        return cap
    v = np.full(H + 64, cap, np.int32)
    if low and len(low) == 3:
        v[max(0, ay + low[0] + 32):max(0, ay + low[1] + 33)] = low[2]
    elif low:
        v[max(0, ay + low[0] + 32):] = low[1]
    return v


def crop_lines(img: np.ndarray, k: int = 3, union: np.ndarray | None = None) -> np.ndarray:
    """The picture with the pixels that no k boxes of 16 abreast can hold on their line left out: each line keeps its
    best k intervals of 16 px (most pixels held), found on union's mask when given (so that twins keep the same ones)."""
    m = (union if union is not None else img) > 0
    out = img.copy()
    for y in range(img.shape[0]):
        pos = [int(x) for x in np.nonzero(m[y])[0]]
        n = len(pos)
        if not n:
            continue
        nxt = []
        for i in range(n):
            j = i
            while j < n and pos[j] < pos[i] + 16:
                j += 1
            nxt.append(j)
        best = [[(0, ())] * (k + 1) for _ in range(n + 1)]
        for i in range(n - 1, -1, -1):
            for j in range(1, k + 1):
                take = best[nxt[i]][j - 1]
                best[i][j] = max(best[i + 1][j], (take[0] + nxt[i] - i, (pos[i],) + take[1]))
        held, starts = best[0][k]
        if held < n:
            keep = np.zeros(img.shape[1], bool)
            for x0 in starts:
                keep[x0:x0 + 16] = True
            out[y][~keep] = 0
    return out


def look_of(F: Free, boxes, own: np.ndarray | None = None) -> np.ndarray:
    """A layout's look (MSX entries; 0 where nothing is drawn), each pixel its owner's."""
    own = F.owners(boxes) if own is None else own
    look = np.zeros((F.H, F.W), np.int32)
    for i, b in enumerate(boxes):
        bb = F.box(b, own, i)
        if bb is None:
            continue
        lk = bb["look"] if b[2] and bb["has_b"] else bb["look1"]
        x, y = b[0], b[1]
        y0, x0, y1, x1 = max(0, y), max(0, x), min(F.H, y + 16), min(F.W, x + 16)
        if y0 < y1 and x0 < x1:
            sub, src = look[y0:y1, x0:x1], lk[y0 - y:y1 - y, x0 - x:x1 - x]
            put = (sub == 0) & (src > 0)
            sub[put] = src[put]
    return look


def kept_ref(img_f, ax_f, ay_f, img_n, look_n, ax_n, ay_n):
    """The pixels of a pose that the arcade keeps in another shown next to it (aligned on the object's position: the
    same pen, drawn there on the MSX), and the other's look aligned on the pose's picture."""
    H, W = img_f.shape
    ref, pen = np.zeros((H, W), np.int32), np.zeros((H, W), img_f.dtype)
    dy, dx = ay_n - ay_f, ax_n - ax_f
    y0, y1, x0, x1 = max(0, -dy), min(H, img_n.shape[0] - dy), max(0, -dx), min(W, img_n.shape[1] - dx)
    if y0 < y1 and x0 < x1:
        ref[y0:y1, x0:x1] = look_n[y0 + dy:y1 + dy, x0 + dx:x1 + dx]
        pen[y0:y1, x0:x1] = img_n[y0 + dy:y1 + dy, x0 + dx:x1 + dx]
    return (img_f > 0) & (pen == img_f) & (ref > 0), ref


class Group:
    """Pictures of one shape and anchor searched as one layout (the arcade's twins: a chain's pixels differ), valid when
    valid on each, its error the sum of theirs. coh: [(member, kept mask, a neighbour pose's look aligned)] and pairs:
    [(member, member, kept mask)]: each kept pixel whose look differs costs w_coh."""

    def __init__(self, Fs, coh=(), w_coh: float = 0.0):
        self.Fs, self.coh, self.w_coh = Fs, list(coh), w_coh
        self.allow_unc = False      # (a crop frame's: its pixels in no box are left out, 6000 each)
        self.pairs = []
        if w_coh:
            for i in range(len(Fs)):
                for j in range(i + 1, len(Fs)):
                    a, b = Fs[i].img, Fs[j].img
                    self.pairs.append((i, j, (a > 0) & (a == b)))

    def faults(self, boxes) -> list[str]:
        out = []
        for F in self.Fs:
            out += [x for x in F.faults(boxes) if x not in out and not (self.allow_unc and x.endswith("pixels in no box"))]
        return out

    def parts(self, boxes):
        """(error, kept pixels whose colour changes, pixels in no box), summed over the members."""
        err, ch, unc, looks = 0.0, 0, 0, {}
        for k, F in enumerate(self.Fs):
            own = F.owners(boxes)
            unc += int((F.m & (own < 0)).sum())
            err += F.error(boxes, own)
            if self.w_coh:
                looks[k] = look_of(F, boxes, own)
        if self.w_coh:
            for k, kept, ref in self.coh:
                ch += int((kept & (looks[k] != ref) & (looks[k] > 0)).sum())
            for i, j, kept in self.pairs:
                ch += int((kept & (looks[i] != looks[j]) & (looks[i] > 0) & (looks[j] > 0)).sum())
        return err, ch, unc


    def value(self, boxes) -> float:
        """The searches' measure: error + w_coh x changes (+ 6000 a pixel left out, a crop frame's)."""
        err, ch, unc = self.parts(boxes)
        return err + self.w_coh * ch + (UNC_COST * unc if self.allow_unc else 0.0)


def anneal_group(G: Group, start, iters: int, seed: int):
    """Free.anneal for a Group, with the hard rules as graded penalties (a start over them can walk back within them):
    (the best valid layout found or None, its error + w_coh x its changes)."""
    rnd = random.Random(seed)
    F0 = G.Fs[0]
    for F in G.Fs:
        F.cache.clear()

    def score(boxes):
        lines = np.zeros(F0.H + 64, np.int32)
        ys: dict[int, int] = {}
        for x, y, p in boxes:
            lines[max(0, y + 32):max(0, y + 48)] += 1 + p
            ys[y] = ys.get(y, 0) + 1
        over = int(np.maximum(0, lines - F0.capv).sum())
        n = sum(1 + p for _x, _y, p in boxes)
        hard = (max(0, n - F0.nmax) + max(0, sum(p for _x, _y, p in boxes) - PAIRS) + max(0, len(ys) - TMAX)
                + max(0, max(ys.values(), default=0) - BAND_BOXES) + len(F0.not_y & set(ys)))
        err, ch, unc = G.parts(boxes)
        obj = err + G.w_coh * ch + (UNC_COST * unc if G.allow_unc else 0.0)
        return (obj + (0.0 if G.allow_unc else 6000.0 * unc) + 150000.0 * over + 1e6 * hard,
                (unc == 0 or G.allow_unc) and over == 0 and hard == 0, obj)

    cur = [tuple(b) for b in start]
    cs, cv, ce = score(cur)
    best, beste = (list(cur), ce) if cv and not G.faults(cur) else (None, math.inf)
    t0 = max(1.0, ce * 0.03)
    for it in range(iters):
        T = t0 * (1 - it / iters) ** 2 + 1e-6
        nb = list(cur)
        mv = rnd.random() if nb else 1.0
        i = rnd.randrange(len(nb)) if nb else 0
        if mv < 0.50:
            d = rnd.choice((1, 1, 1, 2, 2, 3, 4, 5, 6, 8, 12))
            x, y, p = nb[i]
            r = rnd.random()
            if r < 0.4:
                x += rnd.choice((-d, d))
            elif r < 0.8:
                y += rnd.choice((-d, d))
            else:
                x += rnd.choice((-d, d))
                y += rnd.choice((-d, d))
            nb[i] = (x, y, p)
        elif mv < 0.68:
            x, y, p = nb[i]
            nb[i] = (x, y, 1 - p)
        elif mv < 0.80 and len(nb) > 1:
            j = rnd.randrange(len(nb))
            nb[i], nb[j] = nb[j], nb[i]
        elif mv < 0.90 and len(nb) > 1:
            del nb[i]
        else:
            x, y, p = nb[i] if nb else (0, 0, 0)
            nb.insert(rnd.randrange(len(nb) + 1), (x + rnd.choice((-16, -12, -8, 0, 8, 12, 16)),
                                                    y + rnd.choice((-16, -12, -8, 0, 8, 12, 16)), 0))
        s, v, e = score(nb)
        if s <= cs or rnd.random() < math.exp(-(s - cs) / T):
            cur, cs = nb, s
            if v and e < beste and not G.faults(nb):
                best, beste = list(nb), e
    return best, beste


def greedy(F: Free):
    """A cover of every pixel by single boxes, top-down: the topmost uncovered line, its leftmost uncovered pixel
    in the 16 lines from it (a start for the graded search when no band phase is valid)."""
    cov, boxes = np.zeros_like(F.m), []
    while (F.m & ~cov).any():
        ys, _xs = np.nonzero(F.m & ~cov)
        y = int(ys.min())
        x = int(np.nonzero((F.m & ~cov)[y:y + 16].any(0))[0].min())
        boxes.append((x, y, 0))
        cov[y:y + 16, x:x + 16] = True
    return boxes


def row_order(rows, roots):
    """coherent_lines' (frame, reference) order: a breadth-first walk of the rows (the poses shown in a row) from the
    roots, each frame's reference the pose it was reached from."""
    adj: dict[int, list] = {}
    for a, b in rows:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    seen, out, q = set(roots), [], list(roots)
    while q:
        r = q.pop(0)
        for f in sorted(adj.get(r, ())):
            if f not in seen:
                seen.add(f)
                out.append((f, r))
                q.append(f)
    return out


def identical(pics) -> dict:
    """{frame: the first frame with the very same picture (shape, anchor, pens)} for the repeats."""
    out, ks = {}, sorted(pics)
    for i, f in enumerate(ks):
        for g in ks[:i]:
            if g not in out and pics[g][1:] == pics[f][1:] and pics[g][0].shape == pics[f][0].shape \
                    and (pics[g][0] == pics[f][0]).all():
                out[f] = g
                break
    return out


def full_pictures(pics, spec, layouts=None) -> dict:
    """{frame: (pens, ax, ay, pixels left out)}: with layouts ({frame: rel boxes}), a frame of spec's crop (its lines
    need more boxes of 16 than the cap) keeps only the pixels its layout's boxes cover."""
    out = {}
    for f, (img, ax, ay) in pics.items():
        c = img
        if layouts is not None and f in spec.get("crop", {}):
            cov = np.zeros(img.shape, bool)
            for dx, dy, _p in layouts[f]:
                x, y = ax + dx, ay + dy
                cov[max(0, y):max(0, y + 16), max(0, x):max(0, x + 16)] = True
            c = np.where(cov, img, 0).astype(img.dtype)
        out[f] = (c, ax, ay, int(((img > 0) & (c == 0)).sum()))
    return out


def search_full(conv, pics, spec, not_dy=(), iters: int = 30000, seeds: int = 3, rounds: int = 2, c_coh: float = 3.0,
                log=print):
    """THUG1's search of a type's layouts at 100 % (spec: its tools/m27.py FREE_FULL entry; pics {frame: (pens, ax,
    ay)}). 1. Each group (spec's twins; a repeated picture takes its first's layout) searched as one under the per-line
    cap, from the best valid band phase (or a greedy cover), seeds x iters. 2. Rounds over the poses shown in a row
    (spec's rows): each group searched again with its neighbours' looks fixed, a kept pixel whose colour changes costing
    c_coh x the type's mean error a pixel, from its layout and its neighbours' (when valid here); its layout changes
    only when its part of the rows' sum (errors + changes) falls. Returns ({frame: rel boxes}, {frame: stats})."""
    import time
    cap, nmax, low = spec["cap"], spec["nmax"], spec.get("low", {})
    fp = full_pictures(pics, spec)
    same = identical(pics)
    rep = lambda f: same.get(f, f)
    twin = {}
    for a, b in spec.get("twins", ()):
        twin[a], twin[b] = b, a
    groups, done = [], set(same)
    for f in sorted(pics):
        if f not in done:
            g = (f,) + ((twin[f],) if f in twin and twin[f] not in done else ())
            done.update(g)
            groups.append(g)
    Fs = {f: Free(conv, fp[f][0], cap=cap, nmax=nmax, ay=fp[f][2], not_dy=not_dy, low=low.get(f, spec.get("band"))) for f in pics if f not in same}
    gi = {f: g for g in groups for f in g}
    lay: dict = {}
    crop = spec.get("crop", {})

    def mkG(g, coh=(), w=0.0):
        G = Group([Fs[f] for f in g], coh, w)
        G.allow_unc = any(f in crop for f in g)
        return G

    def starts(g):
        img, _ax, ay, _l = fp[g[0]]
        u = img
        for h in g[1:]:
            u = np.where(u > 0, u, fp[h][0])
        G, cands = mkG(g), []
        for o in range(16):
            bx = band_boxes(conv.layout(u, ay + 1 - o))
            for b in (bx, [(x, y, 0) for x, y, _p in bx]):
                if not G.faults(b):
                    cands.append((G.value(b), b))
        return min(cands)[1] if cands else greedy(Free(conv, crop_lines(u, cap) if G.allow_unc else u, cap=cap, nmax=nmax, ay=ay))

    t0 = time.time()
    for g in groups:
        G = mkG(g)
        st = starts(g)
        best, be = (st, G.value(st)) if not G.faults(st) else (None, math.inf)
        for sd in range(1, seeds + 1):
            b, e = anneal_group(G, best or st, iters, sd)
            if b is not None and e < be:
                best, be = b, e
        if best is None:
            raise SystemExit(f"frames {g}: no layout within the rules")
        lay[g] = best
        log(f"frames {g}: {nspr(best)} sprites, error/px {be / sum(int(Fs[f].m.sum()) for f in g):.0f}, {time.time() - t0:.0f} s")
    px = sum(int(Fs[f].m.sum()) for g in groups for f in g)
    w = c_coh * sum(Group([Fs[f] for f in g]).parts(lay[g])[0] for g in groups) / px
    rows = spec.get("rows", ())

    def look_f(f):
        f = rep(f)
        return look_of(Fs[f], lay[gi[f]])

    def coh_for(g):
        out = []
        for k, f in enumerate(g):
            for a, b in rows:
                n = b if a == f else a if b == f else None
                if n is None or gi[rep(n)] == g:
                    continue
                nf = rep(n)
                kept, ref = kept_ref(fp[f][0], fp[f][1], fp[f][2], fp[nf][0], look_f(nf), fp[nf][1], fp[nf][2])
                out.append((k, kept, ref))
        return out

    def total():
        err = sum(Group([Fs[f] for f in g]).parts(lay[g])[0] for g in groups)
        ch = 0
        for a, b in rows:
            a, b = rep(a), rep(b)
            if a != b:
                kept, ref = kept_ref(fp[a][0], fp[a][1], fp[a][2], fp[b][0], look_f(b), fp[b][1], fp[b][2])
                la = look_f(a)
                ch += int((kept & (la != ref) & (la > 0)).sum())
        return err, ch

    e, c = total()
    log(f"w_coh {w:.0f} (x{c_coh}); before the rows: error {e:.0f}, changes {c}")
    for rd in range(rounds):
        for g in groups:
            coh = coh_for(g)
            if not coh:
                continue
            G = mkG(g, coh, w)
            cur = G.value(lay[g])
            cands = [lay[g]]
            for _k, f in enumerate(g):
                for a, b in rows:
                    n = b if a == f else a if b == f else None
                    if n is not None and gi[rep(n)] != g:
                        nf = rep(n)
                        dx, dy = fp[f][1] - fp[nf][1], fp[f][2] - fp[nf][2]
                        cand = [(x + dx, y + dy, p) for x, y, p in lay[gi[nf]]]
                        if not G.faults(cand):
                            cands.append(cand)
            best, be = None, cur
            for j, st in enumerate(cands[:3]):
                b, e2 = anneal_group(G, st, iters, 100 * (rd + 1) + j)
                if b is not None and e2 < be - 1e-6:
                    best, be = b, e2
            if best is not None:
                lay[g] = best
            log(f"round {rd + 1} frames {g}: {cur:.0f} -> {be:.0f}{'' if best is not None else ' (kept)'}, {time.time() - t0:.0f} s")
        e, c = total()
        log(f"round {rd + 1}: error {e:.0f}, changes {c}")
    rel, stats = {}, {}
    for f in sorted(pics):
        r = rep(f)
        img, ax, ay, lost = fp[r]
        boxes = lay[gi[r]]
        rel[f] = tuple((x - ax, y - ay, p) for x, y, p in boxes)
        lines: dict[int, int] = {}
        for x, y, p in boxes:
            for k in range(16):
                lines[y + k] = lines.get(y + k, 0) + 1 + p
        stats[f] = dict(error=round(Fs[r].error(boxes)), px=int(Fs[r].m.sum()), lost=int((Fs[r].m & (Fs[r].owners(boxes) < 0)).sum()),
                        sprites=nspr(boxes),
                        line=max(lines.values()))
    return rel, stats


def coherent_lines(conv, out: dict, order, tol: float) -> int:
    """LOOK1's line colours chosen across poses (tools/look1/saw_coh.py) at build time: for each (frame, reference) of
    order, in order, a box line of one colour whose pixels the arcade keeps from the reference pose (aligned on the
    object's position: the same pen, drawn there) takes the colour the reference shows on most of them, when that costs
    at most tol more of the line's own error (the converter's distances); entry 15 is never taken so. out: {frame:
    dict(lay, img, ax, ay)}; the layouts' box dicts get their line colours and looks changed (patterns unchanged).
    Returns the lines recoloured."""
    from collections import Counter

    def looks(o):
        look = np.zeros(o["img"].shape, np.int32)
        for y, bs in o["lay"]:
            for b in bs:
                x, lk = b["x"], b["look"]
                y0, x0, y1, x1 = max(0, y), max(0, x), min(look.shape[0], y + 16), min(look.shape[1], x + 16)
                if y0 < y1 and x0 < x1:
                    sub, src = look[y0:y1, x0:x1], lk[y0 - y:y1 - y, x0 - x:x1 - x]
                    put = (sub == 0) & (src > 0)
                    sub[put] = src[put]
        return look

    n = 0
    for f, r in order:
        o, ref = out[f], out[r]
        rl, ra, img = looks(ref), ref["img"], o["img"]
        dy, dx = ref["ay"] - o["ay"], ref["ax"] - o["ax"]
        for y, bs in o["lay"]:
            for b in bs:
                for k in range(16):
                    yy = y + k
                    if (b["has_b"] and b["cB"][k]) or not 0 <= yy < img.shape[0]:
                        continue                    # (a line of two colours: kept)
                    xs = [b["x"] + c for c in range(16) if b["look"][k, c] and 0 <= b["x"] + c < img.shape[1]]
                    if not xs:
                        continue
                    c0 = int(b["look"][k, xs[0] - b["x"]])
                    kept = [int(rl[yy + dy, x + dx]) for x in xs if 0 <= yy + dy < ra.shape[0] and 0 <= x + dx < ra.shape[1]
                            and ra[yy + dy, x + dx] and ra[yy + dy, x + dx] == img[yy, x] and rl[yy + dy, x + dx]]
                    if not kept:
                        continue
                    cr = Counter(kept).most_common(1)[0][0]
                    if cr in (c0, 15):
                        continue
                    pens = np.array([int(img[yy, x]) for x in xs])
                    if conv.dpen[pens, cr].sum() <= conv.dpen[pens, c0].sum() * (1 + tol):
                        for key in ("cA", "cA1", "look", "look1"):
                            if key in b:
                                b[key] = np.array(b[key])
                        b["cA"][k] = cr
                        if int(b["cA1"][k]) == c0:
                            b["cA1"][k] = cr
                            b["look1"][k][b["look1"][k] == c0] = cr
                        b["look"][k][b["look"][k] > 0] = cr
                        n += 1
    return n


def full_layouts(conv, pics: dict, spec: dict, not_dy=(), what: str = "a type") -> dict:
    """A type's pictures at 100 % from its tools/m27.py FREE_FULL entry (THUG1), for tools/msxenemies.py: pics {frame:
    (pens, ax, ay)}; each frame cut where spec's crop says, its stored layout applied under spec's cap a line and nmax
    a picture (apply_layout's checks), the line colours chosen across poses (coherent_lines along spec's rows from its
    roots); a repeated picture shares its first's. Returns {frame: dict(lay, img (the pens drawn), ax, ay, lost)}."""
    fp, same, out = full_pictures(pics, spec, spec["layouts"]), identical(pics), {}
    for f in sorted(pics):
        if f in same:
            continue
        img, ax, ay, lost = fp[f]
        rel = spec["layouts"].get(f)
        if rel is None:
            raise SystemExit(f"{what} frame {f}: no FREE_FULL layout (tools/freelay.py --full)")
        lay = apply_layout(conv, img, [(ax + dx, ay + dy, p) for dx, dy, p in rel], f"{what} frame {f}", ay, not_dy,
                           cap=spec["cap"], nmax=spec["nmax"], low=spec.get("low", {}).get(f, spec.get("band")))
        out[f] = dict(lay=lay, img=img, ax=ax, ay=ay, lost=lost)
    coherent_lines(conv, out, [(f, r) for f, r in row_order(spec.get("rows", ()), spec.get("roots", ())) if f not in same],
                   spec.get("tol", 0.15))
    for f, g in same.items():
        out[f] = out[g]
    return out


def full_main(argv: list[str]) -> int:
    """freelay.py --full <set .zip> <maincpu.bin> <pal.bin> <palx.bin> <maps 2-7 .pal> TYPE OUT.json [--iters N]
    [--seeds N] [--rounds N] [--coh C]: search_full for a tools/m27.py FREE_FULL type; writes OUT.json and prints the
    entry's layouts for tools/m27.py."""
    import json
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import m27
    import msxenemies as me
    a = [x for x in argv[1:] if x != "--full"]
    opts = dict(iters=30000, seeds=3, rounds=2, coh=3.0)
    for k in list(opts):
        if f"--{k}" in a:
            i = a.index(f"--{k}")
            opts[k] = type(opts[k])(a[i + 1])
            del a[i:i + 2]
    set_zip, maincpu, pal, palx, pal2, typ, out = a[:7]
    typ = int(typ, 16)
    conv, ctx = me.m27_converter(Path(set_zip), Path(maincpu), Path(pal), Path(palx), Path(pal2), typ, "")
    _t, opal, _p, face, _s, _own = me.en2_spec(ctx["prog"], f"{typ:02x}")
    pics = {k + 1: me.picture(ctx["prog"], at, bool(face), ctx["cells"], opal, None)
            for k, at in enumerate(me.frame_set(ctx["prog"], typ))}
    rel, stats = search_full(conv, pics, m27.FREE_FULL[typ], m27.FREE_NOT_DY.get(typ, ()), opts["iters"], opts["seeds"],
                             opts["rounds"], opts["coh"], log=lambda s: print(s, flush=True))
    Path(out).write_text(json.dumps(dict(layouts={str(f): r for f, r in rel.items()}, stats={str(f): s for f, s in stats.items()},
                                         opts=opts)))
    for f in sorted(rel):
        s = stats[f]
        print(f"            {f}: {rel[f]},    # {s['sprites']} sprites, {s['line']} a line, error {s['error']}"
              + (f", {s['lost']} px left out" if s["lost"] else ""))
    return 0


def main(argv: list[str]) -> int:
    seeds, iters, only, w, gun, cf = 3, 40000, None, 0.0, None, 1.0
    argv = list(argv)
    stage1 = "--stage1" in argv
    argv = [a for a in argv if a != "--stage1"]
    for opt in ("--seeds", "--iters", "--frames", "--entries", "--gun", "--ceiling"):
        if opt in argv[:-1]:
            i = argv.index(opt)
            v = argv[i + 1]
            argv = argv[:i] + argv[i + 2:]
            if opt == "--seeds":
                seeds = int(v)
            elif opt == "--iters":
                iters = int(v)
            elif opt == "--entries":
                w = float(v)
            elif opt == "--ceiling":
                cf = float(v)
            elif opt == "--gun":
                gun = tuple(int(x) for x in v.split(","))
            else:
                only = {int(x) for x in v.split(",")}
    if len(argv) != 7:
        print(__doc__.strip().splitlines()[-4], file=sys.stderr)
        return 2
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import m27
    import msxenemies as me
    t, _, s = argv[6].partition("*")
    if stage1:
        t, _, pal = t.partition(":")
        typ, opal = int(t, 16), int(pal) if pal else me.OBJ_PALETTE
        conv, ctx = me.stage1_converter(*(Path(a) for a in argv[1:6]), typ, opal)
        not_dy, scale = me.FREE_NOT_DY1.get(typ, ()), 1.0
        print(f"    (0x{typ:02X}, {opal}): {{    # tools/freelay.py --stage1 --entries {w:g}{f' --gun {gun[0]},{gun[1]}' if gun else ''}: "
              f"the best of 16 phases, then {seeds} seeds of {iters} steps")
    else:
        typ, scale = int(t, 16), float(s) if s else 1.0
        conv, ctx = me.m27_converter(*(Path(a) for a in argv[1:6]), typ, f"*{scale}" if s else "")
        not_dy = m27.FREE_NOT_DY.get(typ, ())
        print(f"    0x{typ:02X}: {{                # tools/freelay.py: the best of 16 phases, then {seeds} seeds of {iters} steps")
    for k, at in enumerate(me.frame_set(ctx["prog"], typ)):
        if only and k + 1 not in only:
            continue
        if stage1:
            img, ax, ay = me.picture(ctx["prog"], at, False, ctx["cells"], opal)
        else:
            img, ax, ay = me.picture(ctx["prog"], at, False, ctx["cells"])
            img, ax, ay = me.scaled(img, ax, ay, scale, ctx["arc"])
        F = Free(conv, img, ay=ay, not_dy=not_dy, gun=gun)
        b0 = band_boxes(conv.layout(img, ay + 1))
        e0, n0 = F.error(b0), nspr(b0)
        ceil = e0 * cf if w else math.inf
        start = best_phase(conv, F, img, ay, 1.0 if w else 0.0, ceil)
        if w and start is not None and not F.faults(b0) and nspr(start[0]) > n0:
            start = (b0, e0, 0)             # (never more sprites than the band layout)
        if start is None:                   # (no band phase within the rules: the search starts from the band layout)
            start = (b0, e0, 0)
        best, be, o = start
        how = f"phase {o}"
        if not w:                           # (b4d's search: the colour error alone)
            for sd in range(1, seeds + 1):
                lay, e = F.anneal(best, iters, sd)
                if lay is not None and e < be:
                    best, be, how = lay, e, f"phase {o}, annealed (seed {sd})"
        else:                               # (the entries: fewest sprites within the ceiling, then least error;
            if F.faults(best) or be > ceil: #  each count from the last one's layout, while one is found)
                best, be = None, math.inf
            nt = min(n0, NMAX) if best is None else nspr(best) - 1
            seed_from, levels = start[0], ([] if best is None else [(nspr(best), round(be))])
            while nt >= 1:
                F.nmax = nt
                got = None
                for cand in drops(seed_from):       # (the last layout less a pair or a box: never worse than
                    if nspr(cand) <= nt and not F.faults(cand):     # the budget's own cut, least gain first)
                        e = F.error(cand)
                        if e <= ceil and (got is None or e < got[1]):
                            got = (cand, e, 0)
                for sd in range(1, seeds + 1):
                    lay, e = F.anneal(got[0] if got else seed_from, iters, sd, ceil=ceil)
                    if lay is not None and (got is None or e < got[1]):
                        got = (lay, e, sd)
                if got is None:
                    break
                best, be, how = got[0], got[1], (f"phase {o}, annealed to {nt} sprites (seed {got[2]})" if got[2] else
                                                  f"phase {o}, {nt} sprites: a pair or box less")
                seed_from, nt = got[0], nspr(got[0]) - 1
                levels.append((nspr(got[0]), round(got[1])))
            F.nmax = NMAX
            if best is None:
                best, be = b0, e0
            if len(levels) > 1:
                how += "; by sprites " + ", ".join(f"{n}: {e}" for n, e in levels)
        if F.faults(best) or be > ceil:
            print(f"        # frame {k + 1}: no layout within the rules and the ceiling ({'; '.join(F.faults(best))})")
            continue
        rel = tuple((x - ax, y - ay, p) for x, y, p in best)
        note = ""
        if stage1:                          # (the other facing: the stored layout mirrored, its own error)
            imgf, axf, ayf = me.picture(ctx["prog"], at, True, ctx["cells"], opal)
            Ff = Free(conv, imgf, ay=ayf, not_dy=not_dy, gun=gun)
            bf = band_boxes(conv.layout(imgf, ayf + 1))
            lf = [(axf + dx, ayf + dy, p) for dx, dy, p in mirrored(rel)]
            ff = Ff.faults(lf)
            note = f"; facing left {round(Ff.error(bf))} -> {round(Ff.error(lf))}{' FAULT ' + '; '.join(ff) if ff else ''}"
        print(f"        {k + 1}: {rel},    # error {round(e0)} -> {round(be)}, sprites {n0} -> {nspr(best)}: {how}{note}", flush=True)
    print("    },")
    return 0


if __name__ == "__main__":
    sys.exit(full_main(sys.argv) if "--full" in sys.argv else main(sys.argv))
