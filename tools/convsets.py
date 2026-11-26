#!/usr/bin/env python3
"""Which conversions each map shows, and the digests that freeze stage 1's (stdlib only: the checks,
tools/mkrom.py and the unit tests share it).

The converters write two sets of pictures into build/conv:
- stage 1's (ST1), in build/conv itself: RoboCop, the enemies (the blob ENE, both facings), the gunman
  up high's atlas, the crates' explosion, the grenade, the motorcycle. Frozen: its files' digests are
  tests/data/stage1_conv.sha256 (tests/test_stage1_frozen.py).
- maps 2-7's (M27), in build/conv/m27 (tools/m27.py: option A with red; `make m27`): RoboCop's whole
  set for the checks and his delta for the ROM, the enemies in one facing (the blob EN2), the atlas in
  the object palettes 10 and 8, the explosion, the grenade, and the motorcycle (its own conversion since
  map 2's look, the rider in olive as the arcade's: tools/msxbike.py --m27 --own).
ED-209 and the HUD are stage 1's in every map.

A map's scenery: stage 1's is build/conv/stage1; a map of BUILT is build/conv/m27/stage<N>, under its own
palette (`make m27level STAGE=N`); the other maps are still build/conv/stage<N>, converted under stage
1's palette, and show stage 1's set until their own step (docs/FULL_PORT_PLAN.md 3.1: map by map).

usage: convsets.py files <conv dir> <map>          the files that map shows
       convsets.py sha <conv dir> [name ...]       digests (stage 1's frozen files by default)
       convsets.py check <conv dir> <digest file>  compares; exit 1 and the names that differ
"""
from __future__ import annotations

import ast
import hashlib
import struct
import sys
import zipfile
from pathlib import Path

ST1, M27 = "st1", "m27"
TX_EDGE = (0, 1, 0)     # the texts' edge (READY?, PLAYER 1 and GAME OVER draw it in entry 11; 3-bit R, G, B):
                        # map 1's dark green before its palette R3 (cf3a), frozen: msx/far4.asm x_tx_on shows it
                        # on every map (tools/mkrom.py pal_tx; tools/gate/palseq.py)


def tx_edge_pair() -> bytes:
    """TX_EDGE as a V9938 palette pair (R << 4 | B, G), ungraded."""
    r, g, b = TX_EDGE
    return bytes(((r << 4) | b, g))
MAPS = (1, 2, 3, 4, 5, 6, 7)
BUILT = (2, 4, 3, 5, 6, 7)       # the maps the build shows under their own palette with maps 2-7's set: each
                        # map's step adds its number here, with the ROM's wiring
SETS = {
    ST1: {"dir": "", "robocop": "robocop_spr.npz", "enemies": "enemies_spr.npz", "enemies_format": "ENE",
          "field": {10: "field.npz"}, "boom": "boom.npz", "gren": "gren.npz", "bike": "bike.npz"},
    M27: {"dir": "m27", "robocop": "robocop_spr.npz", "enemies": "enemies2.npz", "enemies_format": "EN2",
          "field": {10: "field.npz", 8: "field8.npz"}, "boom": "boom.npz", "gren": "gren.npz", "bike": "bike.npz",
          "taker": "taker.npz"},
}
SHARED = {"ed209": "ed209.npz", "hud": "hud.bin"}       # every map's, in stage 1's folder
# The ROM's files of each set, by the role the engine gives them (the blobs' names are the ROM step's).
ROM = {
    ST1: {"robocop": "robocop_spr.bin", "enemies": "enemies_spr.bin", "field": {10: "field.bin"},
          "boom": "boom.bin", "gren": "gren.bin", "bike": "bike.bin"},
    M27: {"robocop_delta": "m27/robocop_delta.bin", "enemies": "m27/enemies2.bin",
          "field": {10: "m27/field.bin", 8: "m27/field8.bin"}, "boom": "m27/boom.bin", "gren": "m27/gren.bin",
          "bike": "m27/bike.bin"},
}
# Stage 1's converter outputs, frozen byte for byte (their previews, .png, are not part of the ROM).
STAGE1_FILES = (
    "robocop_spr.bin", "robocop_spr.inc", "robocop_spr.npz",
    "enemies_spr.bin", "enemies_spr.inc", "enemies_spr.npz",
    "field.bin", "field.inc", "field_tab.inc", "field.npz",
    "boom.bin", "boom.inc", "boom.npz",
    "gren.bin", "gren.inc", "gren.npz",
    "bike.bin", "bike_tab.inc", "bike.npz",
    "ed209.bin", "ed209.inc", "ed209_tab.inc", "ed209.npz",
    "hud.bin", "hud.inc",
    "stage1.til", "stage1.map", "stage1.pal", "stage1.show.pal", "stage1.v58", "stage1.anim", "stage1.anim58",
    "stage1.crates", "stage1.gnd",
)


