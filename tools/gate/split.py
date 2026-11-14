#!/usr/bin/env python3
"""split.py [--frames N] [--map N] LOG...: the Z80's HUD split in raster timing logs (tools/gate/tl.tcl),
frame by frame.

The display's state is followed through the log from its first R#1 write (bit 6: the display on). A
display-off episode runs from a write that turns the display off to the one that turns it on again. By
openMSX 21's model (gatelib: R#1 acts from the next line's latch, R#2, R#7, R#23, R#25-R#27 and the
palette where the beam is) the gate wants, in every frame the log covers from the frame after its first
VBL (and after its first R#1 write) to its last VBL:
  - the display on at line 199's latch: the frame has its split, one episode only that begins in lines
    190-261 and ends before the next frame's line 199 (a frame without one, or with two, fails);
  - the split's display off after line 199's latch and before line 200's (earlier, line 199 is blanked;
    later, line 200 shows the play field's page with the strip's scroll);
  - its display on in the same frame before line 203's latch (later, or never, the glyphs' lines are
    lost);
  - between them no write that acts at once inside line 199's active area, nor in the strip's glyph
    lines 203-211 (64 ticks of margin on each side);
  - no other episode shorter than 30 frames: a display off and on again elsewhere blanks lines of the
    picture shown, or whole frames (a black flash). An episode of 30 frames or more, or one the log
    ends in, is a set-up (the round's change: 63-66 frames in test92's logs): counted, not a fault;
  - each log: as many VBLs as its job asked (--frames, report.py gives each its own), splits in it, the
    display on at line 199 in 80 % of its frames at least, and with --map N its VBLs on map N
    (gatelib.tl_map_fault: the log may begin in the round's change).
The play field's R#18 moves a line's latch and active area (h); the last R#18 written before the
split is the one in force.

Prints each log's counts and the display off, display on and first at-once write's places (line/tick:
min, 1 %, median, 99 %, max), then "PASS|FAIL split: N splits in M logs; ...".
"""
from __future__ import annotations

import argparse
import bisect
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gatelib import (BLANK, PLAY_END, STRIP, active, h_of, is_at_once, latch, pct, run_main, short, tl_events,  # noqa: E402
                     tl_frames, tl_map_fault, tl_pos, verdict)

BAD = ("frame without its split", "double split", "early display off", "late display off", "late display on",
       "split without its display on", "display off in the picture", "at once in line 199", "at once in the strip")
SPLIT_LINES = (190, 262)            # a split's display off is looked for in these display lines
ON_SHARE = 0.8                      # the display on at line 199 in this share of a log's frames at least
SETUP_FRAMES = 30                   # a display off this long or longer (0.5 s) is a set-up, not a flash


