#!/usr/bin/env python3
"""Maps 6 and 7's smaller pieces as previews (LK67): the lifts' cage, the ceiling laser $18, the homing missile $26
and its launch flash, the kidnapper $27 and the president $28, each in its map's colours, with its cost.

The arcade (V: REA lift_draw $1955A, tools/enemy_frames.py on maincpu.bin; the dossiers F11 4, F12 4):
- The cage: lift_frames[1] ($196D4), drawn for maps 6-7's lifts: a mask of tall pieces (bit k: piece k is 4 cells
  high), palette 14 ($E000), then $4C4 (4 high) at dx 0, $4C8 (4 high) at dx -16, $4C2 and $4C3 at dy +64: 32 x 80.
- $18: frame 1 the emitter (16 x 16), frames 2-5 the beam (16 x 112); its pieces carry palette 4 themselves (not
  15), so the records' +$13 = 10 does not change them.
- $26: 32 frames of 16 x 16 (16 directions, two flames), palette 4; the launch flash: the 4 records at $3ACF0,
  $3ACFE, $3AD0C, $3AD1A ($3ACE0's table).
- $27: 7 frames in palette 2; $28: 9 frames in palette 5 (map 7's own palettes 2 and 5, from its level-start dump).

The MSX (option A for the cage, F11/F12's techniques for the rest), each arcade colour matched by the user's rule
(tools/look67.py) to the map's palette (tools/m27.py PALETTES, map 6 (a) and (b), map 7 (a)), entries 1-14:
- the cage and $18 as VDP pictures (LMMM TIMP), $27 as a VDP actor (the $03 taker's machinery): VRAM and ROM bytes;
- $26, its flash and $28 in hardware sprites (mode 2): 16 x 16 boxes on a 16-px grid from the picture's left
  edge, one colour a line a layer, two layers giving A, B and A|B (the OR colour). Each box line takes the fewest
  layers that show it exactly (1, 2 by an OR pair, else one per colour); the sprites a line are the sum over its
  boxes. "2 layers" is the picture cut to two layers a box (each pixel the nearest of A, B, A|B): its lost pixels.

Writes <out>/cage67.png, laser18.png, missile26.png, actors27_28.png and props67.txt. With --snaps <dir> (the
dossiers' captures, build/dossier) MAME's frames are shown beside them.

usage: msxprops67.py <set.zip> <maincpu.bin> <mame dir (stagepal6/, stagepal7/)> <out dir> [--snaps DIR]
"""
from __future__ import annotations

import math
import struct
import sys
from itertools import combinations_with_replacement
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import look67  # noqa: E402
import m27  # noqa: E402
from enemy_frames import entries, frame_set, pieces, render  # noqa: E402
from levelmap import palette  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

CAGE = [(0x1000, 0, 0, 0x4C4, 14), (0x1000, 0, -16, 0x4C8, 14), (0, 64, 0, 0x4C2, 14), (0, 64, -16, 0x4C3, 14)]
FLASH26 = (0x3ACF0, 0x3ACFE, 0x3AD0C, 0x3AD1A)
SNAPS = {"cage": ["F11_map6/w1/snap/t00200.png"], "26": ["F12_map7/run6/snap/robocop/0013.png"],
         "27": ["F12_map7/run6/snap/robocop/0072.png", "F12_map7/run6/snap/robocop/0076.png"]}


def frame_pens(prog, cells, at, opal=15, facing=False):
    """A frame record's virtual pens (palette x 16 + pen) and its anchor."""
    pens, pals, left, top = render(entries(pieces(prog, at), facing, opal), cells)
    return np.where(pens > 0, pals.astype(np.int64) * 16 + pens, 0), -left, -top


