"""LOOK1: RoboCop's side shot, honest previews.  The arcade's side shot, today's, the user's idea taken literally
(the up shot turned on its side, ONE sprite), and the variants that keep the up shot's look with 2 or 3 sprites
(each sprite one colour a line: sprite mode 2), over map 1's and map 2's scenery at 4x.

Every variant is a list of sprite blocks (pattern columns, one colour per map), built by this file's rules:
  * the colours are the up shot's own converted colours or white (entry 3, in both palettes);
  * the patterns are the same for every map (sprblob checks it): only the colour rows differ per map;
  * the metric is the weighted CIELAB distance to the arcade's own side cell $15E (msxlevel.LAB_W), and the share of
    pixels whose lightness moves more than 20 (the lightness guard).
Run from a tree that holds arcade/robocop.zip and build/{arcade,conv,level,mame} (git-ignored data):
  ~/.venvs/msxports/bin/python -I <this file> <out.png> <out.json>
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, 'tools')
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from levelmap import palette
from msxlevel import LAB_W, lab
from robocop_frames import sprite_cells

out_png, out_json = sys.argv[1], sys.argv[2]
cells = sprite_cells(Path('arcade/robocop.zip'))
arc1 = palette(Path('build/mame/frame/frame_pal.bin').read_bytes(), Path('build/mame/frame/frame_palx.bin').read_bytes()).astype(int)
arc2 = palette(Path('build/mame/stagepal2/frame_pal.bin').read_bytes(), Path('build/mame/stagepal2/frame_palx.bin').read_bytes()).astype(int)


def msxpal(f):
    raw = Path(f).read_bytes()
    return np.array([[((raw[2 * i] >> 4) & 7), (raw[2 * i + 1] & 7), (raw[2 * i] & 7)] for i in range(16)])


P = {'m1': msxpal('build/conv/stage1.pal'), 'm2': msxpal('build/conv/m27/pal2.pal')}
RGB = {k: v * 255 // 7 for k, v in P.items()}
LAB = {k: lab(v * 255.0 / 7) for k, v in P.items()}
Z = {'m1': np.load('build/conv/robocop_spr.npz'), 'm2': np.load('build/conv/m27/robocop_spr.npz')}
ARC = {'m1': arc1, 'm2': arc2}
ROW = (7, 8, 9)                                  # the shot's three sprite lines
WHITE = 3                                        # 555, entry 3 in both palettes


def dist(labs, a, b):
    return float(np.sqrt((((labs[a] - labs[b]) ** 2) * LAB_W).sum()))


def look_from_blocks(blocks, m):
    """blocks: (first col, past-last col, entry on map 1, entry on map 2); the sprites draw in list order, the
    first one on top (a lower sprite number wins); returns a 16x16 array of entries"""
    a = np.zeros((16, 16), np.uint8)
    for c0, c1, e1, e2 in reversed(blocks):
        a[ROW[0]:ROW[-1] + 1, c0:c1] = e1 if m == 'm1' else e2
    return a


def look_from_runs(runs):
    """runs from the tail (col 0) to the head: (n px, entry)"""
    a = np.zeros((16, 16), np.uint8)
    x = 0
    for n, e in runs:
        a[ROW[0]:ROW[-1] + 1, x:x + n] = e
        x += n
    return a


def up_runs(m):
    """the converted up shot (kind 2) read from its tail to its head, one entry a line"""
    col = [int(Z[m]['shot2'][y][8]) for y in range(16)][::-1]
    runs = []
    for e in col:
        if runs and runs[-1][1] == e:
            runs[-1][0] += 1
        else:
            runs.append([1, e])
    return [tuple(r) for r in runs]


# ---- the arcade's own side cell, right-aligned like the variants (head on col 15)
def arc_across(m):
    cell = cells[0x15E]
    ys, xs = np.nonzero(cell)
    sub = cell[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    out = np.zeros((16, 16), np.uint8)
    h, w = sub.shape
    out[ROW[1] - h // 2:ROW[1] - h // 2 + h, 16 - w:] = sub
    return out


def pens_rgb(pens, m, pal=4):
    return ARC[m][256 + pal * 16 + pens.astype(int)]


def score(look, m):
    """mean weighted CIELAB distance to the arcade's side cell over its pixels, and the share of pixels whose
    lightness moves more than 20; a pixel the variant leaves empty counts as a miss of 60"""
    arc = arc_across(m)
    arc_lab = lab(pens_rgb(arc, m).astype(float).reshape(-1, 3)).reshape(16, 16, 3)
    tot, n, bad = 0.0, 0, 0
    for y in range(16):
        for x in range(16):
            if arc[y, x]:
                n += 1
                e = look[y, x]
                if e == 0:
                    tot += 60.0
                    bad += 1
                else:
                    tot += float(np.sqrt((((arc_lab[y, x] - LAB[m][e]) ** 2) * LAB_W).sum()))
                    bad += abs(arc_lab[y, x][0] - LAB[m][e][0]) > 20
    return round(tot / n, 1), round(100.0 * bad / n)


def best_single(m, lo, hi):
    """the one entry that fits the up shot's run colours best on the span (the lightness guard)"""
    runs = up_runs(m)
    vals = []
    for n, e in runs:
        vals += [e] * n
    seg = [v for v in vals[lo:hi] if v != 1]
    cands = sorted(set(seg))

    def cost(c):
        return sum(dist(LAB[m], v, c) + (1000.0 if abs(LAB[m][v][0] - LAB[m][c][0]) > 20 else 0.0) for v in seg)
    return min(cands, key=cost)


