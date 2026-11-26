#!/usr/bin/env python3
"""prove.py DIR TAG LABELS CONV [cf|still]: M6c2d's tools for round 8's robots' pictures (msx/boss6.asm's job on the
V9958's ring), independent of tools/checkframe.py's code.

- `still` (the default): at every dump with no job under way (ex_job 0), each robot's picture drawn (tc_tile + 6 $2A's,
  + 12 $2C's) rendered piece by piece from B6A and B6C (conv/m27/boss6_cells.inc's tables, msx/boss6.asm's c6_gun_at)
  and compared with the ring in VRAM (map x -> page (x >> 8) & 1, x & 255; map line -> line & 255), box by box, on the
  pieces' opaque pixels ($2C drawn over $2A where they meet, as the model draws them).
- `cf`: checkframe's misses (TAG_dNNNN.cf, with CHECKFRAME_DUMP's TAG_dNNNN_cmp.npz) classed by where they lie in map
  coordinates: in $2A's or $2C's box drawn, in a dome robot's box (SB_D), elsewhere; and whether the model expects a
  robot's pixel there."""
import sys
from pathlib import Path
import numpy as np


def labels(p):
    d = {}
    for ln in Path(p).read_text().splitlines():
        t = ln.replace("\t", " ").split()
        if len(t) >= 3 and t[1] == "equ":
            d[t[0].rstrip(":")] = int(t[2].lstrip("$"), 16)
    return d


def tables(conv, src):
    tabs, cur = {}, None
    for ln in (conv / "m27" / "boss6_cells.inc").read_text().splitlines():
        s = ln.split(";")[0].strip()
        if s and not s.startswith(("db", "dw")) and ":" in s:
            cur = s.split(":")[0].strip()
            tabs[cur] = []
        elif s.startswith(("db", "dw")) and cur:
            tabs[cur] += [int(v, 0) for v in s[2:].split(",")]
    lines = src.read_text().splitlines()
    i = [k for k, s in enumerate(lines) if s.startswith("c6_gun_at:")][0]
    tabs["gun_at"] = [int(v, 0) for v in lines[i + 1].split(";")[0].strip()[2:].split(",")]
    assert len(tabs["gun_at"]) == 16 and len(tabs["b6c_tab"]) == 88 and len(tabs["b6a_sb"]) == 16
    return tabs


