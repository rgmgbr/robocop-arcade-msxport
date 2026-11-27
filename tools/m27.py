#!/usr/bin/env python3
"""Maps 2-7's look: the port's own choices, in one place (docs/FULL_PORT_PLAN.md 8.6, option A with red).

Stage 1's conversions are frozen and keep their own tables where they are (tools/msxenemies.py MATCH_AS,
tools/msxgren.py PEN_TO, ...). Maps 2-7 share one conversion of RoboCop's flash and shots, the enemies,
the gunman up high, the explosions and the grenade, made against the entries every map 2-7 palette
holds; the converters read this module in their --m27 mode. Nothing here comes from the arcade's data.

- CORE: the entries every map 2-7 shows alike. 1-7 are RoboCop's (stage 1's own, OR-closed: his
  sprites are shared with stage 1); 9, 11, 12, 13 and 14 the sprite core (map 2's approved 654, 421,
  211 and 221, and the red 500: the user, 2026-11-12, "a explosão não pode deixar de ser vermelha");
  15 the hit flash's green as shown (stage 1 shows it through a .show.pal; here it is in the palette).
- FREE: 0, 8 and 10 are each map's own (its scenery's three colours). A shared picture never shows
  them; 10 may be the B colour of an OR pair whose pixels show only the A colour or the overlap
  (RED_PAIRS: 1|10 = 11 in the explosions).
- ALLOWED: the entries a shared picture may show: the core less 15.
- RED_PAIRS: the OR pairs through which the flash and the explosions show red as an overlap; no load
  table can move an overlap, so red sits at entry 11 in every map 2-7.
- The hand maps, in tools/msxenemies.py's format (a pen named here is matched as that entry's colour;
  every other pen takes its nearest allowed entry): MATCH_AS for the thugs' object palette 10,
  MATCH_AS_PAL for the others, SHOTS_AS on top of palette 4's for the shots' and bullets' lines.
- GREN_PEN_TO: the grenade's pens (tools/msxgren.py): no entry 0, so its masks are all 15.
- PALETTES: each map's 16 colours (3-bit R, G, B) with its STATUS; OPTIONS the candidates not chosen.
- LIGHT: the police car's roof light (tools/msxlevel.py): arcade colours of the light matched by hand.
- BIKE_REMAP: the motorcycle's VDP pictures are stage 1's, recoloured while loading (tools/msxbike.py).

usage: m27.py pal <map 2-7> <out .pal>   the map's palette as a file (V9938 format: R << 4 | B, G)
       m27.py opt <map> <a|b> <out .pal> [N=RGB ...]   a candidate as a file, for previews: a the chosen
                                         palette, b the other (OPTIONS), entries N overridden
       m27.py show                       the palettes with their status
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

CORE = {1: "000", 2: "321", 3: "555", 4: "012", 5: "111", 6: "222", 7: "333",   # RoboCop's, as stage 1's
        9: "654", 11: "500", 12: "421", 13: "211", 14: "221",                    # the sprite core
        15: "141"}                                                               # the hit flash's green
FREE = (0, 8, 10)
ALLOWED = (1, 2, 3, 4, 5, 6, 7, 9, 11, 12, 13, 14)
RED = 11
RED_PAIRS = ((2, 9), (1, 10))

# Palette 10 (the thugs $01 v1/v4, $2B, $02 and the guns): nothing by hand. Its pens take their nearest
# allowed entries: the skin 211 and 421, the olive fatigues 221 with golden 321 folds, the navy-grey
# 111, 012 and 222 (the user on the w2 sheets, 2026-11-12: "Opção A").
MATCH_AS: dict[int, int] = {}
MATCH_AS_PAL = {
    8: {             # the second gang (slate-grey clothes, rust-orange boots, a lighter skin)
        1: 13,       # 7b3801, the skin's darkest: 211 (L 19 against the arcade's 32), not 421 (L 53)
        4: 12,       # e6c37b, the skin's highlight: 421, the skin's own tone; matched freely it took
                     # the peach 654 (L 89), pale blobs on the shoulders
        10: 13,      # 7b2200, the boots' and straps' dark rust: 211 (L 19 against 28), not 421
    },
    12: {            # $01 v3's blue clothes and the thrower $1D (his pieces carry palette 12)
        1: 13,       # 7b2200, the skin's darkest: 211, as palette 8's
        4: 12,       # e6c37b, the skin's highlight: 421, as palette 8's
    },
    4: {             # the fire: the explosions, RoboCop's muzzle flash, the shots and the bullets
        2: 1,        # 220000, the fire's darkest rim: black (L 3), not 211
        3: 13,       # 470100, the dark red: 211 (L 19 against 12)
        4: 11,       # 7b0100, the middle red (19 % of the explosion's pixels): 500. On 211, as its
                     # lightness alone would have it, the explosion read maroon and brown
        5: 11,       # b00100, d01111 and dd3811, the reds: 500 (matched freely, a line mixing them
        6: 11,       # with the orange often took 421: the fire went orange-brown)
        7: 11,
        8: 12,       # e66800, the orange: 421
    },
}
# One type's own hand maps, in its object palettes only (F5's b3, tools/msxenemies.py): the hostage $04,
# whose dresses showed light patches the arcade's do not have and, arms up in palette 9, her face and hair
# as one tan blob (321 and 421).
TYPE_MATCH_AS = {
    0x04: {
        9: {         # the first hostage (teal dress, blonde): the dress's two light teals (006868, 009f9f)
            7: 6,    # as the grey 222 (the teal waits for the user: grey for now), no 333 patches; her
            8: 6,    # skin's light tan (c37b47) as the peach 654: her face lighter than her golden hair
            3: 9,    # (421), as the arcade's, where the lines hold both (arms up)
        },
        10: {        # the second (olive dress, dark hair, red shoes): the dress's light olive (8e8e5a) as
            8: 2,    # the golden 321, the thugs' folds (it took the greys 333 and 222 on 252 pixels)
        },
    },
}

# One type's entries that none of its pens is near, never taken by its lines (F5's b3b, tools/msxenemies.py):
# the chainsaw thug $09 (his pieces carry palette 11: a dark-brown jumpsuit with orange folds, an orange
# skin, a grey mask and a grey saw) has no olive; at 75 % his sprites have one colour a 16-px line, and a
# line mixing his grey saw with his brown arm took the dark olive 221 as their mean: an olive saw.
TYPE_NEVER = {0x09: (14,)}
# One type's own hand maps in its pieces' own palette, for a type whose pieces never take the object's
# (tools/msxenemies.py type_distances): {type: {palette: {pen: entry}}}.
TYPE_PEN_AS: dict[int, dict[int, dict[int, int]]] = {
    0x09: {          # the chainsaw thug (F5's b4d; the user on test93's and b3b's: "todo sem paleta perdida
        11: {        # na imagem"): his jumpsuit's highlight 683800 (hue 66) as the orange 421 (hue 65), its
            8: 12,   # own; matched freely it took the golden 321 (hue 81): with the free layouts' OR pairs
        },           # his suit read khaki, not the arcade's rust-orange with dark folds (12, 1, their 13)
    },
    0x28: {          # map 7's OMNI president (F12c2): his skin's light tan c38e5a and highlight ddb07b (palette 5, pens 4,
        5: {         # 5) as the peach ffdab6, the $03 taker's and $27's rule (tools/msxtaker.py OWN, tools/msxkid.py
            4: 9,    # SKIN27). Matched freely, every face line took the golden 916d24: a face darker and browner than
            5: 9,    # the arcade's (the no-grotesque-swaps rule: the lightness guard over the hue). His shadows (pens
        },           # 1-3) and his suit keep their distances; maps 2-7 allow one blue, the navy 002448 (entry 4)
    },
}

# Free sprite layouts (tools/freelay.py; tools/msxenemies.py applies and checks them): {type: {frame: ((dx, dy,
# pair), ...)}}, each a 16 x 16 box at (dx, dy) from the object's position (a record's own dx, dy), drawn as an
# OR pair when pair is 1; a pixel is drawn by the first box that covers it; at most 3 sprites on a line.
# A free layout's dys that the engine's 216 rule moves where the type stands (tools/freelay.py): a row whose
# sprite y would be 216 ends the sprite table, so the engine draws the whole enemy a line higher; the chainsaw
# thug stands on map 2's streets (y 479 and 735: page line 223), where a row at dy -6 has y 216; a frame with
# one would stand a line above the others. The band layout's dys (-48, -32, -16, 0) never were -6.
# (THUG2) the rifle sniper $0F at 100 % stands on map 3's floor at y 751 (page line 239: dy -22), on maps 5 and 6's
# streets at y 479 and 1247 (223: dy -6) and on map 4's girder at y 623 (111: none); the arrested man $29 at y 607
# (95: none). docs/ARCADE_ANALYSIS.md's records, msx/far12.asm ar_spawn
FREE_NOT_DY = {0x09: (-6,), 0x0F: (-6, -22)}
FREE_LAYOUT: dict[int, dict[int, tuple]] = {
    0x09: {        # the chainsaw thug at 75 % (F5's b4d): tools/freelay.py with TYPE_PEN_AS, the best of the 16 band
                   # phases, then 3 seeds of 30,000 steps (the error, Converter.box's: the band layout -> this one)
        1: ((11, -30, 0), (-5, -46, 0), (-10, -14, 1), (-5, -30, 1), (16, -46, 1), (-6, -13, 0)),
        # frame 1: error 677956 -> 352357, phase 15, annealed (seed 1)
        2: ((3, -47, 0), (22, -47, 1), (-5, -31, 1), (11, -31, 0), (-10, -15, 1), (6, -15, 0)),
        # frame 2: error 333062 -> 333062, phase 0
        3: ((-4, -40, 1), (13, -40, 0), (-5, -24, 1), (11, -24, 0), (-7, -8, 1)),
        # frame 3: error 584685 -> 302334, phase 9
        4: ((11, -24, 0), (13, -40, 0), (-5, -24, 1), (-4, -40, 1), (-7, -8, 1)),
        # frame 4: error 625080 -> 342729, phase 9, annealed (seed 1)
        5: ((0, -46, 0), (20, -46, 1), (-5, -30, 1), (11, -30, 0), (-10, -14, 1), (6, -14, 0)),
        # frame 5: error 676555 -> 350913, phase 15
        6: ((3, -47, 0), (22, -47, 1), (-5, -31, 1), (11, -31, 0), (-10, -15, 1), (6, -15, 0)),
        # frame 6: error 331662 -> 331662, phase 0
        7: ((-5, -23, 1), (-6, -7, 1), (12, -39, 0), (-11, -7, 0), (4, -23, 0), (-4, -39, 1)),
        # frame 7: error 606100 -> 307005, phase 8, annealed (seed 1)
        8: ((11, -28, 0), (-22, -10, 0), (-6, -12, 1), (12, -44, 1), (-5, -28, 1), (-4, -44, 0)),
        # frame 8: error 640565 -> 340773, phase 13, annealed (seed 3)
        9: ((-2, -63, 1), (-1, -47, 1), (-7, -15, 1), (-16, -46, 0), (-7, -31, 1), (-21, -9, 0)),
        # frame 9: error 195491 -> 187790, phase 0, annealed (seed 1)
        10: ((-10, -31, 1), (4, -33, 0), (-7, -15, 1), (-2, -47, 1), (-9, -12, 0), (-6, -63, 1)),
        # frame 10: error 195140 -> 183095, phase 0, annealed (seed 3)
        11: ((-8, -8, 1), (-1, -15, 0), (6, -24, 0), (-6, -24, 0), (21, -31, 0), (-5, -40, 1)),
        # frame 11: error 713066 -> 664292, phase 8, annealed (seed 1) (no dy -6)
        12: ((-6, -38, 1), (-5, -22, 0), (9, -31, 0), (-7, -5, 1), (-10, -7, 0), (23, -22, 0)),
        # frame 12: error 711005 -> 652859, phase 8, annealed (seed 3) (no dy -6)
        13: ((-13, -5, 0), (14, -5, 0), (11, -21, 0), (-3, -37, 1), (-5, -21, 1), (0, -5, 0)),
        # frame 13: error 564318 -> 416888, phase 6, annealed (seed 3) (no dy -6)
        14: ((-4, -23, 1), (8, -47, 0), (16, -7, 0), (10, -23, 0), (-5, -39, 1), (-13, -7, 0), (1, -7, 0)),
        # frame 14: error 564998 -> 412603, phase 8, annealed (seed 2) (no dy -6)
        15: ((-6, -23, 1), (-13, -7, 0), (-1, -7, 1), (1, -45, 0), (3, -29, 0), (-12, -39, 1)),
        # frame 15: error 210536 -> 188426, phase 8, annealed (seed 2)
        16: ((-25, -24, 0), (-13, -41, 1), (-7, -9, 1), (-10, -25, 1), (-19, -40, 0)),
        # frame 16: error 206836 -> 201040, phase 10, annealed (seed 1)
        17: ((-27, -9, 0), (-6, -11, 0), (-27, -27, 1), (-19, -11, 0), (-33, -25, 0)),
        # frame 17: error 545361 -> 406405, phase 13, annealed (seed 3)
        18: ((-35, -20, 1), (-19, -20, 0), (-47, -4, 0), (-31, -4, 0), (-15, -4, 0)),
        # frame 18: error 520237 -> 457154, phase 5
        19: ((3, -39, 0), (-10, -49, 1), (-11, -33, 1), (-14, -17, 1), (7, -65, 1), (3, -55, 0)),
        # frame 19: error 199974 -> 193237, phase 2, annealed (seed 3)
    },
}

# THUG1 (2026-11-24, the user's decisions on LOOK1): the chainsaw thug $09, the rifle sniper $0F (maps 3-6) and the man
# arrested at map 4's end $29 at 100 % with the Makefile's THUG100=1 (75 % stays the default until THUG2: FREE_LAYOUT,
# TYPE_PEN_AS and the band layouts), never losing a colour ("nao perder cor nunca"): RoboCop takes up to 5 sprites a line
# (4 when his gun does not flash) and 8 fit a line; their lines can meet his 5-sprite lines on the same ground, in his
# jumps and from ledges, so they take at most 3 sprites on every line (cap; a pair counts 2) and 12 a picture (nmax: the
# street slot's pattern slots, msx/game.asm). tools/freelay.py search_full finds the layouts (--full), full_layouts
# applies them. crop: the frames whose lines need 4 boxes of 16: their pixels in no box of the layout are left out (the
# search keeps them few, freelay.UNC_COST a pixel; the value: the twin searched with it, or None), shown in the previews; twins: the frames the arcade draws alike, one layout a
# pair; rows: the poses shown in a row (the search's coherence, and coherent_lines' walk from roots, within tol of a
# line's own error); play: the frames in the order the game plays them (the previews); layouts: as FREE_LAYOUT's.
# THUG2 (the user, 2026-11-24: "a cor deve ser o mais proximo do arcade possivel"): at 100 % no hand map; every arcade
# colour takes its nearest allowed entry (msxenemies' metric), TYPE_PEN_AS (75 %) not applied: {type: {palette: {pen: entry}}}
TYPE_PEN_AS_FULL: dict[int, dict[int, dict[int, int]]] = {}
# $09 at 100 %: a coloured pen's (chroma >= 20: his rust suit, orange skin and gloves) distances to the greys (entries of
# chroma < 10) times 4: at 3 sprites a line a box line mixing his suit with his grey arm took a grey (the walk's grey
# torso: LOOK1, and THUG1's first search in every walk frame); such lines keep his suit's colour
HUE_GUARD_FULL = {0x09: (20.0, 10.0, 4.0)}
# (LOOK2) A grey pen's distances to the coloured entries raised, for a type whose metal is neutral: {type: (a pen's
# chroma below, an entry's chroma from, the factor)}. The jet-pack trooper $08 (his pieces' palette 12): his pack's and
# helmet's black and greys (pens 9-12 and 14, chroma 0) took the dark brown 211, the olive 221, the ochre 431, the orange
# 421 and the peach 654 as the means of 16-px lines that mix them with his orange arms and blue lights, or as an OR
# pair's overlap: a brown block with darker stripes where the arcade has black and grey metal, and a face in orange and
# brown patches (the user, 2026-11-27: "o rosto deformado"). LOOK2's option A's colours (build/archive/m2/look/look2.md),
# on since LOOK3 (the user's choice B, 2026-11-27); LOOK3B=0 in the environment gives the old look back, for comparisons.
LOOK3B = os.environ.get("LOOK3B", "1") == "1"
GREY_GUARD = {0x08: (8.0, 12.0, 25.0)} if LOOK3B else {}
# (LOOK3, the user's choice B) An EN2 type's sprites a line, over tools/msxenemies.py's BOB_CAP 3: {type: cap}. The
# jet-pack trooper $08 takes a pair in every band (4 a line on 32, 48 and 32 lines of his frames 1-3), so that his blue
# light, red goggles and orange arms come back (LOOK2's option B, build/look2/previews). In a band past BOB_CAP the
# least-gain pair is the extra layer: last in the band's sprite order, and the first pair the line budget cuts
# (msx/budget.asm pick_pair, the least rank first), so on a full line it gives way, never RoboCop.
EXTRA_CAP = {0x08: 4} if LOOK3B else {}
# THUG3 (2026-11-24, the main thread's decision on THUG2's pictures: at 3 a line most lines kept one colour a 16-px
# column, and the saw thug's orange suit showed as dark maroon blocks): the three types take up to 4 sprites a line again
# (cap 4, LOOK1's layouts' count), so no frame leaves a pixel out (11 and 12 kept whole, 18 needs no low rule). RoboCop's
# 5th sprite on a line is only his muzzle flash; where his 5-sprite line meets the thug's 4, the flash gives way (his
# composition without it that tick: msx/bud_far.asm x_bud's fl_give), so neither character loses a layer: 4 + 4 = 8.
FREE_FULL: dict[int, dict] = {
    0x09: dict(cap=4, nmax=12, crop={},
               twins=((1, 2), (3, 4), (5, 6), (7, 8), (9, 10), (11, 12), (13, 14)),
               rows=((1, 2), (1, 3), (3, 4), (3, 5), (5, 6), (5, 7), (7, 8), (1, 7),        # the walk (LOOK1)
                     (11, 12), (9, 12), (9, 10), (10, 11), (12, 14), (13, 14), (11, 13)),  # the attack
               roots=(1, 11), tol=0.15, play=((1, 2, 3, 4, 5, 6, 7, 8), (11, 12, 9, 10, 14, 13), (15, 16, 17, 18, 19)),
               layouts={     # (THUG3) tools/freelay.py --full at cap 4 (search_full: 2 seeds of 6000 steps, 2 rounds of the rows, coherence x3.0)
                   1: ((-5, -52, 1), (-21, -14, 0), (23, -53, 1), (15, -37, 0), (-8, -21, 1), (-1, -36, 1), (-15, -37, 0), (3, -10, 0)),    # 12 sprites, 4 a line
                   2: ((-5, -52, 1), (-21, -14, 0), (23, -53, 1), (15, -37, 0), (-8, -21, 1), (-1, -36, 1), (-15, -37, 0), (3, -10, 0)),    # 12 sprites, 4 a line
                   3: ((-7, -7, 1), (21, -52, 1), (-6, -51, 1), (-1, -35, 1), (-8, -35, 0), (15, -36, 0), (-10, -19, 1)),    # 12 sprites, 4 a line
                   4: ((-7, -7, 1), (21, -52, 1), (-6, -51, 1), (-1, -35, 1), (-8, -35, 0), (15, -36, 0), (-10, -19, 1)),    # 12 sprites, 4 a line
                   5: ((-9, -21, 1), (22, -53, 1), (-2, -15, 0), (-17, -14, 0), (-4, -53, 1), (15, -37, 0), (-1, -37, 1), (-17, -37, 0)),    # 12 sprites, 4 a line
                   6: ((-9, -21, 1), (22, -53, 1), (-2, -15, 0), (-17, -14, 0), (-4, -53, 1), (15, -37, 0), (-1, -37, 1), (-17, -37, 0)),    # 12 sprites, 4 a line
                   7: ((-9, -20, 1), (-5, -52, 1), (0, -36, 1), (16, -36, 0), (-13, -4, 1), (-16, -36, 0), (23, -52, 1)),    # 12 sprites, 4 a line
                   8: ((-9, -20, 1), (-5, -52, 1), (0, -36, 1), (16, -36, 0), (-13, -4, 1), (-16, -36, 0), (23, -52, 1)),    # 12 sprites, 4 a line
                   9: ((-3, -82, 1), (-2, -67, 1), (-3, -52, 1), (-17, -11, 0), (-3, -15, 1), (-9, -41, 1), (-10, -25, 0)),    # 12 sprites, 4 a line
                   10: ((-3, -82, 1), (-2, -67, 1), (-3, -52, 1), (-17, -11, 0), (-3, -15, 1), (-9, -41, 1), (-10, -25, 0)),    # 12 sprites, 4 a line
                   11: ((-7, -45, 1), (17, -36, 0), (4, -34, 0), (1, -15, 1), (-3, -59, 1), (-14, -13, 0), (33, -29, 0), (-7, -29, 0)),    # 11 sprites, 4 a line
                   12: ((-7, -45, 1), (17, -36, 0), (4, -34, 0), (1, -15, 1), (-3, -59, 1), (-14, -13, 0), (33, -29, 0), (-7, -29, 0)),    # 11 sprites, 4 a line
                   13: ((29, 2, 1), (26, -11, 0), (7, -27, 1), (-8, -31, 1), (-12, -10, 0), (-4, -15, 0), (15, -15, 0), (-2, -43, 1)),    # 12 sprites, 4 a line
                   14: ((29, 2, 1), (26, -11, 0), (7, -27, 1), (-8, -31, 1), (-12, -10, 0), (-4, -15, 0), (15, -15, 0), (-2, -43, 1)),    # 12 sprites, 4 a line
                   15: ((-5, -47, 1), (-3, -15, 1), (-17, -46, 1), (-12, -30, 1), (-1, -31, 1)),    # 10 sprites, 4 a line
                   16: ((-10, -18, 1), (-9, -34, 1), (-24, -35, 1), (-15, -50, 1), (-8, -15, 0), (1, -11, 0), (-29, -51, 1)),    # 12 sprites, 4 a line
                   17: ((-42, -15, 0), (-31, -31, 1), (-26, -15, 1), (-47, -31, 1), (-10, -15, 0)),    # 8 sprites, 4 a line
                   18: ((-48, -21, 1), (-32, -21, 1), (-15, -5, 0), (-47, -5, 0), (-31, -5, 0), (-63, -5, 0)),    # 8 sprites, 4 a line
                   19: ((4, -73, 1), (-14, -54, 1), (-7, -64, 1), (-16, -25, 1), (16, -84, 1), (-8, -35, 0), (-10, -38, 0)),    # 12 sprites, 4 a line
               }),
    0x0F: dict(cap=4, nmax=12, crop={}, twins=(),      # the walk 1-4, the set-up 5, the aims 5-7 (msx/far10.asm)
               rows=((1, 2), (2, 3), (3, 4), (1, 4), (1, 5), (5, 6), (6, 7)),
               roots=(1,), tol=0.15, play=((5, 1, 2, 3, 4), (6, 7), (8, 9, 10, 11, 12)), layouts={     # (THUG5, the user's (c), 2026-11-25) P: tools/freelay.py --full at cap 4 with 3 a line on RoboCop's punch band dy -48..-17 (THUG3's search_band: 2 seeds of 5000 steps, 2 rounds)
                   1: ((-9, -59, 0), (-19, -27, 0), (23, -59, 0), (-6, -27, 1), (3, -43, 1), (7, -59, 0), (-14, -11, 1), (-12, -43, 0), (3, -14, 0)),    # 12 sprites, 4 a line, 3 on dy -48..-17
                   2: ((-9, -60, 0), (7, -60, 0), (23, -60, 0), (-13, -44, 0), (3, -44, 1), (-19, -28, 0), (-3, -28, 1), (-24, -12, 0), (-8, -12, 1)),    # 12 sprites, 3 a line, 3 on dy -48..-17
                   3: ((-11, -61, 1), (5, -61, 0), (-9, -45, 0), (7, -45, 0), (23, -45, 0), (-19, -29, 0), (-3, -29, 1), (-14, -13, 1), (4, -13, 0)),    # 12 sprites, 3 a line, 3 on dy -48..-17
                   4: ((-13, -44, 0), (23, -60, 0), (7, -60, 0), (3, -44, 1), (-8, -60, 0), (-21, -12, 0), (-18, -28, 0), (-10, -12, 1), (-4, -28, 1)),    # 12 sprites, 3 a line, 3 on dy -48..-17
                   5: ((-9, -59, 0), (7, -59, 0), (23, -59, 0), (-13, -43, 0), (3, -43, 1), (-14, -27, 0), (2, -27, 1), (-12, -11, 1), (4, -11, 0)),    # 12 sprites, 3 a line, 3 on dy -48..-17
                   6: ((-3, -16, 1), (2, -64, 0), (-13, -47, 0), (0, -48, 1), (-9, -14, 0), (-3, -32, 0), (-4, -63, 0), (-16, -16, 0), (12, -32, 0), (-10, -31, 0)),    # 12 sprites, 4 a line, 3 on dy -48..-17
                   7: ((-8, -11, 1), (-11, -9, 0), (0, -43, 1), (-17, -59, 0), (-7, -27, 1), (-21, -25, 0), (-6, -59, 1), (-13, -43, 0)),    # 12 sprites, 3 a line, 3 on dy -48..-17
                   8: ((-18, -13, 1), (-4, -29, 1), (-7, -13, 1), (1, -61, 1), (1, -45, 1), (-12, -45, 0), (-14, -29, 0)),    # 12 sprites, 4 a line, 3 on dy -48..-17
                   9: ((-7, -18, 1), (-12, -50, 1), (-12, -34, 1), (2, -34, 0), (-23, -18, 0), (-7, -66, 1), (-5, -2, 1)),    # 12 sprites, 3 a line, 3 on dy -48..-17
                   10: ((-21, -46, 1), (-25, -30, 0), (-5, -14, 1), (-20, -62, 1), (-13, -14, 1), (-9, -30, 1), (-6, -46, 0)),    # 12 sprites, 4 a line, 3 on dy -48..-17
                   11: ((-6, -15, 1), (-24, -19, 0), (-31, -31, 0), (-15, -31, 0), (1, -35, 0), (-9, -15, 0)),    # 7 sprites, 4 a line, 3 on dy -48..-17
                   12: ((-30, -26, 1), (-14, -26, 0), (-31, -10, 0), (-15, -10, 0), (1, -10, 1)),    # 7 sprites, 4 a line, 3 on dy -48..-17
               }),
    0x29: dict(cap=4, nmax=12, crop={}, twins=(),      # the walk 1-4, then 9 and the lift 10 (msx/far12.asm)
               rows=((1, 2), (2, 3), (3, 4), (1, 4), (4, 9), (9, 10)),
               roots=(1,), tol=0.15, play=((1, 2, 3, 4), (9, 10)), layouts={     # (THUG5, the user's (c), 2026-11-25) P: tools/freelay.py --full at cap 4 with 3 a line on RoboCop's punch band dy -48..-17 (THUG3's search_band: 2 seeds of 5000 steps, 2 rounds)
                   1: ((1, -55, 1), (-15, -54, 0), (-16, -38, 0), (-6, -23, 1), (-2, -39, 1), (-20, -7, 1), (-1, -14, 0), (-15, -22, 0)),    # 12 sprites, 4 a line, 3 on dy -48..-17
                   2: ((3, -62, 0), (-10, -62, 1), (-6, -14, 1), (-19, -30, 0), (-7, -30, 1), (-14, -15, 0), (1, -46, 1), (-11, -46, 0)),    # 12 sprites, 4 a line, 3 on dy -48..-17
                   3: ((-6, -24, 1), (-7, -56, 1), (-2, -14, 0), (-18, -24, 0), (2, -40, 0), (-14, -40, 1), (2, -56, 0), (-13, -8, 1)),    # 12 sprites, 4 a line, 3 on dy -48..-17
                   4: ((-7, -12, 1), (2, -44, 1), (-20, -27, 0), (-18, -15, 0), (-13, -44, 0), (3, -60, 0), (-7, -28, 1), (-8, -60, 1)),    # 12 sprites, 4 a line, 3 on dy -48..-17
                   5: ((-7, -12, 1), (2, -44, 1), (-20, -27, 0), (-18, -15, 0), (-13, -44, 0), (3, -60, 0), (-7, -28, 1), (-8, -60, 1)),    # 12 sprites, 4 a line, 3 on dy -48..-17
                   6: ((-7, -12, 1), (2, -44, 1), (-20, -27, 0), (-18, -15, 0), (-13, -44, 0), (3, -60, 0), (-7, -28, 1), (-8, -60, 1)),    # 12 sprites, 4 a line, 3 on dy -48..-17
                   7: ((-7, -12, 1), (2, -44, 1), (-20, -27, 0), (-18, -15, 0), (-13, -44, 0), (3, -60, 0), (-7, -28, 1), (-8, -60, 1)),    # 12 sprites, 4 a line, 3 on dy -48..-17
                   8: ((-7, -12, 1), (2, -44, 1), (-20, -27, 0), (-18, -15, 0), (-13, -44, 0), (3, -60, 0), (-7, -28, 1), (-8, -60, 1)),    # 12 sprites, 4 a line, 3 on dy -48..-17
                   9: ((-7, -18, 1), (-12, -50, 1), (-12, -34, 1), (2, -34, 0), (-23, -18, 0), (-7, -66, 1), (-5, -2, 1)),    # 12 sprites, 3 a line, 3 on dy -48..-17
                   10: ((-21, -62, 1), (-21, -46, 1), (-8, -14, 1), (-25, -30, 0), (2, -13, 0), (-7, -46, 0), (-9, -30, 1), (-15, -16, 0)),    # 12 sprites, 4 a line, 3 on dy -48..-17
                   11: ((-7, -12, 1), (2, -44, 1), (-20, -27, 0), (-18, -15, 0), (-13, -44, 0), (3, -60, 0), (-7, -28, 1), (-8, -60, 1)),    # 12 sprites, 4 a line, 3 on dy -48..-17
                   12: ((-7, -12, 1), (2, -44, 1), (-20, -27, 0), (-18, -15, 0), (-13, -44, 0), (3, -60, 0), (-7, -28, 1), (-8, -60, 1)),    # 12 sprites, 4 a line, 3 on dy -48..-17
               }),
}

# RoboCop's shots and the enemies' bullets (tools/msxsprites.py SPR_SHOTS: one sprite each, one colour
# a line chosen over the line's pixels), on top of palette 4's table, for these sprites only: the rim
# 220000 counted as 211, the orange and the pale e6b07b and e6d0b0 as red, so that a line mixing the
# fire's pens takes the red. With the fire's table alone his shot across and the bullets across were
# orange-brown on every line; now his shot across is red, orange, red and the bullets are red (his shot
# up loses its white head line, which turns orange).
SHOTS_AS = {2: 13, 8: 11, 9: 11, 10: 11}

# The grenade drawn by the VDP (tools/msxgren.py). Stage 1 draws its olive body as entry 0 through an
# AND mask; entry 0 is each map's own colour here, so the body is the shared dark olive 14 (221), drawn
# as a colour, and its light olive (pen 8) the golden 321 (2), as the thugs' fatigues' folds. The rest
# as stage 1's: the outline black 1, the highlight white 3, the pin's blue-greys 4 and 6.
GREN_PEN_TO = {5: 14, 6: 14, 7: 14, 8: 2, 14: 1, 15: 3, 9: 4, 10: 4, 11: 6, 12: 6}

APPROVED = "approved"
CANDIDATE = "candidate"
MAIN_THREAD = "main thread's choice"
PALETTES = {    # entries 0-15; the scenery is mapped with tools/msxlevel.py --m27 N
    2: "100 000 321 555 012 111 222 333 444 654 110 500 421 211 221 141",
    3: "010 000 321 555 012 111 222 333 344 654 210 500 421 211 221 141",
    4: "344 000 321 555 012 111 222 333 121 654 410 500 421 211 221 141",
    5: "444 000 321 555 012 111 222 333 135 654 015 500 421 211 221 141",
    6: "232 000 321 555 012 111 222 333 010 654 443 500 421 211 221 141",
    7: "010 000 321 555 012 111 222 333 122 654 344 500 421 211 221 141",
}
STATUS = {
    2: APPROVED,     # the user's approved palette (build/msx/ROBOCOP_ARCADE_stage2_palette.png) with entry 11
                     # 532 -> 500, the user's red: 767 pixels of the DELTA CITY billboard's towers move
    3: CANDIDATE,    # option A less its light khaki 443 (4 % of the area turns grey or white)
    4: CANDIDATE,    # option A less its ochre 430 (0.2 %)
    5: CANDIDATE,    # option A less the water's navy 002 (2.2 % turns RoboCop's dark blue 012)
    6: MAIN_THREAD,  # (a): the lamps' blue 245 given up (0.4 %), the closest to option A
    7: MAIN_THREAD,  # (a): the light khaki 554 given up (6 %), the city's sky kept
}
OPTIONS = {     # the candidates not chosen, which the user may still prefer (build/archive/w4/maps27)
    6: "232 000 321 555 012 111 222 333 245 654 443 500 421 211 221 141",    # (b): the dark green 010 given up
    7: "010 000 321 555 012 111 222 333 554 654 122 500 421 211 221 141",    # (b): the pale teal 344 given up
}

# The police car's roof light, by map (maps 6 and 7 have no car): arcade colours of the light's own
# pixels matched by hand, the rest taking their nearest entry as the car's body does. The light's four
# phases are bright red d01111, middle red 7b0100, dark 220000, middle red. Matched freely the middle
# red takes the orange-brown 421 (map 4: its own 410), and in maps 3-5 the dark phase takes 211, the
# very entry the middle red is given. The keys are exact RGB of each map's own palette dump
# (build/mame/stagepal<N>: the middle red is (123, 1, 0) there, (123, 0, 1) in stage 1's dump).
LIGHT = {
    2: {(123, 1, 0): 13},                  # 500, 211, map 2's near-black red 100 (its entry 0), 211
    3: {(123, 1, 0): 13, (34, 0, 0): 1},   # 500, 211, black, 211
    4: {(34, 0, 0): 1},                    # 500, map 4's rust 410 (its entry 10), black, 410
    5: {(123, 1, 0): 13, (34, 0, 0): 1},
}

# The motorcycle (maps 2 and 4) keeps stage 1's VDP pictures (tools/msxbike.py, 6 banks), their bytes
# recoloured through this table while they load: stage 1's entry -> maps 2-7's. Each entry takes the
# allowed entry nearest to the arcade's pixels that stage 1 put on it (tools/msxbike.py --m27 measures
# it): 2 the rider's skin (321 in stage 1) -> the thugs' 421; 9 the red -> 11; 11 the bike's near-black
# green 112211 (stage 1's 010) -> the dark grey 111; 12 the skin's darkest and the lamp (stage 1's 210)
# -> 211; 13 the skin's highlight (430) -> 421. 1 and 3-7 are RoboCop's, the same in every map; 0 is
# the transparent pixel; 8, 10, 14 and 15 are in none of its pictures (a nearby core entry each, never
# a map's own). The rider's trousers stay stage 1's greys (5, 6, 7): the bike's own greys share them.
BIKE_REMAP = (0, 1, 12, 3, 4, 5, 6, 7, 7, 11, 13, 5, 13, 12, 9, 15)
BIKE_USED = (0, 1, 2, 3, 4, 5, 6, 7, 9, 11, 12, 13)    # the entries stage 1's bike pictures hold


def parse(text: str) -> list[tuple[int, int, int]]:
    """A palette's 16 colours from its 3-digit strings: [(R, G, B)], 3 bits each."""
    cols = [tuple(int(c) for c in v) for v in text.split()]
    if len(cols) != 16 or any(len(c) != 3 or max(c) > 7 for c in cols):
        raise ValueError(f"not 16 colours of 3 digits 0-7: {text!r}")
    return cols


