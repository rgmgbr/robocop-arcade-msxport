#!/usr/bin/env python3
"""frames.py --labels BASE [--conv DIR] [--full FILE] [--expect N] [--index FILE]... [--map N] [--jobs N]
          [--gate NAME] DUMP...

The pictures: tools/checkframe.py on every dump (a prefix, its .vram, or a glob of them), each against
the set of the map it shows (st_map in the dump's RAM, by the label: checkframe's `auto DIR`, tools/
convsets.py's files: stage 1's for map 1 and the maps not yet BUILT, DIR/m27's for the others; since
map 2's look). A frame passes only when its verdict line ends in
"): exact" and says "palette grade" and "HUD exact" (checkframe compared the palette and the HUD; a
missing label stops checkframe, exit 2); a line anywhere in checkframe's output with "NOT grade" (the
palette is not the stage's under the grade in RAM) and a non-zero exit fail the gate too, and so does
a count of dumps other than --expect. --full keeps every line checkframe printed, each with its dump's
name. --index: the runs' lists of the dumps they made (OUT/TAG_dumps.txt: "<name> <time> map <m>
round <r> flow <f>", read in openMSX when the dump was made): a dump whose RAM says another map, or
that no index lists, fails (the dump's RAM is not where the labels say).

Which map and which moment (report.py gives each dump its scene's): a dump that shows another map
than its scene's (--map), whose flow is not 0 (a stage's end, a game over: not play), or that was
made more than 1 s after the second it was asked for (the name's _<s>: the next picture came late,
or the game was elsewhere) fails. The pictures are counted, not the dumps: dumps made at one instant
are one picture.

BASE: the ROM's path without its extension (its labels beside it). DIR: build/conv of this checkout,
else the build tree tools/labrom.sh linked (.labbuild/conv). checkframe runs with this checkout's model
(it must be the ROM's) in ~/.venvs/msxports (numpy, Pillow), niced, --jobs at a time (4).

Prints each frame's verdict, then "PASS|FAIL <gate>: exact N of M; ...".
"""
from __future__ import annotations

import argparse
import glob
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gatelib import REPO, GateError, Labels, run_main, verdict  # noqa: E402
sys.path.insert(0, os.path.join(REPO, "tools"))
import convsets  # noqa: E402

RAM_AT = "VARS"                     # a dump's .ram starts at this label (tools/openmsx_game.tcl rg_dump)
LATE = 1.0                          # s: a dump made later than this after its second is another moment
NOTES = ("palette grade", "HUD exact")  # what an exact verdict line must also say (checkframe compared them)


def venv_python() -> str:
    py = os.path.expanduser("~/.venvs/msxports/bin/python")
    return py if os.path.exists(py) else sys.executable


def conv_dir(given: str | None) -> str:
    for d in ([given] if given else [os.path.join(REPO, "build", "conv"), os.path.join(REPO, ".labbuild", "conv")]):
        if os.path.isdir(d):
            return os.path.abspath(d)
    raise GateError("no conv folder (--conv DIR: the converters' outputs, build/conv)")


def dump_byte(prefix: str, lab: Labels, label: str) -> int:
    """A byte of a dump's RAM at a label."""
    with open(prefix + ".ram", "rb") as f:
        ram = f.read()
    at = lab(label) - lab(RAM_AT)
    if not 0 <= at < len(ram):
        raise GateError("%s is outside the dump's RAM (%s.ram)" % (label, prefix))
    return ram[at]


def dump_map(prefix: str, lab: Labels) -> int:
    """The map a dump shows: st_map in its RAM."""
    return dump_byte(prefix, lab, "st_map")


def read_index(paths: list) -> dict:
    """{dump name: map} from the runs' dump lists ("<name> <time> map <map> round <round> [flow <f>]")."""
    return {k: v["map"] for k, v in read_index_full(paths).items()}


def read_index_full(paths: list) -> dict:
    """{dump name: dict(time, map, round, flow or None)} from the runs' dump lists."""
    out = {}
    for p in paths:
        if not os.path.exists(p):
            raise GateError("no dump list %s" % p)
        with open(p) as f:
            for line in f:
                w = line.split()
                if len(w) >= 4 and w[2] == "map":
                    out[w[0]] = dict(time=float(w[1]), map=int(w[3]), round=int(w[5]) if len(w) > 5 else None,
                                     flow=int(w[7]) if len(w) > 7 and w[6] == "flow" else None)
    return out


def asked_second(name: str) -> float | None:
    """The second a dump was asked for, from its name (gt_dump_name: TAG_012, TAG_020.5); None for a dump
    asked by an event (the cheat chain's TAG_m1, a replay's TAG_t<tick>)."""
    tail = name.rsplit("_", 1)[-1]
    try:
        return float(tail)
    except ValueError:
        return None


