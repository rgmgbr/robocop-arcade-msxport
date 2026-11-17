#!/usr/bin/env python3
"""Map 2's van (type $0C, F5's b6) as VDP pictures at 100 %, in map 2's colours.

The arcade's parts (tools/vanframes.py, draw_0c $9E42; MAP2_TRUTH.md 7.8): the body (one frame), the
wheel (two frames, drawn at x - 70 and x + 16), the window gunman (two frames), his muzzle flash, the door
(two frames) and the smoke's cloud (four frames, drawn three times), each as obj_draw renders it from the
van's (x, y). Each pixel's arcade colour (its palette and pen) takes map 2's entry 1-14 nearest in CIELAB
with the converters' hue weights and lightness guard (tools/msxbike.py main_m27's distance; no entry 0,
which the VDP's TIMP copies leave out, nor 15, the hits' green): no new colour.

The VRAM home (docs/F5_DESIGN.md 6.8a, b6): from the boss point the camera stays at (1280, 512), so the
display page the view does not show (the V9958's ring half, page 1; the V9938's page not shown) is free,
and page 2's tile rows 4-5 (lines 576-607). Places in the free page (FP, lines 0-255 of it) and page 2:
  FP x 0-185, 0-103: the job's scratch;     FP x 72-255, 125-228: the background under the van's band
  FP x 186-249, 0-95: the wheel and smoke frames (32 x 32 each)
  FP x 0-159, 104-124 and 229-255: the body's lines 32-52 and 53-79;  FP x 160-175, 104-119: the flash
  FP x 0-47, 125-188: the door's frames;    page 2 x 0-159, 576-607: the body's lines 0-31
  page 2 x 160-255, 576-607: the gunman's frames

Outputs in <out dir>:
- van.bin (the blob VAN27): the pieces' rows one after another, 4 bpp (the left pixel in the high nibble),
  no row across an 8 KB bank's end (padded);
- van.inc (equates, into rom.inc with the blob): VAN_N, the parts' first pieces (VP_BODY ...);
- van_tab.inc (msx/far7.asm's, copied next to the ROM by tools/mkrom.py): the table van_tab, a piece a row:
  the blob offset (word), the VRAM x, the VRAM line (word: 1024 + a free page line, or 512-767 in page 2),
  its width and lines, its place from the van's (x, y) (dx, dy: signed bytes);
- van.npz: each part frame's picture in map 2's entries (0: none) and its place, for tools/checkframe.py;
- van.png: the arcade's van beside the MSX's (3x), alive, firing, flashing, smoking with the door open.

usage: msxvan.py <set.zip> <maincpu.bin> <frame_pal.bin> <frame_palx.bin> <pal2.pal> <out dir>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import m27  # noqa: E402
import msxenemies as me  # noqa: E402
import vanframes as vf  # noqa: E402
from enemy_frames import entries, pieces, render  # noqa: E402
from levelmap import palette  # noqa: E402
from msxbike import shown_rgb  # noqa: E402
from msxlevel import LAB_W, lab  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

BANK = 8192
FP = 1024                       # a free page line's code (the loader maps 1024 + n to the free page's line n)
# (part, frame) -> the pieces: (first source line, lines, VRAM x, VRAM line code)
PLACES = {
    ("body", 1): ((0, 32, 0, 576), (32, 21, 0, FP + 104), (53, 27, 0, FP + 229)),
    ("wheelL", 1): ((0, 32, 186, FP + 0),), ("wheelR", 1): ((0, 32, 218, FP + 0),),
    ("wheelL", 2): ((0, 32, 186, FP + 32),), ("wheelR", 2): ((0, 32, 218, FP + 32),),
    ("smoke", 1): ((0, 32, 186, FP + 64),), ("smoke", 2): ((0, 32, 218, FP + 64),),
    ("smoke", 3): ((0, 32, 0, FP + 189),), ("smoke", 4): ((0, 32, 32, FP + 189),),
    ("door", 1): ((0, 64, 0, FP + 125),), ("door", 2): ((0, 64, 16, FP + 125),),
    ("gunman", 1): ((0, 32, 160, 576),), ("gunman", 2): ((0, 32, 208, 576),),
    ("flash", 1): ((0, 16, 160, FP + 104),),
}
ORDER = ("body", "wheelL", "wheelR", "smoke", "door", "gunman", "flash")
SMOKE_AT = ((0, 0), (52, 20), (68, -36))   # the cloud's three places from the first (x - 67, y - 62)


def main(argv: list[str]) -> int:
    if len(argv) != 7:
        print(__doc__.strip().split("usage:")[1], file=sys.stderr)
        return 2
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    arc = palette(Path(argv[3]).read_bytes(), Path(argv[4]).read_bytes()).astype(np.int32)
    raw = Path(argv[5]).read_bytes()
    out = Path(argv[6])
    m27.guard_out(out)
    m27.check_core(raw, argv[5])
    shown = shown_rgb(raw)
    la = lab(arc.astype(np.float64))
    l2 = lab(shown.astype(np.float64))
    dist = (((la[:, None, :] - l2[None]) ** 2) * LAB_W).sum(-1)
    dist += me.LIGHT_W * np.maximum(0.0, np.abs(la[:, None, 0] - l2[None, :, 0]) - me.LIGHT_TOL) ** 2
    dist[:, 0] = dist[:, 15] = 1e9
    best = dist.argmin(1)
    P = vf.parts(prog)
    pics, used = {}, {}
    def cuts(name, recs):                       # (each wheel apart: they differ; one cloud: the three are one)
        for k, at in enumerate(recs, 1):
            pens, pals, left, top = render(entries(pieces(prog, at), False, vf.OBJ_PAL), cells)
            if name == "wheels":
                yield "wheelL", k, pens[:, :32], pals[:, :32], left, top
                yield "wheelR", k, pens[:, 86:], pals[:, 86:], left + 86, top
            elif name == "smoke":
                assert (pens[56:88, 52:84] == pens[36:68, :32]).all() and (pens[:32, 68:] == pens[36:68, :32]).all()
                yield "smoke", k, pens[36:68, :32], pals[36:68, :32], left, top + 36
            else:
                yield name, k, pens, pals, left, top
    for src in ("body", "wheels", "smoke", "door", "gunman", "flash"):
        for name, k, pens, pals, left, top in cuts(src, P[src]):
            idx = 256 + pals.astype(np.int32) * 16 + pens.astype(np.int32)
            ent = np.where(pens > 0, best[idx], 0).astype(np.uint8)
            for i in np.unique(idx[pens > 0]).tolist():
                used.setdefault(i, [0, int(best[i])])[0] += int((idx[pens > 0] == i).sum())
            if ent.shape[1] % 2:
                ent = np.pad(ent, ((0, 0), (0, 1)))
            pics[(name, k)] = (ent, int(left), int(top))
    blob = bytearray()
    rows, inc = [], []
    for (name, k), places in PLACES.items():
        ent, left, top = pics[(name, k)]
        h, w = ent.shape
        assert sum(p[1] for p in places) == h and w <= 256, f"{name} {k}: {w} x {h} against its places"
        for l0, n, vx, vl in places:
            assert vx % 2 == 0
            if (len(blob) % BANK) + n * (w // 2) > BANK and any((len(blob) + r * (w // 2)) // BANK != (len(blob) + (r + 1) * (w // 2) - 1) // BANK for r in range(n)):
                blob += bytes(BANK - len(blob) % BANK)          # (no row across a bank's end)
            ofs = len(blob)
            for r in range(l0, l0 + n):
                row = ent[r]
                blob += bytes(((int(row[2 * i]) << 4) | int(row[2 * i + 1])) for i in range(w // 2))
            rows.append((name, k, ofs, vx, vl, w, n, left, top + l0))
    first = {}
    for i, r in enumerate(rows):
        first.setdefault(r[0], i)
    inc.append(f"; generated by tools/msxvan.py: the van's pieces (msx/van.asm), {len(rows)} rows of van_tab")
    inc.append(f"VAN_N:      equ {len(rows)}")
    for name in ORDER:
        inc.append(f"VP_{name.upper()}:    equ {first[name]}")
    tab = [f"; generated by tools/msxvan.py: van_tab (msx/far7.asm, through tools/mkrom.py)",
           "van_tab:                        ; blob offset, VRAM x, VRAM line (1024 + n: the free page's n), w, h, dx, dy"]
    for name, k, ofs, vx, vl, w, n, dx, dy in rows:
        assert -128 <= dx < 128 and -128 <= dy < 128
        tab.append(f"        dw {ofs}\n        db {vx}\n        dw {vl}\n        db {w}, {n}, {dx & 255}, {dy & 255}   ; {name} {k}")
    (out / "van.bin").write_bytes(bytes(blob))
    (out / "van.inc").write_text("\n".join(inc) + "\n")
    (out / "van_tab.inc").write_text("\n".join(tab) + "\n")
    np.savez(out / "van.npz", **{f"{n}{k}": p[0] for (n, k), p in pics.items()},
             **{f"{n}{k}_at": np.array([p[1], p[2]]) for (n, k), p in pics.items()})
    names = m27.PALETTES[2].split()
    total = sum(v[0] for v in used.values())
    print(f"msxvan: {len(rows)} pieces, {len(blob)} bytes; colours (the arcade's -> map 2's entry, px):")
    for i, (n, e) in sorted(used.items(), key=lambda kv: -kv[1][0])[:24]:
        de = float(np.sqrt(((la[i] - l2[e]) ** 2).sum()))
        print(f"  pal {(i - 256) // 16:2} pen {(i - 256) % 16:2} {'%02x%02x%02x' % tuple(arc[i])} -> {e:2} {names[e]}"
              f" (dE {de:4.1f}) {n:5} px ({100 * n / total:4.1f} %)")
    # the preview: the arcade's (vanframes' compose) and the MSX's, same states, 3x
    states = (dict(wheels=1, gunman=1), dict(wheels=1, gunman=2, flash=1), dict(wheels=2, gunman=1, hitflash=True),
              dict(wheels=1, gunman=0, smoke=2, door=2))
    def msx_state(wheels=1, smoke=0, door=0, gunman=1, flash=0, hitflash=False):
        W, H, ox, oy = 240, 150, 110, 125
        img = np.zeros((H, W), np.uint8)
        order = ([("door", door)] if door else []) + [("body", 1), ("wheelL", wheels), ("wheelR", wheels)]
        order += [("smoke", smoke)] if smoke else []
        order += [("gunman", gunman)] if gunman else []
        order += [("flash", flash)] if flash else []
        for name, k in order:
            ent, left, top = pics[(name, k)]
            places = [(left + a, top + b) for a, b in SMOKE_AT] if name == "smoke" else [(left, top)]
            for px, py in places:
                sub = img[oy + py:oy + py + ent.shape[0], ox + px:ox + px + ent.shape[1]]
                e2 = ent[:sub.shape[0], :sub.shape[1]]
                sub[e2 > 0] = 15 if hitflash else e2[e2 > 0]
        rgb = np.where(img[..., None] > 0, shown[img], np.array([56, 56, 72])).astype(np.uint8)
        return Image.fromarray(rgb).resize((W * 3, H * 3), Image.NEAREST)
    tiles = []
    for st in states:
        a = vf.compose(prog, cells, arc, P, marks=False, scale=3, **st).convert("RGB")
        tiles.append((a, msx_state(**st)))
    sheet = Image.new("RGB", (2 * 720 + 12, len(tiles) * (450 + 12)), (20, 20, 20))
    for i, (a, b) in enumerate(tiles):
        sheet.paste(a, (0, i * 462))
        sheet.paste(b, (732, i * 462))
    sheet.save(out / "van.png")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
