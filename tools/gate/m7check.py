#!/usr/bin/env python3
"""m7check.py: the map 7 steps' standing checks as one command (F12a, 2026-11-26; m7check.py adapted).

m7check.py (M6b3b) was made for a main without map 6. Since M6d (de2b7cc) main's product has map 6 (M6_ON 1), and
m7check fails 4 rows by design. m7check is its copy for a main with map 6 and for map 7's flag, M7_ON:
  - the builds: make rom and make test with M7_ON 0 and 1; labrom's m7 (TAG=93 M7_ON=1) and m7c (TAG=93 M7_ON=1
    CHEAT=1 INVULN=1) in place of m6 and m6c; prod, a1 and a1c (M7_ON 0) against main's;
  - REF is MAIN/build/m7ref ($M7CHECK_REF, --ref): main's M6_ON 1 references and records;
  - when REF's a1 has map 6 (its labels' M6_ON 1), the same logic masks mask_logic.txt plus mask_m7.txt (m7 and
    main's a1 share map 6's layout: the FF block and C760h-C8FFh are compared, not masked), and the rows "C760h-C8FFh
    unused by main" and "Map 5's fighters by record" are dropped (INFO): their premise, an M6_ON 0 main, is gone;
  - a replay exactly one tick short of its record, the same over every tick it has, is accepted and said so (the
    harness's edge at the record's end: M6d's e_n3, 768 of 769);
  - the cheat chain is 1,2,4,3,5,6,7,1 when m7c has map 7 (its blob M7's label M7_BANK), else 1,2,4,3,5,6,1.
The rest is m6check's, below (read m6 as m7, M6_ON as M7_ON).


Each map 6 step had rebuilt these checks by hand (20-30 tool calls a step). openMSX is driven only through the
MSX-AI MCP tools, so the command has three phases around the two lanes' `msx_local_cmd`:

  python3 tools/gate/m7check.py prep TREE BT WORK
      TREE the branch's checkout, BT its build tree (make BUILD=BT; labrom.sh's LABROM_BUILD), WORK a scratch folder
      (its roms/, groms/, gate/ and trace/ are emptied first). Every step is capped:
        - make rom and make test, M6_ON 0 then 1 (make test runs banklint and ramlint);
        - tools/labrom.sh into WORK/roms: prod; a1 TAG=93; a1c TAG=93 CHEAT=1 INVULN=1; m6 TAG=93 M6_ON=1;
          m6c TAG=93 M6_ON=1 CHEAT=1 INVULN=1 (cheat.tcl: the time out must not kill);
        - cmp of prod, a1 and a1c against main's references (REF/roms);
        - the gate's layout: WORK/groms (game_base: REF's a1 with its labels and banks; game_m6; game_m6c), REF's
          same-logic records copied into WORK/gate and WORK/trace;
        - the lanes' drivers: WORK/lane_a.tcl, same logic on maps 1, 2, 3, 5 (gt_jobs play m6 n) and 4 (play4), e and
          x, replayed on m6 against the records on main's a1 (when REF holds no records of REF's a1, the lists rec and
          rec4 run first, on game_base); WORK/lane_b.tcl, the cheat list on m6c (the chain 1,2,4,3,5,6,1 with its
          frames and READY? texts, and map 2's boss point).
  msx_local_cmd "source {WORK/lane_a.tcl}" on one lane, "source {WORK/lane_b.tcl}" on the other (each booted
      headless, its emulock held: build/archive/m2/AGENT_RULES.md). Both return at once.
  python3 tools/gate/m7check.py wait WORK
      tools/gate/gqwait.py on each lane's lists, both at once, each capped (run it in the background: it always
      exits; 0 when both lanes finished, 4 when either stalled: gqwait's stall files are in WORK/gate).
  python3 tools/gate/m7check.py verdict WORK
      tools/gate/report.py over WORK/gate, the rows m7check owns, and prep's rows: one table, then
      "PASS m7check: ..." or "FAIL m7check: ...". Records this run made (lane a's rec and rec4, every job ok, on
      REF's a1) are kept in REF for the next runs.

  python3 tools/gate/m7check.py ref ROMDIR [--rec GATE TRACE]
      Main's references, set once a main whose M6_ON 0 product changed is merged: ROMDIR/{prod,a1,a1c} (labrom.sh
      folders built from main: a1 with its labels and banks) into REF/roms. With --rec, the same-logic records of a
      gate run on that a1 (its OUT and TRACE: lists rec and rec4) into REF/rec and REF/trace (gzipped).

REF is MAIN/build/m6ref (MAIN: the path of TREE's remote "main"), or --ref DIR / $M6CHECK_REF. The records are reused
while REF's a1 is unchanged: REF/rec/SHA.txt names the ROM they were recorded on.
The verdict's rows: make rom and make test (M6_ON 0 and 1: EXIT 0, no banklint hit, ramlint "0 new"), the three cmp,
the two lab builds, report.py's "The runs and the ROM", the 10 same-logic rows (e and x, maps 1-5: trram.py with
mask_logic.txt and mask_m6.txt, the fighters' FF block: PASS, every tick of the record), the cheat chain (maps 1, 2, 4, 3, 5, 6, 1 and bonus rounds 3, 6), its frames, the READY? texts, map
2's boss scene and its frames. report.py's "Too fast, VDP audit, MSX Pico+ watch" is printed as INFO: its positive
control (wt) is the gate list's, not run here.
(M6b3c) A same-logic course PARTED at a known VDP gate (trram.py names the gates_logic.txt rule) is accepted, as the
gate list accepts it, and the table says so. mask_m6.txt works by map: on map 1 MAPRAM is compared by address (map 1's
words, where M6_ON 1 moved maps 2-7's labels), the FF block and C760h-C8FFh are masked on the maps main leaves them
alone; the row "C760h-C8FFh unused by main" checks main's records for that on every run.
"""
from __future__ import annotations

