"""LOOK2's previews and measures: the jet-pack trooper $08, the arcade beside today's MSX pictures and options A, B, C,
under map 4's and map 5's in-game palettes (conv/m27/stage4.pal, stage5.pal under the default grade: tools/cf_colours.py
shown_rgb, the mapping tools/msxscreen.py renders the game's dumps with). args: MAIN SP OUTDIR [footer.json]"""
import sys, json, textwrap; from pathlib import Path
R, SP, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
sys.path.insert(0, str(SP / 'rca-m6a5/tools'))
import numpy as np, m27, msxenemies as me
from cf_colours import shown_rgb
from msxlevel import lab
from PIL import Image, ImageDraw, ImageFont
A_ = lambda p: R / p; BT = SP / 'm6a5/bt'
conv, ctx = me.m27_converter(A_("arcade/robocop.zip"), A_("build/arcade/maincpu.bin"), A_("build/mame/stagepal2/frame_pal.bin"),
                             A_("build/mame/stagepal2/frame_palx.bin"), BT / 'conv/m27/pal2.pal', 8, "")
_c, base = me.base_converter(ctx['arc'], (BT / 'conv/m27/pal2.pal').read_bytes(), True, 'pal2')
arc = ctx['arc'].astype(np.float64)
Z0, Z1 = dict(np.load(SP / 'look2/en_0/enemies2.npz')), dict(np.load(SP / 'look2/en_1/enemies2.npz'))
first = [int(r[5]) for r in Z0['types'] if r[0] == 8][0]
PAL = {n: shown_rgb((BT / f'conv/m27/stage{n}.pal').read_bytes()).astype(np.int64) for n in (4, 5)}
W = np.asarray(getattr(me, 'LAB_W', (1.0, 1.0, 1.0)), np.float64)
def setup(guard):
    m27.GREY_GUARD = {0x08: (8.0, 12.0, 25.0)} if guard else {}
    conv.cap, conv.box_cap = me.BOB_CAP, 0
    me.type_distances(conv, base, 8, me.OBJ_PALETTE, False, True, None, False)
def build(img, ay, cap):
    conv.cap = cap; lay = conv.layout(img, ay + 1)
    look = np.zeros_like(img); per = np.zeros(img.shape[0], int)
    for y, boxes in lay:
        for b in boxes:
            for r in range(16):
                if 0 <= y + r < img.shape[0]: per[y + r] += 2 if b['has_b'] else 1
                for c in range(16):
                    yy, xx = y + r, b['x'] + c
                    if 0 <= yy < look.shape[0] and 0 <= xx < look.shape[1] and b['look'][r, c] and not look[yy, xx]:
                        look[yy, xx] = b['look'][r, c]
    return look.astype(np.int64), per, [(int(y), [(int(b['x']), bool(b['has_b'])) for b in bs]) for y, bs in lay]
F = {}
for k, at in enumerate(me.frame_set(ctx['prog'], 8)):
    img, ax, ay = me.picture(ctx['prog'], at, False, ctx['cells'], me.OBJ_PALETTE, None); F[k + 1] = (img.astype(np.int64), ax, ay)
setup(False); TD = {f: build(F[f][0], F[f][2], 3) for f in F}
setup(True); AA = {f: build(F[f][0], F[f][2], 3) for f in F}; BB = {f: build(F[f][0], F[f][2], 4) for f in F}
chk = dict(today=all(np.array_equal(TD[f][0], Z0[f'look{first + f - 1}']) for f in F), A=all(np.array_equal(AA[f][0], Z1[f'look{first + f - 1}']) for f in F))
def c_look(img, P):
    pens = np.unique(img[img > 0]); la_ = lab(arc[256 + pens]); lt_ = lab(P.astype(np.float64)); ok = [e for e in range(1, 15) if e not in (8, 10)]  # (not 0, 15 nor the map's own 8 and 10: map 4's 10 made the orange arms red)
    d = (((la_[:, None, :] - lt_[None, ok, :]) ** 2) * W).sum(-1)
    cp, ce = np.hypot(la_[:, 1], la_[:, 2]), np.hypot(lt_[ok, 1], lt_[ok, 2])
    d[np.ix_(cp < 8, ce >= 12)] *= 25; d[np.ix_(cp >= 20, ce < 10)] *= 4
    lut = np.zeros(1024, np.int64); lut[pens] = np.array(ok)[d.argmin(1)]
    return np.where(img > 0, lut[img], 0)
