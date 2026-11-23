#!/usr/bin/env python3
"""sprlines.py --labels BASE [--all] DUMP...: the sprites a line of each dump, as the VDP shows its attribute table.

DUMP is a prefix (or its .vram, or a glob of them) of tools/openmsx_game.tcl's rg_dump: .vram, .regs and .ram
(from VARS: frames.py's RAM_AT). The table (sprite mode 2: R#5, R#11; y 216 ends it; 16 lines a sprite, or 8 by R#1,
twice as many magnified) is counted on each display line as the VDP checks it (line - 1 + R#23 against y), three ways:
  table    every entry on all its lines (what a plain count of the table says);
  chars    the entries up to the characters' last row: the explosions' slots and tier 1 (in front of the
           characters), RoboCop's rows and the enemies' (cf2's rule: never past 8 on a line);
  visible  an entry the VDP leaves out (a 9th or later on its line) whose pattern row there has pixels and whose
           colour row there is not 0: a picture that loses pixels.
cf2's tier 2 (msx/bud_far.asm bud_tiers: a shot or bullet with room for its pixels' lines only, after the
characters) may be a 9th entry on its empty lines: the VDP leaves it out there and the picture loses nothing, so a
table count over 8 alone is no fault (F8d: F8b7's x_w3_t568, a tier-2 bullet's empty row 9 under RoboCop's and an
enemy's first rows). The characters' rows are found in the table by sat_buf's (his n_robo rows, then the enemies'
n_en: slot 1's DR_NROWS first); the entries before them are 'front', those after them 'back' (tier 2, the ITEM
marker). A dump whose table does not hold sat_buf's rows is counted as all characters.

Prints a line for each dump over 8 in any count (every dump with --all): the counts, the worst line's entries by
owner, the bullets on the plane (eb_tab's +13 flags: bit 1 tier 3, bit 2 tier 2). Ends with
"PASS sprites: ..." (no dump over 8 in chars, no visible loss; exit 0) or "FAIL sprites: ..." (exit 1); exit 2 on a
missing file or label."""
import argparse
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gatelib import GateError, Labels  # noqa: E402
from frames import RAM_AT  # noqa: E402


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

    sat = ((r[11] & 3) << 15) | ((r[5] & 0xFC) << 7)
    big = r[1] & 2
    mag = r[1] & 1
    h = (16 if big else 8) << mag
    ents = []
    for i in range(32):
        y, x, p = v[sat + 4 * i], v[sat + 4 * i + 1], v[sat + 4 * i + 2]
        if y == 216:
            break
        ents.append((y, x, p))
    nr, ne = rb(lab("n_robo")), rb(lab("n_en"))
    s1 = rb(lab("db_blk") + lab("DB_LEN") + lab("DR_NROWS"))
    sb = lab("sat_buf") - base
    rows = [tuple(ram[sb + 4 * k: sb + 4 * k + 3]) for k in range(nr + ne)]
    at = next((s for s in range(len(ents) - len(rows) + 1)
               if all(ents[s + k] == rows[k] for k in range(len(rows)))), None)
    own = []
    for i in range(len(ents)):
        if at is None:
            own.append("?")
        elif i < at:
            own.append("front")
        elif i < at + nr:
            own.append("robo")
        elif i < at + nr + s1:
            own.append("slot1")
        elif i < at + nr + ne:
            own.append("slot0")
        else:
            own.append("back")
    on = [[] for _ in range(256)]
    for i, (y, x, p) in enumerate(ents):
        for k in range(h):
            on[(y + 1 + k - r[23]) & 255].append(i)
    for j in range(212 if r[9] & 0x80 else 192, 256):   # (F10c2) only the lines shown: an entry parked at hide_y
        on[j] = []                              # (R#23 + 216, msx/ram.inc) lies on display line 217, in the border
    pg = (r[6] & 0x3F) << 11
    col = sat - 512
    lost, ch_lost = [], []
    chain = set()                               # (F8c5) map 3's crane chain (msx/crane.asm x_ch): the table's last
    try:                                        # rows, pattern MK_SLOT + 1, the lowest tier: it gives way on a
        if rb(lab("st_map")) == 3 and rb(lab("ED_PH")) >= 2:   # line past 8, link by link (counted apart)
            chain = {i for i in range(len(ents)) if own[i] == "back" and ents[i][2] & 0xFC == 4 * (lab("MK_SLOT") + 1)}
    except (GateError, IndexError):
        pass
    for j in range(256):
        for i in on[j][8:]:
            k = ((j - 1 + r[23] - ents[i][0]) & 255) >> mag
            p = ents[i][2] & (0xFC if big else 0xFF)
            bits = v[pg + p * 8 + k] | (v[pg + p * 8 + 16 + k] if big else 0)
            if bits and v[col + 16 * i + k] & 15:
                (ch_lost if i in chain else lost).append((j, i))
    line = max(range(256), key=lambda j: len(on[j]))
    eb = []
    for b in range(lab("EB_N")):
        a = lab("eb_tab") + b * lab("EB_LEN")
        if rb(a + 13) & 1:
            eb.append("eb%d y%d +13=%02x" % (b, rb(a + 14), rb(a + 13)))
    return {
        "table": max(len(c) for c in on),
        "chars": max(len([i for i in c if own[i] != "back"]) for c in on),
        "lost": lost, "ch_lost": len(ch_lost), "line": line, "r23": r[23], "n": len(ents), "at": at, "robo": nr, "en": ne, "slot1": s1,
        "eb": eb,
        "who": " ".join("%d:%s(y%d,x%d)" % (i, own[i], ents[i][0], ents[i][1]) for i in on[line]),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--labels", required=True)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("dumps", nargs="+")
    a = ap.parse_args()
    try:
        lab = Labels(a.labels)
        pres = []
        for d in a.dumps:
            for g in sorted(glob.glob(d)) or [d]:
                if " 2." in os.path.basename(g):
                    continue                        # (iCloud's conflict copies)
                pres.append(g[:-5] if g.endswith(".vram") else g)
        tot = [0, 0, 0]
        tot_ch = [0, 0]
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
            if c["table"] > 8 or c["chars"] > 8 or c["lost"] or a.all:
                print("%s: table %d, chars %d, visible losses %d %s; display line %d (R#23 %d): %s (%d entries, "
                      "characters' rows at %s: robo %d, enemies %d, slot 1 %d; %s)" % (
                          name, c["table"], c["chars"], len(c["lost"]), c["lost"][:4], c["line"], c["r23"], c["who"],
                          c["n"], c["at"], c["robo"], c["en"], c["slot1"], ", ".join(c["eb"]) or "no bullet"))
    except (OSError, GateError) as e:
        print("sprlines.py: %s" % e, file=sys.stderr)
        return 2
    print("%s sprites: %d dumps; chars over 8 in %d, visible losses in %d; table over 8 in %d, at most %d a line (%s)"
          % ("PASS" if tot[1] == 0 and tot[2] == 0 else "FAIL", len(pres), tot[1], tot[2], tot[0], worst[0], worst[1])
          + ("; the chain gave way on %d link lines in %d dumps" % (tot_ch[0], tot_ch[1]) if tot_ch[1] else ""))
    return 0 if tot[1] == 0 and tot[2] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
