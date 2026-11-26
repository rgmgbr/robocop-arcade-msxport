#!/usr/bin/env python3
"""late2.py DIR TAG LABELS: tools/m6c2d/late.py's lateness of $2C (and $2A), split by the driver's phase (the kill phase
with RoboCop's shots, or before it), three ways: as late.py counts it; with the drawn body's flash bit (+32, M6c4's latch)
masked, since a flash shows the pose wanted; and masked with no picture pending through a death script (die not 0)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "m6c2c"))
from an2 import kv
out, tag = Path(sys.argv[1]), sys.argv[2]
tk = next(int(l.split("$")[1], 16) for l in Path(sys.argv[3]).read_text().splitlines() if l.startswith("cr_tk:"))
rows = []
for ln in (out / f"{tag}_dl.txt").read_text().splitlines():
    t = ln.split(); r = kv(t[15:]); r["nd"], r["cam_y"], r["fph"] = int(t[0]), int(t[8]), t[5]
    r["tk"] = (out / f"{tag}_d{r['nd']:04d}.ramd").read_bytes()[tk - 0xD000]
    rows.append(r)
sp = [r for r in rows if r["ph6"][0] == 2 and r["aw"][0] == 0 and r["cam_y"] == 256]
for k, (dk, lk) in enumerate((("d0", "a"), ("d1", "c"))):
    for mode in ("late.py", "flash masked", "masked, no death"):
        res = {}
        pend = prev = None
        for r in sp:
            lg = r[lk]
            want = (lg[0], (lg[1] or 1) + 16 * (lg[2] & 1)) + ((lg[3],) if k else ())
            if lg[-1] == 255:
                want = (0xFFFF, 0) + ((0,) if k else ())
            d = r[dk]
            body = d[2] & ~32 if mode != "late.py" else d[2]
            got = (d[0], body) + ((d[3],) if k else ())
            if prev is not None and r["nd"] != prev["nd"] + 1:
                pend = None
            if mode == "masked, no death" and lg[-1] not in (0, 255):
                pend = None; r["w"] = want; prev = r; continue
            if pend and pend[0] != want:
                pend = None
            if pend is None and got != want and (prev is None or want != prev["w"]):
                pend = (want, r["tk"], "kill" if r["fph"] == "kill" else "before")
            if pend and got == want:
                res.setdefault(pend[2], []).append((r["tk"] - pend[1]) & 255); pend = None
            r["w"] = want; prev = r
        s = "; ".join(f"{ph}: n {len(v)} mean {sum(v)/len(v):.2f} max {max(v)}" for ph, v in sorted(res.items()) if v)
        allv = [x for v in res.values() for x in v]
        print(f"{tag} {'$2A' if k == 0 else '$2C'} {mode:16s} all: n {len(allv)} mean {sum(allv)/max(1,len(allv)):.2f} | {s}")
