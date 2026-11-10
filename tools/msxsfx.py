#!/usr/bin/env python3
"""The arcade's sound effects and voices for the MSX (docs/SOUND_PLAN.md, "The sound effects").

Each sound command ($05-$30, $3E-$4F) recorded alone by MAME (tools/mamesound.lua, `make sound`:
build/mame/sound/sound.wav and the chips' writes in sound.txt) becomes 8-bit PCM at the rate the MSX
plays it (msx/sound.asm: an SCC channel's waveform as a ring, a sample every 456 clocks, two display
lines: 7849.9 Hz). The arcade's own sound, then: its YM2203 effects (FM, the 3-slot mode's metallic
hits, the SSG) and its OKI voices alike.

The blob (sfx.bin): the commands' PCM one after another, each followed by PAD zero samples (the
player writes ahead of the waveform's read point and plays on past a sound's end), laid out in banks
of BANK_NEW new bytes, each bank ending with the next one's first OVERLAP bytes (a write of up to 48
samples never crosses a bank: msx/sound.asm moves to the next bank once past BANK_NEW).

The table (sfx_tab.inc, in msx/sound.asm's bank): per command 0-4Fh 8 bytes: the bank (from
SFX_BANK), the address (A000h + offset), the length in samples (with the padding; 0: no sound), the
arcade channels it uses (bits 0-2 the YM2203's FM voices, 3-5 its SSG voices, 6 the OKI; bit 7 a stop
command: the channels it silences), the priority (0 his shots and the bullets, 1 the other effects,
2 the voices), 0.

  python tools/msxsfx.py build <capture dir> <out dir>       sfx.bin, sfx_tab.inc, sfx.txt
  python tools/msxsfx.py preview <capture dir> arcade|msx <out.wav> CMD...  the commands one after
                                another, as MAME recorded them or as the SCC plays them
"""
from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np

SCC_CLOCK = 3579545
PERIOD = 456                     # SCC clocks a sample (P + 1; two lines of 228 CPU clocks)
RATE = SCC_CLOCK / PERIOD        # 7849.9 Hz
BANK = 8192
OVERLAP = 64
BANK_NEW = BANK - OVERLAP        # 8128 new bytes a bank
PAD = 64                         # zero samples after each sound
FLOOR_DB = -40.0                 # a sound's end: its last sample above its peak less this
GAIN = 127.0 / 24250.0           # MAME's 16-bit output to the SCC's at volume 15 (the loudest voice at
                                 # full); each sound uses all 8 bits, its level the SCC's volume
CMDS = list(range(0x05, 0x31)) + [0x3B] + list(range(0x3E, 0x50))
SHOTS = {0x07, 0x18, 0x09, 0x0A, 0x0F, 0x10, 0x0A, 0x14, 0x28, 0x11}   # his shots, the enemies' bullets


def capture(cap: Path):
    """Each command's span in the capture: {cmd: (t0, t1, channels used, channels keyed off)}."""
    spans, cur, addr = {}, None, 0
    for line in open(cap / "sound.txt"):
        if line[0] == "#":
            continue
        t, _tick, chip, off, d = line.split()
        t, off, d = float(t), int(off, 16), int(d, 16)
        if chip == "cmd":
            if cur is not None:
                spans[cur[0]] = (cur[1], t, cur[2], cur[3])
            cur = None if d == 1 else [d, t, 0, 0]
            continue
        if cur is None:
            continue
        if chip == "oki":
            if d & 0x80:
                cur[2] |= 0x40
        elif chip == "opn":
            if off == 0:
                addr = d
            elif addr == 0x28:
                if d & 0xF0:
                    cur[2] |= 1 << (d & 3)
                else:
                    cur[3] |= 1 << (d & 3)
            elif 8 <= addr <= 10 and d & 0x1F:
                cur[2] |= 8 << (addr - 8)
    if cur is not None:
        spans[cur[0]] = (cur[1], cur[1] + 4.0, cur[2], cur[3])
    return spans


def read_wav(path: Path):
    w = wave.open(str(path))
    assert w.getsampwidth() == 2
    x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64)
    if w.getnchannels() == 2:
        x = x.reshape(-1, 2).mean(axis=1)
    return x, w.getframerate()


def resample(x, fs_in, fs_out=RATE):
    """FFT resampling (a brick wall at the new Nyquist, its top 8 % tapered), zero margins against wrap."""
    if len(x) == 0:
        return x
    m = 2048
    xp = np.concatenate([np.zeros(m), x, np.zeros(m)])
    n_out = int(round(len(xp) * fs_out / fs_in))
    spec = np.fft.rfft(xp)
    keep = n_out // 2 + 1
    spec = spec[:keep].copy()
    taper = int(keep * 0.08)
    if taper:
        spec[keep - taper:] *= 0.5 * (1 + np.cos(np.linspace(0, np.pi, taper)))
    y = np.fft.irfft(spec, n_out) * (n_out / len(xp))
    mo = int(round(m * fs_out / fs_in))
    return y[mo:mo + int(round(len(x) * fs_out / fs_in))]


