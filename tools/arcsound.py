#!/usr/bin/env python3
"""The arcade's sound, from MAME's capture of the sound CPU's chip writes (tools/mameplayer.lua with
MAMEPLAYER_SOUND=1: build/mame/player/sound.txt; docs/SOUND_PLAN.md): the YM3812 (OPL2, the music's
9 FM voices), the YM2203 (OPN: 3 FM voices and the SSG, the effects) and the MSM6295 (the samples),
with the 68000's commands.

This module reads the capture into the chips' register writes and the notes each voice plays (key on
to key off: pitch, levels, the patch at its key on); `python tools/arcsound.py <capture> [from to]`
prints the commands and, for each OPL2 voice, its notes, range and patches in that time span.
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass, field

OPL_CLOCK = 3_000_000          # the YM3812 (MAME's robocop: 3 MHz)
OPN_CLOCK = 1_500_000          # the YM2203 (1.5 MHz)
OPL_SLOT = [0, 1, 2, 8, 9, 10, 16, 17, 18]     # a channel's modulator's slot offset; its carrier's + 3


@dataclass
class Note:
    voice: str                 # "opl0"-"opl8", "fm0"-"fm2"
    t0: float                  # key on (s)
    t1: float = None           # key off (s; None: still on at the end)
    freq: float = 0.0          # Hz at key on
    bends: list = field(default_factory=list)   # (t, Hz) pitch changes while on
    patch: tuple = ()          # the voice's operator registers at key on
    tl: int = 0                # the carrier's total level (attenuation, 0.75 dB steps) at key on


def read(path: str):
    """The capture: commands [(t, code)] and the writes [(t, chip, register, value)]."""
    cmds, writes = [], []
    addr = {"opn": 0, "opl": 0}
    for line in open(path):
        if line[0] == "#":
            continue
        t, _fr, chip, off, d = line.split()
        t, off, d = float(t), int(off, 16), int(d, 16)
        if chip == "req":
            continue
        if chip == "cmd":
            cmds.append((t, d))
        elif chip == "oki":
            writes.append((t, "oki", 0, d))
        elif off == 0:
            addr[chip] = d
        else:
            writes.append((t, chip, addr[chip], d))
    return cmds, writes


def opl_freq(fnum: int, block: int) -> float:
    return fnum * (2.0 ** (block - 20)) * OPL_CLOCK / 72.0


def opl_notes(writes):
    """Each OPL2 channel's notes, key on to key off, with its patch (the 2 slots' registers 20h, 40h,
    60h, 80h, E0h and the channel's C0h) at key on."""
    regs = [0] * 256
    on = [None] * 9
    out = []
    for t, chip, r, v in writes:
        if chip != "opl":
            continue
        prev = regs[r]
        regs[r] = v
        if 0xA0 <= r <= 0xA8 or 0xB0 <= r <= 0xB8:
            c = r & 0x0F
            fnum = regs[0xA0 + c] | (regs[0xB0 + c] & 3) << 8
            block = (regs[0xB0 + c] >> 2) & 7
            key = regs[0xB0 + c] & 0x20
            f = opl_freq(fnum, block)
            if r >= 0xB0 and key and not (prev & 0x20):
                m, k = OPL_SLOT[c], OPL_SLOT[c] + 3
                patch = tuple(regs[b + s] for s in (m, k) for b in (0x20, 0x40, 0x60, 0x80, 0xE0)) + (regs[0xC0 + c],)
                on[c] = Note(f"opl{c}", t, freq=f, patch=patch, tl=regs[0x40 + k] & 0x3F)
                out.append(on[c])
            elif r >= 0xB0 and not key and (prev & 0x20) and on[c]:
                on[c].t1 = t
                on[c] = None
            elif on[c] and abs(f - on[c].freq) > 0.01 and key:
                on[c].bends.append((t, f))
    return out


def midi(f: float) -> float:
    return 69 + 12 * math.log2(f / 440.0) if f > 0 else 0


def main(argv):
    path = argv[1] if len(argv) > 1 else "build/mame/player/sound.txt"
    t0, t1 = (float(argv[2]), float(argv[3])) if len(argv) > 3 else (0.0, 1e9)
    cmds, writes = read(path)
    print("commands:", " ".join(f"{t:.2f}:{c:02x}" for t, c in cmds if t0 <= t < t1 and (0x30 <= c <= 0x3F or c >= 0xC0 or c == 1)))
    notes = [n for n in opl_notes(writes) if t0 <= n.t0 < t1]
    patches = {}
    for c in range(9):
        ns = [n for n in notes if n.voice == f"opl{c}"]
        if not ns:
            print(f"opl{c}: none")
            continue
        ps = sorted({n.patch for n in ns}, key=lambda p: -sum(1 for n in ns if n.patch == p))
        for p in ps:
            patches.setdefault(p, len(patches))
        lens = [n.t1 - n.t0 for n in ns if n.t1]
        ms = [midi(n.freq) for n in ns]
        print(f"opl{c}: {len(ns)} notes, MIDI {min(ms):.0f}-{max(ms):.0f}, length median "
              f"{sorted(lens)[len(lens) // 2] * 1000 if lens else 0:.0f} ms, TL {min(n.tl for n in ns)}-"
              f"{max(n.tl for n in ns)}, patches {[patches[p] for p in ps]}, bends {sum(len(n.bends) for n in ns)}")
    for p, i in patches.items():
        print(f"patch {i}: " + " ".join(f"{v:02x}" for v in p))


if __name__ == "__main__":
    main(sys.argv)
