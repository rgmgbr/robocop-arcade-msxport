#!/usr/bin/env python3
"""The whole port's ROM budget (docs/ROM_BUDGET.md): what the six stages need, measured from the
arcade's own data and priced at what stage 1's conversions cost on the MSX.

- The play fields: each stage's front and back layers from the 68000 program's block maps and blocks
  (docs/ARCADE_ANALYSIS.md, "Level maps"; tools/levelmap.py's format), joined as the port joins them
  (the back at 1:1 under the front, repeated): a joined 16 x 16 cell is the front tile alone where it is
  opaque, the back tile alone where the front is empty, else the pair. Distinct joined cells are the
  MSX tiles (an upper bound: two pairs may look alike); stage 1's 391 against the port's 412 (props,
  crates, the V9958's cells) gives the extra.
- The objects: every type's frame set (the table at $38194, tools/enemy_frames.py), each frame's pieces
  rendered from the sprite ROM: its opaque pixels and its box. Each stage's spawn list (the table at
  $DB0C: $DB28, $DFD8, $E650, $F160, $F748, $FF40) says which types it places; the others come from
  code (the bosses, explosions, bullets, children).
- The price: bytes of MSX data per arcade box pixel, from stage 1's blobs: the hardware-sprite enemies
  (ENE, tools/msxenemies.py: types 01, 2B, 02, 05, 0E, 06, 1D) and the play-field pictures (ED-209
  $2C at 80 % and the motorcycle $05 at 90 %, both facings).
- The sound: every command the effects' capture holds (tools/msxsfx.py's 54 s for all 55), at the
  effects' format (8-bit PCM, 7849.9 Hz, 6,144 bytes a bank under the MSX Pico+'s B800h); the tunes
  at stage 1's measured size per tune.

usage: rombudget.py <set .zip> <maincpu.bin> [--json out.json]
"""
from __future__ import annotations

import json
import struct
import sys
import zipfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from enemy_frames import SETS, frame_set, pieces  # noqa: E402
from levelmap import REGIONS, TABLES, decode_tiles  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

SPAWN_TABLE = 0xDB0C
BANK = 8192


def region(zip_path: Path, name: str) -> np.ndarray:
    files, size, _ = REGIONS[name]
    buf = bytearray(size)
    with zipfile.ZipFile(zip_path) as z:
        for f, off in files:
            d = z.read(f)
            buf[off:off + len(d)] = d
    return decode_tiles(bytes(buf))


def layer_words(prog: bytes, stage: int, which: str, ntiles: int) -> dict[tuple[int, int], int]:
    """(world cell y, x) -> tile word (tile modulo the region's count, palette), the layer's used cells."""
    map_tab, blk_tab, _ = TABLES[which]
    s = (stage - 1) * 4
    bmap_at = struct.unpack_from(">I", prog, map_tab + s)[0]
    blocks_at = struct.unpack_from(">I", prog, blk_tab + s)[0]
    bmap = prog[bmap_at:bmap_at + 256]
    out = {}
    for by in range(16):
        for bx in range(16):
            b = bmap[by * 16 + bx]
            if not b:
                continue
            words = struct.unpack_from(">256H", prog, blocks_at + (b - 1) * 0x200)
            for t, w in enumerate(words):
                ty, tx = divmod(t, 16)
                out[(by * 16 + ty, bx * 16 + tx)] = ((w & 0xFFF) % ntiles) | (w & 0xF000)
    return out


