#!/usr/bin/env python3
"""The characters-first study (cf1): palettes that keep entries for the characters, the rest fitted to the
scenery (tools/msxlevel.py's own fit and mapping), and what the scenery loses.

- fit: a palette from fixed entries (RoboCop's 1-7 and the flash's 15 at least), K entries chosen for the
  characters (greedy over the V9938's 512 colours: each the one that most lowers the characters' error, the
  arcade colours of a cf_colours.py capture weighted by their pixels, msxlevel's weighted CIELAB), and the
  remaining entries fitted to the scenery with those fixed (msxlevel.joint_palette).
      cf_palette.py fit OUT.pal SCENERY.png PAL.bin PALX.bin --fix "1:000 2:321 ..." [--chars CAPTURE.pkl --k K]
- scenery: the scenery mapped to a palette (msxlevel's rule for a given palette: the nearest of entries 0-14,
  weighted CIELAB, the lightness guard of 20), its loss as msxlevel's scenery report counts it (its pure
  black left out: the mean dE76, the area over 15 and over 25), the area whose hue turns past 45 degrees or
  whose lightness moves past 20; optionally the picture (PNG, the MSX colours as shown under the default grade).
      cf_palette.py scenery SCENERY.png PAL [--png OUT.png] [--msx MSX.png]   (--msx: today's converted picture
      measured as it is, pixel for pixel, instead of mapping SCENERY to PAL)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msxlevel as ml  # noqa: E402
from cf_colours import shown_rgb  # noqa: E402


def parse_fix(text: str) -> dict[int, tuple]:
    out = {}
    for item in text.split():
        i, c = item.split(":")
        out[int(i)] = tuple(int(v) for v in c)
    return out


def grid_index(c) -> int:
    r, g, b = c
    return r * 64 + g * 8 + b


def pal_bytes(cols) -> bytes:
    return bytes(v for r, g, b in cols for v in ((r << 4) | b, g))


def read_pal(path: Path):
    raw = path.read_bytes()
    return [((raw[2 * i] >> 4) & 7, raw[2 * i + 1] & 7, raw[2 * i] & 7) for i in range(16)]


def char_colours(capture: Path):
    import pickle
    cap = pickle.loads(capture.read_bytes())
    arc = cap["arc"]
    counts = np.zeros(len(arc) - 256)
    for name, img, look, ax, ay, n in cap["items"]:
        v, c = np.unique(img[img > 0], return_counts=True)
        counts[v.astype(np.int64)] += c
    used = counts > 0
    return ml.lab(arc[256:][used].astype(np.float64)), counts[used]


def shown_grid_lab() -> np.ndarray:
    """The 512 colours as the screen shows them under the default grade (the sprite converters match there)."""
    rgb = np.array([shown_rgb(pal_bytes([tuple(int(v) for v in c)] * 16))[0] for c in ml.GRID])
    return ml.lab(rgb.astype(np.float64))


def greedy_chars(src_lab, w, fixed: dict[int, tuple], free: list[int], k: int) -> dict[int, tuple]:
    """K of the free entries for the characters' colours: each the MSX colour that most lowers their error,
    the colours compared as the screen shows them (the converters' MATCH_SHOWN)."""
    chosen = dict(fixed)
    sg = shown_grid_lab()
    for j in free[:k]:
        pl = sg[[grid_index(c) for c in chosen.values()]]
        cur = ml.dist(src_lab, pl).min(1)
        gain = np.maximum(0.0, cur[:, None] - ml.dist(src_lab, sg)) * w[:, None]
        g = int(gain.sum(0).argmax())
        chosen[j] = tuple(int(v) for v in ml.GRID[g])
    return chosen


def fit(argv) -> int:
    out, scen, pal, palx = Path(argv[0]), Path(argv[1]), Path(argv[2]), Path(argv[3])
    opts = argv[4:]
    fixed = parse_fix(opts[opts.index("--fix") + 1])
    free = [j for j in range(16) if j not in fixed]
    if "--chars" in opts:
        k = int(opts[opts.index("--k") + 1])
        src, w = char_colours(Path(opts[opts.index("--chars") + 1]))
        before = set(fixed)
        fixed = greedy_chars(src, w, fixed, free, k)
        print("the characters' entries: " + " ".join(f"{j}:{''.join(map(str, fixed[j]))}" for j in sorted(set(fixed) - before)))
    picture = np.asarray(Image.open(scen).convert("RGB"))
    robo = ml.robocop_colours(pal.read_bytes(), palx.read_bytes())
    pal_g = ml.joint_palette(picture, robo, {j: grid_index(c) for j, c in fixed.items()})
    cols = [tuple(int(v) for v in ml.GRID[g]) for g in pal_g]
    out.write_bytes(pal_bytes(cols))
    print(f"{out}: " + " ".join("".join(map(str, c)) for c in cols))
    return 0


def scenery(argv) -> int:
    scen, palp = Path(argv[0]), Path(argv[1])
    opts = argv[2:]
    cols = np.array(read_pal(palp))
    picture = np.asarray(Image.open(scen).convert("RGB"))
    pal_g = np.array([grid_index(c) for c in cols])
    if "--msx" in opts:                           # today's picture as converted: its colours to entries
        msx = np.asarray(Image.open(opts[opts.index("--msx") + 1]).convert("RGB"))
        lut = {tuple(int(v) for v in c * 255 // 7): i for i, c in enumerate(cols)}
        flat = msx.reshape(-1, 3)
        idx = np.array([lut.get(tuple(int(v) for v in p), -1) for p in map(tuple, flat)]).reshape(msx.shape[:2])
        if (idx < 0).any():
            raise SystemExit(f"--msx: {(idx < 0).sum()} pixels are not the palette's colours")
    else:
        ml.LGUARD, ml.ALLOWED = 20, np.arange(16) < 15
        idx = ml.to_idx(picture, pal_g)
    src = picture.reshape(-1, 3)
    lab_s = ml.lab(src.astype(np.float64))
    lab_m = ml.lab(cols[idx.reshape(-1)] * 255.0 / 7)
    de = np.sqrt(((lab_s - lab_m) ** 2).sum(-1))
    keep = ~(src == 0).all(1)
    de_k = de[keep]
    hs, cs = ml.hue_chroma(lab_s[keep])
    hm, cm = ml.hue_chroma(lab_m[keep])
    turn = np.abs((hs - hm + 180) % 360 - 180)
    swap = (cs > 12) & (cm > 12) & (turn > 45)
    light = np.abs(lab_s[keep, 0] - lab_m[keep, 0]) > 20
    print(f"{scen.name} with {palp.name}: mean dE {de_k.mean():.2f}; over 15 {100 * (de_k > 15).mean():.2f} %, over 25 "
          f"{100 * (de_k > 25).mean():.2f} %; hue turned past 45 {100 * swap.mean():.2f} %, lightness moved past 20 "
          f"{100 * light.mean():.2f} %; entries used " + " ".join(f"{e}:{100 * (idx == e).mean():.1f}" for e in range(16) if (idx == e).any()))
    if "--png" in opts:                          # (as shown: the default grade, a .show.pal's entries)
        raw = pal_bytes([tuple(int(v) for v in c) for c in cols])
        show = palp.with_suffix(".show.pal")
        shown = shown_rgb(raw, show.read_bytes() if show.exists() else None)
        Image.fromarray(shown[idx]).save(opts[opts.index("--png") + 1])
    return 0


def main(argv) -> int:
    if len(argv) > 2 and argv[1] == "fit":
        return fit(argv[2:])
    if len(argv) > 2 and argv[1] == "scenery":
        return scenery(argv[2:])
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