def set_of(n: int) -> str:
    """The set map n shows in the build."""
    if n not in MAPS:
        raise ValueError(f"map {n}")
    return M27 if n in BUILT else ST1


def files(conv: Path, n: int, name: str | None = None) -> dict:
    """The files map n shows: its set's name, its scenery's prefix (.til, .map, .pal, ...), the
    pictures' .npz by role (field: by object palette), ED-209's and the HUD's. name: another set's
    (a negative control: a map judged with the set it does not show)."""
    if name is None:
        name = set_of(n)
    elif name not in SETS:
        raise ValueError(f"set {name}")
    s = SETS[name]
    d = Path(conv) / s["dir"]
    out = {"set": name, "stage": d / f"stage{n}", "enemies_format": s["enemies_format"],
           "field": {p: d / f for p, f in s["field"].items()}}
    for role in ("robocop", "enemies", "boom", "gren", "bike"):
        out[role] = d / s[role]
    if "taker" in s:                    # (the hostage taker drawn by the VDP: maps 2-7's set, F5's b2)
        out["taker"] = d / s["taker"]
    for role, f in SHARED.items():
        out[role] = Path(conv) / f
    return out


def npy_arrays(path: Path) -> dict:
    """An .npz file's arrays without numpy: {name: (dtype string, shape, data bytes)}."""
    out = {}
    with zipfile.ZipFile(path) as z:
        for member in z.namelist():
            raw = z.read(member)
            if raw[:6] != b"\x93NUMPY":
                raise ValueError(f"{path}: {member} is not an array")
            if raw[6] == 1:
                (hlen,), at = struct.unpack_from("<H", raw, 8), 10
            else:
                (hlen,), at = struct.unpack_from("<I", raw, 8), 12
            head = ast.literal_eval(raw[at:at + hlen].decode("latin-1"))
            if head.get("fortran_order"):
                raise ValueError(f"{path}: {member} in Fortran order")
            out[member[:-4] if member.endswith(".npy") else member] = (head["descr"], tuple(head["shape"]), raw[at + hlen:])
    return out


def digest(path: Path) -> str:
    """A file's SHA-256; an .npz file's by its arrays (their names, types, shapes and bytes, in name
    order), whatever its compression or its members' dates."""
    path = Path(path)
    h = hashlib.sha256()
    if path.suffix != ".npz":
        h.update(path.read_bytes())
        return h.hexdigest()
    for name, (descr, shape, data) in sorted(npy_arrays(path).items()):
        h.update(f"{name}\0{descr}\0{shape}\0".encode())
        h.update(data)
    return h.hexdigest()


def read_digests(path: Path) -> list[tuple[str, str]]:
    """A digest file's lines: [(digest, name)] (# starts a comment)."""
    out = []
    for line in Path(path).read_text().splitlines():
        line = line.split("#", 1)[0].split()
        if len(line) == 2:
            out.append((line[0], line[1]))
    return out


def differing(conv: Path, digests) -> list[str]:
    """The names whose file is missing or does not have its digest."""
    bad = []
    for want, name in digests:
        p = Path(conv) / name
        if not p.exists():
            bad.append(f"{name} (missing)")
        elif digest(p) != want:
            bad.append(name)
    return bad


def main(argv: list[str]) -> int:
    if len(argv) == 4 and argv[1] == "files":
        for role, v in files(Path(argv[2]), int(argv[3])).items():
            print(f"{role}: " + (", ".join(f"{k}: {p}" for k, p in v.items()) if isinstance(v, dict) else str(v)))
        return 0
    if len(argv) >= 3 and argv[1] == "sha":
        for name in argv[3:] or STAGE1_FILES:
            print(f"{digest(Path(argv[2]) / name)}  {name}")
        return 0
    if len(argv) == 4 and argv[1] == "check":
        digests = read_digests(Path(argv[3]))
        bad = differing(Path(argv[2]), digests)
        print(f"{len(digests) - len(bad)} of {len(digests)} files as their digests" + (": NOT " + ", ".join(bad) if bad else ""))
        return 1 if bad else 0
    print("\n".join(__doc__.strip().splitlines()[-3:]), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
