#!/usr/bin/env python3
"""The refuter's checks of map 2's truth sheets, one printed line a measurement.

usage: refute_checks.py <folder of the runs> <maincpu.bin> [group ...]
Each group reads the runs it names (tools/mamerefute.lua's traces) and prints what the machine did
beside what the sheets claim. Nothing here decides a verdict by itself: build/archive/m2/arcade/
refute_run.md quotes these lines.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refutelib as rl  # noqa: E402

ROOT, PROG = sys.argv[1], sys.argv[2]
_cache = {}


def run(name):
    if name not in _cache:
        lines, header = rl.load(os.path.join(ROOT, name))
        _cache[name] = (lines, header, rl.lives(lines))
    return _cache[name]


def runs_of(seq):
    out = []
    for i, v in enumerate(seq):
        if out and out[-1][0] == v:
            out[-1][2] += 1
        else:
            out.append([v, i, 1])
    return out


def lives_of(name, typ, variant=None, pred=None):
    return [lf for lf in run(name)[2] if lf["type"] == typ and (variant is None or lf["variant"] == variant)
            and (pred is None or pred(lf))]


def frame_runs(life, key=lambda o: o.frame):
    st = life["states"]
    return [(v, st[i][0], st[i][1].age, n) for v, i, n in runs_of([key(o) for _, o in st])]


def snd_ticks(name, cmd, pc=None):
    return [ln.tick for ln in run(name)[0] for c, p in ln.sounds if c == cmd and (pc is None or p == pc)]


def out(tag, text):
    print("%-14s %s" % (tag, text))


def g_start():
    lines, header, lives = run("none")
    out("DIP", header[0].split(";", 2)[2].strip())
    l0 = lines[0]
    out("S2-start", "line 0: RoboCop (%d,%d) camera (%d,%d) weapon %d ammo %02x energy %d/%d clock %04x lock %02x" % (
        l0.x, l0.y, l0.cam_x, l0.cam_y, l0.weapon, l0.ammo, l0.energy, l0.energy_max, l0.clock, l0.lock))
    draw = [ln.tick for ln in lines if ln.script & 1]
    frozen = []
    for a, b in zip(lines, lines[1:]):
        if b.objs and all(s in a.objs and a.objs[s].age == o.age for s, o in b.objs.items()):
            frozen.append(b.tick)
    out("S2-gundraw", "$FFB3CA bit 0 set on lines %d-%d (%d lines); every object's age still on lines %d-%d (%d ticks); first joystick read not 0: %s" % (
        draw[0], draw[-1], len(draw), frozen[0], frozen[-1], len(frozen), "none (no key in this run)"))
    snd = rl.sounds(os.path.join(ROOT, "none"))
    f30 = [f for f, t, c, pc in snd if c == 0x30 and t >= 0][0]
    f4a = [f for f, t, c, pc in snd if c == 0x4A and t >= 0][0]
    f35 = [(f, t) for f, t, c, pc in snd if c == 0x35 and t >= 0][0]
    out("S2-tune", "$30 (opening) at frame %d (line 0 + %d); $4A %d frames after it; $35 %d frames after it (tick %d)" % (
        f30, f30 - l0.frame, f4a - f30, f35[0] - f30, f35[1]))
    # the clock: frames between two decrements, from frames of lines (2-frame grain)
    chg = [(ln.tick, ln.frame, ln.clock) for a, ln in zip(lines, lines[1:]) if ln.clock != a.clock]
    out("S2-time", "clock %04x at line 0; changes (tick, frame, value): %s" % (
        l0.clock, " ".join("%d/%d/%04x" % c for c in chg[:5])))
    car = lives_of("none", 0x19)[0]
    fr = frame_runs(car)
    out("S2-car", "car at (%d,%d): frame runs (frame x ticks, from tick): %s" % (
        car["states"][0][1].x, car["states"][0][1].y, " ".join("%dx%d@%d" % (v, n, t) for v, t, a, n in fr[:8])))


def g_clock():
    # the clock's seconds over a long standing run, by frame
    lines, header, lives = run("stand442")
    chg = [(ln.frame, ln.clock, ln.clock_frames) for a, ln in zip(lines, lines[1:]) if ln.clock != a.clock]
    d = [b[0] - a[0] for a, b in zip(chg, chg[1:])]
    hist = {}
    for v in d:
        hist[v] = hist.get(v, 0) + 1
    out("S2-time", "frames between two clock seconds (stand442, %d seconds): %s; $FF8FB8 right after a change: %s" % (
        len(d), dict(sorted(hist.items())), sorted(set(c[2] for c in chg))))


def door_line(name, life):
    st = life["states"]
    S = life["first"]
    fr = frame_runs(life, key=lambda o: (o.frame, o.drawn, o.hit, o.act))
    first13 = next((t for (f, d, h, a), t, age, n in fr if f == 13 and d), None)
    script = next((t for (f, d, h, a), t, age, n in fr if a not in (0xFF, 0xFE)), None)
    rise = [(f, n) for (f, d, h, a), t, age, n in fr if f in (13, 14, 15, 16) and a == 0xFE]
    hidden = sum(n for (f, d, h, a), t, age, n in fr if not d and a in (0xFF, 0xFE))
    hit0 = all(h == 0 for (f, d, h, a), t, age, n in fr if a in (0xFF, 0xFE))
    o = st[0][1]
    return "S=%d (%d,%d) tmr %04x: not drawn %d ticks, frame 13 at S+%s, rise %s, script at S+%s (first act %02x), +$27 0 before: %s" % (
        S, o.x, o.y, o.tmr, hidden, first13 - S if first13 else "?", " ".join("%dx%d" % r for r in rise),
        script - S if script else "?", next((a for (f, d, h, a), t, age, n in fr if a not in (0xFF, 0xFE)), 0), hit0)


def g_doors():
    for name in ("stand586", "quiet"):
        for lf in lives_of(name, 0x01):
            o = lf["states"][0][1]
            if o.act in (0xFF, 0xFE) and lf["states"][0][0] == lf["first"]:
                out("S2-door " + name[:5], door_line(name, lf))


def g_saw():
    name = "stand586"
    lines, header, lives = run(name)
    by = {ln.tick: ln for ln in lines}
    saw = lives_of(name, 0x09)[0]
    st = saw["states"]
    S = saw["first"]
    o0 = st[0][1]
    out("SAW spawn", "S=%d at (%d,%d) energy %d (camera x %d, RoboCop x %d)" % (S, o0.x, o0.y, o0.energy, by[S].cam_x, by[S].x))
    rr = frame_runs(saw, key=lambda o: o.st)
    out("SAW states", "state x ticks from T(=tick-S+1): " + " ".join("%dx%d@T%d" % (v, n, t - S + 1) for v, t, a, n in rr[:14]))
    # leaps: runs of state 3
    k = 0
    for v, t, a, n in rr:
        if v != 3:
            continue
        k += 1
        seg = [(tt, o) for tt, o in st if t <= tt < t + n]
        y0 = [o for tt, o in st if tt == t - 1][0].fy
        ys = [y0 - o.fy for tt, o in seg]
        hits = "".join(str(o.hit) for tt, o in seg)
        air = [tt for tt, o in seg if o.air]
        xs = [o.fx for tt, o in seg]
        vys = [o.vy for tt, o in seg]
        out("SAW leap %d" % k, "state 3 for %d ticks from T%d; in the air %d ticks; highest %.0f px above the take-off (flight tick %d); x %.2f -> %.2f (%.2f px); first vy %s; +$27 by tick %s" % (
            n, t - S + 1, len(air), max(ys), ys.index(max(ys)) + 1, xs[0], xs[-1], abs(xs[-1] - xs[0]), vys[:3], hits))
        if k == 1:
            out("SAW leap 1 px", " ".join("%.0f" % y for y in ys))
    # attacks: runs of state 5
    k = 0
    for v, t, a, n in rr:
        if v != 5:
            continue
        k += 1
        losses = [(tt - t + 1, by[tt - 1].energy - by[tt].energy) for tt in range(t, t + n + 1) if tt in by and by[tt].energy < by[tt - 1].energy]
        s13 = [tt - t + 1 for tt in range(t, t + n + 1) if tt in by and any(c == 0x13 for c, pc in by[tt].sounds)]
        o = [o for tt, o in st if tt == t][0]
        fr = [(f, nn) for f, tt, aa, nn in frame_runs({"states": [(tt, oo) for tt, oo in st if t <= tt < t + n]})]
        e = set(o.energy for tt, o in st if t <= tt < t + n)
        out("SAW attack %d" % k, "state 5 for %d ticks from T%d at %.1f px from RoboCop; his losses (attack tick, loss) %s; $13 on attack ticks %s; the thug's energy %s; frames %s" % (
            n, t - S + 1, abs(o.fx - by[t].x), losses, s13, sorted(e), " ".join("%dx%d" % f for f in fr[:16])))
    # walking speeds in states 1, 4, 6
    for v, t, a, n in rr[:14]:
        if v in (1, 4, 6) and n > 3:
            seg = [o for tt, o in st if t <= tt < t + n]
            out("SAW walk st%d" % v, "T%d: %d ticks, vx %s, facing %s, frames %s" % (t - S + 1, n, sorted(set(o.vx for o in seg)), sorted(set(o.face for o in seg)),
                " ".join("%dx%d" % (f, nn) for f, tt, aa, nn in frame_runs({"states": [(0, o) for o in seg]})[:8])))


def g_pair():
    # pairkill: shots only while he shows himself
    name = "pairkill"
    lines, header, lives = run(name)
    by = {ln.tick: ln for ln in lines}
    tk, hs = lives_of(name, 0x03)[0], lives_of(name, 0x04)[0]
    S = tk["first"]
    drops = [(t1 - S + 1, a.energy, b.energy) for (t0, a), (t1, b) in zip(tk["states"], tk["states"][1:]) if b.energy != a.energy]
    D = next(t for t, o in tk["states"] if o.dying)
    out("PAIR kill", "taker energy %d at spawn; drops (T, from, to) %s; dying at tick %d: score %+d, his energy %d -> %d (max %d); sounds %s; pair ids +$26 taker %d hostage %d" % (
        tk["states"][0][1].energy, drops, D, by[D].score - by[D - 1].score, by[D - 1].energy, by[D].energy, by[D].energy_max,
        ["%02x" % c for c, pc in by[D].sounds], tk["states"][0][1].pair, hs["states"][0][1].pair))
    run_ = [(t, o) for t, o in hs["states"] if t >= D]
    fr = frame_runs({"states": run_})
    xs = [o.fx for t, o in run_]
    out("PAIR release", "hostage from tick %d: vx %s, +$27 %s, frames %s; x %.1f -> %.1f in %d ticks (camera x %d); taker frames after: %s; taker gone %d ticks after the shot" % (
        D, sorted(set(o.vx for t, o in run_)), sorted(set(o.hit for t, o in run_)), " ".join("%dx%d" % (f, n) for f, t, a, n in fr[:8]),
        xs[0], xs[-1], len(run_), by[D].cam_x, " ".join("%dx%d" % (f, n) for f, t, a, n in frame_runs({"states": [(t, o) for t, o in tk["states"] if t >= D]})),
        tk["last"] - D + 1))
    # hostage: she is shot
    name = "hostage"
    lines, header, lives = run(name)
    by = {ln.tick: ln for ln in lines}
    tk, hs = lives_of(name, 0x03)[0], lives_of(name, 0x04)[0]
    drops = []
    for (t0, a), (t1, b) in zip(hs["states"], hs["states"][1:]):
        if b.energy != a.energy:
            drops.append((t1, a.energy, b.energy, by[t0].energy, by[t1].energy, by[t1].score - by[t0].score))
    out("HOST hits", "RoboCop at x %d; taker's +$38 highest %d; hostage +$27 values %s; her hits (tick, energy from, to, his energy from, to, score change): %s" % (
        by[hs["first"] + 60].x, max(o.st for t, o in tk["states"]), sorted(set(o.hit for t, o in hs["states"])), drops))
    D = next((t for t, o in hs["states"] if o.dying), None)
    if D:
        shake = [ln.tick for ln in lines if ln.scroll_y[0] != ln.cam_y]
        st2 = [ln.tick for ln in lines if ln.state == 2]
        fr = frame_runs({"states": [(t, o) for t, o in hs["states"] if t >= D]})
        out("HOST death", "dying at tick %d: sounds %s; the layers' y scroll off the camera's on %d ticks (%d-%d, values %s); RoboCop's state 2 on %d ticks (%d-%d); her frames %s (%d ticks); taker +$27 after she is gone: %s" % (
            D, ["%02x" % c for c, pc in by[D].sounds], len(shake), shake[0] if shake else 0, shake[-1] if shake else 0,
            sorted(set(by[t].scroll_y[0] - by[t].cam_y for t in shake)), len(st2), st2[0] if st2 else 0, st2[-1] if st2 else 0,
            " ".join("%dx%d" % (f, n) for f, t, a, n in fr), hs["last"] - D + 1,
            sorted(set(o.hit for t, o in tk["states"] if t > hs["last"] + 1))))
    # pairtouch
    name = "pairtouch"
    lines, header, lives = run(name)
    by = {ln.tick: ln for ln in lines}
    tk = lives_of(name, 0x03)[0]
    ev = []
    for (t0, a), (t1, b) in zip(tk["states"], tk["states"][1:]):
        if b.energy != a.energy:
            ev.append((t1, "taker %d>%d" % (a.energy, b.energy), "his %d>%d" % (by[t0].energy, by[t1].energy), "push %d" % (by[t1].push if by[t1].push < 128 else by[t1].push - 256),
                       "bounce %.1f" % b.bounce, "score %+d" % (by[t1].score - by[t0].score)))
    out("PAIR touch", "%s" % ev)


def proj_births(name):
    """(tick, Proj) of every enemy projectile's first line (a slot newly used, or its age back to its start)."""
    lines = run(name)[0]
    outp, prev = [], {}
    for ln in lines:
        for k, p in ln.projs.items():
            q = prev.get(k)
            if q is None or q.type != p.type or abs((q.fx + q.vx) - p.fx) > 0.6 or abs((q.fy + q.vy) - p.fy) > 0.6:
                if p.state == 0 or q is None:
                    outp.append((ln.tick, p))
        prev = ln.projs
    return outp


