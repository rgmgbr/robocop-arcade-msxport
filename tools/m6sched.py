#!/usr/bin/env python3
"""M6S1: map 6's VDP jobs under one schedule, modelled before any building (report: build/archive/m2/f11/m6s1.md).

Replays the demand logged on map 6's climb (seed 7, the whole climb to 7F) under scheduling policies and prints, per
policy and machine (the Expert's V9938, the HB-F1XDJ's V9958, the turbo R's R800 with a V9958), the inexact objects per
tick, the expected checkframe, the worst lateness and the pace.

The inputs (MAIN/build unless given):
- m6b2/lab/e_vdp.txt.gz: M6b2's probe on the Expert (m6c 69ab4a8a, robots-free): every command's issue and end and its
  issuer (tools/m6b2/m6b2_vdp.tcl). Sorted into jobs as tools/m6b2/vdptick.py does: the page build (vw_go, or an HMMM
  240 wide between pages 0 and 1), the rows (FAR2), the cages (FAR21, FAR5 not at step 77), step 77, the cells (FAR28),
  PV (FAR4), the rest;
- m6b2/lab/e_log.txt.gz: the same run's lab log (m6lab6.tcl): a line a tick with the camera, the lifts, ed_job, the
  cages' blocks and the ring's rows dr0-dr1;
- the spawn list of stage 6 (tools/spawnlist.py's text: the dossier's spawn6.txt) for the dome robots' places.
The arcade's robots are modelled on that camera route: a record is taken when its trigger is in the camera's view
(docs/ARCADE_ANALYSIS.md "Spawns": x in [camera, camera + 256], y in [camera - 48, camera + 256], the camera's world x
cam_x + 256), one after another in list order; a robot is removed 128 px off the camera's range (obj_margins); no robot
is killed (the worst case). Its states follow the run lengths logged on M6b2c's r2 (walk 51.5 ticks, open 23, flame 8,
close 23; the first walk 96 px = 48 ticks): a new picture every walking tick, every 3rd tick while it opens or closes,
4 in a flame.

The constants (each with its source) are in CONST. V = measured, I = inferred; the report keeps the marks.
usage: m6sched.py [--main DIR] [--spawn FILE] [--out FILE] [--grid]
"""
import argparse, bisect, collections, gzip, os, re, statistics as S, sys
from pathlib import Path

MAIN = Path(os.environ.get("RCA_MAIN", "/Users/rodrigogarcia/Library/Mobile Documents/com~apple~CloudDocs/Projects/"
                                        "VSCode Projects/msxports/robocop-arcade"))

CONST = dict(
    # RD1's lab (V9938, V): a robot's update, both copies / one copy (the page built's copy only on the V9938 while
    # a build runs); a still pose change; the flame's update (32 x 48, body over it)
    upd_both=17.9, upd_one=14.2, pose_both=17.2, pose_one=13.5, flame_both=34.8, flame_one=31.1,
    # the Z80 a drawn update costs on top of the robots-free tick: aligned ticks of M6b2b and M6b2c's r2 (same
    # controller, a list in one run and not in the other): Expert median 15.7 ms (n 20), HB-F1XDJ 2.5 ms (n 226) (V);
    # 'ov' is the HB-F1XDJ's figure on every machine: lists fed between the bands instead of drained (I)
    upd_z80=dict(E=16.0, H=2.5, T=1.2), upd_z80_ov=dict(E=2.5, H=2.5, T=1.2),
    # a live robot's Z80 a tick and the robots' code's own cost with none live (I: from the paces, below)
    # (I: M6b2b's +23.6 ms a tick on the Expert = 3 + 0.82 live x 16 + 0.46 updates x 16; r2's ridden ticks, lists
    # held back, +13 ms with a live robot: 10-16 ms; the HB-F1XDJ's from an estimated robots-free pace: 18)
    live_z80=dict(E=14.0, H=14.0, T=6.6), base_z80=dict(E=3.0, H=3.0, T=1.4),
    # the paces measured with one live robot (M6b2b: 103.7 and 92.7 ms a tick, V): each policy's modelled change
    # from A is added to them (the 'anchored' pace)
    tick_b2b=dict(E=103.7, H=92.7),
    # the robots-free tick on each machine against the Expert's (M6b5's head, one tree, one controller: 65.8 / 71.9
    # and 34.0 / 71.9 ms a tick, V)
    tick_k=dict(E=1.0, H=0.915, T=0.473),
    # a walking robot's list still holding ed_job at the next tick's start: 2 ticks of 3 (M6b2c's e_rb.txt, V)
    # (--calib against the tick logs' cage lags over 16 lines: M6b2b E 58 and H 27, V; fitted E 0.95, H 0.8, I)
    p_carry=dict(E=0.95, H=0.8, T=0.8),
    # rows due under a list stay undrawn at the next tick while the lists go on being served first (I: fitted to M6b2b
    # and M6b2c r1's cage misses, --calib)
    q_rows=dict(E=0.7, H=0.95, T=0.95),
    # the measured paces with one live robot (M6b2b, V): the per-live-robot Z80 is fitted to them (--fit, I)
    pace_b2b=dict(E=9.64, H=10.79),
    # the cage jobs of a climb (M6a6: 138 on both machines, V): their VDP is the cages' and step 77's over 138
    cage_jobs=138,
    # the cage's place may lag the lift's by 16 lines (checkframe CAGE NOT AT ITS PLACE, V); lifts move 2 lines a tick
    # (V: 384 of 384 moves in the robots-free log)
    cage_tol=16,
    # the share of the tick the VDP can be kept busy at most (feed gaps; I)
    vdp_util=0.9,
)