def check_one(prefix: str, lab: Labels, conv: str, index: dict | None = None, want: int | None = None) -> dict:
    name = os.path.basename(prefix)
    for ext in (".vram", ".regs", ".pal", ".ram"):
        if not os.path.exists(prefix + ext):
            return dict(name=name, map=None, lines=["(no %s%s)" % (name, ext)], rc=2, verdict="(no dump)")
    m = dump_map(prefix, lab)
    entry = index.get(name) if index is not None else None
    if index is not None and (entry is None or entry["map"] != m):
        return dict(name=name, map=m, lines=[], rc=2, verdict="(the dump's RAM says map %d, the run's list %s)" % (
            m, entry["map"] if entry else None))
    if want is not None and m != want:
        return dict(name=name, map=m, lines=[], rc=2, verdict="(map %d shown, the scene's is map %d: another moment)" % (m, want))
    flow = dump_byte(prefix, lab, "flow")
    if flow:
        return dict(name=name, map=m, lines=[], rc=2, verdict="(flow %d: a stage's end or a game over, not play)" % flow)
    asked = asked_second(name)
    if entry is not None and asked is not None and entry["time"] - asked > LATE:
        return dict(name=name, map=m, lines=[], rc=2, verdict="(made at %.3f s, %.2f s after its second: not that moment)" % (
            entry["time"], entry["time"] - asked))
    stage = str(convsets.files(conv, m)["stage"])     # (the set the map shows: tools/convsets.py)
    if not os.path.exists(stage + ".til"):
        return dict(name=name, map=m, lines=[], rc=2, verdict="(map %d: no stage %s)" % (m, stage))
    r = subprocess.run(["nice", "-n", "15", venv_python(), "-I", os.path.join("tools", "checkframe.py"), prefix,
                        lab.base + ".labels", "auto", conv], cwd=REPO, capture_output=True, text=True)
    lines = (r.stdout + r.stderr).splitlines()
    v = next((ln for ln in lines if ln.startswith(prefix + ":")), "(no verdict line)")
    return dict(name=name, map=m, lines=lines, rc=r.returncode, verdict=v[len(prefix) + 2:] if v.startswith(prefix) else v)


def is_exact(v: str) -> bool:
    return v.endswith("): exact") and all(n in v for n in NOTES)


def run(lab: Labels, dumps: list, conv: str | None = None, full: str | None = None, expect: int | None = None,
        jobs: int = 4, gate: str = "frames", index: list | None = None, want: dict | None = None) -> tuple:
    """want: {dump name: the map its scene shows}"""
    conv = conv_dir(conv)
    idx = read_index_full(index) if index else None
    prefixes = []
    for d in dumps:
        hits = sorted(glob.glob(d)) if any(c in d for c in "*?[") else [d]
        prefixes += [h[:-5] if h.endswith(".vram") else h for h in hits if not any(h.endswith(e) for e in (".regs", ".pal", ".ram", ".ramd", ".ramf", ".ramc", ".ram8", ".png"))]
    prefixes = sorted(set(prefixes))
    with ThreadPoolExecutor(max_workers=jobs) as ex:
        res = list(ex.map(lambda p: check_one(p, lab, conv, idx, (want or {}).get(os.path.basename(p))), prefixes))
    exact = [r for r in res if is_exact(r["verdict"])]
    notgrade = [(r["name"], ln) for r in res for ln in r["lines"] if "NOT grade" in ln]
    exits = [r for r in res if r["rc"]]
    out = []
    if full:
        with open(full, "w") as f:
            for r in res:
                f.write("%s| (map %s)\n" % (r["name"], r["map"]))
                for ln in r["lines"]:
                    f.write("%s| %s\n" % (r["name"], ln))
                f.write("%s| (exit %d)\n" % (r["name"], r["rc"]))
    for r in res:
        out.append("%s (map %s): %s" % (r["name"], r["map"], r["verdict"]))
    for r in res:
        if r not in exact:
            out.append("NOT EXACT %s: %s" % (r["name"], r["verdict"][-200:]))
    for name, ln in notgrade:
        out.append("NOT GRADE %s: %s" % (name, ln[-160:]))
    for r in exits:
        out.append("EXIT %d %s" % (r["rc"], r["name"]))
    maps = sorted({r["map"] for r in res if r["map"] is not None})

    def picture(r):                 # (a run's dumps made at one instant are one picture)
        e = idx.get(r["name"]) if idx else None
        return (r["name"].rsplit("_", 1)[0], e["time"]) if e else r["name"]
    pics, pics_exact = {picture(r) for r in res}, {picture(r) for r in exact}
    text = "exact %d of %d pictures (%d dumps; maps %s); lines with \"NOT grade\": %d; non-zero exits: %d" % (
        len(pics_exact), len(pics), len(res), ", ".join(str(m) for m in maps) or "-", len(notgrade), len(exits))
    ok = bool(res) and len(exact) == len(res) and not notgrade and not exits
    if expect is not None:
        text += "; dumps expected %d" % expect
        ok = ok and len(res) == expect
    return ok, gate, text, out


def main(argv: list) -> bool:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[1], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--labels", required=True)
    ap.add_argument("--conv")
    ap.add_argument("--full")
    ap.add_argument("--expect", type=int)
    ap.add_argument("--index", action="append")
    ap.add_argument("--map", type=int, help="the map every dump must show")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--gate", default="frames")
    ap.add_argument("dumps", nargs="+")
    a = ap.parse_args(argv)
    want = None
    if a.map is not None:
        want = {}
        for d in a.dumps:
            for h in (sorted(glob.glob(d)) if any(c in d for c in "*?[") else [d]):
                want[os.path.basename(h[:-5] if h.endswith(".vram") else h)] = a.map
    ok, gate, text, out = run(Labels(a.labels), a.dumps, a.conv, a.full, a.expect, a.jobs, a.gate, a.index, want)
    print("\n".join(out))
    verdict(ok, gate, text)
    return ok


if __name__ == "__main__":
    run_main("frames", main)