def g_gun():
    # record 44: the gunman that comes back once
    name = "gunman44"
    lines, header, lives = run(name)
    by = {ln.tick: ln for ln in lines}
    gm = [lf for lf in lives_of(name, 0x02) if abs(lf["states"][0][1].x - 1071) < 3 and lf["states"][0][1].y == 623]
    txt = []
    for lf in gm:
        o = lf["states"][0][1]
        D = next((t for t, oo in lf["states"] if oo.dying), None)
        rise = frame_runs({"states": [(t, oo) for t, oo in lf["states"] if D is None or t < D]}, key=lambda oo: (oo.frame, oo.hit))[:3]
        dead = frame_runs({"states": [(t, oo) for t, oo in lf["states"] if D is not None and t >= D]}, key=lambda oo: (oo.frame, oo.air))
        txt.append("first tick %d v%d e%d pal %d gun %d act %02x +$46 %d; first frames %s; dying %s (score %s); death frames (frame, air) %s; gone %s" % (
            lf["first"], lf["variant"], o.energy, o.pal, o.gun, o.act, o.b46, " ".join("f%d/h%dx%d" % (f, h, n) for (f, h), t, a, n in rise), D,
            (by[D].score - by[D - 1].score) if D else None, " ".join("%d/%dx%d" % (f, a_, n) for (f, a_), t, a, n in dead), lf["last"] + 1))
    out("S2-e1", "%d gunmen at (1071,623): " % len(gm) + " || ".join(txt))
    # bursts of a submachine gunman: record 47 at (1151,623) in the quiet walk (never shot)
    name = "quiet"
    lines, header, lives = run(name)
    for rec, pos in ((44, (1071, 623)), (47, (1151, 623)), (49, (1231, 607)), (65, (1455, 559))):
        lf = [lf for lf in lives_of(name, 0x02) if (lf["states"][0][1].x, lf["states"][0][1].y) == pos]
        if not lf:
            continue
        lf = lf[0]
        S = lf["first"]
        aim = next(t for t, o in lf["states"] if o.hit == 3)
        b = [(t, p) for t, p in proj_births(name) if abs((p.fx - p.vx) - pos[0]) < 24 and abs((p.fy - p.vy) - pos[1]) < 24]
        ages = {t: o.age for t, o in lf["states"]}
        aim_age = ages[aim]
        out("02-burst r%d" % rec, "v%d S=%d aim at S+%d; bullets at aim-age+: %s; type %s; origins %s; speeds %s" % (
            lf["variant"], S, aim - S, [ages[t] - aim_age for t, p in b[:13] if t in ages], sorted(set(p.type for t, p in b)),
            sorted(set((round(p.fx - p.vx - pos[0]), round(p.fy - p.vy - pos[1]), p.dir) for t, p in b)),
            sorted(set((round(p.vx, 3), round(p.vy, 3)) for t, p in b))))


