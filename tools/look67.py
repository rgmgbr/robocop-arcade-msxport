#!/usr/bin/env python3
"""Shared pieces of LK67's look previews (maps 5-7's robots, maps 6-7's props and actors, the ending): the colour
match by the user's rule, the colour-shift report, the costs and the side-by-side sheets. Nothing here comes from
the arcade's data; the tools that import it read the set, the program and the palette dumps.

- The match (the user's rule, docs/FULL_PORT_PLAN.md 8.6; tools/msxed209.py's): CIELAB with the hue and chroma
  weighed more (tools/msxlevel.py LAB_W) and a lightness guard (tools/msxenemies.py LIGHT_TOL, LIGHT_W): a colour
  may come out up to LIGHT_TOL lighter or darker at no extra cost, beyond it each unit costs LIGHT_W more, squared.
- The shift report: per arcade colour shown, its plain CIELAB distance (dE76) to the MSX colour it takes, its hue
  turn (both chromas 12 or more), its lightness change, and whether a coloured pixel turned grey (chroma 15 or
  more to under 6). "grotesque" marks what the user's rule forbids: a hue turn over 45 degrees, a lightness change
  over 20, a coloured pixel turned grey.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msxenemies import LIGHT_TOL, LIGHT_W  # noqa: E402
from msxlevel import LAB_W, lab  # noqa: E402

BANK = 8192


def pal_text(text: str) -> np.ndarray:
    """A palette's 16 colours from its 3-digit strings ("232 000 ..."), as 0-255 RGB."""
    return np.array([[int(c) * 255 // 7 for c in v] for v in text.split()], np.int64)


def pal_raw(raw: bytes) -> np.ndarray:
    """A V9938 palette file's 16 colours (R << 4 | B, G) as 0-255 RGB."""
    return np.array([[(raw[2 * i] >> 4) & 7, raw[2 * i + 1] & 7, raw[2 * i] & 7] for i in range(16)]) * 255 // 7


def cost(arc: np.ndarray, msx: np.ndarray) -> np.ndarray:
    """The user's rule's cost of each arcade colour (n x 3) against each MSX colour (m x 3): n x m."""
    la, lt = lab(np.asarray(arc, np.float64)), lab(np.asarray(msx, np.float64))
    d = (((la[:, None, :] - lt[None]) ** 2) * LAB_W).sum(-1)
    return d + LIGHT_W * np.maximum(0.0, np.abs(la[:, None, 0] - lt[None, :, 0]) - LIGHT_TOL) ** 2


def match(arc: np.ndarray, msx: np.ndarray, allowed=range(1, 15)) -> np.ndarray:
    """Each arcade colour's entry among the allowed ones (by default 1-14: never 0, which TIMP copies leave out,
    nor 15, the hit flash's green)."""
    allowed = np.array(list(allowed))
    return allowed[cost(arc, msx[allowed]).argmin(1)]


def shift(arc: np.ndarray, shown: np.ndarray, weight: np.ndarray) -> dict:
    """The colour-shift report of arcade colours (n x 3) shown as MSX colours (n x 3), each weighed by its
    pixels: the weighted mean dE76, the worst colour, and the shares of grotesque swaps."""
    arc, shown, weight = np.asarray(arc, float), np.asarray(shown, float), np.asarray(weight, float)
    keep = weight > 0
    arc, shown, weight = arc[keep], shown[keep], weight[keep]
    if not len(arc):
        return dict(mean=0.0, worst="none", grotesque=0.0, text="no pixels")
    la, lb = lab(arc), lab(shown)
    de = np.sqrt(((la - lb) ** 2).sum(-1))
    ca, cb = np.hypot(la[:, 1], la[:, 2]), np.hypot(lb[:, 1], lb[:, 2])
    ha, hb = np.degrees(np.arctan2(la[:, 2], la[:, 1])), np.degrees(np.arctan2(lb[:, 2], lb[:, 1]))
    turn = np.abs((ha - hb + 180) % 360 - 180)
    turn = np.where((ca >= 12) & (cb >= 12), turn, 0.0)
    dl = lb[:, 0] - la[:, 0]
    grey = (ca >= 15) & (cb < 6)
    bad = (turn > 45) | (np.abs(dl) > 20) | grey
    w = int(de.argmax())
    total = weight.sum()
    worst = (f"{tuple(int(v) for v in arc[w])} -> {tuple(int(v) for v in shown[w])} dE {de[w]:.1f} "
             f"(L {dl[w]:+.0f}, hue {turn[w]:.0f} deg{', grey' if grey[w] else ''}; {100 * weight[w] / total:.1f} %)")
    g = 100 * weight[bad].sum() / total
    text = f"mean dE {float((de * weight).sum() / total):.1f}; worst {worst}; grotesque {g:.1f} %"
    if bad.any():
        b = int(np.where(bad, weight, -1).argmax())
        text += (f" (most: {tuple(int(v) for v in arc[b])} -> {tuple(int(v) for v in shown[b])}, L {dl[b]:+.0f}, "
                 f"hue {turn[b]:.0f} deg{', grey' if grey[b] else ''}, {100 * weight[b] / total:.1f} %)")
    return dict(mean=float((de * weight).sum() / total), worst=worst, grotesque=g, text=text)


def pixel_shift(arc_img: np.ndarray, msx_img: np.ndarray, mask: np.ndarray) -> dict:
    """shift() over pictures: arcade RGB (h x w x 3) against MSX RGB of the same shape where mask, by colour."""
    a = arc_img[mask].astype(np.int64)
    b = msx_img[mask].astype(np.int64)
    key = np.concatenate([a, b], 1)
    uniq, inv = np.unique(key, axis=0, return_inverse=True)
    return shift(uniq[:, :3], uniq[:, 3:], np.bincount(inv.ravel(), minlength=len(uniq)))


def vram_bytes(pix: np.ndarray) -> int:
    """A picture's bytes in VRAM (4 bpp), its opaque box at an even width (loaded as bytes)."""
    ys, xs = np.nonzero(pix)
    if not len(ys):
        return 0
    w = xs.max() - xs.min() + 1
    return (w + (w & 1)) * (ys.max() - ys.min() + 1) // 2


def trim(pix: np.ndarray, ax: int = 0, ay: int = 0):
    """A picture cut to its opaque box, with its anchor moved alike."""
    ys, xs = np.nonzero(pix)
    if not len(ys):
        return pix[:1, :1], ax, ay
    return pix[ys.min():ys.max() + 1, xs.min():xs.max() + 1], ax - int(xs.min()), ay - int(ys.min())


def rgb(entries: np.ndarray, msx: np.ndarray, bg=(40, 40, 48)) -> np.ndarray:
    """A picture of entries (0: none) in a palette's colours over a background."""
    out = np.asarray(msx, np.uint8)[entries]
    out[entries == 0] = bg
    return out


def arc_rgb(img: np.ndarray, arc: np.ndarray, base: int = 256, bg=(40, 40, 48)) -> np.ndarray:
    """A picture of the arcade's pens (palette x 16 + pen, 0: none) in the dump's colours (base: the objects'
    palettes at 256)."""
    out = np.asarray(arc, np.uint8)[base + img.astype(np.int64)]
    out[img == 0] = bg
    return out


def sheet(rows: list, zoom: int = 2, title: str = "", bg=(24, 24, 28), gap: int = 8) -> Image.Image:
    """Rows of (label, RGB array or PIL image) panels, each at zoom, the labels above them, a title on top."""
    rows = [[(lab_, p if isinstance(p, Image.Image) else Image.fromarray(np.asarray(p, np.uint8)))
             for lab_, p in r] for r in rows if r]
    rows = [[(lab_, p.convert("RGB").resize((p.width * zoom, p.height * zoom), Image.NEAREST)) for lab_, p in r]
            for r in rows]
    th, lh = (14 if title else 0), 12
    width = max(sum(p.width + gap for _, p in r) for r in rows) + gap
    height = th + sum(max(p.height for _, p in r) + lh + gap for r in rows) + gap
    im = Image.new("RGB", (width, height), bg)
    d = ImageDraw.Draw(im)
    if title:
        d.text((gap, 2), title, fill=(230, 230, 230))
    y = th + gap
    for r in rows:
        x = gap
        for lab_, p in r:
            d.text((x, y), lab_, fill=(200, 200, 200))
            im.paste(p, (x, y + lh))
            x += p.width + gap
        y += max(p.height for _, p in r) + lh + gap
    return im
