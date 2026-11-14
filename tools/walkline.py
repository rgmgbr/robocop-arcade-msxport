#!/usr/bin/env python3
"""The timelines and the pace of an arcade reference walk (tools/mamewalk.lua's trace.txt, sound.txt).

usage: walkline.py timeline <run folder> <maincpu.bin> [--sym file ...] [--out file]
       walkline.py pace <run folder> [--window seconds]
       walkline.py cmp <run folder A> <run folder B> [--ticks N]
       walkline.py start <run folder> [--to tick]

timeline  every spawn (the list's record, where, the camera then), every object made by code, every
          hit, death and removal, the solids (crates, pickups), every sound command with its requester,
          the score, his losses, his states, the map's states: one event a line, by tick
          (tick, frame, seconds from line 0, kind, what), then the counts; a PC is named by the
          symbol at or before it in analysis/main_68k.sym (and in any other --sym file: names not in
          the symbol file yet)
pace      logic ticks a second by window (default 5 s) from line 0, the lag passes (a pass of the play
          loop that runs no task: the tick before it took more than two frames), the 68000's busy
          share between lines (the time not spent in the frame waits), the objects and projectiles
cmp       two walks' lines field by field; the frame, the time, the wait's turns, the score, the clock
          and the ENEMY bar's leftover ($FFB578) are left out, and counted apart
start     frames.txt of a MAMEWALK_CHANGES run: the stretches of pictures that change or hold from
          the round's set-up to a tick (default 40), with the sound commands sent in each
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spawnlist  # noqa: E402  (tools/spawnlist.py: the 24-byte records)

FPS = 57.444853
SOUNDS = {
    0x01: "stop", 0x03: "the fade's end", 0x06: "his landing", 0x07: "his shot, weapon 0",
    0x08: "a grenade thrown", 0x09: "his shot, weapon 2", 0x0A: "his shot, weapon 3 (the sniper's too)",
    0x0B: "his punch on a crate or a bar", 0x0D: "a pickup", 0x0F: "a pistol bullet (projectile 1)",
    0x10: "a submachine gun bullet (projectile 2)", 0x13: "the chainsaw", 0x14: "a lob (projectile 4, 7)",
    0x16: "the bike's jump", 0x18: "his shot, weapon 1", 0x19: "the van at the view", 0x1A: "the van's door",
    0x1D: "his shot on armour (an FM stop)", 0x20: "a stomp", 0x25: "an explosion", 0x28: "a shell (projectile 5)",
    0x2A: "the bar's drop (an FM stop)", 0x30: "the shutter", 0x33: "tune: maps 1, 3, 5", 0x35: "tune: maps 2, 4, 6",
    0x38: "tune: the boss", 0x3B: "jingle: stage clear", 0x3E: "his death", 0x3F: "his punch on a thug",
    0x40: "the bike's turn", 0x45: "the thugs' voice (every tenth spawn)", 0x47: "the hostage's cry",
    0x48: "a death cry", 0x49: "a death cry, falling", 0x4A: "the holster (the gun's draw)",
    0x4C: "the voice at the clear", 0x4D: "a voice (the hostage taker's coming, the vehicles' ages)",
    0x4F: "the voice at the release",
}
OBJ_FIELDS = ("slot type variant x y act timer frame pal energy face dying hit drawn list st gun b23 flash air vx vy").split()
OBJ_HEX = {"type", "act", "timer", "pal", "hit", "st", "b23"}
PRJ_FIELDS = "slot type state x y dir speed age vx vy sx sy".split()
SOL_FIELDS = "slot flags type x y next flash count".split()


def bcd(v: int) -> int:
    return int(f"{v:x}") if all(c in "0123456789" for c in f"{v:x}") else -1


def sound_name(c: int) -> str:
    if 0xC0 <= c <= 0xE0:
        return "the music's level" if c > 0xC0 else "the music's level, full"
    return SOUNDS.get(c, "")


class Line:
    """One trace line: the state after a logic tick."""

    def __init__(self, text: str):
        secs = text.rstrip("\n").split(" | ")
        self.text = text.rstrip("\n")
        h = secs[0].split()
        self.tick, self.frame, self.time = int(h[1]), int(h[3]), float(h[5])
        self.lag, self.idle, self.keys = int(h[7]), int(h[9]), h[11]
        self.joy, self.joy_new = int(h[13], 16), int(h[14], 16)
        c = secs[1].split()
        self.cam = (int(c[1]), int(c[2]))
        self.lock, self.lock2 = int(c[4], 16), int(c[5], 16)
        r = secs[2].split()
        self.x, self.y = int(r[1]), int(r[2])
        self.state, self.dir, self.aim = int(r[4]), int(r[6]), int(r[8])
        self.energy, self.energy_max = (int(v) for v in r[10].split("/"))
        self.weapon, self.ammo, self.shots = int(r[12]), r[14], int(r[16])
        self.flags, self.hits, self.push, self.script = (int(r[i], 16) for i in (18, 20, 22, 24))
        g = secs[3].split()
        self.t02, self.dead = int(g[2]), int(g[4])
        self.boss, self.boss_seq, self.boss_point = int(g[6]), int(g[7]), int(g[9])
        self.fade, self.tune_step, self.mode = int(g[11], 16), int(g[13]), int(g[15], 16)
        self.spawned, self.nobj, self.nproj = int(g[17]), int(g[19]), int(g[21])
        self.score = bcd(int(g[23], 16))
        ck = g[25].split(".")
        self.clock, self.clock_frames, self.clock_flags = ck[0], int(ck[1]), int(ck[2], 16)
        self.enemy_bar, self.work = int(g[27]), g[29]
        self.objs = [self._rec(o, OBJ_FIELDS, OBJ_HEX) for o in secs[4][2:].split(";") if o.strip()]
        self.projs = [self._rec(o, PRJ_FIELDS, {"type"}) for o in secs[5][2:].split(";") if o.strip()]
        self.his = [o.split() for o in secs[6][2:].split(";") if o.strip()]
        self.solids = [self._rec(o, SOL_FIELDS, {"flags", "type", "next"}) for o in secs[7][2:].split(";") if o.strip()]
        self.sounds = [int(v, 16) for v in secs[8][2:].split()]
        self.events = secs[9][2:].split()

    @staticmethod
    def _rec(text: str, fields: list[str], hexed: set[str]) -> dict:
        out = {}
        for k, v in zip(fields, text.split()):
            out[k] = int(v, 16) if k in hexed else (float(v) if "." in v else int(v))
        return out


class Walk:
    def __init__(self, folder: Path):
        self.folder = folder
        self.header, self.lines, self.end = [], [], ""
        for text in (folder / "trace.txt").read_text().splitlines():
            if text.startswith("T "):
                self.lines.append(Line(text))
            elif text.startswith("# end"):
                self.end = text
            else:
                self.header.append(text)
        m = re.search(r"spawn list \$([0-9A-F]+)", "\n".join(self.header))
        self.spawn_base = int(m.group(1), 16) if m else 0
        self.poke_energy = "energy" in (re.search(r"poke (\S+);", self.header[0]) or [None, ""])[1]
        self.sound = []      # (frame, time, tick, command, pc)
        sp = folder / "sound.txt"
        if sp.exists():
            for text in sp.read_text().splitlines():
                if not text.startswith("#"):
                    f, t, k, c, pc = text.split()
                    self.sound.append((int(f), float(t), int(k), int(c, 16), int(pc, 16)))

    @property
    def t0(self) -> float:
        return self.lines[0].time


class Symbols:
    def __init__(self, paths: list[Path]):
        self.addrs: list[tuple[int, str]] = []
        for path in paths:
            if path.exists():
                for text in path.read_text().splitlines():
                    m = re.match(r"^([0-9a-f]{3,6}) (\S+)", text)
                    if m:
                        self.addrs.append((int(m.group(1), 16), m.group(2)))
        self.addrs.sort()

    def name(self, pc: int) -> str:
        best = None
        for a, n in self.addrs:
            if a > pc:
                break
            best = (a, n)
        if best and pc - best[0] < 0x600:
            return f"{best[1]}+${pc - best[0]:X}" if pc != best[0] else best[1]
        return f"${pc:X}"


def tv(o: dict) -> str:
    return f"${o['type']:02X} v{o['variant']}"


def timeline(walk: Walk, prog: bytes, sym: Symbols) -> list[tuple[int, int, float, str, str]]:
    recs = spawnlist.records(prog, walk.spawn_base) if walk.spawn_base else []
    out = []
    born: dict[int, tuple[int, dict]] = {}     # slot -> (tick, the object as first seen)
    prev: Line | None = None
    prev_objs: dict[int, dict] = {}
    prev_sol: dict[int, dict] = {}
    prev_prj: dict[int, dict] = {}
    snd = {}
    for f, t, k, c, pc in walk.sound:
        snd.setdefault(k, []).append((c, pc))
    for ln in walk.lines:
        def add(kind: str, what: str) -> None:
            out.append((ln.tick, ln.frame, ln.time - walk.t0, kind, what))
        objs = {o["slot"]: o for o in ln.objs}
        made = set()
        n_rec = 0
        for ev in ln.events:
            m = re.match(r"\+(\d+):([0-9a-f]+)\.(\d+)@(-?\d+),(-?\d+)/rec(\d+)", ev)
            if m:
                slot, n = int(m.group(1)), int(m.group(6))
                n_rec += 1
                r = recs[n] if n < len(recs) else None
                trig = f"trigger ({r['trigger'][0]}, {r['trigger'][1]})" if r else ""
                add("spawn", f"record {n} (${walk.spawn_base + 24 * n:X}) ${int(m.group(2), 16):02X} v{m.group(3)} at "
                    f"({m.group(4)}, {m.group(5)}) {trig} slot {slot}; camera ({ln.cam[0]}, {ln.cam[1]}), "
                    f"RoboCop ({ln.x}, {ln.y})")
                made.add(slot)
                continue
            m = re.match(r"\+(\d+):([0-9a-f]+)\.(\d+)@(-?\d+),(-?\d+)/new([0-9a-f]+)", ev)
            if m:
                slot = int(m.group(1))
                add("made", f"${int(m.group(2), 16):02X} v{m.group(3)} at ({m.group(4)}, {m.group(5)}) slot {slot}, by "
                    f"{sym.name(int(m.group(6), 16))} through obj_new; camera ({ln.cam[0]}, {ln.cam[1]})")
                made.add(slot)
                continue
            m = re.match(r"\+(\d+):([0-9a-f]+)/pc([0-9a-f]+)", ev)
            if m:
                slot = int(m.group(1))
                o = objs.get(slot)
                where = f" at ({o['x']}, {o['y']}) v{o['variant']}" if o else ""
                add("made", f"${int(m.group(2), 16):02X}{where} slot {slot}, by {sym.name(int(m.group(3), 16))}")
                made.add(slot)
                continue
            m = re.match(r"-(\d+):([0-9a-f]+)/pc([0-9a-f]+)", ev)
            if m:
                slot = int(m.group(1))
                o = prev_objs.get(slot)
                b = born.pop(slot, None)
                if o and slot not in made:
                    how = "dead" if o["dying"] else "alive"
                    age = f", {ln.tick - b[0]} ticks after its start" if b else ""
                    add("gone", f"{tv(o)} slot {slot} {how}, last at ({o['x']}, {o['y']}){age}, by "
                        f"{sym.name(int(m.group(3), 16))}")
                else:
                    add("gone", f"${int(m.group(2), 16):02X} slot {slot} within its first tick, by {sym.name(int(m.group(3), 16))}")
                made.discard(slot)
                prev_objs.pop(slot, None)
                continue
            m = re.match(r"~(\d+):([0-9a-f]+)>([0-9a-f]+)/pc([0-9a-f]+)", ev)
            if m:
                add("retype", f"slot {m.group(1)} ${int(m.group(2), 16):02X} becomes ${int(m.group(3), 16):02X}, by "
                    f"{sym.name(int(m.group(4), 16))}")
                continue
            if ev.startswith("clock+"):
                add("poke", "the clock under 1:00: a minute more (MAMEWALK_POKE)")
                continue
            add("event", ev)
        if prev and ln.spawned - prev.spawned > n_rec:
            for n in range(prev.spawned, ln.spawned):
                if not any(f"/rec{n}" == ev[ev.rfind("/"):] for ev in ln.events):
                    r = recs[n] if n < len(recs) else None
                    what = f"${r['type']:02X} v{r['variant']}" if r else "?"
                    add("lost", f"record {n} {what} passed with no object made (no free slot, or type $FF)")
        for slot, o in objs.items():
            if slot in made or slot not in born:
                born[slot] = (ln.tick, o)
            p = prev_objs.get(slot)
            if p and slot not in made and p["type"] == o["type"]:
                if o["energy"] < p["energy"]:
                    add("hit", f"{tv(o)} slot {slot} energy {p['energy']} to {o['energy']} at ({o['x']}, {o['y']})")
                if o["dying"] and not p["dying"]:
                    add("killed", f"{tv(o)} slot {slot} at ({o['x']}, {o['y']}), {ln.tick - born[slot][0]} ticks after its start")
            elif o["dying"]:
                add("killed", f"{tv(o)} slot {slot} at ({o['x']}, {o['y']}) in its first tick")
        # the solids
        sol = {o["slot"]: o for o in ln.solids}
        for slot, o in sol.items():
            p = prev_sol.get(slot)
            if not p:
                add("solid", f"slot {slot} type ${o['type']:X} at ({o['x']}, {o['y']})")
            elif p["type"] != o["type"]:
                add("solid", f"slot {slot} type ${p['type']:X} becomes ${o['type']:X} at ({o['x']}, {o['y']})")
            elif o["flags"] & 2 and not p["flags"] & 2 and o["type"] >= 6:
                add("solid", f"slot {slot} type ${o['type']:X} at ({o['x']}, {o['y']}): RoboCop near (its ITEM marker)")
        for slot, p in prev_sol.items():
            if slot not in sol:
                add("solid", f"slot {slot} type ${p['type']:X} gone at ({p['x']}, {p['y']})")
        # the projectiles: a slot's new one
        prj = {o["slot"]: o for o in ln.projs}
        for slot, o in prj.items():
            p = prev_prj.get(slot)
            if not p or (p["type"], p["sx"], p["sy"]) != (o["type"], o["sx"], o["sy"]):
                add("fired", f"projectile {o['type']} slot {slot} from ({o['sx']}, {o['sy']}) direction {o['dir']} speed {o['speed']}"
                    f" ({o['vx']:.2f}, {o['vy']:.2f} a tick)")
        # the sounds
        for c, pc in snd.get(ln.tick, []):
            add("sound", f"${c:02X} {sound_name(c)} (by {sym.name(pc)})".replace("  ", " "))
        # the score, his losses, the states
        if prev:
            if ln.score != prev.score:
                add("score", f"+{ln.score - prev.score} ({ln.score})")
            loss = (ln.energy_max - ln.energy) if walk.poke_energy else (prev.energy - ln.energy)
            if loss > 0:
                add("loss", f"his energy -{loss} at ({ln.x}, {ln.y})")
            if not walk.poke_energy and ln.energy > prev.energy:
                add("energy", f"his energy +{ln.energy - prev.energy}")
            for name, a, b in (("his state", prev.state, ln.state), ("his weapon", prev.weapon, ln.weapon),
                               ("the camera's locks $FF8FA9", f"{prev.lock:02X}", f"{ln.lock:02X}"),
                               ("the lock requests $FFB540", f"{prev.lock2:02X}", f"{ln.lock2:02X}"),
                               ("task_02's state $FFB235", prev.t02, ln.t02),
                               ("the boss flag $FFB3CC", prev.boss, ln.boss), ("the boss sequence $FFB3CD", prev.boss_seq, ln.boss_seq),
                               ("the boss point $FFB3D1", prev.boss_point, ln.boss_point),
                               ("the tune's step $FF9D08", prev.tune_step, ln.tune_step),
                               ("his script $FFB3CA", f"{prev.script:02X}", f"{ln.script:02X}"),
                               ("the clock's flags $FF8FB9", prev.clock_flags, ln.clock_flags),
                               ("the ENEMY bar $FFB578", prev.enemy_bar, ln.enemy_bar)):
                if a != b:
                    add("state", f"{name} {a} to {b}; RoboCop ({ln.x}, {ln.y}), camera ({ln.cam[0]}, {ln.cam[1]})")
            if ln.weapon == prev.weapon and ln.ammo != prev.ammo and ln.ammo != "80" and int(ln.ammo) > int(prev.ammo if prev.ammo != "80" else "0"):
                add("state", f"his ammunition {prev.ammo} to {ln.ammo}")
        prev, prev_objs, prev_sol, prev_prj = ln, objs, sol, prj
    return out


def cmd_timeline(argv: list[str]) -> int:
    folder, prog = Path(argv[0]), Path(argv[1]).read_bytes()
    syms = [Path(argv[i + 1]) for i, a in enumerate(argv) if a == "--sym"]
    sym = Symbols(syms or [Path(__file__).resolve().parent.parent / "analysis" / "main_68k.sym"])
    walk = Walk(folder)
    events = timeline(walk, prog, sym)
    lines = [h for h in walk.header[:4]]
    lines.append("# tick frame seconds kind what (tools/walkline.py timeline)")
    for t, f, s, kind, what in events:
        lines.append(f"{t}\t{f}\t{s:.2f}\t{kind}\t{what}")
    counts: dict[str, int] = {}
    for e in events:
        counts[e[3]] = counts.get(e[3], 0) + 1
    last = walk.lines[-1]
    lines.append("# " + ", ".join(f"{k} {n}" for k, n in sorted(counts.items())))
    lines.append(f"# {len(walk.lines)} lines; last: tick {last.tick}, frame {last.frame}, {last.time - walk.t0:.2f} s, "
                 f"records taken {last.spawned}, score {last.score}; {walk.end[2:]}")
    text = "\n".join(lines) + "\n"
    if "--out" in argv:
        Path(argv[argv.index("--out") + 1]).write_text(text)
        print(lines[-2])
        print(lines[-1])
    else:
        sys.stdout.write(text)
    return 0


def pace_rows(walk: Walk, window: float) -> list[dict]:
    rows = []
    cur = None
    prev = walk.lines[0]
    for ln in walk.lines[1:]:
        w = int((prev.time - walk.t0) // window)
        if cur is None or cur["w"] != w:
            cur = {"w": w, "ticks": 0, "passes": 0, "frames": 0, "lag": 0, "busy": [], "objs": [], "projs": [], "from": ln.tick}
            rows.append(cur)
        frames = ln.frame - prev.frame
        cur["ticks"] += 1
        cur["passes"] += 1 + ln.lag
        cur["lag"] += ln.lag
        cur["frames"] += frames
        cur["to"] = ln.tick
        cur["busy"].append(1 - ln.idle * 50 / ((ln.time - prev.time) * 10_000_000))
        cur["objs"].append(ln.nobj)
        cur["projs"].append(ln.nproj)
        prev = ln
    return rows


def cmd_pace(argv: list[str]) -> int:
    walk = Walk(Path(argv[0]))
    window = float(argv[argv.index("--window") + 1]) if "--window" in argv else 5.0
    rows = pace_rows(walk, window)
    print(f"# {walk.folder.name}: logic ticks a second by {window:g} s window from line 0 (the arcade keeps 28.72 when every tick takes two frames)")
    print("# seconds  ticks  ticks/s  frames/tick  lag passes  busy share mean/max  objects mean/max  projectiles max")
    for r in rows:
        secs = r["frames"] / FPS
        busy = r["busy"] or [0]
        print(f"{r['w'] * window:5.0f}-{(r['w'] + 1) * window:<4.0f} {r['from']:5d}-{r['to']:<5d} {r['ticks'] / secs:6.2f}  "
              f"{r['frames'] / r['ticks']:5.2f}  {r['lag']:4d}  {sum(busy) / len(busy):5.2f} / {max(busy):4.2f}  "
              f"{sum(r['objs']) / len(r['objs']):5.1f} / {max(r['objs']):2d}  {max(r['projs']):2d}")
    ticks = sum(r["ticks"] for r in rows)
    frames = sum(r["frames"] for r in rows)
    lag = sum(r["lag"] for r in rows)
    print(f"# whole walk: {ticks} ticks in {frames} frames ({frames / FPS:.1f} s): {ticks / (frames / FPS):.2f} ticks a second, "
          f"{frames / ticks:.3f} frames a tick, {lag} lag passes ({100 * lag / ticks:.1f} % of the ticks)")
    return 0


CMP_SKIP = (r" f \d+ t [\d.]+ lg \d+ id \d+ ", r" pt [0-9a-f]{8} ", r" ck [0-9a-f.]+ ", r" eb \d+ ")


def cmd_cmp(argv: list[str]) -> int:
    a, b = Walk(Path(argv[0])), Walk(Path(argv[1]))
    n = int(argv[argv.index("--ticks") + 1]) + 1 if "--ticks" in argv else min(len(a.lines), len(b.lines))
    n = min(n, len(a.lines), len(b.lines))

    def norm(text: str) -> str:
        for pat in CMP_SKIP:
            text = re.sub(pat, " ", text)
        return text

    names = ["head", "camera", "RoboCop", "game", "objects", "projectiles", "his shots", "solids", "sounds", "events"]
    diff = []
    for x, y in zip(a.lines[:n], b.lines[:n]):
        if norm(x.text) != norm(y.text):
            secs = [names[i] for i, (p, q) in enumerate(zip(norm(x.text).split(" | "), norm(y.text).split(" | "))) if p != q]
            diff.append((x.tick, secs))
    print(f"lines 0-{n - 1} of {a.folder.name} and {b.folder.name}: {n - len(diff)} equal, {len(diff)} differ"
          + (f" (the first at tick {diff[0][0]}: {', '.join(diff[0][1])})" if diff else ""))
    for label, get in (("frame offset", lambda l: l.frame), ("lag passes", lambda l: l.lag), ("score", lambda l: l.score),
                       ("clock", lambda l: l.clock + "." + str(l.clock_frames)), ("ENEMY bar leftover", lambda l: l.enemy_bar)):
        va, vb = [get(l) for l in a.lines[:n]], [get(l) for l in b.lines[:n]]
        if label in ("frame offset", "score"):
            d = sorted({y - x for x, y in zip(va, vb)})
            print(f"  {label} (second - first): {d[0]}" + (f" to {d[-1]} ({len(d)} values)" if len(d) > 1 else " at every line"))
        elif label == "lag passes":
            print(f"  lag passes: {sum(va)} and {sum(vb)}")
        else:
            same = sum(1 for x, y in zip(va, vb) if x == y)
            print(f"  {label}: equal at {same} of {n} lines" + ("" if same == n else f" ({va[0]} and {vb[0]} at line 0)"))
    ka = [(k, c, pc) for f, t, k, c, pc in a.sound if 0 <= k < n]
    kb = [(k, c, pc) for f, t, k, c, pc in b.sound if 0 <= k < n]
    print(f"  sound commands (tick, command, requester): {len(ka)} and {len(kb)}, " + ("equal" if ka == kb else "different"))
    for t, secs in diff[:12]:
        print(f"  tick {t}: {', '.join(secs)}")
    return 1 if diff else 0


def cmd_start(argv: list[str]) -> int:
    folder = Path(argv[0])
    to = int(argv[argv.index("--to") + 1]) if "--to" in argv else 40
    rows = []
    for text in (folder / "frames.txt").read_text().splitlines():
        if text.startswith("#"):
            continue
        p = text.split()
        if int(p[2]) > to:
            break
        rows.append({"frame": int(p[0]), "time": float(p[1]), "tick": int(p[2]), "v1": int(p[3]), "snap": p[4],
                     "step": int(p[5]), "script": p[6], "objs": int(p[7]), "snd": p[8] if len(p) > 8 else ""})
    print("# frames  what  (ticks: the walk's lines; -1 before line 0, -2 before the round's set-up)")
    i = 0
    while i < len(rows):
        j = i
        changing = rows[i]["snap"] != "="
        if changing:
            # a run of frames that change (gaps of one held frame allowed when they alternate)
            while j + 1 < len(rows) and (rows[j + 1]["snap"] != "=" or (j + 2 < len(rows) and rows[j + 2]["snap"] != "=")):
                j += 1
            n = sum(1 for r in rows[i:j + 1] if r["snap"] != "=")
            what = f"{n} pictures in {j - i + 1} frames"
        else:
            while j + 1 < len(rows) and rows[j + 1]["snap"] == "=":
                j += 1
            what = "the picture holds"
        snd = " ".join(f"${s} at {r['frame']}" for r in rows[i:j + 1] for s in r["snd"].split(",") if s)
        ticks = sorted({r["tick"] for r in rows[i:j + 1]})
        print(f"{rows[i]['frame']:6d}-{rows[j]['frame']:<6d} {what}; ticks {ticks[0]} to {ticks[-1]}" + (f"; sounds {snd}" if snd else ""))
        i = j + 1
    first = next((r for r in rows if r["tick"] >= 0), None)
    if first:
        setup = next((r for r in rows if r["tick"] >= -1), rows[0])
        print(f"# line 0 at frame {first['frame'] - 1}; the round's set-up from frame {setup['frame'] - 1}")
    return 0


def main(argv: list[str]) -> int:
    cmds = {"timeline": cmd_timeline, "pace": cmd_pace, "cmp": cmd_cmp, "start": cmd_start}
    if len(argv) < 3 or argv[1] not in cmds:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    return cmds[argv[1]](argv[2:])


if __name__ == "__main__":
    sys.exit(main(sys.argv))
