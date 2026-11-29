#!/usr/bin/env python3
"""The arcade's in-game sound effects as SCC voices with PSG noise, for the MSX2 and the MSX2+
(docs/SPEED_PLAN.md S1, robocop2's tools/msxsccfx.py's way): played at the VBL, no PCM streamed while
they play. The OKI's voices stay PCM (tools/msxsfx.py), and so does every sound on the turbo R. The
shutter ($30, the picture opening at a map's start and each life and closing at its end and the game over)
stays the arcade's recorded sample on every machine: the user's order (2026-11-28), PCM_KEEP.

Input: MAME's capture of every sound command alone (`make sfx`: tools/mamesound.lua, sound.wav and the
chips' writes in sound.txt). Output (out dir): sccfx.bin, sccfx.inc and sccfx.txt (a line per row, the
checks). With --previews DIR: for every effect the port plays, the arcade's sound beside the SCC
version (DIR/fx/XX.wav: the arcade's, a pause, the MSX's), all of them in a row (DIR/all_effects.wav)
and a listening sheet (DIR/LISTENING.txt), rendered on robocop2's SCC model (msxscc.render_scc) and
PSG model (msxsound.Psg) at a tick a VBL (60 Hz); --models names robocop2's tools folder.

usage: msxsccfx.py <capture dir> <out dir> [--previews DIR] [--models ../robocop2/tools]

How the arcade's sound is mapped
- The target: each command's sound as the port plays it today (tools/msxsfx.py: cut at its start and
  40 dB under its peak; MAME's output x GAIN; his shots at the SCC's full, $07 soft-clipped), so the
  effects keep today's balance against the music.
- A tick is a VBL (59.92 Hz). Per tick, candidate pitches: YIN on MAME's output (and its octaves),
  the arcade's own voices from the chips' writes (each keyed-on FM voice's fnum and block, x 0.5-3; the
  3-slot mode's operators; each SSG tone the mixer lets through) and the previous tick's. Each is fitted
  by least squares (harmonics 1-15 up to HARM_TOP, over the tick and at least 2.2 cycles, 3 ticks at most;
  a window of 1.5 ticks for every candidate lost his shots' low notes: none of their ticks kept); the periodic share, corrected for the fit's degrees of freedom, decides: of the candidates
  within SLACK of the best share, the highest (a period's multiple fits as well), the one nearest the
  previous tick's pitch among those near it; then the exact pitch of the arcade's voice within
  SNAP_CENTS, or else the median of its run of tonal ticks within RUN_CENTS.
- Share >= TONE_MIN: the SCC plays the periodic part; the rest, when it is NOISE_MIN of the tick or
  more, goes to PSG noise. Under TONE_MIN: noise only. The noise period: the PSG noise whose brightness
  (power-weighted mean log2 frequency, 60 Hz - 8 kHz) is nearest the residual's, held within NOISE_TOL.
- Waveforms: the tonal ticks' harmonic power shares clustered per effect (k = 1..MAX_WAVES, a Viterbi
  with CHANGE_DB per change and WAVE_DB per waveform); a waveform is its ticks' weighted mean power per
  harmonic with the phases of its loudest tick, over the SCC's zero-order hold (sinc), no DC.
- Levels: the SCC's volume (linear, 1-15, the nearest in dB) from the tick's periodic RMS over the
  waveform's; an effect whose loudest tick needs less than 15 has its waveforms scaled down, so that its
  envelope uses the volume's whole range. The PSG's level (the AY's curve) from the noise RMS, at
  openMSX's balance (robocop2 msxscc PSG_OVER_SCC: a PSG voice's full level 2.33 x an SCC channel's).
- The pitch held within PITCH_TOL cents in a run of tonal ticks.

sccfx.bin: bytes 0-1 the waveform table's offset (from the blob's start), byte 2 the number of
waveforms W; then a row per command 00h-4Fh, 4 bytes: the SCC stream's offset and the PSG stream's
(16-bit little-endian, 0 = none: a row with neither is PCM, a stop or nothing); then the streams and the
table (W x 32 signed bytes). Row 04h is $0A at his shots' level (tools/msxsfx.py GUN_ROW).
SCC stream: records of dur (1-255 ticks; 0 = the end: the channel falls silent) and ctl (bits 0-3 the
volume; bit 4: a word follows, the period N 0-4095; bit 5: a byte follows, after the word, the
waveform's number); the first record gives both; identical consecutive states are one record.
PSG stream: records of dur (0 = the end) and ctl (bits 0-3 the level; bit 5 noise on, the tone always
off; bit 7: a byte follows, the noise period 1-31). An effect lasts its longer stream.
"""
from __future__ import annotations

import argparse
import importlib.util
import math
import sys
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msxsfx as sfx  # noqa: E402  (the capture's spans, the cut, the levels of today's PCM)

SCC_HZ = 3579545                        # a channel plays SCC_HZ / (32 (N + 1)) Hz
VBL_HZ = SCC_HZ / (228 * 262)           # 59.92 Hz: a tick is a VBL (60 Hz machines)
PSG_HZ = SCC_HZ / 2                     # the noise shifts at PSG_HZ / (16 np)
OPN_HZ = 1.5e6                          # the arcade's YM2203 (docs/ARCADE_ANALYSIS.md, "The sound driver")
WAVE_LEN = 32
KMAX = 15                               # harmonics a 32-sample cycle holds below its Nyquist
F_LO, F_HI = 28.0, 6000.0               # pitches tried (the SCC's lowest is 27.3 Hz, N 4095)
HARM_TOP = 9000.0                       # harmonics fitted up to this frequency
TONE_MIN = 0.25                         # periodic share from which the SCC plays a tick
NOISE_MIN = 0.3                         # aperiodic share from which the PSG's noise joins it
SLACK = 0.05                            # periodic share a candidate may lose against the best
MAX_WAVES = 3                           # waveforms an effect may use
CHANGE_DB = 6.0                         # timbre distance (dB x weight) a waveform change must save
WAVE_DB = 10.0                          # ... and a waveform more
PITCH_TOL = 3.0                         # cents a pitch may drift in a run before a new period
NOISE_TOL = 0.2                         # octaves of brightness before a new noise period
FLOOR_DB = -45.0                        # a tick this far under the effect's loudest is silent
PSG_OVER_SCC = 21000 / 9000             # openMSX: a PSG voice's full level over an SCC channel's range
AY_VOL = np.array([0.0, 0.00999465934234, 0.0144502937362, 0.0210574502174, 0.0307011520562,
                   0.0455481803616, 0.0644998855573, 0.107362478065, 0.126588845655,
                   0.20498970016, 0.292210269322, 0.372838941024, 0.492530708782,
                   0.635324635691, 0.805584802014, 1.0])
