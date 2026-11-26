#!/usr/bin/env python3
"""report.py RUN --roms DIR [--ref REF] [--r800-ref RUN0] [--front-dumps DIR] [--conv DIR] [--trace DIR]
          [--save-ref REF] [--out FILE]

A whole gate as one Markdown table: RUN/gate.md, from a run folder (the OUT of tools/gate/gate.tcl's
gt_init). The queues' job files (RUN/*_jobs.txt) say what was run, on which machine, with which ROM
(DIR/game_<name>.rom and its labels); every analyser runs on what belongs to it and its whole output
goes to RUN/an/<gate>.txt. gate.md and an/ are removed first: a report that stops leaves none.

  --ref REF          the reference numbers for speed, holds, stops, the R800's split and the front (a
                     file --save-ref wrote from a run that passed; tools/gate/ref_test92.tsv is
                     test92's). Without it those gates are NOT RUN.
  --r800-ref RUN0    a run folder whose turbo R timing logs are the reference for the R800's split
                     instead of REF's rows (the same tags: g_m2_tl.txt, ...).
  --front-dumps DIR  the reference run's dumps folder: a front moment that differs is shown pixel by pixel
  --conv DIR         the converters' outputs for checkframe (frames.py's default otherwise)
  --trace DIR        where the same-logic RAM traces are (RUN by default)
  --save-ref REF     write this run's speed, holds, stops, R800 slots and front hashes as a reference
                     file (never the --ref file itself)

The runs and the ROM (the first row): every queue ended (its result file's last line says so), every
job of it has its result line, every result line names the SHA-256 of the ROM in DIR it ran and the
machine its job asked, the labels beside each ROM are its own (the build's code files are the ROM's
banks), and the standard lists (gate, cheat, front: README) were run whole.

Each gate is told which map and which moment it judges: a scene's map (m1 1, m2 2, m3 3, m5 5; the
records' by their round), its windows, its run's end, the frames its timing logs asked.

The gate's verdict: PASS when every row of the table and every extra row is PASS; FAIL when one is FAIL;
INCOMPLETE when none failed but one was NOT RUN (a list, a run or a reference missing) or PARTED (two
builds' same logic parts at a known VDP gate: compared to that tick only). The scenes outside the
standard ones (map 2 to its end, m2s, ...) are extra rows: shown apart, counted in the verdict.

Prints the table's rows and "PASS|FAIL gate: ...".
"""
from __future__ import annotations

import argparse
import datetime
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cheat  # noqa: E402
import boss  # noqa: E402
import checks  # noqa: E402
import frames  # noqa: E402
import front  # noqa: E402
import gap3  # noqa: E402
import holds  # noqa: E402
import idelay  # noqa: E402
import immscan  # noqa: E402
import palseq  # noqa: E402
import texts  # noqa: E402
import light  # noqa: E402
import r800cmp  # noqa: E402
import speed  # noqa: E402
import split  # noqa: E402
import stops  # noqa: E402
import trram  # noqa: E402
import tunes  # noqa: E402
from gatelib import PARTED, SCENE_MAP, GateError, Labels, run_main, sha256, state, tcl_list, verdict  # noqa: E402

R800 = ("Panasonic_FS-A1GT", "Panasonic_FS-A1ST")       # the machines whose split is the R800's
GATE_SCENES = {"m1": "map 1", "m2": "maps 2, 3 and 5", "m3": "maps 2, 3 and 5", "m5": "maps 2, 3 and 5"}
# The user's longer holds (2026-11-18): map 1 starts 184 VBLs later than test92's seconds, a map after N forced
# clears N x 128 VBLs later again (gate.tcl GT_H1, GT_H2; every gate machine has a 60 Hz VDP). The windows are
# test92's moved by them and rounded to 0.1 s, as queue.tcl's gt_mv moves the runs' own (hp_on, the dumps).
VBL = 1368 * 262 / 21477270


GT_B = 3596.72                          # (F6: the bonus round after map 2's clear, gate.tcl GT_B; the R800's 4 less)


def moved(n: int, *spans) -> list:
    sh = (184 + 128 * n + (GT_B if n >= 2 else 0)) * VBL
    return [(round(lo + sh, 1), round(hi + sh, 1)) for lo, hi in spans]


