#!/usr/bin/env python3
"""b6hits.py TAG_t.txt [-v]: tools/boss6sim.py's robots fed with the port's own run (SP/m6d1/s/k6d.tcl's tick log:
a line a game tick from ED_PH 2, the records B6O..B6_END in hex): RoboCop's place and the hits (each drop of a robot's
energy in the port is a hit of that loss), then the state of both compared tick by tick as tools/gate/boss6lab.py does
(x, action, +$1A, frame, facing, +$1C, +$A, energy; $2C's gun count, frame and direction), the deaths (the tick each
death script starts and the tick the robot is gone, die FFh) and the losses against REA's rules (1, 4, 12, or two of them in one tick).
The model is fed RoboCop's place under both orders (at the tick's start, or after his move in the same tick: the
port's robots run after it) and the order with fewer differences is reported."""
import sys, struct
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))       # tools/: boss6sim
import boss6sim


def rows(path):
    out = []
    for ln in Path(path).read_text().splitlines():
        f = ln.split()
        if len(f) < 12 or f[0] != "T":
            continue
        out.append(dict(n=int(f[1]), t=float(f[2]), ph=int(f[4]), rx=int(f[6]), ry=int(f[7]), cx=int(f[9]), cy=int(f[10]),
                        b=bytes.fromhex(f[11])))
    return out


def state(b, off, k):
    W = lambda o: struct.unpack_from("<h", b, off + o)[0]
    s = dict(x=W(0), act=b[off + 6], tk=W(7), f=b[off + 4], face=b[off + 5], str=b[off + 9],
             vx=struct.unpack("b", b[off + 13:off + 14])[0], hp=b[off + 12], die=b[off + 14])
    if k == 0x2C:
        s.update(gc=b[off + 16], gf=b[off + 17], dir=b[off + 18])
    return s


def run(rw, start, rnext, verbose=False):
    bots, res, deaths, losses = {}, {}, {}, Counter()
    for k, off in ((0x2A, 0), (0x2C, 16)):
        s = state(rw[start]["b"], off, k)
        bots[k] = boss6sim.Robot(k, s["x"], 480, 2, s["hp"])
        res[k] = [0, 0, []]
        deaths[k] = {}
    for i in range(start + 1, len(rw)):
        prev, cur = rw[i - 1], rw[i]
        src = cur if rnext else prev
        for k, off in ((0x2A, 0), (0x2C, 16)):
            r, s = bots[k], state(cur["b"], off, k)
            if r.gone:
                continue
            if s["hp"] < r.hp and not r.dying:
                losses[(k, r.hp - s["hp"])] += 1
                r.hit(r.hp - s["hp"])
            r.tick(src["rx"], src["ry"], (src["cx"] + 256, src["cy"]), 0)
            if r.dying and "model_die" not in deaths[k]:
                deaths[k]["model_die"] = i
            if r.gone and "model_gone" not in deaths[k]:
                deaths[k]["model_gone"] = i
            if s["die"] and "port_die" not in deaths[k]:
                deaths[k]["port_die"] = i
            if s["die"] == 255 and "port_gone" not in deaths[k]:
                deaths[k]["port_gone"] = i
            if r.dying or s["die"]:
                continue
            want = dict(x=r.x, act=r.act, tk=r.tk, f=r.f, face=r.face, str=r.str, vx=r.vx, hp=r.hp)
            if k == 0x2C:
                want.update(gc=r.gc, gf=r.gf, dir=r.sdir)
            res[k][1] += 1
            d = {q: (want[q], s[q]) for q in want if want[q] != s[q]}
            if d:
                res[k][2].append((cur["n"], d))
            else:
                res[k][0] += 1
    return res, deaths, losses


def main(a):
    verbose = "-v" in a
    rw = rows(a[0])
    if not rw:
        print("no tick lines"); return 1
    best = None
    for start in range(0, 4):
        for rnext in (0, 1):
            res, deaths, losses = run(rw, start, rnext)
            bad = sum(len(v[2]) for v in res.values())
            if best is None or bad < best[0]:
                best = (bad, start, rnext, res, deaths, losses)
    bad, start, rnext, res, deaths, losses = best
    print(f"{a[0]}: {len(rw)} tick lines, t {rw[0]['t']:.2f}-{rw[-1]['t']:.2f} s; model from line {start}, RoboCop's place "
          f"{'of the tick logged after' if rnext else 'logged at the tick start'}")
    for k in (0x2A, 0x2C):
        ok, n, d = res[k]
        print(f"${k:02X}: alive robot-ticks {ok} of {n} exact; deaths (line index) {deaths[k]}")
        for t, x in d[:6 if not verbose else 40]:
            print("   tick", t, x)
    print("losses (robot, loss): count:", dict(losses), "; each one or two of REA's 1, 4, 12:", all(l in (1, 2, 4, 5, 8, 12, 13, 16, 24) for _, l in losses))
    ok = bad == 0 and all(deaths[k].get("model_die") == deaths[k].get("port_die") and
                          deaths[k].get("model_gone") == deaths[k].get("port_gone") for k in deaths)
    print("PASS" if ok else "FAIL", "boss6sim with the port's hits")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
