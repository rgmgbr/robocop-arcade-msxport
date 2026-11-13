#!/usr/bin/env python3
"""Reads a trace of tools/mametick.lua (one line a machine frame) as logic ticks and answers the
questions the truth sheets ask of it.

A tick is one execution of task_19 (the trace's second column); of the frames that share a tick the
last one is kept (the state once the tick's tasks are done), with the sound requests of all of them,
RoboCop's lowest energy among them (the script rewrites it every frame) and the knock-back request
$FFB3C7 if any of them had it.

usage: ticktrace.py <trace.txt> <command> [arguments]
  summary                 ticks, frames a tick, a line every 100 ticks
  births                  each object's first sight (tick, slot, fields)
  energies                the energy at first sight by type and variant (not dying)
  events [to]             score changes with what died or broke that tick, RoboCop's losses, and the
                          sound requests by PC and code
  slot <k> <from> <to>    one object slot as runs of equal state (action, frame, flags, speeds)
  solids <from> <to>      the solids (crates, pickups) whenever one changes
  shots <from> <to>       RoboCop's shots and the targets' energies, tick by tick
  proj <from> <to>        the enemies' projectiles: their starts and ends
  grenades                every type $1E object: start, speeds, landing, end, points and his loss

Object fields are named by the arcade's offsets (docs/ARCADE_ANALYSIS.md): +$12 frame, +$13 palette,
+$14 facing, +$16 dying, +$17 energy, +$18 action, +$19 its phase, +$1A/+$1B and +$1C/+$1D its
counters, +$1E gun, +$27 hit class, +$28 draw list, +$29 drawn, +$2B flash, +$2C in the air, +$2D wall.
"""
from __future__ import annotations

import sys
from collections import Counter, defaultdict


class Obj:
    def __init__(self, b: bytes):
        self.b = b
        self.type, self.var = b[0], b[1]
        self.x = int.from_bytes(b[2:4], "big")
        self.y = int.from_bytes(b[6:8], "big")
        self.xf = int.from_bytes(b[2:6], "big") / 65536
        self.yf = int.from_bytes(b[6:10], "big") / 65536
        self.vx = int.from_bytes(b[0xA:0xE], "big", signed=True) / 65536
        self.vy = int.from_bytes(b[0xE:0x12], "big", signed=True) / 65536
        self.fr, self.pal, self.face, self.dying, self.en = b[0x12], b[0x13], b[0x14], b[0x16], b[0x17]
        self.act, self.ph, self.gun = b[0x18], b[0x19], b[0x1E]
        self.c27, self.lst, self.drawn, self.flash, self.air, self.wall = (b[0x27], b[0x28], b[0x29], b[0x2B],
                                                                         b[0x2C], b[0x2D])
        self.bounce = int.from_bytes(b[0x32:0x36], "big", signed=True) / 65536

    def text(self) -> str:
        b = self.b
        return (f"{self.type:02x}v{self.var} ({self.xf:.2f},{self.yf:.2f}) v({self.vx:g},{self.vy:g}) f{self.fr}"
                f" p{self.pal} fc{self.face} d{self.dying} e{self.en} a{self.act:02x}/{self.ph}"
                f" t{b[0x1A]:02x}{b[0x1B]:02x}/{b[0x1C]:02x}{b[0x1D]:02x} g{self.gun} c27={self.c27:x} l{self.lst}"
                f" dr{self.drawn} fl{self.flash} air{self.air} w{self.wall} s{b[0x2E]}")


def read(path: str) -> list[dict]:
    out: list[dict] = []
    last = None
    for line in open(path):
        if line.startswith("#"):
            continue
        parts = line.rstrip("\n").split(" | ")
        h = parts[0].split()
        f, tick, held = int(h[0]), int(h[1]), h[2]
        snd = parts[8].split() if len(parts) > 8 else []
        keep = out.pop() if tick == last else None
        last = tick
        r = parts[2].split()

        def table(s: str) -> dict[int, bytes]:
            t = {}
            for item in s.split():
                k, _, hx = item.partition(":")
                t[int(k)] = bytes.fromhex(hx)
            return t

        d = dict(f=f, tick=tick, held=held, cam=tuple(int(v) for v in parts[1].split()), x=int(r[0]), y=int(r[1]),
                 st=int(r[2]), en=int(r[3]), wp=int(r[4]), am=int(r[5], 16), sh_n=int(r[6]), b236=int(r[7], 16),
                 b3c6=int(r[8], 16), b3c7=int(r[9], 16), b54f=int(r[10], 16), b3ca=int(r[11], 16),
                 score=int(parts[3]), frames=1, snd=snd,
                 objs={k: Obj(b) for k, b in table(parts[4]).items()}, sol=table(parts[5]), prj=table(parts[6]),
                 sh=table(parts[7]))
        if keep:
            d["snd"] = keep["snd"] + snd
            d["frames"] = keep["frames"] + 1
            d["f"] = keep["f"]
            d["en"] = min(d["en"], keep["en"])
            if keep["b3c7"] and not d["b3c7"]:
                d["b3c7"] = keep["b3c7"]
        out.append(d)
    return out