def fr_txt(life, lo=None, hi=None, key=lambda o: o.frame, n=12):
    st = [(t, o) for t, o in life["states"] if (lo is None or t >= lo) and (hi is None or t < hi)]
    return " ".join("%sx%d" % (v, c) for v, t, a, c in frame_runs({"states": st}, key)[:n])


def g_thrower():
    name = "quiet"
    lines, header, lives = run(name)
    by = {ln.tick: ln for ln in lines}
    th = [lf for lf in lives_of(name, 0x1D, 2)][0]
    S = th["first"]
    ages = {t: o.age for t, o in th["states"]}
    gr = [lf for lf in lives_of(name, 0x1E) if abs(lf["states"][0][1].fx - 1407) < 3 and lf["first"] in ages]
    born = [ages[lf["first"]] for lf in gr]
    out("1D-v2", "S=%d at (%d,%d) +$27 %s list %d; grenades born at his ages %s; differences %s" % (
        S, th["states"][0][1].x, th["states"][0][1].y, sorted(set(o.hit for t, o in th["states"])), th["states"][0][1].list,
        born[:8], sorted(set(b - a for a, b in zip(born, born[1:])))))
    g = gr[1]
    t0 = g["first"]
    o0 = g["states"][0][1]
    tho = [o for t, o in th["states"] if t == t0][0]
    rb = by[t0 - 1]
    cyc = [(t, o) for t, o in th["states"] if t0 - 8 <= t < t0 + 44]
    out("1D-throw", "thrower frames around a throw (frame/act x ticks, the grenade born at the * tick %d): %s; grenade first line (%.3f,%.3f) v(%.4f,%.4f); thrower (%d,%d), RoboCop x %d: (|dx|-32)/64 = %.4f" % (
        t0, " ".join("%d/%02xx%d@%d" % (f, a_, n, t - t0) for (f, a_), t, a, n in frame_runs({"states": cyc}, key=lambda o: (o.frame, o.act))),
        o0.fx, o0.fy, o0.vx, o0.vy, tho.x, tho.y, rb.x, (abs(tho.x - rb.x) - 32) / 64))
    st = g["states"]
    dvy = sorted(set(round(b.vy - a.vy, 4) for (ta, a), (tb, b) in zip(st, st[1:]) if b.air and a.air))
    land = next((t for t, o in st if not o.air and t > t0 + 5), None)
    D = next((t for t, o in st if o.dying), None)
    roll = [(t, o) for t, o in st if land and t >= land]
    boom = [e for e in by[D].events if "0e" in e] if D else []
    bo = [o for o in by[D].objs.values() if o.type == 0x0E and o.age <= 1] if D else []
    out("1E-flight", "gravity steps %s (highest vy %.4f); frames %s; hit class in flight %s, rolling %s; born %d, landed %s (+%s) at (%.1f,%.1f), rolls vx %s for %d lines, dying at %s (+%s after landing) score %+d; explosion at %s vs grenade (%d,%d)" % (
        dvy, max(o.vy for t, o in st), fr_txt(g, n=8), sorted(set(o.hit for t, o in st if o.air)), sorted(set(o.hit for t, o in roll)),
        t0, land, (land - t0) if land else None, roll[0][1].fx if roll else 0, roll[0][1].fy if roll else 0,
        sorted(set(o.vx for t, o in roll if not o.dying)), len([1 for t, o in roll if not o.dying]), D, (D - land) if D and land else None,
        (by[D].score - by[D - 1].score) if D else 0, [(o.x, o.y) for o in bo], st[-1][1].x, st[-1][1].y))
    # explosion length
    ex = lives_of(name, 0x0E)[:3]
    out("EXPLOSION", " | ".join("lines %d (ticks %d-%d), ages %d-%d, frames %s, list %d, pal %d" % (
        len(e["states"]), e["first"], e["last"], e["states"][0][1].age, e["states"][-1][1].age, fr_txt(e), e["states"][0][1].list, e["states"][0][1].pal) for e in ex))


