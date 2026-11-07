#!/usr/bin/env python3
"""The port's colour grade: the game play a little brighter and with more contrast than the
arcade's colours fitted level for level (robocop2's grade, its tools/msxbright.py, which the user
chose there on 2026-10-22; here asked for after test2 on real hardware, 2026-11-07: "the
brightness and contrast are bad: dark, RoboCop practically dark grey").

Why: the arcade's own palette is dark (stage 1's street: mean CIELAB lightness 25; RoboCop's
pixels 37, his metal's highlights up to 91), and the 16-colour fit lost a little more (the stage
23, RoboCop 33, nothing over 74: his highlights 195 and 230 both became 555).

A grade maps each 3-bit component the VDP shows, never a colour index: tiles and sprites stay as
converted, only the 16 colours written to the palette change. The conversions (tools/msxlevel.py,
msxsprites.py) and their previews stay in the plain colours their matching works in; the grade
goes where the ROM's palette is made (tools/mkrom.py, pal.inc). A test build carries every grade
and keys 1-3 switch them during play (msx/game.asm, pal_grades), so they can be compared on a
real display.

As a tool: a preview of the grades on a dump of the MSX's display (tools/openmsx_game.tcl,
rg_dump_shown), next to an arcade frame. The dump's VRAM is rendered by tools/msxscreen.py under
each graded palette, exactly as the VDP would show it.

usage: msxgrade.py <dump prefix> <arcade frame .png> <out .png>   (the preview: numpy, Pillow)
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

CHROMA_CAP = 1.6   # a graded colour may gain at most this much chroma, else it keeps its own (2026-11-07:
                   # the grade turned the dark blue 012 into a vivid 013, chroma x1.88, and his gun's
                   # navy shading went blue, the user on test7; the stage's other entries gain 1.54 at most)

GRADES = [
    (0, 1, 2, 3, 4, 5, 6, 7),   # 1: plain, the fit's own colours (test2)
    (0, 1, 3, 4, 5, 6, 7, 7),   # 2: robocop2's grade: shadows kept, the tones above a level up
    (0, 1, 3, 5, 6, 7, 7, 7),   # 3: stronger: the middle tones two levels up
]
DEFAULT = 1                     # robocop2's


def chroma(r: int, g: int, b: int) -> float:
    """CIELAB chroma (D65) of a 3-bit MSX colour (plain Python: tools/mkrom.py has no numpy)."""
    def lin(v: int) -> float:
        c = v * 255 / 7 / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    rl, gl, bl = lin(r), lin(g), lin(b)
    x = (0.4124 * rl + 0.3576 * gl + 0.1805 * bl) / 0.95047
    y = 0.2126 * rl + 0.7152 * gl + 0.0722 * bl
    z = (0.0193 * rl + 0.1192 * gl + 0.9505 * bl) / 1.08883
    f = [v ** (1 / 3) if v > 0.008856 else 7.787 * v + 16 / 116 for v in (x, y, z)]
    return ((500 * (f[0] - f[1])) ** 2 + (200 * (f[1] - f[2])) ** 2) ** 0.5


def grade_pal(pal: bytes, g: int) -> bytes:
    """V9938 palette pairs (R << 4 | B, G) with every component through GRADES[g]; an entry whose
    chroma that would raise more than CHROMA_CAP times keeps its own colour."""
    t = GRADES[g]
    out = bytearray()
    for i in range(0, len(pal), 2):
        r, b, gr = pal[i] >> 4 & 7, pal[i] & 7, pal[i + 1] & 7
        nr, ng, nb = t[r], t[gr], t[b]
        if chroma(nr, ng, nb) > CHROMA_CAP * chroma(r, gr, b) + 1:
            nr, ng, nb = r, gr, b
        out += bytes((nr << 4 | nb, ng))
    return bytes(out)


def shown(prefix: str, pal: bytes):
    """The dump's display under a palette (an RGB array). The preview's imports stay here:
    tools/mkrom.py imports the grades with the plain python3."""
    import numpy as np
    from msxscreen import render
    vram = Path(prefix + ".vram").read_bytes()
    regs = [int(v) for v in Path(prefix + ".regs").read_text().split()]
    w, h, rows = render(vram, regs, list(pal))
    return np.frombuffer(b"".join(rows), np.uint8).reshape(h, w, 3)


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    import numpy as np
    from PIL import Image, ImageDraw
    plain = bytes(int(v) for v in Path(argv[1] + ".pal").read_text().split())
    arcade = np.asarray(Image.open(argv[2]).convert("RGB"))
    panels = [("arcade", arcade)] + [(f"MSX, key {g + 1}{' (default)' if g == DEFAULT else ''}",
                                      shown(argv[1], grade_pal(plain, g))) for g in range(len(GRADES))]
    pw = max(p.shape[1] for _, p in panels)
    ph = max(p.shape[0] for _, p in panels) + 12
    sheet = Image.new("RGB", (2 * pw, 2 * ph), (0, 0, 0))
    d = ImageDraw.Draw(sheet)
    for n, (name, img) in enumerate(panels):
        x, y = (n % 2) * pw, (n // 2) * ph
        sheet.paste(Image.fromarray(img), (x, y + 12))
        d.text((x + 2, y), name, fill=(255, 255, 0))
    sheet.save(argv[3])
    print(f"{len(panels)} panels -> {argv[3]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