def summary(T: list[dict]) -> None:
    print(len(T), "ticks; frames a tick:", Counter(t["frames"] for t in T).most_common(6))
    for i in range(0, len(T), 100):
        t = T[i]
        print(i, "f", t["f"], "cam", t["cam"], "robo", t["x"], t["y"], "st", t["st"], "wp", t["wp"], f"{t['am']:02x}",
              "score", t["score"], "objs", " ".join(f"{o.type:02x}" for o in t["objs"].values()))


def births(T: list[dict]) -> None:
    prev: dict[int, Obj] = {}
    for i, t in enumerate(T):
        for k, o in t["objs"].items():
            p = prev.get(k)
            if (p is None or p.type != o.type or (p.dying and not o.dying)) and o.type != 0x0E:
                print(f"{i:5d} f{t['f']:5d} cam{t['cam']} robo({t['x']},{t['y']}) slot {k:2d}: {o.text()}")
        prev = t["objs"]


def energies(T: list[dict]) -> None:
    seen: dict[tuple[int, int], set[int]] = defaultdict(set)
    prev: dict[int, Obj] = {}
    for t in T:
        for k, o in t["objs"].items():
            p = prev.get(k)
            if (p is None or p.type != o.type) and not o.dying and o.type not in (0x0E, 0x06, 0x0A, 0x0B, 0x19, 0x1E):
                seen[(o.type, o.var)].add(o.en)
        prev = t["objs"]
    print(" ".join(f"{t:02x}v{v}:{sorted(e)}" for (t, v), e in sorted(seen.items())))


def events(T: list[dict], lim: int) -> None:
    prev = T[0]
    snd: Counter = Counter()
    first: dict[str, int] = {}
    print("== score changes")
    for i, t in enumerate(T[1:lim], 1):
        for s in t["snd"]:
            snd[s] += 1
            first.setdefault(s, i)
        if t["score"] != prev["score"]:
            why = []
            for k, o in t["objs"].items():
                p = prev["objs"].get(k)
                if o.dying and (p is None or not p.dying or p.type != o.type):
                    why.append(f"{(p.type if p else o.type):02x}v{o.var} dies e{p.en if p else '?'}->0 at ({o.x},{o.y})")
            for k, p in prev["objs"].items():
                if k not in t["objs"] and not p.dying and p.type not in (0x0E, 0x06):
                    why.append(f"{p.type:02x} gone")
            for k, b in t["sol"].items():
                pb = prev["sol"].get(k)
                if pb is None or pb[1] != b[1] or (b[0] ^ pb[0]) & 0x20:
                    why.append(f"solid {k}: type {pb[1] if pb else None}->{b[1]} flags {pb[0] if pb else 0:02x}->{b[0]:02x}")
            for k, pb in prev["sol"].items():
                if k not in t["sol"]:
                    why.append(f"solid {k} type {pb[1]} gone")
            print(f"  tick {i} f{t['f']}: +{t['score'] - prev['score']} ({'; '.join(why) or '?'}) wp{t['wp']}"
                  f" snd {' '.join(t['snd'])}")
        prev = t
    print("== RoboCop's losses (his energy is rewritten to 56 every frame)")
    for i, t in enumerate(T[1:lim], 1):
        if t["en"] != 56:
            print(f"  tick {i} f{t['f']}: energy {t['en']} (-{56 - t['en']}) st {t['st']} b3c7 {t['b3c7']:02x}"
                  f" at ({t['x']},{t['y']}) snd {' '.join(t['snd'])}")
    print("== sound requests (pc:code, count, first tick)")
    for s, n in sorted(snd.items(), key=lambda kv: (kv[0].split(":")[1], kv[0])):
        print(f"  {s} x{n} first {first[s]}")


def slot(T: list[dict], k: int, a: int, b: int) -> None:
    run: list | None = None

    def flush() -> None:
        if run:
            print(f"  ticks {run[1]}-{run[2]} ({run[2] - run[1] + 1}): {run[0]}  x {run[3]:.1f}->{run[4]:.1f}"
                  f" y {run[5]:.1f}->{run[6]:.1f} | robo {run[7]}")

    for i in range(a, min(b, len(T))):
        t = T[i]
        o = t["objs"].get(k)
        key = None if o is None else (f"{o.type:02x}v{o.var} act {o.act:02x} fr {o.fr} dr{o.drawn} c27={o.c27:x}"
                                      f" v({o.vx:g},{o.vy:g}) fc{o.face} d{o.dying} e{o.en} air{o.air} w{o.wall}")
        if run and key == run[0]:
            run[2] = i
            run[4] = o.xf if o else 0
            run[6] = o.yf if o else 0
        else:
            flush()
            run = [key, i, i, o.xf if o else 0, o.xf if o else 0, o.yf if o else 0, o.yf if o else 0,
                   f"({t['x']},{t['y']}) st{t['st']} snd {' '.join(t['snd'])}"]
    flush()


