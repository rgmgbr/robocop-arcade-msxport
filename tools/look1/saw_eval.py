"""LOOK1 study script (2026-11-24), kept as the prototype of the converter step that a later step builds into tools/freelay.py and
tools/msxenemies.py: builds a variant's pictures from a layout JSON and measures them (dE76, lightness, hue, coherence of the pairs shown in a row); the study's variants: dark = 211, rust = 321 for the suit's highlight.
Run from a tree that holds arcade/robocop.zip and build/ (git-ignored data) with this repository's tools/ on its path; the first
argument is that tree. Output goes to the paths given, never into the tree. Not part of the build.
"""
"""Builds the proposal's pictures from a layout JSON (py/lay100.py) and measures them as py/today.py measures today's:
dE76 as shown against the arcade at the same scale, |dL| > 20, hue turns, the frame-to-frame coherence, sprites a
line and a picture. Saves an npz of looks for the preview."""
import json, sys
from pathlib import Path
import numpy as np
R = Path(sys.argv[1]); sys.path.insert(0, str(R / "tools"))
import freelay, m27
import msxenemies as me
from msxlevel import lab
lay_json, variant, out_npz = Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
scale = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
if variant == "dark":
    m27.TYPE_PEN_AS[0x09] = {11: {8: 13}}
elif variant == "rust":
    m27.TYPE_PEN_AS[0x09] = {11: {8: 2}}
elif variant == "free":
    m27.TYPE_PEN_AS.pop(0x09, None); m27.TYPE_NEVER.pop(0x09, None)
A = lambda p: Path(R / p)
conv, ctx = me.m27_converter(A("arcade/robocop.zip"), A("build/arcade/maincpu.bin"), A("build/mame/stagepal2/frame_pal.bin"),
                             A("build/mame/stagepal2/frame_palx.bin"), A("build/conv/m27/pal2.pal"), 9, f"*{scale}" if scale != 1 else "")
conv2, base = me.base_converter(ctx["arc"], A("build/conv/m27/pal2.pal").read_bytes(), True)
shown = base["shown"].astype(np.float64); arc = ctx["arc"]
L = json.loads(lay_json.read_text()) if lay_json.name != "STORED" else {str(f): dict(rel=r) for f, r in m27.FREE_LAYOUT[9].items()}
def hue(l): return np.degrees(np.arctan2(l[..., 2], l[..., 1]))
looks, tot = {}, dict(px=0, de=0.0, dl20=0, h45=0, lost=0, arcpx=0)
npz = {}
for k, at in enumerate(me.frame_set(ctx["prog"], 9)):
    f = k + 1
    img, ax, ay = me.picture(ctx["prog"], at, False, ctx["cells"])
    full, fx, fy = me.scaled(img, ax, ay, scale, arc)
    if L.get(str(f)) is None:
        print(f"frame {f:2d}: no layout"); continue
    rel = L[str(f)]["rel"]
    boxes = [(fx + dx, fy + dy, p) for dx, dy, p in rel]
    F = freelay.Free(conv, full, cap=99, nmax=99, ay=fy)
    own = F.owners(boxes)
    cov = own >= 0
    work = np.where(cov, full, 0).astype(full.dtype)        # (pixels no box covers: cropped)
    Fw = freelay.Free(conv, work, cap=99, nmax=99, ay=fy)
    ownw = Fw.owners(boxes)
    look = np.zeros_like(full)
    lines = {}
    for i, b in enumerate(boxes):
        bb = Fw.box(b, ownw, i)
        if bb is None:
            continue
        lk = bb["look"] if b[2] and bb["has_b"] else bb["look1"]
        x, y = b[0], b[1]
        for r in range(16):
            for c in range(16):
                yy, xx = y + r, x + c
                if 0 <= yy < look.shape[0] and 0 <= xx < look.shape[1] and lk[r, c] and not look[yy, xx]:
                    look[yy, xx] = lk[r, c]
        for r in range(16):
            lines[y + r - fy] = lines.get(y + r - fy, 0) + 1 + b[2]
    looks[f] = (look, fx, fy, full)
    npz[f"look{f}"] = look; npz[f"arc{f}"] = full; npz[f"anchor{f}"] = np.array((fx, fy))
    npz[f"lines{f}"] = np.array(sorted(lines.items()), np.int32).reshape(-1, 2)
    both = (look > 0) & (full > 0)
    la = lab(arc[256 + full[both].astype(int)].astype(np.float64)); lm = lab(shown[look[both]])
    de = np.sqrt(((la - lm) ** 2).sum(-1)); dl = np.abs(la[:, 0] - lm[:, 0])
    c1, c2 = np.hypot(la[:, 1], la[:, 2]), np.hypot(lm[:, 1], lm[:, 2])
    dh = np.abs((hue(la) - hue(lm) + 180) % 360 - 180)
    h45 = int(((dh > 45) & (c1 > 10) & (c2 > 10)).sum())
    lost = int(((full > 0) & (look == 0)).sum())
    nspr = sum(1 + p for _x, _y, p in rel)
    print(f"frame {f:2d}: {full.shape[1]}x{full.shape[0]} sprites {nspr:2d} (boxes {len(rel)}, pairs {sum(p for *_, p in rel)}), most a line {max(lines.values())}, "
          f"dE76 {de.mean():5.1f}, |dL|>20 {int((dl > 20).sum()):3d} of {both.sum()}, hue>45 {h45:2d}, pixels left out {lost}")
    tot["px"] += int(both.sum()); tot["de"] += float(de.sum()); tot["dl20"] += int((dl > 20).sum()); tot["h45"] += h45
    tot["lost"] += lost; tot["arcpx"] += int((full > 0).sum())
