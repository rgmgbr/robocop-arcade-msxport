#!/usr/bin/env python3
"""negctl.py RUN --roms DIR --rom NAME [--cheat NAME] [--trace DIR] [--work DIR] [--conv DIR]

The gate's negative controls: each one breaks a copy of a passing run's data in one known way and the
gate it belongs to must print FAIL. A control whose gate still prints PASS is a broken gate: this tool
then prints FAIL itself and exits 1. Before each, the unbroken data must PASS the same gate (a control
proves nothing on data that fails).

RUN: a run folder that passed (tools/gate/gate.tcl's OUT) with the standard lists (gate, cheat, front)
and the same-logic records and replays on the same ROM (`rec`, `play ... s`: e_r1, e_s1, e_r2, e_s2;
their traces in --trace, RUN by default). DIR/game_NAME.rom and its labels: the ROM of those runs;
--cheat: its cheat build's (for the report's controls). The copies go to --work (RUN/negctl by
default); RUN itself is only read.

  the first gate's faults (g0)
   1 frames      one VRAM byte of a dump changed (a pixel pair of the play field shown)
   2 split       one frame's split (from the display off to the display on) a line later
   3 immscan     one frame's first palette write of the split moved into display line 100
   4 gap3        one S#1 read that took FH: its next port 99h pair 14 us and 19 us after it
   5 idelay      the same log as 2: a late display off
   6 holds       10 held passes of `tick` (20 VBLs) put into a hold log
   7 speed       the logs of ticks and pictures stopped for 20 VBLs before a tick
   8 stops       the same logs, with the gate's own tolerances
   9 same logic  one logic byte (rx) changed at one tick of a replay's RAM trace
  B1 a long stop and a game that stops for good (g0_check)
  10-12 speed, stops, holds: the game stopped for 54 VBLs (0.9 s) at 45 s in map 2
  13-15 speed, stops, holds: the game stopped for good at 45 s (every log ends there)
  M1 the split counted frame by frame
  16 split       one frame's split gone (its FH, its display off and on, the writes between)
  17 split       one frame's split 60 lines early (the display off at line 139)
  18 split       one frame's display on never written
  19 split       R#1 = 34 at line 100 and 98 at line 103 in one frame (three blank lines)
  20 split       the log cut in half (the job asked 2,300 VBLs)
  21 r800cmp     one frame of the turbo R without its split (its display off and on gone)
  22 idelay      a log with no split (every R#1 write gone)
  M2 which map, which moment
  23 frames      a dump of scene m2 whose RAM and list say map 1
  24 frames      a dump made 2 s after its second
  25 tunes       map 2's log without map 2's tune
  26 speed       map 2's window with its ticks on map 1
  27 same logic  a record and its replay whose first tick is on map 1 (scene m2kr: map 2)
  M3 what checkframe compares
  28 frames      the HUD's colour 15 changed in the split's list (the RAM)
  29 frames      288 pixels of the play field's top left (display x 40-63, y 4-15)
  30 frames      the V9958's R#25 3 -> 1 (its mask off)
  31 frames      R#7 1 -> 15 (a white border)
  32 frames      labels without `grade`
  33 frames      labels without `h_row`
  M4 the front
  34 front       32 bytes of the title's picture set to FFh
  M5 same logic
  35 same logic  a replay's trace cut to 300 ticks
  36 same logic  r_energy renamed r_power in the replay's labels, the energy changed at tick 600
  M6 the results and the ROM (report.py's first row)
  37 runs        the ROM replaced by its cheat build's bytes after the runs
  38 runs        the gate queue's result file without g_m1's line
  39 runs        the gate's job file with 10 of its 24 jobs
  M9 map 2's look (2026-11-14: a map 2 of maps 2-7's set; the run of a build that shows it)
  41 frames      a map 2 dump judged with stage 1's set (checkframe's CHECKFRAME_SET=st1)
  42 frames      a map 2 dump's gunman up high of object palette 8 drawn from palette 10's atlas
                 (CHECKFRAME_ATLAS=one)
  43 frames      a map 2 dump whose enemy sprite's DR_MIR is flipped (the picture not its type's)
  44 palseq      one VBL write of map 2's entry 8 in e_m2's timing log as map 1's (a stale palette)
  45 texts       the cheat chain's READY? on map 2 with its entry 11 map 2's red (its edge not map 1's)
  54 palseq      one VBL write of map 2's entry 14 in e_m2's play (no T1: the texts not shown) as the texts'
                 white (b6h: their colours are accepted only while the texts hold the palette)
  M8 the bank lists (far4 to far7: a build has them when its labels name FAR<n>_BANK)
  40 runs        a FAR5 .bin of another build beside the ROM (the cheat build's .far5.bin, or its
                 .far3.bin when it has no FAR5 or the same one); the unbroken copy has the ROM's own
                 FAR5 there. A build without FAR5 (test92) gets one in a copy of its labels:
                 FAR5_BANK = FAR3_BANK + 2, FAR3's labels as FAR5's, the ROM's bytes of that bank

  M10 characters first and item D (cf2e, 2026-11-15)
  46 frames      a dump with a projectile drawn by the VDP judged without D's pictures (CHECKFRAME_NOPV=1)
  47 frames      a 9th sprite on a line: transparent sprites put in front of the table on the line of a
                 shown character's layer (the table's other entries moved down), so the VDP leaves it out
  48 frames      a dump whose pv_due says the last picture's job never ran (its projectiles stood)
  49 frames      a dump whose pv_due says a projectile switched in was not drawn
  50 frames      e_m1_030 with its .ramf cut before pv_slot (a dump of F200h-F34Fh: an old dump)
  51 frames      a dump with a tier-1 projectile over a character judged with tier 1 behind the characters
                 (CHECKFRAME_ORDER=behind)
  52 frames      a dump with a tier-2 projectile under a character judged with every projectile in front
                 (CHECKFRAME_ORDER=notier)
  53 same logic  the byte after the first solid's map-word mask (PAL_RAM+SDR_OBJ+SO_MP+1) changed at tick 300
                 of e_s2 (map 2); (cf2's budget mask, bx_b+6..bx_b+15, lies inside the picture's RAM that
                 the older words mask: E3E8h-E40Fh, no logic byte beside it)
  A control whose data the run lacks (42: no map 2 dump with a gunman up high in object palette 8; 48, 49:
  a build without PV_FLAGS; 46, 51, 52: no such dump) is listed NOT RUN and fails the verdict. The dumps
  searched are the run's: its lists' and a replay's ticks (play's KDUMPS: OUT/dumps/<tag>_t<tick>).

Prints each control's two verdict lines, then "PASS|FAIL negative controls: N of N gates failed as
they must".
"""
from __future__ import annotations

