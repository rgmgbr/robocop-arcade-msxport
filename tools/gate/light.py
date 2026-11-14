#!/usr/bin/env python3
"""light.py --labels BASE LIGHT...: the police car's light at a map's start, from the light probe's
logs (OUT/TAG_light.txt, tools/gate/probes.tcl p1_go: a line at each pass of the light's row loop,
props.asm anu5: "<time> sha <bank at A000h> ph <phase> hl <source> de <VRAM A13-A0> hi <A16-A14>
b <rows left> bytes <the AN_NB bytes the CPU sees at HL>").

The light's phases are FAR2's data (an_data38 for the V9938, an_data58 for the V9958: AN_PH phases of
AN_NR rows of AN_NB bytes; since map 2's look each map's car its own, an38_<map> and an58_<map>, anim.inc
by tools/mkrom.py). From test84 to test89 the loop read them with another bank at A000h and
wrote garbage, a few wrong pixels at the car that the standard frames never showed (the camera had
left). The gate, for every write of every log:
  - FAR2 is the bank at A000h (sha = FAR2_BANK);
  - HL is the phase's row in one of the tables, the same table through a log;
  - the bytes the CPU sees are the ROM's bytes there.
The light's frames themselves are checked by frames.py on the probe's dumps.

BASE: the ROM's path without its extension (its labels and the ROM beside it).
Prints a line a log, then "PASS|FAIL light: N writes ...".
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gatelib import PAGE, GateError, Labels, run_main, short, verdict  # noqa: E402


def run(lab: Labels, logs: list, gate: str = "light") -> tuple:
    rom = lab.rom()
    far2, far_at = lab("FAR2_BANK"), lab("FAR_AT")
    nr, nb, nph = lab("AN_NR"), lab("AN_NB"), lab("AN_PH")
    tables = {"an_data38": lab("an_data38", "far2"), "an_data58": lab("an_data58", "far2")}
    for m in range(2, 8):                   # (each map's car: msx/gameinit_far.asm an_tab)
        for v in ("38", "58"):
            if "an%s_%d" % (v, m) in lab.by.get("far2", {}):
                tables["an%s_%d" % (v, m)] = lab("an%s_%d" % (v, m), "far2")
    out, total, bad = [], 0, []
    for p in logs:
        if not os.path.exists(p):
            raise GateError("no light log %s" % p)
        n = 0
        used, faults = set(), []
        with open(p) as f:
            for line in f:
                w = line.split()
                if len(w) < 14 + nb or w[1] != "sha":
                    continue
                n += 1
                sha, ph, hl, rows = int(w[2]), int(w[4]), int(w[6], 16), int(w[12])
                seen = bytes(int(x, 16) for x in w[14:14 + nb])
                if sha != far2:
                    faults.append("%s: bank %d at A000h, not FAR2 (%d)" % (w[0], sha, far2))
                    continue
                t = next((name for name, at in tables.items()
                          if 0 <= ph < nph and hl == at + (ph * nr + nr - rows) * nb), None)
                if t is None:
                    faults.append("%s: HL %04X is not phase %d's row %d of a light's table (%s)" % (w[0], hl, ph, nr - rows, ", ".join(tables)))
                    continue
                used.add(t)
                want = rom[far2 * PAGE + hl - far_at:][:nb]
                if seen != want:
                    faults.append("%s: bytes %s, the ROM's %s" % (w[0], seen.hex(" "), want.hex(" ")))
        if len(used) > 1:
            faults.append("tables %s used" % ", ".join(sorted(used)))
        if not n:
            faults.append("no write logged")
        total += n
        out.append("%s: %d writes, %s, %d faults%s" % (short(p), n, "/".join(sorted(used)) or "-", len(faults),
                                                       "".join("\n    " + x for x in faults[:5])))
        bad += ["%s %s" % (short(p), x) for x in faults]
    text = "%d writes in %d logs, each with FAR2 at A000h and the ROM's bytes of its phase's row; %d faults" % (
        total, len(logs), len(bad))
    return total > 0 and not bad, gate, text, out


def main(argv: list) -> bool:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--labels", required=True)
    ap.add_argument("logs", nargs="+")
    a = ap.parse_args(argv)
    ok, gate, text, out = run(Labels(a.labels), a.logs)
    print("\n".join(out))
    verdict(ok, gate, text)
    return ok


if __name__ == "__main__":
    run_main("light", main)
