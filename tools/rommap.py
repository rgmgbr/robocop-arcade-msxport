#!/usr/bin/env python3
"""The ROM's map, bank by bank, as a PNG (the README's docs/media/rom_map_v<VERSION>.png).

usage: rommap.py ROM LOG STRIPS OUT.png [VERSION]

  ROM      the image (build/rom/game.rom, or tools/labrom.sh's OUTDIR/game_NAME.rom)
  LOG      a log that holds tools/mkrom.py's summary line (make rom's output, or labrom.sh's
           OUTDIR/labrom_NAME.log)
  STRIPS   the build's strips.inc (st_strip<N>: each 2 KiB tile strip's bank and offset)
  VERSION  the release named in the title (default 1.0.0)

The 2 MiB Konami SCC MegaROM is 256 banks of 8 KiB, drawn as 16 rows of 16; each bank as its four
2 KiB quarters, coloured by what they hold. Everything comes from the build itself:
- mkrom's summary line: "code N" (the fixed code from bank 0), "map CxR in bank B" (map 1's grid),
  "NAME from bank B" (each data blob; it runs to the next region's first bank), "RAM code N bytes in
  bank B", "far code N bytes in bank B", "sound N bytes in bank B", "effects in banks A-B";
- strips.inc: the maps' tile strips, each in a 2 KiB slot (msx/stages.asm reads them at 8000h);
- the image: a region's data ends at its last byte that is not the fill (00h or FFh), its strip
  slots left out; a quarter past that is free room; a bank all 00h or all FFh is empty, as mkrom
  counts it ("ROM budget: N of 256 banks hold data"). A non-empty quarter outside every region
  (bank 255's tag for msx/guard.asm) is counted as fixed code, and printed.
Prints the sizes by kind. Python stdlib only: the PNG (8-bit palette) is written with zlib.
"""
from __future__ import annotations

import re
import struct
import sys
import zlib
from pathlib import Path

BANK, Q = 8192, 2048
KINDS = [   # (key, legend, colour)
    ("code", "FIXED CODE, AND THE DEVICE CHECK'S TAG", (78, 121, 167)),
    ("far", "FAR CODE BANKS AND RAM CODE", (160, 203, 232)),
    ("spr", "SPRITE POOL: ROBOCOP", (242, 142, 43)),
    ("map", "MAPS: GRIDS, SPAWN LISTS, THE HUD", (89, 161, 79)),
    ("strip", "MAPS: TILE STRIPS IN 2 KIB SLOTS", (166, 216, 140)),
    ("enemy", "ENEMIES, BOSSES, EXPLOSIONS", (225, 87, 89)),
    ("pic", "PICTURES: TITLE, STORY, FILM, ENDING, TEXTS", (176, 122, 161)),
    ("snd", "MUSIC AND SOUND EFFECTS", (237, 201, 72)),
    ("bonus", "BONUS ROUNDS", (118, 183, 178)),
    ("free", "FREE ROOM IN USED BANKS", (215, 215, 215)),
    ("empty", "EMPTY BANKS", (255, 255, 255)),
]
BLOB_KIND = {"SPR": "spr", "SPD": "spr", "HUD": "map", "SPN": "map", "TITLE": "pic", "STORY": "pic",
             "BPP": "pic", "BPD": "pic", "FILM1": "pic", "FILM2": "pic", "END": "pic", "RTX": "pic",
             "MUS": "snd", "SM7": "snd", "SCX": "snd", "BON": "bonus"}
BG, INK, GRID, HATCH = (255, 255, 255), (32, 32, 32), (120, 120, 120), (190, 190, 190)

FONT = {    # 5 x 7, a row a number (bit 4 = the left column)
    "A": "0E 11 11 1F 11 11 11", "B": "1E 11 11 1E 11 11 1E", "C": "0E 11 10 10 10 11 0E",
    "D": "1E 11 11 11 11 11 1E", "E": "1F 10 10 1E 10 10 1F", "F": "1F 10 10 1E 10 10 10",
    "G": "0E 11 10 17 11 11 0F", "H": "11 11 11 1F 11 11 11", "I": "0E 04 04 04 04 04 0E",
    "J": "07 02 02 02 02 12 0C", "K": "11 12 14 18 14 12 11", "L": "10 10 10 10 10 10 1F",
    "M": "11 1B 15 15 11 11 11", "N": "11 11 19 15 13 11 11", "O": "0E 11 11 11 11 11 0E",
    "P": "1E 11 11 1E 10 10 10", "Q": "0E 11 11 11 15 12 0D", "R": "1E 11 11 1E 14 12 11",
    "S": "0F 10 10 0E 01 01 1E", "T": "1F 04 04 04 04 04 04", "U": "11 11 11 11 11 11 0E",
    "V": "11 11 11 11 11 0A 04", "W": "11 11 11 15 15 15 0A", "X": "11 11 0A 04 0A 11 11",
    "Y": "11 11 0A 04 04 04 04", "Z": "1F 01 02 04 08 10 1F", "0": "0E 11 13 15 19 11 0E",
    "1": "04 0C 04 04 04 04 0E", "2": "0E 11 01 02 04 08 1F", "3": "1F 02 04 02 01 11 0E",
    "4": "02 06 0A 12 1F 02 02", "5": "1F 10 1E 01 01 11 0E", "6": "06 08 10 1E 11 11 0E",
    "7": "1F 01 02 04 08 08 08", "8": "0E 11 11 0E 11 11 0E", "9": "0E 11 11 0F 01 02 0C",
    " ": "00 00 00 00 00 00 00", ".": "00 00 00 00 00 0C 0C", ",": "00 00 00 00 0C 04 08",
    ":": "00 0C 0C 00 0C 0C 00", "-": "00 00 00 1F 00 00 00", "(": "02 04 08 08 08 04 02",
    ")": "08 04 02 02 02 04 08", "%": "18 19 02 04 08 13 03", "/": "00 01 02 04 08 10 00",
    "+": "00 04 04 1F 04 04 00", "'": "0C 04 08 00 00 00 00", "=": "00 00 1F 00 1F 00 00",
}