def g_bike():
    name = "quiet"
    lines, header, lives = run(name)
    by = {ln.tick: ln for ln in lines}
    for k, b in enumerate(lives_of(name, 0x05)):
        S = b["first"]
        st = b["states"]
        acts = frame_runs(b, key=lambda o: (o.act, o.frame, round(o.vx, 2)))
        jumps = [t for t in range(S, b["last"] + 1) if any(c == 0x16 for c, pc in by[t].sounds)]
        turn = [t for t in range(S, b["last"] + 1) if any(c == 0x40 for c, pc in by[t].sounds)]
        touches = [(t1, by[t0].energy - by[t1].energy, by[t1].push if by[t1].push < 128 else by[t1].push - 256, a.energy - b_.energy)
                   for (t0, a), (t1, b_) in zip(st, st[1:]) if b_.pause in (23, 24) and a.pause == 0]
        j = jumps[0] if jumps else None
        jo = [o for t, o in st if t == j][0] if j else None
        out("05 bike %d" % (k + 1), "S=%d at (%d,%d) e%d list %d; (act, frame, vx) x ticks: %s; $16 at %s (bike x %s, RoboCop x %s, vy %s); $40 at %s; touches (tick, his loss, push, bike's loss) %s; last tick %d at x %.0f (camera %d)" % (
            S, st[0][1].x, st[0][1].y, st[0][1].energy, st[0][1].list, " ".join("%s x%d" % (v, n) for v, t, a, n in acts[:9]), jumps,
            jo.fx if jo else None, by[j].x if j else None, jo.vy if jo else None, turn, touches, b["last"], st[-1][1].fx, by[b["last"]].cam_x))


def g_bar():
    name = "bar"
    lines, header, lives = run(name)
    by = {ln.tick: ln for ln in lines}
    bar = lives_of(name, 0x11)[0]
    st = bar["states"]
    fr = frame_runs(bar, key=lambda o: (o.frame, o.hit, o.act))
    drop = next(t for (f, h, a), t, ag, n in fr if f == 2)
    snd = [t for t in range(bar["first"], bar["last"] + 1) if any(c == 0x2A for c, pc in by[t].sounds)]
    out("11-drop", "S=%d at (%d,%d) e%d pal %d; (frame, +$27, act) x ticks: %s; $2A at %s with RoboCop at (%d,%d): |dx| %d, |y+40-his y| %d" % (
        bar["first"], st[0][1].x, st[0][1].y, st[0][1].energy, st[0][1].pal, " ".join("%s x%d" % (v, n) for v, t, a, n in fr[:9]), snd,
        by[drop - 1].x, by[drop - 1].y, abs(st[0][1].x - by[drop - 1].x), abs(st[0][1].y + 40 - by[drop - 1].y)))
    # the shots at it: every shot of his while he stood, where it ended
    ends, prev = [], {}
    n07 = 0
    for ln in lines:
        n07 += sum(1 for c, pc in ln.sounds if c == 0x07)
        for k, sh in prev.items():
            if k not in ln.shots and ln.tick > drop:
                ends.append((ln.tick, sh.x))
        prev = ln.shots
    e_after = [o.energy for t, o in st]
    s1d = sum(1 for ln in lines for c, pc in ln.sounds if c == 0x1D)
    drops = [(t1, a.energy, b.energy, ["%02x@%x" % x for x in by[t1].sounds]) for (t0, a), (t1, b) in zip(st, st[1:]) if b.energy != a.energy]
    D = next(t for t, o in st if o.dying)
    out("11-armour", "his shots fired %d ($07); shots ended at x (tick, x) %s; the bar's energy while shot %s; $1D requests %d; energy drops %s; dying %d score %+d; last line %d; RoboCop stood at x %s" % (
        n07, ends[:14], sorted(set(e_after[:len(e_after) - 40])), s1d, drops, D, by[D].score - by[D - 1].score, bar["last"],
        sorted(set(ln.x for ln in lines if drop + 12 < ln.tick < D - 30))))
    bo = [(o.x, o.y) for o in by[D].objs.values() if o.type == 0x0E and o.age <= 1]
    out("11-death", "explosion at %s; the bar gone %d ticks after its last punch" % (bo, bar["last"] + 1 - D))


def g_w2():
    name = "w2row"
    lines, header, lives = run(name)
    by = {ln.tick: ln for ln in lines}
    shots = [ln.tick for ln in lines if any(c == 0x09 for c, pc in ln.sounds)]
    txt = []
    for t in shots[:4]:
        hit = []
        for tt in range(t, t + 16):
            ln, pv = by.get(tt), by.get(tt - 1)
            if not ln or not pv:
                continue
            for k, o in ln.objs.items():
                p = pv.objs.get(k)
                if p and p.type == o.type and o.energy < p.energy:
                    hit.append("%02x %d>%d at tick %d x %d (+$2A %d)" % (o.type, p.energy, o.energy, tt, o.x, o.b2a))
        last = [tt for tt in range(t, t + 30) if by[tt].shots]
        xs = [list(by[tt].shots.values())[0].x for tt in last]
        txt.append("shot at %d: %s; the shot's x %d..%d over %d ticks" % (t, hit or "no hit", xs[0], xs[-1], len(xs)))
    out("W2-pass", " || ".join(txt))
    name = "w2"
    lines, header, lives = run(name)
    n09 = [ln.tick for ln in lines if any(c == 0x09 for c, pc in ln.sounds)]
    am = [ln.ammo for ln in lines if ln.weapon == 2]
    out("W-ammo", "w2 run: $09 sounded %d times; ammo first %02x last %02x; then weapon %d ammo %02x; most shots alive with weapon 2: %d" % (
        len(n09), am[0], am[-1], lines[-1].weapon, lines[-1].ammo, max(len(ln.shots) for ln in lines if ln.weapon == 2)))


