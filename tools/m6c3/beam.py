#!/usr/bin/env python3
"""beam.py DIR TAG: tools/m6c3/c3.tcl's beam probe judged. Each band onto a page shown (B lines) is placed against the beam:
the beam's display line at a time is 212 + the lines since the last VBL (V lines; a frame's lines measured from them, 63.695
us a line). A band's display lines are [L, L + NY), L = (DY - R#23 shown) mod 256. It is torn when the beam passes any of
its lines between its issue and its end (the end: CE seen 0 with no stop pending). Prints the bands, the torn ones, the
issue lines (in the blank or below the band), the least margin (lines between the beam at the end and the band's next
top) and the line interrupts' mean line (the split's check of the offset)."""
import bisect
import sys
from pathlib import Path

TL = 1368 / 21477270.0


def main(argv):
    d, tag = Path(argv[1]), argv[2]
    vs, hs, bands = [], [], []
    for ln in (d / f"{tag}_beam.txt").read_text().splitlines():
        p = ln.split()
        if len(p) < 2:
            continue
        if p[0] == "V":
            vs.append(float(p[1]))
        elif p[0] == "H":
            hs.append(float(p[1]))
        elif p[0] == "B" and "end" in p:
            kv = dict(zip(p[2:p.index("end"):2], p[3:p.index("end"):2]))
            bands.append((float(p[1]), float(p[p.index("end") + 1]), int(kv["dy"]), int(kv["ny"]), int(kv["nx"]),
                          int(kv["r23"]), int(kv["s2"]), int(kv["bs"]), ln))
    if len(vs) < 3:
        print("no VBLs logged")
        return 1
    fr = sorted(round((b - a) / TL) for a, b in zip(vs, vs[1:]))
    nfr = fr[len(fr) // 2]
    hl = [212 + (h - vs[bisect.bisect_right(vs, h) - 1]) / TL - nfr for h in hs if bisect.bisect_right(vs, h) > 0]
    hl = [x if x >= 0 else x + nfr for x in hl]
    print(f"{tag}: {len(vs)} VBLs, {nfr} lines a frame; {len(hs)} line interrupts, mean display line "
          f"{sum(hl) / max(1, len(hl)):.1f} (min {min(hl, default=0):.1f}, max {max(hl, default=0):.1f})")
    torn, inblank, below, worst, n = 0, 0, 0, None, 0
    for ti, te, dy, ny, nx, r23, s2, bs, ln in bands:
        k = bisect.bisect_right(vs, ti) - 1
        if k < 0:
            continue
        n += 1
        L = ((dy & 255) - r23) & 255
        pi = 212 + (ti - vs[k]) / TL          # the beam's absolute line at the issue (frame k's numbering)
        pe = 212 + (te - vs[k]) / TL
        if pi >= nfr:
            pi -= nfr
            pe -= nfr
        if s2 & 0x40:
            inblank += 1
        elif pi >= L + ny:
            below += 1
        # the band's occurrences: L + m * nfr; torn if any meets [pi, pe]
        bad = False
        m0 = int((pi - (L + ny)) // nfr)
        nxt = None
        for m in range(m0, m0 + 4):
            a, b = L + m * nfr, L + ny + m * nfr
            if b > pi and a < pe:
                bad = True
            if a >= pi and nxt is None:
                nxt = a
        if bad:
            torn += 1
            print("TORN", f"L {L} ny {ny} nx {nx} issue {pi:.1f} end {pe:.1f}", ln)
        mg = (nxt - pe) if nxt is not None else None
        if mg is not None and (worst is None or mg < worst[0]):
            worst = (mg, L, ny, nx, pi, pe)
    print(f"{tag}: {n} bands onto a page shown; issued in the blank {inblank}, below the band in the display {below}; "
          f"torn {torn}")
    if worst:
        print(f"{tag}: least margin {worst[0]:.1f} lines (L {worst[1]}, {worst[2]} lines of {worst[3]} px, issued at "
              f"line {worst[4]:.1f}, ended at {worst[5]:.1f})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