def layers(ent: np.ndarray):
    """Sprite mode 2's cost of a picture of entries: (the sprites on its busiest line exactly, that line, the
    2-layer cut's picture, its lost pixels, the most sprites a line in the cut)."""
    h, w = ent.shape
    cols = math.ceil(w / 16)
    pad = np.zeros((h, cols * 16), ent.dtype)
    pad[:, :w] = ent
    exact = np.zeros(h, int)
    cut = np.zeros_like(pad)
    two = np.zeros(h, int)
    lost = 0
    for c in range(cols):
        for y in range(h):
            row = pad[y, 16 * c:16 * c + 16]
            s = sorted(set(row[row > 0].tolist()))
            if not s:
                continue
            if len(s) == 1:
                exact[y] += 1
                two[y] += 1
                cut[y, 16 * c:16 * c + 16] = row
                continue
            ok = any(set(s) <= {a, b, a | b} for a, b in combinations_with_replacement(range(1, 16), 2))
            exact[y] += 2 if ok else len(s)
            two[y] += 2
            best = None
            for a, b in combinations_with_replacement(s + [x for x in range(1, 16) if x not in s], 2):
                shows = np.array([a, b, a | b])
                miss = sum(int(v not in shows) for v in row[row > 0])
                if best is None or miss < best[0]:
                    best = (miss, shows)
                if miss == 0:
                    break
            lost += best[0]
            m = row > 0
            out = row.copy()
            out[m] = [v if v in best[1] else best[1][0] for v in row[m]]
            cut[y, 16 * c:16 * c + 16] = out
    return int(exact.max()), int(exact.argmax()), cut[:, :w], lost, int(two.max())


class Map:
    def __init__(self, mame: Path, n: int, text: str | None = None):
        d = mame / f"stagepal{n}"
        self.arc = palette((d / "frame_pal.bin").read_bytes(), (d / "frame_palx.bin").read_bytes()).astype(np.int64)
        self.msx = look67.pal_text(text or m27.PALETTES[n])
        self.ent = look67.match(self.arc[256:512], self.msx)

    def convert(self, pens):
        """(entries, the arcade's RGB, the MSX's RGB, the shift report) of a picture of virtual pens."""
        e = np.where(pens > 0, self.ent[pens], 0)
        sh = look67.pixel_shift(self.arc[256 + pens], self.msx[e], pens > 0)
        return e, look67.arc_rgb(pens, self.arc), look67.rgb(e, self.msx), sh