def g_barx():
    for x in (740, 744, 748, 752, 756, 760, 764):
        name = "bar%d" % x
        lines, header, lives = run(name)
        by = {ln.tick: ln for ln in lines}
        fired = [ln.tick for ln in lines if any(c == 0x07 for c, pc in ln.sounds) and ln.tick > 300]
        s1d = [ln.tick for ln in lines if any(c == 0x1D and pc == 0x4B2C for c, pc in ln.sounds)]
        ends, prev = set(), {}
        for ln in lines:
            for k, sh in prev.items():
                if k not in ln.shots and ln.tick > 300:
                    ends.add(sh.x)
            prev = ln.shots
        bar = lives_of(name, 0x11)[0]
        out("bar x%d" % x, "RoboCop at x %d: %d shots, %d $1D requests (obj_step3 $4B2C), the shots' last x %s, the bar's energy %s" % (
            by[fired[0]].x if fired else -1, len(fired), len(s1d), sorted(ends), sorted(set(o.energy for t, o in bar["states"]))))


def g_diff():
    want = {0x01: "$01", 0x2B: "$2B", 0x1D: "$1D", 0x03: "$03", 0x04: "$04", 0x09: "$09", 0x05: "$05", 0x11: "$11", 0x0C: "$0C", 0x02: "$02"}
    for name in ("easy", "w0walk", "hard", "hardest"):
        lines, header, lives = run(name)
        dsw = header[0].split("$30C004 reads ")[1]
        first, hits = {}, {}
        for lf in lives:
            if lf["type"] not in want:
                continue
            o = lf["states"][0][1]
            if o.x < 0 or (lf["type"] == 0x02 and lf["first"] > 0 and o.act == 0 and o.b46 == 0 and o.y in (479, 735)):
                continue
            key = want[lf["type"]] + ("p" if o.b23 & 2 else "")
            e0 = max(oo.energy for t, oo in lf["states"][:2])
            first.setdefault(key, set()).add(e0)
            st = lf["states"]
            if any(oo.dying for t, oo in st) and lf["type"] in (0x09, 0x03, 0x0C, 0x05, 0x11):
                n1 = sum(1 for (t0, a), (t1, b) in zip(st, st[1:]) if a.energy - b.energy == 1)
                big = [a.energy - b.energy for (t0, a), (t1, b) in zip(st, st[1:]) if a.energy - b.energy > 1]
                hits.setdefault(key, []).append("%d+%s" % (n1, big) if big else str(n1))
        out("DIFF " + name, "$30C004 %s: energies at first sight %s; drops of 1 to kill (+ bigger ones) %s" % (
            dsw, " ".join("%s %s" % (k, sorted(v)) for k, v in sorted(first.items())), " ".join("%s %s" % (k, v) for k, v in sorted(hits.items()))))


def g_rate():
    name = "rate"
    lines, header, lives = run(name)
    by = {ln.tick: ln for ln in lines}
    shots = [ln.tick for ln in lines if any(c == 0x07 for c, pc in ln.sounds)]
    gaps = [b - a for a, b in zip(shots, shots[1:])]
    a = [g for g in gaps[:20]]
    out("fire rate", "weapon 0, attack pressed every other tick from tick 45: shots at ticks %s...; gaps %s; most shots alive %d" % (
        shots[:8], a, max(len(ln.shots) for ln in lines)))
    held = [t for t in shots if 155 <= t <= 225]
    out("fire held", "attack held 60 ticks (ticks 155-214): shots at %s" % held)
    # the single shots: up, up-right, crouched: speed and start
    for label, lo in (("up", 245), ("up-right", 280), ("crouched", 315)):
        t = next((t for t in shots if t >= lo), None)
        if t is None:
            continue
        pos = [(by[tt].tick, list(by[tt].shots.values())[0]) for tt in range(t, t + 12) if by[tt].shots]
        (ta, a_), (tb, b_) = pos[0], pos[1]
        out("shot " + label, "fired tick %d with RoboCop at (%d,%d): first line (%.2f,%.2f) = his x %+.2f, y %+.2f; a tick's move (%.3f,%.3f); alive %d lines" % (
            t, by[t].x, by[t].y, a_.fx, a_.fy, a_.fx - by[t].x, a_.fy - by[t].y, b_.fx - a_.fx, b_.fy - a_.fy, len(pos)))
    j = [ln for ln in lines if ln.state == 1]
    if j:
        ys = [480 - ln.y for ln in j]
        out("his jump", "state 1 on %d ticks; highest %d px (tick %d of the jump); heights %s" % (len(j), max(ys), ys.index(max(ys)) + 1, ys))
    p = [ln.tick for ln in lines if ln.x != lines[0].x]
    out("his walk", "x by tick while R was held (up-right): %s" % [by[t].x for t in range(278, 290)])


