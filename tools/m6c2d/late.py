#!/usr/bin/env python3
"""late.py DIR TAG LABELS: round 8's robots' lateness in game ticks (cr_tk in each dump's RAM), from tools/m6c2c/c2.tcl's
TAG_dl.txt (a line a shown picture): for each new picture the logic wants (a stride, a turn, a gun frame: x, body + 16
facing left, $2C's gun), the ticks from the first shown picture whose logic wants it to the first whose picture drawn
(tc_tile + 6, + 12) is it; a picture the logic left before it was drawn is counted apart (skipped). On 7F only, not away."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "m6c2c"))
from an2 import kv  # noqa: E402


def main(argv):
    out, tag = Path(argv[1]), argv[2]
    tk = None
    for ln in Path(argv[3]).read_text().splitlines():
        if ln.startswith("cr_tk:"):
            tk = int(ln.split("$")[1], 16)
    rows = []
    for ln in (out / f"{tag}_dl.txt").read_text().splitlines():
        t = ln.split()
        r = kv(t[15:])
        r["nd"], r["cam_y"] = int(t[0]), int(t[8])
        r["tk"] = (out / f"{tag}_d{r['nd']:04d}.ramd").read_bytes()[tk - 0xD000]
        rows.append(r)
    sp = [r for r in rows if r["ph6"][0] == 2 and r["aw"][0] == 0 and r["cam_y"] == 256]
    for k, (dk, lk) in enumerate((("d0", "a"), ("d1", "c"))):
        lat, skip, pend = [], 0, None       # pend: (wanted, its first dump's tick, the ticks counted so far)
        prev = None
        for r in sp:
            lg = r[lk]
            want = (lg[0], (lg[1] or 1) + 16 * (lg[2] & 1)) + ((lg[3],) if k else ())
            if lg[-1] == 255:
                want = (0xFFFF, 0) + ((0,) if k else ())
            d = r[dk]
            got = (d[0], d[2]) + ((d[3],) if k else ())
            if prev is not None and r["nd"] != prev["nd"] + 1:
                pend = None                 # (a gap in the dumps: start again)
            if pend and pend[0] != want:
                skip += 1
                pend = None
            if pend is None and got != want and (prev is None or want != prev["w"]):
                pend = (want, r["tk"])
            if pend and got == want:
                lat.append((r["tk"] - pend[1]) & 255)
                pend = None
            r["w"] = want
            prev = r
        nm = "$2A" if k == 0 else "$2C"
        if lat:
            print(f"{nm}: {len(lat)} new pictures drawn, ticks from the logic's: mean {sum(lat) / len(lat):.2f}, max "
                  f"{max(lat)}; histogram {dict(sorted({v: lat.count(v) for v in set(lat)}.items()))}; superseded {skip}")
        else:
            print(f"{nm}: none drawn")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
