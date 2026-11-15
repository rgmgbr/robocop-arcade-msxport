#!/usr/bin/env python3
"""The characters-first study (cf1): the previews for the user, from cf_colours.py's captures (the real
converters' records and sprite pool) and cf_palette.py's palettes.

- stack OUT.png LABEL IMAGE [LABEL IMAGE ...]: pictures one under the other, each under its label.
- chars OUT.png SCALE COLUMNS... -- PICTURES...: a grid, a picture a row; COLUMNS are "LABEL=CAPTURE.pkl[#N]"
  (#N: the N-th group of pictures of that name in the capture, 0 first: EN2 holds $01 in three palettes) and
  "LABEL=arcade:CAPTURE.pkl[#N]" (the arcade's own pixels of that capture's picture); PICTURES are the
  capture's picture names (an enemy's "01.3", RoboCop's composition keys "pose,10,0,0").
- scene OUT.png SPEC.json: a picture of the play field with sprites, as the MSX shows them: a synthetic VRAM
  (the scenery's window as the bitmap, the characters' sprites from their records and pool, the shots' and
  bullets' sprites from RoboCop's capture) rendered by tools/msxscreen.py's sprite mode 2 model (8 sprites a
  line in the table's order, the OR pairs, the transparency), in the table order and with the budget of the
  column: "today" (the arcade's order of the map 1 fidelity step: shots, bullets, RoboCop, the enemy; the
  sprite budget of msx/budget.asm: a line past 8 cuts the enemy's least-gain pair in that band, then leaves out
  a shot on that line, then a bullet), "first" (characters first: RoboCop, the enemy, then shots and bullets,
  no cut), and "arcade" (the arcade's pictures over its scenery, shots and bullets on top, the enemy behind
  him). The JSON names the columns, the scenery and palette of each, the characters and the effects.
"""
from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msxlevel as ml  # noqa: E402
from cf_colours import shown_rgb  # noqa: E402
from msxscreen import sprite_line  # noqa: E402

BG = (40, 40, 56)
INK = (255, 255, 160)


def labelled(img: Image.Image, text: str, width: int | None = None) -> Image.Image:
    w = max(img.width, width or 0)
    out = Image.new("RGB", (w, img.height + 16), BG)
    ImageDraw.Draw(out).text((4, 2), text, fill=INK)
    out.paste(img, (0, 16))
    return out


def vstack(imgs: list[Image.Image], gap: int = 6) -> Image.Image:
    w = max(i.width for i in imgs)
    h = sum(i.height for i in imgs) + gap * (len(imgs) - 1)
    out = Image.new("RGB", (w, h), BG)
    y = 0
    for i in imgs:
        out.paste(i, (0, y))
        y += i.height + gap
    return out


def hstack(imgs: list[Image.Image], gap: int = 6) -> Image.Image:
    h = max(i.height for i in imgs)
    w = sum(i.width for i in imgs) + gap * (len(imgs) - 1)
    out = Image.new("RGB", (w, h), BG)
    x = 0
    for i in imgs:
        out.paste(i, (x, 0))
        x += i.width + gap
    return out


def load(path: str):
    cap = pickle.loads(Path(path).read_bytes())
    cap["path"] = path
    return cap


def find(cap, name: str, group: int = 0) -> int:
    """The index of a capture's picture by name (the group-th of that name)."""
    names = [str(it[0]) if cap["kind"] == "enemies" else ",".join(str(int(v)) if not isinstance(v, str) else v
                                                                     for v in cap["comp_keys"][k])
             for k, it in enumerate(cap["items"])]
    hits = [k for k, n in enumerate(names) if n == name]
    if len(hits) <= group:
        raise SystemExit(f"{cap['path']}: no picture {name} #{group}")
    return hits[group]


def rgba_of(cap, k: int, arcade: bool) -> np.ndarray:
    name, img, look, ax, ay, n = cap["items"][k]
    src = img if arcade else look
    rgb = cap["arc"][256 + src.astype(np.int64)] if arcade else cap["shown"][src]
    return np.dstack([rgb.astype(np.uint8), np.where(src > 0, 255, 0).astype(np.uint8)])


