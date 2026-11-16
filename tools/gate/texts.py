#!/usr/bin/env python3
"""texts.py --labels BASE DUMP...: PLAYER 1 READY? on every map looks as on map 1 (map 2's look,
2026-11-14: the texts' look is frozen; their edge, entry 11, is map 1's dark green while they show on
black, msx/far4.asm x_tx_on).

The dumps are the cheat chain's READY? dumps (tools/gate/cheat.tcl ch_rdy: OUT/dumps/<tag>_rdy<n>, at
x_st_open's start + 0.6 s), the rounds in order: map 1 first. Each one's display lines 0-199
(tools/msxscreen.py's picture: the texts on black; the vertical maps' strip under them is not
compared) must equal, RGB pixel for pixel, the same run's first dump, which must be map 1's and hold
the texts (pixels other than black), and a run must reach a map of maps 2-7's set
(tools/convsets.py BUILT). Every dump's entry 11, the texts' edge, must be main's dark green under the
default grade (tools/convsets.py TX_EDGE: map 1's palette R3, cf3a, made it 344 there; msx/far4.asm x_tx_on). The map comes from each dump's RAM (st_map, by the label).

BASE: the ROM's path without its extension (its labels beside it).
Prints a line a dump, then "PASS|FAIL texts: ...".
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gatelib import REPO, GateError, Labels, run_main, verdict  # noqa: E402
sys.path.insert(0, os.path.join(REPO, "tools"))
import convsets  # noqa: E402
from msxscreen import render  # noqa: E402

PLAY_H = 200


def edge_of(prefix: str) -> tuple:
    """The dump's entry 11 (the texts' edge) as the VDP holds it, and the frozen one under the default grade."""
    from msxgrade import DEFAULT, grade_pal
    with open(prefix + ".pal") as f:
        pv = [int(x) for x in f.read().split()]
    return tuple(pv[22:24]), tuple(grade_pal(convsets.tx_edge_pair(), DEFAULT))


def picture(prefix: str) -> bytes:
    """The display lines 0-199 as RGB bytes."""
    for ext in (".vram", ".regs", ".pal"):
        if not os.path.exists(prefix + ext):
            raise GateError("no %s%s" % (os.path.basename(prefix), ext))
    with open(prefix + ".vram", "rb") as f:
        vram = f.read()
    with open(prefix + ".regs") as f:
        regs = [int(v) for v in f.read().split()]
    with open(prefix + ".pal") as f:
        pal = [int(v) for v in f.read().split()]
    w, h, rows = render(vram, regs, pal)
    return b"".join(rows[:PLAY_H])


def run(lab: Labels, dumps: list, gate: str = "texts") -> tuple:
    runs = defaultdict(list)
    for d in dumps:
        p = d[:-5] if d.endswith(".vram") else d
        m = re.fullmatch(r"(.+)_rdy(\d+)", os.path.basename(p))
        if not m:
            raise GateError("%s is not a READY? dump (<tag>_rdy<n>)" % os.path.basename(p))
        runs[m.group(1)].append((int(m.group(2)), p))
    out, faults, n = [], [], 0
    for tag, ds in sorted(runs.items()):
        ds.sort()
        ref = None
        maps = []
        for k, p in ds:
            with open(p + ".ram", "rb") as f:
                mp = f.read()[lab("st_map") - lab("VARS")]
            maps.append(mp)
            pic = picture(p)
            have, want = edge_of(p)
            if have != want:
                faults.append("%s (map %d): the texts' edge (entry 11) %d,%d, not main's %d,%d" % (
                    os.path.basename(p), mp, have[0], have[1], want[0], want[1]))
            if ref is None:
                ref = pic
                lit = sum(1 for i in range(0, len(pic), 3) if pic[i:i + 3] != b"\0\0\0")
                note = "the reference: %d pixels lit" % lit
                if mp != 1:
                    faults.append("%s: its first READY? on map %d, not map 1" % (os.path.basename(p), mp))
                if not lit:
                    faults.append("%s: no text" % os.path.basename(p))
            else:
                diff = sum(1 for i in range(0, len(pic), 3) if pic[i:i + 3] != ref[i:i + 3])
                note = "%d pixels differ from map 1's" % diff
                n += 1
                if diff:
                    faults.append("%s (map %d): %d pixels" % (os.path.basename(p), mp, diff))
            out.append("%s: map %d, %s" % (os.path.basename(p), mp, note))
        if not set(maps) & set(convsets.BUILT):
            faults.append("%s: no READY? on a map of maps 2-7's set (%s)" % (tag, ",".join(map(str, convsets.BUILT))))
    text = "%d READY? pictures of other rounds equal map 1's in %d runs; %d faults%s" % (
        n, len(runs), len(faults), (": " + "; ".join(faults[:3])) if faults else "")
    return bool(runs) and n > 0 and not faults, gate, text, out


def main(argv: list) -> bool:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--labels", required=True)
    ap.add_argument("dumps", nargs="+")
    a = ap.parse_args(argv)
    ok, gate, text, out = run(Labels(a.labels), a.dumps)
    print("\n".join(out))
    verdict(ok, gate, text)
    return ok


if __name__ == "__main__":
    run_main("texts", main)
