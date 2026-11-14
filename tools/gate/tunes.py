#!/usr/bin/env python3
"""tunes.py [--expect MAP:TUNE,...] [--map N] MUS...: each map's tune, from the runs' logs of the tunes
asked (OUT/TAG_mus.txt, tools/gate/gate.tcl gt_mus_on: "<time> A <request> map <map> round <round>" at
each entry of the sound bank's mus_cmd; a request under 128 is a tune, 254 the fade, 255 the stop).

The gate: in every log, the first tune asked while a map (1-7) is the one played is that map's tune;
and each log of a scene (report.py gives each its scene's map, --map N by hand) holds a tune asked on
its scene's map: a scene that never reached its map, or whose map asked no tune, fails.
By default the arcade's stage_tune_table as the MSX's numbers (tools/mkrom.py st_tune,
tools/msxmusic.py): maps 1, 3 and 5 tune 1 ($33), maps 2, 4 and 6 tune 6 ($35), map 7 tune 7 ($37).
The requests after it (the fade and ED-209's tune, a game over's, the front's) are listed, not judged.

Prints each log's requests (time:request@map), then "PASS|FAIL tunes: map 1: 1 (N runs); ...".
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gatelib import GateError, run_main, short, verdict  # noqa: E402

ARCADE = {1: 1, 2: 6, 3: 1, 4: 6, 5: 1, 6: 6, 7: 7}


def requests(path: str) -> list:
    """[(time, request, map, round)]"""
    if not os.path.exists(path):
        raise GateError("no log of the tunes %s" % path)
    out = []
    with open(path) as f:
        for line in f:
            p = line.split()
            if len(p) == 7 and p[1] == "A":
                out.append((float(p[0]), int(p[2]), int(p[4]), int(p[6])))
    return out


def run(logs: list, expect: dict | None = None, gate: str = "tunes", maps: dict | None = None) -> tuple:
    """maps: {log: the map its scene shows}"""
    expect = expect or ARCADE
    out, seen, wrong = [], {}, []
    for p in logs:
        rq = requests(p)
        first = {}
        for _, a, m, _ in rq:
            if 1 <= m <= 7 and a < 128:
                first.setdefault(m, a)
        want = (maps or {}).get(p)
        if want is not None and want not in first:
            wrong.append("%s: no tune asked on map %d, the scene's (maps with a tune: %s)" % (
                short(p), want, ",".join(str(m) for m in sorted(first)) or "none"))
        out.append("%s: %s" % (short(p), " ".join("%.1f:%d@%d" % (t, a, m) for t, a, m, _ in rq)))
        for m, a in sorted(first.items()):
            seen.setdefault(m, {}).setdefault(a, []).append(short(p))
            if expect.get(m) != a:
                wrong.append("%s: map %d asked tune %d, not %s" % (short(p), m, a, expect.get(m)))
    out += wrong
    text = ("; ".join(wrong[:3]) + "; " if wrong else "") + "; ".join("map %d: %s" % (m, ", ".join("%d (%d runs)" % (a, len(l)) for a, l in sorted(seen[m].items())))
                     for m in sorted(seen)) or "no tune asked in a map"
    return bool(seen) and not wrong, gate, "%s; %d logs" % (text, len(logs)), out


def main(argv: list) -> bool:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--expect", help="MAP:TUNE,... in place of the arcade's table")
    ap.add_argument("--map", type=int, help="the map each log's scene shows")
    ap.add_argument("logs", nargs="+")
    a = ap.parse_args(argv)
    expect = {int(k): int(v) for k, v in (kv.split(":") for kv in a.expect.split(","))} if a.expect else None
    ok, gate, text, out = run(a.logs, expect, maps={p: a.map for p in a.logs} if a.map else None)
    print("\n".join(out))
    verdict(ok, gate, text)
    return ok


if __name__ == "__main__":
    run_main("tunes", main)
