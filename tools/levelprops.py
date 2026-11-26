#!/usr/bin/env python3
"""A stage's still objects drawn into its play field (the props layer for tools/msxlevel.py).

The arcade draws some still objects with sprites: stage 1 opens with RoboCop's police car, the
spawn list's first record (type $19 at x 295, y 479; docs/ARCADE_ANALYSIS.md, "Spawns"). It never
moves, so the port draws it into the play field's tiles, as robocop2 does with big objects: no
sprites, no CPU (docs/PORT_PLAN.md, "The police car"). Maps 2-5 open with the same car (CAR_STAGES:
the first $19 record of each map's spawn list gives its place; maps 6 and 7 have none); a map's
props must be drawn with its own palette dump (build/mame/stagepal<N>: the roof light's colours
differ from stage 1's dump by a unit, and tools/msxlevel.py's hand map for it names them exactly).

A prop is drawn as obj_draw draws its object (tools/enemy_frames.py: its type's frame record, the
pieces from its x and y, facing right), in the arcade's colours (the stage's palette dump), into an
RGBA layer the size of the joined picture (world x 256 and y 256 at its top left corner). Of two
pieces that overlap, the first is in front (MXC06 draws its list backwards).

- A prop's animated pieces (stage 1's car: its roof light, the last piece, cells $4DA, $4DB, $4DC,
  $4DB in frames 1-4, 4 logic ticks each: MAME's object log shows +$12 stepping every 8 frames) are
  left out of the layer: <out>_anim.png holds them, one phase under another, within the map cells
  they cover, and <out>_anim.txt their box and timing (col, row, cols, rows, ticks, phases).
- The stage's solids (`task_18`, docs/ARCADE_ANALYSIS.md "The solids"): its crates, drawn by the
  arcade with sprites of their own, are drawn here too (in both layers, all present: the map's
  first state), in the stages whose crates the engine plays (CRATE_STAGES: stage 1 for now; the
  other maps' come with their solids, docs/F5_DESIGN.md 7.3). A stack of crates at one x (with the
  pickup its lower crate becomes) changes by
  cells when one is broken: <out>_crates.png holds each stack's cells in each state (one under
  another), <out>_crates.txt their box and the stack's data (col row cols rows, then per object
  its bit, x, y, type and points, BCD); a state is a bit set: 1 the crate on top, 2 the one below,
  4 the pickup.
- The solids of maps 2-7 (SOLID_STAGES; F5's b4b, docs/F5_DESIGN.md 7.3-7.4, MAP2_TRUTH.md 4.8, 4.10) by
  object and by cell, for the engine's solids (msx/solids.asm): their boxes overlap (a crate's picture
  is drawn from x - 15, one pixel into the next cell), so a cell's picture depends on every object over
  it. <out>_solids.txt: "obj type x y points next kind" lines (kind 0 a crate or a drum, 1 a pickup, 2 a
  bar, 3 the map's animated scenery ($1B records, F7t1: one object, their frames in turn); next: the object it becomes, the pickup, or -1),
  then "cell col row k1 k2 n" lines (k2 -1: one
  object), the cell's n pictures in <out>_solids.png, 16 px each, one under another: one object, absent
  and present; two, none, k1, k2, both; a bar's cell (one object, kind 2), its background, its foot
  ($3FF) and its shaft ($3FE); an animated scenery's cell, its four frames. The bars ($11, the spawn list's records: frames 1-6 for variant 1, a cell
  more each) and the pickups (types 0, 1: weapon 1, weapon 2, 8 px under their crate) are objects;
  none of these is drawn into the layers (the engine draws them over the map's cells from its start).
- The scenery pieces of maps 2-7 (SCENERY_STAGES; F5's b5, MAP2_TRUTH.md 4.2, SC-01/02): the spawn list's
  rubble ($0B) and railings ($0A), the frame their variant & $7F, drawn into both layers at their places (the
  arcade draws them with sprites in its draw list 4, in front of every sprite). A variant's bit 7 mirrors the
  piece (draw_scenery $8C90 sets the facing +$14: map 3's stair flights v133, frame 5 mirrored; map 5's v135),
  drawn as obj_draw draws a left-facing object (tools/enemy_frames.py entries). The engine keeps them in front of the
  sprites by masking the sprites' patterns where a piece is opaque (msx/pieces.asm): the optional <pieces> file
  holds each piece's opaque pixels, "piece x0 y0 wb h HEX" lines (world x of the first column, a multiple of
  8; world y of the first row; bytes a row; rows; the rows' bits, bit 7 the leftmost pixel), for
  tools/mkrom.py and tools/checkframe.py.
- The still scenery behind the sprites (BACK_STAGES; F8a): map 3's girder rail $15 (draw_big $84FA, one frame,
  palette 1; its record's +$28 is 1, the draw list behind RoboCop: docs/dossiers/F8_map3.md 4.2), drawn into both
  layers at its place with no opaque pixels written to <pieces>: the sprites pass in front of it, as the arcade's.
- Two layers: <out>.png for the V9938, <out>58.png for the V9958 (each with its _anim files). On
  the V9958 a prop may be drawn further right (the user's choice, 2026-11-08: stage 1's car 8
  pixels on). At its place the car's light, a 7 x 4-pixel spot at its left end (world x 256-262,
  y 432-435), lies under the V9958's 8 masked pixels; 8 pixels on, the MSX2+ shows the car as the
  arcade shows it at its screen's left edge (the arcade has only the car's front, cut there: the
  cut now lies under the mask). The V9938 shows the screen's left edge: the car stays at its place.

usage: levelprops.py <set .zip> <maincpu.bin> <pal.bin> <palx.bin> <stage> <joined.png> <out.png> [<pieces>]
(numpy, Pillow)
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from enemy_frames import entries, frame_set, pieces, render  # noqa: E402
from levelmap import palette  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402
from spawnlist import SPAWN_TABLE, records  # noqa: E402

WORLD_X0 = 256
WORLD_Y0 = 256
PROPS = {   # stage: (type, x, y as the spawn list places it; its animated pieces' indices, its
            # frames in turn, the ticks each; its shift right on the V9958, in pixels)
    1: [(0x19, 295, 479, (7,), (1, 2, 3, 4), 4, 8)],
}
CAR = 0x19                  # the police car: its light the piece 7, frames 1-4, 4 ticks each, 8 px on
CAR_STAGES = (2, 3, 4, 5)   # the other maps that open with it, at their spawn list's first $19 record
CRATE_STAGES = (1,)         # the stages whose crates are drawn into the layers
SOLID_STAGES = (2, 3, 4, 5, 6, 7)  # maps 2-7: their solids by object and cell (F5's b4b; map 4: F7a; map 5: F10a;
#                                map 3: F8b; map 6: M6b1, its bars $11 and its fixed fighters; map 7: F12a, the same)
SCENERY = (0x0A, 0x0B)      # the railings and the rubble (obj_scenery $8C88: the frame is the variant)
SCENERY_STAGES = (2, 3, 5)  # the maps whose scenery pieces are drawn into the layers (F5's b5; map 3: F8a; map 5: F10a)
BACKS = (0x15,)             # the still scenery behind the sprites, drawn into the tiles (obj_scenery, draw_big)
BACK_STAGES = (3,)          # the maps whose BACKS are drawn into the layers (map 3's girder rail: F8a)
BAR = 0x11                  # the bar that drops (obj_11 $8D02): frame k a cell more each
BAR_POINTS = 0x0400         # a bar destroyed: 400 points (MAP2_TRUTH.md 4.10)
PRESS = 0x1A                # (F7t2a) map 4's car-lift presses (obj_1a $903C): their gantries ($3A100, drawn by
PRESS_GANTRY = 0x3A100      # draw_1a at x and the spawn y + 80); F7t2a2: each press a solid of kind 4, its gantry
PRESS_STAGES = (4,)         # its cells' present state (gone with the press, as the arcade's), its ground box ($381)
ANIM = 0x1B                 # (F7t1) the animated scenery (obj_1b $918A, REA): its variant's four frames from
ANIM_FIRST = (0, 1, 5, 9, 13)   # $91EA's first one, 5 ticks each (+$1C 4 to 0); no hits, no ground, no sound
ANIM_STAGES = (4, 5)        # the maps whose $1B records are solids of kind 3 (map 4's rollers; map 5's dial
                            # and lamps, F10a)
TURRET = 0x1F               # (F10b) the fixed fighters, one solid of kind 5 for all of a map's (msx/far23.asm): the
SPIKE = 0x17                # wall turret (obj_1f $12A36: frames 1-7, one 16 x 16 cell at (x - 7, y - 15)) and the
LASER = 0x18                # (M6b4b) the ceiling laser (obj_18 $8EDC: frame 1 the emitter in its top cell, frames 2-5
LASER_STAGES = (6, 7)       # the beam down its seven; map 6's six; map 7's nine, F12a2)
FIGHTERS = (TURRET, SPIKE)  # floor spike (obj_17 $8DCE: frame f its column's top 16f lines with its lowest row on y,
FIGHTER_STAGES = (5, 6, 7)  # (F12a2) map 7's 36 ($1F 35, $17 1) in, FF_RAM out of MAPRAM (M7_ON 1); F12a: its 96 rows fill map_load's row
#                            table to MAPRAM+191, over FF_RAM (MAPRAM+128, the 64-row tail: msx/ram.inc); M6b3b: map 6's 40 in, their tables in FAR28 (msx/far28.asm) with M6_ON 1) five cells, the lowest at (x - 7, y - 15)); each cell's pictures: the map's own, then
FIGHTER_FRAMES = {TURRET: 7, SPIKE: 5, LASER: 5}  # a run, one a state above the cell's place in the column (msx/ramx.asm
FIGHTER_CELLS = {TURRET: 1, SPIKE: 5, LASER: 7}   # sd_hook: state s, place j: s <= j the map's tile, else run[s - j - 1])


def fighter_place(t: int, p: int) -> int:
    """(M6b4b) The place j (sd_hook's rule) of a fighter's cell p (0 its lowest): the turret's and the spike's their
    position; the laser's top cell (p 6) 0 (frames 1-5: the emitter alone, then the beam), its six below 1 (frames
    2-5). tools/mkrom.py and tools/checkframe.py keep the same rule (FF_PLACE)."""
    return (0 if p == FIGHTER_CELLS[LASER] - 1 else 1) if t == LASER else p


def scenery(prog: bytes, stage: int) -> list:
    """A map's scenery pieces ($0A, $0B records of its spawn list): [(record, type, frame, x, y, mirrored)]."""
    if stage not in SCENERY_STAGES:
        return []
    at = struct.unpack_from(">I", prog, SPAWN_TABLE + 4 * (stage - 1))[0]
    out = []
    for i, r in enumerate(records(prog, at)):
        if r["type"] in SCENERY:
            out.append((i, r["type"], r["variant"] & 0x7F, *r["spawn"], bool(r["variant"] & 0x80)))
    return out