def strip(pics, gap=2):
    """Pictures side by side on one baseline (their bottoms aligned)."""
    h = max(p.shape[0] for p in pics)
    w = sum(p.shape[1] + gap for p in pics)
    out = np.zeros((h, w, 3), np.uint8)
    out[:] = (40, 40, 48)
    x = 0
    for p in pics:
        out[h - p.shape[0]:, x:x + p.shape[1]] = p
        x += p.shape[1] + gap
    return out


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
    mame, out = Path(argv[3]), Path(argv[4])
    out.mkdir(parents=True, exist_ok=True)
    m6a, m6b, m7 = Map(mame, 6), Map(mame, 6, m27.OPTIONS[6]), Map(mame, 7)
    rep = []

    def snap_row(key):
        if not snaps:
            return []
        return [(f"MAME {p.split('/')[0]} {Path(p).name}", Image.open(snaps / p))
                for p in SNAPS[key] if (snaps / p).exists()]

    # the cage
    pens, pals, left, top = render(CAGE, cells)
    cage = np.where(pens > 0, pals.astype(np.int64) * 16 + pens, 0)
    row = []
    for name, mp in (("map 6 (a)", m6a), ("map 6 (b)", m6b), ("map 7 (a)", m7)):
        e, a, s, sh = mp.convert(cage)
        row += [(f"{name} arcade", a), ("MSX", s)]
        rep.append(f"cage {cage.shape[1]} x {cage.shape[0]}, {name}: {sh['text']}")
    rep.append(f"cage cost: {look67.vram_bytes(cage)} B of VRAM and of ROM (one picture: the VDP copies it; no "
               f"mirrored copy needed, the arcade draws it unmirrored)")
    look67.sheet([row, snap_row("cage")], 2, "Maps 6-7's lift cage (option A: a VDP picture), x2").save(out / "cage67.png")

    # the laser $18 (map 6's colours; map 7 has 9 of them too)
    fs = frame_set(prog, 0x18)
    rows = []
    for name, mp in (("map 6 (a)", m6a), ("map 7 (a)", m7)):
        arcs, msxs = [], []
        for k, at in enumerate(fs):
            p, ax, ay = frame_pens(prog, cells, at, 10)
            e, a, s, sh = mp.convert(p)
            arcs.append(a)
            msxs.append(s)
            if k in (0, 1):
                rep.append(f"$18 {name} frame {k + 1} ({p.shape[1]} x {p.shape[0]}): {sh['text']}")
        rows.append([(f"$18 {name}: arcade f1-f5", strip(arcs)), ("MSX f1-f5", strip(msxs))])
    beam = [look67.vram_bytes(frame_pens(prog, cells, at, 10)[0]) for at in fs]
    rep.append(f"$18 cost: the emitter {beam[0]} B, the beam's 4 frames {sum(beam[1:])} B of VRAM and of ROM, "
               f"+ a beam's background cache {max(beam[1:])} B")
    look67.sheet(rows, 2, "The ceiling laser $18 (VDP pictures), x2").save(out / "laser18.png")

    # the missile $26 and its launch flash (map 7), two layers of sprites
    fs = frame_set(prog, 0x26)
    arcs, msxs, cuts = [], [], []
    worst = (0, 0)
    lost = total = 0
    shs, boxes = [], []
    for k, at in enumerate(list(fs) + list(FLASH26)):
        p, ax, ay = frame_pens(prog, cells, at)
        e, a, s, sh = m7.convert(p)
        shs.append(sh["mean"])
        ex, _, cut, lo, two = layers(e)
        worst = max(worst, (ex, k))
        lost += lo
        total += int((e > 0).sum())
        arcs.append(a)
        msxs.append(s)
        cuts.append(look67.rgb(cut, m7.msx))
        boxes.append(math.ceil(e.shape[1] / 16) * math.ceil(e.shape[0] / 16))
        if k == 0:
            rep.append(f"$26 frame 1: {sh['text']}")
    rep.append(f"$26 + flash ({len(fs)} + {len(FLASH26)} frames): mean dE {np.mean(shs):.1f} over the frames; exact "
               f"sprites a line at most {worst[0]} (frame {worst[1] + 1}); in 2 layers a box {100 * lost / total:.1f} % "
               f"of the pixels change; ROM (2 layers a box, 32 B of pattern + 16 of colours a layer; I: 9 of the 16 "
               f"directions stored, the others mirrored) {(18 * boxes[0] + sum(boxes[32:])) * 2 * 48} B "
               f"({boxes[0]} box a missile frame, {sum(boxes[32:])} in the flash's 4)")
    rows = [[("$26 arcade (dirs 1-16, flame A)", strip(arcs[:16]))], [("MSX exact colours", strip(msxs[:16]))],
            [("MSX 2 layers", strip(cuts[:16]))], [("flame B arcade", strip(arcs[16:32])), ("2 layers", strip(cuts[16:32]))],
            [("launch flash arcade", strip(arcs[32:])), ("2 layers", strip(cuts[32:]))], snap_row("26")]
    look67.sheet(rows, 3, "The homing missile $26 and its launch flash (sprites, 2 layers), x3").save(out / "missile26.png")

    # the kidnapper $27 (a VDP actor) and the president $28 (sprites)
    rows = []
    for typ, how in ((0x27, "VDP actor"), (0x28, "sprites")):
        arcs, msxs, cuts = [], [], []
        vram, shs, ex_max, lost, total, two_max = 0, [], (0, 0), 0, 0, 0
        for k, at in enumerate(frame_set(prog, typ)):
            p, ax, ay = frame_pens(prog, cells, at)
            e, a, s, sh = m7.convert(p)
            arcs.append(a)
            msxs.append(s)
            shs.append(sh["mean"])
            vram += look67.vram_bytes(e)
            if k == 0:
                rep.append(f"${typ:02X} frame 1 ({p.shape[1]} x {p.shape[0]}): {sh['text']}")
            if typ == 0x28:
                ex, _, cut, lo, two = layers(e)
                ex_max = max(ex_max, (ex, k))
                two_max = max(two_max, two)
                lost += lo
                total += int((e > 0).sum())
                cuts.append(look67.rgb(cut, m7.msx))
        rows.append([(f"${typ:02X} arcade f1-f{len(arcs)}", strip(arcs))])
        rows.append([(f"MSX ({how})", strip(msxs))] + ([("MSX 2 layers a box", strip(cuts))] if cuts else []))
        if typ == 0x27:
            rep.append(f"$27 cost: {len(arcs)} frames {vram} B of VRAM and of ROM in one facing (x2 both), "
                       f"mean dE {np.mean(shs):.1f}")
        else:
            rep.append(f"$28: exact sprites a line at most {ex_max[0]} (frame {ex_max[1] + 1}); in 2 layers a box at "
                       f"most {two_max} a line, {100 * lost / total:.1f} % of the pixels change; mean dE "
                       f"{np.mean(shs):.1f}; ROM about {len(arcs)} x {two_max} x 48 B patterns and colours = "
                       f"{len(arcs) * two_max * 2 * 48} B in both facings (I: as EN2's records)")
    # the president's blue suit: one of map 7's free entries (8, 10) given to the pair from the boss point on
    pics = [frame_pens(prog, cells, at)[0] for typ in (0x27, 0x28) for at in frame_set(prog, typ)]
    allp = np.concatenate([p[p > 0] for p in pics])
    trials = []
    for slot in (8, 10):
        for c in range(512):
            trial = m7.msx.copy()
            trial[slot] = [(c >> 6) * 255 // 7, ((c >> 3) & 7) * 255 // 7, (c & 7) * 255 // 7]
            ent = look67.match(m7.arc[256:512], trial)
            sh = look67.pixel_shift(m7.arc[256 + allp][None], trial[ent[allp]][None], np.ones((1, len(allp)), bool))
            trials.append((round(sh["grotesque"], 1), sh["mean"], slot, f"{c >> 6}{(c >> 3) & 7}{c & 7}", sh, ent, trial))
    trials.sort(key=lambda b: (b[0], b[1]))
    base = look67.pixel_shift(m7.arc[256 + allp][None], m7.msx[m7.ent[allp]][None], np.ones((1, len(allp)), bool))
    rep.append(f"$27 + $28 in map 7 (a): {base['text']}")
    g, mean, slot, code, sh, ent, trial = trials[0]
    rep.append(f"$27 + $28 with entry {slot} = {code} from the boss point (instead of {m27.PALETTES[7].split()[slot]}): "
               f"{sh['text']}")
    for b in trials[1:4]:
        rep.append(f"   next: entry {b[2]} = {b[3]}: mean dE {b[1]:.1f}, grotesque {b[0]:.1f} %")
    p28 = [frame_pens(prog, cells, at)[0] for at in frame_set(prog, 0x28)]
    rows.append([(f"$28 with entry {slot} = {code} in the fight", strip([look67.rgb(np.where(p > 0, ent[p], 0), trial)
                                                                       for p in p28]))])
    rows.append(snap_row("27"))
    look67.sheet(rows, 2, "Map 7: the kidnapper $27 (VDP actor) and the president $28 (sprites), x2").save(
        out / "actors27_28.png")
    (out / "props67.txt").write_text("\n".join(rep) + "\n")
    print("\n".join(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
