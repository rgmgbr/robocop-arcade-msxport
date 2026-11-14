#!/usr/bin/env python3
"""Reads a trace of tools/mameobjtrace.lua (one line a machine frame) and prints one line a logic tick:
RoboCop, the camera, and the objects of the chosen types with their fields decoded.

A tick is a frame in which a chosen object's age (+$24, task_19's count) changed, or, with none of
them alive, RoboCop's record did. Fields printed for an object (the arcade's offsets):

  s<slot> t<type> x y (integers; .f the 16.16 fraction's top byte) v<vx>,<vy> fr<+$12> p<+$13> f<+$14>
  d<+$16> e<+$17> a<+$18>.<+$19> n<+$1A/+$1B> c<+$1C/+$1D> g<+$1E> 23=<+$23> 27=<+$27> 28=<+$28>
  29=<+$29> 2b=<+$2B> 2c=<+$2C> 2d=<+$2D> 2e=<+$2E> 30=<+$30> 31=<+$31> b<+$32 (16.16)> 36=<+$36>
  38.. <+$38-+$47 hex> age<+$24>

usage: objtrace.py <trace.txt> [--types 03,04] [--from F] [--to F] [--frames] [--proj] [--shots] [--snd snd.txt]
       --frames prints every machine frame (no tick filter); --proj adds the enemies' projectiles
       (type, x, y, vx, vy); --shots RoboCop's shots; --snd merges the sound requests (frame, PC, code)
"""
from __future__ import annotations

import sys


def s32(b: bytes) -> float:
    return int.from_bytes(b, "big", signed=True) / 65536


def u16(b: bytes, o: int) -> int:
    return int.from_bytes(b[o:o + 2], "big")


def obj_text(k: int, b: bytes) -> str:
    return (f"s{k} t{b[0]:02x} {u16(b, 2)}.{b[4]:02x} {u16(b, 6)}.{b[8]:02x} v{s32(b[0xa:0xe]):+.4g},{s32(b[0xe:0x12]):+.4g}"
            f" fr{b[0x12]} p{b[0x13]} f{b[0x14]} d{b[0x16]} e{b[0x17]} a{b[0x18]}.{b[0x19]} n{b[0x1a]:02x}{b[0x1b]:02x}"
            f" c{b[0x1c]:02x}{b[0x1d]:02x} g{b[0x1e]} 23={b[0x23]:02x} 27={b[0x27]} 28={b[0x28]} 29={b[0x29]} 2b={b[0x2b]}"
            f" 2c={b[0x2c]} 2d={b[0x2d]} 2e={b[0x2e]} 30={b[0x30]} 31={b[0x31]:02x} b{s32(b[0x32:0x36]):+.4g} 36={b[0x36]}"
            f" 38..{b[0x38:0x48].hex()} age{u16(b, 0x24)}")


def parse(line: str) -> dict:
    head, p, g, o, j, s = [x.strip() for x in line.split("|")]
    h = head.split()
    rec = bytes.fromhex(p.split()[1])
    gg = g.split()
    objs = {}
    for part in o.split()[1:]:
        k, hx = part.split(":")
        objs[int(k)] = bytes.fromhex(hx)
    proj = {}
    for part in j.split()[1:]:
        k, hx = part.split(":")
        proj[int(k)] = bytes.fromhex(hx)
    shots = {}
    for part in s.split()[1:]:
        k, hx = part.split(":")
        shots[int(k)] = bytes.fromhex(hx)
    return {"f": int(h[1]), "k": int(h[3]), "cam": (int(h[5]), int(h[6])), "scr": (int(h[8]), int(h[9])),
            "e": int(h[11]), "held": h[13], "rec": rec, "g": bytes.fromhex(gg[1]), "score": gg[2],
            "shake": int(gg[3], 16), "play": int(gg[4], 16), "pair": int(gg[5], 16), "objs": objs, "proj": proj,
            "shots": shots}


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__.strip().splitlines()[-4], file=sys.stderr)
        return 2
    types, lo, hi, every, want_proj, want_shots, snd = None, 0, 10 ** 9, False, False, False, None
    i = 2
    while i < len(argv):
        a = argv[i]
        if a == "--types":
            types = {int(t, 16) for t in argv[i + 1].split(",")}; i += 1
        elif a == "--from":
            lo = int(argv[i + 1]); i += 1
        elif a == "--to":
            hi = int(argv[i + 1]); i += 1
        elif a == "--frames":
            every = True
        elif a == "--proj":
            want_proj = True
        elif a == "--shots":
            want_shots = True
        elif a == "--snd":
            snd = argv[i + 1]; i += 1
        i += 1
    sounds: dict[int, list[str]] = {}
    if snd:
        for line in open(snd):
            f, pc, code = line.split()
            sounds.setdefault(int(f), []).append(f"${code.upper()}@{pc.upper()}")
    last_key, tick = None, 0
    pending: list[str] = []
    for line in open(argv[1]):
        if not line.startswith("F "):
            continue
        r = parse(line)
        if r["f"] in sounds:
            pending += sounds[r["f"]]
        chosen = {k: b for k, b in r["objs"].items() if types is None or b[0] in types}
        key = tuple((k, u16(b, 0x24)) for k, b in sorted(chosen.items())) or (r["rec"],)
        if not every and key == last_key:
            continue
        last_key = key
        tick += 1
        if not lo <= r["f"] <= hi:
            pending = []
            continue
        rec = r["rec"]
        x, y = u16(rec, 4), u16(rec, 8)                 # $FFB238, $FFB23C
        robo = (f"robo {x}.{rec[6]:02x} {y} st{rec[0xc]} fl{rec[2]:02x} dir{rec[0x10]} aim{rec[0x11]} w{rec[0x13]}"
                f" 25c={rec[0x28]} 54f? g{r['g'].hex()} sc{r['score']} sh{r['shake']} pid{r['pair']}")
        print(f"F{r['f']} T{tick} cam {r['cam'][0]},{r['cam'][1]} scr {r['scr'][0]},{r['scr'][1]} e{r['e']} {r['held']} {robo}"
              + (" SND " + " ".join(pending) if pending else ""))
        pending = []
        for k, b in sorted(chosen.items()):
            print("   " + obj_text(k, b))
        if want_proj:
            for k, b in sorted(r["proj"].items()):
                print(f"   J{k} t{b[0]} st{b[1]} {u16(b, 2)}.{b[4]:02x} {u16(b, 6)}.{b[8]:02x} v{s32(b[0xa:0xe]):+.4g},{s32(b[0xe:0x12]):+.4g}"
                      f" dir{b[0x16]} sp{b[0x17]} rest {b[0x12:0x16].hex()} {b[0x18:0x28].hex()}")
        if want_shots:
            for k, b in sorted(r["shots"].items()):
                print(f"   S{k} fl{b[0]:02x} w{b[1]} {u16(b, 2)} {u16(b, 6)} aim{b[0xa]} age{u16(b, 0xc)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
