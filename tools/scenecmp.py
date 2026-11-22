#!/usr/bin/env python3
"""A map's scenery beside its MSX conversions (LK67's palette candidates): the arcade's picture (tools/levelmap.py's
_joined.png) and each conversion (tools/msxlevel.py's <name>.png) side by side at the MSX's scale (1:1, the MSX's
256 px being the arcade's), and each conversion's colour shift by the user's rule's report (tools/look67.py shift:
the mean dE, the worst colour, the grotesque swaps' share).

usage: scenecmp.py <joined.png> <out .png> <title> <label>=<msx .png> ...
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import look67  # noqa: E402


def main(argv):
    if len(argv) < 5:
        sys.exit(__doc__.rsplit("usage: ", 1)[1])
    arc = np.asarray(Image.open(argv[1]).convert("RGB")).astype(np.int64)
    panels = [("arcade", arc.astype(np.uint8))]
    lines = []
    for spec in argv[4:]:
        label, _, path = spec.partition("=")
        msx = np.asarray(Image.open(path).convert("RGB")).astype(np.int64)
        h, w = min(arc.shape[0], msx.shape[0]), min(arc.shape[1], msx.shape[1])
        mask = (arc[:h, :w] != 0).any(-1)               # (the scenery, its pure black left out)
        sh = look67.pixel_shift(arc[:h, :w], msx[:h, :w], mask)
        lines.append(f"{label}: {sh['text']}")
        panels.append((label, msx.astype(np.uint8)))
    look67.sheet([panels], 1, argv[3]).save(argv[2])
    Path(argv[2]).with_suffix(".txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
