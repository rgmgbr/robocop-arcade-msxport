#!/usr/bin/env python3
"""The enemies in MSX hardware sprites (M3 of docs/PORT_PLAN.md): their frames (tools/enemy_frames.py,
as obj_draw draws them) cut like RoboCop's (tools/msxsprites.py's Converter, robocop2's method):

- bands of 16 lines ending on the object's position line (their feet), that line included: obj_draw
  draws an object's lowest row on its y (RoboCop's emitter one line higher, on y - 1; the thugs walk
  the street at y 479, RoboCop at 480: their soles share a line), 16x16 boxes, one colour or an OR
  pair a box line, over the stage's whole frozen palette (pairs p, q with p|q any entry);
- at most BOB_CAP sprites on a line (RoboCop has 5 of the 8; docs/PORT_PLAN.md, "The sprite
  budget") and at most MAX_SPR in a picture (the 32-entry sprite table);
- both facings of each frame.

Writes <out>/enemies_spr.bin (the ROM data, FORMAT below) and .inc, <out>/enemies_spr.npz (each
picture's MSX look, anchor and one-layer versions, for the checks) and <out>/enemies.png (arcade |
MSX with the default colour grade, every picture), and prints the sprite counts.

FORMAT (little-endian; banks counted from the data's first bank):
- bank 0, offset 0: per type given, 4 bytes: its type (bit 7 set: drawn in another object palette
  than OBJ_PALETTE, "01:12" on the command line: type $01 v3's +$13 = 12), its frame count, its first
  picture's id (word); a picture's id = first + 2 (frame - 1) + facing (+$14 bit 0); an armed type
  (tools/enemy_frames.py ARMED) has its frames with the single shots' pistol (+$1E 1), then a second
  entry, bit 6 set, for its first frames that hold a gun, with the bursts' gun (+$1E 2);
- then the picture index, 3 bytes an id: bank, offset (word) of its record;
- records as tools/msxsprites.py's FORMAT (n, m, the main entries with their links, the tail of
  the pairs' one-layer versions), dy and dx from the object's position (its lowest row: a box's top
  is on the line y + dy, its attribute's y being that less 1, as RoboCop's from his anchor);
- the sprite pool: 48-byte entries, 170 a bank.

usage: msxenemies.py <set .zip> <maincpu.bin> <pal.bin> <palx.bin> <stage .pal> <out dir> <type hex[:object palette]>...
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from enemy_frames import ARMED, OBJ_PALETTE, entries, frame_set, gun, pieces, render  # noqa: E402
from levelmap import palette  # noqa: E402
from msxgrade import DEFAULT as GRADE_DEFAULT, grade_pal  # noqa: E402
from msxlevel import LAB_W, lab  # noqa: E402
from msxsprites import BANK, POOL_PER_BANK, Converter, pattern_bytes  # noqa: E402
import struct  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

SPRITE_GUNS = {0x02}  # the armed types whose sprite pictures hold their guns: the gunman up high
                     # (as his play-field pictures, tools/msxfield.py). The street thugs' (type $01)
                     # cost colours on the lines the gun shares and sprite rows (a thug's legs went
                     # for a tick in test25's first checks): they wait for the user's decision
                     # (build/msx/ROBOCOP_ARCADE_test25_thug_guns.png, 2026-11-09)
BOB_CAP = 3      # an enemy's sprites on a line, at most
MAX_SPR = 10     # an enemy's sprites in one picture, at most
MATCH_SHOWN = True   # the arcade's colours matched to the entries as the screen shows them (the
                     # default colour grade), not to the plain ones: new content, made to look right
LIGHT_TOL = 10.0     # CIELAB lightness a colour may gain or lose at no extra cost; beyond it each
LIGHT_W = 3.0        # unit, squared, costs LIGHT_W more. The hue weighting alone (LAB_W) sent the
                     # thugs' tanned skin (176, 90, 17) to the dark brown 310 (hue held, lightness
                     # -22): their skin came out dark, unlike the arcade's (the user, 2026-11-07)
MATCH_AS = {         # pens of the thugs' palette (OBJ_PALETTE) matched as these entries, by hand:
    1: 12,           # the skin (pens 1-4, darkest first), a ramp kept light: the arcade's tanned orange
    2: 2,            # has no match in the frozen palette, and its main tone (142, 56, 1) went to the
    3: 2,            # dark brown 310 with the arms; 310 keeps the outlines, the ochre 431 the skin, the
    4: 13,           # golden 540 the highlights;
    7: 6,            # the olive cloth's middle tone (90, 90, 34), whose nearest is that ochre too (the
    8: 7,            # whole man went ochre), as the grey 333: cloth and skin apart (the olive 440,
}                    # the only olive hue, made the fatigues a loud yellow); its light tone (142, 142,
                     # 90) as the grey 444 of its own lightness, not the beige 554 (+15): the folds
                     # drew bold beige stripes on the dark green
MATCH_AS_PAL = {     # the same for other object palettes: 12 (type $01 v3, blue clothes) has the skin
    12: {1: 12,      # ramp a step lighter, (123, 34, 0), (176, 71, 0), (221, 142, 71), (230, 195, 123):
         2: 2,       # matched freely it went dark olive; the thugs' entries in the same order, its
         3: 13,      # lightest as the beige 554
         4: 14},
}
NEW_PALETTES = (12,)  # object palettes converted after the hit flash's entry turned green (2026-11-08):
                     # their colours never take it (the stage's .pal, matched here, still holds its
                     # old olive)
FLASH_ENTRY = 15     # and no enemy pixel shows it (Converter.never): the olive pixels that the frozen
                     # thugs' OR pairs (palette 10) left on it showed as fluorescent green dots (the
                     # user, 2026-11-09). Each takes the nearer of its pair's two colours; the pairs and
                     # every other pixel stay as approved (banning the entry from their colours too
                     # re-chose lines: 590 other pixels changed)
SMOOTH = 1.0         # a box's one-colour lines chosen together (Converter.line_colours): a step between
                     # lines that the original does not have costs this much (lines picked one by one
                     # striped the olive trousers beige and dark green; the user, 2026-11-07)


WHEEL_T = 15         # the wheels' pictures: ticks 0-14 of their flight (y 463 - 12t: then above the
                     # view's top, y 290); their anchor midway between them (dx within a byte)
WHEEL = {}           # the wheels' anchor from their object's x ($885A's x - 16): WHEEL_DX
COMPOSITES = {       # types drawn by a routine of their own from several frame tables (one record a
    # table, drawn in order: later on top), at a scale with their own line cap (the user's decisions,
    # 2026-11-09, docs/PORT_PLAN.md: the motorcycle at 80 %, 4 sprites a line; the explosions at 2/3);
    # a picture's frame number in the engine = its place here
    0x05: dict(tables=(0x3900A, 0x39086, 0x390E6),      # draw_05 $8B54: by +$39, +$12, +$3A; the
               pictures=((1, 1, 1), (2, 1, 2), (3, 2, 3), (4, 2, 4), (5, 3, 5)),  # frame = +$39
               scale=0.8, cap=8, boxes=4, total=12, pairs=8, palette=0,  # (riding 1-2, wheelie
               median=True),                                              # 3-4, turning 5)
    0x0E: dict(tables=("expl",), pictures=tuple((k,) for k in range(1, 7)),  # draw_0e $54BA: $39716
               scale=2 / 3, cap=3, total=12, palette=4),  # by type - $0D, then +$12 (6 steps)
    # the bike's two wheels ($885A: type $06 twice from x - 16, y - 16, 8 px a tick left and right and
    # 12 up; draw_06 $8BE8: $39182 by +$12, 1-2, five ticks each, the two in step): one object at
    # their middle, a picture for each tick t of their flight (8t px either side) and each frame
    0x06: dict(tables=(0x39182,), pictures=tuple((rot, t) for rot in (1, 2) for t in range(WHEEL_T)),
               scale=0.8, cap=4, total=4, palette=0, wheels=True),
}
EXPLOSIONS = 0x39716


def scaled(img: np.ndarray, ax: int, ay: int, s: float, arc: np.ndarray):
    """A picture of virtual pens at the scale s about its anchor (the object's position): each new
    pixel the area average of the old ones (PIL's BOX), matched in CIELAB to the nearest of the pens
    the picture uses, kept where at least half of it was covered."""
    if s == 1:
        return img, ax, ay
    h, w = img.shape
    W, H = max(1, round(w * s)), max(1, round(h * s))
    if ay == h - 1:                 # the object's line its lowest row: it stays the lowest (a row
        H = max(1, round(h * s))    # rounded below it took a band of its own)
    def box(ch):
        return np.asarray(Image.fromarray(ch.astype(np.float32), "F").resize((W, H), Image.BOX)).astype(np.float64)
    cover = box((img > 0).astype(np.float64))
    rgb = arc[256 + img.astype(np.int32)].astype(np.float64) * (img > 0)[..., None]
    mean = np.stack([box(rgb[..., k]) for k in range(3)], -1) / np.maximum(cover, 1e-6)[..., None]
    used = np.array(sorted(set(img[img > 0].tolist())))
    d = ((lab(mean.reshape(-1, 3)).reshape(H, W, 1, 3) - lab(arc[256 + used].astype(np.float64))[None, None]) ** 2).sum(-1)
    out = np.where(cover >= 0.5, used[d.argmin(-1)], 0).astype(np.uint8)
    return out, min(W - 1, int(ax * s)), (H - 1) if ay == h - 1 else min(H - 1, int(ay * s))


def composite(prog: bytes, cells: np.ndarray, typ: int, combo: tuple, facing: bool, arc: np.ndarray):
    """A COMPOSITES picture: its records drawn in order, then scaled: (pens, ax, ay)."""
    spec = COMPOSITES[typ]
    if spec.get("wheels"):          # the wheels: one wheel scaled, twice, 8t px either side of the middle
        rot, t = combo
        at = struct.unpack_from(">I", prog, spec["tables"][0] + 4 * (rot - 1))[0]
        pens, pals, left, top = render(entries(pieces(prog, at), False, spec["palette"]), cells)
        one = np.where(pens > 0, pals.astype(np.int32) * 16 + pens, 0).astype(np.uint8)
        one, ax, ay = scaled(one, -left, -top, spec["scale"], arc)
        h, w = one.shape
        img = np.zeros((h, w + 16 * t), np.uint8)
        for x0 in (0, 16 * t):
            m = one > 0
            img[:, x0:x0 + w][m] = one[m]
        WHEEL["dx"] = w // 2 - ax        # (the middle's x from the object's: the same every t)
        return img, (w + 16 * t) // 2, ay
    ents = []
    for table, i in zip(spec["tables"], combo):
        if table == "expl":
            table = struct.unpack_from(">I", prog, EXPLOSIONS + 4 * (typ - 0x0D))[0]
        at = struct.unpack_from(">I", prog, table + 4 * (i - 1))[0]
        ents += entries(pieces(prog, at), facing, spec["palette"])
    pens, pals, left, top = render(ents, cells)
    img = np.where(pens > 0, pals.astype(np.int32) * 16 + pens, 0).astype(np.uint8)
    return scaled(img, -left, -top, spec["scale"], arc)


def cap_total(conv, lay: list, n: int, npairs: int = 8) -> None:
    """At most n sprites and npairs pairs in a picture: the pairs that gain least go back to one
    layer first."""
    boxes = [b for _, bs in lay for b in bs]
    pairs = sum(1 for b in boxes if b["has_b"])
    assert len(boxes) <= n, f"{len(boxes)} boxes without pairs: more than {n} sprites"
    drop = max(len(boxes) + pairs - n, pairs - npairs, 0)
    top = id(lay[0][1])             # the top band's (the rider's head) count three times their gain:
    rank = {id(b): b["gain"] * (3 if id(bs) == top else 1) for _, bs in lay for b in bs}
    for b in sorted((b for b in boxes if b["has_b"]), key=lambda b: rank[id(b)])[:drop]:
        b.update({"A": b["A1"], "cA": b["cA1"], "B": np.zeros_like(b["B"]),
                  "cB": np.zeros_like(b["cB"]), "look": b["look1"], "has_b": False, "gain": 0.0})
        conv.pairs_dropped += 1


def picture(prog: bytes, at: int, facing: bool, cells: np.ndarray, obj_pal: int = OBJ_PALETTE,
            gun_at: int | None = None):
    """A frame's virtual pens (16 x the sprite palette + the pen) and its anchor (x, y) in them; with
    gun_at, a gun's record drawn over it as $66F8 draws an armed type's (tools/enemy_frames.py gun)."""
    pcs = pieces(prog, at) + (pieces(prog, gun_at) if gun_at is not None else [])
    pens, pals, left, top = render(entries(pcs, facing, obj_pal), cells)
    img = np.where(pens > 0, pals.astype(np.int32) * 16 + pens, 0).astype(np.uint8)
    return img, -left, -top


def main(argv: list[str]) -> int:
    if len(argv) < 8:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    arc = palette(Path(argv[3]).read_bytes(), Path(argv[4]).read_bytes())
    raw = Path(argv[5]).read_bytes()
    msx = np.array([((raw[2 * i] >> 4) & 7, raw[2 * i + 1] & 7, raw[2 * i] & 7) for i in range(16)])
    g = grade_pal(raw, GRADE_DEFAULT)
    shown = (np.array([((g[2 * i] >> 4) & 7, g[2 * i + 1] & 7, g[2 * i] & 7) for i in range(16)]) * 255 // 7).astype(np.uint8)
    out = Path(argv[6])
    out.mkdir(parents=True, exist_ok=True)
    target = shown.astype(np.float64) if MATCH_SHOWN else msx * 255.0 / 7
    la, lt = lab(arc[256:512].astype(np.float64)), lab(target)
    dpen = (((la[:, None, :] - lt[None]) ** 2) * LAB_W).sum(-1)
    dpen += LIGHT_W * np.maximum(0.0, np.abs(la[:, None, 0] - lt[None, :, 0]) - LIGHT_TOL) ** 2
    hand = [(OBJ_PALETTE, pen, e) for pen, e in MATCH_AS.items()]
    hand += [(p, pen, e) for p, m in MATCH_AS_PAL.items() for pen, e in m.items()]
    for p, pen, e in hand:
        dpen[16 * p + pen] = (((lt[e][None] - lt) ** 2) * LAB_W).sum(-1)
    for p in NEW_PALETTES:          # new content never on the hit flash's entry (shown green)
        dpen[16 * p:16 * p + 16, FLASH_ENTRY] = 1e9
    conv = Converter(dpen, BOB_CAP)
    conv.never = FLASH_ENTRY
    conv.wide = True
    conv.smooth = SMOOTH
    conv.pen_lab = la.copy()
    for p, pen, e in hand:
        conv.pen_lab[16 * p + pen] = lt[e]
    conv.ent_lab, conv.lab_w = lt, LAB_W
    sheet_items = []
    pool: dict[bytes, int] = {}
    entries: list[bytes] = []
    def pool_of(blob: bytes) -> int:
        if blob not in pool:
            pool[blob] = len(entries)
            entries.append(blob)
        return pool[blob]
    records = []        # per picture: (main entries, tail)
    types = []          # (type, frames, first id)
    npz = {}
    for t in argv[7:]:
        typ, _, opal = t.partition(":")         # "01:12": type $01 in the object palette 12
        typ, opal = int(typ, 16), int(opal) if opal else OBJ_PALETTE
        assert typ < 0x40
        key = typ | (0x80 if opal != OBJ_PALETTE else 0)
        spec = COMPOSITES.get(typ)
        fs = list(spec["pictures"]) if spec else frame_set(prog, typ)
        conv.cap = spec["cap"] if spec else BOB_CAP
        conv.box_cap = spec.get("boxes", 0) if spec else 0
        # a box line of one colour takes its pixels' mean colour under squared distances; with 4 boxes
        # abreast the motorcycle has no room for pairs, and the mean of its black frame and tyres and
        # its chrome made it a light grey block: its lines take the colour most of their pixels are
        # near instead (distances, not squared: a median), dark as the arcade's bike
        conv.dpen = np.sqrt(dpen) if spec and spec.get("median") else dpen
        # an armed type's pictures (ARMED: $66F8 draws a gun's record over the frame, by +$1E): every
        # frame with the single shots' pistol (+$1E 1; stage 1's armed records have 1 or 2), then, as
        # the type with bit 6 set, its first frames that hold a gun with the bursts' (+$1E 2)
        armed = typ in ARMED and typ in SPRITE_GUNS
        jobs = [(key, k + 1, at, 1 if armed else 0) for k, at in enumerate(fs)]
        types.append((key, len(fs), len(records)))
        if armed:
            n2 = 0
            while n2 < len(fs) and pieces(prog, gun(prog, typ, n2 + 1, 2)):
                n2 += 1
            types.append((key | 0x40, n2, len(records) + 2 * len(fs)))
            jobs += [(key | 0x40, k + 1, fs[k], 2) for k in range(n2)]
        looks, anchors, counts, per_line = {}, [], [], []
        for tkey, fr, at, kind in jobs:
            k = fr - 1
            for facing in (False, True):
                if spec:
                    img, ax, ay = composite(prog, cells, typ, at, facing, arc)
                else:
                    img, ax, ay = picture(prog, at, facing, cells, opal, gun(prog, typ, fr, kind) if kind else None)
                lay = conv.layout(img, ay + 1)      # the bands end on the object's own line
                if spec:
                    cap_total(conv, lay, spec["total"], spec.get("pairs", 8))
                    # the line budget (msx/budget.asm, bud_core) cuts the enemy's pairs and hides
                    # shots, never RoboCop's sprites: his own take at most 4 a line on his lowest 16
                    # lines (2 boxes and their pairs) and 5 above them, so only the band ending on
                    # the object's own line (the street's, beside his lowest) may hold 4 boxes
                    for y, bs in lay:
                        assert len(bs) <= (4 if y == ay + 1 - 16 else 3), \
                            f"type {typ:02x} picture {fr}: {len(bs)} boxes in its band at {y - ay - 1}"
                n = sum(len(b) + sum(1 for x in b if x["has_b"]) for _, b in lay)
                main, tail, a1, a1pos = [], [], [], []
                for y, boxes in lay:
                    ranks = {id(b): r for r, b in enumerate(sorted((b for b in boxes if b["has_b"]), key=lambda b: b["gain"]))}
                    for b in boxes:
                        info = 0
                        if b["has_b"]:
                            info = 0x80 | len(tail)
                            tail.append((pool_of(pattern_bytes(b["A1"]) + bytes(int(v) for v in b["cA1"])), y - ay, ranks[id(b)]))
                            a1.append(b["look1"])
                            a1pos.append((b["x"], y))
                        main.append((y - ay, b["x"] - ax, pool_of(pattern_bytes(b["A"]) + bytes(int(v) for v in b["cA"])), info))
                        if b["has_b"]:
                            main.append((y - ay, b["x"] - ax, pool_of(pattern_bytes(b["B"]) + bytes(int(v) | 0x40 for v in b["cB"])), 0x40))
                assert len(tail) <= 8, "the engine's en_cut has 8 bits"
                assert len(main) <= (spec["total"] if spec else 14 if typ == 0x02 else 12), \
                    "pattern slots: 12 an enemy on the street (20-31), 14 one up high (32-45); msx/game.asm"
                assert len(tail) <= 8, "a slot's pairs: 8 at most (en_upload's local cut bits)"
                assert len({e[0] for e in main}) <= 8, "8 bands at most (the budget's tables)"
                records.append((main, tail))
                look = np.zeros_like(img)
                for y, boxes in lay:
                    for b in boxes:
                        for r in range(16):
                            for c in range(16):
                                yy, xx = y + r, b["x"] + c
                                if 0 <= yy < look.shape[0] and 0 <= xx < look.shape[1] and b["look"][r, c] and not look[yy, xx]:
                                    look[yy, xx] = b["look"][r, c]
                name = f"f{k + 1}{'F' if facing else ''}{'g2' if tkey & 0x40 else ''}"
                looks[name] = look
                pid = len(records) - 1
                npz[f"look{pid}"] = look
                npz[f"dys{pid}"] = np.array(sorted({e[0] for e in main}))
                npz[f"a1{pid}"] = np.array(a1, np.uint8).reshape(-1, 16, 16)
                npz[f"a1pos{pid}"] = np.array(a1pos, np.int32).reshape(-1, 2)
                npz[f"anchor{pid}"] = np.array((ax, ay))
                anchors.append((ax, ay))
                counts.append(n)
                per_line.append(max(len(b) + sum(1 for x in b if x["has_b"]) for _, b in lay))
                sheet_items.append((f"{typ:02x}.{name[1:]}", img, look, ax, ay, n))
        over = sum(1 for n in counts if n > MAX_SPR)
        print(f"type {typ:02x}: {len(counts)} pictures; sprites a picture: max {max(counts)}, mean {np.mean(counts):.1f}"
              f" ({over} over {MAX_SPR}); most on a line {max(per_line)}")
    np.savez_compressed(out / "enemies_spr.npz", **npz)
    # the ROM data: the type table, the index, the records (none crossing a bank), the pool
    head_len = 4 * len(types) + 3 * len(records)
    pos, rec_pos = head_len, []
    for main, tail in records:
        size = 2 + 6 * len(main) + 5 * len(tail)
        if pos // BANK != (pos + size - 1) // BANK:
            pos = (pos // BANK + 1) * BANK
        rec_pos.append(pos)
        pos += size
    pool_bank0 = -(-pos // BANK)
    data = bytearray(pool_bank0 * BANK)
    for k, (typ, nf, first) in enumerate(types):
        data[4 * k:4 * k + 4] = struct.pack("<BBH", typ, nf, first)
    for i, ((main, tail), at) in enumerate(zip(records, rec_pos)):
        r = bytearray([len(main), len(tail)])
        for dy, dx, e, info in main:
            r += struct.pack("<bbBHB", dy, dx, pool_bank0 + e // POOL_PER_BANK, (e % POOL_PER_BANK) * 48, info)
        for e, band, rank in tail:
            r += struct.pack("<BHbB", pool_bank0 + e // POOL_PER_BANK, (e % POOL_PER_BANK) * 48, band, rank)
        data[at:at + len(r)] = r
        h = 4 * len(types) + 3 * i
        data[h:h + 3] = struct.pack("<BH", at // BANK, at % BANK)
    for e, blob in enumerate(entries):
        if e % POOL_PER_BANK == 0:
            data += bytes(BANK)
        at = (pool_bank0 + e // POOL_PER_BANK) * BANK + (e % POOL_PER_BANK) * 48
        data[at:at + 48] = blob
    banks = -(-len(data) // BANK)
    (out / "enemies_spr.bin").write_bytes(bytes(data.ljust(banks * BANK, b"\0")))
    (out / "enemies_spr.inc").write_text("\n".join([
        "; generated by tools/msxenemies.py: the enemies' pictures (see its FORMAT)",
        f"ENE_BANKS:  equ {banks}",
        f"ENE_TYPES:  equ {len(types)}",
        f"ENE_INDEX:  equ {4 * len(types)}",
        f"ENE_PICS:   equ {len(records)}",
        f"ENE_POOL:   equ {len(entries)}",
        f"WHEEL_T:    equ {WHEEL_T}",
        f"WHEEL_DX:   equ {WHEEL.get('dx', 0)}",
    ]) + "\n")
    print(f"{len(records)} pictures, {len(entries)} distinct sprites in the pool; data {banks} banks")
    cw, ch, per = 150, 110, 8
    rows = -(-len(sheet_items) // per)
    sheet = Image.new("RGB", (cw * per, ch * rows), (40, 40, 60))
    dr = ImageDraw.Draw(sheet)
    for i, (name, img, look, ax, ay, n) in enumerate(sheet_items):
        cx, cy = (i % per) * cw, (i // per) * ch
        for src, dx in ((img, 0), (look, 72)):
            rgb = np.zeros(src.shape + (3,), np.uint8)
            m = src > 0
            rgb[m] = arc[256 + src[m].astype(np.int32)] if src is img else shown[src[m]]
            im = Image.fromarray(np.dstack([rgb, np.where(m, 255, 0).astype(np.uint8)]), "RGBA")
            sheet.paste(im, (cx + 36 + dx - ax, cy + 104 - ay), im)
        dr.text((cx + 2, cy + 2), f"{name} {n}", fill=(255, 255, 0))
    sheet.save(out / "enemies.png")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