print(f"all: dE76 mean {tot['de'] / tot['px']:.1f}, |dL|>20 {100 * tot['dl20'] / tot['px']:.1f} %, hue>45 {100 * tot['h45'] / tot['px']:.1f} %, "
      f"pixels left out {tot['lost']} of {tot['arcpx']}")
seqs = {"walk": [1, 2, 1, 3, 4, 3, 5, 6, 5, 7, 8, 7], "attack": [11, 12, 9, 10, 9, 10, 9, 10, 11, 12, 14, 13, 14, 13, 14, 13]}
pairs = sorted({tuple(sorted((a, b))) for sq in seqs.values() for a, b in zip(sq, sq[1:] + sq[:1]) if a != b})
tk = te = 0
for a, b in pairs:
    if a not in looks or b not in looks:
        continue
    la_, ax_, ay_, sa = looks[a]; lb_, bx_, by_, sb = looks[b]
    H = max(ay_, by_) + 1 + max(sa.shape[0] - ay_, sb.shape[0] - by_); W = max(ax_, bx_) + max(sa.shape[1] - ax_, sb.shape[1] - bx_) + 1
    def put(arr, axx, ayy):
        o = np.zeros((H, W), np.int32); y0 = max(ay_, by_) - ayy; x0 = max(ax_, bx_) - axx
        o[y0:y0 + arr.shape[0], x0:x0 + arr.shape[1]] = arr; return o
    Aa, Bb = put(sa, ax_, ay_), put(sb, bx_, by_); LA, LB = put(la_, ax_, ay_), put(lb_, bx_, by_)
    same = (Aa > 0) & (Aa == Bb) & (LA > 0) & (LB > 0); ch = same & (LA != LB)
    print(f"  frames {a:2d}->{b:2d}: kept {same.sum():4d}, changed {ch.sum():4d} ({100 * ch.sum() / max(1, same.sum()):.0f} %)")
    tk += same.sum(); te += ch.sum()
print(f"coherence: {te} of {tk} kept pixels change between frames shown in a row ({100 * te / max(1, tk):.1f} %)")
np.savez_compressed(out_npz, **npz)