def opn(p):
    return gzip.open(p, "rt") if str(p).endswith(".gz") else open(p)


def read_log(p):
    T = []
    for ln in opn(p):
        a = ln.split("|")
        if len(a) < 3:
            continue
        h, c, d = a[0].split(), a[1].split(), a[2].split()
        try:
            T.append(dict(n=int(h[0]), t=float(h[1]), cx=int(h[3]), cy=int(h[4]), rx=int(h[5]), ry=int(h[6]),
                          f=int(h[7]), ly=[int(h[9 + 2 * k]) for k in range(6)], ej=int(c[0]),
                          dr0=int(d[0]), dr1=int(d[1])))
        except (ValueError, IndexError):
            pass
    return T


def read_vdp(p, labels):
    """M6b2's command log in jobs a tick (vdptick.py's rules; FAR banks by their FARn_BANK numbers)."""
    main = {}
    for ln in open(labels):
        m = re.match(r"(\w+):\s+equ \$([0-9a-f]+)", ln)
        if m:
            main[m.group(1)] = int(m.group(2), 16)
    banks = {v: k[:-5].lower() for k, v in main.items() if re.match(r"FAR\d*_BANK$", k)}
    fixed = sorted((a, n) for n, a in main.items() if 0x100 <= a < 0x8000 and not n.isupper())
    fa, fn = [a for a, _ in fixed], [n for _, n in fixed]

    def name(a, ba):
        if 0xA000 <= a < 0xC000:
            return f"{banks.get(ba, 'bank%d' % ba)}:"
        if a < 0x8000:
            i = bisect.bisect_right(fa, a) - 1
            return fn[i] if i >= 0 else "?"
        return "b8"
    ticks, cmds, cur, last = [], [], None, None
    for ln in opn(p):
        q = ln.split()
        if not q or q[0] == "#":
            continue
        if q[0] == "T":
            ticks.append(float(q[1]))
            continue
        if q[0] == "I":
            ba = int(q[2]) if q[2] != "-" else -1
            st = [int(x, 16) for x in q[6:12]]
            c = [int(x, 16) for x in q[13:28]]
            n0 = name(st[0], ba)
            if n0.startswith("vdp_cmd"):
                own = name(st[1], ba)
            elif n0.startswith("vb_") or n0.startswith("vdp_busy") or n0.startswith("isr") or n0 in ("cmd_kick", "ck_redo"):
                own = last or "?"
            else:
                own = n0
            if not (n0.startswith("vb_") or n0.startswith("vdp_busy") or n0.startswith("isr")):
                last = own
            cur = [float(q[1]), None, own, int(q[4]), c]
            cmds.append(cur)
        elif q[0] == "E" and cur is not None and cur[1] is None:
            cur[1] = float(q[1])
    per = [collections.defaultdict(float) for _ in ticks]
    for t0, t1, own, ed, c in cmds:
        if t1 is None:
            continue
        i = bisect.bisect_right(ticks, t0) - 1
        if i < 0 or i >= len(ticks):
            continue
        w = c[8] | c[9] << 8
        if (w == 240 and c[14] >> 4 == 0xD and (c[2] | (c[3] & 3) << 8) < 512 and (c[6] | (c[7] & 3) << 8) < 512) \
                or own == "vw_go":
            k = "page"
        elif own.startswith("far2:") or own == "fo_t":
            k = "rows"
        elif own.startswith("far21:") or own.startswith("far5:"):
            k = "s77" if ed == 77 else "cages"
        elif own.startswith("far28:"):
            k = "cells"
        elif own.startswith("far4:"):
            k = "pv"
        else:
            k = "other"
        per[i][k] += (t1 - t0) * 1000
    return ticks, per


