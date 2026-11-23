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
its rows 24-235 (the 212 lines; the picture uses 33-206, on our lines 9-182; under it the port's
credit, the user's text), its 17 colours to 16 V9938 entries: each in
turn, most pixels first, takes the nearest 3-bit colour still free (CIELAB, the hue weighed); the
rarest (13 pixels of (221, 221, 221)) joins its nearest.

The intro story (after the start; MAME frame by frame, build/mame/introfx: the frames from power-on,
the coin at 200 and the start at 260): four pictures, each sliding in 8 pixels a frame (from above,
from the right, from the left, from below) to rows 56-151 (x 48: 160 or 112 wide), then its text
typed a character a frame (spaces too) behind a cursor (a white bar, rows 5-6 of its cell), held 15
frames, a frame of (230, 230, 230) over the whole screen, black; then "Riot on the downtown main
street!" typed the same way at rows 88 and 104, its cursor blinking till READY?. The story's font is
the text layer's: capitals at their ASCII codes, small letters from 90h (a) on; pens 1 and 3 white and
light grey, 4 black (shown on black). Here: the pictures from MAME's frames 306, 413, 521 and 621 (the
4 snapshots in <intro dir>), each with its own palette: entry 0 black, 15 (6, 6, 6) the text's white
and the flash, 1-14 the picture's (k-means in CIELAB, the hue weighed, then the nearest free 3-bit
colour); the slides in steps of 16 pixels every 2 VBLs (the arcade's speed; a step's copy needs more
than a VBL), each step drawn in the page not shown and shown at a VBL (R#2): the step's commands
(an HMMV of the strip the picture left, an HMMM of its part on screen from its copy in pages 2-3)
made here; our lines are the arcade's rows less 14 (the title's crop).

