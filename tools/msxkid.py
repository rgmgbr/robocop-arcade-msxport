#!/usr/bin/env python3
"""(F12c1) Map 7's kidnapper $27 and the OMNI president $28 (docs/dossiers/F12_map7.md 4): their arcade frames as
obj_draw draws them ($27 in object palette 2, $28 in palette 5: tools/msxenemies.py picture), converted to maps
2-7's colours by the converters' rules, their ROM cost, and a preview beside MAME's frames.

- $27, a VDP actor as the $03 taker (tools/msxtaker.py): each arcade pen to its nearest entry of maps 2-7's allowed
  ones (msxtaker.colours: CIELAB, hue weighted, a lightness guard; palette 2 has no own map of its own), 4 bits a
  pixel, one facing stored (the other loaded mirrored): its cost is each frame's box, w/2 x h bytes, a set a bank.
- $28, hardware sprites as the enemies' (tools/msxenemies.py m27_converter, Converter.layout: 16 x 16 boxes, one
  colour a line or an OR pair, BOB_CAP a line): its cost is 48 bytes a box and 48 more for its pair (pattern 32,
  colours 16), one facing stored.
A frame that repeats another's pixels is counted once.

usage: msxkid.py <set .zip> <maincpu.bin> <map 7's pal.bin> <its palx.bin> <maps 2-7 .pal> <out dir> [<MAME snap .png>...] [--rom]
Writes <out>/kid27.png (each frame: the arcade's above the MSX's, x3; $28's with F12c1's face, then F12c2's; then
MAME's frames, x2) and prints the costs. (F12c2) $28's face: his light skin as the peach (tools/m27.py TYPE_PEN_AS)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msxenemies as me  # noqa: E402
import m27  # noqa: E402
import msxtaker as mt  # noqa: E402
from enemy_frames import frame_set  # noqa: E402
from levelmap import palette  # noqa: E402
from msxbike import shown_rgb, slabs_of  # noqa: E402
from robocop_frames import sprite_cells  # noqa: E402

DEATH27 = (5, 6, 7)              # $27's death set (I: his set has 7 records; 5-7 fall, 44, 28, 15 lines tall)
BANK_DATA = 8192 - 0x400         # a set's bank less its tables (msxtaker's layout)
BG = (24, 24, 40)
SKIN27 = (((4, 5), (9,)),           # his skin's light tan c38e5a and highlight ddb07b: the peach (the $03 taker's rule,
          ((1, 2, 3), (2, 13)))     # tools/msxtaker.py OWN: the plain nearest took the golden 916d24 for the tan, a
                                    # face darker than the arcade's); its shadows: the golden 916d24 or the dark 482424
# (F12c7) Option C, no scenery entry changed. The arcade palette is map 7's own capture (the Makefile passes
# build/mame/stagepal7: palette 2 there is his tan face 1-5, olive suit 6-10, grey gun 11/13/15, black hair 12 and red
# tie 14; stagepal2's palette 2 is greys, so before F12c7 he came out grey with a dark olive head). His face keeps the
# peach 9 (SKIN27: the nearest light warm entry, the lamps' cream); his suit's body takes the dark olive 14, and its
# shading the nearest grey.
SUIT27 = (7, 8, 9)               # the suit's body: 383811, 474722, 5a5a38 (L 23-37, about 14's 30)
SHADE27 = ((6, 10), (1, 5, 6, 7, 3))    # its shading, 222201 and 686847: the nearest of the greys


def frames(prog, cells, typ, opal):
    """[(frame, virtual pens, anchor x, anchor y)], facing left (+$14 1), each picture once."""
    out, seen = [], set()
    for k, at in enumerate(frame_set(prog, typ)):
        img, ax, ay = me.picture(prog, at, True, cells, opal)
        key = (img.shape, img.tobytes(), ax, ay)
        if key not in seen:
            seen.add(key)
            out.append((k + 1, img, ax, ay))
    return out

LIVE27 = (1, 2, 3, 4)            # (F12c4) $27's live set: his walk's frames 1-3 and action 8's frame 4
NPIC27 = 7                       # his pictures 1-7: frames 1-7


def rom27(prog, cells, best, out: Path) -> None:
    """(F12c4, --rom) $27's pictures for msx/bikevdp.asm's class $27, in msxtaker's layout (the $03 taker's machinery):
    the blob KD27 (kid.bin: a set a bank, the live set LIVE27 and the death set DEATH27; a table per facing at 8000h and
    8200h, the slabs' bytes from 8400h, packed in the taker's band of 48 lines), the left facing stored and the other
    loaded mirrored (each stored picture mirrored is the arcade's other facing pixel for pixel: checked), kid_tab.inc
    (kd_pics: per picture 1-7 and facing 2 x set + facing, width, height, anchor x and y) and kid.npz (each picture's
    entries and anchors, for tools/checkframe.py)."""
    recs = frame_set(prog, 0x27)
    pics = {}
    for k in LIVE27 + DEATH27:
        v, left, top = mt.arcade(prog, cells, recs[k - 1], mt.STORED, 2)
        vo, lo, to = mt.arcade(prog, cells, recs[k - 1], 1 - mt.STORED, 2)
        assert top == to and (vo[:, ::-1] == v).all(), f"$27 frame {k}: the other facing is not the mirror"
        # the tables' anchors are unsigned bytes: an anchor left of a picture (frame 6's stored, frame 4's mirrored)
        # gets transparent columns on that side, an even number (the slabs go by bytes)
        pl = (left + 1) // 2 * 2 if left > 0 else 0
        v = mt.even(np.pad(v, ((0, 0), (pl, 0))))
        left -= pl
        w = v.shape[1]
        ax_o = w - 2 - (-left)              # (the mirror about x + 0.5: obj_draw's flip)
        if ax_o < 0:
            v = np.pad(v, ((0, 0), (0, -ax_o + (-ax_o) % 2)))
            w = v.shape[1]
            ax_o = w - 2 - (-left)
        pr = w - vo.shape[1] - pl           # (the columns right of the stored picture: the mirror's left ones)
        assert -lo == ax_o - pr, f"$27 frame {k}: the mirrored anchor {-lo} against {ax_o}"
        ent = np.where(v > 0, best[np.maximum(v, 0)], 0).astype(np.uint8)
        pics[(k, mt.STORED)] = (ent, -left, -top)
        pics[(k, 1 - mt.STORED)] = (ent[:, ::-1].copy(), ax_o, -top)
    blob, set_of = bytearray(), {}
    for s, members in enumerate((LIVE27, DEATH27)):
        uniq = []
        for k in members:
            uniq += [(k, *sl) for sl in slabs_of(pics[(k, mt.STORED)][0])]
            set_of[k] = s
        place = mt.pack([(w, h) for _k, _r, h, _c, w in uniq])
        data = bytearray()
        for (k, r0, h, c0, w), (px, py) in zip(uniq, place):
            rows = pics[(k, mt.STORED)][0][r0:r0 + h, c0:c0 + w]
            data += bytes(((rows[:, 0::2] << 4) | rows[:, 1::2]).astype(np.uint8).ravel())
        bank = bytearray(mt.BANK)
        for fc in (0, 1):
            ents = []
            for (k, r0, h, c0, w), (px, py) in zip(uniq, place):
                if fc != mt.STORED:          # (a slab in the mirrored picture)
                    c0 = pics[(k, fc)][0].shape[1] - c0 - w
                ents.append((px, py, w, h, r0, k, c0))
            table = bytearray([s, mt.DATA & 255, mt.DATA >> 8, len(uniq) if fc != mt.STORED else 0, len(uniq),
                               len(ents)])
            for px, py, w, h, r0, k, c0 in ents:
                assert 0 <= c0 and c0 + w <= 255 and r0 + h <= 255
                table += bytes([px, py & 255, py >> 8, w, h, r0, k, c0])
            at = 0 if fc == 0 else mt.TAB1
            assert len(table) <= (mt.TAB1 if fc == 0 else mt.DATA - mt.TAB1), f"set {s}: a table of {len(table)} bytes"
            bank[at:at + len(table)] = table
        assert mt.DATA + len(data) <= mt.BANK, f"set {s}: {len(data)} bytes of slabs"
        bank[mt.DATA:mt.DATA + len(data)] = data
        blob += bank
        print(f"KD27 set {s}: {len(uniq)} slabs, {len(data)} bytes, band lines used "
              f"{max(py + h for (_k, _r, h, _c, _w), (_x, py) in zip(uniq, place))} of {mt.BAND_H}")
    # (R7) the last set's bank cut after its slabs, at a 2 KiB boundary: msx/bikevdp.asm reads a set's tables (below
    # mt.DATA) and its slabs only, and tools/mkrom.py tail_slots gives the rest to the tile strips (map 7's M7_ON 1
    # ROM: a strip bank less, as EN2's tail cut)
    end = mt.DATA + len(data)
    del blob[len(blob) - mt.BANK + -(-end // 2048) * 2048:]
    lines = ["; generated by tools/msxkid.py --rom: $27's VDP pictures (msx/bikevdp.asm's class $27, F12c4)",
             "kd_pics:                ; per picture 1-7 and facing 0-1: 2 x set + facing, width, height, anchor x and y"]
    npz, anchors = {}, []
    for p in range(1, NPIC27 + 1):
        for fc in (0, 1):
            ent, ax, ay = pics[(p, fc)]
            assert 0 <= ax <= 255 and 0 <= ay <= 255, f"$27 picture {p} facing {fc}: its anchor {ax}, {ay}"
            lines.append(f"        db {2 * set_of[p] + fc}, {ent.shape[1]}, {ent.shape[0]}, {ax}, {ay}"
                         f"   ; picture {p} facing {fc}")
            npz[f"p{p}_{fc}"] = ent
            npz[f"fl{p}_{fc}"] = ent > 0
            anchors.append([p, fc, ax, ay])
    out.mkdir(parents=True, exist_ok=True)
    (out / "kid.bin").write_bytes(bytes(blob))
    (out / "kid_tab.inc").write_text("\n".join(lines) + "\n")
    np.savez_compressed(out / "kid.npz", anchors=np.array(anchors), **npz)
    print(f"{out / 'kid.bin'}: {len(blob)} bytes, the blob KD27; kid_tab.inc, kid.npz")


def main(argv: list[str]) -> int:
    rom = "--rom" in argv
    argv = [a for a in argv if a != "--rom"]
    if len(argv) < 7:
        print(__doc__.strip().splitlines()[-2], file=sys.stderr)
        return 2
    cells = sprite_cells(Path(argv[1]))
    prog = Path(argv[2]).read_bytes()
    arc = palette(Path(argv[3]).read_bytes(), Path(argv[4]).read_bytes()).astype(np.int32)
    raw = Path(argv[5]).read_bytes()
    out = Path(argv[6])
    msx_rgb = np.clip(np.asarray(shown_rgb(raw)), 0, 255).astype(np.uint8)
    arc_rgb = np.clip(arc[256:512], 0, 255).astype(np.uint8)
    rows = []
    best = mt.colours(arc, raw)
    shown = np.asarray(shown_rgb(raw)).astype(np.float64)
    la, lt = mt.lab(arc[256:512].astype(np.float64)), mt.lab(shown)
    for pens, ents in SKIN27:
        for pen in pens:
            v = 16 * 2 + pen
            d = (((la[v][None, :] - lt[list(ents)]) ** 2) * mt.LAB_W).sum(-1)
            best[v] = ents[int(d.argmin())]
    for pen in SUIT27:
        best[16 * 2 + pen] = 14
    for pen in SHADE27[0]:
        v = 16 * 2 + pen
        d = (((la[v][None, :] - lt[list(SHADE27[1])]) ** 2) * mt.LAB_W).sum(-1)
        best[v] = SHADE27[1][int(d.argmin())]
    f27 = frames(prog, cells, 0x27, 2)
    if rom:
        rom27(prog, cells, best, out)
    live = death = 0
    pics = []
    for fr, img, ax, ay in f27:
        m = img > 0
        ys, xs = np.nonzero(m)
        w, h = int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)
        n = (w + 1) // 2 * h
        if fr in DEATH27:
            death += n
        else:
            live += n
        msx = np.where(m, best[img], 0)
        pics.append((f"f{fr}", img, msx, None))
        print(f"$27 frame {fr}: {w} x {h}, {int(m.sum())} px, {n} bytes; entries {sorted(set(msx[m].tolist()))}")
    print(f"$27: {len(f27)} pictures; live set {live} bytes, death set {death} bytes: "
          f"{-(-live // BANK_DATA) + -(-death // BANK_DATA)} banks (a set a bank, {BANK_DATA} bytes of slabs each)")
    rows.append(("$27, the kidnapper: VDP-drawn, every pen to its nearest allowed entry (map 7's arcade palette)", pics))
    def conv28(face: bool):
        """$28's Converter: with his face's hand map (tools/m27.py TYPE_PEN_AS, F12c2) or without it (F12c1's)."""
        saved = None if face else m27.TYPE_PEN_AS.pop(0x28, None)
        try:
            try:
                return me.m27_converter(Path(argv[1]), Path(argv[2]), Path(argv[3]), Path(argv[4]), Path(argv[5]), 0x28,
                                        ":5")[0]
            except SystemExit:
                return me.m27_converter(Path(argv[1]), Path(argv[2]), Path(argv[3]), Path(argv[4]), Path(argv[5]), 0x28)[0]
        finally:
            if saved is not None:
                m27.TYPE_PEN_AS[0x28] = saved

    def canvas(conv, img, ay, seen):
        lay = conv.layout(img, ay + 1)
        can = np.zeros((img.shape[0] + 32, img.shape[1] + 32), np.int32)
        b_n = p_n = 0
        for y, boxes in lay:
            for b in boxes:
                lk = b["look"] if b["has_b"] else b["look1"]
                for k in range(16):
                    for i in range(16):
                        if lk[k, i]:
                            can[y + 16 + k, b["x"] + 16 + i] = lk[k, i]
                        yy, xx = y + k, b["x"] + i
                        if seen is not None and 0 <= yy < img.shape[0] and 0 <= xx < img.shape[1] and img[yy, xx]:
                            seen[(int(img[yy, xx]), int(lk[k, i]))] = seen.get((int(img[yy, xx]), int(lk[k, i])), 0) + 1
                b_n += 1
                p_n += bool(b["has_b"])
        return can, lay, b_n, p_n

    conv0, conv = conv28(False), conv28(True)
    pics, nb, npair, seen28, seen0 = [], 0, 0, {}, {}
    for fr, img, ax, ay in frames(prog, cells, 0x28, 5):
        can0 = canvas(conv0, img, ay, seen0)[0]
        can, lay, b_n, p_n = canvas(conv, img, ay, seen28)
        nb, npair = nb + b_n, npair + p_n
        img2 = np.pad(img, 16)
        pics.append((f"f{fr}", img2, can0, can))
        print(f"$28 frame {fr}: {img.shape[1]} x {img.shape[0]}, {int((img > 0).sum())} px, {b_n} boxes, {p_n} pairs, "
              f"bands {[(y - ay - 1, len(bs)) for y, bs in lay]}")
    sh = np.asarray(shown_rgb(raw)).astype(int)
    for what, sn in (("F12c1's, before", seen0), ("F12c2's, after", seen28)):
        print(f"$28's pens -> entries ({what}): " + ", ".join("%02x%02x%02x>%02x%02x%02x %d" % (*arc[256 + v], *sh[e], n)
                                                              for (v, e), n in sorted(sn.items()) if n >= 8))
    cost = 48 * (nb + npair)
    print(f"$28: {len(pics)} pictures, {nb} boxes, {npair} pairs: {cost} bytes, {cost / 8192:.2f} banks")
    rows.append(("$28, the president: hardware sprites (16 x 16 boxes, one colour a line or an OR pair); "
                 "middle: F12c1's face, bottom: F12c2's (the peach by the lightness guard)", pics))
    S = 3
    blocks = []
    for title, ps in rows:
        hh = max(p[1].shape[0] for p in ps) * S
        ww = sum(p[1].shape[1] * S + 8 for p in ps)
        nr = 3 if any(p[3] is not None for p in ps) else 2
        im = Image.new("RGB", (max(ww, 900), nr * (hh + 12) + 16), BG)
        d = ImageDraw.Draw(im)
        d.text((4, 2), title + " (top: the arcade, below: the MSX)", fill=(255, 255, 255))
        x = 0
        for name, a, b, c in ps:
            ra = np.where((a > 0)[..., None], arc_rgb[a.astype(np.int64) % 256], np.array(BG, np.uint8))
            rb = np.where((b > 0)[..., None], msx_rgb[b.astype(np.int64) % 16], np.array(BG, np.uint8))
            rrs = [ra, rb]
            if c is not None:
                rrs.append(np.where((c > 0)[..., None], msx_rgb[c.astype(np.int64) % 16], np.array(BG, np.uint8)))
            for k, rr in enumerate(rrs):
                pi = Image.fromarray(rr.astype(np.uint8)).resize((rr.shape[1] * S, rr.shape[0] * S), Image.NEAREST)
                im.paste(pi, (x, 16 + k * (hh + 12)))
            d.text((x + 2, 16 + hh), name, fill=(255, 255, 0))
            x += a.shape[1] * S + 8
        blocks.append(im)
    for p in argv[7:]:
        sn = Image.open(p).convert("RGB")
        sn = sn.resize((sn.width * 2, sn.height * 2), Image.NEAREST)
        im = Image.new("RGB", (sn.width, sn.height + 16), BG)
        ImageDraw.Draw(im).text((4, 2), "MAME: " + Path(p).name, fill=(255, 255, 255))
        im.paste(sn, (0, 16))
        blocks.append(im)
    W = max(b.width for b in blocks)
    sheet = Image.new("RGB", (W, sum(b.height + 8 for b in blocks)), BG)
    y = 0
    for b in blocks:
        sheet.paste(b, (0, y))
        y += b.height + 8
    out.mkdir(parents=True, exist_ok=True)
    sheet.save(out / "kid27.png")
    print(f"{out / 'kid27.png'}: {sheet.width} x {sheet.height}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
