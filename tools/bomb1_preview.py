#!/usr/bin/env python3
"""BOMB1: an honest preview of the dome robots' bomb ($1C's type-4 projectile) as hardware sprites and as VDP
pictures, in map 5's palette (docs/dossiers/F10_map5.md, "The bomb, tick by tick").

The arcade's bomb (V: REA, bomb_poses $16CF2, longs by pose 0-7, each a list of pose_emit's 12-byte pieces, as
tools/obj_frames.py reads robot_poses): poses 0-1 the flight (one 16 x 16 cell with an 8 x 8 ball, palette 4), poses
2-7 the ground or air burst (cells $100-$12D, palette 4, up to 48 x 48), all unmirrored.

The looks, every one converted by the project's own rules (tools/msxenemies.py base_converter with maps 2-7's entries
only, since maps 5-7 share one picture set; the CIELAB distance with the hue weighted and the lightness guard):
  * the arcade: its own sprite palette 4, no conversion;
  * sprites, one layer: tools/msxsprites.py Converter.layout, 16 x 16 boxes, ONE colour a line each box;
  * sprites, OR where it helps: a box keeps its second layer (an OR pair, CC = 1) only where the pair gains at least
    PAIR_GAIN (weighted squared CIELAB, per pixel of the box);
  * sprites at 2/3: the burst scaled by msxenemies.scaled (as the crates' and the motorcycle's explosions are), then
    converted the same way (the flight's ball stays 1:1);
  * VDP pictures: what tools/msxrobot.py draws for the robots' flame (the same palette 4 colour map, any entry
    of ALLOWED a pixel, no line rule), at 1:1.
The sprite budget is counted per line: a box is one sprite, its OR layer a second one, for the 16 lines of its band
(the V9938 counts a sprite on every line of its Y range, whatever its pattern holds).

usage: bomb1_preview.py <data root: a tree with arcade/robocop.zip and build/{arcade,conv,mame,level}> <out.png> <out.json>
(numpy, Pillow; ~/.venvs/msxports/bin/python -I)
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import m27
import msxenemies as me
import msxrobot as mr
import obj_frames as of
from levelmap import palette
from msxbike import shown_rgb
from msxlevel import LAB_W
from robocop_frames import sprite_cells

BOMB_POSES = 0x16CF2
NPOSE = 8
PAIR_GAIN = 500.0          # a box keeps its OR layer when the pair gains this much (weighted squared CIELAB) a pixel
ZOOM = 3
RC_FREE = {"RoboCop 4 sprites": 4, "RoboCop 5 sprites (gun flash)": 5}   # his sprites on the worst lines (CLAUDE.md, LOOK1)


def bomb_pieces(prog: bytes) -> list[list[tuple]]:
    out = []
    for i in range(NPOSE):
        (at,) = struct.unpack_from(">I", prog, BOMB_POSES + 4 * i)
        pcs, q = [], at
        while True:
            w0, dy, dx, w3, code, _ = struct.unpack_from(">HhhHHH", prog, q)
            if w0 == 0xFFFF:
                break
            pcs.append((w0, dy, dx, w3, code))
            q += 12
        out.append(pcs)
    return out


def crop(v: np.ndarray, ax: int, ay: int):
    ys, xs = np.nonzero(v)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return v[y0:y1, x0:x1].copy(), ax - x0, ay - y0


def compose(lay, shape, pick):
    """The boxes' looks laid over each other (the first box wins where two overlap, as the lower sprite does)."""
    H, W = shape
    cv = np.zeros((H + 32, W + 32), np.uint8)
    for y0, boxes in lay:
        for b in boxes:
            look = pick(b)
            for k in range(16):
                for i in range(16):
                    if look[k, i] and cv[y0 + k + 16, b["x"] + i + 16] == 0:
                        cv[y0 + k + 16, b["x"] + i + 16] = look[k, i]
    return cv[16:H + 16, 16:W + 16]


def sprite_variant(lay, shape, use_pair):
    """-> (entries, sprites a line (max), boxes, pairs kept, [(y0, x0, pair)] for the outlines)"""
    look = compose(lay, shape, lambda b: b["look"] if use_pair(b) else b["look1"])
    worst, nbox, npair, outl = 0, 0, 0, []
    for y0, boxes in lay:
        n = 0
        for b in boxes:
            p = bool(b["has_b"] and use_pair(b))
            n += 1 + p
            nbox += 1
            npair += p
            outl.append((y0, b["x"], p))
        worst = max(worst, n)
    return look, worst, nbox, npair, outl


