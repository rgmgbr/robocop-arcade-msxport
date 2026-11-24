#!/usr/bin/env python3
"""The HUD for the MSX: layout C, a 12-line strip under the play field (the user's choice,
2026-11-08), with ENEMY for the bosses.

The glyphs are the arcade's own text-layer characters (char ROM ep23/ep22: 8x8, four planes, MAME's
charlayout), printed as the arcade prints them (docs/ARCADE_ANALYSIS.md, "The HUD"):
- POWER: text 10 (chars $84-$87) and the bar, one pixel a point of energy: $64 a full cell, $64 + 8 - r
  a cell with r < 8 points, $8F an empty one (hud_power, $1FF2); palette 4, palette 2 under 8 points;
- ENEMY: text 17 in palette 2 and eight cells of $64, each the boss's energy / 8 (hud_enemy, $343A);
- TIME: chars $100-$102 and the time in M:SS (hud_time, $2292); palette 6, palette 2 under 0:30;
- the score: eight BCD digits, no leading zeros but the last two ($1FBE); the arcade's 1UP (chars $82,
  $80) before it gave its two cells to RoboCop's lives (one player only: the user's choice,
  2026-11-11): a helmet (hand-drawn, LIFE_ICON) and the lives beyond the one he plays (2 at the
  start, 0 on the last) in the score's green.
- his weapon: its icon and its shots left at the top right (":48", or "Full" for weapon 0).

On the MSX the strip is one row of 32 cells: the three lines above it stay black (the split's
register and colour writes, msx/game.asm), the glyphs take lines 3-10, line 11 is black. In a boss
fight ENEMY and its bar take the score's place (the arcade shows both, in two rows the strip has no
room for). The score shows 7 digits: the 8th (10 000 000 points, out of reach) gave its cell to the
weapon's count, which shows only while weapon 1 is his, between TIME and 1UP (the user's choice,
2026-11-09). A test build shows TEST and its number in the score's place while the score is 0.

Colours: SCREEN 5 entries 1-7 are RoboCop's, the same in every stage (black, light grey and grey
serve the HUD); the split writes the HUD's own 8-15 and the VBL puts the stage's back. The HUD's
colours are the arcade's as its game frames show them (build/mame/play snapshots: the bar's blues,
the score's green, TIME's yellow, POWER's white) or, for palette 2's reds, as make frame's dump
holds them; to 3 bits, then robocop2's grade (tools/msxgrade.py), like the play field.

Writes <out>/hud.bin (the cells, 32 bytes each: 4 bytes a line, two pixels a byte), hud.inc (cell
numbers, the layout and the colours as HUD_P0-15, equates only: tools/mkrom.py puts it into rom.inc)
and hud.png (the strip, normal, in a boss fight and with weapon 2, x4).

usage: msxhud.py <set .zip> <out dir> [energy]
"""
from __future__ import annotations

import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msxgrade import DEFAULT as GRADE_DEFAULT, grade_pal  # noqa: E402

# The HUD's own colours (entries 8-15), 3-bit (R, G, B) before the grade, from the arcade's 8-bit ones
HUD_RGB = {
    8: (1, 5, 2),   # green (34, 195, 90): the score, 1UP
    9: (6, 6, 0),   # yellow (230, 230, 0): TIME
    10: (6, 0, 2),  # red (230, 17, 56): ENEMY, TIME under 0:30, the bars under 8 points
    11: (0, 1, 5),  # the bar's blues: (1, 34, 176)
    12: (0, 2, 6),  # (0, 71, 221)
    13: (0, 3, 6),  # (0, 123, 230)
    14: (2, 6, 6),  # (90, 230, 208), its middle line
    15: (6, 2, 6),  # pink (230, 71, 208): the red bar's middle line
}
BLACK, WHITE, GREY = 1, 3, 6    # RoboCop's entries the HUD uses

