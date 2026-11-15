#!/usr/bin/env python3
"""The characters-first study (cf1): the layers and colours the conversions lose, measured on the real
converters (tools/msxenemies.py, tools/msxsprites.py) run into a build tree of the study's own.

- capture: runs a converter's main() with its own arguments and keeps, for every picture, the arcade's
  pens, the MSX look (palette indices) and its sprites and pairs (the records' tails), with the arcade's
  palette and the stage palette as the screen shows it (the default colour grade; a .show.pal's entries
  as shown). Options for the study's variants, applied before main() runs (nothing in the converters
  changes): --cap N (the enemies' BOB_CAP or RoboCop's CAP), --nohand (no hand maps: the stage 1
  MATCH_AS tables name entries of stage 1's own palette), and -O (python's) to pass the converters'
  asserts on the sprite counts when the cap is lifted. Writes CAPTURE.pkl.
      cf_colours.py capture enemies|robocop CAPTURE.pkl [--cap N] [--nohand] -- <the converter's arguments>
- report: per type (RoboCop: per composition kind), the CIELAB dE76 of each pixel between the arcade's
  colour and the MSX's as shown: the mean, the share over 15 and over 25; sprites and pairs a picture;
  with a second capture, the same pictures' pairs and dE there (the cap's loss); and the arcade colours
  with no entry within 15 (their share of the type's pixels, the nearest entry and its distance).
      cf_colours.py report CAPTURE.pkl [OTHER.pkl] [--types]
"""
from __future__ import annotations

import pickle
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msxlevel import lab  # noqa: E402
from msxgrade import DEFAULT as GRADE_DEFAULT, grade_pal  # noqa: E402