# ---- the variants: (key, title, plain note, sprites a shot, sprites beside RoboCop, blocks or None)
# map 1 up shot tail->head: black x1, 210 x4, 500 x5, 430 x3, 555 x2, 443 x1 ; map 2: 211 x4, 421 x1, 500 x7, 421 x4
RED = (9, 11)
V = []
for m in ('m1', 'm2'):
    pass
single = {m: best_single(m, 0, 16) for m in ('m1', 'm2')}
variants = [
    ('today', 'TODAY (test 124)', "One sprite. A red bar with a light core row.", 1, "All 3 shots fit", None),
    ('literal', "YOUR IDEA, literally", "The up shot turned, ONE sprite: one colour a line, so the best colour is a flat red bar.", 1,
     "All 3 shots fit", [(0, 16, single['m1'], single['m2'])]),
    ('v2light', "2 sprites: red + light head", "Red body, light head (the up shot's own converted head colour).", 2,
     "2 shots fit (1 while he fires)", [(1, 10, 9, 11), (10, 16, 14, 12)]),
    ('v2white', "2 sprites: red + WHITE head", "Red body, white head: the up shot's white tip kept.", 2,
     "2 shots fit (1 while he fires)", [(1, 13, 9, 11), (13, 16, WHITE, WHITE)]),
    ('v3', "3 sprites: brown + red + white", "Brown tail, red body, white head.", 3,
     "1 shot fits", [(1, 5, 12, 13), (5, 13, 9, 11), (13, 16, WHITE, WHITE)]),
    ('v3or', "3 sprites, colours mixed (OR)", "Map 1 only: the orange band is red OR brown overlapped. On maps 2-7 it falls back to the plain 3-sprite look.",
     3, "1 shot fits", None),
    ('exact', "THE UP SHOT, exactly turned", "Every colour of the up shot kept, 6 sprites on map 1, 3 on maps 2-7: never fits beside him.", 6,
     "0 shots fit", None),
]


def build(key, blocks, m):
    if key == 'today':
        return Z[m]['shot0']
    if key == 'exact':
        a = look_from_runs(up_runs(m))
        a[a == 1] = 1
        return a
    if key == 'v3or':
        if m == 'm1':
            a = np.zeros((16, 16), np.uint8)
            # white head (cols 13-15), red body (cols 5-12), brown tail (cols 1-4) + brown overlap (10-12) with CC on
            for y in ROW:
                a[y, 1:5] = 12
                a[y, 5:10] = 9
                a[y, 10:13] = 9 | 12                # 430 on the overlap
                a[y, 13:16] = WHITE
            return a
        return look_from_blocks([(1, 5, 12, 13), (5, 13, 9, 11), (13, 16, WHITE, WHITE)], m)
    return look_from_blocks(blocks, m)