WINDOWS = {"m1": moved(0, (20, 40), (40, 100)), "m2": moved(1, (30, 63)), "m3": moved(2, (41, 82)),
           "m5": moved(3, (54, 92)), "m2s": moved(1, (30, 100))}
# the turbo R's walk of map 1 ends in a game over at 63.8 s (test92: the front, then a new game at 85.5 s;
# on Hard, fid2 on, at 72.4 s, a new game at 94.3 s; with the holds 75.5 and 100.4 s): its second window ends
# before it (the whole run's window, from RUN_FROM, holds the rest)
WINDOWS_TAG = {"g_m1": moved(0, (20, 40), (40, 60))}
P1_AT = ["%.1f" % (t + 184 * VBL) for t in (20.5, 21.5, 22.5, 24)]     # the light's dumps (probes.tcl p1_run)
RUN_FROM = 8.0                      # s: the ticks and pictures are logged from here (gate.tcl gt_ticks_on)
STANDARD = ("gate", "cheat", "front")   # the lists every gate is made of (README section 1)
CHEAT_MAP = {"_m1": 1, "_m2": 2, "_m4": 4, "_m5": 5, "_m6": 6, "_m7": 7, "_m1b": 1}   # the cheat chain's dumps (cheat.tcl; _m4: F7a; _m6: M6a2)


def cheat_map(lab) -> dict:
    """CHEAT_MAP for a cheat build (FIX28): `_m6` only when map 6 is in it, its labels' M6_ON not 0. A build whose
    labels lack M6_ON (before M6a5b) keeps it; an M6_ON 0 build's chain never reaches map 6 (INT14's row 19)."""
    try:                                        # (F12a) `_m7` only when map 7 is in it: its map blob's M7_BANK
        lab("M7_BANK")
        on7 = True
    except GateError:
        on7 = False
    try:
        on = lab("M6_ON")
    except GateError:
        return {k: v for k, v in CHEAT_MAP.items() if k != "_m7" or on7}
    return {k: v for k, v in CHEAT_MAP.items() if (k != "_m6" or on) and (k != "_m7" or on7)}
NOT_RUN = "NOT RUN"
END_LINE = re.compile(r"^END (\S+): (\d+) jobs, the queue finished")
RES_TAIL = re.compile(r" rom=([0-9a-f]{64}) machine=(\S+) list=(\S+)$")


def jobs_of(run: str) -> list:
    """Every job of the folder's queues: dicts with queue, kind, rom, machine, tag and the kind's own fields;
    and the queue's header (gq_go's "# list NAME whole|NOT whole ...") as list and whole."""
    out = []
    for path in sorted(glob.glob(os.path.join(run, "*_jobs.txt"))):
        queue = os.path.basename(path)[:-9]
        lst, kind = None, None
        with open(path) as f:
            for line in f:
                if line.startswith("#"):
                    m = re.match(r"# list (\S+) (whole|NOT whole|custom)", line)
                    if m:
                        lst, kind = m.group(1), m.group(2)
                    continue
                w = tcl_list(line)
                if len(w) < 4:
                    continue
                j = dict(queue=queue, list=lst, whole=kind == "whole", listkind=kind, kind=w[0], rom=w[1], machine=w[2], tag=w[3])
                if j["kind"] == "g":
                    j.update(scene=w[4], end=float(w[6]), dumps=w[7].split(), tl=len(w) > 9 and int(w[9]) > 0,
                             tln=int(w[9]) if len(w) > 9 else 0, extra=w[11].split() if len(w) > 11 else [])
                elif j["kind"] == "tr":
                    j.update(scene=w[4], mode=w[7], rec=w[8] if len(w) > 8 else "")
                elif j["kind"] == "fr":
                    j.update(end=float(w[5]), dumps=w[6].split(), still=w[7].split() if len(w) > 7 else [])
                out.append(j)
    if not out:
        raise GateError("no queue's job file (*_jobs.txt) in %s" % run)
    return out