import argparse
import glob
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MAME_O = ["mame/front/title.png", "mame/attract3/snap/robocop/0679.png", "mame/tunes/sound.txt",
          "mame/sfx/sound.txt", "mame/bonus0/bonus.txt"]          # make -o: never re-run the MAME captures
BUILDS = [("prod", []), ("a1", ["TAG=93"]), ("a1c", ["TAG=93", "CHEAT=1", "INVULN=1"]),
          ("m7", ["TAG=93", "M7_ON=1"]), ("m7c", ["TAG=93", "M7_ON=1", "CHEAT=1", "INVULN=1"])]
LANE_A_REC = ["rec", "play", "rec4", "play4"]
LANE_A = ["play", "play4"]
LANE_B = ["cheat"]
ROWS = ["The runs and the ROM", "The cheat build's chain", "Frames, the cheat chain", "The texts on every map",
        "The boss scene (map 2)", "Frames, map 2's boss"]
INFO = ["Too fast, VDP audit, MSX Pico+ watch"]
CHAIN = "maps 1, 2, 4, 3, 5, 6, 1 and bonus rounds 3, 6"
CHAIN7 = "maps 1, 2, 4, 3, 5, 6, 7, 1 and bonus rounds 3, 6"   # (F12a) m7c with map 7 (M7_BANK)
SHORT1 = re.compile(r"FAIL same logic: \S+ vs \S+: the same for (\d+) ticks, but \S+ has (\d+) of \S+'s (\d+): "
                    r"not compared to the end$")   # (F12a) trram's only fault: the replay ends before its record


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def run(cmd, log, cap, cwd=None, env=None):
    """cmd with its output in log, killed after cap s; its exit (124: the cap)."""
    with open(log, "w") as f:
        try:
            return subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, cwd=cwd, env=env, timeout=cap).returncode
        except subprocess.TimeoutExpired:
            f.write("\nTIMEOUT after %d s\n" % cap)
            return 124


def refdir(a, tree=None):
    if a.ref:
        return a.ref
    if os.environ.get("M7CHECK_REF"):
        return os.environ["M7CHECK_REF"]
    url = subprocess.run(["git", "-C", tree or HERE, "remote", "get-url", "main"], capture_output=True,
                         text=True).stdout.strip()
    if not url or not os.path.isdir(url):
        sys.exit("m7check: no REF: give --ref (the tree has no local remote 'main')")
    return os.path.join(url, "build", "m7ref")


def copy_rom(src_dir, name, dst_dir, new):
    """every file of labrom's game_<name>.* into dst_dir as game_<new>.*"""
    n = 0
    for p in glob.glob(os.path.join(src_dir, "game_%s.*" % name)):
        if re.search(r" \d+\.", os.path.basename(p)):
            continue                       # iCloud's conflict copies
        shutil.copy2(p, os.path.join(dst_dir, "game_%s%s" % (new, os.path.basename(p)[len("game_" + name):])))
        n += 1
    return n