def cut_look(cap, k: int) -> np.ndarray:
    """A picture with every pair of its cut to the one-layer version (what the sprite budget leaves on a
    crowded line at worst), rasterised from its sprite rows: a pixel is the first row's that draws it, an OR
    pair's B adds its colour where both draw (p | q) and its own where only it does."""
    name, img, look, ax, ay, n = cap["items"][k]
    rows = char_rows(cap, k, ax, ay, "x")
    out = np.zeros_like(look)
    owner = np.zeros(look.shape, bool)
    for i, r in enumerate(rows):
        if r["b"]:
            continue
        data = r.get("a1", r["data"])
        for line in range(16):
            bits = data[line] << 8 | data[16 + line]
            c = data[32 + line] & 15
            for b in range(16):
                if not bits & (0x8000 >> b):
                    continue
                yy, xx = r["y"] + 1 + line, r["x"] + b
                if 0 <= yy < out.shape[0] and 0 <= xx < out.shape[1] and not owner[yy, xx]:
                    out[yy, xx], owner[yy, xx] = c, True
    rgb = cap["shown"][out]
    return np.dstack([rgb.astype(np.uint8), np.where(owner & (out > 0), 255, 0).astype(np.uint8)])


def chars(argv) -> int:
    out, scale = argv[0], int(argv[1])
    i = argv.index("--")
    cols, pics = argv[2:i], argv[i + 1:]
    caps = {}
    spec = []
    for c in cols:
        label, _, src = c.partition("=")
        how = src.split(":")[0] if src.split(":")[0] in ("arcade", "cut") else ""
        src = src[len(how) + 1:] if how else src
        path, _, grp = src.partition("#")
        caps.setdefault(path, load(path))
        spec.append((label, caps[path], how, int(grp or 0)))
    rows = []
    for p in pics:
        cells = []
        p, _, groups = p.partition("|")                 # "01.1|0,0,2,2": each column's group of that name
        groups = [int(g) for g in groups.split(",")] if groups else None
        for ci, (label, cap, how, grp) in enumerate(spec):
            k = find(cap, p, groups[ci] if groups else grp)
            a = cut_look(cap, k) if how == "cut" else rgba_of(cap, k, how == "arcade")
            im = Image.new("RGB", (a.shape[1], a.shape[0]), BG)
            im.paste(Image.fromarray(a, "RGBA"), (0, 0), Image.fromarray(a, "RGBA"))
            im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
            cells.append(labelled(im, f"{label} {p}"))
        rows.append(hstack(cells, 10))
    vstack(rows, 8).save(out)
    print(f"{out}: {len(pics)} pictures x {len(spec)} columns")
    return 0


def stack(argv) -> int:
    out = argv[0]
    imgs = [labelled(Image.open(argv[k + 1]).convert("RGB"), argv[k]) for k in range(1, len(argv), 2)]
    vstack(imgs, 8).save(out)
    print(f"{out}: {len(imgs)} pictures")
    return 0


# --- the in-scene pictures

def char_rows(cap, k: int, X: int, Y: int, owner: str):
    """A picture's sprite rows at its anchor (X, Y = its lowest line): dicts with owner, y (the attribute's),
    x, the pool's 48 bytes, the pair's index (A and B), whether it is B, its band's first line, its rank."""
    main, tail = cap["records"][k]
    rows = []
    for dy, dx, pid, info in main:
        r = dict(owner=owner, y=Y + dy - 1, x=X + dx, data=cap["pool"][pid], band=Y + dy, pair=None, b=False)
        if info & 0x80:
            t = info & 0x7F
            r.update(pair=t, a1=cap["pool"][tail[t][0]], rank=tail[t][2])
        elif info == 0x40:
            r.update(pair=rows[-1]["pair"], b=True, rank=rows[-1].get("rank"))
        rows.append(r)
    return rows


def effect_row(rcap, kind: int, cx: int, cy: int, owner: str):
    return dict(owner=owner, y=cy - 8 - 1, x=cx - 8, data=rcap["shots48"][kind], band=None, pair=None, b=False,
                kind=kind)


def counts(rows) -> dict[int, int]:
    c: dict[int, int] = {}
    for r in rows:
        if r.get("hidden"):
            continue
        for d in range(1, 17):
            c[(r["y"] + d) & 255] = c.get((r["y"] + d) & 255, 0) + 1
    return c


