#!/usr/bin/env python3
"""The characters-first study (cf1, docs/CHARACTERS_FIRST.md): the layers the MSX loses at run time, read
from the gate's same-logic RAM traces (tools/gate/tr.tcl: the RAM at each logic tick's start, so the
variables hold the tick before's sprite budget and attribute table).

Per tick, from the ROM's labels:
- the enemies' pairs the budget cut to their one-layer versions (en_cut, each slot's bits from its draw
  block's DR_PB and DR_M), the shots it left out (shot_hid), the bullets it left out (eb_tab +13 bit 1),
  RoboCop's cut pairs (cut_mask: 0 by msx/budget.asm's rule);
- the attribute table as the VDP gets it (sat_buf's rows in the arcade's order, msx/robosprites.asm: the
  explosions' slots, his shots, the bullets, RoboCop, the other enemies, the slot up high first, the ITEM
  marker), every line's sprites counted (16 x 16, a row's lines y + 1 to y + 16; rows at hide_y left out),
  and the rows the VDP itself hides on a line past 8, by owner;
- what shares the lines of each cut pair's band (RoboCop's rows, the enemies', shots, bullets);
- "characters first", the same tick in another table order: RoboCop, the enemies with all their pairs, then
  the explosions, shots, bullets and marker: the ticks where a character's row would still pass 8, and the
  ticks where a shot or bullet would lose a line holding its pixels (with --npz: each shot's and bullet's
  pattern rows from robocop_spr.npz, by the pattern slot in its row; without it, all 16 count as pixels).

Reads builds before cf2 (sat_buf's rows in the arcade's order; cf2 puts his rows first, then the enemies',
then the projectiles' tiers: msx/robosprites.asm).

usage: cf_runloss.py [--npz robocop_spr.npz] NAME LABELS RUNPREFIX RAMBIN [NAME LABELS RUNPREFIX RAMBIN ...]
       (RUNPREFIX: OUT/TAG, whose _ram.txt and _st.txt the run wrote; RAMBIN: TRACE/TAG.ram)
Prints a table per run and map, and the totals by map.
"""
from __future__ import annotations

import re
import sys
from collections import defaultdict
from pathlib import Path

PIX: dict = {}           # ("s", shot kind) / ("b", bullet kind) -> the pattern's rows with pixels (set by main)
NEED = ("SHOT_SLOT EB_SLOT en_cut e_m0 e_tl shot_hid cut_mask eb_tab sh_tab sat_buf n_eb n_robo n_sh db_blk sl_blk mk_n "
        "mk_rows hide_y DB_LEN DR_ON DR_NROWS DR_PB DR_M SL_LEN EB_LEN EB_N NSHOTS").split()
OWNERS = ("explosion", "shot", "bullet", "robocop", "enemy_hi", "enemy_st", "marker")


def labels(path: Path) -> dict[str, int]:
    out = {}
    for line in path.read_text().splitlines():
        m = re.match(r"(\w+):\s+equ \$([0-9a-fA-F]+)", line)
        if m:
            out[m.group(1)] = int(m.group(2), 16)
    missing = [k for k in NEED if k not in out]
    if missing:
        raise SystemExit(f"{path}: labels missing: {missing}")
    return out


def blocks(ramtxt: Path):
    """[(name, first address, bytes)] of a trace's record, and the record's size."""
    bl = []
    for line in ramtxt.read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        n, a, s = line.split()
        bl.append((n, int(a), int(s)))
    return bl, sum(s for _, _, s in bl)


def popcount(v: int) -> int:
    return bin(v).count("1")