def g_van():
    for name in ("quiet", "clear", "w0walk", "vantouch", "vanpunch", "vanstand", "easy", "hardest"):
        try:
            lines, header, lives = run(name)
        except FileNotFoundError:
            continue
        by = {ln.tick: ln for ln in lines}
        T = next((ln.tick for ln in lines if ln.boss_point), None)
        if T is None:
            continue
        vans = lives_of(name, 0x0C)
        if not vans:
            out("VAN " + name, "boss point T=%d, no van" % T)
            continue
        van = vans[0]
        st = van["states"]
        V0 = van["first"]
        age = {t: o.age for t, o in st}
        s = lambda c, pc=None: [t - T for t in snd_ticks(name, c, pc) if t >= T]
        fade = [t - T for ln in lines for c, pc in ln.sounds if 0xC2 <= c <= 0xDE and pc == 0x2BDC for t in [ln.tick]]
        riders = [lf for lf in lives_of(name, 0x01, 5)]
        txt = "T=%d camera %d R x %d; fade $C2-$DE at T+%s..%s (%d); $03 T+%s; $C0 T+%s; $38 T+%s; van first line T+%d at (%.0f,%.0f) e%d pal %d; riders %s" % (
            T, by[T].cam_x, by[T].x, fade[0], fade[-1], len(fade), s(0x03), s(0xC0, 0x2C32), s(0x38), V0 - T, st[0][1].fx, st[0][1].fy,
            st[0][1].energy, st[0][1].pal, [(r["states"][0][1].x, r["states"][0][1].y, r["states"][0][1].gun, r["states"][0][1].list) for r in riders])
        out("VAN " + name, txt)
        v4d = [age.get(t) for t in snd_ticks(name, 0x4D, 0x34CA)]
        shells = [age.get(t) for t in snd_ticks(name, 0x28)]
        xs = [o.fx for t, o in st if not o.dying and o.age > 40 and (o.hit & 3)]
        drops = [(age[t1], a.energy, b.energy) for (t0, a), (t1, b) in zip(st, st[1:]) if b.energy != a.energy]
        D = next((t for (t0, a), (t, b) in zip(st, st[1:]) if a.energy > 0 and b.energy == 0), None)
        txt = "$4D at van ages %s; shells ($28) at ages %s (gaps %s); x range while alive %.2f..%.2f; hits (age, from, to) %s" % (
            v4d, shells[:8], sorted(set(b - a for a, b in zip(shells, shells[1:]) if a and b)), min(xs) if xs else 0, max(xs) if xs else 0, drops[:20])
        out("VAN " + name, txt)
        if D is None:
            continue
        hitc = {t: o.hit for t, o in st}
        S = next((t for t in snd_ticks(name, 0x19) if t >= D), None)
        txt = "D=T+%d (age %d): score %+d; +$27 at D %02x, D+1 %02x; x at D+1 %.2f; " % (
            D - T, age[D], by[D].score - by[D - 1].score, hitc[D], hitc.get(D + 1, 0), dict(st)[D + 1].fx)
        if S:
            xS = dict(st)[S].fx
            ps = [lf for lf in run(name)[2] if lf["first"] > S and lf["states"][0][1].b23 & 2]
            txt += "S=D+%d ($19 and $1A in tick %s: %s) rests at x %.4f; door +$39 by S+: %s; passengers at S+%s: %s" % (
                S - D, S, sorted("%02x" % c for c, pc in by[S].sounds if c in (0x19, 0x1A)), dict(st)[S + 2].fx,
                [(t - S, v) for v, t, a, n in frame_runs({"states": [(t, o) for t, o in st if t >= S - 1]}, key=lambda o: o.b[0x39])][:3],
                [lf["first"] - S for lf in ps], ["%02x.%d e%d g%d p%d" % (lf["type"], lf["variant"], max(o.energy for t, o in lf["states"][:2]),
                                                 lf["states"][0][1].gun, lf["states"][0][1].pal) for lf in ps])
            C = next((ln.tick for ln in lines if ln.endst == 1), None)
            if C:
                e = {v: t for v, t in [(ln.endst, ln.tick) for ln in reversed(lines) if ln.endst]}
                last = max(lf["last"] for lf in ps)
                txt += "; C=T+%d = last passenger's last line + %d; end states first lines C+: %s; $4A C+%s $4C C+%s $3B C+%s; clock at C %04x flags %x" % (
                    C - T, C - last, {k: v - C for k, v in sorted(e.items())}, [t - C for t in snd_ticks(name, 0x4A) if t > C],
                    [t - C for t in snd_ticks(name, 0x4C)], [t - C for t in snd_ticks(name, 0x3B)], by[C].clock, by[C].clock_flags)
        out("VAN " + name, txt)


def g_vantouch():
    for name in ("vantouch", "vanpunch"):
        lines, header, lives = run(name)
        by = {ln.tick: ln for ln in lines}
        van = lives_of(name, 0x0C)[0]
        st = van["states"]
        ev = []
        for (t0, a), (t1, b) in zip(st, st[1:]):
            if b.energy != a.energy:
                ln, pv = by[t1], by[t0]
                ev.append("age %d: van %d>%d, his %d>%d, push %d, state %d, snd %s, his x %d van x %.0f" % (
                    b.age, a.energy, b.energy, pv.energy, ln.energy, ln.push if ln.push < 128 else ln.push - 256, ln.state,
                    ["%02x" % c for c, pc in ln.sounds if c in (0x0B, 0x1D, 0x3F)], ln.x, b.fx))
        st4 = runs_of([ln.state == 4 for ln in lines])
        kb = [n for v, i, n in st4 if v]
        out("VAN " + name, " | ".join(ev[:13]) + " || knock-back runs (ticks in state 4): %s" % sorted(set(kb)))


