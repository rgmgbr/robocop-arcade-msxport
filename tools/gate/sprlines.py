#!/usr/bin/env python3
"""sprlines.py --labels BASE [--all] DUMP...: the sprites a line of each dump, as the VDP shows its attribute table.

DUMP is a prefix (or its .vram, or a glob of them) of tools/openmsx_game.tcl's rg_dump: .vram, .regs and .ram
(from VARS: frames.py's RAM_AT). The table (sprite mode 2: R#5, R#11; y 216 ends it; 16 lines a sprite, or 8 by R#1,
twice as many magnified) is counted on each shown display line (212 or 192, R#9) as the VDP checks it (line - 1 +
R#23 against y), in the table shown there: table A, and from the split's line on table B (cf4b's second table:
CUR_SW, R#5 ^ 28h, tools/checkframe.py's rule; F10d5: until then a split dump's parked rows, y 250 on lines 217-232,
counted as 11 on a line). Each entry's owner is its pattern's slot (msx/ram.inc): RoboCop's, the enemies' (an
explosion's too: x_ex_spawn draws it in an enemy slot), the bullets' and shots', the ITEM marker's (MK_SLOT). Counts:
  table    every entry on the line (what a plain count of the table says);
  chars    the entries up to the line's last character row: the explosions' and tier 1's (in front of the
           characters), RoboCop's rows and the enemies' (cf2's rule: never past 8 on a line);
  visible  an entry the VDP leaves out (a 9th or later on its line) whose pattern row there has pixels and whose
           colour row there is not 0: a picture that loses pixels.
cf2's tier 2 (msx/bud_far.asm bud_tiers: a shot or bullet with room for its pixels' lines only, after the
characters) may be a 9th entry on its empty lines: the VDP leaves it out there and the picture loses nothing, so a
table count over 8 alone is no fault (F8d: F8b7's x_w3_t568, a tier-2 bullet's empty row 9 under RoboCop's and an
enemy's first rows). The ITEM marker (the solids' list's two rows, the table's last) is an effect: on a line past 8
the VDP leaves it out by design (docs/CHARACTERS_FIRST.md; checkframe's marker_cut, b4g, expects it), so its lines
are counted apart (F10d5: map 5's arena, x 169 under the boss's fight: F10d4's "RoboCop's layers lost" in 8 dumps
were the marker's bracket). Map 3's crane chain (its links in the marker's MK_SLOT + 1) likewise, and map 7's
missiles and their launch flash (F12c1: mk_n rows from mk_place, msx/ed25.asm x_e7_wo, whatever their patterns).

Prints a line for each dump over 8 in any count (every dump with --all): the counts, the worst line's entries by
owner, the bullets on the plane (eb_tab's +13 flags: bit 1 tier 3, bit 2 tier 2). Ends with
"PASS sprites: ..." (no dump over 8 in chars, no visible loss but the marker's and the chain's; exit 0) or
"FAIL sprites: ..." (exit 1); exit 2 on a missing file or label."""
import argparse
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gatelib import GateError, Labels  # noqa: E402
from frames import RAM_AT  # noqa: E402

EN2 = None                              # (LOOK3) --en2's npz


def tables(v: bytes, r: list, lab, rb) -> tuple:
    """(F10d5) The shown lines (212 or 192: R#9's LN) and, for each, the table the VDP reads there: table A
    (R#5, R#11), and from the split's line on table B (cf4b's second table: CUR_SW non-zero, R#5 ^ 28h at
    S + 1, S = CUR_SW + 2 - R#23: tools/checkframe.py's rule). Until F10d5 every line read table A: a split
    dump's parked rows (y 250, display lines 217-232, never shown) counted as 11 on a line (b5x_t1116)."""
    shown = 212 if r[9] & 128 else 192
    split = None
    try:
        sw = rb(lab("CUR_SW"))
        if sw:
            split = ((sw + 2 - r[23]) & 255) + 1
    except GateError:
        pass
    sats = []
    for j in range(shown):
        r5 = r[5] ^ 0x28 if split is not None and j >= split else r[5]
        sats.append(((r[11] & 3) << 15) | ((r5 & 0xFC) << 7))
    return shown, split, sats


