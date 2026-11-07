#!/usr/bin/env python3
"""Reads build/mame/player/player.txt (tools/mameplayer.lua) and prints RoboCop's record whenever
the inputs, state or frames shown change: position, camera, the record's main fields and the frames
on screen (the logged sprite entries matched against his frame table, tools/robocop_frames.py).

usage: playerlog.py [player.txt] [first frame] [last frame]    (run from the repository's root)
"""
import sys
sys.path.insert(0, "tools")
from robocop_frames import frames
prog = open("build/arcade/maincpu.bin", "rb").read()
frs = frames(prog)
sig = {}
for f in frs:
    sig.setdefault(tuple(sorted(c for c, *_ in f["pieces"])), f["n"])
def ident(codes):
    """Split the list's codes into frames, greedily."""
    out, rest = [], list(codes)
    while rest:
        best = None
        for key, n in sig.items():
            if all(rest.count(c) >= key.count(c) for c in set(key)) and (best is None or len(key) > len(best[0])):
                best = (key, n)
        if not best: out.append("?" + ",".join(f"{c:x}" for c in rest)); break
        out.append(f"{best[1]:02x}")
        for c in best[0]: rest.remove(c)
    return out
prev = None
src = sys.argv[1] if len(sys.argv) > 1 else "build/mame/player/player.txt"
lo = int(sys.argv[2]) if len(sys.argv) > 2 else 0
hi = int(sys.argv[3]) if len(sys.argv) > 3 else 1 << 30
for line in open(src):
    if line.startswith("#"): continue
    parts_ = line.split(" | ")
    if len(parts_) == 5:
        head, rec, hit, cam, lst = parts_
    else:
        head, rec, cam, lst = parts_
        hit = "000000000000"
    fr, held = head.split()
    if not lo <= int(fr) <= hi:
        continue
    r = bytes.fromhex(rec); c = bytes.fromhex(cam); h = bytes.fromhex(hit)
    st = r[0x0c]; x = r[4] << 8 | r[5]; xf = r[6] << 8 | r[7]; y = r[8] << 8 | r[9]; yf = r[10] << 8 | r[11]
    camx = c[4] << 8 | c[5]; camy = c[6] << 8 | c[7]
    parts = lst.split()
    codes = [int(e.split(":")[1], 16) for e in parts[1:]]
    ys = [int(e.split(":")[0], 16) for e in parts[1:]]
    flip = any(int(e.split(":")[0], 16) & 0x2000 for e in parts[1:])
    shown = ident(codes)
    key = (held, st, tuple(shown), r[0x10], r[0x11])
    vals = f"3c6 {h[0]:02x} x {x:4d}.{xf>>8:02x} y {y:4d}.{yf>>8:02x} cam {camx:4d},{camy:3d} st {st} f236 {r[2]:02x} f237 {r[3]:02x} d244 {r[0x10]} a245 {r[0x11]} sp246 {r[0x12]} w247 {r[0x13]:02x} am248 {r[0x14]:02x} t24a {r[0x16]:02x}{r[0x17]:02x} c24c {r[0x18]:02x} v254 {r[0x20]:02x}{r[0x21]:02x} 256 {r[0x22]:02x}{r[0x23]:02x} 258 {r[0x24]:02x}{r[0x25]:02x} 25a {r[0x26]:02x}{r[0x27]:02x} 252 {r[0x1e]:02x}"
    if key != prev or int(fr) % 8 == 0 and held != "-":
        print(f"{fr:>5} {held:4} {vals} | {' '.join(shown)}{' M' if flip else ''}")
    prev = key