def queue_faults(run: str, roms: str, jobs: list) -> tuple:
    """M6: what ties the results to the ROM and to the lists. -> (faults, the lists seen whole, notes)"""
    faults, whole, notes, shas = [], set(), [], {}
    for rom in sorted({j["rom"] for j in jobs}):
        path = os.path.join(roms, "game_%s.rom" % rom)
        if not os.path.exists(path):
            faults.append("no ROM %s" % path)
            continue
        shas[rom] = sha256(path)
        try:
            Labels(os.path.join(roms, "game_" + rom)).check_rom()
        except GateError as e:
            faults.append(str(e))
    for queue in sorted({j["queue"] for j in jobs}):
        qj = [j for j in jobs if j["queue"] == queue]
        lst, wh, kind = qj[0]["list"], qj[0]["whole"], qj[0]["listkind"]
        if lst is None:
            faults.append("%s_jobs.txt has no list header (gq_go writes it)" % queue)
        elif wh:
            whole.add(lst)
        elif kind != "custom":
            faults.append("the queue %s ran the list %s, not whole" % (queue, lst))
        res = os.path.join(run, queue + "_res.txt")
        if not os.path.exists(res):
            faults.append("the queue %s did not end: no %s_res.txt" % (queue, queue))
            continue
        with open(res) as f:
            lines = [l.rstrip("\n") for l in f if l.strip()]
        m = END_LINE.match(lines[-1]) if lines else None
        if not m or m.group(1) != queue or int(m.group(2)) != len(qj):
            faults.append("%s_res.txt does not end with the queue's end line for its %d jobs" % (queue, len(qj)))
        by_tag = {}
        for l in lines:
            if not l.startswith("END "):
                by_tag.setdefault(l.split()[0], []).append(l)
        for j in qj:
            got = by_tag.get(j["tag"], [])
            if len(got) != 1:
                faults.append("%s: %d result lines in %s_res.txt" % (j["tag"], len(got), queue))
                continue
            t = RES_TAIL.search(got[0])
            if not t:
                faults.append("%s: its result line names no ROM, machine and list" % j["tag"])
            elif t.group(1) != shas.get(j["rom"]):
                faults.append("%s ran a ROM of SHA-256 %s..., game_%s.rom is %s..." % (
                    j["tag"], t.group(1)[:12], j["rom"], (shas.get(j["rom"]) or "missing")[:12]))
            elif t.group(2) != j["machine"]:
                faults.append("%s ran on %s, its job asked %s" % (j["tag"], t.group(2), j["machine"]))
        extra_tags = sorted(set(by_tag) - {j["tag"] for j in qj})
        if extra_tags:
            faults.append("%s_res.txt has results of no job: %s" % (queue, ", ".join(extra_tags[:4])))
        notes.append("%s: %s%s, %d jobs" % (queue, "the list %s" % lst if kind != "custom" else "custom", " whole" if wh else "", len(qj)))
    return faults, whole, notes, shas


def slug(title: str) -> str:
    """A gate's title as a file name."""
    return re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")


def dump_name(tag: str, t: str) -> str:
    v = float(t)
    return "%s_%03d" % (tag, v) if v == int(v) else "%s_%05.1f" % (tag, v)