def summary(log: str) -> dict:
    """mkrom's summary line (the last line of the log with "bytes" and " from bank ")."""
    line = [l for l in log.splitlines() if " from bank " in l and "bytes" in l][-1]
    s = {"code": int(re.search(r"code (\d+)", line).group(1)),
         "map1": int(re.search(r"map \d+x\d+ in bank (\d+)", line).group(1)),
         "blobs": [(n, int(b)) for n, b in re.findall(r", (\w+) from bank (\d+)", line)],
         "ram": [int(b) for b in re.findall(r"RAM code \d+ bytes in bank (\d+)", line)],
         "far": [int(b) for b in re.findall(r"far code \d+ bytes in bank (\d+)", line)],
         "sound": [int(b) for b in re.findall(r"sound \d+ bytes in bank (\d+)", line)]}
    m = re.search(r"effects in banks (\d+)-(\d+)", line)
    s["sfx"] = list(range(int(m.group(1)), int(m.group(2)) + 1)) if m else []
    return s


def strip_slots(inc: str) -> set[int]:
    """The quarters (bank * 4 + offset / 2 KiB) strips.inc's st_strip tables name."""
    out = set()
    for body in re.findall(r"st_strip\d+:\n((?:\s+db [^\n]*\n)+)", inc):
        v = [int(x) for x in re.findall(r"\d+", body.replace("db", ""))]
        out |= {b * 4 + (o * 256) // Q for b, o in zip(v[0::2], v[1::2])}
    return out


def classify(rom: bytes, s: dict, strips: set[int]):
    nb = len(rom) // BANK
    fill = lambda d: d.count(0) == len(d) or d.count(0xFF) == len(d)
    # (first bank, kind, label, one bank only: the code banks and the effects' banks; a blob runs to the
    # next region's first bank)
    regions = [(0, "code", "CODE", 0), (s["map1"], "map", "MAP1", 0)]
    regions += [(b, BLOB_KIND.get(n, "map" if re.fullmatch(r"[MS]\d", n) else "enemy"), n, 0) for n, b in s["blobs"]]
    regions += [(b, "far", "RAM", 1) for b in s["ram"]] + [(b, "far", "FAR", 1) for b in s["far"]]
    regions += [(b, "snd", "SOUND", 1) for b in s["sound"]]
    regions += [(b, "snd", "SFX" if k == 0 else "", 1) for k, b in enumerate(s["sfx"])]
    regions.sort()
    kind = [None] * (nb * 4)
    labels = {}
    for i, (b0, k, name, one) in enumerate(regions):
        b1 = b0 + 1 if one else regions[i + 1][0] if i + 1 < len(regions) else nb
        last = -1                               # (the region's last data byte, its strip slots left out)
        for q in range(b0 * 4, b1 * 4):
            d = rom[q * Q:(q + 1) * Q]
            if q not in strips and not fill(d):
                last = q
        for q in range(b0 * 4, last + 1):
            kind[q] = k
        if name:
            labels[b0] = name
    other = []
    for q in range(nb * 4):
        bank = rom[(q // 4) * BANK:(q // 4 + 1) * BANK]
        if fill(bank):
            kind[q] = "empty"
        elif q in strips:
            kind[q] = "strip"
        elif kind[q] is None:
            if fill(rom[q * Q:(q + 1) * Q]):
                kind[q] = "free"
            else:
                kind[q] = "code"
                other.append(q)
    return kind, labels, other


def text(img, x: int, y: int, s: str, col: int, k: int = 1) -> int:
    for ch in s.upper():
        rows = [int(v, 16) for v in FONT.get(ch, FONT[" "]).split()]
        for r, bits in enumerate(rows):
            for c in range(5):
                if bits & (0x10 >> c):
                    for dy in range(k):
                        img[y + r * k + dy][x + c * k:x + (c + 1) * k] = bytes([col]) * k
        x += 6 * k
    return x


def png(path: Path, img, pal) -> int:
    def chunk(t: bytes, d: bytes) -> bytes:
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    h, w = len(img), len(img[0])
    raw = b"".join(b"\0" + bytes(r) for r in img)
    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 3, 0, 0, 0))
            + chunk(b"PLTE", b"".join(bytes(c) for c in pal)) + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))
    path.write_bytes(data)
    return len(data)