def lint(log):
    t = open(log, errors="replace").read()
    bank = [l for l in t.splitlines() if l.startswith("banklint: ")]
    ram = [l for l in t.splitlines() if "new overlap" in l]
    bad = [l for l in bank if re.search(r"\b[1-9]\d* hit", l)] + [l for l in ram if not re.search(r"\b0 new", l)]
    return bank, ram, bad


def prep(a):
    tree, bt, work = (os.path.abspath(x) for x in (a.tree, a.bt, a.work))
    ref = refdir(a, tree)
    if os.path.isdir(os.path.join(tree, "build")):
        sys.exit("m7check: %s/build exists: the tree must build only into BT" % tree)
    for d in ("roms", "groms", "gate", "trace"):
        shutil.rmtree(os.path.join(work, d), ignore_errors=True)
        os.makedirs(os.path.join(work, d))
    py = a.python or os.path.expanduser("~/.venvs/msxports/bin/python")
    head = subprocess.run(["git", "-C", tree, "log", "-1", "--format=%h %s"], capture_output=True,
                          text=True).stdout.strip()
    rows = []
    o = sum([["-o", os.path.join(bt, m)] for m in MAME_O], [])
    for v in (0, 1):
        log = os.path.join(work, "mkrom_%d.log" % v)
        e = run(["make", "BUILD=" + bt, "SET=" + os.path.join(tree, "arcade", "robocop.zip")] + o +
                ["M7_ON=%d" % v, "rom"], log, a.cap_rom, cwd=tree)
        tail = [l for l in open(log, errors="replace") if l.startswith("ROM budget")][-1:] or ["no ROM budget line"]
        rows.append(["make rom, M7_ON %d" % v, "PASS" if e == 0 else "FAIL", "EXIT %d; %s" % (e, tail[0].strip()[:150])])
        log = os.path.join(work, "mktest_%d.log" % v)
        e = run(["make", "BUILD=" + bt, "PYTHON=" + py, "M7_ON=%d" % v, "test"], log, a.cap_test, cwd=tree)
        bank, ram, bad = lint(log)
        ok = e == 0 and bank and ram and not bad
        rows.append(["make test, M7_ON %d" % v, "PASS" if ok else "FAIL",
                     "EXIT %d; %s; ramlint %s" % (e, (bank or ["no banklint line"])[-1][:60], "; ".join(
                         re.sub(r"ramlint (RBV \d+):.*?(\d+ new overlaps).*", r"\1 \2", l) for l in ram) or "no line")])
        if os.path.isdir(os.path.join(tree, "build")):
            rows.append(["no build/ in the tree", "FAIL", "make created %s/build" % tree])
    env = dict(os.environ, LABROM_BUILD=bt)
    shas = {}
    for n, v in BUILDS:                    # one after another: labrom.sh remakes the checkout's .labbuild link, and
        d = os.path.join(work, "roms", n)  # builds at once raced on it ("ln: .labbuild/bt: File exists")
        os.makedirs(d)
        e = run([os.path.join(tree, "tools", "labrom.sh"), d, n] + v, d + ".log", a.cap_lab, cwd=tree, env=env)
        rom = os.path.join(work, "roms", n, "game_%s.rom" % n)
        shas[n] = sha(rom) if e == 0 and os.path.isfile(rom) else None
        if n in ("m7", "m7c"):
            rows.append(["labrom %s (%s)" % (n, " ".join(v)), "PASS" if shas[n] else "FAIL",
                         "EXIT %d; %s" % (e, (shas[n] or "no ROM")[:16])])
    for n in ("prod", "a1", "a1c"):
        r = os.path.join(ref, "roms", "game_%s.rom" % n)
        if not os.path.isfile(r):
            rows.append(["cmp %s, main's" % n, "FAIL", "no reference %s" % r])
        elif not shas[n]:
            rows.append(["cmp %s, main's" % n, "FAIL", "not built (roms/%s.log)" % n])
        else:
            same = sha(r) == shas[n]
            rows.append(["cmp %s, main's" % n, "PASS" if same else "FAIL",
                         ("identical: %s" if same else "DIFFERS: %%s, main's %s" % sha(r)[:12]) % shas[n][:12]])
    groms, out, trace = (os.path.join(work, d) for d in ("groms", "gate", "trace"))
    base = os.path.join(ref, "roms", "base")
    nb = copy_rom(base, "base", groms, "base") if os.path.isdir(base) else 0
    for n in ("m7", "m7c"):
        copy_rom(os.path.join(work, "roms", n), n, groms, n)
    rsha = os.path.join(ref, "rec", "SHA.txt")
    a1ref = sha(os.path.join(groms, "game_base.rom")) if nb else None
    have = a1ref and os.path.isfile(rsha) and open(rsha).read().split()[0] == a1ref
    if have:
        for p in glob.glob(os.path.join(ref, "rec", "*.txt")):
            if os.path.basename(p) != "SHA.txt":
                shutil.copy2(p, out)
        for p in glob.glob(os.path.join(ref, "trace", "*.ram.gz")):
            with gzip.open(p, "rb") as f, open(os.path.join(trace, os.path.basename(p)[:-3]), "wb") as g:
                shutil.copyfileobj(f, g)
    rows.append(["records (main's a1)", "PASS" if nb else "FAIL",
                 ("reused: REF/rec on %s" % a1ref[:12]) if have else
                 ("none of %s in REF: lane a records them first (rec, rec4)" % (a1ref or "?")[:12]) if nb else
                 "no REF/roms/base: run m7check.py ref first"])
    lane_a = LANE_A if have else LANE_A_REC
    hdr = "source {%s}\ngt_init {%s} {%s} {%s}\n" % (os.path.join(tree, "tools", "gate", "gate.tcl"), out, groms, trace)
    with open(os.path.join(work, "lane_a.tcl"), "w") as f:
        f.write("# m7check lane a: same logic, maps 1, 2, 3, 5 and 4, e and x: records on main's a1 (base), replays on m7\n")
        f.write(hdr + "set r4 {}; set p4 {}\nforeach {l m s1 s2} [lrange $::GT_MACH 0 7] {\n"
                "    set e [format %.1f [gt_late 85 0 1]]\n"
                "    lappend r4 [list tr base $m ${l}_r4 m4t $s2 $e rec \"\" 4]\n"
                "    lappend p4 [list tr m7 $m ${l}_n4 m4t $s2 $e play ${l}_r4 4]\n}\n")
        f.write("gq_seq [list %s]\n" % " ".join({"rec": "rec [gt_jobs rec base]", "play": "play [gt_jobs play m7 n]",
                                                  "rec4": "rec4 $r4", "play4": "play4 $p4"}[x] for x in lane_a))
    with open(os.path.join(work, "lane_b.tcl"), "w") as f:
        f.write("# m7check lane b: the cheat list on m7c (the chain 1,2,4,3,5,6(,7),1; map 2's boss point)\n")
        f.write(hdr + "gq_seq [list cheat [gt_jobs cheat m7c]]\n")
    st = {"tree": tree, "head": head, "bt": bt, "ref": ref, "rows": rows, "lane_a": lane_a, "lane_b": LANE_B,
          "made_rec": not have, "a1ref": a1ref, "t": time.strftime("%Y-%m-%d %H:%M")}
    json.dump(st, open(os.path.join(work, "m7check.json"), "w"), indent=1)
    table(rows, "m7check prep: %s (%s)" % (tree, head))
    print("next: msx_local_cmd 'source {%s}' on one lane, 'source {%s}' on the other; then m7check.py wait %s" %
          (os.path.join(work, "lane_a.tcl"), os.path.join(work, "lane_b.tcl"), work))
    return 0 if all(r[1] == "PASS" for r in rows) else 1


