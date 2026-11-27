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
2 the voices, 3 the stage clear's voice and jingle; his shots 1: GUN_PRI), the SCC volume (the arcade's level; his shots 15: GUN; the jingle the
music's: MUSIC_CMDS). Then the pairs' rows (PAIRS, 50h on: no command reaches them, msx/sound.asm
pcm_req turns 50h-63h into commands): two commands the arcade sends in one frame and the OKI plays at
once, recorded together by MAME (tools/mamesound.lua "cmd+cmd2/us": the 68000's own gap) and played
as one sound, after every other sound in the blob (their places unchanged).

Map 7's (M7_CMDS: the president's dialogue's $4B, an OKI voice) go into a blob of their own, sfx_m7.bin (each from
a bank's start, within BANK_NEW: the player never changes banks in them), placed by mkrom.py as the high blob SM7
with map 7 only; their rows are `if M7_ON` in sfx_tab.inc (bank SM7_BANK - SFX_BANK). The product (M7_ON 0) keeps
sfx.bin and its table byte for byte, and the M7_ON 1 image moves nothing but EN2 (one bank).

  python tools/msxsfx.py build <capture dir> <out dir>       sfx.bin, sfx_m7.bin, sfx_tab.inc, sfx.txt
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
PAGE = 6144                      # the bytes of a bank the effects use: A000h-B7FFh. They are read with
                                 # bank 3Fh at 9000h (the SCC on), and the MSX Pico+ then shows the
                                 # SCC's registers at B800h-BFFFh too (robocop2's docs/PICO_CACHE.md)
OVERLAP = 64
BANK_NEW = PAGE - OVERLAP        # 6080 new bytes a bank (msx/sound.asm BANK_NEW)
PAD = 64                         # zero samples after each sound
FLOOR_DB = -40.0                 # a sound's end: its last sample above its peak less this
GAIN = 127.0 / 24250.0           # MAME's 16-bit output to the SCC's at volume 15 (the loudest voice at
                                 # full); each sound uses all 8 bits, its level the SCC's volume
CMDS = list(range(0x05, 0x31)) + [0x3B] + list(range(0x3E, 0x50))
SHOTS = {0x07, 0x18, 0x09, 0x0A, 0x0F, 0x10, 0x0A, 0x14, 0x28, 0x11}   # his shots, the enemies' bullets
# The sounds stage 1 asks for (docs/ARCADE_ANALYSIS.md, "The sound requests"; msx/sound.asm pq_pseudo,
# x_en_snd, msx/ed209.asm ed_vtab): only these are in the blob, 31 of the 55 (30 of their 54 s), so
# that the 1 MiB image holds them below B800h; the other stages' come back with them. The stops
# (no sound: they silence an FM voice's effect) are all kept.
STAGE_CMDS = {0x06, 0x07, 0x08, 0x09, 0x0A, 0x0B, 0x0D, 0x0F, 0x10, 0x11, 0x14, 0x16, 0x18, 0x20, 0x25,
              0x28, 0x30, 0x3B, 0x3E, 0x3F, 0x40, 0x42, 0x43, 0x44, 0x45, 0x47, 0x48, 0x49, 0x4A,
              0x4C, 0x4E}
# The attract's (2026-11-11, MAME from power-on: build/mame/attractsnd): the static's crackle $2E a letter
# every 2 frames, the voice $41 at PRIME DIRECTIVES, $2F as they and COMMAND.COM end, the holster $4A,
# the gun's shots $07 and $24, the voice $46 at the title; $4A and $07 are stage 1's too. The ROM is
# 2 MiB from test59 on.
ATTRACT_CMDS = {0x2E, 0x41, 0x2F, 0x24, 0x46}
STAGE_CMDS |= ATTRACT_CMDS
# Map 2's (F5's b2, MAP2_TRUTH.md 9): the hostage taker's voice $4D at his first tick in view and the freed
# hostage's $4F ($47, a hostage killed, and $0F, the taker's shot, are stage 1's already); the chainsaw $13
# (F5's b3b: asked on both ticks of each thrust, the second starting it again)
MAP2_CMDS = {0x4D, 0x4F, 0x13, 0x19, 0x1A}   # (F5's b6: the van's stop, $19 and $1A in one tick)
STAGE_CMDS |= MAP2_CMDS
# Map 4's (F7t1h): the magnet's drop $12 (obj_21_sound $930A: at each drop's start near the camera; msx/magnet.asm
# mg_sound asks for it), silent in the port until then
MAP4_CMDS = {0x12}
STAGE_CMDS |= MAP4_CMDS
# His shots by weapon (player_attack's $185E7: $07, $18, $09, $0A) at the SCC's full volume: against the
# music every effect here is some 18 dB under the arcade's balance (2026-11-10, openMSX against MAME:
# one SCC voice at full is the ceiling), and the user asked for his gun louder. At 15 weapons 1-3 come
# within 1 dB of the arcade's balance; weapon 0's shot (17.5 dB over the music in the arcade) stays
# short, so it is soft-clipped too (tanh, CLIP: +2.3 dB, its error 15 dB under it).
GUN = (0x07, 0x18, 0x09, 0x0A)
GUN_ROW = {0x0A: 0x04}           # weapon 3's own row: $0A is also the enemies' projectiles 0, 3 and 8 (at
                                 # their level); $04 plays nothing in the arcade (msx/sound.asm pq_pseudo)
CLIP = {0x07: 2.0, 0x41: 2.0, 0x46: 2.0, 0x4A: 2.0}
# The attract's voices (RoboCop's: PRIME DIRECTIVES' $41, the title's $46, the holster $4A) at the SCC's
# full volume, soft-clipped as his shot (test64, the user: "o volume da voz do robocop na intro está
# baixa demais"; MAME: $41 11.7 dB over the attract's tune, test63 1.1 dB; tools/msxmusic.py lowers the
# tune 4 dB so that the voice at the SCC's full stands that far over it)
FULL = {0x41, 0x46, 0x4A}
GUN_PRI = 1                      # his shots' priority: the other effects' (one slot: the newer plays),
                                 # over the enemies' bullets (0), under the voices (2)
# The stage-clear jingle ($3B, the YM3812's: music) at the MSX music's level, not the effects': the
# effects' scale (GAIN) is BALANCE_DB under the music the MSX plays (2026-11-10, openMSX against MAME,
# stage 1's tune: 690 against the arcade's 671 there, every effect 17.7 dB under its arcade balance),
# whole (7 s; the other commands' 4 s cut it) and above every effect (TOP)
MUSIC_CMDS = {0x3B}
TOP = {0x4C, 0x3B}               # the stage's clear, its voice and its jingle: priority 3 (a thug's cry
                                 # cut the voice in test38's first build: the port's thugs still come)
BALANCE_DB = 17.7
SPAN = {0x3B: 7.0}               # seconds of a command (else 4)
# His punch's $3F and the cry of the thug it kills, sent in one frame (map 1's MAME walk: 18 pairs with
# $48, 2 with $49), each OKI sample on its own voice: the one slot played the cry alone (the user,
# 2026-11-14: his punch was never heard). The pair (first << 8 | second) -> its row: the cry's + 8
# (msx/sound.asm pq_cmd plays it when the cry comes in the batch that asked for $3F, not yet started).
PAIRS = {0x3F48: 0x50, 0x3F49: 0x51}
ROWS = 0x50 + len(PAIRS)
# Map 7's (F12c18): the president's dialogue sends $4B with its third line, "[Murphy, Alex Murphy!!]" (talk7, REA
# $1BCDA): the OKI's phrase $0D alone (build/mame/sfx/sound.txt: oki 8D, then channel 4), a voice. Only in sfx7.bin.
M7_CMDS = (0x4B,)


def capture(cap: Path):
    """Each command's span in the capture: {cmd: (t0, t1, channels used, channels keyed off)}; a pair's
    (its second command's line has offset 1) under first << 8 | second."""
    spans, cur, addr = {}, None, 0
    for line in open(cap / "sound.txt"):
        if line[0] == "#":
            continue
        t, _tick, chip, off, d = line.split()
        t, off, d = float(t), int(off, 16), int(d, 16)
        if chip == "cmd":
            if off == 1 and cur is not None:
                cur[0] = cur[0] << 8 | d
                continue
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
        spans[cur[0]] = (cur[1], cur[1] + SPAN.get(cur[0], 4.0), cur[2], cur[3])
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


def sound_of(x, fs, t0, t1, drive=0.0):
    """The command's sound from its command on: trimmed at its start and end, at RATE, 8 bits (with
    `drive`, soft-clipped: 127 tanh(drive y / 127) / tanh(drive))."""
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
    if drive:
        y = 127 * np.tanh(drive * y / 127) / np.tanh(drive)
    clipped = int(np.sum(np.abs(y) > 127.5))
    return np.clip(np.round(y), -127, 127).astype(np.int8), clipped, peak, vol


def priority(cmd, used):
    if cmd in TOP:
        return 3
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
        got = sound_of(x, fs, t0, min(t1, t0 + SPAN.get(cmd, 4.0)), CLIP.get(cmd, 0.0))
        if got is None:
            if off and not used:          # a stop: its key offs silence those FM voices' effects
                table[cmd] = (0, 0, 0x80 | off, 0, 0)
                report.append(f"${cmd:02X}: stop, FM voices {off:03b}")
            continue
        if cmd not in STAGE_CMDS:
            continue
        pcm, clipped, peak, vol = got
        if cmd in MUSIC_CMDS:
            vol = min(15, round(vol * 10 ** (BALANCE_DB / 20)))
        if cmd in FULL:
            vol = 15
        o = len(stream)
        stream += pcm.tobytes() + bytes(PAD)
        table[cmd] = (o, len(pcm) + PAD, used, priority(cmd, used), vol)
        gun = ""
        if cmd in GUN:
            row = GUN_ROW.get(cmd, cmd)
            table[row] = (o, len(pcm) + PAD, used, GUN_PRI, 15)
            gun = (f"; his shot (row ${row:02X}): priority {GUN_PRI}, volume 15"
                   + (f", soft-clipped x{CLIP[cmd]}" if cmd in CLIP else ""))
        report.append(f"${cmd:02X}: {len(pcm) / RATE:5.2f} s, channels {used:07b}, priority "
                      f"{priority(cmd, used)}, peak {peak:6.0f}, volume {vol}, clipped {clipped}{gun}")
    for pair, row in PAIRS.items():     # (after every sound: their places stay as they were)
        if pair not in spans:
            raise SystemExit(f"{cap}: no pair ${pair:04X} in the capture (make sfx records it)")
        t0, t1, used, off = spans[pair]
        pcm, clipped, peak, vol = sound_of(x, fs, t0, min(t1, t0 + SPAN.get(pair, 4.0)))
        o = len(stream)
        stream += pcm.tobytes() + bytes(PAD)
        table[row] = (o, len(pcm) + PAD, used, priority(pair, used), vol)
        report.append(f"${pair >> 8:02X}+${pair & 255:02X} (row ${row:02X}): {len(pcm) / RATE:5.2f} s, channels "
                      f"{used:07b}, priority {priority(pair, used)}, peak {peak:6.0f}, volume {vol}, "
                      f"clipped {clipped}")
    table[0x01] = (0, 0, 0xFF, 0, 0)    # $01: every sound off
    m7, table7 = bytearray(), {}
    for cmd in M7_CMDS:                 # (map 7's: sfx_m7.bin, each from a bank's start)
        t0, t1, used, off = spans[cmd]
        pcm, clipped, peak, vol = sound_of(x, fs, t0, min(t1, t0 + SPAN.get(cmd, 4.0)), CLIP.get(cmd, 0.0))
        n = len(pcm) + PAD
        if n > BANK_NEW:
            raise SystemExit(f"msxsfx: ${cmd:02X} ({n} samples) needs more than a bank")
        table7[cmd] = (len(m7) // BANK, n, used, priority(cmd, used), vol)
        m7 += (pcm.tobytes() + bytes(PAD)).ljust(BANK, b"\0")
        report.append(f"${cmd:02X} (map 7, sfx_m7.bin bank {table7[cmd][0]}): {len(pcm) / RATE:5.2f} s, channels "
                      f"{used:07b}, priority {priority(cmd, used)}, peak {peak:6.0f}, volume {vol}, clipped {clipped}")

    def layout(st):
        n = (len(st) + BANK_NEW - 1) // BANK_NEW
        b = bytearray()
        padded = st + bytes(BANK)
        for k in range(n):
            b += padded[k * BANK_NEW:k * BANK_NEW + PAGE] + bytes(BANK - PAGE)
        return b, n
    blob, nb = layout(stream)
    (out / "sfx.bin").write_bytes(blob)
    (out / "sfx_m7.bin").write_bytes(m7)
    lines = ["; generated by tools/msxsfx.py: per command 0-4Fh the bank (from SFX_BANK), the address,",
             "; the length in samples (0: none), the arcade's channels (bit 7: a stop), the priority, the",
             f"; SCC volume; then the pairs' rows 50h-{ROWS - 1:02X}h",
             "sfx_tab:"]
    names = {row: f"${pair >> 8:02X}+${pair & 255:02X}" for pair, row in PAIRS.items()}
    def row(t, cmd, note=""):
        o, n, used, pri, vol = t.get(cmd, (0, 0, 0, 0, 0))
        bank, addr = o // BANK_NEW, 0xA000 + o % BANK_NEW
        return (f"        db {bank},{addr & 255},{addr >> 8},{n & 255},{n >> 8},{used},{pri},{vol}"
                f"   ; {names.get(cmd, f'${cmd:02X}')}{note}")
    for cmd in range(ROWS):
        if cmd in table7:
            k, n, used, pri, vol = table7[cmd]
            lines += ["        if M7_ON", f"        db SM7_BANK-SFX_BANK+{k},0,0A0h,{n & 255},{n >> 8},{used},{pri},{vol}"
                      f"   ; ${cmd:02X} (map 7: sfx_m7.bin, the high blob SM7)", "        else", row(table, cmd),
                      "        endif"]
        else:
            lines.append(row(table, cmd))
    (out / "sfx_tab.inc").write_text("\n".join(lines) + "\n")
    (out / "sfx.txt").write_text("\n".join(report) + f"\n{len(stream)} bytes, {nb} banks; sfx_m7.bin "
                                 f"{len(m7) // BANK} banks\n")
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
        t1 = min(t1, t0 + SPAN.get(c, 4.0))
        got = sound_of(x, fs, t0, t1, CLIP.get(c, 0.0) if side == "msx" else 0.0)
        if not got:
            continue
        if side == "arcade":
            seg = x[int(t0 * fs):int(t1 * fs)]
            loud = np.nonzero(np.abs(seg) > np.abs(seg).max() * 10 ** (FLOOR_DB / 20))[0]
            seg = seg[max(0, loud[0] - int(0.001 * fs)):loud[-1] + int(0.010 * fs)]
            y = np.interp(np.arange(int(len(seg) * 44100 / fs)) * fs / 44100, np.arange(len(seg)), seg)
            parts += [y / 32768.0]
        else:
            vol = 15 if c in GUN and c not in GUN_ROW else got[3]          # (as the ROM plays it)
            if c in MUSIC_CMDS:
                vol = min(15, round(vol * 10 ** (BALANCE_DB / 20)))
            parts += [scc_out(got[0], vol) * (16 / 15) / GAIN / 32768.0]   # (MAME's scale)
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