def score(look, v, la, lt):
    """mean weighted CIELAB distance over the arcade's pixels (an empty one counts 60), the share of pixels whose
    lightness moves more than 20, the share left empty"""
    m = v > 0
    n = int(m.sum())
    e = look[m].astype(int)
    d = np.sqrt((((la[v[m]] - lt[e]) ** 2) * LAB_W).sum(-1))
    empty = e == 0
    d = np.where(empty, 60.0, d)
    bad = empty | (np.abs(la[v[m]][:, 0] - lt[e][:, 0]) > 20)
    return round(float(d.mean()), 1), round(100.0 * float(bad.mean())), round(100.0 * float(empty.mean()), 1)


def font(size, bold=False):
    for f in (('/System/Library/Fonts/Supplemental/Arial Bold.ttf' if bold else '/System/Library/Fonts/Supplemental/Arial.ttf'),
              '/System/Library/Fonts/Helvetica.ttc', '/Library/Fonts/Arial.ttf'):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print(__doc__.strip().splitlines()[-2], file=sys.stderr)
        return 2
    root, out_png, out_json = Path(argv[1]), argv[2], argv[3]
    cells = sprite_cells(root / "arcade/robocop.zip")
    prog = (root / "build/arcade/maincpu.bin").read_bytes()
    arc = palette((root / "build/mame/stagepal5/frame_pal.bin").read_bytes(),
                  (root / "build/mame/stagepal5/frame_palx.bin").read_bytes()).reshape(-1, 3).astype(np.int32)
    raw = (root / "build/conv/m27/pal2.pal").read_bytes()    # the maps 2-7 core: entries 0, 8, 10 are each map's own; shared pictures never use them (m27.ALLOWED)
    m27.check_core(raw, "pal2.pal")
    conv, info = me.base_converter(arc, raw, True, "pal2.pal")
    conv.cap = 99                                           # the budget is counted here, not cut
    shown, la, lt = info["shown"], info["la"], info["lt"]
    best = mr.colours(arc, raw)                             # the robots' drawer's pen -> entry map
    pcs = bomb_pieces(prog)

    pics, rows = [], {k: [] for k in ("arc", "s1", "sor", "s23", "s23one", "vdp")}
    report = {}
    for k in range(NPOSE):
        pens, pals, left, top = of.render(pcs[k], cells)
        assert set(np.unique(pals[pens > 0]).tolist()) == {4}, f"pose {k}: palettes"
        v = np.where(pens > 0, pals.astype(np.int32) * 16 + pens, 0).astype(np.uint8)
        v, ax, ay = crop(v, -left, -top)
        h, w = v.shape
        rep = {"size": [w, h], "pixels": int((v > 0).sum()), "arcade_pens": sorted(set((v[v > 0] - 64).tolist()))}
        rows["arc"].append(((arc[256 + v.astype(np.int32)] * (v > 0)[..., None]).astype(np.uint8), [], ax, ay))
        lay = conv.layout(v, h)
        gains = [(round(b["gain"] / max(1, int((b["look1"] > 0).sum())), 1)) for _y, bs in lay for b in bs if b["has_b"]]
        rep["pair_gains_per_pixel"] = gains
        helps = lambda b: b["has_b"] and b["gain"] / max(1, int((b["look1"] > 0).sum())) >= PAIR_GAIN
        for key, use in (("s1", lambda b: False), ("sor", helps), ("sorall", lambda b: True)):
            look, worst, nbox, npair, outl = sprite_variant(lay, v.shape, use)
            sc = score(look, v, la, lt)
            rep[key] = {"max_sprites_a_line": worst, "boxes": nbox, "or_layers": npair, "dE": sc[0], "dL_over_20_pct": sc[1],
                        "empty_pct": sc[2]}
            if key in ("s1", "sor"):
                rows[key].append((look, outl, ax, ay))
        if k >= 2:                                          # the burst at 2/3 (the ball stays 1:1)
            v2, ax2, ay2 = me.scaled(v, ax, ay, 2 / 3, arc)
            v2, ax2, ay2 = crop(v2, ax2, ay2)
            lay2 = conv.layout(v2, v2.shape[0])
            use = lambda b: b["has_b"] and b["gain"] / max(1, int((b["look1"] > 0).sum())) >= PAIR_GAIN
            for key, u in (("s23", use), ("s23one", lambda b: False)):
                look2, worst2, nbox2, npair2, outl2 = sprite_variant(lay2, v2.shape, u)
                rep[key] = {"size": [v2.shape[1], v2.shape[0]], "max_sprites_a_line": worst2, "boxes": nbox2, "or_layers": npair2,
                            "dE": score(look2, v2, la, lt)[0], "dL_over_20_pct": score(look2, v2, la, lt)[1]}
                rows[key].append((look2, outl2, ax2, ay2))
        else:
            rows["s23"].append(rows["sor"][-1])           # the ball stays 1:1
            rows["s23one"].append(rows["s1"][-1])
        ent = np.where(v > 0, best[v], 0).astype(np.uint8)
        sc = score(ent, v, la, lt)
        rep["vdp"] = {"dE": sc[0], "dL_over_20_pct": sc[1], "entries": sorted(set(ent[ent > 0].tolist())), "bytes_4bpp": (w + w % 2) * h // 2}
        rows["vdp"].append((ent, [], ax, ay))
        pics.append((v, ax, ay))
        report[f"pose{k}"] = rep

    # ---- bombs that fit beside RoboCop
    fit = {}
    for name, val in (("flight", [0, 1]), ("burst", [2, 3, 4, 5, 6, 7])):
        for key in ("s1", "sor", "s23", "s23one"):
            fb = {"s23": "sor", "s23one": "s1"}.get(key)
            worst = max(report[f"pose{k}"].get(key, report[f"pose{k}"].get(fb))["max_sprites_a_line"] for k in val)
            fit[f"{name}/{key}"] = {"worst_line": worst,
                                    **{rc: (8 - n) // worst for rc, n in RC_FREE.items()}}
    report["bombs_that_fit_beside_robocop"] = fit

    # ---- the picture
    stage = np.array(Image.open(root / "build/conv/stage5.png").convert("RGB"))
    CW, CH = 50, 60
    CELLW, CELLH = CW * ZOOM + 6, CH * ZOOM
    SX, SY = 1180, 170                                     # a stretch of map 5's floor (stage pixels)
    GROUND = 30                                            # the bomb's anchor inside the crop (its object y)

    F, FB, FS = font(17), font(19, True), font(14)
    LW = 360
    labels = [
        ("arc", "THE ARCADE", "The bomb as the game draws it: a small ball in flight, then a big fireball. Many colours a line.", None),
        ("s1", "SPRITES, 1 layer", "Hardware sprites, 1:1. Each 16-pixel line of a sprite has ONE colour. The thin boxes show the sprites.", "s1"),
        ("sor", "SPRITES, 2 layers where it helps", "As above, with a second sprite laid over (OR) only where it gains a lot of colour.", "sor"),
        ("s23", "SPRITES at 2/3, 2 layers", "The burst at 2/3, as the crate and motorcycle explosions are. Fewer sprites a line.", "s23"),
        ("s23one", "SPRITES at 2/3, 1 layer", "The cheapest sprite look: 2 sprites a line at most.", "s23one"),
        ("vdp", "VDP PICTURES", "Drawn into the picture by the VDP like the robots: every colour, no line rule, 1:1.", "vdp"),
        ("scs", "OVER MAP 5: sprites at 2/3, 2 layers", "The same, over map 5's floor (the older conversion of the map).", None),
        ("scv", "OVER MAP 5: VDP pictures", "The same, over map 5's floor.", None),
    ]
    HEAD = 96
    RH = CELLH + 16
    W = LW + NPOSE * CELLW + 8
    foot = 100
    img = Image.new("RGB", (W, HEAD + len(labels) * RH + foot), (38, 38, 42))
    d = ImageDraw.Draw(img)
    d.text((8, 6), "The dome robot's bomb, drawn 3 times bigger than on the screen", fill=(255, 255, 255), font=FB)
    d.text((8, 32), "Left to right: the flight (2 pictures), then the burst (6 pictures, about 23 ticks), all in map 5's colours.",
           fill=(200, 200, 200), font=FS)
    d.text((8, 52), "Under each picture: how many sprites it needs on its busiest line (S) or how many bytes the VDP stores (B).",
           fill=(200, 200, 200), font=FS)
    d.text((8, 72), "A sprite line holds ONE colour; at most 8 sprites a line, and RoboCop already uses 4 or 5.", fill=(200, 200, 200), font=FS)

    def wrap(text, width, fnt):
        lines, cur = [], ""
        for wd in text.split():
            t = (cur + " " + wd).strip()
            if d.textlength(t, font=fnt) > width and cur:
                lines.append(cur)
                cur = wd
            else:
                cur = t
        return lines + [cur]

    for r, (key, title, note, src) in enumerate(labels):
        y = HEAD + r * RH
        d.line([(0, y - 6), (W, y - 6)], fill=(90, 90, 96))
        d.text((8, y), title, fill=(255, 220, 120) if r == 0 else (255, 255, 255), font=FB)
        yy = y + 26
        for line in wrap(note, LW - 16, FS):
            d.text((8, yy), line, fill=(205, 205, 205), font=FS)
            yy += 16
        for k in range(NPOSE):
            x0 = LW + k * CELLW
            rep = report[f"pose{k}"]
            if key in ("scs", "scv"):
                ent, outl, ax, ay = rows["s23" if key == "scs" else "vdp"][k]
                cell = stage[SY:SY + CH, SX + k * 6:SX + k * 6 + CW].copy()
            else:
                ent, outl, ax, ay = rows[key][k]
                cell = np.zeros((CH, CW, 3), np.uint8)
            ox, oy = CW // 2 - ax, GROUND - ay
            for yv in range(ent.shape[0]):
                for xv in range(ent.shape[1]):
                    px = ent[yv, xv]
                    if (px.any() if key == "arc" else px) and 0 <= oy + yv < CH and 0 <= ox + xv < CW:
                        cell[oy + yv, ox + xv] = px if key == "arc" else shown[px]
            img.paste(Image.fromarray(cell).resize((CW * ZOOM, CH * ZOOM), Image.NEAREST), (x0, y))
            for by, bx, pair in outl:
                d.rectangle([x0 + (ox + bx) * ZOOM, y + (oy + by) * ZOOM, x0 + (ox + bx + 16) * ZOOM - 1, y + (oy + by + 16) * ZOOM - 1],
                            outline=(190, 120, 220) if pair else (80, 150, 170))
            if key == "vdp":
                tag = f"B {rep['vdp']['bytes_4bpp']}"
            elif key in ("s1", "sor", "s23", "s23one"):
                tag = f"S {rep[key if key in rep else {'s23': 'sor', 's23one': 's1'}[key]]['max_sprites_a_line']}"
            else:
                tag = ""
            if tag:
                d.text((x0 + 4, y + CELLH - 18), tag, fill=(150, 230, 150), font=FS)
            if r == 0:
                d.text((x0 + 4, y + 2), ("flight %d" % (k + 1)) if k < 2 else ("burst %d" % (k - 1)), fill=(255, 255, 255), font=FS)
    ft = HEAD + len(labels) * RH
    fit_s = report["bombs_that_fit_beside_robocop"]
    def f2(name, key):
        a, b = fit_s[f"{name}/{key}"]["RoboCop 4 sprites"], fit_s[f"{name}/{key}"]["RoboCop 5 sprites (gun flash)"]
        return f"{a} / {b}"
    lines = [
        "Bombs that fit on one line beside RoboCop's 4 sprites / his 5 (8 sprites a line; the dome robots are VDP pictures: no sprites):",
        "  flight: 1 layer %s, 2 layers %s.   burst: 1 layer %s, 2 layers %s; at 2/3: 1 layer %s, 2 layers %s.   VDP pictures: no sprite at all."
        % (f2("flight", "s1"), f2("flight", "sor"), f2("burst", "s1"), f2("burst", "sor"), f2("burst", "s23one"), f2("burst", "s23")),
        "Map 5 can have up to 4 bombs in the air or bursting at once.",
    ]
    for i, ln in enumerate(lines):
        d.text((8, ft + 6 + 22 * i), ln, fill=(200, 200, 200), font=FS)
    img.save(out_png)
    Path(out_json).write_text(json.dumps(report, indent=1))
    print(img.size)
    for k in range(NPOSE):
        r = report[f"pose{k}"]
        print(k, r["size"], r["pixels"], "s1", r["s1"], "sor", r["sor"], "s23", r.get("s23"), "vdp", r["vdp"])
    print(json.dumps(fit, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
