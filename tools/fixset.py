#!/usr/bin/env python3
"""Rebuilds the user's ROBOCOP set in the layout of MAME 0.289 (dataeast/dec0.cpp, set robocop).

Old (1996) dumps of the set hold the two bipolar PROMs at twice their size, under older names:
mb7116e.12c (1024 bytes) and mb7122e.17e (2048 bytes). Their data are 4-bit, and the first half
of each file is the whole PROM that MAME expects (same CRC-32 and SHA-1). Every other file is
copied as it is. Nothing is written unless every check passes; the source set is never changed
unless it is also the output.

usage: fixset.py <source set .zip> <output .zip>
"""
from __future__ import annotations

import hashlib
import os
import sys
import zipfile
import zlib

# MAME 0.289, set robocop, region "proms": name -> (old name, size, CRC-32, SHA-1)
PROMS = {
    "mb7116e_a-1.12c": ("mb7116e.12c", 512, 0x86E775F8, "e8dee3d56fb5ca0fd7f9ce05a84674abb139d008"),
    "mb7122e_a-2.17e": ("mb7122e.17e", 1024, 0xA5CDA23E, "d6c8534ae3c95b47a0701047fef67f15dd71f3fe"),
}


def rebuild(files: dict[str, bytes]) -> dict[str, bytes]:
    """Returns the set's files with the PROMs under MAME's names and sizes."""
    out = dict(files)
    for new, (old, size, crc, sha1) in PROMS.items():
        old_data = out.pop(old, None)
        data = out.get(new)
        if data is None:
            if old_data is None:
                raise ValueError(f"neither {new} nor {old} in the set")
            data = old_data[:size]
        if len(data) != size or zlib.crc32(data) != crc or hashlib.sha1(data).hexdigest() != sha1:
            raise ValueError(f"{new}: does not match MAME's dump")
        out[new] = data
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    src, dst = argv[1], argv[2]
    with zipfile.ZipFile(src) as z:
        files = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
    try:
        out = rebuild(files)
    except ValueError as e:
        print(f"{src}: {e}", file=sys.stderr)
        return 1
    tmp = dst + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for n in sorted(out):
            z.writestr(n, out[n])
    os.replace(tmp, dst)
    print(f"{dst}: {len(out)} files, {sum(map(len, out.values()))} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
