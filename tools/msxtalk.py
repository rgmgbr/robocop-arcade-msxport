#!/usr/bin/env python3
"""Map 4's arrest dialogue for the MSX (F7h4; msx/far12.asm types it).

The arcade (docs/ARCADE_ANALYSIS.md, "The dialogue"; REA talk_type $1AB68): end state 6 calls end_talk
every logic tick; its first call draws the 224 x 112 box into the 16-px layer (talk_box: 7 rows of 14
tiles from the view's (16, 32)), then talk_type reads map 4's script talk4 ($1BC80) a word a tick:
FFFF ends a line (the cursor's cell cleared) and talk_line reads the next one's text-layer offset (row x
64 + column x 2), its mode (2: a cell a character) and its sound (0: none; an offset FFFF ends the
script); FFFE holds 32 ticks with the cursor blinking, then clears the text and reads the next line; any
other word is a character (its high byte; the low byte is not read in mode 2), typed in palette 5 with
the cursor (tile $8B) in the next cell.

The MSX's lines stand at the arcade's rows and columns: display line = row x 8 - VIEW_Y (the play field
shows the arcade's view lines 34-233), x = column x 8. The glyphs are the arcade's text-layer font,
pens 1 and 3 in white and the rest black as the texts between the rounds (tools/msxfront.py rounds),
in map 4's palette entries: TK_W, white (7, 7, 7) from the lift on (msx/far12.asm writes it into entry 15,
which no other pixel of the play field shows while the dialogue is up: F7h6), on TK_K (0, 0, 0).

(F12c17) Map 7's dialogue, talk7 ($1BCDA), into talk7.inc for msx/kid27e.asm (FAR29): the same talk_type, a word a
logic tick (2 VBLs on map 7), with seven lines, two FFFE holds, FFFD's hold before the end and line 3's sound $4B.
Its lines and their end words go into t7_script (a line: x, display line, sound, its glyphs, then 0FFh, 0FEh or
0FDh); its glyphs 1 bit a pixel (pens 1 and 3 set), drawn in T7_W on T7_K. sim7() replays talk_type's calls on it
for tools/checkframe.py.

  python tools/msxtalk.py <set.zip> <maincpu.bin> <out dir>       talk.inc, talk7.inc
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msxhud import char_ROM, char_pens  # noqa: E402

TALK4 = 0x1BC80              # map 4's script (talk_type's talk4)
CURSOR = 0x8B                # the cursor's tile (palette 5)
TK_W, TK_K = 15, 1           # map 4's entries: 15 white while the dialogue shows (msx/far12.asm ar_lift: nothing
                             # else on the play field shows it then, F7h6) and 1 (0, 0, 0)
VIEW_Y = 34                  # msx/equ.inc VIEW_Y
# (F12c18) Map 7 is vertical (L $10): its view shows the arcade's lines 48-247 (tools/mkrom.py st_viewy 48; F12c11),
# so talk7's rows stand at row x 8 - 48 (F12c17 used map 4's 34: the text and the box 14 lines low against a clean
# MAME capture, build/f12c18). The box (talk_box: 112 lines from the view's 32, the arcade's lines 32-143) shows on
# display lines 0-95; the cursor blinks on after even calls (the clean capture's holds, calls 42-73, 97-128, 207-238).
VIEW_Y7 = 48
T7_BH = 143 + 1 - VIEW_Y7    # 96
HOLD = 0x20                  # FFFE's hold (talk_type: 0x4020)
TALK7 = 0x1BCDA              # (F12c17) map 7's script (talk_type's talk7)
T7_W, T7_K = 15, 1           # map 7's entries (conv/m27/stage7.pal): 1 is (0, 0, 0); 15 white while the dialogue shows
ENDS = {0xFFFF: 0xFF, 0xFFFE: 0xFE, 0xFFFD: 0xFD}


def script7(prog: bytes) -> list[tuple[int, int, int, list[int], int]]:
    """talk7's lines: (row, column, sound, character codes, the end word); mode 2 (a cell a character) only."""
    def w(a: int) -> int:
        return (prog[a] << 8) | prog[a + 1]
    at = TALK7
    if w(at) != 0xFFFF:
        raise SystemExit(f"msxtalk: talk7 at {TALK7:#x} does not open with FFFF")
    at += 2
    lines = []
    while True:
        off, mode, sound = w(at), w(at + 2), w(at + 4)
        if off == 0xFFFF:
            break
        if mode != 2:
            raise SystemExit(f"msxtalk: a talk7 line in mode {mode}")
        at += 6
        codes = []
        while w(at) not in ENDS:
            codes.append(w(at) >> 8)
            at += 2
        end = w(at)
        at += 2
        lines.append((off // 64, (off % 64) // 2, sound, codes, end))
        if end == 0xFFFD:
            break
    return lines


def sim7(script: list[int], steps: int) -> tuple[dict[tuple[int, int], int], bool]:
    """talk_type's calls 1..steps on t7_script's bytes (msx/kid27e.asm t7_step): the cells shown {(x, y): glyph}
    (0 blank, 1 the cursor) and whether it has ended (FFFD's hold over: end_talk's -1)."""
    cells: dict[tuple[int, int], int] = {}
    p, x, y, hold, kind = 0, 0, 0, 0, 0
    for n in range(1, steps + 1):
        if n == 1:                              # the box; the first line's header
            x, y, p = script[0], script[1], 3
            continue
        if hold:                                # the cursor blinks (the step's bit 0), then the text cleared
            cells[(x, y)] = (n & 1) ^ 1         # (F12c18: on after even calls, as the clean capture)
            hold -= 1
            if hold == 0:
                if kind:                        # FFFD: the end; the MSX leaves its talk_clear to the ending's black
                    return cells, True
                cells = {}
                x, y, p = script[p], script[p + 1], p + 3
            continue
        t = script[p]
        p += 1
        if t < 0xFD:
            cells[(x, y)] = t
            x += 8
            cells[(x, y)] = 1
        elif t == 0xFF:                         # the cursor's cell cleared, the next line's header
            cells[(x, y)] = 0
            x, y, p = script[p], script[p + 1], p + 3
        else:
            hold, kind = HOLD, int(t == 0xFD)
    return cells, False


def inc7(path: Path) -> tuple[dict[str, int], list[int], list[int]]:
    """talk7.inc's equs, t7_glyph's and t7_script's bytes (for tools/checkframe.py)."""
    eq: dict[str, int] = {}
    dbs: dict[str, list[int]] = {}
    cur = None
    for t in Path(path).read_text().splitlines():
        t = t.split(";")[0].strip()
        m = re.match(r"^(\w+):\s*(?:equ\s+(\S+))?$", t)
        if m:
            cur = m.group(1)
            if m.group(2):
                eq[cur] = int(m.group(2))
            else:
                dbs[cur] = []
        elif t.startswith("db") and cur in dbs:
            dbs[cur] += [int(v[:-1], 16) if v.endswith("h") else int(v) for v in t[2:].replace(" ", "").split(",")]
    return eq, dbs["t7_glyph"], dbs["t7_script"]


def talk7(rom, prog: bytes, out: Path) -> None:
    lines = script7(prog)
    rows = [[[1 if q in (1, 3) else 0 for q in r] for r in char_pens(rom, CURSOR)]]
    glyphs = [[[0] * 8 for _ in range(8)], rows[0]]
    index: dict[int, int] = {0x20: 0}
    sc: list[int] = []
    texts, ys = [], []
    for row, col, sound, codes, end in lines:
        y = row * 8 - VIEW_Y7
        if not 0 <= y <= T7_BH - 8 or col < 2 or col + len(codes) + 1 > 30 or sound > 0xFF:
            raise SystemExit(f"msxtalk: a talk7 line out of the box ({row}, {col}) or sound {sound:#x}")
        sc += [col * 8, y, sound]
        for c in codes:
            if c not in index:
                index[c] = len(glyphs)
                glyphs.append([[1 if q in (1, 3) else 0 for q in r] for r in char_pens(rom, c)])
            sc.append(index[c])
        sc.append(ENDS[end])
        ys.append(y)
        texts.append("".join(chr(c) if c < 0x80 else chr(c - 0x90 + ord("a")) for c in codes))
    if len(glyphs) >= 0xFD:
        raise SystemExit("msxtalk: talk7 has too many glyphs")
    steps = 1
    while not sim7(sc, steps)[1]:
        steps += 1
        if steps > 1000:
            raise SystemExit("msxtalk: talk7 never ends")
    eq = ["; generated by tools/msxtalk.py: map 7's dialogue (talk7 $1BCDA; msx/kid27e.asm t7_step types it)"]
    for (row, col, sound, codes, end), t in zip(lines, texts):
        eq.append(f"; row {row}, column {col}{f', sound ${sound:02X}' if sound else ''}: {t!r}, {end:04X}")
    eq += [f"T7_STEPS: equ {steps}            ; talk_type's calls to FFFD's hold's end (end_talk's -1)",
           f"T7_CY0:   equ {min(ys)}             ; talk_clear: the text's display lines (the lines' rows)",
           f"T7_CH:    equ {max(ys) + 8 - min(ys)}",
           f"T7_BH:    equ {T7_BH}             ; the box's display lines 0-{T7_BH - 1} (the arcade's 32-143 in map 7's view)",
           f"T7_CELLS: equ {len(glyphs)}             ; glyphs of 8 bytes (bit 7 the left pixel): 0 blank, 1 the cursor",
           f"T7_W:     equ {T7_W}", f"T7_K:     equ {T7_K}", "t7_glyph:"]
    for g in glyphs:
        eq.append("        db " + ",".join(f"0{sum(b << (7 - i) for i, b in enumerate(r)):02X}h" for r in g))
    eq.append("t7_script:")
    for k in range(0, len(sc), 16):
        eq.append("        db " + ",".join(f"0{v:02X}h" for v in sc[k:k + 16]))
    (out / "talk7.inc").write_text("\n".join(eq) + "\n")
    print(f"{out / 'talk7.inc'}: {len(glyphs)} glyphs, {len(lines)} lines, {len(sc)} script bytes, {steps} steps")


def script(prog: bytes) -> list[tuple[int, int, list[int]]]:
    """talk4's lines: (row, column, character codes); the hold between lines is FFFE's."""
    def w(a: int) -> int:
        return (prog[a] << 8) | prog[a + 1]
    at = TALK4
    if w(at) != 0xFFFF:
        raise SystemExit(f"msxtalk: talk4 at {TALK4:#x} does not open with FFFF")
    at += 2
    lines = []
    while True:
        off = w(at)
        if off == 0xFFFF:                       # (talk_line: -1, the end)
            break
        mode, sound = w(at + 2), w(at + 4)
        if mode != 2 or sound:
            raise SystemExit(f"msxtalk: a line in mode {mode} with sound {sound:#x}, which map 4's has not")
        at += 6
        codes = []
        while w(at) not in (0xFFFF, 0xFFFE, 0xFFFD):
            codes.append(w(at) >> 8)
            at += 2
        end = w(at)
        at += 2
        lines.append(((off // 64), (off % 64) // 2, codes))
        if end == 0xFFFD:
            raise SystemExit("msxtalk: FFFD (a hold, then the end), which map 4's script has not")
        if len(lines) == 1 and end != 0xFFFE or len(lines) == 2 and end != 0xFFFF:
            raise SystemExit("msxtalk: map 4's script is not two lines held apart by FFFE")
    if len(lines) != 2:
        raise SystemExit(f"msxtalk: {len(lines)} lines in talk4, 2 expected")
    return lines


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    rom = char_ROM(argv[1])
    prog = Path(argv[2]).read_bytes()
    out = Path(argv[3])
    lines = script(prog)
    cells = [[[TK_K] * 8 for _ in range(8)],
             [[TK_W if p in (1, 3) else TK_K for p in row] for row in char_pens(rom, CURSOR)]]
    index: dict[int, int] = {0x20: 0}
    recs = []
    for row, col, codes in lines:
        gl = []
        for c in codes:
            if c not in index:
                index[c] = len(cells)
                cells.append([[TK_W if p in (1, 3) else TK_K for p in r] for r in char_pens(rom, c)])
            gl.append(index[c])
        y = row * 8 - VIEW_Y
        if not 0 <= y <= 200 - 8 or col < 2 or col + len(codes) + 1 > 30:
            raise SystemExit(f"msxtalk: a line out of the box ({row}, {col})")
        recs.append((y, col, gl))
    if recs[0][0] != recs[1][0]:
        raise SystemExit("msxtalk: the two lines on different rows")
    text = "".join(chr(c) if c < 0x80 else chr(c - 0x90 + ord("a")) for c in lines[0][2])
    text2 = "".join(chr(c) if c < 0x80 else chr(c - 0x90 + ord("a")) for c in lines[1][2])
    eq = ["; generated by tools/msxtalk.py: map 4's arrest dialogue (talk4 $1BC80; msx/far12.asm)",
          f"; line 1 {text!r} at the arcade's row {lines[0][0]}, column {lines[0][1]}; line 2 {text2!r} at column"
          f" {lines[1][1]} ('[' and ']' are the font's parentheses)",
          f"TK_DY:    equ {recs[0][0]}            ; the lines' display line (row x 8 - VIEW_Y)",
          f"TK_HOLD:  equ {HOLD}            ; FFFE's hold (ticks, the cursor blinking)",
          f"TK_N1:    equ {len(recs[0][2])}", f"TK_N2:    equ {len(recs[1][2])}",
          f"TK_X1:    equ {recs[0][1] * 8}            ; the lines' first x", f"TK_X2:    equ {recs[1][1] * 8}",
          f"TK_CELLS: equ {len(cells)}            ; glyphs of 32 bytes (8 rows of 4): 0 blank, 1 the cursor",
          f"TK_W:     equ {TK_W}", f"TK_K:     equ {TK_K}", "tk_glyph:"]
    for cell in cells:
        b = [(r[i] << 4) | r[i + 1] for r in cell for i in range(0, 8, 2)]
        eq.append("        db " + ",".join(f"0{v:02X}h" for v in b))
    for k, (_, _, gl) in enumerate(recs):
        eq.append(f"tk_line{k + 1}:  db " + ",".join(str(g) for g in gl))
    (out / "talk.inc").write_text("\n".join(eq) + "\n")
    talk7(rom, prog, out)
    print(f"{out / 'talk.inc'}: {len(cells)} glyphs, lines {len(recs[0][2])} and {len(recs[1][2])} characters, "
          f"display line {recs[0][0]}: {text} / {text2}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
