#!/usr/bin/env python3
"""Map 4's magnet ($21) as a picture of the play field (F7t1b; the main thread's decision of 2026-11-21: sprites,
one colour a line, flatten its shading across its width).

The arcade's frame (REA: obj_21 $927C, draw_20_21 $9332 = obj_draw_clip; frame 1, object palette 10): the magnet,
cells $6A3 and $6A2 side by side (32 x 16, world x - 15 to x + 16, lines y - 15 to y), and the chain, cell $6A4
repeated up 14 cells (16 px wide, x - 7 to x + 8: map columns 480, 704 and 1232, tile-aligned). The port draws the
magnet into the play field (a VDP mover on the lift's pattern, msx/liftvdp.asm) and the chain as map cells in four
phases ((y - 239) mod 16 is 0, 4, 8 or 12: the drop moves 12 px a tick, the rise 8), so both take the scenery's 16
colours: each arcade colour goes to the nearest of map 4's palette (m27/stage4.pal) in CIELAB, lightness first.

usage: msxmagnet.py SET MAINCPU FRAME_PAL FRAME_PALX STAGE4 OUT [SNAPS TRACE]
  STAGE4 the scenery's prefix (build/conv/m27/stage4: .pal, .png); SNAPS a folder of MAME walk snapshots
  (tools/mamewalk.lua snap/tNNNNN.png) and TRACE its trace.txt, for the preview's arcade side.
Writes OUT/magnetpic.inc (the pictures msx/magvdp.asm loads), OUT/magnet.npz (magnet: 16 x 32 palette indices, 0 transparent; chain: 16 x 16 indices; phases: the four
chain cells over the sky, cell 0), OUT/magnet.txt (the colour map) and OUT/magnet.png (the preview: the arcade's
pictures from MAME beside the MSX's model at the same heights, then the four chain phases).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import enemy_frames as ef  # noqa: E402

MSX_OFF = 256                   # map 4's MSX map is the arcade's world less 256 in x and y (tools/m27.py's crop)


def lab(rgb: np.ndarray) -> np.ndarray:
    c = rgb.astype(np.float64) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ m.T / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def msx_palette(pal: bytes) -> np.ndarray:
    return np.array([((pal[2 * i] >> 4 & 7) * 255 // 7, (pal[2 * i + 1] & 7) * 255 // 7, (pal[2 * i] & 7) * 255 // 7)
                     for i in range(16)], np.int32)


def nearest(src: np.ndarray, pal_rgb: np.ndarray) -> list[tuple[int, float]]:
    """Each source colour's MSX entry (1-15: entry 0 is the transparent one): lightness weighted twice the hue, and
    entries more than 20 L away left out while any is within (no light grey into dark, the project's guard)."""
    sl, pl = lab(src), lab(pal_rgb)
    out = []
    for s in sl:
        d = 2.0 * (pl[:, 0] - s[0]) ** 2 + (pl[:, 1] - s[1]) ** 2 + (pl[:, 2] - s[2]) ** 2
        d[0] = np.inf
        near = np.abs(pl[:, 0] - s[0]) <= 20
        near[0] = False
        if near.any():
            d = np.where(near, d, np.inf)
        k = int(np.argmin(d))
        out.append((k, float(np.sqrt(((pl[k] - s) ** 2).sum()))))
    return out


def main(argv: list[str]) -> int:
    if len(argv) not in (7, 9):
        print(__doc__.strip().splitlines()[-6], file=sys.stderr)
        return 2
    zset, prog = Path(argv[1]), Path(argv[2]).read_bytes()
    arc = ef.palette(Path(argv[3]).read_bytes(), Path(argv[4]).read_bytes()).astype(np.int32)
    stage, out = Path(argv[5]), Path(argv[6])
    out.mkdir(parents=True, exist_ok=True)
    cells = ef.sprite_cells(zset)
    at = ef.frame_set(prog, 0x21)[0]
    pcs = [(f, dy & 0xFF, c, col, dx, p) for (f, dy, c, col, dx, p) in ef.pieces(prog, at)]   # (dy unsigned)
    pens, pals, left, top = ef.render(ef.entries(pcs, False, 10), cells)
    rgb = arc[256 + pals.astype(np.int32) * 16 + pens.astype(np.int32)]
    opaque = pens > 0
    h, w = pens.shape                    # 240 x 32: rows top..0 (y + top .. y), columns left.. (x + left ..)
    cols = sorted({tuple(v) for v in rgb[opaque]})
    mpal = msx_palette((stage.with_suffix(".pal")).read_bytes())
    near = nearest(np.array(cols, np.int32), mpal)
    cmap = {c: k for c, (k, _) in zip(cols, near)}
    idx = np.zeros((h, w), np.uint8)
    for yy, xx in zip(*np.nonzero(opaque)):
        idx[yy, xx] = cmap[tuple(rgb[yy, xx])]
    magnet = idx[h - 16:, :]                                  # its 16 lines, the frame's last
    cx = -7 - left                                            # the chain's 16 columns in the frame
    chain = idx[h - 32:h - 16, cx:cx + 16]
    if not (idx[:h - 16, :cx] == 0).all() or not (idx[:h - 16, cx + 16:] == 0).all():
        print("msxmagnet.py: the chain is not one 16-px column", file=sys.stderr)
        return 1
    if any((idx[h - 32 - 16 * k:h - 16 - 16 * k, cx:cx + 16] != chain).any() for k in range(1, (h - 16) // 16)):
        print("msxmagnet.py: the chain's cells differ", file=sys.stderr)
        return 1
    st = np.array(Image.open(stage.with_suffix(".png")).convert("RGB")).astype(np.int32)
    sky = st[0:16, 224:240]                                   # map 4's sky over the first chain's column
    phases = []
    for p in (0, 4, 8, 12):                                   # (y - 239) mod 16: the chain's first row in the cell
        cell = np.roll(chain, p, axis=0)
        phases.append(np.where(cell[..., None] > 0, mpal[cell], sky))
    np.savez(out / "magnet.npz", magnet=magnet, chain=chain, phases=np.array(phases, np.uint8), left=left, top=top)
    def nib(rows) -> list[str]:
        return ["        db " + ", ".join(f"0{int(r[i]) << 4 | int(r[i + 1]):02X}h" for i in range(0, len(r), 2))
                for r in rows]
    inc = ["; map 4's magnet $21 (tools/msxmagnet.py; msx/magvdp.asm x_mv_load into page 3): the magnet, 16 rows of 32 px",
           "; from (x + MGP_LEFT, y - 15), then the chain's cell, 16 rows of 16 px (its row 0 at the chain's top line)",
           f"MGP_LEFT:  equ {int(left)}", "mgp_mag:"] + nib(magnet) + ["mgp_chn:"] + nib(chain) + ["mgp_end:"]
    (out / "magnetpic.inc").write_text("\n".join(inc) + "\n")
    lines = [f"$21 frame 1: {w} x {h}, left {left}, top {top}; {len(cols)} arcade colours -> MSX entries "
             f"{sorted({k for k, _ in near})}"]
    for c, (k, d) in zip(cols, near):
        lines.append(f"  arcade {c} -> entry {k} {tuple(int(v) for v in mpal[k])} dE {d:.1f}")
    (out / "magnet.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    def msx_scene(y: int, x: int = 487) -> np.ndarray:
        """The MSX's model: the scenery with the chain and the magnet at the object's (x, y)."""
        img = st.copy()
        y0, x0 = y + top - MSX_OFF, x + left - MSX_OFF
        for yy, xx in zip(*np.nonzero(idx)):
            if 0 <= y0 + yy < img.shape[0]:
                img[y0 + yy, x0 + xx] = mpal[idx[yy, xx]]
        return img

    panels = []
    if len(argv) == 9:                                       # the arcade's pictures beside the model's
        ys = {}
        for line in Path(argv[8]).read_text().splitlines():
            if line.startswith("T "):
                t = int(line.split()[1])
                m = re.search(r" \d+ 21 \d+ 487 (\d+) ", line.split("| O")[-1] if "| O" in line else "")
                if m:
                    ys[t] = int(m[1])
        mag_rgb = rgb[h - 16:, :]
        for snap in sorted(Path(argv[7]).glob("t*.png"))[:: 3][:6]:
            t = int(snap.stem[1:])
            if t not in ys:
                continue
            a = np.array(Image.open(snap).convert("RGB")).astype(np.int32)
            win = np.lib.stride_tricks.sliding_window_view(a, (16, 32, 3))[:, :, 0]
            ok = (np.abs(win - mag_rgb[None, None]) <= 24).all(axis=4) & opaque[h - 16:][None, None]
            score = ok.sum(axis=(2, 3)) / opaque[h - 16:].sum()   # (the front layer may hide its lower part)
            if score.max() < 0.5:
                continue
            ys_, xs_ = np.unravel_index(np.argmax(score), score.shape)
            ys_, xs_ = [ys_], [xs_]
            sy, sx = int(ys_[0]) + 15, int(xs_[0]) - left      # the object's (x, y) on the snapshot
            ac = a[max(0, sy - 200):sy + 40, max(0, sx - 72):sx + 40]
            m = msx_scene(ys[t])
            my, mx = ys[t] - MSX_OFF, 487 - MSX_OFF
            mc = m[my - 200:my + 40, mx - 72:mx + 40]
            hh = min(ac.shape[0], mc.shape[0])
            gap = np.full((hh, 4, 3), 255, np.int32)
            panels.append(np.concatenate([ac[:hh], gap, mc[:hh]], 1))
            panels.append(np.full((hh, 8, 3), 255, np.int32))
    ph = np.concatenate([np.concatenate([p, np.full((16, 4, 3), 255, np.int32)], 1) for p in phases], 1)
    if panels:
        hh = max(p.shape[0] for p in panels)
        top_row = np.concatenate([np.pad(p, ((0, hh - p.shape[0]), (0, 0), (0, 0)), constant_values=255)
                                  for p in panels], 1)
    else:
        top_row = np.concatenate([msx_scene(y)[y - 200 - MSX_OFF:y + 40 - MSX_OFF, 487 - 72 - MSX_OFF:487 + 40 - MSX_OFF]
                                  for y in (511, 571, 631, 715)], 1)
    sheet = np.full((top_row.shape[0] + 24, max(top_row.shape[1], ph.shape[1]), 3), 255, np.int32)
    sheet[:top_row.shape[0], :top_row.shape[1]] = top_row
    sheet[top_row.shape[0] + 8:top_row.shape[0] + 24, :ph.shape[1]] = ph
    Image.fromarray(sheet.astype(np.uint8)).resize((sheet.shape[1] * 3, sheet.shape[0] * 3), Image.NEAREST).save(
        out / "magnet.png")
    print(f"preview {out / 'magnet.png'}: {len(panels) // 2} MAME pictures beside the model")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
