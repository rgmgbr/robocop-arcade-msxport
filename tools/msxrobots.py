#!/usr/bin/env python3
"""The ED-sized robots of maps 5-7 as previews (LK67): their frames at the scales asked, in their map's own colours
and with the sets of other maps reused, with each set's cost in VRAM and ROM banks.

The arcade (V: tools/enemy_frames.py on maincpu.bin; the dossiers F11, F12 and docs/FULL_PORT_PLAN.md 8.8):
- $2A (map 6, v2) and $2D (map 5's boss) share one frame set (the same 8 records, $3B174-$3B65C): a side view with
  its gun built in, palette 1. $2C is ED-209 (8 frames, palette 1) with its gun drawn apart ($3AC0E, 3 frames, at
  $BE06's place by body frame: tools/msxed209.py). $25 (map 7) is ED-209 with a missile pod (8 frames, palette 1)
  and ED-209's gun.
- Palette 1 differs by map (8.6): map 7's equals map 1's (ED-209's blue-grey), map 6's entries 8-15 are olive,
  map 5's its own. The colours come from each map's level-start dump (make stagepal STAGE=N); the dossier's
  unknown 6 (a dump at map 6's fight) is still open.

The MSX (as tools/msxed209.py converts map 1's ED-209 at ED_SCALE 0.8): each frame drawn as obj_draw draws it,
scaled about its anchor (tools/msxenemies.py scaled), each arcade colour matched by the user's rule (tools/look67.py)
to its map's palette (tools/m27.py PALETTES; map 1's STAGE1_PAL with the default grade, as msxed209.py), never on
entry 0 or 15. The reused sets: map 1's ED-209 (stage 1's entries) for $2C and map 5's $2D (map 5's entries) for
$2A, shown in map 6's palette as they are ("as is") and through a 16-entry table applied while loading ("remapped":
each source entry to the map 6 entry that costs its pixels' map 6 colours least).

Costs (V by count; the bank sums I: each blob padded so that no row crosses a bank's end): a frame's VRAM is its
opaque box at an even width, 4 bpp; ROM is one facing's 8 frames (+ the gun's 3 for $2C and $25), both facings
for $2A (it turns at every stomp: F11 5).

Writes <out>/robots6.png (map 6: $2A v2 and $2C v2 at 80 % and 2/3, own colours and the reused sets),
robots7_25.png ($25 at 80 % and 100 %), robots5_2d.png ($2D at 80 % and 100 %) and robots.txt (every set's colour
shift and cost). With --snaps <dir> (the dossiers' captures, build/dossier) MAME's frames are shown beside them.

usage: msxrobots.py <set.zip> <maincpu.bin> <mame dir (frame/, stagepal5-7/)> <out dir> [--snaps DIR]
"""
from __future__ import annotations

import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import look67  # noqa: E402
import m27  # noqa: E402
from enemy_frames import frame_set  # noqa: E402
from levelmap import palette  # noqa: E402
from msxenemies import picture, scaled  # noqa: E402
from msxgrade import DEFAULT as GRADE_DEFAULT, grade_pal  # noqa: E402
from msxlevel import STAGE1_PAL  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

GUNS = 0x3AC0E          # ED-209's gun records (tools/msxed209.py)
GUN_AT = 0xBE06         # the gun's place from the anchor by body frame
ROBOTS = {              # name: (type, map, gun drawn apart)
    "2a": (0x2A, 6, False), "2c": (0x2C, 6, True), "25": (0x25, 7, True), "2d": (0x2D, 5, False)}
SNAPS = {"6": ["F11_map6/w2/snap/t00320.png", "F11_map6/w2/snap/t01000.png"],
         "7": ["F12_map7/run6/snap/robocop/0017.png", "F12_map7/run6/snap/robocop/0013.png"]}


