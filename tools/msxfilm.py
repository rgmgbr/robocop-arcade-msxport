#!/usr/bin/env python3
"""The attract's film between PRIME DIRECTIVES and the title (the arcade's frames 1040-1391, MAME frame
by frame: build/mame/attract3, tools/mamestart.lua): RoboCop's holster opening and his hand drawing the
gun, the gun rising and firing, his silhouette before the rising fire, the white flash.

Our line is the arcade's row less 24 (the title's crop, tools/msxfront.py TITLE_TOP); a VBL is an
arcade frame. The film is a stream of commands for msx/far3.asm fr_film (blob FILM, read at 8000h):

  00                    the end
  01 n                  till n VBLs after the last 01's target (none when late: the film keeps the
                        arcade's time; the inputs read at each VBL: a press ends the film)
  02 + 32 bytes         the palette
  03 a h l n + n bytes  n bytes written to VRAM from A16-A14 = a, A13-A0 = h l
  04 + 15 bytes         a VDP command (R#32-R#46), after the last one is done
  05 r                  R#2 = r at the next VBL (the page shown), after the last command is done
  06                    the next bank, from its start
  07                    till the last VDP command is done (before bytes it would cover)

The phases (docs/ARCADE_ANALYSIS.md, "The attract's film"):
- The holster (1040-1248) on page 1: its picture written while the palette is black; the arcade's fade
  in (1045-1059, a step every 2 frames), its panel opening (1092-1108) and the hand drawing the gun
  (1119-1151) as the bytes that change each frame; the fade out (1190-1246). One palette: the frames'
  colours (26) to 15 by k-means; each fade step's palette is each entry's pixels' colour in that frame.
- The gun (1265-1332): its picture (frame 1289) kept in page 3; it rises 3 rows a frame from behind row
  111: here a step every 2 VBLs, each an HMMM of the rows shown into the page not shown, then shown
  (pages 1 and 2). The shots (1310-1332): the small flash and the big one, 2 frames each, in the two
  pages, shown in turn (the arcade's slide also moves a pixel or two every frame: left out).
- The silhouette (1334-1391): the fire (frame 1352's) kept in page 3, rising from the bottom (the
  arcade's edge rows, a step every 3 frames: an HMMM of its rows into the page not shown, the silhouette
  over it by an LMMM with TIMP, then shown); then each 3 frames a palette as the arcade's brightens to
  cream (each entry's pixels' colour in that frame); black; a white frame (1390-1391).

The story's pictures (pages 2 and 3) are lost: msx/far3.asm loads them again at the start.

usage: msxfilm.py <frames dir (frame 1030 = 0000.png)> <out dir>
writes <out>/film.bin (8 KiB banks) and <out>/film.inc
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msxfront import dist, hmmm, hmmv, kmeans_pal, lab, to3  # noqa: E402

FIRST = 1030                # the frame of 0000.png
DY = -24                    # our line from the arcade's row
BANK = 8192
P1, P2, P3 = 256, 512, 768  # pages 1-3's first lines
GUN_Y = P3                  # the gun's picture (66 rows) in page 3
FIRE_Y = P3                 # the fire (128 rows), after the gun's rise
SIL_Y = P3 + 128            # the silhouette (64 rows)


class Film:
    def __init__(self) -> None:
        self.banks = [bytearray()]
        self.frame = 1040       # the arcade frame the stream has reached
        self.busy = False       # a VDP command since the last sync

    def emit(self, b: bytes) -> None:
        if len(self.banks[-1]) + len(b) > BANK - 1:
            self.banks[-1] += b"\x06"
            self.banks[-1] += bytes(BANK - len(self.banks[-1]))
            self.banks.append(bytearray())
        self.banks[-1] += b

    def to(self, frame: int) -> None:
        """Wait till the arcade's frame."""
        n = frame - self.frame
        if n < 0:
            raise SystemExit(f"film: frame {frame} before {self.frame}")
        while n > 0:
            k = min(n, 255)
            self.emit(bytes([1, k]))
            n -= k
        self.frame = frame

    def pal(self, cols: list[tuple[int, int, int]]) -> None:
        cols = list(cols) + [(0, 0, 0)] * (16 - len(cols))
        self.emit(b"\x02" + b"".join(bytes([r << 4 | b, g]) for r, g, b in cols[:16]))

    def cmd(self, rec: bytes) -> None:
        self.emit(b"\x04" + rec)
        self.busy = True

    def show(self, line0: int) -> None:
        self.emit(bytes([5, ((line0 // 256) << 5) | 0x1F]))
        self.busy = False

    def write(self, line: int, col: int, data: bytes) -> None:
        """Bytes to VRAM at a page line (0-1023), byte column (0-127)."""
        at = line * 128 + col
        if self.busy:
            self.emit(b"\x07")
            self.busy = False
        for i in range(0, len(data), 255):
            a = at + i
            part = data[i:i + 255]
            self.emit(bytes([3, a >> 14, (a >> 8) & 0x3F, a & 0xFF, len(part)]) + part)

    def diff(self, old: np.ndarray, new: np.ndarray, line0: int) -> int:
        """The bytes of new (an n x 128 array of bytes, line 0 at the page line line0) that differ from
        old, in runs (a gap under 6 bytes joins two runs: a run costs 5 bytes); the bytes written."""
        sent = 0
        for y in range(new.shape[0]):
            ch = np.flatnonzero(old[y] != new[y])
            if not ch.size:
                continue
            runs, s, e = [], ch[0], ch[0]
            for c in ch[1:]:
                if c - e < 6:
                    e = c
                else:
                    runs.append((s, e))
                    s = e = c
            runs.append((s, e))
            for s, e in runs:
                self.write(line0 + y, int(s), bytes(new[y, s:e + 1]))
                sent += e - s + 1
        return sent

    def end(self) -> bytes:
        self.emit(b"\x00")
        out = b"".join(bytes(b) for b in self.banks[:-1]) + bytes(self.banks[-1])
        return out


def frame(d: Path, f: int) -> np.ndarray:
    return np.asarray(Image.open(d / f"{f - FIRST:04d}.png").convert("RGB")).astype(int)


def pack(ent: np.ndarray) -> np.ndarray:
    """Entries (rows x 256) to bytes (rows x 128): the left pixel in the high nibble."""
    return (ent[:, 0::2] << 4 | ent[:, 1::2]).astype(np.uint8)


class Pal:
    """Entries for a set of frames' colours (entry 0 black; from entry `first` the k-means colours), each
    colour's entry by CIELAB nearness."""

    def __init__(self, pix: np.ndarray, first: int = 1) -> None:
        cols = np.unique(pix.reshape(-1, 3), axis=0)
        dark = cols.sum(1) <= 3
        self.first = first
        self.msx = [(0, 0, 0)] * first + kmeans_pal(cols[~dark], min(16 - first, int((~dark).sum())))
        levels = np.array([round(v * 255 / 7) for v in range(8)])
        self.lab = lab(levels[np.array(self.msx)].astype(float))
        self.map: dict[tuple[int, int, int], int] = {}

    @classmethod
    def sets(cls, groups: list[tuple[np.ndarray, int]]) -> "Pal":
        """Entries by quota: each group's colours (not in an earlier group) get its own k entries and
        keep to them (the gun's dark greys apart from its flash's yellows)."""
        self = cls.__new__(cls)
        self.first = 1
        self.msx = [(0, 0, 0)]
        self.map = {}
        levels = np.array([round(v * 255 / 7) for v in range(8)])
        seen: set = set()
        for pix, k in groups:
            cols = [c for c in np.unique(pix.reshape(-1, 3), axis=0) if c.sum() > 3 and tuple(c) not in seen]
            cols = np.array(cols)
            n0 = len(self.msx)
            self.msx += kmeans_pal(cols, min(k, len(cols)))
            gl = lab(levels[np.array(self.msx[n0:])].astype(float))
            for c in cols:
                seen.add(tuple(c))
                self.map[tuple(int(v) for v in c)] = n0 + int(np.argmin(dist(gl, lab(c.astype(float)))))
        self.lab = lab(levels[np.array(self.msx)].astype(float))
        return self

    def entry(self, c: tuple[int, int, int]) -> int:
        if c not in self.map:
            if sum(c) <= 3:
                self.map[c] = 0
            else:
                d = dist(self.lab[self.first:], lab(np.array(c, dtype=float)))
                self.map[c] = self.first + int(np.argmin(d))
        return self.map[c]

    def entries(self, rgb: np.ndarray) -> np.ndarray:
        cols, inv = np.unique(rgb.reshape(-1, 3), axis=0, return_inverse=True)
        ent = np.array([self.entry(tuple(int(v) for v in c)) for c in cols])
        return ent[inv.reshape(-1)].reshape(rgb.shape[:2])

    def step(self, ent: np.ndarray, rgb: np.ndarray, base: list, mask: np.ndarray | None = None
             ) -> list[tuple[int, int, int]]:
        """Each entry's colour in a frame of the same picture (a fade's step): its pixels' commonest
        colour there, in 3 bits; an entry with no pixel keeps base's."""
        out = list(base)
        for e in range(1, 16):
            m = ent == e
            if mask is not None:
                m &= mask
            if not m.any():
                continue
            cols, n = np.unique(rgb[m].reshape(-1, 3), axis=0, return_counts=True)
            c = cols[int(np.argmax(n))]
            out[e] = (to3(c[0]), to3(c[1]), to3(c[2]))
        out[0] = (0, 0, 0)
        return out


def holster(film: Film, d: Path) -> None:
    rows = slice(120, 216)                   # the arcade's rows 120-215: our lines 96-191 of page 1
    y0 = 120 + DY
    frames = {f: frame(d, f)[rows] for f in range(1045, 1249)}
    pal = Pal(np.concatenate([frames[f] for f in (1059, 1100, 1108, 1151)]))
    ref = pal.entries(frames[1059])
    black = [(0, 0, 0)] * 16
    film.to(1040)
    film.pal(black)
    film.cmd(hmmv(0, P1, 256, 212))            # (PRIME DIRECTIVES away)
    film.show(P1)
    shown = pack(ref)
    film.diff(np.zeros_like(shown), shown, P1 + y0)
    last = None
    for f in range(1045, 1058, 2):             # the fade in (its last step the full palette)
        p = pal.step(ref, frames[f], black)
        if p != last:
            film.to(f)
            film.pal(p)
            last = p
    film.to(1059)
    film.pal(pal.msx)
    last = pal.msx
    for f in range(1061, 1190):                 # the panel and the hand
        new = pack(pal.entries(frames[f]))
        if (new != shown).any():
            film.to(f)
            film.diff(shown, new, P1 + y0)
            shown = new
    ent = pal.entries(frames[1189])
    for f in range(1190, 1248, 2):             # the fade out (each entry's colour in that frame)
        p = pal.step(ent, frames[f], black)
        if p != last:
            film.to(f)
            film.pal(p)
            last = p
    film.to(1248)
    film.pal(black)


def gun(film: Film, d: Path, meanwhile: list) -> None:
    """The gun's rise and its shots."""
    top, bot = 38, 104                          # the gun's rows at its place (frame 1289), x 126-255
    x0, w = 126, 130
    f1289, f1310, f1312 = frame(d, 1289), frame(d, 1310), frame(d, 1312)
    pal = Pal.sets([(f1289[24:112], 6), (np.concatenate([f1310[24:112], f1312[24:112]]), 9)])
    gun_ent = pal.entries(f1289[top:bot, x0:x0 + w])
    film.cmd(hmmv(0, P2, 256, 212))
    film.cmd(hmmv(0, P3, 256, 192))
    film.cmd(hmmv(0, P1, 256, 212))
    gun_b = pack(np.pad(gun_ent, ((0, 0), (x0, 256 - x0 - w))))
    film.diff(np.zeros_like(gun_b), gun_b, GUN_Y)
    film.to(1264)
    film.pal(pal.msx)
    # the rise: the gun's top row each frame (3 rows a frame from 108 up), shown to row 111; a step
    # every 2 VBLs into the page not shown, the rows its older place left black
    gh = bot - top
    hidden = P2
    old: dict[int, int | None] = {P1: None, P2: None}
    tops = {}
    for f in range(1265, 1290):
        nz = np.flatnonzero(frame(d, f)[:112, x0:].sum((1, 2)))
        tops[f] = int(nz[0]) if nz.size else 112
    steps = list(range(1266, 1290, 2)) + [1289]
    for f in steps:
        t = tops[f]
        vis = min(gh, 112 - t)
        film.to(f - 1)
        if vis > 0:
            film.cmd(hmmm(x0, GUN_Y, x0, hidden + t + DY, w, vis))
        ot = old[hidden]
        if ot is not None and min(112, ot + gh) > t + vis:
            film.cmd(hmmv(x0, hidden + t + vis + DY, w, min(112, ot + gh) - t - vis))
        old[hidden] = t
        film.show(hidden)
        hidden = P1 if hidden == P2 else P2
    shown = P1 if hidden == P2 else P2        # the gun at its place there
    film.to(1290)
    film.cmd(hmmm(0, shown + top + DY, 0, hidden + top + DY, 256, 112 - top))
    film.cmd(hmmv(0, P3, 256, 192))              # (page 3 black for the fire: the gun's picture done)
    base = pack(pal.entries(f1289[24:112]))      # (our lines 0-87)
    small = pack(pal.entries(f1310[24:112]))
    big = pack(pal.entries(f1312[24:112]))
    hammer = pack(pal.entries(frame(d, 1309)[24:112]))
    film.diff(base, small, hidden)               # the small flash in the page not shown
    film.to(1308)
    film.diff(base, hammer, shown)               # (1309: the hammer)
    film.show(hidden)                            # (1310: the small flash)
    film.to(1310)
    film.diff(hammer, big, shown)                # the big flash in the other page
    small_pg, big_pg = hidden, shown
    per = (len(meanwhile) + 10) // 11            # (the fire's rows meanwhile: page 3 is free now)
    for k in range(6):                           # small 1310-1311, big 1312-1313, ...; 1332 big
        film.to(1311 + 4 * k)
        film.show(big_pg)
        for args in meanwhile[:per]:
            film.diff(*args)
        del meanwhile[:per]
        film.to(1313 + 4 * k)
        if k < 5:
            film.show(small_pg)
            for args in meanwhile[:per]:
                film.diff(*args)
            del meanwhile[:per]
    for args in meanwhile:
        film.diff(*args)


def fire_data(d: Path) -> tuple:
    rows = slice(56, 184)                        # the fire's window: our lines 32-159
    y0 = 56 + DY
    f1352 = frame(d, 1352)[rows]
    sil = (f1352 == 1).all(2)
    ys, xs = np.nonzero(sil)
    sx0, sx1 = int(xs.min()) & ~1, (int(xs.max()) + 2) & ~1
    sy0, sy1 = int(ys.min()), int(ys.max()) + 1
    fire = f1352.copy()
    for y, x in zip(ys, xs):                     # (under the silhouette: the texture 48 pixels left)
        fire[y, x] = f1352[y, x - 48] if x >= 48 else f1352[y, x + 48]
    pal = Pal(fire, first=2)                     # (entry 1: the silhouette, black)
    fire_e = pal.entries(fire)
    sil_e = np.zeros((sy1 - sy0, 256), dtype=int)
    sil_e[:, sx0:sx1] = np.where(sil[sy0:sy1, sx0:sx1], 1, 0)
    fb, sb = pack(fire_e), pack(sil_e)
    chunks = [(np.zeros((8, 128), np.uint8), fb[y:y + 8], FIRE_Y + y) for y in range(0, 128, 8)]
    chunks += [(np.zeros((min(8, sy1 - sy0 - y), 128), np.uint8), sb[y:y + 8], SIL_Y + y)
               for y in range(0, sy1 - sy0, 8)]
    return chunks, (rows, y0, f1352, sil, sx0, sx1, sy0, sy1, pal, fire_e)


def silhouette(film: Film, d: Path, data: tuple) -> None:
    rows, y0, f1352, sil, sx0, sx1, sy0, sy1, pal, fire_e = data
    film.to(1333)
    film.pal([(0, 0, 0)] * 16)
    film.cmd(hmmv(0, P1, 256, 212))
    film.cmd(hmmv(0, P2, 256, 212))
    film.show(P1)
    hidden = P2
    pal_cols = pal.msx[:]
    pal_cols[1] = (0, 0, 0)
    first = True
    for f in (1334, 1337, 1340, 1343, 1346, 1349, 1352):
        a = frame(d, f)[rows]
        nz = np.flatnonzero((a.sum(2) > 3).any(1))
        e = int(nz[0]) if nz.size else 128       # the fire's edge: its rows e..127 of the window
        film.to(f - 1)
        film.cmd(hmmm(0, FIRE_Y, 0, hidden + y0 + e, 256, 128 - e))
        film.cmd(bytes([sx0, 0, SIL_Y & 255, SIL_Y >> 8, sx0, 0, (hidden + y0 + sy0) & 255,
                        (hidden + y0 + sy0) >> 8, sx1 - sx0, 0, sy1 - sy0, 0, 0, 0, 0x98]))
        film.show(hidden)
        if first:
            film.to(f)
            film.pal(pal_cols)
            first = False
        hidden = P1 if hidden == P2 else P2
    last = pal_cols
    for f in (1355, 1358, 1361, 1364, 1367, 1370):
        p = pal.step(fire_e, frame(d, f)[rows], pal_cols, ~sil)
        if p != last:
            film.to(f)
            film.pal(p)
            last = p
    film.to(1383)
    film.pal([(0, 0, 0)] * 16)
    film.to(1390)
    film.pal([(6, 6, 6)] * 16)
    film.to(1392)
    film.pal([(0, 0, 0)] * 16)
    film.emit(bytes([5, 0x1F]))                  # (the title's page, its palette from the caller)
    film.to(1393)


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    d, out = Path(argv[1]), Path(argv[2])
    film = Film()
    chunks, fire = fire_data(d)
    holster(film, d)
    gun(film, d, chunks)
    silhouette(film, d, fire)
    data = film.end()
    out.mkdir(parents=True, exist_ok=True)
    (out / "film.bin").write_bytes(data)
    nb = (len(data) + BANK - 1) // BANK
    (out / "film.inc").write_text("; generated by tools/msxfilm.py: the attract's film (blob FILM at 8000h)\n"
                                  f"FILM_BANKS: equ {nb}\n")
    print(f"{out}/film.bin: {len(data)} bytes, {nb} banks, {film.frame - 1040} VBLs")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