def sound_of(x, fs, t0, t1):
    """The command's sound from its command on: trimmed at its start and end, at RATE, 8 bits."""
    seg = x[int(t0 * fs):int(t1 * fs)]
    if len(seg) == 0 or np.abs(seg).max() < 64:
        return None
    peak = np.abs(seg).max()
    loud = np.nonzero(np.abs(seg) > peak * 10 ** (FLOOR_DB / 20))[0]
    a = max(0, loud[0] - int(0.001 * fs))
    b = min(len(seg), loud[-1] + int(0.010 * fs))
    y = resample(seg[a:b], fs) * GAIN
    vol = int(min(15, max(1, np.ceil(15 * np.abs(y).max() / 127.0))))
    y = y * 15 / vol
    clipped = int(np.sum(np.abs(y) > 127.5))
    return np.clip(np.round(y), -127, 127).astype(np.int8), clipped, peak, vol


def priority(cmd, used):
    if cmd in SHOTS:
        return 0
    return 2 if used & 0x40 else 1


def build(cap: Path, out: Path):
    spans = capture(cap)
    x, fs = read_wav(cap / "sound.wav")
    stream = bytearray()
    table = {}
    report = []
    for cmd in CMDS:
        if cmd not in spans:
            continue
        t0, t1, used, off = spans[cmd]
        got = sound_of(x, fs, t0, min(t1, t0 + 4.0))
        if got is None:
            if off and not used:          # a stop: its key offs silence those FM voices' effects
                table[cmd] = (0, 0, 0x80 | off, 0, 0)
                report.append(f"${cmd:02X}: stop, FM voices {off:03b}")
            continue
        pcm, clipped, peak, vol = got
        o = len(stream)
        stream += pcm.tobytes() + bytes(PAD)
        table[cmd] = (o, len(pcm) + PAD, used, priority(cmd, used), vol)
        report.append(f"${cmd:02X}: {len(pcm) / RATE:5.2f} s, channels {used:07b}, priority "
                      f"{priority(cmd, used)}, peak {peak:6.0f}, volume {vol}, clipped {clipped}")
    table[0x01] = (0, 0, 0xFF, 0, 0)    # $01: every sound off
    nb = (len(stream) + BANK_NEW - 1) // BANK_NEW
    blob = bytearray()
    padded = stream + bytes(BANK)
    for k in range(nb):
        blob += padded[k * BANK_NEW:k * BANK_NEW + BANK]
    (out / "sfx.bin").write_bytes(blob)
    lines = ["; generated by tools/msxsfx.py: per command 0-4Fh the bank (from SFX_BANK), the address,",
             "; the length in samples (0: none), the arcade's channels (bit 7: a stop), the priority, the",
             "; SCC volume",
             "sfx_tab:"]
    for cmd in range(0x50):
        o, n, used, pri, vol = table.get(cmd, (0, 0, 0, 0, 0))
        bank, addr = o // BANK_NEW, 0xA000 + o % BANK_NEW
        lines.append(f"        db {bank},{addr & 255},{addr >> 8},{n & 255},{n >> 8},{used},{pri},{vol}"
                     f"   ; ${cmd:02X}")
    (out / "sfx_tab.inc").write_text("\n".join(lines) + "\n")
    (out / "sfx.txt").write_text("\n".join(report) + f"\n{len(stream)} bytes, {nb} banks\n")
    print(f"{out / 'sfx.bin'}: {len(blob)} bytes, {nb} banks, {len(table)} commands, "
          f"{len(stream) / RATE:.1f} s of sound")


def scc_out(pcm, vol, rate_out=44100):
    """The SCC's output for a sound: each sample (w x volume) >> 4 (the chip's 8 bits after its volume),
    held for its 456 clocks, at rate_out."""
    q = (pcm.astype(np.int32) * vol) >> 4
    t = np.arange(int(len(q) * rate_out / RATE))
    return q[np.minimum(len(q) - 1, (t * RATE / rate_out).astype(int))].astype(np.float64)


def preview(cap: Path, wav_out: Path, cmds, side="msx"):
    """The commands' sounds one after another (0.4 s apart), as MAME recorded them (side "arcade") or
    as the SCC plays them (side "msx": the converted PCM through scc_out), both at 44.1 kHz."""
    spans = capture(cap)
    x, fs = read_wav(cap / "sound.wav")
    parts = []
    for c in cmds:
        t0, t1, used, off = spans[c]
        got = sound_of(x, fs, t0, min(t1, t0 + 4.0))
        if not got:
            continue
        if side == "arcade":
            seg = x[int(t0 * fs):int(min(t1, t0 + 4.0) * fs)]
            loud = np.nonzero(np.abs(seg) > np.abs(seg).max() * 10 ** (FLOOR_DB / 20))[0]
            seg = seg[max(0, loud[0] - int(0.001 * fs)):loud[-1] + int(0.010 * fs)]
            y = np.interp(np.arange(int(len(seg) * 44100 / fs)) * fs / 44100, np.arange(len(seg)), seg)
            parts += [y / 32768.0]
        else:
            parts += [scc_out(got[0], got[3]) * (16 / 15) / GAIN / 32768.0]   # (MAME's scale)
        parts += [np.zeros(int(44100 * 0.4))]
    y = np.concatenate(parts)
    w = wave.open(str(wav_out), "w")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(44100)
    w.writeframes(np.clip(np.round(y * 32767), -32768, 32767).astype("<i2").tobytes())
    w.close()


def main(argv):
    if len(argv) >= 4 and argv[1] == "build":
        build(Path(argv[2]), Path(argv[3]))
    elif len(argv) >= 6 and argv[1] == "preview":
        preview(Path(argv[2]), Path(argv[4]), [int(c, 16) for c in argv[5:]], argv[3])
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
