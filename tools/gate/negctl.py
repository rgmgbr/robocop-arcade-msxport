#!/usr/bin/env python3
"""negctl.py RUN --roms DIR --rom NAME [--trace DIR] [--work DIR] [--conv DIR]

The gate's negative controls: each one breaks a copy of a passing run's data in one known way and the
gate it belongs to must print FAIL. A control whose gate still prints PASS is a broken gate: this tool
then prints FAIL itself and exits 1.

RUN: a run folder that passed (tools/gate/gate.tcl's OUT, with the Expert's runs e_m1, e_m2 and, for
the last control, the same-logic record e_r1 and its replay e_s1; their traces in --trace, RUN by
default). DIR/game_NAME.rom and its labels: the ROM of those runs. The copies go to --work (RUN/negctl
by default); RUN itself is only read.

  1 frames     one VRAM byte of a dump changed (a pixel pair of the play field shown, right of centre)
  2 split      one frame's split (from the display off, R#1 = 34, to the display on) a line later:
               the display off past line 200's latch, as an interrupt held up too long would do
  3 immscan    one frame's first palette write of the split moved from the blank lines into display
               line 100, shown with the display on
  4 gap3       one S#1 read that took FH: its next port 99h pair moved to 14 us and 19 us after it
  5 idelay     the same log as 2: a late display off
  6 holds      10 held passes of `tick` (20 VBLs) put into a hold log
  7 speed      the logs of ticks and pictures stopped for 20 VBLs before a tick (every later line
               0.334 s and 20 VBLs later), against the unbroken logs as the reference
  8 stops      the same logs: a stop more than the reference allows
  9 same logic one logic byte (rx) changed at one tick of a replay's RAM trace
Before each, the unbroken data must PASS the same gate (a control proves nothing on data that fails).

Prints each control's two verdict lines, then "PASS|FAIL negative controls: N of N gates failed as
they must".
"""
from __future__ import annotations

import argparse
import contextlib
import io
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frames  # noqa: E402
import gap3  # noqa: E402
import holds  # noqa: E402
import idelay  # noqa: E402
import immscan  # noqa: E402
import speed  # noqa: E402
import split  # noqa: E402
import stops  # noqa: E402
import trram  # noqa: E402
from gatelib import TPL, TPU, GateError, Labels, run_main, tl_frames, tl_grid, tl_pos, verdict  # noqa: E402

VBL_S = 1 / 59.92                   # a VBL of a 60 Hz machine (s)


def retime(line: str, old: str, new: str) -> str:
    assert line.count(old) == 1, old
    return line.replace(old, new)


def lone_tick(ticks: str, pics: str, after: float) -> float:
    """The time of the first tick after `after` s that is alone between two pictures shown."""
    with open(ticks) as f:
        tt = [float(l.split()[0]) for l in f if l.strip()]
    with open(pics) as f:
        pp = [float(l.split()[0]) for l in f if l.strip()]
    for a, b in zip(pp, pp[1:]):
        inside = [t for t in tt if a <= t < b]
        if a >= after and len(inside) == 1:
            return inside[0]
    raise GateError("negctl: no picture of one tick after %g s" % after)


def edit_tl(src: str, dst: str, edit) -> str:
    """Copies a timing log with one frame's line changed by edit(line, grid) (the first frame, from
    the 1000th on, the scene in play, where edit returns a new line). Returns what was changed."""
    v0, period, _ = tl_grid(tl_frames(src))
    done = None
    with open(src) as f, open(dst, "w") as g:
        for n, line in enumerate(f):
            if done is None and n >= 1000:
                r = edit(line, v0, period)
                if r:
                    line, done = r
            g.write(line)
    if done is None:
        raise GateError("negctl: no frame of %s to break" % src)
    return done


def late_off(line, v0, period):
    """The whole split, from its display off to its display on, a line later: an interrupt held up."""
    m = re.search(r" R1=34@(\d+).*? R1=98@\d+", line)
    if not m:
        return None
    late = re.sub(r"@(\d+)", lambda q: "@%d" % (int(q.group(1)) + TPL), m.group(0))
    return (line[:m.start()] + late + line[m.end():],
            "frame %d: the split, from its display off to its display on, a line later" % tl_pos(int(m.group(1)), v0, period)[0])


