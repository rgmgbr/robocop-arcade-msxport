#!/usr/bin/env python3
"""Builds the VRAM lab (msx/lab.asm): a 128 KiB Konami SCC MegaROM for real machines.

Layout (8 KiB banks): banks 0-1 the code at 4000h-7FFFh; bank 2 the CPU tests' pattern,
f(i) = ((i & 255) + 3 * (i >> 8)) xor 55h for i = 0..8191 (the code checks the first 2 KiB
against the same formula); banks 3-15 FFh.

Usage: mklab.py OUT.rom  (writes OUT.rom and OUT.labels)
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANK = 8192


def main(argv):
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    out = Path(argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    code = out.with_suffix(".code.bin")
    labels = out.with_suffix(".labels")
    r = subprocess.run(["z80asm", "-I", str(ROOT / "msx"), "-o", str(code), "--label=" + str(labels),
                        str(ROOT / "msx" / "lab.asm")], capture_output=True, text=True)
    if r.returncode or not code.exists():
        print(r.stdout + r.stderr, file=sys.stderr)
        return 1
    blob = code.read_bytes()
    if len(blob) != 2 * BANK:
        print(f"lab code is {len(blob)} bytes, not 16 KiB", file=sys.stderr)
        return 1
    pattern = bytes((((i & 255) + 3 * (i >> 8)) & 255) ^ 0x55 for i in range(BANK))
    rom = blob + pattern + b"\xff" * (13 * BANK)
    out.write_bytes(rom)
    print(f"{out}: {len(rom)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
