"""LOOK3: the converter's $08 pictures (both EN2s) against LOOK2's B preview (tools/look2/look2_preview.py's own
computation: GREY_GUARD on, conv.layout at cap 4), and every other picture against the baseline EN2."""
import sys, numpy as np
from pathlib import Path
SP, R = Path(sys.argv[1]), Path(sys.argv[2]); BT = SP / 'm6a5/bt'
sys.path.insert(0, str(SP / 'rca-m6a5/tools'))
import m27, msxenemies as me
conv, ctx = me.m27_converter(R / "arcade/robocop.zip", R / "build/arcade/maincpu.bin", R / "build/mame/stagepal2/frame_pal.bin",
                             R / "build/mame/stagepal2/frame_palx.bin", BT / 'conv/m27/pal2.pal', 8, "")
_c, base = me.base_converter(ctx['arc'], (BT / 'conv/m27/pal2.pal').read_bytes(), True, 'pal2')
m27.GREY_GUARD = {0x08: (8.0, 12.0, 25.0)}; conv.cap, conv.box_cap = me.BOB_CAP, 0
me.type_distances(conv, base, 8, me.OBJ_PALETTE, False, True, None, False)
def build(img, ay, cap):
    conv.cap = cap; lay = conv.layout(img, ay + 1); look = np.zeros_like(img)
    for y, boxes in lay:
        for b in boxes:
            for r in range(16):
                for c in range(16):
                    yy, xx = y + r, b['x'] + c
                    if 0 <= yy < look.shape[0] and 0 <= xx < look.shape[1] and b['look'][r, c] and not look[yy, xx]:
                        look[yy, xx] = b['look'][r, c]
    return look.astype(np.int64)
F = {}
for k, at in enumerate(me.frame_set(ctx['prog'], 8)):
    img, ax, ay = me.picture(ctx['prog'], at, False, ctx['cells'], me.OBJ_PALETTE, None); F[k + 1] = (img.astype(np.int64), ax, ay)
BB = {f: build(F[f][0], F[f][2], 4) for f in F}
for tag, new, old in (("shared", BT / 'conv/m27/enemies2.npz', SP / 'look3/en_base/enemies2.npz'),
                      ("m7", BT / 'conv/m27/m7/enemies2.npz', SP / 'look3/en_base/m7/enemies2.npz')):
    Z, O = np.load(new), np.load(old)
    rows = [r for r in Z['types'] if r[0] == 8]
    pids = set()
    for r in rows:
        first, n = int(r[5]), int(r[4])
        for f in range(1, n + 1):
            pid = first + f - 1; pids.add(pid); L = Z[f'look{pid}']; face = int(Z[f'face{pid}'])
            ok = L.shape == BB[f].shape and (L == BB[f]).all()
            okm = L.shape == BB[f].shape and (np.fliplr(L) == BB[f]).all()
            print(f"{tag}: $08 row {list(map(int, r[:4]))} frame {f} pid {pid} face {face}: equal to B {ok}, mirrored {okm};"
                  f" px {int((L > 0).sum())}; extra pairs {Z[f'extra{pid}'].tolist()} of {len(Z[f'a1pos{pid}'])}")
    looks = sorted(int(k[4:]) for k in Z.files if k.startswith('look'))
    same = sum(1 for p in looks if p not in pids and f'look{p}' in O.files and np.array_equal(Z[f'look{p}'], O[f'look{p}'])
               and np.array_equal(Z[f'a1{p}'], O[f'a1{p}']) and np.array_equal(Z[f'a1pos{p}'], O[f'a1pos{p}']))
    print(f"{tag}: {len(looks)} pictures, {len(looks) - len(pids)} not $08's, of them equal to the baseline: {same};"
          f" $08's pids {sorted(pids)}; extra lists elsewhere: {sum(1 for p in looks if p not in pids and len(Z[f'extra{p}']))}")