FACE = {1: (12, 21, 10, 22), 2: (2, 13, 16, 29), 3: (2, 11, 19, 29)}     # the head's box, rows y0-y1, x0-x1 (by eye: I)
LIGHT = {1: 12, 2: 12, 3: 11}                                              # the blue pens above this row are the pack's lights
def parts(img, f):
    v = np.where(img > 0, img - 192, 0); yy, xx = np.indices(img.shape)
    metal, blue, orange = np.isin(v, [9, 10, 11, 12, 14]), np.isin(v, [5, 6, 7, 8]), np.isin(v, [1, 2, 3, 4])
    y0, y1, x0, x1 = FACE[f]; head = (img > 0) & (yy >= y0) & (yy < y1) & (xx >= x0) & (xx < x1) & ~orange
    return {'jet pack (black, greys)': metal & (yy < 30) & ~head, 'lights (blue, red, white)': ((blue & (yy < LIGHT[f])) | np.isin(v, [13, 15])) & ~head,
            'head (helmet, goggles)': head, 'straps and arms (orange)': orange, 'suit (blue)': blue & (yy >= LIGHT[f]) & ~head,
            'boots (black, greys)': metal & (yy >= 30) & ~head}
def measure(looks, P):
    acc = {}
    for f in F:
        img, look = F[f][0], looks[f]
        for name, m in parts(img, f).items():
            sh = m & (look > 0); a = acc.setdefault(name, dict(n=0, a=[], b=[], e=[]))
            a['n'] += int(m.sum()); a['a'].append(lab(arc[256 + img[sh]])); a['b'].append(lab(P[look[sh]].astype(np.float64))); a['e'] += look[sh].tolist()
    out = {}
    for name, a in acc.items():
        la_, lb = np.concatenate(a['a']), np.concatenate(a['b']); de = np.sqrt(((la_ - lb) ** 2).sum(-1)); dl = lb[:, 0] - la_[:, 0]
        ca, cb = np.hypot(la_[:, 1], la_[:, 2]), np.hypot(lb[:, 1], lb[:, 2])
        dh = np.abs((np.degrees(np.arctan2(lb[:, 2], lb[:, 1])) - np.degrees(np.arctan2(la_[:, 2], la_[:, 1])) + 180) % 360 - 180)
        jump = ((ca >= 10) & (cb >= 10) & (dh > 45)) | ((ca < 8) & (cb >= 12)) | ((ca >= 20) & (cb < 8))
        u, c = np.unique(a['e'], return_counts=True); top = sorted(zip(c.tolist(), u.tolist()), reverse=True)[:4]
        out[name] = dict(px=a['n'], lost=a['n'] - len(de), dE=round(float(de.mean()), 1), dL=round(float(dl.mean()), 1),
                         dL20=round(100 * float((np.abs(dl) > 20).mean()), 1), hue=round(100 * float(jump.mean()), 1),
                         entries={int(e): round(100 * n / len(de)) for n, e in top})
    return out
CL = {n: {f: c_look(F[f][0], PAL[n]) for f in F} for n in (4, 5)}
OPT = {'today': {f: TD[f][0] for f in F}, 'A': {f: AA[f][0] for f in F}, 'B': {f: BB[f][0] for f in F}}
res = dict(check=chk, layouts={o: {f: d[f][2] for f in F} for o, d in (('today', TD), ('A', AA), ('B', BB))},
           per_line={o: {f: int(d[f][1].max()) for f in F} for o, d in (('today', TD), ('A', AA), ('B', BB))},
           lines4_B={f: int((BB[f][1] == 4).sum()) for f in F},
           C_entries={n: sorted({int(v) for f in F for v in np.unique(CL[n][f]) if v}) for n in (4, 5)},
           measures={n: {**{o: measure(OPT[o], PAL[n]) for o in OPT}, 'C': measure(CL[n], PAL[n])} for n in (4, 5)})
OUT.mkdir(parents=True, exist_ok=True); (OUT / 'look2_measures.json').write_text(json.dumps(res, indent=1))
print('check', chk, 'per line', res['per_line'], 'B lines at 4', res['lines4_B'], 'C entries', res['C_entries'])
for n in (4, 5):
    for o in ('today', 'A', 'B', 'C'):
        print(f'map {n} {o:5s}', '; '.join(f"{k.split(' (')[0]} dE {v['dE']} dL {v['dL']} |dL|>20 {v['dL20']}% hue {v['hue']}% lost {v['lost']} {v['entries']}" for k, v in res['measures'][n][o].items()))
