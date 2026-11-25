"""LOOK1 study script (2026-11-24), kept as the prototype of the converter step that a later step builds into tools/freelay.py and
tools/msxenemies.py: line colours chosen across poses: a line the arcade keeps from the pose before takes that pose's colour when the line's own error grows by at most TOL.
Run from a tree that holds arcade/robocop.zip and build/ (git-ignored data) with this repository's tools/ on its path; the first
argument is that tree. Output goes to the paths given, never into the tree. Not part of the build.
"""
"""A study of line colours chosen across frames shown in a row: after the layouts, a one-colour box line whose pixels
the arcade keeps from the previous pose (aligned on the object's position) takes the colour that pose shows there when
that costs at most TOL more of the line's own colour error (the converter's distance). Writes a looks npz as
py/evalprop.py does (its lines and arcade pictures copied), so that evalprop's measures can be re-run on it."""
import json, sys
from collections import Counter
from pathlib import Path
import numpy as np
R = Path(sys.argv[1]); sys.path.insert(0, str(R / "tools"))
import freelay, m27
import msxenemies as me
lay, variant, src_npz, out_npz, TOL = Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]), Path(sys.argv[5]), float(sys.argv[6])
if variant == "dark":
    m27.TYPE_PEN_AS[0x09] = {11: {8: 13}}
A = lambda p: Path(R / p)
conv, ctx = me.m27_converter(A("arcade/robocop.zip"), A("build/arcade/maincpu.bin"), A("build/mame/stagepal2/frame_pal.bin"),
                             A("build/mame/stagepal2/frame_palx.bin"), A("build/conv/m27/pal2.pal"), 9, "")
L = json.loads(lay.read_text())
src = dict(np.load(src_npz))
order = [(3, 1), (4, 1), (5, 3), (6, 3), (7, 5), (8, 5), (13, 11), (14, 12), (9, 11), (10, 12)]
changed_lines = 0
for f, r in order:
    look, full = src[f"look{f}"].copy(), src[f"arc{f}"]
    ax, ay = src[f"anchor{f}"]
    rl, ra = src[f"look{r}"], src[f"arc{r}"]; rax, ray = src[f"anchor{r}"]
    boxes = [(ax + dx, ay + dy, p) for dx, dy, p in L[str(f)]["rel"]]
    F = freelay.Free(conv, np.where(look > 0, full, 0).astype(full.dtype), cap=99, nmax=99, ay=ay)
    own = F.owners(boxes)
    dy, dx = ray - ay, rax - ax
    for i, b in enumerate(boxes):
        bb = F.box(b, own, i)
        if bb is None:
            continue
        paired = b[2] and bb["has_b"]
        for k in range(16):
            y = b[1] + k
            if not 0 <= y < look.shape[0]:
                continue
            if paired and bb["cB"][k]:
                continue                                    # (a line of two colours: kept)
            xs = [x for x in range(b[0], b[0] + 16) if 0 <= x < look.shape[1] and own[y, x] == i and look[y, x]]
            if not xs:
                continue
            c = int(look[y, xs[0]])
            kept = []
            for x in xs:
                yy, xx = y + dy, x + dx
                if 0 <= yy < ra.shape[0] and 0 <= xx < ra.shape[1] and ra[yy, xx] and ra[yy, xx] == full[y, x] and rl[yy, xx]:
                    kept.append(int(rl[yy, xx]))
            if not kept:
                continue
            cr = Counter(kept).most_common(1)[0][0]
            if cr == c or cr == 15:
                continue
            pens = np.array([full[y, x] for x in xs])
            e_own, e_ref = float(conv.dpen[pens, c].sum()), float(conv.dpen[pens, cr].sum())
            if e_ref <= e_own * (1 + TOL):
                for x in xs:
                    look[y, x] = cr
                changed_lines += 1
    src[f"look{f}"] = look
print("lines recoloured", changed_lines)
np.savez_compressed(out_npz, **src)