def main(argv: list[str]) -> int:
    if len(argv) not in (5, 6):
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    rom = Path(argv[1]).read_bytes()
    s = summary(Path(argv[2]).read_text(errors="replace"))
    kind, labels, other = classify(rom, s, strip_slots(Path(argv[3]).read_text()))
    version = argv[5] if len(argv) == 6 else "1.0.0"
    nb = len(rom) // BANK
    held = sum(1 for b in range(nb) if kind[b * 4] != "empty")
    count = {k: kind.count(k) for k, _, _ in KINDS}
    pal = [BG, INK, GRID, HATCH, (255, 255, 255)] + [c for _, _, c in KINDS]
    ci = {k: 5 + i for i, (k, _, _) in enumerate(KINDS)}
    QW, GAP, CH, LM, TM = 13, 3, 30, 44, 92     # quarter width, gap between banks, cell height, margins
    CW = 4 * QW + 3
    W = LM + 16 * (CW + GAP) + 20
    rows = (nb + 15) // 16
    gy = TM + rows * (CH + GAP) + 18
    H = gy + len(KINDS) * 22 + 14
    img = [bytearray([0]) * W for _ in range(H)]
    text(img, LM, 12, f"ROBOCOP MSX PORT {version}: THE {len(rom) // 1048576} MIB ROM, BANK BY BANK", 1, 2)
    text(img, LM, 38, f"{nb} BANKS OF 8 KIB (KONAMI SCC MEGAROM), EACH DRAWN AS FOUR 2 KIB QUARTERS. "
                      f"{held} OF {nb} BANKS HOLD DATA.", 1)
    used = sum(v for k, v in count.items() if k not in ("free", "empty")) * 2
    text(img, LM, 52, f"DATA {used} KIB OF {len(rom) // 1024} ({100 * used / (len(rom) // 1024):.1f} %), "
                      f"FREE ROOM IN USED BANKS {count['free'] * 2} KIB, EMPTY BANKS {count['empty'] // 4}.", 1)
    for c in range(16):
        text(img, LM + c * (CW + GAP) + CW // 2 - 6, TM - 14, f"+{c:X}" if c else "+0", 2)
    for b in range(nb):
        x, y = LM + (b % 16) * (CW + GAP), TM + (b // 16) * (CH + GAP)
        if b % 16 == 0:
            text(img, 4, y + 11, f"{b:3d}", 2)
        for k in range(4):
            col = ci[kind[b * 4 + k]]
            for yy in range(y, y + CH):
                img[yy][x + k * (QW + 1):x + k * (QW + 1) + QW] = bytes([col]) * QW
            if kind[b * 4 + k] == "empty":      # (hatched, so that an empty bank shows on the white)
                for yy in range(y, y + CH):
                    for xx in range(x + k * (QW + 1), x + k * (QW + 1) + QW):
                        if (xx + yy) % 6 == 0:
                            img[yy][xx] = 3
        for xx in range(x - 1, x + CW + 1):     # (the bank's frame)
            img[y - 1][xx] = img[y + CH][xx] = 2
        for yy in range(y - 1, y + CH + 1):
            img[yy][x - 1] = img[yy][x + CW] = 2
        if b in labels:
            text(img, x + 2, y + 3, labels[b][:9], 1)
    print(f"{argv[1]}: {held} of {nb} banks hold data, {nb - held} empty")
    for i, (k, name, _) in enumerate(KINDS):
        kib = count[k] * 2
        line = f"{name}: {kib} KIB ({100 * kib / (len(rom) // 1024):.1f} %)"
        y = gy + i * 22
        for yy in range(y, y + 14):
            img[yy][LM:LM + 28] = bytes([ci[k]]) * 28
        for xx in range(LM - 1, LM + 29):
            img[y - 1][xx] = img[y + 14][xx] = 2
        for yy in range(y - 1, y + 15):
            img[yy][LM - 1] = img[yy][LM + 28] = 2
        text(img, LM + 40, y, line, 1, 2)
        print(f"  {k:6s} {kib:5d} KiB {100 * kib / (len(rom) // 1024):5.1f} %  {name.lower()}")
    if other:
        print("  outside every region (taken as fixed code): " + ", ".join(f"bank {q // 4} quarter {q % 4}" for q in other))
    n = png(Path(argv[4]), img, pal)
    print(f"{argv[4]}: {W}x{H}, {n} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