# pen -> entry, by the arcade palette a glyph is printed in (pen 0 is the strip's black)
SCORE = {1: 8, 3: BLACK, 6: BLACK, 4: BLACK}       # (3 and 6: the strokes' corners)
TIME = {1: 9, 3: 9, 6: 9, 4: BLACK}
RED_TEXT = {1: 10, 3: 10, 6: 10, 4: BLACK}
POWER = {1: WHITE, 4: BLACK}
BAR = {2: 11, 3: 12, 6: 13, 7: 14, 5: GREY}
BAR_LOW = {2: 10, 3: 10, 6: 10, 7: 15, 5: GREY}

BAR_CHARS = [0x64, 0x65, 0x66, 0x67, 0x68, 0x69, 0x6A, 0x6B, 0x8F]  # full, 7..1 points, empty
CELLS = (
    [("BLANK", None, None)]
    + [(f"SC_{d}", 0x30 + d, SCORE) for d in range(10)]
    + [("LIFE", "life", None)]
    + [(f"TY_{d}", 0x30 + d, TIME) for d in range(10)] + [("TY_COL", 0x3A, TIME)]
    + [(f"TYL_{k}", 0x100 + k, TIME) for k in range(3)]
    + [(f"TR_{d}", 0x30 + d, RED_TEXT) for d in range(10)] + [("TR_COL", 0x3A, RED_TEXT)]
    + [(f"TRL_{k}", 0x100 + k, RED_TEXT) for k in range(3)]
    + [(f"POW_{k}", 0x84 + k, POWER) for k in range(4)]
    + [(f"EN_{c}", ord(c), RED_TEXT) for c in "ENMY"]
    + [(f"BB_{k}", c, BAR) for k, c in enumerate(BAR_CHARS)]
    + [(f"BR_{k}", c, BAR_LOW) for k, c in enumerate(BAR_CHARS)]
    + [("WP_ICON", "icon", None)]
    + [(f"TG_{c}", ord(c), TIME) for c in "TESAGCLR"]   # TEST (a test build), STAGE CLEAR
    + [("WP2_ICON", "icon2", None)]                     # (F5's b4c: weapon 2's, after the others: their numbers kept)
)
# RoboCop's lives (the port's: the arcade has one and continues): his helmet, hand-drawn, in RoboCop's own
# entries (the same in every stage, the HUD's too): white 3, its visor black, his jaw in his skin,
# entry 2. The shape is test66's, which the user approved; 2026-11-11 they asked only for the jaw's
# grey in skin: keep the rest as it is.
SKIN = 2
LIFE_ICON = ["..WWWW..",
             ".WWWWWW.",
             "WWWWWWWW",
             "W......W",
             "WWWWWWWW",
             ".WSSSSW.",
             "..WSSW..",
             "...WW..."]
# His weapon's icon (the arcade draws sprite cell $164 at the top right, by its shots left): an 8 x 8
# magazine in the HUD's green, its cartridges in black (hand-drawn; the sprite is 16 x 16)
WP_ICON = ["11111111",
           "10000001",
           "10111101",
           "10000001",
           "10111101",
           "10000001",
           "10111101",
           "11111111"]

# Weapon 2's icon (F5's b4c, W2-05): the arcade draws cell $163 at the top right while weapon 2 is his (MAME
# walk/r4, ticks 390-780: a red frame (230, 17, 56), a grey and black inside, a cartridge pointing right: a tan
# body (208, 176, 90) with a white highlight and a red tip). 8 x 8 by hand: the frame in the HUD's red (10, the
# arcade's own), the inside RoboCop's grey 222 and black, the highlight his white 555, the tan as the HUD's
# yellow 9 (the nearest colour that keeps its hue: 26 degrees and 13 of lightness away; the white is nearer
# but greyless, the tan 321 is 39 darker)
WP2_ICON = ["RRRRRRRR",
            "RGGGGGGR",
            "RYYYYRGR",
            "RWWWWRRR",
            "RYYYYRGR",
            "RKKKKKGR",
            "RGGGGGGR",
            "RRRRRRRR"]