def check(pre: str, lab) -> dict:
    """The counts of dump PRE (a prefix) with the ROM's labels LAB."""
    with open(pre + ".vram", "rb") as f:
        v = f.read()
    with open(pre + ".regs") as f:
        r = [int(x) for x in f.read().split()]
    with open(pre + ".ram", "rb") as f:
        ram = f.read()

    base = lab(RAM_AT)

    def rb(a):
        return ram[a - base]

    big = r[1] & 2
    mag = r[1] & 1
    h = (16 if big else 8) << mag
    pg = (r[6] & 0x3F) << 11
    nr, ne = rb(lab("n_robo")), rb(lab("n_en"))
    s1 = rb(lab("db_blk") + lab("DB_LEN") + lab("DR_NROWS"))
    shown, split, sats = tables(v, r, lab, rb)
    ene0, eb0, mk = lab("ENE_SLOT0"), lab("EB_SLOT"), lab("MK_SLOT")

    balls = None                                # (BM3, RBV 1) map 5's bombs' balls: patterns BB_PAT-BB_PAT+3 in
    bbr = range(0)                              # the enemies' range, rows of the projectiles' tiers (msx/bud_far.asm)
    try:                                        # (FIX39c) maps 5-7 in a build with BB_V (FIX39, FIX39b): the balls'
        sm = rb(lab("st_map"))                  # while BB_V + the set shown is 1 (up_set 0: patterns at 1F000h, 1:
        if sm in (5, 6, 7) and lab("BMB_BANK"):     # 1E000h); 0: the up-high slot's picture holds them (characters)
            try:
                bv = lab("BB_V")
            except GateError:
                bv = None
            if bv is None:
                if sm == 5:                     # (the blob BMB: an RBV 1 build)
                    balls = range(lab("BB_PAT"), lab("BB_PAT") + 4)
            else:
                bbr = range(lab("BB_PAT"), lab("BB_PAT") + 4)
                with open(pre + ".ramcd", "rb") as f:
                    rcd = f.read()
                if rcd[bv - lab("MAPRAM") + (0 if pg == 0x1F000 else 1)] == 1:     # (.ramcd: from MAPRAM, rg_dump)
                    balls = bbr
    except (GateError, IndexError, KeyError, OSError):
        pass

    def owner(p, clear=False):                  # (F10d5) by the pattern's slot (msx/ram.inc): his 0-19, the
        sl = p >> 2                             # enemies' (and an explosion's: x_ex_spawn) 20-45, the
        if balls is not None and sl in balls:   # bullets', the ITEM marker's two (MK_SLOT), the shots'
            return "pj"
        if clear and sl in bbr:                 # (FIX39c) a row of the balls' patterns with its 16 colour bytes 0
            return "pj"                         # (a ball given way is transparent, FIX39) shows nothing: no character's
        if sl < ene0:
            return "robo"
        if sl < eb0:
            return "en"
        if sl in (mk, mk + 1):
            return "mark"
        return "pj"

    m26 = range(0)                              # (F12c1) map 7's missiles $26 and their launch flash (msx/ed25.asm
    try:                                        # x_e7_wo): mk_n rows from mk_place, the ITEM marker's, the table's
        if rb(lab("st_map")) == 7 and rb(lab("st_bbank")) == lab("FAR22_BANK"):    # last: as the chain, they give
            m26 = range(rb(lab("mk_place")), rb(lab("mk_place")) + rb(lab("mk_n")))  # way on a line past 8 by design
    except (GateError, IndexError, KeyError):   # (his and the enemies' layers kept); their patterns (the bullets'
        pass                                    # slots, the flash's in ENE_SLOT1) do not make them characters

    chain = False                               # (F8c5) map 3's crane chain (msx/crane.asm x_ch): the table's last
    try:                                        # rows, pattern MK_SLOT + 1, the lowest tier: it gives way on a
        chain = rb(lab("st_map")) == 3 and rb(lab("ED_PH")) >= 2    # line past 8, link by link (counted apart)
    except (GateError, IndexError):
        pass
    ents_of = {}
    for sat in set(sats):
        e = []
        for i in range(32):
            y, x, p = v[sat + 4 * i], v[sat + 4 * i + 1], v[sat + 4 * i + 2]
            if y == 216:
                break
            e.append((y, x, p))
        ents_of[sat] = e
    lost, ch_lost, mk_lost, m26_lost = [], [], [], []
    robo_lost = 0
    table = chars = 0
    line, who = 0, ""
    for j in range(shown):
        sat = sats[j]
        ents = ents_of[sat]
        on = [i for i, (y, x, p) in enumerate(ents) if ((j - 1 + r[23] - y) & 255) < h]
        own = ["m26" if i in m26 else owner(ents[i][2], v[sat - 512 + 16 * i: sat - 496 + 16 * i] == bytes(16)) for i in on]
        last = max((k for k, o in enumerate(own) if o in ("robo", "en")), default=-1)
        chars = max(chars, last + 1)            # the entries up to the line's last character row: the
        if len(on) > table:                     # explosions' and tier 1's in front of them, theirs
            table, line = len(on), j
            who = " ".join("%d:%s(y%d,x%d)" % (i, o, ents[i][0], ents[i][1]) for i, o in zip(on, own))
        for i, o in zip(on[8:], own[8:]):
            k = ((j - 1 + r[23] - ents[i][0]) & 255) >> mag
            p = ents[i][2] & (0xFC if big else 0xFF)
            bits = v[pg + p * 8 + k] | (v[pg + p * 8 + 16 + k] if big else 0)
            if bits and v[sat - 512 + 16 * i + k] & 15:
                if o == "m26":
                    m26_lost.append((j, i))
                elif o == "mark" and chain and ents[i][2] & 0xFC == 4 * (mk + 1):
                    ch_lost.append((j, i))
                elif o == "mark":               # (F10d5) the ITEM marker: an effect, the solids' list's
                    mk_lost.append((j, i))      # last rows: it gives way on a line past 8 (docs/CHARACTERS_
                else:                           # FIRST.md; checkframe's marker_cut, b4g, expects it)
                    lost.append((j, i))
                    robo_lost += o == "robo"
    xn = xg = xo = 0
    if EN2 is not None:                 # (LOOK3, --en2) the extra layer: each drawn slot's pairs the budget cut (en_cut
        cut = rb(lab("en_cut")) | rb(lab("en_cut") + 1) << 8     # from its DR_PB), its extra ones and those beyond them
        for s in (0, 1):
            do = lab("db_blk") + s * lab("DB_LEN")
            if not rb(do + lab("DR_ON")):
                continue
            pid = (rb(do + lab("DR_PIC")) | rb(do + lab("DR_PIC") + 1) << 8) & 32767    # (bit 15: DR_MIR)
            xs = [int(k) for k in EN2[f"extra{pid}"]] if f"extra{pid}" in EN2.files else []
            if xs:
                ecut = cut >> rb(do + lab("DR_PB")) & 0xFF
                xn += len(xs)
                xg += sum(1 for k in xs if ecut >> k & 1)
                xo += sum(1 for k in range(len(EN2[f"a1pos{pid}"])) if ecut >> k & 1 and k not in xs)
    eb = []
    for b in range(lab("EB_N")):
        a = lab("eb_tab") + b * lab("EB_LEN")
        if rb(a + 13) & 1:
            eb.append("eb%d y%d +13=%02x" % (b, rb(a + 14), rb(a + 13)))
    return {
        "table": table, "chars": chars, "lost": lost, "ch_lost": len(ch_lost), "mk_lost": len(mk_lost), "m26_lost": len(m26_lost),
        "line": line, "r23": r[23], "n": len(ents_of[sats[0]]), "split": split, "robo": nr, "en": ne,
        "slot1": s1, "eb": eb, "who": who, "robo_lost": robo_lost, "xn": xn, "xg": xg, "xo": xo,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--labels", required=True)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--en2", help="(LOOK3) the build's EN2 enemies2.npz: count the extra layer's give-ways")
    ap.add_argument("dumps", nargs="+")
    a = ap.parse_args()
    try:
        lab = Labels(a.labels)
        global EN2
        if a.en2:
            import numpy as np
            EN2 = np.load(a.en2)
        tot_x = [0, 0, 0, 0, 0]         # (LOOK3) dumps with an extra layer drawn, with one given way, bands given way,
        pres = []
        for d in a.dumps:
            for g in sorted(glob.glob(d)) or [d]:
                if " 2." in os.path.basename(g):
                    continue                        # (iCloud's conflict copies)
                pres.append(g[:-5] if g.endswith(".vram") else g)
        tot = [0, 0, 0]
        tot_ch = [0, 0]
        tot_mk = [0, 0]
        tot_m26 = [0, 0]
        worst = (0, "")
        for pre in pres:
            c = check(pre, lab)
            name = os.path.basename(pre)
            if c["table"] > worst[0]:
                worst = (c["table"], name)
            tot[0] += c["table"] > 8
            tot[1] += c["chars"] > 8
            tot[2] += bool(c["lost"])
            tot_ch[0] += c["ch_lost"]
            tot_ch[1] += bool(c["ch_lost"])
            tot_mk[0] += c["mk_lost"]
            tot_mk[1] += bool(c["mk_lost"])
            tot_m26[0] += c["m26_lost"]
            tot_m26[1] += bool(c["m26_lost"])
            tot_x[0] += bool(c["xn"])   # dumps with a pair beyond it cut, RoboCop's rows lost
            tot_x[1] += bool(c["xg"])
            tot_x[2] += c["xg"]
            tot_x[3] += bool(c["xo"])
            tot_x[4] += bool(c["robo_lost"])
            if c["table"] > 8 or c["chars"] > 8 or c["lost"] or a.all:
                print("%s: table %d, chars %d, visible losses %d %s; display line %d (R#23 %d): %s (%d entries in "
                      "table A, split at %s, the marker's lines left out %d: robo %d, enemies %d, slot 1 %d; %s)" % (
                          name, c["table"], c["chars"], len(c["lost"]), c["lost"][:4], c["line"], c["r23"], c["who"],
                          c["n"], c["split"], c["mk_lost"], c["robo"], c["en"], c["slot1"],
                          ", ".join(c["eb"]) or "no bullet"))
    except (OSError, GateError) as e:
        print("sprlines.py: %s" % e, file=sys.stderr)
        return 2
    print("%s sprites: %d dumps; chars over 8 in %d, visible losses in %d; table over 8 in %d, at most %d a line (%s)"
          % ("PASS" if tot[1] == 0 and tot[2] == 0 else "FAIL", len(pres), tot[1], tot[2], tot[0], worst[0], worst[1])
          + ("; the chain gave way on %d link lines in %d dumps" % (tot_ch[0], tot_ch[1]) if tot_ch[1] else "")
          + ("; the ITEM marker gave way on %d lines in %d dumps" % (tot_mk[0], tot_mk[1]) if tot_mk[1] else "")
          + ("; map 7's missiles gave way on %d lines in %d dumps" % (tot_m26[0], tot_m26[1]) if tot_m26[1] else "")
          + "; RoboCop's rows lost in %d dumps" % tot_x[4]
          + ("; the extra layer drawn in %d dumps, given way in %d (%d bands), pairs beyond it cut in %d"
             % tuple(tot_x[:4]) if a.en2 else ""))
    return 0 if tot[1] == 0 and tot[2] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