BEST PLAYERS (the attract's first screen): bp_pic.bin (the red RoboCop, our lines 26-197, 128 bytes
a line, its 7 shades in entries 1-7) and bp_data.bin with bp_data.inc (BPD_*: the cycle, the
palettes, the glyphs, the texts; read with the blob's bank at 8000h).

Writes <out>/flow.inc (READY?'s and GAME OVER's records: msx/far2.asm), <out>/front.inc (the
front's texts, the title's palette, the story's commands, glyphs and texts: msx/far3.asm),
<out>/demo.inc (an empty demo script: no attract demo since test63; msx/far2.asm), <out>/title.bin (256 x 212, 27,136 bytes) and <out>/story.bin (the four pictures as
VRAM's lines 512-703 and 768-959, 128 bytes a line: 49,152 bytes).

usage: msxfront.py <set .zip> <title snapshot .png> <intro snapshots dir> <best players .png>
                   <maincpu.bin> <out dir>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msxhud import char_ROM, char_pens  # noqa: E402

GREEN, DKGREEN, BLACK = 15, 11, 1       # the stage palette's entries (build/rom/pal.inc, GRADE0)
TITLE_TOP = 24                          # the title's first row (212 rows from it: the picture's rows
                                        # 33-206 on lines 9-182, the port's credit under)
PORT_CREDIT = ["MSX PORT OF THE ARCADE BY", "RODRIGO G.M. GARCIA"]   # (the user's, 2026-11-11: lines
                                        # 186 and 194, centred, in the logo's light grey)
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


# The story: (snapshot, x0, width, the slide's first position (arcade x, y), its lines (col, row, text))
STORY = [
    (0, 48, 160, (48, -88), [(6, 152, " In the year 1990,"), (6, 160, "old Detroit has been"),
                             (6, 168, "overtaken by crime.")]),
    (1, 48, 112, (248, 56), [(6, 152, " Cop killers are"), (6, 160, "running loose."),
                             (6, 168, "Officer Murphy was"), (6, 176, "a victim.")]),
    (2, 48, 112, (-104, 56), [(6, 152, " Murphy is now"), (6, 160, "into part man/"),
                              (6, 168, "part machine,"), (6, 176, "   ROBOCOP.")]),
    (3, 48, 160, (48, 232), [(6, 152, "      ROBOCOP"), (6, 160, "The ultimate crime"), (6, 168, "stopper!"),
                             (6, 176, "Restore law and"), (6, 184, "order,if you can!")]),
]
RIOT = [(6, 88, "Riot on the downtown"), (6, 104, "main street!")]
# The attract's PRIME DIRECTIVES (its frames 706-1038, build/mame/attractfx): typed in palette 0 (green,
# its dark edge, the shadow black) at column 4, a character every 3.5 frames, the cursor green
DIRECTIVES = [(4, 56, "PRIME DIRECTIVES"), (4, 120, "1:SERVE THE PUBLIC TRUST"),
              (4, 136, "2:PROTECT THE INNOCENT"), (4, 152, "3:UPHOLD THE LAW")]
# After the title (its frames 2006-2194): a computer's start typed in the same green, a character a frame
# at column 2, the cursor blinking after it
COMMAND = [(2, 160 + 8 * k, t) for k, t in enumerate(["COMMAND.COM", "LOAD BIOS", "RAM CHECK", "PARAMETERS",
                                                    "MEMORY SET", "SYSTEM STATUS", "OK"])]
# The sounds within those texts (MAME from power-on, build/mame/attractsnd): the voice $41 as the
# directives' "1" is typed (frame 774), $2F as each text ends (990, 2071): (text, line, character) or
# (text, "end")
TYPE_SOUNDS = {("pd_text", 1, 0): 0x41, ("pd_text", "end"): 0x2F, ("cm_text", "end"): 0x2F}
DY = -14                                  # our line from the arcade's row
EDY = -8                                  # (F13c) the name entry's: TIME at the arcade's line 8 on our 0
PIC_Y = [512, 608, 768, 864]             # each picture's copy (VRAM lines: pages 2 and 3)


def story_font(rom: bytes, ch: str) -> list[list[int]]:
    code = 0x90 + ord(ch) - 97 if "a" <= ch <= "z" else ord(ch)
    return [[15 if p in (1, 3) else 0 for p in row] for row in char_pens(rom, code)]


def kmeans_pal(pix: np.ndarray, k: int) -> list[tuple[int, int, int]]:
    """k 3-bit colours for the picture's pixels (RGB), none black or (6, 6, 6)."""
    cols, counts = np.unique(pix.reshape(-1, 3), axis=0, return_counts=True)
    L = lab(cols.astype(float))
    w = counts.astype(float)
    chosen = [int(np.argmax(counts))]            # (the commonest, then each the farthest from those
    dmin = dist(L, L[chosen[0]])                 # chosen, weighed by its pixels' square root: a rare
    for _ in range(k - 1):                       # bright colour, the gun's flash, keeps an entry)
        i = int(np.argmax(dmin * np.sqrt(w)))
        chosen.append(i)
        dmin = np.minimum(dmin, dist(L, L[i]))
    cent = L[chosen].copy()
    for _ in range(30):
        d = np.stack([dist(L, c) for c in cent], 1)
        a = d.argmin(1)
        for j in range(k):
            m = a == j
            if m.any():
                cent[j] = (L[m] * w[m, None]).sum(0) / w[m].sum()
    levels = np.array([round(v * 255 / 7) for v in range(8)])
    cand = np.array([(r, g, b) for r in range(8) for g in range(8) for b in range(8)])
    cand_lab = lab(levels[cand].astype(float))
    used = {(0, 0, 0), (6, 6, 6)}
    out = []
    for c in cent:
        for i in np.argsort(dist(cand_lab, c)):
            t = tuple(int(v) for v in cand[i])
            if t not in used:
                used.add(t)
                out.append(t)
                break
    return out


def hmmv(dx: int, dy: int, w: int, h: int) -> bytes:
    return bytes([0, 0, 0, 0, dx & 255, dx >> 8, dy & 255, dy >> 8, w & 255, w >> 8, h & 255, h >> 8, 0, 0, 0xC0])


def hmmm(sx: int, sy: int, dx: int, dy: int, w: int, h: int) -> bytes:
    return bytes([sx & 255, sx >> 8, sy & 255, sy >> 8, dx & 255, dx >> 8, dy & 255, dy >> 8,
                  w & 255, w >> 8, h & 255, h >> 8, 0, 0, 0xD0])


def clip(x: int, y: int, w: int, h: int) -> tuple[int, int, int, int, int, int] | None:
    """The part of a w x h rectangle at (x, y) on the 256 x 212 screen: (x, y, w, h, its x, its y in it)."""
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, 256), min(y + h, 212)
    if x1 <= x0 or y1 <= y0:
        return None
    return x0, y0, x1 - x0, y1 - y0, x0 - x, y0 - y


def slide_steps(k: int, w: int, start: tuple[int, int]) -> list[bytes]:
    """The steps' commands: per step a count byte (0-2), then its 15-byte blocks."""
    x, y = start[0], start[1] + DY
    tx, ty = 48, 56 + DY
    pos = []
    while True:
        pos.append((x, y))
        if (x, y) == (tx, ty):
            break
        dx, dy = tx - x, ty - y
        x += max(-16, min(16, dx))
        y += max(-16, min(16, dy))
    steps = []
    for i, (x, y) in enumerate(pos):
        cmds = []
        page = (i & 1) * 256                       # (the page being drawn: 0 first)
        if i >= 2:                                  # its picture of two steps before, where this one is not
            ox, oy = pos[i - 2]
            old = clip(ox, oy, w, 96)
            if old:
                cx, cy, cw, ch = old[:4]
                if x == ox:                         # (a vertical move: the rows left)
                    if y > oy:
                        ch = min(ch, max(0, y - cy))
                    else:
                        top = max(cy, y + 96)
                        ch, cy = max(0, cy + ch - top), top
                else:
                    if x < ox:
                        left = max(cx, x + w)
                        cw, cx = max(0, cx + cw - left), left
                    else:
                        cw = min(cw, max(0, x - cx))
                if cw > 0 and ch > 0:
                    cmds.append(hmmv(cx, cy + page, cw, ch))
        part = clip(x, y, w, 96)
        if part:
            px, py, pw, ph, ox_, oy_ = part
            cmds.append(hmmm(ox_, PIC_Y[k] + oy_, px, py + page, pw, ph))
        steps.append(bytes([len(cmds)]) + b"".join(cmds))
    return steps


def story(rom: bytes, snaps: Path) -> tuple[bytes, list[str]]:
    shots = sorted(snaps.glob("*.png"))
    blob = b""
    pals = []
    for k, x0, w, start, _ in STORY:
        img = np.asarray(Image.open(shots[k]).convert("RGB")).astype(int)[56:152, x0:x0 + w]
        pal = [(0, 0, 0)] + kmeans_pal(img, 14) + [(6, 6, 6)]
        levels = np.array([round(v * 255 / 7) for v in range(8)])
        pl = lab(levels[np.array(pal)].astype(float))
        L = lab(img.reshape(-1, 3).astype(float))
        idx = np.stack([dist(L, c) for c in pl], 1).argmin(1).reshape(96, w)
        rows = [bytes(((idx[y, x] << 4) | idx[y, x + 1]) for x in range(0, w, 2)).ljust(128, b"\0")
                for y in range(96)]
        blob += b"".join(rows)              # (VRAM's lines: pages 2 and 3 from line 512 and 768, 3 banks each)
        pals.append(pal)
    chars = sorted({c for *_, lines in STORY for _, _, t in lines for c in t} | {c for _, _, t in RIOT for c in t})
    chars.remove(" ")
    glyph_of = {c: i + 2 for i, c in enumerate(chars)}     # 0 a space, 1 the cursor
    cells = [[[0] * 8 for _ in range(8)], [[15 if y in (5, 6) and x < 7 else 0 for x in range(8)] for y in range(8)]]
    cells += [story_font(rom, c) for c in chars]
    lines = ["; the intro story (tools/msxfront.py)", f"ST_GLYPHS: equ {len(cells)}", "st_glyph:"]
    for cell in cells:
        lines.append("        db " + ",".join(str((r[i] << 4) | r[i + 1]) for r in cell for i in range(0, 8, 2)))
    lines.append("st_pal:  ; a palette a scene (V9938 pairs)")
    for pal in pals:
        lines.append("        db " + ",".join(f"{(r << 4) | b},{g}" for r, g, b in pal))

    def text(name: str, tl) -> None:
        out = []
        for col, row, t in tl:
            out += [0xFE, row + DY, col]
            out += [0 if c == " " else glyph_of[c] for c in t]
        out.append(0xFF)
        lines.append(f"{name}:")
        for i in range(0, len(out), 16):
            lines.append("        db " + ",".join(str(b) for b in out[i:i + 16]))
    for n, (k, x0, w, start, tl) in enumerate(STORY):
        text(f"st_text{n}", tl)
        steps = slide_steps(k, w, start)
        lines.append(f"st_steps{n}:  ; {len(steps)} steps")
        for st in steps:
            for i in range(0, len(st), 16):
                lines.append("        db " + ",".join(str(b) for b in st[i:i + 16]))
        lines.append("        db 0FFh")
    text("st_riot", RIOT)
    pchars = sorted({c for _, _, t in DIRECTIVES + COMMAND for c in t} - {" "})
    pglyph = {c: i + 2 for i, c in enumerate(pchars)}
    pcells = [[[0] * 8 for _ in range(8)], [[15 if y in (5, 6) and x < 7 else 0 for x in range(8)] for y in range(8)]]
    pcells += [[[{1: 15, 3: 14}.get(v, 0) for v in row] for row in char_pens(rom, ord(c))] for c in pchars]
    lines.append("pd_glyph:  ; PRIME DIRECTIVES' glyphs: blank, the cursor, its letters (15 green, 14 its edge)")
    for cell in pcells:
        lines.append("        db " + ",".join(str((r[i] << 4) | r[i + 1]) for r in cell for i in range(0, 8, 2)))
    for name, tl in (("pd_text", DIRECTIVES), ("cm_text", COMMAND)):
        out = []
        for k, (col, row, t) in enumerate(tl):
            out += [0xFE, row + DY, col]
            for i, c in enumerate(t):
                out.append(0 if c == " " else pglyph[c])
                if (name, k, i) in TYPE_SOUNDS:
                    out += [0xFD, TYPE_SOUNDS[(name, k, i)]]
        if (name, "end") in TYPE_SOUNDS:      # (when the effect playing ends: 0FCh)
            out += [0xFC, TYPE_SOUNDS[(name, "end")]]
        out.append(0xFF)
        lines.append(f"{name}:")
        for i in range(0, len(out), 16):
            lines.append("        db " + ",".join(str(b) for b in out[i:i + 16]))
    lines.append("pd_pal:  ; black, 14 (0, 123, 34), 15 (34, 195, 90): palette 0's greens")
    lines.append("        db " + ",".join(["0,0"] * 14 + ["1,3", "18,5"]))
    lines.append("st_scenes:  ; the steps, the text")
    for n in range(4):
        lines.append(f"        dw st_steps{n}, st_text{n}")
    lines.append("st_pic:  ; each picture's copy: its first VRAM line, its width in bytes")
    for k, x0, w, start, _ in STORY:
        lines.append(f"        dw {PIC_Y[k]}")
        lines.append(f"        db {w // 2}")
    return blob, lines


# The attract's BEST PLAYERS (its frames 0-672 from power-on, build/mame/attractfx): the red RoboCop
# behind the table, its 7 shades cycled (each shade the level of the brightest one 7 - k steps
# behind, the levels 0, 1, 17, 34, 56, 71, 90, 104 of red: a cycle of 46 frames, measured); BEST
# PLAYERS typed in red (palette 2's pens: 230/17/56, its edge 195/1/17) a letter every 3 frames, the
# header in yellow, then the table: the ranks and scores green, the names white, a column a frame; the
# cursor a green bar. The picture from MAME's frame 44 (the cycle's peak), its shade by its red.
BP_LEVELS = [0, 1, 17, 34, 56, 71, 90, 104]
BP_WAVE = [0, 0, 1, 1, 2, 3, 3, 4, 5, 5, 6, 7, 7, 7, 6, 6, 5, 4, 4, 3, 2, 2, 1]   # a step every 2 frames
BP_TABLE = [("1", "MURPHY", "50000", "04"), ("2", "LEWIS", "48000", "04"), ("3", "ED-209", "47000", "03"),
            ("4", "SCI-VAX.", "46000", "03"), ("5", "SWORDMST", "43000", "03"), ("6", "GANGAN.H", "35000", "03"),
            ("7", "STADIUM", "32000", "02"), ("8", "HERO", "31000", "02"), ("9", "O.C.P.", "30000", "01"),
            ("10", "POLICE", "20000", "01")]
BP_TOP, BP_BOTTOM = 26, 198             # the picture's lines on our screen (the arcade's rows 40-211)


def to3(v: int) -> int:
    return max(0, min(7, round(v * 7 / 255)))


def bestplayers(rom: bytes, png: Path, prog: bytes) -> tuple[bytes, bytes, list[str]]:
    img = np.asarray(Image.open(png).convert("RGB")).astype(int)
    shade = {v: 7 - i for i, v in enumerate(reversed(BP_LEVELS[1:]))}    # 104 -> 7 ... 1 -> 1
    pic = bytearray()
    for y in range(BP_TOP, BP_BOTTOM):
        row = img[y - DY]
        idx = [shade.get(int(r), 0) if (g == 0 and b == 0 and y - DY > 30) else 0 for r, g, b in row]
        pic += bytes((idx[x] << 4) | idx[x + 1] for x in range(0, 256, 2))
    # the colours: 1-7 the shades, 8-15 the texts' (red, its edge, yellow, its edge, green, its edge,
    # white, its edge)
    texts = {8: (230, 17, 56), 9: (195, 1, 17), 10: (230, 230, 0), 11: (176, 176, 0), 12: (34, 195, 90),
             13: (0, 123, 34), 14: (230, 230, 230), 15: (176, 176, 176)}
    pal_text = b"".join(bytes([(to3(r) << 4) | to3(b), to3(g)]) for r, g, b in texts.values())
    pals = b""
    for step in range(8):                   # entries 1-7 at each step of the cycle
        for k in range(1, 8):
            lv = step - (7 - k)
            pals += bytes([to3(BP_LEVELS[lv]) << 4 if lv >= 0 else 0, 0])
    full = bytes(2) + bytes(14) + pal_text
    wave = bytes(BP_WAVE[f // 2] for f in range(2 * len(BP_WAVE)))
    pens = {"red": {1: 8, 3: 9}, "yellow": {1: 10, 3: 11}, "green": {1: 12, 3: 13}, "white": {1: 14, 3: 15}}
    glyphs = [[[0] * 8 for _ in range(8)], [[12 if y in (5, 6) and x < 7 else 0 for x in range(8)] for y in range(8)]]
    index = {}

    def g(ch: str, colour: str) -> int:
        if ch == " ":
            return 0
        key = (ch, colour)
        if key not in index:
            index[key] = len(glyphs)
            glyphs.append([[pens[colour].get(p, 0) for p in row] for row in char_pens(rom, ord(ch))])
        return index[key]

    def g8(ch: str, colour: str) -> int:
        key = (ch, colour)
        if key not in index:
            index[key] = len(glyphs)
            glyphs.append([[pens[colour].get(p, 0) for p in row] for row in char_pens(rom, ord(ch))])
        return index[key]

    def text(parts) -> bytes:
        out = bytearray()
        for row, col, segs in parts:
            out += bytes([0xFE, row, col])
            for t, colour in segs:
                out += bytes(g(c, colour) for c in t)
        return bytes(out + b"\xff")
    title = text([(16 + DY, 10, [("BEST PLAYERS", "red")])])
    head = text([(40 + DY, 6, [("NAME     SCORE  RD  TIME", "yellow")])])
    # (F13b) the table is live (msx/far15.asm types its rows from RAM): the defaults' rows only fix the glyphs' order
    text([(56 + 16 * k + DY, 3 - len(rank), [(rank + " ", "green"), (name.ljust(12), "white"),
                                             (f"{score} {rd} 00:00", "green")])
          for k, (rank, name, score, rd) in enumerate(BP_TABLE)])
    # The name entry's screen ($1DCC4 and $1DEBA; build/dossier/F9F13_bonus2_ending/entry, run 3's snaps 53-58): the
    # arcade's text layer 8 pixels right of the attract's but the title. Its rows span the arcade's lines 8-206 (TIME n
    # green at line 8, above the attract's window DY), so the entry shows them at EDY, 6 lines lower than the attract:
    # TIME on our line 0 and every other row at the arcade's distance from it (F13c; msx/far15.asm BT_EDY). Every row
    # green (its palette 0), the edited row in pens 6 and 7, cycled by $1E0EE through green, blue, white and yellow
    # (palettes 0, 4, 5, 6) every 4 frames. Its edges as the snaps show them: 208 for white and yellow, (0, 71, 221)
    # for blue.
    etitle = text([(16 + EDY, 10, [("BEST PLAYERS", "red")])])
    ehead = text([(40 + EDY, 7, [("NAME     SCORE  RD  TIME", "yellow")])])
    etime = text([(8 + EDY, 24, [("TIME", "green")])])
    pens["edit"] = {1: 6, 3: 7}
    sets = {"white": "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-", "green": "0123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZ.-",
            "edit": "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-:\x8b\x8c\x8d"}
    maps = b""
    for colour, chars in sets.items():           # a glyph by character, 20h-5Fh ($8B-$8D at 5Bh-5Dh: the entry's
        m = bytearray(64)                          # space, rub out and end), 0: none
        for c in chars:
            m[(ord(c) if ord(c) < 0x80 else ord(c) - 0x30) - 0x20] = g(c, colour) if ord(c) < 0x80 else g8(c, colour)
        maps += bytes(m)
    ecyc = [(34, 195, 90, 0, 123, 34), (0, 0, 230, 0, 71, 221), (230, 230, 230, 208, 208, 208),
            (230, 230, 0, 208, 208, 0)]
    ecycle = b"".join(bytes([(to3(r) << 4) | to3(b), to3(g_), (to3(r2) << 4) | to3(b2), to3(g2)])
                      for r, g_, b, r2, g2, b2 in ecyc)
    epal = bytearray(full)
    epal[11 * 2:11 * 2 + 2] = bytes([(to3(208) << 4) | 0, to3(208)])     # the header's edge (the snaps: 208)
    epal[6 * 2:8 * 2] = ecycle[:4]
    defaults = prog[0xF0A:0xF0A + 160]          # the table at power-on ($EF2-$F04 copies it to $FF8ED8)
    for k, (rank, name, score, rd) in enumerate(BP_TABLE):
        rec = defaults[16 * k:16 * k + 16]
        assert rec[:8].decode().rstrip() == name and f"{int(rec[8:12].hex()):d}" == score, (k, rec)
        assert rec[12:14].hex()[-2:] == rd and rec[14:16] == bytes(2), (k, rec)
    gl = b"".join(bytes((r[i] << 4) | r[i + 1] for r in cell for i in range(0, 8, 2)) for cell in glyphs)
    parts = [("BPD_WAVE", wave), ("BPD_PALS", pals), ("BPD_PAL", full), ("BPD_TITLE", title),
             ("BPD_HEAD", head), ("BPD_ETITLE", etitle), ("BPD_EHEAD", ehead), ("BPD_ETIME", etime), ("BPD_MAPS", maps), ("BPD_EPAL", bytes(epal)),
             ("BPD_ECYC", ecycle), ("BPD_DEF", defaults), ("BPD_GLYPH", gl)]
    data, eq, at = b"", [], 0
    for name, d in parts:
        eq.append(f"{name}: equ 08000h+{at}")
        data += d
        at += len(d)
    assert len(data) <= 8192 and len(glyphs) <= 256, (len(data), len(glyphs))
    eq += [f"BPD_CYCLE: equ {len(wave)}", f"BP_TOP: equ {BP_TOP}", f"BP_LINES: equ {BP_BOTTOM - BP_TOP}",
           "BPD_GW: equ BPD_MAPS", "BPD_GG: equ BPD_MAPS+64", "BPD_GE: equ BPD_MAPS+128"]
    return bytes(pic), data, eq


# The texts between the rounds (b6g; docs/ARCADE_ANALYSIS.md, "The texts between the rounds"): stage_text
# ($1A7E4, after a clear: its records by map at $1B7D8) and intro_text ($1A6E8, before the next round's
# PLAYER 1 READY?: by map at $1B462), read from the program. A stage_text record: a line count, then by line
# its text-layer offset (row = offset / 64, column = its rest / 2; screen y = 8 row - 8), a type (2: a
# character a cell, palette 5, the code in each word's high byte; 1: BONUS's tall digits, palette 3, each word
# a tile over the tile + 1 below it; 0, 2 x 2 cells, used by no record here) and its words to FFFFh. An
# intro_text record: the line count, then by line the offset and its words (type 2's) to FFFFh. Palette 5's
# pens (MAME, build/m2/f5/b6g/mame/clear1 frames 5585 and 10487): 1 (230, 230, 230), 3 (208, 208, 208), 4
# black, 0 none; palette 3's: 6 (230, 17, 56), 4 (1, 1, 1). On the MSX, opaque on black (entry 1, the
# shutter's black): pens 1 and 3 the white entry RT_W ((230, 230, 230) and (208, 208, 208) both 6, 6, 6),
# pen 6 the red entry RT_R, the others black. Maps 1-6's clear texts and maps 2-7's intros (round 1's is the
# front's riot text), and the bonus round's (F6): its intro (intro_text's entry 0) and stage_text's ratings 7-9.
RT_STAGE_AT, RT_INTRO_AT = 0x1B7D8, 0x1B462
RT_W, RT_R = 14, 13                     # their entries: 8-15, which the VBL writes every frame from pal_base
RT_CURSOR = 0x8B                        # the cursor's tile (palette 5): pen 1 on rows 5-6, 7 pixels wide


def rounds(rom: bytes, prog: bytes) -> tuple[bytes, list[str]]:
    """The blob RTX (msx/rtext.asm, at 8000h): 8 words by map, its clear text (0: none), 8 its intro; the
    glyphs (32 bytes: 8 rows of 4); the texts: a line count, then by line its display line, column, mode (0 a
    cell a character, 1 BONUS's digits: the glyph over the next one), count and glyphs."""
    def w(a: int) -> int:
        return (prog[a] << 8) | prog[a + 1]

    def l(a: int) -> int:
        return (w(a) << 16) | w(a + 2)

    def lines_of(at: int, typed: bool) -> list[tuple[int, int, int, list[int]]]:
        n, out = w(at), []
        at += 2
        for _ in range(n):
            off = w(at)
            kind = w(at + 2) & 0xFF if typed else 2
            at += 4 if typed else 2
            codes = []
            while w(at) != 0xFFFF:
                codes.append(w(at) if kind == 1 else w(at) >> 8)
                at += 2
            at += 2
            if kind not in (1, 2):
                raise SystemExit(f"rounds: a 2 x 2 text at {at:#x}, which no record of maps 1-7 uses")
            out.append(((off // 64) * 8 - 8 + READY_DY, (off % 64) // 2, kind, codes))
        return out
    stage = {m: lines_of(l(RT_STAGE_AT + 4 * m), True) for m in range(1, 10)}    # (7-9: the bonus's ratings)
    intro = {m: lines_of(l(RT_INTRO_AT + 4 * m), False) for m in [0] + list(range(2, 8))}   # (0: the bonus's)
    white = {1: RT_W, 3: RT_W}
    cells = [[[BLACK] * 8 for _ in range(8)],
             [[white.get(p, BLACK) for p in row] for row in char_pens(rom, RT_CURSOR)]]
    glyph: dict[tuple[int, int], int] = {(5, 0x20): 0}

    def g(pal: int, code: int) -> int:
        if (pal, code) not in glyph:
            glyph[(pal, code)] = len(cells)
            pens = {5: white, 3: {6: RT_R}}[pal]
            cells.append([[pens.get(p, BLACK) for p in row] for row in char_pens(rom, code)])
        return glyph[(pal, code)]
    texts = {}
    for key, tl in [(("S", m), stage[m]) for m in stage] + [(("I", m), intro[m]) for m in intro]:
        out = [len(tl)]
        for y, col, kind, codes in tl:
            if kind == 1:                       # (the tile over the tile + 1: two glyphs in a row)
                gl = []
                for c in codes:
                    top = g(3, c)
                    if g(3, c + 1) != top + 1:
                        raise SystemExit("rounds: a tall digit's halves apart")
                    gl.append(top)
            else:
                gl = [g(5, c) for c in codes]
            if not (0 <= y and y + 16 <= 200) or col + len(codes) + 2 > 32:   # (its two cursor cells)
                raise SystemExit(f"rounds: a line out of the play field ({y}, {col})")
            out += [y, col, kind == 1, len(gl)] + gl
        texts[key] = bytes(out)
    head = 40                                   # (16 words by map, then RTX_BONUS's 4: F6)
    gl_at = head
    body = b"".join(bytes((r[i] << 4) | r[i + 1] for r in cell for i in range(0, 8, 2)) for cell in cells)
    at = gl_at + len(body)
    table = [0] * 20
    data = b""
    for (kind, m), t in texts.items():
        slot = {("I", 0): 16, ("S", 7): 17, ("S", 8): 18, ("S", 9): 19}.get((kind, m), (8 if kind == "I" else 0) + m)
        table[slot] = 0x8000 + at + len(data)
        data += t
    blob = b"".join(bytes([v & 0xFF, v >> 8]) for v in table) + body + data
    if len(blob) > 8192:
        raise SystemExit("rounds: the blob passes a bank")
    levels = [round(v * 255 / 7) for v in range(8)]
    cand = np.array([(r, gg, b) for r in range(8) for gg in range(8) for b in range(8)])
    red = cand[int(np.argmin(dist(lab(np.array([[levels[c] for c in e] for e in cand], dtype=float)),
                                  lab(np.array((230, 17, 56), dtype=float)))))]
    eq = ["; generated by tools/msxfront.py: the texts between the rounds (blob RTX at 8000h: msx/rtext.asm)",
          "RTX_STAGE: equ 08000h        ; words by map: its clear text (0: none)",
          "RTX_INTRO: equ 08010h        ; words by map: its intro",
          "RTX_BONUS: equ 08020h        ; (F6, msx/far9.asm) the bonus round's intro, then its ratings 7, 8, 9",
          f"RTX_GLYPH: equ 08000h+{gl_at}    ; {len(cells)} glyphs of 32 bytes: 0 blank, 1 the cursor",
          f"RT_W: equ {RT_W}             ; the white's entry, (6, 6, 6)",
          f"RT_R: equ {RT_R}             ; BONUS's digits' red, ({red[0]}, {red[1]}, {red[2]}) for (230, 17, 56)",
          "RT_WRB: equ 066h", "RT_WG: equ 6",
          f"RT_RRB: equ 0{(int(red[0]) << 4) | int(red[2]):02X}h", f"RT_RG: equ {int(red[1])}"]
    return blob, eq


# The attract's demo (msx/far2.asm x_demo_in): the arcade's own recorded inputs. The stage's set-up
# ($38A2, in the demo) points $FFB4B4 at the stream at $372B8: longs of an input word (the held inputs
# in the high byte, the new presses in the low: bits up 1, down 2, left 4, right 8, attack 10h, jump
# 20h, the port's joy) and its count of ticks; read_inputs_demo ($196C) takes the next long when the
# count runs out and puts the word into $FF8DD0. The demo ends after $400 = 1,024 ticks ($3A46 sets
# $FFB538, the play loop counts it down at $36BE, then sound $01 and the attract again at $1BC).
def demo_script(prog: bytes) -> str:
    """No demo since test63 (the user's choice): an empty script for msx/far2.asm's x_demo_in, which
    the front no longer starts (the arcade's own stream at $372B8 did not fit the port's enemies)."""
    return ("; generated by tools/msxfront.py: no attract demo since test63 (the user's choice)\n"
            "demo_script:\n        db 0\n")


def main(argv: list[str]) -> int:
    if len(argv) != 7:
        print(__doc__, file=sys.stderr)
        return 2
    rom = char_ROM(argv[1])
    prog = Path(argv[5]).read_bytes()
    out = Path(argv[6])
    out.mkdir(parents=True, exist_ok=True)
    bpic, bdata, beq = bestplayers(rom, Path(argv[4]), prog)
    (out / "bp_pic.bin").write_bytes(bpic)
    (out / "bp_data.bin").write_bytes(bdata)
    (out / "bp_data.inc").write_text("; generated by tools/msxfront.py: BEST PLAYERS' data (blob BPD at 8000h)\n"
                                     + "\n".join(beq) + "\n")
    sblob, slines = story(rom, Path(argv[3]))
    (out / "story.bin").write_bytes(sblob)
    data, pal = title(Path(argv[2]))
    (out / "title.bin").write_bytes(data)
    # the title's entries for the green text: the nearest to the arcade's greens and black
    levels = [round(v * 255 / 7) for v in range(8)]
    pl = lab(np.array([[levels[c] for c in e] for e in pal], dtype=float))
    def near(rgb):
        return int(np.argmin(dist(pl, lab(np.array(rgb, dtype=float)))))
    t_green, t_dk, t_black = near((34, 195, 90)), near((0, 123, 34)), near((0, 0, 0))
    t_grey, t_grey2 = near((176, 195, 195)), near((104, 123, 142))
    opaque = {0: BLACK, 1: GREEN, 3: DKGREEN, 4: BLACK}
    on_title = {0: 0, 1: t_green, 3: t_dk, 4: t_black}
    credit = {0: 0, 1: t_grey, 3: t_grey2, 4: t_black}
    (out / "demo.inc").write_text(demo_script(prog))
    (out / "flow.inc").write_text("\n".join([
        "; generated by tools/msxfront.py: the game's flow's texts (msx/far2.asm)",
        record("tx_player1", 96, 104 + READY_DY, text_rows(rom, "PLAYER 1", opaque)),
        record("tx_ready", 104, 120 + READY_DY, text_rows(rom, "READY?", opaque)),
        record("tx_gameover", 96, 112 + READY_DY, text_rows(rom, "GAME OVER", opaque)),
    ]) + "\n")
    blocks = [
        "; generated by tools/msxfront.py: the front's texts, the title's palette, the story (msx/far3.asm)",
        f"TITLE_BLACK: equ {t_black}",
        record("tx_port1", 128 - 4 * len(PORT_CREDIT[0]), 186, text_rows(rom, PORT_CREDIT[0], credit)),
        record("tx_port2", 128 - 4 * len(PORT_CREDIT[1]), 194, text_rows(rom, PORT_CREDIT[1], credit)),
        "title_pal:  ; the title's 16 entries, V9938 pairs (R << 4 | B, G)",
        "        db " + ",".join(f"{(r << 4) | b},{g}" for r, g, b in pal),
    ] + slines
    (out / "front.inc").write_text("\n".join(blocks) + "\n")
    rblob, req = rounds(rom, prog)
    (out / "rounds.bin").write_bytes(rblob)
    (out / "rounds.inc").write_text("\n".join(req) + "\n")
    print(f"{out}/front.inc, {out}/title.bin: {len(pal)} colours, title green {t_green}; story.bin {len(sblob)} bytes;"
          f" rounds.bin {len(rblob)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