ROWS = 0x50
HEADER = 3 + 4 * ROWS
GUN_LEVEL = {0x07: 2.0, 0x18: 0.0, 0x09: 0.0, 0x04: 0.0}   # his shots' rows at the SCC's full (drive)
ROW_CMD = {0x04: 0x0A}                  # row 04h plays $0A (weapon 3) at his shots' level
# (VOL1, 2026-11-29) The user, on test147: RoboCop's guns sounded too loud on the MSX2 and the MSX2+. Measured against the
# arcade (MAME's round 1, each weapon's shots over the stage's tune: the shot's RMS over its length against the music's
# RMS just before; test147's chip writes on the Expert, rendered: build/archive/m2/vol1.md), weapons 1-3 were over the
# arcade's balance by these dB: weapon 1 ($18) 1.9, weapon 2 ($09) 1.8, weapon 3 (row 04h) 6.0. Weapon 0 ($07) was 7.1 dB
# under it and is left as it was. gun_gain lowers each row by its dB once the blob is built: its SCC waveforms scaled, its
# PSG levels taken down; the streams' records and lengths, the other rows and the turbo R's PCM stay as they were.
GUN_DB = {0x18: -1.9, 0x09: -1.8, 0x04: -6.0}
# OKI samples that are not voices: synthesized like the YM2203's effects (the others stay PCM). Decided
# from the voiced share printed for every OKI command (sccfx.txt) and what the game plays them for.
OKI_SYNTH = {0x3F, 0x40}
# The attract's own effects (not heard in play): the front streams their PCM at no cost to the game's pace
FRONT = {0x24, 0x2E, 0x2F}
# Rows kept as the arcade's recorded sample (PCM) on every machine, the user's order (2026-11-28): the
# shutter's sound must not change. Their rows get no streams, so msx/sound.asm syn_try plays their PCM.
PCM_KEEP = {0x30}
YIN_LO = F_LO                           # YIN's lowest pitch
CHECK = (0.1, 28.0, 2.0)                # the check's YIN: threshold, lowest pitch, integration (ticks)
SNAP_CENTS = 25.0                       # a pitch this near one of the arcade's voices takes its exact value
RUN_CENTS = 30.0                        # other tonal ticks within this of their run's median take the median
NAMES = {
    0x04: ("his shot, weapon 3 ($0A at his shots' level)", "every map, with weapon 3"),
    0x06: ("his landing", "every map (a jump's or a fall's end)"),
    0x07: ("his shot, weapon 0", "every map; the attract's film"),
    0x08: ("a grenade thrown", "the grenade throwers (map 1 on)"),
    0x09: ("his shot, weapon 2", "every map, with weapon 2"),
    0x0A: ("the enemies' projectiles 0, 3 and 8", "every map"),
    0x0B: ("his punch on a non-thug, or on a solid", "every map"),
    0x0D: ("a pickup", "every map: RoboCop takes an item"),
    0x0F: ("the enemies' projectile 1 (the hostage taker's shot)", "map 1 on, map 2's hostage taker"),
    0x10: ("the enemies' projectile 2", "map 1 on"),
    0x11: ("the enemies' projectile 6", "map 1 on"),
    0x12: ("the magnet's drop", "map 4 (the junk yard)"),
    0x13: ("the chainsaw", "map 2"),
    0x14: ("the enemies' projectiles 4, 7 and 9", "map 1 on"),
    0x16: ("the bike's jump", "map 1: the biker"),
    0x18: ("his shot, weapon 1", "every map, with weapon 1"),
    0x19: ("the van's stop (1 of 2)", "map 2"),
    0x1A: ("the van's stop (2 of 2)", "map 2"),
    0x20: ("ED-209's stomp", "map 1's boss, and ED-209 later"),
    0x24: ("the film's last shot, the fire", "the attract"),
    0x25: ("an explosion", "every map"),
    0x28: ("ED-209's shells (projectile 5)", "ED-209's fights"),
    0x2E: ("the static's crackle", "the attract"),
    0x2F: ("the end of PRIME DIRECTIVES and of COMMAND.COM", "the attract"),
    0x30: ("the shutter (and projectile 12)", "each map's start and each life"),
    0x3E: ("his death", "every map"),
    0x3F: ("his punch on a thug", "every map"),
    0x40: ("the bike's turn", "map 1: the biker"),
    0x41: ("RoboCop: PRIME DIRECTIVES", "the attract"),
    0x42: ("ED-209's words (step 4)", "ED-209's fights"),
    0x43: ("ED-209 (each step when weak)", "ED-209's fights"),
    0x44: ("ED-209's words (step 1)", "ED-209's fights"),
    0x45: ("a thug's call (every tenth spawn)", "map 1 on"),
    0x46: ("RoboCop at the title", "the attract"),
    0x47: ("a hostage's death", "map 2"),
    0x48: ("a thug's cry (on the street)", "every map"),
    0x49: ("a thug's cry (falling)", "every map"),
    0x4A: ("RoboCop at the gun draw", "the attract; each map's start"),
    0x4B: ("\"Murphy\" (the president)", "map 7"),
    0x4C: ("the stage clear's voice", "every map's end"),
    0x4D: ("the hostage taker's voice", "map 2"),
    0x4E: ("ED-209's words (step 10)", "ED-209's fights"),
    0x4F: ("the freed hostage", "map 2"),
}
GROUPS = (("his shots", (0x07, 0x18, 0x09, 0x04)),
          ("the enemies' shots", (0x0A, 0x0F, 0x10, 0x11, 0x14, 0x28, 0x08)),
          ("hits, landings, explosions", (0x06, 0x0B, 0x3F, 0x25, 0x20, 0x3E)),
          ("objects", (0x0D, 0x12, 0x13, 0x16, 0x19, 0x1A, 0x30, 0x40)),
          ("the attract", (0x24, 0x2E, 0x2F)))


def cents(a: float, b: float) -> float:
    return 1200.0 * math.log2(a / b)


def scc_period(f: float) -> int:
    return int(min(4095, max(0, round(SCC_HZ / (32.0 * f)) - 1)))


def scc_freq(n: int) -> float:
    return SCC_HZ / (32.0 * (n + 1))


# ---------------------------------------------------------------------------------------------
# The arcade: its chips' state (candidate pitches), its output (YIN, the harmonic fit)
# ---------------------------------------------------------------------------------------------

