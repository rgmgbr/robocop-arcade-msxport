#!/usr/bin/env python3
"""A stage's play field rebuilt from the arcade's own data (M1 of docs/PORT_PLAN.md).

The level map format (docs/ARCADE_ANALYSIS.md, "Level maps"): per stage, a 16 x 16 block map
(bytes, 0 = empty) of 256-pixel blocks, each block 16 x 16 tile words (bits 11-0 the tile, 15-12
the palette), through the pointer tables at $20000/$20038 (front layer, tiles1) and $20054/$20070
(back layer, tiles2) of the 68000 program. Tiles are decoded with MAME's layout (four bit planes,
one per quarter of the region) and coloured with a palette RAM dump of the stage (tiles1 palettes
at 512, tiles2 at 768; xBGR_888: word = G<<8 | R, ext low byte = B).

Writes <out>/stage<N>_front.png (pen 0 transparent), _back.png (opaque, as MAME draws the back
layer) and _joined.png: the front over the back, which the port scrolls as one picture (no
parallax). The back scrolls slower than the front (a quarter of the camera's moves where the stage's
$24C2 record holds -2: maps 1, 4, 5 both ways, map 7 across only; REA, FUN_2358 and FUN_44D4) and
starts at the front's scroll, so it is laid at 1:1 in world coordinates (as the arcade shows it at
the stage's start) and repeated across the stage:
- when its block map repeats with a period shorter than its width (map 4: 1 2 1 2 under 3 3 3 3,
  map 5: 1 1 1 1, map 7: 1 2 1 2), by that period of blocks, world-aligned: no seam at all;
- else (stage 1: 1 2 3) its whole width, with the smallest phase that puts every seam behind fully
  opaque front columns (a building).
A tile code past the region's end is taken modulo its count, as MAME's tile_data::set does (map 6's
back blocks pointer, $2FBA8, points at the block maps: its words are not tiles).
Prints the block maps' used extents and the distinct tiles. With --check FRAME.png (a MAME snapshot
of the stage), finds the front layer's position in it and reports how many of the front's opaque
pixels match.

usage: levelmap.py <set .zip> <maincpu.bin> <pal.bin> <palx.bin> <stage> <out dir> [--check FRAME.png]
(needs numpy and Pillow)
"""
from __future__ import annotations

import struct
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

REGIONS = {
    "tiles1": ([("ep20", 0), ("ep21", 0x10000), ("ep18", 0x20000), ("ep19", 0x30000)], 0x40000, 512),
    "tiles2": ([("ep14", 0), ("ep15", 0x8000), ("ep16", 0x10000), ("ep17", 0x18000)], 0x20000, 768),
}
TABLES = {"front": (0x20000, 0x20038, "tiles1"), "back": (0x20054, 0x20070, "tiles2")}


def decode_tiles(region: bytes) -> np.ndarray:
    """All 16x16 tiles of a region as pen arrays (n, 16, 16), MAME's tilelayout."""
    q = len(region) // 4
    n = q // 32
    planes = np.frombuffer(region, np.uint8).reshape(4, n, 32)
    out = np.zeros((n, 16, 16), np.uint8)
    for bit, quarter in ((3, 1), (2, 3), (1, 0), (0, 2)):
        p = planes[quarter]
        left = np.unpackbits(p[:, 16:32], axis=1).reshape(n, 16, 8)
        right = np.unpackbits(p[:, 0:16], axis=1).reshape(n, 16, 8)
        out |= (np.concatenate([left, right], axis=2) << bit).astype(np.uint8)
    return out


def palette(pal: bytes, palx: bytes) -> np.ndarray:
    main = struct.unpack(">1024H", pal)
    ext = struct.unpack(">1024H", palx)
    return np.array([(m & 0xFF, m >> 8, e & 0xFF) for m, e in zip(main, ext)], np.uint8)


def layer(prog: bytes, stage: int, which: str, tiles: np.ndarray, pal: np.ndarray):
    map_tab, blk_tab, region = TABLES[which]
    s = (stage - 1) * 4
    bmap_at = struct.unpack_from(">I", prog, map_tab + s)[0]
    blocks_at = struct.unpack_from(">I", prog, blk_tab + s)[0]
    bmap = np.frombuffer(prog[bmap_at:bmap_at + 256], np.uint8).reshape(16, 16)
    used = np.argwhere(bmap)
    base = REGIONS[region][2]
    pens = np.zeros((4096, 4096), np.uint8)
    pals = np.zeros((4096, 4096), np.uint8)
    codes = set()
    for by in range(16):
        for bx in range(16):
            b = int(bmap[by, bx])
            if not b:
                continue
            words = struct.unpack_from(">256H", prog, blocks_at + (b - 1) * 0x200)
            for t, w in enumerate(words):
                ty, tx = divmod(t, 16)
                y0, x0 = by * 256 + ty * 16, bx * 256 + tx * 16
                code = (w & 0xFFF) % len(tiles)     # (MAME: rawcode % elements)
                pens[y0:y0 + 16, x0:x0 + 16] = tiles[code]
                pals[y0:y0 + 16, x0:x0 + 16] = w >> 12
                codes.add(code)
    rgb = pal[base + pals.astype(np.int32) * 16 + pens]
    return bmap, used, pens, rgb, codes, (bmap_at, blocks_at)