def img(blob, off, w, h, left):
    b = np.frombuffer(blob[off:off + w * h // 2], np.uint8).reshape(h, w // 2)
    a = np.empty((h, w), np.uint8)
    a[:, 0::2], a[:, 1::2] = b >> 4, b & 15
    return a[:, ::-1] if left else a


def s8(v):
    return v - 256 if v >= 128 else v


def pieces(T, blobs, r, x, y, pic, gun):
    """(name, x, y, image) of each piece, as msx/boss6.asm b6_pc places them"""
    k, f = (pic & 15) - 1, (pic >> 4) & 1
    out = []
    if r == 0:
        first, n = T["b6a_sb"][2 * k], T["b6a_sb"][2 * k + 1]
        st = T["b6a_st"]
        for s in range(first, first + n):
            w, h, dxr, dxl, dy, off = st[6 * s:6 * s + 6]
            out.append((f"strip {s}", x + s8(dxl if f else dxr), y + s8(dy), img(blobs[0], off, w, h, f)))
        return out
    ct = T["b6c_tab"]
    w, h, dx, dy = ct[4 * (k + 11 * f):4 * (k + 11 * f) + 4]
    out.append(("body", x + s8(dx), y + s8(dy), img(blobs[1], T["b6c_off"][k], w, h, f)))
    if gun:
        gx, gy = s8(T["gun_at"][2 * k]), s8(T["gun_at"][2 * k + 1])
        ax, ay = x + (-gx if f else gx), y + gy
        c = 7 + gun + 11 * f
        w, h, dx, dy = ct[4 * c:4 * c + 4]
        out.append(("gun", ax + s8(dx), ay + s8(dy), img(blobs[1], T["b6c_off"][7 + gun], w, h, f)))
    return out


def ring_px(vram, mx, ml):
    a = ((mx >> 8) & 1) * 0x8000 + (ml & 255) * 128 + (mx & 255) // 2
    v = vram[a]
    return (v >> 4) if mx % 2 == 0 else (v & 15)


def recs(rd, L):
    rb = lambda a: rd[a - 0xD000]
    rw = lambda a: rb(a) | rb(a + 1) << 8
    out = []
    for r in (0, 1):
        a0 = L["tc_tile"] + 6 + 6 * r
        out.append((rw(a0), rw(a0 + 2), rb(a0 + 4), rb(a0 + 5)))
    return out, rb(L["ex_job"]), rb(L["ED_PH"])


def main(argv):
    d, tag, L, conv = Path(argv[1]), argv[2], labels(argv[3]), Path(argv[4])
    mode = argv[5] if len(argv) > 5 else "still"
    T = tables(conv, Path(__file__).resolve().parents[2] / "msx" / "boss6.asm")
    blobs = {0: (conv / "m27" / "boss6a.bin").read_bytes(), 1: (conv / "m27" / "boss6c.bin").read_bytes()}
    dumps = sorted(d.glob(f"{tag}_d[0-9][0-9][0-9][0-9].ramd"))
    if mode == "still":
        nst = nbad = 0
        for p in dumps:
            rd = p.read_bytes()
            rr, ex, ph = recs(rd, L)
            if ph != 2 or ex or all(r[0] == 0xFFFF for r in rr):
                continue
            vram = p.with_suffix(".vram").read_bytes()
            layer = {}
            for r in (0, 1):
                x, y, pic, gun = rr[r]
                if x == 0xFFFF:
                    continue
                for nm, px, py, im in pieces(T, blobs, r, x, y, pic, gun):
                    ys, xs = np.nonzero(im)
                    for v, u in zip(ys, xs):
                        if 256 <= px + u < 768:
                            layer[(px + u - 256, py + v)] = (r, nm, im[v, u])
            per = {}
            for (mx, ml), (r, nm, c) in layer.items():
                k = (r, nm)
                n, m = per.get(k, (0, 0))
                per[k] = (n + 1, m + (ring_px(vram, mx, ml) == c))
            nst += 1
            bad = {k: v for k, v in per.items() if v[0] != v[1]}
            nbad += bool(bad)
            if bad or nst <= 3:
                print(f"{p.stem}: A {rr[0]} C {rr[1]}: " + ("every box exact" if not bad else "; ".join(
                    f"{'$2A' if k[0] == 0 else '$2C'} {k[1]} {v[1]}/{v[0]}" for k, v in sorted(bad.items()))) +
                    f" ({len(per)} boxes, {sum(v[0] for v in per.values())} opaque pixels)")
        print(f"stills: {nst}, with a box not exact: {nbad}")
        return 0
    # cf: the misses
    for p in dumps:
        cf = p.with_suffix(".cf")
        if not cf.exists() or "): exact" in cf.read_text():
            continue
        z = Path(str(p.with_suffix("")) + "_cmp.npz")
        rd, ram = p.read_bytes(), p.with_suffix(".ram").read_bytes()
        rr, ex, ph = recs(rd, L)
        rw = lambda a: ram[a - 0xE000] | ram[a - 0xE000 + 1] << 8
        cam, vy = rw(L["cam_x"]), rw(L["cam_y"]) - 256 + ram[L["st_viewy"] - 0xE000]
        line = f"{p.stem}: ex {ex} A {rr[0]} C {rr[1]} cam {cam} viewy {vy}"
        if not z.exists():
            print(line + " (no npz)")
            continue
        Z = np.load(z)
        ys, xs = np.nonzero(Z["bad"])
        mxs, mls = xs + cam, ys + vy
        boxes = []
        for r in (0, 1):
            x, y, pic, gun = rr[r]
            if x == 0xFFFF:
                continue
            ps = pieces(T, blobs, r, x, y, pic, gun)
            x0 = min(px for _, px, _, _ in ps) - 256
            y0 = min(py for _, _, py, _ in ps)
            x1 = max(px + im.shape[1] for _, px, _, im in ps) - 256
            y1 = max(py + im.shape[0] for _, _, py, im in ps)
            boxes.append(("$2A" if r == 0 else "$2C", x0, y0, x1, y1))
        vram = p.with_suffix(".vram").read_bytes()
        layer = {}                      # (map x, ring line) -> the robots' pixel the model draws there
        for r in (0, 1):
            x, y, pic, gun = rr[r]
            if x != 0xFFFF:
                for nm, px, py, im in pieces(T, blobs, r, x, y, pic, gun):
                    for v, u in zip(*np.nonzero(im)):
                        layer[(px + u - 256, (py + v) & 255)] = im[v, u]
        cls = {}
        for mx, ml in zip(mxs, mls):    # (a stage line is a world line mod 256 on the ring: checkframe's ring_line)
            k = "elsewhere"
            for nm, x0, y0, x1, y1 in boxes:
                if x0 <= mx < x1 and (ml - y0) % 256 < y1 - y0:
                    k = nm
                    break
            rob = layer.get((mx, ml & 255))
            k += " robot" if rob is not None else " tile"
            if rob is not None and ring_px(vram, mx, ml) != rob:
                k += "-notdrawn"
            cls[k] = cls.get(k, 0) + 1
        print(line + f" | {len(xs)} px, map x {mxs.min()}-{mxs.max()} lines {mls.min()}-{mls.max()} | " +
              " ".join(f"{k} {v}" for k, v in sorted(cls.items())) + " | boxes " +
              " ".join(f"{b[0]} {b[1]}-{b[3]}x{b[2]}-{b[4]}" for b in boxes))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