def g_misc():
    # the continue
    name = "mortal"
    lines, header, lives = run(name)
    by = {ln.tick: ln for ln in lines}
    snd = rl.sounds(os.path.join(ROOT, name))
    dead = next((ln.tick for ln in lines if ln.energy == 0), None)
    st6 = [ln.tick for ln in lines if ln.state == 6]
    gap = [(a.tick, b.frame - a.frame) for a, b in zip(lines, lines[1:]) if b.frame - a.frame > 60 and a.tick > 40]
    if dead and gap:
        g = gap[0][0]
        a, b = by[g], by[g + 1]
        after = [(f - b.frame, "%02x" % c) for f, t, c, pc in snd if f >= a.frame and c in (0x30, 0x4A, 0x35, 0x38, 0x3E, 0x3C, 0x01, 0xC0)][:9]
        fr = [t for t in range(g + 1, g + 80) if all(k in by[t - 1].objs and by[t - 1].objs[k].age == o.age for k, o in by[t].objs.items())]
        out("S2-continue", "energy 0 at tick %d; state 6 on ticks %d-%d; the play loop stops after tick %d for %d frames; before/after: RoboCop (%d,%d)/(%d,%d) camera %d/%d clock %04x/%04x energy %d/%d weapon %d/%d spawn pointer %06x/%06x objects %d/%d projectiles %d/%d score %d/%d grace $FFB54F %02x/%02x; sounds (frames from the first line after, cmd) %s; objects still on ticks %s-%s (%d)" % (
            dead, st6[0], st6[-1], g, gap[0][1], a.x, a.y, b.x, b.y, a.cam_x, b.cam_x, a.clock, b.clock, a.energy, b.energy, a.weapon, b.weapon,
            a.spawn_ptr, b.spawn_ptr, len(a.objs), len(b.objs), len(a.projs), len(b.projs), a.score, b.score, a.grace, b.grace, after,
            fr[0] if fr else None, fr[-1] if fr else None, len(fr)))
    # the pace and the table's use
    for name in ("clear", "quiet", "w0walk"):
        lines, header, lives = run(name)
        T = next((ln.tick for ln in lines if ln.boss_point), len(lines) - 1)
        segs = []
        for lo, hi, label in ((40, 520, "upper floor"), (520, 700, "way down"), (700, T, "lower floor"), (T, len(lines) - 1, "from the boss point")):
            hi = min(hi, len(lines) - 1)
            if hi <= lo:
                continue
            segs.append("%s %.2f frames a tick (%.1f ticks/s; objects max %d)" % (label, (lines[hi].frame - lines[lo].frame) / (hi - lo),
                        57.44 * (hi - lo) / (lines[hi].frame - lines[lo].frame), max(len(ln.objs) for ln in lines[lo:hi])))
        out("S2-pace " + name, "; ".join(segs) + "; most objects in the table %d, most projectiles %d" % (max(len(ln.objs) for ln in lines), max(len(ln.projs) for ln in lines)))
    # the camera's locks along the quiet walk
    lines, header, lives = run("quiet")
    rr = runs_of([(ln.lock, ln.lock2) for ln in lines])
    out("S2-locks", "($FF8FA9, $FFB540) x ticks from tick: " + " ".join("%02x/%02xx%d@%d(cam %d,%d)" % (v[0], v[1], n, lines[i].tick, lines[i].cam_x, lines[i].cam_y) for v, i, n in rr if n > 3)[:700])
    # the pickup left alone (w0walk): its timer
    lines, header, lives = run("w0walk")
    for kind in (1, 0):
        allp = [(ln.tick, c.timer) for ln in lines for c in ln.solids.values() if c.type == kind and c.flags & 0x80 and c.timer]
        if not allp:
            continue
        rr = runs_of([tm >> 15 for t, tm in allp])
        out("SOL-timer t%d" % kind, "pickup type %d: its countdown (+$12) runs on lines %d-%d; first %04x; steady (bit 15 clear) %s lines, blinking %s lines; last %04x; weapon at the end of the run %d" % (
            kind, allp[0][0], allp[-1][0], allp[0][1], [n for v, i, n in rr if v == 0], [n for v, i, n in rr if v == 1], allp[-1][1], lines[-1].weapon))
    # which punch breaks crate 7, and the punch's length
    for name in ("clear", "quiet", "w0walk"):
        lines, header, lives = run(name)
        t = next((ln.tick for ln in lines if any(c.type == 1 for c in ln.solids.values())), None)
        if t:
            ln = lines[t]
            out("SOL-crate7 " + name, "broken at tick %d: RoboCop (%d,%d), joystick $FF8DD0 at ticks t-3..t: %s (bit 1 = down)" % (
                t, ln.x, ln.y, ["%02x" % lines[k].joy for k in range(t - 3, t + 1)]))


def g_types():
    name = "stand586"
    lines, header, lives = run(name)
    by = {ln.tick: ln for ln in lines}
    # $2B: frames and death
    b = [lf for lf in lives_of(name, 0x2B)][0]
    D = next(t for t, o in b["states"] if o.dying)
    out("2B", "S=%d at (%.0f,%.0f): vx %s; walk frames %s; killed by its touch at tick %d (score %+d, his energy %+d); death (frame, air) %s; gone %d ticks after" % (
        b["first"], b["states"][0][1].fx, b["states"][0][1].fy, sorted(set(o.vx for t, o in b["states"] if not o.dying)), fr_txt(b, hi=D, n=7), D,
        by[D].score - by[D - 1].score, by[D].energy - by[D - 1].energy, fr_txt(b, lo=D, key=lambda o: (o.frame, o.air)), b["last"] + 1 - D))
    hop = [(o.fx, o.fy, o.vx, o.vy) for t, o in b["states"] if t >= D][:24]
    out("DEATH-hop", "from the kill: vx %.1f, vy first %s; highest %.0f px after %d ticks; back on the ground after %d ticks; x moved %.0f" % (
        hop[1][2], [h[3] for h in hop[:3]], hop[0][1] - min(h[1] for h in hop), [h[1] for h in hop].index(min(h[1] for h in hop)),
        next(i for i, h in enumerate(hop) if i > 2 and h[1] == hop[0][1]), abs(hop[23][0] - hop[0][0])))
    # $01 v1 (record 10) and v3 (record 13): the scripts as they play
    for v in (1, 3):
        lf = [lf for lf in lives_of(name, 0x01, v) if lf["first"] == 138][0]
        D = next((t for t, o in lf["states"] if o.dying), lf["last"])
        out("01-scripts v%d" % v, "(act, vx) x ticks: %s; distance to RoboCop when the walk ends: %s" % (
            " ".join("%02x/%.0fx%d" % (a_, vx, n) for (a_, vx), t, a, n in frame_runs({"states": [(t, o) for t, o in lf["states"] if t < D]}, key=lambda o: (o.act, o.vx))[:9]),
            [abs(o.fx - by[t].x) for (t, o), (t2, o2) in zip(lf["states"], lf["states"][1:]) if o.act in (1, 10, 6) and o2.act == 5][:1]))
    name = "quiet"
    lines, header, lives = run(name)
    by = {ln.tick: ln for ln in lines}
    lf = [lf for lf in lives_of(name, 0x01, 2) if not (lf["states"][0][1].b23 & 2)][0]
    D = next((t for t, o in lf["states"] if o.dying), lf["last"])
    out("01-v2", "record 63: (act, frame, vx) x ticks: %s" % " ".join("%02x/%d/%.0fx%d" % (a_, f, vx, n) for (a_, f, vx), t, a, n in
        frame_runs({"states": [(t, o) for t, o in lf["states"] if t < D]}, key=lambda o: (o.act, o.frame if o.act != 1 and o.act != 9 else 0, o.vx))[:8]))
    # a burst of a $01 with gun 2 (record 26 on its ledge)
    lf = [lf for lf in lives_of(name, 0x01, 4) if lf["states"][0][1].gun == 2][0]
    fire = [(t, o) for t, o in lf["states"] if o.act == 4]
    rr = runs_of([o.act for t, o in lf["states"]])
    b = [t for t, p in proj_births(name) if p.type == 2 and abs(p.fy - lf["states"][0][1].fy) < 40 and lf["first"] <= t <= lf["last"]]
    f0 = fire[0][0]
    out("01-fire", "record 26 (gun 2): action 4 lasts %s ticks; bullets (type 2) at ticks of its first fire action: %s" % (
        sorted(set(n for v, i, n in rr if v == 4)), [t - f0 for t in b if 0 <= t - f0 < 20]))
    # thrower v1: speed and where it stops
    lf = lives_of(name, 0x1D, 1)[0]
    stop = next((o for t, o in lf["states"] if o.act == 2), None)
    tstop = next((t for t, o in lf["states"] if o.act == 2), None)
    out("1D-nums", "v1 S=%d: vx %s; first throw action at tick %d at x %.1f = camera + %.1f" % (
        lf["first"], sorted(set(o.vx for t, o in lf["states"] if o.act == 1)), tstop, stop.fx, stop.fx - by[tstop].cam_x))
    # bullets: his loss, the $82 floor, sparks
    losses = {}
    for a, b_ in zip(lines, lines[1:]):
        gone = [p for k, p in a.projs.items() if k in b_.projs and b_.projs[k].state != p.state and p.type in (1, 2)]
    types07 = sorted(set(o.type for ln in lines for o in ln.objs.values()))
    out("07-not-bike", "object types ever in the table (quiet walk): %s" % " ".join("%02x" % t for t in types07))