def seam_ok(opaque_col: np.ndarray, bw: int, phase: int) -> bool:
    """Whether every seam of the back repeated every bw pixels, shifted by phase, falls between two
    fully opaque front columns."""
    seams = [x for x in range(1, len(opaque_col)) if (x + phase) % bw == 0]
    return all(opaque_col[x - 1] and opaque_col[x] for x in seams)


def seam_phase(opaque_col: np.ndarray, bw: int) -> int:
    """The smallest phase whose seams all hide behind the front (0 when none does)."""
    return next((p for p in range(bw) if seam_ok(opaque_col, bw, p)), 0)


def block_period(bmap: np.ndarray, rows: range, cols: range) -> int | None:
    """The smallest period k (in blocks, below the box's width) with which every used row of the
    block map repeats: blocks k apart are equal wherever both are set, and every row that holds a
    block holds one in each of the k phases. None when there is none."""
    for k in range(1, len(cols)):
        ok = True
        for r in rows:
            row = [int(bmap[r, c]) for c in cols]
            if not any(row):
                continue
            for ph in range(k):
                vals = {v for v in row[ph::k] if v}
                if len(vals) != 1:
                    ok = False
                    break
            if not ok:
                break
        if ok:
            return k
    return None


def periodic_back(b_rgb: np.ndarray, bmap: np.ndarray, back_used: np.ndarray, k: int,
                  front_rows: range, front_cols: range) -> np.ndarray:
    """The back under the front's box at 1:1 in world coordinates, each block row repeated every k
    blocks (the block map's own period) from the back's first used column; rows without back
    blocks keep what the back layer draws there (tile 0: palette 0, pen 0)."""
    (by0, bx0), (by1, bx1) = back_used.min(0), back_used.max(0)
    out = np.zeros((256 * len(front_rows), 256 * len(front_cols), 3), np.uint8)
    for i, r in enumerate(front_rows):
        for j, c in enumerate(front_cols):
            src = (r, c)
            if by0 <= r <= by1:
                ph = (c - bx0) % k
                cand = [cc for cc in range(bx0 + ph, bx1 + 1, k) if bmap[r, cc]]
                if cand and not (bx0 <= c <= bx1 and bmap[r, c]):
                    src = (r, cand[0])
            out[256 * i:256 * (i + 1), 256 * j:256 * (j + 1)] = \
                b_rgb[256 * src[0]:256 * (src[0] + 1), 256 * src[1]:256 * (src[1] + 1)]
    return out