def table(rows, title):
    print(title)
    print("| Check | Verdict | Detail |\n|---|---|---|")
    for r in rows:
        print("| %s | %s | %s |" % tuple(x.replace("|", "/") for x in r))


def wait(a):
    work = os.path.abspath(a.work)
    st = json.load(open(os.path.join(work, "m7check.json")))
    out = os.path.join(work, "gate")
    ps = {}
    for lane in ("a", "b"):
        ps[lane] = subprocess.Popen([sys.executable, os.path.join(HERE, "gqwait.py"), out] + st["lane_" + lane],
                                    stdout=open(os.path.join(work, "gqwait_%s.log" % lane), "w"),
                                    stderr=subprocess.STDOUT)
    ex = {}
    t0 = time.time()
    for lane, p in ps.items():
        try:
            ex[lane] = p.wait(timeout=max(1, a.cap - (time.time() - t0)))
        except subprocess.TimeoutExpired:
            p.kill()
            ex[lane] = 124
    for lane in ("a", "b"):
        print("lane %s (%s): gqwait EXIT %d" % (lane, " ".join(st["lane_" + lane]), ex[lane]))
        print("".join(open(os.path.join(work, "gqwait_%s.log" % lane)).readlines()[-6:]).rstrip())
    st["wait"] = ex
    json.dump(st, open(os.path.join(work, "m7check.json"), "w"), indent=1)
    return 0 if all(v == 0 for v in ex.values()) else 4


