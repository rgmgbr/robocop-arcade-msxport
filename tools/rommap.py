#!/usr/bin/env python3
"""The ROM's map, bank by bank: an HTML page in robocop2's style, which headless Chrome turns into the
README's docs/media/rom_map_v<VERSION>.png.

usage: rommap.py ROM LOG STRIPS OUT.html [VERSION]

  ROM      the image (build/rom/game.rom, the release's ROBOCOP_ARCADE_v<VERSION>.ROM, or tools/labrom.sh's
           OUTDIR/game_NAME.rom)
  LOG      a log that holds tools/mkrom.py's summary line, the bank list (make rom's output, or labrom.sh's
           OUTDIR/labrom_NAME.log)
  STRIPS   the build's strips.inc (st_strip<N>: map N's 2 KiB tile strips, each one's bank and offset)
  OUT.html the page. The PNG, with a new empty Chrome profile folder each time (never your own profile):
           "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu
           --hide-scrollbars --user-data-dir=<new empty folder> --window-size=1400,1400
           --screenshot=OUT.png OUT.html
  VERSION  the release named in the title (default 1.0.0)

The 2 MiB Konami SCC MegaROM is 256 banks of 8 KiB, drawn as 16 rows of 16 tiles. Everything comes from
the build itself, first by 2 KiB quarter:
- mkrom's summary line: "code N" (the fixed code from bank 0), "map CxR in bank B" (map 1's grid),
  "NAME from bank B" (each data blob; it runs to the next region's first bank), "RAM code N bytes in
  bank B", "far code N bytes in bank B" (the far units msx/far.asm, far2.asm, ... in that order),
  "sound N bytes in bank B", "effects in banks A-B";
- strips.inc: the maps' tile strips, each in a 2 KiB slot (msx/stages.asm reads them at 8000h);
- the image: a region's data ends at its last quarter that is not all fill (00h or FFh), its strip slots
  left out; a quarter past that is free room; a bank all 00h or all FFh is free, as mkrom counts it
  ("ROM budget: N of 256 banks hold data"). A non-empty quarter outside every region (bank 255's tag
  for msx/guard.asm) is code.
Then each bank takes one category, the one most of its quarters hold (a tie: its first quarter's), and
the label of what holds most of that category's quarters there. The maps are named by the arcade's
rounds, as the README names them (map 3 is round 5, and so on). Prints the banks and the totals.
Python stdlib only.
"""
from __future__ import annotations

import hashlib
import html
import re
import sys
from pathlib import Path

BANK, Q = 8192, 2048
CATS = [    # (key, legend, colour)
    ("code", "Code (fixed, far units, RAM code)", "#e05252"),
    ("spr", "Sprite pool (RoboCop)", "#e8a33d"),
    ("map", "Maps (grids, spawn lists, HUD, tile strips)", "#4caf50"),
    ("enemy", "Enemies, bosses and explosions", "#3a8fd6"),
    ("pic", "Pictures (title, story, film, ending, texts)", "#dd6aa7"),
    ("snd", "Music and effects", "#a67c5f"),
    ("bonus", "Bonus rounds", "#2db4a0"),
    ("free", "Free", "#262c37"),
]
CAT = {"code": "code", "far": "code", "spr": "spr", "map": "map", "strip": "map", "enemy": "enemy",
       "pic": "pic", "snd": "snd", "bonus": "bonus"}     # (a quarter's kind: its category)
BLOB_KIND = {"SPR": "spr", "SPD": "spr", "HUD": "map", "SPN": "map", "TITLE": "pic", "STORY": "pic",
             "BPP": "pic", "BPD": "pic", "FILM1": "pic", "FILM2": "pic", "END": "pic", "RTX": "pic",
             "MUS": "snd", "SM7": "snd", "SCX": "snd", "BON": "bonus"}     # (the others: enemies)