def g_last():
    # the thrower's removal margin: every $1D seen behind the camera, and where obj_after freed one
    far, freed = 0, []
    for name in ("quiet", "clear", "w0walk", "easy", "hard", "hardest", "vantouch"):
        lines, header, lives = run(name)
        by = {ln.tick: ln for ln in lines}
        for lf in lives_of(name, 0x1D):
            for t, o in lf["states"]:
                if not o.dying:
                    far = max(far, by[t].cam_x - o.x)
            if lf["last"] + 1 in by and any(("-%d:1d/00773e" % lf["slot"]) in e for e in by[lf["last"] + 1].events):
                o = lf["states"][-1][1]
                freed.append((name, lf["last"] + 1, round(o.fx + o.vx, 1) - by[lf["last"] + 1].cam_x))
    out("REMOVAL $1D", "a live thrower seen up to %d px left of the camera; freed by obj_after ($773E) at x - camera (from its last line + vx): %s" % (far, freed[:6]))
    # bullets and the floors
    name = "quiet"
    lines, header, lives = run(name)
    ends = {"street x<768 (cells $81)": [], "walkway x 768-959 (cells $82)": []}
    prev = {}
    for ln in lines:
        if ln.cam_y != 256:
            prev = ln.projs
            continue
        for k, p in prev.items():
            q = ln.projs.get(k)
            if p.type in (1, 2) and p.vy > 0 and p.state == 0 and (q is None or q.state != 0 or q.type != p.type):
                key = "street x<768 (cells $81)" if p.fx < 768 else ("walkway x 768-959 (cells $82)" if p.fx < 960 else None)
                if key:
                    ends[key].append(round(p.fy))
        prev = ln.projs
    out("BULLETS", "falling bullets' last y while flying, by floor: " + "; ".join("%s: %d bullets, y %s" % (k, len(v), sorted(set(v))[:12]) for k, v in ends.items()))
    # the riders' fire, the shell, a passenger's way out (the quiet walk: the van left alone; clear: the passengers)
    lines, header, lives = run(name)
    by = {ln.tick: ln for ln in lines}
    van = lives_of(name, 0x0C)[0]
    age = {t: o.age for t, o in van["states"]}
    vx = {t: o for t, o in van["states"]}
    pb = [(t, p) for t, p in proj_births(name) if t in age]
    r1 = [age[t] for t, p in pb if p.type == 2 and abs((p.fy - p.vy) - 655) < 70 and abs((p.fx - p.vx) - (vx[t].fx - 40)) < 34]
    r2 = [age[t] for t, p in pb if p.type == 1 and abs((p.fy - p.vy) - 655) < 70 and abs((p.fx - p.vx) - (vx[t].fx - 16)) < 34]
    sh = [(age[t], p) for t, p in pb if p.type == 5]
    out("VAN riders", "rider 1 (type 2 bullets) at van ages %s; rider 2 (type 1) at %s (gaps %s)" % (
        r1[:12], r2[:8], sorted(set(b - a for a, b in zip(r2, r2[1:])))))
    if sh:
        a0, p = sh[0]
        t0 = next(t for t, pp in pb if pp is p)
        out("VAN shell", "first shell at van age %d: first line (%.3f,%.3f) v(%.4f,%.4f) dir %d speed %d; the van at (%.2f,%.0f): start = van x %+.2f, y %+.2f; his losses of 4 in the run: %d" % (
            a0, p.fx, p.fy, p.vx, p.vy, p.dir, p.speed, vx[t0].fx, vx[t0].fy, p.fx - p.vx - vx[t0].fx, p.fy - p.vy - vx[t0].fy,
            sum(1 for a, b in zip(lines, lines[1:]) if a.energy - b.energy == 4)))
    name = "clear"
    lines, header, lives = run(name)
    ps = [lf for lf in lives if lf["states"][0][1].b23 & 4 and lf["type"] != 0x0E]
    txt = []
    for lf in ps[:3]:
        st = lf["states"][:30]
        rr = frame_runs({"states": st}, key=lambda o: (o.act, o.hit, o.list, o.b23 & 6, o.frame if o.act == 1 else 0))
        txt.append("%02x.%d: (act, +$27, list, +$23&6, frame) x ticks %s; x %s; y %s" % (
            lf["type"], lf["variant"], " ".join("%sx%d" % (v, n) for v, t, a, n in rr[:9]), [round(o.fx) for t, o in st[:18:4]], [round(o.fy) for t, o in st[15:27]]))
    out("VAN way out", " || ".join(txt))
    # the hostage while held, the skipped shows
    name = "stand442"
    hs = lives_of(name, 0x04)[0]
    out("P hostage", "held: frames %s; +$14 %s; her x - his x while he walks in: %s" % (
        fr_txt(hs, n=6), sorted(set(o.face for t, o in hs["states"])),
        sorted(set(round(o.fx - t3.fx, 1) for (t, o), (tt, t3) in zip(hs["states"][:25], lives_of(name, 0x03)[0]["states"][:25])))))
    name = "pairtouch"
    tk = lives_of(name, 0x03)[0]
    lines, header, lives = run(name)
    by = {ln.tick: ln for ln in lines}
    rr = frame_runs(tk, key=lambda o: (o.act, o.hit))
    out("P07 skip", "taker with RoboCop walking into him: (act, +$27) x ticks: %s; bullets fired by him: %d" % (
        " ".join("%02x/%dx%d" % (a_, h, n) for (a_, h), t, a, n in rr[:16]),
        sum(1 for t, p in proj_births(name) if p.type == 1 and abs(p.fy - 432) < 2)))


GROUPS = {"start": g_start, "clock": g_clock, "doors": g_doors, "saw": g_saw, "pair": g_pair, "gun": g_gun, "thrower": g_thrower, "bike": g_bike, "bar": g_bar, "w2": g_w2, "barx": g_barx, "diff": g_diff, "rate": g_rate, "van": g_van, "vantouch": g_vantouch, "misc": g_misc, "types": g_types, "last": g_last}

if __name__ == "__main__":
    for g in (sys.argv[3:] or GROUPS):
        GROUPS[g]()
