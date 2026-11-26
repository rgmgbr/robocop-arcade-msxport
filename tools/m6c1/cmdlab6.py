#!/usr/bin/env python3
"""M6c1's command lab: round 8's two robots ($2C v2, $2A v2) at 80 %, their candidate drawers' VDP command lists
timed in the game's own VDP state at the top floor (RD1's lab A method: commands back to back, each issued when
S#2's CE is 0; breakpoints log `machine_info time` at each issue and end; tools/m6c1/c1.tcl drives it).

gen BOSS6_NPZ BOSS6_CELLS_INC OUTDIR: writes OUTDIR/lab.bin (the routine at D000h and its table), lab_vram.tcl
    (the robots' real frames, map 6's own sets B6C and B6A at 80 %, into the lab's VRAM homes), lists.txt (each
    command: its list, kind, size, units) and unions.txt (every stride's union, both robots, both facings).
an LISTS LT OUT: each command's VDP time (its issue to the CE poll that found it ended) and the Z80's issue time,
    summed by list.
pre VRAM_BIN PAL_BIN REGS_BIN PNG: the arena plane (pages 0-1 side by side, 512 x 256) and the page shown, x2.
"""
import re
import struct
import sys

ORG = 0xD000
HMMM, LMMM = 0xD0, 0x90
TIMP, TOR, TNOT = 8, 10, 12
FEET_Y = 480 - 256                      # the ring's line of their feet (world y 480; map line & 255)
C6_GUN = [(28, -59), (28, -62), (28, -64), (28, -64)] * 2   # tools/gate/boss6lab.py: the gun's place by body


def cells_inc(path):
    t = open(path).read()
    def block(name):
        m = re.search(name + r":.*?\n((?:\s+d[bw] .*\n)+)", t)
        return [[int(v) for v in ln.split(None, 1)[1].split(",")] for ln in m.group(1).strip().splitlines()]
    tab = block("b6c_tab")
    sb = block("b6a_sb")
    raw = block("b6a_st")
    st = [raw[i] for i in range(0, len(raw), 2)]       # w, h, dx right, dx left, dy
    return tab, sb, st


def load(npz_path, inc_path):
    import numpy as np
    z = np.load(npz_path)
    tab, sb, st = cells_inc(inc_path)
    c2c = [[z[f"c2c_{f}_{k}"] for k in range(11)] for f in range(2)]
    c2a = [[z[f"c2a_{f}_{k}"] for k in range(8)] for f in range(2)]
    return c2c, c2a, z["anchors_2c"], z["anchors_2a"], tab, sb, st


def box_c(tab, f, k, fx):
    w, h, dx, dy = tab[11 * f + k]
    return (fx + dx, FEET_Y + dy, w, h)


def strips_a(sb, st, f, k, fx):
    first, n = sb[k]
    out = []
    for s in st[first:first + n]:
        w, h, dxr, dxl, dy = s
        out.append((fx + (dxr if f == 0 else dxl), FEET_Y + dy, w, h))
    return out


def bbox(rs):
    x0 = min(r[0] for r in rs); y0 = min(r[1] for r in rs)
    x1 = max(r[0] + r[2] for r in rs); y1 = max(r[1] + r[3] for r in rs)
    return x0, y0, x1 - x0, y1 - y0


def union(a, b):
    x0, y0, w, h = bbox([a, b])
    x1 = x0 + w
    x0 &= ~1
    x1 = (x1 + 1) & ~1
    return x0, y0, x1 - x0, h


def cmd(op, sx, sy, dx, dy, nx, ny, log=0):
    c = op | log
    return [sx & 255, sx >> 8, sy & 255, sy >> 8, dx & 255, dx >> 8, dy & 255, dy >> 8,
            nx & 255, nx >> 8, ny & 255, ny >> 8, 0, 0, c]


def ring(x, y):
    """the arena plane (V9958: pages 0-1 side by side) to VRAM x, line"""
    return (x & 255, y + (256 if x & 256 else 0))