def backs(prog: bytes, stage: int) -> list:
    """A map's still scenery behind the sprites (BACKS records of its spawn list): [(record, type, frame, x, y)]."""
    if stage not in BACK_STAGES:
        return []
    at = struct.unpack_from(">I", prog, SPAWN_TABLE + 4 * (stage - 1))[0]
    return [(i, r["type"], r["variant"] & 0x7F, *r["spawn"]) for i, r in enumerate(records(prog, at))
            if r["type"] in BACKS]


def front_lines(prog, cells, arc, stage, width, height) -> list:
    """Each scenery piece's opaque pixels: "piece x0 y0 wb h HEX" (see the module's text)."""
    lines = []
    for rec, typ, frame, x, y, mir in scenery(prog, stage):
        one = np.zeros((height, width, 4), np.uint8)
        draw(one, prog, cells, arc, typ, frame, x, y, lambda i: True, facing=mir)
        ys, xs = np.nonzero(one[..., 3])
        x0, y0 = (xs.min() // 8) * 8, ys.min()
        wb, h = (xs.max() - x0) // 8 + 1, ys.max() - y0 + 1
        bits = (one[y0:y0 + h, x0:x0 + 8 * wb, 3] > 0).astype(np.uint8)
        rows = np.packbits(bits, axis=1)
        lines.append(f"piece {x0 + WORLD_X0} {y0 + WORLD_Y0} {wb} {h} {rows.tobytes().hex()}")
        print(f"stage {stage}: record {rec} ${typ:02X}.{frame}{' mirrored' if mir else ''} at {x},{y}: opaque {int(bits.sum())} px in "
              f"x {x0 + WORLD_X0}-{x0 + WORLD_X0 + 8 * wb - 1}, y {y0 + WORLD_Y0}-{y0 + WORLD_Y0 + h - 1}")
    return lines


def car_record(prog: bytes, stage: int):
    """The place (x, y) of a map's first $19 spawn record, or None."""
    at = struct.unpack_from(">I", prog, SPAWN_TABLE + 4 * (stage - 1))[0]
    for r in records(prog, at):
        if r["type"] == CAR:
            return r["spawn"]
    return None


def props_of(prog: bytes, stage: int) -> list:
    """A stage's props: stage 1's as PROPS has them; maps 2-5's car at its spawn record's place."""
    if stage in CAR_STAGES:
        at = car_record(prog, stage)
        if at is None:
            raise SystemExit(f"stage {stage}: no $19 record in its spawn list")
        return [(CAR, at[0], at[1], (7,), (1, 2, 3, 4), 4, 8)]
    return PROPS.get(stage, [])


def draw(layer: np.ndarray, prog: bytes, cells: np.ndarray, arc: np.ndarray, typ: int, frame: int,
         x: int, y: int, keep, x0: int = WORLD_X0, y0: int = WORLD_Y0, facing: bool = False) -> None:
    """The pieces of a frame that keep(index) takes, into an RGBA layer whose top left corner is world
    (x0, y0) (256, 256 by default); facing: mirrored, as obj_draw draws a left-facing object (+$14 bit 0)."""
    pcs = pieces(prog, frame_set(prog, typ)[frame - 1])
    h, w = layer.shape[:2]
    for i in reversed(range(len(pcs))):     # the first piece in front: drawn last
        pc = pcs[i]
        if not keep(i):
            continue
        if (pc[0] >> 9) & 3:
            raise SystemExit(f"type {typ:02x}: a wide piece (drawn one at a time here)")
        r = render(entries([pc], facing), cells)
        if r is None:
            continue
        pens, pals, left, top = r
        for v, u in zip(*np.nonzero(pens)):
            px, py = x + left + u - x0, y + top + v - y0
            if 0 <= px < w and 0 <= py < h:
                layer[py, px, :3] = arc[256 + 16 * int(pals[v, u]) + int(pens[v, u])]
                layer[py, px, 3] = 255


SOLIDS_PTR = 0x1B01A        # the solids' lists by stage (FUN_19ede): 6-byte records x, y, type, becomes
SOLID_FRAMES = 0x1B16A      # their frames by type: a mask (bit i: entry i two cells high), the palette
                            # word, then (code, dy, dx) until $FFFF (FUN_19fae)


def solids(prog: bytes, stage: int) -> list:
    """The stage's solids list: [(x, y, type, becomes)]."""
    at = struct.unpack_from(">I", prog, SOLIDS_PTR + 4 * (stage - 1))[0]
    out = []
    while True:
        x, y, t, b = struct.unpack_from(">HHBB", prog, at)
        if x == 0xFFFF:
            return out
        out.append((x, y, t, b))
        at += 6


def draw_solid(layer: np.ndarray, prog: bytes, cells: np.ndarray, arc: np.ndarray, typ: int, x: int, y: int,
               x0: int = WORLD_X0, y0: int = WORLD_Y0) -> None:
    """A solid of a type at (x, y) into an RGBA layer whose top left corner is world (x0, y0)."""
    at = struct.unpack_from(">I", prog, SOLID_FRAMES + 4 * typ)[0]
    mask, palw = struct.unpack_from(">HH", prog, at)
    ents, i = [], 0
    while True:
        code = struct.unpack_from(">H", prog, at + 4 + 4 * i)[0]
        if code == 0xFFFF:
            break
        dy, dx = struct.unpack_from(">bb", prog, at + 6 + 4 * i)
        flags = 0x8000 | (0x0800 if mask >> i & 1 else 0) | (0x2000 if typ == 0x0F else 0)
        ents.append((flags, dy, dx, code, palw >> 12))
        i += 1
    r = render(ents, cells)
    if r is None:
        return
    pens, pals, left, top = r
    h, w = layer.shape[:2]
    for v, u in zip(*np.nonzero(pens)):
        px, py = x + left + u - x0, y + top + v - y0
        if 0 <= px < w and 0 <= py < h:
            layer[py, px, :3] = arc[256 + 16 * int(pals[v, u]) + int(pens[v, u])]
            layer[py, px, 3] = 255


def points(prog: bytes, typ: int) -> int:
    """A solid's points when broken or taken: its score code ($1B3FA) in score_add's BCD table ($1DBA),
    as a BCD word (the score's low four digits)."""
    code = prog[0x1B3FA + typ] & 0x7F
    return int.from_bytes(prog[0x1DBA + 4 * code + 2:0x1DBA + 4 * code + 4], "big")


def stacks(prog: bytes, stage: int) -> list:
    """The solids by x: [(x, [(y, type, becomes) from the top])], crates only (type 6 and up)."""
    by_x = {}
    for x, y, t, b in solids(prog, stage):
        if t >= 6:
            by_x.setdefault(x, []).append((y, t, b))
    return [(x, sorted(v)) for x, v in sorted(by_x.items())]


def crate_states(prog, cells, arc, stage):
    """Each stack's cell box and its states' pictures: [((c0, r0, nc, nr), data, {state: RGBA})]."""
    out = []
    for x, crates in stacks(prog, stage):
        if len(crates) > 2:
            raise SystemExit(f"stage {stage}: a stack of {len(crates)} crates at x {x} (two at most here)")
        objs = []                                   # (bit, type, x, y)
        for k, (y, t, b) in enumerate(crates):
            objs.append((1 << (k if len(crates) == 2 else 1), t, x, y))
            if k == len(crates) - 1 and b < 6:      # the lower crate becomes a pickup (y + 8)
                objs.append((4, b, x, y + 8))
        probe = np.zeros((1024, 2048, 4), np.uint8)
        for _, t, ox, oy in objs:
            draw_solid(probe, prog, cells, arc, t, ox, oy, 0, 0)
        ys, xs = np.nonzero(probe[..., 3])
        c0, r0 = (xs.min() - WORLD_X0) // 16, (ys.min() - WORLD_Y0) // 16
        c1, r1 = (xs.max() - WORLD_X0) // 16, (ys.max() - WORLD_Y0) // 16
        box = (c0, r0, c1 - c0 + 1, r1 - r0 + 1)
        states = {}
        bits = sum(b for b, *_ in objs)
        for st in range(8):
            if st & ~bits or (st & 4 and st & 2):   # (the pickup only once the lower crate is gone)
                continue
            lay = np.zeros((16 * box[3], 16 * box[2], 4), np.uint8)
            for b, t, ox, oy in objs:
                if st & b:
                    draw_solid(lay, prog, cells, arc, t, ox, oy, WORLD_X0 + 16 * c0, WORLD_Y0 + 16 * r0)
            states[st] = lay
        data = [(b, ox, oy, t, points(prog, t)) for b, t, ox, oy in objs]
        out.append((box, data, states))
        print(f"stage {stage}: a stack of {len(crates)} crates at x {x}: map cells {c0}-{c0 + box[2] - 1}, "
              f"{r0}-{r0 + box[3] - 1}, states {sorted(states)}")
    return out


def solid_objects(prog: bytes, stage: int) -> list:
    """Maps 2-7's solids as objects: [(type, x, y, points, next, kind)], each crate's pickup (its "becomes"
    under 6: weapon 1, 2 or 3, energy, 8 px lower) right after it, a pickup of its own (next -2: shown from
    the start), then the bars (the spawn list's $11 records)."""
    objs = []
    for x, y, t, b in (solids(prog, stage) if stage in SOLID_STAGES else []):
        if x < WORLD_X0:                            # (M6b1) left of the world: never in view (the camera's x is 256
            continue                                # at least; map 6's energy at (240, 896), its cells at columns -2, -1)
        if t < 6:                                   # (F7a) a pickup of its own (map 4's energy at x 928): shown
            objs.append([t, x, y, points(prog, t), -2, 1])     # from the map's start (next -2: FEh)
            continue
        objs.append([t, x, y, points(prog, t), -1, 0])
        if b < 6:
            objs[-1][4] = len(objs)
            objs.append([b, x, y + 8, points(prog, b), -1, 1])
    at = struct.unpack_from(">I", prog, SPAWN_TABLE + 4 * (stage - 1))[0]
    for r in records(prog, at):
        if r["type"] == BAR and stage in SOLID_STAGES:
            objs.append([BAR, r["spawn"][0], r["spawn"][1], BAR_POINTS, 6 if r["variant"] == 1 else 5, 2])
    anims = anim_records(prog, stage)
    if anims:                                       # (F7t1) one object of kind 3 for all of them (SD_MAX:
        objs.append([ANIM, anims[0][0], anims[0][1], 0, 0, 3])  # their frames change together)
    if fighter_records(prog, stage):                # (F10b) the fixed fighters: one object of kind 5 (no ground, no
        f0 = fighter_records(prog, stage)[0]        # state of its own: msx/far23.asm keeps each fighter's)
        objs.append([TURRET, f0["spawn"][0], f0["spawn"][1], 0, 0, 5])
    if stage in PRESS_STAGES:                       # (F7t2a2) the presses, kind 4: x, the spawn y (msx/press.asm
        for r in records(prog, at):                 # moves their ground box; their cells hold the gantry)
            if r["type"] == PRESS:
                objs.append([PRESS, r["spawn"][0], r["spawn"][1], 0x2000, -1, 4])
    return [tuple(o) for o in objs]


def gantry(lay, prog, cells, arc, x, y, x0, y0) -> None:
    """(F7t2a2) A press's gantry ($3A100, obj_draw_at at x and the spawn y + 80) into an RGBA layer whose (0, 0) is
    the world's (x0, y0), as draw()'s."""
    pens, pals, left, top = render(entries(pieces(prog, PRESS_GANTRY), False), cells)
    for v, u in zip(*np.nonzero(pens)):
        yy, xx = y + top + v - y0, x + left + u - x0
        if 0 <= yy < lay.shape[0] and 0 <= xx < lay.shape[1]:
            lay[yy, xx, :3] = arc[256 + 16 * int(pals[v, u]) + int(pens[v, u])]
            lay[yy, xx, 3] = 255


FF_LINES: list = []         # (F10b) solid_cells' fixed fighters, for the .txt


def fighter_records(prog: bytes, stage: int) -> list:
    """(F10b) The map's $1F and $17 records in the list's order (spawnlist.records' dicts)."""
    if stage not in FIGHTER_STAGES:
        return []
    at = struct.unpack_from(">I", prog, SPAWN_TABLE + 4 * (stage - 1))[0]
    return [r for r in records(prog, at) if r["type"] in FIGHTERS or r["type"] == LASER and stage in LASER_STAGES]


def fighter_cells(prog, cells, arc, stage) -> tuple:
    """(F10b) The fixed fighters ("ff i type variant x y trigger-x trigger-y energy" lines) and their cells
    [(col, row, i, [the map's own (empty), run...])]: a turret's run its frames 1-7, a spike cell's at place j (0
    the lowest) its pictures in frames j + 1 to 5 (empty in frames 1 to j: checked)."""
    ffl, out = [], []
    for i, r in enumerate(fighter_records(prog, stage)):
        t, (x, y) = r["type"], r["spawn"]
        ffl.append(f"ff {i} {t} {r['variant']} {x} {y} {r['trigger'][0]} {r['trigger'][1]} {r['rest'][3]}")
        c0, r0 = (x - 7 - WORLD_X0) // 16, (y - 15 - WORLD_Y0) // 16
        if (x - 7 - WORLD_X0) % 16 or (y - 15 - WORLD_Y0) % 16:
            raise SystemExit(f"stage {stage}: fighter {i} (type {t:02x}) at ({x}, {y}) off the 16-px grid")
        nc, nf = FIGHTER_CELLS[t], FIGHTER_FRAMES[t]
        x0, y0 = WORLD_X0 + 16 * c0, WORLD_Y0 + 16 * (r0 - nc + 1)
        frames = []
        for f in range(1, nf + 1):
            lay = np.zeros((16 * nc, 16, 4), np.uint8)
            draw(lay, prog, cells, arc, t, f, x, y, lambda k: True, x0, y0)
            probe = np.zeros((16 * nc + 64, 80, 4), np.uint8)
            draw(probe, prog, cells, arc, t, f, x, y, lambda k: True, x0 - 32, y0 - 32)
            if np.count_nonzero(probe[..., 3]) != np.count_nonzero(lay[..., 3]):
                raise SystemExit(f"stage {stage}: fighter {i} (type {t:02x}) frame {f} outside its cells")
            frames.append(lay)
        for p in range(nc):                         # cell p: nc - 1 - p rows from the column's top; its place j
            band = slice(16 * (nc - 1 - p), 16 * (nc - p))      # (M6b4b: by type, fighter_place)
            j = fighter_place(t, p)
            for f in range(1, j + 1):
                if frames[f - 1][band, :, 3].any():
                    raise SystemExit(f"stage {stage}: fighter {i} frame {f} in its cell {p} (place {j}: the rule wants it empty)")
            run = [frames[f - 1][band] for f in range(j + 1, nf + 1)]
            out.append((c0, r0 - p, i, [np.zeros((16, 16, 4), np.uint8)] + run))
    return ffl, out


def anim_records(prog: bytes, stage: int) -> list:
    """(F7t1) The map's $1B records: [(x, y, first frame)]."""
    if stage not in ANIM_STAGES:
        return []
    at = struct.unpack_from(">I", prog, SPAWN_TABLE + 4 * (stage - 1))[0]
    return [(r["spawn"][0], r["spawn"][1], ANIM_FIRST[r["variant"]]) for r in records(prog, at) if r["type"] == ANIM]


def anim_frame(lay, prog, cells, arc, stage, k, x0, y0) -> None:
    """(F7t1) Every $1B of the map at its frame first + k."""
    for x, y, f0 in anim_records(prog, stage):
        draw(lay, prog, cells, arc, ANIM, f0 + k, x, y, lambda i: True, x0, y0)


def solid_cells(prog, cells, arc, stage):
    """The objects and their cells: (objects, [(col, row, k1, k2, [16 x 16 RGBA pictures])]); a bar's next
    field is its last frame."""
    objs = solid_objects(prog, stage)
    pics = []                                       # each object's picture over the world, at full size
    for t, x, y, _, nxt, kind in objs:
        lay = np.zeros((1024, 2048, 4), np.uint8)
        if kind == 2:
            draw(lay, prog, cells, arc, BAR, nxt, x, y, lambda i: True, 0, 0)
        elif kind == 3:
            for k in range(4):
                anim_frame(lay, prog, cells, arc, stage, k, 0, 0)
        elif kind == 4:                             # (F7t2a2) a press's gantry at x and the spawn y + 80
            gantry(lay, prog, cells, arc, x, y + 80, 0, 0)
        elif kind == 5:                             # (F10b) the fixed fighters: their cells from fighter_cells
            pass
        else:
            draw_solid(lay, prog, cells, arc, t, x, y, 0, 0)
        pics.append(lay)
    cover = {}
    for k, lay in enumerate(pics):
        ys, xs = np.nonzero(lay[..., 3])
        if not len(xs):
            continue
        for c in range((xs.min() - WORLD_X0) // 16, (xs.max() - WORLD_X0) // 16 + 1):
            for r in range((ys.min() - WORLD_Y0) // 16, (ys.max() - WORLD_Y0) // 16 + 1):
                if lay[WORLD_Y0 + 16 * r:WORLD_Y0 + 16 * r + 16, WORLD_X0 + 16 * c:WORLD_X0 + 16 * c + 16, 3].any():
                    cover.setdefault((r, c), []).append(k)
    for (r, c), ks in cover.items():                # (F10a) a cell under three objects (map 5's crate 7 at x 864
        if len(ks) > 2:                             # spills its right edge, one pixel column, into the cell of
            def npx(k):                             # crate 8 and its pickup): a crate's spill of at most 16
                return int(np.count_nonzero(pics[k][WORLD_Y0 + 16 * r:WORLD_Y0 + 16 * r + 16,
                                                     WORLD_X0 + 16 * c:WORLD_X0 + 16 * c + 16, 3]))
            k = min((k for k in ks if objs[k][5] == 0), key=npx, default=None)   # pixels is left out there
            if k is not None and npx(k) <= 16:      # (the engine's cells take two objects)
                print(f"stage {stage}: map cell {c},{r}: object {k}'s {npx(k)} pixels left out (three objects)")
                ks.remove(k)
    out = []
    for (r, c), ks in sorted(cover.items()):
        if len(ks) > 2 or (len(ks) == 2 and {2, 3} & {objs[ks[0]][5], objs[ks[1]][5]}):
            raise SystemExit(f"stage {stage}: map cell {c},{r} under objects {ks} (two at most, no bar or "
                             f"animated scenery among two)")
        y0, x0 = WORLD_Y0 + 16 * r, WORLD_X0 + 16 * c

        def part(k):
            return pics[k][y0:y0 + 16, x0:x0 + 16]

        def over(*ks2):                             # the first object listed in front
            cell = np.zeros((16, 16, 4), np.uint8)
            for k in reversed(ks2):
                p = part(k)
                cell = np.where(p[..., 3:] > 0, p, cell)
            return cell
        if len(ks) == 1 and objs[ks[0]][5] == 2:    # a bar: its background, its foot, its shaft
            t, x, y, _, nxt, _ = objs[ks[0]]
            i = r - (y - 55 - WORLD_Y0) // 16       # (its frame 1's cell: y - 55, MAP2_TRUTH.md 4.10)
            ps = [np.zeros((16, 16, 4), np.uint8)]
            for f in (i + 1, i + 2):                # the cell's foot in frame i + 1, its shaft in i + 2 on
                lay = np.zeros((16, 16, 4), np.uint8)
                draw(lay, prog, cells, arc, BAR, min(f, nxt), x, y, lambda j: True, x0, y0)
                ps.append(lay)
            out.append((c, r, ks[0], -1, ps))
        elif len(ks) == 1 and objs[ks[0]][5] == 3:  # (F7t1) animated scenery: its four frames in turn
            ps = []
            for k in range(4):
                lay = np.zeros((16, 16, 4), np.uint8)
                anim_frame(lay, prog, cells, arc, stage, k, x0, y0)
                ps.append(lay)
            out.append((c, r, ks[0], -1, ps))
        elif len(ks) == 1:
            out.append((c, r, ks[0], -1, [np.zeros((16, 16, 4), np.uint8), part(ks[0])]))
        else:
            out.append((c, r, ks[0], ks[1], [np.zeros((16, 16, 4), np.uint8), part(ks[0]), part(ks[1]),
                                             over(ks[0], ks[1])]))
    kf = next((k for k, o in enumerate(objs) if o[5] == 5), None)
    if kf is not None:                              # (F10b) the fixed fighters' cells: k2 64 + the fighter
        ffl, fcs = fighter_cells(prog, cells, arc, stage)
        taken = {(c, r) for c, r, *_ in out}
        for c, r, i, ps in fcs:
            if (c, r) in taken:
                raise SystemExit(f"stage {stage}: map cell {c},{r} under a solid and fighter {i}")
            out.append((c, r, kf, 64 + i, ps))
        out.sort(key=lambda e: (e[1], e[0]))
        FF_LINES[:] = ffl
    print(f"stage {stage}: {len(objs)} solid objects over {len(out)} map cells "
          f"({sum(1 for o in out if o[3] >= 0)} under two)")
    return objs, out


def layer_for(prog, cells, arc, stage, width, height, v58):
    """A VDP's props layer and its animated part: (layer, [(box, phases)])."""
    layer = np.zeros((height, width, 4), np.uint8)
    anims = []
    for typ, x, y, moving, frames, ticks, shift58 in props_of(prog, stage):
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
    for rec, typ, frame, x, y in backs(prog, stage):       # the girder rail, behind the sprites
        draw(layer, prog, cells, arc, typ, frame, x, y, lambda i: True)
        print(f"stage {stage}: record {rec} ${typ:02X}.{frame} at {x},{y} into the tiles, behind the sprites")
    for _, typ, frame, x, y, mir in scenery(prog, stage):  # the rubble and the railings, at their places
        draw(layer, prog, cells, arc, typ, frame, x, y, lambda i: True, facing=mir)     # in both layers
    for x, crates in stacks(prog, stage) if stage in CRATE_STAGES else []:   # the crates, all present
        for y, t, _ in crates:                                                # (the map's first state)
            draw_solid(layer, prog, cells, arc, t, x, y)
    return layer, anims


def main(argv: list[str]) -> int:
    if len(argv) not in (8, 9):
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
    if len(argv) == 9:                          # the scenery pieces' opaque pixels (F5's b5)
        front = Path(argv[8])
        front.unlink(missing_ok=True)
        fl = front_lines(prog, cells, arc, stage, width, height)
        if fl:
            front.write_text("\n".join(fl) + "\n")
    for p in (base.with_name(base.stem + "_solids.png"), base.with_name(base.stem + "_solids.txt")):
        p.unlink(missing_ok=True)
    if stage in SOLID_STAGES or stage in ANIM_STAGES:
        objs, scs = solid_cells(prog, cells, arc, stage)
        lines = ["obj " + " ".join(str(v) for v in o) for o in objs]
        lines += [f"cell {c} {r} {k1} {k2} {len(ps)}" for c, r, k1, k2, ps in scs]
        lines += FF_LINES                       # (F10b) the fixed fighters' records
        Image.fromarray(np.concatenate([p for *_, ps in scs for p in ps]), "RGBA").save(
            base.with_name(base.stem + "_solids.png"))
        base.with_name(base.stem + "_solids.txt").write_text("\n".join(lines) + "\n")
    cs = crate_states(prog, cells, arc, stage) if stage in CRATE_STAGES else []
    for p in (base.with_name(base.stem + "_crates.png"), base.with_name(base.stem + "_crates.txt")):
        p.unlink(missing_ok=True)
    if cs:
        lines, pics = [], []
        for box, data, states in cs:
            lines.append("stack " + " ".join(str(v) for v in box) + " " + " ".join(str(st) for st in sorted(states)))
            lines += ["crate " + " ".join(str(v) for v in d) for d in data]
            pics += [states[st] for st in sorted(states)]
        w = max(p.shape[1] for p in pics)
        Image.fromarray(np.concatenate([np.pad(p, ((0, 0), (0, w - p.shape[1]), (0, 0))) for p in pics]),
                        "RGBA").save(base.with_name(base.stem + "_crates.png"))
        base.with_name(base.stem + "_crates.txt").write_text("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
