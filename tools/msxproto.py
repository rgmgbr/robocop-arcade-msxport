#!/usr/bin/env python3
"""MSX picture prototypes of one arcade frame (stage 4 of docs/MSX_FEASIBILITY.md).

Inputs (make frame): build/mame/frame/snap/robocop/0000.png (full frame), 0001.png (no sprites),
frame_pal.bin/frame_palx.bin (palette RAM: word = G<<8 | R, ext low byte = B; MAME's xBGR_888) and
frame_spr.bin (sprite RAM), plus the set for the sprite graphics.

Background (0001.png, lines 14-225 = the MSX's 212):
- sc5: 16 colours out of the V9938's 512, k-means over the 3-bit colours, no dithering;
  sc5.vram (27,136 bytes, high nibble = left pixel) and sc5.pal (V9938 palette, 2 bytes a colour).
- sc8: SCREEN 8's fixed GGGRRRBB colours, nearest, no dithering; sc8.vram (54,272 bytes).
- sc12: MSX2+ YJK, 4-pixel groups (Y = (4B + 2R + G) / 8 per pixel, J and K the group's mean of
  R - Y and G - Y); sc12.vram (54,272 bytes).
- A preview PNG of each, decoded the way the VDP decodes it.
Sprites: every sprite cell of frame_spr.bin rendered from the set's graphics (MAME's layout) into
sprites.png, checked against the full frame (pixels where only sprites can differ), and listed.

usage: msxproto.py <set .zip> <frame dir> <output dir>    (needs numpy and Pillow)
"""
from __future__ import annotations

import struct
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

TOP, LINES = 14, 212
SPRITE_FILES = [("ep07", 0), ("ep06", 0x10000), ("ep11", 0x20000), ("ep10", 0x30000),
                ("ep09", 0x40000), ("ep08", 0x50000), ("ep13", 0x60000), ("ep12", 0x70000)]


def to3(c: np.ndarray) -> np.ndarray:
    return np.rint(c.astype(np.float64) * 7 / 255).astype(np.int64)