def pal_shown(line, v0, period):
    m = re.search(r" R1=34@\d+.*? (P\d+=[\d,]+)@(\d+)", line)
    if not m:
        return None
    t = int(m.group(2))
    k, ln, _ = tl_pos(t, v0, period)
    if not 200 <= ln <= 202:
        return None
    return (retime(line, " %s@%d" % (m.group(1), t), " %s@%d" % (m.group(1), t - (ln - 100) * TPL)),
            "frame %d: %s moved from display line %d to line 100" % (k, m.group(1), ln))


def short_gap(line, v0, period):
    m = re.search(r" H@\d+\S* S1/([0-9a-f]{4})@(\d+) w@(\d+) W@(\d+)", line)
    if not m:
        return None
    t = int(m.group(2))
    new = line.replace(" w@%s W@%s" % (m.group(3), m.group(4)), " w@%d W@%d" % (t + int(14 * TPU), t + int(19 * TPU)), 1)
    return new, "the S#1 read at %s that took FH: its pair 14 us and 19 us after it" % m.group(1)


def stopped(src: str, dst: str, at: float, vbls: int) -> None:
    """A log of ticks or pictures with every line from `at` s on `vbls` VBLs later."""
    with open(src) as f, open(dst, "w") as g:
        for line in f:
            p = line.split()
            if p and float(p[0]) >= at:
                p[0] = "%.5f" % (float(p[0]) + vbls * VBL_S)
                p[1] = str((int(p[1]) + vbls) & 255)
                line = " ".join(p) + "\n"
            g.write(line)