class Opn:
    """The YM2203's state after each of its writes in sound.txt: each FM voice's pitch and key, the
    3-slot mode's operator pitches, each SSG voice's tone period, the mixer and the volumes."""

    def __init__(self, cap: Path):
        reg = [0] * 256
        key = [0, 0, 0]
        addr = 0
        times, rows = [], []
        for line in open(cap / "sound.txt"):
            if line[0] == "#":
                continue
            p = line.split()
            if p[2] != "opn":
                continue
            off, d = int(p[3], 16), int(p[4], 16)
            if off == 0:
                addr = d
                continue
            reg[addr] = d
            if addr == 0x28 and (d & 3) < 3:
                key[d & 3] = d >> 4
            fm = [self._fm(reg[0xA4 + c], reg[0xA0 + c]) for c in range(3)]
            slots = [self._fm(reg[0xAC + i], reg[0xA8 + i]) if reg[0x27] & 0xC0 else 0.0 for i in range(3)]
            tp = [((reg[2 * i + 1] & 15) << 8) | reg[2 * i] for i in range(3)]
            times.append(float(p[0]))
            rows.append(fm + [float(k) for k in key] + slots + tp + [reg[7]] + [reg[8 + i] for i in range(3)])
        self.t = np.array(times)
        self.s = np.array(rows)

    @staticmethod
    def _fm(hi: int, lo: int) -> float:
        fnum = ((hi & 7) << 8) | lo
        return fnum * 2.0 ** (((hi >> 3) & 7) - 1) * OPN_HZ / (72 * 2 ** 20)

    def cands(self, t: float) -> list[float]:
        i = int(np.searchsorted(self.t, t)) - 1
        if i < 0:
            return []
        r = self.s[i]
        out = []
        for c in range(3):
            if r[3 + c] and r[c] > 0:
                out += [r[c] * m for m in (0.5, 1.0, 2.0, 3.0)]
        out += [x for x in r[6:9] if x > 0]
        mix = int(r[12])
        for v in range(3):
            if (int(r[13 + v]) & 0x1F) and not (mix >> v) & 1 and r[9 + v] > 0:
                f = OPN_HZ / (16 * r[9 + v])
                out += [f, f / 2]
        return out


def yin_at(x: np.ndarray, c: int, fs: float, thr: float = 0.2, f_lo: float = 0.0, ticks: float = 1.0):
    """YIN at sample c (integration `ticks` ticks long, pitches from f_lo, YIN_LO by default):
    (f, aperiodicity) or None."""
    W = int(ticks * fs / VBL_HZ)
    hi, lo = int(fs / (f_lo or YIN_LO)), max(2, int(fs / F_HI))
    s = c - (W + hi) // 2
    if s < 0 or s + W + hi > len(x):
        return None
    seg = x[s:s + W + hi]
    seg = seg - seg.mean()
    e0 = float(np.sum(seg[:W] ** 2))
    if e0 <= 1e-12:
        return None
    cs = np.concatenate([[0.0], np.cumsum(seg ** 2)])
    taus = np.arange(hi + 1)
    et = cs[taus + W] - cs[taus]
    nfft = 1 << int(math.ceil(math.log2(len(seg) + W)))
    r = np.fft.irfft(np.fft.rfft(seg, nfft) * np.conj(np.fft.rfft(seg[:W], nfft)), nfft)[:hi + 1]
    d = np.maximum(e0 + et - 2 * r, 0.0)
    cm = np.cumsum(d[1:]) / np.arange(1, hi + 1)
    dp = np.ones(hi + 1)
    dp[1:] = d[1:] / np.maximum(cm, 1e-12)
    tau = None
    for t in range(lo, hi):
        if dp[t] < thr and dp[t] <= dp[t + 1]:
            tau = t
            break
    if tau is None:
        tau = lo + int(np.argmin(dp[lo:hi]))
    a = dp[tau]
    if 1 <= tau < hi:
        p, q = dp[tau - 1], dp[tau + 1]
        den = p - 2 * a + q
        tf = tau + (0.5 * (p - q) / den if den > 0 else 0.0)
    else:
        tf = float(tau)
    return fs / tf, float(a)


def fit(win: np.ndarray, fs: float, f: float, K: int):
    """Harmonics 1-K of f fitted to win by least squares: (complex amplitudes, corrected periodic
    share, the fitted signal)."""
    n = len(win)
    t = np.arange(n) / fs
    ph = 2 * np.pi * f * np.outer(t, np.arange(1, K + 1))
    A = np.hstack([np.cos(ph), np.sin(ph), np.ones((n, 1))])
    coef = np.linalg.lstsq(A, win, rcond=None)[0]
    fitted = A @ coef
    x0 = win - win.mean()
    P = float(np.mean(x0 ** 2))
    h = fitted - coef[-1]
    Pf = float(np.mean((h - h.mean()) ** 2))
    dof = 2.0 * K / n
    share = 0.0 if P <= 0 else max(0.0, min(1.0, (Pf / P - dof) / (1 - dof)))
    return coef[:K] - 1j * coef[K:2 * K], share, fitted


def brightness(x: np.ndarray, fs: float):
    n = len(x)
    if n < 64:
        return None
    X = np.abs(np.fft.rfft((x - x.mean()) * np.hanning(n))) ** 2
    f = np.fft.rfftfreq(n, 1.0 / fs)
    m = (f >= 60) & (f <= 8000)
    P = X[m]
    if P.sum() <= 0:
        return None
    return float((np.log2(f[m]) * P).sum() / P.sum())


def lfsr_bits() -> np.ndarray:
    out = np.empty((1 << 17) - 1, np.uint8)
    s = 1
    for k in range(len(out)):
        out[k] = s & 1
        s = (s >> 1) | (((s ^ (s >> 3)) & 1) << 16)
    return out


def noise_table(fs: float) -> np.ndarray:
    """The brightness of the PSG's noise at each period 1-31 (the LFSR's bit held at PSG_HZ / (16 np),
    box-filtered to fs), on frames a tick long as the residuals'."""
    bits = lfsr_bits().astype(np.float64)
    out = np.zeros(32)
    n = int(fs * 0.5)
    T = int(fs / VBL_HZ)
    for npd in range(1, 32):
        rate = PSG_HZ / (16 * npd)
        edges = np.arange(n + 1) * rate / fs
        cs = np.concatenate([[0.0], np.cumsum(bits[:int(edges[-1]) + 2])])
        c = np.interp(edges, np.arange(len(cs)), cs)
        x = np.diff(c) / (rate / fs) - 0.5
        out[npd] = float(np.mean([brightness(x[i:i + T], fs) for i in range(0, n - T, T)]))
    return out


