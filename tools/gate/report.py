#!/usr/bin/env python3
"""report.py RUN --roms DIR [--ref REF] [--r800-ref RUN0] [--conv DIR] [--trace DIR] [--save-ref REF]
          [--out FILE]

A whole gate as one Markdown table: RUN/gate.md, from a run folder (the OUT of tools/gate/gate.tcl's
gt_init). The queues' job files (RUN/*_jobs.txt) say what was run, on which machine, with which ROM
(DIR/game_<name>.rom and its labels); every analyser runs on what belongs to it and its whole output
goes to RUN/an/<gate>.txt.

  --ref REF        the reference numbers for speed, holds, stops and the R800's split (a file
                   --save-ref wrote from a run that passed; tools/gate/ref_test92.tsv is test92's).
                   Without it those gates are NOT RUN.
  --r800-ref RUN0  a run folder whose turbo R timing logs are the reference for the R800's split
                   instead of REF's rows (the same tags: g_m2_tl.txt, ...).
  --conv DIR       the converters' outputs for checkframe (frames.py's default otherwise)
  --trace DIR      where the same-logic RAM traces are (RUN by default)
  --save-ref REF   write this run's speed, holds, stops and R800 slots as a reference file

The gate's verdict: PASS when every gate of the table is PASS; FAIL when one is FAIL; INCOMPLETE when
none failed but one was NOT RUN (a run or a reference missing). Same-logic replays, when the folder
has them, are gates of the table, one a pair. The scenes outside the standard ones (map 2 to its end,
m2s, ...) are listed as extra rows: shown, not counted.

Prints the table's rows and "PASS|FAIL gate: ...".
"""
from __future__ import annotations

import argparse
import datetime
import glob
import hashlib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cheat  # noqa: E402
import checks  # noqa: E402
import frames  # noqa: E402
import gap3  # noqa: E402
import holds  # noqa: E402
import idelay  # noqa: E402
import immscan  # noqa: E402
import light  # noqa: E402
import r800cmp  # noqa: E402
import speed  # noqa: E402
import split  # noqa: E402
import stops  # noqa: E402
import trram  # noqa: E402
import tunes  # noqa: E402
from gatelib import GateError, Labels, run_main, tcl_list, verdict  # noqa: E402

R800 = ("Panasonic_FS-A1GT", "Panasonic_FS-A1ST")       # the machines whose split is the R800's
GATE_SCENES = {"m1": "map 1", "m2": "maps 2, 3 and 5", "m3": "maps 2, 3 and 5", "m5": "maps 2, 3 and 5"}
WINDOWS = {"m1": [(20, 40), (40, 100)], "m2": [(30, 63)], "m3": [(41, 82)], "m5": [(54, 92)], "m2s": [(30, 100)]}
NOT_RUN = "NOT RUN"