def read_spawn(p):
    recs = []
    for ln in open(p):
        m = re.match(r"0x[0-9a-f]+ type ([0-9a-f]+) .*trigger (\d+),(\d+) spawn (\d+),(\d+)", ln)
        if m:
            recs.append((int(m.group(1), 16), int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5))))
    return recs


def arcade_robots(T, recs, cap=99, kill=None):
    """The robots a tick on the climb's camera route: (alive list per tick, waiting per tick), each alive robot a dict
    with its place, its spawn tick and its state cycle's start."""
    ptr, alive, wait, out, outw = 0, [], [], [], []
    for i, x in enumerate(T):
        cx, cy = x["cx"] + 256, x["cy"]
        while ptr < len(recs):
            ty, tx, tyy, sx, sy = recs[ptr]
            if cx <= tx <= cx + 256 and cy - 48 <= tyy <= cy + 256:
                if ty == 0x1C:
                    wait.append(dict(x=sx, y=sy, rec=ptr, trig=i))
                    if len(wait) > 6 and cap < 99:
                        wait.pop(0)          # (M6b2b's RB_PQ: 6, the oldest dropped)
                ptr += 1
            else:
                break
        alive = [r for r in alive if not (r["x"] < cx - 128 or r["x"] > cx + 384 or r["y"] < cy - 128 or r["y"] > cy + 384)
                 and not (kill is not None and i - r["born"] >= kill)]
        while wait and len(alive) < cap:
            r = wait.pop(0)
            r = dict(r, born=i)
            alive.append(r)
        wait = [r for r in wait if not (r["y"] > cy + 384)]
        out.append(list(alive))
        outw.append(len(wait))
    return out, outw


def robot_state(age):
    """(state, new picture?, flame?) at age ticks from its spawn: walk 48, then cycles of (open 23, flame 8, close 23)
    x 2 and walk 52 (r2's logged run lengths, V; the first walk 96 px, V ARCADE_ANALYSIS.md)."""
    if age < 48:
        return "walk", True, False
    a = (age - 48) % 160
    for st, n in (("open", 23), ("flame", 8), ("close", 23), ("open", 23), ("flame", 8), ("close", 23), ("walk", 52)):
        if a < n:
            if st == "walk":
                return st, True, False
            if st == "flame":
                return st, a in (0, 1, 3, 5), True
            return st, a % 3 == 0, False
        a -= n
    return "walk", True, False


def track_robots(T, rbpath):
    """A logged run's live robot (tools/m6b2b's overlay: block 0's x, y and state a tick) as the robots a tick."""
    R = {}
    for ln in open(rbpath):
        a = ln.split()
        if len(a) >= 24 and a[2] == "on":
            R[int(a[0])] = (int(a[3]) | int(a[4]), int(a[6]), int(a[8]), int(a[10]))
    out, prev = [], None
    for i, x in enumerate(T):
        r = R.get(x["n"])
        if not r or not r[0] or r[2] > 4000:
            out.append([])
            prev = None
            continue
        on, rx, ry, st = r
        stn = {3: "walk", 2: "open", 5: "flame", 6: "close"}.get(st, "other")
        new = prev is None or rx != prev[1] or (stn in ("open", "close") and i % 3 == 0) or (stn == "flame" and i % 2 == 0)
        out.append([dict(x=rx, y=ry, rec=0, born=0, trk=(stn, new, stn == "flame"))])
        prev = r
    return out, [0] * len(T)


