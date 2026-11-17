#!/usr/bin/env python3
"""The flying drum (SO-05, F5's b4h): the arcade's broken drum $E/$F as a VDP picture in map 2's colours.

The arcade (V, REA): solid_draw ($19FAE) draws a solid from its record in the table at $1B16A (a long a
type): the cell-height bits (D3, one bit a piece: MXC06's bit 11, two cells high), the palette word (D4:
palette 4), then per piece its cell, dy and dx (bytes added to camy + 255 - y and camx + 255 - x: MXC06
draws a piece at 240 - those). Types $E and $F share the record at $1B27A: D3 9, pieces $AA8 (dy -8, dx 0,
two high), $AAA (-24, 0), $AAB (8, -16), $AAC (-24, -16, two high). On the screen: the left column $AA8,
$AA9, $AAA and the right one $AAB, $AAC, $AAD, 16 px each, from x - 15 and y - 23 (the arcade's world, the
standing drum $C's box too: $4AC-$4B1). $F sets each piece's flip bit (A000h against 8000h) at the same dx:
each 16-px column mirrored in its place, not the whole picture.

The colours: b4f's approved preview (build/m2/f5/b4f/lab/drumprev.py, the user: "o tambor esta otimo"): pen
1 (the outline) entry 1, pen 3 (470100) the dark red entry 13 (its nearest by RGB, the olive 10, a hue
swap), every other pen map 2's entry 1-15 nearest by RGB. No entry 0: the job draws it LMMM TIMP.

Outputs in <out dir>:
- drum.bin (msx/drumvdp.asm through tools/mkrom.py's blob DF27): $E's rows, then $F's: DF_ROWS rows of 16
  bytes (32 px, 4 bpp, the left pixel in the high nibble), from the box's line DF_R0;
- drum.inc: DF_R0, DF_ROWS, and each facing's first column with pixels and width (DF_C0E, DF_PWE, DF_C0F,
  DF_PWF);
- drum.npz: each facing's 48 x 32 picture as map 2's entries (0: none), for the checks;
- drum.png: the arcade's $E and $F beside the MSX's, x4.
usage: msxdrum.py <set.zip> <frame_pal.bin> <frame_palx.bin> <pal2.pal> <out dir>
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
from robocop_frames import sprite_cells
from levelmap import palette

# (cell, x, y) in the 32 x 48 box, the record at $1B27A as MXC06 places it
PIECES = ((0xAA8, 0, 0), (0xAA9, 0, 16), (0xAAA, 0, 32), (0xAAB, 16, 0), (0xAAC, 16, 16), (0xAAD, 16, 32))


def main(argv):
    if len(argv) != 6:
        sys.exit(__doc__.rsplit("usage: ", 1)[1])
    cells = sprite_cells(Path(argv[1]))
    arc = np.asarray(palette(Path(argv[2]).read_bytes(), Path(argv[3]).read_bytes())).astype(int)
    pal4 = arc[256 + 64:256 + 80]
    raw = Path(argv[4]).read_bytes()
    msx = np.array([[(raw[2 * i] >> 4) & 7, raw[2 * i + 1] & 7, raw[2 * i] & 7] for i in range(16)]) * 255 // 7
    out = Path(argv[5])
    pens = np.zeros((48, 32), np.uint8)
    for c, x, y in PIECES:
        pens[y:y + 16, x:x + 16] = cells[c]
    flip = pens.copy()
    flip[:, 0:16] = pens[:, 15::-1]                 # each column mirrored in its place ($F: A000h)
    flip[:, 16:32] = pens[:, 31:15:-1]
    used = sorted(set(pens[pens > 0].tolist()))
    emap = {p: 1 if p == 1 else min(range(1, 16), key=lambda e: ((msx[e] - pal4[p]) ** 2).sum()) for p in used}
    emap[3] = 13                                    # (drumprev.py: 470100 to the dark red, not the olive)
    lut = np.zeros(16, np.uint8)
    for p, e in emap.items():
        lut[p] = e
    looks = [lut[pens], lut[flip]]
    rows = np.where(pens.any(axis=1))[0]
    r0, r1 = int(rows.min()), int(rows.max())
    blob = bytearray()
    inc = [f"; tools/msxdrum.py: the flying drum's picture (drum.bin: $E's {r1 - r0 + 1} rows, then $F's)",
           f"DF_R0:     equ {r0}               ; its first line with pixels in the arcade's 32 x 48 box",
           f"DF_ROWS:   equ {r1 - r0 + 1}"]
    for name, lk in zip("EF", looks):
        cols = np.where(lk.any(axis=0))[0]
        c0, c1 = int(cols.min()), int(cols.max())
        inc.append(f"DF_C0{name}:    equ {c0}               ; ${'E' if name == 'E' else 'F'}: its first column with pixels, its width")
        inc.append(f"DF_PW{name}:    equ {c1 - c0 + 1}")
        for r in range(r0, r1 + 1):
            line = lk[r]
            blob += bytes(int(line[2 * i]) << 4 | int(line[2 * i + 1]) for i in range(16))
        print(f"msxdrum: ${name}: columns {c0}-{c1}, rows {r0}-{r1}")
    (out / "drum.bin").write_bytes(bytes(blob))
    (out / "drum.inc").write_text("\n".join(inc) + "\n")
    np.savez(out / "drum.npz", e=looks[0], f=looks[1], r0=r0, rows=r1 - r0 + 1)
    print("msxdrum: pens", {p: ("%02x%02x%02x" % tuple(pal4[p]), e) for p, e in emap.items()})

    def rgb(p, pal):
        im = np.full(p.shape + (3,), 96, np.uint8)
        im[p > 0] = pal[p[p > 0]]
        return im
    gap = np.full((48, 4, 3), 255, np.uint8)
    pic = np.concatenate([rgb(pens, pal4), gap, rgb(looks[0], msx), gap, rgb(flip, pal4), gap,
                          rgb(looks[1], msx)], axis=1)
    Image.fromarray(pic).resize((pic.shape[1] * 4, 192), Image.NEAREST).save(out / "drum.png")
    print(f"msxdrum: {out / 'drum.bin'} {len(blob)} bytes, drum.inc, drum.npz, drum.png")


if __name__ == "__main__":
    main(sys.argv)