def stage_tiles(prog: bytes, stage: int, front_t: np.ndarray, back_t: np.ndarray) -> dict:
    front = layer_words(prog, stage, "front", len(front_t))
    back = layer_words(prog, stage, "back", len(back_t))
    if not front:
        return dict(cells=0)
    ys = [y for y, _ in front]
    xs = [x for _, x in front]
    y0, y1, x0, x1 = min(ys), max(ys), min(xs), max(xs)
    bys = sorted({y for y, _ in back}) or [0]
    bxs = sorted({x for _, x in back}) or [0]
    bw = max(bxs) - min(bxs) + 1
    joined = set()
    for (y, x), w in front.items():
        pens = front_t[w & 0xFFF]
        opaque = int((pens != 0).sum())
        bw_ = back.get((y, min(bxs) + (x - x0) % bw)) if back else None
        if opaque == 256 or bw_ is None:
            joined.add(("f", w))
        elif opaque == 0:
            joined.add(("b", bw_))
        else:
            joined.add(("fb", w, bw_))
    return dict(cells=len(front), rows=(y1 - y0 + 1), cols=(x1 - x0 + 1), front=len(set(front.values())),
                back=len(set(back.values())), joined=len(joined), height_px=16 * (y1 - y0 + 1),
                width_px=16 * (x1 - x0 + 1))


def spawn_types(prog: bytes) -> list[set[int]]:
    out = []
    for st in range(6):
        at = struct.unpack_from(">I", prog, SPAWN_TABLE + 4 * st)[0]
        types = set()
        while at + 24 <= len(prog):
            t = prog[at]
            tx = struct.unpack_from(">h", prog, at + 2)[0]
            if tx == -1 or (t == 0 and prog[at + 1] == 0):
                break
            if t != 0xFF:
                types.add(t)
            at += 24
        out.append(types)
    return out


def type_frames(prog: bytes, cells: np.ndarray) -> dict[int, dict]:
    """Each type's frames: the count, their opaque pixels and their boxes (one facing); a frame record
    another type has already counted (sets point at each other's records) is not counted again."""
    out = {}
    seen: set[int] = set()
    for typ in range(1, 0x60):
        try:
            recs = frame_set(prog, typ)
        except struct.error:
            break
        if not recs:
            continue
        nfr, opaque, box = 0, 0, 0
        shared = sum(1 for at in recs if at in seen)
        for at in recs:
            if at in seen:
                continue
            seen.add(at)
            try:
                pcs = pieces(prog, at)
            except struct.error:
                continue
            if not pcs or len(pcs) > 64:
                continue
            xs0, ys0, xs1, ys1 = [], [], [], []
            op = 0
            for flags, dy, code, colour, dx, pal in pcs:
                tall = 1 << ((flags >> 11) & 3) if flags & 0x1800 else 1
                for k in range(tall):
                    c = (code + k) % len(cells)
                    op += int((cells[c] != 0).sum())
                xs0.append(dx)
                ys0.append(dy)
                xs1.append(dx + 16)
                ys1.append(dy + 16 * tall)
            nfr += 1
            opaque += op
            box += (max(xs1) - min(xs0)) * (max(ys1) - min(ys0))
        out[typ] = dict(frames=nfr, opaque=opaque, box=box, records=len(recs), shared=shared)
    return out


# Stage 1's measured prices (its blobs, build/conv): the hardware-sprite enemies' ENE, 90,112 bytes for
# types 01, 2B, 02, 1D (72,704 box pixels, one facing) and the composites 05 (the bike at 80 %), 0E (the
# explosions at 2/3), 06 (the wheels): about 35,600 more; ED-209's play-field cells, 63,488 bytes for its
# 88,928 (80 %, both facings, its gun and smoke). Other prices: a tile 128 bytes (the port's 412 for the
# 371 joined cells this count gives stage 1: props, crates, the V9958's cells); the effects' PCM 54 s of
# all 55 commands at 7,849.9 Hz, 6,144 bytes a bank; stage 1's two tunes 9,219 bytes for 4,528 ticks.
ENE_BYTES, ENE_PIXELS = 90112, 72704 + 35600
PF_BYTES, PF_PIXELS = 63488, 88928
BIG_BOX = 8000          # a frame of more box pixels: drawn in the play field (a boss's size), else sprites
TILE_EXTRA = 412 / 371
SFX_SECONDS, SFX_RATE, SFX_PAGE = 54.0, 7849.9, 6144