def verdict(a):
    work = os.path.abspath(a.work)
    st = json.load(open(os.path.join(work, "m7check.json")))
    rows = list(st["rows"])
    out, groms, trace = (os.path.join(work, d) for d in ("gate", "groms", "trace"))
    for lane, e in sorted(st.get("wait", {"a": None, "b": None}).items()):
        rows.append(["gqwait, lane %s" % lane, "PASS" if e == 0 else "FAIL",
                     "EXIT %s (%s)" % (e, " ".join(st["lane_" + lane]))])
    cmd = [sys.executable, os.path.join(HERE, "report.py"), out, "--roms", groms, "--trace", trace,
           "--conv", os.path.join(st["bt"], "conv")]
    refs = sorted(glob.glob(os.path.join(HERE, "ref_int*_omsx22.tsv")), key=lambda p: int(re.findall(r"\d+", os.path.basename(p))[0]))
    if refs:
        cmd += ["--ref", refs[-1]]
    log = os.path.join(work, "report.txt")
    run(cmd, log, a.cap, cwd=st["tree"])
    got = {}
    for line in open(log, errors="replace"):
        m = re.match(r"^(PASS|FAIL|NOT RUN|PARTED|INCOMPLETE)\s+(.+?): (.*)$", line.rstrip())
        if m:
            got[m.group(2)] = (m.group(1), m.group(3))
    chain = CHAIN7 if "M7_BANK" in labmain(os.path.join(groms, "game_m7c")) else CHAIN
    for name in ROWS:
        v, d = got.get(name, ("FAIL", "no row in report.py's output (report.txt)"))
        if name == "The cheat build's chain" and v == "PASS" and chain not in d:
            v, d = "FAIL", "not the chain %s: %s" % (chain, d)
        rows.append([name, v if v in ("PASS", "FAIL") else "FAIL" if v != "PASS" else v, d[:170]])
    m6main = labmain(os.path.join(groms, "game_base")).get("M6_ON", 0) == 1   # (F12a) main has map 6
    mask = os.path.join(work, "mask.txt")
    with open(mask, "w") as f:
        for m in (("mask_logic.txt", "mask_m7.txt") if m6main else ("mask_logic.txt", "mask_m6.txt")):
            f.write(open(os.path.join(HERE, m)).read())
    for l in ("e", "x"):
        for n in range(1, 6):
            ra, rb = (os.path.join(out, "%s_%s%d_ram.txt" % (l, k, n)) for k in ("r", "n"))
            log = os.path.join(work, "trram_%s%d.txt" % (l, n))
            e = run([sys.executable, os.path.join(HERE, "trram.py"), "--labels", os.path.join(groms, "game_base"),
                     "--labels-b", os.path.join(groms, "game_m7"), "--trace", trace, "--mask", mask, "--map", str(n),
                     ra, rb], log, a.cap, cwd=st["tree"])
            last = ([x for x in open(log, errors="replace") if "same logic" in x] or ["no verdict line"])[-1].strip()
            v = {0: "PASS", 3: "PARTED"}.get(e, "FAIL")
            if v == "PARTED":                  # (M6b3c) trram says PARTED only at a gates_logic.txt rule: accepted, as
                last = "accepted, a known VDP gate (tools/gate/gates_logic.txt): " + last   # the gate list accepts it
            m = SHORT1.match(last)
            if v == "FAIL" and m and int(m.group(1)) == int(m.group(2)) == int(m.group(3)) - 1:
                v, last = "PASS", "accepted, one tick short at the record's end (the harness's edge): " + last
            rows.append(["Same logic, %s_n%d (m7) against %s_r%d (main's a1)" % (l, n, l, n), v,
                         "EXIT %d; %s" % (e, last[:190])])
    if m6main:
        rows.append(["C760h-C8FFh unused by main; map 5's fighters by record", "INFO", "dropped: main's a1 has map 6 "
                     "(M6_ON 1), as m7 has: the same-logic rows compare those bytes (mask_logic.txt, mask_m7.txt)"])
    else:
        rows.append(free_rows(groms, out, trace))
    for l in ("e", "x"):
        if not m6main:
            rows.append(fighters_row(groms, out, trace, l, os.path.join(work, "trram_%s5.txt" % l)))
        rows.append(robots_row(groms, out, trace, l, os.path.join(work, "trram_%s5.txt" % l)))
    for name in INFO:
        v, d = got.get(name, ("NOT RUN", ""))
        rows.append([name, "INFO", "%s (its positive control is the gate list's): %s" % (v, d[:120])])
    if st.get("made_rec") and st.get("a1ref"):
        rows.append(keep(st, out, trace))
    table(rows, "m7check: %s (%s), prep %s" % (st["tree"], st["head"], st["t"]))
    bad = [r[0] for r in rows if r[1] not in ("PASS", "INFO", "PARTED")]
    npart = sum(r[1] == "PARTED" for r in rows)
    print(("PASS m7check: %d checks%s" % (sum(r[1] == "PASS" for r in rows), ", %d same-logic course(s) parted at a "
           "known VDP gate (accepted)" % npart if npart else "")) if not bad else "FAIL m7check: %s" % "; ".join(bad))
    return 0 if not bad else 1