# ---------------------------------------------------------------------------------------------
# An effect: its ticks, its waveforms, its states
# ---------------------------------------------------------------------------------------------

def target(x: np.ndarray, fs: float, t0: float, t1: float, drive: float | None):
    """The command's sound as today's PCM plays it (tools/msxsfx.py sound_of's cut and levels), in
    units of an SCC channel's full range: (y, its start time) or (None, 0)."""
    seg = x[int(t0 * fs):int(t1 * fs)]
    if len(seg) == 0 or np.abs(seg).max() < 64:
        return None, 0.0
    peak = np.abs(seg).max()
    loud = np.nonzero(np.abs(seg) > peak * 10 ** (sfx.FLOOR_DB / 20))[0]
    a = max(0, loud[0] - int(0.001 * fs))
    b = min(len(seg), loud[-1] + int(0.010 * fs))
    y = seg[a:b] * sfx.GAIN / 127.0
    if drive is not None:
        y = y / np.abs(y).max()
        if drive:
            y = np.tanh(drive * y) / np.tanh(drive)
    return y, t0 + a / fs


class Effect:
    def __init__(self, row: int, cmd: int, y: np.ndarray, fs: float, start: float):
        self.row, self.cmd, self.y, self.fs, self.start = row, cmd, y, fs, start
        self.T = fs / VBL_HZ
        self.n = int(math.ceil(len(y) / self.T))
        self.pad = int(4 * self.T) + int(fs / F_LO) + 16
        self.yp = np.concatenate([np.zeros(self.pad), y, np.zeros(self.pad)])
        self.ticks: list[dict] = []

    def analyse(self, opn: Opn) -> None:
        fs, T, yp, pad = self.fs, self.T, self.yp, self.pad
        prev = None
        for k in range(self.n):
            a, b = int(round(k * T)), min(len(self.y), int(round((k + 1) * T)))
            own = self.y[a:b]
            P = float(np.mean((own - own.mean()) ** 2)) if len(own) > 1 else 0.0
            c = pad + (a + b) // 2
            yr = yin_at(yp, c, fs)
            regc = [f for f in opn.cands(self.start + (a + b) / 2 / fs) if F_LO <= f <= F_HI]
            cands = ([yr[0], yr[0] / 2, yr[0] * 2, yr[0] / 3] if yr else []) + regc + ([prev] if prev else [])
            uniq: list[float] = []
            for f in sorted(f for f in cands if F_LO <= f <= F_HI):
                if not uniq or cents(f, uniq[-1]) > 10:
                    uniq.append(f)
            fits = []
            for f in uniq:
                K = max(1, min(KMAX, int(HARM_TOP / f)))
                W = int(min(3 * T, max(T, 2.2 * fs / f)))
                s0 = c - W // 2
                win = yp[s0:s0 + W]
                cf, share, fitted = fit(win, fs, f, K)
                fits.append((f, K, cf, share, win, fitted, s0))
            tk = {"P": P, "yin": yr, "f": 0.0, "share": 0.0, "K": 0, "c": None, "res": own, "own": own, "snapped": False, "regc": regc}
            if fits:
                best = max(x[3] for x in fits)
                near = [x for x in fits if x[3] >= best - SLACK]
                pick = max(near, key=lambda x: x[0])
                if prev:
                    close = [x for x in near if abs(cents(x[0], prev)) < 60 and abs(cents(x[0], pick[0])) < 60]
                    if close:
                        pick = min(close, key=lambda x: abs(cents(x[0], prev)))
            if fits:
                f, K, cf, share, win, fitted, s0 = pick
                o = pad + a - s0
                res = (win - fitted)[o:o + (b - a)]
                snap = [r for r in regc if abs(cents(r, f)) < SNAP_CENTS]
                if snap:
                    f = min(snap, key=lambda r: abs(cents(r, f)))
                tk.update(f=f, share=share, K=K, c=cf, res=res if len(res) == b - a else own, snapped=bool(snap))
                prev = f if share >= TONE_MIN else None
            self.ticks.append(tk)
        Pmax = max((t["P"] for t in self.ticks), default=0.0)
        for t in self.ticks:
            silent = t["P"] <= Pmax * 10 ** (FLOOR_DB / 10) or t["P"] < 1e-9
            if silent:
                t.update(mode=-1, Pt=0.0, Pn=0.0)
            elif t["share"] >= TONE_MIN:
                Pn = (1 - t["share"]) * t["P"] if 1 - t["share"] >= NOISE_MIN else 0.0
                t.update(mode=1 if Pn else 0, Pt=t["share"] * t["P"], Pn=Pn)
            else:
                t.update(mode=2, Pt=0.0, Pn=t["P"], res=t["own"])
        tk_ = self.ticks
        i = 0
        while i < len(tk_):                     # the pitch of a run of unsnapped tonal ticks: its median
            if tk_[i]["mode"] in (0, 1) and not tk_[i]["snapped"]:
                run = [i]
                j = i + 1
                while (j < len(tk_) and tk_[j]["mode"] in (0, 1) and not tk_[j]["snapped"]
                       and abs(cents(tk_[j]["f"], float(np.median([tk_[r]["f"] for r in run])))) < RUN_CENTS):
                    run.append(j)
                    j += 1
                med = float(np.median([tk_[r]["f"] for r in run]))
                for r in run:
                    tk_[r]["f"] = med
                i = j
            else:
                i += 1

    def voiced(self) -> float:
        """The share of the sound's power in tonal ticks pitched as a voice (70-800 Hz)."""
        tot = sum(t["P"] for t in self.ticks) or 1.0
        return sum(t["P"] for t in self.ticks if t["mode"] in (0, 1) and 70 <= t["f"] <= 800) / tot

    # -- waveforms and levels ---------------------------------------------------------------
    def make_waves(self) -> None:
        tonal = [t for t in self.ticks if t["mode"] in (0, 1)]
        self.waves: list[np.ndarray] = []
        if not tonal:
            return
        S = np.zeros((len(tonal), KMAX))
        for i, t in enumerate(tonal):
            p = np.abs(t["c"]) ** 2
            S[i, :len(p)] = p / max(p.sum(), 1e-30)
        w = np.array([t["Pt"] for t in tonal])
        w = (w / w.max()) ** 0.3
        best = None
        for k in range(1, min(MAX_WAVES, len(tonal)) + 1):
            idx = [int(np.argmax(w))]
            for _ in range(1, k):
                idx.append(int(np.argmax(tdist(S, S[idx]).min(1) * w)))
            Q = S[idx].copy()
            for _ in range(8):
                lab, cost = viterbi(tdist(S, Q) * w[:, None], CHANGE_DB)
                for j in range(k):
                    m = lab == j
                    if m.any():
                        Q[j] = (S[m] * w[m, None]).sum(0) / w[m].sum()
            lab, cost = viterbi(tdist(S, Q) * w[:, None], CHANGE_DB)
            total = cost + WAVE_DB * k
            if best is None or total < best[0]:
                best = (total, lab, Q)
        _, lab, Q = best
        used = sorted(set(int(v) for v in lab))
        remap = {j: i for i, j in enumerate(used)}
        kk = np.arange(1, KMAX + 1)
        for j in used:
            m = np.nonzero(lab == j)[0]
            loud = tonal[int(m[np.argmax(w[m])])]
            cf = loud["c"]
            ph = np.zeros(KMAX)
            ph[:len(cf)] = np.angle(cf) - np.arange(1, len(cf) + 1) * np.angle(cf[0])
            amp = np.sqrt(Q[j]) / np.sinc(kk / WAVE_LEN)
            n = np.arange(WAVE_LEN)
            wave_ = (amp[None, :] * np.cos(2 * np.pi * np.outer(n, kk) / WAVE_LEN + ph[None, :])).sum(1)
            self.waves.append(wave_ / np.abs(wave_).max())
        for i, t in enumerate(tonal):
            t["w"] = remap[int(lab[i])]

    def levels(self, ntab: np.ndarray) -> None:
        """The per-tick states: SCC (volume, period, local waveform) and PSG (level, noise period)."""
        rms_unit = [float(np.sqrt(np.mean(w ** 2))) for w in self.waves]
        need = [15 * math.sqrt(t["Pt"]) / rms_unit[t["w"]] for t in self.ticks if t["mode"] in (0, 1)]
        vmax = max(need, default=0.0)
        self.scale = min(1.0, vmax / 15.0) if vmax else 1.0
        amp = max(8, int(round(127 * self.scale)))
        self.qwaves = [np.clip(np.round(w * amp), -127, 127).astype(np.int8) for w in self.waves]
        rq = [float(np.sqrt(np.mean((q / 128.0) ** 2))) for q in self.qwaves]
        self.clip_scc = self.clip_psg = 0
        scc, psg = [], []
        N = w = 0
        npd, lastb, playedf = 1, None, None
        for t in self.ticks:
            v = 0
            if t["mode"] in (0, 1):
                raw = 15 * math.sqrt(t["Pt"]) / rq[t["w"]]
                if raw > 15 * 1.122:
                    self.clip_scc += 1
                v = nearest_lin(raw)
                if v:
                    if playedf is None or abs(cents(t["f"], playedf)) >= PITCH_TOL or t["w"] != w:
                        playedf = t["f"]
                    N, w = scc_period(playedf), t["w"]
            if not v:
                playedf = None
            t["v"] = v
            scc.append((v, N, w))
            L = 0
            if t["Pn"] > 0:
                raw = math.sqrt(t["Pn"]) / (0.5 * PSG_OVER_SCC)
                if raw > 1.122:
                    self.clip_psg += 1
                L = nearest_ay(raw)
                if L:
                    b = brightness(t["res"], self.fs)
                    if b is not None and (lastb is None or abs(b - ntab[npd]) >= NOISE_TOL):
                        npd = int(np.argmin(np.abs(ntab[1:] - b))) + 1
                    lastb = b
            t["L"] = L
            psg.append((L, npd))
        while scc and not scc[-1][0] and not psg[-1][0]:
            scc.pop()
            psg.pop()
        self.scc, self.psg = scc, psg


