#!/usr/bin/env python3
"""palseq.py [--conv DIR] LOG...: every palette write of raster timing logs (tools/gate/tl.tcl's P
tokens) against the palette of the map shown then (map 2's look, 2026-11-14: each map its own palette).

A write is the HUD strip's when it lands inside the split's band: from the split's FH interrupt (an H
at display line 195-199) to the strip's first glyph line (203) of the same frame (the Z80's split
writes them with the display off, lines 199-202; the R800's after its display on, or with none on maps
1 and 5, lines 201-203); its value must be tools/msxhud.py's hud_palette (entries 8-15). Every other write is the play field's (the VBL's 8-15,
the R800's 0-7, a set-up's 16 with the display off): its value must be the palette of the map of its
frame (the V line's M<map>), as the build shows it: tools/convsets.py's set for that map (stage 1's,
or build/conv/m27's for the maps BUILT), its .show.pal or .pal under the default grade
(tools/msxgrade.py); entry 11 may also be the texts' edge (READY?, PLAYER 1 and GAME OVER keep main's dark
green 010 on every map, tools/convsets.py TX_EDGE: msx/far4.asm x_tx_on). While the texts between the rounds hold
the palette (the VBLs tl.tcl marks T1: the clear's text, the next round's intro and its READY?, msx/rtext.asm),
their entries may also hold their own colours, exactly: RT_W the white and RT_R BONUS's red, as the converter
wrote them (DIR/rounds.inc, tools/msxfront.py rounds; none accepted without it). A write of another map's colour,
a frame mixing two maps' palettes, the texts' colours outside the texts, or the HUD's colours in the play field
fail. The log's first frame is left out (partial: its VBL's writes were not logged); a write after the last V
has no map. The grade is the default one (no key 1-3 in the gate's runs).

DIR: build/conv of this checkout, else the build tree tools/labrom.sh linked (.labbuild/conv).

Prints a line a log, then "PASS|FAIL palseq: ...".
"""
from __future__ import annotations

import argparse
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gatelib import REPO, GateError, run_main, short, tl_events, tl_maps, tl_pos, tl_texts, verdict  # noqa: E402
sys.path.insert(0, os.path.join(REPO, "tools"))
import convsets  # noqa: E402
import msxhud  # noqa: E402
from msxgrade import DEFAULT, grade_pal  # noqa: E402
TX_EDGE_SHOWN = grade_pal(convsets.tx_edge_pair(), DEFAULT)   # the texts' edge as shown (entry 11)

SPLIT_FH = (195, 199)               # the split's FH: the end of display line 197 (the R800's: 195)
BAND = (199, 203)                   # its colours' lines: before the strip's first glyph line (203)


def conv_dir(given: str | None) -> str:
    for d in ([given] if given else [os.path.join(REPO, "build", "conv"), os.path.join(REPO, ".labbuild", "conv")]):
        if os.path.isdir(d):
            return os.path.abspath(d)
    raise GateError("no conv folder (--conv DIR: the converters' outputs, build/conv)")


def map_palette(conv: str, m: int) -> bytes:
    """Map m's 16 colours as the build shows them, under the default grade."""
    st = convsets.files(conv, m)["stage"]
    show = st.with_suffix(".show.pal")
    path = show if show.exists() else st.with_suffix(".pal")
    if not path.exists():
        raise GateError("map %d: no palette %s" % (m, path))
    return grade_pal(path.read_bytes(), DEFAULT)


def text_colours(conv: str) -> dict:
    """{entry: (rb, g)}: the texts' white and red as tools/msxfront.py wrote them (conv/rounds.inc's RT_W,
    RT_WRB, RT_WG, RT_R, RT_RRB, RT_RG); {} without rounds.inc (a build before b6g: no texts)."""
    path = os.path.join(conv, "rounds.inc")
    if not os.path.exists(path):
        return {}
    v = {}
    with open(path) as f:
        for line in f:
            p = line.split(";")[0].split()
            if len(p) == 3 and p[1] == "equ" and p[0].startswith("RT_") and p[0].endswith(":"):
                t = p[2].lower()
                v[p[0][:-1]] = int(t[:-1], 16) if t.endswith("h") else int(t)
    try:
        return {v["RT_W"]: (v["RT_WRB"], v["RT_WG"]), v["RT_R"]: (v["RT_RRB"], v["RT_RG"])}
    except KeyError as e:
        raise GateError("%s has no %s" % (path, e))