def pal_rgb(n: int) -> list[tuple[int, int, int]]:
    """Map n's 16 colours as (R, G, B), 3 bits each."""
    if n not in PALETTES:
        raise SystemExit(f"map {n}: no maps 2-7 palette (map 1 keeps stage 1's frozen one)")
    return parse(PALETTES[n])


def to_bytes(cols) -> bytes:
    """Colours (R, G, B) in the V9938's palette format: R << 4 | B, then G."""
    return bytes(v for r, g, b in cols for v in ((r << 4) | b, g))


def from_bytes(raw: bytes) -> list[tuple[int, int, int]]:
    return [((raw[2 * i] >> 4) & 7, raw[2 * i + 1] & 7, raw[2 * i] & 7) for i in range(len(raw) // 2)]


def pal_bytes(n: int) -> bytes:
    """Map n's palette file's 32 bytes."""
    return to_bytes(pal_rgb(n))


def check_core(raw: bytes, name: str = "the palette") -> None:
    """Stops unless a palette file's bytes hold the maps 2-7 core at entries 1-7, 9 and 11-15: a
    shared picture converted against anything else would show other colours in the game."""
    if len(raw) != 32:
        raise SystemExit(f"{name}: {len(raw)} bytes, not a 16-colour V9938 palette")
    cols = from_bytes(raw)
    for e, want in CORE.items():
        got = "".join(str(v) for v in cols[e])
        if got != want:
            raise SystemExit(f"{name}: entry {e} is {got}, not the maps 2-7 core's {want} (tools/m27.py)")


def guard_out(out) -> None:
    """Stops when a maps 2-7 conversion is about to write into stage 1's own folder (the one that holds
    stage1.pal): several of its files carry stage 1's names (field.bin, boom.bin, gren.bin, bike.npz,
    robocop_spr.bin, a map's stage<N>.til) and would replace the frozen ones, or the ROM's map."""
    if (Path(out) / "stage1.pal").exists():
        raise SystemExit(f"{out}: stage 1's own folder (it holds stage1.pal); maps 2-7's files go into a "
                         "folder of their own (build/conv/m27)")


def main(argv: list[str]) -> int:
    if len(argv) == 4 and argv[1] == "pal":
        out = Path(argv[3])
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(pal_bytes(int(argv[2])))
        print(f"{out}: map {argv[2]}'s palette ({STATUS[int(argv[2])]}): {PALETTES[int(argv[2])]}")
        return 0
    if len(argv) >= 5 and argv[1] == "opt" and argv[3] in ("a", "b"):
        n, out = int(argv[2]), Path(argv[4])
        table = PALETTES if argv[3] == "a" else OPTIONS
        if n not in table:
            raise SystemExit(f"map {n}: no candidate {argv[3]} (tools/m27.py PALETTES, OPTIONS)")
        cols = parse(table[n])
        for o in argv[5:]:
            e, _, v = o.partition("=")
            cols[int(e)] = parse(" ".join([v] * 16))[0]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(to_bytes(cols))
        print(f"{out}: map {n}'s candidate {argv[3]}{' with ' + ' '.join(argv[5:]) if argv[5:] else ''}: "
              + " ".join("".join(map(str, c)) for c in cols))
        return 0
    if len(argv) == 2 and argv[1] == "show":
        for n, text in PALETTES.items():
            print(f"map {n} ({STATUS[n]}): {text}")
        for n, text in OPTIONS.items():
            print(f"map {n}, the other candidate: {text}")
        print("the core: " + " ".join(f"{e}:{c}" for e, c in CORE.items()))
        return 0
    print("\n".join(__doc__.strip().splitlines()[-4:]), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
