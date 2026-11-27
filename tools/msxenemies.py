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

Maps 2-7 (--m27; tools/m27.py, docs/FULL_PORT_PLAN.md 8.6: option A with red): the pictures matched to
a maps 2-7 palette (any of them: only the entries they share are used, m27.ALLOWED) with maps 2-7's
hand maps (m27.MATCH_AS, m27.MATCH_AS_PAL) in place of stage 1's; the arcade's colours from a maps 2-7
palette dump (build/mame/stagepal2: its object palettes 0, 4, 8, 10 and 12 are the same in maps 2-7).
- With --en2: the blob EN2 (docs/F5_DESIGN.md 2.3; its format in tools/sprblob.py, "EN2"), every type in
  ONE facing, the engine mirroring it when the object faces the other way. A type on the command line is
  TYPE[:PAL|:any][@FACE][*SCALE]:
  - TYPE:PAL: its pictures in the object palette PAL, for the objects whose +$13 is PAL;
  - TYPE alone: the thugs' palette 10, for +$13 = 10; a type whose pieces never take the object's
    palette (the thrower's are palette 12, the motorcycle's, the explosions' and the wheels' their own)
    serves any +$13;
  - TYPE:any: palette 10's pictures for any +$13 the type's other entries do not name (a net under a
    palette no spawn record of maps 2-7 has: the object is shown, never left out);
  - @FACE: the facing stored, +$14's bit 0 (0 right, the default; 1 left: the one the arcade shows most);
  - *SCALE: the pictures at that scale about the object's position (the types drawn by a routine of
    their own keep COMPOSITES' scale).
  - a type in tools/m27.py FREE_LAYOUT has its pictures' sprites where that table puts them (tools/freelay.py:
    boxes at any dy, a pixel drawn by one box, at most 3 sprites a line), not in bands ending on its line;
  Each stored picture, mirrored, must be the arcade's other facing pixel for pixel (checked on the
  arcade's own pictures, before any scaling; the wheels have no facing). Writes <out>/enemies2.bin,
  enemies2.inc (EN2_*), enemies2.npz (as enemies_spr.npz, plus face<id>, the stored facing, and types:
  per entry in the blob's order its type, pal, gun, flags, frames, first id, the object palette drawn
  (255: the pieces' own, whatever the object's) and the scale in %) and enemies2.png. WHEEL_T and
  WHEEL_DX must be stage 1's (<base dir>/enemies_spr.inc; --base DIR, by default <out>'s parent): the
  engine assembles one of each.
