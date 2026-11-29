#!/usr/bin/env python3
"""One openMSX lane shared by several agents: a lock with deadlines (2026-11-22).

MSX-AI's msx_local_* tools drive a single openMSX session per MCP server, and every agent of a Claude
session shares that server. When several agents work in parallel, only the holder of this lock may call
msx_local_* (boot, cmd, screenshot, shutdown, ...). The others write code, convert and analyse until
they get it.

  emulock.py acquire WHO [--wait S]   take the lock; wait at most S seconds (default 3600) for it.
                                       Run it in the background (Bash run_in_background) and go on
                                       with other work: it exits 0 ACQUIRED, or 3 BUSY at the deadline.
  emulock.py beat WHO                  the holder's heartbeat (exit 2 if WHO does not hold it).
  emulock.py release WHO               give it back. Refused (exit 4) while a headless openMSX
                                       (-control) still runs: call msx_local_shutdown first.
  emulock.py status                    who holds it, since when, the last beat, openMSX processes.

Two lanes (2026-11-23): lane a is the MCP server msx-ai (tools mcp__msx-ai__msx_local_*), lane b the server
msx-ai-b (tools mcp__msx-ai-b__msx_local_*, its own MSX_AI_STATE_DIR ~/.msx-ai-b). --lane a|b picks one (default
a, or $EMULOCK_LANE); `acquire WHO --lane any` takes the first lane that is free and prints which: then call only
that lane's tools. A lane's headless openMSX is told from the other's by its parent MCP server's environment.

A lock is stale, and the next acquire takes it over, when its holder has not beaten for STALE_S (45
minutes) and its lane runs no headless openMSX, or when it has not beaten for DEAD_S (3 hours) whatever runs.
Gate lists waited for by tools/gate/gqwait.py keep their openMSX running, so a holder waiting on a gate
is never stale. Hold the lock for one batch of runs (a lab batch, a gate), then shut openMSX down and
release it, so that the other agents get their turn.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

TMP = tempfile.gettempdir()             # the system's temporary folder (TMPDIR)
LOCKS = {"a": os.environ.get("EMULOCK_DIR", os.path.join(TMP, "robocop_emulock")),
         "b": os.environ.get("EMULOCK_DIR_B", os.path.join(TMP, "robocop_emulock_b"))}
LOCK = LOCKS["a"]
LANE_B_MARK = "msx-ai-b"                 # in lane b's server's MSX_AI_STATE_DIR
STALE_S = 45 * 60
DEAD_S = 3 * 3600
POLL_S = 10


def lane_of(ppid):
    """The lane of a headless openMSX, from its parent MCP server's environment (ps -E)."""
    try:
        env = subprocess.run(["ps", "-E", "-ww", "-o", "command=", "-p", str(ppid)], capture_output=True,
                             text=True, timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return "a"
    return "b" if ("MSX_AI_STATE_DIR=" in env and LANE_B_MARK in env) else "a"


def headless_openmsx(lane=None):
    """The pids of the openMSX processes run under control (-control); with lane, only that lane's."""
    try:
        out = subprocess.run(["ps", "-axo", "pid=,ppid=,stat=,command="], capture_output=True, text=True,
                             timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    pids = []
    for line in out.splitlines():
        parts = line.split(None, 3)
        if len(parts) == 4 and os.path.basename(parts[3].split()[0]).lower() == "openmsx" \
                and "-control" in parts[3] and not parts[2].startswith("Z"):   # the program itself, not a shell
            #                                                                    line that names it
            if lane is None or lane_of(int(parts[1])) == lane:
                pids.append(int(parts[0]))
    return pids


def owner():
    try:
        with open(os.path.join(LOCK, "owner.json")) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def write_owner(who, acquired=None):
    now = time.time()
    data = {"who": who, "acquired": acquired or now, "beat": now}
    tmp = os.path.join(LOCK, "owner.json.tmp")
    with open(tmp, "w") as f:
        json.dump(data, f)
    os.replace(tmp, os.path.join(LOCK, "owner.json"))


def stale(o):
    if o is None:
        return True                      # a lock dir without its owner file: a crash between the two
    quiet = time.time() - o.get("beat", 0)
    return quiet > DEAD_S or (quiet > STALE_S and not headless_openmsx(CUR_LANE))


def stamp(t):
    return time.strftime("%H:%M:%S", time.localtime(t))


def use_lane(lane):
    global LOCK, CUR_LANE
    LOCK, CUR_LANE = LOCKS[lane], lane


CUR_LANE = "a"


def try_once(who):
    """One attempt at the current lane: True when held."""
    try:
        os.mkdir(LOCK)
        write_owner(who)
        return True
    except FileExistsError:
        o = owner()
        if o and o.get("who") == who:
            write_owner(who, o.get("acquired"))
            return True
        if stale(o) and (o is not None or time.time() - os.path.getmtime(LOCK) > 60):
            print(f"stale lock of {o and o.get('who')} on lane {CUR_LANE} taken over", file=sys.stderr)
            shutil.rmtree(LOCK, ignore_errors=True)
            return try_once(who)
    return False


def acquire_any(who, wait):
    end = time.time() + wait
    while True:
        for lane in ("a", "b"):
            use_lane(lane)
            if try_once(who):
                print(f"ACQUIRED lane {lane} by {who} at {stamp(time.time())}: use "
                      f"{'mcp__msx-ai__' if lane == 'a' else 'mcp__msx-ai-b__'}msx_local_* only")
                return 0
        if time.time() >= end:
            print("BUSY: both lanes held")
            return 3
        time.sleep(POLL_S)


def acquire(who, wait):
    end = time.time() + wait
    while True:
        try:
            os.mkdir(LOCK)
            write_owner(who)
            print(f"ACQUIRED by {who} at {stamp(time.time())}")
            return 0
        except FileExistsError:
            o = owner()
            if o and o.get("who") == who:
                write_owner(who, o.get("acquired"))
                print(f"ACQUIRED (already held by {who})")
                return 0
            if stale(o) and (o is not None or time.time() - os.path.getmtime(LOCK) > 60):
                print(f"stale lock of {o and o.get('who')} taken over", file=sys.stderr)
                shutil.rmtree(LOCK, ignore_errors=True)
                continue
        if time.time() >= end:
            o = owner() or {}
            print(f"BUSY: held by {o.get('who')} since {stamp(o.get('acquired', 0))}, "
                  f"last beat {stamp(o.get('beat', 0))}")
            return 3
        time.sleep(POLL_S)


def status_one():
    o = owner()
    if o is None:
        print("FREE" if not os.path.isdir(LOCK) else "LOCK DIR WITHOUT OWNER", end="; ")
    else:
        print(f"HELD by {o['who']} since {stamp(o['acquired'])}, last beat {stamp(o['beat'])}"
              f"{' (stale)' if stale(o) else ''}", end="; ")
    print(f"headless openMSX: {headless_openmsx(CUR_LANE) or 'none'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("acquire", "beat", "release", "status"))
    ap.add_argument("who", nargs="?")
    ap.add_argument("--wait", type=int, default=3600)
    ap.add_argument("--lane", choices=("a", "b", "any"), default=os.environ.get("EMULOCK_LANE", "a"))
    a = ap.parse_args()
    if a.cmd != "status" and not a.who:
        ap.error("WHO is needed")
    if a.cmd == "acquire" and a.lane == "any":
        return acquire_any(a.who, max(0, a.wait))
    if a.cmd == "status" and a.lane == "any":
        for lane in ("a", "b"):
            use_lane(lane)
            print(f"lane {lane}:", end=" ")
            status_one()
        return 0
    use_lane("a" if a.lane == "any" else a.lane)
    if a.cmd == "acquire":
        return acquire(a.who, max(0, a.wait))
    o = owner()
    if a.cmd == "status":
        if o is None:
            print("FREE" if not os.path.isdir(LOCK) else "LOCK DIR WITHOUT OWNER")
        else:
            print(f"HELD by {o['who']} since {stamp(o['acquired'])}, last beat {stamp(o['beat'])}"
                  f"{' (stale)' if stale(o) else ''}")
        print(f"headless openMSX on lane {CUR_LANE}: {headless_openmsx(CUR_LANE) or 'none'}")
        return 0
    if o is None or o.get("who") != a.who:
        print(f"NOT HELD by {a.who} (holder: {o and o.get('who')})")
        return 2
    if a.cmd == "beat":
        write_owner(a.who, o.get("acquired"))
        print("BEAT")
        return 0
    pids = headless_openmsx(CUR_LANE)
    if pids:
        print(f"REFUSED: lane {CUR_LANE}'s headless openMSX still runs ({pids}); call msx_local_shutdown first")
        return 4
    shutil.rmtree(LOCK, ignore_errors=True)
    print(f"RELEASED by {a.who}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