WP2_COLS = {"R": 10, "G": GREY, "Y": 9, "W": WHITE, "K": BLACK}

STRIP = 12          # lines
GLYPH_Y = 3         # the glyphs' first line in the strip (the three above: the split's)
COLS = 32


def layout(energy: int) -> dict[str, int]:
    """Cell columns: POWER 0-3, its bar from 4 (energy / 8 cells), TIME and its digits, then the
    right part (13 cells to the edge): ENEMY and its 8 cells, or 1UP and the score's 7 digits."""
    n = (energy + 7) // 8
    lay = {"POW_X": 0, "BAR_X": 4, "BAR_N": n, "EN_X": 19, "EBAR_X": 24, "UP_X": 23, "SC_X": 25,
           "TAG_X": COLS - 6}
    time_x = min(4 + n + 1, 11)
    gap = 1 if time_x + 3 + 1 + 4 <= 18 else 0
    lay["TIME_X"], lay["TDIG_X"] = time_x, time_x + 3 + gap
    # the V9958 masks the play field's left 8 px (R#25 MSK) and the strip's too since test68 (the user:
    # the HUD stood 8 px left of the picture on the turbo R): msx/hud.asm hud_cell draws the cells left of
    # this blank gap a column right there, the gap's own cell not at all
    assert gap == 1, f"energy {energy}: no gap before the time's digits for the V9958's shift"
    lay["GAP_X"] = time_x + 3
    assert lay["BAR_X"] + n <= time_x and lay["TDIG_X"] + 4 <= lay["EN_X"], f"energy {energy}: no room"
    # his weapon's count while weapon 1 is his: the icon and two digits (the arcade's ":" left out),
    # between TIME and 1UP with a blank cell either side (the user's choice, 2026-11-09: test28 had it
    # against the time); a boss's ENEMY takes the place first
    lay["WP_X"] = lay["TDIG_X"] + 5
    lay["WP_N"] = 3
    assert lay["WP_X"] + lay["WP_N"] < lay["UP_X"], f"energy {energy}: no room for the weapon's count"
    return lay


def char_ROM(zip_path: str) -> bytes:
    with zipfile.ZipFile(zip_path) as z:
        return z.read("ep23") + z.read("ep22")


def char_pens(rom: bytes, n: int) -> list[list[int]]:
    q = len(rom) // 4
    rows = []
    for y in range(8):
        row = []
        for x in range(8):
            row.append(sum(((rom[k * q + n * 8 + y] >> (7 - x)) & 1) << (3 - k) for k in range(4)))
        rows.append(row)
    return rows


def cell(rom: bytes, char: int | str | None, pens: dict[int, int] | None) -> list[list[int]]:
    if char is None:
        return [[BLACK] * 8 for _ in range(8)]
    if char == "icon":
        return [[8 if c == "1" else BLACK for c in line] for line in WP_ICON]
    if char == "icon2":
        return [[WP2_COLS[c] for c in line] for line in WP2_ICON]
    if char == "life":
        return [[{"W": WHITE, "G": GREY, "S": SKIN}.get(c, BLACK) for c in line] for line in LIFE_ICON]
    out = []
    for row in char_pens(rom, char):
        line = []
        for p in row:
            if p == 0:
                line.append(BLACK)
            elif p in pens:
                line.append(pens[p])
            else:
                raise ValueError(f"char {char:#x}: pen {p} has no colour")
        out.append(line)
    return out


def hud_palette() -> bytes:
    """Entries 8-15 as V9938 pairs (R << 4 | B, G), graded as the play field."""
    plain = bytearray(32)
    for e, (r, g, b) in HUD_RGB.items():
        plain[2 * e], plain[2 * e + 1] = r << 4 | b, g
    return grade_pal(bytes(plain), GRADE_DEFAULT)[16:]