def solids(T: list[dict], a: int, b: int) -> None:
    last = None
    for i in range(a, min(b, len(T))):
        t = T[i]
        s = " ".join(f"{k}:fl{v[0]:02x} t{v[1]:X} ({int.from_bytes(v[2:4], 'big')},{int.from_bytes(v[6:8], 'big')})"
                     f" ->{v[10]:02x} near{v[11]} hits{v[12]} flash{v[17]} timer{int.from_bytes(v[18:20], 'big'):04x}"
                     for k, v in t["sol"].items())
        key = " ".join(f"{k}:{v[0]:02x}{v[1]:02x}{v[11]}{v[12]}{v[17]}" for k, v in t["sol"].items())
        if key != last:
            print(f"{i} robo({t['x']},{t['y']}) st{t['st']} b236={t['b236']:02x} b3c6={t['b3c6']:02x} wp{t['wp']} | {s}"
                  f" | {' '.join(t['snd'])}")
        last = key


def shots(T: list[dict], a: int, b: int) -> None:
    for i in range(a, min(b, len(T))):
        t = T[i]
        sh = " ".join(f"{k}:{v[0]:02x} w{v[1]} ({int.from_bytes(v[2:4], 'big')},{int.from_bytes(v[6:8], 'big')})"
                      f" d{v[10]} age{v[12]} st{v[14]}" for k, v in t["sh"].items())
        en = " ".join(f"{k}:{o.type:02x}e{o.en}{'D' if o.dying else ''}@{o.x},{o.y}/2a={o.b[0x2A]}"
                      for k, o in t["objs"].items() if o.type in (0x01, 0x2B, 0x09, 0x11, 0x05, 0x1D, 0x03, 0x02))
        print(f"{i} robo({t['x']},{t['y']}) wp{t['wp']} am{t['am']:02x} n{t['sh_n']} sc{t['score']} | {sh} | {en}"
              f" | {' '.join(t['snd'])}")


def proj(T: list[dict], a: int, b: int) -> None:
    prev = T[a - 1]["prj"] if a > 0 else {}
    for i in range(a, min(b, len(T))):
        t = T[i]
        for k, v in t["prj"].items():
            sx, sy = int.from_bytes(v[0x18:0x1A], "big"), int.from_bytes(v[0x1A:0x1C], "big")
            p = prev.get(k)
            if p is None or int.from_bytes(p[0x20:0x22], "big") > int.from_bytes(v[0x20:0x22], "big"):
                vx = int.from_bytes(v[0xA:0xE], "big", signed=True) / 65536
                vy = int.from_bytes(v[0xE:0x12], "big", signed=True) / 65536
                print(f"  tick {i}: projectile {k} type {v[0]} from ({sx},{sy}) direction {v[0x16]} speed {v[0x17]}"
                      f" v({vx:.3f},{vy:.3f}) robo({t['x']},{t['y']}) snd {' '.join(t['snd'])}")
        for k, v in prev.items():
            if k not in t["prj"]:
                print(f"  tick {i}: projectile {k} type {v[0]} gone, last ({int.from_bytes(v[2:4], 'big')},"
                      f"{int.from_bytes(v[6:8], 'big')}) cam{t['cam']} his energy {t['en']}")
        prev = t["prj"]


def grenades(T: list[dict]) -> None:
    live: dict[int, dict] = {}
    for i, t in enumerate(T):
        for k, o in t["objs"].items():
            if o.type != 0x1E:
                continue
            g = live.get(k)
            if g is None or g["done"]:
                g = live[k] = dict(born=i, x0=o.xf, y0=o.yf, land=None, done=False, robo=(t["x"], t["y"]),
                                   vx=int.from_bytes(o.b[0x38:0x3C], "big", signed=True) / 65536,
                                   vy=int.from_bytes(o.b[0x3C:0x40], "big", signed=True) / 65536)
            if o.b[0x43] and g["land"] is None:
                g["land"] = (i, round(o.xf, 1), round(o.yf, 1))
            if o.dying and "end" not in g:
                g["end"] = (i, round(o.xf, 1), round(o.yf, 1), "roll %d" % o.b[0x43],
                            "points %d" % (t["score"] - T[i - 1]["score"]), "his loss %d" % (56 - t["en"]))
            g["last"] = i
        for k, g in live.items():
            if not g["done"] and g.get("last", i) < i:
                g["done"] = True
                print(f"born {g['born']} at ({g['x0']:.1f},{g['y0']:.1f}) v({g['vx']:.3f},{g['vy']:.2f}) robo{g['robo']}"
                      f" | lands {g['land']} | ends {g.get('end')} | gone {i}")


def main(argv: list[str]) -> int:
    if len(argv) < 3:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    T = read(argv[1])
    cmd, args = argv[2], [int(a) for a in argv[3:]]
    if cmd == "summary":
        summary(T)
    elif cmd == "births":
        births(T)
    elif cmd == "energies":
        energies(T)
    elif cmd == "events":
        events(T, args[0] if args else len(T))
    elif cmd == "slot":
        slot(T, *args)
    elif cmd == "solids":
        solids(T, *args)
    elif cmd == "shots":
        shots(T, *args)
    elif cmd == "proj":
        proj(T, *args)
    elif cmd == "grenades":
        grenades(T)
    else:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
