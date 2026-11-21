#!/usr/bin/env python3
"""gqwait.py OUT NAME [NAME...]: wait for the gate's queues (queue.tcl's gq_go / gq_seq), with deadlines.

Every wait has a deadline. On 2026-11-20 an agent waited a day with a bare `until [ -f OUT/NAME_res.txt ]`
for two lists whose gq_go had never started them; this tool replaces that loop.

A queue writes OUT/NAME_pid.txt (openMSX's process), OUT/NAME_prog.txt (a line as each job ends) and, when
all is done, OUT/NAME_res.txt ending "END NAME: <n> jobs, the queue finished". The NAMEs are waited for in
turn (gq_seq runs them one after the other), each within these deadlines:
  --start S   its queue has started (NAME_prog.txt) within S s (default 90): from this wait's start for the
              first NAME, from the end of the one before for the others. A gq_go that failed leaves no file.
  --stall S   a new progress line at least every S s (default 660). queue.tcl ends a job that runs longer
              than GQ_TIMEOUT (600 s) with an ERROR line, so a queue silent for longer is dead: its timers
              stopped, or openMSX hung.
  --max S     the whole list within S s (default 3600; the standard lists take 1-11 minutes).
  --errors N  N job ERRORs in a row end the wait (default 3): the machine or the harness is broken.
It ends at once when openMSX's process is gone with no result file, when a list ends "ABORTED", and when
the files are an earlier run's (NAME_pid.txt older than --fresh S, default 1800: gq_go never ran).
It prints the job lines that are not ok as they come (--verbose: every line) and a line as each list ends.

On a deadline it stops that openMSX: SIGTERM, then SIGKILL after 5 s; only the process the queue itself
named in NAME_pid.txt, and only while its command line names openMSX (never another process, never the
user's own openMSX). It writes OUT/NAME_stall.txt (why, what it stopped, the jobs ended and left) and
exits 4. Exit 0: every list finished (each one's end line); 2: bad arguments.

Run it in the background (the Bash tool's run_in_background) right after gq_go/gq_seq has returned, and act
on its exit: it always exits. After an exit 4: msx_local_boot a fresh openMSX and run the whole list again,
once; a second stall ends the step's gate there, reported as STALL with the stall file.
"""
import argparse
import os
import re
import signal
import subprocess
import sys
import time

POLL = 2.0          # s between looks
RES_GRACE = 30.0    # s a result file may stay without its end line (being written) before it counts as bad


def tag_of(job_line):
    """A job's tag: its 4th word ({kind rom machine tag ...}, queue.tcl's job forms)."""
    words = job_line.split()
    return words[3] if len(words) > 3 else None


def read_lines(path):
    try:
        with open(path, errors="replace") as f:
            return f.read().splitlines()
    except FileNotFoundError:
        return None


def proc_command(pid):
    """The process's command line, or None when there is no such process. A zombie counts as gone: a
    stopped openMSX stays one until its parent (the MSX-AI server) reaps it."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return None
    except PermissionError:
        pass                                    # someone else's process: alive, never ours to stop
    try:
        out = subprocess.run(["ps", "-o", "stat=,command=", "-p", str(pid)], capture_output=True, text=True,
                             timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""
    stat, _, cmd = out.partition(" ")
    if not out or stat.startswith("Z"):
        return None
    return cmd.strip()


def is_openmsx(cmd):
    return bool(cmd) and "openmsx" in cmd.lower()


def stop_openmsx(pid):
    """Stops the queue's own openMSX; returns what it did (a line for the stall file)."""
    if pid is None:
        return "no NAME_pid.txt: nothing stopped"
    cmd = proc_command(pid)
    if cmd is None:
        return "openMSX %d was already gone" % pid
    if not is_openmsx(cmd):
        return "pid %d is not openMSX now (%s): left alone" % (pid, cmd[:60])
    try:
        os.kill(pid, signal.SIGTERM)
    except OSError as e:
        return "SIGTERM to openMSX %d failed: %s" % (pid, e)
    for _ in range(25):
        time.sleep(0.2)
        if proc_command(pid) is None:
            return "stopped openMSX %d (SIGTERM)" % pid
    try:
        os.kill(pid, signal.SIGKILL)
    except OSError as e:
        return "SIGKILL to openMSX %d failed: %s" % (pid, e)
    time.sleep(0.5)
    return "stopped openMSX %d (SIGKILL)" % pid if proc_command(pid) is None else \
        "openMSX %d still there after SIGKILL" % pid


class Stall(Exception):
    def __init__(self, why, stop=True):
        super().__init__(why)
        self.why, self.stop = why, stop


