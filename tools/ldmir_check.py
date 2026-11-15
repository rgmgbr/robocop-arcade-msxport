#!/usr/bin/env python3
"""ldmir_check.py LABELS BLOB DUMP_PREFIX ...: lab 96's check of the line loader (F5's a10, docs/F5_DESIGN.md
2.4): a mover's set loaded mirrored into its band (msx/bikevdp.asm ld_mir, through ldtab's nibble swap)
against its model.

Lab 96 (LAB=96, never shipped) loads every motorcycle set mirrored in maps 2-7. Each dump (the gate's
dumps/TAG_<s>: .vram, .ram for E000h-E9FFh, .ramf for F200h-F23Fh) with a set in the band (bk_set, BKR+1,
not FFh) on a map but 1 is checked: every slab of the set (BLOB: the blob of the map's bike, a bank of
8 KB a set and facing, tools/msxbike.py's table) must lie at its VRAM rectangle (the home's band vm_by +
its y, its x) as the slab's rows with their bytes in the other order and each byte's nibbles swapped
(pixel p of a row of w at w - 1 - p). LABELS: the lab ROM's .labels (vm_by, st_one, BKR, GNR).

Prints a line a dump (the set, its slabs and bytes, the bytes that differ) and ends with
"PASS ldmir: ..." or "FAIL ldmir: ...".
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

BANK = 8192


def labels(path: str) -> dict:
    """The ROM's labels: its .labels and every bank's beside it (BKR is FAR5's)."""
    out = {}
    base = Path(path)
    for f in [base] + sorted(base.parent.glob(base.stem + ".*.labels")):
        for line in f.read_text().splitlines():
            m = re.match(r"(\S+):\s+equ \$([0-9a-fA-F]+)", line)
            if m:
                out.setdefault(m.group(1), int(m.group(2), 16))
    return out


def mirror(row: bytes) -> bytes:
    return bytes(((b << 4) | (b >> 4)) & 255 for b in reversed(row))


def main(argv: list[str]) -> int:
    if len(argv) < 4:
        print(__doc__.strip().splitlines()[0], file=sys.stderr)
        return 2
    lab = labels(argv[1])
    blob = Path(argv[2]).read_bytes()
    checked = bad_dumps = bytes_n = 0
    for prefix in argv[3:]:
        ram = Path(prefix + ".ram").read_bytes()
        ramf = Path(prefix + ".ramf").read_bytes()
        vram = Path(prefix + ".vram").read_bytes()
        if ram[lab["st_one"] - 0xE000]:
            continue                                    # (map 1: never mirrored)
        bset = ramf[lab["BKR"] + 1 - lab["GNR"]]
        if bset == 0xFF:
            continue
        vm_by = ram[lab["vm_by"] - 0xE000] | ram[lab["vm_by"] + 1 - 0xE000] << 8
        bank = blob[bset * BANK:(bset + 1) * BANK]
        off, n = bank[1] | bank[2] << 8, bank[5]
        ptr, diff, nb = off, 0, 0
        for k in range(n):
            bx, by, w, h = bank[6 + 8 * k], bank[7 + 8 * k] | bank[8 + 8 * k] << 8, bank[9 + 8 * k], bank[10 + 8 * k]
            for r in range(h):
                row = bank[ptr:ptr + w // 2]
                ptr += w // 2
                a = (vm_by + by + r) * 128 + bx // 2
                got = vram[a:a + w // 2]
                diff += sum(1 for x, y in zip(got, mirror(row)) if x != y)
                nb += w // 2
        checked += 1
        bytes_n += nb
        bad_dumps += diff > 0
        print(f"{Path(prefix).name}: set {bset >> 1} facing {bset & 1}, {n} slabs, {nb} bytes in the band at "
              f"line {vm_by}: {diff} differ")
    ok = checked > 0 and bad_dumps == 0
    print(f"{'PASS' if ok else 'FAIL'} ldmir: {checked} dumps with a set in the band, {bytes_n} bytes against "
          f"the model, {bad_dumps} dumps differ")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
