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

    def __init__(self, conv, img: np.ndarray, cap: int = CAP, nmax: int = NMAX, ay: int = 0, not_dy=(), gun=None):
        self.c, self.img, self.cap, self.nmax = conv, img, cap, nmax
        self.not_y = {ay + d for d in not_dy}       # (boxes' tops on these lines: tools/m27.py FREE_NOT_DY)
        self.gun = (ay + gun[0], ay + gun[1]) if gun else None  # (the picture's lines with at most GUN_CAP)
        self.H, self.W = img.shape
        self.m = img > 0
        self.cache: dict = {}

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
        if lines and max(lines.values()) > self.cap:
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
            over = int(np.maximum(0, lines - self.cap).sum())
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


def apply_layout(conv, img: np.ndarray, boxes, what: str = "a picture", ay: int = 0, not_dy=()):
    """A stored free layout made into Converter.layout's form, [(y, [box dicts])] by dy, each box over the
    pixels it owns (a box without a pair keeps its one-layer lines); SystemExit when it breaks a rule."""
    F = Free(conv, img, ay=ay, not_dy=not_dy)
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
    sys.exit(main(sys.argv))
