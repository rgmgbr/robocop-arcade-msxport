"""BM2: how often the bombs' sprite looks would give way, from a tools/gate/tr.tcl trace (the RAM at each logic tick's
start: sat_buf holds the sprite rows of the picture before; the bombs' slots their state). A ball is 2 sprites a line
on lines y-8..y+7 (BOMB1's OR pair); a burst at 2/3 with 2 layers 4 a line on y-16..y+15 (poses 2-5) or 2 a line on
y-8..y+7 (poses 6-7; BOMB1's s23 boxes). Page line = map y mod 256, as msx/bullets.asm eb_place's sprites. A bomb
gives way when a line of it would hold more than 8 sprites; the characters' rows (n_en + n_robo, sat_buf's first) and
all rows are counted apart. usage: giveway.py OUT/TAG_ram.txt TRACE/TAG.ram ROM.labels"""
import re, sys
hdr, ram, labf = sys.argv[1:4]
lab = {}
for ln in open(labf):
    m = re.match(r'(\w+):\s+equ \$([0-9a-fA-F]+)', ln)
    if m: lab[m[1]] = int(m[2], 16)
blocks = [(int(a), int(n)) for ln in open(hdr) if not ln.startswith('#') for _, a, n in [ln.split()]]
rec = sum(n for _, n in blocks)
data = open(ram, 'rb').read()
def rd(fr, a, n=1):
    o = 0
    for b0, bn in blocks:
        if b0 <= a < b0 + bn: return fr[o + a - b0] if n == 1 else fr[o + a - b0] | fr[o + a - b0 + 1] << 8
        o += bn
    raise KeyError(hex(a))
T = lab['DBM_T']; SL = [lab['DBM_S%d' % k] for k in range(4)]
pats = {2: 8, 3: 8, 4: 8, 5: 7, 6: 3, 7: 2}
st = dict(ball=0, burst=0, ball_gw_all=0, ball_gw_chr=0, burst_gw_all=0, burst_gw_chr=0, flash_burst=0, pat_over8=0,
          pat_over14=0, pat_max=0, bombs_max=0, ticks=0)
for i in range(len(data) // rec):
    fr = data[i * rec:(i + 1) * rec]
    if rd(fr, lab['st_map']) != 5: continue
    st['ticks'] += 1
    rows = []
    for k in range(32):
        y = rd(fr, lab['sat_buf'] + 4 * k)
        if y in (208, 216): break
        rows.append(y)
    nchr = rd(fr, lab['n_en']) + rd(fr, lab['n_robo'])
    cnt_all = [0] * 256; cnt_chr = [0] * 256
    for k, y in enumerate(rows):
        for d in range(1, 17):
            cnt_all[(y + d) & 255] += 1
            if k < nchr: cnt_chr[(y + d) & 255] += 1
    live = []
    for a in SL:
        if rd(fr, a) != T: continue
        y = rd(fr, a + 6, 2); burst = rd(fr, a + 11) & 128; calls = rd(fr, a + 10)
        pose = (2 if calls <= 3 else min(7, 3 + (calls - 4) // 4)) if burst else None
        live.append((y, pose))
    st['bombs_max'] = max(st['bombs_max'], len(live))
    need = sum(pats[p] for p in {p for _, p in live if p}) + (4 if any(p is None for _, p in live) else 0)
    st['pat_max'] = max(st['pat_max'], need); st['pat_over8'] += need > 8; st['pat_over14'] += need > 14
    for y, pose in live:                                   # each bomb alone beside the rows (the others not added)
        if pose is None: lines, per, key = range(y - 8, y + 8), 2, 'ball'
        elif pose <= 5: lines, per, key = range(y - 16, y + 16), 4, 'burst'
        else: lines, per, key = range(y - 8, y + 8), 2, 'burst'
        st[key] += 1
        if key == 'burst' and rd(fr, lab['r_flash']): st['flash_burst'] += 1
        if max(cnt_all[l & 255] for l in lines) + per > 8: st[key + '_gw_all'] += 1
        if max(cnt_chr[l & 255] for l in lines) + per > 8: st[key + '_gw_chr'] += 1
pc = lambda a, b: f'{a} of {b} ({100 * a / b:.0f} %)' if b else '0 of 0'
print(f"{hdr.split('/')[-1][:-8]}: map 5 ticks {st['ticks']}, bombs at once max {st['bombs_max']}; "
      f"ball ticks {st['ball']}: gives way {pc(st['ball_gw_all'], st['ball'])} (characters alone {pc(st['ball_gw_chr'], st['ball'])}); "
      f"burst ticks {st['burst']}: gives way {pc(st['burst_gw_all'], st['burst'])} (characters alone {pc(st['burst_gw_chr'], st['burst'])}), "
      f"his gun flash in {pc(st['flash_burst'], st['burst'])}; (A)'s patterns at once max {st['pat_max']}, over 8 in {st['pat_over8']} ticks, over 14 in {st['pat_over14']}")