ROUND = {1: 1, 2: 2, 3: 5, 4: 4, 5: 7, 6: 8, 7: 9}      # (our map N is the arcade's round ROUND[N])
LABEL = {"CODE": "fixed", "TAG": "guard tag", "RAM": "RAM code", "SOUND": "sound", "SFX": "effects",
         "SPR": "sprites", "SPD": "sprites", "ENE": "enemies", "EN2": "enemies", "HUD": "HUD",
         "FLD": "gunman", "FL27": "gunman", "FL28": "gunman", "ED": "ED-209", "ED7": "ED-209",
         "BM": "explosion", "BM27": "explosion", "GN": "grenade", "GN27": "grenade", "BIKE": "bike",
         "BK27": "bike", "TK27": "taker", "VAN27": "van", "DF27": "drum", "BS4": "R4 boss",
         "CRN3": "crane", "RB5": "robots", "RBF": "robots", "BMB": "bomb", "BS5": "R7 boss",
         "B6A": "R8 boss", "B6C": "R8 boss", "M26": "missiles", "KD27": "kidnapper", "TITLE": "title",
         "STORY": "story", "BPP": "pictures", "BPD": "pictures", "FILM1": "film", "FILM2": "film",
         "END": "ending", "RTX": "texts", "MUS": "music", "SM7": "R9 effects", "SCX": "SCC effects",
         "BON": "bonus"}


def summary(log: str) -> dict:
    """mkrom's summary line (the last line of the log with "bytes" and " from bank ")."""
    line = [l for l in log.splitlines() if " from bank " in l and "bytes" in l][-1]
    s = {"code": int(re.search(r"code (\d+)", line).group(1)),
         "map1": int(re.search(r"map \d+x\d+ in bank (\d+)", line).group(1)),
         "blobs": [(n, int(b)) for n, b in re.findall(r", (\w+) from bank (\d+)", line)],
         "ram": [int(b) for b in re.findall(r"RAM code \d+ bytes in bank (\d+)", line)],
         "far": [int(b) for b in re.findall(r"far code \d+ bytes in bank (\d+)", line)],
         "sound": [int(b) for b in re.findall(r"sound \d+ bytes in bank (\d+)", line)]}
    m = re.search(r"effects in banks (\d+)-(\d+)", line)
    s["sfx"] = list(range(int(m.group(1)), int(m.group(2)) + 1)) if m else []
    return s


