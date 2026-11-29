#!/usr/bin/env python3
"""gap3.py --labels BASE LOG...: the Hotbit's rule in raster timing logs (tools/gate/tl.tcl): after a
read of S#1 that may take FH, no port 99h write for 21 us and no register byte for 29 us.

A real V9938 (the user's Hotbit, robocop2) lost VDP writes made right after the S#1 read that
acknowledged a line interrupt; openMSX does not model it. For every S#1 read of the log: the gaps to
the next port 99h pair, its first byte (w) and its register byte (W), in us, by the IN's PC (named by
the labels) and by whether an FH IRQ rose since the last S#1 read (the read then takes FH; openMSX
gives a read watchpoint no value, so this is the proxy, exact while IE1 is on).

The gate: every S#1 read has w >= 21 us and W >= 29 us, with one exemption by the labels: a read
before the interrupt routine's FH branch (ISR_RAM, FAR2's isr_rom to is_gapx) with no FH risen since
the last S#1 read. That is the VBL entering the routine: R#19's line is passed, the read cannot take
FH, and its "no FH" way writes R#15 at once. A short gap anywhere else fails, FH risen or not: a read
that took no FH in this run may take one in another.
With a Z80 turbo (TRB1: msx/cold_far.asm x_tb_isr, the build's TB_RAM) the routine is entered through the split's
stub in TB_RAM (tbs_sp: the standard clock, R#15 = 1, the same read of S#1, then jp ISR_RAM+11): its read is the
VBL's entry read moved there, exempt the same way (TB_RAM to TB_RAM + tbs_sw - tb_stubs, no FH; TRB1b). The stubs'
labels come from the labels file that has tb_stubs and tbs_sw; a build with TB_RAM and without them fails.

BASE: the ROM's path without its extension (its labels beside it).
Prints a line a (log, PC, FH) group, then "PASS|FAIL gap3: ... least w/W ... us".
"""
from __future__ import annotations

import argparse
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gatelib import LABEL, TPU, GateError, Labels, run_main, short, tl_frames, verdict, tl_map_fault  # noqa: E402

W_MIN, WW_MIN = 21.0, 29.0          # us: the Hotbit's rule (robocop2)


def next_pair(evs: list, j: int) -> tuple:
    """The times of the w and W after the read at j (None when another read comes first)."""
    w = ww = None
    for e in evs[j + 1:]:
        if e[0] == "S":
            break
        if e[0] == "w" and w is None:
            w = e[3]
        elif e[0] == "W" and w is not None:
            ww = e[3]
            break
    return w, ww


def groups(path: str) -> dict:
    """{(PC, FH risen since the last S#1 read): [(w us or None, W us or None), ...]}"""
    evs = [e for _, fr in tl_frames(path) for e in fr]
    out, fh = {}, False
    for j, e in enumerate(evs):
        if e[0] == "H":
            fh = True
        elif e[0] == "S" and e[1] == 1:
            w, ww = next_pair(evs, j)
            out.setdefault((e[2], fh), []).append(((w - e[3]) / TPU if w else None, (ww - e[3]) / TPU if ww else None))
            fh = False
    return out


def entries(lab: Labels) -> list:
    """The VBL's entry reads' places [(from, to)]: the split's routine in ISR_RAM and, in a build with the Z80
    turbo's stubs, the split's stub in TB_RAM (tbs_sp)."""
    out = [(lab("ISR_RAM"), lab("ISR_RAM") + lab("is_gapx", "far2") - lab("isr_rom", "far2"))]
    if "TB_RAM" in lab.by["main"]:
        for path in sorted(glob.glob(glob.escape(lab.base) + ".*.labels")):
            d = {}
            with open(path) as f:
                for line in f:
                    m = LABEL.match(line)
                    if m and m.group(1) in ("tb_stubs", "tbs_sw"):
                        d[m.group(1)] = int(m.group(2), 16)
            if len(d) == 2:
                out.append((lab("TB_RAM"), lab("TB_RAM") + d["tbs_sw"] - d["tb_stubs"]))
                break
        else:
            raise GateError("%s has TB_RAM and no labels file with tb_stubs and tbs_sw" % os.path.basename(lab.base))
    return out


def run(lab: Labels, logs: list, gate: str = "gap3", maps: dict | None = None) -> tuple:
    """maps: {log: the map its scene shows} (gatelib.tl_map_fault)"""
    entry = entries(lab)
    out, wrong = [], []
    for p in logs:
        f = tl_map_fault(p, maps[p]) if maps and p in maps else None
        if f:
            wrong.append("%s: not map %d: %s" % (short(p), maps[p], f))
    n = n_exempt = short_n = 0
    least_w, least_ww = [], []
    for p in logs:
        out.append("%s: every S#1 read: PC, its name, FH since the last read, count, read -> w us min/max, "
                   "read -> W us min/max, under %.0f/%.0f" % (short(p), W_MIN, WW_MIN))
        for (pc, fh), l in sorted(groups(p).items()):
            ws = sorted(x[0] for x in l if x[0] is not None)
            wws = sorted(x[1] for x in l if x[1] is not None)
            bad = sum(1 for x in l if (x[0] is not None and x[0] < W_MIN) or (x[1] is not None and x[1] < WW_MIN))
            exempt = not fh and any(a <= pc < b for a, b in entry)
            out.append("    %04x %-16s %-5s %6d  w %s  W %s  %d%s" % (
                pc, lab.pc_name(pc), "FH" if fh else "no FH", len(l),
                ("%.1f/%.1f" % (ws[0], ws[-1])) if ws else "-", ("%.1f/%.1f" % (wws[0], wws[-1])) if wws else "-",
                bad, "  (the VBL's entry: outside the rule)" if exempt and bad else ""))
            if exempt:
                n_exempt += len(l)
                continue
            n += len(l)
            short_n += bad
            least_w += ws[:1]
            least_ww += wws[:1]
    text = "%d S#1 reads that may take FH in %d logs, %d under %.0f/%.0f us; least w %s us, least W %s us; " \
           "%d reads at the VBL's entry outside the rule" % (
               n, len(logs), short_n, W_MIN, WW_MIN, "%.1f" % min(least_w) if least_w else "-",
               "%.1f" % min(least_ww) if least_ww else "-", n_exempt)
    if wrong:
        text += "; " + "; ".join(wrong[:4])
    return n > 0 and short_n == 0 and not wrong, gate, text, out + wrong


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
    run_main("gap3", main)
