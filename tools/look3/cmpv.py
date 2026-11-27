"""cmpv.py DUMPDIR A B: the dumps A_vNNNN and B_vNNNN (vr runs of main's and LOOK3's ROMs): VRAM, registers, palette."""
import sys, os
d, a, b = sys.argv[1:4]
ns = sorted(f[len(a) + 1:-5] for f in os.listdir(d) if f.startswith(a + "_v") and f.endswith(".vram"))
for n in ns:
    r = []
    for ext in ("vram", "regs", "pal"):
        pa, pb = os.path.join(d, f"{a}_{n}.{ext}"), os.path.join(d, f"{b}_{n}.{ext}")
        if not os.path.exists(pa):
            continue
        if not os.path.exists(pb):
            r.append(f"{ext} missing"); continue
        x, y = open(pa, "rb").read(), open(pb, "rb").read()
        r.append(f"{ext} " + ("same" if x == y else f"DIFF {sum(1 for p, q in zip(x, y) if p != q)} bytes"))
    print(f"{a} vs {b} {n}: " + ", ".join(r))
print(f"{a} vs {b}: {len(ns)} dumps")
