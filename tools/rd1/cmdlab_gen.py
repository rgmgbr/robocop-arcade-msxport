#!/usr/bin/env python3
"""RD1 lab A: VDP command lists of the drawer candidates, timed on the Expert (openMSX, SCREEN 5,
display and sprites on). Writes cmdlab.asm (the routine and its table) and lists.txt (the lists' names
and their commands)."""
HMMM, LMMM_TIMP = 0xD0, 0x98
def cmd(kind, sx, sy, dx, dy, nx, ny):
    op = HMMM if kind == 'H' else LMMM_TIMP
    return [sx & 255, sx >> 8, sy & 255, sy >> 8, dx & 255, dx >> 8, dy & 255, dy >> 8,
            nx & 255, nx >> 8, ny & 255, ny >> 8, 0, 0, op]
# places (map 5's homes, F5_DESIGN 6.3): page shown 0, page built 1 (+256), scratch page 2 x 144-255
# of 672-767, cache x 64-143 of 688-767, slabs pages 0-1 lines 0-31, tile cells page 2 slots
SH, BU = 120, 376            # the box's line on the page shown / built
SC, CA, CW = (144, 672), (64, 688), (0, 768)
def pieces(dx, dy, flame=False):     # rbp0: 28x16 at (2,0) from (0,0); 32x16 at (0,16) from (0,16)
    p = [('L', 0, 0, dx + 2, dy, 28, 16), ('L', 0, 16, dx, dy + 16, 32, 16)]
    if flame:                      # a flame picture 32x48 behind (two pieces 32x24, I)
        p = [('L', 32, 0, dx, dy, 32, 24), ('L', 32, 24, dx, dy + 24, 32, 24)] + \
            [('L', 0, 0, dx + 2, dy + 16, 28, 16), ('L', 0, 16, dx, dy + 32, 32, 16)]
    return p
def copies(x, w, h=32):
    return [('H', SC[0], SC[1], x, BU, w, h), ('H', SC[0], SC[1], x, SH, w, h)]
def a_one(x, strip=False):         # (a): the bike's way, moving 2 px right
    c = [('H', x, SH, SC[0], SC[1], 2 if strip else 36, 32) if not strip else ('H', x + 34, SH, SC[0] + 34, SC[1], 2, 32),
         ('H', CA[0], CA[1], SC[0], SC[1], 32, 32),
         ('H', SC[0] + 2, SC[1], CA[0], CA[1], 32, 32)]
    return c + pieces(SC[0] + 2, SC[1]) + copies(x, 36)
def c_one(x):                      # (c): a clean window per robot, no save-under
    return [('H', CW[0], CW[1], SC[0], SC[1], 36, 32)] + pieces(SC[0] + 2, SC[1]) + copies(x, 36)
def b_one(x, rows=2):              # (b): the slab job, cells of 16 x 16 from the tile cache
    c = [('H', 16 * (s % 16), 512 + 16 * (s // 16), SC[0] + 16 * (s % 3), SC[1] + 16 * (s // 3), 16, 16)
         for s in range(3 * rows)]
    return c + pieces(SC[0] + 2, SC[1]) + copies(x, 36)
def still(x, flame=False):         # (a) or (c), the box unchanged (the pose or the flame changes)
    h = 48 if flame else 32
    return [('H', CA[0], CA[1] - (16 if flame else 0), SC[0], SC[1], 32, h)] + pieces(SC[0], SC[1], flame) + copies(x, 32, h)
L = []
L.append(('cal', [('H', 0, 600, 144, 672, 32, 32), ('H', 0, 600, 144, 672, 64, 32), ('H', 0, 600, 144, 672, 16, 16),
                  ('H', 0, 600, 144, 672, 2, 32), ('L', 0, 0, 144, 672, 32, 32), ('L', 0, 0, 144, 672, 32, 16),
                  ('L', 0, 0, 144, 672, 16, 16), ('H', 0, 600, 144, 672, 36, 48), ('H', 0, 100, 16, 356, 240, 16),
                  ('L', 0, 0, 144, 672, 64, 32)]))
L.append(('a1', a_one(100)))
L.append(('a1strip', a_one(100, True)))
L.append(('c1', c_one(100)))
L.append(('b1', b_one(100)))
L.append(('b1r3', b_one(100, 3)))
L.append(('a2', a_one(40) + a_one(160)))
L.append(('c2', c_one(40) + c_one(160)))
L.append(('b2', b_one(40) + b_one(160)))
# two robots that meet (boxes 30 px apart in x): (a) as one group (erase in reverse, draw in order), (c) one union
g = [('H', 80, SH, SC[0], SC[1], 68, 32), ('H', CA[0] + 32, CA[1], SC[0] + 32, SC[1], 32, 32),
     ('H', CA[0], CA[1], SC[0], SC[1], 32, 32), ('H', SC[0] + 2, SC[1], CA[0], CA[1], 32, 32)] + pieces(SC[0] + 2, SC[1]) + \
    [('H', SC[0] + 34, SC[1], CA[0] + 32, CA[1], 32, 32)] + pieces(SC[0] + 34, SC[1]) + copies(80, 68)
L.append(('a2meet', g))
L.append(('c2meet', [('H', CW[0], CW[1], SC[0], SC[1], 68, 32)] + pieces(SC[0] + 2, SC[1]) + pieces(SC[0] + 34, SC[1]) + copies(80, 68)))
L.append(('still', still(100)))
L.append(('flame', still(100, True)))
tab, names = [], []
for name, cl in L:
    for c in cl:
        tab.append(cmd(*c)); names.append((name, c))
with open('lists.txt', 'w') as f:
    for i, (n, c) in enumerate(names):
        f.write(f"{i} {n} {c[0]} {c[5]}x{c[6]} {c[5]*c[6]//2 if c[0]=='H' else c[5]*c[6]}\n")
asm = """        org 0A000h
start:  di
        ld hl,table
        ld de,{n}
loop:   push de
wce:    ld a,2
        out (99h),a
        ld a,8Fh
        out (99h),a
        in a,(99h)
        rrca
        jr c,wce
mark:   ld a,32
        out (99h),a
        ld a,91h
        out (99h),a
        ld bc,0F9Bh
        otir
issued: pop de
        dec de
        ld a,d
        or e
        jr nz,loop
wend:   ld a,2
        out (99h),a
        ld a,8Fh
        out (99h),a
        in a,(99h)
        rrca
        jr c,wend
done:   xor a
        out (99h),a
        ld a,8Fh
        out (99h),a
        ei
        ret
table:
""".format(n=len(tab))
for t in tab:
    asm += "        db " + ",".join(str(b) for b in t) + "\n"
open('cmdlab.asm', 'w').write(asm)
print(len(tab), 'commands')