def budget_today(rows) -> list[str]:
    """msx/budget.asm's rules on one picture: the enemy's bands, then each bullet; returns what it did."""
    notes = []

    def lines_of(r):
        return [(r["y"] + d) & 255 for d in range(1, 17)]

    def cut_in_band(band):
        pairs = {}
        for r in rows:
            if r["owner"] == "enemy" and r["pair"] is not None and not r.get("cut") and r["band"] == band:
                pairs.setdefault(r["pair"], []).append(r)
        if not pairs:
            return False
        t = min(pairs, key=lambda p: pairs[p][0]["rank"])
        for r in pairs[t]:
            if r["b"]:
                r["hidden"] = True
            else:
                r["data"] = r["a1"]
            r["cut"] = True
        notes.append(f"the enemy's pair {t} cut")
        return True

    def hide_shot(line):
        for r in rows:
            if r["owner"] == "shot" and not r.get("hidden") and line in lines_of(r):
                r["hidden"] = True
                notes.append("a shot left out")
                return True
        return False
    bands = sorted({r["band"] for r in rows if r["owner"] == "enemy"})
    for band in bands:
        while True:
            c = counts(rows)
            worst = max(range(band, band + 16), key=lambda ln: c.get(ln & 255, 0))
            if c.get(worst & 255, 0) <= 8:
                break
            if not cut_in_band(band) and not hide_shot(worst & 255):
                break
    for b in [r for r in rows if r["owner"] == "bullet"]:
        while True:
            c = counts(rows)
            worst = max(lines_of(b), key=lambda ln: c.get(ln, 0))
            if c.get(worst, 0) <= 8:
                break
            band = next((bd for bd in bands if bd <= worst < bd + 16), None)
            if band is not None and cut_in_band(band):
                continue
            if hide_shot(worst):
                continue
            b["hidden"] = True
            notes.append("a bullet left out")
            break
    return notes


def render_msx(bg_idx: np.ndarray, rows, shown: np.ndarray) -> np.ndarray:
    vram = bytearray(0x20000)
    regs = [0] * 64
    regs[1], regs[5], regs[6], regs[9], regs[11], regs[23] = 0x42, 0xEF, 0x0F, 0x80, 0, 0
    live = [r for r in rows if not r.get("hidden")]
    if len(live) > 32:
        raise SystemExit("more than 32 sprites")
    for i, r in enumerate(live):
        y = r["y"] & 255
        if y == 216:
            raise SystemExit("a row at y 216 would end the table")
        x = r["x"]
        ec = 0x80 if x < 0 else 0
        vram[0x7600 + 4 * i:0x7600 + 4 * i + 4] = bytes((y, (x + 32 if ec else x) & 255, 4 * i, 0))
        vram[0x7800 + 32 * i:0x7800 + 32 * i + 32] = r["data"][:32]
        vram[0x7400 + 16 * i:0x7400 + 16 * i + 16] = bytes(v | ec for v in r["data"][32:48])
    vram[0x7600 + 4 * len(live)] = 216
    out = bg_idx.copy()
    for line in range(bg_idx.shape[0]):
        spr = sprite_line(bytes(vram), regs, line)
        for x in range(256):
            if spr[x] is not None:
                out[line, x] = spr[x]
    return shown[out]


def render_arcade(bg_rgb: np.ndarray, things) -> np.ndarray:
    out = bg_rgb.copy()
    for rgba, x0, y0 in things:                 # the first drawn is the farthest back
        h, w = rgba.shape[:2]
        for yy in range(h):
            for xx in range(w):
                Y, X = y0 + yy, x0 + xx
                if rgba[yy, xx, 3] and 0 <= Y < out.shape[0] and 0 <= X < out.shape[1]:
                    out[Y, X] = rgba[yy, xx, :3]
    return out


