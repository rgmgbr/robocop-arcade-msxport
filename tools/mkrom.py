#!/usr/bin/env python3
"""Builds the port's Konami SCC MegaROM (msx/game.asm and its data).

Layout (8 KB banks):
- banks 0-1: the code, at 4000h-7FFFh;
- banks 2..: the tile cache's data, in VRAM order. A strip of 16 tiles is 2048 bytes: for each of
  its 16 lines, the 16 tiles' 8 bytes. Strips follow one another, so the data streams straight into
  VRAM from page 2;
- then the map: MAP_COLS x MAP_ROWS little-endian words, the tile index of each cell, row by row;
- then each --blob NAME=file, from a bank boundary (e.g. RoboCop's sprites, tools/msxsprites.py).

The image is padded to a power of two, 128 KB at least. rom.inc (next to the ROM) gives the code
the banks and sizes (NAME_BANK for a blob, plus the blob's own .inc when there is one), and
pal.inc the palette under each colour grade (tools/msxgrade.py; included at the code's end: z80asm
emits bytes in source order); <out>.labels
the code's labels (for the checks' breakpoints, tools/openmsx_game.tcl).

A test build (--tag N) shows "TEST N" in hardware sprites (tag.inc: the text in the palette's
lightest entry over a bar in its darkest), so that a photo of a real machine tells which build it runs. The image must not hold "OPLL": the MSX Pico+ firmware
then takes a Konami SCC ROM for an FM-PAC game (robocop2, 2026-10-22).

usage: mkrom.py <level prefix, e.g. build/conv/stage1> <cols> <asm> <out.rom> [--tag N] [--damage N] [--energy N] [--blob NAME=file ...]
(the prefix's .til, .map and .pal come from tools/msxlevel.py; z80asm assembles the code)
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msxgrade import DEFAULT as GRADE_DEFAULT, GRADES, grade_pal  # noqa: E402

BANK = 0x2000
FONT = {  # 5x7 glyphs, one byte a line, bit 4 = the left column
    "T": [0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04], "E": [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F],
    "S": [0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E], " ": [0] * 7,
    "0": [0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E], "1": [0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E],
    "2": [0x0E, 0x11, 0x01, 0x02, 0x04, 0x08, 0x1F], "3": [0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E],
    "4": [0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02], "5": [0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E],
    "6": [0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E], "7": [0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08],
    "8": [0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E], "9": [0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C],
}


ZERO_OK = {         # the labels whose value 0 is meant (the check after the assembly)
    "AN_B0_38", "AN_COL", "AN_R0", "DR_ON", "FV_LO", "HC_BLANK", "HUD_P5", "HUD_POW_X", "RSPR0", "SPR0", "TAG",
}

def tag_patterns(text: str) -> bytes:
    """Eight characters in four 16x16 sprite patterns, two 8-pixel cells each (5x7 glyphs at the
    cells' top left, rows 4-10): "TEST n" and, in the fourth, RoboCop's energy (msx/game.asm
    rewrites it as it changes). A 16x16 pattern is the left half's 16 rows, then the right's."""
    text = text.ljust(8)[:8]
    out = bytearray()
    for k in range(4):
        for half in (0, 1):
            glyph = FONT[text[2 * k + half]]
            rows = [0] * 4 + [g << 3 for g in glyph] + [0] * 5
            out += bytes(rows)
    return bytes(out)


def lightest_darkest(pal: bytes) -> tuple[int, int]:
    """The palette's lightest and darkest entries (V9938 format: R<<4 | B, G), by luma."""
    luma = []
    for i in range(16):
        r, b, g = (pal[2 * i] >> 4) & 7, pal[2 * i] & 7, pal[2 * i + 1] & 7
        luma.append(0.299 * r + 0.587 * g + 0.114 * b)
    return max(range(16), key=luma.__getitem__), min(range(16), key=luma.__getitem__)
CODE_BANKS = 2
ROM_MIN = 128 * 1024
TILE_END = 0xE000      # the tile cache (VRAM 10000h on) must end below the sprite tables at 1E000h


def anim_part(path: Path):
    """An .anim file: its box (col, row, cols, rows, ticks, phases), its phases' bytes, and the rows
    and bytes that differ between them (r0, r1, b0, b1)."""
    lines = path.read_text().split()
    box = tuple(int(v) for v in lines[:6])
    if box[2:4] != (1, 1):
        raise SystemExit(f"{path}: one cell only for now ({box[2]} x {box[3]})")
    ph = [bytes.fromhex(h) for h in lines[6:6 + box[5]]]
    diff = [(r, b) for r in range(16) for b in range(8) if len({p[r * 8 + b] for p in ph}) > 1]
    return box, ph, (min(r for r, _ in diff), max(r for r, _ in diff),
                     min(b for _, b in diff), max(b for _, b in diff))


def anim_inc(prefix: Path, cols: int) -> tuple[list[str], str]:
    """The equates and data of a prop's animated cell (tools/msxlevel.py's .anim and .anim58;
    msx/props.asm): the rows and bytes its phases change, each VDP's phases' bytes there; and the
    V9958's map patch (.v58: its own cells, msx/scroll.asm's map_load)."""
    patch = prefix.with_suffix(".v58")
    cells = [tuple(int(v) for v in l.split()) for l in patch.read_text().splitlines()] if patch.exists() else []
    if len(cells) > 255:
        raise SystemExit(f"{patch}: {len(cells)} cells, 255 at most")
    db = "map58:     ; the V9958's own map cells: their count, then each one's offset in MAPRAM and tile\n"
    db += f"        db {len(cells)}\n" + "".join(f"        dw {2 * (r * cols + c)},{t}\n" for c, r, t in cells)
    a38, a58 = prefix.with_suffix(".anim"), prefix.with_suffix(".anim58")
    if not a38.exists():
        return ["AN_ON:      equ 0"], db + "an_data38:\nan_data58:\n"
    box, ph38, d38 = anim_part(a38)
    box58, ph58, d58 = anim_part(a58) if a58.exists() else (box, ph38, d38)
    if box58 != box:
        raise SystemExit(f"{a58}: another cell or timing than {a38}")
    r0, r1 = min(d38[0], d58[0]), max(d38[1], d58[1])
    nb = max(d38[3] - d38[2], d58[3] - d58[2]) + 1
    b38, b58 = min(d38[2], 8 - nb), min(d58[2], 8 - nb)
    eq = ["AN_ON:      equ 1", f"AN_COL:     equ {box[0]}", f"AN_ROW:     equ {box[1]}", f"AN_TICKS:   equ {box[4]}",
          f"AN_PH:      equ {box[5]}", f"AN_R0:      equ {r0}", f"AN_NR:      equ {r1 - r0 + 1}", f"AN_NB:      equ {nb}",
          f"AN_B0_38:   equ {b38}", f"AN_B0_58:   equ {b58}"]
    for lbl, ph, b0 in (("an_data38", ph38, b38), ("an_data58", ph58, b58)):
        db += f"{lbl}:\n" + "".join("        db " + ",".join(str(p[r * 8 + b]) for b in range(b0, b0 + nb)) + "\n"
                                    for p in ph for r in range(r0, r1 + 1))
    return eq, db


def strips(til: bytes) -> bytes:
    """Tiles (128 bytes each, 8 bytes a line) reordered into VRAM strips of 16 tiles."""
    n = len(til) // 128
    out = bytearray()
    for s in range((n + 15) // 16):
        for line in range(16):
            for t in range(16):
                k = s * 16 + t
                out += til[k * 128 + line * 8:k * 128 + line * 8 + 8] if k < n else bytes(8)
    return bytes(out)


def main(argv: list[str]) -> int:
    tag = 0
    if "--tag" in argv:
        i = argv.index("--tag")
        tag = int(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    tuning = {"DAMAGE_X": 1, "ENERGY": 40}      # RoboCop's losses x DAMAGE_X; his energy a life (the
    for opt, name in (("--damage", "DAMAGE_X"), ("--energy", "ENERGY")):    # arcade's own: 1, 40)
        if opt in argv:
            i = argv.index(opt)
            tuning[name] = int(argv[i + 1])
            argv = argv[:i] + argv[i + 2:]
    blobs = []
    while "--blob" in argv:
        i = argv.index("--blob")
        name, path = argv[i + 1].split("=", 1)
        blobs.append((name, Path(path)))
        argv = argv[:i] + argv[i + 2:]
    if len(argv) != 5:
        print(__doc__.strip().splitlines()[-2], file=sys.stderr)
        return 2
    prefix, cols, asm, out = Path(argv[1]), int(argv[2]), Path(argv[3]), Path(argv[4])
    til = prefix.with_suffix(".til").read_bytes()
    tmap = prefix.with_suffix(".map").read_bytes()
    show = prefix.with_suffix(".show.pal")     # the palette as shown (tools/msxlevel.py's SHOW_SET)
    pal = (show if show.exists() else prefix.with_suffix(".pal")).read_bytes()
    an_eq, an_db = anim_inc(prefix, cols)
    rows = len(tmap) // 2 // cols
    tiles = strips(til)
    tile_bank = CODE_BANKS
    map_bank = tile_bank + (len(tiles) + BANK - 1) // BANK
    if rows != 16:
        print(f"the map has {rows} rows: msx/game.asm draws 16 (one 256-line page)", file=sys.stderr)
        return 1
    if len(til) // 128 > 512:
        print(f"{len(til) // 128} tiles, over the tile cache's TC_TILES (512)", file=sys.stderr)
        return 1
    blob_at = []
    bank = map_bank + (len(tmap) + BANK - 1) // BANK
    for name, path in blobs:
        blob_at.append((name, path, bank))
        bank += (path.stat().st_size + BANK - 1) // BANK
    inc = out.parent / "rom.inc"
    inc.write_text("\n".join([
        f"; generated by tools/mkrom.py from {prefix}",
        f"NTILES:     equ {len(til) // 128}",
        f"TILE_BANK:  equ {tile_bank}",
        f"TILE_BYTES: equ {len(tiles)}",
        f"MAP_BANK:   equ {map_bank}",
        f"MAP_COLS:   equ {cols}",
        f"MAP_ROWS:   equ {rows}",
        f"TAG:        equ {tag}",
        f"DAMAGE_X:   equ {tuning['DAMAGE_X']}",
        f"ENERGY:     equ {tuning['ENERGY']}",
        f"TAG_FG:     equ {lightest_darkest(pal)[0]}",
        f"TAG_BG:     equ {lightest_darkest(pal)[1]}",
    ] + an_eq + [f"{name}_BANK: equ {b}" for name, _, b in blob_at]) + "\n" + "".join(
        path.with_suffix(".inc").read_text() for _, path, _ in blob_at if path.with_suffix(".inc").exists()))
    pat = tag_patterns(f"TEST{tag}".ljust(6) + f"{tuning['ENERGY']:02d}") if tag else bytes(128)
    digits = b"".join(bytes(g << 3 for g in FONT[str(d)]) for d in range(10))
    (out.parent / "tag.inc").write_text(
        "tag_pat:  ; a test build's tag in four 16x16 sprites (TAG = 0: unused), tools/mkrom.py\n"
        + "".join("        db " + ",".join(str(b) for b in pat[i:i + 16]) + "\n" for i in range(0, 128, 16))
        + "tag_digits:  ; 0-9, 5x7, a byte a line (the energy's)\n"
        + "".join("        db " + ",".join(str(b) for b in digits[i:i + 7]) + "\n" for i in range(0, 70, 7)))
    gnd = prefix.with_suffix(".gnd")            # the ground (tools/ground.py): per map column, masks
    cells = gnd.read_bytes() if gnd.exists() else bytes(16 * cols)     # of its solid and street rows
    solid = [sum(1 << r for r in range(16) if cells[r * cols + c] & 0x80) for c in range(cols)]
    street = [sum(1 << r for r in range(16) if cells[r * cols + c] == 0x81) for c in range(cols)]
    (out.parent / "ground.inc").write_text(
        "; the stage's ground (tools/ground.py's cells, tools/mkrom.py): per map column, a bit a 16-px row\n"
        f"GND_COLS:  equ {cols}\n"
        "gnd_solid:\n" + "".join("        dw " + ",".join(str(v) for v in solid[i:i + 12]) + "\n" for i in range(0, cols, 12))
        + "gnd_street:\n" + "".join("        dw " + ",".join(str(v) for v in street[i:i + 12]) + "\n" for i in range(0, cols, 12)))
    (out.parent / "anim.inc").write_text(
        "; a prop's animated cell, each VDP's phases' changed rows and bytes, and the V9958's map patch\n"
        "; (tools/mkrom.py)\n" + an_db)
    (out.parent / "pal.inc").write_text(
        "; the stage's 16 colours (V9938 format) under each colour grade (tools/msxgrade.py), from\n"
        "; tools/mkrom.py: the game starts in GRADE0, a test build's keys 1-3 switch them\n"
        f"GRADES:    equ {len(GRADES)}\n"
        f"GRADE0:    equ {GRADE_DEFAULT}\n"
        "pal_grades:\n"
        + "".join("        db " + ",".join(str(b) for b in grade_pal(pal, g)) + "\n" for g in range(len(GRADES)))
        + "palette:   equ pal_grades+32*GRADE0\n")
    code = out.with_suffix(".code.bin")
    incs = []                                   # (and the blobs' folders: their data includes)
    for _, path, _ in blob_at:
        if str(path.parent) not in incs:
            incs += [str(path.parent)]
    r = subprocess.run(["z80asm", "-I", str(inc.parent), "-I", str(Path(asm).parent)] + [a for d in incs for a in ("-I", d)]
                       + ["-o", str(code), "--label=" + str(out.with_suffix(".labels")), str(asm)],
                       capture_output=True, text=True)
    if r.returncode or not code.exists():
        print(r.stdout + r.stderr, file=sys.stderr)
        return 1
    labels = {}
    for line in out.with_suffix(".labels").read_text().splitlines():
        name, _, val = line.partition(":")
        if val.strip().startswith("equ $"):
            labels[name] = int(val.strip()[5:], 16)
    zero = sorted(n for n, v in labels.items() if v == 0 and n not in ZERO_OK)
    if zero:            # (z80asm gives an equ that refers to a symbol defined later the value 0, silently)
        print(f"labels at 0 (a forward reference in an equ?): {' '.join(zero)}", file=sys.stderr)
        return 1
    if labels["SL_LEN"] > 48 or labels["SL_TABN"] != 2 + labels["FO_N"]:
        print("msx/enemies.asm: sl_copy holds 48 LDIs and sl_tab 2 + FO_N blocks", file=sys.stderr)
        return 1
    body = code.read_bytes()
    if len(body) > CODE_BANKS * BANK:
        print(f"code is {len(body)} bytes, over {CODE_BANKS * BANK}", file=sys.stderr)
        return 1
    image = bytearray(body.ljust(CODE_BANKS * BANK, b"\xff"))
    image += tiles.ljust((map_bank - tile_bank) * BANK, b"\0")
    image += tmap
    for name, path, b in blob_at:
        image = image.ljust(b * BANK, b"\0") + path.read_bytes()
    size = ROM_MIN
    while size < len(image):
        size *= 2
    image = image.ljust(size, b"\xff")
    if b"OPLL" in image:
        print("the image holds 'OPLL': the MSX Pico+ would take it for an FM-PAC game", file=sys.stderr)
        return 1
    out.write_bytes(bytes(image))
    print(f"{out}: {len(image)} bytes{f', test tag TEST{tag}' if tag else ''}; code {len(body)}, {len(til) // 128} tiles in banks "
          f"{tile_bank}-{map_bank - 1}, map {cols}x{rows} in bank {map_bank}"
          + "".join(f", {name} from bank {b}" for name, _, b in blob_at))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
