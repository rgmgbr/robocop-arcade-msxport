"""THUG1 previews and measures: per type the arcade at 100 %, today's 75 % (main's converter, EN2 npz) and the new 100 %
(THUG100=1's EN2 npz: the converter's real output), frames in the order the game plays them (tools/m27.py FREE_FULL
play); the colour changes between frames shown in a row (LOOK1's measure), sprites a line and a picture, dE76 and
|dL| > 20 against the arcade, the pixels left out. args: tree new.npz old.npz outdir metrics.json"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
R = Path(sys.argv[1]); sys.path.insert(0, str(R / "tools"))
import m27, freelay
import msxenemies as me
from msxlevel import lab
NEW, OLD = dict(np.load(sys.argv[2])), dict(np.load(sys.argv[3]))
outdir, mpath = Path(sys.argv[4]), Path(sys.argv[5])
A = lambda p: Path(R / p)
NAMES = {0x09: "the chainsaw thug $09", 0x0F: "the rifle sniper $0F", 0x29: "the man arrested at map 4's end $29"}
S, BG, FG = 3, (34, 36, 42), (235, 235, 235)
try:
    FONT, FONT2 = ImageFont.load_default(size=30), ImageFont.load_default(size=24)
except Exception:
    FONT = FONT2 = ImageFont.load_default()
def first(npz, typ):
    for row in npz["types"]:
        if int(row[0]) == typ and int(row[2]) == 0:
            return int(row[5]), int(row[7])
    raise SystemExit(f"type {typ:02x} not in the npz")
def coherence(pairs, P, L):
    per, tk, tc = [], 0, 0
    for a, b in pairs:
        (sa, ax_, ay_), (sb, bx_, by_) = P[a], P[b]
        H = max(ay_, by_) + max(sa.shape[0] - ay_, sb.shape[0] - by_); W = max(ax_, bx_) + max(sa.shape[1] - ax_, sb.shape[1] - bx_)
        def put(arr, axx, ayy):
            o = np.zeros((H, W), np.int32); y0, x0 = max(ay_, by_) - ayy, max(ax_, bx_) - axx
            o[y0:y0 + arr.shape[0], x0:x0 + arr.shape[1]] = arr; return o
        Aa, Bb, LA, LB = put(sa, ax_, ay_), put(sb, bx_, by_), put(L[a], ax_, ay_), put(L[b], bx_, by_)
        same = (Aa > 0) & (Aa == Bb) & (LA > 0) & (LB > 0); ch = same & (LA != LB)
        per.append((a, b, int(same.sum()), int(ch.sum()))); tk += int(same.sum()); tc += int(ch.sum())
    return per, tk, tc
metrics = {}
for typ in (0x09, 0x0F, 0x29):
    spec = m27.FREE_FULL[typ]
    conv, ctx = me.m27_converter(A("arcade/robocop.zip"), A("build/arcade/maincpu.bin"), A("build/mame/stagepal2/frame_pal.bin"),
                                 A("build/mame/stagepal2/frame_palx.bin"), A("build/conv/m27/pal2.pal"), typ, "")
    arc = ctx["arc"].astype(np.float64)
    _c2, base = me.base_converter(ctx["arc"], A("build/conv/m27/pal2.pal").read_bytes(), True)
    shown = base["shown"].astype(np.float64)
    k_arc = 255.0 if arc.max() <= 1.0001 else 1.0; k_msx = 255.0 if shown.max() <= 1.0001 else 1.0
    _t, opal, _p, face, _s, _o = me.en2_spec(ctx["prog"], f"{typ:02x}")
    fs = me.frame_set(ctx["prog"], typ)
    n0, sc0 = first(NEW, typ); o0, sc1 = first(OLD, typ)
    assert sc0 == 100 and sc1 == 75, (sc0, sc1)
    P100, P75, Ln, Lo = {}, {}, {}, {}
    for k, at in enumerate(fs):
        f = k + 1
        img, ax, ay = me.picture(ctx["prog"], at, bool(face), ctx["cells"], opal, None)
        P100[f] = (img, ax, ay); P75[f] = me.scaled(img, ax, ay, 0.75, ctx["arc"])
        Ln[f], Lo[f] = NEW[f"look{n0 + k}"].astype(np.int32), OLD[f"look{o0 + k}"].astype(np.int32)
        assert tuple(NEW[f"anchor{n0 + k}"]) == (ax, ay) and Ln[f].shape == img.shape
        assert tuple(OLD[f"anchor{o0 + k}"]) == P75[f][1:] and Lo[f].shape == P75[f][0].shape
    def de(P, L, fr):
        tot = dict(px=0, de=0.0, dl20=0)
        for f in fr:
            img, look = P[f][0], L[f]; both = (img > 0) & (look > 0)
            la = lab(arc[256 + img[both].astype(int)] * k_arc); lm = lab(shown[look[both]] * k_msx)
            tot["px"] += int(both.sum()); tot["de"] += float(np.sqrt(((la - lm) ** 2).sum(-1)).sum())
            tot["dl20"] += int((np.abs(la[:, 0] - lm[:, 0]) > 20).sum())
        return dict(dE76=round(tot["de"] / tot["px"], 1), dL20=round(100 * tot["dl20"] / tot["px"], 1))
    frames = sorted(P100)
    rel = spec["layouts"]
    per_frame = {}
    for f in frames:
        lines = {}
        for dx, dy, p in rel[f]:
            for r in range(16):
                lines[dy + r] = lines.get(dy + r, 0) + 1 + p
        per_frame[f] = dict(sprites=freelay.nspr(rel[f]), line=max(lines.values()),
                            lost=int(((P100[f][0] > 0) & (Ln[f] == 0)).sum()), px=int((P100[f][0] > 0).sum()))
    played = [f for sec in spec["play"] for f in sec]
    rows = list(spec["rows"])
    cn, co = coherence(rows, P100, Ln), coherence(rows, P75, Lo)
    m = dict(new=de(P100, Ln, played), today=de(P75, Lo, played), frames=per_frame,
             coherence_new=dict(kept=cn[1], changed=cn[2], pct=round(100 * cn[2] / max(1, cn[1]), 1), pairs=cn[0]),
             coherence_today=dict(kept=co[1], changed=co[2], pct=round(100 * co[2] / max(1, co[1]), 1), pairs=co[0]),
             nmax=max(v["sprites"] for v in per_frame.values()), most_a_line=max(v["line"] for v in per_frame.values()),
             lost={f: v["lost"] for f, v in per_frame.items() if v["lost"]})
    metrics[f"{typ:02x}"] = m
    # the picture
    def rgb_arc(img):
        o = np.zeros(img.shape + (3,), np.uint8); o[:] = BG; mm = img > 0
        o[mm] = np.clip(arc[256 + img[mm].astype(int)] * k_arc, 0, 255).astype(np.uint8); return o
    def rgb_msx(look):
        o = np.zeros(look.shape + (3,), np.uint8); o[:] = BG; mm = look > 0
        o[mm] = np.clip(shown[look[mm]] * k_msx, 0, 255).astype(np.uint8); return o
    def rgb_lost(img, look):
        o = rgb_arc(img).astype(np.float64); mm = img > 0
        g = o[mm].mean(-1, keepdims=True) * 0.45 + 20; o[mm] = g
        lost = mm & (look == 0); o[lost] = (255, 0, 255); return o.astype(np.uint8)
    secs = []
    for si, sec in enumerate(spec["play"]):
        cells = []
        for f in sec:
            (a1, ax, ay), (a2, bx, by) = P100[f], P75[f]
            L_, R_ = max(ax, bx), max(a1.shape[1] - ax, a2.shape[1] - bx); T_, B_ = max(ay, by), max(a1.shape[0] - ay, a2.shape[0] - by)
            cells.append((f, L_, R_, T_, B_))
        vers = [("arcade 100 %", lambda f: (rgb_arc(P100[f][0]), P100[f][1], P100[f][2])),
                ("today 75 %", lambda f: (rgb_msx(Lo[f]), P75[f][1], P75[f][2])),
                ("new 100 %", lambda f: (rgb_msx(Ln[f]), P100[f][1], P100[f][2]))]
        if any(per_frame[f]["lost"] for f in sec):
            vers.append(("left out", lambda f: (rgb_lost(P100[f][0], Ln[f]), P100[f][1], P100[f][2])))
        secs.append((si, sec, cells, vers))
    LW, GAP, TH = 230, 4 * S, 40
    width = LW + max(sum((c[1] + c[2]) * S + GAP for c in cells) for _si, _sec, cells, _v in secs) + 20
    width = max(width, 1500)        # (the text's room: narrow types)
    height = 220
    for _si, sec, cells, vers in secs:
        height += TH + len(vers) * (max(c[3] + c[4] for c in cells) * S + 10) + 2 * TH + 70
    im = Image.new("RGB", (width, height + 200), BG); dr = ImageDraw.Draw(im)
    dr.text((16, 12), f"ROBOCOP (Data East 1988), {NAMES[typ]}: THUG1 preview (MSX2 port, not final)", fill=FG, font=FONT)
    hdr = [f"3x; at most 3 sprites a line ({m['most_a_line']} here), {m['nmax']} a picture at most",
           f"dE76 today {m['today']['dE76']} -> new {m['new']['dE76']}; |dL| > 20: today {m['today']['dL20']} % -> new {m['new']['dL20']} %",
           f"colour changes between frames shown in a row: today {m['coherence_today']['pct']} % -> new {m['coherence_new']['pct']} %",
           "pixels left out (magenta): " + (", ".join(f"frame {f}: {v}" for f, v in m["lost"].items()) or "none"),
           "(a change: a pixel the arcade keeps from a frame to the next that changes colour on the MSX)"]
    for i_, t_ in enumerate(hdr):
        dr.text((16, 52 + 30 * i_), t_, fill=FG, font=FONT2)
    y = 220
    for si, sec, cells, vers in secs:
        secpairs = [p for p in cn[0] if p[0] in sec or p[1] in sec]
        kk = sum(p[2] for p in secpairs); cc = sum(p[3] for p in secpairs)
        ot = [p for p in co[0] if p[0] in sec or p[1] in sec]; ok_, oc = sum(p[2] for p in ot), sum(p[3] for p in ot)
        x = LW
        for f, L_, R_, T_, B_ in cells:
            dr.text((x, y), f"frame {f}", fill=FG, font=FONT2); x += (L_ + R_) * S + GAP
        y += TH
        hh = max(c[3] + c[4] for c in cells) * S
        for name, fn in vers:
            dr.text((12, y + hh // 2 - 14), name, fill=FG, font=FONT2)
            x = LW
            for f, L_, R_, T_, B_ in cells:
                pic, ax, ay = fn(f)
                big = Image.fromarray(pic).resize((pic.shape[1] * S, pic.shape[0] * S), Image.NEAREST)
                im.paste(big, (x + (L_ - ax) * S, y + (T_ - ay) * S))
                x += (L_ + R_) * S + GAP
            y += hh + 10
        x = LW
        for f, L_, R_, T_, B_ in cells:
            dr.text((x, y), f"{per_frame[f]['sprites']} spr", fill=FG, font=FONT2)
            dr.text((x, y + 26), f"{per_frame[f]['line']} a line", fill=FG, font=FONT2); x += (L_ + R_) * S + GAP
        y += 2 * TH
        dr.text((12, y), f"shown in a row here: today {oc} of {ok_} kept pixels change ({100 * oc / max(1, ok_):.1f} %), "
                         f"new {cc} of {kk} ({100 * cc / max(1, kk):.1f} %)" if secpairs else "no frames shown in a row measured here (order: I)",
                fill=FG, font=FONT2)
        print(f"  {typ:02x} section {sec}: today {oc}/{ok_}, new {cc}/{kk}")
        y += 70
    im = im.crop((0, 0, width, y + 10))
    outdir.mkdir(parents=True, exist_ok=True)
    im.save(outdir / f"thug_{typ:02x}.png")
    print(f"type {typ:02x}: {im.size[0]}x{im.size[1]} px; nmax {m['nmax']}, most a line {m['most_a_line']}, lost {m['lost']}, "
          f"dE76 {m['today']['dE76']} -> {m['new']['dE76']}, |dL|>20 {m['today']['dL20']} -> {m['new']['dL20']} %, "
          f"changes {m['coherence_today']['pct']} -> {m['coherence_new']['pct']} %")
mpath.write_text(json.dumps(metrics, indent=1))