def strip_slots(inc: str) -> dict[int, int]:
    """The quarters (bank * 4 + offset / 2 KiB) strips.inc's st_strip<N> tables name: quarter -> map N."""
    out = {}
    for n, body in re.findall(r"st_strip(\d+):\n((?:\s+db [^\n]*\n)+)", inc):
        v = [int(x) for x in re.findall(r"\d+", body.replace("db", ""))]
        out.update({b * 4 + (o * 256) // Q: int(n) for b, o in zip(v[0::2], v[1::2])})
    return out


def classify(rom: bytes, s: dict, strips: dict[int, int]) -> tuple[list, list]:
    """Each quarter's kind (CAT's keys, "free": fill in a used bank, "empty": a bank all fill) and owner
    (the region's name, "strip<N>", "TAG")."""
    nb = len(rom) // BANK
    fill = lambda d: d.count(0) == len(d) or d.count(0xFF) == len(d)
    # (first bank, kind, owner, one bank only: the code banks and the effects' banks; a blob runs to the
    # next region's first bank)
    regions = [(0, "code", "CODE", 0), (s["map1"], "map", "M1", 0)]
    regions += [(b, BLOB_KIND.get(n, "map" if re.fullmatch(r"[MS]\d", n) else "enemy"),
                 "S1" if n == "SPN" else n, 0) for n, b in s["blobs"]]
    regions += [(b, "far", "RAM", 1) for b in s["ram"]]
    regions += [(b, "far", f"FAR{k + 1}", 1) for k, b in enumerate(s["far"])]
    regions += [(b, "snd", "SOUND", 1) for b in s["sound"]] + [(b, "snd", "SFX", 1) for b in s["sfx"]]
    regions.sort()
    kind, owner = [None] * (nb * 4), [""] * (nb * 4)
    for i, (b0, k, name, one) in enumerate(regions):
        b1 = b0 + 1 if one else regions[i + 1][0] if i + 1 < len(regions) else nb
        last = -1                               # (the region's last data quarter, its strip slots left out)
        for q in range(b0 * 4, b1 * 4):
            if q not in strips and not fill(rom[q * Q:(q + 1) * Q]):
                last = q
        for q in range(b0 * 4, last + 1):
            kind[q], owner[q] = k, name
    for q in range(nb * 4):
        if fill(rom[(q // 4) * BANK:(q // 4 + 1) * BANK]):
            kind[q], owner[q] = "empty", ""
        elif q in strips:
            kind[q], owner[q] = "strip", f"strip{strips[q]}"
        elif kind[q] is None:
            kind[q], owner[q] = ("free", "") if fill(rom[q * Q:(q + 1) * Q]) else ("code", "TAG")
    return kind, owner


def label(owner: str) -> str:
    m = re.fullmatch(r"(M|S|strip)(\d)", owner)
    if m:
        return f"R{ROUND[int(m.group(2))]} " + {"M": "grid", "S": "spawns", "strip": "tiles"}[m.group(1)]
    m = re.fullmatch(r"FAR(\d+)", owner)
    if m:
        return "far" if m.group(1) == "1" else f"far{m.group(1)}"
    return LABEL.get(owner, owner)


def banks(kind: list, owner: list) -> list[tuple[str, str]]:
    """Each bank's (category, label): what most of its quarters hold."""
    out = []
    for b in range(len(kind) // 4):
        qs = [(CAT[kind[q]], label(owner[q])) for q in range(b * 4, b * 4 + 4) if kind[q] in CAT]
        if not qs:
            out.append(("free", ""))
            continue
        cats = [c for c, _ in qs]
        cat = max(dict.fromkeys(cats), key=cats.count)          # (a tie: the first quarter's)
        names = [n for c, n in qs if c == cat]
        out.append((cat, max(dict.fromkeys(names), key=names.count)))
    return out


CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { background: #12161d; }
body { color: #e9edf2; font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Helvetica, Arial,
  sans-serif; padding: 24px 28px 22px; min-height: 1400px; display: flex; flex-direction: column; }
h1 { font-size: 33px; font-weight: 800; letter-spacing: -0.3px; line-height: 38px; }
.sub { font-size: 17px; color: #b3bbc6; margin-top: 2px; }
.grid { display: grid; grid-template-columns: 78px repeat(16, 74px); gap: 4px; margin-top: 4px; }
.col { text-align: center; font-size: 13.5px; color: #a9b2be; line-height: 18px; }
.row { text-align: right; padding-right: 8px; font-size: 14.5px; color: #c2c9d2; align-self: center; }
.t { height: 50px; border-radius: 5px; display: flex; flex-direction: column; align-items: center;
  justify-content: center; color: #fff; }
.t b { font-size: 16px; line-height: 19px; font-weight: 700; }
.t span { font-size: 12px; line-height: 15px; white-space: nowrap; }
.t span.s { font-size: 10.5px; }
.t.free { background: #262c37; border: 1px solid #333b48; color: #5f6877; justify-content: flex-start;
  padding-top: 6px; }
.t.free b { font-weight: 600; }
.legend { display: grid; grid-template-columns: 1fr 1fr; grid-template-rows: repeat(4, auto);
  grid-auto-flow: column; column-gap: 40px; row-gap: 16px; margin: 30px 0 0 82px; }
.it { display: flex; align-items: flex-start; gap: 14px; }
.sw { width: 36px; height: 36px; border-radius: 5px; flex: none; }
.sw.free { border: 1px solid #333b48; }
.nm { font-size: 16.5px; line-height: 21px; }
.fg { font-size: 15px; line-height: 20px; color: #c3cad3; }
.used { display: grid; grid-template-columns: 1fr 1fr; column-gap: 40px; margin: 24px 0 0 82px;
  align-items: baseline; }
.used b { font-size: 17.5px; font-weight: 700; }
.used span, .note { font-size: 14px; color: #c3cad3; line-height: 20px; }
.note { margin: 10px 0 0 82px; }
.foot { margin-top: auto; font-size: 13.5px; color: #8b94a2; }
"""


def page(version: str, sha: str, rom_len: int, rows: list[tuple[str, str]], free_kib: int,
         strip_kib: int) -> tuple[str, list[str]]:
    """The HTML page and the legend's lines."""
    nb, total = len(rows), rom_len // 1024
    colour = {k: c for k, _, c in CATS}
    e = html.escape
    out = ["<!doctype html>", '<html lang="en"><head><meta charset="utf-8">',
           f"<title>ROBOCOP ROM map</title><style>{CSS}</style></head><body>",
           f"<h1>ROBOCOP MSX {e(version)} — the {rom_len // 1048576} MiB ROM</h1>",
           f'<div class="sub">{nb} banks of 8 KiB (Konami SCC MegaROM): bank number and contents. '
           f"Each row is 128 KiB.</div>", '<div class="grid"><div></div>']
    out += [f'<div class="col">+{c}</div>' for c in range(16)]
    for b, (cat, name) in enumerate(rows):
        if b % 16 == 0:
            out.append(f'<div class="row">{b * BANK // 1024} KiB</div>')
        small = ' class="s"' if len(name) > 9 else ""
        if cat == "free":
            out.append(f'<div class="t free"><b>{b}</b><span{small}>{e(name)}</span></div>')
        else:
            out.append(f'<div class="t" style="background:{colour[cat]}"><b>{b}</b>'
                       f"<span{small}>{e(name)}</span></div>")
    out.append('</div><div class="legend">')
    lines = []
    for k, name, c in CATS:
        n = sum(1 for cat, _ in rows if cat == k)
        fig = f"{n} banks · {n * 8} KiB · {100 * n * 8 / total:.1f} %"
        lines.append(f"{name}: {fig}")
        out.append(f'<div class="it"><div class="sw{" free" if k == "free" else ""}" '
                   f'style="background:{c}"></div><div><div class="nm">{e(name)}</div>'
                   f'<div class="fg">{fig}</div></div></div>')
    free = sum(1 for cat, _ in rows if cat == "free") * 8
    out += ["</div>", f'<div class="used"><b>Used {total - free} KiB ({100 * (total - free) / total:.1f} %), '
            f"free {free} KiB</b><span>R1–R9 = the arcade's rounds (3 and 6: bonus) · "
            "far … far29 = the far code units, msx/far*.asm</span></div>",
            f'<div class="note">Free room inside used banks: {free_kib} KiB. The tile strips ({strip_kib} KiB) also '
            "sit in 2 KiB slots of other banks, most in the effects banks' last 2 KiB; each bank shows what "
            "fills most of it.</div>",
            f'<div class="foot">Release ROM SHA-256 {sha[:8]}… · banks 0-1 at 4000h-7FFFh always; the '
            "others through the mapper's 8000h and A000h windows</div>", "</body></html>"]
    return "\n".join(out) + "\n", lines


def main(argv: list[str]) -> int:
    if len(argv) not in (5, 6):
        print(__doc__.strip().splitlines()[3], file=sys.stderr)
        return 2
    rom = Path(argv[1]).read_bytes()
    kind, owner = classify(rom, summary(Path(argv[2]).read_text(errors="replace")),
                           strip_slots(Path(argv[3]).read_text()))
    rows = banks(kind, owner)
    version = argv[5] if len(argv) == 6 else "1.0.0"
    held = sum(1 for b in range(len(rom) // BANK) if kind[b * 4] != "empty")
    text, lines = page(version, hashlib.sha256(rom).hexdigest(), len(rom), rows, kind.count("free") * 2,
                       kind.count("strip") * 2)
    Path(argv[4]).write_text(text)
    print(f"{argv[1]}: {held} of {len(rows)} banks hold data; free room inside used banks "
          f"{kind.count('free') * 2} KiB; tile strips {kind.count('strip') * 2} KiB")
    for r in range(0, len(rows), 16):
        print(f"{r:3d} " + " | ".join(f"{c[:3]}:{n}" for c, n in rows[r:r + 16]))
    for line in lines:
        print("  " + line)
    print(f"{argv[4]}: {len(text)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