def tick_state(v: bytes, L: dict[str, int], base: int) -> dict:
    """One tick's sprite state from the VARS block v (first address base)."""
    B = lambda a: v[a - base]                                   # noqa: E731
    W = lambda a: v[a - base] | v[a - base + 1] << 8            # noqa: E731
    hide_y = B(L["hide_y"])
    slots = []
    for k in (0, 1):                                            # 0 the street's, 1 the slot up high
        blk = L["db_blk"] + k * L["DB_LEN"]
        slots.append(dict(on=B(blk + L["DR_ON"]), rows=B(blk + L["DR_NROWS"]), pb=B(blk + L["DR_PB"]),
                          m=B(blk + L["DR_M"]), type=B(L["sl_blk"] + k * L["SL_LEN"] + 1)))
    cut = W(L["en_cut"])
    for s in slots:
        s["cut"] = popcount((cut >> s["pb"]) & ((1 << s["m"]) - 1)) if s["on"] and s["m"] else 0
    eb_on = eb_out = 0
    for i in range(L["EB_N"]):
        f = B(L["eb_tab"] + i * L["EB_LEN"] + 13)
        eb_on += f & 1
        eb_out += (f >> 1) & 1
    n_eb, n_robo, n_sh = B(L["n_eb"]), B(L["n_robo"]), B(L["n_sh"])
    sat = L["sat_buf"]
    rows_of, pats_of = {}, {}
    off = 0
    for name, n in (("enemy_hi", slots[1]["rows"] if slots[1]["on"] else 0),
                    ("enemy_st", slots[0]["rows"] if slots[0]["on"] else 0),
                    ("robocop", n_robo), ("bullet", n_eb), ("shot", n_sh)):
        rows_of[name] = [B(sat + 4 * (off + j)) for j in range(n)]
        pats_of[name] = [B(sat + 4 * (off + j) + 2) for j in range(n)]
        off += n
    for k, name in ((1, "enemy_hi"), (0, "enemy_st")):         # a slot whose rows are all parked is drawn
        slots[k]["vis"] = sum(1 for y in rows_of[name] if y not in (hide_y, 216))   # by the VDP (the bike) or hidden
    for s in slots:
        if not s["vis"]:
            s["cut"] = 0                                        # (a cut on a slot not shown changes nothing)
    mk = [B(L["mk_rows"] + 4 * j) for j in range(B(L["mk_n"]))]
    order = []                                                  # the VDP's table: (owner, y)
    for k, name in ((1, "enemy_hi"), (0, "enemy_st")):
        if slots[k]["type"] == 0x0E:
            order += [("explosion", y) for y in rows_of[name]]
    order += [("shot", y) for y in rows_of["shot"]] + [("bullet", y) for y in rows_of["bullet"]]
    order += [("robocop", y) for y in rows_of["robocop"]]
    for k, name in ((1, "enemy_hi"), (0, "enemy_st")):
        if slots[k]["type"] != 0x0E:
            order += [(name, y) for y in rows_of[name]]
    order += [("marker", y) for y in mk]
    per_line = defaultdict(list)
    for owner, y in order:
        if y == hide_y or y == 216:
            continue
        for d in range(1, 17):
            per_line[(y + d) & 255].append(owner)
    drops = defaultdict(int)                                    # rows the VDP hides, owner -> lines
    over = 0
    for line, owners in per_line.items():
        if len(owners) > 8:
            over += 1
            for o in owners[8:]:
                drops[o] += 1
    # what shares each cut pair's band (its 16 lines from e_tl's band line), at the tick's end
    share = defaultdict(int)
    for k, s in enumerate(slots):
        if not s["cut"]:
            continue
        for bit in range(s["pb"], s["pb"] + s["m"]):
            if not (cut >> bit) & 1:
                continue
            line0 = B(L["e_tl"] + 2 * bit)
            seen = set()
            for d in range(16):
                seen.update(per_line.get((line0 + d) & 255, ()))
            for o in seen:
                share[o] += 1
    # "characters first": RoboCop, the street enemy, the enemy up high (each with every pair of theirs, none
    # cut), then the explosions, the shots, the bullets and the marker; a line past 8 drops the later rows
    cf = defaultdict(list)                                      # line -> [(owner, pixel rows of the line?)]
    def put(owner, y, rows=None):
        if y in (hide_y, 216):
            return
        for d in range(1, 17):
            cf[(y + d) & 255].append((owner, rows is None or (d - 1) in rows))
    for y in rows_of["robocop"]:
        put("robocop", y)
    for k, name in ((0, "enemy_st"), (1, "enemy_hi")):
        if slots[k]["type"] == 0x0E or not slots[k]["vis"]:
            continue
        for y in rows_of[name]:
            put(name, y)
        for bit in range(slots[k]["pb"], slots[k]["pb"] + slots[k]["m"]):
            if (cut >> bit) & 1:                                # the pair's B row back on its band's lines
                put(name, (B(L["e_tl"] + 2 * bit) - 1) & 255)
    for k, name in ((1, "enemy_hi"), (0, "enemy_st")):
        if slots[k]["type"] == 0x0E:
            for y in rows_of[name]:
                put("explosion", y)
    for y, pat in zip(rows_of["shot"], pats_of["shot"]):
        put("shot", y, PIX.get(("s", pat // 4 - L["SHOT_SLOT"])))
    for y, pat in zip(rows_of["bullet"], pats_of["bullet"]):
        put("bullet", y, PIX.get(("b", pat // 4 - L["EB_SLOT"] + 5)))
    for y in mk:
        put("marker", y)
    cf_char = cf_vis = cf_invis = 0
    cf_most = 0
    cf_with4 = 0                                                # visible losses that RoboCop at 4 a line would avoid
    for line, ent in cf.items():
        chars = sum(1 for o, _ in ent if o in ("robocop", "enemy_st", "enemy_hi"))
        rc = sum(1 for o, _ in ent if o == "robocop")
        cf_most = max(cf_most, chars)
        vis_here = 0
        for o, px in ent[8:]:
            if o in ("robocop", "enemy_st", "enemy_hi"):
                cf_char += 1
            elif px:
                cf_vis += 1
                vis_here += 1
            else:
                cf_invis += 1
        if vis_here and rc == 5 and vis_here == 1 and len(ent) == 9:
            cf_with4 += 1
    return dict(cf_with4=cf_with4, cf_char=cf_char, cf_vis=cf_vis, cf_invis=cf_invis, cf_most=cf_most, slots=slots, cut=cut, shot_hid=popcount(B(L["shot_hid"])), eb_on=eb_on, eb_out=eb_out,
                rc_cut=W(L["cut_mask"]), most=max((len(o) for o in per_line.values()), default=0),
                over=over, drops=dict(drops), share=dict(share), n_sh=n_sh, n_robo=n_robo)


def run(name: str, labs: Path, prefix: str, rambin: Path):
    L = labels(labs)
    bl, size = blocks(Path(prefix + "_ram.txt"))
    if bl[0][0] != "VARS":
        raise SystemExit(f"{prefix}_ram.txt: VARS is not the first block")
    base, vlen = bl[0][1], bl[0][2]
    st = [ln.split() for ln in Path(prefix + "_st.txt").read_text().splitlines() if ln and ln[0].isdigit()]
    data = rambin.read_bytes()
    n = len(data) // size
    if n != len(st):
        print(f"{name}: {n} ticks in the RAM trace, {len(st)} in _st.txt: the shorter is read", file=sys.stderr)
    by_map = defaultdict(lambda: defaultdict(float))
    for i in range(min(n, len(st))):
        mp = int(st[i][2])
        t = tick_state(data[i * size:i * size + vlen], L, base)
        a = by_map[mp]
        a["ticks"] += 1
        on = [s for s in t["slots"] if s["on"] and s["vis"]]
        for s in on:
            a[f"type_{s['type']:02x}"] += 1
            a[f"tcut_{s['type']:02x}"] += s["cut"] > 0
        a["enemy"] += bool(on)
        a["two"] += len(on) == 2
        a["shots_on"] += t["n_sh"] > 0
        a["bullets_on"] += t["eb_on"] > 0
        cut_n = sum(s["cut"] for s in t["slots"])
        a["cut"] += cut_n > 0
        a["cut_pairs"] += cut_n
        a["pairs"] += sum(s["m"] for s in on)
        a["shot_hid"] += t["shot_hid"] > 0
        a["eb_out"] += t["eb_out"] > 0
        a["rc_cut"] += t["rc_cut"] != 0
        a["over"] += t["over"] > 0
        a["most"] = max(a["most"], t["most"])
        a["cf_char"] += t["cf_char"] > 0
        a["cf_vis"] += t["cf_vis"] > 0
        a["cf_vis_only4"] += t["cf_vis"] > 0 and t["cf_with4"] > 0
        a["cf_invis"] += t["cf_invis"] > 0
        a["cf_most"] = max(a["cf_most"], t["cf_most"])
        for o, c in t["drops"].items():
            a["drop_" + o] += 1
        for o, c in t["share"].items():
            a["share_" + o] += 1
    return by_map


def show(title: str, by_map) -> None:
    print(f"== {title}")
    print("map ticks enemy two-enemies | pairs-cut ticks (share of enemy ticks) mean-cut/pairs | shots-left-out "
          "bullets-left-out RoboCop-cut | lines>8 ticks most | VDP-hidden rows by owner (ticks) | on cut bands (ticks)")
    for mp in sorted(by_map):
        a = by_map[mp]
        en = a["enemy"] or 1
        drops = " ".join(f"{o} {int(a['drop_' + o])}" for o in OWNERS if a.get("drop_" + o))
        share = " ".join(f"{o} {int(a['share_' + o])}" for o in OWNERS if a.get("share_" + o))
        cutm = a["cut_pairs"] / a["cut"] if a["cut"] else 0
        print(f"{mp} {int(a['ticks'])} {int(a['enemy'])} {int(a['two'])} | {int(a['cut'])} ({100 * a['cut'] / en:.1f} %)"
              f" {cutm:.2f}/{a['pairs'] / en:.2f} | {int(a['shot_hid'])} {int(a['eb_out'])} {int(a['rc_cut'])} | "
              f"{int(a['over'])} {int(a['most'])} | {drops or '-'} | {share or '-'}")
        print(f"    characters first: ticks with a character row past 8 {int(a['cf_char'])}, the characters' most on a "
              f"line {int(a['cf_most'])}; ticks with a shot or bullet losing a line of its pixels {int(a['cf_vis'])}, "
              f"losing only empty lines {int(a['cf_invis'])}; of those visible, ticks with a line RoboCop at 4 a line "
              f"would fit {int(a['cf_vis_only4'])}")
        types = sorted(k[5:] for k in a if k.startswith("type_"))
        print("    by type shown (ticks, with pairs cut): " + ", ".join(
            f"${t} {int(a['type_' + t])} ({int(a.get('tcut_' + t, 0))})" for t in types))


def main(argv: list[str]) -> int:
    argv = list(argv)
    if "--npz" in argv:                                         # the shots' and bullets' looks (robocop_spr.npz)
        i = argv.index("--npz")
        import numpy as np
        z = np.load(argv[i + 1])
        for k in range(18):
            a = z[f"shot{k}"]
            rows = set(int(r) for r in np.where((a > 0).any(1))[0])
            PIX[("s" if k < 5 else "b", k)] = rows
        argv = argv[:i] + argv[i + 2:]
    if len(argv) < 5 or (len(argv) - 1) % 4:
        print(__doc__.strip().splitlines()[-4], file=sys.stderr)
        return 2
    total = defaultdict(lambda: defaultdict(float))
    for k in range(1, len(argv), 4):
        name, labs, prefix, rambin = argv[k:k + 4]
        bm = run(name, Path(labs), prefix, Path(rambin))
        show(name, bm)
        for mp, a in bm.items():
            for key, val in a.items():
                total[mp][key] = max(total[mp][key], val) if key in ("most", "cf_most") else total[mp][key] + val
    show("all runs", total)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