def tdist(S: np.ndarray, Q: np.ndarray) -> np.ndarray:
    L = 10 * np.log10(S + 1e-3)
    M = 10 * np.log10(Q + 1e-3)
    return (np.maximum(S[:, None, :], Q[None, :, :]) * np.abs(L[:, None, :] - M[None, :, :])).sum(-1)


def viterbi(C: np.ndarray, lam: float):
    n, k = C.shape
    acc = C[0].copy()
    back = np.zeros((n, k), int)
    for t in range(1, n):
        j = int(acc.argmin())
        sw = acc[j] + lam
        back[t] = np.where(acc <= sw, np.arange(k), j)
        acc = np.minimum(acc, sw) + C[t]
    lab = np.zeros(n, int)
    lab[-1] = int(acc.argmin())
    for t in range(n - 1, 0, -1):
        lab[t - 1] = back[t, lab[t]]
    return lab, float(acc.min())


def nearest_lin(raw: float) -> int:
    if raw < 0.5:
        return 0
    v = np.arange(1, 16)
    return int(v[np.argmin(np.abs(20 * np.log10(v / raw)))])


def nearest_ay(raw: float) -> int:
    if raw < AY_VOL[1] * 0.7:
        return 0
    return int(np.argmin(np.abs(20 * np.log10(AY_VOL[1:] / raw)))) + 1


# ---------------------------------------------------------------------------------------------
# The blob: encoder, an independent decoder
# ---------------------------------------------------------------------------------------------

def runs(states: list[tuple]) -> list[list]:
    out: list[list] = []
    for s in states:
        if out and out[-1][1] == s and out[-1][0] < 255:
            out[-1][0] += 1
        else:
            out.append([1, s])
    return out


def enc_scc(states: list[tuple]) -> bytes:
    out = bytearray()
    ln = lw = None
    for dur, (v, n, w) in runs(states):
        ctl, extra = v, b""
        if n != ln:
            ctl |= 0x10
            extra += bytes([n & 255, n >> 8])
            ln = n
        if w != lw:
            ctl |= 0x20
            extra += bytes([w])
            lw = w
        out += bytes([dur, ctl]) + extra
    return bytes(out + b"\0")


def enc_psg(states: list[tuple]) -> bytes:
    out = bytearray()
    lp = None
    for dur, (lv, npd) in runs(states):
        ctl, extra = lv, b""
        if lv:
            ctl |= 0x20
            if npd != lp:
                ctl |= 0x80
                extra = bytes([npd])
                lp = npd
        out += bytes([dur, ctl]) + extra
    return bytes(out + b"\0")