def rows_of(y0, y1):
    """map rows of world lines y0..y1-1 (a map row is 16 lines; world = map + 256)"""
    return set(range((y0 - 256) // 16, (y1 - 1 - 256) // 16 + 1))


POLICIES = {
    # name: hold (a list holds ed_job: the next tick's cage refused w.p. p_carry), rows_by_lists (lists served before
    # the row job: rows due under a list are late, the cage refused next tick by cg_vneed), wait_cage (a list waits
    # while a cage's job runs: dl_ob6), block ('none', 'ride': no list while the view moves vertically, 'own': a list
    # after its own rows, same tick), rowcut (copies cut to the ring's rows), feed ('cur' or 'ov'), J (a cage job's
    # ticks), N (robots drawn a tick), cap (live robots)
    "A_m6b2b": dict(hold=1, rows_by_lists=1, wait_cage=1, block="none", rowcut=0, feed="cur", J=2, N=99, cap=1),
    "B_r1_lend": dict(hold=0, rows_by_lists=1, wait_cage=0, block="none", rowcut=0, feed="cur", J=2, N=99, cap=1),
    "C_r2_rowsfirst": dict(hold=0, rows_by_lists=0, wait_cage=1, block="ride", rowcut=1, feed="cur", J=2, N=99, cap=1),
    "D_ownrows": dict(hold=0, rows_by_lists=0, wait_cage=1, block="own", rowcut=1, feed="cur", J=2, N=99, cap=1),
    "E_arbiter": dict(hold=0, rows_by_lists=0, wait_cage=0, block="own", rowcut=1, feed="cur", J=2, N=99, cap=1),
    "E_arbiter_ov": dict(hold=0, rows_by_lists=0, wait_cage=0, block="own", rowcut=1, feed="ov", J=2, N=99, cap=1),
}


def prand(i, salt):
    return ((i * 2654435761 + salt * 40503) & 0xFFFF) / 65536.0


def simulate(pol, mach, T, per, recs, C, arc=None):
    """One policy on one machine; returns its figures."""
    n = len(T) - 1
    zk = C["tick_k"][mach]
    rob, roww = arc if arc else arcade_robots(T, recs, cap=pol["cap"])
    lag = [0] * 6
    job = None                      # (lift, ticks left, lines moved since its start)
    gap = 0                         # a tick between two cage jobs (M6a6: 138 jobs in 415 ridden ticks)
    rows_late = False               # rows due and not drawn (the lists served before the row job)
    stale = {}                      # rec -> ticks its shown picture has been due
    forced = {}                     # rec -> rows brought into its box and not redrawn
    shown = set()                   # recs in view and drawn once
    list_prev = False
    rows_late_prev = False
    inexact = [0] * n
    kinds = collections.Counter()
    ages, cage_max, tick_ms, upd_n, vbound = [], 0, [], 0, 0
    cage_job_ms = C["cage_job_ms"]
    seen_present = False
    for i in range(n):
        x, x1 = T[i], T[i + 1]
        vb = per[i] if i < len(per) else {}
        page = vb.get("page", 0.0) if mach == "E" else 0.0
        bg_vdp = sum(v for k, v in vb.items() if k not in ("page", "cages", "s77")) + page
        rows_due = vb.get("rows", 0.0) > 0.5
        vmove = x1["cy"] != x["cy"]
        # rows brought into the ring and taken out of it this tick
        r_now, r_next = set(range(x["dr0"], x["dr1"] + 1)), set(range(x1["dr0"], x1["dr1"] + 1))
        brought, taken = r_next - r_now, r_now - r_next
        # (the V9958's ring columns: the view's 16 and one each side; a column job draws the rows of a column brought in)
        c_now = set(range(x["cx"] // 16 - 1, (x["cx"] + 255) // 16 + 2))
        c_next = set(range(x1["cx"] // 16 - 1, (x1["cx"] + 255) // 16 + 2))
        cols_in = (c_next - c_now) if mach != "E" else set()
        # --- the cages
        moving = [k for k in range(6) if x1["ly"][k] != x["ly"][k]]
        for k in moving:
            lag[k] += abs(x1["ly"][k] - x["ly"][k])
        if job:
            job = (job[0], job[1] - 1, job[2] + abs(x1["ly"][job[0]] - x["ly"][job[0]]))
            if job[1] <= 0:
                lag[job[0]] = job[2]    # (the job drew the lift's place at its start)
                job = None
                gap = 1
        cage_vdp = 0.0
        if job is None and gap:
            gap = 0
        elif job is None:
            due = [k for k in range(6) if lag[k] >= 2]
            refused = False
            if pol["hold"] and list_prev and prand(i, 1) < C["p_carry"][mach]:
                refused = True          # CG_NE: the channel is still the list's
            if pol["rows_by_lists"] and rows_late:
                refused = True          # CG_NV: the rows held back by the lists
            if due and not refused:
                k = max(due, key=lambda k: lag[k])
                job = (k, pol["J"], 0)
                cage_vdp = cage_job_ms
        # --- the robots
        alive = rob[i]
        present = bool(alive) or roww[i] > 0
        seen_present = seen_present or present
        cx, cy = x["cx"] + 256, x["cy"]
        wants = []
        for r in alive:
            key = r["rec"]
            st, new, fl = r["trk"] if "trk" in r else robot_state(i - r["born"])
            y0 = r["y"] - (48 if st == "flame" else 32)
            inview = r["x"] + 16 > cx and r["x"] - 16 < cx + 256 and r["y"] > cy + 48 and y0 < cy + 248
            box_rows = rows_of(y0, r["y"])
            if not inview:
                stale.pop(key, None)
                forced.pop(key, None)
                shown.discard(key)
                continue
            if new or key not in shown:
                stale.setdefault(key, i)
                shown.add(key)
            box_cols = set(range((r["x"] - 16 - 256) // 16, (r["x"] + 15 - 256) // 16 + 1))
            if box_rows & brought or box_cols & cols_in:
                forced[key] = True
                stale.setdefault(key, i)
            legs = bool(box_rows & taken) and not pol["rowcut"]
            if key in stale:
                wants.append((stale[key], key, fl, legs, box_rows))
        wants.sort()
        drawn = []
        # (block 'own': the rows are drawn first in the tick, then the lists: a list never waits a tick for them)
        blocked_all = (pol["block"] == "ride" and (vmove or rows_due)) or (pol["wait_cage"] and job is not None)
        for since, key, fl, legs, box_rows in wants:
            if len(drawn) >= pol["N"] or blocked_all:
                break
            drawn.append((key, fl, legs))
        rob_vdp = 0.0
        for key, fl, legs in drawn:
            both = mach == "E" and page > 0
            rob_vdp += (C["flame_both"] if both else C["flame_one"]) if fl else (C["upd_both"] if both else C["upd_one"])
            stale.pop(key, None)
            forced.pop(key, None)
            if legs:
                kinds["robot copy over reused ring rows"] += 1
                inexact[i] += 1
        upd_n += len(drawn)
        list_prev = bool(drawn)
        # rows due under a list are drawn late when the lists are served first: always on the V9958 (M6b2c: CG_NV
        # every tick on the HB-F1XDJ), at times on the V9938, whose lists drain at the tick's end (I: 0.3)
        if pol["rows_by_lists"] and drawn and (rows_due or rows_late):
            rows_late = prand(i, 2) < C["q_rows"][mach]
        else:
            rows_late = False
        # --- inexact at the display (the end of the tick)
        free = [k for k in range(6) if not (job is not None and job[0] == k)]
        if any(lag[k] > C["cage_tol"] for k in free):
            inexact[i] += 1
            kinds["cage not at its place"] += 1
        cage_max = max([cage_max] + [lag[k] for k in free])
        for key in forced:
            inexact[i] += 1
            kinds["robot's box: rows brought in, not redrawn"] += 1
        for key, since in stale.items():
            ages.append(i - since + 1)
        # --- the tick's length
        z = (x1["t"] - x["t"]) * 1000 * zk
        upd = C["upd_z80_ov" if pol["feed"] == "ov" else "upd_z80"][mach]
        ms = z + (C["base_z80"][mach] if seen_present else 0) + C["live_z80"][mach] * len(alive) + upd * len(drawn)
        if (bg_vdp + rob_vdp + cage_vdp) / C["vdp_util"] > ms:
            vbound += 1
            ms = (bg_vdp + rob_vdp + cage_vdp) / C["vdp_util"]
        tick_ms.append(ms)
    # the dumps as the lab takes them: lifts every 3rd ridden tick (170), robots every 2nd tick one lives (220), the
    # fighters' 260 spread over the climb
    ride = [i for i in range(n) if T[i]["f"] & 0x10]
    d_l = ride[::3][:170]
    d_r = [i for i in range(n) if rob[i]][::2][:220]
    step = max(1, n // 260)
    d_f = list(range(0, n, step))[:260]
    dumps = d_l + d_r + d_f
    miss = sum(1 for i in dumps if inexact[i])
    return dict(pace=1000 / S.mean(tick_ms), tick=S.mean(tick_ms), cf=(len(dumps) - miss, len(dumps)),
                inexact_ticks=sum(1 for v in inexact if v), inexact_mean=sum(inexact) / n, kinds=kinds,
                age_max=max(ages) if ages else 0, age_p99=sorted(ages)[int(.99 * len(ages))] if ages else 0,
                cage_max=cage_max, upd=upd_n / n, vbound=vbound, live_mean=S.mean(len(r) for r in rob[:n]),
                live_max=max(len(r) for r in rob[:n]), wait_end=roww[n - 1],
                spawned=len(set(r["rec"] for x in rob[:n] for r in x)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--main", default=str(MAIN))
    ap.add_argument("--spawn", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--grid", action="store_true")
    ap.add_argument("--calib", action="store_true", help="A and B's cage misses over p_carry and q_rows")
    ap.add_argument("--fit", action="store_true", help="fit the per-live-robot Z80 to M6b2b's paces")
    ap.add_argument("--z80", nargs=2, metavar=("LIVE", "BASE"), default=None,
                    help="M6b2d: a live robot's own Z80 a tick and the robots' code's with none live, as E,H,T in ms "
                         "(M6b2d's profile on the Expert: 5.0 and 5.0; the drains are the drawn updates' term)")
    ap.add_argument("--track", nargs=2, metavar=("LOG", "RB"), action="append", default=[],
                    help="also replay a logged run's own robot and rows (its lab log and robots' log)")
    a = ap.parse_args()
    B = Path(a.main) / "build"
    T = read_log(B / "m6b2/lab/e_log.txt.gz")
    ticks, per = read_vdp(B / "m6b2/lab/e_vdp.txt.gz", B / "m6b2/roms/game_m6c.labels")
    # stage 6's records (tools/spawnlist.py --stage 6 > build/m6s1/spawn6.txt: arcade data, never committed)
    recs = read_spawn(a.spawn or B / "m6s1/spawn6.txt")
    out = open(a.out, "w") if a.out else sys.stdout
    P = lambda *s: print(*s, file=out)
    C = dict(CONST)
    if a.z80:
        for k, v in zip(("live_z80", "base_z80"), a.z80):
            C[k] = dict(zip(("E", "H", "T"), (float(x) for x in v.split(","))))
    # the cage job's VDP: the cages' and step 77's ms over the jobs started (ed_job into 72 from outside 72-78)
    jobs = sum(1 for i in range(1, len(T)) if 72 <= T[i]["ej"] <= 74 and not 72 <= T[i - 1]["ej"] <= 78)
    cms = sum(p.get("cages", 0) + p.get("s77", 0) for p in per)
    C["cage_job_ms"] = cms / C["cage_jobs"]
    n = min(len(T), len(per)) - 1
    P(f"# m6sched: {n} ticks of the robots-free climb (Expert, M6b2); cage jobs started at a tick's log {jobs} "
      f"(M6a6: {C['cage_jobs']} in all), {C['cage_job_ms']:.1f} ms of VDP a job")
    # --- the demand table
    P("\n## Demand a tick, Expert (V: M6b2's command log); HB-F1XDJ and turbo R without the page build (I)")
    P(f"{'job':8s} {'mean':>6s} {'p90':>6s} {'p99':>6s} {'max':>6s}  ticks>0  ride mean")
    ride = [i for i in range(n) if T[i]["f"] & 0x10]
    for k in ("page", "rows", "cages", "s77", "cells", "pv", "other"):
        v = sorted(per[i].get(k, 0.0) for i in range(n))
        q = lambda p: v[min(len(v) - 1, int(p * len(v)))]
        P(f"{k:8s} {S.mean(v):6.2f} {q(.9):6.2f} {q(.99):6.2f} {v[-1]:6.2f}  {sum(1 for x in v if x > 0):6d}  "
          f"{S.mean(per[i].get(k, 0.0) for i in ride):6.2f}")
    tk = [(T[i + 1]["t"] - T[i]["t"]) * 1000 for i in range(n)]
    P(f"tick ms: mean {S.mean(tk):.1f}, p90 {sorted(tk)[int(.9 * n)]:.1f}, max {max(tk):.0f}; ride ticks {len(ride)}; "
      f"ticks with the row job {sum(1 for i in range(n) if per[i].get('rows', 0) > .5)} "
      f"({sum(1 for i in ride if per[i].get('rows', 0) > .5)} ridden)")
    # --- the arcade's robots on this route
    P("\n## The arcade's dome robots on the climb's route (no kills; I: the spawn rule and margins as read)")
    rob, roww = arcade_robots(T, recs)
    for label, top, h in (("arcade view (240 lines)", 8, 240), ("MSX view (200 lines)", 48, 200)):
        cnt = []
        for i in range(n):
            cx, cy = T[i]["cx"] + 256, T[i]["cy"]
            cnt.append(sum(1 for r in rob[i] if r["x"] + 16 > cx and r["x"] - 16 < cx + 256 and r["y"] > cy + top
                           and r["y"] - 32 < cy + top + h))
        hist = collections.Counter(cnt)
        P(f"{label}: max {max(cnt)}, mean {S.mean(cnt):.2f}; ticks with k in view: " +
          ", ".join(f"{k}: {hist[k]}" for k in sorted(hist)))
        runs, cur = [], None
        for i, c in enumerate(cnt):
            if c >= 3 and cur is None:
                cur = i
            if c < 3 and cur is not None:
                runs.append((cur, i))
                cur = None
        if cur is not None:
            runs.append((cur, n))
        for s, e in runs[:8]:
            ys = sorted(collections.Counter(r["y"] for r in rob[s]).items())
            P(f"   3+ in view: ticks {s}-{e} ({e - s}), camera {T[s]['cx']},{T[s]['cy']}, robots alive by floor {ys}")
    al = [len(r) for r in rob[:n]]
    P(f"alive (not removed): max {max(al)}, mean {S.mean(al):.2f}; triggered "
      f"{len(set(r['rec'] for x in rob for r in x))} of {sum(1 for r in recs if r[0] == 0x1C)}")
    first = {}
    for i in range(n):
        for r in rob[i]:
            first.setdefault((r["x"], r["y"]), i)
    P("spawn ticks (x,y: tick): " + ", ".join(f"{k[0]},{k[1]}: {v}" for k, v in sorted(first.items(), key=lambda kv: kv[1])))
    # --- the policies
    P("\n## Policies (machine: checkframe exact of the dumps, inexact ticks, worst robot age in ticks (p99), worst cage lag "
      "in lines, ticks/s)")
    pols = dict(POLICIES)
    if a.grid:
        for base in ("D_ownrows", "E_arbiter", "E_arbiter_ov"):
            for cap in (1, 2, 3, 4, 6, 99):
                for N in (1, 2, 99):
                    if cap == 1 and N != 99:
                        continue
                    pols[f"{base}_cap{cap}_N{N}"] = dict(POLICIES[base], cap=cap, N=N)
        for base in ("E_arbiter", "D_ownrows"):
            pols[f"{base}_J1"] = dict(POLICIES[base], J=1)
    # (--fit: the per-live-robot Z80 fitted so that A runs at M6b2b's measured pace: it takes the arcade's first robot,
    # out of view for long, as the live one, so it overstates the cost: E 24.3, H 20.9; not used)
    arcA = arcade_robots(T[:n + 1], recs, cap=1)
    base = {m: simulate(POLICIES["A_m6b2b"], m, T[:n + 1], per, recs, C, arcA)["tick"] for m in ("E", "H")}
    for m in ("E", "H") if a.fit else ():
        lo, hi = 0.0, 60.0
        for _ in range(30):
            C["live_z80"] = dict(C["live_z80"], **{m: (lo + hi) / 2})
            if simulate(POLICIES["A_m6b2b"], m, T[:n + 1], per, recs, C, arcA)["pace"] > C["pace_b2b"][m]:
                lo = C["live_z80"][m]
            else:
                hi = C["live_z80"][m]
    if a.fit:
        C["live_z80"]["T"] = C["live_z80"]["E"] * C["tick_k"]["T"]
    P(f"Z80 a live robot a tick: E {C['live_z80']['E']:.1f}, H {C['live_z80']['H']:.1f}, T {C['live_z80']['T']:.1f} ms "
      f"(plus {C['base_z80']['E']} with robots on the map; a drawn update E {C['upd_z80']['E']}, H {C['upd_z80']['H']})")
    if a.calib:
        for pc in (0.67, 0.8, 0.9, 0.95):
            for qe in (0.3, 0.5, 0.7):
                for qh in (0.5, 0.7, 0.85, 0.95):
                    C2 = dict(C, p_carry=dict(E=pc, H=pc, T=pc), q_rows=dict(E=qe, H=qh, T=qh))
                    o = []
                    for pn in ("A_m6b2b", "B_r1_lend"):
                        for m in ("E", "H"):
                            r = simulate(POLICIES[pn], m, T[:n + 1], per, recs, C2, arcA)
                            o.append(f"{pn[0]}{m} {r['kinds'].get('cage not at its place', 0)}")
                    P(f"calib p_carry {pc} q_rows E {qe} H {qh}: cage misses " + ", ".join(o) +
                      " (measured on dumps: AE 38, AH 18, BE 9, BH 45; tick-log proxy: AE 58, AH 27, BE 24, BH 71)")
        return
    for lp, rp in a.track:
        TT = read_log(lp)
        trk = track_robots(TT, rp)
        P(f"\n## The logged robot of {lp} replayed on its own camera and rows ({len(TT)} ticks; pace and checkframe not comparable)")
        for name in ("A_m6b2b", "B_r1_lend", "C_r2_rowsfirst", "D_ownrows", "E_arbiter"):
            o = []
            for m in ("E", "H"):
                r = simulate(POLICIES[name], m, TT, per, recs, C, trk)
                kr = r["kinds"].get("robot's box: rows brought in, not redrawn", 0)
                o.append(f"{m}: robot rows not redrawn {kr} ticks, "
                         f"copies over reused rows {r['kinds'].get('robot copy over reused ring rows', 0)}, age max {r['age_max']}")
            P(f"{name:16s} " + " | ".join(o))
    P("")
    for name, pol in pols.items():
        arc = arcade_robots(T[:n + 1], recs, cap=pol["cap"])
        row = []
        kinds = collections.Counter()
        for m in ("E", "H", "T"):
            r = simulate(pol, m, T[:n + 1], per, recs, C, arc)
            kinds.update({f"{m} {k}": v for k, v in r["kinds"].items()})
            anc = f" (anchored {1000 / (r['tick'] - base[m] + C['tick_b2b'][m]):.2f})" if m in base else ""
            row.append(f"{m}: cf {r['cf'][0]}/{r['cf'][1]}, inexact {r['inexact_ticks']}, age {r['age_max']} "
                       f"({r['age_p99']}), cage {r['cage_max']}, {r['pace']:.2f}/s{anc}" + (f", VDP-bound {r['vbound']}" if r['vbound'] else ""))
        P(f"{name:24s} live {r['live_mean']:.2f} (max {r['live_max']}), spawned {r['spawned']}, upd/tick {r['upd']:.2f}, "
          f"waiting {r['wait_end']} | " + " | ".join(row))
        if kinds:
            P("    " + "; ".join(f"{k} {v}" for k, v in sorted(kinds.items())))


if __name__ == "__main__":
    main()