def wait_one(out, name, a, t_from, log, wall0):
    """Waits for one queue. Returns the time its result file was complete; raises Stall."""
    prog, res = os.path.join(out, name + "_prog.txt"), os.path.join(out, name + "_res.txt")
    pidf = os.path.join(out, name + "_pid.txt")
    end_ok = re.compile(r"^END %s: (\d+) jobs, the queue finished" % re.escape(name))
    err_line = re.compile(r"^\d+s \S+ ERROR ")
    seen, last_new, row_errors, res_seen = 0, None, 0, None
    while True:
        now = time.monotonic()
        lines = read_lines(res)
        if lines is not None:
            last = lines[-1] if lines else ""
            made = os.path.getmtime(pidf) if os.path.exists(pidf) else os.path.getmtime(res)
            if made < wall0 - a.fresh:
                raise Stall("an earlier run's files (%s_pid.txt %d min old): gq_go never ran for this wait"
                            % (name, (wall0 - made) / 60), stop=False)
            if end_ok.match(last):
                return now, lines
            if last.startswith("END %s: ABORTED" % name):
                raise Stall("the queue aborted: %s" % last, stop=False)
            res_seen = res_seen or now
            if now - res_seen > RES_GRACE:
                raise Stall("%s_res.txt has no end line after %d s" % (name, RES_GRACE))
        p = read_lines(prog)
        if p is None:
            if now - t_from > a.start:
                raise Stall("the queue never started: no %s_prog.txt after %d s (did gq_go/gq_seq fail? "
                            "its reply says why)" % (name, a.start), stop=False)
        else:
            if last_new is None:
                last_new = now
            if len(p) > seen:
                for l in p[seen:]:
                    row_errors = row_errors + 1 if err_line.match(l) else (row_errors if l.startswith("start ") else 0)
                    log(l)
                seen, last_new = len(p), now
                if row_errors >= a.errors:
                    raise Stall("%d job ERRORs in a row (last: %s)" % (row_errors, p[-1][:120]))
            elif now - last_new > a.stall:
                raise Stall("no progress line for %d s (last: %s)" % (a.stall, p[-1][:120] if p else "none"))
            pid = read_pid(pidf)
            if pid is not None and not is_openmsx(proc_command(pid)) and read_lines(res) is None:
                raise Stall("openMSX %d is gone and the queue left no result file" % pid, stop=False)
        if now - t_from > a.max:
            raise Stall("the list ran over %d s" % a.max)
        time.sleep(POLL)


def read_pid(path):
    l = read_lines(path)
    try:
        return int(l[0].split()[0]) if l else None
    except (ValueError, IndexError):
        return None


def stall_report(out, name, why, did, t_spent, names_left):
    prog = read_lines(os.path.join(out, name + "_prog.txt")) or []
    jobs = [l for l in (read_lines(os.path.join(out, name + "_jobs.txt")) or []) if l and not l.startswith("#")]
    ended = [m.group(1) for m in (re.match(r"^\d+s (\S+) ", l) for l in prog) if m]
    tags = [t for t in (tag_of(j) for j in jobs) if t]
    left = [t for t in tags if t not in ended]
    text = ["STALL %s: %s" % (name, why),
            "after %d s; %s" % (t_spent, did),
            "ended %d/%d: %s" % (len(ended), len(tags), " ".join(ended) or "none"),
            "left: %s" % (" ".join(left) or "none"),
            "lists not run: %s" % (" ".join(names_left) or "none")]
    with open(os.path.join(out, name + "_stall.txt"), "w") as f:
        f.write("\n".join(text) + "\n")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("out", help="the run's folder (gt_init's OUT)")
    ap.add_argument("names", nargs="+", help="the queues, in the order they run")
    ap.add_argument("--start", type=float, default=90)
    ap.add_argument("--stall", type=float, default=660)
    ap.add_argument("--max", type=float, default=3600)
    ap.add_argument("--errors", type=int, default=3)
    ap.add_argument("--fresh", type=float, default=1800)
    ap.add_argument("--verbose", action="store_true", help="every job line, not only those not ok")
    a = ap.parse_args(argv)
    if not os.path.isdir(a.out):
        print("gqwait: no folder %s" % a.out, file=sys.stderr)
        return 2
    def log(l):
        if a.verbose or " ERROR " in l or l.startswith("abort"):
            print("  " + l[:150], flush=True)
    t0, wall0 = time.monotonic(), time.time()
    t_from = t0
    for i, name in enumerate(a.names):
        try:
            t_from, lines = wait_one(a.out, name, a, t_from, log, wall0)
        except Stall as s:
            pid = read_pid(os.path.join(a.out, name + "_pid.txt"))
            did = stop_openmsx(pid) if s.stop else "nothing stopped"
            text = stall_report(a.out, name, s.why, did, time.monotonic() - t0, a.names[i + 1:])
            for l in text:
                print(l, flush=True)
            print("-> %s" % os.path.join(a.out, name + "_stall.txt"), flush=True)
            return 4
        errors = [l for l in lines if " ERROR " in l]
        print("END %s: %d result lines, %d ERROR (%.0f s so far)" % (name, len(lines) - 1, len(errors),
                                                                 time.monotonic() - t0), flush=True)
        for l in errors[:5]:
            print("  " + l[:150], flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
