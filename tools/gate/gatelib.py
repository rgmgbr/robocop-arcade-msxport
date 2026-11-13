"""What the gate's analysers share (tools/gate/README.md): the ROM's labels, the verdict line, the
raster timing log's parser and openMSX 21's raster model, the logs of ticks and pictures, a gate's
reference numbers.

Every address an analyser needs comes from the ROM's labels (Labels). A label the ROM lacks is a
GateError that names it: the analyser prints "FAIL <gate>: <error>" and exits 2. No address of the ROM
is written in these files as a number.
"""
from __future__ import annotations

import bisect
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "tools"))
from ticklen import read as read_rows  # noqa: E402,F401  (tools/ticklen.py's reader of ticks and pictures logs)

BANKS = ("main", "far", "far2", "far3", "ram2", "snd")
LABEL = re.compile(r"^(\w+):\s+equ\s+\$([0-9a-fA-F]+)")
PAGE = 8 * 1024                     # a Konami SCC MegaROM's bank


class GateError(Exception):
    """The gate itself cannot give a verdict (a missing label, file or log)."""


class Labels:
    """The labels of a ROM: BASE is its path without the extension (ROMS/game_t92; .rom and .labels
    are taken off). main is BASE.labels (the fixed code, the RAM, the constants), the others
    BASE.<bank>.labels."""

    def __init__(self, base: str):
        for ext in (".rom", ".labels"):
            if base.endswith(ext):
                base = base[: -len(ext)]
        self.base = base
        self.by = {}
        for bank in BANKS:
            path = base + (".labels" if bank == "main" else ".%s.labels" % bank)
            if not os.path.exists(path):
                raise GateError("no labels file %s" % path)
            d = {}
            with open(path) as f:
                for line in f:
                    m = LABEL.match(line)
                    if m:
                        v = int(m.group(2), 16)
                        d[m.group(1)] = v - (1 << 32) if v >= 1 << 31 else v
            self.by[bank] = d

    def __call__(self, name: str, bank: str = "main") -> int:
        if name not in self.by[bank]:
            raise GateError("%s has no label %s (%s)" % (os.path.basename(self.base), name, bank))
        return self.by[bank][name]

    def find(self, name: str) -> int:
        """A label from whichever file has it (the same value in all that do)."""
        vals = {d[name] for d in self.by.values() if name in d}
        if len(vals) != 1:
            raise GateError("%s has %s label %s" % (os.path.basename(self.base), "no" if not vals else "two values of", name))
        return vals.pop()

    def rom(self) -> bytes:
        with open(self.base + ".rom", "rb") as f:
            return f.read()

    def code_names(self, bank: str, lo: int, hi: int) -> list:
        """The code labels of a file in [lo, hi): constants are upper case, code is not."""
        return sorted((v, n) for n, v in self.by[bank].items() if lo <= v < hi and not n.isupper())

    def pc_name(self, pc: int, bank_a: int | None = None) -> str:
        """A PC as label+offset: the fixed code; the routines run from RAM (the Z80's interrupt
        routine at ISR_RAM is FAR2's isr_rom, the effects' at PCM_ISR the sound bank's pcm_isr_rom);
        a far bank's code when bank_a (the bank at A000h) says which."""
        L = self
        spans = [(L("ISR_RAM"), L("ISR_LEN", "far2"), "far2", L("isr_rom", "far2")),
                 (L("PCM_ISR"), L("PCM_ISR_LEN", "snd"), "snd", L("pcm_isr_rom", "snd"))]
        for at, n, bank, src in spans:
            if at <= pc < at + n:
                return self._near(bank, src + pc - at, src, src + n)
        if 0x4000 <= pc < 0x8000:
            return self._near("main", pc, 0x4000, 0x8000)
        if L("FAR_AT") <= pc < L("FAR_AT") + PAGE and bank_a is not None:
            for bank in ("far", "far2", "far3"):
                if bank_a == L(bank.upper() + "_BANK"):
                    return self._near(bank, pc, L("FAR_AT"), L("FAR_AT") + PAGE)
        return "%04X" % pc

    def _near(self, bank, pc, lo, hi):
        names = self.code_names(bank, lo, hi)
        i = bisect.bisect_right(names, (pc, "￿")) - 1
        if i < 0:
            return "%04X" % pc
        v, n = names[i]
        return n if v == pc else "%s+%d" % (n, pc - v)


def verdict(ok: bool, gate: str, text: str) -> str:
    """The verdict line: PASS or FAIL, the gate, its numbers. Printed last by every analyser."""
    line = "%s %s: %s" % ("PASS" if ok else "FAIL", gate, text)
    print(line)
    return line


def run_main(gate: str, main) -> None:
    """An analyser's entry: exit 0 on PASS, 1 on FAIL, 2 when the gate cannot judge (FAIL printed)."""
    try:
        ok = main(sys.argv[1:])
    except (GateError, OSError) as e:
        verdict(False, gate, "the gate cannot judge: %s" % e)
        sys.exit(2)
    sys.exit(0 if ok else 1)


def tcl_list(s: str) -> list:
    """A Tcl list's elements (words and braced elements, as gq_go writes its jobs)."""
    out, i, n = [], 0, len(s)
    while i < n:
        if s[i].isspace():
            i += 1
        elif s[i] == "{":
            depth, j = 1, i + 1
            while j < n and depth:
                depth += (s[j] == "{") - (s[j] == "}")
                j += 1
            out.append(s[i + 1:j - 1])
            i = j
        else:
            j = i
            while j < n and not s[j].isspace():
                j += 1
            out.append(s[i:j])
            i = j
    return out