class Maps:
    """Each map's arcade colours (its dump) and MSX palette (0-255 RGB, and its match target)."""

    def __init__(self, mame: Path):
        self.arc, self.msx, self.target = {}, {}, {}
        for n, d in ((1, "frame"), (5, "stagepal5"), (6, "stagepal6"), (7, "stagepal7")):
            self.arc[n] = palette((mame / d / "frame_pal.bin").read_bytes(),
                                  (mame / d / "frame_palx.bin").read_bytes()).astype(np.int64)
            if n == 1:
                raw = m27.to_bytes(m27.parse(STAGE1_PAL))
                self.msx[n] = look67.pal_raw(raw)
                self.target[n] = look67.pal_raw(grade_pal(raw, GRADE_DEFAULT))     # (stage 1: as shown)
            else:
                self.msx[n] = self.target[n] = look67.pal_text(m27.PALETTES[n])


def compose(parts):
    """Pictures (pens, ax, ay, dx, dy) placed with their anchors at (dx, dy): (pens, ax, ay) of the union."""
    x0 = min(dx - ax for p, ax, ay, dx, dy in parts)
    y0 = min(dy - ay for p, ax, ay, dx, dy in parts)
    x1 = max(dx - ax + p.shape[1] for p, ax, ay, dx, dy in parts)
    y1 = max(dy - ay + p.shape[0] for p, ax, ay, dx, dy in parts)
    out = np.zeros((y1 - y0, x1 - x0), np.uint8)
    for p, ax, ay, dx, dy in parts:
        x, y = dx - ax - x0, dy - ay - y0
        m = p > 0
        out[y:y + p.shape[0], x:x + p.shape[1]][m] = p[m]
    return out, -x0, -y0


class Robot:
    def __init__(self, name, prog, cells, maps):
        self.typ, self.map, self.gun = ROBOTS[name]
        self.name, self.prog, self.cells, self.maps = name, prog, cells, maps
        L = lambda a: struct.unpack_from(">I", prog, a)[0]
        W = lambda a: struct.unpack_from(">h", prog, a)[0]
        self.bodies = [picture(prog, at, False, cells, 1) for at in frame_set(prog, self.typ)]
        self.guns = [picture(prog, L(GUNS + 4 * k), False, cells, 1) for k in range(3)] if self.gun else []
        self.gun_at = [(W(GUN_AT + 4 * f), W(GUN_AT + 4 * f + 2)) for f in range(8)]

    def frames(self, s, arc):
        """The pictures at scale s (virtual pens), scaled with the colours arc: 8 bodies, then the guns."""
        return [scaled(img, ax, ay, s, arc) for img, ax, ay in self.bodies + self.guns]

    def shown(self, f, s, arc):
        """Body frame f (0-7) with gun frame 1 at its place, at scale s: (pens, ax, ay)."""
        fr = self.frames(s, arc)
        parts = [fr[f] + (0, 0)]
        if self.gun:
            gx, gy = self.gun_at[f]
            parts.append(fr[8] + (int(round(gx * s)), int(round(gy * s))))
        return compose(parts)


def entries_of(arc, target, allowed=range(1, 15)):
    """Each virtual pen's entry (the objects' 256 pens)."""
    return look67.match(arc[256:512], target, allowed)


def remap(pens, src_map, dst_arc, dst_target):
    """A load-time table from a source set's entries to map 6's: each source entry to the entry that costs its
    pixels' destination colours least (pens: the pictures' virtual pens, src_map: their source entries)."""
    table = np.arange(16)
    for e in range(1, 16):
        sel = [p[src_map[p] == e] for p in pens]
        v = np.concatenate([x[x > 0] for x in sel]) if sel else np.array([], int)
        if not len(v):
            continue
        cnt = np.bincount(v, minlength=256)
        used = np.nonzero(cnt)[0]
        c = look67.cost(dst_arc[256 + used], dst_target[1:15]) * cnt[used][:, None]
        table[e] = 1 + int(c.sum(0).argmin())
    return table


def costs(robot, s, arc, facings=1):
    """(average frame bytes, largest frame bytes, the set's bytes, its banks) at scale s, one facing or two."""
    fr = robot.frames(s, arc)
    b = [look67.vram_bytes(p) for p, _, _ in fr]
    body = b[:8]
    total = sum(b) * facings
    banks = sum(math.ceil(sum(b) / look67.BANK * 1.0) for _ in range(facings))
    return dict(avg=int(np.mean(body)), max=max(body), total=total, banks=banks, gun=sum(b[8:]))


