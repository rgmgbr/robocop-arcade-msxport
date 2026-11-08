#!/usr/bin/env python3
"""A stage's still objects drawn into its play field (the props layer for tools/msxlevel.py).

The arcade draws some still objects with sprites: stage 1 opens with RoboCop's police car, the
spawn list's first record (type $19 at x 295, y 479; docs/ARCADE_ANALYSIS.md, "Spawns"). It never
moves, so the port draws it into the play field's tiles, as robocop2 does with big objects: no
sprites, no CPU (docs/PORT_PLAN.md, "The police car").

A prop is drawn as obj_draw draws its object (tools/enemy_frames.py: its type's frame record, the
pieces from its x and y, facing right), in the arcade's colours (the stage's palette dump), into an
RGBA layer the size of the joined picture (world x 256 and y 256 at its top left corner). Of two
pieces that overlap, the first is in front (MXC06 draws its list backwards).

- A prop's animated pieces (stage 1's car: its roof light, the last piece, cells $4DA, $4DB, $4DC,
  $4DB in frames 1-4, 4 logic ticks each: MAME's object log shows +$12 stepping every 8 frames) are
  left out of the layer: <out>_anim.png holds them, one phase under another, within the map cells
  they cover, and <out>_anim.txt their box and timing (col, row, cols, rows, ticks, phases).
- Two layers: <out>.png for the V9938, <out>58.png for the V9958 (each with its _anim files). On
  the V9958 a prop may be drawn further right (the user's choice, 2026-11-08: stage 1's car 8
  pixels on). At its place the car's light, a 7 x 4-pixel spot at its left end (world x 256-262,
  y 432-435), lies under the V9958's 8 masked pixels; 8 pixels on, the MSX2+ shows the car as the
  arcade shows it at its screen's left edge (the arcade has only the car's front, cut there: the
  cut now lies under the mask). The V9938 shows the screen's left edge: the car stays at its place.

usage: levelprops.py <set .zip> <maincpu.bin> <pal.bin> <palx.bin> <stage> <joined.png> <out.png>
(numpy, Pillow)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from enemy_frames import entries, frame_set, pieces, render  # noqa: E402
from levelmap import palette  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

WORLD_X0 = 256
WORLD_Y0 = 256
PROPS = {   # stage: (type, x, y as the spawn list places it; its animated pieces' indices, its
            # frames in turn, the ticks each; its shift right on the V9958, in pixels)
    1: [(0x19, 295, 479, (7,), (1, 2, 3, 4), 4, 8)],
}


def draw(layer: np.ndarray, prog: bytes, cells: np.ndarray, arc: np.ndarray, typ: int, frame: int,
         x: int, y: int, keep) -> None:
    """The pieces of a frame that keep(index) takes, into an RGBA layer (world 256, 256 at 0, 0)."""
    pcs = pieces(prog, frame_set(prog, typ)[frame - 1])
    h, w = layer.shape[:2]
    for i in reversed(range(len(pcs))):     # the first piece in front: drawn last
        pc = pcs[i]
        if not keep(i):
            continue
        if (pc[0] >> 9) & 3:
            raise SystemExit(f"type {typ:02x}: a wide piece (drawn one at a time here)")
        r = render(entries([pc], False), cells)
        if r is None:
            continue
        pens, pals, left, top = r
        for v, u in zip(*np.nonzero(pens)):
            px, py = x + left + u - WORLD_X0, y + top + v - WORLD_Y0
            if 0 <= px < w and 0 <= py < h:
                layer[py, px, :3] = arc[256 + 16 * int(pals[v, u]) + int(pens[v, u])]
                layer[py, px, 3] = 255


def layer_for(prog, cells, arc, stage, width, height, v58):
    """A VDP's props layer and its animated part: (layer, [(box, phases)])."""
    layer = np.zeros((height, width, 4), np.uint8)
    anims = []
    for typ, x, y, moving, frames, ticks, shift58 in PROPS.get(stage, []):
        if v58:
            x += shift58
        draw(layer, prog, cells, arc, typ, frames[0], x, y, lambda i: i not in moving)
        if not moving:
            continue
        phases = []
        for f in frames:
            al = np.zeros_like(layer)
            draw(al, prog, cells, arc, typ, f, x, y, lambda i: i in moving)
            phases.append(al)
        ys, xs = np.nonzero(np.any([a[..., 3] for a in phases], axis=0))
        c0, r0, c1, r1 = xs.min() // 16, ys.min() // 16, xs.max() // 16, ys.max() // 16
        anims.append(((c0, r0, c1 - c0 + 1, r1 - r0 + 1, ticks, len(frames)),
                      [a[16 * r0:16 * (r1 + 1), 16 * c0:16 * (c1 + 1)] for a in phases]))
        print(f"stage {stage} ({'V9958' if v58 else 'V9938'}): type {typ:02x} at {x},{y}; pieces {moving} "
              f"animated in map cells {c0}-{c1}, {r0}-{r1}: frames {frames}, {ticks} ticks each")
    if len(anims) > 1:
        raise SystemExit("one animated prop a stage for now")
    return layer, anims


def main(argv: list[str]) -> int:
    if len(argv) != 8:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    arc = palette(Path(argv[3]).read_bytes(), Path(argv[4]).read_bytes()).astype(np.uint8)
    stage = int(argv[5])
    width, height = Image.open(argv[6]).size
    base = Path(argv[7])
    for v58, out in ((False, base), (True, base.with_name(base.stem + "58.png"))):
        layer, anims = layer_for(prog, cells, arc, stage, width, height, v58)
        Image.fromarray(layer, "RGBA").save(out)
        for p in (out.with_name(out.stem + "_anim.png"), out.with_name(out.stem + "_anim.txt")):
            p.unlink(missing_ok=True)
        for box, phases in anims:
            Image.fromarray(np.concatenate(phases, axis=0), "RGBA").save(out.with_name(out.stem + "_anim.png"))
            out.with_name(out.stem + "_anim.txt").write_text(" ".join(str(v) for v in box) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