# --- the raster timing log (tools/gate/tl.tcl)
TPL = 1368                          # VDP ticks a line
TPU = 21.47727                      # VDP ticks a microsecond (21,477,270 Hz); a Z80 T-state is 6
TOKEN = re.compile(r"([HRPSwWs])([0-9?]*)(?:=([\d,]+))?(?:/([0-9a-f]{4}))?(?:@(\d+))?"
                   r"(?:/([0-9a-f]+)/(\d)/([0-9a-f]+)/([0-9a-f]+))?")


def tl_frames(path: str) -> list:
    """The log as frames: (the V line's time or None, [(kind, number, value, time), ...]).
    H: value "pc/iff/b8/ba"; R: number the register, value its byte (a string); P: number the entry,
    value "rb,g"; S: number the status register (None: unknown), value the IN's PC (int); w, W: the two
    port 99h writes after a read."""
    if not os.path.exists(path):
        raise GateError("no timing log %s" % path)
    out = []
    with open(path) as f:
        for line in f:
            toks = line.split()
            if not toks:
                continue
            v = None
            if toks[0] == "V":
                v, toks = int(toks[1]), toks[2:]
            evs = []
            for t in toks:
                m = TOKEN.fullmatch(t)
                if not m or m.group(5) is None:
                    continue                    # ("s<n>": the frame's count of S#2 polls)
                kind, num, val, spc, tm, hpc, iff, b8, ba = m.groups()
                if kind == "H":
                    val = "%s/%s/%s/%s" % (hpc, iff, b8, ba)
                elif kind == "S":
                    val = int(spc, 16)
                evs.append((kind, int(num) if num.isdigit() else None, val, int(tm)))
            out.append((v, evs))
    return out


def tl_grid(frames: list, lines: int = 262):
    """The frame grid from the VBL probe's times. An IRQ probe fires at the CPU's next check (0-200
    ticks late), a port's watchpoint at the access's own time: the grid's phase is the earliest VBL
    probe against the period. VScan is display line 212, tick 202 (openMSX 21, VDP.cc scheduleVScan).
    Returns (V0, the period, the probes' spread)."""
    period = TPL * lines
    vs = [v for v, _ in frames if v is not None]
    if not vs:
        raise GateError("a timing log without a VBL")
    res = [v - vs[0] - round((v - vs[0]) / period) * period for v in vs]
    return vs[0] + min(res), period, max(res) - min(res)


def tl_pos(t: int, v0: int, period: int):
    """(frame, display line, tick in the line) of a time: display line 212, tick 202 at V0 + k period."""
    rel = t - v0 + 212 * TPL + 202
    k = rel // period
    r = rel - k * period
    return k, r // TPL, r % TPL


def tl_events(path: str, lines: int = 262):
    """The picture's events (H, R, P) with their raster place: [(frame, line, tick, kind, number,
    value, time)], and the grid (V0, period, spread)."""
    frames = tl_frames(path)
    v0, period, spread = tl_grid(frames, lines)
    out = []
    for _, evs in frames:
        for e in evs:
            if e[0] in "HRP":
                out.append(tl_pos(e[3], v0, period) + e)
    return out, v0, period, spread


# openMSX 21's model of a line (VDP.cc): R#18's horizontal adjust h = (R#18 & 15) ^ 7 moves the line's
# latch and its active area by 4 ticks a pixel. R#1's display bit, R#8's sprites and R#18 act from the
# next line's latch; R#2, R#23, R#25-R#27, R#7 and the palette act at once, where the beam is.
def h_of(r18: int) -> int:
    return (r18 & 15) ^ 7


def latch(h: int) -> int:
    return 144 + (h - 7) * 4


def active(h: int):
    return 258 + (h - 7) * 4, 1282 + (h - 7) * 4


AT_ONCE = (2, 7, 23, 25, 26, 27)    # the registers that act where the beam is
PLAY_END = 199                      # the play field's last display line; the strip's black lines
BLANK = (200, 202)                  # follow, then its glyphs' lines to 211
STRIP = (203, 211)


def is_at_once(kind, num) -> bool:
    return kind == "P" or (kind == "R" and num in AT_ONCE)


def pct(values: list):
    """(min, 1 %, median, 99 %, max) of a list, None when empty."""
    l = sorted(values)
    if not l:
        return None
    return [l[0], l[len(l) // 100], l[len(l) // 2], l[len(l) * 99 // 100], l[-1]]


def short(path: str) -> str:
    return os.path.basename(path)


# --- a gate's reference numbers (speed.py, holds.py, stops.py: --save writes them, --ref compares)
def ref_load(path: str) -> dict:
    """{(gate, run, window): {name: number}} from a reference file: tab-separated lines
    "<gate> <run> <window> <name>=<number> ...", # comments."""
    if not os.path.exists(path):
        raise GateError("no reference file %s" % path)
    out = {}
    with open(path) as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) < 4 or line.startswith("#"):
                continue
            out[(p[0], p[1], p[2])] = {k: float(v) for k, v in (kv.split("=") for kv in p[3:])}
    return out


def ref_save(path: str, gate: str, rows: list) -> None:
    """This gate's rows [(run, window, {name: number})] into the reference file, the other gates' kept."""
    keep = []
    if os.path.exists(path):
        with open(path) as f:
            keep = [l for l in f if l.startswith("#") or (l.strip() and l.split("\t")[0] != gate)]
    with open(path, "w") as f:
        f.writelines(keep)
        for run, window, d in rows:
            f.write("\t".join([gate, run, window] + ["%s=%s" % (k, ("%.3f" % v).rstrip("0").rstrip(".")) for k, v in d.items()]) + "\n")