def budget(res: dict) -> dict:
    types = res["types"]
    reg = sum(v["box"] for v in types.values() if v["frames"] and v["box"] / v["frames"] < BIG_BOX)
    big = sum(v["box"] for v in types.values() if v["frames"] and v["box"] / v["frames"] >= BIG_BOX)
    tiles = sum(st["joined"] for st in res["stages"].values() if st.get("cells")) * TILE_EXTRA
    sfx = SFX_SECONDS * SFX_RATE / SFX_PAGE
    rows = [
        ("code: fixed 2, RAM 1, far 6, sound 1, stage logic 2", 12, "stage 1: 6 (far 2)"),
        ("RoboCop's sprites (all his frames)", 12, "measured (SPR)"),
        ("HUD", 1, "measured"),
        (f"tiles: {round(tiles)} for the 6 stages, 128 bytes each", tiles * 128 / BANK, "counted from the block maps"),
        ("maps (one bank a stage) and spawn lists", 9, "stage 1: 2"),
        (f"enemies in sprites: {reg} box pixels at {ENE_BYTES / ENE_PIXELS:.2f} bytes",
         reg * ENE_BYTES / ENE_PIXELS / BANK, "every type's frames, priced as stage 1's"),
        (f"big objects and bosses in the play field: {big} at {PF_BYTES / PF_PIXELS:.2f}",
         big * PF_BYTES / PF_PIXELS / BANK, "ED-209's price"),
        ("composites, props, effects outside the frame sets", 20, "stage 1: 10 (bike 6, boom, gren, field 2)"),
        (f"sound effects: all 55 commands, {SFX_SECONDS:.0f} s of PCM", sfx, "stage 1's 31: 40 banks"),
        ("tunes: the 13 ($31-$3D)", 8, "stage 1's 2: 9,219 bytes"),
        ("front: title, story, attract, bonus, ending", 28, "stage 1's: 10"),
    ]
    total = sum(r[1] for r in rows)
    holes = sfx * (BANK - SFX_PAGE) / BANK      # the effects' banks' B800h-BFFFh: tile strips (2 KB each)
    mirror = big * PF_BYTES / PF_PIXELS / BANK / 2  # one facing kept, mirrored when its cells are loaded
    return dict(rows=rows, total=total, holes=holes, mirror=mirror, saved=total - holes - mirror)


def main(argv: list[str]) -> int:
    if len(argv) not in (3, 5):
        print(__doc__, file=sys.stderr)
        return 2
    zp, prog = Path(argv[1]), Path(argv[2]).read_bytes()
    front_t, back_t = region(zp, "tiles1"), region(zp, "tiles2")
    res: dict = {"stages": {}, "types": {}, "spawns": []}
    for st in range(1, 7):
        res["stages"][st] = stage_tiles(prog, st, front_t, back_t)
    res["spawns"] = [sorted(s) for s in spawn_types(prog)]
    cells = sprite_cells(zp)
    res["types"] = {f"{t:02X}": v for t, v in type_frames(prog, cells).items()}
    for st in range(1, 7):
        print(f"stage {st}: {res['stages'][st]}")
    for st, s in enumerate(res["spawns"], 1):
        print(f"stage {st} spawns: {' '.join(f'{t:02X}' for t in s)}")
    for t, v in res["types"].items():
        print(f"type {t}: {v}")
    res["budget"] = budget(res)
    print()
    for name, banks, note in res["budget"]["rows"]:
        print(f"{name:<52} {banks:6.1f}  {note}")
    b = res["budget"]
    print(f"{'total, the formats as they are':<52} {b['total']:6.1f}  ({b['total'] * BANK / 2**20:.2f} MiB of 2)")
    print(f"{'total, with the two economies':<52} {b['saved']:6.1f}  ({b['saved'] * BANK / 2**20:.2f} MiB of 2)")
    if len(argv) == 5:
        Path(argv[4]).write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