def runtime_layout(lay: dict, emax: int) -> dict:
    """(UX1b) The strip's layout for RoboCop's energy maximum, as msx/hud.asm hud_lay and hud_gapx make it at
    run time: the POWER bar emax / 8 cells (1-10, the arcade's hud_power $1FF2), TIME's label a cell after it
    while the bar has 6 cells at most, then the gap (the V9958's blank) and the digits; from 7 cells the label
    gives way and the gap follows the bar. The right part (ENEMY, the weapon's count, 1UP, the score) stays."""
    n = min(max(emax >> 3, 1), 10)
    lay = dict(lay, BAR_N=n, TIME_X=5 + n if n <= 6 else None, GAP_X=8 + n if n <= 6 else 4 + n)
    lay["TDIG_X"] = lay["GAP_X"] + 1
    assert lay["TDIG_X"] + 4 <= lay["EN_X"], f"maximum {emax}: no room"
    return lay


def hud_row(lay: dict[str, int], points: int, tmin: int, tsec: int, score: bytes, boss: bool,
            bhp: int, bstep: int, weapon: int = 0, ammo: int = 0, tag: int = 0, clear: bool = False,
            lives: int = 3) -> list[str]:
    """The strip's 32 cells, as msx/game.asm's hud_row makes them: tmin and tsec in BCD, score 4 BCD
    bytes (the highest digits first)."""
    row = ["BLANK"] * COLS
    for k in range(4):
        row[lay["POW_X"] + k] = f"POW_{k}"
    b = "BR_" if points < 8 else "BB_"
    left = points
    for k in range(lay["BAR_N"]):
        if left >= 8:
            row[lay["BAR_X"] + k], left = b + "0", left - 8
        elif left:
            row[lay["BAR_X"] + k], left = b + str(8 - left), 0
        else:
            row[lay["BAR_X"] + k] = b + "8"
    red = tmin == 0 and tsec < 0x30
    for k in range(3 if lay.get("TIME_X") is not None else 0):
        row[lay["TIME_X"] + k] = ("TRL_" if red else "TYL_") + str(k)
    t, x = ("TR_" if red else "TY_"), lay["TDIG_X"]
    row[x:x + 4] = [t + str(tmin & 15), t + "COL", t + str(tsec >> 4), t + str(tsec & 15)]
    if boss:
        for k, ch in enumerate("ENEMY"):
            row[lay["EN_X"] + k] = "EN_" + ch
        if bhp:
            row[lay["EBAR_X"]] = "BR_0"
            left = max(bhp - bstep, 0)
            for k in range(1, 8):
                if left < bstep:
                    break
                row[lay["EBAR_X"] + k], left = "BR_0", left - bstep
    else:
        row[lay["UP_X"]], row[lay["UP_X"] + 1] = "LIFE", f"SC_{max(lives - 1, 0)}"
        n = COLS - lay["SC_X"]                  # (7 digits; 8 up to test28)
        digits = "".join(f"{v:02x}" for v in score)[8 - n:]
        shown = False
        for k, ch in enumerate(digits):
            shown = shown or ch != "0" or k >= n - 2
            if shown:
                row[lay["SC_X"] + k] = "SC_" + ch
        if tag and "TAG_X" not in lay:          # (test28: a test build's number in 1UP's place)
            row[lay["UP_X"]], row[lay["UP_X"] + 1] = f"TY_{tag // 10 % 10}", f"TY_{tag % 10}"
        elif tag and not any(score):            # a test build: TEST and its number while the score is 0
            row[lay["TAG_X"]:lay["TAG_X"] + 6] = ["TG_T", "TG_E", "TG_S", "TG_T", f"TY_{tag // 10 % 10}",
                                                  f"TY_{tag % 10}"]  # (two digits, as msx/weapons.asm: 119 shows 19)
        if clear:                               # the stage cleared (msx/weapons.asm x_w_hud, ED_PH >= 3)
            row[21:32] = ["TG_S", "TG_T", "TG_A", "TG_G", "TG_E", "BLANK", "TG_C", "TG_L", "TG_E", "TG_A", "TG_R"]
            return row
        if weapon and "WP_X" in lay:            # (msx/weapons.asm x_w_hud)
            x = lay["WP_X"]
            cells = ["WP2_ICON" if weapon == 2 else "WP_ICON"] + (["TR_COL"] if lay.get("WP_N", 4) == 4 else []) + \
                [f"TR_{ammo >> 4}", f"TR_{ammo & 15}"]
            row[x:x + len(cells)] = cells
    return row