def shown_rgb(raw: bytes, show: bytes | None = None) -> np.ndarray:
    """16 entries as the screen shows them (default grade), 8-bit RGB."""
    if show is not None:
        raw = show
    g = grade_pal(raw, GRADE_DEFAULT)
    return (np.array([((g[2 * i] >> 4) & 7, g[2 * i + 1] & 7, g[2 * i] & 7) for i in range(16)]) * 255 // 7).astype(np.uint8)


def capture(kind: str, out: Path, cap: int | None, nohand: bool, args: list[str]) -> None:
    got = {}
    if kind == "enemies":
        import msxenemies as me
        if cap is not None:
            me.BOB_CAP = cap
        if nohand:
            me.MATCH_AS, me.MATCH_AS_PAL = {}, {}
        for name in ("write_en2", "write_ene"):
            real = getattr(me, name)

            def grab(*a, _real=real, **k):
                f = sys._getframe(1).f_locals
                got.update(items=[(n, img.copy(), look.copy(), ax, ay, nn) for n, img, look, ax, ay, nn in f["sheet_items"]],
                           tails=[len(t) for _, t in f["records"]], arc=f["arc"].copy(), raw=bytes(f["raw"]),
                           records=list(f["records"]), pool=list(f["entries"]))
                try:
                    return _real(*a, **k)
                except SystemExit as e:             # (a lifted cap's blob does not fit its slots: not needed)
                    print(f"{name}: {e} (not written)")
            setattr(me, name, grab)
        rc = me.main(["msxenemies.py"] + args)
    else:
        import msxsprites as ms
        if cap is not None:
            ms.Converter.__init__.__defaults__ = (cap,)
        real_np = ms.np

        class NP:                               # numpy, with savez_compressed taking main()'s locals first
            def __getattr__(self, k):
                return getattr(real_np, k)

            def savez_compressed(self, path, **kw):
                f = sys._getframe(1).f_locals
                items = []
                for c in f["comps"]:
                    tail = sum(1 for _, bs in c["lay"] for b in bs if b.get("has_b"))
                    nspr = sum(len(bs) + sum(1 for b in bs if b.get("has_b")) for _, bs in c["lay"])
                    items.append((str(c["key"]), c["img"].copy(), c["msx"].copy(), c["ax"], c["ay"], nspr))
                    got.setdefault("tails", []).append(tail)
                got.update(items=items, arc=f["arc"].copy(), raw=bytes(f["raw"]), records=list(f["records"]),
                           pool=list(f["entries"]), comp_keys=[c["key"] for c in f["comps"]],
                           shots48=[bytes(f["head"][f["shots_at"] + 48 * k:f["shots_at"] + 48 * k + 48]) for k in range(18)],
                           shot_cells={code: f["cells"][code].copy() for code, *_ in ms.SHOTS + ms.EBULLETS})
                return real_np.savez_compressed(path, **kw)
        ms.np = NP()
        rc = ms.main(["msxsprites.py"] + args)
    if rc:
        raise SystemExit(f"the converter stopped ({rc})")
    pal_path = Path(args[4])
    show = pal_path.with_suffix(".show.pal")
    got["shown"] = shown_rgb(got["raw"], show.read_bytes() if show.exists() else None)
    got["kind"] = kind
    out.write_bytes(pickle.dumps(got))
    print(f"{out}: {len(got['items'])} pictures captured")


def type_of(name: str, kind: str) -> str:
    if kind == "robocop":
        return name.split(",")[0].strip("('\" ")       # pose / flash / body
    return name.split(".")[0]


GRID_DE = None


def stats(cap: dict, which=None):
    """Per type: pixels, dE sum, over 15, over 25, sprites, pairs, pictures; the arcade colours' misses."""
    global GRID_DE
    arc, shown = cap["arc"], cap["shown"]
    la_pen = lab(arc[256:512].astype(np.float64))
    grid = np.array([(r, g, b) for r in range(8) for g in range(8) for b in range(8)])
    shown_grid = np.array([shown_rgb(bytes(v for c in [tuple(t)] * 16 for v in ((c[0] << 4) | c[2], c[1])))[0] for t in grid])
    GRID_DE = np.sqrt(((la_pen[:, None, :] - lab(shown_grid.astype(np.float64))[None]) ** 2).sum(-1)).min(1)
    lt = lab(shown.astype(np.float64))
    per = defaultdict(lambda: defaultdict(float))
    miss = defaultdict(lambda: defaultdict(float))
    for k, ((name, img, look, ax, ay, n), tail) in enumerate(zip(cap["items"], cap["tails"])):
        t = type_of(name, cap["kind"])
        if which and t not in which:
            continue
        m = (img > 0) & (look > 0)
        if not m.any():
            continue
        pens = img[m].astype(np.int64)
        de = np.sqrt(((la_pen[pens] - lt[look[m]]) ** 2).sum(-1))
        a = per[t]
        a["px"] += m.sum()
        a["de"] += de.sum()
        a["o15"] += (de > 15).sum()
        a["o25"] += (de > 25).sum()
        a["spr"] += n
        a["pairs"] += tail
        a["pics"] += 1
        a["lost"] += ((img > 0) & (look == 0)).sum()      # pixels the look does not draw
        dn = np.sqrt(((la_pen[:, None, :] - lt[None, 1:]) ** 2).sum(-1)).min(1)   # each pen's nearest entry
        a["pal"] += dn[pens].sum()                        # the palette's own bound: each pixel its nearest entry
        a["grid"] += GRID_DE[pens].sum() if GRID_DE is not None else 0
        for p in np.unique(pens):
            if dn[p] > 15:
                key = tuple(int(v) for v in arc[256 + p])
                miss[t][key] += float((pens == p).sum())
    return per, miss


def report(path: Path, other: Path | None) -> None:
    cap = pickle.loads(path.read_bytes())
    per, miss = stats(cap)
    per2 = stats(pickle.loads(other.read_bytes()))[0] if other else None
    lt = lab(cap["shown"].astype(np.float64))
    print(f"== {path.name}: {len(cap['items'])} pictures")
    print("type pictures | dE mean, over 15, over 25 | sprites, pairs a picture | bounds: each pixel its nearest entry, "
          "its nearest of the 512 (as shown)" + (" | other: dE mean, pairs a picture" if per2 else ""))
    tot = defaultdict(float)
    for t in sorted(per):
        a = per[t]
        for k, v in a.items():
            tot[k] += v
        line = (f"{t} {int(a['pics'])} | {a['de'] / a['px']:.2f}, {100 * a['o15'] / a['px']:.1f} %, {100 * a['o25'] / a['px']:.1f} % | "
                f"{a['spr'] / a['pics']:.1f}, {a['pairs'] / a['pics']:.2f} | {a['pal'] / a['px']:.2f}, {a['grid'] / a['px']:.2f}")
        if per2 and t in per2:
            b = per2[t]
            line += f" | {b['de'] / b['px']:.2f}, {b['pairs'] / b['pics']:.2f}"
        print(line)
        if miss[t]:
            px = a["px"]
            worst = sorted(miss[t].items(), key=lambda kv: -kv[1])[:4]
            txt = []
            for rgb, c in worst:
                d = np.sqrt(((lab(np.array([rgb], np.float64))[0] - lt[1:]) ** 2).sum(-1))
                e = int(d.argmin()) + 1
                txt.append(f"{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x} {100 * c / px:.1f} % (entry {e}, {d.min():.0f})")
            print("    no entry within 15: " + "; ".join(txt))
    if tot["px"]:
        print(f"all | {tot['de'] / tot['px']:.2f}, {100 * tot['o15'] / tot['px']:.1f} %, {100 * tot['o25'] / tot['px']:.1f} % | "
              f"{tot['spr'] / tot['pics']:.1f}, {tot['pairs'] / tot['pics']:.2f} | {tot['pal'] / tot['px']:.2f}, {tot['grid'] / tot['px']:.2f}")


def main(argv: list[str]) -> int:
    if len(argv) >= 4 and argv[1] == "capture" and "--" in argv:
        i = argv.index("--")
        opts, args = argv[4:i], argv[i + 1:]
        cap = int(opts[opts.index("--cap") + 1]) if "--cap" in opts else None
        capture(argv[2], Path(argv[3]), cap, "--nohand" in opts, args)
        return 0
    if len(argv) >= 3 and argv[1] == "report":
        report(Path(argv[2]), Path(argv[3]) if len(argv) > 3 else None)
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