class Controls:
    def __init__(self, a):
        self.a = a
        self.run = a.run
        self.work = a.work or os.path.join(a.run, "negctl")
        os.makedirs(self.work, exist_ok=True)
        self.lab = Labels(os.path.join(a.roms, "game_" + a.rom))
        self.n = self.good = 0
        self.lines = []

    def src(self, name: str) -> str:
        p = os.path.join(self.run, name)
        if not os.path.exists(p):
            raise GateError("negctl: the run has no %s" % name)
        return p

    def w(self, name: str) -> str:
        return os.path.join(self.work, name)

    def control(self, title: str, what: str, before, after) -> None:
        """before(), after() -> (ok, gate, text, lines): the gate on the unbroken data, then on the broken."""
        self.n += 1
        with contextlib.redirect_stdout(io.StringIO()):
            b, a = before(), after()
        ok = b[0] and not a[0]
        self.good += ok
        self.lines += ["%d %s: %s" % (self.n, title, what),
                       "    unbroken: %s %s: %s" % ("PASS" if b[0] else "FAIL", b[1], b[2]),
                       "    broken:   %s %s: %s" % ("PASS" if a[0] else "FAIL", a[1], a[2]),
                       "    -> %s" % ("the gate fails as it must" if ok else "BROKEN CONTROL: " + (
                           "the unbroken data does not pass" if not b[0] else "the gate did not see it"))]
        print("\n".join(self.lines[-4:]))

    def all(self):
        lab, w, src = self.lab, self.w, self.src
        # 1 frames: a byte of the shown page, display line 100, x 200-201
        dump = "e_m1_030"
        for ext in ("vram", "regs", "pal", "ram", "ramd", "ramf"):
            shutil.copy(src("dumps/%s.%s" % (dump, ext)), w("neg_frame.%s" % ext))
        with open(w("neg_frame.regs")) as f:
            regs = [int(x) for x in f.read().split()]
        at = ((regs[2] >> 5) & 3) * 0x8000 + ((regs[23] + 100) & 255) * 128 + 100
        with open(w("neg_frame.vram"), "r+b") as f:
            f.seek(at)
            old = f.read(1)[0]
            f.seek(at)
            f.write(bytes([old ^ 0xFF]))
        self.control("frames", "%s, VRAM byte %05Xh %02Xh -> %02Xh" % (dump, at, old, old ^ 0xFF),
                     lambda: frames.run(lab, [os.path.join(self.run, "dumps", dump)], self.a.conv),
                     lambda: frames.run(lab, [w("neg_frame")], self.a.conv))
        # 2, 3, 4, 5: the Expert's map 2 timing log
        tl = src("e_m2_tl.txt")
        what = edit_tl(tl, w("neg_off_tl.txt"), late_off)
        self.control("split", what, lambda: split.run([tl]), lambda: split.run([w("neg_off_tl.txt")]))
        what3 = edit_tl(tl, w("neg_pal_tl.txt"), pal_shown)
        self.control("immscan", what3, lambda: immscan.run([tl]), lambda: immscan.run([w("neg_pal_tl.txt")]))
        what4 = edit_tl(tl, w("neg_gap_tl.txt"), short_gap)
        self.control("gap3", what4, lambda: gap3.run(lab, [tl]), lambda: gap3.run(lab, [w("neg_gap_tl.txt")]))
        self.control("idelay", what, lambda: idelay.run(lab, [tl]), lambda: idelay.run(lab, [w("neg_off_tl.txt")]))
        # 6 holds: 10 held passes put after the log's 200th line
        hold = src("e_m2_hold.txt")
        with open(hold) as f:
            rows = f.readlines()
        i = next(k for k in range(200, len(rows)) if rows[k].startswith("T"))
        t, v = float(rows[i].split()[1]), int(rows[i].split()[3])
        extra = ["T %.4f vbl %d b_state 2 fo_busy 0 cam 0\n" % (t - (10 - k) * 2 * VBL_S, (v - (10 - k) * 2) & 255) for k in range(10)]
        with open(w("neg_hold.txt"), "w") as f:
            f.writelines(rows[:i] + extra + rows[i:])
        ref = w("neg_ref.tsv")
        if os.path.exists(ref):
            os.remove(ref)
        hr = [("e_m2", 30, 63, hold)]
        holds.run(hr, save=ref)
        self.control("holds", "10 held passes (20 VBLs) before %.2f s" % t,
                     lambda: holds.run(hr, ref), lambda: holds.run([("e_m2", 30, 63, w("neg_hold.txt"))], ref))
        # 7, 8 speed and stops: the game stopped for 20 VBLs at 45 s
        tk, pc = src("e_m2_ticks.txt"), src("e_m2_pics.txt")
        at = lone_tick(tk, pc, 45.0)
        stopped(tk, w("neg_ticks.txt"), at, 20)
        stopped(pc, w("neg_pics.txt"), at, 20)
        sr = [("e_m2", 30, 63, tk, pc)]
        br = [("e_m2", 30, 63, w("neg_ticks.txt"), w("neg_pics.txt"))]
        speed.run(sr, save=ref)
        stops.run(sr, save=ref)
        self.control("speed", "ticks and pictures stopped for 20 VBLs before the tick at %.2f s" % at,
                     lambda: speed.run(sr, ref), lambda: speed.run(br, ref))
        self.control("stops", "the same logs", lambda: stops.run(sr, ref, tol_stops=0, tol_lost=0),
                     lambda: stops.run(br, ref, tol_stops=0, tol_lost=0))
        # 9 same logic: rx's low byte at tick 300 of the replay's trace
        tdir = self.a.trace or self.run
        ha, hb = src("e_r1_ram.txt"), src("e_s1_ram.txt")
        shutil.copy(hb, w("neg_ram.txt"))
        shutil.copy(os.path.join(tdir, "e_s1.ram"), w("neg.ram"))
        names = trram.Names(lab, trram.blocks(hb))
        at = 299 * names.rec + names.index[lab("rx")]
        with open(w("neg.ram"), "r+b") as f:
            f.seek(at)
            old = f.read(1)[0]
            f.seek(at)
            f.write(bytes([old ^ 1]))
        # (the broken copy's header is neg_ram.txt, its trace neg.ram, beside it)
        self.control("same logic", "rx's low byte at tick 300 of e_s1's trace, %d -> %d" % (old, old ^ 1),
                     lambda: trram.run(lab, lab, ha, hb, tdir), lambda: self.neg_trram(ha, tdir))

    def neg_trram(self, ha: str, tdir: str):
        """trram on e_r1 against the broken copy: both traces in one folder."""
        for name in (os.path.basename(ha), "e_r1.ram"):
            srcp = ha if name.endswith(".txt") else os.path.join(tdir, name)
            if not os.path.exists(self.w(name)):
                os.symlink(srcp, self.w(name))
        return trram.run(self.lab, self.lab, self.w("e_r1_ram.txt"), self.w("neg_ram.txt"), self.work)


def main(argv: list) -> bool:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[1])
    ap.add_argument("run")
    ap.add_argument("--roms", required=True)
    ap.add_argument("--rom", required=True)
    ap.add_argument("--trace")
    ap.add_argument("--work")
    ap.add_argument("--conv")
    a = ap.parse_args(argv)
    c = Controls(a)
    c.all()
    ok = c.n > 0 and c.good == c.n
    verdict(ok, "negative controls", "%d of %d gates failed on their broken data as they must (and passed on the unbroken)" % (c.good, c.n))
    return ok


if __name__ == "__main__":
    run_main("negative controls", main)