class Report:
    def __init__(self, run: str, roms: str, a):
        self.run, self.roms, self.a = run, roms, a
        self.rows, self.extra = [], []
        self.labs = {}
        os.makedirs(os.path.join(run, "an"), exist_ok=True)
        for old in glob.glob(os.path.join(run, "an", "*.txt")):
            os.remove(old)

    def lab(self, rom: str) -> Labels:
        if rom not in self.labs:
            self.labs[rom] = Labels(os.path.join(self.roms, "game_" + rom))
        return self.labs[rom]

    def p(self, name: str) -> str:
        return os.path.join(self.run, name)

    def add(self, title: str, fn, *args, extra: bool = False, **kw):
        """One gate: fn(...) -> (ok, gate, text, lines); an error is a FAIL that says why (a missing label or
        log, a line no reader can read)."""
        try:
            ok, gate, text, lines = fn(*args, **kw)
        except (GateError, OSError, ValueError, IndexError, KeyError, ZeroDivisionError) as e:
            ok, gate, text, lines = False, title, "the gate cannot judge: %s: %s" % (type(e).__name__, e), []
        with open(os.path.join(self.run, "an", slug(title) + ".txt"), "w") as f:
            f.write("\n".join(lines + ["%s %s: %s" % (state(ok), gate, text)]) + "\n")
        (self.extra if extra else self.rows).append((title, state(ok), text))

    def skip(self, title: str, why: str):
        self.rows.append((title, NOT_RUN, why))

    def build(self):
        jobs = jobs_of(self.run)
        scenes = [j for j in jobs if j["kind"] == "g" and j["extra"][:1] in ([], ["hp_on"])]     # (not the probes' runs)
        main_rom = (scenes or jobs)[0]["rom"]
        lab = self.lab(main_rom)
        # --- the runs and the ROM
        faults, whole, notes, self.shas = queue_faults(self.run, self.roms, jobs)
        self.add("The runs and the ROM", lambda: (not faults, "runs", "%s; %s" % (
            "; ".join(notes), "; ".join(faults[:6]) if faults else "every result names its ROM's SHA-256 and its machine, "
            "every queue ended, the labels are the ROMs'"), faults))
        for lst in STANDARD:
            if lst not in whole and not any(j["list"] == lst for j in jobs):
                self.skip("The list " + lst, "not run (gq_go %s [gt_jobs %s ...])" % (lst, lst))

        def want(j):
            return SCENE_MAP.get(j.get("scene"))

        def dumps(js, names=None):
            return [self.p(os.path.join("dumps", n)) for j in js for n in
                    (names(j) if names else [dump_name(j["tag"], t) for t in j["dumps"]])]

        def lists(js):
            return [self.p(j["tag"] + "_dumps.txt") for j in js]

        def wants(js, names=None, m=None):
            return {n: (m(j, n) if m else want(j)) for j in js for n in
                    (names(j) if names else [dump_name(j["tag"], t) for t in j["dumps"]])}
        # --- the runs that are measured against a reference; this run's numbers as one, when asked
        sp = []
        for j in scenes:
            if j["scene"] not in GATE_SCENES:
                continue
            for lo, hi in WINDOWS_TAG.get(j["tag"], WINDOWS.get(j["scene"], [])):
                sp.append((j["tag"], lo, hi, self.p(j["tag"] + "_ticks.txt"), self.p(j["tag"] + "_pics.txt"), want(j), j["end"]))
            sp.append((j["tag"], RUN_FROM, j["end"], self.p(j["tag"] + "_ticks.txt"), self.p(j["tag"] + "_pics.txt"), None, j["end"]))
        hd = []
        for j in scenes:
            if j["extra"][:1] == ["hp_on"] and j["scene"] in GATE_SCENES:
                h0, h1 = float(j["extra"][1]), float(j["extra"][2])
                for lo, hi in WINDOWS_TAG.get(j["tag"], WINDOWS.get(j["scene"], [])):
                    if h0 <= lo and hi <= h1:
                        hd.append((j["tag"], lo, hi, self.p(j["tag"] + "_hold.txt"), want(j), j["end"]))
        r8 = [j for j in scenes if j["tl"] and j["machine"] in R800]
        r8runs = [(j["tag"], self.p(j["tag"] + "_tl.txt")) for j in r8]
        fr = [j for j in jobs if j["kind"] == "fr"]
        frruns = [(j["tag"], [self.p(os.path.join("dumps", dump_name(j["tag"], t))) for t in j["dumps"]], j["still"]) for j in fr]
        if self.a.save_ref:
            with open(self.a.save_ref, "w") as f:
                f.write("# the reference numbers of a gate run (tools/gate/report.py --save-ref): game_%s.rom, SHA-256 %s\n" % (
                    main_rom, self.shas.get(main_rom)))
            speed.run(sp, save=self.a.save_ref)
            holds.run(hd, save=self.a.save_ref)
            stops.run(sp, save=self.a.save_ref)
            if r8runs:
                r800cmp.run([], runs=r8runs, save=self.a.save_ref)
            if frruns:
                front.run(frruns, save=self.a.save_ref)
        # --- the pictures
        for title in ("map 1", "maps 2, 3 and 5"):
            js = [j for j in scenes if GATE_SCENES.get(j["scene"]) == title and j["dumps"]]
            d = dumps(js)
            if d:
                self.add("Frames, " + title, frames.run, lab, d, self.a.conv, self.p("an/%s_full.txt" % slug("Frames, " + title)),
                         len(d), 4, "frames " + title, lists(js), wants(js))
            else:
                self.skip("Frames, " + title, "no run of these scenes with dumps")
        p1 = [j for j in jobs if j["kind"] == "p1"]
        if p1:
            names = lambda j: [dump_name(j["tag"], t) for t in P1_AT]     # noqa: E731
            d = dumps(p1, names)
            self.add("Frames, the police car's light", frames.run, lab, d, self.a.conv,
                     self.p("an/%s_full.txt" % slug("Frames, the police car's light")), len(d), 4, "frames light", lists(p1),
                     wants(p1, names, lambda j, n: 1))
            self.add("The light's writes", light.run, lab, [self.p(j["tag"] + "_light.txt") for j in p1])
        else:
            self.skip("Frames, the police car's light", "no light run (p1)")
            self.skip("The light's writes", "no light run (p1)")
        # --- the front
        if fr and self.a.ref:
            self.add("The front against the reference", front.run, frruns, self.a.ref, None, self.a.front_dumps)
        else:
            self.skip("The front against the reference", "no front run (fr)" if not fr else "no reference (--ref)")
        # --- the split
        tlj = [j for j in scenes if j["tl"] and j["machine"] not in R800 and j["scene"] in GATE_SCENES]
        z80 = [self.p(j["tag"] + "_tl.txt") for j in tlj]
        tl_frames = {self.p(j["tag"] + "_tl.txt"): j["tln"] for j in scenes if j["tl"]}
        tl_maps = {self.p(j["tag"] + "_tl.txt"): want(j) for j in scenes if j["tl"]}
        if z80:
            self.add("The split (Z80)", split.run, z80, frames=tl_frames, maps=tl_maps)
            self.add("Writes at once in a shown line", immscan.run, z80, maps=tl_maps)
            self.add("S#1 reads, the Hotbit's 21/29 us", gap3.run, lab, z80, maps=tl_maps)
            self.add("The split's interrupt delay", idelay.run, lab, z80, maps=tl_maps)
        else:
            for t in ("The split (Z80)", "Writes at once in a shown line", "S#1 reads, the Hotbit's 21/29 us", "The split's interrupt delay"):
                self.skip(t, "no raster timing log of a Z80 machine")
        alltl = [self.p(j["tag"] + "_tl.txt") for j in scenes if j["tl"] and j["scene"] in GATE_SCENES]
        if alltl:                       # (every machine's: the palette each map shows, map 2's look on)
            self.add("The palette by map", palseq.run, alltl, self.a.conv)
        else:
            self.skip("The palette by map", "no raster timing log")
        if r8 and self.a.r800_ref:
            pairs = [(os.path.join(self.a.r800_ref, j["tag"] + "_tl.txt"), self.p(j["tag"] + "_tl.txt")) for j in r8]
            self.add("The R800's split against the reference", r800cmp.run, pairs, frames=tl_frames, maps=tl_maps)
        elif r8 and self.a.ref:
            self.add("The R800's split against the reference", r800cmp.run, [], runs=r8runs, ref=self.a.ref, frames=tl_frames, maps=tl_maps)
        else:
            self.skip("The R800's split against the reference", "no turbo R timing log" if not r8 else "no reference (--ref or --r800-ref)")
        # --- the checks of every run, the tunes
        res = sorted(glob.glob(self.p("*_res.txt")))
        self.add("Too fast, VDP audit, MSX Pico+ watch", checks.run, res)
        mus = [self.p(j["tag"] + "_mus.txt") for j in scenes if j["scene"] in GATE_SCENES]
        if mus:
            self.add("The maps' tunes", tunes.run, mus, maps={self.p(j["tag"] + "_mus.txt"): want(j) for j in scenes})
        else:
            self.skip("The maps' tunes", "no scene run")
        # --- speed, holds, stops against the reference
        for title, fn, runs in (("Speed against the reference", speed.run, sp), ("The V9938's holds", holds.run, hd),
                                ("Stops", stops.run, sp)):
            if not runs:
                self.skip(title, "no scene run with its logs")
            elif not self.a.ref:
                self.skip(title, "no reference (--ref)")
            else:
                self.add(title, fn, runs, self.a.ref)
        # --- the cheat build's chain
        ch = [j for j in jobs if j["kind"] == "ch"]
        if ch:
            cl = self.lab(ch[0]["rom"])
            cmap = cheat_map(cl)
            names = lambda j: [j["tag"] + s for s in cmap]     # noqa: E731
            self.add("The cheat build's chain", cheat.run, cl, [self.p(j["tag"] + "_cheat.txt") for j in ch])
            d = dumps(ch, names)
            self.add("Frames, the cheat chain", frames.run, cl, d, self.a.conv,
                     self.p("an/%s_full.txt" % slug("Frames, the cheat chain")), len(d), 4, "frames cheat", lists(ch),
                     wants(ch, names, lambda j, n: cmap[n[len(j["tag"]):]]))
            rdy = sorted(glob.glob(self.p("dumps/*_rdy[0-9]*.vram")))
            if rdy:                         # (READY? on each map as on map 1: map 2's look on)
                self.add("The texts on every map", texts.run, cl, rdy)
            else:
                self.skip("The texts on every map", "no READY? dump in the cheat chain")
        else:
            self.skip("The cheat build's chain", "no cheat run (ch)")
            self.skip("Frames, the cheat chain", "no cheat run (ch)")
            self.skip("The texts on every map", "no cheat run (ch)")
        # --- (b6c) map 2's boss point in the cheat build (boss.tcl, in the cheat list): the clear and map 3 reached, and
        # every picture its runs dumped (their TAG_dumps.txt) exact under checkframe's van model
        bs = [j for j in jobs if j["kind"] == "bs"]
        if bs:
            bl = self.lab(bs[0]["rom"])
            self.add("The boss scene (map 2)", boss.run, [self.p(j["tag"] + "_bs.txt") for j in bs])
            names = []
            for j in bs:
                lp = self.p(j["tag"] + "_dumps.txt")
                if os.path.exists(lp):
                    names += [ln.split()[0] for ln in open(lp) if ln.strip()]
            d = [self.p(os.path.join("dumps", n)) for n in names]
            self.add("Frames, map 2's boss", frames.run, bl, d, self.a.conv,
                     self.p("an/%s_full.txt" % slug("Frames, map 2's boss")), len(d), 4, "frames boss", lists(bs),
                     {n: 2 for n in names})
        else:
            self.skip("The boss scene (map 2)", "no boss run (bs)")
            self.skip("Frames, map 2's boss", "no boss run (bs)")
        # --- same logic, when its runs were made: each replay against its record
        tr = {j["tag"]: j for j in jobs if j["kind"] == "tr"}
        for j in tr.values():
            if j["mode"] == "play" and j["rec"] in tr:
                r = tr[j["rec"]]
                self.add("Same logic, %s (game_%s) against %s (game_%s)" % (j["tag"], j["rom"], r["tag"], r["rom"]), trram.run,
                         self.lab(r["rom"]), self.lab(j["rom"]), self.p(r["tag"] + "_ram.txt"), self.p(j["tag"] + "_ram.txt"),
                         self.a.trace, want=want(j))
        # --- extra: the other scenes' frames (counted in the verdict: a picture not exact is a FAIL wherever)
        for scene in sorted({j["scene"] for j in scenes} - set(GATE_SCENES)):
            js = [j for j in scenes if j["scene"] == scene and j["dumps"]]
            if js:
                d = dumps(js)
                self.add("Frames, scene " + scene, frames.run, lab, d, self.a.conv,
                         self.p("an/%s_full.txt" % slug("Frames, scene " + scene)), len(d), 4, "frames " + scene, lists(js),
                         wants(js), extra=True)
        return main_rom, jobs

    def write(self, main_rom: str, jobs: list, out: str) -> tuple:
        res = [r[1] for r in self.rows] + [r[1] for r in self.extra]
        st = "FAIL" if "FAIL" in res else "INCOMPLETE" if (NOT_RUN in res or PARTED in res) else "PASS"
        when = max([os.path.getmtime(p) for p in glob.glob(self.p("*_res.txt"))] or [os.path.getmtime(self.run)])
        roms = sorted({j["rom"] for j in jobs})
        lines = ["# The gate of game_%s.rom: %s" % (main_rom, st), "",
                 "- Made by tools/gate/report.py from `%s` (runs of %s)." % (os.path.basename(os.path.normpath(self.run)),
                                                                             datetime.datetime.fromtimestamp(when).strftime("%Y-%m-%d %H:%M")),
                 "- ROMs: " + "; ".join("game_%s.rom SHA-256 %s" % (r, self.shas.get(r, "missing")) for r in roms) + ".",
                 "- Runs: %d (%s); every one a freshly powered machine with random RAM." % (
                     len(jobs), ", ".join("%s %d" % (q, sum(1 for j in jobs if j["queue"] == q)) for q in sorted({j["queue"] for j in jobs}))),
                 "- Reference: %s; the R800's split: %s." % (
                     os.path.basename(self.a.ref) if self.a.ref else "none",
                     "the timing logs of " + os.path.basename(os.path.normpath(self.a.r800_ref)) if self.a.r800_ref
                     else "the same file's slots" if self.a.ref else "none"),
                 "- Each gate's whole output: `an/<gate>.txt`. What the verdicts mean and what they cannot see: tools/gate/README.md.",
                 "", "| # | Gate | Result | Numbers |", "|---|---|---|---|"]
        for i, (title, r, text) in enumerate(self.rows, 1):
            lines.append("| %d | %s | %s | %s |" % (i, title, r, text.replace("|", "/")))
        if self.extra:
            lines += ["", "Extra runs (counted in the verdict):", "", "| Run | Result | Numbers |", "|---|---|---|"]
            for title, r, text in self.extra:
                lines.append("| %s | %s | %s |" % (title, r, text.replace("|", "/")))
        for name, title in (("Speed against the reference", "Speed"), ("The V9938's holds", "Holds"), ("Stops", "Stops")):
            path = self.p("an/%s.txt" % slug(name))
            if os.path.exists(path):
                with open(path) as f:
                    body = [l.rstrip("\n") for l in f][:-1]
                lines += ["", "## %s, run by run" % title, "", "```"] + body + ["```"]
        with open(out, "w") as f:
            f.write("\n".join(lines) + "\n")
        n = {k: res.count(k) for k in ("PASS", "FAIL", NOT_RUN, PARTED)}
        text = "%s: %d gates PASS, %d FAIL, %d not run, %d parted (of them %d extra rows, %d FAIL); %s" % (
            st, n["PASS"], n["FAIL"], n[NOT_RUN], n[PARTED], len(self.extra), sum(1 for e in self.extra if e[1] == "FAIL"), out)
        return st == "PASS", text


