#!/usr/bin/env python3
"""The dome robot ($1C, maps 5-7) drawn into the play field by the VDP (F10f3; docs/dossiers/F10_map5.md, the F10f
notes): its 13 pictures at 1:1 in a map's colours, cut into 16-line slabs for LMMM TIMP, in msxtaker.py's and
msxbike.py's way.

The pictures (V: REA, robot_poses $16B0C, tools/obj_frames.py):
- poses 0-8: 32 x 32, object palette 13 (the body: 0 and 1 the walk, 2-8 the dome opening);
- the flames 9-12: 32 x 48, object palette 4 (robot_flame $12618: poses 9 + 0-3, drawn over the body, which keeps pose
  8, by draw_1c at the object's own place).
The robot is never mirrored: one facing is stored and drawn.

The colours: each arcade pen of the map's own frame palette (its stagepal<N> dump) goes to its nearest of the entries
a shared picture may use (tools/m27.py ALLOWED: never 0, transparent for TIMP, nor 15, the hit flash's green) by the
converters' distance: CIELAB, the hue weighted, a lightness guard (tools/msxenemies.py LIGHT_W, LIGHT_TOL); the flame
(palette 4) by palette 4's hand map (m27.MATCH_AS_PAL[4]: the fire's reds). It is the rule of F10c's preview
(build/msx/ROBOCOP_ARCADE_map5_1c_preview.png), so map 5's pictures are that preview's. Maps 6 and 7 are the same
pictures under their own palettes: the map is an argument (the arcade's frame palette and the map's .pal).

The slabs are packed in shelves into the two bands of msxbike.py (page 0's lines 0-31 and page 1's, VDP y 256-287, 256
wide: the lines the display never shows on maps 1 and 5), all 13 pictures at once: the engine loads them at the map's
start and its job copies slabs from there. The blob is one bank (8 KiB), msxtaker.py's set table at 8000h (set 0, the
data's offset 0400h, K 0, L = N = the slabs, then 8 bytes an entry: VDP x, y (word), width, height, first row in its
picture, the picture 1-13, its first column) and the slabs' bytes from 8400h (4 bits a pixel, the left one in the high
nibble, row by row, in the entries' order).

Writes <out>/robot<N>.bin (the blob RB<N>: also the pictures' table at 8100h, per picture 0-12 its width, height and
anchor x and y, the object's place inside the picture), robot<N>.inc (the offsets, as equates: no label, mkrom puts the
blobs' .inc files into rom.inc), robot<N>.npz (the entries of each picture, p0-p12, and
anchors [picture, ax, ay] for tools/checkframe.py), robot<N>.png (the arcade's and the MSX's pictures, x3), and prints
the slabs, the room, each pen's entry and the pictures' mean dE and swaps against the arcade's.

usage: msxrobot.py <set .zip> <maincpu.bin> <frame_pal.bin> <frame_palx.bin> <map's .pal> <out dir> <map 5-7>
       msxrobot.py --layer <robot<N>.npz> x y pose flame     the draw list the model makes (tools/checkframe.py)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import m27  # noqa: E402
import msxenemies as me  # noqa: E402
import obj_frames as of  # noqa: E402
from levelmap import palette  # noqa: E402
from msxbike import BANDS, BAND_H, SLAB_H, pack, shown_rgb, slabs_of  # noqa: E402
from msxlevel import LAB_W, lab  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

NPOSE = 9                        # poses 0-8: the body
NPIC = 13                        # + the flames 9-12
FLAME_PAL = 4
BANK = 8192
DATA = 0x400                     # the slabs' bytes (the table's offset, as msxtaker.py)
PICS = 0x100                     # the pictures' table (after the slabs' table: 6 + 8 x 28 = 230 bytes)
FLASH = 15                       # the hit flash's entry (every opaque pixel: msx/bikevdp.asm TNOT, TOR)


def colours(arc: np.ndarray, raw: bytes) -> np.ndarray:
    """Each arcade pen (16 x palette + pen of the sprite palettes) to its entry (F10c's preview rule)."""
    shown = shown_rgb(raw)
    la = lab(arc[256:512].astype(np.float64))
    lt = lab(shown.astype(np.float64))
    d = (((la[:, None, :] - lt[None]) ** 2) * LAB_W).sum(-1)
    d += me.LIGHT_W * np.maximum(0.0, np.abs(la[:, None, 0] - lt[None, :, 0]) - me.LIGHT_TOL) ** 2
    for e in range(16):
        if e not in m27.ALLOWED:
            d[:, e] = 1e9
    best = d.argmin(1)
    for pen, e in m27.MATCH_AS_PAL.get(FLAME_PAL, {}).items():
        best[16 * FLAME_PAL + pen] = e
    return best


def even(img: np.ndarray) -> np.ndarray:
    return np.pad(img, ((0, 0), (0, img.shape[1] % 2)))


def layer(z, x: int, y: int, pose: int, flame: int = 0, flash: bool = False) -> list:
    """The draw list of one robot at the object's world (x, y), as draw_1c does: [(world left, world top, entries)],
    the body (pose 0-8), then the flame (9-12, or 0 none) over it. flash: every opaque pixel the hit flash's."""
    anch = {int(k): (int(a), int(b)) for k, a, b in z["anchors"]}
    out = []
    for k in (pose,) + ((flame,) if flame else ()):
        ent = z[f"p{k}"]
        if flash:
            ent = np.where(ent > 0, FLASH, 0).astype(np.uint8)
        out.append((x - anch[k][0], y - anch[k][1], ent))
    return out


def blocks(rc: bytes, lab: dict, ram0: int = 0xC100) -> list[dict]:
    """The live robots of a dump's .ramc (RAM from ram0): msx/far23.asm's blocks RB_BLK + 40 k (en_type to en_land: a
    field is at its label less en_on, plus the block's address less 1), each with its en_on (RB_ON + k) set. The
    labels: the build's .labels and .far23.labels together. A dying robot (en_dead) is not drawn (I: F10f4's choice)."""
    off = {n: lab[n] - lab["en_on"] for n in ("en_x", "en_y", "en_frame", "en_dead", "en_f1e", "en_flash") if n in lab}
    out = []
    for k in range(lab["RB_TK"] - lab["RB_ON"]):
        if not rc[lab["RB_ON"] - ram0 + k]:
            continue
        b0 = lab["RB_BLK"] - ram0 + 40 * k - 1

        def f(n, w=1):
            return int.from_bytes(rc[b0 + off[n]:b0 + off[n] + w], "little") if n in off else 0
        out.append(dict(k=k, x=f("en_x", 2), y=f("en_y", 2), pose=f("en_frame") - 1, flame=f("en_f1e"),
                        dead=f("en_dead"), flash=bool(f("en_flash"))))
    return out


def compose(stage: np.ndarray, z, robots: list[dict], x0: int = 256, y0: int = 256) -> np.ndarray:
    """A copy of the stage (entries, map columns x rows) with each live robot drawn over it as draw_1c does: the
    body, then the flame over it; the map's origin at the world (x0, y0) (map 5: 256, 256). Clipped to the stage."""
    st = stage.copy()
    for r in robots:
        if r["dead"]:
            continue
        for left, top, ent in layer(z, r["x"], r["y"], r["pose"], r["flame"], r["flash"]):
            for yy in range(max(0, top - y0), min(st.shape[0], top - y0 + ent.shape[0])):
                for xx in range(max(0, left - x0), min(st.shape[1], left - x0 + ent.shape[1])):
                    c = ent[yy - (top - y0), xx - (left - x0)]
                    if c:
                        st[yy, xx] = c
    return st


def main(argv: list[str]) -> int:
    if len(argv) >= 2 and argv[1] == "--layer":
        z = np.load(argv[2])
        x, y, pose, flame = (int(v) for v in argv[3:7])
        for left, top, ent in layer(z, x, y, pose, flame):
            print(f"left {left} top {top} {ent.shape[1]}x{ent.shape[0]} opaque {int((ent > 0).sum())}")
        return 0
    if len(argv) != 8:
        print(__doc__.strip().splitlines()[-2].strip(), file=sys.stderr)
        return 2
    mapn = int(argv[7])
    if mapn not in (5, 6, 7):
        print("map 5, 6 or 7", file=sys.stderr)
        return 2
    m27.guard_out(argv[6])
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    arc = palette(Path(argv[3]).read_bytes(), Path(argv[4]).read_bytes()).reshape(-1, 3).astype(np.int32)
    raw = Path(argv[5]).read_bytes()
    m27.check_core(raw, argv[5])
    out = Path(argv[6])
    best = colours(arc, raw)
    shown = shown_rgb(raw)
    poses = of.poses(prog)
    assert len(poses) >= NPIC, f"robot_poses: {len(poses)} poses"
    pics, virt = [], []                     # per picture: its entries (even width), anchor; the arcade's pens
    for k in range(NPIC):
        r = of.render(poses[k], cells)
        assert r is not None, f"pose {k} empty"
        pens, pals, left, top = r
        v = np.where(pens > 0, pals.astype(np.int32) * 16 + pens, 0).astype(np.int32)
        want = (13, 4)[k >= NPOSE]
        assert set(np.unique(pals[pens > 0]).tolist()) <= {want}, f"pose {k}: palettes {np.unique(pals[pens > 0])}"
        v = even(v)
        ent = np.where(v > 0, best[np.maximum(v, 0)], 0).astype(np.uint8)
        assert ent.shape == ((32, 32) if k < NPOSE else (48, 32)), f"pose {k}: {ent.shape}"
        assert 0 <= -left < 256 and 0 <= -top < 256, f"pose {k}: anchor {-left}, {-top}"
        pics.append((ent, -left, -top))
        virt.append(v)
    # the slabs: every picture's, in 16-line shelves of the two bands
    uniq = [(k, *sl) for k in range(NPIC) for sl in slabs_of(pics[k][0])]      # (picture, r0, h, c0, w)
    place = pack([(w, h) for _k, _r, h, _c, w in uniq])
    assert all(by % 256 < BAND_H for _x, by in place)
    data = bytearray()
    ents = []
    for (k, r0, h, c0, w), (px, py) in zip(uniq, place):
        rows = pics[k][0][r0:r0 + h, c0:c0 + w]
        data += bytes(((rows[:, 0::2] << 4) | rows[:, 1::2]).astype(np.uint8).ravel())
        assert c0 + w <= 255 and r0 + h <= 255
        ents.append((px, py, w, h, r0, k + 1, c0))
    table = bytearray([0, DATA & 255, DATA >> 8, 0, len(uniq), len(ents)])
    for px, py, w, h, r0, k, c0 in ents:
        table += bytes([px, py & 255, py >> 8, w, h, r0, k, c0])
    assert len(table) <= PICS and PICS + 4 * NPIC <= DATA and DATA + len(data) <= BANK, f"{len(table)} B of table, {len(data)} B of slabs"
    bank = bytearray(BANK)
    bank[:len(table)] = table
    bank[DATA:DATA + len(data)] = data
    for k, (ent, ax, ay) in enumerate(pics):      # (the pictures' table, in the bank at PICS: 4 bytes a picture)
        bank[PICS + 4 * k:PICS + 4 * k + 4] = bytes([ent.shape[1], ent.shape[0], ax, ay])
    lines = [f"; generated by tools/msxrobot.py: map {mapn}'s dome robots' VDP pictures (the blob RB{mapn}; F10f3): offsets in",
             "; its bank (mapped at 8000h): the slabs' table (header 6 bytes, 8 bytes a slab), the pictures' table (per picture",
             "; 0-12, poses 0-8 and the flames 9-12: width, height, anchor x and y) and the slabs' bytes",
             f"RB{mapn}_PICS:  equ {PICS}",
             f"RB{mapn}_NPIC:  equ {NPIC}",
             f"RB{mapn}_SLABS: equ {len(uniq)}",
             f"RB{mapn}_DATA:  equ {DATA}"]
    out.mkdir(parents=True, exist_ok=True)
    (out / f"robot{mapn}.bin").write_bytes(bytes(bank))
    (out / f"robot{mapn}.inc").write_text("\n".join(lines) + "\n")
    # (F10f4) each picture's pieces for the drawing job (msx/rbjob.inc, FAR23): by picture 0-12 a pointer, then its
    # slabs' count and per slab its column and row in the picture, width, lines, VRAM x and line (0-31: page 0's line,
    # 128 + l: page 1's line 256 + l)
    pcs = [f"; generated by tools/msxrobot.py: map {mapn}'s dome robots' pictures as pieces for msx/rbjob.inc (F10f4): by",
           "; picture 0-12 (poses 0-8, the flames 9-12) its pieces' count, then each piece's dx, dy (in the picture), width,",
           "; lines, VRAM x and line (0-31 page 0's, 128 + l page 1's line 256 + l)",
           "rb_pcs:" + "".join(f"\n        dw rbp{k}" for k in range(NPIC))]
    for k in range(NPIC):
        mine = [(px, py, w, h, r0, c0) for px, py, w, h, r0, kk, c0 in ents if kk == k + 1]
        assert all(py < 32 or 256 <= py < 288 for _px, py, *_ in mine)
        pcs.append(f"rbp{k}:   db {len(mine)}")
        pcs += [f"        db {c0}, {r0}, {w}, {h}, {px}, {py if py < 256 else 128 + py - 256}" for px, py, w, h, r0, c0 in mine]
    (out / f"robot{mapn}_pcs.inc").write_text("\n".join(pcs) + "\n")
    np.savez_compressed(out / f"robot{mapn}.npz", anchors=np.array([[k, p[1], p[2]] for k, p in enumerate(pics)]),
                        **{f"p{k}": p[0] for k, p in enumerate(pics)})
    la = lab(arc[256:512].astype(np.float64))
    ls = lab(shown_rgb(raw, exact=True))
    de = sw = n = 0
    dmean = []
    for ent, v in zip((p[0] for p in pics), virt):
        m = ent > 0
        a, b = la[v[m]], ls[ent[m]]
        dd = np.sqrt(((a - b) ** 2).sum(-1))
        de += float(dd.sum())
        dmean.append(float(dd.mean()))
        ca, cb = np.hypot(a[:, 1], a[:, 2]), np.hypot(b[:, 1], b[:, 2])
        dh = np.abs((np.degrees(np.arctan2(b[:, 2], b[:, 1]) - np.arctan2(a[:, 2], a[:, 1])) + 180) % 360 - 180)
        sw += int(((np.abs(b[:, 0] - a[:, 0]) > 20) | ((ca > 12) & (cb > 12) & (dh > 45))).sum())
        n += int(m.sum())
    print(f"map {mapn}: {len(uniq)} slabs, {len(data)} bytes of slabs + {len(table)} of table in one bank; "
          f"VRAM lines used: page 0 {max(py + h for (_k, _r, h, _c, _w), (_x, py) in zip(uniq, place) if py < 256)}, "
          f"page 1 {max([py - 256 + h for (_k, _r, h, _c, _w), (_x, py) in zip(uniq, place) if py >= 256] or [0])} of {BAND_H}")
    print(f"the pictures against the arcade's: mean dE {de / n:.2f}, swaps {100 * sw / n:.1f} % of {n} pixels; "
          f"per picture {' '.join(f'{d:.1f}' for d in dmean)}")
    names = m27.PALETTES[2].split()
    for pen in sorted(set(int(x) for v in virt for x in np.unique(v)) - {0}):
        print(f"  pen {pen // 16}:{pen % 16:2} {'%02x%02x%02x' % tuple(int(c) for c in arc[256 + pen])} -> "
              f"{int(best[pen]):2} {names[int(best[pen])]} (shown {'%02x%02x%02x' % tuple(int(c) for c in shown[int(best[pen])])})")
    Z, gap = 3, 4
    rowa = [np.where((v > 0)[..., None], arc[256 + v], np.array((48, 48, 64))).astype(np.uint8) for v in virt]
    rowm = [np.where((e > 0)[..., None], shown[e], np.array((48, 48, 64))).astype(np.uint8) for e, _ax, _ay in pics]

    def strip(ims):
        W = sum(i.shape[1] + gap for i in ims)
        H = max(i.shape[0] for i in ims)
        s = np.zeros((H, W, 3), np.uint8)
        x = 0
        for i in ims:
            s[H - i.shape[0]:, x:x + i.shape[1]] = i
            x += i.shape[1] + gap
        return s
    ra, rm = strip(rowa), strip(rowm)
    im = Image.new("RGB", (ra.shape[1] * Z + 16, (ra.shape[0] + rm.shape[0]) * Z + 50), (0, 0, 0))
    dr = ImageDraw.Draw(im)
    y = 4
    for name, a in ((f"arcade poses 0-12 (0-8: palette 13; 9-12 the flame, palette 4)", ra),
                    (f"MSX: map {mapn}'s object entries (CIELAB rule; the flame by palette 4's hand map)", rm)):
        dr.text((8, y), name, fill=(255, 255, 255))
        y += 14
        im.paste(Image.fromarray(a).resize((a.shape[1] * Z, a.shape[0] * Z), Image.NEAREST), (8, y))
        y += a.shape[0] * Z + 8
    im.save(out / f"robot{mapn}.png")
    print(f"{out / f'robot{mapn}.bin'}: {len(bank)} bytes, the blob RB{mapn}; robot{mapn}.inc, .npz, .png")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