def sc5(img: np.ndarray, out: Path) -> None:
    q = to3(img).reshape(-1, 3)
    colours, counts = np.unique(q, axis=0, return_counts=True)
    k = min(16, len(colours))
    centres = colours[np.argsort(-counts)[:k]].astype(np.float64)
    for _ in range(30):  # weighted k-means over the distinct 3-bit colours
        d = ((colours[:, None, :] - centres[None, :, :]) ** 2).sum(-1)
        lab = d.argmin(1)
        for j in range(k):
            m = lab == j
            if m.any():
                centres[j] = (colours[m] * counts[m, None]).sum(0) / counts[m].sum()
    pal = np.unique(np.clip(np.rint(centres), 0, 7).astype(np.int64), axis=0)
    d = ((q[:, None, :] - pal[None, :, :]) ** 2).sum(-1)
    idx = d.argmin(1).reshape(img.shape[:2])
    (out / "sc5.vram").write_bytes(((idx[:, 0::2] << 4) | idx[:, 1::2]).astype(np.uint8).tobytes())
    p = np.zeros((16, 3), np.int64)
    p[:len(pal)] = pal
    (out / "sc5.pal").write_bytes(bytes(b for r, g, b_ in p for b in ((r << 4) | b_, g)))
    Image.fromarray((p[idx] * 255 // 7).astype(np.uint8)).save(out / "sc5.png")
    print(f"sc5: {len(colours)} distinct 3-bit colours in the source, {len(pal)} kept")


def sc8(img: np.ndarray, out: Path) -> None:
    r, g = to3(img[..., 0]), to3(img[..., 1])
    b = np.rint(img[..., 2].astype(np.float64) * 3 / 255).astype(np.int64)
    (out / "sc8.vram").write_bytes(((g << 5) | (r << 2) | b).astype(np.uint8).tobytes())
    b3 = np.array([0, 2, 4, 7])[b]  # SCREEN 8 blue: 2 bits on the 3-bit scale
    Image.fromarray((np.stack([r, g, b3], -1) * 255 // 7).astype(np.uint8)).save(out / "sc8.png")


def sc12(img: np.ndarray, out: Path) -> None:
    c = np.rint(img.astype(np.float64) * 31 / 255)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    y = np.clip(np.rint((4 * b + 2 * r + g) / 8), 0, 31)
    h, w = y.shape
    grp = lambda a: a.reshape(h, w // 4, 4).mean(-1)
    j = np.clip(np.rint(grp(r - y)), -32, 31).astype(np.int64)
    k = np.clip(np.rint(grp(g - y)), -32, 31).astype(np.int64)
    ju, ku = j & 63, k & 63
    low = np.stack([ku & 7, ku >> 3, ju & 7, ju >> 3], -1).reshape(h, w)
    (out / "sc12.vram").write_bytes(((y.astype(np.int64) << 3) | low).astype(np.uint8).tobytes())
    jj, kk = np.repeat(j, 4, 1), np.repeat(k, 4, 1)
    rr = np.clip(y + jj, 0, 31)
    gg = np.clip(y + kk, 0, 31)
    bb = np.clip(np.rint((5 * y - 2 * jj - kk) / 4), 0, 31)
    Image.fromarray((np.stack([rr, gg, bb], -1) * 255 / 31).astype(np.uint8)).save(out / "sc12.png")


def sprites(zip_path: Path, frame: Path, out: Path) -> None:
    with zipfile.ZipFile(zip_path) as z:
        region = bytearray(0x80000)
        for f, off in SPRITE_FILES:
            data = z.read(f)
            region[off:off + len(data)] = data
    q = 0x20000
    pal_main = struct.unpack(">1024H", (frame / "frame_pal.bin").read_bytes())
    pal_ext = struct.unpack(">1024H", (frame / "frame_palx.bin").read_bytes())
    rgb = [((m & 0xFF), (m >> 8), (e & 0xFF)) for m, e in zip(pal_main, pal_ext)]
    spr = struct.unpack(">1024H", (frame / "frame_spr.bin").read_bytes())

    def cell(code: int) -> np.ndarray:
        px = np.zeros((16, 16), np.int64)
        for bit, quarter in ((3, 1), (2, 3), (1, 0), (0, 2)):  # MAME planes {1/4, 3/4, 0/4, 2/4}
            base = quarter * q + code * 32
            for row in range(16):
                for half, byte in ((0, base + 16 + row), (8, base + row)):
                    v = region[byte]
                    for x in range(8):
                        if v & (0x80 >> x):
                            px[row, half + x] |= 1 << bit
        return px

    canvas = np.zeros((256, 256, 4), np.uint8)
    offs, rows = 0, []
    while offs < 256:
        w0, w1, w2 = spr[offs * 4], spr[offs * 4 + 1], spr[offs * 4 + 2]
        if not w0 & 0x8000:
            offs += 1
            continue
        h, wd = 1 << ((w0 >> 11) & 3), 1 << ((w0 >> 9) & 3)
        fx, fy = bool(w0 & 0x2000), bool(w0 & 0x4000)
        sx, sy = w2 & 0x1FF, w0 & 0x1FF
        sx, sy = 240 - (sx - 512 if sx >= 256 else sx), 240 - (sy - 512 if sy >= 256 else sy)
        colour = w2 >> 12
        for c in range(wd):
            code = spr[(offs + c) * 4 + 1] & 0x1FFF
            code &= ~(h - 1)
            for r in range(h):
                cc = code + r if fy else code + h - 1 - r
                px = cell(cc)
                if fx:
                    px = px[:, ::-1]
                if fy:
                    px = px[::-1, :]
                x0, y0 = sx - 16 * c, sy - 16 * r
                for yy in range(16):
                    for xx in range(16):
                        p, X, Y = px[yy, xx], x0 + xx, y0 + yy
                        if p and 0 <= X < 256 and 0 <= Y < 256:
                            canvas[Y, X] = (*rgb[256 + colour * 16 + p], 255)
        rows.append((offs, sx, sy - 8, wd, h, colour, w1 & 0x1FFF, fx, fy))
        offs += wd
    # MAME's snapshot shows raw lines 8..247
    shown = canvas[8:248]
    Image.fromarray(shown).save(out / "sprites.png")
    full = np.asarray(Image.open(frame / "snap/robocop/0000.png").convert("RGB"))
    m = shown[..., 3] > 0
    same = (full[m] == shown[..., :3][m]).all(-1).mean() if m.any() else 0
    print(f"sprites: {len(rows)} entries, {m.sum()} opaque pixels; {100 * same:.1f} % equal to the full frame")
    print("entry  x    y  w h pal code  flips")
    for o, x, y, wd, h, col, code, fx, fy in rows:
        print(f"{o:4}  {x:4} {y:4} {wd} {h}  {col:2}  {code:04x}  {'x' if fx else '-'}{'y' if fy else '-'}")
    hardware_estimate(shown, rows, out)


def hardware_estimate(shown: np.ndarray, rows: list, out: Path) -> None:
    """RoboCop (palette 0's entries) in MSX2 sprite mode 2: 16-pixel columns, one colour per sprite
    and line; an OR-closed palette gives 3 colours with 2 overlaid sprites and 7 with 3."""
    xs = [x - 16 * c for o, x, y, wd, h, col, *_ in rows if col == 0 for c in range(wd)]
    ys = [y - 16 * r for o, x, y, wd, h, col, *_ in rows if col == 0 for r in range(h)]
    if not xs:
        return
    x0, x1, y0, y1 = min(xs), max(xs) + 16, min(ys), max(ys) + 16
    box = shown[y0:y1, x0:x1]
    rgb3 = to3(box[..., :3])
    opaque = box[..., 3] > 0
    colours = {tuple(c) for c in rgb3[opaque]}
    need = []
    for line in range(box.shape[0]):
        n = 0
        for col in range(0, box.shape[1], 16):
            m = opaque[line, col:col + 16]
            k = len({tuple(c) for c in rgb3[line, col:col + 16][m]})
            n += 0 if k == 0 else 1 if k == 1 else 2 if k <= 3 else 3 if k <= 7 else 4
        need.append(n)
    Image.fromarray(box).resize((box.shape[1] * 4, box.shape[0] * 4), Image.NEAREST).save(out / "robocop.png")
    print(f"RoboCop: {x1 - x0}x{y1 - y0} pixels, {len(colours)} colours at 3 bits; MSX2 sprites per line "
          f"(OR-closed palette): most {max(need)}, lines needing 5+: {sum(n >= 5 for n in need)} of {len(need)}")


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    frame, out = Path(argv[2]), Path(argv[3])
    out.mkdir(parents=True, exist_ok=True)
    bg = np.asarray(Image.open(frame / "snap/robocop/0001.png").convert("RGB"))[TOP:TOP + LINES]
    sc5(bg, out)
    sc8(bg, out)
    sc12(bg, out)
    sprites(Path(argv[1]), frame, out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
