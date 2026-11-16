#!/usr/bin/env python3
"""Reads LAB 6's results from openMSX dumps (tools/lab6.tcl) and prints what its results page shows:
for each setting the probe's share for k = -6..+6 in both places ('-' no sample, '0' never, '1'-'9'
ninths, '*' always), the landing (the first k with a hit, the first k from which B is always in force)
and the counters (wrong bytes in the copies and the shown page, splits late and missed).
With --png PREFIX it also renders PREFIX_live.png, the live screen of setting 3 modelled from its dump
(tools/msxscreen.py: table A above the landing line, table B from it; the split not modelled), and
PREFIX_results.png, the results page.

usage: lab6res.py OUT [--png PREFIX]   (OUT as given to lab6_run)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msxscreen  # noqa: E402

SETS = [("NO", 176, 0, 0), ("FL", 176, 0, 0), ("SW", 176, 0, 0), ("SW", 176, 1, 0), ("SW", 176, 2, 0),
        ("SW", 176, 0, 1), ("SW", 176, 1, 1), ("SW", 176, 2, 1), ("SW", 128, 0, 0), ("SW", 152, 0, 0),
        ("SW", 191, 0, 0), ("SW", 196, 0, 0), ("SW", 197, 0, 0), ("SW", 198, 0, 0), ("RI", 199, 0, 0),
        ("RI", 207, 0, 0)]
R5_A = (0xDF, 0xD7)
R5_B = (0xF7, 0xFF)


def words(b, off, n):
    return [b[off + 2 * i] | b[off + 2 * i + 1] << 8 for i in range(n)]


def share(tot, hit):
    if tot == 0:
        return "-"
    if hit == 0:
        return "0"
    if hit == tot:
        return "*"
    return chr(ord("1") + 9 * hit // tot)


def landing(tot, hit):
    """(first k with a hit, first k from which every k always hit) or None."""
    first = next((k - 6 for k in range(13) if hit[k]), None)
    full = None
    for k in range(12, -1, -1):
        if tot[k] and hit[k] == tot[k]:
            full = k - 6
        else:
            break
    return first, full


def main(argv):
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    out = argv[1]
    st = Path(out + ".stats").read_bytes()
    va = Path(out + ".vars").read_bytes()
    print(f"VDP id {va[9]:02X}  runs {va[0] | va[1] << 8}  frames (last run) {va[60] | va[61] << 8}"
          f"  samples {va[138] | va[139] << 8}")
    print("NO   S DRK -6    0    +6 -6    0    +6 copy page late miss  landing k (any / always): 0 | 1")
    land3 = None
    for i, (kind, s, d, r) in enumerate(SETS):
        cols, lands = [], []
        for place in (0, 1):
            w = words(st, 104 * i + 52 * place, 26)
            tot, hit = w[0::2], w[1::2]
            cols.append("".join(share(t, h) for t, h in zip(tot, hit)))
            lands.append(landing(tot, hit))
        c = words(st, 0x800 + 8 * i, 4)
        if i == 2:
            land3 = lands[0][1]
        ls = " | ".join(f"{a}/{b}" for a, b in lands) if kind in ("SW", "RI") else "-"
        print(f"{i + 1:02d} {s:3d} {d}{'S' if r else '0'}{kind[0]} {cols[0]} {cols[1]} "
              f"{c[0]:5d} {c[1]:4d} {c[2]:4d} {c[3]:4d}  {ls}")
    firsts = va[112:132]
    for g, name in enumerate(("NONE", "FLIP", "SWITCH", "SOURCE")):
        r = firsts[5 * g:5 * g + 5]
        print(f"first wrong {name}: " + ("-" if r[0] == 0xFF else
              f"{r[0] & 1:X}{r[2]:02X}{r[1]:02X} {r[3]:02X}>{r[4]:02X}"))
    print(f"source page wrong bytes {va[62] | va[63] << 8}")
    if "--png" in argv:
        from PIL import Image
        pre = argv[argv.index("--png") + 1]
        lv = Path(out + "_live.vars").read_bytes()
        vram = Path(out + "_live.vram").read_bytes()
        regs = [int(v) for v in Path(out + "_live.regs").read_text().split()]
        pal = [int(v) for v in Path(out + "_live.pal").read_text().split()]
        cur = lv[16] & 1
        ra, rb = list(regs), list(regs)
        ra[5], rb[5] = R5_A[cur], R5_B[cur]
        w, h, rows_a = msxscreen.render(vram, ra, pal)
        _, _, rows_b = msxscreen.render(vram, rb, pal)
        L = 176 + (land3 if land3 is not None else 0)
        rows = rows_a[:L] + rows_b[L:]
        Image.frombytes("RGB", (w, h), b"".join(rows)).save(pre + "_live.png")
        print(f"{pre}_live.png: set {cur}, k {lv[24] - 6} place {lv[25]}, B from line {L}")
        vram = Path(out + "_res.vram").read_bytes()
        regs = [int(v) for v in Path(out + "_res.regs").read_text().split()]
        pal = [int(v) for v in Path(out + "_res.pal").read_text().split()]
        w, h, rows = msxscreen.render(vram, regs, pal)
        Image.frombytes("RGB", (w, h), b"".join(rows)).save(pre + "_results.png")
        print(f"{pre}_results.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