# ---- drawing helpers
def rgba(look, m):
    a = np.zeros(look.shape + (4,), np.uint8)
    mk = look > 0
    a[mk, :3] = RGB[m][look[mk].astype(int)]
    a[mk, 3] = 255
    return a


def rgba_arc(pens, m):
    a = np.zeros(pens.shape + (4,), np.uint8)
    mk = pens > 0
    a[mk, :3] = pens_rgb(pens[mk], m)
    a[mk, 3] = 255
    return a


def crop_box(a, pad=1):
    ys, xs = np.nonzero(a[:, :, 3])
    return a[max(ys.min() - pad, 0):ys.max() + 1 + pad, max(xs.min() - pad, 0):xs.max() + 1 + pad]


bg = {'a1': np.array(Image.open('build/level/stage1_joined.png').convert('RGB')),
      'm1': np.array(Image.open('build/conv/stage1.png').convert('RGB')),
      'a2': np.array(Image.open('build/level/stage2_joined.png').convert('RGB')),
      'm2': np.array(Image.open('build/conv/m27/stage2.png').convert('RGB'))}
POS = {'1': (300, 166), '2': (400, 120)}
CW, CH, ZM = 96, 28, 4


def over(bgi, spr_r, spr_l, pos):
    x0, y0 = min(pos[0], bgi.shape[1] - CW), min(pos[1], bgi.shape[0] - CH)
    crop = bgi[y0:y0 + CH, x0:x0 + CW].copy()
    for spr, dx in ((crop_box(spr_r, 0), 6), (crop_box(spr_l, 0), CW // 2 + 6)):
        h, w = spr.shape[:2]
        dy = CH // 2 - h // 2
        for y in range(h):
            for x in range(w):
                if spr[y, x, 3] and 0 <= dy + y < CH and 0 <= dx + x < CW:
                    crop[dy + y, dx + x] = spr[y, x, :3]
    return crop


def strip(parts):
    parts = [crop_box(p) for p in parts]
    h = max(p.shape[0] for p in parts)
    w = sum(p.shape[1] for p in parts) + 6 * (len(parts) - 1)
    a = np.zeros((h, w, 3), np.uint8)
    x = 0
    for p in parts:
        y = (h - p.shape[0]) // 2
        mk = p[:, :, 3] > 0
        a[y:y + p.shape[0], x:x + p.shape[1]][mk] = p[mk][:, :3]
        x += p.shape[1] + 6
    return a


mir = lambda a: a[:, ::-1]
report = {}
rows = []
# the arcade row
r1, r2 = rgba_arc(arc_across('m1'), 'm1'), rgba_arc(arc_across('m2'), 'm2')
up_arc = rgba_arc(cells[0x15F], 'm1')
rows.append(("THE ARCADE", "Its colour runs along the shot: dark tail, red, orange, white head.", '-', '-',
             strip([r1, mir(r1), up_arc]),
             over(bg['a1'], r1, mir(r1), POS['1']), over(bg['a2'], r2, mir(r2), POS['2'])))
for key, title, note, nspr, fit, blocks in variants:
    la, lb = build(key, blocks, 'm1'), build(key, blocks, 'm2')
    s1, s2 = score(la, 'm1'), score(lb, 'm2')
    report[key] = {'title': title, 'sprites_a_shot': nspr, 'beside_robocop': fit, 'dE_m1': s1[0], 'dL_bad_pct_m1': s1[1],
                   'dE_m2': s2[0], 'dL_bad_pct_m2': s2[1],
                   'rows_m1': {str(y): ''.join('.' if v == 0 else f'{v:x}' for v in la[y]) for y in ROW[1:2]},
                   'rows_m2': {str(y): ''.join('.' if v == 0 else f'{v:x}' for v in lb[y]) for y in ROW[1:2]}}
    a, b = rgba(la, 'm1'), rgba(lb, 'm2')
    up = rgba(Z['m1']['shot2'], 'm1')
    rows.append((title, note, f"{nspr}", fit, strip([a, mir(a), up]),
                 over(bg['m1'], a, mir(a), POS['1']), over(bg['m2'], b, mir(b), POS['2'])))

# ---- the picture
def font(size, bold=False):
    for f in (('/System/Library/Fonts/Supplemental/Arial Bold.ttf' if bold else '/System/Library/Fonts/Supplemental/Arial.ttf'),
              '/System/Library/Fonts/Helvetica.ttc', '/Library/Fonts/Arial.ttf'):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


F, FB, FS = font(17), font(19, True), font(15)
LW, DW = 330, max(r[4].shape[1] for r in rows) * ZM + 12
RH = 120 + 8
W = LW + DW + 2 * (CW * ZM + 8) + 8
HEAD = 78
img = Image.new('RGB', (W, HEAD + len(rows) * RH + 70), (38, 38, 42))
d = ImageDraw.Draw(img)
d.text((8, 6), "RoboCop's side shot, drawn 4 times bigger than on the screen", fill=(255, 255, 255), font=FB)
d.text((8, 32), "Left: the version and what it costs. Middle: the shot alone going right, going left, and the up shot it is turned from.",
       fill=(200, 200, 200), font=FS)
d.text((8, 52), "Right: over map 1's scenery (left picture) and over map 2's (right picture). A sprite can show only one colour on each line.",
       fill=(200, 200, 200), font=FS)


def wrap(text, width_px, fnt):
    lines, cur = [], ''
    for word in text.split():
        t = (cur + ' ' + word).strip()
        if d.textlength(t, font=fnt) > width_px and cur:
            lines.append(cur)
            cur = word
        else:
            cur = t
    lines.append(cur)
    return lines


for i, (title, note, nspr, fit, dk, c1, c2) in enumerate(rows):
    y = HEAD + i * RH
    d.line([(0, y - 4), (W, y - 4)], fill=(90, 90, 96))
    d.text((8, y + 2), title, fill=(255, 220, 120) if i in (0, 1) else (255, 255, 255), font=FB)
    yy = y + 26
    for line in wrap(note, LW - 16, FS):
        d.text((8, yy), line, fill=(205, 205, 205), font=FS)
        yy += 17
    if nspr != '-':
        d.text((8, yy), f"Sprites a shot: {nspr}.  {fit}.", fill=(150, 220, 150), font=FS)
    big = Image.fromarray(dk).resize((dk.shape[1] * ZM, dk.shape[0] * ZM), Image.NEAREST)
    bx = Image.new('RGB', (DW - 12, RH - 12), (0, 0, 0))
    bx.paste(big, (4, (RH - 12 - big.size[1]) // 2))
    img.paste(bx, (LW, y))
    for j, c in enumerate((c1, c2)):
        img.paste(Image.fromarray(c).resize((CW * ZM, CH * ZM), Image.NEAREST), (LW + DW + j * (CW * ZM + 8), y))
foot = HEAD + len(rows) * RH
d.text((8, foot + 2), "'Shots that fit' = beside RoboCop's own 4 sprites on those lines (5 while the gun flashes), at most 8 a line. "
       "A shot that does not fit is", fill=(200, 200, 200), font=FS)
d.text((8, foot + 22), "drawn by the VDP instead (item D), which costs time. Weapon 1 fires 3 shots at once, so it fills the budget faster.",
       fill=(200, 200, 200), font=FS)
img.save(out_png)
Path(out_json).write_text(json.dumps(report, indent=1))
print(img.size)
for k, v in report.items():
    print(k, v['sprites_a_shot'], 'dE m1 %s (%s%% dL>20)  m2 %s (%s%%)' % (v['dE_m1'], v['dL_bad_pct_m1'], v['dE_m2'], v['dL_bad_pct_m2']))