def dec_scc(b: bytes, p: int, n: int) -> list[tuple]:
    st: list[tuple] = []
    v = per = w = 0
    while True:
        d = b[p]
        if d == 0:
            break
        ctl = b[p + 1]
        p += 2
        v = ctl & 15
        if ctl & 0x10:
            per = b[p] | b[p + 1] << 8
            p += 2
        if ctl & 0x20:
            w = b[p]
            p += 1
        st += [(v, per, w)] * d
    return (st + [(0, per, w)] * n)[:n]


def dec_psg(b: bytes, p: int, n: int) -> list[tuple]:
    st: list[tuple] = []
    npd = 1
    while True:
        d = b[p]
        if d == 0:
            break
        ctl = b[p + 1]
        p += 2
        if ctl & 0x80:
            npd = b[p]
            p += 1
        st += [(ctl & 15 if ctl & 0x20 else 0, npd)] * d
    return (st + [(0, npd)] * n)[:n]


def build_blob(fxs: dict[int, Effect]) -> tuple[bytes, np.ndarray]:
    table: list[bytes] = []
    body = bytearray()
    rows = bytearray(4 * ROWS)
    for row in sorted(fxs):
        e = fxs[row]
        gid = []
        for q in e.qwaves:
            qb = q.tobytes()
            if qb not in table:
                table.append(qb)
            gid.append(table.index(qb))
        e.gscc = [(v, n, gid[w] if e.qwaves else 0) for v, n, w in e.scc]
        so = po = 0
        if any(v for v, _, _ in e.gscc):
            so = HEADER + len(body)
            body += enc_scc(e.gscc)
        if any(lv for lv, _ in e.psg):
            po = HEADER + len(body)
            body += enc_psg(e.psg)
        e.bytes = (len(enc_scc(e.gscc)) if so else 0) + (len(enc_psg(e.psg)) if po else 0)
        rows[4 * row:4 * row + 4] = bytes([so & 255, so >> 8, po & 255, po >> 8])
    tab_off = HEADER + len(body)
    blob = bytes([tab_off & 255, tab_off >> 8, len(table)]) + bytes(rows) + bytes(body) + b"".join(table)
    assert len(blob) < 65536
    return blob, np.frombuffer(b"".join(table), np.int8).reshape(-1, WAVE_LEN) if table else np.zeros((0, 32))


def gun_gain(blob: bytes, fxs: dict[int, Effect]) -> bytes:
    """GUN_DB: each gun row's sound lowered by its dB in the built blob. Its waveforms (its own: checked) are scaled from
    their unquantized shapes, and each PSG record's level is the AY level nearest the old one's lowered; no record is
    added, merged or dropped, so every offset, every other row's bytes and each effect's length stay as they were."""
    b = bytearray(blob)
    tab, nw = b[0] | b[1] << 8, b[2]
    entries = [bytes(b[tab + 32 * i:tab + 32 * i + 32]) for i in range(nw)]
    users: dict[int, set] = {}
    for row, e in fxs.items():
        for v, _, w in e.gscc:
            if v:                                   # (a silent tick's number means nothing)
                users.setdefault(w, set()).add(row)
    for row, gdb in sorted(GUN_DB.items()):
        e = fxs.get(row)
        if e is None:
            continue
        g = 10 ** (gdb / 20)
        amp = max(8, int(round(127 * e.scale)))
        for k, w in enumerate(e.waves):
            gid = entries.index(e.qwaves[k].tobytes())
            assert users.get(gid, {row}) == {row}, f"row {row:02X}: waveform {gid} is shared"
            q = np.clip(np.round(w * amp * g), -127, 127).astype(np.int8)
            b[tab + 32 * gid:tab + 32 * gid + 32] = q.tobytes()
            e.qwaves[k] = q
        f = {lv: (nearest_ay(AY_VOL[lv] * g) if lv else 0) for lv in range(16)}
        po = b[5 + 4 * row] | b[6 + 4 * row] << 8
        while po and b[po]:
            ctl = b[po + 1]
            if ctl & 0x20:
                b[po + 1] = (ctl & 0xF0) | f[ctl & 15]
            po += 3 if ctl & 0x80 else 2
        e.psg = [(f[lv], npd) for lv, npd in e.psg]
    return bytes(b)


def check_blob(blob: bytes, fxs: dict[int, Effect]) -> int:
    """Decodes every row of the blob on its own and compares it with the states meant; returns the
    ticks that differ."""
    bad = 0
    tab_off, nw = blob[0] | blob[1] << 8, blob[2]
    assert tab_off + 32 * nw == len(blob)
    for row in range(ROWS):
        so = blob[3 + 4 * row] | blob[4 + 4 * row] << 8
        po = blob[5 + 4 * row] | blob[6 + 4 * row] << 8
        e = fxs.get(row)
        if e is None:
            bad += (so != 0) + (po != 0)
            continue
        n = len(e.scc)
        ds = dec_scc(blob, so, n) if so else [(0, 0, 0)] * n
        dp = dec_psg(blob, po, n) if po else [(0, 1)] * n
        for i in range(n):
            a, b = e.gscc[i], ds[i]
            if a[0] != b[0] or (a[0] and a[1:] != b[1:]):
                bad += 1
            if e.psg[i][0] != dp[i][0] or (dp[i][0] and e.psg[i][1] != dp[i][1]):
                bad += 1
        e.dec = (ds, dp)
    return bad


# ---------------------------------------------------------------------------------------------
# The previews and the checks (robocop2's SCC and PSG models)
# ---------------------------------------------------------------------------------------------

def load_models(path: Path):
    sys.path.append(str(path))
    mods = {}
    for name in ("msxsound", "msxscc"):
        spec = importlib.util.spec_from_file_location(name, path / f"{name}.py")
        m = importlib.util.module_from_spec(spec)
        sys.modules[name] = m
        spec.loader.exec_module(m)
        mods[name] = m
    ms = mods["msxsound"]
    ms.TICK_HZ = 60                     # a tick a VBL (robocop2's are 50 Hz)
    ms.SPT = ms.FS // 60
    return ms, mods["msxscc"]


def render(e: Effect, table: np.ndarray, ms, sc) -> np.ndarray:
    ds, dp = e.dec
    n = len(ds)
    out = sc.render_scc(list(ds), table.astype(np.float64), n) if len(table) else np.zeros(n * ms.SPT)
    pst = [((lv, 0, 0), (False,) * 3, (lv > 0, False, False), (1, 1, 1), npd) for lv, npd in dp]
    out = out + ms.Psg().render(pst)[0] * PSG_OVER_SCC
    return ms.dc_block(out)