def main(argv):
    snaps = None
    if "--snaps" in argv:
        i = argv.index("--snaps")
        snaps = Path(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    if len(argv) != 5:
        sys.exit(__doc__.rsplit("usage: ", 1)[1])
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    maps = Maps(Path(argv[3]))
    out = Path(argv[4])
    out.mkdir(parents=True, exist_ok=True)
    rep = []
    R = {n: Robot(n, prog, cells, maps) for n in ROBOTS}
    rep.append(f"$2D's frame records are $2A's: {frame_set(prog, 0x2D) == frame_set(prog, 0x2A)}; "
               f"palette 1 of map 7 equals map 1's: {bool((maps.arc[7][272:288] == maps.arc[1][272:288]).all())}; "
               f"$BE06 frame 1 (the gun's place): {R['2c'].gun_at[0]}")
    ent = {n: entries_of(maps.arc[n], maps.target[n]) for n in (1, 5, 6, 7)}

    def own_panel(robot, s, mp, f=0):
        pens, ax, ay = robot.shown(f, s, maps.arc[mp])
        e = np.where(pens > 0, ent[mp][pens], 0)
        sh = look67.pixel_shift(maps.arc[mp][256 + pens.astype(int)], maps.msx[mp][e], pens > 0)
        return look67.rgb(e, maps.msx[mp]), sh

    def arc_panel(robot, mp, f=0):
        pens, ax, ay = robot.shown(f, 1.0, maps.arc[mp])
        return look67.arc_rgb(pens, maps.arc[mp])

    def snap_row(key):
        if not snaps:
            return []
        return [(f"MAME {Path(p).parent.parent.name if 'robocop' in p else ''}{Path(p).name}",
                 Image.open(snaps / p)) for p in SNAPS[key] if (snaps / p).exists()]

    # map 6: $2A v2 and $2C v2
    rows = []
    rep.append("\n== map 6: $2A v2 and $2C v2 (map 6's palette (a); palette 1 from stagepal6's level-start dump)")
    for name, src_map in (("2a", 5), ("2c", 1)):
        rb = R[name]
        for f in (0, 2):
            row = [(f"${name.upper()} f{f + 1} arcade 100 %", arc_panel(rb, 6, f))]
            for s, tag in ((0.8, "80 %"), (2 / 3, "2/3")):
                im, sh = own_panel(rb, s, 6, f)
                row.append((f"own {tag}", im))
                if f == 0:
                    rep.append(f"${name.upper()} own colours {tag}: {sh['text']}")
            # the reused set at 80 %: its source map's entries shown in map 6's palette, as is and remapped
            pens_src = [p for p, _, _ in rb.frames(0.8, maps.arc[src_map])]
            table = remap(pens_src, ent[src_map], maps.arc[6], maps.target[6])
            pens, ax, ay = rb.shown(f, 0.8, maps.arc[src_map])
            e_src = np.where(pens > 0, ent[src_map][pens], 0)
            for tag, e in (("as is", e_src), ("remapped", np.where(e_src > 0, table[e_src], 0))):
                row.append((f"map {src_map}'s set {tag}", look67.rgb(e, maps.msx[6])))
                if f == 0:
                    sh = look67.pixel_shift(maps.arc[6][256 + pens.astype(int)], maps.msx[6][e], pens > 0)
                    rep.append(f"${name.upper()} with map {src_map}'s set {tag} (80 %): {sh['text']}"
                               + (f"; table {dict((int(k), int(v)) for k, v in enumerate(table) if k and v != k)}"
                                  if tag == "remapped" else ""))
            rows.append(row)
    rows.append(snap_row("6"))
    for name in ("2a", "2c"):
        for s, tag in ((0.8, "80 %"), (2 / 3, "2/3")):
            c = costs(R[name], s, maps.arc[6], 2 if name == "2a" else 1)
            rep.append(f"cost ${name.upper()} {tag}: a frame {c['avg']} B on average, {c['max']} B the largest; "
                       f"{'both facings' if name == '2a' else 'one facing'} {c['total']} B"
                       f"{' (the gun ' + str(c['gun']) + ' B)' if c['gun'] else ''}: {c['banks']} banks")
    look67.sheet(rows, 2, "Map 6's robots: $2A v2, $2C v2 (MSX at the scale shown on the MSX, all x2)").save(
        out / "robots6.png")

    # map 7: $25; map 5: $2D
    for name, mp, fname, key in (("25", 7, "robots7_25.png", "7"), ("2d", 5, "robots5_2d.png", None)):
        rb = R[name]
        rep.append(f"\n== map {mp}: ${name.upper()} (map {mp}'s palette {m27.PALETTES[mp]})")
        rows = []
        for f in (0, 4):
            row = [(f"${name.upper()} f{f + 1} arcade 100 %", arc_panel(rb, mp, f))]
            for s, tag in ((1.0, "100 %"), (0.8, "80 %")):
                im, sh = own_panel(rb, s, mp, f)
                row.append((f"MSX {tag}", im))
                if f == 0:
                    rep.append(f"${name.upper()} {tag}: {sh['text']}")
            rows.append(row)
        if key:
            rows.append(snap_row(key))
        for s, tag in ((1.0, "100 %"), (0.8, "80 %")):
            c = costs(rb, s, maps.arc[mp])
            rep.append(f"cost ${name.upper()} {tag}: a frame {c['avg']} B on average, {c['max']} B the largest; one "
                       f"facing {c['total']} B{' (the gun ' + str(c['gun']) + ' B)' if c['gun'] else ''}: "
                       f"{c['banks']} banks")
        if name == "2d":        # its dark greens: the pens of palette 1 whose hue is green
            arc1 = maps.arc[5][272:288]
            lab_ = look67.lab(arc1.astype(float))
            greens = [k for k in range(1, 16) if lab_[k, 1] < -4 and abs(lab_[k, 1]) > abs(lab_[k, 2]) * 0.5]
            for k in greens:
                e = ent[5][16 + k]
                rep.append(f"$2D's green pen {k}: {tuple(int(v) for v in arc1[k])} -> entry {e} "
                           f"{m27.PALETTES[5].split()[e]} ({tuple(int(v) for v in maps.msx[5][e])})")
        if name == "2d":        # a fight palette: one of map 5's free entries (8, 10) given to $2D at the boss point
            pens, ax, ay = rb.shown(0, 0.8, maps.arc[5])
            best = []
            for slot in (8, 10):
                for c in range(512):
                    trial = maps.msx[5].copy()
                    trial[slot] = [(c >> 6) * 255 // 7, ((c >> 3) & 7) * 255 // 7, (c & 7) * 255 // 7]
                    e = np.where(pens > 0, entries_of(maps.arc[5], trial)[pens], 0)
                    sh = look67.pixel_shift(maps.arc[5][256 + pens.astype(int)], trial[e], pens > 0)
                    best.append((sh["grotesque"], sh["mean"], slot, f"{c >> 6}{(c >> 3) & 7}{c & 7}", e, trial, sh))
            best.sort(key=lambda b: (b[0], b[1]))
            g, mean, slot, code, e, trial, sh = best[0]
            rep.append(f"$2D 80 % with entry {slot} = {code} in the fight (instead of "
                       f"{m27.PALETTES[5].split()[slot]}): {sh['text']}")
            for b in best[1:4]:
                rep.append(f"   next: entry {b[2]} = {b[3]}: mean dE {b[1]:.1f}, grotesque {b[0]:.1f} %")
            rows.append([(f"$2D f1 MSX 80 % with entry {slot} = {code} in the fight", look67.rgb(e, trial))])
        look67.sheet(rows, 2, f"Map {mp}'s ${name.upper()} (MSX at the scale shown on the MSX, all x2)").save(out / fname)
    (out / "robots.txt").write_text("\n".join(rep) + "\n")
    print("\n".join(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