def analyse(path: str, conv: str, pals: dict) -> tuple:
    """(Counter of writes by kind, [faults])"""
    evs, v0, period, _ = tl_events(path)
    evs.sort(key=lambda e: e[6])
    maps = tl_maps(path)
    texts = {tl_pos(t, v0, period)[0] for t in tl_texts(path)}     # (the frames those VBLs start, as the events')
    if "texts" not in pals:
        pals["texts"] = text_colours(conv)
    hud = msxhud.hud_palette()
    c, bad = Counter(), []
    band = None                         # (the frame of the split's band now open)
    for k, ln, x, kind, num, val, t in evs:
        if kind == "H" and SPLIT_FH[0] <= ln <= SPLIT_FH[1]:
            band = k
            continue
        if kind != "P" or k < 1:            # (the log's first frame is partial: its VBL not logged)
            continue
        rb, g = (int(v) for v in val.split(","))
        e = num
        if band == k and BAND[0] <= ln <= BAND[1]:    # the strip's colours
            want = hud[2 * (e - 8):2 * (e - 8) + 2] if 8 <= e <= 15 else None
            if want is not None and bytes((rb, g)) == want:
                c["the HUD's"] += 1
            else:
                bad.append("frame %d line %d: P%d=%d,%d in the split's band, not the HUD's" % (k, ln, e, rb, g))
            continue
        if k >= len(maps) or maps[k] is None:
            c["no map"] += 1
            continue
        m = maps[k]
        if m not in pals:
            pals[m] = map_palette(conv, m)
        ok = bytes((rb, g)) == pals[m][2 * e:2 * e + 2] or (e == 11 and bytes((rb, g)) == TX_EDGE_SHOWN)
        if ok:
            c["map %d's" % m] += 1
        elif k in texts and pals["texts"].get(e) == (rb, g):
            c["the texts'"] += 1
        else:
            bad.append("frame %d (map %d) line %d: P%d=%d,%d, not map %d's %d,%d%s" % (
                k, m, ln, e, rb, g, m, pals[m][2 * e], pals[m][2 * e + 1],
                " nor the texts' edge" if e == 11 else ""))
    return c, bad


def run(logs: list, conv: str | None = None, gate: str = "palseq") -> tuple:
    conv = conv_dir(conv)
    pals, tot, out, faults, nbad = {}, Counter(), [], [], 0
    for p in logs:
        c, bad = analyse(p, conv, pals)
        tot.update(c)
        nbad += len(bad)
        out.append("%s: %s%s" % (short(p), ", ".join("%s %d" % kv for kv in sorted(c.items())),
                                 "; %d wrong: %s" % (len(bad), "; ".join(bad[:3])) if bad else ""))
        faults += ["%s: %s" % (short(p), b) for b in bad[:2]]
    n = sum(v for k, v in tot.items() if k != "no map")
    text = "%d palette writes in %d logs as their map's or the HUD's (%s), %d wrong" % (
        n, len(logs), ", ".join("%s %d" % kv for kv in sorted(tot.items())), nbad)
    if faults:
        text += ": " + "; ".join(faults[:3])
    return bool(logs) and n > 0 and not nbad, gate, text, out


def main(argv: list) -> bool:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--conv")
    ap.add_argument("logs", nargs="+")
    a = ap.parse_args(argv)
    ok, gate, text, out = run(a.logs, a.conv)
    print("\n".join(out))
    verdict(ok, gate, text)
    return ok


if __name__ == "__main__":
    run_main("palseq", main)