import argparse
import contextlib
import glob
import io
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frames  # noqa: E402
import front  # noqa: E402
import gap3  # noqa: E402
import holds  # noqa: E402
import idelay  # noqa: E402
import immscan  # noqa: E402
import palseq  # noqa: E402
import texts  # noqa: E402
import r800cmp  # noqa: E402
import report  # noqa: E402
import speed  # noqa: E402
import split  # noqa: E402
import stops  # noqa: E402
import trram  # noqa: E402
import tunes  # noqa: E402
from gatelib import PAGE, TPL, TPU, GateError, Labels, run_main, state, tl_frames, tl_grid, tl_pos, verdict  # noqa: E402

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


def at_place(v0: int, period: int, k: int, line: int, tick: int) -> int:
    """The time of a raster place (gatelib.tl_pos's inverse)."""
    return v0 - 212 * TPL - 202 + k * period + line * TPL + tick


def split_frame(line, v0, period):
    """(the frame, the split's display off's time) of a log line whose split is in display line 199."""
    m = re.search(r" R1=34@(\d+)", line)
    if not m or " R1=98@" not in line[m.end():]:
        return None
    k, ln, _ = tl_pos(int(m.group(1)), v0, period)
    return (k, m) if ln == 199 else None


def no_split(line, v0, period):
    """One frame's split gone: its FH, its acknowledge, the display off and on and the writes between."""
    f = split_frame(line, v0, period)
    m = f and re.search(r" H@\d+/\S+.*? R1=98@\d+", line)
    if not m:
        return None
    return line[:m.start()] + line[m.end():], "frame %d: its split gone (its FH, the display off and on, the writes between)" % f[0]


def early_split(line, v0, period):
    """One frame's whole split, from its display off to its display on, 60 lines early."""
    f = split_frame(line, v0, period)
    m = f and re.search(r" R1=34@(\d+).*? R1=98@\d+", line)
    if not m:
        return None
    moved = re.sub(r"@(\d+)", lambda q: "@%d" % (int(q.group(1)) - 60 * TPL), m.group(0))
    return line[:m.start()] + moved + line[m.end():], "frame %d: the split 60 lines early (the display off at line 139)" % f[0]


def no_on(line, v0, period):
    """One frame's display on never written."""
    f = split_frame(line, v0, period)
    if not f:
        return None
    return re.sub(r" R1=98@\d+", "", line, count=1), "frame %d: the split's display on never written" % f[0]


def band(line, v0, period):
    """Three blank lines in one frame's play field: R#1 = 34 at line 100, 98 at line 103."""
    f = split_frame(line, v0, period)
    if not f:
        return None
    k = f[0]
    return (line.rstrip("\n") + " R1=34@%d R1=98@%d\n" % (at_place(v0, period, k, 100, 600), at_place(v0, period, k, 103, 600)),
            "frame %d: R#1 = 34 at line 100 and 98 at line 103" % k)


def r800_no_split(line, v0, period):
    """One frame of the turbo R without its split's display off and on."""
    m = re.search(r" R1=34@(\d+)", line)
    if not m or tl_pos(int(m.group(1)), v0, period)[1] != 199 or " R1=98@" not in line:
        return None
    return re.sub(r" R1=98@\d+", "", line[:m.start()] + line[m.end():], count=1), \
        "frame %d: the R800's split's display off and on gone" % tl_pos(int(m.group(1)), v0, period)[0]


def stopped(src: str, dst: str, at: float, vbls: int, cut: bool = False) -> None:
    """A log of ticks, pictures or the holds probe's passes with every line from `at` s on `vbls` VBLs later
    (or, cut, none of them: the game stopped for good)."""
    with open(src) as f, open(dst, "w") as g:
        for line in f:
            p = line.split()
            hold = bool(p) and p[0] in "TG"                 # (the holds probe's: "T|G <time> vbl <n> ...")
            t_i, v_i = (1, 3) if hold else (0, 1)
            if p and float(p[t_i]) >= at:
                if cut:
                    continue
                p[t_i] = "%.5f" % (float(p[t_i]) + vbls * VBL_S)
                p[v_i] = str((int(p[v_i]) + vbls) & 255)
                line = " ".join(p) + "\n"
            g.write(line)


def copy_dump(src: str, dst: str) -> None:
    for ext in ("vram", "regs", "pal", "ram", "ramd", "ramf", "ramc"):
        if os.path.exists("%s.%s" % (src, ext)):
            shutil.copy("%s.%s" % (src, ext), "%s.%s" % (dst, ext))


def poke(path: str, at: int, value: int) -> int:
    with open(path, "r+b") as f:
        f.seek(at)
        old = f.read(1)[0]
        f.seek(at)
        f.write(bytes([value]))
    return old


def set_regs(prefix: str, **regs) -> None:
    with open(prefix + ".regs") as f:
        r = [int(x) for x in f.read().split()]
    for k, v in regs.items():
        r[int(k[1:])] = v
    with open(prefix + ".regs", "w") as f:
        f.write(" ".join(str(x) for x in r) + "\n")


def labels_copy(lab: Labels, dst: str, edit) -> Labels:
    """A copy of a ROM's labels (and its ROM and code files, linked) with each labels file's text edited."""
    for bank in lab.banks:
        with open(lab.path(bank)) as f:
            text = edit(f.read())
        with open(dst + (".labels" if bank == "main" else ".%s.labels" % bank), "w") as f:
            f.write(text)
    for ext in [".rom"] + [".%s.bin" % n for n, _ in lab.bins()]:
        if not os.path.exists(dst + ext) and os.path.exists(lab.base + ext):
            os.symlink(lab.base + ext, dst + ext)
    return Labels(dst)