FREE = (416, (2, 3, 4, 5))  # (M6b3c) mask_m6.txt masks PAL_RAM - 416 to PAL_RAM - 1 (C760h-C8FFh) on maps 2-5


def free_rows(groms, out, trace):
    """main's records (e and x) on maps 2-5: C760h-C8FFh the same at every tick (main never writes it there)"""
    n, maps = FREE
    pal = labmain(os.path.join(groms, "game_base"))["PAL_RAM"]
    lo, hi = pal - n, pal - 1
    bad, n = [], 0
    for l in ("e", "x"):
        for m in maps:
            hdr = os.path.join(out, "%s_r%d_ram.txt" % (l, m))
            path = os.path.join(trace, "%s_r%d.ram" % (l, m))
            if not (os.path.isfile(hdr) and os.path.isfile(path)):
                bad.append("%s_r%d: no record" % (l, m))
                continue
            off, idx = 0, {}
            for line in open(hdr):
                if line.startswith("#") or not line.split():
                    continue
                _, b, k = line.split()[:3]
                for a in range(int(b), int(b) + int(k)):
                    idx[a] = off + a - int(b)
                off += int(k)
            d = open(path, "rb").read()
            ix = [idx.get(a) for a in range(lo, hi + 1)]
            if None in ix:
                bad.append("%s_r%d: not traced" % (l, m))
                continue
            first = bytes(d[i] for i in ix)
            moved = next((t for t in range(1, len(d) // off) if bytes(d[t * off + i] for i in ix) != first), None)
            n += 1
            if moved is not None:
                bad.append("%s_r%d changes it at tick %d" % (l, m, moved + 1))
    return ["C760h-C8FFh unused by main (maps 2-5)", "FAIL" if bad else "PASS",
            ("main's records: %s: mask_m6.txt's masks no longer hold" % "; ".join(bad)) if bad else
            "main's %d records on maps 2-5 keep it unchanged over every tick (mask_m6.txt masks it there)" % n]


def rammap(out, trace, tag):
    """a record's trace: ({address: its offset in a tick}, bytes a tick, the trace)"""
    off, idx = 0, {}
    for line in open(os.path.join(out, tag + "_ram.txt")):
        if line.startswith("#") or not line.split():
            continue
        _, b, k = line.split()[:3]
        for a in range(int(b), int(b) + int(k)):
            idx[a] = off + a - int(b)
        off += int(k)
    return idx, off, open(os.path.join(trace, tag + ".ram"), "rb").read()


def labmain(base):
    d = {}
    for line in open(base + ".labels"):
        m = re.match(r"(\w+):\s+equ \$([0-9a-f]+)", line)
        if m:
            d[m.group(1)] = int(m.group(2), 16)
    return d


def robots_row(groms, out, trace, l, tlog):
    """(M6S2d) map 5's dome robots by block, since mask_m6.txt masks main's copy (M6b2b moved them to RBM_AT under
    M6_ON 1): main's RB_BLK to RB_TK (msx/far23.asm: the blocks, en_on, the ticks) against the m6 build's, byte for
    byte by offset, at every tick trram compared (to its parting)"""
    name = "Map 5's dome robots by block, %s_n5 against %s_r5" % (l, l)
    try:
        la, lb = (labmain(os.path.join(groms, g) + ".far23") for g in ("game_base", "game_m7"))
        (ia, ra, da), (ib, rb, db) = rammap(out, trace, l + "_r5"), rammap(out, trace, l + "_n5")
    except (OSError, ValueError) as e:
        return [name, "FAIL", "no trace or labels: %s" % e]
    k = la["RB_TK"] - la["RB_BLK"] + 1
    if k != lb["RB_TK"] - lb["RB_BLK"] + 1 or k <= 0:
        return [name, "FAIL", "the blocks differ in size: %d against %d" % (k, lb["RB_TK"] - lb["RB_BLK"] + 1)]
    oa = [ia.get(la["RB_BLK"] + j) for j in range(k)]
    ob = [ib.get(lb["RB_BLK"] + j) for j in range(k)]
    if None in oa or None in ob:
        return [name, "FAIL", "the blocks are not all traced (main %d, m6 %d of %d bytes)" % (
            k - oa.count(None), k - ob.count(None), k)]
    m = re.search(r"at tick (\d+) they part", open(tlog, errors="replace").read()) if os.path.isfile(tlog) else None
    n = min(len(da) // ra, len(db) // rb, int(m.group(1)) - 1 if m else 1 << 30)
    on = la["RB_ON"] - la["RB_BLK"]
    live = bad = 0
    first = ""
    for t in range(n):
        a = bytes(da[t * ra + o] for o in oa)
        b = bytes(db[t * rb + o] for o in ob)
        live += any(a[on:on + 2])
        if a != b:
            bad += 1
            j = next(j for j in range(k) if a[j] != b[j])
            first = first or "; first at tick %d, byte RB_BLK+%d: main %02x, m6 %02x" % (t + 1, j, a[j], b[j])
    return [name, "PASS" if not bad and n > 0 else "FAIL",
            "ticks 1-%d%s: %d bytes a tick (RB_BLK to RB_TK), %d ticks with a robot on, %d ticks differ%s" % (
                n, " (trram's parting)" if m else "", k, live, bad, first)]


def fighters_row(groms, out, trace, l, tlog):
    """(M6b3c) map 5's fighters by record, since the same logic masks their FF block: main's FS_* of record k (FF_S +
    5 k) against the m6 build's slot FF_ST[k] - 1 (FF_S + 5 slot) at every tick it holds k live, over the ticks trram
    compared (to its parting); FF_MP/FF_SH (the frame in the map's words, the state the pages show: 2 bytes a record)
    counted apart (the picture's pace: the stream's ff_pic walks the records)"""
    name = "Map 5's fighters by record, %s_n5 against %s_r5" % (l, l)
    try:
        la, lb = labmain(os.path.join(groms, "game_base")), labmain(os.path.join(groms, "game_m7"))
        (ia, ra, da), (ib, rb, db) = rammap(out, trace, l + "_r5"), rammap(out, trace, l + "_n5")
    except (OSError, ValueError) as e:
        return [name, "FAIL", "no trace or labels: %s" % e]
    m = re.search(r"at tick (\d+) they part", open(tlog, errors="replace").read()) if os.path.isfile(tlog) else None
    n = min(len(da) // ra, len(db) // rb, int(m.group(1)) - 1 if m else 1 << 30)
    nsl = (lb["FF_OWN"] - lb["FF_S"]) // 5
    live_t = cmp_n = bad = mp = peak = 0
    first = ""
    for t in range(n):
        a0, b0 = t * ra, t * rb
        live = 0
        for k in range(la["FF_MAX"]):
            if da[a0 + ia[la["FF_MP"] + 2 * k]:a0 + ia[la["FF_MP"] + 2 * k] + 2] != \
                    db[b0 + ib[lb["FF_MP"] + 2 * k]:b0 + ib[lb["FF_MP"] + 2 * k] + 2]:
                mp += 1
            st = db[b0 + ib[lb["FF_ST"] + k]]
            if 1 <= st <= nsl:
                live += 1
                fa = bytes(da[a0 + ia[la["FF_S"] + 5 * k + j]] for j in range(5))
                fb = bytes(db[b0 + ib[lb["FF_S"] + 5 * (st - 1) + j]] for j in range(5))
                cmp_n += 1
                if fa != fb:
                    bad += 1
                    first = first or "; first at tick %d, record %d: main %s, m6 %s" % (t + 1, k, fa.hex(), fb.hex())
        live_t += live > 0
        peak = max(peak, live)
    ok = not bad and cmp_n > 0
    return [name, "PASS" if ok else "FAIL",
            "ticks 1-%d%s: %d with a live fighter (peak %d of %d slots), %d record-ticks of FS_* compared, %d differ%s; "
            "FF_MP/FF_SH (the picture's pace, masked) %d record-ticks apart" % (
                n, " (trram's parting)" if m else "", live_t, peak, nsl, cmp_n, bad, first, mp)]


def keep(st, out, trace):
    """this run's records (rec, rec4: every job ok, on REF's a1) into REF"""
    res = [os.path.join(out, n + "_res.txt") for n in ("rec", "rec4")]
    if not all(os.path.isfile(p) for p in res):
        return ["records kept in REF", "FAIL", "rec or rec4 has no result file"]
    lines = [l for p in res for l in open(p) if l.strip() and not l.startswith(("END", "#"))]
    if not lines or any(" ok " not in l or ("rom=" + st["a1ref"]) not in l for l in lines):
        return ["records kept in REF", "FAIL", "a record job not ok, or not on main's a1"]
    return ["records kept in REF", "PASS", store(st["ref"], out, trace, st["a1ref"])]


def store(ref, out, trace, a1sha):
    rd, td = os.path.join(ref, "rec"), os.path.join(ref, "trace")
    for d in (rd, td):
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
    n = 0
    for p in glob.glob(os.path.join(out, "*_r[0-9]_*.txt")) + \
            [os.path.join(out, "%s_%s.txt" % (q, k)) for q in ("rec", "rec4") for k in ("jobs", "res", "prog")]:
        if os.path.isfile(p) and not re.search(r" \d+\.", os.path.basename(p)):
            shutil.copy2(p, rd)
            n += 1
    for p in glob.glob(os.path.join(trace, "*_r[0-9].ram")):
        with open(p, "rb") as f, gzip.open(os.path.join(td, os.path.basename(p) + ".gz"), "wb", 6) as g:
            shutil.copyfileobj(f, g)
    with open(os.path.join(rd, "SHA.txt"), "w") as f:
        f.write("%s the ROM the records were made on (main's a1, game_base)\n" % a1sha)
    return "%d files and %d traces in %s, on %s" % (n, len(glob.glob(os.path.join(td, "*.gz"))), ref, a1sha[:12])


def setref(a):
    ref = refdir(a)
    d = os.path.join(ref, "roms")
    src = [os.path.join(a.romdir, n, "game_%s.rom" % n) for n in ("prod", "a1", "a1c")]
    miss = [p for p in src if not os.path.isfile(p)]
    if miss:                               # checked before anything is deleted: FIX28's and FIX29's first calls gave
        sys.exit("m7check ref: ROMDIR must hold prod/game_prod.rom, a1/game_a1.rom and a1c/game_a1c.rom; missing: "
                 + ", ".join(miss))        # a flat folder, and REF's roms were emptied
    a1 = sha(src[1])
    if a.rec:                              # (the records' check too, before the ROMs are replaced)
        out, trace = a.rec
        hdr = open(os.path.join(out, "rec_jobs.txt")).readline()
        if a1 not in hdr:
            sys.exit("m7check ref: the records are not on this a1 (%s): %s" % (a1[:12], hdr.strip()))
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(os.path.join(d, "base"))
    sums = []
    for n, p in zip(("prod", "a1", "a1c"), src):
        shutil.copy2(p, d)
        sums.append("%s  game_%s.rom" % (sha(p), n))
    nb = copy_rom(os.path.join(a.romdir, "a1"), "a1", os.path.join(d, "base"), "base")
    open(os.path.join(d, "SHA256SUMS.txt"), "w").write("\n".join(sums) + "\n")
    print("REF %s: %s; base: %d files" % (ref, "; ".join(s[:12] + s[64:] for s in sums), nb))
    if a.rec:
        print("records: " + store(ref, out, trace, a1))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ref", help="main's references and records (default MAIN/build/m7ref)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prep")
    p.add_argument("tree")
    p.add_argument("bt")
    p.add_argument("work")
    p.add_argument("--python")
    p.add_argument("--cap-rom", type=int, default=1500)
    p.add_argument("--cap-test", type=int, default=2400)
    p.add_argument("--cap-lab", type=int, default=900)
    p = sub.add_parser("wait")
    p.add_argument("work")
    p.add_argument("--cap", type=int, default=7500, help="gqwait's own deadlines end it first (3600 s a list)")
    p = sub.add_parser("verdict")
    p.add_argument("work")
    p.add_argument("--cap", type=int, default=1200)
    p = sub.add_parser("ref")
    p.add_argument("romdir")
    p.add_argument("--rec", nargs=2, metavar=("GATE", "TRACE"))
    a = ap.parse_args()
    return {"prep": prep, "wait": wait, "verdict": verdict, "ref": setref}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
