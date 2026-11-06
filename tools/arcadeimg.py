#!/usr/bin/env python3
"""Builds the CPU images of the arcade set for REA/Ghidra and the other tools.

The layout is MAME 0.289's (dataeast/dec0.cpp, set robocop; docs/ARCADE_ANALYSIS.md):
- maincpu.bin (256 KiB): the MC68000 program. The ROMs come in even/odd pairs (16-bit bus): even
  bytes from ep05-4.11c and odd bytes from ep01-4.11b at 0, ep04-3 and ep00-3 at 0x20000.
  Open in REA as m68k, raw binary, at 0x0.
- audiocpu.bin (32 KiB): the R65C02 program, ep03-3, seen by that CPU at 0x8000..0xFFFF.
  Open in REA as 6502, raw binary, at 0x8000.
- sub.bin (512 bytes): the HuC6280 PROM en_24_mb7124e.a2, physical 0x1E00..0x1FFF. After a reset
  (MPR7 = 0) the CPU sees it at logical 0xFE00..0xFFFF, vectors included.

usage: arcadeimg.py <set .zip> <output directory>
"""
from __future__ import annotations

import sys
import zipfile
from pathlib import Path

MAIN_PAIRS = (("ep05-4.11c", "ep01-4.11b"), ("ep04-3", "ep00-3"))  # (even, odd), 0x20000 apart
AUDIO = "ep03-3"
SUB = "en_24_mb7124e.a2"


def interleave(even: bytes, odd: bytes) -> bytes:
    """Merges the even-byte and odd-byte ROMs of a 16-bit bus into one big-endian image."""
    if len(even) != len(odd):
        raise ValueError("even and odd ROMs differ in size")
    out = bytearray(2 * len(even))
    out[0::2] = even
    out[1::2] = odd
    return bytes(out)


def build(files: dict[str, bytes]) -> dict[str, bytes]:
    main = b"".join(interleave(files[e], files[o]) for e, o in MAIN_PAIRS)
    return {"maincpu.bin": main, "audiocpu.bin": files[AUDIO], "sub.bin": files[SUB]}


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    with zipfile.ZipFile(argv[1]) as z:
        files = {n: z.read(n) for n in z.namelist()}
    out = Path(argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for name, data in build(files).items():
        (out / name).write_bytes(data)
        print(f"{out / name}: {len(data)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