def search(mask: np.ndarray, rgb: np.ndarray, frame: np.ndarray, top: int = 24, bottom: int = 16):
    """Where the layer (opaque mask, colours) sits in a snapshot: a coarse pass on every 4th pixel
    and position, then a full pass within 4 pixels. The HUD's rows are left out. Returns
    (share of the layer's opaque pixels that match, x, y)."""
    fh, fw = frame.shape[:2]
    H, W = mask.shape
    fr = frame[top:fh - bottom]

    def score(x: int, y: int, step: int) -> float:
        m = mask[y + top:y + fh - bottom, x:x + fw][::step, ::step]
        n = m.sum()
        if n < max(50, m.size // 4):  # (an L-shaped map: a sliver of the front is no match)
            return -1.0
        eq = (rgb[y + top:y + fh - bottom, x:x + fw][::step, ::step] == fr[::step, ::step]).all(-1)
        return float((eq & m).sum()) / n

    best = (-1.0, 0, 0)
    for y in range(0, H - fh + 1, 4):
        for x in range(0, W - fw + 1, 4):
            s = score(x, y, 4)
            if s > best[0]:
                best = (s, x, y)
    _, bx, by = best
    best = (-1.0, bx, by)
    for y in range(max(0, by - 4), min(H - fh, by + 4) + 1):
        for x in range(max(0, bx - 4), min(W - fw, bx + 4) + 1):
            s = score(x, y, 1)
            if s > best[0]:
                best = (s, x, y)
    return best if best[0] >= 0 else None


def main(argv: list[str]) -> int:
    args = [a for a in argv[1:] if a != "--check"]
    check = argv[argv.index("--check") + 1] if "--check" in argv else None
    if check:
        args.remove(check)
    if len(args) != 6:
        print(__doc__.strip().splitlines()[-2], file=sys.stderr)
        return 2
    zip_path, prog_path, pal_path, palx_path, stage, out = args
    stage = int(stage)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    prog = Path(prog_path).read_bytes()
    pal = palette(Path(pal_path).read_bytes(), Path(palx_path).read_bytes())
    with zipfile.ZipFile(zip_path) as z:
        files = {n: z.read(n) for n in z.namelist()}
    res = {}
    for which in ("front", "back"):
        parts, size, _ = REGIONS[TABLES[which][2]]
        region = bytearray(size)
        for f, off in parts:
            region[off:off + len(files[f])] = files[f]
        tiles = decode_tiles(bytes(region))
        res[which] = layer(prog, stage, which, tiles, pal)
        bmap, used, pens, rgb, codes, ptrs = res[which]
        if len(used) == 0:      # (stage 2's back layer: an empty block map, nothing drawn)
            print(f"stage {stage} {which}: block map ${ptrs[0]:X}, blocks ${ptrs[1]:X}: no block used")
            continue
        (y0, x0), (y1, x1) = used.min(0), used.max(0)
        print(f"stage {stage} {which}: block map ${ptrs[0]:X}, blocks ${ptrs[1]:X}; blocks used "
              f"{len(used)} in rows {y0}-{y1} x columns {x0}-{x1} "
              f"({(x1 - x0 + 1) * 256} x {(y1 - y0 + 1) * 256} px); distinct tiles {len(codes)}")
        for row in bmap[y0:y1 + 1]:
            print("    " + " ".join(f"{v:2d}" for v in row[x0:x1 + 1]))
    f_pens, f_rgb = res["front"][2], res["front"][3]
    b_rgb = res["back"][3]
    (fy0, fx0), (fy1, fx1) = res["front"][1].min(0), res["front"][1].max(0)
    box = (slice(fy0 * 256, (fy1 + 1) * 256), slice(fx0 * 256, (fx1 + 1) * 256))
    front = np.dstack([f_rgb, np.where(f_pens > 0, 255, 0).astype(np.uint8)])[box]
    Image.fromarray(front).save(out / f"stage{stage}_front.png")
    Image.fromarray(b_rgb[box]).save(out / f"stage{stage}_back.png")
    # No parallax: the back layer at 1:1 under the front, aligned at the stage's start (world
    # coordinates: both layers start at the camera's start, FUN_2358) and repeated across its width
    # (it scrolls at a quarter of the camera's speed, so it is narrower). With no back layer (maps 2
    # and 3), black under the front's transparent pixels.
    fh_, fw_ = front.shape[:2]
    f_opaque = (f_pens > 0)[box]
    if len(res["back"][1]) == 0:
        joined = np.where(f_opaque[..., None], f_rgb[box], 0).astype(np.uint8)
        print("no back layer: black under the front")
    else:
        b_map, b_used = res["back"][0], res["back"][1]
        (by0, bx0), (by1, bx1) = b_used.min(0), b_used.max(0)
        k = block_period(b_map, range(by0, by1 + 1), range(bx0, bx1 + 1))
        if k is not None:
            back_full = periodic_back(b_rgb, b_map, b_used, k, range(fy0, fy1 + 1), range(fx0, fx1 + 1))
            print(f"back repeated every {k} block(s) ({256 * k} px), world-aligned: its block map's own period")
        else:
            back_box = b_rgb[by0 * 256:(by1 + 1) * 256, bx0 * 256:(bx1 + 1) * 256]
            bw = back_box.shape[1]
            opaque_col = f_opaque.all(0)  # front columns that hide the back on every row
            phase = seam_phase(opaque_col, bw)
            reps = -(-(fw_ + phase) // bw)
            back_wide = np.tile(back_box, (1, reps, 1))[:, phase:phase + fw_]
            print(f"back repeated every {bw} px, phase {phase}: every seam behind an opaque front column"
                  if seam_ok(opaque_col, bw, phase) else f"back repeated every {bw} px, phase {phase}: a seam stays visible")
            back_full = np.zeros((fh_, fw_, 3), np.uint8)
            top = (by0 - fy0) * 256     # the back's rows at their world place (stage 1: the same row)
            src0, dst0 = max(0, -top), max(0, top)
            rows = max(0, min(fh_ - dst0, back_wide.shape[0] - src0))
            back_full[dst0:dst0 + rows] = back_wide[src0:src0 + rows]
        joined = np.where(f_opaque[..., None], f_rgb[box], back_full)
    Image.fromarray(joined).save(out / f"stage{stage}_joined.png")
    print(f"pictures: {out}/stage{stage}_front.png, _back.png, _joined.png ({joined.shape[1]} x {joined.shape[0]})")
    if check:
        frame = np.asarray(Image.open(check).convert("RGB")).astype(np.int16)
        mask = (f_pens > 0)[box]
        rgb = f_rgb[box].astype(np.int16)
        best = search(mask, rgb, frame)
        if best:
            score, x, y = best
            print(f"check: the front layer matches {100 * score:.2f} % of its opaque pixels in {check} "
                  f"at x {x + fx0 * 256}, y {y + fy0 * 256} (world pixels)")
            fh, fw = frame.shape[:2]       # the joined picture there (the snapshot's sprites and HUD
            win = joined[y:y + fh, x:x + fw].astype(np.int16)       # count as misses)
            eq = (win == frame[:win.shape[0], :win.shape[1]]).all(-1)
            behind = ~mask[y:y + fh, x:x + fw]
            print(f"check: the joined picture matches {100 * eq.mean():.2f} % of the snapshot's pixels there, "
                  f"{100 * eq[behind].mean() if behind.any() else 100.0:.2f} % of those where the front is transparent")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