def routine(n):
    poll = [0x3E, 0x02, 0xD3, 0x99, 0x3E, 0x8F, 0xD3, 0x99, 0xDB, 0x99, 0x0F, 0x38, 0xF3]
    code = [0xF3, 0x31, ORG & 255, ORG >> 8, 0x21, 0, 0, 0x11, n & 255, n >> 8, 0xD5] + poll + \
           [0x3E, 0x20, 0xD3, 0x99, 0x3E, 0x91, 0xD3, 0x99, 0x01, 0x9B, 0x0F, 0xED, 0xB3,
            0xD1, 0x1B, 0x7A, 0xB3, 0x20, 0xDF] + poll + \
           [0xAF, 0xD3, 0x99, 0x3E, 0x8F, 0xD3, 0x99, 0x18, 0xFE]
    assert code[0x0A] == 0xD5 and code[0x18] == 0x3E and code[0x25] == 0xD1 and code[0x38] == 0xAF
    tab = ORG + len(code)
    code[5], code[6] = tab & 255, tab >> 8
    return code, {"mark": ORG + 0x18, "issued": ORG + 0x25, "done": ORG + 0x38}


def gen(npz_path, inc_path, out):
    c2c, c2a, anc_c, anc_a, tab, sb, st = load(npz_path, inc_path)
    # every stride's union (right facing walks right, frame k -> k+1; left walks left), both robots
    rows, worst = [], {}
    for name in ("2C", "2A"):
        for f in range(2):
            for k in range(8):
                k2 = (k + 1) % 8
                fx = 160
                fx2 = fx + (16 if f == 0 else -16)
                if name == "2C":
                    a, b = box_c(tab, f, k, fx), box_c(tab, f, k2, fx2)
                else:
                    a, b = bbox(strips_a(sb, st, f, k, fx)), bbox(strips_a(sb, st, f, k2, fx2))
                u = union(a, b)
                rows.append(f"{name} facing {'RL'[f]} body {k + 1}->{k2 + 1}: union {u[2]} x {u[3]} = {u[2] * u[3] // 2} B")
                if u[2] * u[3] > worst.get(name, (0, None))[0]:
                    worst[name] = (u[2] * u[3], (f, k, k2))
    open(f"{out}/unions.txt", "w").write("\n".join(rows) + "\n")
    # the lab's homes (page 2 and 3's lines 512-802: the frozen game's tile cache and dome robots' shelves)
    S, C2C, C2A = (0, 512), (104, 512), (0, 612)
    GUN = [(208, 512), (208, 533), (208, 564)]
    SLOT = {"CA": (104, 612), "CB": (0, 712), "AA": (74, 712), "AB": (158, 712)}
    vram = []

    def put(pix, x0, y0):
        h, w = pix.shape
        for r in range(h):
            line = list(pix[r]) + ([0] if w & 1 else [])
            if x0 & 1:
                raise ValueError("odd home")
            bs = bytes((int(line[i]) << 4) | int(line[i + 1]) for i in range(0, len(line), 2))
            vram.append(((y0 + r) * 128 + x0 // 2, bs))

    # $2C: facing right, walking right, bodies 1 -> 2 (the lab's pair; worst union printed in unions.txt)
    fC, kC0, kC1 = 0, 0, 1
    put(c2c[fC][kC0], *SLOT["CA"]); put(c2c[fC][kC1], *SLOT["CB"])
    for g in range(3):
        put(c2c[fC][8 + g], *GUN[g])
    # $2A: facing left, walking left, bodies 1 -> 2
    fA, kA0, kA1 = 1, 0, 1
    put(c2a[fA][kA0], *SLOT["AA"]); put(c2a[fA][kA1], *SLOT["AB"])
    # places on the arena plane (ring x = world x - 256): $2C 351 -> 367, $2A 671 -> 655 (mid-walk)
    cx0, cx1, ax0, ax1 = 351 - 256, 367 - 256, 671 - 256, 655 - 256
    cbo, cbn = box_c(tab, fC, kC0, cx0), box_c(tab, fC, kC1, cx1)
    cu = union(cbo, cbn)
    abo, abn = bbox(strips_a(sb, st, fA, kA0, ax0)), bbox(strips_a(sb, st, fA, kA1, ax1))
    au = union(abo, abn)
    L = []

    def lst(name, cl):
        L.append((name, cl))

    def h_(s, d, w, h):
        return ("H", s[0], s[1], d[0], d[1], w, h, 0)

    def l_(s, d, w, h, log=TIMP):
        return ("L", s[0], s[1], d[0], d[1], w, h, log)

    def c_body(log, u, k, slot, fx, part=None):
        """$2C's body k (its slot) into the scratch at its place in union u (part: a rectangle to cut it to)"""
        bx, by, bw, bh = box_c(tab, fC, k, fx)
        sx, sy = slot
        x0, y0, x1, y1 = bx, by, bx + bw, by + bh
        if part:
            x0, y0 = max(x0, part[0]), max(y0, part[1])
            x1, y1 = min(x1, part[0] + part[2]), min(y1, part[1] + part[3])
        return l_((sx + x0 - bx, sy + y0 - by), (S[0] + x0 - u[0], S[1] + y0 - u[1]), x1 - x0, y1 - y0, log)

    def c_gun(log, u, k, g, fx):
        gx, gy = C6_GUN[k]
        w, h, dx, dy = tab[11 * fC + 8 + g]
        x, y = fx + gx + dx, FEET_Y + gy + dy
        return l_(GUN[g], (S[0] + x - u[0], S[1] + y - u[1]), w, h, log), (x, y, w, h)

    def a_strips(log, u, k, slot, fx):
        ax, ay = anc_a[fA][k]
        out = []
        for (x, y, w, h) in strips_a(sb, st, fA, k, fx):
            sx = slot[0] + x - (fx - ax)
            sy = slot[1] + y - (FEET_Y - ay)
            out.append(l_((sx, sy), (S[0] + x - u[0], S[1] + y - u[1]), w, h, log))
        return out

    def c_job(log2=None):
        cl = [h_(C2C, S, cu[2], cu[3])]
        for lg in ([TNOT, TOR] if log2 else [TIMP]):
            cl.append(c_body(lg, cu, kC1, SLOT["CB"], cx1))
        for lg in ([TNOT, TOR] if log2 else [TIMP]):
            cl.append(c_gun(lg, cu, kC1, 0, cx1)[0])
        return cl + [h_(S, ring(cu[0], cu[1]), cu[2], cu[3])]

    def a_job(log2=None):
        cl = [h_(C2A, S, au[2], au[3])]
        for lg in ([TNOT, TOR] if log2 else [TIMP]):
            cl += a_strips(lg, au, kA1, SLOT["AB"], ax1)
        return cl + [h_(S, ring(au[0], au[1]), au[2], au[3])]

    lst("setup", [h_(ring(cu[0], cu[1]), C2C, cu[2], cu[3]), h_(ring(au[0], au[1]), C2A, au[2], au[3])])
    lst("cal", [h_(C2C, S, 100, 95), l_(SLOT["CA"], S, 84, 84), h_((0, 720), S, 16, 16), h_((0, 720), S, 240, 16),
                l_(SLOT["AA"], S, 32, 8), h_(C2C, S, 2, 95), h_(C2C, S, 104, 32)])
    lst("c_flash", c_job(True))
    lst("a_flash", a_job(True))
    # the gun's change alone (gun 1 -> gun 2 on body 2, still): the guns' union, the body's part under it
    g1, g1b = c_gun(TIMP, cu, kC1, 0, cx1)
    g2, g2b = c_gun(TIMP, cu, kC1, 1, cx1)
    gu = union(g1b, g2b)
    lst("c_gun", [h_((C2C[0] + gu[0] - cu[0], C2C[1] + gu[1] - cu[1]), (S[0] + gu[0] - cu[0], S[1] + gu[1] - cu[1]), gu[2], gu[3]),
                  c_body(TIMP, cu, kC1, SLOT["CB"], cx1, gu), g2,
                  h_((S[0] + gu[0] - cu[0], S[1] + gu[1] - cu[1]), ring(gu[0], gu[1]), gu[2], gu[3])])
    lst("c_stride", c_job())
    lst("a_stride", a_job())
    lst("tear3", [h_((S[0], S[1] + y), ring(au[0], au[1] + y), au[2], min(32, au[3] - y)) for y in range(0, au[3], 32)])
    lst("both", c_job() + a_job())
    lst("copy_built", [h_(S, (0, 820), au[2], au[3])])
    lst("a_box", [l_(SLOT["AB"], S, c2a[fA][kA1].shape[1], c2a[fA][kA1].shape[0])])
    lst("cells42", [h_((16 * (i % 16), 720 + 16 * (i // 16)), (S[0] + 16 * (i % 6), S[1] + 16 * (i // 6)), 16, 16)
                    for i in range(42)])
    lst("build13", [h_((16, 34 + 16 * k), (0, 512 + 16 * k), 240, 16) for k in range(13)] +
        [h_((16 * k, 720), (240, 512 + 16 * k), 16, 16) for k in range(13)])
    flat, names = [], []
    for name, cl in L:
        for c in cl:
            op = HMMM if c[0] == "H" else LMMM
            flat.append(cmd(op, *c[1:7], log=c[7] if c[0] == "L" else 0))
            names.append((name, c))
    code, addr = routine(len(flat))
    blob = bytes(code) + bytes(b for c in flat for b in c)
    assert ORG + len(blob) < 0xE000
    open(f"{out}/lab.bin", "wb").write(blob)
    with open(f"{out}/lists.txt", "w") as f:
        for i, (n, c) in enumerate(names):
            u = c[5] * c[6] // 2 if c[0] == "H" else c[5] * c[6]
            f.write(f"{i} {n} {c[0]}{c[7]} {c[5]}x{c[6]} {u}\n")
    with open(f"{out}/lab_vram.tcl", "w") as f:
        for a, bs in vram:
            f.write(f"debug write_block VRAM {a} [binary format H* {bs.hex()}]\n")
        f.write(f"set ::c1_mark {addr['mark']}\nset ::c1_iss {addr['issued']}\nset ::c1_done {addr['done']}\n")
    print(f"{len(flat)} commands, {len(blob)} bytes; unions: $2C {cu[2]}x{cu[3]}, $2A {au[2]}x{au[3]}, gun {gu[2]}x{gu[3]}; "
          f"worst $2C {worst['2C']}, $2A {worst['2A']}")


def an(lists, lt, out):
    import collections
    names = [l.split() for l in open(lists)]
    ev = [l.split() for l in open(lt) if l[:1] in "mid"]
    m = [float(x[1]) for x in ev if x[0] == "m"]
    i = [float(x[1]) for x in ev if x[0] == "i"]
    d = [float(x[1]) for x in ev if x[0] == "d"][0]
    n = len(names)
    assert len(m) == n and len(i) == n, (len(m), len(i), n)
    ends = m[1:] + [d]
    vdp = [(ends[k] - i[k]) * 1e3 for k in range(n)]
    iss = [(i[k] - m[k]) * 1e6 for k in range(n)]
    res = [f"issue {min(iss):.1f}-{max(iss):.1f} us a command (mean {sum(iss) / n:.1f})"]
    lists_ = collections.OrderedDict()
    for k, (idx, ln, kind, size, units) in enumerate(names):
        lists_.setdefault(ln, []).append((kind, size, int(units), vdp[k]))
    for ln, cl in lists_.items():
        if ln == "cal":
            for kind, size, u, t in cl:
                res.append(f"  cal {kind} {size}: {u} {'B' if kind[0] == 'H' else 'px'} {t:.3f} ms = {t * 1e3 / u:.2f} us a unit")
            continue
        hb = sum(u for k, s, u, t in cl if k[0] == "H")
        lp = sum(u for k, s, u, t in cl if k[0] == "L")
        tot = sum(t for *_, t in cl)
        det = ", ".join(f"{k}{s} {t:.2f}" for k, s, u, t in cl) if len(cl) <= 8 else ""
        res.append(f"  {ln}: {len(cl)} commands, HMMM {hb} B, LMMM {lp} px: VDP {tot:.2f} ms; "
                   f"Z80 issuing {len(cl) * sum(iss) / n / 1e3:.2f} ms  {det}")
    open(out, "w").write("\n".join(res) + "\n")
    print("\n".join(res))


def pre(vram_p, pal_p, regs_p, png):
    from PIL import Image
    v = open(vram_p, "rb").read()
    p = open(pal_p, "rb").read()
    r = open(regs_p, "rb").read()
    pal = []
    for k in range(16):
        a, b = p[2 * k], p[2 * k + 1]
        pal.append(((a >> 4 & 7) * 255 // 7, (b & 7) * 255 // 7, (a & 7) * 255 // 7))
    def page(base_line, lines=256):
        im = Image.new("RGB", (256, lines))
        px = im.load()
        for y in range(lines):
            row = v[(base_line + y) * 128:(base_line + y) * 128 + 128]
            for xb, by in enumerate(row):
                px[2 * xb, y] = pal[by >> 4]
                px[2 * xb + 1, y] = pal[by & 15]
        return im
    plane = Image.new("RGB", (512, 256))
    plane.paste(page(0), (0, 0)); plane.paste(page(256), (256, 0))
    shown = page(256 * ((r[2] >> 5) & 3))
    out = Image.new("RGB", (512 * 2, 256 * 2 + 8 + 256 * 2), (40, 40, 40))
    out.paste(plane.resize((1024, 512), Image.NEAREST), (0, 0))
    out.paste(shown.resize((512, 512), Image.NEAREST), (0, 520))
    out.save(png)
    print(png, "R#2", r[2], "R#23", r[23], "R#25", r[25], "R#26", r[26], "R#27", r[27])


if __name__ == "__main__":
    {"gen": gen, "an": an, "pre": pre}[sys.argv[1]](*sys.argv[2:])
