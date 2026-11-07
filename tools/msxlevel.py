#!/usr/bin/env python3
"""A stage's joined play field converted for the MSX (M1 of docs/PORT_PLAN.md): SCREEN 5 tiles, map
and joint palette, in robocop2's formats (its tools/msxconv.py), for its tile and scroll engines.

Input: the joined picture of tools/levelmap.py (the front over the back, no parallax) and the
stage's palette RAM dump.

- The joint palette (as stage 4's prototype, docs/MSX_FEASIBILITY.md):
  - RoboCop's colours sit at the OR-closed indices 1-7, the background may use all 16. The
    entries are optimised together: every entry moves to the weighted mean of the colours it
    serves, RoboCop's 15 sprite-palette pens (palette 0, 3 bits a channel) restricted to 1-7.
  - The picture's colours weigh the square root of their counts (COUNT_POWER), so small, vivid
    details keep an entry.
  - Swap refinement: a free entry is replaced by one of the worst-served colours whenever that
    lowers the total weighted error. This frees near-duplicate dark entries for hues such as the
    sky's. RoboCop's colours weigh ROBO_WEIGHT times his share of the screen; this will be refined
    with his frames in M2.
- The picture is mapped to the palette (nearest colour, no dithering) and cut into 16x16 tiles;
  identical tiles are stored once.

Outputs in <out>:
- <name>.til: N x 128 bytes, 2 pixels a byte, high nibble = left pixel;
- <name>.map: rows x columns little-endian words, the tile index of each cell, row by row;
- <name>.pal: 16 colours in V9938 palette format (2 bytes: R<<4 | B, G; 3 bits each);
- <name>.png: the converted stage as the MSX would show it.

usage: msxlevel.py <joined.png> <pal.bin> <palx.bin> <out dir> <name>    (needs numpy and Pillow)
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def to3(c: np.ndarray) -> np.ndarray:
    return np.rint(c.astype(np.float64) * 7 / 255).astype(np.int64)


def kmeans(colours: np.ndarray, weights: np.ndarray, centres: np.ndarray, fixed: int = 0,
           rounds: int = 40) -> np.ndarray:
    """Weighted k-means over 3-bit colours; the first `fixed` centres do not move."""
    centres = centres.astype(np.float64).copy()
    for _ in range(rounds):
        lab = ((colours[:, None, :] - centres[None]) ** 2).sum(-1).argmin(1)
        for j in range(fixed, len(centres)):
            m = lab == j
            if m.any():
                centres[j] = (colours[m] * weights[m, None]).sum(0) / weights[m].sum()
    return np.clip(np.rint(centres), 0, 7).astype(np.int64)


def robocop_colours(pal: bytes, palx: bytes) -> np.ndarray:
    """Sprite palette 0 (RoboCop's), pens 1-15, at 3 bits."""
    main = struct.unpack(">1024H", pal)
    ext = struct.unpack(">1024H", palx)
    rgb = np.array([(main[i] & 0xFF, main[i] >> 8, ext[i] & 0xFF) for i in range(257, 272)])
    return to3(rgb)


ROBO_WEIGHT = 4  # RoboCop's colours count this many times his share of the screen (about 1/16)
COUNT_POWER = 0.5  # the picture's colours weigh count ** COUNT_POWER (1 = area, 0.5 = sqrt)
CHANNEL = np.array([1.0, 1.0, 1.0])  # distance weights R, G, B


def dist(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Weighted squared distances between colour sets a (n, 3) and b (m, 3)."""
    return (((a[:, None, :] - b[None]) ** 2) * CHANNEL).sum(-1)


def joint_palette(picture: np.ndarray, robo: np.ndarray) -> np.ndarray:
    """Shared optimisation (stage 4's prototype): RoboCop's colours may only use entries 1-7, the
    picture's all 16; every entry moves to the weighted mean of the colours it serves. The
    picture's colours weigh their counts to COUNT_POWER, RoboCop's 15 pens equally; distances weigh
    the channels by CHANNEL."""
    q = to3(picture).reshape(-1, 3)
    cols, counts = np.unique(q, axis=0, return_counts=True)
    w = counts ** COUNT_POWER
    rcols, rcnt = np.unique(robo, axis=0, return_counts=True)
    rw = rcnt * ROBO_WEIGHT * w.sum() / (16 * rcnt.sum())
    pal = np.zeros((16, 3), np.float64)
    pal[1:8] = rcols[np.argsort(-rcnt)[:7]] if len(rcols) >= 7 else np.resize(rcols, (7, 3))
    others = [c for c in cols[np.argsort(-w)] if not any((c == r).all() for r in pal[1:8])]
    pal[[0] + list(range(8, 16))] = others[:9]
    for _ in range(60):
        lab_b = dist(cols, pal).argmin(1)
        lab_r = dist(rcols, pal[1:8]).argmin(1) + 1
        for j in range(16):
            mb, mr = lab_b == j, lab_r == j
            wsum = w[mb].sum() + rw[mr].sum()
            if wsum:
                pal[j] = ((cols[mb] * w[mb, None]).sum(0) + (rcols[mr] * rw[mr, None]).sum(0)) / wsum
    pal = np.clip(np.rint(pal), 0, 7).astype(np.int64)
    return refine(pal, cols, w, rcols, rw)


def error(pal: np.ndarray, cols: np.ndarray, w: np.ndarray, rcols: np.ndarray, rw: np.ndarray) -> float:
    return float((dist(cols, pal).min(1) * w).sum() + (dist(rcols, pal[1:8]).min(1) * rw).sum())


def refine(pal, cols, w, rcols, rw, rounds: int = 30):
    """Swaps: replace one of the free entries (0, 8-15) by one of the worst-served colours whenever
    that lowers the total weighted error; repeat until no swap helps."""
    free = [0] + list(range(8, 16))
    best = error(pal, cols, w, rcols, rw)
    for _ in range(rounds):
        served = dist(cols, pal).min(1) * w
        worst = cols[np.argsort(-served)[:12]]
        trial = None
        for j in free:
            for c in worst:
                cand = pal.copy()
                cand[j] = c
                e = error(cand, cols, w, rcols, rw)
                if e < best - 1e-9 and (trial is None or e < trial[0]):
                    trial = (e, cand)
        if trial is None:
            break
        best, pal = trial
    return pal


def main(argv: list[str]) -> int:
    if len(argv) != 6:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    picture = np.asarray(Image.open(argv[1]).convert("RGB"))
    robo = robocop_colours(Path(argv[2]).read_bytes(), Path(argv[3]).read_bytes())
    pal = joint_palette(picture, robo)
    q = to3(picture)
    h, w = q.shape[:2]
    idx = np.zeros((h, w), np.int64)
    for y in range(0, h, 32):  # in strips, to keep the distance arrays small
        part = q[y:y + 32].reshape(-1, 3)
        idx[y:y + 32] = dist(part, pal).argmin(1).reshape(-1, w)
    rows, cols = h // 16, w // 16
    tiles: dict[bytes, int] = {}
    order: list[bytes] = []
    tmap = np.zeros((rows, cols), np.int64)
    for r in range(rows):
        for c in range(cols):
            cell = idx[r * 16:(r + 1) * 16, c * 16:(c + 1) * 16]
            packed = ((cell[:, 0::2] << 4) | cell[:, 1::2]).astype(np.uint8).tobytes()
            if packed not in tiles:
                tiles[packed] = len(order)
                order.append(packed)
            tmap[r, c] = tiles[packed]
    out = Path(argv[4])
    out.mkdir(parents=True, exist_ok=True)
    name = argv[5]
    (out / f"{name}.til").write_bytes(b"".join(order))
    (out / f"{name}.map").write_bytes(b"".join(struct.pack("<H", int(v)) for v in tmap.flat))
    (out / f"{name}.pal").write_bytes(bytes(b for r, g, b_ in pal for b in ((r << 4) | b_, g)))
    Image.fromarray((pal[idx] * 255 // 7).astype(np.uint8)).save(out / f"{name}.png")
    used = len(np.unique(idx))
    print(f"{name}: {cols} x {rows} cells, {len(order)} distinct tiles ({len(order) * 128} bytes); "
          f"the stage uses {used} of the 16 entries (RoboCop's at 1-7)")
    print("palette (3-bit R G B): " + " ".join(f"{i}:{r}{g}{b}" for i, (r, g, b) in enumerate(pal)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
