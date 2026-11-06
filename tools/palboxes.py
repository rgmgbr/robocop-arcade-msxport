#!/usr/bin/env python3
"""Draws the sprite cells of a stage's densest frames over their snapshots, coloured and labelled by
palette, to tell RoboCop, enemies and effects apart (`make stages` output: build/mame/stage<N>/
dense.txt lists "dense_<stage>_<k>.bin <snapshot index>", the sprite list on screen in that frame).

usage: palboxes.py build/mame OUT.png    (needs Pillow; one row per stage, its densest dump)
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

COLOURS = [(255, 255, 255), (255, 0, 0), (0, 255, 0), (0, 128, 255), (255, 255, 0), (255, 0, 255),
           (0, 255, 255), (255, 128, 0), (128, 255, 128), (255, 128, 255), (255, 64, 64), (64, 255, 64),
           (64, 64, 255), (255, 200, 0), (200, 0, 255), (128, 128, 128)]


def boxes(spr: list[int]) -> list[tuple[int, int, int]]:
    """(x, y, palette) of every visible cell; y in MAME's snapshot lines (raw - 8)."""
    out, offs = [], 0
    while offs < 256:
        w0, w2 = spr[offs * 4], spr[offs * 4 + 2]
        if not w0 & 0x8000:
            offs += 1
            continue
        h, wd = 1 << ((w0 >> 11) & 3), 1 << ((w0 >> 9) & 3)
        sx, sy = w2 & 0x1FF, w0 & 0x1FF
        sx, sy = 240 - (sx - 512 if sx >= 256 else sx), 240 - (sy - 512 if sy >= 256 else sy)
        for c in range(wd):
            for r in range(h):
                out.append((sx - 16 * c, sy - 16 * r - 8, w2 >> 12))
        offs += wd
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    base = Path(argv[1])
    rows = []
    for stage in range(1, 7):
        d = base / f"stage{stage}"
        lines = [l.split() for l in (d / "dense.txt").read_text().splitlines() if l.strip()] if (d / "dense.txt").exists() else []
        lines = [l for l in lines if l[0].startswith(f"dense_{stage}_")]
        if not lines:
            continue
        name, snap = lines[-1][0], int(lines[-1][1])
        spr = list(struct.unpack(">1024H", (d / name).read_bytes()))
        im = Image.open(d / "snap/robocop" / f"{snap:04d}.png").convert("RGB")
        plain = im.copy()
        draw = ImageDraw.Draw(im)
        for x, y, pal in boxes(spr):
            draw.rectangle((x, y, x + 15, y + 15), outline=COLOURS[pal])
            draw.text((x + 2, y + 2), str(pal), fill=COLOURS[pal])
        rows.append((stage, plain, im))
    sheet = Image.new("RGB", (2 * 260, len(rows) * 254), (0, 0, 0))
    draw = ImageDraw.Draw(sheet)
    for i, (stage, plain, im) in enumerate(rows):
        sheet.paste(plain, (0, i * 254 + 12))
        sheet.paste(im, (260, i * 254 + 12))
        draw.text((2, i * 254), f"stage {stage}", fill=(255, 255, 255))
    sheet.save(argv[2])
    print(f"{argv[2]}: {len(rows)} stages")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