def band_levels(x: np.ndarray, fs: float) -> np.ndarray:
    X = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    f = np.fft.rfftfreq(len(x), 1 / fs)
    cs = [63 * 2 ** (i / 3) for i in range(22)]
    return np.array([X[(f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))].sum() + 1e-20 for c in cs])


def compare(e: Effect, out: np.ndarray, fs_out: int) -> dict:
    """The arcade's output against the render: the pitch tracks (YIN on both, per tick, where both are
    clearly periodic: within 50 cents; and the period played against the arcade's YIN), the envelope
    (per-tick dB: Pearson r, mean |error| after the medians), the spectral distance (third octaves
    63 Hz - 8 kHz, each normalised, power-weighted mean |dB|)."""
    spt = fs_out // 60
    n = min(e.n, len(out) // spt)
    op = np.concatenate([np.zeros(4000), out, np.zeros(4000)])
    same = tried = played_ok = played = same8 = played8 = regok = regn = 0
    sdw = sdn = 0.0
    da, db = [], []
    for k in range(n):
        ya = yin_at(e.yp, e.pad + int(round((k + 0.5) * e.T)), e.fs, *CHECK)
        yb = yin_at(op, 4000 + k * spt + spt // 2, fs_out, *CHECK)
        if ya and ya[1] < 0.2:
            if yb and yb[1] < 0.2:
                tried += 1
                d = cents(yb[0], ya[0])
                same += abs(d) < 50
                same8 += abs((d + 600) % 1200 - 600) < 50
            if k < len(e.scc) and e.scc[k][0]:
                played += 1
                d = cents(scc_freq(e.scc[k][1]), ya[0])
                played_ok += abs(d) < 50
                played8 += abs((d + 600) % 1200 - 600) < 50
        if k < len(e.scc) and e.scc[k][0] and e.ticks[k]["regc"]:
            regn += 1
            fp = scc_freq(e.scc[k][1])
            regok += any(abs(cents(fp, r * m)) < 50 for r in e.ticks[k]["regc"] for m in (1, 2, 4))
        a = e.y[int(round(k * e.T)):int(round((k + 1) * e.T))]
        b = out[k * spt:(k + 1) * spt]
        ca = e.pad + int(round(k * e.T - e.T / 2))
        cb = 4000 + k * spt - spt // 2
        A = oct_levels(e.yp[ca:ca + int(2 * e.T)], e.fs)
        B = oct_levels(op[cb:cb + 2 * spt], fs_out)
        wa = float(np.mean(a ** 2)) if len(a) else 0.0
        if A.sum() > 1e-12 and B.sum() > 1e-12:
            A, B = A / A.sum(), B / B.sum()
            sdw += wa * float((np.maximum(A, B) * np.abs(10 * np.log10(A / B))).sum() / np.maximum(A, B).sum())
            sdn += wa
        da.append(10 * math.log10(np.mean(a ** 2) + 1e-12))
        db.append(10 * math.log10(np.mean(b ** 2) + 1e-12))
    da, db = np.array(da), np.array(db)
    m = da > da.max() - 30
    r = float(np.corrcoef(da[m], db[m])[0, 1]) if m.sum() > 2 and np.std(db[m]) > 0 else float("nan")
    mae = float(np.mean(np.abs((da[m] - np.median(da[m])) - (db[m] - np.median(db[m]))))) if m.any() else 0.0
    A = band_levels(e.y, e.fs)
    B = band_levels(out[:n * spt], fs_out)
    A, B = A / A.sum(), B / B.sum()
    sd = float((np.maximum(A, B) * np.abs(10 * np.log10(A / B))).sum() / np.maximum(A, B).sum())
    lvl = 10 * math.log10((np.mean(out[:n * spt] ** 2) + 1e-20) / (np.mean(e.y ** 2) + 1e-20))
    return {"pitch": (same, tried), "played": (played_ok, played), "pitch8": same8, "played8": played8,
            "reg": (regok, regn), "tick_sd": sdw / sdn if sdn else float("nan"), "env_r": r, "env_mae": mae,
            "spec": sd, "level": lvl}


def oct_levels(x: np.ndarray, fs: float) -> np.ndarray:
    """Octave bands 63 Hz - 8 kHz of a frame (Hann window)."""
    X = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    f = np.fft.rfftfreq(len(x), 1 / fs)
    return np.array([X[(f >= c / 2 ** 0.5) & (f < c * 2 ** 0.5)].sum() + 1e-20 for c in (63 * 2 ** i for i in range(8))])


def write_wav(path: Path, x: np.ndarray, fs: int = 44100) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(fs)
        w.writeframes(np.clip(np.round(x * 32767), -32767, 32767).astype("<i2").tobytes())


# ---------------------------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cap", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--previews", type=Path)
    ap.add_argument("--models", type=Path, default=Path(__file__).resolve().parents[2] / "robocop2" / "tools")
    a = ap.parse_args()
    x, fs = sfx.read_wav(a.cap / "sound.wav")
    spans = sfx.capture(a.cap)
    opn = Opn(a.cap)
    ntab = noise_table(fs)
    port = set(sfx.STAGE_CMDS) | {0x04} | set(sfx.M7_CMDS)
    kinds: dict[int, str] = {}
    fxs: dict[int, Effect] = {}
    oki: dict[int, Effect] = {}
    for row in [0x04] + [c for c in sfx.CMDS if c in port and c not in sfx.MUSIC_CMDS]:
        cmd = ROW_CMD.get(row, row)
        if cmd not in spans:
            continue
        if cmd in FRONT:
            kinds[row] = "front (PCM)"
            continue
        if row in PCM_KEEP:
            kinds[row] = "kept (PCM)"
            continue
        t0, t1, used, off = spans[cmd]
        y, start = target(x, fs, t0, t1, GUN_LEVEL.get(row))
        if y is None:
            kinds[row] = "stop" if off else "nothing"
            continue
        e = Effect(row, cmd, y, fs, start)
        e.analyse(opn)
        if used & 0x40 and cmd not in OKI_SYNTH:
            kinds[row] = "speech"
            oki[row] = e
            continue
        kinds[row] = "synth"
        e.make_waves()
        e.levels(ntab)
        fxs[row] = e
    blob, table = build_blob(fxs)
    blob = gun_gain(blob, fxs)
    table = np.frombuffer(blob[blob[0] | blob[1] << 8:], np.int8).reshape(-1, WAVE_LEN) if len(table) else table
    bad = check_blob(blob, fxs)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "sccfx.bin").write_bytes(blob)
    lines = [f"; tools/msxsccfx.py: the effects as SCC voices ({len(fxs)} rows, {len(table)} waveforms)",
             f"SCCFX_BYTES: equ {len(blob)}", f"SCCFX_WAVES: equ {len(table)}"]
    ms = sc = None
    if a.previews:
        ms, sc = load_models(a.models)
    rep = [f"# tools/msxsccfx.py: {len(fxs)} effects synthesized, {len(oki)} OKI voices kept as PCM, "
           f"{len(blob)} bytes, {len(table)} waveforms; blob check: {bad} ticks differ",
           "# row cmd kind ticks tone/mix/noise waves scale clipSCC/PSG bytes | pitch(YIN vs YIN) "
           "played-vs-arcade played-vs-registers env_r env_mae spec_dB tick_spec_dB level_dB | name"]
    res: dict[int, dict] = {}
    pv_all: list[np.ndarray] = []
    sheet = []
    t_all = 0.0
    for row in sorted(kinds):
        k = kinds[row]
        name, where = NAMES.get(row, ("?", "?"))
        if k != "synth":
            if k == "speech":
                e = oki[row]
                rep.append(f"${row:02X} ${e.cmd:02X} speech (PCM) {e.n} ticks, voiced share {e.voiced():.2f}"
                           f" | {name}")
            else:
                rep.append(f"${row:02X} {k}")
            continue
        e = fxs[row]
        modes = [t["mode"] for t in e.ticks]
        line = (f"${row:02X} ${e.cmd:02X} synth {len(e.scc)} {modes.count(0)}/{modes.count(1)}/{modes.count(2)}"
                f" {len(e.qwaves)} {e.scale:.2f} {e.clip_scc}/{e.clip_psg} {e.bytes}")
        lines.append(f"; ${row:02X}: {name}: {len(e.scc)} ticks, {len(e.qwaves)} waveforms, {e.bytes} bytes")
        if ms is not None:
            out = render(e, table, ms, sc)
            r = compare(e, out, ms.FS)
            res[row] = r
            (ps, pt), (qs, qt) = r["pitch"], r["played"]
            line += (f" | {ps}/{pt} {qs}/{qt} {r['reg'][0]}/{r['reg'][1]} {r['env_r']:.2f} {r['env_mae']:.1f} "
                     f"{r['spec']:.1f} {r['tick_sd']:.1f} {r['level']:+.1f}")
            if row in port:
                arc = sfx.resample(e.y, fs, ms.FS)
                g = 0.7 / max(np.abs(arc).max(), np.abs(out).max(), 1e-9)
                gap1, gap2 = np.zeros(int(0.3 * ms.FS)), np.zeros(int(0.8 * ms.FS))
                pair = np.concatenate([arc * g, gap1, out * g])
                write_wav(a.previews / "fx" / f"{row:02X}.wav", pair, ms.FS)
                sheet.append((len(sheet) + 1, t_all, row, name, where, r, len(arc) / ms.FS))
                pv_all += [pair, gap2]
                t_all += (len(pair) + len(gap2)) / ms.FS
        rep.append(line + f" | {name}")
    (a.out / "sccfx.inc").write_text("\n".join(lines) + "\n")
    if res:
        rep.append("# groups: pitch agreement (YIN on the render vs YIN on MAME, ticks both periodic), "
                   "the played period vs the arcade's YIN, spectral distance (dB)")
        for gname, rows in GROUPS:
            rr = [res[r] for r in rows if r in res]
            if not rr:
                continue
            p8 = sum(r["pitch8"] for r in rr)
            q8 = sum(r["played8"] for r in rr)
            ps = sum(r["pitch"][0] for r in rr)
            pt = sum(r["pitch"][1] for r in rr)
            qs = sum(r["played"][0] for r in rr)
            qt = sum(r["played"][1] for r in rr)
            sd = np.mean([r["spec"] for r in rr])
            ts = np.mean([r["tick_sd"] for r in rr if r["tick_sd"] == r["tick_sd"]])
            ro, rn = sum(r["reg"][0] for r in rr), sum(r["reg"][1] for r in rr)
            rep.append(f"# {gname}: pitch {ps}/{pt} ({100 * ps / max(pt, 1):.0f} %, any octave {100 * p8 / max(pt, 1):.0f} %),"
                       f" played {qs}/{qt} ({100 * qs / max(qt, 1):.0f} %, any octave {100 * q8 / max(qt, 1):.0f} %),"
                       f" on the arcade's voices {ro}/{rn}, spectral distance {sd:.1f} dB (per tick {ts:.1f})")
    (a.out / "sccfx.txt").write_text("\n".join(rep) + "\n")
    print("\n".join(rep))
    if a.previews and pv_all:
        write_wav(a.previews / "all_effects.wav", np.concatenate(pv_all), ms.FS)
        sh = ["ROBOCOP (Data East, 1988), the MSX port: the in-game effects as SCC voices (step SND1)",
              "",
              "all_effects.wav: each effect twice, the arcade's (MAME) then the MSX2/MSX2+ version (one SCC",
              "channel plus PSG noise, rendered on robocop2's SCC and PSG models), 0.3 s apart, 0.8 s between",
              "effects. Each pair is played at one gain (its louder part at -3 dBFS), so the quiet effects are",
              "as loud here as the shots. fx/XX.wav: the same pair alone (XX = the sound command).",
              "The voices (the OKI's speech and cries) stay as recorded and are not here.",
              "pitch: the ticks where both are clearly pitched (YIN) and agree within 50 cents ('-': no",
              "pitched tick, a noise-like sound). spectrum: how far the two are apart tick by tick (octave",
              "bands, dB; under 2 very close, over 5 the farthest: listen to those first).",
              "",
              f"{'#':>3} {'start':>6}  cmd  {'effect':<50} {'where it plays':<36} {'pitch':>6} spectrum"]
        for i, t, row, name, where, r, ln in sheet:
            ps, pt = r["pitch"]
            pc = f"{ps}/{pt}" if pt else "-"
            sh.append(f"{i:>3} {int(t // 60)}:{t % 60:04.1f}  ${row:02X}  {name:<50.50} {where:<36.36} {pc:>6} "
                      f"{r['tick_sd']:5.1f} dB")
        kept = [f"${r:02X} {NAMES.get(r, ('?',))[0]}" for r in sorted(kinds) if kinds[r] in ("speech", "front (PCM)")]
        sh += ["", "Kept as recorded (PCM): the voices and the attract's own effects:"] + ["  " + k for k in kept]
        (a.previews / "LISTENING.txt").write_text("\n".join(sh) + "\n")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