def strip(cells: list[list[list[int]]], row: list[int], gap: int | None = None) -> list[list[int]]:
    """The strip's 12 x 256 entries for a row of cell numbers (gap: the V9958's, msx/hud.asm hud_cell:
    the cells before it a column right, its own left out)."""
    out = [[BLACK] * 256 for _ in range(STRIP)]
    for x, c in enumerate(row):
        if gap is not None:
            if x == gap:
                continue
            if x < gap:
                x += 1
        for y in range(8):
            out[GLYPH_Y + y][8 * x:8 * x + 8] = cells[c][y]
    return out


def main(argv: list[str]) -> int:
    if len(argv) not in (3, 4):
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    rom = char_ROM(argv[1])
    out = Path(argv[2])
    energy = int(argv[3]) if len(argv) == 4 else 40
    names = [c[0] for c in CELLS]
    cells = [cell(rom, ch, pens) for _, ch, pens in CELLS]
    data = bytearray()
    for c in cells:
        for line in c:
            data += bytes(line[x] << 4 | line[x + 1] for x in range(0, 8, 2))
    (out / "hud.bin").write_bytes(bytes(data))
    lay = layout(energy)
    pal = hud_palette()
    inc = ["; generated by tools/msxhud.py: the HUD's cells (32 bytes each) in HUD_BANK, its layout",
           f"HUD_CELLS:  equ {len(cells)}", f"HUD_STRIP:  equ {STRIP}", f"HUD_GLYPHY: equ {GLYPH_Y}"]
    inc += [f"HC_{n}: equ {i}" for i, n in enumerate(names)]
    inc += [f"HUD_{k}: equ {v}" for k, v in lay.items()]
    inc += [f"HUD_P{i}: equ {b}" for i, b in enumerate(pal)]   # entries 8-15
    (out / "hud.inc").write_text("\n".join(inc) + "\n")
    print(f"{out / 'hud.bin'}: {len(cells)} cells, {len(data)} bytes; layout {lay}")
    try:
        from PIL import Image
    except ImportError:
        return 0
    graded = grade_pal(Path(argv[2], "stage1.pal").read_bytes(), GRADE_DEFAULT) if (out / "stage1.pal").exists() \
        else bytes(32)
    full = bytearray(graded[:16]) + bytearray(pal)

    def rgb(e: int) -> tuple[int, int, int]:
        rb, g = full[2 * e], full[2 * e + 1]
        return ((rb >> 4) * 255 // 7, (g & 7) * 255 // 7, (rb & 7) * 255 // 7)
    idx = {n: i for i, n in enumerate(names)}
    rows = [hud_row(lay, energy, 3, 0x00, bytes([0, 0, 5, 0]), False, 0, 8),
            hud_row(lay, 21, 1, 0x05, bytes([0, 1, 0x23, 0]), False, 0, 8),
            hud_row(lay, 6, 0, 0x29, bytes(4), True, 37, 8),
            hud_row(lay, 33, 2, 0x41, bytes([0, 0, 0x12, 0]), False, 0, 8, 2, 0x28)]    # (weapon 2, ":28")
    shows = [strip(cells, [idx[n] for n in r]) for r in rows]
    im = Image.new("RGB", (256, len(shows) * (STRIP + 4)), (128, 0, 128))
    for k, s in enumerate(shows):
        for y, line in enumerate(s):
            for x, e in enumerate(line):
                im.putpixel((x, k * (STRIP + 4) + y), rgb(e))
    im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(out / "hud.png")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
