#!/usr/bin/env python3
"""The front end's data for the MSX (msx/far2.asm): the arcade's texts in its own font, and the title
screen.

Texts: the arcade's records (0024h, the text layer's address, then a word a character: the palette in
the high byte, the character in the low; FFFFh ends, FFFEh goes on below), found in the main CPU's
program (docs/ARCADE_ANALYSIS.md, "The front end"): PLAYER 1 / READY? at rows 14 and 16, GAME OVER
at row 15, PUSH START BUTTON! at row 21 (screen y = 8 row - 8). Palette 0's pens: 1 the green
(34, 195, 90), 3 its darker edge (0, 123, 34), 4 black (the shadow), 0 none (MAME's snapshots). On
the MSX: 15 (the stage's green, 151), 11 (its dark green) and 1 (black) in the play field; the title's
own entries there. GAME OVER, which the arcade shows only with two players, comes centred on black
after the shutter's closing (msx/far2.asm: the port's game over, without the arcade's continue).

A text record: x / 2, the line (0-211: the display's; the caller adds its page line), the width in
bytes (4 a character), then 8 rows of that many bytes, two pixels a byte. An opaque text (on black)
has black for pen 0; a transparent one 0 there (msx/far2.asm txt_draw merges it into the picture).
On black the texts are centred as the arcade's (its row 120 on our line 106, the shutter's centre).

Title: MAME's frame of the attract's title (build/mame/front: tools/mamestart.lua, MAMESTART_NOCOIN),
its rows 14-225 (the 212 lines; the picture uses 33-206), its 17 colours to 16 V9938 entries: each in
turn, most pixels first, takes the nearest 3-bit colour still free (CIELAB, the hue weighed); the
rarest (13 pixels of (221, 221, 221)) joins its nearest.

Writes <out>/front.inc (the texts, the title's palette) and <out>/title.bin (256 x 212, 27,136 bytes).

usage: msxfront.py <set .zip> <title snapshot .png> <out dir>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msxhud import char_ROM, char_pens  # noqa: E402

GREEN, DKGREEN, BLACK = 15, 11, 1       # the stage palette's entries (build/rom/pal.inc, GRADE0)
TITLE_TOP = 14                          # the title's first row (212 rows from it)
READY_DY = 106 - 120                    # the READY screen: the arcade's centre row on ours


def text_rows(rom: bytes, text: str, pens: dict[int, int]) -> list[list[int]]:
    """8 rows of len(text) * 8 pixels (MSX colour indices)."""
    rows = [[] for _ in range(8)]
    for ch in text:
        for y, row in enumerate(char_pens(rom, ord(ch))):
            rows[y] += [pens[p] for p in row]
    return rows


def record(name: str, x: int, y: int, rows: list[list[int]]) -> str:
    w = len(rows[0]) // 2
    data = []
    for r in rows:
        data += [(r[i] << 4) | r[i + 1] for i in range(0, len(r), 2)]
    out = [f"{name}:  ; x {x}, line {y}, {w} bytes x 8 rows", f"        db {x // 2},{y},{w}"]
    for i in range(0, len(data), 16):
        out.append("        db " + ",".join(str(b) for b in data[i:i + 16]))
    return "\n".join(out)


def lab(rgb: np.ndarray) -> np.ndarray:
    c = rgb / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ m.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def dist(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """CIELAB distance with the hue weighed double (no grey turning into a tint)."""
    d = a - b
    return np.sqrt(d[..., 0] ** 2 + 2 * (d[..., 1] ** 2 + d[..., 2] ** 2))


def title(png: Path) -> tuple[bytes, list[tuple[int, int, int]]]:
    img = np.asarray(Image.open(png).convert("RGB")).astype(int)[TITLE_TOP:TITLE_TOP + 212]
    cols, inv, counts = np.unique(img.reshape(-1, 3), axis=0, return_inverse=True, return_counts=True)
    inv = inv.reshape(-1)
    order = sorted(range(len(cols)), key=lambda i: -counts[i])
    levels = np.array([round(v * 255 / 7) for v in range(8)])
    cand = np.array([(r, g, b) for r in range(8) for g in range(8) for b in range(8)])
    cand_lab = lab(levels[cand].astype(float))
    pal: list[tuple[int, int, int]] = []
    entry = {}
    for i in order:
        src_lab = lab(cols[i].astype(float))
        if len(pal) == 16:                  # (the rarest: its nearest entry)
            used = lab(levels[np.array(pal)].astype(float))
            entry[i] = int(np.argmin(dist(used, src_lab)))
            continue
        d = dist(cand_lab, src_lab)
        for k in np.argsort(d):
            c = tuple(int(v) for v in cand[k])
            if c not in pal:
                break
        entry[i] = len(pal)
        pal.append(c)
    idx = np.array([entry[i] for i in inv]).reshape(212, 256)
    data = bytes(((idx[y, x] << 4) | idx[y, x + 1]) for y in range(212) for x in range(0, 256, 2))
    return data, pal


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print(__doc__, file=sys.stderr)
        return 2
    rom = char_ROM(argv[1])
    out = Path(argv[3])
    out.mkdir(parents=True, exist_ok=True)
    data, pal = title(Path(argv[2]))
    (out / "title.bin").write_bytes(data)
    # the title's entries for the green text: the nearest to the arcade's greens and black
    levels = [round(v * 255 / 7) for v in range(8)]
    pl = lab(np.array([[levels[c] for c in e] for e in pal], dtype=float))
    def near(rgb):
        return int(np.argmin(dist(pl, lab(np.array(rgb, dtype=float)))))
    t_green, t_dk, t_black = near((34, 195, 90)), near((0, 123, 34)), near((0, 0, 0))
    opaque = {0: BLACK, 1: GREEN, 3: DKGREEN, 4: BLACK}
    on_title = {0: 0, 1: t_green, 3: t_dk, 4: t_black}
    blocks = [
        "; generated by tools/msxfront.py: the arcade's texts in its font, the title's palette",
        f"TITLE_BLACK: equ {t_black}",
        record("tx_player1", 96, 104 + READY_DY, text_rows(rom, "PLAYER 1", opaque)),
        record("tx_ready", 104, 120 + READY_DY, text_rows(rom, "READY?", opaque)),
        record("tx_gameover", 96, 112 + READY_DY, text_rows(rom, "GAME OVER", opaque)),
        record("tx_push", 72, 200, text_rows(rom, "PUSH START BUTTON!", on_title)),
        "title_pal:  ; the title's 16 entries, V9938 pairs (R << 4 | B, G)",
        "        db " + ",".join(f"{(r << 4) | b},{g}" for r, g, b in pal),
    ]
    (out / "front.inc").write_text("\n".join(blocks) + "\n")
    print(f"{out}/front.inc, {out}/title.bin: {len(pal)} colours, title green {t_green}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