def to_index(rgb: np.ndarray, raw: bytes) -> np.ndarray:
    """A converted picture (plain colours, c * 255 // 7) back to its palette entries."""
    cols = [((raw[2 * i] >> 4) & 7, raw[2 * i + 1] & 7, raw[2 * i] & 7) for i in range(16)]
    lut = {}
    for i, c in enumerate(cols):
        lut.setdefault(tuple(v * 255 // 7 for v in c), i)
    flat = [lut.get(tuple(int(v) for v in p), -1) for p in rgb.reshape(-1, 3)]
    idx = np.array(flat).reshape(rgb.shape[:2])
    if (idx < 0).any():
        raise SystemExit(f"{(idx < 0).sum()} pixels not in the palette")
    return idx


def scene(argv) -> int:
    out, spec = argv[0], json.loads(Path(argv[1]).read_text())
    win = spec["window"]                        # [x0, y0, height]: the scenery's window, 256 wide
    x0, y0, hgt = win
    panels = []
    for col in spec["columns"]:
        mode = col["mode"]
        if mode == "arcade":
            bg = np.asarray(Image.open(col["scenery"]).convert("RGB"))[y0:y0 + hgt, x0:x0 + 256]
            things = []
            for ch in reversed(spec["characters"]):          # the enemy behind him: drawn first
                cap = load(col[ch["cap"]])
                k = find(cap, ch["name"], ch.get("group", 0))
                a = rgba_of(cap, k, True)
                name, img, look, ax, ay, n = cap["items"][k]
                things.append((a, ch["x"] - ax, ch["y"] - ay))
            rcap = load(col["robocop"])
            import msxsprites as ms
            kinds = [(c, m, False) for c, m in ms.SHOTS] + ms.EBULLETS
            for e in spec["effects"]:
                code, mirror, flipy = kinds[e["kind"]]
                cell = rcap["shot_cells"][code]
                cell = cell[:, ::-1] if mirror else cell
                cell = cell[::-1] if flipy else cell
                rgb = rcap["arc"][256 + np.where(cell > 0, 64 + cell.astype(np.int64), 0)]
                things.append((np.dstack([rgb.astype(np.uint8), np.where(cell > 0, 255, 0).astype(np.uint8)]),
                               e["x"] - 8, e["y"] - 8))
            pic = render_arcade(bg, things)
            note = "the arcade: its pictures over its scenery; the shots and bullets on top, the enemy behind him"
        else:
            raw = Path(col["pal"]).read_bytes()
            show = Path(col["pal"]).with_suffix(".show.pal")
            shown = shown_rgb(raw, show.read_bytes() if show.exists() else None)
            if col.get("map_from"):              # the scenery mapped to this palette (cf_palette.py's rule)
                pic_src = np.asarray(Image.open(col["map_from"]).convert("RGB"))[y0:y0 + hgt, x0:x0 + 256]
                cols = np.array([((raw[2 * i] >> 4) & 7, raw[2 * i + 1] & 7, raw[2 * i] & 7) for i in range(16)])
                ml.LGUARD, ml.ALLOWED = 20, np.arange(16) < 15
                bg = ml.to_idx(pic_src, np.array([r * 64 + g * 8 + b for r, g, b in cols]))
            else:
                bg = to_index(np.asarray(Image.open(col["scenery"]).convert("RGB"))[y0:y0 + hgt, x0:x0 + 256], raw)
            rows = []
            rcap = load(col["robocop"])
            for ch in spec["characters"]:
                cap = load(col[ch["cap"]])
                k = find(cap, ch["name"], col.get(ch["cap"] + "_group", ch.get("group", 0)))
                rows.append((ch["role"], char_rows(cap, k, ch["x"], ch["y"], ch["role"])))
            effects = [effect_row(rcap, e["kind"], e["x"], e["y"], e["owner"]) for e in spec["effects"]]
            robo = next(r for role, r in rows if role == "robocop")
            enemy = [x for role, r in rows if role == "enemy" for x in r]
            shots = [e for e in effects if e["owner"] == "shot"]
            bullets = [e for e in effects if e["owner"] == "bullet"]
            if mode == "today":
                table = shots + bullets + robo + enemy
                notes = budget_today(table)
            else:
                table = robo + enemy + shots + bullets
                notes = []
            c = counts(table)
            most = max(c.values())
            over = sum(1 for v in c.values() if v > 8)
            pic = render_msx(bg, table, shown)
            note = (f"{col['label']}: {'; '.join(notes) if notes else 'nothing cut'}; most sprites on a line {most}"
                    + (f", {over} lines past 8 (the VDP leaves out the last rows there)" if over else ""))
        im = Image.fromarray(pic.astype(np.uint8)).resize((256 * spec.get("scale", 2), hgt * spec.get("scale", 2)), Image.NEAREST)
        panels.append(labelled(im, col["label"] if mode == "arcade" else note[:150]))
        print(f"{col['label']}: {note}")
    img = vstack(panels, 8)
    img = labelled(img, spec.get("title", ""))
    img.save(out)
    print(f"{out}")
    return 0


def main(argv) -> int:
    cmd = argv[1] if len(argv) > 1 else ""
    if cmd == "stack":
        return stack(argv[2:])
    if cmd == "chars":
        return chars(argv[2:])
    if cmd == "scene":
        return scene(argv[2:])
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
