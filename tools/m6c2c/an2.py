#!/usr/bin/env python3
"""an2.py DIR TAG: M6c2c's run (tools/m6c2c/c2.tcl) summed up: the write watch's FOREIGN writes recounted from
TAG_ww.txt's two states (c2.tcl's own count used wrong fields), the pace and the pictures' lateness from TAG_dl.txt
(a line a shown tick), checkframe's verdicts from the dumps' .cf files (TAG_dNNNN.cf)."""
import sys
from pathlib import Path


def kv(tokens):
    """c2_state's tokens: keyword -> its values"""
    keys = ("ex", "jr", "sus", "aw", "lf", "lk", "d0", "d1", "a", "c", "col", "cj", "dr", "rjch", "edj", "sbd", "ph6")
    d, cur = {}, None
    for t in tokens:
        if t in keys and (cur is None or t not in d):
            cur = t
            d[t] = []
        elif cur:
            d[cur].append(int(t) if t.lstrip("-").isdigit() else t)
    return d


def main(argv):
    global TK
    out, tag = Path(argv[1]), argv[2]
    TK = None
    if len(argv) > 3:
        for ln in Path(argv[3]).read_text().splitlines():
            if ln.startswith("cr_tk:"):
                TK = int(ln.split("$")[1], 16)
    # the write watch
    nf, kinds = 0, {}
    ww = out / f"{tag}_ww.txt"
    for ln in (ww.read_text().splitlines() if ww.exists() else []):
        head, a, b = ln.split(" | ")
        nm = head.split()[1]
        o, n = kv(a.split()), kv(b.split())
        foreign = False
        if nm == "c2body":
            foreign = 1 not in (o["lk"][0], n["lk"][0]) and o["lf"][1] == n["lf"][1]
        elif nm == "page3":
            foreign = (o["sus"][0] == 1 and n["sus"][0] == 1 and not ({0, 2} & {o["lk"][0], n["lk"][0]})
                       and o["lf"][0] == n["lf"][0] and o["lf"][2] == n["lf"][2])
        else:
            foreign = o["ex"][0] == 0 and n["ex"][0] == 0 and o["d0"] == n["d0"] and o["d1"] == n["d1"]
        kinds[(nm, foreign)] = kinds.get((nm, foreign), 0) + 1
        nf += foreign
    print(f"write watch: {sum(kinds.values())} changes, FOREIGN {nf}; by home: " +
          ", ".join(f"{k[0]} {'FOREIGN' if k[1] else 'ok'} {v}" for k, v in sorted(kinds.items())))
    # the shown ticks
    rows = []
    dl = out / f"{tag}_dl.txt"
    for ln in (dl.read_text().splitlines() if dl.exists() else []):
        t = ln.split()
        r = {"nd": int(t[0]), "time": float(t[1]), "tick": int(t[3]), "ph": t[5], "cam": (int(t[7]), int(t[8])),
             "r": (int(t[10]), int(t[11])), "f236": int(t[12]), "l2": int(t[14])}
        r.update(kv(t[15:]))
        rd = out / f"{tag}_d{r['nd']:04d}.ramd"
        r["tk"] = rd.read_bytes()[TK - 0xD000] if TK and rd.exists() else None
        rows.append(r)
    if not rows:
        print("no shown ticks")
        return 0
    sp = [r for r in rows if r["ph6"][0] == 2]
    print(f"shown ticks dumped: {len(rows)} (dumps 1-{rows[-1]['nd']}); boss point at dump 1: cam {rows[0]['cam']}, "
          f"columns {rows[0]['col']}; spawn at dump {sp[0]['nd'] if sp else '-'}: columns {sp[0]['col'] if sp else '-'}")
    full = [r for r in rows if r["col"][0] == 0 and r["col"][1] == 31]
    print(f"ring full (columns 0-31) from dump {full[0]['nd'] if full else '-'}")
    for key, nm in (("sus", "B6_SUS 1"), ("aw", "away")):
        on = [r["nd"] for r in rows if r[key][0] == 1]
        print(f"{nm}: {len(on)} dumps" + (f", {on[0]}-{on[-1]}" if on else ""))
    sb = [r["nd"] for r in sp if any(v != 0xFFFF for v in (r["sbd"][0], r["sbd"][2]))]
    print(f"a dome robot drawn (SB_D) in the fight: {len(sb)} dumps" + (f", {sb[0]}-{sb[-1]}" if sb else ""))
    # the pictures against the logic
    for k, (dk, lk) in enumerate((("d0", "a"), ("d1", "c"))):
        age, ages, first = 0, [], None
        for r in sp:
            lg = r[lk]
            pic = (lg[1] or 1) + 16 * (lg[2] & 1)
            want = (lg[0], pic) + ((lg[3],) if k else ())
            die = lg[-1]
            d = r[dk]
            got = (d[0], d[2]) + ((d[3],) if k else ())
            if die == 255:
                want = (0xFFFF, 0) + ((0,) if k else ())
            if got == want:
                if first is None:
                    first = r["nd"]
                age = 0
            else:
                age += 1
            if first is not None:
                ages.append(age)
        mx = max(ages) if ages else None
        print(f"{'$2A' if k == 0 else '$2C'}: first drawn at dump {first}; ticks behind its logic after that: max {mx}, "
              f"mean {sum(ages) / len(ages):.2f}" if ages else f"{'$2A' if k == 0 else '$2C'}: never drawn as its logic")
    jobs, run = [], 0
    for r in sp:
        if r["ex"][0]:
            run += 1
        elif run:
            jobs.append(run)
            run = 0
    if jobs:
        print(f"jobs seen: {len(jobs)}, ticks each: max {max(jobs)}, mean {sum(jobs) / len(jobs):.2f}")
    f7 = [r for r in sp if r["cam"][1] == 256 and r["aw"][0] == 0 and r["tk"] is not None]
    if len(f7) > 2:
        dt = [(f7[i + 1]["tk"] - f7[i]["tk"]) & 255 for i in range(len(f7) - 1) if f7[i + 1]["nd"] == f7[i]["nd"] + 1]
        tm = [f7[i + 1]["time"] - f7[i]["time"] for i in range(len(f7) - 1) if f7[i + 1]["nd"] == f7[i]["nd"] + 1]
        print(f"pace on 7F in the fight: {sum(dt) / sum(tm):.2f} ticks/s over {len(dt)} dump pairs; ticks between "
              f"dumps: {dict(sorted({d: dt.count(d) for d in set(dt)}.items()))}")
    # checkframe
    cfs = sorted(out.glob(f"{tag}_d*.cf"))
    if cfs:
        ex = nt = 0
        bad = []
        for c in cfs:
            s = c.read_text()
            e = sum(1 for ln in s.splitlines() if ln.rstrip().endswith("): exact"))
            n = "NOT grade" in s
            ex += e > 0 and not n
            nt += n
            if not e or n:
                bad.append(c.stem)
        print(f"checkframe: {len(cfs)} dumps, exact {ex}, NOT grade {nt}; not exact: {' '.join(bad[:30])}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
