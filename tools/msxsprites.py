#!/usr/bin/env python3
"""RoboCop in MSX hardware sprites (sprite mode 2, OR pairs): M2 of docs/PORT_PLAN.md.

robocop2's technique (its tools/msxsprites.py, proven on real machines), applied to the arcade's
frames (tools/robocop_frames.py):

- A composition is what the arcade shows of him in one frame: the legs frame with the torso frame
  over it (drawn after the legs, so on top; lifted by $FFB252: -1 on walk phases 2, 3, 6, 7, -11
  crouched), or one whole-body frame. Facing left the arcade mirrors a frame unless its record
  forbids it (bit 15 of its first word: the torsos $02 and $03, drawn for the left side).
- His pens (sprite palette 0) map to the stage's joint palette (tools/msxlevel.py), whose
  entries 1-7 are OR-closed and fitted to him, by weighted CIELAB distance.
- A composition is cut into bands of 16 lines that end on his anchor line (the feet): a band
  holding the same pixels in two compositions gives the same sprites, so the walk keeps his
  look from frame to frame and the pool shares them.
- Each band takes the fewest 16x16 boxes that cover its pixels, each at the leftmost pixel not
  yet covered. Per box and line: one colour (layer A), or an OR pair, A colour p and B colour q
  (CC = 1, right after its A in the SAT): pixels in A only show p, in B only q, in both p|q.
- At most CAP sprites on a line: where a band would need more, the boxes whose pair gains least
  keep one layer. The rest of a line's 8 is left to the shots (three at most, one sprite each).
- The muzzle flash (frames $05-$09, sprite palette 4, drawn over the torso: frame = gun torso + 5)
  is part of his composition on the tick he fires, so it never adds sprites to a line; its lines
  take OR pairs over the whole palette (his own keep entries 1-7).
  - A firing composition keeps the pose's boxes where they are (from the anchor): the boxes the
    flash leaves alone are the pose's very sprites, so his body does not change while he fires.
    The flash's other pixels get boxes of their own on the grid of the nearest pose box. Where the
    flash reaches into a pose box (the gun's), that box keeps the pose's sprites for his body and
    the flash's pixels take the line's own colours. Over the line budget only the flash's own
    boxes lose their pairs, then their smallest ones go; the pose's sprites never change
    (2026-11-07: a flash on the left first moved every box of the band, then re-fitted the gun's
    box: his chest's pixels changed colour on each shot to the left).
- The shots ($15E across, $15F up, $160 diagonal; mirrored for the left) are one sprite each, one
  colour a line from the whole palette.

Outputs, in <out dir>:
- robocop_spr.bin: the ROM data, 8 KiB banks (FORMAT below);
- robocop_spr.inc: equates for msx/ (bank count, table offsets);
- robocop_spr.png: every composition, arcade | MSX;
- robocop_spr.npz: every composition's MSX look (palette indices) and anchor, for the checks
  (tools/checkframe.py);
- statistics on stdout.

FORMAT (little-endian; banks counted from the data's first bank):
- bank 0, offset 0: the composition index, 3 bytes an id: bank, offset (word) of its record;
- then the lookup (SPR_LOOK): for legs frame L ($0A-$14, 11 rows) and torso slot T (TORSOS order,
  16 columns): 4 bytes, the right-facing and the left-facing composition's id, then the same with
  the muzzle flash (FFh: none);
- then the whole-body lookup (SPR_BODY): per frame number $00-$48, the two ids;
- then the shots (SPR_SHOTS): 5 sprites of 48 bytes (pattern 32, colours 16): across, across
  mirrored, up, diagonal, diagonal mirrored;
- records, none crossing a bank: db n, m; then n times (in SAT order): db dy, dx (signed, from the
  anchor to the sprite's top left), db bank, dw offset of its 48 bytes (pattern 32, colours 16;
  the B sprites' colour bytes carry CC = 40h), db link (0: a box of one layer; 80h + t: the A of
  a pair, its one-layer version the tail's entry t; 40h: the B of the pair before); then m times,
  a pair's one-layer version: db bank, dw offset, db its band (the dy of its band, signed), db its
  rank in the band (0: the pair that gains least, cut first);
- the sprite pool: 48-byte entries, 170 a bank.

Maps 2-7 (--m27; tools/m27.py, docs/FULL_PORT_PLAN.md 8.6: option A with red): the same compositions
against a maps 2-7 palette (any of them: only the entries they share are used).
- His own pens keep entries 1-7, which are stage 1's: his body is stage 1's pixel for pixel, and the
  compositions without the flash keep stage 1's records and sprites.
- The fire's palette 4 (the flash, the shots, the bullets) takes maps 2-7's hand map (m27.MATCH_AS_PAL[4]:
  its reds on 500), the shots' and bullets' lines their own table on top of it (m27.SHOTS_AS), and no
  pixel shows an entry outside m27.ALLOWED.
- Writes <out dir>/robocop_spr.bin, .npz and .png as above, the whole maps 2-7 set (the reference), and
  no robocop_spr.inc: its equates must equal stage 1's (<base dir>/robocop_spr.inc), which is checked.
- Writes <out dir>/robocop_delta.bin and .inc (SPD_BANKS, SPD_REL, SPD_RECS, SPD_POOL): what the set
  changes in stage 1's blob <base dir>/robocop_spr.bin, for a ROM that keeps stage 1's blob and adds
  the delta beside it, its first bank REL banks after stage 1's first (--delta-at REL; stage 1's
  SPR_BANKS by default: the delta right after SPR). The format, the engine's change (the head's bank in
  three places) and the round trip are tools/sprblob.py's, "ROBOCOP'S MAPS 2-7 DELTA"; the set rebuilt
  from stage 1's blob and the delta must equal the whole one, which is checked here.
<base dir> is stage 1's conversions (--base DIR; by default <out dir>'s parent).

usage: msxsprites.py <set .zip> <maincpu.bin> <pal.bin> <palx.bin> <stage .pal> <out dir> [--m27 [--base DIR] [--delta-at REL]]
(needs numpy and Pillow)
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import m27  # noqa: E402
import sprblob  # noqa: E402
from levelmap import palette  # noqa: E402
from msxlevel import LAB_W, lab  # noqa: E402
from robocop_frames import frames, render, sprite_cells  # noqa: E402

CAP = 5                                   # RoboCop's sprites on a line, at most
PAIRS = [(p, q) for p in range(1, 8) for q in range(p + 1, 8)]
WIDE_PAIRS = [(p, q) for p in range(1, 16) for q in range(p + 1, 16)]
GUN_TORSOS = (0x00, 0x01, 0x02, 0x03, 0x04)     # their flash: frame + 5
SHOTS = [(0x15E, False), (0x15E, True), (0x15F, False), (0x160, False), (0x160, True)]
# His shot across ($15E and its mirror), drawn by hand: the user's choice A of SHOT2 (2026-11-24, variant "a1" of
# build/msx/ROBOCOP_ARCADE_side_shot_preview_v3.png; before it choice B of 2026-11-17, "os sprites dos tiros do
# robocop na horizontal parecem salsichas voando"). The arcade's shot is 3 rows of 15 px whose colour runs along it:
# a near-black red tail (pens 2, 3), red, orange, a white head. A sprite has one colour a line, so: rows 7 and 9 red
# (cols 1-12), row 8 white (cols 1-15), which runs 3 px past the red lines as a white tip (head on col 15, going
# right; the mirror going left). ONE sprite: the same sprite, rows and size as before, so no time and no layer (D
# draws it from these same bytes). Each row: (its part, its pixels, x 0-15).
SHOT_ACROSS = {7: ("red", ".XXXXXXXXXXXX..."), 8: ("white", ".XXXXXXXXXXXXXXX"), 9: ("red", ".XXXXXXXXXXXX...")}
# the parts' entries and their colours (R, G, B 0-7), stage 1's palette and maps 2-7's (m27.ALLOWED's 11 and 3)
SHOT_ACROSS_ENTRIES = {False: {"red": (9, (5, 0, 0)), "white": (3, (5, 5, 5))},
                       True: {"red": (11, (5, 0, 0)), "white": (3, (5, 5, 5))}}
# the enemies' bullets after his shots, kinds 5-13 (task_14: $3893E's cells, palette 4, centred): across
# right, left; diagonal down-right, down-left, up-left, up-right; down, up; then the hit's spark $167
EBULLETS = [(0x169, False, False), (0x169, True, False), (0x168, False, False), (0x168, True, False),
            (0x168, True, True), (0x168, False, True), (0x16A, False, False), (0x16A, False, True),
            (0x167, False, False)]
# the thrower's grenade after them, kinds 14-17 (type $1E's frames, $3A39A's records: one cell each, $81A-$81D,
# palette 10, the cell's lowest row on the object's y): an enemies' bullet on the MSX (msx/thrower.asm)
GRENADE = [(0x81A + k, False, False) for k in range(4)]
# Stage 1's palette as RoboCop's look was approved in it (the joint fit's, its 15 the olive the MSX shows as
# the hit flash's green), before map 1's palette R3 (cf3a; tools/msxlevel.py STAGE1_PAL). His pixels show
# only ROBO_ENTRIES, whose colours R3 keeps: his compositions are matched against FROZEN1, byte for byte as
# approved, and the stage palette must hold those entries' colours (checked). The shots' and bullets' table
# keeps each line's choice whose entry kept its colour; a line on an entry R3 changed (4 lines of his shot
# up were on the near-black red 100 at entry 10, now the orange 421) is matched again against the stage
# palette. (The grenade's sprites, kinds 14-17, keep their hand-made entries 2 and 6: msx/bullets.asm never
# shows them, msx/gren.asm draws the grenade.)
FROZEN1 = "110 000 321 555 012 111 222 333 344 500 100 010 210 430 443 330"
ROBO_ENTRIES = {1, 2, 3, 4, 5, 6, 7, 9, 13, 14}
GRENADE_PAL = 10
GRENADE_BODY = [5, 6, 7, 8, 14, 15]    # its pens: the olive body, its outline and its highlight; the pin
GRENADE_RING = [9, 10, 11, 12]         # (blue-grey): one colour a line, the body's or the pin's
GRENADE_BODY_C = 2                     # (stage 1's entries: the tan, the nearest warm one the street does not
GRENADE_RING_C = 6                     # swallow, the olive 15 being the hits' green; the pin grey)
LEGS = list(range(0x0A, 0x12)) + [0x13, 0x14]   # walk cycle, crouched, in the air
TORSOS = [0x48, 0x00, 0x01, 0x02, 0x03, 0x04, 0x15, 0x16, 0x17]
# The gun facing right in grey (the user's choice on test8, 2026-11-07: "the gun's pixels more to
# the grey, only the gun's, not his hand's just below, and only facing right"). The arcade shades
# the Auto-9 in his navy; on the MSX that navy is entry 012, a blue. In torso $00's own
# coordinates (from his anchor, before the lift), the gun's area: lines -44..-42 from x +8,
# lines -41..-39 from x +11 (his hand, x +4..+10 down to line -36, keeps its navy). There his navy
# pens become the greys of the same lightness: 4 (17,34,56) -> 10 (34,34,34), 5 (56,71,104) -> 12
# (71,71,71), 6 (90,104,123) -> 13 (123,123,123).
GUN_GREY = {0x00: ([(-44, -42, 8), (-41, -39, 11)], {4: 10, 5: 12, 6: 13})}
BODIES = list(range(0x1E, 0x29)) + list(range(0x2F, 0x48))
# Maps 2-7 only: whole-body slots that hold a composition of legs and a torso instead (F5's b4d, PR-15). The
# torso $20 (head down, gun lowered) is no whole body: the arcade draws it over the walk's legs in his
# state 2, a hostage's death (player_frames $18E8C, state 2 at $19102: the legs $18FF4, the lift $19060,
# then the torso $20). Stage 1 has no hostage and keeps its slot as it is (frozen); the engine shows the
# slot in maps 2-7 only (msx/cold_far.asm x_st_two), with his standing legs $0A (lift 0).
BODY_M27 = {0x20: (0x0A, 0x20)}
BANK = 0x2000
POOL_PER_BANK = BANK // 48
# (F7h1) state 3 (player_frames_st3 $1911A): the variants (legs, lift), each a head; ids ST3_ID0.. its torsos
ST3_VARIANTS = [(0x1C, 0), (0x1C, -1), (0x1D, -11)]
ST3_TORSOS = (0x19, 0x1A, 0x1B)
ST3_ID0 = 252
W3_FLASH = {0x00: (0x2A, False), 0x01: (0x2C, False), 0x02: (0x2A, True), 0x03: (0x2C, True),
            0x04: (0x2E, False)}      # (F7r) the rifle's flash by the gun's torso: frame, mirrored


def lift(legs: int) -> int:
    """$FFB252 for a legs frame: -11 crouched, -1 on walk phases with bit 1, 0 in the air."""
    if legs == 0x13:
        return -11
    if legs == 0x14:
        return 0
    return -1 if (legs - 0x0A) & 2 else 0


def compose(parts: list[tuple], cells: np.ndarray):
    """Pens of a composition: (frame, lift, mirror[, grey]) drawn in order, later on top; grey is a
    GUN_GREY entry (its area's pens remapped). Returns the pens (16 x the sprite palette + the pen:
    RoboCop's palette 0 gives 1-15, the flash's palette 4 65-79) and the anchor's position in it
    (x, y)."""
    drawn = []
    for fr, lf, mirror, *grey in parts:
        pens, pals, left, top = render(fr, cells, mirror and not fr["flags"] & 0x8000)
        pens = np.where(pens > 0, pals * 16 + pens, 0).astype(np.uint8)
        if grey and grey[0]:
            area, remap = grey[0]
            for y_from, y_to, x_from in area:
                for y in range(y_from, y_to + 1):
                    for x in range(x_from, left + pens.shape[1]):
                        r, c = y - top, x - left
                        if 0 <= r < pens.shape[0] and 0 <= c < pens.shape[1] and pens[r, c] in remap:
                            pens[r, c] = remap[pens[r, c]]
        drawn.append((pens, left, top - lf))     # a lift of -1 moves the frame 1 line down
    x0 = min(d[1] for d in drawn)
    y0 = min(d[2] for d in drawn)
    x1 = max(d[1] + d[0].shape[1] for d in drawn)
    y1 = max(max(d[2] + d[0].shape[0] for d in drawn), 0)
    out = np.zeros((y1 - y0, x1 - x0), np.uint8)
    for pens, left, top in drawn:
        m = pens > 0
        out[top - y0:top - y0 + pens.shape[0], left - x0:left - x0 + pens.shape[1]][m] = pens[m]
    return out, -x0, -y0


class Converter:
    """Bands, boxes and per-line OR pairs (robocop2's Converter, with pen-to-entry distances)."""

    def __init__(self, dpen: np.ndarray, cap: int = CAP):
        self.dpen = dpen       # (256 pens, 16 entries): weighted CIELAB distance
        self.cap = cap         # sprites on a line, at most (RoboCop CAP; an enemy tools/msxenemies.py's)
        self.wide = False      # True: colours and pairs over the whole palette (the flash)
        self.dropped = 0       # flash boxes left out of a firing composition over the line budget
        self.pairs_dropped = 0  # OR pairs the line budget turned into one colour
        self.smooth = 0.0      # > 0 (the enemies): a box's one-colour lines chosen together, see line_colours
        self.pen_lab = None    # with smooth: (256, 3) each pen's colour as wanted, CIELAB
        self.ent_lab = None    # with smooth: (16, 3) the entries' colours as shown, CIELAB
        self.lab_w = None      # with smooth: the CIELAB weights of dpen
        self.box_cap = 0       # boxes in a band, at most (0: cap); with cap above it, pairs on top of
                               # them (the motorcycle: 4 boxes, the engine cutting its pairs on full lines)
        self.never = 0         # an entry no pair's pixel shows (0: none): it takes the nearer of p, q
                               # (the enemies: the hit flash's entry, tools/msxenemies.py)

    def line_colours(self, rows: list, masks: list) -> dict[int, int]:
        """One colour per line of a box, chosen down the box at once: each line's pixel error plus
        self.smooth times the error of the step to the line above against the original's, column by
        column (the colours' vertical differences in weighted CIELAB). Lines picked one by one
        flipped between far colours as the mix of the original's shades changed (the thugs' olive
        trousers in beige and dark green stripes); now a line changes colour where the original
        does."""
        last = 16 if self.wide else 8
        ent, w = self.ent_lab[1:last], self.lab_w
        dc = ent[None, :, :] - ent[:, None, :]          # [previous, this]: this - previous
        ndc = (dc ** 2 * w).sum(-1)
        ks = [k for k in range(16) if masks[k].any()]
        err = [self.dpen[rows[k][masks[k]]][:, 1:last].sum(0) for k in ks]
        cost, back = err[0].astype(np.float64), []
        for j in range(1, len(ks)):
            k0, k1 = ks[j - 1], ks[j]
            both = masks[k0] & masks[k1]
            step = np.zeros_like(ndc)
            if k1 == k0 + 1 and both.any():
                do = self.pen_lab[rows[k1][both]] - self.pen_lab[rows[k0][both]]
                step = self.smooth * (int(both.sum()) * ndc - 2 * (dc * (w * do.sum(0))).sum(-1) + (do ** 2 * w).sum())
            tot = cost[:, None] + step
            back.append(tot.argmin(0))
            cost = tot.min(0) + err[j]
        c = int(cost.argmin())
        out = [c]
        for b in reversed(back):
            c = int(b[c])
            out.append(c)
        return {k: c + 1 for k, c in zip(ks, reversed(out))}

    def line_states(self, rows: list, masks: list, keep: int = 40) -> dict[int, tuple[int, int]]:
        """The full version's lines, chosen down the box at once as line_colours does: each line one
        colour (p, 0) or an OR pair (p, q) whose pixels take p, q or p|q, whichever is nearest; the
        step to the line above is costed on each pixel's own colour. A line keeps its keep best
        states (lines picked one by one striped the thugs' trousers through their pairs too)."""
        last = 16 if self.wide else 8
        pairs = np.array(WIDE_PAIRS if self.wide else PAIRS)
        opts = np.concatenate([pairs, (pairs[:, 0] | pairs[:, 1])[:, None]], 1)       # (P, 3)
        singles = np.arange(1, last)
        states = [(int(c), 0) for c in singles] + [(int(a), int(b)) for a, b in pairs]
        sw = np.sqrt(self.lab_w)
        ks = [k for k in range(16) if masks[k].any()]
        lines = []
        for k in ks:
            pens = rows[k][masks[k]]
            d = self.dpen[pens]                                    # (n, 16)
            dd = d[:, opts]                                        # (n, P, 3)
            am = dd.argmin(2)
            colp = opts[np.arange(len(opts))[None, :], am]         # (n, P)
            cols = np.concatenate([np.repeat(singles[None, :], len(pens), 0), colp], 1).T   # (S, n)
            errs = np.concatenate([d[:, 1:last].sum(0), dd.min(2).sum(0)])
            best = np.argsort(errs, kind="stable")[:keep]
            c16 = np.zeros((len(best), 16), np.int64)
            c16[:, masks[k]] = cols[best]
            lines.append((best, c16, errs[best]))
        cost, back = lines[0][2].astype(np.float64), []
        for j in range(1, len(ks)):
            k0, k1 = ks[j - 1], ks[j]
            both = masks[k0] & masks[k1]
            if k1 == k0 + 1 and both.any():
                do = self.pen_lab[rows[k1][both]] - self.pen_lab[rows[k0][both]]          # (n, 3)
                x = ((self.ent_lab[lines[j][1][:, both]] - do[None]) * sw).reshape(len(lines[j][0]), -1)
                y = (self.ent_lab[lines[j - 1][1][:, both]] * sw).reshape(len(lines[j - 1][0]), -1)
                step = self.smooth * ((x ** 2).sum(1)[None, :] + (y ** 2).sum(1)[:, None] - 2 * y @ x.T)
            else:
                step = np.zeros((len(lines[j - 1][0]), len(lines[j][0])))
            tot = cost[:, None] + step
            back.append(tot.argmin(0))
            cost = tot.min(0) + lines[j][2]
        i = int(cost.argmin())
        out = [i]
        for b in reversed(back):
            i = int(b[i])
            out.append(i)
        return {k: states[int(lines[j][0][i])] for j, (k, i) in enumerate(zip(ks, reversed(out)))}

    def line_choice(self, pens: np.ndarray):
        last = 16 if self.wide else 8
        one = self.dpen[pens][:, 1:last].sum(0)
        c = int(one.argmin()) + 1
        e1 = float(one[c - 1])
        best = None
        if len(set(pens.tolist())) > 1:
            d = self.dpen[pens]
            for p, q in (WIDE_PAIRS if self.wide else PAIRS):
                e = float(np.minimum(np.minimum(d[:, p], d[:, q]), d[:, p | q]).sum())
                if best is None or e < best[0]:
                    best = (e, (p, q))
        return c, e1, (best[1] if best else None), (best[0] if best else e1)

    def box(self, img: np.ndarray, x0: int, y0: int) -> dict | None:
        h, w = img.shape
        A, A1, B = (np.zeros((16, 16), np.uint8) for _ in range(3))
        cA, cA1, cB = (np.zeros(16, np.uint8) for _ in range(3))
        look = np.zeros((16, 16), np.uint8)
        look1 = np.zeros((16, 16), np.uint8)
        e_full = e_one = 0.0
        pairs = 0
        rows = [np.array([img[y0 + k, x] if 0 <= y0 + k < h and 0 <= x < w else 0 for x in range(x0, x0 + 16)])
                for k in range(16)]
        masks = [r > 0 for r in rows]
        chosen = full = None
        if self.smooth and any(m.any() for m in masks):
            chosen, full = self.line_colours(rows, masks), self.line_states(rows, masks)
        for k in range(16):
            row, m = rows[k], masks[k]
            if not m.any():
                continue
            c, e1, pair, e2 = self.line_choice(row[m])
            if chosen:
                c = chosen[k]
                e1 = float(self.dpen[row[m], c].sum())
                p, q = full[k]
                pair = (p, q) if q else None
                e2 = float(np.minimum(np.minimum(self.dpen[row[m], p], self.dpen[row[m], q]),
                                      self.dpen[row[m], p | q]).sum()) if q else e1
                if q == 0:              # the full version's own colour on this line
                    A1[k, m], cA1[k], look1[k, m] = 1, c, c
                    e_one += e1
                    A[k, m], cA[k], look[k, m] = 1, p, p
                    e_full += float(self.dpen[row[m], p].sum())
                    continue
            A1[k, m], cA1[k], look1[k, m] = 1, c, c
            e_one += e1
            if pair is None or (e1 <= e2 and not chosen):     # (smooth: the pair chosen down the box)
                A[k, m], cA[k], look[k, m] = 1, c, c
                e_full += e1
                continue
            p, q = pair
            pairs += 1
            cA[k], cB[k] = p, q
            e_full += e2
            for i in np.nonzero(m)[0]:
                kk = min((t for t in (p, q, p | q) if t != self.never), key=lambda t: self.dpen[row[i], t])
                look[k, i] = kk
                A[k, i] = kk in (p, p | q)
                B[k, i] = kk in (q, p | q)
        if not A1.any():
            return None
        return {"x": x0, "A": A, "B": B, "cA": cA, "cB": cB, "A1": A1, "cA1": cA1, "look": look,
                "look1": look1, "has_b": pairs > 0, "gain": e_one - e_full, "e_one": e_one}

    def layout_like(self, img: np.ndarray, ax: int, ay: int, ref: dict) -> list[tuple[int, list[dict]]]:
        """A firing composition's bands (the pose ref with the flash over it): the pose's boxes
        kept at their places from the anchor, those without flash pixels copied as they are (the
        same sprites); the flash's other pixels in boxes of their own on the nearest pose box's
        grid. Over CAP, pairs go from the flash's own boxes first, then from the shared ones."""
        m = img > 0
        flash_px = img >= 64                # the flash's pens (sprite palette 4) in this image
        rows = np.nonzero(m.any(1))[0]
        top, bottom = int(rows[0]), int(rows[-1])
        first = ay - 16 * (-(-(ay - top) // 16))
        ref_bands = {y - ref["ay"]: boxes for y, boxes in ref["lay"]}
        out = []
        for y in range(first, bottom + 1, 16):
            lo, hi = max(0, y), max(0, y + 16)
            fixed = [(b["x"] - ref["ax"] + ax, b) for b in ref_bands.get(y - ay, [])]
            owned = np.zeros(img.shape[1], bool)
            for x, _ in fixed:
                owned[max(0, x):max(0, x + 16)] = True
            boxes = []
            for x, b in fixed:
                nb = dict(b, x=x, kind=0)            # the pose's own sprites
                if flash_px[lo:hi, max(0, x):max(0, x + 16)].any():
                    nb = self.paint_flash(nb, img, flash_px, y)
                boxes.append(nb)
            extra = {}
            for x in np.nonzero(m[lo:hi].any(0) & ~owned)[0]:
                x = int(x)
                if any(x0 <= x < x0 + 16 for x0 in extra):
                    continue
                if fixed:
                    rx = min((fx for fx, _ in fixed), key=lambda fx: abs(fx - x))
                    x0 = rx + 16 * ((x - rx) // 16)
                else:
                    x0 = x
                extra[x0] = True
            for x0 in sorted(extra):            # each column drawn by one box only
                a, z = max(0, x0), max(0, x0 + 16)
                part = img.copy()
                part[:, a:z][:, owned[a:z]] = 0
                nb = self.box(part, x0, y)
                owned[a:z] = True
                if nb:
                    nb["kind"] = 2
                    boxes.append(nb)
            boxes.sort(key=lambda b: b["x"])
            n = len(boxes) + sum(1 for b in boxes if b["has_b"])
            for b in sorted((b for b in boxes if b["has_b"] and b["kind"] == 2), key=lambda b: b["gain"]):
                if n <= self.cap:
                    break
                b.update({"A": b["A1"], "cA": b["cA1"], "B": np.zeros_like(b["B"]),
                          "cB": np.zeros_like(b["cB"]), "look": b["look1"], "has_b": False, "gain": 0.0})
                n -= 1
            while n > self.cap:                 # the flash's smallest boxes go (the pose's count fits)
                b = min((b for b in boxes if b["kind"] == 2), key=lambda b: int(b["A"].sum()))
                boxes.remove(b)
                n -= 1
                self.dropped += 1
            out.append((y, boxes))
        cap = getattr(self, "total_cap", None)  # (F7r) the rifle's flash: MAXSPR sprites in all; the flash's
        if cap:                                 # own pairs go first (least gain), then its smallest boxes
            def count() -> int:
                return sum(len(bs) + sum(1 for b in bs if b["has_b"]) for _, bs in out)
            for b in sorted((b for _, bs in out for b in bs if b["has_b"] and b["kind"] == 2),
                            key=lambda b: b["gain"]):
                if count() <= cap:
                    break
                b.update({"A": b["A1"], "cA": b["cA1"], "B": np.zeros_like(b["B"]),
                          "cB": np.zeros_like(b["cB"]), "look": b["look1"], "has_b": False, "gain": 0.0})
                self.cut_total += 1
            while count() > cap:
                own = [(int(b["A"].sum()), k, i) for k, (_, bs) in enumerate(out) for i, b in enumerate(bs)
                       if b["kind"] == 2]
                if not own:
                    break
                _, k, i = min(own)
                del out[k][1][i]
                self.dropped += 1
                self.drop_total += 1
        return out

    def paint_flash(self, b: dict, img: np.ndarray, flash_px: np.ndarray, y: int) -> dict:
        """A pose box the flash reaches into: the pose's sprites as they are for his body, the
        flash's pixels drawn in each line's own colours (p, q or p|q); a line the pose leaves empty
        in this box takes the flash's best colour."""
        h, w = img.shape
        nb = dict(b)
        A, B, look = b["A"].copy(), b["B"].copy(), b["look"].copy()
        cA = b["cA"].copy()
        A1, look1, cA1 = b["A1"].copy(), b["look1"].copy(), b["cA1"].copy()
        for k in range(16):
            yy = y + k
            if not 0 <= yy < h:
                continue
            cols = [i for i in range(16) if 0 <= b["x"] + i < w and flash_px[yy, b["x"] + i]]
            if not cols:
                continue
            pens = np.array([img[yy, b["x"] + i] for i in cols])
            p, q = int(cA[k]), int(b["cB"][k])
            if p == 0:                          # an empty line of the pose's box: one colour for the flash
                last = 16 if self.wide else 8
                p = int(self.dpen[pens][:, 1:last].sum(0).argmin()) + 1
                cA[k] = p
            opts = [p] if q == 0 else [p, q, p | q]
            for i, pen in zip(cols, pens):
                kk = min(opts, key=lambda c: self.dpen[pen, c])
                look[k, i] = kk
                A[k, i] = kk in (p, p | q) if q else 1
                B[k, i] = bool(q) and kk in (q, p | q)
            if cA1[k] == 0:                     # its one-layer version: the line's one colour
                cA1[k] = p
            for i in cols:
                A1[k, i] = 1
                look1[k, i] = cA1[k]
        nb.update({"A": A, "B": B, "cA": cA, "look": look, "A1": A1, "cA1": cA1, "look1": look1, "kind": 1})
        return nb

    def placements(self, cols: np.ndarray) -> list[list[int]]:
        """Ways to cover a band's pixel columns with 16-px boxes: from the leftmost pixel, from the
        rightmost one, and on each of the 16 grids."""
        out = []
        xs = cols.tolist()
        lft, i = [], 0
        while i < len(xs):
            lft.append(xs[i])
            while i < len(xs) and xs[i] < lft[-1] + 16:
                i += 1
        out.append(lft)
        rgt, i = [], len(xs) - 1
        while i >= 0:
            rgt.append(xs[i] - 15)
            while i >= 0 and xs[i] > rgt[-1]:
                i -= 1
        out.append(sorted(rgt))
        for o in range(16):
            out.append(sorted({x - ((x - o) % 16) for x in xs}))
        return out

    def budget(self, boxes: list[dict], cap: int | None = None) -> float:
        """Keeps the pairs that gain most within cap sprites (default self.cap); returns the band's
        error."""
        keep = (self.cap if cap is None else cap) - len(boxes)
        drop = sorted((b for b in boxes if b["has_b"]), key=lambda b: -b["gain"])[max(0, keep):]
        for b in drop:
            b.update({"A": b["A1"], "cA": b["cA1"], "B": np.zeros_like(b["B"]),
                      "cB": np.zeros_like(b["cB"]), "look": b["look1"], "has_b": False, "gain": 0.0})
        self.pairs_dropped += len(drop)
        return sum(b["e_one"] - b["gain"] for b in boxes)

    def layout(self, img: np.ndarray, ay: int) -> list[tuple[int, list[dict]]]:
        """Bands ending on the anchor line ay (the last band covers lines ay-16..ay-1), upwards;
        pixels below the anchor get bands too. Each band takes, of the box placements tried
        (placements), the one with the least error once the line budget has taken its pairs, with
        no more sprites than the placement from the leftmost pixel needs (the sprite table's 32
        entries are shared with the shots and the enemies); at equal error the fewest boxes, then
        the first tried (the leftmost pixel's)."""
        m = img > 0
        rows = np.nonzero(m.any(1))[0]
        top, bottom = int(rows[0]), int(rows[-1])
        first = ay - 16 * (-(-(ay - top) // 16))
        out = []
        for y in range(first, bottom + 1, 16):
            cols = np.nonzero(m[max(0, y):max(0, y + 16)].any(0))[0]
            if not len(cols):
                continue
            best = None
            seen = set()
            cap = None
            for xs in self.placements(cols):
                if tuple(xs) in seen:
                    continue
                seen.add(tuple(xs))
                if len(xs) > (self.box_cap or self.cap):
                    continue
                dropped = self.pairs_dropped
                boxes = [b for b in (self.box(img, x0, y) for x0 in xs) if b]
                if cap is None:         # the leftmost pixel's placement sets the band's sprites
                    self.budget(boxes)
                    cap = len(boxes) + sum(1 for b in boxes if b["has_b"])
                    boxes = [b for b in (self.box(img, x0, y) for x0 in xs) if b]
                if len(boxes) > cap:
                    self.pairs_dropped = dropped
                    continue
                e = self.budget(boxes, cap)
                self.pairs_dropped = dropped
                cand = (round(e, 6), len(boxes), boxes)
                if best is None or cand[:2] < best[:2]:
                    best = cand
            if best is None:            # more boxes than CAP whatever the placement: the leftmost
                best = (0, 0, [b for b in (self.box(img, x0, y) for x0 in self.placements(cols)[0]) if b])
            self.budget(best[2])        # (counts its dropped pairs; the boxes are already budgeted)
            out.append((y, best[2]))
        return out


def pattern_bytes(bits: np.ndarray) -> bytes:
    """A 16x16 sprite pattern: the left half's 16 lines, then the right half's."""
    out = bytearray()
    for half in (0, 8):
        for r in bits:
            v = 0
            for x in range(8):
                v = (v << 1) | int(r[half + x])
            out.append(v)
    return bytes(out)


def main(argv: list[str]) -> int:
    argv = list(argv)
    maps27 = "--m27" in argv            # maps 2-7's set (tools/m27.py) and its delta from stage 1's
    if maps27:
        argv.remove("--m27")
    base_dir = delta_at = None
    for opt in ("--base", "--delta-at"):
        if opt in argv[:-1]:
            i = argv.index(opt)
            if opt == "--base":
                base_dir = Path(argv[i + 1])
            else:
                delta_at = int(argv[i + 1])
            argv = argv[:i] + argv[i + 2:]
    if len(argv) != 7 or ((base_dir is not None or delta_at is not None) and not maps27):
        print(__doc__.strip().splitlines()[-2], file=sys.stderr)
        return 2
    if maps27:
        m27.guard_out(argv[6])
    cells = sprite_cells(Path(argv[1]))
    frs = frames(Path(argv[2]).read_bytes())
    arc = palette(Path(argv[3]).read_bytes(), Path(argv[4]).read_bytes())
    raw = Path(argv[5]).read_bytes()
    msx = np.array([((raw[2 * i] >> 4) & 7, raw[2 * i + 1] & 7, raw[2 * i] & 7) for i in range(16)])
    out = Path(argv[6])
    out.mkdir(parents=True, exist_ok=True)
    pen_lab = lab(arc[256:512].astype(np.float64))
    ent_lab = lab(msx * 255.0 / 7)
    dpen = (((pen_lab[:, None, :] - ent_lab[None]) ** 2) * LAB_W).sum(-1)
    dshot = dpen                        # the shots' and bullets' lines: the same distances in stage 1
    dshot_new, moved = None, set()
    if not maps27:                      # stage 1 since map 1's palette R3 (cf3a): his compositions and the
        old = np.array([[int(v) for v in c] for c in FROZEN1.split()])   # table's first choices against
        if any((old[e] != msx[e]).any() for e in ROBO_ENTRIES):         # the palette they were approved
            raise SystemExit(f"{argv[5]}: an entry of RoboCop's look ({sorted(ROBO_ENTRIES)}) "   # in
                             "is not FROZEN1's colour")
        moved = {e for e in range(16) if (old[e] != msx[e]).any()}
        dshot_new = dpen                # (a line whose entry R3 changed is matched again against it)
        dpen = (((pen_lab[:, None, :] - lab(old * 255.0 / 7)[None]) ** 2) * LAB_W).sum(-1)
        dshot = dpen
    if maps27:
        m27.check_core(raw, argv[5])
        for pen, e in m27.MATCH_AS_PAL[4].items():      # the fire's pens matched as those entries (plain
            dpen[64 + pen] = (((ent_lab[e][None] - ent_lab) ** 2) * LAB_W).sum(-1)     # colours, as here)
        dshot = dpen.copy()
        for pen, e in m27.SHOTS_AS.items():
            dshot[64 + pen] = (((ent_lab[e][None] - ent_lab) ** 2) * LAB_W).sum(-1)
        for e in range(16):             # only the entries maps 2-7 share
            if e not in m27.ALLOWED:
                dpen[:, e] = 1e9
                dshot[:, e] = 1e9
    conv = Converter(dpen)

    comps: list[dict] = []
    w3map = np.full(256, -1, np.int32)     # (F7r) an id's rifle composition in the rifle's head (-1: none)
    def add(key, parts, wide=False, like=None):
        img, ax, ay = compose(parts, cells)
        conv.wide = wide
        lay = conv.layout(img, ay) if like is None else conv.layout_like(img, ax, ay, comps[like])
        comps.append({"key": key, "img": img, "ax": ax, "ay": ay, "lay": lay, "like": like})
        conv.wide = False
        return len(comps) - 1
    look = {}
    flash = {}
    for legs in LEGS:
        for t in TORSOS:
            for left in (False, True):
                if left and t in (0x00, 0x01, 0x04) or not left and t in (0x02, 0x03):
                    continue    # the gun's torsos: $00, $01, $04 face right, $02, $03 left
                grey = GUN_GREY.get(t) if not left else None
                # (F7r2) while he aims up (the gun's torso $04, aim 0) the legs $12 on the ground, never
                # mirrored, the walk not advanced (player_walk_anim $18FF4: aim 0 before the crouch and
                # the walk); the torso lowered as the walk frame he stopped on lowers it (player_bob
                # $19060), so the lookup's row (r_legs, that frame) gives the lift; in the air $14
                lg = 0x12 if t == 0x04 and legs != 0x14 else legs
                look[(legs, t, left)] = add(("pose", legs, t, left),
                                            [(frs[lg], 0, left), (frs[t], lift(legs), left, grey)])
                if t in GUN_TORSOS:     # firing: the flash over the torso, never mirrored
                    flash[(legs, t, left)] = add(("flash", legs, t, left),
                                                 [(frs[lg], 0, left), (frs[t], lift(legs), left, grey),
                                                  (frs[t + 5], lift(legs), False)], wide=True,
                                                 like=look[(legs, t, left)])
    body = {}
    for b in BODIES:
        for left in (False, True):
            if maps27 and b in BODY_M27:
                legs, t = BODY_M27[b]
                body[(b, left)] = add(("body", b, left), [(frs[legs], 0, left), (frs[t], lift(legs), left)])
                continue
            body[(b, left)] = add(("body", b, left), [(frs[b], 0, left)])

    # the pool and the records
    pool: dict[bytes, int] = {}
    entries: list[bytes] = []
    records = []
    per_line = []
    nspr = []
    err = []
    def pool_of(blob: bytes) -> int:
        if blob not in pool:
            pool[blob] = len(entries)
            entries.append(blob)
        return pool[blob]
    def one(c):
        sprites, tail = [], []
        a1_looks, a1_pos = [], []
        ax, ay = c["ax"], c["ay"]
        for y, boxes in c["lay"]:
            n_line = 0
            ranks = {id(b): r for r, b in enumerate(sorted((b for b in boxes if b["has_b"]), key=lambda b: b["gain"]))}
            for b in boxes:
                info = 0
                if b["has_b"]:                  # its one-layer version, for a band cut back
                    info = 0x80 | len(tail)
                    tail.append((pool_of(pattern_bytes(b["A1"]) + bytes(int(v) for v in b["cA1"])), y - ay, ranks[id(b)]))
                    a1_looks.append(b["look1"])
                    a1_pos.append((b["x"], y))
                for layer, col, cc in (("A", "cA", 0), ("B", "cB", 0x40)):
                    if layer == "B" and not b["has_b"]:
                        continue
                    e = pool_of(pattern_bytes(b[layer]) + bytes(int(v) | cc for v in b[col]))
                    sprites.append((y - ay, b["x"] - ax, e, info if layer == "A" else 0x40))
                    n_line += 1
            per_line.append(n_line)
        records.append((sprites, tail))
        c["a1"] = np.array(a1_looks, np.uint8).reshape(-1, 16, 16)
        c["a1pos"] = np.array(a1_pos, np.int32).reshape(-1, 2)
        c["a1band"] = np.array([t[1] for t in tail], np.int32)
        c["a1rank"] = np.array([t[2] for t in tail], np.int32)
        c["dys"] = sorted({dy for dy, _, _, _ in sprites})
        nspr.append(len(sprites))
        # the picture as the MSX shows it, for the preview and the error
        msx_look = np.zeros_like(c["img"])
        for y, boxes in c["lay"]:
            for b in boxes:
                for k in range(16):
                    for i in range(16):
                        yy, xx = y + k, b["x"] + i
                        if 0 <= yy < msx_look.shape[0] and 0 <= xx < msx_look.shape[1] and b["look"][k, i]:
                            msx_look[yy, xx] = b["look"][k, i]
        c["msx"] = msx_look
        m = c["img"] > 0
        err.append(float(np.sqrt(dpen[c["img"][m], msx_look[m]]).mean()) if m.any() else 0.0)
        return sprites, tail
    for c in comps:
        one(c)

    # layout of the data
    assert max(nspr) <= 20, "a composition over msx/game.asm's MAXSPR sprites"
    nids = len(comps)
    assert nids < 255
    look_at = 3 * nids
    body_at = look_at + 11 * 16 * 4
    shots_at = body_at + 0x49 * 2
    head = bytearray(shots_at + 48 * (len(SHOTS) + len(EBULLETS) + len(GRENADE)))
    head[look_at:shots_at] = b"\xff" * (shots_at - look_at)
    for (legs, t, left), i in look.items():
        head[look_at + ((legs - 0x0A) * 16 + TORSOS.index(t)) * 4 + left] = i
    for (legs, t, left), i in flash.items():
        head[look_at + ((legs - 0x0A) * 16 + TORSOS.index(t)) * 4 + 2 + left] = i
    for (b, left), i in body.items():
        head[body_at + b * 2 + left] = i
    # the shots: one layer, one colour a line from the whole palette
    shot_looks = []
    for k, (code, mirror, flipy) in enumerate([(c, m, False) for c, m in SHOTS] + EBULLETS + GRENADE):
        cell = cells[code][:, ::-1] if mirror else cells[code]
        if flipy:
            cell = cell[::-1]
        grenade = k >= len(SHOTS) + len(EBULLETS)
        if k < len(SHOTS) and code == 0x15E:    # his shot across: SHOT_ACROSS (by hand, the user's choice)
            bits = np.zeros((16, 16), np.uint8)
            cols = bytearray(16)
            shot_look = np.zeros((16, 16), np.uint8)
            for y, (part, row) in SHOT_ACROSS.items():
                e, rgb = SHOT_ACROSS_ENTRIES[maps27][part]
                if tuple(int(v) for v in msx[e]) != rgb:
                    raise SystemExit(f"{argv[5]}: entry {e} is not {rgb}, the shot across's {part}")
                px = np.array([ch == "X" for ch in row])
                if mirror:
                    px = px[::-1]
                bits[y] = px
                cols[y] = e
                shot_look[y, px] = e
            head[shots_at + 48 * k:shots_at + 48 * k + 48] = pattern_bytes(bits) + bytes(cols)
            shot_looks.append(shot_look)
            continue
        vp = np.where(cell > 0, (GRENADE_PAL if grenade else 4) * 16 + cell, 0)
        last = 15 if grenade else 16    # (the grenade, olive, never on entry 15: the hit flash's, shown green)
        bits = (cell > 0).astype(np.uint8)
        cols = bytearray(16)
        shot_look = np.zeros((16, 16), np.uint8)
        for y in range(16):
            m = vp[y] > 0
            if grenade:                 # its body solid on its lines, its pin on the others (one colour a
                body = np.isin(cell[y], GRENADE_BODY)   # line: the line's best colour over all of
                ring = np.isin(cell[y], GRENADE_RING)   # them made it stripes, the user: "mal dá
                m = body if body.any() else ring        # para identificar")
                bits[y] = m
                if m.any():
                    cols[y] = GRENADE_BODY_C if body.any() else GRENADE_RING_C
                    shot_look[y, m] = cols[y]
                continue
            if m.any():
                cols[y] = int(dshot[vp[y][m]][:, 1:last].sum(0).argmin()) + 1
                if cols[y] in moved:    # (stage 1: its entry's colour changed with R3)
                    cols[y] = int(dshot_new[vp[y][m]][:, 1:last].sum(0).argmin()) + 1
                shot_look[y, m] = cols[y]
        head[shots_at + 48 * k:shots_at + 48 * k + 48] = pattern_bytes(bits) + bytes(cols)
        shot_looks.append(shot_look)
    data = bytearray(head)
    rec_pos = []
    pool_bank0 = None
    # records after the head, none crossing a bank
    recs_bin = []
    for sprites, tail in records:
        recs_bin.append(bytes(2 + 6 * len(sprites) + 5 * len(tail)))
    # the pool's first bank comes after the records
    pos = len(data)
    for r in recs_bin:
        if pos // BANK != (pos + len(r) - 1) // BANK:
            pos = (pos // BANK + 1) * BANK
        rec_pos.append(pos)
        pos += len(r)
    pool_bank0 = -(-pos // BANK)
    data = bytearray(pool_bank0 * BANK)
    data[:len(head)] = head
    for i, ((sprites, tail), p) in enumerate(zip(records, rec_pos)):
        r = bytearray([len(sprites), len(tail)])
        for dy, dx, e, info in sprites:
            bank, off = pool_bank0 + e // POOL_PER_BANK, (e % POOL_PER_BANK) * 48
            r += struct.pack("<bbBHB", dy, dx, bank, off, info)
        for e, band, rank in tail:
            bank, off = pool_bank0 + e // POOL_PER_BANK, (e % POOL_PER_BANK) * 48
            r += struct.pack("<BHbB", bank, off, band, rank)
        data[p:p + len(r)] = r
        data[3 * i:3 * i + 3] = struct.pack("<BH", p // BANK, p % BANK)
    for e, blob in enumerate(entries):
        if e % POOL_PER_BANK == 0:
            data += bytes(BANK)
        at = (pool_bank0 + e // POOL_PER_BANK) * BANK + (e % POOL_PER_BANK) * 48
        data[at:at + 48] = blob
    banks = -(-len(data) // BANK)
    data = bytes(data.ljust(banks * BANK, b"\0"))
    inc_text = "\n".join([
        "; generated by tools/msxsprites.py: RoboCop's compositions (see its FORMAT)",
        f"SPR_BANKS:  equ {banks}",
        f"SPR_COMPS:  equ {nids}",
        f"SPR_LOOK:   equ {look_at}",
        f"SPR_BODY:   equ {body_at}",
        f"SPR_SHOTS:  equ {shots_at}",
        f"SPR_POOL:   equ {len(entries)}",
    ]) + "\n"
    if maps27:
        # The delta beside stage 1's blob: the equates the engine assembles are stage 1's (no second
        # .inc: tools/mkrom.py pastes a blob's .inc into rom.inc), the lookups and the shots' patterns
        # too (sprblob checks them), and stage 1's blob with the delta gives this very set back.
        base_dir = base_dir if base_dir is not None else out.parent
        base = (base_dir / "robocop_spr.bin").read_bytes()
        if (base_dir / "robocop_spr.inc").read_text() != inc_text:
            raise SystemExit("maps 2-7's set: its equates (SPR_*) are not stage 1's: the engine assembles one set of them")
        rel = delta_at if delta_at is not None else len(base) // BANK
        head_len = shots_at + 48 * sprblob.SPR_NSHOTS
        assert head_len == len(head)
        try:
            delta = sprblob.delta_make(base, data, nids, head_len, rel)
        except ValueError as err:       # (the lookups or a shot's pattern not stage 1's, the delta's place)
            raise SystemExit(f"maps 2-7's delta: {err}")
        if sprblob.delta_apply(base, delta, nids, head_len, rel) != data:
            raise SystemExit("maps 2-7's delta: stage 1's blob and the delta do not give the set back")
        (out / "robocop_spr.bin").write_bytes(data)
        _recs, own = sprblob.delta_records(base, delta, nids, rel)
        base_pool = set(sprblob.first_use(sprblob.records(base, 0, nids)))
        new_pool = sum(1 for e in entries if e not in base_pool)
        (out / "robocop_delta.bin").write_bytes(delta)
        (out / "robocop_delta.inc").write_text("\n".join([
            "; generated by tools/msxsprites.py --m27: RoboCop's maps 2-7 set as a delta beside stage 1's blob",
            "; (tools/sprblob.py, ROBOCOP'S MAPS 2-7 DELTA)",
            f"SPD_BANKS:  equ {len(delta) // BANK}",
            f"SPD_REL:    equ {rel}            ; its first bank less stage 1's first (SPR_BANK)",
            f"SPD_RECS:   equ {len(own)}            ; the compositions whose record is in it",
            f"SPD_POOL:   equ {new_pool}            ; its own sprites",
        ]) + "\n")
        used = max(i for i, v in enumerate(delta) if v) + 1
        print(f"maps 2-7's delta beside stage 1's blob: {len(own)} of {nids} records, {new_pool} new sprites, "
              f"{used} bytes in {len(delta) // BANK} banks at {rel} banks from SPR's first")
        # (F7h1) state 3's frames, held by map 4's claws (player_frames_st3 $1911A, REA): legs $1C ($1D while
        # $FFB244 is 4, crouched) and torso $19 + the windows won, never mirrored (D6 $8000: bit 13 clear), both
        # lowered by $FFB252 (player_bob $19060: -11 crouched, else -1 on walk phases with bit 1; the legs take the
        # lift the tick before left, the same while he is held). A head a variant (ST3_VARIANTS), each a copy of the
        # delta's whose ids 252-254 are the torsos $19-$1B: their index entries lie over the head's copy of the
        # lookups, which the engine reads from stage 1's head only (msx/robosprites.asm robo_frames_comp), so ids
        # 0-251 are the delta's in every head (msx/st3.asm maps one as spr_hb while he is held).
        assert nids == ST3_ID0 and 3 * (ST3_ID0 + 3) <= look_at + 9
        where = sprblob.pool_where(base, delta, nids, rel)
        s3 = bytearray()
        for v, (legs, lft) in enumerate(ST3_VARIANTS):
            hb = bytearray(BANK)
            hb[:head_len] = delta[:head_len]
            bank = rel + len(delta) // BANK + v
            pos = head_len
            recs3 = []
            for k, t in enumerate(ST3_TORSOS):
                ci = add(("st3", legs, lft, t), [(frs[legs], lft, False), (frs[t], lft, False)])
                sp, tl = one(comps[ci])
                recs3.append(([(dy, dx, entries[e], link) for dy, dx, e, link in sp],
                              [(entries[e], band, rank) for e, band, rank in tl]))
            new = [e for e in sprblob.first_use(recs3) if e not in where]
            rsize = sum(2 + 6 * len(sp) + 5 * len(tl) for sp, tl in recs3)
            ppos = -(-(pos + rsize) // 16) * 16
            if ppos + 48 * len(new) > BANK:
                raise SystemExit(f"state 3's head {v}: {len(new)} new sprites do not fit its bank")
            for e in new:
                where[e] = (bank, ppos)
                hb[ppos:ppos + 48] = e
                ppos += 48
            for k, (sp, tl) in enumerate(recs3):
                r = bytearray([len(sp), len(tl)])
                for dy, dx, e, link in sp:
                    r += struct.pack("<bbBHB", dy, dx, *where[e], link)
                for e, band, rank in tl:
                    r += struct.pack("<BHbB", *where[e], band, rank)
                hb[pos:pos + len(r)] = r
                struct.pack_into("<BH", hb, 3 * (ST3_ID0 + k), bank, pos)
                pos += len(r)
            s3 += hb
            print(f"state 3's head {v} (legs ${legs:02X}, lift {lft}): {len(new)} new sprites, "
                  f"sprites {[len(sp) for sp, _ in recs3]}, {ppos} bytes")
        s3_at = len(delta) // BANK
        delta = delta + bytes(s3)
        if sprblob.delta_rebase(delta, nids, rel, rel, s3_at) != delta:
            raise SystemExit("state 3's heads: the rebase in place changes them")
        (out / "robocop_delta.bin").write_bytes(delta)
        inc = (out / "robocop_delta.inc").read_text().replace(f"SPD_BANKS:  equ {s3_at}\n",
                                                                 f"SPD_BANKS:  equ {len(delta) // BANK}\n")
        inc += f"SPD_S3:     equ {s3_at}            ; (F7h1) state 3's three heads: the delta's banks from it\n"
        # (F7r) weapon 3, the rifle (REA: player_torso $18EEC, player_flash $18F98, player_walk_anim $18FF4; MAME:
        # build/archive/m2/f7/f7r.md): the torso $24 + $18FE4[aim] where the gun's is $00 + $18FE4[aim]; its flash
        # $18FEC[aim] + $29 + 1 ($FFB24A is 2 on the one tick the flash shows: $2A, $2C, $2E), mirrored for the
        # aims 4-7 (its records allow it); while he aims up (aim 0) the legs $12, never mirrored, the torso lowered
        # as the legs' phase or the crouch lowers it (player_bob $19060). A head of its own (SPD_W3): a copy of the
        # delta's whose gun ids (the lookup's slots of $00-$04, with and without the flash) give the rifle's
        # records, in the banks after it; msx/robosprites.asm maps it as spr_hb while weapon 3 is held.
        w3_at = len(delta) // BANK
        w3_banks = [bytearray(BANK)]
        w3_banks[0][:head_len] = delta[:head_len]
        cur = [0, head_len]
        def w3_alloc(size: int, align: int = 1) -> tuple[int, int]:
            b, p = cur[0], -(-cur[1] // align) * align
            if p + size > BANK:
                w3_banks.append(bytearray(BANK))
                b, p = len(w3_banks) - 1, 0
            cur[0], cur[1] = b, p + size
            return rel + w3_at + b, p
        w3c: dict = {}
        w3cut: dict = {}
        w3ids: dict = {}
        for kind, table in (("pose", look), ("flash", flash)):
            for (legs, t, left), i in table.items():
                if t not in GUN_TORSOS:
                    continue
                lg = 0x12 if t == 0x04 and legs != 0x14 else legs
                key = (kind, lg, t, lift(legs), left)
                if key not in w3c:
                    parts = [(frs[lg], 0, left), (frs[t + 0x24], lift(legs), left)]
                    if kind == "flash":
                        fl, fm = W3_FLASH[t]
                        parts.append((frs[fl], lift(legs), fm))
                        conv.total_cap, conv.cut_total, conv.drop_total = 20, 0, 0
                        w3c[key] = add(("w3flash", lg, t, left), parts, wide=True,
                                       like=w3c[("pose", lg, t, lift(legs), left)])
                        conv.total_cap = None
                        w3cut[w3c[key]] = (conv.cut_total, conv.drop_total)
                    else:
                        w3c[key] = add(("w3pose", lg, t, left), parts)
                w3ids[i] = w3c[key]
        recw = {}
        conv.total_cap = None
        for ci in sorted(set(w3c.values())):
            sp, tl = one(comps[ci])
            if len(sp) > 20:
                raise SystemExit(f"the rifle's composition {comps[ci]['key']}: {len(sp)} sprites, over MAXSPR")
            recw[ci] = ([(dy, dx, entries[e], link) for dy, dx, e, link in sp],
                        [(entries[e], band, rank) for e, band, rank in tl])
        neww = [e for e in sprblob.first_use(list(recw.values())) if e not in where]
        for e in neww:
            bank, pos = w3_alloc(48, 16)
            where[e] = (bank, pos)
            w3_banks[bank - rel - w3_at][pos:pos + 48] = e
        rec_at = {}
        for ci, (sp, tl) in recw.items():
            r = bytearray([len(sp), len(tl)])
            for dy, dx, e, link in sp:
                r += struct.pack("<bbBHB", dy, dx, *where[e], link)
            for e, band, rank in tl:
                r += struct.pack("<BHbB", *where[e], band, rank)
            bank, pos = w3_alloc(len(r))
            w3_banks[bank - rel - w3_at][pos:pos + len(r)] = r
            rec_at[ci] = (bank, pos)
        for i, ci in w3ids.items():
            struct.pack_into("<BH", w3_banks[0], 3 * i, *rec_at[ci])
            w3map[i] = ci
        delta = delta + b"".join(bytes(b) for b in w3_banks)
        if sprblob.delta_rebase(delta, nids, rel, rel, s3_at, w3_at) != delta:
            raise SystemExit("the rifle's head: the rebase in place changes it")
        for ci, (cu, dr) in sorted(w3cut.items()):
            if cu or dr:
                print(f"  the rifle's flash {comps[ci]['key']}: {len(recw[ci][0])} sprites, {cu} pairs cut to one "
                      f"layer, {dr} boxes left out (MAXSPR)")
        print(f"the rifle's head (F7r): {len(w3ids)} ids, {len(recw)} compositions, {len(neww)} new sprites, "
              f"sprites {min(len(r[0]) for r in recw.values())}-{max(len(r[0]) for r in recw.values())}, "
              f"{len(w3_banks)} banks")
        (out / "robocop_delta.bin").write_bytes(delta)
        (out / "robocop_delta.inc").write_text(
            inc.replace(f"SPD_BANKS:  equ {s3_at + 3}\n", f"SPD_BANKS:  equ {len(delta) // BANK}\n")
            + f"SPD_W3:     equ {w3_at}            ; (F7r) the rifle's head: the delta's bank (its records after it)\n")
    else:
        (out / "robocop_spr.bin").write_bytes(data)
        (out / "robocop_spr.inc").write_text(inc_text)

    np.savez_compressed(out / "robocop_spr.npz", w3map=w3map, **{f"look{i}": c["msx"] for i, c in enumerate(comps)},
                        **{f"dys{i}": np.array(c["dys"]) for i, c in enumerate(comps)},
                        **{f"a1{i}": c["a1"] for i, c in enumerate(comps)},
                        **{f"a1pos{i}": c["a1pos"] for i, c in enumerate(comps)},
                        **{f"a1band{i}": c["a1band"] for i, c in enumerate(comps)},
                        **{f"a1rank{i}": c["a1rank"] for i, c in enumerate(comps)},
                        **{f"shot{k}": v for k, v in enumerate(shot_looks)},
                        anchors=np.array([(c["ax"], c["ay"]) for c in comps]))
    # preview: arcade | MSX, per composition
    rgb_arc = arc[256:512]
    rgb_msx = (msx * 255 // 7).astype(np.uint8)
    cw, ch, per_row = 2 * 80 + 8, 104, 8
    rows = -(-nids // per_row)
    sheet = np.full((rows * ch, per_row * cw, 3), 48, np.uint8)
    for i, c in enumerate(comps):
        img, ml = c["img"], c["msx"]
        h, w = img.shape
        oy, ox = (i // per_row) * ch + 100 - c["ay"], (i % per_row) * cw + 40 - c["ax"]
        for src, pal, dx in ((img, rgb_arc, 0), (ml, rgb_msx, 84)):
            for y in range(h):
                for x in range(w):
                    if src[y, x] and 0 <= oy + y < sheet.shape[0] and 0 <= ox + dx + x < sheet.shape[1]:
                        sheet[oy + y, ox + dx + x] = pal[src[y, x]]
    Image.fromarray(sheet).save(out / "robocop_spr.png")
    w3 = [c for c in comps if c["key"][0] in ("w3pose", "w3flash")]
    if w3:                                      # (F7r) the rifle's: arcade | MSX, twice the size, a row a legs frame
        cw, ch, per_row = 2 * 2 * 170 + 24, 2 * 150 + 20, 4
        rows = -(-len(w3) // per_row)
        sheet = np.full((rows * ch, per_row * cw, 3), 48, np.uint8)
        errs = []
        for i, c in enumerate(w3):
            img, ml = c["img"], c["msx"]
            m = img > 0
            errs.append((float(np.sqrt(dpen[img[m], ml[m]]).mean()), c["key"]))
            oy, ox = (i // per_row) * ch + 2 * 128, (i % per_row) * cw + 2 * 60
            for src, pal, dx in ((img, rgb_arc, 0), (ml, rgb_msx, 2 * 170)):
                for y, x in zip(*np.nonzero(src)):
                    yy, xx = oy + 2 * (y - c["ay"]), ox + dx + 2 * (x - c["ax"])
                    if 0 <= yy and yy + 2 <= sheet.shape[0] and 0 <= xx and xx + 2 <= sheet.shape[1]:
                        sheet[yy:yy + 2, xx:xx + 2] = pal[src[y, x]]
        im = Image.fromarray(sheet)
        dr = ImageDraw.Draw(im)
        for i, c in enumerate(w3):
            k = c["key"]
            dr.text(((i % per_row) * cw + 6, (i // per_row) * ch + 4),
                    f"{k[0]} legs ${k[1]:02X} torso ${k[2] + 0x24:02X}{' left' if k[3] else ''} | MSX", fill=(255, 255, 255))
        im.save(out / "robocop_w3.png")
        for kind in ("w3pose", "w3flash"):
            ek = sorted((e for e in errs if e[1][0] == kind), reverse=True)
            print(f"the rifle's {kind[2:]}s: {len(ek)}, mean CIELAB error {sum(e for e, _ in ek) / len(ek):.2f}, "
                  f"worst " + ", ".join(f"{e:.0f} {k[1:]}" for e, k in ek[:2]))
        pose_of = {c["key"][1:]: c for c in w3 if c["key"][0] == "w3pose"}
        shown = []                              # the flash's own pixels (where it changes the arcade's pose)
        for c in w3:                            # that the MSX shows, by the gun's torso slot
            if c["key"][0] != "w3flash":
                continue
            q = comps[c["like"]]          # (F7r2: its own pose, the lift included)
            h, w = c["img"].shape
            pq = np.zeros_like(c["img"])
            oy, ox = c["ay"] - q["ay"], c["ax"] - q["ax"]
            ph, pw = q["img"].shape
            ys, xs = np.mgrid[0:ph, 0:pw]
            ok = (0 <= ys + oy) & (ys + oy < h) & (0 <= xs + ox) & (xs + ox < w)
            pq[ys[ok] + oy, xs[ok] + ox] = q["img"][ok]
            fl = (c["img"] > 0) & (c["img"] != pq)
            shown.append((c["key"][2], int(fl.sum()), int((fl & (c["msx"] > 0)).sum())))
        for t in sorted({k for k, _, _ in shown}):
            r = [b / a for k, a, b in shown if k == t and a]
            print(f"  the rifle's flash with the gun's torso ${t:02X}: its pixels shown {100 * min(r):.0f}-"
                  f"{100 * max(r):.0f} % (mean {100 * sum(r) / len(r):.0f} %)")
    def panels(items, name, ncol=4):
        """(F7r2) a preview twice the size: each item (label, [(pens, palette), ...], ax, ay) a cell of
        panels side by side, his anchor at the same place in each panel."""
        pw, ph = 2 * 170, 2 * 150
        cw, chh = max(len(q) for _, q, _, _ in items) * pw + 12, ph + 20
        sheet = np.full((-(-len(items) // ncol) * chh, ncol * cw, 3), 48, np.uint8)
        for i, (_, pans, ax, ay) in enumerate(items):
            oy, ox = (i // ncol) * chh + 2 * 128, (i % ncol) * cw + 2 * 60
            for j, (src, pal) in enumerate(pans):
                for y, x in zip(*np.nonzero(src)):
                    yy, xx = oy + 2 * (y - ay), ox + j * pw + 2 * (x - ax)
                    if 0 <= yy and yy + 2 <= sheet.shape[0] and 0 <= xx and xx + 2 <= sheet.shape[1]:
                        sheet[yy:yy + 2, xx:xx + 2] = pal[src[y, x]]
        im = Image.fromarray(sheet)
        dr = ImageDraw.Draw(im)
        for i, (label, _, _, _) in enumerate(items):
            dr.text(((i % ncol) * cw + 6, (i // ncol) * chh + 4), label, fill=(255, 255, 255))
        im.save(out / name)
    # (F7r2) aiming up with the gun (torso $04, weapons 0-2): the legs $12, arcade | MSX, by the walk frame he
    # stopped on (the lookup's row: the lift); in the air $14
    up = [c for c in comps if c["key"][0] in ("pose", "flash") and c["key"][2] == 0x04]
    panels([(f"{c['key'][0]}: lookup row ${c['key'][1]:02X} (lift {lift(c['key'][1])}) | MSX",
             [(c["img"], rgb_arc), (c["msx"], rgb_msx)], c["ax"], c["ay"]) for c in up], "robocop_up.png")
    if w3:                              # (F7r2) the rifle's flash: arcade | MSX now (cut) | MSX whole (its pens
        own, pairs = {}, {}             # in the colours the conversion gives them where it shows them)
        for k, c in enumerate(w3):
            if c["key"][0] != "w3flash":
                continue
            q = comps[c["like"]]          # (F7r2: its own pose, the lift included)
            h, w = c["img"].shape
            pq = np.zeros_like(c["img"])
            oy, ox = c["ay"] - q["ay"], c["ax"] - q["ax"]
            ys, xs = np.mgrid[0:q["img"].shape[0], 0:q["img"].shape[1]]
            ok = (0 <= ys + oy) & (ys + oy < h) & (0 <= xs + ox) & (xs + ox < w)
            pq[ys[ok] + oy, xs[ok] + ox] = q["img"][ok]
            own[k] = (c["img"] > 0) & (c["img"] != pq)
            for pen, col in zip(c["img"][own[k] & (c["msx"] > 0)], c["msx"][own[k] & (c["msx"] > 0)]):
                pairs[(int(pen), int(col))] = pairs.get((int(pen), int(col)), 0) + 1
        cmap = np.zeros(256, np.uint8)
        for pen in sorted({pn for pn, _ in pairs}):
            cmap[pen] = max((n, col) for (pn, col), n in pairs.items() if pn == pen)[1]
        items = []
        for k, m in own.items():
            c = w3[k]
            whole = c["msx"].copy()
            whole[m] = cmap[c["img"][m]]
            items.append((f"legs ${c['key'][1]:02X} torso ${c['key'][2] + 0x24:02X}"
                          f"{' left' if c['key'][3] else ''}: {100 * int((m & (c['msx'] > 0)).sum()) // int(m.sum())} % shown"
                          f" | MSX now | MSX whole", [(c["img"], rgb_arc), (c["msx"], rgb_msx), (whole, rgb_msx)],
                          c["ax"], c["ay"]))
        panels(items, "robocop_w3flash.png", ncol=3)
        print(f"the rifle's flash, whole: its pens to the MSX's colours {[(p, int(cmap[p])) for p in sorted({pn for pn, _ in pairs})]}")
    s3 = [c for c in comps if c["key"][0] == "st3"]
    if s3:                              # (F7h1) state 3's compositions: arcade | MSX, a row a variant, x3
        sh3 = np.full((-(-len(s3) // 3) * ch, 3 * cw, 3), 48, np.uint8)
        for i, c in enumerate(s3):
            img, ml = c["img"], c["msx"]
            oy, ox = (i // 3) * ch + 100 - c["ay"], (i % 3) * cw + 40 - c["ax"]
            for src, pal, dx in ((img, rgb_arc, 0), (ml, rgb_msx, 84)):
                for y in range(img.shape[0]):
                    for x in range(img.shape[1]):
                        if src[y, x] and 0 <= oy + y < sh3.shape[0] and 0 <= ox + dx + x < sh3.shape[1]:
                            sh3[oy + y, ox + dx + x] = pal[src[y, x]]
        Image.fromarray(sh3.repeat(3, 0).repeat(3, 1)).save(out / "robocop_st3.png")
    print(f"{nids} compositions ({len(look)} poses, {len(flash)} firing, {len(body)} whole-body), {len(entries)} distinct "
          f"sprites in the pool; sprites a composition: max {max(nspr)}, mean {np.mean(nspr):.1f}; "
          f"most on a line {max(per_line)}; data {len(data)} bytes = {banks} banks")
    print(f"mean CIELAB error of his pixels (weighted, sqrt): {np.mean(err):.2f}; worst composition "
          f"{max(err):.2f} ({comps[int(np.argmax(err))]['key']})")

    def on_canvas(img, ax, ay):         # a look on a 200 x 200 canvas, its anchor at (100, 100)
        cv = np.zeros((200, 200), np.int16)
        cv[100 - ay:100 - ay + img.shape[0], 100 - ax:100 - ax + img.shape[1]] = img
        return cv
    moved = []
    for key, fi in flash.items():       # a pose's pixels the flash changes: the arcade's, the MSX's
        pc, fc = comps[look[key]], comps[fi]
        arc_p, arc_f = on_canvas(pc["img"], pc["ax"], pc["ay"]), on_canvas(fc["img"], fc["ax"], fc["ay"])
        msx_p, msx_f = on_canvas(pc["msx"], pc["ax"], pc["ay"]), on_canvas(fc["msx"], fc["ax"], fc["ay"])
        moved.append((int(((msx_p > 0) & (msx_f != msx_p) & ~((arc_p > 0) & (arc_f != arc_p))).sum()), key))
    print(f"OR pairs given up to the line budget: {conv.pairs_dropped}")
    print(f"firing: his pixels that change on the MSX where the arcade's flash leaves them: "
          f"most {max(moved)[0]} ({max(moved)[1]}); flash boxes left out over the line budget: {conv.dropped}")
    assert max(moved)[0] == 0, "a firing composition changes his body"
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
