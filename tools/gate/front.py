#!/usr/bin/env python3
"""front.py [--ref REF] [--save REF] [--ref-dumps DIR] [--still S,...] --run TAG DUMP... [--run ...]

The front (the title and the attract cycle; frozen by the user's order): the dumps a run with no key
made at fixed seconds (tools/gate/probes.tcl fr_go: OUT/dumps/TAG_<s>.*), each compared byte for byte
with the reference's dump of the same run and second (test92's: tools/gate/ref_test92.tsv rows
"front <TAG> <s> vram=<hash> pic=<hash>"):
  - vram, at every moment: VRAM's shown area, the lines of the page the display shows from R#23 (212
    or 192, as R#9 says; both pages of the V9958's SP2 pair), with the registers that choose it (R#1's
    display bit, R#2, R#9, R#18, R#23, R#25-R#27); with the display off, nothing else;
  - pic, at the still moments (--still: the title, its palette fixed; elsewhere the attract cycles its
    colours every VBL): also the sprite tables while the sprites are on, the palette, the display's
    registers (R#0-R#2, R#5-R#11, R#18, R#23, R#25-R#27) and the picture tools/msxscreen.py renders
    from them (openMSX's logic: the sprites, the scroll, the mask, the border).
Each is a SHA-256 (its first 16 hex digits). The moments lie inside phases where VRAM's shown area
holds for 1.5 s or more on the five machines (test92), so a moment is the same picture from run to run
even if the front's timing moved by a frame or two. A moment whose dump is missing, or whose hashes are
not the reference's, fails; a moment the reference has no row for fails. With --ref-dumps DIR (the
reference run's dumps folder) a moment that differs is rendered beside the reference's: the pixels that
differ, counted and boxed.

DUMP: a dump's prefix (OUT/dumps/e_fr_035); its second is the name's last part. --save writes this
run's hashes as the reference rows (from a run whose front is the frozen one).

Prints a line a moment, then "PASS|FAIL front: ...".
"""
from __future__ import annotations

import argparse
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gatelib import REPO, GateError, ref_load, ref_save, run_main, verdict  # noqa: E402

sys.path.insert(0, os.path.join(REPO, "tools"))
from msxscreen import render  # noqa: E402

DISPLAY_REGS = (0, 1, 2, 5, 6, 7, 8, 9, 10, 11, 18, 23, 25, 26, 27)
AREA_REGS = (1, 2, 9, 18, 23, 25, 26, 27)          # (those that choose the area shown)
PAGE_BYTES = 0x8000                 # a SCREEN 5 page: 256 lines of 128 bytes


def read_dump(prefix: str) -> tuple:
    for ext in (".vram", ".regs", ".pal"):
        if not os.path.exists(prefix + ext):
            raise FileNotFoundError(prefix + ext)
    with open(prefix + ".vram", "rb") as f:
        vram = f.read()
    with open(prefix + ".regs") as f:
        regs = [int(v) for v in f.read().split()]
    with open(prefix + ".pal") as f:
        pal = [int(v) for v in f.read().split()]
    return vram, regs, pal


def shown(vram: bytes, regs: list, pal: list) -> tuple:
    """(VRAM's shown area with the registers that choose it, the whole picture's bytes: the area, the
    sprite tables, the palette, the display's registers and the rendered picture)"""
    if not regs[1] & 0x40:                      # (the display off: only the border is shown)
        b = regs[7] & 15
        return b"off", b"off" + bytes([b]) + bytes(pal[2 * b:2 * b + 2])
    lines = 212 if regs[9] & 0x80 else 192
    page = (regs[2] >> 5) & 3
    pages = [page & 2, (page & 2) | 1] if regs[25] & 1 and page & 1 else [page]
    area = bytearray()
    for y in range(lines):
        ly = (regs[23] + y) & 255
        for pg in pages:
            area += vram[pg * PAGE_BYTES + ly * 128:pg * PAGE_BYTES + ly * 128 + 128]
    area += bytes(regs[i] & 255 for i in AREA_REGS)
    whole = bytearray(area)
    if not regs[8] & 2:                         # (the sprites on: their tables)
        sat = ((regs[11] << 15) | (regs[5] << 7)) & 0x1FC00
        pat = (regs[6] << 11) & 0x1F800
        whole += vram[sat:sat + 640] + vram[pat:pat + 2048]
    whole += bytes(pal[:32]) + bytes(regs[i] & 255 for i in DISPLAY_REGS)
    w, h, rows = render(vram, regs, pal)
    return bytes(area), bytes(whole) + b"".join(rows)