def rom_files(lab: Labels) -> list:
    """The extensions of a build's files beside its ROM: the ROM, its code files, its labels files."""
    return [".rom"] + [".%s.bin" % n for n, _ in lab.bins()] + [
        ".labels" if b == "main" else ".%s.labels" % b for b in lab.banks]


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

        def judged(fn):
            try:
                return fn()
            except (GateError, OSError, ValueError, KeyError, IndexError) as e:
                return False, title, "the gate cannot judge: %s: %s" % (type(e).__name__, e), []
        with contextlib.redirect_stdout(io.StringIO()):
            b, a = judged(before), judged(after)
        ok = b[0] is True and a[0] is not True
        self.good += ok
        self.lines += ["%d %s: %s" % (self.n, title, what),
                       "    unbroken: %s %s: %s" % (state(b[0]), b[1], b[2]),
                       "    broken:   %s %s: %s" % (state(a[0]), a[1], a[2]),
                       "    -> %s" % ("the gate fails as it must" if ok else "BROKEN CONTROL: " + (
                           "the unbroken data does not pass" if not b[0] else "the gate did not see it"))]
        print("\n".join(self.lines[-4:]))

    def not_run(self, title: str, what: str, why: str) -> None:
        """A control the run's data cannot feed: listed, counted, never passed."""
        self.n += 1
        self.lines += ["%d %s: %s" % (self.n, title, what), "    -> NOT RUN: " + why]
        print("\n".join(self.lines[-2:]))

    def _first(self, tag, t):
        # (F7c) TAG's dump at T s or the first after it, from the run's TAG_dumps.txt: the gate's dumps have moved
        # since test92's e_m1_030, e_m2_048 and x_m2_048 (e_m1_027.1, e_m1_033.1, ...; e_m2_053.2, ...)
        with open(os.path.join(self.run, tag + "_dumps.txt")) as f:
            names = [l.split() for l in f if l.strip()]
        return next((n[0] for n in names if float(n[1]) >= t), names[0][0])

    def _tln(self, tag):
        # (F7c) the VBLs TAG's job asks of its timeline log (its TLN in the run's gate_jobs.txt: 2,428 since the
        # gate's scenes moved; test92's job asked 2,300)
        with open(os.path.join(self.run, "gate_jobs.txt")) as f:
            line = next(l for l in f if (" %s " % tag) in l)
        return int(re.search(r"\} (\S+) (\d+) ", line).group(2))

    def _e1(self):
        return self._first("e_m1", 30)

    def all(self):
        lab, w, src = self.lab, self.w, self.src
        # 1 frames: a byte of the shown page, display line 100, x 200-201
        dump = self._e1()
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
        self.control("stops", "the same logs, the gate's own tolerances", lambda: stops.run(sr, ref), lambda: stops.run(br, ref))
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
        self.b1()
        self.m1()
        self.m2()
        self.m3()
        self.m4()
        self.m5()
        self.m6()
        self.m9()
        self.m10()

    def b1(self):
        """B1: a stop of 0.9 s and a game that stops for good, in map 2's window, against the unbroken logs."""
        w, src = self.w, self.src
        tk, pc, hd = src("e_m2_ticks.txt"), src("e_m2_pics.txt"), src("e_m2_hold.txt")
        ref = w("neg_ref_b1.tsv")
        if os.path.exists(ref):
            os.remove(ref)
        good_s, good_h = [("e_m2", 30, 63, tk, pc, 2, 63)], [("e_m2", 30, 63, hd, 2, 63)]
        speed.run(good_s, save=ref)
        stops.run(good_s, save=ref)
        holds.run(good_h, save=ref)
        for name, vbls, cut, what in (("stall", 54, False, "the game stopped for 54 VBLs (0.9 s) at 45 s"),
                                      ("hang", 0, True, "the game stopped for good at 45 s (every log ends there)")):
            for log, out in ((tk, "neg_%s_ticks.txt" % name), (pc, "neg_%s_pics.txt" % name), (hd, "neg_%s_hold.txt" % name)):
                stopped(log, w(out), 45.0, vbls, cut)
            bad_s = [("e_m2", 30, 63, w("neg_%s_ticks.txt" % name), w("neg_%s_pics.txt" % name), 2, 63)]
            bad_h = [("e_m2", 30, 63, w("neg_%s_hold.txt" % name), 2, 63)]
            self.control("speed", what, lambda: speed.run(good_s, ref), lambda: speed.run(bad_s, ref))
            self.control("stops", what, lambda: stops.run(good_s, ref), lambda: stops.run(bad_s, ref))
            self.control("holds", what, lambda: holds.run(good_h, ref), lambda: holds.run(bad_h, ref))

    def m1(self):
        """M1: the split counted frame by frame (the Expert's map 2 log, its job's 2,300 VBLs; the turbo R's)."""
        w, src = self.w, self.src
        tl = src("e_m2_tl.txt")
        n = self._tln("e_m2")
        asked = {tl: n}
        for fn, out in ((no_split, "neg_nosplit_tl.txt"), (early_split, "neg_early_tl.txt"), (no_on, "neg_noon_tl.txt"),
                        (band, "neg_band_tl.txt")):
            what = edit_tl(tl, w(out), fn)
            self.control("split", what, lambda: split.run([tl], frames=asked, maps={tl: 2}),
                         lambda o=out: split.run([w(o)], frames={w(o): n}, maps={w(o): 2}))
        with open(tl) as f, open(w("neg_half_tl.txt"), "w") as g:
            lines = f.readlines()
            g.writelines(lines[:len(lines) // 2])
        self.control("split", "the log cut in half (%d of its lines)" % (len(lines) // 2),
                     lambda: split.run([tl], frames=asked), lambda: split.run([w("neg_half_tl.txt")], frames={w("neg_half_tl.txt"): n}))
        g8 = src("g_m2_tl.txt")
        what = edit_tl(g8, w("neg_r800_tl.txt"), r800_no_split)
        # (F7c) the run's own write slots as the reference: the frame without its split is what must fail (--ref,
        # test92's slots, lie 84 VDP ticks from today's builds' and failed the unbroken log)
        self.control("r800cmp", what, lambda: r800cmp.run([], runs=[("g_m2", g8)], ref=self.ref_r800(g8)),
                     lambda: r800cmp.run([], runs=[("g_m2", w("neg_r800_tl.txt"))], ref=self.ref_r800(g8)))
        with open(tl) as f, open(w("neg_nor1_tl.txt"), "w") as g:
            for line in f:
                g.write(re.sub(r" R1=\d+@\d+", "", line))
        self.control("idelay", "a log with no split (every R#1 write gone)", lambda: idelay.run(self.lab, [tl]),
                     lambda: idelay.run(self.lab, [w("neg_nor1_tl.txt")]))

    def ref_r800(self, log: str) -> str:
        ref = self.w("neg_ref_r800.tsv")
        if not os.path.exists(ref):
            r800cmp.run([], runs=[("g_m2", log)], save=ref)
        return ref

    def m2(self):
        """M2: a dump, a scene's tunes, a window and a trace of another map or moment."""
        lab, w, src, conv = self.lab, self.w, self.src, self.a.conv
        e2 = self._first("e_m2", 48)
        good = os.path.join(self.run, "dumps", e2)
        lst = src("e_m2_dumps.txt")
        with open(lst) as f:
            line48 = next(l for l in f if l.startswith(e2 + " "))
        copy_dump(good, w("neg_m2map_048"))
        poke(w("neg_m2map_048.ram"), lab("st_map") - lab("VARS"), 1)
        with open(w("neg_m2map_dumps.txt"), "w") as f:
            f.write(line48.replace(e2, "neg_m2map_048").replace(" map 2 ", " map 1 "))
        self.control("frames", "e_m2_048 whose RAM and list say map 1 (scene m2)",
                     lambda: frames.run(lab, [good], conv, index=[lst], want={e2: 2}),
                     lambda: frames.run(lab, [w("neg_m2map_048")], conv, index=[w("neg_m2map_dumps.txt")], want={"neg_m2map_048": 2}))
        copy_dump(good, w("neg_late_048"))
        made = float(line48.split()[1])
        with open(w("neg_late_dumps.txt"), "w") as f:
            f.write(line48.replace(e2, "neg_late_048").replace(line48.split()[1], "%.3f" % (made + 2.0), 1))
        self.control("frames", "e_m2_048 made at %.3f s, 2 s after its second" % (made + 2.0),
                     lambda: frames.run(lab, [good], conv, index=[lst], want={e2: 2}),
                     lambda: frames.run(lab, [w("neg_late_048")], conv, index=[w("neg_late_dumps.txt")], want={"neg_late_048": 2}))
        mus = src("e_m2_mus.txt")
        with open(mus) as f, open(w("neg_mus.txt"), "w") as g:
            g.writelines(l for l in f if " map 2 " not in l)
        self.control("tunes", "e_m2's tunes without map 2's", lambda: tunes.run([mus], maps={mus: 2}),
                     lambda: tunes.run([w("neg_mus.txt")], maps={w("neg_mus.txt"): 2}))
        tk, pc = src("e_m2_ticks.txt"), src("e_m2_pics.txt")
        with open(tk) as f, open(w("neg_map1_ticks.txt"), "w") as g:
            for line in f:
                q = line.split()
                if len(q) > 4:
                    q[4] = "1"
                g.write(" ".join(q) + "\n")
        ref = w("neg_ref_b1.tsv")
        self.control("speed", "map 2's window with its ticks on map 1", lambda: speed.run([("e_m2", 30, 63, tk, pc, 2, 63)], ref),
                     lambda: speed.run([("e_m2", 30, 63, w("neg_map1_ticks.txt"), pc, 2, 63)], ref))
        tdir = self.a.trace or self.run
        ha, hb = src("e_r2_ram.txt"), src("e_s2_ram.txt")
        names = trram.Names(lab, trram.blocks(ha))
        for tag, hdr in (("neg_r2", ha), ("neg_s2", hb)):
            shutil.copy(hdr, w(tag + "_ram.txt"))
            shutil.copy(os.path.join(tdir, os.path.basename(hdr)[:-8] + ".ram"), w(tag + ".ram"))
            poke(w(tag + ".ram"), names.index[lab("st_map")], 1)
        self.control("same logic", "e_r2 and e_s2 (scene m2kr: map 2) whose first tick says map 1",
                     lambda: trram.run(lab, lab, ha, hb, tdir, want=2),
                     lambda: trram.run(lab, lab, w("neg_r2_ram.txt"), w("neg_s2_ram.txt"), self.work, want=2))

    def m3(self):
        """M3: what checkframe compares now (a V9938 dump of map 1, a V9958 one of map 2)."""
        lab, w, conv = self.lab, self.w, self.a.conv
        e1 = os.path.join(self.run, "dumps", self._e1())
        x2 = os.path.join(self.run, "dumps", self._first("x_m2", 48))
        copy_dump(e1, w("neg_hud"))
        at = lab("split_list") - lab("VARS") + 8 + 2 * 7
        old = poke(w("neg_hud.ram"), at, 0x07)
        self.control("frames", "the HUD's colour 15 in the split's list, %02Xh -> 07h" % old,
                     lambda: frames.run(lab, [e1], conv), lambda: frames.run(lab, [w("neg_hud")], conv))
        copy_dump(e1, w("neg_box"))
        with open(w("neg_box.regs")) as f:
            regs = [int(x) for x in f.read().split()]
        page = (regs[2] >> 5) & 3
        with open(w("neg_box.vram"), "r+b") as f:
            for y in range(4, 16):
                at = page * 0x8000 + ((regs[23] + y) & 255) * 128 + 20
                f.seek(at)
                b = f.read(12)
                f.seek(at)
                f.write(bytes(x ^ 0xFF for x in b))
        self.control("frames", "288 pixels at display x 40-63, y 4-15 (the play field's top left)",
                     lambda: frames.run(lab, [e1], conv), lambda: frames.run(lab, [w("neg_box")], conv))
        copy_dump(x2, w("neg_msk"))
        set_regs(w("neg_msk"), r25=1)
        self.control("frames", "x_m2_048 (V9958) with R#25 3 -> 1: the mask off",
                     lambda: frames.run(lab, [x2], conv), lambda: frames.run(lab, [w("neg_msk")], conv))
        copy_dump(e1, w("neg_border"))
        set_regs(w("neg_border"), r7=15)
        self.control("frames", "e_m1_030 with R#7 1 -> 15: a white border",
                     lambda: frames.run(lab, [e1], conv), lambda: frames.run(lab, [w("neg_border")], conv))
        for name in ("grade", "h_row"):
            nl = labels_copy(lab, w("game_neg_" + name), lambda t, n=name: re.sub(r"(?m)^%s:.*\n" % n, "", t))
            self.control("frames", "e_m1_030 judged with labels that have no %s" % name,
                         lambda: frames.run(lab, [e1], conv), lambda nl=nl: frames.run(nl, [e1], conv))

    def m4(self):
        """M4: a block of the title's picture (the Expert's front at its first still title moment)."""
        w, src = self.w, self.src
        jobs = [j for j in report.jobs_of(self.run) if j["kind"] == "fr" and j["tag"] == "e_fr"]
        if not jobs:
            raise GateError("negctl: the run has no front run e_fr")
        j = jobs[0]
        t = j["still"][0]
        name = report.dump_name("e_fr", t)
        good = [os.path.join(self.run, "dumps", report.dump_name("e_fr", s)) for s in j["dumps"]]
        ref = w("neg_ref_front.tsv")
        if os.path.exists(ref):
            os.remove(ref)
        front.run([("e_fr", good, j["still"])], save=ref)
        copy_dump(os.path.join(self.run, "dumps", name), w(name))
        with open(w(name + ".regs")) as f:
            regs = [int(x) for x in f.read().split()]
        at = ((regs[2] >> 5) & 3) * 0x8000 + ((regs[23] + 60) & 255) * 128 + 48
        with open(w(name + ".vram"), "r+b") as f:
            for y in range(4):
                f.seek(at + y * 128)
                f.write(b"\xff" * 8)
        bad = [w(name) if os.path.basename(g) == name else g for g in good]
        self.control("front", "%s: 32 bytes of the title's picture (display line 60-63, x 96-111) set to FFh" % name,
                     lambda: front.run([("e_fr", good, j["still"])], ref), lambda: front.run([("e_fr", bad, j["still"])], ref))

    def m5(self):
        """M5: a replay cut short; a variable renamed in the replay's build."""
        lab, w, src = self.lab, self.w, self.src
        tdir = self.a.trace or self.run
        ha, hb = src("e_r1_ram.txt"), src("e_s1_ram.txt")
        names = trram.Names(lab, trram.blocks(hb))
        shutil.copy(hb, w("neg_cut_ram.txt"))
        with open(os.path.join(tdir, "e_s1.ram"), "rb") as f, open(w("neg_cut.ram"), "wb") as g:
            g.write(f.read(300 * names.rec))
        self.neg_trram(ha, tdir)                                    # (e_r1 linked into the work folder)
        self.control("same logic", "e_s1's trace cut to 300 ticks", lambda: trram.run(lab, lab, ha, hb, tdir),
                     lambda: trram.run(lab, lab, w("e_r1_ram.txt"), w("neg_cut_ram.txt"), self.work))
        ren = labels_copy(lab, w("game_neg_ren"), lambda t: re.sub(r"(?m)^r_energy:", "r_power:", t))
        shutil.copy(hb, w("neg_ren_ram.txt"))
        shutil.copy(os.path.join(tdir, "e_s1.ram"), w("neg_ren.ram"))
        old = poke(w("neg_ren.ram"), 599 * names.rec + names.index[lab("r_energy")], 1)
        self.control("same logic", "r_energy named r_power in e_s1's labels, the energy %d -> 1 at tick 600" % old,
                     lambda: trram.run(lab, lab, ha, hb, tdir),
                     lambda: trram.run(lab, ren, w("e_r1_ram.txt"), w("neg_ren_ram.txt"), self.work))

    def m6(self):
        """M6: report.py's first row on copies of the run's job and result files."""
        w = self.w
        runq = w("neg_runs")
        os.makedirs(runq, exist_ok=True)
        for q in glob_queues(self.run):
            shutil.copy(os.path.join(self.run, q + "_jobs.txt"), os.path.join(runq, q + "_jobs.txt"))
            shutil.copy(os.path.join(self.run, q + "_res.txt"), os.path.join(runq, q + "_res.txt"))

        def faults(run, roms):
            f, _, notes, _ = report.queue_faults(run, roms, report.jobs_of(run))
            return not f, "runs", ("; ".join(f[:3]) if f else "; ".join(notes)), f
        roms = w("neg_roms")
        os.makedirs(roms, exist_ok=True)
        cheat = self.a.cheat or self.a.rom + "_cheat"
        clab = Labels(os.path.join(self.a.roms, "game_" + cheat))
        for src_name, dst_name, blab in ((self.a.rom, self.a.rom, self.lab), (cheat, cheat, clab)):
            for ext in rom_files(blab):
                dst = os.path.join(roms, "game_" + dst_name + ext)
                if os.path.lexists(dst):
                    os.remove(dst)
                src_path = os.path.join(self.a.roms, "game_" + src_name + ext)
                if ext == ".rom" and dst_name == self.a.rom:
                    shutil.copy(os.path.join(self.a.roms, "game_" + cheat + ".rom"), dst)     # (another build's bytes)
                else:
                    os.symlink(src_path, dst)
        self.control("runs", "game_%s.rom replaced by game_%s.rom's bytes after the runs" % (self.a.rom, cheat),
                     lambda: faults(self.run, self.a.roms), lambda: faults(runq, roms))
        res = os.path.join(runq, "gate_res.txt")
        with open(os.path.join(self.run, "gate_res.txt")) as f:
            lines = f.readlines()
        with open(res, "w") as f:
            f.writelines(l for l in lines if not l.startswith("g_m1 "))
        self.control("runs", "gate_res.txt without g_m1's line", lambda: faults(self.run, self.a.roms),
                     lambda: faults(runq, self.a.roms))
        shutil.copy(os.path.join(self.run, "gate_res.txt"), res)
        jobsf = os.path.join(runq, "gate_jobs.txt")
        with open(os.path.join(self.run, "gate_jobs.txt")) as f:
            jl = f.readlines()
        with open(jobsf, "w") as f:
            f.writelines(jl[:1] + [l for l in jl[1:] if l.split()[3][0] in "eg"][:10])
        self.control("runs", "gate_jobs.txt with 10 of its 24 jobs (the Expert's and the turbo R's)",
                     lambda: faults(self.run, self.a.roms), lambda: faults(runq, self.a.roms))
        shutil.copy(os.path.join(self.run, "gate_jobs.txt"), jobsf)
        # M8: a FAR5 .bin of another build beside the ROM (the unbroken copy: the ROM's own FAR5)
        what, good5, bad5 = self.far5_copies(clab)
        self.control("runs", what, lambda: faults(runq, good5), lambda: faults(runq, bad5))

    def m9(self):
        """M9: map 2's look (2026-11-14): each map judged with its own set, each gunman with his palette's
        atlas, each picture the one its type makes, each palette write its map's."""
        lab, w, conv = self.lab, self.w, self.a.conv
        dumps = sorted(glob.glob(os.path.join(self.run, "dumps", "[excp]_m2_0*.vram")) +
                       glob.glob(os.path.join(self.run, "dumps", "[excp]_m2s_0*.vram")) +  # (m2s: extra's map 2;
                       glob.glob(os.path.join(self.run, "dumps", "[ex]_s2_t*.vram")))      # a replay's ticks)
        if not dumps:
            raise GateError("negctl: the run has no map 2 dumps (m2)")
        vars0 = lab("VARS")

        def ram_of(prefix):
            with open(prefix + ".ram", "rb") as f:
                return f.read()
        g8 = sp = None                      # (a dump with a palette-8 gunman drawn, one with an enemy sprite)
        for d in dumps:
            pre = d[:-5]
            r = ram_of(pre)
            for k in range(5):
                blk = lab("fo_blk") - vars0 + k * lab("SL_LEN")
                if r[lab("fo_pic") - vars0 + k] & 7 and r[blk + lab("en_pal") - lab("en_on")] == 8 and g8 is None:
                    g8 = pre
            if sp is None and r[lab("db_blk") - vars0 + lab("DR_ON")]:
                sp = pre
        x2 = dumps[0][:-5]
        self.control("frames", "%s (map 2) judged with stage 1's set (CHECKFRAME_SET=st1)" % os.path.basename(x2),
                     lambda: frames.run(lab, [x2], conv),
                     lambda: with_env({"CHECKFRAME_SET": "st1"}, frames.run, lab, [x2], conv))
        if g8 is None:
            self.not_run("frames", "a gunman of object palette 8 drawn from palette 10's atlas (CHECKFRAME_ATLAS=one)",
                         "no map 2 dump of the run shows a gunman up high in object palette 8")
        else:
            self.control("frames", "%s's gunman of object palette 8 drawn from palette 10's atlas (CHECKFRAME_ATLAS=one)"
                         % os.path.basename(g8), lambda: frames.run(lab, [g8], conv),
                         lambda: with_env({"CHECKFRAME_ATLAS": "one"}, frames.run, lab, [g8], conv))
        if sp is None:
            raise GateError("negctl: no map 2 dump of the run draws an enemy in sprite slot 0")
        copy_dump(sp, w("neg_pic"))
        at = lab("db_blk") - vars0 + lab("DR_PIC") + 1
        old = poke(w("neg_pic.ram"), at, 0)
        poke(w("neg_pic.ram"), at, old ^ 0x80)
        self.control("frames", "%s: slot 0's DR_MIR flipped (DR_PIC's high byte %02Xh -> %02Xh)" % (os.path.basename(sp), old, old ^ 0x80),
                     lambda: frames.run(lab, [sp], conv), lambda: frames.run(lab, [w("neg_pic")], conv))
        tl = self.src("e_m2_tl.txt")
        with open(tl) as f:
            lines = f.readlines()
        p1 = palseq.map_palette(palseq.conv_dir(conv), 1)
        new = " P8=%d,%d@" % (p1[16], p1[17])
        done = None
        for i, line in enumerate(lines):
            m = re.search(r" P8=(\d+),(\d+)@", line)
            if line.startswith("V ") and line.split()[2:3] == ["M2"] and m and i > len(lines) // 2 and m.group(0) != new:
                done = (i, m.group(0))
                lines[i] = line.replace(m.group(0), new, 1)
                break
        if done is None:
            raise GateError("negctl: e_m2_tl.txt has no VBL write of map 2's entry 8 in its second half")
        with open(w("neg_palseq_tl.txt"), "w") as f:
            f.writelines(lines)
        self.control("palseq", "e_m2_tl.txt line %d: the VBL's entry 8 written as map 1's (%s -> %s)" % (
                     done[0] + 1, done[1].strip(), new.strip()),
                     lambda: palseq.run([tl], conv), lambda: palseq.run([w("neg_palseq_tl.txt")], conv))
        # 54: the texts' white (entry 14, accepted only on the VBLs tl.tcl marks T1) in a play frame of map 2
        tw = palseq.text_colours(palseq.conv_dir(conv)).get(14)
        if tw is None:
            raise GateError("negctl: the conv folder has no rounds.inc (the texts' colours)")
        new = " P14=%d,%d@" % tw
        done = None
        with open(tl) as f:
            lines = f.readlines()
        for i, line in enumerate(lines):
            m = re.search(r" P14=(\d+),(\d+)@", line)
            p = line.split()
            if p[:1] == ["V"] and p[2:3] == ["M2"] and "T1" not in p[3:4] and m and i > len(lines) // 2 and m.group(0) != new:
                done = (i, m.group(0))
                lines[i] = line.replace(m.group(0), new, 1)
                break
        if done is None:
            raise GateError("negctl: e_m2_tl.txt has no VBL write of map 2's entry 14 in its second half")
        with open(w("neg_palseq_tx.txt"), "w") as f:
            f.writelines(lines)
        self.control("palseq", "e_m2_tl.txt line %d: the VBL's entry 14 written as the texts' white in play (%s -> %s)" % (
                     done[0] + 1, done[1].strip(), new.strip()),
                     lambda: palseq.run([tl], conv), lambda: palseq.run([w("neg_palseq_tx.txt")], conv))
        rdy = sorted(glob.glob(os.path.join(self.run, "dumps", "x_ch_rdy[0-9]*.vram")))
        if len(rdy) < 2:
            raise GateError("negctl: the cheat chain made no READY? dumps (x_ch_rdy1, x_ch_rdy2)")
        r1, r2 = rdy[0][:-5], rdy[1][:-5]
        clab = Labels(os.path.join(self.a.roms, "game_" + self.a.cheat)) if self.a.cheat else lab
        copy_dump(r2, w("x_ch_rdy2"))
        p2 = palseq.map_palette(palseq.conv_dir(conv), 2)
        with open(w("x_ch_rdy2.pal")) as f:
            pv = [int(x) for x in f.read().split()]
        pv[22], pv[23] = p2[22], p2[23]
        with open(w("x_ch_rdy2.pal"), "w") as f:
            f.write(" ".join(map(str, pv)) + "\n")
        self.control("texts", "x_ch_rdy2 (map 2's READY?) with its entry 11 map 2's red (%d,%d)" % (p2[22], p2[23]),
                     lambda: texts.run(clab, [r1, r2]), lambda: texts.run(clab, [r1, w("x_ch_rdy2")]))

    def m10(self):
        """M10: characters first (cf2) and item D (cf2d, cf2e): D's pictures, a 9th sprite on a line, D's
        flags, the dumps' .ramf, the tiers, the masks of cf2's harness."""
        lab, w, conv = self.lab, self.w, self.a.conv
        vars0 = lab("VARS")
        dumps = sorted(p[:-5] for p in glob.glob(os.path.join(self.run, "dumps", "*.vram")))

        def ramf(prefix):
            with open(prefix + ".ramf", "rb") as f:
                return f.read()

        def exact(prefix):
            ok = frames.run(lab, [prefix], conv)[0]
            return ok is True
        # 46: a dump with a VDP projectile drawn in the play field, exact; judged without D's pictures
        pvd = None
        if "pv_slot" in lab.by["main"]:
            po = lab("pv_slot") - lab("GNR")
            for d in dumps:
                q = ramf(d)
                if len(q) >= po + 36 and any(q[po + 4 * k + 1] & 0x80 and q[po + 4 * k + 3] != 0xFF for k in range(9)):
                    with contextlib.redirect_stdout(io.StringIO()):
                        if exact(d):
                            pvd = d
                            break
        if pvd is None:
            self.not_run("frames", "a projectile drawn by the VDP left out of the model (CHECKFRAME_NOPV=1)",
                         "no exact dump of the run shows a projectile drawn by the VDP")
        else:
            self.control("frames", "%s: its projectiles drawn by the VDP left out of the model (CHECKFRAME_NOPV=1)"
                         % os.path.basename(pvd), lambda: frames.run(lab, [pvd], conv),
                         lambda: with_env({"CHECKFRAME_NOPV": "1"}, frames.run, lab, [pvd], conv))
        # 47: a 9th sprite on a line
        e1 = os.path.join(self.run, "dumps", self._e1())
        what = ninth(e1, w("neg_ninth"))
        if what is None:
            self.not_run("frames", "a 9th sprite on a line", "e_m1_030: no line where a sprite in front leaves a layer out")
        else:
            self.control("frames", "e_m1_030: " + what, lambda: frames.run(lab, [e1], conv),
                         lambda: frames.run(lab, [w("neg_ninth")], conv))
        # 48, 49: D's flags in pv_due
        for bit, name, what in ((2, "neg_stood", "pv_due says the last picture's job never ran (its projectiles stood)"),
                                (4, "neg_swin", "pv_due says a projectile switched in was not drawn")):
            if "PV_FLAGS" not in lab.by["main"] or not lab("PV_FLAGS") & bit:
                self.not_run("frames", what, "the build has no PV_FLAGS bit %d" % bit)
                continue
            src_d = pvd or e1
            copy_dump(src_d, w(name))
            at = lab("pv_due") - lab("GNR")
            q = bytearray(ramf(w(name)))
            q[at] |= bit
            with open(w(name) + ".ramf", "wb") as f:
                f.write(q)
            self.control("frames", "%s: %s" % (os.path.basename(src_d), what), lambda s=src_d: frames.run(lab, [s], conv),
                         lambda n=name: frames.run(lab, [w(n)], conv))
        # 50: an old dump's .ramf
        copy_dump(e1, w("neg_oldf"))
        with open(w("neg_oldf.ramf"), "r+b") as f:
            f.truncate(0x150)
        self.control("frames", "e_m1_030 with its .ramf cut to F200h-F34Fh (before pv_slot: an old dump)",
                     lambda: frames.run(lab, [e1], conv), lambda: frames.run(lab, [w("neg_oldf")], conv))
        # 51, 52: the tiers: an exact dump with a tier-1 (a tier-2) projectile that fails with tier 1 behind the
        # characters (every projectile in front)
        def tier_of(d):
            with open(d + ".ram", "rb") as f:
                r = f.read()
            t2 = r[lab("sh_t2") - vars0] != 0 or any(
                r[lab("eb_tab") - vars0 + k * lab("EB_LEN")] and r[lab("eb_tab") - vars0 + k * lab("EB_LEN") + 13] & 4
                for k in range(lab("EB_N")))
            n_pj = r[lab("n_pj") - vars0] if "n_pj" in lab.by["main"] else 0
            return n_pj, t2
        for want_t2, order, what in ((False, "behind", "a tier-1 projectile over a character judged with tier 1 behind "
                                      "the characters (CHECKFRAME_ORDER=behind)"),
                                     (True, "notier", "a tier-2 projectile under a character judged with every "
                                      "projectile in front (CHECKFRAME_ORDER=notier)")):
            hit = None
            if "sh_t2" in lab.by["main"]:
                for d in dumps:
                    n_pj, t2 = tier_of(d)
                    if (t2 if want_t2 else n_pj) and (not want_t2 or t2):
                        with contextlib.redirect_stdout(io.StringIO()):
                            if exact(d) and with_env({"CHECKFRAME_ORDER": order}, frames.run, lab, [d], conv)[0] is not True:
                                hit = d
                                break
            if hit is None:
                self.not_run("frames", what, "no exact dump of the run shows such a projectile over a character")
            else:
                self.control("frames", "%s: %s" % (os.path.basename(hit), what), lambda h=hit: frames.run(lab, [h], conv),
                             lambda h=hit, o=order: with_env({"CHECKFRAME_ORDER": o}, frames.run, lab, [h], conv))
        # 53: a byte beside cf2's mask of the solids' map words
        tdir = self.a.trace or self.run
        for rec, play, label, off, tick, tag in (("e_r2", "e_s2", "PAL_RAM", lab("SDR_OBJ") + lab("SO_MP") + 1, 300, "neg_so"),):
            ha, hb = self.src(rec + "_ram.txt"), self.src(play + "_ram.txt")
            names = trram.Names(lab, trram.blocks(hb))
            addr = lab(label) + off
            idx = names.index.get(addr)
            if idx is None:
                self.not_run("same logic", "%s+%d changed in %s's trace" % (label, off, play), "the trace has no byte %04Xh" % addr)
                continue
            shutil.copy(hb, w(tag + "_ram.txt"))
            shutil.copy(os.path.join(tdir, play + ".ram"), w(tag + ".ram"))
            for name in (os.path.basename(ha), rec + ".ram"):
                srcp = ha if name.endswith(".txt") else os.path.join(tdir, name)
                if not os.path.lexists(w(name)):
                    os.symlink(srcp, w(name))
            with open(w(tag + ".ram"), "r+b") as f:
                f.seek((tick - 1) * names.rec + idx)
                old = f.read(1)[0]
                f.seek((tick - 1) * names.rec + idx)
                f.write(bytes([old ^ 0x10]))
            self.control("same logic", "%s+%d (%04Xh, beside cf2's mask) at tick %d of %s's trace, %d -> %d" % (
                         label, off, addr, tick, play, old, old ^ 0x10),
                         lambda ha=ha, hb=hb: trram.run(lab, lab, ha, hb, tdir),
                         lambda rec=rec, tag=tag: trram.run(lab, lab, w(rec + "_ram.txt"), w(tag + "_ram.txt"), self.work))

    def far5_copies(self, clab: Labels):
        """Two copies of the ROM's files for control 40, in neg_far5_good and neg_far5_bad: the same
        labels, each with a FAR5 (the build's own; or, in a build without one, FAR5_BANK = FAR3_BANK + 2
        added to every labels file and FAR3's labels as FAR5's): good's .far5.bin the ROM's bytes of that
        bank, bad's another build's (the cheat build's .far5.bin, or its .far3.bin when it has no FAR5
        or the same as the ROM's). The copies differ in that file only."""
        lab = self.lab
        rom = lab.rom()
        if "far5" in lab.banks:
            bank = lab("FAR5_BANK")
            with open(lab.base + ".far5.bin", "rb") as f:
                own = f.read()
        else:
            bank = lab("FAR3_BANK") + 2
            own = rom[bank * PAGE:(bank + 1) * PAGE]
        other, src = None, None
        for name in ("far5", "far3"):
            path = clab.base + ".%s.bin" % name
            if name in clab.banks and os.path.exists(path):
                with open(path, "rb") as f:
                    b = f.read()
                if b and rom[bank * PAGE:bank * PAGE + len(b)] != b:
                    other, src = b, os.path.basename(path)
                    break
        if other is None or own == other:
            raise GateError("negctl: no FAR5 .bin of another build to put beside the ROM")
        out = []
        for tag, far5 in (("good", own), ("bad", other)):
            roms = self.w("neg_far5_" + tag)
            if os.path.isdir(roms):
                shutil.rmtree(roms)
            os.makedirs(roms)
            dst = os.path.join(roms, "game_" + self.a.rom)
            for ext in rom_files(lab):
                if ext.endswith(".labels"):
                    with open(lab.base + ext) as f:
                        text = f.read()
                    if "far5" not in lab.banks:
                        text += "FAR5_BANK:\tequ $%04x\n" % bank
                    with open(dst + ext, "w") as f:
                        f.write(text)
                else:
                    os.symlink(lab.base + ext, dst + ext)
            if "far5" not in lab.banks:
                shutil.copy(dst + ".far3.labels", dst + ".far5.labels")
            elif os.path.lexists(dst + ".far5.bin"):
                os.remove(dst + ".far5.bin")
            with open(dst + ".far5.bin", "wb") as f:
                f.write(far5)
            for name in os.listdir(self.a.roms):          # (the other ROMs the run's jobs name: its cheat build)
                if name.startswith("game_") and not os.path.lexists(os.path.join(roms, name)):
                    os.symlink(os.path.join(self.a.roms, name), os.path.join(roms, name))
            out.append(roms)
        what = "game_%s.far5.bin replaced by %s (%d bytes; the ROM's FAR5, bank %d, %s)" % (
            self.a.rom, src, len(other), bank, "its own" if "far5" in lab.banks else "made from FAR3_BANK + 2")
        return what, out[0], out[1]

    def neg_trram(self, ha: str, tdir: str):
        """trram on e_r1 against the broken copy: both traces in one folder."""
        for name in (os.path.basename(ha), "e_r1.ram"):
            srcp = ha if name.endswith(".txt") else os.path.join(tdir, name)
            if not os.path.exists(self.w(name)):
                os.symlink(srcp, self.w(name))
        return trram.run(self.lab, self.lab, self.w("e_r1_ram.txt"), self.w("neg_ram.txt"), self.work)


def ninth(src: str, dst: str):
    """A copy of dump src with k transparent sprites put in front of its attribute table (every entry k
    places down, the colour rows with them; the table's used entries plus k within 32) on a play-field line
    whose last sprite shown then goes: the least k that changes that line's sprite picture (msxscreen's
    model of the VDP, 8 a line). Returns what was done, or None."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    import msxscreen
    with open(src + ".vram", "rb") as f:
        vram = f.read()
    with open(src + ".regs") as f:
        regs = [int(x) for x in f.read().split()]
    base = ((regs[11] << 15) | (regs[5] << 7)) & 0x1FC00
    sat = base + 512
    used = next((i for i in range(32) if vram[sat + 4 * i] == 216), 32)
    for k in range(1, 9):
        if used + k > 32:
            return None
        for line in range(4, 196):
            y = (line - 1 + regs[23]) & 255
            if y == 216:
                y = (y - 1) & 255
            v = bytearray(vram)
            ent = vram[sat:sat + 4 * 32]
            col = vram[base:base + 16 * 32]
            v[sat:sat + 4 * 32] = (bytes([y, 0, 0, 0]) * k + ent)[:128]
            v[base:base + 16 * 32] = (bytes(16 * k) + col)[:512]
            if msxscreen.sprite_line(bytes(v), regs, line) != msxscreen.sprite_line(vram, regs, line):
                copy_dump(src, dst)
                with open(dst + ".vram", "wb") as f:
                    f.write(bytes(v))
                return ("%d transparent sprite%s in front of the table (%d entries) at display line %d: the VDP's "
                        "8 a line leave out the line's last sprite shown" % (k, "s" if k > 1 else "", used, line))
    return None


def with_env(env: dict, fn, *args, **kw):
    """fn(*args, **kw) with these environment variables set (checkframe's controls), then as before."""
    old = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    try:
        return fn(*args, **kw)
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def glob_queues(run: str) -> list:
    return sorted(os.path.basename(p)[:-9] for p in __import__("glob").glob(os.path.join(run, "*_jobs.txt")))


def main(argv: list) -> bool:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[1])
    ap.add_argument("run")
    ap.add_argument("--roms", required=True)
    ap.add_argument("--rom", required=True)
    ap.add_argument("--cheat")
    ap.add_argument("--ref", help="the reference of the R800's slots (else one saved from the run itself)")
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
