#!/usr/bin/env python3
"""Checks of the map 2 truth sheets against the refuter's own MAME runs (tools/mamerefute.lua).

usage: refute.py <command> <run folder> [options]
  ticks      the three tick counts and every object's own age against the lines
  timeline   every spawn, removal, score change, energy change, sound and note, a line each
  spawns     the spawn events against the list read from the program (--prog maincpu.bin)
  life       one object's life tick by tick (--slot N --at TICK)
  pace       frames a tick by 240-frame window
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refutelib as rl  # noqa: E402

NAMES = {0x01: "thug$01", 0x02: "gunman$02", 0x03: "taker$03", 0x04: "hostage$04", 0x05: "bike$05",
         0x06: "wheel$06", 0x09: "saw$09", 0x0A: "scenery$0A", 0x0B: "scenery$0B", 0x0C: "van$0C",
         0x0E: "boom$0E", 0x11: "bar$11", 0x19: "car$19", 0x1D: "thrower$1D", 0x1E: "grenade$1E",
         0x2B: "street$2B"}


def name(t):
    return NAMES.get(t, "type$%02X" % t)


def cmd_ticks(lines, header, args):
    n = len(lines)
    bad_a = [ln.tick for ln in lines[1:] if ln.a != 1]
    bad_b = [ln.tick for ln in lines[1:] if ln.b != 1]
    bad_q = [ln.tick for ln in lines[1:] if ln.q != 1]
    bad_r = [ln.tick for ln in lines[1:] if ln.r != "1"]
    print("lines %d (ticks 0-%d); frames %d-%d" % (n, lines[-1].tick, lines[0].frame, lines[-1].frame))
    print("task_19 fetches != 1 on %d lines %s" % (len(bad_a), bad_a[:10]))
    print("task_07 fetches != 1 on %d lines %s" % (len(bad_b), bad_b[:10]))
    print("$3EEE fetches != 1 on %d lines %s" % (len(bad_q), bad_q[:10]))
    print("$FF8006 read at $3644 not 0 on %d lines %s" % (len(bad_r), bad_r[:10]))
    lag = sum(ln.lag for ln in lines)
    print("lag passes %d" % lag)
    # every object's age: +1 a line while it lives in the same slot (same life)
    steps = {}
    prev = lines[0]
    for ln in lines[1:]:
        born = set()
        for e in ln.events:
            m = rl.EVENT.match(e)
            if m and m.group(1) == "+":
                born.add(int(m.group(2)))
        for slot, o in ln.objs.items():
            p = prev.objs.get(slot)
            if p is not None and slot not in born and p.type == o.type:
                d = (o.age - p.age) & 0xFFFF
                steps[d] = steps.get(d, 0) + 1
                if d != 1 and args.verbose:
                    print("  tick %d slot %d type %02x age %d -> %d" % (ln.tick, slot, o.type, p.age, o.age))
        prev = ln
    print("age steps of every object between two lines (step: count): %s" % dict(sorted(steps.items())))
    df = {}
    for a, b in zip(lines, lines[1:]):
        d = b.frame - a.frame
        df[d] = df.get(d, 0) + 1
    print("frames between two lines (frames: count): %s" % dict(sorted(df.items())))


def cmd_timeline(lines, header, args):
    for h in header[:2]:
        print(h)
    prev = lines[0]
    for ln in lines:
        if args.to is not None and ln.tick > args.to:
            break
        out = []
        for e in ln.events:
            m = rl.EVENT.match(e)
            if not m:
                out.append(e)
                continue
            kind, slot, typ, var, new, pc, rec = m.groups()
            slot, typ = int(slot), int(typ, 16)
            if kind == "+":
                o = ln.objs.get(slot)
                where = "(%d,%d) e%d" % (o.x, o.y, o.energy) if o else "(gone)"
                out.append("+%d %s.%s %s pc%s%s" % (slot, name(typ), var, where, pc, " rec@" + rec if rec else ""))
            elif kind == "-":
                o = prev.objs.get(slot)
                where = "(%d,%d)" % (o.x, o.y) if o else ""
                out.append("-%d %s %s pc%s" % (slot, name(typ), where, pc))
            else:
                out.append("~%d %s>%s pc%s" % (slot, name(typ), name(int(new, 16)), pc))
        if ln.score != prev.score:
            out.append("score %+d (%d)" % (ln.score - prev.score, ln.score))
        if ln.energy != prev.energy:
            out.append("energy %d>%d" % (prev.energy, ln.energy))
        if ln.weapon != prev.weapon or (ln.ammo != prev.ammo and args.ammo):
            out.append("weapon %d ammo %02x" % (ln.weapon, ln.ammo))
        if ln.state != prev.state:
            out.append("state %d>%d" % (prev.state, ln.state))
        if ln.endst != prev.endst:
            out.append("end %d>%d" % (prev.endst, ln.endst))
        if (ln.boss_seq, ln.boss_point) != (prev.boss_seq, prev.boss_point):
            out.append("boss seq %d point %d" % (ln.boss_seq, ln.boss_point))
        for o in ln.objs.values():
            p = prev.objs.get(o.slot)
            if p and p.type == o.type and o.energy != p.energy and o.age != 1:
                out.append("%d %s energy %d>%d" % (o.slot, name(o.type), p.energy, o.energy))
            if p and p.type == o.type and o.dying and not p.dying:
                out.append("%d %s dying at (%d,%d)" % (o.slot, name(o.type), o.x, o.y))
        for s in ln.solids.values():
            p = prev.solids.get(s.slot)
            if p is None:
                out.append("solid+%d t%02x (%d,%d)" % (s.slot, s.type, s.x, s.y))
            elif p.type != s.type:
                out.append("solid %d t%02x>t%02x (%d,%d)" % (s.slot, p.type, s.type, s.x, s.y))
        for k, p in prev.solids.items():
            if k not in ln.solids:
                out.append("solid-%d t%02x" % (k, p.type))
        if ln.sounds:
            out.append("snd " + " ".join("%02x@%x" % sp for sp in ln.sounds))
        if ln.notes:
            out.append("NOTE " + "; ".join(ln.notes))
        if out:
            print("%5d f%6d cam %4d,%3d R %4d,%3d | %s" % (ln.tick, ln.frame, ln.cam_x, ln.cam_y, ln.x, ln.y, " | ".join(out)))
        prev = ln


def cmd_spawns(lines, header, args):
    recs = rl.spawn_records(args.prog)
    by_addr = {r["addr"]: r for r in recs}
    print("the list at $DFD8: %d records, the end mark at $%X" % (len(recs), recs[-1]["addr"] + 24))
    got, prev = [], lines[0]
    for ln in lines:
        for e in ln.events:
            m = rl.EVENT.match(e)
            if not m or m.group(1) != "+" or not m.group(7):
                continue
            slot = int(m.group(2))
            rec = by_addr.get(int(m.group(7), 16))
            got.append((ln, prev, slot, rec, int(m.group(3), 16), int(m.group(4))))
        prev = ln
    print("obj_spawn events: %d" % len(got))
    print("rec tick type.v made-at(list) camera-before -> camera-at  trigger  first-seen(x,y) e pal gun list act tmr | checks")
    bad = 0
    for ln, prev, slot, rec, typ, var in got:
        o = ln.objs.get(slot)
        notes = []
        if rec is None:
            notes.append("NO RECORD")
        else:
            if rec["type"] != typ or rec["variant"] != var:
                notes.append("type differs")
            # the window rule on the camera the spawner saw: the camera of this line (task_06 runs before task_07?) or the line before
            okc = [c for c in ((ln.cam_x, ln.cam_y), (prev.cam_x, prev.cam_y))
                   if c[0] <= rec["tx"] <= c[0] + 256 and c[1] <= rec["ty"] <= c[1] + 256]
            if not okc:
                notes.append("TRIGGER OUTSIDE BOTH CAMERAS")
        if notes:
            bad += 1
        print("%2s %5d %02x.%d (%4d,%3d) cam %4d,%3d -> %4d,%3d trig %4d,%3d  seen %s | %s" % (
            rec["n"] if rec else "?", ln.tick, typ, var, rec["x"] if rec else -1, rec["y"] if rec else -1,
            prev.cam_x, prev.cam_y, ln.cam_x, ln.cam_y, rec["tx"] if rec else -1, rec["ty"] if rec else -1,
            ("(%.1f,%.1f) e%d pal%d gun%d list%d act%02x tmr%04x age%d" % (o.fx, o.fy, o.energy, o.pal, o.gun, o.list, o.act, o.tmr, o.age)) if o else "gone the same tick",
            " ".join(notes) or "ok"))
    order = [r["n"] for _, _, _, r, _, _ in got if r]
    print("in list order: %s; every record once: %s; %d lines with a note" % (
        order == sorted(order), order == list(range(len(recs))), bad))


def cmd_life(lines, header, args):
    for ln in lines:
        if ln.tick < args.at:
            continue
        o = ln.objs.get(args.slot)
        if o is None:
            if ln.tick > args.at:
                break
            continue
        if args.n and ln.tick >= args.at + args.n:
            break
        print("%5d f%6d %s vx %.4f vy %.4f face %d tmr %04x list %d drawn %d flash %d air %d st %02x b23 %02x | R %d,%d e%d st%d" % (
            ln.tick, ln.frame, o, o.vx, o.vy, o.face, o.tmr, o.list, o.drawn, o.flash, o.air, o.st, o.b23,
            ln.x, ln.y, ln.energy, ln.state))


def damage_events(lines, lives=None):
    """Every energy drop of every object: (tick, life, drop, cause, detail). Causes: P = his punch
    (the sound of obj_step4 at $5592 or $55A0 in the tick), T = its own touch (+$36 just set: 23-24),
    S = his shot (a shot gone, or weapon 2's +$2A set); the weapon is his at the line before."""
    out = []
    lives = lives or rl.lives(lines)
    by_tick = {ln.tick: ln for ln in lines}
    for life in lives:
        st = life["states"]
        for (t0, a), (t1, b) in zip(st, st[1:]):
            if b.energy < a.energy:
                ln, prev = by_tick[t1], by_tick[t0]
                punch = [c for c, pc in ln.sounds if pc in (0x5592, 0x55A0)]
                gone = [sh for k, sh in prev.shots.items() if k not in ln.shots or ln.shots[k].b[12] <= sh.b[12] and ln.shots[k].fx == sh.fx]
                if b.pause in (23, 24) and a.pause == 0:
                    cause = "T"
                elif punch and a.energy - b.energy == 4 and not (prev.weapon == 2 and b.b2a):
                    cause = "P"
                else:
                    cause = "S%d" % prev.weapon
                out.append((t1, life, a.energy - b.energy, cause, "shots gone %d" % len(gone)))
    return out


def cmd_hits(lines, header, args):
    lives = rl.lives(lines)
    dmg = damage_events(lines, lives)
    by_tick = {ln.tick: ln for ln in lines}
    print("# each object's life: slot type.variant first-tick at (x,y) energy | drops tick:-n:cause ... | dying at tick, score change in that tick | last tick")
    for life in lives:
        if args.type is not None and life["type"] != args.type:
            continue
        if life["type"] in (0x0A, 0x0B, 0x0E, 0x19, 0x06) and args.type is None:
            continue
        st = life["states"]
        t0, o0 = st[0]
        # the energy before the first line (an object can be hit in its first tick): the largest seen
        drops = ["%d:-%d:%s" % (t, d, c) for t, lf, d, c, _ in dmg if lf is life]
        dying = next((t for t, o in st if o.dying), None)
        sc = ""
        if dying is not None and dying - 1 in by_tick:
            sc = "score %+d, his energy %+d" % (by_tick[dying].score - by_tick[dying - 1].score,
                                               by_tick[dying].energy - by_tick[dying - 1].energy)
        print("%2d %s.%d tick %d (%d,%d) e%d | %s | %s | last %d (%d ticks)" % (
            life["slot"], name(life["type"]), life["variant"], t0, o0.x, o0.y, o0.energy, " ".join(drops) or "-",
            ("dying %d (+%d), %s" % (dying, dying - t0, sc)) if dying is not None else "never dying",
            life["last"], life["last"] - t0 + 1))


def runs(seq):
    """Run-length of a list: (value, first index, count)."""
    out = []
    for i, v in enumerate(seq):
        if out and out[-1][0] == v:
            out[-1][2] += 1
        else:
            out.append([v, i, 1])
    return out


def cmd_frames(lines, header, args):
    """One object's life as runs of (frame, act, hit, drawn): value x ticks, with the age at each run's start."""
    lives = rl.lives(lines)
    for life in lives:
        if args.type is not None and life["type"] != args.type:
            continue
        if args.slot is not None and life["slot"] != args.slot:
            continue
        if args.at and life["first"] != args.at:
            continue
        st = life["states"]
        keyf = (lambda o: (o.frame, o.act, o.hit, o.drawn, o.dying)) if not args.framesonly else (lambda o: o.frame)
        rr = runs([keyf(o) for _, o in st])
        print("%d %s.%d from tick %d at (%d,%d):" % (life["slot"], name(life["type"]), life["variant"], life["first"], st[0][1].x, st[0][1].y))
        for v, i, n in rr[:args.n or 200]:
            t, o = st[i]
            print("   tick %5d age %4d x %7.2f y %7.2f vx %7.4f: %s x %d" % (t, o.age, o.fx, o.fy, o.vx,
                  ("frame %d act %02x hit %02x drawn %d dying %d" % v) if not args.framesonly else "frame %d" % v, n))


def cmd_pace(lines, header, args):
    f0 = lines[0].frame
    w, start, i0 = 240, f0, 0
    print("frames from line 0: ticks, frames a tick, lag passes, objects max, projectiles max")
    while i0 < len(lines) - 1:
        i1 = i0
        while i1 < len(lines) - 1 and lines[i1 + 1].frame <= start + w:
            i1 += 1
        if i1 == i0:
            i1 = i0 + 1
        seg = lines[i0 + 1:i1 + 1]
        fr = lines[i1].frame - lines[i0].frame
        print("%6d-%6d: ticks %d-%d (%d), %.2f frames a tick, lag %d, objects %d, projectiles %d" % (
            lines[i0].frame - f0, lines[i1].frame - f0, seg[0].tick, seg[-1].tick, len(seg), fr / len(seg),
            sum(s.lag for s in seg), max(len(s.objs) for s in seg), max(len(s.projs) for s in seg)))
        start, i0 = lines[i1].frame, i1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command")
    ap.add_argument("run")
    ap.add_argument("--prog")
    ap.add_argument("--slot", type=int)
    ap.add_argument("--at", type=int, default=0)
    ap.add_argument("--n", type=int, default=0)
    ap.add_argument("--to", type=int)
    ap.add_argument("--ammo", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--type", type=lambda v: int(v, 16))
    ap.add_argument("--framesonly", action="store_true")
    args = ap.parse_args()
    lines, header = rl.load(args.run)
    globals()["cmd_" + args.command](lines, header, args)


if __name__ == "__main__":
    main()