def picture(vram: bytes, regs: list, pal: list) -> bytes:
    if not regs[1] & 0x40:
        return bytes(pal[2 * (regs[7] & 15):2 * (regs[7] & 15) + 2]) * (256 * 212)
    return b"".join(render(vram, regs, pal)[2])


def digest(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:16]


def second(prefix: str) -> str:
    return "%g" % float(os.path.basename(prefix).rsplit("_", 1)[-1])


def diff_note(prefix: str, ref_prefix: str) -> str:
    """The pixels that differ between a dump's picture and the reference's, with their box."""
    if not os.path.exists(ref_prefix + ".vram"):
        return "no reference dump %s to show where" % os.path.basename(ref_prefix)
    a = picture(*read_dump(prefix))
    b = picture(*read_dump(ref_prefix))
    if len(a) != len(b):
        return "the pictures' sizes differ (%d, %d bytes)" % (len(a), len(b))
    px = [i // 3 for i in range(0, len(a), 3) if a[i:i + 3] != b[i:i + 3]]
    if not px:
        return "the picture is the same, the VRAM shown or a register is not"
    xs, ys = [p % 256 for p in px], [p // 256 for p in px]
    return "%d pixels differ, x %d-%d, y %d-%d" % (len(px), min(xs), max(xs), min(ys), max(ys))


def run(runs: list, ref: str | None = None, save: str | None = None, ref_dumps: str | None = None,
        gate: str = "front") -> tuple:
    """runs: [(tag, [dump prefix, ...][, the still seconds: their whole picture compared too])]"""
    refd = ref_load(ref) if ref else {}
    out, rows, bad, n = [], [], [], 0
    for r_ in runs:
        tag, prefixes = r_[:2]
        still = {"%g" % float(x) for x in (r_[2] if len(r_) > 2 else [])}
        for p in prefixes:
            n += 1
            s = second(p)
            try:
                v, pic = shown(*read_dump(p))
            except FileNotFoundError as e:
                out.append("%s %s s: no dump (%s)" % (tag, s, os.path.basename(str(e))))
                bad.append("%s %s s: no dump" % (tag, s))
                continue
            hv, hp = digest(v), digest(pic)
            rows.append((tag, s, {"vram": hv, "pic": hp}))
            line = "%-6s %6s s: vram %s pic %s%s" % (tag, s, hv, hp, " (still: the whole picture compared)" if s in still else "")
            if ref:
                r = refd.get((gate, tag, s))
                if r is None:
                    line += " | no reference row"
                    bad.append("%s %s s: no reference row" % (tag, s))
                elif r.get("vram") != hv or (s in still and r.get("pic") != hp):
                    what = " and ".join(x for x, c in (("VRAM's shown area", r.get("vram") != hv),
                                                       ("the picture, its palette or registers", s in still and r.get("pic") != hp)) if c)
                    note = diff_note(p, os.path.join(ref_dumps, os.path.basename(p))) if ref_dumps else "reference vram %s pic %s" % (
                        r.get("vram"), r.get("pic"))
                    line += " | NOT THE REFERENCE'S: %s (%s)" % (what, note)
                    bad.append("%s %s s: %s not the reference's (%s)" % (tag, s, what, note))
                else:
                    line += " | the reference's"
            out.append(line)
    if save:
        ref_save(save, gate, rows)
    if not ref:
        ok = bool(save) and bool(rows) and not bad
        text = "%d moments in %d runs%s" % (n, len(runs), "; saved as the reference %s" % os.path.basename(save) if save
                                             else "; no reference to judge them (--ref)")
        if bad:
            text += "; " + "; ".join(bad[:4])
    else:
        ok = n > 0 and not bad
        text = "%d moments in %d runs against %s: %s" % (n, len(runs), os.path.basename(ref),
                                                       "each the reference's byte for byte" if not bad else "; ".join(bad[:4]))
    return ok, gate, text, out


def main(argv: list) -> bool:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ref")
    ap.add_argument("--save")
    ap.add_argument("--ref-dumps")
    ap.add_argument("--still", default="", help="S,...: the still seconds (the whole picture compared)")
    ap.add_argument("--run", nargs="+", action="append", required=True, metavar="TAG DUMP")
    a = ap.parse_args(argv)
    runs = []
    for r in a.run:
        if len(r) < 2:
            raise GateError("--run TAG DUMP...")
        runs.append((r[0], [d[:-5] if d.endswith(".vram") else d for d in r[1:]], [x for x in a.still.split(",") if x]))
    ok, gate, text, out = run(runs, a.ref, a.save, a.ref_dumps)
    print("\n".join(out))
    verdict(ok, gate, text)
    return ok


if __name__ == "__main__":
    run_main("front", main)
