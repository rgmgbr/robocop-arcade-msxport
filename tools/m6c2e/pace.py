#!/usr/bin/env python3
"""pace.py DIR TAG CPU_MHZ TICKS_PER_S: where round 8's fight's time goes, from tools/m6c2c/c2.tcl's TAG_dl.txt (a line a
shown picture) with tools/m6c2e/c2e.tcl's lab counts "pr NP NL NT" (msx/boss6.asm b6_np, b6_nl, b6_nt: the job's polls
with the VDP busy, the loader's calls in them, the feed calls). Over the pairs of dumps in a row on 7F, not away (an2.py's
pace, TICKS_PER_S, gives the ticks): per second and per tick the feed calls, the busy polls and the loads in them; a busy
poll that loads no line costs about POLL_T T-states (k6xb, vdp_busy, b6_lpl's test)."""
import sys
from pathlib import Path

POLL_T = 250


def main(argv):
    d, tag, mhz, tps = Path(argv[1]), argv[2], float(argv[3]), float(argv[4])
    rows = []
    for ln in (d / f"{tag}_dl.txt").read_text().splitlines():
        t = ln.split()
        if "pr" not in t:
            continue
        i = t.index("pr")
        rows.append((int(t[0]), float(t[1]), int(t[t.index("cam") + 2]), int(t[t.index("aw") + 1]),
                     int(t[i + 1]), int(t[i + 2]), int(t[i + 3])))
    dt = np_ = nl = nf = 0
    for a, b in zip(rows, rows[1:]):
        if b[0] != a[0] + 1 or a[2] != 256 or b[2] != 256 or a[3] or b[3]:
            continue
        dt += b[1] - a[1]
        np_ += (b[4] - a[4]) & 0xFFFF
        nl += (b[5] - a[5]) & 0xFFFF
        nf += (b[6] - a[6]) & 0xFFFF
    k = tps * dt
    print(f"{tag}: {dt:.2f} s on 7F in the fight, {tps:.2f} ticks/s ({1000 / tps:.1f} ms a tick): per tick {nf / k:.2f} "
          f"feed calls, {np_ / k:.1f} polls with the VDP busy, {nl / k:.2f} loader calls in them")
    idle = (np_ - nl) * POLL_T / (mhz * 1e6)
    print(f"  the busy polls with no load: about {1000 * idle / k:.2f} ms a tick ({100 * idle / dt:.1f} % of the time at "
          f"{POLL_T} T-states a poll, {mhz} MHz)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