BGc = (120, 124, 132)
def rgb(img, P=None):
    o = np.zeros(img.shape + (3,), np.uint8); o[:] = BGc; m = img > 0
    o[m] = np.clip(arc[256 + img[m]], 0, 255).astype(np.uint8) if P is None else P[img[m]].astype(np.uint8); return o
def sheet(path, maps, labels, title, sub, groups, foot, s=3):
    f1 = None                       # (a TrueType font: Pillow's default has no accented letters for the Portuguese labels)
    for fp in ('/System/Library/Fonts/Supplemental/Arial.ttf', '/Library/Fonts/Arial Unicode.ttf', '/System/Library/Fonts/Helvetica.ttc'):
        try: f1, f2 = ImageFont.truetype(fp, 26), ImageFont.truetype(fp, 20); break
        except Exception: pass
    if f1 is None: f1, f2 = ImageFont.load_default(size=26), ImageFont.load_default(size=20)
    LW, G, cw, ch = 330, 12, 32 * s, 48 * s
    gw = 3 * (cw + G) + 3 * (32 + 8) + 30
    Wd = LW + len(maps) * gw + 20; foot = [w for t in foot for w in textwrap.wrap(t, max(40, (Wd - 28) // 10))]
    H = 130 + 5 * (ch + 18) + 30 + 28 * len(foot)
    im = Image.new('RGB', (Wd, H), (40, 42, 48)); dr = ImageDraw.Draw(im)
    dr.text((14, 10), title, fill=(240, 240, 240), font=f1); dr.text((14, 46), sub, fill=(200, 200, 200), font=f2)
    for gi, n in enumerate(maps):
        x0 = LW + gi * gw; dr.text((x0, 86), groups[gi], fill=(255, 220, 120), font=f2)
        rows = [rgb(F[f][0]) for f in F], [rgb(OPT['today'][f], PAL[n]) for f in F], [rgb(OPT['A'][f], PAL[n]) for f in F], \
               [rgb(OPT['B'][f], PAL[n]) for f in F], [rgb(CL[n][f], PAL[n]) for f in F]
        for ri, row in enumerate(rows):
            y = 120 + ri * (ch + 18)
            if gi == 0: dr.text((14, y + ch // 2 - 12), labels[ri], fill=(240, 240, 240), font=f2)
            for fi, p in enumerate(row):
                im.paste(Image.fromarray(p).resize((cw, ch), Image.NEAREST), (x0 + fi * (cw + G), y))
                im.paste(Image.fromarray(p), (x0 + 3 * (cw + G) + fi * 40, y + ch - 48))
    for i, t in enumerate(foot): dr.text((14, H - 28 * len(foot) - 10 + 28 * i), t, fill=(230, 230, 230), font=f2)
    im.save(path); print(path, im.size)
foot = json.loads(Path(sys.argv[4]).read_text()) if len(sys.argv) > 4 else {'en': [], 'pt': []}
for n in (4, 5):
    sheet(OUT / f'look2_map{n}.png', (n,), ['arcade', 'today (MSX)', 'A: colours redone', 'B: a layer more', 'C: VDP, 16 colours'],
          f"ROBOCOP (Data East 1988), the jet-pack trooper $08: LOOK2 preview, map {n}'s in-game colours", 
          "MSX2 port preview, not final. Frames 1-3 (front, three quarters, side), 3x and 1x; the left facing is the mirror.",
          [f"map {n} ({'the junk yard' if n == 4 else 'OMNI HQ, the user’s mapa 7'})"], foot['en'])
sheet(OUT / 'look2_usuario.png', (4, 5), ['Arcade (original)', 'Hoje no MSX', 'A: mesmas sprites,\ncores refeitas', 'B: uma camada a mais\nna cabeça e no jato',
      'C: desenhado pelo VDP\nnas 16 cores do mapa'], 'ROBOCOP (Data East, 1988): o bandido voador com jato. Prévia, não é o jogo final.',
      'Porte MSX2 não oficial. Cores reais do jogo em cada mapa. 3x e 1x; virado para a esquerda = espelho.',
      ['Mapa 4 (ferro-velho)', 'Mapa 7 (sede da OMNI)'], foot['pt'])
