#!/usr/bin/env python3
"""Checks a dumped MSX picture against what the conversions say it must show (zero glitches).

Takes a dump made where the VBL hook has just set a tick's display (tools/openmsx_game.tcl,
rg_dump_shown: VRAM, VDP registers, palette and RAM agree there), renders it with the VDP model
(tools/msxscreen.py, openMSX's logic: SP2, R#26/R#27, R#18, R#23, sprite mode 2 with the CC bit),
and builds the expected picture:

- the play field: the converted stage (build/conv/stage<N>.til and .map) at the camera in RAM
  (cam_x; lines from R#23), where the display shows it (V9958: right of the 8 masked pixels; V9938:
  within the page as R#18 shifts it); on the V9958 with its own cells (stage<N>.v58: stage 1's
  police car 8 pixels on); a prop's animated cell (stage<N>.anim, .anim58 on the V9958: the car's
  light) in its phase in RAM (an_phase);
- RoboCop (not on a tick a new life's blink hides him, r_hid): his composition's MSX look (tools/msxsprites.py, robocop_spr.npz) with its anchor at his
  position in RAM, one line higher when a sprite would have had y 216, cut at the edges of the
  display (V9958: the 8 masked pixels; V9938: the border R#18 uncovers), as the arcade's screen
  cuts him: nothing may come round to the other side;
- a hit's flash (r_hurt for him, en_flash for the enemy): the silhouette in FLASH_COL;
- the sprites in the attribute table's order, a later row behind an earlier one: in a build whose
  labels have r_place (the map 1 fidelity step) the arcade's, the last entry on top (MAP2_TRUTH 2.9):
  an enemy slot holding an explosion ($0E, list 4) on top, then his shots, the bullets, RoboCop, the
  other enemies, the ITEM marker (its labels have mk_st; mark.npz beside the stage: the solids' list,
  behind every sprite; CHECKFRAME_NOMARK=1 leaves it out of the model, a negative control; b4g: its
  rows on a line where 8 sprites stand before its entry are left out, as the VDP does: characters
  first's rule for the effects, docs/CHARACTERS_FIRST.md "The proposal", D covering only the
  projectiles; CHECKFRAME_MKCUT=0 draws every row, the old model); since cf2
  (labels with p2_place: characters first) the shots and bullets in two tiers, tier 1 (room on all
  their lines) in front of RoboCop and the enemies, tier 2 (sh_t2's bit, the bullet's +13 bit 2: room for
  their pixels' lines only) behind them, in front of the marker; in older builds the enemies, RoboCop,
  the bullets, the shots (CHECKFRAME_ORDER=old, arcade, notier (the arcade's, every projectile in
  front), behind (the tiers', tier 1 behind the characters as tier 2) or flat, the arcade's without list 4
  on top, forces one: the negative controls);
- the scenery pieces in front of the sprites (F5's b5, labels with SDR_PC; the stage's .pieces beside its .til:
  map 2's rubble and railings, drawn into its tiles): RoboCop's and the enemies' sprites show no pixel where a
  piece is opaque (msx/pieces.asm masks their patterns there), the shots, the bullets and the marker do, and so
  do the VDP's pictures; at the piece's place as the scenery shows it (with a shake's lines);
  CHECKFRAME_NOPIECES=1 leaves the masks out of the model (a negative control);
- (b6j, VN-20) a passenger on its way out of map 2's van (VN_WO 9-25, the street slot) shows no pixel where
  the van's body is opaque (msx/pieces.asm pq_van); CHECKFRAME_NOVANMASK=1 leaves that out (a negative control);
- item D's projectiles (cf2d, labels with pv_slot): each one the VDP drew, pasted where pv_slot says it
  was drawn (CHECKFRAME_NOPV=1 leaves them out: a negative control); since cf2e (labels with PV_FLAGS) a
  dump whose pv_due says the last picture's job never ran (the projectiles stood a picture) or a
  projectile switched in was not drawn fails whatever its pixels;
- the shots: each one's sprite (SHOTS kind by aim) centred on it (one the sprite budget left out this
  tick, shot_hid, is not drawn: cf2's tier 3); weapon 2's (maps 2-7's set: w2.npz, tools/msxw2.py) two sprites at its
  offsets, the first in its slot's row, the second in the first free slot's (msx/solids.asm x_sd_w2d);
- the enemies' bullets (eb_tab): each one the engine keeps this tick (on the sprite plane, not left
  out by the budget), its sprite (EBULLETS kind by direction, the spark while it shows) where the
  engine placed it;
- the enemies (M3, given the enemies' .npz), two slots: each one's picture's MSX look
  (tools/msxenemies.py, its draw block's DR_PIC: a word in a build whose labels have DR_MIR, F5a's
  step a3; a byte before; with DR_MIR, bit 15, the picture mirrored: x to 1 - x about its anchor, F5a's
  a4; in a map whose st_ebank is set, EN2's pictures: m27/enemies2.npz beside the npz given, F5a a5) with
  its anchor at its position in RAM (its slot's
  block), the slot up high in front of the street's, its pairs the budget cut (en_cut from its DR_PB) in their
  one-layer versions, with its own 216 rule and the same cuts at the edges (not drawn on a tick its
  engine hides it, en_hid);
- a test build's tag (top left) is left out while it is drawn with sprites (TAGSPR; since test28 it is in
  the HUD, and the box is compared);
- the border: R#7 must be entry BORDER, and the columns the display uncovers (the V9958's 8 masked
  columns, R#25's MSK, which must be on; the V9938's R#18 shift) must show it;
- the play field is display lines 0-PLAY_H-1; under it the HUD's strip (layout C, tools/msxhud.py),
  rendered with the registers and colours the split sets (the strip's scroll, no border mask, no
  sprites, split_list's colours 8-15, which must be tools/msxhud.py's hud_palette), must show the cells
  of h_row (the tick's row), and h_row must be what the latched values (h_e, the time, the score, the
  boss) make;
- the palette: the VDP's must be the stage's as shown (build/conv/stage<N>.show.pal, else .pal) under
  the colour grade in RAM
  (tools/msxgrade.py; a test build's keys 1-3 switch it).
Every label a part of the check needs is required: labels without one stop the check (exit 2, "the
check cannot judge"), never switch that part off.

The conversions (map 2's look, 2026-11-14): `auto CONV` in place of the stage and the npz files takes
the set of the map the dump's RAM says (st_map): tools/convsets.py's files(CONV, map), stage 1's for
map 1 and the maps not yet BUILT, build/conv/m27's for the others (their scenery, palette, RoboCop with
the maps 2-7 flash and shots, EN2, the explosion, the grenade, the bike's colours), ED-209 and the HUD
stage 1's; the enemies' blob must be the set's (st_ebank set for EN2: "SET NOT AS ITS MAP'S"
otherwise). Each gunman up high is drawn from the atlas of his object palette (fo_blk's en_pal: 8 the
second one where the set has it). Each enemy sprite slot's picture must be the one its logic makes
(the type, +$13, +$1E, the frame and facing in its slot's block, looked up in the set's blob as the
engine's en_rec and en2_rec do): a DR_PIC that differs ("PICTURE NOT AS ITS TYPE MAKES IT") fails the
frame whatever the pixels. The negative controls: CHECKFRAME_SET=st1|m27 forces a set,
CHECKFRAME_ATLAS=one draws every gunman from palette 10's atlas.

Prints the pixels that differ (none: "exact") and writes PREFIX_diff.png (differences in magenta
over a darkened picture) when there are some.

usage: checkframe.py <dump prefix> <ROM .labels> <stage prefix (build/conv/stage1)> <robocop_spr.npz> [enemies_spr.npz]
       checkframe.py <dump prefix> <ROM .labels> auto <conv dir (build/conv)>
(needs numpy and Pillow)
"""
from __future__ import annotations

import os
import re
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import convsets  # noqa: E402
import sprblob  # noqa: E402
from msxgrade import GRADES, grade_pal  # noqa: E402
from msxscreen import render, split_band  # noqa: E402
import msxhud  # noqa: E402

VIEW_Y = 34
FALL_PX = 7                             # a mover's top falling speed, px a tick (en_vy 1792: map 1's bike, FIX33)
PLAY_H = 200
_SHOWN: dict = {}     # (UX1b2) the strip as shown, for CHECKFRAME_SHOWN
PRESS_LAG = 18                  # (F7t3k) map 4's presses: the y drawn may lag the press's by this, the lift's rule
WORLD_X0 = 256
TAG_BOX = (0, 0, 96, 20)        # x0, y0, x1, y1 of a test build's tag (its text and his energy; up to 8 px
                                # further right on the V9938, R#18 moving the sprites) while TAGSPR draws it
BORDER = 1                      # R#7: the border is entry 1, black (msx/scrinit_far.asm; test68: entry 0 is the
                                # stage's own colour, TP on)
REQUIRED = ("VARS", "is9958", "cam_x", "cam_y", "st_viewy", "st_flags", "cr_sh", "cr_jk", "fo_pic", "fo_blk", "FO_DY",
            "SL_Y", "fo_st", "ED_PH", "tc_slot", "ex_job", "an_phase", "GNR", "cut_mask", "r_hid", "r_hurt", "shot_hid",
            "eb_tab", "sl_blk", "grade", "h_row", "h_wp", "split_list", "TAGSPR", "HUD_GAP_X")


def labels(path: Path) -> dict[str, int]:
    out = {}
    for line in path.read_text().splitlines():
        m = re.match(r"(\w+):\s+equ\s+\$([0-9a-fA-F]+)", line)
        if m:
            v = int(m.group(2), 16)
            out[m.group(1)] = v - (1 << 32) if v >= 1 << 31 else v     # (z80asm writes negatives in 32 bits)
    return out