def main(argv: list) -> bool:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("run")
    ap.add_argument("--roms", required=True)
    ap.add_argument("--ref")
    ap.add_argument("--r800-ref")
    ap.add_argument("--front-dumps")
    ap.add_argument("--conv")
    ap.add_argument("--trace")
    ap.add_argument("--save-ref")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    # iCloud Drive's conflict copies ("<name> 2.txt": the repository lives in iCloud) would be picked up by
    # the analysers' globs (b2's texts gate, 2026-11-15): the stale ones go, any other stops the report
    import icloud_dups
    for folder in [a.run] + ([a.trace] if a.trace else []):
        stale, newer, orphan = icloud_dups.scan(folder)
        for path in stale:
            os.remove(path)
        if newer or orphan:
            raise GateError("iCloud copies newer than their original, or without one, in %s: %s"
                            % (folder, ", ".join((newer + orphan)[:3])))
    out = a.out or os.path.join(a.run, "gate.md")
    if os.path.exists(out):
        os.remove(out)                          # (a report that stops leaves no verdict behind)
    if a.save_ref and a.ref and os.path.abspath(a.save_ref) == os.path.abspath(a.ref):
        raise GateError("--save-ref is the --ref file: a run would be judged against itself")
    rep = Report(a.run, a.roms, a)
    main_rom, jobs = rep.build()
    ok, text = rep.write(main_rom, jobs, out)
    for title, r, t in rep.rows + rep.extra:
        print("%-10s %s: %s" % (r, title, t))
    verdict(ok, "gate", text)
    return ok


if __name__ == "__main__":
    run_main("gate", main)