def jobs_of(run: str) -> list:
    """Every job of the folder's queues: dicts with kind, rom, machine, tag and the kind's own fields."""
    out = []
    for path in sorted(glob.glob(os.path.join(run, "*_jobs.txt"))):
        with open(path) as f:
            for line in f:
                w = tcl_list(line)
                if len(w) < 4:
                    continue
                j = dict(queue=os.path.basename(path)[:-9], kind=w[0], rom=w[1], machine=w[2], tag=w[3])
                if j["kind"] == "g":
                    j.update(scene=w[4], end=float(w[6]), dumps=w[7].split(), tl=len(w) > 9 and int(w[9]) > 0,
                             extra=w[11].split() if len(w) > 11 else [])
                elif j["kind"] == "tr":
                    j.update(scene=w[4], mode=w[7], rec=w[8] if len(w) > 8 else "")
                out.append(j)
    if not out:
        raise GateError("no queue's job file (*_jobs.txt) in %s" % run)
    return out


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

    def lab(self, rom: str) -> Labels:
        if rom not in self.labs:
            self.labs[rom] = Labels(os.path.join(self.roms, "game_" + rom))
        return self.labs[rom]

    def p(self, name: str) -> str:
        return os.path.join(self.run, name)

    def add(self, title: str, fn, *args, extra: bool = False, **kw):
        """One gate: fn(...) -> (ok, gate, text, lines); a GateError is a FAIL that says why."""
        try:
            ok, gate, text, lines = fn(*args, **kw)
        except (GateError, OSError) as e:
            ok, gate, text, lines = False, title, "the gate cannot judge: %s" % e, []
        with open(os.path.join(self.run, "an", slug(title) + ".txt"), "w") as f:
            f.write("\n".join(lines + ["%s %s: %s" % ("PASS" if ok else "FAIL", gate, text)]) + "\n")
        (self.extra if extra else self.rows).append((title, "PASS" if ok else "FAIL", text))

    def skip(self, title: str, why: str):
        self.rows.append((title, NOT_RUN, why))

    def build(self):
        jobs = jobs_of(self.run)
        scenes = [j for j in jobs if j["kind"] == "g" and j["extra"][:1] in ([], ["hp_on"])]     # (not the probes' runs)
        main_rom = (scenes or jobs)[0]["rom"]
        lab = self.lab(main_rom)

        def dumps(js, names=None):
            return [self.p(os.path.join("dumps", n)) for j in js for n in
                    (names(j) if names else [dump_name(j["tag"], t) for t in j["dumps"]])]

        def lists(js):
            return [self.p(j["tag"] + "_dumps.txt") for j in js]
        # --- the runs that are measured against a reference; this run's numbers as one, when asked
        sp = [(j["tag"], lo, hi, self.p(j["tag"] + "_ticks.txt"), self.p(j["tag"] + "_pics.txt"))
              for j in scenes for lo, hi in WINDOWS.get(j["scene"], []) if j["scene"] in GATE_SCENES]
        hd = [(j["tag"], j["extra"][1], j["extra"][2], self.p(j["tag"] + "_hold.txt"))
              for j in scenes if j["extra"][:1] == ["hp_on"] and j["scene"] in GATE_SCENES]
        r8 = [j for j in scenes if j["tl"] and j["machine"] in R800]
        r8runs = [(j["tag"], self.p(j["tag"] + "_tl.txt")) for j in r8]
        if self.a.save_ref:
            with open(self.a.save_ref, "w") as f:
                f.write("# the reference numbers of a gate run (tools/gate/report.py --save-ref): game_%s.rom, %s\n" % (
                    main_rom, self.sha(main_rom)))
            speed.run(sp, save=self.a.save_ref)
            holds.run(hd, save=self.a.save_ref)
            stops.run(sp, save=self.a.save_ref)
            if r8runs:
                r800cmp.run([], runs=r8runs, save=self.a.save_ref)
        # --- the pictures
        for title in ("map 1", "maps 2, 3 and 5"):
            js = [j for j in scenes if GATE_SCENES.get(j["scene"]) == title and j["dumps"]]
            d = dumps(js)
            if d:
                self.add("Frames, " + title, frames.run, lab, d, self.a.conv, self.p("an/%s_full.txt" % slug("Frames, " + title)),
                         len(d), 4, "frames " + title, lists(js))
            else:
                self.skip("Frames, " + title, "no run of these scenes with dumps")
        p1 = [j for j in jobs if j["kind"] == "p1"]
        if p1:
            d = dumps(p1, lambda j: [dump_name(j["tag"], t) for t in ("20.5", "21.5", "22.5", "24")])
            self.add("Frames, the police car's light", frames.run, lab, d, self.a.conv,
                     self.p("an/%s_full.txt" % slug("Frames, the police car's light")), len(d), 4, "frames light", lists(p1))
            self.add("The light's writes", light.run, lab, [self.p(j["tag"] + "_light.txt") for j in p1])
        else:
            self.skip("Frames, the police car's light", "no light run (p1)")
            self.skip("The light's writes", "no light run (p1)")
        # --- the split
        z80 = [self.p(j["tag"] + "_tl.txt") for j in scenes if j["tl"] and j["machine"] not in R800 and j["scene"] in GATE_SCENES]
        if z80:
            self.add("The split (Z80)", split.run, z80)
            self.add("Writes at once in a shown line", immscan.run, z80)
            self.add("S#1 reads, the Hotbit's 21/29 us", gap3.run, lab, z80)
            self.add("The split's interrupt delay", idelay.run, lab, z80)
        else:
            for t in ("The split (Z80)", "Writes at once in a shown line", "S#1 reads, the Hotbit's 21/29 us", "The split's interrupt delay"):
                self.skip(t, "no raster timing log of a Z80 machine")
        if r8 and self.a.r800_ref:
            pairs = [(os.path.join(self.a.r800_ref, j["tag"] + "_tl.txt"), self.p(j["tag"] + "_tl.txt")) for j in r8]
            self.add("The R800's split against the reference", r800cmp.run, pairs)
        elif r8 and self.a.ref:
            self.add("The R800's split against the reference", r800cmp.run, [], runs=r8runs, ref=self.a.ref)
        else:
            self.skip("The R800's split against the reference", "no turbo R timing log" if not r8 else "no reference (--ref or --r800-ref)")
        # --- the checks of every run, the tunes
        res = sorted(glob.glob(self.p("*_res.txt")))
        self.add("Too fast, VDP audit, MSX Pico+ watch", checks.run, res)
        mus = [self.p(j["tag"] + "_mus.txt") for j in scenes if j["scene"] in GATE_SCENES]
        if mus:
            self.add("The maps' tunes", tunes.run, mus)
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
            self.add("The cheat build's chain", cheat.run, cl, [self.p(j["tag"] + "_cheat.txt") for j in ch])
            d = dumps(ch, lambda j: [j["tag"] + s for s in ("_m1", "_m2", "_m5", "_m1b")])
            self.add("Frames, the cheat chain", frames.run, cl, d, self.a.conv,
                     self.p("an/%s_full.txt" % slug("Frames, the cheat chain")), len(d), 4, "frames cheat", lists(ch))
        else:
            self.skip("The cheat build's chain", "no cheat run (ch)")
            self.skip("Frames, the cheat chain", "no cheat run (ch)")
        # --- same logic, when its runs were made: each replay against its record
        tr = {j["tag"]: j for j in jobs if j["kind"] == "tr"}
        for j in tr.values():
            if j["mode"] == "play" and j["rec"] in tr:
                r = tr[j["rec"]]
                self.add("Same logic, %s (game_%s) against %s (game_%s)" % (j["tag"], j["rom"], r["tag"], r["rom"]), trram.run,
                         self.lab(r["rom"]), self.lab(j["rom"]), self.p(r["tag"] + "_ram.txt"), self.p(j["tag"] + "_ram.txt"),
                         self.a.trace)
        # --- extra: the other scenes' frames
        for scene in sorted({j["scene"] for j in scenes} - set(GATE_SCENES)):
            js = [j for j in scenes if j["scene"] == scene and j["dumps"]]
            if js:
                d = dumps(js)
                self.add("Frames, scene " + scene, frames.run, lab, d, self.a.conv,
                         self.p("an/%s_full.txt" % slug("Frames, scene " + scene)), len(d), 4, "frames " + scene, lists(js), extra=True)
        return main_rom, jobs

    def sha(self, rom: str) -> str:
        with open(os.path.join(self.roms, "game_%s.rom" % rom), "rb") as f:
            return "SHA-256 " + hashlib.sha256(f.read()).hexdigest()

    def write(self, main_rom: str, jobs: list, out: str) -> tuple:
        res = [r[1] for r in self.rows]
        state = "FAIL" if "FAIL" in res else "INCOMPLETE" if NOT_RUN in res else "PASS"
        when = max(os.path.getmtime(p) for p in glob.glob(self.p("*_res.txt")) or [self.run])
        roms = sorted({j["rom"] for j in jobs})
        lines = ["# The gate of game_%s.rom: %s" % (main_rom, state), "",
                 "- Made by tools/gate/report.py from `%s` (runs of %s)." % (os.path.basename(os.path.normpath(self.run)),
                                                                             datetime.datetime.fromtimestamp(when).strftime("%Y-%m-%d %H:%M")),
                 "- ROMs: " + "; ".join("game_%s.rom %s" % (r, self.sha(r)) for r in roms) + ".",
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
            lines += ["", "Extra runs (shown, not counted in the verdict):", "", "| Run | Result | Numbers |", "|---|---|---|"]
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
        n = {k: res.count(k) for k in ("PASS", "FAIL", NOT_RUN)}
        text = "%s: %d gates PASS, %d FAIL, %d not run; %d extra rows (%d FAIL); %s" % (
            state, n["PASS"], n["FAIL"], n[NOT_RUN], len(self.extra), sum(1 for e in self.extra if e[1] == "FAIL"), out)
        return state == "PASS", text


def main(argv: list) -> bool:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("run")
    ap.add_argument("--roms", required=True)
    ap.add_argument("--ref")
    ap.add_argument("--r800-ref")
    ap.add_argument("--conv")
    ap.add_argument("--trace")
    ap.add_argument("--save-ref")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    rep = Report(a.run, a.roms, a)
    main_rom, jobs = rep.build()
    ok, text = rep.write(main_rom, jobs, a.out or os.path.join(a.run, "gate.md"))
    for title, r, t in rep.rows + rep.extra:
        print("%-10s %s: %s" % (r, title, t))
    verdict(ok, "gate", text)
    return ok


if __name__ == "__main__":
    run_main("gate", main)