def stage_indices(prefix: Path, v58: bool = False, crates=None, solid_cells=None) -> np.ndarray:
    """The stage's picture as indices (16 lines a map row, a map column 16 px); crates: each stack's state on the
    pages (msx/crates.asm's cr_sh), its cells' tiles from tools/msxlevel.py's .crates; solid_cells: maps 2-7's
    solids' cells as their objects' states on the pages make them, [(col, row, tile)] (F5's b4b)."""
    til = prefix.with_suffix(".til").read_bytes()
    tmap = prefix.with_suffix(".map").read_bytes()
    n = len(til) // 128
    tiles = np.frombuffer(til, np.uint8).reshape(n, 16, 8)
    pix = np.zeros((n, 16, 16), np.uint8)
    pix[:, :, 0::2] = tiles >> 4
    pix[:, :, 1::2] = tiles & 15
    cells = np.array(struct.unpack(f"<{len(tmap) // 2}H", tmap))
    png = prefix.with_suffix(".png")            # (the columns from the picture's width, as tools/mkrom.py:
    cols = (int.from_bytes(png.read_bytes()[16:20], "big") // 16 if png.exists()   # the maps of more
            else len(cells) // 16)                                                  # than 16 rows, F4)
    rows = len(cells) // cols
    cells = cells.reshape(rows, cols)
    patch = prefix.with_suffix(".v58")
    if v58 and patch.exists():          # the V9958's own cells (msx/vdp.asm's map_load)
        for line in patch.read_text().splitlines():
            c, r, t = (int(v) for v in line.split())
            cells[r, c] = t
    cfile = prefix.with_suffix(".crates")
    if crates is not None and cfile.exists():
        k = -1
        for line in cfile.read_text().splitlines():
            f = line.split()
            if f[0] == "stack":
                k += 1
                c0, r0, nc, nr = (int(v) for v in f[1:5])
            elif f[0] == "state" and k < len(crates) and int(f[1]) == crates[k]:
                ts = [int(v) for v in f[2:]]
                for i, t in enumerate(ts):
                    cells[r0 + i // nc, c0 + i % nc] = t
    for c, r, t in solid_cells or []:
        cells[r, c] = t
    bad = [(c, r, int(cells[r, c])) for r, c in zip(*np.nonzero(cells >= n))]
    if bad:     # (F12c13) a cell's tile past the stage's: the game's states out of range (the FS-A1GT's map 7: its fighters'
        # pairs 41-44 at FF_MP7 + 82 under the page-flip sync's list VF_DL, rectangles for states, tile 435 of 412, an
        # IndexError on every dump); the cells named and drawn as tile 0, so that the view is still judged
        print(f"{prefix.name}: WARNING cells with tiles past the stage's {n} (the game's states out of range): {bad}")
        cells = np.where(cells >= n, 0, cells)
    return pix[cells].transpose(0, 2, 1, 3).reshape(16 * rows, cols * 16)


def solids_of(prefix: Path):
    """Maps 2-7's solids (tools/msxlevel.py's .solids; F5's b4b, msx/solids.asm): (objects [(type, x, y,
    points, next, kind)], cells [(col, row, k1, k2, tiles)]; k2 -1 none), or None without the file."""
    sfile = prefix.with_suffix(".solids")
    if not sfile.exists():
        return None
    objs, cells = [], []
    FF_ROWS.clear()
    FF_TYPES.clear()
    for line in sfile.read_text().splitlines():
        f = line.split()
        if f[0] == "ff":                        # (F10b) a fixed fighter: its column's lowest row (y - 15)
            FF_ROWS.append((int(f[5]) - 15 - 256) // 16)
            FF_TYPES.append(int(f[2]))
        elif f[0] == "obj":
            objs.append(tuple(int(v) for v in f[1:]))
        elif f[0] == "cell":
            cells.append(tuple(int(v) for v in f[1:5]) + ([int(v) for v in f[5:]],))
    return objs, cells


LAG_TICKS = int(os.environ.get("CHECKFRAME_LAG", "12"))     # (F5x) a solid's redraw may lag its state so long


def rdb_b(prefix: str, lab: dict, name: str) -> int:
    """A byte of RAM2 (D000h-D6FFh: cr_tk, cr_jc, cr_jst) from the dump's .ramd."""
    return Path(prefix + ".ramd").read_bytes()[lab[name] - 0xD000]


FF_ROWS: list = []      # (F10b) solids_of's fixed fighters' lowest rows
FF_TYPES: list = []     # (M6b4b) and their types: the laser's place by its cell (tools/levelprops.py fighter_place)
FF_SH: list = []        # (F10b) their states on the pages (FF_SH in the dump's .ramc)
LA_BAD: list = []       # (LZ1) a ceiling laser not in its held look on a Z80 machine


def solid_tile(objs, cell, states) -> int:
    """A solid's cell's tile by its objects' states (msx/ramx.asm sd_hook's rule): one object absent 0,
    present 1; two none 0, k1 1, k2 2, both 3; a bar's cell i (from its frame 1's, y - 55) in frame f:
    f <= i its background, f = i + 1 its foot, else its shaft. One object: its state (0, 1; F7t1: the animated
    scenery's frame 0-3)."""
    c, r, k1, k2, ts = cell
    if k2 >= 64:                                # (F10b) a fixed fighter's cell (msx/scroll.asm sdh_ff's rule)
        st, j = FF_SH[k2 - 64], FF_ROWS[k2 - 64] - r
        if FF_TYPES[k2 - 64] == 0x18:           # (M6b4b) the laser: its top cell place 0, the six below 1
            j = 0 if j == 6 else 1
        return ts[0] if st <= j else ts[1] + st - j - 1
    if objs[k1][5] == 2:
        i = r - (objs[k1][2] - 55 - 256) // 16
        f = states[k1]
        return ts[0 if f <= i else 1 if f == i + 1 else 2]
    if k2 < 0:
        return ts[states[k1]]
    return ts[(1 if states[k1] else 0) + (2 if states[k2] else 0)]


def crate_boxes(prefix: Path) -> list:
    """Each stack's cells' box (c0, r0, nc, nr) from the .crates file."""
    cfile = prefix.with_suffix(".crates")
    if not cfile.exists():
        return []
    return [tuple(int(v) for v in l.split()[1:5]) for l in cfile.read_text().splitlines() if l.startswith("stack")]


def crate_items(prefix: Path) -> list:
    """Each stack's item objects from the .crates file: {bit: (x, y, type)} for its crate below (bit 2)
    when it holds an item (type 6 or 7) and its pickup (bit 4); {} for a stack without an item."""
    cfile = prefix.with_suffix(".crates")
    if not cfile.exists():
        return []
    out = []
    for l in cfile.read_text().splitlines():
        w = l.split()
        if w and w[0] == "stack":
            out.append({})
        elif w and w[0] == "crate" and out:
            bit, x, y, t = (int(v) for v in w[1:5])
            if (bit == 2 and t in (6, 7)) or bit == 4:
                out[-1][bit] = (x, y, t)
    return [o if 2 in o or 4 in o else {} for o in out]


def ene_find(blob: bytes, ntypes: int, typ: int, pal: int, gun: int, frame: int, facing: int):
    """Stage 1's blob ENE as msx/budget.asm en_rec searches it: (the picture, 0) or None. Its type table:
    a key (the type, bit 7 in object palette 12, bit 6 the bursts' gun), the frames, the first id."""
    def find(key):
        for i in range(ntypes):
            if blob[4 * i] == key:
                return i
        return None
    key = typ | (0x80 if pal == 0x0C else 0)
    i = None
    if gun == 2:
        i = find(key | 0x40)
        if i is not None and not frame - 1 < blob[4 * i + 1]:
            i = None
    if i is None:
        i = find(key)
    if i is None:
        return None
    return struct.unpack_from("<H", blob, 4 * i + 2)[0] + 2 * (frame - 1) + (facing & 1), 0


def marker_cut(vram: bytes, regs: list[int], split, lines: int, pat: int) -> set[int]:
    """(b4g) The display lines on which the VDP leaves out the sprite whose pattern is 'pat' (the ITEM
    marker's $165 or $166: MK_SLOT's): 8 sprites before its entry on the line, in the table shown there
    (msxscreen.sprite_line's rule, the second table from the split's line on)."""
    out, rg = set(), list(regs)
    if os.environ.get("CHECKFRAME_MKCUT") == "0":
        return out
    for y in range(lines):
        if split and y == split[0]:
            rg[5] = split[1]
        base = ((rg[11] << 15) | (rg[5] << 7)) & 0x1FC00
        n = 0
        for i in range(32):
            sat = base + 512 + 4 * i
            if vram[sat] == 216:
                break
            if (y - 1 + rg[23] - vram[sat]) & 0xFF >= 16:
                continue
            if vram[sat + 2] & 0xFC == pat and n >= 8:
                out.add(y)
                break
            n += 1
    return out


def chain_cut(vram: bytes, regs: list[int], split, lines: int, first: int, n: int) -> list[set[int]]:
    """(F8c5) For each of the n entries from 'first' (map 3's chain: msx/crane.asm x_ch), the display lines on which
    the VDP leaves it out: 8 sprites before it on the line, in the table shown there (marker_cut's rule)."""
    out, rg = [set() for _ in range(n)], list(regs)
    if os.environ.get("CHECKFRAME_MKCUT") == "0" or not n:
        return out
    for y in range(lines):
        if split and y == split[0]:
            rg[5] = split[1]
        base = ((rg[11] << 15) | (rg[5] << 7)) & 0x1FC00
        k = 0
        for i in range(32):
            sat = base + 512 + 4 * i
            if vram[sat] == 216:
                break
            if (y - 1 + rg[23] - vram[sat]) & 0xFF >= 16:
                continue
            if k >= 8 and first <= i < first + n:
                out[i - first].add(y)
            k += 1
    return out


def main(argv: list[str]) -> int:
    auto = len(argv) == 5 and argv[3] == "auto"
    if len(argv) not in (5, 6):
        print(__doc__.strip().splitlines()[-3], file=sys.stderr)
        return 2
    prefix = argv[1]
    vram = Path(prefix + ".vram").read_bytes()
    regs = [int(v) for v in Path(prefix + ".regs").read_text().split()]
    pal = [int(v) for v in Path(prefix + ".pal").read_text().split()]
    ram = Path(prefix + ".ram").read_bytes()
    lab = labels(Path(argv[2]))
    far23 = Path(argv[2]).with_name(Path(argv[2]).stem + ".far23.labels")    # (F10f3) FAR23's labels: map 5's robots' blocks
    labf = labels(far23) if far23.exists() else {}
    miss = [n for n in REQUIRED + (("st_map",) if auto else ()) if n not in lab]
    if miss:                                    # (a part of the check would be switched off: none is)
        print(f"{prefix}: the check cannot judge: the labels have no {', '.join(miss)}")
        return 2

    def ram_b(name: str) -> int:
        return ram[lab[name] - 0xE000]

    def ram_w(name: str) -> int:
        return struct.unpack_from("<H", ram, lab[name] - 0xE000)[0]

    if auto:                                    # (the set of the map the RAM says: tools/convsets.py)
        try:
            F = convsets.files(Path(argv[4]), ram_b("st_map"), os.environ.get("CHECKFRAME_SET") or None)
        except ValueError as e:
            print(f"{prefix}: the check cannot judge: {e}")
            return 2
    else:                                       # (the stage's folder holds the others; EN2 in its m27/)
        d = Path(argv[3]).parent
        F = {"set": None, "stage": Path(argv[3]), "robocop": Path(argv[4]),
             "enemies": Path(argv[5]) if len(argv) == 6 else None, "enemies_format": None,
             "field": {10: d / "field.npz"}, "boom": d / "boom.npz", "gren": d / "gren.npz",
             "bike": d / "bike.npz", "ed209": d / "ed209.npz", "hud": d / "hud.bin"}
    stage = stage_indices(F["stage"])
    spr = np.load(F["robocop"])

    global VIEW_Y                               # (the view's first map line: the vertical maps' camera,
    if "st_viewy" in lab:                       # F4: cam_y - 256 + st_viewy; 34 in maps 1 and 5)
        VIEW_Y = ram_w("cam_y") - 256 + ram_b("st_viewy")
    vert = "st_flags" in lab and bool(ram_b("st_flags") & 1)
    split, split_bad = None, []                 # (cf4b: a second sprite table from the switch's line on: the
    if regs[5] not in (0xD7, 0xDF) or regs[11] != 3:    # (HF1) the tables are the registers', never assumed: R#5
        split_bad.append(f"R#5 {regs[5]:02X} R#11 {regs[11]:02X}: not a sprite set's table A (D7h, DFh; R#11 3)")
    if "CUR_SW" in lab and ram_b("CUR_SW"):     # band's lines must show the same sprites in both tables)
        s = ((ram_b("CUR_SW") + 2 - regs[23]) & 255)
        r5b = regs[5] ^ 0x28                    # (HF1: table B from the register, not from RAM's CUR_R5)
        if regs[5] != ram_b("CUR_R5"):
            split_bad.append(f"R#5 {regs[5]:02X} is not table A's {ram_b('CUR_R5'):02X}")
        band = split_band(vram, regs, s, r5b)
        if band:
            split_bad.append(f"SPLIT BAND BROKEN: the tables differ on line(s) {band} of the band around S {s}")
        split = (s + 1, r5b)                    # (any landing in the band shows the same: openMSX's S+1)
    w, h, rows = render(vram, regs, pal, split)
    shown = np.frombuffer(b"".join(rows), np.uint8).reshape(h, w, 3)
    rgb = np.array([((pal[2 * i] >> 4) * 255 // 7, (pal[2 * i + 1] & 7) * 255 // 7, (pal[2 * i] & 7) * 255 // 7)
                    for i in range(16)], np.uint8)

    v9958 = ram_b("is9958") != 0
    boxes = crate_boxes(F["stage"])
    cr_drawn = [ram[lab["cr_sh"] - 0xE000 + k] for k in range(len(boxes))] if "cr_sh" in lab else None
    sol = solids_of(F["stage"])                 # maps 2-7's solids (F5's b4b): their states on the pages, in
    sol_sh = sol_cells = None                   # the dump's .ramc (H_BLK + SDO_SH)
    if sol is not None and not ram_b("st_one"):
        rc = Path(prefix + ".ramc")
        need = [n for n in ("H_BLK", "SDO_ST", "SDO_SH", "SDO_MK", "SDO_PT") if n not in lab]
        if need or not rc.exists():
            print(f"{prefix}: the check cannot judge: the solids' states (labels {need}, .ramc {rc.exists()})")
            return 2
        rcb = rc.read_bytes()
        sol_sh = [rcb[lab["H_BLK"] + lab["SDO_SH"] - 0xC100 + k] for k in range(len(sol[0]))]
        if FF_ROWS:                             # (F10b) the fixed fighters' states on the pages
            if "FF_SH" not in lab:
                print(f"{prefix}: the check cannot judge: the fixed fighters' states (label FF_SH)")
                return 2
            ffa, ffs = lab["FF_SH"], lab.get("FF_STEP", 1)
            ffm = ffa - 1                       # FF_MP: the pairs (FF_MP, FF_SH) a record
            r8f = Path(prefix + ".ram8")
            if "FF_BASE" in lab and r8f.exists():   # (F12a5) M7_ON 1: the map's pairs from FF_BASE (map 7's FF_MP7)
                r8v = r8f.read_bytes()
                ffm = r8v[lab["FF_BASE"] - 0xC000] | r8v[lab["FF_BASE"] - 0xC000 + 1] << 8
                ffa = ffm + 1
            rcd0, rff = Path(prefix + ".ramcd"), Path(prefix + ".ramf")
            fjb = None                          # (F12c14) FF_JOB and FF_K's dump when the pairs lie out of MAPRAM's
            if ffa >= 0xF200:                   # (F12c14) map 7's pairs at FF_MP7, F580h (the BIOS's BUF): the dump's
                ffb, ffo = (rff.read_bytes() if rff.exists() else b""), 0xF200  # .ramf, F200h-F5FFh since F12c14
                if len(ffb) < ffa - ffo + ffs * len(FF_ROWS) or not r8f.exists():
                    print(f"{prefix}: the check cannot judge: the fixed fighters' states (.ramf to F5FFh, or .ram8, missing)")
                    return 2
                fjb, fjo = r8f.read_bytes(), 0xC000
            elif ffa >= 0xC200 and rcd0.exists():     # (F12a2, F12a5) map 7's pairs at CB80h, in the dump's .ramcd (C000h-DFFFh)
                ffb, ffo = rcd0.read_bytes(), 0xC000
            elif ffa >= 0xC100:
                ffb, ffo = rcb, 0xC100
            else:                               # (F10b2) the row table's tail: the dump's .ram8 (C000h-C0FFh)
                r8 = Path(prefix + ".ram8")
                if not r8.exists():
                    print(f"{prefix}: the check cannot judge: the fixed fighters' states (.ram8 missing)")
                    return 2
                ffb, ffo = r8.read_bytes(), 0xC000
            if fjb is None:
                fjb, fjo = ffb, ffo
            FF_SH[:] = [ffb[ffa - ffo + ffs * k] for k in range(len(FF_ROWS))]
            if "FF_JOB" in lab and fjb[lab["FF_JOB"] - fjo] and ram_b("cr_jk") != fjb[lab["FF_K"] - fjo] + 1:
                # (F10b3) the fighters' job asked (FF_JOB) and no longer under way (cr_jk not theirs: no other
                # job starts while it runs): it has ended, the pages show FF_MP; msx/far23.asm ff_pic copies
                # FF_MP into FF_SH only at a later tick with no job under way (a4's failing pictures: F10b3)
                FF_SH[:] = [ffb[ffm - ffo + ffs * k] for k in range(len(FF_ROWS))]
            LA_BAD.clear()
            if "LA_HOLD" in lab and "cpu_r8" in lab and not ram_b("cpu_r8"):
                # (LZ1) the ceiling laser's held look on the Z80 machines (msx/fighters.inc ffc2): the pages show its
                # beam in frame LA_HOLD alone (0 none, 1 the emitter); the turbo R's R800 draws every frame 2-5
                held = lab["LA_HOLD"]
                bad = [(k, s) for k, s in enumerate(FF_SH) if FF_TYPES[k] == 0x18 and s > 1 and s != held]
                if bad:
                    LA_BAD.append(f"LASER NOT HELD: (record, frame) {bad} on the pages, the Z80 machines' held look "
                                  f"keeps frame {held}")
        sol_cells = [(c[0], c[1], solid_tile(sol[0], c, sol_sh)) for c in sol[1]]
    # (F5x) the redrawn object's cells (cr_jk - 1, until F5x unchecked): each must show its tile in the state on the
    # pages (SDO_SH) or in the state the job draws (cr_jst), whichever the picture's pixels match more; the one under
    # way (cr_jc, its command may be running at the dump) unchecked. A cell still old once the job is older than
    # LAG_TICKS ticks (cr_tk - sd_jt, the dump's .ramx) is a fault. And a cell's part put into the mover's cache whose
    # picture is not yet drawn again (sd_mrq, msx/mcell_far.asm): the solids' cells under the box drawn unchecked.
    sol_bad, jk_skip, jk_pend, jk_note = [], [], None, ""
    sol_bad += LA_BAD                           # (LZ1)
    LA_BAD.clear()
    rxp = Path(prefix + ".ramx")
    rxb = rxp.read_bytes() if rxp.exists() else None
    if sol_sh is not None and rxb is not None and "sd_mrq" in lab and rxb[lab["sd_mrq"] - 0xC500] \
            and Path(prefix + ".ramf").exists() and "GNR" in lab:
        bq0 = Path(prefix + ".ramf").read_bytes()[36:64]
        if bq0[2] | bq0[3] << 8 != 0xFFFF:
            py0 = bq0[4]
            if vert and "dr0" in lab:
                py0 = 16 * ram_b("dr0") + ((py0 - 16 * ram_b("dr0")) & 255)
            jk_pend = (bq0[2] | bq0[3] << 8, py0, bq0[5], bq0[6])
    mv_cover = None
    if sol_sh is not None and 0 < ram_b("cr_jk") <= len(sol[0]) and Path(prefix + ".ramf").exists() and "GNR" in lab:
        # (INT8) the mover's own opaque pixels as drawn (its box's part of its picture, as pasted below) are no
        # witnesses of a redrawn cell's tile: on e_m2 at 54.2 s, 56 of the taker's pixels against 8 voted the bar's cell
        # (33,12) new while the only stage pixels that tell its two tiles apart (2, in his clear pixels) showed the old
        # one, the cell 4 ticks into its wait for the mover's cache (msx/mcell_far.asm), within LAG_TICKS
        mq = Path(prefix + ".ramf").read_bytes()[36:64]
        mdx, mline, mdw, mdh, mdp, mdf = mq[2] | mq[3] << 8, mq[4], mq[5], mq[6], mq[7], mq[8] & 1
        mkz = Path(F["bike"])
        if "vm_cls" in lab and ram_b("vm_cls") == 2:
            mkz = Path(F.get("taker") or Path(argv[3]).parent / "m27" / "taker.npz")
        if mdx != 0xFFFF and mkz.exists() and f"p{mdp}_{mdf}" in np.load(mkz).files:
            mpic = np.load(mkz)[f"p{mdp}_{mdf}"]
            mpx = mq[9] | mq[10] << 8
            if vert and "dr0" in lab:           # (box_line's map line, below)
                mline = 16 * ram_b("dr0") + ((mline - 16 * ram_b("dr0")) & 255)
            elif vert:
                mline = VIEW_Y + ((mline - VIEW_Y) & 255)
            mvt = ram_b("vm_dvt") if "vm_dvt" in lab else 0
            mu0, mu1 = max(0, mdx - mpx), min(mpic.shape[1], mdx + mdw - mpx)
            mpart = mpic[mvt:mvt + mdh, mu0:mu1] > 0
            mn = max(0, min(mpart.shape[0], stage.shape[0] - mline))
            mw = max(0, min(mpart.shape[1], stage.shape[1] - mpx - mu0))
            if mn and mw:
                mv_cover = np.zeros(stage.shape[:2], bool)
                mv_cover[mline:mline + mn, mpx + mu0:mpx + mu0 + mw] = mpart[:mn, :mw]
    if sol_sh is not None and 0 < ram_b("cr_jk") <= len(sol[0]):
        jk = ram_b("cr_jk") - 1
        st_new = list(sol_sh)
        st_new[jk] = rdb_b(prefix, lab, "cr_jst")
        new_cells = [(c[0], c[1], solid_tile(sol[0], c, st_new)) for c in sol[1]]
        redraw = [i for i, c in enumerate(sol[1]) if jk in (c[2], c[3]) and new_cells[i][2] != sol_cells[i][2]]
        if redraw:
            s_old = stage_indices(F["stage"], v9958, cr_drawn, sol_cells)
            s_new = stage_indices(F["stage"], v9958, cr_drawn, new_cells)
            cam0 = ram_w("cam_x")
            shown_pf = shown[:PLAY_H]
            lag, chosen = [], list(sol_cells)
            shk0 = 0                            # (F5x2: the vertical maps' shake moves the scenery, as below)
            if "shk_y" in lab and vert:
                shk0 = ram_b("shk_y")
                shk0 = shk0 - 256 if shk0 >= 128 else shk0
            if v9958:                           # (the border columns the display uncovers: no witness there)
                bx_lo, bx_hi = 8, 256
            else:
                adj0 = ((regs[18] & 15) ^ 7) - 7
                bx_lo, bx_hi = max(0, adj0), min(256, 256 + adj0)
            jc_run = rdb_b(prefix, lab, "cr_jc") if "cr_jc" in lab else None
            if jc_run is not None and "cr_js" in lab and rdb_b(prefix, lab, "cr_js"):
                # (F5x2) sdf_free steps the cell before it issues a command: with cr_js 1 the command under way
                # (its shown side) is the object's cell before cr_jc; with cr_js 0, cr_jc's own (its page built)
                prev = [k for k, c in enumerate(sol[1]) if k < jc_run and jk in (c[2], c[3])]
                jc_run = prev[-1] if prev else None
            for i in redraw:
                c0, r0 = sol[1][i][0], sol[1][i][1]
                ys = np.arange(16 * r0, 16 * r0 + 16)
                xs = np.arange(16 * c0, 16 * c0 + 16)
                sy, sx = ys - VIEW_Y - shk0, xs - cam0
                ok_y, ok_x = (sy >= 0) & (sy < min(h, PLAY_H)), (sx >= bx_lo) & (sx < min(w, bx_hi))
                if not ok_y.any() or not ok_x.any():
                    continue
                ys, sy, xs, sx = ys[ok_y], sy[ok_y], xs[ok_x], sx[ok_x]
                m = np.ones((len(ys), len(xs)), bool)
                if jk_pend:                     # (the box's part may be in the cache only: not a witness)
                    bx, by, bw, bh = jk_pend
                    m &= ~(((ys >= by) & (ys < by + bh))[:, None] & ((xs >= bx) & (xs < bx + bw))[None, :])
                if mv_cover is not None:        # (INT8: the mover's own pixels vote for neither tile)
                    m &= ~mv_cover[np.ix_(ys, xs)]
                sh = shown_pf[sy][:, sx]
                n_old = int(((rgb[s_old[np.ix_(ys, xs)]] == sh).all(-1) & m).sum())
                n_new = int(((rgb[s_new[np.ix_(ys, xs)]] == sh).all(-1) & m).sum())
                if os.environ.get("CHECKFRAME_JKDEBUG"):
                    print(f"  redraw cell {i} (column {c0}, row {r0}): {n_old} px as its old tile, {n_new} as its new")
                if n_new > n_old:
                    chosen[i] = new_cells[i]
                elif n_old > n_new:
                    lag.append(i)
                if i == jc_run:
                    jk_skip.append((c0, r0, 1, 1))
            sol_cells = chosen
            age = None
            if rxb is not None and "sd_jt" in lab:
                age = (rdb_b(prefix, lab, "cr_tk") - rxb[lab["sd_jt"] - 0xC500]) & 255
            jk_note = f", object {jk}'s redraw: {len(redraw) - len(lag)} of {len(redraw)} cells new" + \
                (f", {age} ticks" if age is not None else "")
            if lag and age is not None and age > LAG_TICKS:
                sol_bad.append(f"SOLID LAG: object {jk}'s cells {[sol[1][i][:2] for i in lag]} still drawn in state "
                               f"{sol_sh[jk]}, its logic's {st_new[jk]}, {age} ticks after its redraw began")
    stage = stage_indices(F["stage"], v9958, cr_drawn, sol_cells)
    cam = ram_w("cam_x")
    exp_idx = np.zeros((h, w), np.int16)
    valid = np.zeros((h, w), bool)
    if v9958:
        x_lo, x_hi = 8, 256
    else:
        adj = ((regs[18] & 15) ^ 7) - 7
        x_lo, x_hi = max(0, adj), min(256, 256 + adj)
    fo_busy_rect = None
    fo_pix = {}                         # (FIX49) each field object's pixels drawn: (page line, map x, colour)
    atl = {p: np.load(f) for p, f in F["field"].items() if f.exists()}
    if 10 in atl and "fo_pic" in lab:
        # the play-field objects (msx/field.asm): each one's picture drawn (fo_pic, fo_dy) in its
        # rectangle (fo_mx, fo_py) over the stage, in its captured strips (fo_cap), from the atlas of its
        # object palette (its field slot's en_pal: 8 the set's second atlas where it has one, else 10's);
        # the object whose job copies its new picture onto the pages at the dump (fo_busy = its index + 1,
        # fo_st 4-5) is left out of the comparison (its job's earlier steps never touch the pages shown)
        rw, rh_, _, _ = (int(v) for v in atl[10]["rect"])
        stage = stage.copy()

        def fo_line(k: int, py: int) -> int:
            # its rectangle's map line: fo_py is a page line (8 bits, msx/field.asm fo_arrive), the map line
            # itself on the maps of one page; on the vertical maps (F4: a page line is a map line mod 256)
            # the one nearest its field slot's world y (fo_blk, en_on's layout) less FO_DY and 256 (test88-89
            # put map 2's gunmen at y 607-623 on map lines 64-80, out of the view, on the FS-A1GT); a free
            # slot's: the one the view's ring shows
            if not vert:
                return py
            if "fo_blk" in lab and "FO_DY" in lab and "SL_Y" in lab:
                blk = lab["fo_blk"] - 0xE000 + k * lab["SL_LEN"]
                if ram[blk]:
                    want = struct.unpack_from("<H", ram, blk + lab["SL_Y"])[0] - lab["FO_DY"] - 256
                    return py + 256 * round((want - py) / 256)
            return VIEW_Y + ((py - VIEW_Y) & 255)

        for k in range(5):
            pic = ram[lab["fo_pic"] - 0xE000 + k]
            mx = struct.unpack_from("<H", ram, lab["fo_mx"] - 0xE000 + 2 * k)[0]
            py = fo_line(k, ram[lab["fo_py"] - 0xE000 + k])
            if ram_b("fo_busy") == k + 1 and ("fo_st" not in lab or ram_b("fo_st") >= 4):
                fo_busy_rect = (mx, py, rw, rh_)
            if not pic & 7:
                continue
            dy = ram[lab["fo_dy"] - 0xE000 + k]
            dy = dy - 256 if dy >= 128 else dy
            cap = ram[lab["fo_cap"] - 0xE000 + k]
            opal = ram[lab["fo_blk"] - 0xE000 + k * lab["SL_LEN"] + lab["en_pal"] - lab["en_on"]]
            f = atl[8 if opal == 8 and 8 in atl and os.environ.get("CHECKFRAME_ATLAS") != "one" else 10]
            atlas, tab = f["atlas"], f["tab"]
            ax, ay, fw, fh, ox, oy = (int(v) for v in tab[((pic & 7) - 1) * 4 + ((pic >> 3) & 1) * 2 + ((pic >> 4) & 1)])
            ay -= int(f["y0"])
            c0 = mx >> 4
            for v in range(fh):
                ry = oy + dy + v
                if not 0 <= ry < rh_:
                    continue
                for u in range(fw):
                    c = atlas[ay + v, ax + u]
                    rx = ox + u
                    if c and 0 <= rx < rw and cap >> (((mx + rx) >> 4) - c0) & 1:
                        stage[py + ry, mx + rx] = c
                        fo_pix.setdefault(k, []).append((py + ry, mx + rx, int(c)))
    def ring_line(py: int) -> int:
        # a VDP-drawn object's page line (8 bits: the explosion's, a grenade's, the bike's) as the map line
        # the view shows it on: itself on the maps of one page; on the vertical maps (a page line is a
        # map line mod 256) the one among the ring's 256 lines from the view's first (F4b-2: map 2's
        # lower floor, its grenades and explosions now drawn there)
        return VIEW_Y + ((py - VIEW_Y) & 255) if vert else py

    def paste(y: int, x: int, pic, m) -> None:
        # pic's pixels where m into the stage at (y, x), its rows past the map's last cut, and (b6c) its columns past
        # the map's last: item D's shot at map x 1278 on map 2's boss point (its page box cut at x 255 as well)
        n = max(0, min(pic.shape[0], stage.shape[0] - y))
        w = max(0, min(pic.shape[1], stage.shape[1] - x))
        if n and w:
            stage[y:y + n, x:x + w][m[:n, :w]] = pic[:n, :w][m[:n, :w]]

    def box_line(py: int) -> int:
        # a mover's page line as its map line (F5a's a8): its box lies in the rows the vertical maps' ring
        # holds (dr0 on, 256 lines at most), past the view and across the ring's seam
        if not vert or "dr0" not in lab:
            return ring_line(py)
        base = 16 * ram_b("dr0")
        return base + ((py - base) & 255)

    mover_bad = []

    def mover_place(bnz, bdp, bdf, bpx, bline, bjob, bq):
        # the movers' place against their slot's logic (F5's b2): the picture drawn (its map x, its box's
        # page line) where the street slot's object is by its logic (x - WORLD_X0 - ax; the line y - 256
        # - ay, cut by the rows test's vm_dvt), within what the job's lag allows: the picture is drawn up
        # to 3 ticks ahead of the tick it was asked in, and its next job may wait some ticks (another job,
        # a one-facing class's set loading 5 ticks, a jump's look-ahead): 6 ticks of its speed, at least 3 px (2 lines) a tick,
        # and 3. A misplaced picture (a wrong anchor, a facing's table, a8's 35 px) passes that. Not judged:
        # a slot whose object is gone or another's (its picture's end), its job under way, or its job held
        # by the scroll's work (the vertical maps' row job, the V9938's page build): the lag that waits for
        # them is the scroll's, F5_DESIGN 6.5 (tools/checkframe.py reports none of it)
        sm, lo = ram, lab["sl_blk"] - 0xE000
        if "vm_cls" in lab and ram_b("vm_cls") == 3 and "tc_slot" in lab:
            # (F12c5) map 7's kidnapper $27: his own slot K7SL (msx/kid27.asm, tc_slot + 412: the .ramd dump)
            sm, lo = Path(prefix + ".ramd").read_bytes(), lab.get("K7SL", lab["tc_slot"] + 412) - 0xD000
        if not sm[lo] or ("vm_cls" in lab and not ram_b("vm_cls")):
            return
        if 48 <= bjob <= 62:            # (its job under way: its boxes unchecked, as the pixels)
            return
        if (vert and "rj_on" in lab and ram_b("rj_on")) or (not v9958 and ram_b("b_state") in (1, 2)):
            return                      # (no job may start while the scroll has work: F5_DESIGN 6.5)
        an = {(int(a[0]), int(a[1])): (int(a[2]), int(a[3])) for a in bnz["anchors"]}
        if (bdp, bdf) not in an:
            return
        ax, ay = an[(bdp, bdf)]
        lb = lambda n: sm[lo + lab[n] - lab["en_on"]]
        ex = struct.unpack_from("<H", sm, lo + lab["SL_X"])[0]
        ey = struct.unpack_from("<H", sm, lo + lab["SL_Y"])[0]
        vx = struct.unpack_from("<h", sm, lo + lab["en_vx"] - lab["en_on"])[0]
        vy = struct.unpack_from("<h", sm, lo + lab["en_vy"] - lab["en_on"])[0]
        want_x = ex - WORLD_X0 - ax
        vt = ram_b("vm_dvt") if "vm_dvt" in lab else 0
        want_line = (ey - 256 - ay + vt) & 255
        tx = 6 * max(abs(vx) >> 8, 3) + 3
        ty = 6 * max(abs(vy) >> 8, 2) + 3 + (16 if vt else 0)
        dx = abs(bpx - want_x)
        dl = min((bline - want_line) & 255, (want_line - bline) & 255)
        if not vy and vx and 0 < (want_line - bline) & 255 < 128:
            # (FIX33) a landing within the lag: the object stands (vy 0) and the picture lies above it. The picture is
            # the place its job was asked at, while the object still fell: map 1's bike at tick 220 (SPD7's c7a, c7b and
            # main's m0c), drawn where its slot was at tick 215 (x 759, y 462), its job run in ticks 215-220, the slot
            # landed at 218 after falling 7 px a tick. The lag the x offset shows (dx / |vx| ticks, at most 6, as tx) at
            # the fall's top speed (FALL_PX: en_vy 1792) bounds the lines; the x test and the other cases stay as they were
            k = min(6, -(-dx // max(abs(vx) >> 8, 1)))
            ty = max(ty, k * FALL_PX + 3 + (16 if vt else 0))
        if dx >= tx or dl >= ty:
            mover_bad.append(f"MOVER NOT AT ITS SLOT'S PLACE (picture {bdp} facing {bdf} drawn at map x {bpx}, page line "
                           f"{bline}; its slot's object at {ex},{ey}: map x {want_x}, line {want_line}; speed {vx},{vy})")

    df_busy = []
    dfz, rcq, rdq3 = Path(F["gren"]).parent / "drum.npz", Path(prefix + ".ramc"), Path(prefix + ".ramd")
    if dfz.exists() and rcq.exists() and rdq3.exists() and "SDO_DF" in lab and "H_BLK" in lab and "ED_PH" in lab:
        # (b4h) the flying drum (msx/drumvdp.asm), under every other VDP object: its picture's columns from the
        # box drawn's (H_BLK + SDO_DF in the dump's .ramc: map x, page line, width, its first column | 80h for $F;
        # tools/msxdrum.py's drum.npz); while its job runs (ed_job 64-70) its union and the box drawn unchecked
        o = lab["H_BLK"] + lab["SDO_DF"] - 0xC100
        dq = rcq.read_bytes()[o:o + 10]
        djob = rdq3.read_bytes()[lab["ED_PH"] - 0xD000 + 6]
        ddx = dq[0] | dq[1] << 8
        if len(dq) == 10 and ddx != 0xFFFF:
            dn = np.load(dfz)
            pic = dn["f" if dq[4] & 0x80 else "e"]
            r0, nr = int(dn["r0"]), int(dn["rows"])
            part = pic[r0:r0 + nr, (dq[4] & 0x3F):(dq[4] & 0x3F) + dq[3]]
            stage = stage.copy()
            paste(ring_line(dq[2]), ddx, part, part > 0)
            if 64 <= djob <= 70:
                df_busy.append((ddx, ring_line(dq[2]), dq[3], nr))
        if len(dq) == 10 and 64 <= djob <= 70:
            df_busy.append((dq[5] | dq[6] << 8, ring_line(dq[7]), dq[8], dq[9]))
    sbz = Path(F["gren"]).parent / "slab.npz"
    if sbz.exists() and rcq.exists() and rdq3.exists() and "LF_RAM" in lab and "LVD" in lab and "st_map" in lab \
            and ram_b("st_map") == 3:
        # (F8b) map 3's slabs (msx/far17.asm): each one drawn (LF_RAM + 3 + 5 k in the dump's .ramc: the picture's map x,
        # its top's map line, its facing; FFFFh none) shows tools/msxslab.py's picture there, behind the sprites, over
        # the tiles; while their job runs (ed_job 96) their region (LVD + 0-4: the pictures drawn and the job's box) is
        # unchecked. (F8b3) On the vertical maps each row at its own map line: its page line's low byte put a slab 256
        # lines above the ring's rows (the FS-A1GT's opening, cam_y 752) on the view, where the engine rightly drew none
        # (F8b5) five entries at LF_RAM + 5 + 5 k: 0-2 the slabs, 3-4 the clamp pair; the kind byte (+4) bit 0 the facing,
        # bits 1-2 the picture (0 a slab, 1 a clamp's frame 1, 2 its frame 2: tools/msxclamp.py's clamp.npz pic0-pic3)
        rc = rcq.read_bytes()
        sz = np.load(sbz)
        cpz = Path(F["gren"]).parent / "clamp.npz"
        cz = np.load(cpz) if cpz.exists() else None
        lf = lab["LF_RAM"] - 0xC100
        stage = stage.copy()
        for k in range(5):
            sx, sy = struct.unpack_from("<hH", rc, lf + 5 + 5 * k)
            if sx == -1:                # (FFFFh: none; F8b4: x signed, a slab rolling off the map's left edge
                continue                # shows its columns right of it, as the engine draws them)
            kind = rc[lf + 9 + 5 * k]
            if kind >= 2:
                if cz is None:
                    print("clamp.npz missing: NOT graded")
                    continue
                spic = cz[f"pic{kind - 2}"]
            else:
                spic = sz["pic1" if kind & 1 else "pic0"]
            for r in range(spic.shape[0]):
                yy = sy + r if vert else ring_line((sy + r) & 255)
                if not 0 <= yy < stage.shape[0]:
                    continue
                for c in range(spic.shape[1]):
                    if spic[r, c] and 0 <= sx + c < stage.shape[1]:
                        stage[yy, sx + c] = spic[r, c]
        if rdq3.read_bytes()[lab["ED_PH"] - 0xD000 + 6] == 96:
            lv = lab["LVD"] - 0xC100
            # (FIX43b) the region's x signed: a slab rolling off the map's left edge put it below 0 (test141's FFDEh; the
            # engine clamps it at 0 since FIX43b), and read unsigned the box missed the view: the escadas strip x 8-76
            df_busy.append((struct.unpack_from("<h", rc, lv)[0], ring_line(rc[lv + 2]), rc[lv + 3], rc[lv + 4]))
    rbz = Path(F["gren"]).parent / "robot5.npz"
    bul = []
    if rbz.exists() and rcq.exists() and "st_map" in lab and ram_b("st_map") in (5, 6, 7) and {"RB_BLK", "RB_ON", "RB_TK"} <= set(labf) \
            and ("RB_DRAW" in labf or os.environ.get("CHECKFRAME_ROBOTS")):
        # (F10f3) map 5's dome robots (msx/far23.asm, RBV=1): each live block (RB_BLK + 40 k in the dump's .ramc) shows
        # tools/msxrobot.py's picture of its pose (en_frame - 1) at its x and y, then its flame (en_f1e 9-12) over it,
        # over the tiles and behind the sprites, as draw_1c draws them (a dying robot not drawn: I). The model is idle
        # until the build draws them (F10f4 defines RB_DRAW in its labels), CHECKFRAME_ROBOTS=1 forces it
        import msxrobot  # noqa: E402
        # (M6b2b) M6_ON 1 keeps the blocks and RJB at C83Fh-C8FFh (msx/equ.inc RBM_AT, RBM_B), out of .ramc's C100h-C1FFh:
        # read them from .ramcd (C000h-DFFFh) when the dump has one, as a view from C100h; map 6 draws them too, its region
        # at RG6 (LVD is its cages' block)
        rcdw = Path(prefix + ".ramcd")
        rcw = rcdw.read_bytes()[0x100:] if rcdw.exists() else rcq.read_bytes()
        # (F12c20) map 7 too: its climb's dome robots $1C run map 6's code (msx/far6.asm ty_m7, st_map >= 6), their region
        # at RG6 (LVD is its cages' block); left out, the model missed them (42 of the climb's 221 dumps on the Expert)
        rg6 = ram_b("st_map") in (6, 7) and "RG6" in {**lab, **labf}
        rbl = msxrobot.blocks(rcw, {**lab, **labf})
        r8q, rlab = Path(prefix + ".ram8"), {**lab, **labf}
        if not ("RJ_OFF" in labf and rcw[labf["RJ_OFF"] - 0xC100]) and {"SB_D", "RB_N", "DL_PH", "LVD"} <= set(rlab) \
                and r8q.exists():
            # (F10f4d, RD2) the walk and the set-up: the robots as the drawer drew them, its records SB_D (the dump's .ram8,
            # C000h-C0FFh; each robot's box's map x (word, FFFFh none), its top's map line (word), its kind as below; the
            # world is the map plus 256, 256), so that the model judges what is shown; how late a picture is, is judged apart
            # by the RAM counters (RJ_AGE, RJ_AH, RJ_AMX: the ages printed here). While the list's copies may be under way
            # (ed_job RB_JOB, DL_PH 3 on: the page being built, then the page shown) its region (LVD + 0-4) is unchecked
            # (M6b3c) from the dump's .ramcd (C000h-DFFFh) when it has one: M6_ON 1 keeps BU_DL (DL_PH) at C8C0h, out of
            # .ram8's C000h-C0FFh (the chain's map 5 dumps: IndexError); both start at C000h
            rcdq = Path(prefix + ".ramcd")
            r8b, sbd = (rcdq if rcdq.exists() else r8q).read_bytes(), rlab["SB_D"] - 0xC000
            rbl = []
            for k in range(rlab["RB_N"]):
                e = r8b[sbd + 5 * k:sbd + 5 * k + 5]
                if e[0] == 0xFF and e[1] == 0xFF:
                    continue
                bx, by = int.from_bytes(e[0:2], "little", signed=True), int.from_bytes(e[2:4], "little", signed=True)
                fl = (e[4] >> 4) & 7
                rbl.append(dict(k=k, x=bx + 256 + 16, y=by + 256 + (48 if fl else 32), pose=8 if fl else e[4] & 15,
                                flame=8 + fl if fl else 0, dead=0, flash=bool(e[4] & 0x80)))
            ejob = 0
            for sfx, base, size in ((".ram", 0xE000, 0xA00), (".ramd", 0xD000, 0x700), (".ramc", 0xC100, 0x100)):
                ea = rlab.get("ED_PH", -100) + 6
                if base <= ea < base + size and Path(prefix + sfx).exists():
                    ejob = Path(prefix + sfx).read_bytes()[ea - base]
            dph = r8b[rlab["DL_PH"] - 0xC000]
            live = ejob == rlab.get("RB_JOB", 104)
            ages = ",".join(str(r8b[rlab["RJ_AGE"] - 0xC000 + k]) for k in range(rlab["RB_N"])) if "RJ_AGE" in rlab else "?"
            print(f"robots drawn (SB_D): {len(rbl)}; list {'on' if live else 'off'} phase {dph}; ages {ages}")
            if "BU_P" in rlab and Path(prefix + ".ramcd").exists():
                # (BM3b) the bombs' bursts as the drawer drew them: burst k's pose drawn (BU_P's low nibble, 2-7) at its
                # slot's x and y (DBM_S0-DBM_S3, the dump's .ramcd and .ram), tools/msxbomb.py's p<pose> with its anchor
                # pa<pose> there, over the robots
                rcd = Path(prefix + ".ramcd").read_bytes()
                memb = lambda a: ram[a - 0xE000] if a >= 0xE000 else rcd[a - 0xC000]
                for k in range(4):
                    bp = r8b[rlab["BU_P"] - 0xC000 + k] & 15
                    if 2 <= bp <= 7:
                        sa = rlab[f"DBM_S{k}"]
                        bul.append((memb(sa + 3) | memb(sa + 4) << 8, memb(sa + 6) | memb(sa + 7) << 8, bp))
                print(f"bursts drawn (BU_P): {len(bul)}" + "".join(f" ({bx},{by}) pose {bp}" for bx, by, bp in bul))
            if live and dph >= 3:
                rc = rcw if rg6 else rcq.read_bytes()
                lv = (rlab["RG6"] if rg6 else rlab["LVD"]) - 0xC100
                df_busy.append((rc[lv] | rc[lv + 1] << 8, ring_line(rc[lv + 2]), rc[lv + 3], rc[lv + 4]))
        if "RJ_OFF" in labf and rcw[labf["RJ_OFF"] - 0xC100] and rdq3.exists() and "tc_slot" in lab:
            # (F10f4c) from the fight's set-up's last step $2D's page-flip job draws them (msx/b5rob.inc): the records
            # of the page the play field's register shows (tc_slot + 336, page 1's at + 346; each robot's box's page x
            # (word, 8000h none), its top's page line (word), its kind: bits 0-3 the pose, 4-6 the flame 1-4, 7 the
            # flash), drawn as draw_1c draws that state
            rd3r = rdq3.read_bytes()
            rec = lab["tc_slot"] + 336 + (10 if ((regs[26] if v9958 else regs[2]) >> 5) & 1 else 0) - 0xD000
            rbl = []
            for k in range(2):
                e = rd3r[rec + 5 * k:rec + 5 * k + 5]
                if e[1] == 0x80:
                    continue
                px, py = int.from_bytes(e[0:2], "little", signed=True), int.from_bytes(e[2:4], "little", signed=True)
                fl = (e[4] >> 4) & 7
                rbl.append(dict(k=k, x=px + 1536 + 16, y=py + 256 + (48 if fl else 32), pose=8 if fl else e[4] & 15,
                                flame=8 + fl if fl else 0, dead=0, flash=bool(e[4] & 0x80)))
            if "BU_P" in rlab and r8q.exists():
                # (BM3d) the bombs' bursts as $2D's job drew them (msx/far27.asm bf_*): burst k's pose on the page shown
                # (BU_P's low nibble page 0's, the high page 1's) at its anchor (BF_X: page x, words; BF_Y: page line,
                # tc_slot + 331), drawn as the walk's bursts are, after the robots. (FIX48) BF_X from the labels: it is
                # the walk's DW_X (msx/rbjob.inc's check), so a burst begun in the walk keeps its anchor; M6_ON 1 put it
                # at RBM_AT + 118, no longer BU_P - 10 (that read 1000h: x 5632, map 5's e_r5j t787-818)
                # (F12c32) From the dump's .ramcd (C000h-DFFFh) when it has one, as the walk's records above: M6_ON 1 keeps
                # BU_P at RBM_B+15 (C8F8h), out of .ram8's C000h-C0FFh (map 5's arena dumps: IndexError); both start at C000h
                r8f = (Path(prefix + ".ramcd") if Path(prefix + ".ramcd").exists() else r8q).read_bytes()
                shp = ((regs[26] if v9958 else regs[2]) >> 5) & 1
                for k in range(4):
                    bp = (r8f[rlab["BU_P"] - 0xC000 + k] >> (4 * shp)) & 15
                    if 2 <= bp <= 7:
                        xa = rlab.get("BF_X", rlab["BU_P"] - 10) - 0xC000 + 2 * k
                        ax = int.from_bytes(r8f[xa:xa + 2], "little", signed=True)
                        ay = rd3r[rlab.get("BF_Y", lab["tc_slot"] + 331) + k - 0xD000]
                        bul.append((ax + 1536, ay + 256, bp))
                print(f"bursts drawn (fight): {len(bul)}" + "".join(f" ({bx},{by}) pose {bp}" for bx, by, bp in bul))
        stage = msxrobot.compose(stage, np.load(rbz), rbl, WORLD_X0, 256)
        if bul:
            bz5 = np.load(Path(F["gren"]).parent / "bomb5.npz")
            for bx, by, bp in bul:
                ent, (bax, bay) = bz5[f"p{bp}"], bz5[f"pa{bp}"]
                top, left = by - int(bay) - 256, bx - int(bax) - WORLD_X0
                for yy in range(max(0, top), min(stage.shape[0], top + ent.shape[0])):
                    for xx in range(max(0, left), min(stage.shape[1], left + ent.shape[1])):
                        if ent[yy - top, xx - left]:
                            stage[yy, xx] = ent[yy - top, xx - left]
    lfz = Path(F["gren"]).parent / "lift.npz"
    if lfz.exists() and rcq.exists() and rdq3.exists() and "LVD" in lab and "LF_RAM" in lab and "lf_n" in lab \
            and ram_b("lf_n"):
        # (F7b) map 4's lift (msx/liftvdp.asm): the picture's rows within the box drawn (LVD in the dump's .ramc: map
        # x, page line, width, lines, +10 the picture's row 0's page line; the picture's map x the lift's x - 271;
        # tools/msxlift.py's lift.npz), under every other VDP object; while its job runs (ed_job 72-78) its union and
        # the box drawn unchecked. Its place: drawn, the picture's line within 16 of the lift's y - 15 (its job's lag);
        # not drawn while the whole picture lies 16 px or more inside the view, no job under way, no scroll work and no
        # other VDP object drawn: LIFT NOT DRAWN
        rc = rcq.read_bytes()
        lv = lab["LVD"] - 0xC100
        lf = lab["LF_RAM"] - 0xC100
        lx, ly = struct.unpack_from("<HH", rc, lf + 2)
        ljob = rdq3.read_bytes()[lab["ED_PH"] - 0xD000 + 6]
        if rc[lf + 1] == 0:
            lpic = np.load(lfz)["pic"]
            px = lx - 271
            ldx, ldl, ldw, ldh, lpl = rc[lv] | rc[lv + 1] << 8, rc[lv + 2], rc[lv + 3], rc[lv + 4], rc[lv + 10]
            if ldw:
                stage = stage.copy()
                y0 = ring_line(ldl)
                for k in range(ldh):
                    r = (ldl + k - lpl) & 255
                    if r >= lpic.shape[0] or y0 + k >= stage.shape[0]:
                        continue
                    for mx in range(ldx, min(ldx + ldw, stage.shape[1])):
                        c = mx - px
                        if 0 <= c < lpic.shape[1] and lpic[r, c]:
                            stage[y0 + k, mx] = lpic[r, c]
            if 72 <= ljob <= 78:
                df_busy.append((rc[lv + 5] | rc[lv + 6] << 8, ring_line(rc[lv + 7]), rc[lv + 8], rc[lv + 9]))
                if ldw:
                    df_busy.append((ldx, ring_line(ldl), ldw, ldh))
            elif ldw:
                want = (ly - 15) & 255
                if min((lpl - want) & 255, (want - lpl) & 255) > 16:
                    mover_bad.append(f"LIFT NOT AT ITS PLACE (its picture's row 0 drawn at page line {lpl}, the lift's "
                                     f"y {ly}: line {want})")
            elif ljob == 0 and not (vert and "rj_on" in lab and ram_b("rj_on")) \
                    and (v9958 or ram_b("b_state") not in (1, 2)):
                vtop = ram_w("v_eby") + 7
                others = (rc[lab["H_BLK"] + lab["SDO_DF"] - 0xC100: lab["H_BLK"] + lab["SDO_DF"] - 0xC100 + 2] != b"\xff\xff"
                          if "SDO_DF" in lab and "H_BLK" in lab else False)
                if "bk_dx" in lab:
                    others = others or ram_w("bk_dx") != 0xFFFF
                if "gn_s" in lab and "GS_LEN" in lab:
                    others = others or any(struct.unpack_from("<H", ram, lab["gn_s"] + k * lab["GS_LEN"] + 1 - 0xE000)[0]
                                           != 0xFFFF for k in (0, 1))
                if "ED_PH" in lab:
                    others = others or rdq3.read_bytes()[lab["ED_PH"] - 0xD000 + 2] != 0
                inside = (cam + 16 <= px and px + 32 + 16 <= cam + 256
                          and vtop + 16 <= ly - 14 and ly + 16 < vtop + PLAY_H)
                if inside and not others:
                    mover_bad.append(f"LIFT NOT DRAWN (the lift at {lx},{ly}, inside the view: camera map x {cam}, "
                                     f"the view's first line {vtop})")
    cage_px = []    # (M6c2e) the cage's pixels drawn: put back over map 6's robots, which the arcade draws behind it
    cgz = Path(F["gren"]).parent / "cage.npz"
    if cgz.exists() and rcq.exists() and rdq3.exists() and "LVD" in lab and "LF_RAM" in lab and "lf_n" in lab \
            and "CG2" in lab and ram_b("lf_n") and rcq.read_bytes()[lab["LF_RAM"] - 0xC100 + 1] == 1:
        # (M6a2) maps 6-7's cage (msx/cagevdp.asm): two blocks, LVD and CG2 (lift slot 6), each +0 the box drawn's map x
        # (word), +2 its page line, +3 its width (0: none), +4 its lines, +10 the picture's row 0's page line, +12 the
        # block's lift (bits 0-3); the picture (tools/msxcage.py cage.npz) at the lift's x - 271 (map x), its row 0 at
        # y - 79, under every other VDP object. While the job runs (ed_job 72-78) LVD's union and box drawn unchecked.
        # Its place: drawn, the picture's line within 16 of the lift's y - 79 (its job's lag); a cage wholly 16 px or
        # more inside the view drawn by no block, no job under way, no scroll work, no other VDP object: CAGE NOT DRAWN
        rcd1 = Path(prefix + ".ramcd")             # (F12a2) M7_ON 1: CG2 at CBE4h, out of .ramc: .ramcd from C100h on
        rc = rcd1.read_bytes()[0x100:] if rcd1.exists() else rcq.read_bytes()
        lv = lab["LVD"] - 0xC100
        lf = lab["LF_RAM"] - 0xC100
        cg2 = lab["CG2"] - 0xC100
        nl = ram_b("lf_n")
        ljob = rdq3.read_bytes()[lab["ED_PH"] - 0xD000 + 6]
        cpic = np.load(cgz)["pic"]
        drawn_lifts = set()
        drawn_boxes = []
        blocks = (lv, cg2) + tuple(lab[n] - 0xC100 for n in ("CG3", "CG4") if n in lab)   # (F12c21, F12c29) map 7's third and fourth blocks
        for bi, bo in enumerate(blocks):
            k = rc[bo + 12] & 15
            ldx, ldl, ldw, ldh, lpl = rc[bo] | rc[bo + 1] << 8, rc[bo + 2], rc[bo + 3], rc[bo + 4], rc[bo + 10]
            busy = bi == 0 and 72 <= ljob <= 78
            if busy:
                df_busy.append((rc[lv + 5] | rc[lv + 6] << 8, ring_line(rc[lv + 7]), rc[lv + 8], rc[lv + 9]))
                if ldw:
                    df_busy.append((ldx, ring_line(ldl), ldw, ldh))
            if not ldw:
                continue
            if k >= nl:
                mover_bad.append(f"CAGE BLOCK {bi} DRAWN WITHOUT A LIFT (its lift byte {rc[bo + 12]:02X})")
                continue
            drawn_lifts.add(k)
            cx, cy = struct.unpack_from("<HH", rc, lf + 14 * k + 2)
            px = cx - 271
            drawn_boxes.append((bi, k, ldl, ldh, lpl, px, cy))
            stage = stage.copy()
            for kk in range(ldh):
                r = (ldl + kk - lpl) & 255
                y = ring_line((ldl + kk) & 255)
                if r >= cpic.shape[0] or not 0 <= y < stage.shape[0]:
                    continue
                for mx in range(ldx, min(ldx + ldw, stage.shape[1])):
                    c = mx - px
                    if 0 <= c < cpic.shape[1] and cpic[r, c]:
                        stage[y, mx] = cpic[r, c]
                        cage_px.append((y, mx, cpic[r, c]))
            want = (cy - 79) & 255
            if not busy and min((lpl - want) & 255, (want - lpl) & 255) > 16:
                mover_bad.append(f"CAGE NOT AT ITS PLACE (block {bi}: its picture's row 0 drawn at page line {lpl}, "
                                 f"lift {k}'s y {cy}: line {want})")
        if ljob == 0 and not (vert and "rj_on" in lab and ram_b("rj_on")) and (v9958 or ram_b("b_state") not in (1, 2)):
            vtop = ram_w("v_eby") + 7
            others = (rc[lab["H_BLK"] + lab["SDO_DF"] - 0xC100: lab["H_BLK"] + lab["SDO_DF"] - 0xC100 + 2] != b"\xff\xff"
                      if "SDO_DF" in lab and "H_BLK" in lab else False)
            if "bk_dx" in lab:
                others = others or ram_w("bk_dx") != 0xFFFF
            if "gn_s" in lab and "GS_LEN" in lab:
                others = others or any(struct.unpack_from("<H", ram, lab["gn_s"] + k * lab["GS_LEN"] + 1 - 0xE000)[0]
                                       != 0xFFFF for k in (0, 1))
            if "ED_PH" in lab:
                others = others or rdq3.read_bytes()[lab["ED_PH"] - 0xD000 + 2] != 0
            for k in range(nl):
                cx, cy = struct.unpack_from("<HH", rc, lf + 14 * k + 2)
                px = cx - 271
                # (F12c27) any pixel of its box (x px to px + 31, lines y - 79 to y) in the view counts: the user sees a
                # cage partly in view missing too. Before, only a cage wholly 16 px inside the view was flagged, which
                # left out lift 4 standing 73 of its 80 lines in view without its cage on map 7's climb (F12c26)
                inside = (px < cam + 256 and cam < px + 32 and vtop <= cy and cy - 79 < vtop + PLAY_H)
                if inside and not others and k not in drawn_lifts:
                    mover_bad.append(f"CAGE NOT DRAWN (lift {k} at {cx},{cy}, inside the view: camera map x {cam}, "
                                     f"the view's first line {vtop})")
            # (FIX44) a cage drawn but cut inside the view: the picture's rows (placed at its row 0's page line, +10) that
            # the view shows, with pixels in the view's columns, must lie in its box drawn (+2 its first page line, +4 its
            # lines). The box is cut to the rows the ring holds (dr0-dr1) at its job; a row drawn after it at the ring's
            # edge can come into the view with the cage's part there missing, which the composition above (the box drawn
            # only) took for exact
            if not others:
                for bi, k, ldl, ldh, lpl, px, ly in drawn_boxes:
                    cols = [c for c in range(cpic.shape[1]) if cam <= px + c < cam + 256]
                    w0 = ly - 79 + (((lpl - (ly - 79)) + 128) & 255) - 128   # row 0's world line: lpl's, nearest the lift's
                    miss = []
                    for r in range(cpic.shape[0]):
                        pl = (lpl + r) & 255
                        ln = w0 + r
                        if not vtop <= ln < vtop + PLAY_H or not cols or not cpic[r, cols].any():
                            continue
                        if ((pl - ldl) & 255) >= ldh:
                            miss.append(ln)
                    if miss:
                        mover_bad.append(f"CAGE CUT IN VIEW (block {bi}, lift {k}: {len(miss)} of its picture's rows in view "
                                         f"outside its box drawn, lines {min(miss)}-{max(miss)}; the view's first line {vtop})")
    prz = Path(F["gren"]).parent / "press.npz"
    if prz.exists() and rcq.exists() and rdq3.exists() and "PRS" in lab and "LF_RAM" in lab and "PR_LEN" in lab \
            and ram_b("st_map") == 4:
        # (F7t3b) map 4's presses' moving parts (msx/pressvdp.asm): each press's cells drawn (PMS = LF_RAM + 80 in the
        # dump's .ramc, 5 bytes a press: the y drawn, the tile columns, the map rows 34-46 drawn) hold its moving part
        # at that y (tools/msxpress.py's press.npz, from (x - 39, y - 127)) behind its gantry (the gantry's opaque
        # pixels, while it stands: states 1-4, keep the tiles'). While its job runs (ed_job 80-87, PMJ's press) the press's
        # region is unchecked. Its place: the y drawn within 18 of the press's y (the job's lag): PRESS NOT AT ITS PLACE.
        # (F7t3k) 18 px, the lift's rule: the presses are a moving platform drawn by VDP jobs, as map 4's lift is, whose
        # platform may lag RoboCop's ride by up to 18 px (msx/liftvdp.asm lvj1's comment), accepted since F7b. A press
        # missing from a picture is never accepted: PRESS NOT DRAWN stays a fault
        rc = rcq.read_bytes()
        pz = np.load(prz)
        pmov, pgan = pz["moving"], pz["gantry"]
        pjob = rdq3.read_bytes()[lab["ED_PH"] - 0xD000 + 6]
        base = lab["PRS"] - 0xC100
        pms = lab["LF_RAM"] - 0xC100 + 80
        pmj = lab["LF_RAM"] - 0xC100 + 14
        for k in (0, 1):
            pa = base + k * lab["PR_LEN"]
            pst = rc[pa]
            px, py = struct.unpack_from("<HH", rc, pa + 1)
            yd, pmc, pmr = struct.unpack_from("<HBH", rc, pms + 5 * k)
            x0 = px - 39 - 256                  # (the map's x)
            if 80 <= pjob <= 87 and rc[pmj] == k:
                # (F7t3c) only the job's press (PMJ + 0, LF_RAM + 14); the region's map lines: rows 34-46 are arcade lines 544-751, map lines 288-495 (the busy
                # loop takes map lines, as ring_line gives them; 544 & 255, a page line, missed the view on map 4)
                df_busy.append((x0, 544 - 256, 80, 208))
                continue
            if 1 <= pst <= 4 and VIEW_Y < 495 and VIEW_Y + PLAY_H > 288 + 32:
                # (F7t3c) a standing press whose tile column lies whole 32 px or more inside the view, its rows in
                # view, not drawn there: PRESS NOT DRAWN (the Expert never drew press 0 while the camera scrolled:
                # PMS empty, the tiles shown, and the model above took the tiles as right)
                for c in range(5):
                    cx = x0 + 16 * c
                    if cam + 32 <= cx and cx + 16 <= cam + 224 and not pmc >> c & 1:
                        mover_bad.append(f"PRESS NOT DRAWN (press {k}: its column {c} at map x {cx}, the camera at {cam})")
                        break
            if not pmc:
                continue
            # (F7t3f) the gantry in front of what is drawn while its "with" tiles are on the pages: states 1-4, and a gone
            # press (5) whose cells are still drawn (msx/press.asm sps_gone keeps the gantry until its gone job is done)
            po = rc[pa + lab["PR_O"]] if "PR_O" in lab else 0xFF
            gan_on = 1 <= pst <= 4 or (pst == 5 and (sol_sh is None or po >= len(sol_sh) or sol_sh[po] != 0))
            stage = stage.copy()
            for i in range(13):
                if not pmr >> i & 1:
                    continue
                for c in range(5):
                    if not pmc >> c & 1:
                        continue
                    for v in range(16):
                        ln = 16 * (34 + i) + v
                        mr = ln - (yd - 127)
                        if not 0 <= mr < 128:
                            continue
                        gr = ln - 640
                        for u in range(16):
                            mx = x0 + 16 * c + u
                            m = pmov[mr, 16 * c + u]
                            if not m or mx >= stage.shape[1]:
                                continue
                            if gan_on and 0 <= gr < 112 and pgan[gr, 16 * c + u]:
                                continue
                            stage[ring_line(ln & 255), mx] = m
            if 1 <= pst <= 4 and abs(yd - py) > PRESS_LAG:
                mover_bad.append(f"PRESS NOT AT ITS PLACE (press {k} drawn at y {yd}, its y {py})")
    mgz = Path(F["gren"]).parent / "magnet.npz"
    if mgz.exists() and rcq.exists() and rdq3.exists() and "LF_RAM" in lab and "ED_PH" in lab and ram_b("st_map") == 4:
        # (F7t1f) map 4's magnets (msx/magvdp.asm): each one's rows drawn (MG_DC's bits 0-4 the first, MGR = LF_RAM + 52 + k
        # the last) by its columns drawn (MG_DC, its slot + 7: bits 5-7 column C - 1, the chain's C, C + 1; the slots at
        # LF_RAM + 56, 8 bytes each) hold the chain (lines y - 239 to y - 16 of the map's, column C; F7t1g: a line L's
        # cell row L mod 16, the map's cells) and the magnet (lines y - 15 to y, x - 15 to x + 16) at the y drawn (MG_DY + 480, slot + 6;
        # the map's y is the arcade's less 256), over the tiles (tools/msxmagnet.py's magnet.npz). While its job runs
        # (ed_job 88, MGJ = LF_RAM + 90 the magnet) its three columns are unchecked. A live magnet (states 1-2) in view
        # drawn more than 24 px from its y, or not at all: MAGNET NOT AT ITS PLACE. (F7t1g) CHECKFRAME_MAGJOB=old or new
        # models a magnet whose job runs at the y drawn before it (MGJ + 1) or at its new one, over the job's rows: a
        # picture shown in the middle of the job must be one or the other (no tear).
        rc = rcq.read_bytes()
        mz = np.load(mgz)
        mmag, mchn = mz["magnet"], mz["chain"]
        mjob = rdq3.read_bytes()[lab["ED_PH"] - 0xD000 + 6]
        base = lab["LF_RAM"] - 0xC100
        for k in range(3):
            sa = base + 56 + 8 * k
            mst = rc[sa]
            my, mxx = struct.unpack_from("<HH", rc, sa + 2)
            mdy, mdc = rc[sa + 6], rc[sa + 7] >> 5
            r0, r1 = rc[sa + 7] & 31, rc[base + 52 + k]
            x0 = mxx - 279                      # (column C - 1's map x)
            if mjob == 88 and rc[base + 90] == k:
                mj = os.environ.get("CHECKFRAME_MAGJOB")
                if mj not in ("old", "new"):
                    df_busy.append((x0, VIEW_Y, 48, PLAY_H))
                    continue
                if mj == "old":
                    mdy = rc[base + 91]
                if not mdc:
                    mdc = (rc[base + 96] & 7)       # (MGJ + 6: the page's columns)
            if mst in (1, 2) and my - 256 - 239 < VIEW_Y + PLAY_H and my - 256 >= VIEW_Y and \
                    cam <= x0 + 16 and x0 + 32 <= cam + 256 and (not mdy or abs(mdy + 480 - my) > 24):
                mover_bad.append(f"MAGNET NOT AT ITS PLACE (magnet {k} drawn at y {mdy + 480 if mdy else '-'}, its y {my})")
            if not mdy or not mdc:
                continue
            ym = mdy + 224
            stage = stage.copy()
            for r in range(r0, r1 + 1):
                for c in range(3):
                    if not mdc >> c & 1:
                        continue
                    for v in range(16):
                        ln = 16 * r + v
                        for u in range(16):
                            px = 0
                            if c == 1 and ym - 239 <= ln <= ym - 16:     # (UX1a: MG_SLIDE, the arcade's sliding links)
                                px = mchn[(ln - ym - 1) % 16 if lab.get("MG_SLIDE") else ln % 16, u]
                            mu = 16 * c + u - 8
                            if ym - 15 <= ln <= ym and 0 <= mu < 32 and mmag[ln - ym + 15, mu]:
                                px = mmag[ln - ym + 15, mu]
                            yy = ring_line(ln & 255)
                            if px and x0 + 16 * c + u < stage.shape[1] and 0 <= yy < stage.shape[0]:
                                stage[yy, x0 + 16 * c + u] = px
    # (F5's b6) map 2's van $0C (msx/van.asm): its pieces (tools/msxvan.py's van.npz) at the picture drawn, into the
    # background as the drum's (VN = tc_slot + 64; VN + 27: x (word, 0 none), wheels, gunman, his flash, the hit's
    # flash: every pixel 15, smoke: its cloud at three places, door); before b6v's two pages, while its final copy runs
    # (ex_job 3-4: steps 1-2 write the free page only, the shown one keeps the picture drawn; b6e) its union (VN + 43: page x, width (0: 256),
    # first page line, lines; page x 0 is map x 1024) unchecked
    vnz = Path(F["bike"]).parent / "van.npz"
    van_wo = None                               # (b6j, VN-20) the van's x while a passenger is on its way out
    if vnz.exists() and rdq3.exists() and "ED_PH" in lab and "tc_slot" in lab and ram_b("st_map") == 2:
        rd3 = rdq3.read_bytes()
        rb3 = lambda a: rd3[a - 0xD000]
        vn = lab["tc_slot"] + 64
        ph, vjob = rb3(lab["ED_PH"]), rb3(lab["ED_PH"] + 19)
        if ph == 2 and "VN_WO" in lab and 9 <= rb3(lab["VN_WO"]) <= 25:
            van_wo = rb3(vn + 2) | rb3(vn + 3) << 8
        # (b6v) on two alternating pages (vf_on, ED_PH + 21): the picture of the page the play field's register shows
        # (R#2 on the V9938, R#26 on the V9958: bit 5), page 0's at VN + 27, page 1's at VN + 150; no final copy
        vf = rb3(lab["ED_PH"] + 21) if "vf_on" in lab else 0
        rec = vn + 27
        if vf and ((regs[26] if v9958 else regs[2]) >> 5) & 1:
            rec = vn + 150
        vdx = rb3(rec) | rb3(rec + 1) << 8
        if ph in (2, 3) and vdx:
            wh, gm, mf, hit, sm, door = (rb3(rec + 2 + i) for i in range(6))
            vz = np.load(vnz)
            parts = ([(f"door{door}", 0, 0)] if door else []) + [("body1", 0, 0), (f"wheelL{wh}", 0, 0), (f"wheelR{wh}", 0, 0)]
            if sm:
                parts += [(f"smoke{sm}", a, b) for a, b in ((0, 0), (52, 20), (68, -36))]
            if gm:
                parts.append((f"gunman{gm}", 0, 0))
            if mf:
                parts.append(("flash1", 0, 0))
            stage = stage.copy()
            for name, ax, ay in parts:
                pic = vz[name]
                left, top = (int(v) for v in vz[name + "_at"])
                mx = vdx - 256 + left + ax
                cut = max(0, min(pic.shape[1], stage.shape[1] - mx))
                if cut:
                    pp = np.where(pic > 0, 15, 0) if hit else pic
                    paste(ring_line((735 + top + ay) & 255), mx, pp[:, :cut], (pic > 0)[:, :cut])
            # (b6h) its riders, drawn by its job over its parts (VN + 145: page 0's poses, VN + 158: page 1's; a byte
            # a rider: 0 none, else rider<r>_<pose> at its place from the van's, rider_at), never flashing
            if "rider_at" in vz.files:
                rbase = rec + (145 - 27 if rec == vn + 27 else 158 - 150)
                for r in (1, 2):
                    pose = rb3(rbase + r - 1)
                    if pose:
                        pic = vz[f"rider{r}_{pose}"]
                        left, top = (int(v) for v in vz[f"rider{r}_{pose}_at"])
                        rdx, rdy = (int(v) for v in vz["rider_at"][r - 1])
                        mx = vdx - 256 + rdx + left
                        cut = max(0, min(pic.shape[1], stage.shape[1] - mx))
                        if cut:
                            paste(ring_line((735 + rdy + top) & 255), mx, pic[:, :cut], (pic > 0)[:, :cut])
        if ph in (2, 3) and 3 <= vjob <= 4 and not vf:
            df_busy.append((rb3(vn + 43) + 1024, ring_line(rb3(vn + 45)), rb3(vn + 44) or 256, rb3(vn + 46)))
    # (F8c2) map 3's crane (msx/crane.asm): the cab $16, its operator ($01 v5, his pixels the cab leaves visible) and the
    # ball $14 drawn by its job on two alternating pages as map 2's van: the record of the page the play field's register
    # shows (VN = tc_slot + 64; page 0's at VN + 40, page 1's at VN + 47; 7 bytes: the cab's x (word, 0 none), its flash
    # (every opaque pixel 15, TNOT then TOR), the ball's x (word, 0 none), its page line (world y - 256), the operator's
    # pose (0 none)); tools/msxcrane.py's crane.npz: cab, ball, op<p> with their (left, top); the cab at y 431, the
    # operator at the cab's (x - 8, y - 24). The chain's links are not drawn yet (f8c2.md)
    crane_ch = None
    crz = Path(F["bike"]).parent / "crane.npz"
    if crz.exists() and rdq3.exists() and "ED_PH" in lab and "tc_slot" in lab and ram_b("st_map") == 3:
        rd3 = rdq3.read_bytes()
        rb3 = lambda a: rd3[a - 0xD000]
        if rb3(lab["ED_PH"]) >= 2 and rb3(lab["ED_PH"] + 21):
            cz = np.load(crz)
            rec = lab["tc_slot"] + 64 + (47 if ((regs[26] if v9958 else regs[2]) >> 5) & 1 else 40)
            cx, cfl, bx, bln, opp = (rb3(rec) | rb3(rec + 1) << 8, rb3(rec + 2), rb3(rec + 3) | rb3(rec + 4) << 8,
                                     rb3(rec + 5), rb3(rec + 6))
            stage = stage.copy()

            def cr_put(pic, left, top, wx, wy, flash=False):
                pp = np.where(pic > 0, 15, 0) if flash else pic
                for r in range(pic.shape[0]):
                    paste(ring_line((wy + top + r) & 255), wx - 256 + left, pp[r:r + 1], (pic > 0)[r:r + 1])
            if cx:
                cr_put(cz["cab"], *(int(v) for v in cz["cab_at"]), cx, 431, cfl)
                if opp:
                    cr_put(cz[f"op{opp}"], *(int(v) for v in cz[f"op{opp}_at"]), cx - 8, 431 - 24)
            if bx:
                cr_put(cz["ball"], *(int(v) for v in cz["ball_at"]), bx, bln)
            # (F8c5) the chain (draw_14 $A13E; msx/crane.asm x_ch): that page's chain record (VN + 80, page 1's VN + 83:
            # the pivot's x - 1568, the angle, the radius): a link every 8 px while d < r - 8 at the pivot (y 329) +
            # (floor(sin d / 256), floor(cos d / 256)), in sprites: draw_marker draws them (the table's last rows)
            ch = lab["tc_slot"] + 64 + (83 if rec == lab["tc_slot"] + 64 + 47 else 80)
            if bx and "sin" in cz.files:
                T = [int(v) for v in cz["sin"]]
                cpx, cang, crad = 1568 + rb3(ch), rb3(ch + 1), rb3(ch + 2)
                d6 = cang if cang < 64 else 128 - cang
                sx_, sy_ = (T[64 - d6] if cang < 64 else -T[64 - d6]), T[d6]
                crane_ch = (cz, [(cpx + ((sx_ * d) >> 8), 329 + ((sy_ * d) >> 8)) for d in range(0, crad - 8, 8)])
    # (F7f) map 4's boss set (msx/boss4.asm): two groups ($22, its arm $23, claws $24, riders $1D v2) drawn by its job on
    # two alternating pages as map 2's van: the record of the page the play field's register shows (B4 = tc_slot + 64;
    # page 0's at B4 + 98, page 1's at B4 + 114; 8 bytes a group: the vehicle's x (0: none), its tracks' frame (bit 7:
    # flashing, every opaque pixel 15 but the riders'), the arm's y less 607 (80h: none), each claw's x less the
    # vehicle's (80h: none), each rider's pose (0: none; 1-5 frames 4-8, 6-10 the same facing left)); its pieces
    # (tools/msxboss4.py's boss4.npz: pic<i>, meta (dx, dy up, VRAM x, line), names <part>_<facing>) as the job lists them
    b4z = Path(F["bike"]).parent / "boss4.npz"
    if b4z.exists() and rdq3.exists() and "ED_PH" in lab and "tc_slot" in lab and ram_b("st_map") == 4:
        rd3 = rdq3.read_bytes()
        rb3 = lambda a: rd3[a - 0xD000]
        if rb3(lab["ED_PH"]) >= 2 and rb3(lab["ED_PH"] + 21):
            bz = np.load(b4z)
            names = [str(n) for n in bz["names"]]
            first = {}
            for i, n in enumerate(names):
                first.setdefault(n, i)
            nof = {n: names.count(n) for n in first}
            rec = lab["tc_slot"] + 64 + 98 + (16 if ((regs[26] if v9958 else regs[2]) >> 5) & 1 else 0)
            stage = stage.copy()

            def b4_put(part, fc, ax, ay, flash):
                key = f"{part}_{fc}"
                for i in range(first[key], first[key] + nof[key]):
                    pic = bz[f"pic{i}"]
                    dx, dyu = int(bz["meta"][i][0]), int(bz["meta"][i][1])
                    pp = np.where(pic > 0, 15, 0) if flash else pic
                    for r in range(pic.shape[0]):
                        paste(ring_line((ay - dyu + r) & 255), ax + dx - 256, pp[r:r + 1], (pic > 0)[r:r + 1])
            for g in (0, 1):
                a = rec + 8 * g
                gx = rb3(a) | rb3(a + 1) << 8
                if not gx:
                    continue
                trk, ay, c0, c1, r0, r1 = (rb3(a + 2 + k) for k in range(6))
                fl = trk & 0x80
                b4_put("body", g, gx, 607, fl)
                b4_put(f"trk{trk & 3}", g, gx, 607, fl)
                if ay != 0x80:
                    sy = 607 + (ay - 256 if ay > 127 else ay)
                    b4_put("arm", g, gx + (48 if g else -48), sy, fl)
                    for c, cd in ((0, c0), (1, c1)):
                        if cd != 0x80:
                            b4_put(f"claw{c + 1}", g, gx + (cd - 256 if cd > 127 else cd), sy + 16, fl)
                for (rdx, rdy), pose in zip(((0, -40), (-40 if g else 40, -48)), (r0, r1)):
                    if pose:
                        b4_put(f"r{3 + (pose - 1) % 5 + 1}", (pose - 1) // 5, gx + rdx, 607 + rdy, 0)
    # (F10d3) map 5's boss $2D (msx/boss5.asm): its body drawn by its job on two alternating pages as map 4's set: the
    # record of the page the play field's register shows (tc_slot + 384, page 1's at + 389: its x (word, 0 none), body
    # 1-8, facing (1 left), flash (every opaque pixel 15)); tools/msxboss5.py's boss5.npz: c<facing>_<body - 1> and its
    # anchors (the feet at y 479)
    b5z = Path(F["bike"]).parent / "boss5.npz"
    if b5z.exists() and rdq3.exists() and "ED_PH" in lab and "tc_slot" in lab and ram_b("st_map") == 5:
        rd3 = rdq3.read_bytes()
        rb3 = lambda a: rd3[a - 0xD000]
        if rb3(lab["ED_PH"]) >= 1 and rb3(lab["ED_PH"] + 21):
            rec = lab["tc_slot"] + 384 + (5 if ((regs[26] if v9958 else regs[2]) >> 5) & 1 else 0)
            b5x = rb3(rec) | rb3(rec + 1) << 8
            if b5x:
                bz = np.load(b5z)
                k, fc, fl = rb3(rec + 2), rb3(rec + 3), rb3(rec + 4)
                pic = bz[f"c{fc}_{k - 1}"]
                ax, ay = (int(v) for v in bz["anchors"][fc][k - 1])
                pp = np.where(pic > 0, 15, 0) if fl else pic
                stage = stage.copy()
                for r in range(pic.shape[0]):
                    paste(ring_line((479 - ay + r) & 255), b5x - 256 - ax, pp[r:r + 1], (pic > 0)[r:r + 1])
    # (F12b2) map 7's $25 (msx/ed25pic.asm): its body and gun drawn by its job on two alternating pages; the record of
    # the page the play field's register shows (tc_slot + 20, page 1's at + 26: x (word, 0 none), body 1-8, facing (1
    # left), gun 1-3, flash); the cells from the blob ED7 itself (conv/ed25.bin, ed25_tab.inc's e25_tab, e25_off,
    # e25_gun_at), the left facing each line mirrored as msx/ed25pic.asm e7_line loads it
    # (F12b3) the Makefile writes ed25.bin and ed25_tab.inc into conv/, not conv/m27/ where the set's files are: F12b2's
    # model looked only there, found nothing and drew no $25 (every dump with $25 in view "differed")
    e7d = next((p for p in (Path(F["bike"]).parent, Path(F["bike"]).parent.parent) if (p / "ed25.bin").exists()),
               Path(F["bike"]).parent)
    e7b, e7t = e7d / "ed25.bin", e7d / "ed25_tab.inc"
    if e7b.exists() and e7t.exists() and rdq3.exists() and "ED_PH" in lab and "tc_slot" in lab and ram_b("st_map") == 7:
        rd3 = rdq3.read_bytes()
        rb3 = lambda a: rd3[a - 0xD000]
        if rb3(lab["ED_PH"]) >= 1 and rb3(lab["ED_PH"] + 21):
            rec = lab["tc_slot"] + 20 + (6 if ((regs[26] if v9958 else regs[2]) >> 5) & 1 else 0)
            e7x = rb3(rec) | rb3(rec + 1) << 8
            if e7x:
                sect, nums = None, {}
                for ln in e7t.read_text().splitlines():
                    t = ln.split(";")[0].strip()
                    if t.endswith(":") or (":" in t and not t.startswith(("dw", "db"))):
                        sect = t.split(":")[0].strip()
                        nums[sect] = []
                    elif t.startswith(("dw", "db")) and sect:
                        nums[sect] += [int(v) for v in t[2:].split(",")]
                tab = [nums["e25_tab"][i:i + 6] for i in range(0, len(nums["e25_tab"]), 6)]
                offs, gat, blob = nums["e25_off"], nums["e25_gun_at"], e7b.read_bytes()
                k, fc, g, fl = rb3(rec + 2), rb3(rec + 3), rb3(rec + 4), rb3(rec + 5)
                stage = stage.copy()
                def e7_put(c, px, py):
                    _, _, w, h, _, _ = tab[c]
                    dx, dy = tab[c + 15 if fc else c][4:6]
                    raw = np.frombuffer(blob[offs[c]:offs[c] + w // 2 * h], dtype=np.uint8).reshape(h, w // 2)
                    pic = np.stack([raw >> 4, raw & 15], axis=2).reshape(h, w).astype(int)
                    if fc:
                        pic = pic[:, ::-1]
                    pp = np.where(pic > 0, 15, 0) if fl else pic
                    for r in range(h):
                        paste(ring_line((py + dy + r) & 255), px + dx - 256, pp[r:r + 1], (pic > 0)[r:r + 1])
                e7_put(k - 1, e7x, 479)
                gx, gy = gat[2 * (k - 1)], gat[2 * (k - 1) + 1]
                e7_put(7 + g, e7x - gx if fc else e7x + gx, 479 + gy)
    # (M6c2c) map 6's two robots ($2A v2, $2C v2: msx/boss6.asm's pictures' job on the V9958's ring): each picture
    # drawn (tc_tile + 6 $2A's, + 12 $2C's: x word (FFFFh none), y word, body + 16 facing left, gun 0-3) composed from
    # the blobs B6A (strips) and B6C (cells) at their places (boss6_cells.inc's tables, msx/boss6.asm's c6_gun_at; the
    # left facing each line reversed, as b6_ldr loads it); while the job runs (ex_job 1-4) its union (tc_tile + 38: x
    # word, y word, width, lines) is not graded
    b6i = Path(F["bike"]).parent / "boss6_cells.inc"
    # (M6c3b) the V9938 too: the job draws them onto the page shown (d_page) at x - 256 - d_base, cut to its columns
    # [d_base, d_base + 256), and onto the page being built; CHECKFRAME_B6_WRONG=1 draws each robot's next pose instead
    # (the model's proof: a wrong pose must fail)
    if b6i.exists() and rdq3.exists() and "tc_tile" in lab and ram_b("st_map") == 6:
        rd3 = rdq3.read_bytes()
        rb3 = lambda a: rd3[a - 0xD000]
        rw3 = lambda a: rb3(a) | rb3(a + 1) << 8
        if rb3(lab["ED_PH"]) == 2:
            tabs, cur = {}, None
            for ln in b6i.read_text().splitlines():
                s = ln.split(";")[0].strip()
                if s.endswith(":") or (":" in s and not s.startswith(("db", "dw"))):
                    cur = s.split(":")[0].strip()
                    tabs[cur] = []
                elif s.startswith(("db", "dw")) and cur:
                    tabs[cur] += [int(v, 0) for v in s[2:].split(",")]
            ctab = [tabs["b6c_tab"][i:i + 4] for i in range(0, len(tabs["b6c_tab"]), 4)]
            st = [tabs["b6a_st"][i:i + 6] for i in range(0, len(tabs["b6a_st"]), 6)]
            src = (Path(__file__).resolve().parent.parent / "msx" / "boss6.asm").read_text().splitlines()
            ga = [int(v, 0) for v in src[[i for i, s in enumerate(src) if s.startswith("c6_gun_at:")][0] + 1]
                  .split(";")[0].strip()[2:].split(",")]
            blob = {0: (b6i.parent / "boss6a.bin").read_bytes(), 1: (b6i.parent / "boss6c.bin").read_bytes()}

            def b6_img(r, off, w, h, left):
                b = blob[r][off:off + w * h // 2]
                a = np.zeros((h, w), dtype=np.uint8)
                for yy in range(h):
                    for xx in range(w):
                        v = b[yy * (w // 2) + xx // 2]
                        a[yy, xx] = (v >> 4) if xx % 2 == 0 else (v & 15)
                return a[:, ::-1] if left else a

            def b6_pieces(r, x, y, pic, gun):
                k, f = (pic & 15) - 1, (pic >> 4) & 1
                if r == 0:
                    first, n = tabs["b6a_sb"][2 * k], tabs["b6a_sb"][2 * k + 1]
                    for s in range(first, first + n):
                        w, h, dxr, dxl, dy, off = st[s]
                        yield x + (dxl if f else dxr), y + dy, b6_img(0, off, w, h, f)
                    return
                w, h, dx, dy = ctab[k + 11 * f]
                yield x + dx, y + dy, b6_img(1, tabs["b6c_off"][k], w, h, f)
                if gun:
                    ax, ay = x + (-ga[2 * k] if f else ga[2 * k]), y + ga[2 * k + 1]
                    w, h, dx, dy = ctab[7 + gun + 11 * f]
                    yield ax + dx, ay + dy, b6_img(1, tabs["b6c_off"][7 + gun], w, h, f)

            stage = stage.copy()
            pre = stage.copy()
            b6n = []
            for r in (0, 1):
                a0 = lab["tc_tile"] + 6 + 6 * r
                x, y, pic, gun = rw3(a0), rw3(a0 + 2), rb3(a0 + 4), rb3(a0 + 5)
                if x == 0xFFFF:
                    b6n.append("none")
                    continue
                if os.environ.get("CHECKFRAME_B6_WRONG"):
                    pic = (pic & 0xF0) | ((pic & 15) % 8 + 1)
                b6n.append(f"{x},{y} pic {pic} gun {gun}")
                for px, py, img in b6_pieces(r, x, y, pic, gun):
                    if pic & 32:                    # (M6c4) a hit's flash: every opaque pixel 15 (TNOT, then TOR)
                        img = np.where(img > 0, 15, 0).astype(img.dtype)
                    mx = px - 256                   # (a piece's part left of the map is never drawn: cut)
                    lo, hi = (0, 1 << 16) if v9958 else (ram_w("d_base"), ram_w("d_base") + 256)
                    if mx < lo:
                        img, mx = img[:, lo - mx:], lo
                    img = img[:, :max(0, hi - mx)]
                    for rr in range(img.shape[0] if img.shape[1] else 0):
                        paste(ring_line((py + rr) & 255), mx, img[rr:rr + 1], (img[rr:rr + 1] > 0))
            # (M6c2e) the cage in front of both robots (REA: sprites_build $1816 copies the lifts' list $FFB61E after
            # list 1, theirs; boss6_spawn $C1E8 +$28 1): its pixels put back where a robot's piece changed the stage
            chg = stage != pre
            for yy, xx, v in cage_px:
                if chg[yy, xx]:
                    stage[yy, xx] = v
            jb = rb3(lab["ex_job"])
            if 1 <= jb <= 4:
                u0 = lab["tc_tile"] + 38
                df_busy.append((max(rw3(u0) - 256, 0), ring_line(rb3(u0 + 2)), rb3(u0 + 4), rb3(u0 + 5)))
            print(f"map 6's robots drawn: $2A {b6n[0]}, $2C {b6n[1]}; job {jb}")
    bk_busy = []
    bkz, rfq, rdq2 = F["bike"], Path(prefix + ".ramf"), Path(prefix + ".ramd")
    if bkz.exists() and rfq.exists() and rdq2.exists() and "GNR" in lab and "ED_PH" in lab:
        # the motorcycle (msx/bikevdp.asm, its state at GNR + 36): its picture where it was drawn (the
        # picture's map x, the box's line, its picture and facing), the part within the box drawn (its map
        # x and width: the part shown, sides even; since F5a's a8 its lines too: from vm_dvt, the rows the
        # vertical maps' ring holds) over the stage, under the explosion and the grenades (they stay over
        # it); while its job runs (ed_job 48-62) its union and the box drawn unchecked
        bq = rfq.read_bytes()[36:64]
        bjob = rdq2.read_bytes()[lab["ED_PH"] - 0xD000 + 6]
        bdx = bq[2] | bq[3] << 8
        bcls = ram_b("vm_cls") if "vm_cls" in lab else 1
        if bcls == 2:                   # (the hostage taker's class, F5's b2: tools/msxtaker.py's pictures)
            bkz = F.get("taker") or Path(argv[3]).parent / "m27" / "taker.npz"
        elif bcls == 3:                 # (F12c5) map 7's kidnapper $27 (msx/bikevdp.asm VM_TY2, msx/kid27.asm's slot
            bkz = Path(F["bike"]).parent / "kid.npz"    # K7SL): tools/msxkid.py --rom's pictures, msxtaker's layout
        if bdx != 0xFFFF:
            bdy, bdw, bdh, bdp, bdf = box_line(bq[4]), bq[5], bq[6], bq[7], bq[8]
            bfl, bdf = bdf & 2, bdf & 1     # (bit 1: the taker's hit flash, F5's b3)
            bpx = bq[9] | bq[10] << 8
            bnz = np.load(bkz)
            bpic = bnz[f"p{bdp}_{bdf}"]
            if bfl:                         # (his own pixels 15, the hits' green; a composite's bubble kept)
                bpic = np.where(bnz[f"fl{bdp}_{bdf}"], 15, bpic).astype(bpic.dtype)
            mover_place(bnz, bdp, bdf, bpx, bq[4], bjob, bq)
            bph, bpw = bpic.shape
            bvt = ram_b("vm_dvt") if "vm_dvt" in lab else 0    # (the picture's lines above the box: F5a's a8)
            stage = stage.copy()
            u0, u1 = max(0, bdx - bpx), min(bpw, bdx + bdw - bpx)
            if u1 > u0:
                part = bpic[bvt:bvt + bdh, u0:u1]
                m = part > 0
                paste(bdy, bpx + u0, part, m)
            if 48 <= bjob <= 62:
                bk_busy.append((bdx, bdy, bdw, bdh))
        if 48 <= bjob <= 62:
            bk_busy.append((bq[20] | bq[21] << 8, box_line(bq[22]), bq[23], bq[24]))
    bm_busy_rect, bm_drawn = None, None
    bmz, rdq = F["boom"], Path(prefix + ".ramd")
    if bmz.exists() and rdq.exists() and "ED_PH" in lab:
        # the crates' explosion (msx/boom.asm): its picture drawn (bm_df) in its box (bm_x, bm_y) over the
        # stage while ED-209 has not come (they share its state's bytes); its box unchecked while its job
        # runs (ed_job, the page gets its picture with the job's last copies)
        rq = rdq.read_bytes()
        e0 = lab["ED_PH"] - 0xD000
        if rq[e0] == 0 and rq[e0 + 2] in (2, 3):
            bfr = np.load(bmz)["frames"]
            bbh, bbw = bfr.shape[1:]
            bbx, bby, bjob, bdf = struct.unpack_from("<H", rq, e0 + 3)[0], ring_line(rq[e0 + 5]), rq[e0 + 6], rq[e0 + 9]
            if bjob:
                bm_busy_rect = (bbx, bby, bbw, bbh)
            elif bdf:
                stage = stage.copy()
                bm = bfr[bdf - 1] > 0
                paste(bby, bbx, bfr[bdf - 1], bm)
                bm_drawn = (bby, bbx, bfr[bdf - 1], bm)
    gn_busy, gn_draw = [], []
    gnz, rfq, rdq2 = F["gren"], Path(prefix + ".ramf"), Path(prefix + ".ramd")
    if gnz.exists() and rfq.exists() and rdq2.exists() and "GNR" in lab and "ED_PH" in lab:
        # the thrower's grenades (msx/gren.asm): each slot's picture where it was drawn (its box's map x,
        # page line, picture, offset) over the stage, slot 1's over slot 0's; while a grenade's job runs (ed_job
        # 32-46; b6f: 40-42 the other slot's background and picture, 43 none drawn; MAG6: 44-46 the explosion's cache) its union and old box,
        # unchecked
        gq = rfq.read_bytes()
        gjob = rdq2.read_bytes()[lab["ED_PH"] - 0xD000 + 6]
        if 80 <= gjob <= 87 and ram_b("st_map") == 4 and "LF_RAM" in lab and rcq.exists():
            # (F7t3i) map 4: a press's job that took the turn from a grenade's (msx/pressvdp.asm pm_pre) holds that
            # job's step in PM_BMS (LF_RAM + 51, msx/press_ram.inc) until its end: the grenade's job is still under
            # way, as when it waits for the V9938's page build in ed_job (the Expert's 310-312: the built page
            # flipped in without the ended grenade, its job parked; the same frames without the presses unchecked)
            pbms = rcq.read_bytes()[lab["LF_RAM"] + 51 - 0xC100]
            if 32 <= pbms <= 46:
                gjob = pbms
        gpics = np.load(gnz)["pics"]
        for sl in range(2):
            gx = gq[6 * sl + 1] | gq[6 * sl + 2] << 8
            if gx == 0xFFFF:
                continue
            gl = gq[6 * sl + 3]
            gy, gf, go = ring_line(gl), gq[6 * sl + 4], gq[6 * sl + 5]
            if 32 <= gjob <= 46 and gq[12] == sl:
                gn_busy.append((gx, gy, 18, 16))
            pic = gpics[gf & 3]
            m = pic != 255
            stage = stage.copy()
            for r in range(pic.shape[0]):   # (F7f2) row by row on the ring: a box across the view's top keeps the rows
                paste(ring_line((gl + r) & 255), gx + go, pic[r:r + 1], m[r:r + 1])    # in it (were 256 lines down)
            if not (32 <= gjob <= 46 and gq[12] == sl):     # (its job under way: its boxes unchecked)
                gn_draw.append((gx + go, gy, pic))
        if 32 <= gjob <= 46 and gjob != 43:     # (MAG6: 44-46 the crates' explosion's cache and picture)
            gn_busy.append((gq[18] | gq[19] << 8, ring_line(gq[20]), gq[21], gq[22]))
    gn_under = {}
    if bm_drawn and gn_draw:
        # (INT7) a grenade lying in the explosion's box: the engine draws each in its own job's turn, the last drawn on
        # top (the crush run's 434-440: grenade B lay still beside A's explosion, which was drawn over it, and B was
        # back when the explosion's box was restored at its end). Where both pictures are opaque either one passes;
        # every other pixel of both is checked as before
        keep = stage
        stage = stage.copy()
        paste(*bm_drawn)
        for ln, mx in zip(*np.nonzero(stage != keep)):
            gn_under[(int(ln), int(mx))] = (int(keep[ln, mx]), int(stage[ln, mx]))
        stage = keep
    pv_draw, pv_bad = [], []
    if "pv_slot" in lab and rfq.exists():
        # item D (cf2d, msx/pvdp.asm): the shots and bullets drawn by the VDP, pasted into the play field where
        # they were drawn (pv_slot in the dump's .ramf, F200h-F37Fh: a picture's map x with bit 15, its box's
        # first page line, its kind and lines - 1); a box cut at the view's top shows its picture's last rows.
        # Since cf2e (labels with PV_FLAGS) pv_due's flags fail the picture whatever its pixels: the last
        # picture's job never ran (its projectiles stood a picture behind the sprites), or a projectile
        # switched in was not drawn (missing from this picture). CHECKFRAME_NOPV=1 leaves D's pictures out of
        # the model (a negative control)
        pq = rfq.read_bytes()
        po = lab["pv_slot"] - 0xF200
        if len(pq) < po + 36:
            print(f"{prefix}: the check cannot judge: the dump's .ramf ends before pv_slot (an old dump)")
            return 2
        if "PV_FLAGS" in lab:
            pf = pq[lab["pv_due"] - 0xF200] & lab["PV_FLAGS"]
            if pf & 2:
                pv_bad.append("D: THE LAST PICTURE'S JOB NEVER RAN (its projectiles stood a picture)")
            if pf & 4:
                pv_bad.append("D: A PROJECTILE SWITCHED IN NOT DRAWN (missing from this picture)")
        for sl in range(9 if not os.environ.get("CHECKFRAME_NOPV") else 0):
            px = pq[po + 4 * sl] | pq[po + 4 * sl + 1] << 8
            hk = pq[po + 4 * sl + 3]
            if hk == 0xFF or not px & 0x8000:
                continue
            px &= 0x7FFF
            py, kind, nh = pq[po + 4 * sl + 2], hk & 15, (hk >> 4) + 1
            if kind >= 14:
                # (b4f) weapon 2's sprites 1 and 2 (kinds 15, 14) of the aim pv_w2k (msx/pvw2.inc), sprite 2 without
                # the pixels sprite 1 covers (the sprites' look with the shot's own row first: msx/solids.asm
                # x_sd_w2pv); w2.npz is the set's (tools/msxw2.py)
                # (F7d) pv_w2k 5-9: weapon 3's (w3.npz, tools/msxw3.py pvw3.inc), map 4; its aims 3 and 4 (up-right,
                # up-left) give sprite 1 kind 14 and sprite 2 kind 15 (msx/pvdp.asm pv_w2kd: 16 rows in sprite 1)
                aim = pq[lab["pv_w2k"] - 0xF200]
                w3sel = aim >= 5
                w2d = np.load(Path(F["robocop"]).parent / ("w3.npz" if w3sel else "w2.npz"))
                aim = aim - 5 if w3sel else aim
                s = (15 - kind) ^ (1 if w3sel and aim in (3, 4) else 0)
                pic = np.array(w2d[f"look{aim}"][s])
                if s == 1:
                    (ox0, oy0), (ox1, oy1) = (tuple(int(v) for v in o) for o in w2d[f"offs{aim}"])
                    p0 = w2d[f"look{aim}"][0]
                    for y in range(16):
                        for x in range(16):
                            y0, x0 = y + oy1 - oy0, x + ox1 - ox0
                            if 0 <= y0 < 16 and 0 <= x0 < 16 and p0[y0, x0]:
                                pic[y, x] = 0
            else:
                pic = np.asarray(spr[f"shot{kind}"])
            rows = [r for r in range(16) if pic[r].any()]
            d = rows[0] if rows else 0
            if py == VIEW_Y and nh < len(rows):
                d += len(rows) - nh
            part = pic[d:d + nh]
            stage = stage.copy()
            paste(box_line(py), px, part, part != 0)       # (cf2g: the vertical maps' boxes pass the view)
            pv_draw.append((px, box_line(py), part))
    anim = F["stage"].with_suffix(".anim58" if v9958 and F["stage"].with_suffix(".anim58").exists()
                                  else ".anim")
    if anim.exists() and "an_phase" in lab:
        # a prop's animated cell (msx/props.asm): shown in its phase in RAM
        a = anim.read_text().split()
        ac, ar, nph = int(a[0]), int(a[1]), int(a[5])
        t = np.frombuffer(bytes.fromhex(a[6 + ram_b("an_phase") % nph]), np.uint8).reshape(16, 8)
        stage = stage.copy()
        stage[16 * ar:16 * ar + 16, 16 * ac:16 * ac + 16:2] = t >> 4
        stage[16 * ar:16 * ar + 16, 16 * ac + 1:16 * ac + 16:2] = t & 15
    shk = 0                                     # (a hostage killed: the scenery shaken, its sprites not: F5's b2,
    if "shk_y" in lab and vert:                 # msx/vdp.asm show_set and msx/cold_far.asm x_shk_sat)
        shk = ram_b("shk_y")
        shk = shk - 256 if shk >= 128 else shk
    for y in range(min(h, PLAY_H)):
        line = VIEW_Y + shk + y
        for x in range(x_lo, x_hi):
            if cam + x < stage.shape[1] and line < stage.shape[0]:
                exp_idx[y, x] = stage[line, cam + x]
                valid[y, x] = True
        for x in list(range(0, x_lo)) + list(range(x_hi, 256)):    # (the border the display uncovers: the
            exp_idx[y, x] = BORDER                                  # V9958's masked columns, the V9938's
            valid[y, x] = True                                      # R#18 shift)
    gn_alt = {}                                 # (INT7: a grenade's pixel under the explosion, as the screen shows it)
    for (ln, mx), (gv, bv) in gn_under.items():
        y, x = ln - VIEW_Y - shk, mx - cam
        if 0 <= y < min(h, PLAY_H) and x_lo <= x < x_hi and stage[ln, mx] == gv:
            gn_alt[(y, x)] = (gv, bv)
    jk_boxes = []
    if sol_sh is not None:                      # (maps 2-7, F5x: the cell under way only; under a box whose picture
        jk_boxes = list(jk_skip)                # is not yet drawn again, the solids' cells there)
        if jk_pend:
            bx, by, bw, bh = jk_pend
            for c in sol[1]:
                if 16 * c[0] < bx + bw and bx < 16 * c[0] + 16 and 16 * c[1] < by + bh and by < 16 * c[1] + 16:
                    x0, x1 = max(bx, 16 * c[0]), min(bx + bw, 16 * c[0] + 16)
                    y0, y1 = max(by, 16 * c[1]), min(by + bh, 16 * c[1] + 16)
                    for y in range(max(0, y0 - VIEW_Y - shk), min(PLAY_H, y1 - VIEW_Y - shk)):
                        for x in range(max(x_lo, x0 - cam), min(x_hi, x1 - cam)):
                            valid[y, x] = False
    elif "cr_jk" in lab and 0 < ram_b("cr_jk") <= len(boxes):   # (a stack's cells being redrawn: unchecked)
        jk_boxes = [boxes[ram_b("cr_jk") - 1]]
    for c0, r0, nc, nr in jk_boxes:
        for y in range(max(0, 16 * r0 - VIEW_Y - shk), min(PLAY_H, 16 * (r0 + nr) - VIEW_Y - shk)):
            for x in range(max(x_lo, 16 * c0 - cam), min(x_hi, 16 * (c0 + nc) - cam)):
                valid[y, x] = False
    for busy in [fo_busy_rect, bm_busy_rect] + gn_busy + bk_busy + df_busy:   # (an object's, the explosion's, a grenade's or the bike's job half done at the
        if not busy:                            # dump: its rectangle unchecked)
            continue
        bmx, bpy, bw, bh = busy
        # (FIX47) on the vertical maps the rectangle is the scenery's: a shake (shk, a hostage killed) moves it with
        # the scenery's lines, as the stage above. e_c3's t2809-t2812 on the C-BIOS MSX2+ (test143): the taker's job
        # in step 54 at shk -4 left its union's last 4 lines (176-179) checked against the picture drawn before
        # (F8b7) on the vertical maps a box whose top lies above the view's first line (ring_line puts it 256 lines on)
        # wraps into the view: its lines past the ring's end are the view's first ones (map 3's clamp pair, its
        # frame 2's top 16 lines above the view: the job's last picture, drawn while ed_job is still 96, was checked)
        for wrap in ((0, 256) if vert else (0,)):
            for y in range(max(0, bpy - wrap - VIEW_Y - shk), min(PLAY_H, bpy - wrap - VIEW_Y - shk + bh)):
                for x in range(max(x_lo, bmx - cam), min(x_hi, bmx - cam + bw)):
                    valid[y, x] = False

    # ED-209 (msx/ed209.asm): its body, gun and smoke drawn into the play field at its drawn state (its
    # state from PREFIX.ramd, D000h-D6FFh: the object at tc_slot, ed209.asm's ex_* offsets); a flashing
    # picture is its body's and gun's silhouette in 15; none out of its fight or out of view; its union
    # unchecked while its picture's job runs (the page gets the new picture with the job's last command)
    ed_clear = False
    ed_open = None                      # (its union while a job runs: unchecked, after the sprites' marks)
    rdp = Path(prefix + ".ramd")
    if rdp.exists() and "ED_PH" in lab and "tc_slot" in lab:
        rdb = rdp.read_bytes()
        rb = lambda a: rdb[a - 0xD000]
        rw = lambda a: struct.unpack_from("<H", rdb, a - 0xD000)[0]
        # (its picture's job: ex_job, ED_PH + 19, since test70; ed_job before)
        ph, o = rb(lab["ED_PH"]), lab["tc_slot"]
        job = rb(lab["ED_PH"] + 19) if "ex_job" in lab else rb(lab["ED_PH"] + 6)
        ed_clear = ph >= 3
        top = rw(o + 2) - 256 + lab["ED_BOX_DY"] - VIEW_Y if ph in (2, 3) else 0
        if ph in (2, 3) and job and ram_b("st_map") == 1:
            ux, uw = rw(o + 30), rb(o + 32)
            ed_open = (max(0, top), min(PLAY_H, top + lab["ED_BOX_H"]),
                       max(x_lo, ux - WORLD_X0 - cam), min(x_hi, ux - WORLD_X0 - cam + uw))
        elif ph == 2 and rb(o + 29) and ram_b("st_map") == 1:     # (map 2's boss is the van: below)
            ed = np.load(F["ed209"])
            ex, ey = rw(o + 20), rw(o + 2)
            df, dface, dgf, dfl, dsm = (rb(o + 22 + i) for i in range(5))
            # (FIX49) map 1's object slot mirror (msx/omirror.asm, the dump's .ramcd): a gunman's copy cut at its box asks
            # for its picture again (om_redo, then ex_dfl bit 7): its box unchecked till that job is over; a gunman whose
            # virtual slot comes after its own is drawn over it (the arcade's draw list 1: the later slot on top)
            om = None
            rcd = Path(prefix + ".ramcd")
            if "om_vs" in lab and rcd.exists():
                rc = rcd.read_bytes()
                om = (list(rc[lab["om_vs"] - 0xC000:lab["om_vs"] - 0xC000 + 7]), rc[lab["om_ved"] - 0xC000],
                      rc[lab["om_redo"] - 0xC000])
            if dfl & 0x80 or (om and om[2]):
                ccx, ccw = rw(o + 27), rb(o + 29)
                ed_open = (max(0, top), min(PLAY_H, top + lab["ED_BOX_H"]),
                           max(x_lo, ccx - WORLD_X0 - cam), min(x_hi, ccx - WORLD_X0 - cam + ccw))
            dfl &= 0x7F
            bx0, _, bw, _ = (int(v) for v in ed["boxes"][dface])
            anc = ed["anchors"][dface]
            def ed_put(k, px, py):
                pix = ed[f"c{dface}_{k}"]
                if dfl and k < 11:
                    pix = np.where(pix > 0, 15, 0)
                wx, wy = px - int(anc[k][0]), py - int(anc[k][1])
                for yy in range(pix.shape[0]):
                    sy = wy + yy - 256 - VIEW_Y
                    if not 0 <= sy < PLAY_H:
                        continue
                    for xx in range(pix.shape[1]):
                        c, wxx = int(pix[yy, xx]), wx + xx
                        sx = wxx - WORLD_X0 - cam
                        if c and ex + bx0 <= wxx < ex + bx0 + bw and x_lo <= sx < x_hi:
                            exp_idx[sy, sx] = c
                            valid[sy, sx] = True
            ed_put(df - 1, ex, ey)
            gx, gy = (int(v) for v in ed["gun_at"][df - 1])
            ed_put(8 + dgf - 1, ex + (-gx if dface else gx), ey + gy)
            if dsm:
                ed_put(11 + dsm - 1, ex, ey + int(ed["smoke_dy"][df - 1]))
            if om and om[1] != 255:
                for k in range(5):
                    if om[0][k + 2] != 255 and om[0][k + 2] > om[1]:
                        for ly, mxx, c in fo_pix.get(k, []):
                            sy, sx = ly - VIEW_Y, mxx - cam
                            if 0 <= sy < PLAY_H and x_lo <= sx < x_hi and valid[sy, sx]:
                                exp_idx[sy, sx] = c
    # a grenade goes over ED-209 (since test70 its picture's job draws a grenade again over it)
    for gpx, gy, pic in gn_draw:
        for v in range(16):
            sy = gy + v - VIEW_Y
            if not 0 <= sy < PLAY_H:
                continue
            for u in range(16):
                sx = gpx + u - cam
                if pic[v, u] != 255 and x_lo <= sx < x_hi and valid[sy, sx]:
                    exp_idx[sy, sx] = pic[v, u]
    # item D's projectiles go over ED-209 as well (cf2f): the sprites they stand for are in front of the play
    # field ED-209 is drawn into, and its job's commands over them are repaired with their pictures on top
    for ppx, ppy, part in pv_draw:
        for v in range(part.shape[0]):
            sy = ppy + v - VIEW_Y
            if not 0 <= sy < PLAY_H:
                continue
            for u in range(part.shape[1]):
                sx = ppx + u - cam
                if part[v, u] and x_lo <= sx < x_hi and valid[sy, sx]:
                    exp_idx[sy, sx] = part[v, u]

    # (F7h6) map 4's arrest: the dialogue's box and lines (msx/far12.asm, from the lift on: AR_ST 6), drawn into
    # pages 0 and 1 under the sprites; its glyphs, lines and places from tools/msxtalk.py's talk.inc beside the
    # HUD's conversion, its steps (AR_TD) and the cursor's blink (AR_BL) from the dump's .ramd, the hold from the
    # build's FAR12 labels (AR_HOLD); entry TK_W is white meanwhile (the palette's check below)
    talk_w = None
    tkp, rdq4 = Path(F["hud"]).parent / "talk.inc", Path(prefix + ".ramd")
    if "AR_ST" in lab and "AR_TD" in lab and tkp.exists() and rdq4.exists() and ram_b("st_map") == 4:
        rq4 = rdq4.read_bytes()
        def d4(n: str) -> int:
            return rq4[lab[n] - 0xD000]
        if d4("ED_PH") >= 2 and d4("AR_ST") >= 6:
            eq, dbs, cur = {}, {}, None
            for t in tkp.read_text().splitlines():
                t = t.split(";")[0].rstrip()
                m = re.match(r"^(\w+):\s*(?:equ\s+(\S+)|db\s+(.*))?$", t.strip()) if not t.startswith(" ") else None
                if m:
                    cur = m.group(1)
                    if m.group(2) is not None:
                        eq[cur] = int(m.group(2))
                        continue
                    dbs[cur] = []
                    t = ("db " + m.group(3)) if m.group(3) else ""
                if t.strip().startswith("db") and cur in dbs:
                    dbs[cur] += [int(v[:-1], 16) if v.endswith("h") else int(v) for v in t.strip()[2:].replace(" ", "").split(",")]
            hold = eq["TK_HOLD"]
            f12 = Path(argv[2][:-len(".labels")] + ".far12.labels")
            if f12.exists():
                hold = labels(f12).get("AR_HOLD", hold)
            n1, n2, x1, x2 = eq["TK_N1"], eq["TK_N2"], eq["TK_X1"], eq["TK_X2"]
            s_hold = n1 + 1
            s_clear = s_hold + hold
            s_end = s_clear + n2 + 1
            td, bl = d4("AR_TD"), d4("AR_BL")
            cells = {}
            if td < s_clear:
                for i in range(min(td, n1)):
                    cells[x1 + 8 * i] = dbs["tk_line1"][i]
                if 0 < td <= s_hold:
                    cells[x1 + 8 * min(td, n1)] = 1
                elif td > s_hold:
                    cells[x1 + 8 * n1] = bl & 1
            elif s_clear < td < s_end:
                m2 = td - s_clear
                for i in range(m2):
                    cells[x2 + 8 * i] = dbs["tk_line2"][i]
                cells[x2 + 8 * m2] = 1
            elif td >= s_end:
                for i in range(n2):
                    cells[x2 + 8 * i] = dbs["tk_line2"][i]
            glyph = dbs["tk_glyph"]
            r23b, tky = 162, (eq["TK_DY"] + 162) & 255          # (msx/boss4.asm B4_R23: the box's page lines)
            hs, adjt = 8 * (regs[26] & 0x1F), ((regs[18] & 15) ^ 7) - 7
            for y in range(PLAY_H):
                ly = (regs[23] + y) & 255
                if not (ly >= r23b or ly < (110 + r23b) - 256):
                    continue
                for x in range(x_lo, x_hi):
                    if not valid[y, x]:
                        continue
                    px = (hs + x - adjt - (regs[27] & 7)) & 255
                    if not 16 <= px < 240:
                        continue
                    c = TALK_K = eq["TK_K"]
                    if tky <= ly < tky + 8 and (px & ~7) in cells:
                        g = cells[px & ~7]
                        b = glyph[32 * g + 4 * (ly - tky) + (px & 7) // 2]
                        c = (b >> 4) if px % 2 == 0 else (b & 15)
                    exp_idx[y, x] = c
            talk_w = eq["TK_W"]
    # (F12c17) map 7's end: the president's dialogue (msx/kid27e.asm t7_step, end state 6 on): the box and talk7's
    # lines (tools/msxtalk.py talk7.inc, sim7 on the dump's t7_td), where t7_r23 and t7_ox put them in pages 0 and 1
    tk7 = Path(F["hud"]).parent / "talk7.inc"
    # (msx/kid27.inc's names are FAR22's and FAR29's: KID is tc_slot + 448; k7_end +20, t7_td +27, t7_r23 +35, t7_ox +36)
    if "tc_slot" in lab and tk7.exists() and rdq4.exists() and ram_b("st_map") == 7:
        rq7 = rdq4.read_bytes()
        kid7 = lab["tc_slot"] + 448 - 0xD000
        def d7(n: str) -> int:
            return rq7[kid7 + {"k7_end": 20, "t7_td": 27, "t7_r23": 35, "t7_ox": 36}[n]]
        td7 = d7("t7_td")
        # (F12c19) only in map 7's end (ED_PH on, k7_end 6-7), as kid27e runs it: before it, on the climb, the KID block
        # lies in the tile cache's tail and holds FFh, which drew a box the game never draws (all 221 climb dumps)
        if rq7[lab["ED_PH"] - 0xD000] and 6 <= d7("k7_end") <= 7 and td7 >= 1:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            import msxtalk
            eq7, gl7, sc7 = msxtalk.inc7(tk7)
            cells7, _ = msxtalk.sim7(sc7, td7)
            white7 = set()
            for (cx, cy), g in cells7.items():
                for r in range(8):
                    for i in range(8):
                        if gl7[8 * g + r] & (0x80 >> i):
                            white7.add((cx + i, cy + r))
            r23_7, ox7 = d7("t7_r23"), d7("t7_ox")
            hs, adjt = 8 * (regs[26] & 0x1F), ((regs[18] & 15) ^ 7) - 7
            for y in range(PLAY_H):
                dy = (regs[23] + y - r23_7) & 255
                if dy >= eq7.get("T7_BH", 110):     # (F12c18) the box's lines
                    continue
                for x in range(x_lo, x_hi):
                    if not valid[y, x]:
                        continue
                    dx = (hs + x - adjt - (regs[27] & 7) - ox7) & 255
                    if 16 <= dx < 240:
                        exp_idx[y, x] = eq7["T7_W"] if (dx, dy) in white7 else eq7["T7_K"]
            talk_w = eq7["T7_W"]
    comp = ram_b("r_comp")
    if comp >= 252 and lab.get("SPD_S3B"):      # (F7h1) state 3: ids 252-254 in the head spr_hb maps, its variant
        comp += 3 * (ram_b("spr_hb") - lab["SPD_S3B"])     # (tools/msxsprites.py ST3_VARIANTS: npz ids 252-260)
    elif lab.get("SPD_W3B") and ram_b("spr_hb") == lab["SPD_W3B"] and "w3map" in spr.files \
            and spr["w3map"][comp] >= 0:        # (F7r) the rifle's head: its gun ids give the rifle's compositions
        comp = int(spr["w3map"][comp])
    look = spr[f"look{comp}"].copy()
    if "cut_mask" in lab:                # his pairs cut to their one-layer versions this picture
        cut = ram_w("cut_mask")
        a1, a1pos = spr[f"a1{comp}"], spr[f"a1pos{comp}"]
        for t in range(len(a1)):
            if cut >> t & 1:
                x0, y0 = (int(v) for v in a1pos[t])
                for r in range(16):
                    for q in range(16):
                        y, x = y0 + r, x0 + q
                        if a1[t][r, q] and 0 <= y < look.shape[0] and 0 <= x < look.shape[1]:
                            look[y, x] = a1[t][r, q]
    if "r_hid" in lab and ram_b("r_hid"):   # a new life's blink: he is not drawn this tick
        look = np.zeros_like(look)
    if "r_hurt" in lab and ram_b("r_hurt"):  # a hit's flash: his silhouette in FLASH_COL
        look = np.where(look > 0, lab["FLASH_COL"], 0).astype(look.dtype)
    ax, ay = (int(v) for v in spr["anchors"][comp])
    dys = spr[f"dys{comp}"]
    rx, ry = ram_w("rx"), ram_w("ry")
    line_a = ry - 256
    up = 1 if any(((line_a + int(dy) - 1) & 255) == 216 for dy in dys) else 0
    xa = rx - WORLD_X0 - cam
    ya = line_a - VIEW_Y - up
    hh, ww = look.shape
    tip_box, tip_cut, tip_note = None, set(), ""     # (F7j5) his rifle's tip after the other enemies' rows (msx/far10.asm
    if "r_tip" in lab and ram_b("r_tip") and os.environ.get("CHECKFRAME_TIP") != "0":   # x_tip10): its 16 x 16 box
        nr, ne = ram_b("n_robo"), ram_b("n_en")     # in the look (its row against his anchor), drawn behind the other
        r0 = lab["sat_buf"] - 0xE000 + 4 * (nr + ne - 1)     # enemies, left out on the lines where 8 sprites stand
        ty, tx, tp = ram[r0], ram[r0 + 1], ram[r0 + 2]       # before it (the VDP's rule, marker_cut's);
        ec = 32 if ram[lab["row_src"] - 0xE000 + 4 * nr + 3] & 0x80 else 0  # CHECKFRAME_TIP=0: him whole, the old model
        tdx, tdy = (tx - ec - ram_b("anchor_x")) & 255, (ty + 1 - ram_b("anchor_y")) & 255
        tip_box = (ax + tdx - 256 * (tdx > 127), ay + tdy - 256 * (tdy > 127) + up)
        tip_cut = marker_cut(vram, regs, split, h, tp & 0xFC)
        tip_note = f", the rifle's tip last (pattern {tp}, left out on {len(tip_cut)} lines)"

    # The sprites, as the attribute table orders them (a later row is behind an earlier one): since the
    # map 1 fidelity step (its labels have r_place) the arcade's order, the last entry on top
    # (MAP2_TRUTH 2.9): a slot holding an explosion ($0E, list 4) on top, then his shots, the bullets,
    # RoboCop, the other enemies (the slot up high in front of the street's); before it the enemies
    # first, then RoboCop, the bullets and the shots.
    # Drawn here back to front.
    snotes = {'eb': '', 'en': '', 'mk': '', 'bb': ''}
    base = ram_w("cam_x") if v9958 else ram_w("d_base")
    adj = 0 if v9958 else ((regs[18] & 15) ^ 7) - 7

    def draw_marker():
        # the ITEM marker (solid_item_mark $1A2BC; msx/m1far.asm mk_one, mk_xy): over a stack's crate that
        # holds an item, then its pickup (mk_st bit 6; cr_st must still hold it), once on (bit 7), b its bits 0-2: $165 at (x - 7,
        # y - 15 - 2b), $166 at (x - 7, y + 1 + 2b), shown when cr_tk's bit 3 is clear and not on a pickup's
        # blink turns (its time cr_ptm's bit 15 and cr_tk's bit 2), one at a time (the first stack's); its
        # sprites the table's last, behind every other
        if crane_ch is not None:            # (F8c5) map 3's crane: the chain's links, one sprite each (MK_SLOT + 1),
            cz, links = crane_ch            # the table's last rows from mk_place, at most mk_n (the table's room)
            lk, (ll, lt), lcol = cz["link"], (int(v) for v in cz["link_lt"]), int(cz["link_col"])
            rows = []
            for x, y in links:
                sx0 = x + ll - WORLD_X0 - base
                if -32 <= sx0 < 256:
                    by = (y + lt - 256 - 1) & 255
                    rows.append((sx0, by - 1 if by == 216 else by))
            rows = rows[:ram_b("mk_n")]
            cuts = chain_cut(vram, regs, split, h, ram_b("mk_place"), len(rows))
            for j, (sx0, by) in enumerate(rows):
                for v in range(lk.shape[0]):
                    sy = by + 1 - VIEW_Y + v
                    if not 0 <= sy < h or sy in cuts[j]:
                        continue
                    for u in range(lk.shape[1]):
                        sx = sx0 + adj + u
                        if lk[v, u] and x_lo <= sx < x_hi:
                            exp_idx[sy, sx] = lcol
                            valid[sy, sx] = True
            ncut = sum(len(c) for c in cuts)
            snotes['mk'] = f", the chain's {len(rows)} links" + (f" ({ncut} rows past 8, left out)" if ncut else "")
            return
        e5on = lab["ED_PH"] + 5             # (msx/ed25.asm e5_on, m26_es: ED_PH + 5, + 18; M26: tc_slot + 64)
        def ram_at(a: int) -> int:              # (F12b5) a byte by its address from the dump that holds it: ram_b
            for sfx, base, size in ((".ram", 0xE000, 0xA00), (".ramcd", 0xC000, 0x2000)):  # reads .ram only (E000h
                if base <= a < base + size:     # on), and a D000h name's negative index read .ram's end: F12b4's
                    return Path(prefix + sfx).read_bytes()[a - base]    # gate and its missiles' bytes
            raise ValueError(f"{a:04X}h is in none of the dumps")
        lab["__m26"] = e5on
        if ram_b("st_bbank") == lab.get("FAR22_BANK", -1) and ram_at(lab["ED_PH"]) and ram_at(lab["__m26"]) >= 2 \
                and ram_at(lab["mk_n"]):
            # (F12b4) map 7's missiles $26 and their launch flash (msx/ed25.asm x_e7_wo): OR pairs (A, then B with CC)
            # in the ITEM marker's rows from mk_place, at most mk_n; a missile in state 2 (two at most) at (x - 7,
            # y - 7), picture m26_dirs[direction] (+ 9 by its age's bit 0 clear; bit 7 mirrored); the flash (bit 1 of
            # m26_es) at the launch spot's cells, frame (its ticks) / 2; the cells from the blob M26 (conv/miss26.bin)
            def rb(a):
                return ram_at(a)
            mb = (Path(F["bike"]).parent / "miss26.bin")
            mb = mb if mb.exists() else Path(F["bike"]).parent.parent / "miss26.bin"
            blob = mb.read_bytes()
            dirs = [0, 1, 2, 3, 4, 131, 130, 129, 128, 136, 135, 134, 5, 6, 7, 8]
            ffr = [(0, 4), (4, 4), (8, 4), (12, 2)]
            fce = [(-12, -24), (4, -24), (-12, -8), (4, -8)] * 3 + [(-12, -8), (4, -8)]
            m0, cells = lab["tc_slot"] + 64, []
            def sw(a):
                v = rb(a) | rb(a + 1) << 8
                return v - 65536 if v & 0x8000 else v
            for k in range(3):
                s = m0 + 20 * k
                if rb(s) == 2 and len(cells) < 2:
                    d = dirs[rb(s + 11) & 15]
                    pic = (d & 127) + (9 if not rb(s + 13) & 1 else 0)
                    cells.append((sw(s + 2) - 7, (rb(s + 5) - 7) & 255, pic, d >= 128))
            if rb(lab["ED_PH"] + 18) & 2:
                for k in range(3):
                    s = m0 + 20 * k
                    if rb(s) and rb(s + 15) < 8:
                        c0, cn = ffr[rb(s + 15) >> 1]
                        for c in range(c0, c0 + cn):
                            cells.append((sw(s + 16) + fce[c][0], (rb(s + 18) + fce[c][1]) & 255, 18 + c, False))
                        break
            rows = []
            for x, y, pic, mir in cells:
                sx0 = x - WORLD_X0 - base
                if -16 <= sx0 < 256:
                    by = (y - 1) & 255
                    rows.append((sx0, by - 1 if by == 216 else by, pic, mir))
            nmk = ram_b("mk_n")
            rows = rows[:(nmk if nmk != 255 else 2 * len(rows)) // 2]
            cuts = chain_cut(vram, regs, split, h, ram_b("mk_place"), 2 * len(rows))

            def bits(b):
                m = np.unpackbits(np.frombuffer(b, np.uint8)).reshape(2, 16, 8)
                return np.concatenate([m[0], m[1]], axis=1).astype(bool)
            # (F12c1) the VDP shows the lower-numbered sprite in front: the pairs are painted last to first, so that
            # where a missile overlaps its own launch flash (its first tick) its pixels win, as the VDP shows them
            # (F12b5's 3 dumps that differed, d1521, d1566 and d1689, painted the flash over the missile)
            for j, (sx0, by, pic, mir) in reversed(list(enumerate(rows))):
                o = pic * 96
                a, b = bits(blob[o:o + 32]), bits(blob[o + 32:o + 64])
                if mir:
                    a, b = a[:, ::-1], b[:, ::-1]
                ca, cb = blob[o + 64:o + 80], blob[o + 80:o + 96]
                for v in range(16):
                    sy = by + 1 - VIEW_Y + v
                    if not 0 <= sy < h:
                        continue
                    sa, sb = sy not in cuts[2 * j], sy not in cuts[2 * j + 1]
                    for u in range(16):
                        pa, pb = sa and a[v, u], sb and b[v, u]
                        col = ((ca[v] & 15) if pa else 0) | ((cb[v] & 15) if pb else 0)
                        sx = sx0 + adj + u
                        if col and x_lo <= sx < x_hi:
                            exp_idx[sy, sx] = col
                            valid[sy, sx] = True
            ncut = sum(len(c) for c in cuts)
            snotes['mk'] = f", the missiles' {len(rows)} cells" + (f" ({ncut} rows past 8, left out)" if ncut else "")
            return
        mkz, rdm = F["stage"].parent / "mark.npz", Path(prefix + ".ramd")
        mk_cut = [marker_cut(vram, regs, split, h, 4 * lab["MK_SLOT"] + 4 * j) if "MK_SLOT" in lab else set()
                  for j in (0, 1)]       # (b4g: its rows the VDP leaves out, past 8 on their line)
        if sol_sh is not None:                  # (maps 2-7: the solids' markers, msx/solids.asm sd_mark; the
            mkz = F["stage"].parent.parent / "mark.npz" if not mkz.exists() else mkz   # cells and entry 15 stage 1's)
            if not mkz.exists() or not rdm.exists():
                raise SystemExit(f"{prefix}: the check cannot judge: no mark.npz or .ramd for the solids' marker")
            mk, rdb = np.load(mkz), rdm.read_bytes()
            tk = rdb[lab["cr_tk"] - 0xD000]
            rcb = Path(prefix + ".ramc").read_bytes()

            def sv(off, k, n=1):
                a = lab["H_BLK"] + lab[off] - 0xC100 + n * k
                return rcb[a] if n == 1 else rcb[a] | rcb[a + 1] << 8
            objs = sol[0]
            for k, o in enumerate(objs):
                if o[5] != 0 or o[4] < 0 or not -256 <= o[1] - rx < 256:
                    continue                    # (F7a: an object 256 px or more from him across does nothing
                                                # that tick, msx/solids.asm sdt_go: its marker neither)
                st = sv("SDO_MK", k)
                if not st & 0x80 or tk & 8:
                    continue
                on = o[4] if st & 0x40 else k
                if not sv("SDO_ST", on):
                    # (FIX47) a pickup taken in this tick still had its marker: the tick runs the objects in their
                    # list's order (msx/solids.asm sdt_go: each object's punch, pick, drawing, then its marker), so the
                    # crate's marker was placed over its pickup before the pickup's own turn took it (e_c3's t1456-t1458
                    # on the HB-F1XDJ, test143: ST 0, the item still drawn, the marker shown). Accepted only then: its
                    # pickup after the crate in the list, still drawn in the scenery (SDO_SH), and the tick's own
                    # marker there (mk_n, mk_wx: msx/solids.asm sd_mark, cleared at each tick's start)
                    if not (st & 0x40 and on > k and sv("SDO_SH", on) and "mk_n" in lab and ram_b("mk_n")
                            and ram_w("mk_wx") == objs[on][1] - 7):
                        continue
                if st & 0x40 and sv("SDO_PT", on, 2) & 0x8000 and tk & 4:
                    continue
                x, y, b = objs[on][1], objs[on][2], st & 7
                for j, (pic, wy) in enumerate(((mk["pics"][0], y - 15 - 2 * b), (mk["pics"][1], y + 1 + 2 * b))):
                    by = wy - 256 - 1
                    if by & 255 == 216:
                        by -= 1
                    bx = x - 7 - WORLD_X0 - base
                    for v in range(16):
                        for u in range(16):
                            sx, sy = bx + adj + u, by + 1 - VIEW_Y + v
                            if pic[v, u] and x_lo <= sx < x_hi and 0 <= sy < h and sy not in mk_cut[j]:
                                exp_idx[sy, sx] = int(mk["col"])
                                valid[sy, sx] = True
                snotes['mk'] = f", the ITEM marker b {b}" + (f" ({len(mk_cut[0]) + len(mk_cut[1])} rows past 8, left out)"
                                                          if mk_cut[0] or mk_cut[1] else "")
                return
            # (F7c) the rifle sniper's drop (msx/far10.asm x_drop10, x_dmk10): the map's objects' next one, while
            # shown and no other marker is; (F7d) its rifle (mk_n 3: tools/msxrifle.py rifle.npz beside the stage's
            # m27 set), three sprites at mk_wx + 16 k, mk_wy, behind every sprite, in patterns 55-57 (the VDP's 8 a line:
            # marker_cut by each pattern)
            rfz = Path(F["robocop"]).parent / "rifle.npz"
            if ("cr_jk" in lab and ram[lab["cr_jk"] + 1 - 0xE000] > len(objs) and ram[lab["mk_n"] - 0xE000] == 3
                    and "mk_wx" in lab and rfz.exists()):
                rf = np.load(rfz)["pics"]
                bx = struct.unpack_from("<H", ram, lab["mk_wx"] - 0xE000)[0] - WORLD_X0 - base
                by = struct.unpack_from("<H", ram, lab["mk_wy"] - 0xE000)[0] - 256 - 1
                if by & 255 == 216:
                    by -= 1
                for j in range(3):
                    cut = marker_cut(vram, regs, split, h, 4 * (lab["MK_SLOT"] - 2 + j))
                    for v in range(16):
                        for u in range(16):
                            sx, sy = bx + 16 * j + adj + u, by + 1 - VIEW_Y + v
                            if rf[j][v, u] and x_lo <= sx < x_hi and 0 <= sy < h and sy not in cut:
                                exp_idx[sy, sx] = int(rf[j][v, u])
                                valid[sy, sx] = True
                snotes['mk'] = ", the dropped rifle"
            return
        if "mk_st" not in lab or not mkz.exists():
            return
        if not rdm.exists():
            raise SystemExit(f"{prefix}: the check cannot judge: no .ramd (cr_tk, cr_ptm at D000h on)")
        mk, rdb = np.load(mkz), rdm.read_bytes()
        tk = rdb[lab["cr_tk"] - 0xD000]          # (cr_tk, cr_ptm: RAM2's variables, D000h on: the .ramd)
        for k, items in enumerate(crate_items(F["stage"])):
            st = ram[lab["mk_st"] - 0xE000 + k]
            if not items or not st & 0x80 or tk & 8:
                continue
            obj = items.get(4 if st & 0x40 else 2)
            if obj is None or not rdb[lab["cr_st"] - 0xD000 + k] & (4 if st & 0x40 else 2):
                continue                    # (its object gone: the pickup taken or left; cr_st, RAM2's)
            ptm = struct.unpack_from("<H", rdb, lab["cr_ptm"] - 0xD000 + 2 * k)[0]
            if st & 0x40 and ptm & 0x8000 and tk & 4:
                continue
            x, y, b = obj[0], obj[1], st & 7
            for j, (pic, wy) in enumerate(((mk["pics"][0], y - 15 - 2 * b), (mk["pics"][1], y + 1 + 2 * b))):
                by = wy - 256 - 1                   # (its sprite's y: its top's page line less 1, 216 a
                if by & 255 == 216:                 # line up: msx/m1far.asm mkx_row)
                    by -= 1
                bx = x - 7 - WORLD_X0 - base
                for v in range(16):
                    for u in range(16):
                        sx, sy = bx + adj + u, by + 1 - VIEW_Y + v
                        if pic[v, u] and x_lo <= sx < x_hi and 0 <= sy < h and sy not in mk_cut[j]:
                            exp_idx[sy, sx] = int(mk["col"])
                            valid[sy, sx] = True
            snotes['mk'] = f", the ITEM marker b {b}" + (f" ({len(mk_cut[0]) + len(mk_cut[1])} rows past 8, left out)"
                                                          if mk_cut[0] or mk_cut[1] else "")
            return

    w2z = Path(F["robocop"]).parent / "w2.npz"     # weapon 2's two sprites (tools/msxw2.py; maps 2-7's set)
    w2 = np.load(w2z) if w2z.exists() else None
    w3z = Path(F["robocop"]).parent / "w3.npz"     # (F7c) weapon 3's (tools/msxw3.py): codes 48-63, the same way
    w3 = np.load(w3z) if w3z.exists() else None

    def draw_shots(tier=None):
        # his shots, where the engine draws them (MAME's shown list holds his shot after his entries); since
        # cf2 (labels with p2_place) in two tiers: 1 in front of the characters, 2 (sh_t2's bit) behind them
        sh = lab["shots"] - 0xE000
        kinds = [2, 3, 0, 0, 0, 1, 1, 4] * 2 + \
            [2, 2, 3, 0, 0, 0, 0, 0, 2, 1, 1, 1, 1, 1, 4, 2]   # by the shot's code: weapon 0's aims, weapon
                                        # 2's (8 + aim: weapon 0's sprite without w2.npz), then weapon 1's
                                        # directions (16 + 0-15; msx/ram2.asm shot_kind3)
        w2_kinds = [2, 3, 0, 0, 0, 0, 1, 4]     # (msx/solids.asm w2_kinds: weapon 2's by aim)
        codes = [ram[sh + 8 * k] for k in range(3)]
        rows = {}                       # a row of sh_tab: its sprite (x, y as the row's, the look)
        for k in range(3):
            aim = codes[k]
            if aim == 0xFF:
                continue
            x0 = struct.unpack_from("<H", ram, sh + 8 * k + 2)[0] - WORLD_X0 - base
            y0 = struct.unpack_from("<H", ram, sh + 8 * k + 5)[0] - 256
            if (8 <= aim < 16 and w2 is not None) or (aim >= 48 and w3 is not None):
                # weapon 2 (msx/solids.asm x_sd_w2d): its first sprite in its slot's row, its second in the
                # first free slot's; (F7c) weapon 3's, codes 48 + the aim x 2, with w3.npz's kinds
                wz, kd = (w2, w2_kinds[aim - 8]) if aim < 16 else (w3, w2_kinds[((aim - 48) >> 1) & 7])
                free = [j for j in range(3) if codes[j] == 0xFF]
                parts = [(k, 0)] + ([(free[0], 1)] if free else [])
                for row, half in parts:
                    ox, oy = (int(v) for v in wz[f"offs{kd}"][half])
                    rows[row] = (x0 + ox, y0 + oy - 1, wz[f"look{kd}"][half])
            else:
                rows[k] = (x0 - 8, y0 - 9, spr[f"shot{kinds[aim]}"])
        for k in (2, 1, 0):                 # the first row is in front
            if k not in rows or ("shot_hid" in lab and ram_b("shot_hid") >> k & 1):
                continue                    # (none, or left out this tick by the sprite budget)
            if tier is not None and (ram_b("sh_t2") >> k & 1) != (tier == 2):
                continue                    # (the other tier's)
            x, ys, shot = rows[k]
            if not 0 <= x < 256:
                continue
            if ys & 255 == 216:                         # (the vertical maps' views pass line 255; the
                ys -= 1                                 # sprite's y is its low byte, 216 a line up: rs_shots)
            for v in range(16):
                for u in range(16):
                    c = shot[v, u]
                    sx, sy = x + adj + u, ys + 1 - VIEW_Y + v
                    if c and x_lo <= sx < x_hi and 0 <= sy < h:
                        exp_idx[sy, sx] = c
                        valid[sy, sx] = True


    def draw_bullets(tier=None):
        # the enemies' bullets: behind RoboCop and the enemy, in front of his shots (the attribute table:
        # the enemy, RoboCop, the bullets, the shots), the ones the engine keeps this tick (eb_tab +13:
        # bit 0 on the sprite plane, bit 1 left out, bit 7 EC); their rows go in eb_tab's order, so of two
        # that overlap (a burst's bullet over its forerunner's spark) the first is in front: drawn last
        eb_note = ""
        if "eb_tab" in lab:
            eb = lab["eb_tab"] - 0xE000
            eb_kinds = [5, 7, 7, 7, 11, 8, 8, 8, 6, 9, 9, 9, 12, 10, 10, 10, 14, 15, 16, 17]   # (16-19: the grenade)
            drawn = 0
            for k in reversed(range(lab["EB_N"])):
                e = ram[eb + k * lab["EB_LEN"]:eb + (k + 1) * lab["EB_LEN"]]
                if not e[0] or e[13] & 3 != 1:
                    continue
                if tier is not None and bool(e[13] & 4) != (tier == 2):
                    continue                                # (cf2: +13 bit 2, tier 2: behind the characters)
                kind = 13 if e[12] else eb_kinds[e[1] if e[1] < 20 else e[1] & 15]
                bul = spr[f"shot{kind}"]
                bx = e[15] - (32 if e[13] & 0x80 else 0)
                by = (e[6] | e[7] << 8) - 256 - 9           # its line in 16 bits (its sprite's y, e[14], is the
                if by & 255 == 216:                         # low byte: msx/bullets.asm eb_place)
                    by -= 1
                for v in range(16):
                    for u in range(16):
                        c = bul[v, u]
                        sx, sy = bx + adj + u, by + 1 - VIEW_Y + v
                        if c and x_lo <= sx < x_hi and 0 <= sy < h:
                            exp_idx[sy, sx] = c
                            valid[sy, sx] = True
                drawn += 1
            if drawn:
                eb_note = f", {drawn} bullet{'s' if drawn > 1 else ''}"

        snotes['eb'] = eb_note

    def draw_balls(tier=None):
        # (BM3, RBV 1) the dome robots' bombs' balls on maps 5-7 (msx/bud_far.asm bb_place): each one the engine keeps
        # (DBM_SP + k: bit 0 on the sprite plane, bit 1 left out, bit 2 tier 2, bit 3 the pose, bit 7 EC) as two
        # sprites, A then B with CC (bomb5.npz's b<pose>: the look the VDP shows), after the bullets' rows of its tier,
        # in dbm_sl's order (DBM_S0-DBM_S3: the first in front); its box at (x + BB_DX0, y + BB_DY0), the slots' x and y
        # from the dump's .ramcd (C000h-DFFFh: DBM_S2 and DBM_S3 lie there)
        if "DBM_SP" not in lab or "BB_DX0" not in lab or ram_b("st_map") not in (5, 6, 7):   # (FIX36b: 7 too)
            return
        rc = Path(prefix + ".ramcd")
        if not rc.exists():
            snotes['bb'] = ", balls: NOT graded (.ramcd missing)"
            return
        rcb = rc.read_bytes()
        mem = lambda a: ram[a - 0xE000] if a >= 0xE000 else rcb[a - 0xC000]
        memw = lambda a: mem(a) | mem(a + 1) << 8
        bz = np.load(Path(F["gren"]).parent / "bomb5.npz")
        sx16 = lambda v: v - 65536 if v >= 32768 else v
        sxl = lambda v: v - (1 << 32) if v >= 1 << 31 else sx16(v)     # (the labels hold 32-bit negatives)
        dx0, dy0 = sxl(lab["BB_DX0"]), sxl(lab["BB_DY0"])
        drawn = 0
        slots = [lab[f"DBM_S{k}"] for k in range(4)]
        for k in reversed(range(4)):
            fl = mem(lab["DBM_SP"] + k)
            if fl & 3 != 1:
                continue
            if tier is not None and bool(fl & 4) != (tier == 2):
                continue
            look = bz[f"b{(fl >> 3) & 1}"]
            sl = slots[k]
            if fl & 0x40:   # (FIX39; FIX45 maps 6-7) the entry's lob: the j-th type-7 bullet without its spark, j the
                eb0 = lab["eb_tab"]     # entries before k that draw no bomb (flags bit 0 without bit 6: bud_far.asm bb_lix)
                lobs = [eb0 + 16 * i for i in range(6) if mem(eb0 + 16 * i) == 7 and mem(eb0 + 16 * i + 12) == 0]
                j = sum(1 for i in range(k) if mem(lab["DBM_SP"] + i) & 0x41 != 0x01)
                if j >= len(lobs):
                    snotes['bb'] = snotes.get('bb', '') + ", a lob's ball NOT graded (no lob)"
                    continue
                sl = lobs[j]
            bx = sx16((memw(sl + 3) + dx0 - lab["WORLD_X0"] - ram_w("spr_base")) & 0xFFFF)
            by = memw(sl + 6) - 256 + dy0 - 1
            if by & 255 == 216:
                by -= 1
            for v in range(16):
                for u in range(16):
                    c = look[v, u]
                    sx, sy = bx + adj + u, by + 1 - VIEW_Y + v
                    if c and x_lo <= sx < x_hi and 0 <= sy < h:
                        exp_idx[sy, sx] = c
                        valid[sy, sx] = True
            drawn += 1
        if drawn:
            snotes['bb'] = snotes.get('bb', '') + f", {drawn} ball{'s' if drawn > 1 else ''}"

    front = np.zeros((h, 256), bool)        # (F5's b5) the pieces' opaque pixels on the screen
    fpath = F["stage"].with_suffix(".pieces")
    pcm = lab.get("PC_MAPS")                # (UX1a) the maps whose pieces the ROM masks (tools/mkrom.py --pcmaps)
    pcn = int("".join(ch for ch in F["stage"].stem if ch.isdigit()) or 0)
    pr8 = lab.get("PC_R8MAPS", 0)          # (TRX1) the maps whose pieces the ROM masks on the turbo R's R800 only
    if "SDR_PC" in lab and fpath.exists() and not os.environ.get("CHECKFRAME_NOPIECES") and \
            (pcm is None or pcm >> pcn & 1 or (pr8 >> pcn & 1 and "cpu_r8" in lab and ram_b("cpu_r8"))):
        for line in fpath.read_text().splitlines():
            _, fx0, fy0, fwb, fh, fhx = line.split()
            fx0, fy0, fwb, fh = int(fx0), int(fy0), int(fwb), int(fh)
            fm = np.unpackbits(np.frombuffer(bytes.fromhex(fhx), np.uint8)).reshape(fh, 8 * fwb).astype(bool)
            for v, u in np.argwhere(fm):
                x, y = fx0 + int(u) - WORLD_X0 - cam, fy0 + int(v) - 256 - VIEW_Y - shk
                if 0 <= x < 256 and 0 <= y < h:
                    front[y, x] = True

    # (b6j, VN-20; MAP2_TRUTH.md 7.7, 7.8) a passenger on its way out of the van (its ticks 1-16: VN_WO 25-9 at the
    # picture; the street slot) is under the van's body (list 2, the body list 3): no pixel of it where the body
    # (van.npz's body1 at the van's x, its y 735) is opaque; over the door (list 1); msx/pieces.asm pq_van masks it
    # there. CHECKFRAME_NOVANMASK=1 leaves it out of the model (a negative control)
    vbody = np.zeros((h, 256), bool)
    if van_wo is not None and not os.environ.get("CHECKFRAME_NOVANMASK"):
        vzb = np.load(vnz)
        bl, bt = (int(v) for v in vzb["body1_at"])
        for v, u in np.argwhere(vzb["body1"] > 0):
            x, y = van_wo + bl + int(u) - WORLD_X0 - cam, 735 + bt + int(v) - 256 - VIEW_Y
            if 0 <= x < 256 and 0 <= y < h:
                vbody[y, x] = True

    def draw_robo(part=None):           # (F7j5) part 'tip': the rifle's tip's box alone, 'rest': the others
        if part == 'tip' and tip_box is None:
            return
        for v in range(hh):
            for u in range(ww):
                c = look[v, u]
                if part and tip_box is not None and \
                        (tip_box[0] <= u < tip_box[0] + 16 and tip_box[1] <= v < tip_box[1] + 16) != (part == 'tip'):
                    continue
                x, y = xa - ax + u, ya - ay + v
                if part == 'tip' and y in tip_cut:
                    continue
                if c and x_lo <= x < x_hi and 0 <= y < h and not front[y, x]:
                    exp_idx[y, x] = c
                    valid[y, x] = True


    def draw_enemies(which=None):        # which: None every slot; True the slots holding an explosion
                                        # ($0E: list 4, on top); False the others
        # the enemies: in front of RoboCop (before him in the attribute table, as the arcade draws them),
        # the slot up high (1) in front of the street's (0); each slot's pairs the budget cut (en_cut,
        # from its first pair DR_PB) show their one-layer versions
        enemy_note = ""
        if F["enemies"] is not None and "sl_blk" in lab:
            en2 = "st_ebank" in lab and ram_b("st_ebank")   # (a map whose pictures come from EN2, F5a a5)
            if auto:                    # (the set's blob: the engine's must be it)
                epath = F["enemies"]
                if bool(en2) != (F["enemies_format"] == "EN2"):
                    pic_bad.append(f"SET NOT AS ITS MAP'S (st_ebank {ram_b('st_ebank')}, the set {F['set']}'s {F['enemies_format']})")
            else:                       # (its npz in m27/ beside the npz given)
                epath = Path(argv[5]).parent / "m27" / "enemies2.npz" if en2 else Path(argv[5])
            if en2 and lab.get("M7_ON") and (epath.parent / "m7" / epath.name).exists():
                epath = epath.parent / "m7" / epath.name    # (F12c9) M7_ON 1: EN2 with map 7's president $28 (m27enemies7);
                #   (F12c10) told by the main labels' M7_ON: KID is msx/kid27.asm's, in the .far22.labels only
            ene = np.load(epath)
            eblob = epath.with_suffix(".bin").read_bytes()
            fmt = "EN2" if epath.name.startswith("enemies2") else "ENE"
            ntypes = 0 if fmt == "EN2" else sprblob.equates(epath.with_suffix(".inc").read_text())["ENE_TYPES"]
            cut = ram_w("en_cut")
            notes = []
            for s in (0, 1):
                lo = lab["sl_blk"] - 0xE000 + s * lab["SL_LEN"]
                lsrc = ram
                do = lab["db_blk"] - 0xE000 + s * lab["DB_LEN"]
                if not ram[do + lab["DR_ON"]]:
                    continue                # (free, blinking this tick, or no picture)
                if s == 1 and "en_flash" in lab and "fo_blk" in lab:
                    # (FIX27) a killed gunman handed over by a field slot (msx/field.asm fo_handover) drawn in
                    # sprites while that slot's picture of him still shows: two bodies where the arcade has one.
                    # Accepted only in fo_h5's state 3 (the erase's shown copy made right after this VBL).
                    def eo(f): return lab[f] - lab["en_on"]
                    if ram[lo + eo("en_dead")] and ram[lo + eo("en_type")] == 2:
                        x1 = struct.unpack_from("<H", ram, lo + eo("en_x"))[0]
                        for k in range(lab["FO_N"]):
                            fb = lab["fo_blk"] - 0xE000 + k * lab["SL_LEN"]
                            if (not ram[fb] and ram[fb + eo("en_dead")] and ram[fb + eo("en_type")] == 2
                                    and struct.unpack_from("<H", ram, fb + eo("en_x"))[0] == x1
                                    and ram[lab["fo_pic"] - 0xE000 + k]
                                    and not ("en_prep_h" in lab and ram[fb + eo("en_flash")] == 3)):
                                pic_bad.append(f"A KILLED GUNMAN SHOWN TWICE (sprite slot 1 and field slot {k}, FIX27)")
                if s == 0 and "db_own0" in lab and ram_w("db_own0") == lab.get("H_BLK"):
                    # (the hostage, the slot H, drew through the street slot's block: her logic block from
                    # the dump's MAPRAM part, .ramc: C100h-C1FFh, F5's b2)
                    rc = Path(prefix + ".ramc")
                    if not rc.exists():
                        pic_bad.append("THE HOSTAGE'S BLOCK NOT DUMPED (no .ramc)")
                        continue
                    lsrc, lo = rc.read_bytes()[lab["H_BLK"] - 0xC100:][:lab["SL_LEN"]], 0
                if which is not None and (lsrc[lo + 1] == 0x0E) != which:
                    continue
                if "DR_MIR" in lab:         # (a word since F5a's step a3, bit 15 DR_MIR; a byte before)
                    pid = struct.unpack_from("<H", ram, do + lab["DR_PIC"])[0]
                else:
                    pid = ram[do + lab["DR_PIC"]]
                mir, pid = pid >> 15, pid & 0x7FFF     # (DR_MIR: the stored picture mirrored, F5a's a4)
                lb = lambda n: lsrc[lo + lab[n] - lab["en_on"]]
                want = (sprblob.en2_find(eblob, lb("en_type"), lb("en_pal"), lb("en_f1e"), lb("en_frame"), lb("en_face"))
                        if fmt == "EN2" else
                        ene_find(eblob, ntypes, lb("en_type"), lb("en_pal"), lb("en_f1e"), lb("en_frame"), lb("en_face")))
                if not lab.get("LAB", 0) and (want is None or (want[0], want[1]) != (pid, mir)):
                    pic_bad.append(f"PICTURE NOT AS ITS TYPE MAKES IT (slot {s}: picture {pid}{' mirrored' if mir else ''}, "
                                   f"type {lb('en_type'):02X} +$13 {lb('en_pal')} +$1E {lb('en_f1e')} frame {lb('en_frame')} "
                                   f"facing {lb('en_face') & 1}: {'none' if want is None else want[0]}{' mirrored' if want and want[1] else ''})")
                elook = ene[f"look{pid}"].copy()
                ecut = cut >> ram[do + lab["DR_PB"]] & 0xFF
                a1, a1pos = ene[f"a1{pid}"], ene[f"a1pos{pid}"]
                if f"extra{pid}" in ene.files and len(ene[f"extra{pid}"]):
                    # (LOOK3) the extra layer (tools/m27.py EXTRA_CAP: a band's least-gain pair past 3 a line, the band's
                    # last): its pairs the budget cut (drawn below in their one-layer versions, as every cut pair), and
                    # pairs beyond it
                    xs = [int(k) for k in ene[f"extra{pid}"]]
                    xg = sum(1 for k in xs if ecut >> k & 1)
                    xo = sum(1 for k in range(len(a1)) if ecut >> k & 1 and k not in xs)
                    notes.append(f"slot {s}'s extra layer given way in {xg} of {len(xs)} bands" + (f", {xo} pairs beyond it cut" if xo else ""))
                for k in range(len(a1)):
                    if ecut >> k & 1:
                        x0, y0 = (int(v) for v in a1pos[k])
                        for r in range(16):
                            for q in range(16):
                                y, x = y0 + r, x0 + q
                                if a1[k][r, q] and 0 <= y < elook.shape[0] and 0 <= x < elook.shape[1]:
                                    elook[y, x] = a1[k][r, q]
                if ram[do + lab["DR_FLASH"]]:    # a hit's flash: its silhouette in FLASH_COL
                    elook = np.where(elook > 0, lab["FLASH_COL"], 0).astype(elook.dtype)
                eax, eay = (int(v) for v in ene[f"anchor{pid}"])
                if mir:                     # the engine's mirror (msx/budget.asm en_rows, outm32): a box's left
                    elook = np.fliplr(elook)    # -dx - 14 from the anchor, its pattern flipped: x to 1 - x
                    eax = elook.shape[1] - 2 - eax  # about the anchor (the cut pairs' one-layer versions too)
                ex = struct.unpack_from("<H", lsrc, lo + lab["SL_X"])[0]
                ey = struct.unpack_from("<H", lsrc, lo + lab["SL_Y"])[0]
                line_e = ey - 256
                eup = 1 if any(((line_e + int(dy) - 1) & 255) == 216 for dy in ene[f"dys{pid}"]) else 0
                xe, ye = ex - WORLD_X0 - cam, line_e - VIEW_Y - eup
                for v, u in np.argwhere(elook):
                    x, y = xe - eax + int(u), ye - eay + int(v)
                    if x_lo <= x < x_hi and 0 <= y < h and not front[y, x] and not (s == 0 and vbody[y, x]):
                        exp_idx[y, x] = elook[v, u]
                        valid[y, x] = True
                notes.append(f"slot {s}: picture {pid}{' mirrored' if mir else ''} at {ex},{ey}{' (up a line)' if eup else ''}"
                             f"{f', its pairs cut {ecut:02x}' if ecut else ''}")
            if notes:
                enemy_note = ", " + "; ".join(reversed(notes))

        snotes['en'] += enemy_note

    # (FIX45, FIX46) a type-7 lob ($2D's on map 5, $2A's on map 6, $25's on map 7; the arcade draws one picture by type,
    # the bombs' red ball) shown as a bullet's streak: on maps 5-7 a type-7 bullet without its spark on the bullets' plane
    # (eb_tab +13 bit 0 without bit 1) is LOB AS STREAK (msx/bud_far.asm bb_lob takes each lob off it into a ball's entry)
    if "eb_tab" in lab and "DBM_SP" in lab and ram_b("st_map") in (5, 6, 7):
        ebl = lab["eb_tab"] - 0xE000
        for k in range(lab["EB_N"]):
            e = ram[ebl + k * lab["EB_LEN"]:ebl + (k + 1) * lab["EB_LEN"]]
            if e[0] == 7 and not e[12] and e[13] & 3 == 1:
                mover_bad.append(f"LOB AS STREAK (bullet {k} at {e[3] | e[4] << 8},{e[6] | e[7] << 8}: a bullet's streak, "
                                 f"not the ball)")
    pic_bad = list(mover_bad) + pv_bad + split_bad + sol_bad   # (a picture the logic does not make, a set not the map's, a mover
                                         # not at its slot's place)
    arcade_order = "r_place" in lab
    tiers = "p2_place" in lab                       # (cf2: characters first, the projectiles in two tiers)
    force = os.environ.get("CHECKFRAME_ORDER")      # (negative controls: another order's model on a build's
    if force in ("old", "arcade", "flat", "notier", "behind"):  # dumps must fail; flat: the arcade's without list
        arcade_order = force != "old"               # 4 on top; notier: the arcade's, every projectile in front;
        tiers = tiers and force not in ("old", "flat", "notier")    # behind: the tiers', tier 1 behind as tier 2)
    order = ((draw_marker,), (draw_enemies, False), (draw_robo,), (draw_balls,), (draw_bullets,), (draw_shots,), (draw_enemies, True)) \
        if arcade_order else ((draw_shots,), (draw_balls,), (draw_bullets,), (draw_robo,), (draw_enemies,))
    if tiers:                                       # back to front: the marker, tier 2 (behind the characters),
        order = ((draw_marker,), (draw_balls, 2), (draw_bullets, 2), (draw_shots, 2), (draw_robo, 'tip'), (draw_enemies, False),
                 (draw_robo, 'rest'), (draw_balls, 1), (draw_bullets, 1), (draw_shots, 1), (draw_enemies, True))  # the enemies, him, tier 1, list 4
    if tiers and force == "behind":
        order = ((draw_marker,), (draw_balls, 2), (draw_bullets, 2), (draw_shots, 2), (draw_balls, 1), (draw_bullets, 1), (draw_shots, 1),
                 (draw_enemies, False), (draw_robo,), (draw_enemies, True))
    if force == "flat":
        order = ((draw_marker,), (draw_enemies,), (draw_robo,), (draw_balls,), (draw_bullets,), (draw_shots,))
    if os.environ.get("CHECKFRAME_NOMARK"):         # (a negative control: the marker left out of the model)
        order = tuple(o for o in order if o[0] is not draw_marker)
    for draw, *arg in order:
        draw(*arg)
    eb_note, enemy_note = snotes['eb'] + snotes['bb'], snotes['en'] + snotes['mk'] + tip_note
    if lab["TAGSPR"]:                    # (a test build's tag drawn with sprites: its box left out)
        x0, y0, x1, y1 = TAG_BOX
        valid[y0:y1, x0:x1] = False
    valid[PLAY_H:, :] = False            # (the strip: checked on its own below)
    if ed_open:
        valid[ed_open[0]:ed_open[1], ed_open[2]:ed_open[3]] = False
    expected = rgb[exp_idx]
    bad = valid & (expected != shown).any(-1)
    for (y, x), (gv, bv) in gn_alt.items():     # (INT7: the explosion drawn over a grenade lying in its box)
        if bad[y, x] and exp_idx[y, x] == gv and (rgb[bv] == shown[y, x]).all():
            bad[y, x] = False
    if os.environ.get("CHECKFRAME_DIFF"):     # (F7t3b) the model and the dump side by side, a debugging aid
        from PIL import Image as PImage
        PImage.fromarray(np.concatenate([expected, shown], 1).astype(np.uint8)).save(os.environ["CHECKFRAME_DIFF"])
    if os.environ.get("CHECKFRAME_DUMP"):      # (debugging: the expected indices and the picture shown)
        np.savez(prefix + "_cmp.npz", exp_idx=exp_idx, shown=shown, valid=valid, bad=bad)
    hb, note = check_hud(vram, regs, pal, ram, lab, v9958, F["hud"], ed_clear)
    if os.environ.get("CHECKFRAME_SHOWN"):     # (UX1b2) the picture as the MSX shows it, for previews: the play
        from PIL import Image as PImage
        pic = shown.copy()                     # field under the dumped registers and palette, the strip under the
        pic[PLAY_H:PLAY_H + _SHOWN["hud"].shape[0]] = _SHOWN["hud"]    # split's (colours 8-15 from split_list): a
        PImage.fromarray(pic.astype(np.uint8)).save(os.environ["CHECKFRAME_SHOWN"])  # plain render of the dump
                                               # gives the strip the play field's 8-15 (UX1b's preview, red digits)
    bad[PLAY_H:PLAY_H + hb.shape[0]] |= hb
    hud_note = ", " + note + jk_note
    n = int(bad.sum())
    cover = float(valid[:PLAY_H].mean())    # (a picture checked over less than 60 % of the play field is
    g = ram_b("grade")                      # not called exact: a guard against the model's own holes)
    show = F["stage"].with_suffix(".show.pal")          # as shown (tools/msxlevel.py's SHOW_SET)
    plain = (show if show.exists() else F["stage"].with_suffix(".pal")).read_bytes()
    want = bytearray(grade_pal(plain, g)) if g < len(GRADES) else None
    if want is not None and talk_w is not None:     # (F7h6) the dialogue's letters: entry TK_W white
        want[2 * talk_w:2 * talk_w + 2] = b"\x77\x07"
    crz = Path(F["bike"]).parent / "crane.npz"     # (F8c3) map 3's crane: entry 10 the fight's (msx/crane.asm cr_pal:
    rd_d = rdq3.read_bytes() if rdq3.exists() else None   # (both in D000h-DFFFh: the dump's .ramd)
    if want is not None and crz.exists() and rd_d and "vf_on" in lab and ram_b("st_map") == 3 \
            and rd_d[lab["vf_on"] - 0xD000] and rd_d[lab["ED_PH"] - 0xD000] < 3:   # the pages on to the clear, ED_PH 3)
        e = [int(v) for v in np.load(crz)["e10"]]
        want[20:22] = grade_pal(bytes((e[0] << 4 | e[2], e[1])), g)
    if want is not None and rd_d and ram_b("st_map") == 5 and rd_d[lab["ED_PH"] - 0xD000] == 2:
        # (F10d3) map 5's boss: entry 10 the fight's dark green 021 from T + 63 (ED_PH 2) to the clear (ED_PH 3,
        # the map's own again): msx/boss5.asm b5_e10 through b5_pal, PAL_RAM's grades
        want[20:22] = grade_pal(b"\x01\x02", g)
    pal_bad = want is None or bytes(pal) != bytes(want)
    pal_note = f", palette {'NOT ' if pal_bad else ''}grade {g + 1}"
    reg_bad = list(dict.fromkeys(pic_bad))  # (registers whose effect no pixel of the dump may show: the
    if regs[7] & 15 != BORDER:              # border around the picture, the mask)
        reg_bad.append(f"R#7 {regs[7]:02X}: the border is not entry {BORDER}")
    if v9958 and not regs[25] & 2:
        reg_bad.append(f"R#25 {regs[25]:02X}: the V9958's mask (MSK) is off")
    off = not regs[1] & 0x40                # (R#1's BL: the display on; up to test64 the turbo R's game
                                            # ran with it off, a black screen, its VRAM exact)
    set_note = f", map {ram_b('st_map')} set {F['set']}" if auto else ""
    if split:                                   # (cf4b)
        set_note += f", split at line {split[0] - 1} (table B R#5 {split[1]:02X})"
    print(f"{prefix}: {'V9958' if v9958 else 'V9938'}{set_note}, camera {cam}, RoboCop at {rx},{ry} "
          f"(composition {comp}{', moved up a line (y 216)' if up else ''}{pal_note}{enemy_note}{eb_note}"
          f"{hud_note}): "
          + (f"the display OFF (R#1 {regs[1]:02X}): nothing shown" if off else
             f"NOT exact: {'; '.join(reg_bad)}" if reg_bad else
             "exact" if n == 0 and cover >= 0.6 else
             f"exact, but only {100 * cover:.0f} % of the play field checked" if n == 0 else f"{n} pixels differ"))
    if n:
        ys, xs = np.nonzero(bad)
        print(f"  differences within x {xs.min()}-{xs.max()}, y {ys.min()}-{ys.max()}")
        img = (shown // 3).copy()
        img[bad] = (255, 0, 255)
        Image.fromarray(img).save(prefix + "_diff.png")
    return 1 if n or pal_bad or reg_bad else 0


def check_hud(vram: bytes, regs: list[int], pal: list[int], ram: bytes, lab: dict[str, int], v9958: bool,
              cells_path: Path, clear: bool = False) -> tuple[np.ndarray, str]:
    """The strip: VRAM under the split's registers and colours against h_row's cells; h_row against
    what the latched values make. Returns the strip's bad pixels and a note."""
    def ram_at(name: str, n: int = 1) -> bytes:
        return ram[lab[name] - 0xE000:lab[name] - 0xE000 + n]
    split = ram_at("split_list", 24)
    want = bytes([0, 0x9A, 0, 0x9B, 3, 0x99, 8, 0x90]) if v9958 else bytes([0, 0x92] * 3 + [8, 0x90])
    rh = list(regs)
    rh[8] |= 2
    if v9958:                                   # (its left 8 px masked as the play field's, test68)
        rh[26], rh[27], rh[25] = 0, 0, 3
    else:
        rh[18] = 0
    if "st_flags" in lab and ram_at("st_flags")[0] & 1:     # (the vertical maps, F4: the strip in page 3,
        r23 = lab["HUD_R23"]                                # R#2 and R#23 the split's too)
        want = (bytes([0x7F, 0x82, r23, 0x97, 32, 0x9A, 0, 0x9B]) if v9958
                else bytes([0x7F, 0x82, r23, 0x97, 0, 0x92, 8, 0x90]))
        rh[2], rh[23] = 0x7F, r23
        if v9958:
            rh[26], rh[27] = 32, 0
    ph = list(pal[:16]) + list(split[8:24])
    w, h, rows = render(vram, rh, ph)
    shown = np.frombuffer(b"".join(rows), np.uint8).reshape(h, w, 3)[PLAY_H:PLAY_H + msxhud.STRIP]
    _SHOWN["hud"] = shown
    raw = cells_path.read_bytes()
    cells = []
    for c in range(len(raw) // 32):
        b = np.frombuffer(raw[32 * c:32 * c + 32], np.uint8).reshape(8, 4)
        px = np.zeros((8, 8), np.uint8)
        px[:, 0::2], px[:, 1::2] = b >> 4, b & 15
        cells.append(px.tolist())
    row = list(ram_at("h_row", 32))
    lay = {k: lab["HUD_" + k] for k in ("POW_X", "BAR_X", "BAR_N", "EN_X", "EBAR_X", "UP_X", "SC_X", "TIME_X",
                                       "TDIG_X", "GAP_X", "WP_X", "WP_N", "TAG_X") if "HUD_" + k in lab}
    if "r_emax" in lab:                                 # (UX1b) the bar's length and the time's place follow
        lay = msxhud.runtime_layout(lay, ram_at("r_emax")[0])  # the energy's maximum
    exp = np.array(msxhud.strip(cells, row, lay["GAP_X"] if v9958 else None), np.uint8)
    rgb = np.array([((ph[2 * i] >> 4) * 255 // 7, (ph[2 * i + 1] & 7) * 255 // 7, (ph[2 * i] & 7) * 255 // 7)
                    for i in range(16)], np.uint8)
    bad = (rgb[exp] != shown).any(-1)
    v = {k: ram_at(k)[0] for k in ("h_e", "h_tmin", "h_tsec", "h_bon", "h_bhp", "h_bstep")}
    wp = (ram_at("h_wp")[0], ram_at("h_wa")[0]) if "h_wp" in lab else (0, 0)
    tag = lab.get("TAG", 0) if lab.get("TAGSPR", 1) == 0 else 0     # (test28 on: the tag in the HUD)
    names = msxhud.hud_row(lay, v["h_e"], v["h_tmin"], v["h_tsec"], ram_at("h_score", 4), bool(v["h_bon"]),
                           v["h_bhp"], v["h_bstep"], *wp, tag, clear and not v["h_bon"], ram_at("h_lv")[0])
    row_ok = [lab["HC_" + nm] for nm in names] == row
    split_ok = split[:8] == want
    colours_ok = split[8:24] == msxhud.hud_palette()   # (the strip is drawn with these: they are checked
    time = f"{v['h_tmin']:x}:{v['h_tsec']:02x}"         # against the tool that made them)
    whole = row_ok and split_ok and colours_ok
    note = (f"HUD {'exact' if not bad.any() and whole else f'{int(bad.sum())} pixels differ' if bad.any() else 'NOT exact'} (POWER {v['h_e']}, TIME "
            f"{time}, score {ram_at('h_score', 4).hex()}{', ENEMY %d' % v['h_bhp'] if v['h_bon'] else ''}"
            f"{'' if row_ok else ', ROW NOT AS THE VALUES MAKE IT'}{'' if split_ok else ', SPLIT LIST WRONG'}"
            f"{'' if colours_ok else ', ITS COLOURS NOT tools/msxhud.py hud_palette'})")
    if not row_ok or not split_ok or not colours_ok:
        bad[:] = True
    return bad, note


if __name__ == "__main__":
    sys.exit(main(sys.argv))