- --en2 without --m27: EN2 in stage 1's palette and hand maps (the stage .pal given), a lab's blob
  (docs/F5_DESIGN.md section 9, lab 92: map 2 drawn from EN2 with stage 1's types; never shipped).
- Without --en2: the same pictures in both facings in the format above (enemies_spr.bin, as the w4
  study's sheets were made). Not a ROM blob: its keys cannot tell an object palette from another (two
  palettes of a type both take bit 7: refused, but for a comparison with --dupkeys).

Stage 1's free layouts (cf3b, docs/CHARACTERS_FIRST.md): a type in FREE_LAYOUT1, by (type, object palette), has
its pictures' sprites where that table puts them (tools/freelay.py --stage1 --entries: fewer sprites a picture, its
colour error never over the band layout's), the facing to the left the stored layout mirrored (dx -> -14 - dx);
the others are cut in bands as before.

usage: msxenemies.py <set .zip> <maincpu.bin> <pal.bin> <palx.bin> <stage .pal> <out dir> [--m27 [--dupkeys]] [--en2 [--base DIR] [--arc TYPE=PAL,PALX] [--frames TYPE=A,B]] <type hex[:object palette]>...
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
import freelay  # noqa: E402
import m27  # noqa: E402
import sprblob  # noqa: E402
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
MATCH_AS: dict = {}  # stage 1's hand maps, pens of the thugs' palette (OBJ_PALETTE) matched as chosen
MATCH_AS_PAL: dict = {}  # entries (and, by object palette, MATCH_AS_PAL): none since map 1's palette R3
                     # (cf3a; docs/CHARACTERS_FIRST.md). The frozen palette had no orange and no olive:
                     # the skin ramp went by hand to the browns 210, 321 and 430 (its tanned (142, 56, 1)
                     # had gone to the dark brown 310 with the arms), the olive cloth to the greys 222
                     # and 333 (the olive 440 made the fatigues a loud yellow), palette 12's skin a step
                     # lighter (430, 443). R3 holds the thugs' orange 421 and dark olive 221: each pen
                     # takes its nearest entry by the distance above (cf1's previews, which the user
                     # approved, were made so: the olive and orange thugs). Maps 2-7 keep theirs (m27).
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


# Stage 1's free layouts (tools/freelay.py --stage1; cf3b): {(type, object palette): {frame: ((dx, dy, pair), ...)}},
# as tools/m27.py FREE_LAYOUT, for the facing to the right (the left one: freelay.mirrored). Searched for fewer
# sprites a picture under the band layout's colour error: RoboCop's rows and two enemies whole passed the sprite
# table's 32 by themselves on 5.5 % of map 1's ticks with an enemy and 20.0 % of map 3's (main at 5ebfee1), and the
# enemies' pairs were cut then.
FREE_LAYOUT1: dict[tuple[int, int], dict[int, tuple]] = {}
# (cf3b found none: of stage 1's thugs only $01's frame 2 has fewer sprites (8, not 9) within the band layout's error,
# ((-2, -25, 1), (-15, -32, 0), (-9, -14, 0), (-5, -41, 1), (-1, -57, 1)): error 347205 -> 345733, but 78 pixels, not 69,
# whose lightness is 20 or more from the arcade's, and 7, not 6, whose hue turns past 45 degrees: a worse picture.)
# The dys the engine's 216 rule moves where the type stands (tools/m27.py FREE_NOT_DY's reason): stage 1's thugs
# stand on the street at the sprite line 223 (map 1, and maps 3 and 5's streets: the traces of main at 5ebfee1), where
# a row at dy -6 has y 216; their other lines (127, 111, a jump's arc) put that dy below the object's line.
FREE_NOT_DY1 = {0x01: (-6,), 0x2B: (-6,)}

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


def composite(prog: bytes, cells: np.ndarray, typ: int, combo: tuple, facing: bool, arc: np.ndarray,
              unscaled: bool = False):
    """A COMPOSITES picture: its records drawn in order, then scaled: (pens, ax, ay); unscaled: as the
    arcade draws it, at 1:1 (not for the wheels' pictures, made of two)."""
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
    if unscaled:
        return img, -left, -top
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


def en2_spec(prog: bytes, t: str):
    """A type of the EN2 command line, TYPE[:PAL|:any][@FACE][*SCALE]: (type, the object palette its
    pictures are drawn in, the entry's pal byte, the stored facing, the scale, whether any of its
    pieces takes the object's palette)."""
    t, _, s = t.partition("*")
    scale = float(s) if s else 1.0
    t, _, f = t.partition("@")
    face = int(f) if f else 0
    typ, _, opal = t.partition(":")
    typ = int(typ, 16)
    if face not in (0, 1) or not 0 < scale <= 1:
        raise SystemExit(f"{t}: a facing 0 or 1, a scale up to 1")
    if typ in COMPOSITES:
        own = False                     # (drawn in COMPOSITES' palette whatever the object's)
        if s:
            raise SystemExit(f"type {typ:02x}: its scale is COMPOSITES'")
    else:
        own = any(pc[5] == 15 for at in frame_set(prog, typ) for pc in pieces(prog, at))
    if not own:
        if opal:
            raise SystemExit(f"type {typ:02x}: none of its pieces takes the object's palette (+$13)")
        return typ, OBJ_PALETTE, sprblob.ANY_PAL, face, scale, False
    if opal == "any":
        return typ, OBJ_PALETTE, sprblob.ANY_PAL, face, scale, True
    opal = int(opal) if opal else OBJ_PALETTE
    return typ, opal, opal, face, scale, True


def mirror_of(a, b) -> bool:
    """Whether the picture b = (pens, ax, ay) is a's mirror about the object's x (a pixel at x from
    the object at 1 - x: the arcade's other facing, docs/F5_DESIGN.md 2.1)."""
    (img, ax, ay), (img2, ax2, ay2) = a, b
    return (img.shape == img2.shape and ay2 == ay and ax2 == img.shape[1] - 2 - ax
            and bool(np.array_equal(img[:, ::-1], img2)))


def base_converter(arc: np.ndarray, raw: bytes, maps27: bool, pal_name: str = "the palette"):
    """The Converter every type starts from (the pens' distances to the stage palette raw's entries as the
    screen shows them, the hand maps, maps 2-7's entries only with maps27) and what the types' own
    distances are made from: (conv, {dpen, la, lt, shown, msx, pen_lab0})."""
    msx = np.array([((raw[2 * i] >> 4) & 7, raw[2 * i + 1] & 7, raw[2 * i] & 7) for i in range(16)])
    g = grade_pal(raw, GRADE_DEFAULT)
    shown = (np.array([((g[2 * i] >> 4) & 7, g[2 * i + 1] & 7, g[2 * i] & 7) for i in range(16)]) * 255 // 7).astype(np.uint8)
    target = shown.astype(np.float64) if MATCH_SHOWN else msx * 255.0 / 7
    la, lt = lab(arc[256:512].astype(np.float64)), lab(target)
    dpen = (((la[:, None, :] - lt[None]) ** 2) * LAB_W).sum(-1)
    dpen += LIGHT_W * np.maximum(0.0, np.abs(la[:, None, 0] - lt[None, :, 0]) - LIGHT_TOL) ** 2
    match_as, match_as_pal = (m27.MATCH_AS, m27.MATCH_AS_PAL) if maps27 else (MATCH_AS, MATCH_AS_PAL)
    hand = [(OBJ_PALETTE, pen, e) for pen, e in match_as.items()]
    hand += [(p, pen, e) for p, m in match_as_pal.items() for pen, e in m.items()]
    for p, pen, e in hand:
        dpen[16 * p + pen] = (((lt[e][None] - lt) ** 2) * LAB_W).sum(-1)
    if maps27:                      # only the entries maps 2-7 share
        m27.check_core(raw, pal_name)
        for e in range(16):
            if e not in m27.ALLOWED:
                dpen[:, e] = 1e9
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
    return conv, dict(dpen=dpen, la=la, lt=lt, shown=shown, msx=msx, pen_lab0=conv.pen_lab)


def type_distances(conv, base: dict, typ: int, opal: int, own: bool, maps27: bool, spec, full: bool = False) -> None:
    """conv's distances for one type: its own hand maps (tools/m27.py TYPE_MATCH_AS in its object palette
    when its pieces take it; TYPE_PEN_AS in its pieces' own palette), the entries its lines never take
    (TYPE_NEVER), a COMPOSITES type's median."""
    dpen, pen_lab0, lt = base["dpen"], base["pen_lab0"], base["lt"]
    # a box line of one colour takes its pixels' mean colour under squared distances; with 4 boxes
    # abreast the motorcycle has no room for pairs, and the mean of its black frame and tyres and
    # its chrome made it a light grey block: its lines take the colour most of their pixels are
    # near instead (distances, not squared: a median), dark as the arcade's bike
    tdpen, conv.pen_lab = dpen, pen_lab0
    own_maps = {opal: m27.TYPE_MATCH_AS.get(typ, {}).get(opal, {})} if maps27 and own else {}
    if maps27:                      # (THUG2: at 100 % only TYPE_PEN_AS_FULL; each other pen takes its nearest entry)
        own_maps.update(m27.TYPE_PEN_AS_FULL.get(typ, {}) if full else m27.TYPE_PEN_AS.get(typ, {}))
    if any(own_maps.values()):      # (the type's own hand maps: tools/m27.py)
        tdpen, conv.pen_lab = dpen.copy(), pen_lab0.copy()
        for pal, maps in own_maps.items():
            for pen, e in maps.items():
                tdpen[16 * pal + pen] = (((lt[e][None] - lt) ** 2) * LAB_W).sum(-1)
                tdpen[16 * pal + pen][[x for x in range(16) if x not in m27.ALLOWED]] = 1e9
                conv.pen_lab[16 * pal + pen] = lt[e]
    never = m27.TYPE_NEVER.get(typ, ()) if maps27 else ()
    if never:                       # (entries the type's lines never take: tools/m27.py TYPE_NEVER)
        tdpen = tdpen.copy()
        tdpen[:, list(never)] = 1e9
    guard = m27.HUE_GUARD_FULL.get(typ) if full else None
    if guard:                       # (THUG1: a coloured pen's distances to the greys raised, tools/m27.py HUE_GUARD_FULL)
        cp, ce, k = guard
        la, lt = base["la"], base["lt"]
        assert la.shape[0] == tdpen.shape[0], (la.shape, tdpen.shape)
        tdpen = tdpen.copy()
        tdpen[np.ix_(np.hypot(la[:, 1], la[:, 2]) >= cp, np.hypot(lt[:, 1], lt[:, 2]) < ce)] *= k
    grey = m27.GREY_GUARD.get(typ) if maps27 else None
    if grey:                        # (LOOK2: a grey pen's distances to the coloured entries raised, tools/m27.py GREY_GUARD)
        cp, ce, k = grey
        la, lt = base["la"], base["lt"]
        tdpen = tdpen.copy()
        tdpen[np.ix_(np.hypot(la[:, 1], la[:, 2]) < cp, np.hypot(lt[:, 1], lt[:, 2]) >= ce)] *= k
    conv.dpen = np.sqrt(tdpen) if spec and spec.get("median") else tdpen


def m27_converter(set_zip: Path, maincpu: Path, pal: Path, palx: Path, pal2: Path, typ: int, scale_spec: str = ""):
    """The Converter main() uses for one maps 2-7 type of EN2 (tools/freelay.py: its free layouts are found
    with the very distances the conversion applies): (conv, {prog, cells, arc})."""
    prog = maincpu.read_bytes()
    arc = palette(pal.read_bytes(), palx.read_bytes())
    conv, base = base_converter(arc, pal2.read_bytes(), True, str(pal2))
    t, _opal, _pal2, _face, _scale, own = en2_spec(prog, f"{typ:02x}{scale_spec}")
    spec = COMPOSITES.get(typ)
    conv.cap = spec["cap"] if spec else BOB_CAP
    conv.box_cap = spec.get("boxes", 0) if spec else 0
    type_distances(conv, base, t, _opal, own, True, spec, not spec and _scale == 1 and t in m27.FREE_FULL)
    return conv, dict(prog=prog, cells=sprite_cells(set_zip), arc=arc)


def stage1_converter(set_zip: Path, maincpu: Path, pal: Path, palx: Path, stage_pal: Path, typ: int, opal: int):
    """The Converter main() uses for one of stage 1's types (no --m27; tools/freelay.py --stage1): (conv, {prog,
    cells, arc})."""
    prog = maincpu.read_bytes()
    arc = palette(pal.read_bytes(), palx.read_bytes())
    conv, base = base_converter(arc, stage_pal.read_bytes(), False, str(stage_pal))
    spec = COMPOSITES.get(typ)
    conv.cap = spec["cap"] if spec else BOB_CAP
    conv.box_cap = spec.get("boxes", 0) if spec else 0
    type_distances(conv, base, typ, opal, False, False, spec)
    return conv, dict(prog=prog, cells=sprite_cells(set_zip), arc=arc)


def main(argv: list[str]) -> int:
    argv = list(argv)
    maps27, en2, dupkeys = ("--m27" in argv, "--en2" in argv, "--dupkeys" in argv)
    argv = [a for a in argv if a not in ("--m27", "--en2", "--dupkeys")]
    base_dir = None
    if "--base" in argv[:-1]:
        i = argv.index("--base")
        base_dir = Path(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    arc_spec = {}                       # (F12c9) --arc TYPE=PAL,PALX: that type converted under another map's arcade
    keep_frames = {}                    # (F12c9) --frames TYPE=A,B,...: only those frames get pictures of their own; the
    while "--frames" in argv[:-1]:      # others alias the first one kept (records only: the pool shares its sprites)
        i = argv.index("--frames")
        t_s, _, fl_s = argv[i + 1].partition("=")
        keep_frames[int(t_s, 16)] = [int(v) for v in fl_s.split(",")]
        argv = argv[:i] + argv[i + 2:]
    while "--arc" in argv[:-1]:         # palette capture (map 7's president $28: its object palette 5 is not stage 2's)
        i = argv.index("--arc")
        t_s, _, pp = argv[i + 1].partition("=")
        arc_spec[int(t_s, 16)] = pp.split(",")
        argv = argv[:i] + argv[i + 2:]
    if len(argv) < 8 or (dupkeys and not maps27) or (base_dir is not None and not (maps27 or en2)):
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    if maps27:
        m27.guard_out(argv[6])
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    arc = palette(Path(argv[3]).read_bytes(), Path(argv[4]).read_bytes())
    raw = Path(argv[5]).read_bytes()
    out = Path(argv[6])
    out.mkdir(parents=True, exist_ok=True)
    conv, base = base_converter(arc, raw, maps27, argv[5])
    conv0, base0 = conv, base
    arc_over = {t: base_converter(palette(Path(p).read_bytes(), Path(px).read_bytes()), raw, maps27, argv[5])
                for t, (p, px) in arc_spec.items()}
    shown = base["shown"]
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
    ents2 = []          # EN2's entries: [type, pal, gun, flags, frames, first id, object palette, scale %]
    mirrors = 0         # EN2: the stored pictures checked against the arcade's other facing
    npz = {}
    for t in argv[7:]:
        if en2:                                 # TYPE[:PAL|:any][@FACE][*SCALE], one facing stored
            typ, opal, pal2, face, scale, own = en2_spec(prog, t)
            facings = (bool(face),)
        else:
            typ, _, opal = t.partition(":")     # "01:12": type $01 in the object palette 12
            typ, opal = int(typ, 16), int(opal) if opal else OBJ_PALETTE
            facings, scale = (False, True), 1.0
            own = False                         # (stage 1: type_distances reads it only with maps27)
        assert typ < 0x40
        conv, base = arc_over.get(typ, (conv0, base0))  # (F12c9: --arc)
        key = typ | (0x80 if opal != OBJ_PALETTE else 0)
        spec = COMPOSITES.get(typ)
        fs = list(spec["pictures"]) if spec else frame_set(prog, typ)
        if typ in keep_frames:              # (F12c9: --frames)
            ks = keep_frames[typ]
            fs = [at if k + 1 in ks else fs[ks[0] - 1] for k, at in enumerate(fs)]
        xcap = m27.EXTRA_CAP if maps27 and en2 and not spec else {}     # (LOOK3: the extra layer, tools/m27.py)
        conv.cap = spec["cap"] if spec else xcap.get(typ, BOB_CAP)
        conv.box_cap = spec.get("boxes", 0) if spec else 0
        # a box line of one colour takes its pixels' mean colour under squared distances; with 4 boxes
        # abreast the motorcycle has no room for pairs, and the mean of its black frame and tyres and
        # its chrome made it a light grey block: its lines take the colour most of their pixels are
        # near instead (distances, not squared: a median), dark as the arcade's bike
        full_t = en2 and maps27 and not spec and scale == 1 and typ in m27.FREE_FULL     # (THUG1: the Makefile's THUG100=1)
        type_distances(conv, base, typ, opal, own, maps27, spec, full_t)
        full = freelay.full_layouts(conv, {k + 1: picture(prog, at, facings[0], cells, opal, None) for k, at in enumerate(fs)},
                                    m27.FREE_FULL[typ], m27.FREE_NOT_DY.get(typ, ()), f"type {typ:02x}") if full_t else None
        # an armed type's pictures (ARMED: $66F8 draws a gun's record over the frame, by +$1E): every
        # frame with the single shots' pistol (+$1E 1; stage 1's armed records have 1 or 2), then, as
        # the type with bit 6 set, its first frames that hold a gun with the bursts' (+$1E 2)
        armed = typ in ARMED and typ in SPRITE_GUNS
        jobs = [(key, k + 1, at, 1 if armed else 0) for k, at in enumerate(fs)]
        types.append((key, len(fs), len(records)))
        if en2:
            fl = sprblob.F_ONE | (sprblob.F_LEFT if facings[0] else 0)
            drawn = opal if own else 255        # (255: its pieces' own palettes, whatever the object's)
            ents2.append([typ, pal2, 0, fl, len(fs), len(records), drawn, round(100 * (spec["scale"] if spec else scale))])
        if armed:
            n2 = 0
            while n2 < len(fs) and pieces(prog, gun(prog, typ, n2 + 1, 2)):
                n2 += 1
            types.append((key | 0x40, n2, len(records) + 2 * len(fs)))
            jobs += [(key | 0x40, k + 1, fs[k], 2) for k in range(n2)]
            if en2:
                ents2.append([typ, pal2, 2, fl, n2, len(records) + len(fs), drawn, round(100 * scale)])
        looks, anchors, counts, per_line = {}, [], [], []
        for tkey, fr, at, kind in jobs:
            k = fr - 1
            for facing in facings:
                if spec:
                    img, ax, ay = composite(prog, cells, typ, at, facing, arc)
                else:
                    img, ax, ay = picture(prog, at, facing, cells, opal, gun(prog, typ, fr, kind) if kind else None)
                if en2 and not (spec and spec.get("wheels")):
                    # one facing stored: its mirror must be the arcade's other facing, pixel for pixel
                    both = [composite(prog, cells, typ, at, f, arc, unscaled=True) if spec else
                            picture(prog, at, f, cells, opal, gun(prog, typ, fr, kind) if kind else None)
                            for f in (facing, not facing)]
                    if not mirror_of(*both):
                        raise SystemExit(f"type {typ:02x} frame {fr}: its other facing is not its mirror: "
                                         "it cannot be stored in one facing")
                    mirrors += 1
                if not spec and scale != 1:
                    img, ax, ay = scaled(img, ax, ay, scale, arc)
                free = m27.FREE_LAYOUT.get(typ, {}).get(fr) if maps27 and en2 and not spec else None
                not_dy = m27.FREE_NOT_DY.get(typ, ())
                if not maps27 and not en2 and not spec and not kind:    # (stage 1's: FREE_LAYOUT1, cf3b)
                    free = FREE_LAYOUT1.get((typ, opal), {}).get(fr)
                    not_dy = FREE_NOT_DY1.get(typ, ())
                    if free is not None and facing:
                        free = freelay.mirrored(free)
                if full is not None:        # (THUG1: its FREE_FULL layout, cut where the entry says, colours across poses)
                    lay, img = full[fr]["lay"], full[fr]["img"]
                elif free is not None:      # (its stored free layout: tools/freelay.py, tools/m27.py)
                    lay = freelay.apply_layout(conv, img, [(ax + dx, ay + dy, p) for dx, dy, p in free],
                                               f"type {typ:02x} frame {fr}", ay, not_dy)
                else:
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
                main, tail, a1, a1pos, extra = [], [], [], [], []
                lay = list(lay)
                for bi, (y, boxes) in enumerate(lay):
                    ranks = {id(b): r for r, b in enumerate(sorted((b for b in boxes if b["has_b"]), key=lambda b: b["gain"]))}
                    xb = None
                    if typ in xcap and len(boxes) + len(ranks) > BOB_CAP:
                        # (LOOK3) a band past BOB_CAP: its least-gain pair (rank 0, the budget's first cut) is the extra
                        # layer, its box put last so that its B sprite is the band's last in the table (the VDP drops
                        # the later ones past 8 on a line). The band's boxes never overlap (asserted): the picture is
                        # the same in any order
                        xs = sorted(b["x"] for b in boxes)
                        assert all(q - p >= 16 for p, q in zip(xs, xs[1:])), f"type {typ:02x} picture {fr}: boxes overlap"
                        xb = next(b for b in boxes if ranks.get(id(b)) == 0)
                        boxes = [b for b in boxes if b is not xb] + [xb]
                        lay[bi] = (y, boxes)
                    for b in boxes:
                        info = 0
                        if b["has_b"]:
                            if b is xb:
                                extra.append(len(tail))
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
                if en2:                 # (mirrored, a row's dx becomes -dx - 14: a signed byte)
                    assert all(e[1] <= sprblob.MIRROR_DX for e in main), f"type {typ:02x} frame {fr}: a row's dx over {sprblob.MIRROR_DX}"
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
                if extra:                   # (LOOK3) the extra layers' pairs (tail indices; only where there are, so
                    npz[f"extra{pid}"] = np.array(extra, np.int32)  # the other blobs' npz keep their frozen digests)
                npz[f"anchor{pid}"] = np.array((ax, ay))
                if en2:
                    npz[f"face{pid}"] = np.array(int(facing))
                anchors.append((ax, ay))
                counts.append(n)
                per_line.append(max(len(b) + sum(1 for x in b if x["has_b"]) for _, b in lay))
                sheet_items.append((f"{typ:02x}.{name[1:]}", img, look, ax, ay, n))
        over = sum(1 for n in counts if n > MAX_SPR)
        print(f"type {typ:02x}: {len(counts)} pictures; sprites a picture: max {max(counts)}, mean {np.mean(counts):.1f}"
              f" ({over} over {MAX_SPR}); most on a line {max(per_line)}")
    if en2:
        write_en2(out, base_dir, ents2, records, entries, npz, mirrors, not maps27)
    else:
        write_ene(out, types, records, entries, npz, dupkeys)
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
    sheet.save(out / ("enemies2.png" if en2 else "enemies.png"))
    return 0


def write_en2(out: Path, base_dir, ents2: list, records: list, entries: list, npz: dict, mirrors: int,
              stage1: bool = False) -> None:
    """The blob EN2 and its files: the entries sorted as the engine searches them (a type's together in
    the command line's order of types, its gun-2 entries first, an any-palette entry last)."""
    order = []
    for e in ents2:
        if e[0] not in order:
            order.append(e[0])
    ents2 = sorted(ents2, key=lambda e: (order.index(e[0]), e[2] != 2, e[1] == sprblob.ANY_PAL))
    recs = [([(dy, dx, entries[e], info) for dy, dx, e, info in main],
             [(entries[e], band, rank) for e, band, rank in tail]) for main, tail in records]
    try:
        blob = sprblob.en2_pack([tuple(e[:6]) for e in ents2], recs)
    except ValueError as err:
        raise SystemExit(f"EN2: {err}")
    faults = sprblob.en2_check(blob)
    if faults:
        raise SystemExit("EN2: " + "; ".join(faults[:8]))
    assert len(sprblob.first_use(recs)) == len(entries)
    base_dir = base_dir if base_dir is not None else out.parent
    ene = sprblob.equates((base_dir / "enemies_spr.inc").read_text())
    if "dx" in WHEEL and (WHEEL_T, WHEEL["dx"]) != (ene["WHEEL_T"], ene["WHEEL_DX"]):
        raise SystemExit(f"the wheels: WHEEL_T {WHEEL_T}, WHEEL_DX {WHEEL['dx']} are not stage 1's "
                         f"({ene['WHEEL_T']}, {ene['WHEEL_DX']}): the engine assembles one of each")
    npz["types"] = np.array(ents2, np.int32)
    np.savez_compressed(out / "enemies2.npz", **npz)
    (out / "enemies2.bin").write_bytes(blob)
    _e, index_at = sprblob.en2_entries(blob)
    (out / "enemies2.inc").write_text("\n".join([
        ("; generated by tools/msxenemies.py --en2 (stage 1's palette: a lab's blob): the enemies' pictures, one facing each"
         if stage1 else "; generated by tools/msxenemies.py --m27 --en2: the enemies' pictures of maps 2-7, one facing each"),
        "; (the blob EN2: tools/sprblob.py; WHEEL_T and WHEEL_DX are stage 1's, enemies_spr.inc)",
        f"EN2_BANKS:   equ {len(blob) // BANK}",
        f"EN2_ENTRIES: equ {len(ents2)}",
        f"EN2_INDEX:   equ {index_at}           ; (the word at 0040h)",
        f"EN2_PICS:    equ {len(records)}",
        f"EN2_POOL:    equ {len(entries)}",
    ]) + "\n")
    print(f"EN2: {len(ents2)} entries, {len(records)} pictures in one facing ({mirrors} checked against the "
          f"arcade's other facing), {len(entries)} distinct sprites in the pool; data {len(blob) // BANK} banks")
    for typ, pal, gn, fl, nf, first, opal, sc in ents2:
        print(f"  type {typ:02x} pal {'any' if pal == sprblob.ANY_PAL else pal}{' gun 2' if gn else ''}: frames 1-{nf}, "
              f"ids {first}-{first + nf - 1}, drawn in {'its own palettes' if opal == 255 else f'palette {opal}'}"
              f"{f' at {sc} %' if sc != 100 else ''}, stored facing {'left' if fl & sprblob.F_LEFT else 'right'}")
    if "dx" not in WHEEL:
        print("  (no wheels $06 in this set)")


def write_ene(out: Path, types: list, records: list, entries: list, npz: dict, dupkeys: bool) -> None:
    """The blob ENE (stage 1's format: see FORMAT) and its files."""
    keys = [t[0] for t in types]
    if len(set(keys)) != len(keys) and not dupkeys:
        raise SystemExit("two types' pictures under one key (" + " ".join(f"{k:02x}" for k in keys) +
                         "): the engine finds only the first (maps 2-7's palettes need --en2)")
    assert len(records) <= 256, "the engine's DR_PIC is a byte in this format"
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


if __name__ == "__main__":
    sys.exit(main(sys.argv))
