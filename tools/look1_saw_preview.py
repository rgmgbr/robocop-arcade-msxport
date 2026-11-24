"""LOOK1: the chainsaw thug ($09), honest previews at 3x: the arcade's frames at 100 %, today's (75 %) and the proposals,
the frames shown in a row side by side (walk $12124 and attack $12222: the sequences the engine plays) so that a colour
that changes between two frames shown in a row is visible; the suit's highlight (683800: orange 421 today, dark rust 211,
golden 321) on the same layouts; the metrics of each variant; the run-time cut check at each vertical offset.

Inputs are looks npz files (tools/look1_saw_eval steps: evalprop.py, cohpost.py of the study, kept in the scratch) with
look<f>, arc<f>, anchor<f>, lines<f> per frame f = 1..19.

usage: look1_saw_preview.py <tree> <out.png> <out.json> <mame.png> NAME=npz ... (first = today; second = 100 %: its arc<f> is the
       arcade reference; then the others)  [HL=<name>:<npz> highlights follow after the word HIGHLIGHT]
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

R = Path(sys.argv[1])
sys.path.insert(0, str(R / 'tools'))
import msxenemies as me
from levelmap import palette
from msxlevel import lab

out_png, out_json, mame = Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
args = sys.argv[5:]
hi_at = args.index('HIGHLIGHT') if 'HIGHLIGHT' in args else len(args)
var = [(a.split('=', 1)[0].replace('\\n', '\n'), np.load(a.split('=', 1)[1])) for a in args[:hi_at]]
hl = [(a.split('=', 1)[0].replace('\\n', '\n'), np.load(a.split('=', 1)[1])) for a in args[hi_at + 1:]]
ref = var[1][1]                                   # the 100 % set: its arc<f> are the arcade's own pictures
arc = palette((R / 'build/mame/stagepal2/frame_pal.bin').read_bytes(), (R / 'build/mame/stagepal2/frame_palx.bin').read_bytes())
conv, base = me.base_converter(arc, (R / 'build/conv/m27/pal2.pal').read_bytes(), True)
shown = base['shown'].astype(np.uint8)
S, BG = 3, (34, 30, 44)
FNT = lambda sz, b=False: ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial%s.ttf' % (' Bold' if b else ''), sz)
f15, f17, f20 = FNT(15), FNT(17), FNT(21, True)
WALK = [1, 2, 1, 3, 4, 3, 5, 6, 5, 7, 8, 7]                    # msx/far6.asm sw_wtab (each step 2 ticks)
ATTACK = [11, 12, 9, 10, 9, 10, 9, 10, 11, 12, 14, 13, 14, 13, 14, 13]   # sw_atab


def rgba(pic, is_arc):
    rgb = np.zeros(pic.shape + (3,), np.uint8)
    m = pic > 0
    rgb[m] = arc[256 + pic[m].astype(np.int32)] if is_arc else shown[pic[m]]
    im = Image.fromarray(np.dstack([rgb, np.where(m, 255, 0).astype(np.uint8)]), 'RGBA')
    return im.resize((im.width * S, im.height * S), Image.NEAREST)


def get(d, key, f):
    return d[f'{key}{f}'], [int(v) for v in d[f'anchor{f}']]


def put(arr, ax, ay, H, W, bx, by):
    o = np.zeros((H, W), np.int32)
    y0, x0 = by - ay, bx - ax
    o[y0:y0 + arr.shape[0], x0:x0 + arr.shape[1]] = arr
    return o


def changes(d, a, b):
    """pixels the arcade (at this set's own scale) keeps from frame a to b and how many of them the MSX recolours"""
    sa, (ax, ay) = get(d, 'arc', a)
    sb, (bx, by) = get(d, 'arc', b)
    la, _ = get(d, 'look', a)
    lb, _ = get(d, 'look', b)
    H = max(ay, by) + 1 + max(sa.shape[0] - ay, sb.shape[0] - by)
    W = max(ax, bx) + max(sa.shape[1] - ax, sb.shape[1] - bx) + 1
    ox, oy = max(ax, bx), max(ay, by)
    A, B = put(sa, ax, ay, H, W, ox, oy), put(sb, bx, by, H, W, ox, oy)
    LA, LB = put(la, ax, ay, H, W, ox, oy), put(lb, bx, by, H, W, ox, oy)
    same = (A > 0) & (A == B) & (LA > 0) & (LB > 0)
    return int(same.sum()), int((same & (LA != LB)).sum())


def hue(l):
    return np.degrees(np.arctan2(l[..., 2], l[..., 1]))


def metrics(d):
    px = de = dl20 = h45 = lost = arcpx = 0
    nspr, mx = [], 0
    for f in range(1, 20):
        look, _ = get(d, 'look', f)
        full, _ = get(d, 'arc', f)
        both = (look > 0) & (full > 0)
        la = lab(arc[256 + full[both].astype(int)].astype(np.float64))
        lm = lab(shown[look[both]].astype(np.float64))
        e = np.sqrt(((la - lm) ** 2).sum(-1))
        dl = np.abs(la[:, 0] - lm[:, 0])
        c1, c2 = np.hypot(la[:, 1], la[:, 2]), np.hypot(lm[:, 1], lm[:, 2])
        dh = np.abs((hue(la) - hue(lm) + 180) % 360 - 180)
        px += int(both.sum()); de += float(e.sum()); dl20 += int((dl > 20).sum())
        h45 += int(((dh > 45) & (c1 > 10) & (c2 > 10)).sum())
        lost += int(((full > 0) & (look == 0)).sum()); arcpx += int((full > 0).sum())
        ln = d[f'lines{f}']
        nspr.append(int(ln[:, 1].sum()) // 16)
        mx = max(mx, int(ln[:, 1].max()))
    out = {'dE76': round(de / px, 1), 'dL_over_20_pct': round(100 * dl20 / px, 1), 'hue_over_45_pct': round(100 * h45 / px, 1),
           'pixels_left_out': lost, 'arcade_pixels': arcpx, 'sprites_a_picture': [min(nspr), round(sum(nspr) / 19, 1), max(nspr)],
           'sprites_a_line_max': mx}
    for name, sq in (('walk', WALK), ('attack', ATTACK)):          # coherence weighted by how often each step is shown
        k = c = 0
        per = {}
        for a, b in zip(sq, sq[1:] + sq[:1]):
            if a != b:
                kk, cc = changes(d, a, b)
                k += kk; c += cc
                per[f'{a}>{b}'] = per.get(f'{a}>{b}', 0) + cc
        out[f'coherence_{name}_pct'] = round(100 * c / max(1, k), 1)
    pairs = sorted({tuple(sorted((a, b))) for sq in (WALK, ATTACK) for a, b in zip(sq, sq[1:] + sq[:1]) if a != b})
    kk = cc = 0
    for a, b in pairs:
        k, c = changes(d, a, b); kk += k; cc += c
    out['coherence_all_pairs_pct'] = round(100 * cc / kk, 1)
    h = []
    for f in (1, 2, 3):
        full, _ = get(d, 'arc', f)
        ys = np.nonzero((full > 0).any(1))[0]
        h.append(int(ys.max() - ys.min() + 1))
    out['walk_height_px'] = max(h)
    return out


report = {name: metrics(d) for name, d in var}
if hl:
    report['highlight'] = {name: metrics(d) for name, d in hl}

# ---- run-time cut check: RoboCop's sprites a line (180 compositions of robocop_spr.bin) against the thug's, at each offset
import os
data = Path(os.environ.get('ROBO_SPR_BIN', R / 'build/conv/robocop_spr.bin')).read_bytes()   # (RoboCop's compositions)
LOOK, B8 = 756, 8192


def rec(i):
    bank, off = struct.unpack_from('<BH', data, 3 * i)
    p = bank * B8 + off
    return [struct.unpack_from('<bbBHB', data, p + 2 + 6 * k)[0] for k in range(data[p])]


comps = {}
for legs in range(0x0A, 0x15):
    for t in range(9):
        for w in range(4):
            i = data[LOOK + ((legs - 0x0A) * 16 + t) * 4 + w]
            if i != 0xFF:
                comps[i] = rec(i)
robo = []
for i, dys in comps.items():
    robo.append({L: sum(1 for dy in dys if dy <= L < dy + 16) for L in range(-80, 40)})
cuts = {}
for name, d in var:
    row = {}
    for off_ in (0,):
        n = c = 0
        who = set()
        for f in range(1, 20):
            ln = {int(a): int(b) for a, b in d[f'lines{f}']}
            for j, r in enumerate(robo):
                n += 1
                if any(r.get(L - off_, 0) + v > 8 for L, v in ln.items()):
                    c += 1; who.add(j)
        row['same_ground_pairs_cut_pct'] = round(100 * c / n, 1)
        row['robocop_compositions_involved'] = len(who)
    n = c = 0
    for f in range(1, 20):
        ln = {int(a): int(b) for a, b in d[f'lines{f}']}
        for off_ in range(-60, 61):                              # RoboCop's anchor off_ lines below the thug's (jumps, ledges)
            for r in robo:
                n += 1
                c += any(r.get(L - off_, 0) + v > 8 for L, v in ln.items())
    row['any_offset_pct'] = round(100 * c / n, 1)
    cuts[name] = row
report['cuts'] = cuts
out_json.write_text(json.dumps(report, indent=1))


# ---- the picture
def ext(frames, sets):
    up = dn = ax_ = wr = 0
    for _n, d, key in sets:
        for f in frames:
            p, (ax, ay) = get(d, key, f)
            up, dn = max(up, ay + 1), max(dn, p.shape[0] - ay - 1)
            ax_, wr = max(ax_, ax), max(wr, p.shape[1] - ax)
    return up, dn, ax_, wr


def strip(dr, sheet, y, title, frames, rows, label_w, W, show_changes=True):
    """rows: (label, d, key, is_arc); the frames side by side on a common ground line"""
    up, dn, axm, wr = ext(frames, [(r[0], r[1], r[2]) for r in rows])
    cw = (axm + wr + 4) * S
    dr.text((16, y), title, font=f20, fill=(255, 230, 120))
    y += 30
    for j, f in enumerate(frames):
        dr.text((label_w + j * cw + 4, y), f'frame {f}', font=f15, fill=(255, 255, 160))
    y += 22
    for label, d, key, is_arc in rows:
        base_y = y + up * S
        dr.line([(label_w, base_y), (label_w + cw * len(frames), base_y)], fill=(70, 62, 62))
        for k, ln in enumerate(label.split('\n')):
            dr.text((12, y + 6 + 19 * k), ln, font=f17 if k == 0 else f15, fill=(255, 255, 255) if k == 0 else (200, 200, 200))
        for j, f in enumerate(frames):
            p, (ax, ay) = get(d, key, f)
            im = rgba(p, is_arc)
            sheet.paste(im, (label_w + j * cw + (axm - ax) * S + 2, base_y - ay * S), im)
            if not is_arc:
                ln = d[f'lines{f}']
                txt = f'{int(ln[:, 1].max())}/line {int(ln[:, 1].sum()) // 16} spr'
                if j and show_changes:
                    k_, c_ = changes(d, frames[j - 1], f) if frames[j - 1] != f else (0, 0)
                    txt += f'  {100 * c_ // max(1, k_)}% recoloured' if k_ else ''
                dr.text((label_w + j * cw + 4, base_y + dn * S + 4), txt, font=f15, fill=(215, 215, 215))
        y += (up + dn) * S + 30
    return y + 6


# the arcade's scene and the mock-ups: frame 11, the thrust, at the attack's distance (|dx| 38-41)
rc = np.load(R / 'build/conv/m27/robocop_spr.npz')
rlook, (rax, ray) = rc['look0'], rc['anchors'][0]
snap = Image.open(mame).convert('RGB').crop((96, 128, 236, 222))
snap = snap.resize((snap.width * S, snap.height * S), Image.NEAREST)


def mock(d, f, note):
    c = Image.new('RGBA', (110 * S, 94 * S), BG + (255,))
    base_y = 86
    r = rgba(rlook, False)
    rx = 18
    c.paste(r, ((rx - rax) * S, (base_y - ray) * S), r)
    p, (ax, ay) = get(d, 'look', f)
    p = p[:, ::-1]
    ax = p.shape[1] - 2 - ax
    im = rgba(p, False)
    c.paste(im, ((rx + 40 - ax) * S, (base_y - ay) * S), im)
    dr = ImageDraw.Draw(c)
    dr.line([(0, base_y * S), (c.width, base_y * S)], fill=(80, 70, 60))
    dr.text((6, 4), note, font=f15, fill=(255, 230, 120))
    return c


TITLE = "The chainsaw thug, 3 times bigger than on the screen"
rows_all = [('THE ARCADE\n100 % size', ref, 'arc', True)] + [(n, d, 'look', False) for n, d in var]
LW = 200
cwmax = max((ext([f], [(n, d, k) for n, d, k, _ in rows_all])[2] + ext([f], [(n, d, k) for n, d, k, _ in rows_all])[3] + 4) * S
            for f in range(1, 20) for _ in (0,))
W = LW + 8 * cwmax + 20
mocks = [mock(d, 11, n.split('\n')[0]) for n, d in var]
W = max(W, snap.width + sum(m.width + 10 for m in mocks) + 40)
H = 9000
sheet = Image.new('RGB', (W, H), BG)
dr = ImageDraw.Draw(sheet)
dr.text((16, 8), TITLE, font=f20, fill=(255, 255, 255))
dr.text((16, 38), 'Top: the attack at 40 pixels from RoboCop. Then the frames in the order the game plays them: look at what changes colour from one '
        'picture to the next.', font=f15, fill=(205, 205, 205))
dr.text((16, 58), 'Under each MSX picture: sprites on its busiest line / sprites in the picture, and how many of the pixels the arcade keeps are '
        'recoloured since the picture before.', font=f15, fill=(205, 205, 205))
y = 86
dr.text((16, y), 'the arcade (frame 11)', font=f15, fill=(255, 230, 120))
sheet.paste(snap, (16, y + 20))
x = 16 + snap.width + 14
for m in mocks:
    sheet.paste(m, (x, y + 20)); x += m.width + 10
y += 20 + max(snap.height, 94 * S) + 24
rowsW = [(n, d, 'look', False) for n, d in var]
r_arc = [('THE ARCADE\n100 %', ref, 'arc', True)]
y = strip(dr, sheet, y, 'WALKING (frames as the game plays them: 1 2 1 3 4 3 5 6)', [1, 2, 1, 3, 4, 3, 5, 6], r_arc + rowsW, LW, W)
y = strip(dr, sheet, y, 'ATTACKING, part 1 (the thrust 11 12, then the raised saw 9 10)', [11, 12, 9, 10, 9, 10], r_arc + rowsW, LW, W)
y = strip(dr, sheet, y, 'ATTACKING, part 2 (12, then the low sweep 14 13 14 13)', [12, 14, 13, 14, 13, 14], r_arc + rowsW, LW, W)
y = strip(dr, sheet, y, 'FALLING, LYING AND THE LEAP (frames 15 to 19)', [15, 16, 17, 18, 19], r_arc + rowsW, LW, W)
if hl:
    hrows = [('THE ARCADE\n100 %', ref, 'arc', True)] + [(n, d, 'look', False) for n, d in hl]
    y = strip(dr, sheet, y, "THE SUIT'S HIGHLIGHT (the arcade's dark rust 683800): orange 421 as today, or darker rust 211, or golden 321. Same layout.",
              [1, 3, 11, 13], hrows, LW, W, show_changes=False)
sheet.crop((0, 0, W, y + 10)).save(out_png)
print(out_png, W, y + 10)
print(json.dumps({k: v for k, v in report.items() if k != 'highlight'}, indent=1))
