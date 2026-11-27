"""LOOK3's proof (look2_proof.py with B's EN2; args MAIN SP RUNDIR STEP OUT.png PAL PREFIX): each lab dump rendered by tools/msxscreen.py; the
trooper's option A pictures (3 frames x 2 facings, enemies2.npz looks under the dump's own palette) searched in it.
args: MAIN SP RUNDIR STEP"""
import subprocess, sys, json; from pathlib import Path
import numpy as np; from PIL import Image
R, SP, RUN, STEP = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4])
sys.path.insert(0, str(SP / 'rca-m6a5/tools')); from cf_colours import shown_rgb
Z = dict(np.load(SP / 'm6a5/bt/conv/m27/enemies2.npz')); first = [int(r[5]) for r in Z['types'] if r[0] == 8][0]
P4 = shown_rgb((SP / ('m6a5/bt/conv/m27/stage' + (sys.argv[6] if len(sys.argv) > 6 else '4') + '.pal')).read_bytes()).astype(np.int64)
T = {}
for f in (1, 2, 3):
    lk = Z[f'look{first + f - 1}'].astype(np.int64); T[(f, 'R')] = lk; T[(f, 'L')] = lk[:, ::-1]
out = SP / 'look3/r5'; out.mkdir(exist_ok=True)
res, found = [], {}
for vr in sorted(RUN.glob(sys.argv[7] + '*.vram'))[::STEP]:
    pre = vr.with_suffix(''); png = out / (pre.name + '.png')
    regs, pal = (pre.with_suffix('.regs')).read_text().strip(), (pre.with_suffix('.pal')).read_text().strip()
    if not png.exists():
        subprocess.run([sys.executable, str(R / 'tools/msxscreen.py'), str(vr), regs, pal, str(png)], check=True, capture_output=True)
    im = np.asarray(Image.open(png).convert('RGB')).astype(np.int64)
    if im.shape[1] >= 512: im = im[:, ::2]
    if im.shape[0] >= 400: im = im[::2]
    code = (im[..., 0] << 16) | (im[..., 1] << 8) | im[..., 2]
    pl = [int(v) for v in pal.split()]
    PD = np.array([((pl[2 * i] >> 4) * 255 // 7, (pl[2 * i + 1] & 7) * 255 // 7, (pl[2 * i] & 7) * 255 // 7) for i in range(16)], np.int64)
    pal_ok = bool((PD[1:] == P4[1:]).all())
    for key, lk in T.items():
        tc = (PD[lk, 0] << 16) | (PD[lk, 1] << 8) | PD[lk, 2]; ys, xs = np.nonzero(lk); n = len(ys); want = tc[ys, xs]
        freq = {c: int((code == c).sum()) for c in set(want.tolist())}
        order = sorted(range(n), key=lambda k: freq[want[k]])[:3]
        cand = set()
        for k in order:
            for py, px in np.argwhere(code == want[k]):
                cand.add((py - ys[k], px - xs[k]))
        cand = np.array(sorted(cand))       # (a picture partly past the screen's edge: its pixels on screen are compared)
        if not len(cand): continue
        yy, xx = cand[:, :1] + ys[None], cand[:, 1:] + xs[None]
        inb = (yy >= 0) & (yy < code.shape[0]) & (xx >= 0) & (xx < code.shape[1])
        got = (code[np.clip(yy, 0, code.shape[0] - 1), np.clip(xx, 0, code.shape[1] - 1)] == want[None]) & inb
        nin, cnt = inb.sum(1), got.sum(1); score = np.where(nin >= 0.5 * n, cnt - 4 * (nin - cnt), -10 ** 6); i = int(score.argmax())
        if nin[i] >= 0.5 * n and cnt[i] >= 0.6 * nin[i]:
            sel = inb[i]; n_in = int(nin[i])
            # the preview's own colours (the map's .pal under the default grade) at the same pixels
            pv = (P4[lk[ys, xs], 0] << 16) | (P4[lk[ys, xs], 1] << 8) | P4[lk[ys, xs], 2]
            same_pv = int((code[yy[i][sel], xx[i][sel]] == pv[sel]).sum())
            res.append(dict(dump=pre.name, frame=key[0], facing=key[1], match=int(cnt[i]), n=n_in, full=n, preview_equal=same_pv,
                            at=[int(cand[i, 1]), int(cand[i, 0])], pal_equal=pal_ok))
            if cnt[i] == n_in and (key not in found or n_in > found[key][4]): found[key] = (png, int(cand[i, 0]), int(cand[i, 1]), lk, n_in)
ex = [r for r in res if r['match'] == r['n']]
print(f"{len(res)} sightings >= 60 %, {len(ex)} exact; exact by frame/facing:",
      {f"{f}{d}": sum(1 for r in ex if (r['frame'], r['facing']) == (f, d)) for f in (1, 2, 3) for d in 'RL'})
print("not exact:", [(r['dump'], r['frame'], r['facing'], r['match'], r['n']) for r in res if r['match'] < r['n']][:12])
print("palette equal to the map's .pal graded at every sighting:", all(r['pal_equal'] for r in res), "; preview equal at exact:", all(r['preview_equal'] == r['n'] for r in ex))
(SP / ('look3/proof_' + sys.argv[7] + '.json')).write_text(json.dumps(res, indent=0))
tiles = []
for key, (png, oy, ox, lk, _n) in sorted(found.items()):
    im = np.asarray(Image.open(png).convert('RGB'))
    if im.shape[1] >= 512: im = im[:, ::2]
    if im.shape[0] >= 400: im = im[::2]
    im = np.pad(im, ((64, 64), (64, 64), (0, 0))); crop = im[oy + 64:oy + 64 + lk.shape[0], ox + 64:ox + 64 + lk.shape[1]].copy()
    pv = crop.copy(); m = lk > 0; pv[m] = P4[lk[m]]
    tiles.append(np.concatenate([crop, np.full((lk.shape[0], 4, 3), 255, np.uint8), pv.astype(np.uint8)], 1))
if tiles:
    h = max(t.shape[0] for t in tiles); sheet = np.concatenate([np.pad(t, ((0, h - t.shape[0]), (0, 8), (0, 0)), constant_values=255) for t in tiles], 1)
    Image.fromarray(sheet).resize((sheet.shape[1] * 3, sheet.shape[0] * 3), Image.NEAREST).save(sys.argv[5])
    print("proof sheet", sys.argv[5], [f"{k[0]}{k[1]} {v[0].name} at {v[2]},{v[1]}" for k, v in sorted(found.items())])
if tiles:       # (LOOK3) the whole screen of the dump with the most of him on it, at 3x, above the crops beside the preview
    key = max(found, key=lambda k: found[k][4]); png = found[key][0]
    full = Image.open(png).convert('RGB'); full = full.resize((full.width * 3 if full.width < 512 else full.width * 3 // 2, full.height * 3 if full.height < 400 else full.height * 3 // 2), Image.NEAREST)
    sh = Image.open(sys.argv[5]); W = max(full.width, sh.width)
    both = Image.new('RGB', (W, full.height + 12 + sh.height), (255, 255, 255)); both.paste(full, (0, 0)); both.paste(sh, (0, full.height + 12))
    both.save(sys.argv[5]); print("screen", png.name, "frame/facing", key)