def account(path: str, lines: int = 262, at_once: bool = True) -> tuple:
    """The log's frames and display-off episodes: (counts, faults [(kind, frame, ...)], places, the frames
    judged). at_once: also the writes that act at once inside the split (the Z80's rules)."""
    evs, v0, period, spread = tl_events(path, lines)
    evs.sort(key=lambda e: e[6])
    ts = [e[6] for e in evs]
    vk = [tl_pos(v, v0, period)[0] for v, _ in tl_frames(path) if v is not None]
    r18 = [((e[0], e[1], e[2]), int(e[5])) for e in evs if e[3] == "R" and e[4] == 18]
    r1 = [((e[0], e[1], e[2]), int(e[5]) & 0x40 != 0, e[6]) for e in evs if e[3] == "R" and e[4] == 1]
    k18 = [p for p, _ in r18]

    def h_at(pos) -> int:
        i = bisect.bisect_left(k18, pos) - 1
        return h_of(r18[i][1] if i >= 0 else 0)
    st, bad = Counter(), []
    places = dict(offs=[], ons=[], first=[])
    if not vk or not r1:
        return st, bad, places, 0
    # the episodes: (the off's place, its time, the on's place or None, its time)
    eps = []
    for i in range(1, len(r1)):
        if r1[i - 1][1] and not r1[i][1]:
            j = next((j for j in range(i + 1, len(r1)) if r1[j][1]), None)
            eps.append((r1[i][0], r1[i][2], r1[j][0] if j is not None else None, r1[j][2] if j is not None else None))
    k0 = max(vk[0], r1[0][0][0]) + 1
    k1 = vk[-1]
    k1pos = [p for p, _, _ in r1]
    by_frame = {}
    for ep in eps:
        by_frame.setdefault(ep[0][0], []).append(ep)
    judged = 0
    for k in range(k0, k1 + 1):
        judged += 1
        h = h_at((k, PLAY_END, 0))
        pos199 = (k, PLAY_END, latch(h))
        i = bisect.bisect_left(k1pos, pos199) - 1
        on199 = r1[i][1] if i >= 0 else None
        st["frames"] += 1
        st["frames with the display on at line 199"] += bool(on199)
        nxt = (k + 1, PLAY_END, latch(h_at((k + 1, PLAY_END, 0))))
        split, others = [], []
        for ep in by_frame.get(k, []):
            off, _, on, _ = ep
            if SPLIT_LINES[0] <= off[1] < SPLIT_LINES[1]:
                split.append(ep)
            else:
                others.append(ep)
        for off, _, on, _ in others:            # a display off elsewhere: a set-up when it lasts
            if on is not None and (on < nxt or on[0] - off[0] < SETUP_FRAMES):
                bad.append(("display off in the picture", k, off[1], off[2], "on again at", on[0] - k, on[1], on[2]))
            else:
                st["display offs for a set-up"] += 1
        if not split:
            if on199:
                bad.append(("frame without its split", k))
            continue
        ep = split[0]
        for extra in split[1:]:
            if extra[2] is not None and extra[2] < nxt:
                bad.append(("double split", k, [(e[0][1], e[0][2]) for e in split]))
            elif extra[2] is not None and extra[2][0] - k < SETUP_FRAMES:
                bad.append(("display off in the picture", k, extra[0][1], extra[0][2], "on again at", extra[2][0] - k, extra[2][1], extra[2][2]))
            else:
                st["display offs for a set-up"] += 1
        st["splits"] += 1
        off, t_off, on, t_on = ep
        places["offs"].append(off[1:])
        if off >= (k, PLAY_END + 1, latch(h)):
            bad.append(("late display off", k, off[1], off[2], "h", h))
        if off < (k, PLAY_END, latch(h)):
            bad.append(("early display off", k, off[1], off[2], "h", h))
        if on is None or on[0] != k:
            bad.append(("split without its display on", k, off[1], off[2], "on", on))
            continue
        places["ons"].append(on[1:])
        if on >= (k, STRIP[0], latch(7)):
            bad.append(("late display on", k, on[1], on[2]))
        if not at_once:
            continue
        lb, rb = active(h)
        seen = False
        for e in evs[bisect.bisect_right(ts, t_off):bisect.bisect_left(ts, t_on)]:
            if not is_at_once(e[3], e[4]):
                continue
            if not seen:
                seen = True
                places["first"].append((e[1], e[2]))
            if e[1] == PLAY_END and e[2] < rb:
                bad.append(("at once in line 199", k, e[3], e[4], e[5], e[1], e[2], "px", max(0, (e[2] - lb) // 4)))
            if STRIP[0] <= e[1] <= STRIP[1] and lb - 64 < e[2] < rb + 64:
                bad.append(("at once in the strip", k, e[3], e[4], e[1], e[2]))
    st["VBLs"] = len(vk)
    return st, bad, places, judged


def log_faults(path: str, st: Counter, frames: int | None, want: int | None) -> list:
    """What a whole log must hold: its VBLs as asked, its splits, the display on, its map."""
    out = []
    if frames is not None and st["VBLs"] != frames:
        out.append("%d VBLs of the %d asked" % (st["VBLs"], frames))
    if not st["splits"]:
        out.append("no split")
    elif st["frames"] and st["frames with the display on at line 199"] < ON_SHARE * st["frames"]:
        out.append("the display on at line 199 in %d of %d frames" % (st["frames with the display on at line 199"], st["frames"]))
    if want is not None:
        f = tl_map_fault(path, want)
        if f:
            out.append("not map %d: %s" % (want, f))
    return out


def analyse(path: str, lines: int = 262, frames: int | None = None, want: int | None = None) -> tuple:
    st, bad, places, _ = account(path, lines)
    for b in bad:
        st[b[0]] += 1
    whole = log_faults(path, st, frames, want)
    out = ["%s: %d VBLs%s, %d frames judged, %d with the display on at line 199, %d splits%s" % (
        short(path), st["VBLs"], "" if frames is None else " (%d asked)" % frames, st["frames"],
        st["frames with the display on at line 199"], st["splits"], "" if want is None else ", map %d" % want)]
    for key, n in sorted(st.items()):
        if key in BAD or key == "display offs for a set-up":
            out.append("  %-34s %d" % (key, n))
    out.append("  display off (min, 1%%, median, 99%%, max): %s" % pct(places["offs"]))
    out.append("  display on  (min, 1%%, median, 99%%, max): %s" % pct(places["ons"]))
    out.append("  first write that acts at once: %s (the blank lines are %d-%d)" % (pct(places["first"]), BLANK[0], BLANK[1]))
    out += ["    %s" % (b,) for b in bad[:12]]
    out += ["  THE LOG: %s" % w for w in whole]
    return st, bad, out, whole


def run(logs: list, gate: str = "split", frames: dict | None = None, maps: dict | None = None) -> tuple:
    """logs: timing logs; frames, maps: {log: the VBLs its job asked, the map its scene shows}"""
    tot, out, wholes = Counter(), [], []
    for p in logs:
        st, _, o, whole = analyse(p, frames=(frames or {}).get(p), want=(maps or {}).get(p))
        tot.update(st)
        out += o
        wholes += ["%s: %s" % (short(p), w) for w in whole]
    text = "%d splits in %d logs (%d frames, %d with the display on at line 199; %d display offs for a set-up); %s" % (
        tot["splits"], len(logs), tot["frames"], tot["frames with the display on at line 199"],
        tot["display offs for a set-up"], ", ".join("%s %d" % (b, tot[b]) for b in BAD))
    if wholes:
        text += "; " + "; ".join(wholes[:6])
    ok = bool(logs) and tot["splits"] > 0 and not any(tot[b] for b in BAD) and not wholes
    return ok, gate, text, out


def main(argv: list) -> bool:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--frames", type=int, help="the VBLs each log's job asked (tl.tcl's N)")
    ap.add_argument("--map", type=int, help="the map each log's scene shows")
    ap.add_argument("logs", nargs="+")
    a = ap.parse_args(argv)
    ok, gate, text, out = run(a.logs, frames={p: a.frames for p in a.logs} if a.frames else None,
                              maps={p: a.map for p in a.logs} if a.map else None)
    print("\n".join(out))
    verdict(ok, gate, text)
    return ok


if __name__ == "__main__":
    run_main("split", main)
