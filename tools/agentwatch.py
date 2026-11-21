#!/usr/bin/env python3
"""agentwatch.py --watch PATH [--watch PATH...]: a watchdog for a long step. It exits when the step stalls.

Every wait has a deadline (2026-11-21, after an agent sat idle for a day waiting for a gate queue that had
never started). The main thread starts this in the background next to each agent it launches, watching
the agent's transcript and the folders where the agent's work lands (its clone, its gate's OUT), and is
woken when it exits:
  STALL (exit 3)  nothing under the watched paths changed for --stall s (default 1800): the agent is
                  waiting on something that will not come, or is stuck;
  EMU (exit 5)    a headless openMSX (its command line has "-control") has run over --emu-max s (default
                  14400): a session left behind or hung;
  MAX (exit 6)    --max s have passed (default 0: off): the step's time budget, a check-in.
It only watches and reports: it never stops or changes anything. The main thread then looks at the agent
and acts (stops it and its openMSX, or tells it what is wrong). Stop this watchdog when the agent ends.
"""
import argparse
import os
import subprocess
import sys
import time

SKIP = {".git", "__pycache__"}


def newest(paths):
    """(mtime, path) of the newest file or folder under the paths."""
    best = (0.0, "")
    stack = list(paths)
    while stack:
        p = stack.pop()
        try:
            st = os.stat(p)
        except OSError:
            continue
        if st.st_mtime > best[0]:
            best = (st.st_mtime, p)
        if os.path.isdir(p) and not os.path.islink(p):
            try:
                with os.scandir(p) as it:
                    for e in it:
                        if e.name in SKIP:
                            continue
                        if e.is_dir(follow_symlinks=False):
                            stack.append(e.path)
                        else:
                            try:
                                m = e.stat(follow_symlinks=False).st_mtime
                            except OSError:
                                continue
                            if m > best[0]:
                                best = (m, e.path)
            except OSError:
                continue
    return best


def etime_s(text):
    """ps's etime ([[dd-]hh:]mm:ss) in seconds."""
    days, _, rest = text.strip().rpartition("-")
    parts = [int(x) for x in rest.split(":")]
    while len(parts) < 3:
        parts.insert(0, 0)
    return (int(days) if days else 0) * 86400 + parts[0] * 3600 + parts[1] * 60 + parts[2]


def headless_openmsx():
    """[(pid, seconds running, command)] of the openMSX processes run under control (-control)."""
    try:
        out = subprocess.run(["ps", "-axo", "pid=,etime=,command="], capture_output=True, text=True,
                             timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    found = []
    for line in out.splitlines():
        parts = line.split(None, 2)
        if len(parts) == 3 and "openmsx" in parts[2].lower() and "-control" in parts[2]:
            try:
                found.append((int(parts[0]), etime_s(parts[1]), parts[2]))
            except ValueError:
                continue
    return found


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--watch", action="append", required=True, help="a file or folder (again for more)")
    ap.add_argument("--stall", type=float, default=1800)
    ap.add_argument("--emu-max", type=float, default=14400)
    ap.add_argument("--max", type=float, default=0)
    ap.add_argument("--poll", type=float, default=60)
    ap.add_argument("--label", default="", help="a name for the messages (the step)")
    a = ap.parse_args(argv)
    tag = ("[%s] " % a.label) if a.label else ""
    t0 = time.time()
    while True:
        now = time.time()
        m, p = newest(a.watch)
        if m and now - m > a.stall:
            print("%sSTALL: nothing changed for %d min; the newest: %s at %s" % (
                tag, (now - m) / 60, p, time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(m))), flush=True)
            return 3
        if not m and now - t0 > a.stall:
            print("%sSTALL: none of the watched paths exists after %d min" % (tag, (now - t0) / 60), flush=True)
            return 3
        old = [x for x in headless_openmsx() if x[1] > a.emu_max]
        if old:
            for pid, secs, cmd in old:
                print("%sEMU: openMSX %d has run %d min: %s" % (tag, pid, secs / 60, cmd[:100]), flush=True)
            return 5
        if a.max and now - t0 > a.max:
            print("%sMAX: %d min watched; the newest change %d min ago (%s)" % (
                tag, (now - t0) / 60, (now - m) / 60 if m else -1, p), flush=True)
            return 6
        time.sleep(a.poll)


if __name__ == "__main__":
    sys.exit(main())
