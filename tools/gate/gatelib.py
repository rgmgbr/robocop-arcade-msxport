"""What the gate's analysers share (tools/gate/README.md): the ROM's labels, the verdict line, the
raster timing log's parser and openMSX 21's raster model, the logs of ticks and pictures, a gate's
reference numbers.

Every address an analyser needs comes from the ROM's labels (Labels). A label the ROM lacks is a
GateError that names it: the analyser prints "FAIL <gate>: <error>" and exits 2. No address of the ROM
is written in these files as a number.
"""
from __future__ import annotations

import bisect
import hashlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "tools"))
from ticklen import read as read_rows  # noqa: E402,F401  (tools/ticklen.py's reader of ticks and pictures logs)

BANKS = ("main", "far", "far2", "far3", "ram2", "snd")    # every build's labels files
# the far banks a build has only when its labels say so (FAR<n>_BANK, n = 4 to 7: room r1 opened FAR4
# and FAR5 on 2026-11-14, F5a's type bank is FAR6, map 2's boss FAR7): test92 and the builds before r1
# have none of them
FAR_OPT = ("far4", "far5", "far6", "far7", "far8")
# the maps 2-7 code overlay (F5a's a4: tools/mkrom.py --ramx, run from MAPRAM at RAMX_AT): its code file
# lies in RAM2's bank at RAMX_SRC - 8000h, in a build whose labels have RAMX_SRC
RAMX = "ramx"
LABEL = re.compile(r"^(\w+):\s+equ\s+\$([0-9a-fA-F]+)")
PAGE = 8 * 1024                     # a Konami SCC MegaROM's bank
# the build's code files beside its labels (tools/mkrom.py) and the bank each one is in the ROM: the
# fixed code from the ROM's start, the others at their bank's label (FAR_OPT's only in a build that has
# them)
BINS = (("code", None), ("far", "FAR_BANK"), ("far2", "FAR2_BANK"), ("far3", "FAR3_BANK")) + tuple(
    (b, b.upper() + "_BANK") for b in FAR_OPT) + (("ram2", "RAM2_BANK"), (RAMX, "RAM2_BANK"), ("snd", "SND_BANK"))
# the map each scene shows (tools/gate/gate.tcl gt_keys, gt_clears; the same-logic scenes by their round)
SCENE_MAP = {"m1": 1, "m2": 2, "m2s": 2, "m2b": 2, "m2k": 2, "m2g": 2, "m2kr": 2, "m3": 3, "m3b": 3, "m3s": 3, "m3t": 3,
             "m5": 5, "m5b": 5, "m5c": 5, "m5t": 5, "m5j": 5}


class GateError(Exception):
    """The gate itself cannot give a verdict (a missing label, file or log)."""


class Labels:
    """The labels of a ROM: BASE is its path without the extension (ROMS/game_t92; .rom and .labels
    are taken off). main is BASE.labels (the fixed code, the RAM, the constants), the others
    BASE.<bank>.labels: BANKS', each of FAR_OPT whose FAR<n>_BANK is a label of main, and ramx when
    RAMX_SRC is (`banks` lists the files read, in that order)."""

    def __init__(self, base: str):
        for ext in (".rom", ".labels"):
            if base.endswith(ext):
                base = base[: -len(ext)]
        self.base = base
        self.by = {}
        self.banks = list(BANKS)
        for bank in BANKS:
            self.by[bank] = self._read(bank)
        for bank in FAR_OPT:
            if bank.upper() + "_BANK" in self.by["main"]:
                self.by[bank] = self._read(bank)
                self.banks.append(bank)
        if "RAMX_SRC" in self.by["main"]:
            self.by[RAMX] = self._read(RAMX)
            self.banks.append(RAMX)

    def _read(self, bank: str) -> dict:
        path = self.path(bank)
        if not os.path.exists(path):
            raise GateError("no labels file %s" % path)
        d = {}
        with open(path) as f:
            for line in f:
                m = LABEL.match(line)
                if m:
                    v = int(m.group(2), 16)
                    d[m.group(1)] = v - (1 << 32) if v >= 1 << 31 else v
        return d

    def path(self, bank: str) -> str:
        """A bank's labels file."""
        return self.base + (".labels" if bank == "main" else ".%s.labels" % bank)

    def bins(self) -> list:
        """The build's code files (BINS' names) this build has, with the label of each one's bank."""
        return [(name, bank) for name, bank in BINS if name not in FAR_OPT + (RAMX,) or name in self.by]

    def bin_at(self, name: str, bank: str | None) -> int:
        """Where a code file of bins() lies in the ROM: its bank's start (the overlay at RAMX_SRC in it)."""
        if bank is None:
            return 0
        return self(bank) * PAGE + (self("RAMX_SRC") - 0x8000 if name == RAMX else 0)

    def far_banks(self) -> list:
        """The far banks of code this build has, in BINS' order (far, far2, far3, then FAR_OPT's)."""
        return [name for name, bank in self.bins() if name.startswith("far")]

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

    def check_rom(self) -> None:
        """The labels are the ROM's: each of the build's code files beside them (BASE.code.bin, .far.bin,
        ...: tools/mkrom.py's inputs; .far4.bin on only in a build whose labels name FAR4_BANK on) is the
        ROM's bytes where its bank is. A GateError otherwise (labels of another build beside the ROM: a
        run's breakpoints would land elsewhere)."""
        if not os.path.exists(self.base + ".rom"):
            raise GateError("no ROM %s.rom" % self.base)
        rom = self.rom()
        for name, bank in self.bins():
            path = "%s.%s.bin" % (self.base, name)
            if not os.path.exists(path):
                raise GateError("no %s: the labels cannot be tied to the ROM" % path)
            with open(path, "rb") as f:
                b = f.read()
            at = self.bin_at(name, bank)
            if not b or rom[at:at + len(b)] != b:
                raise GateError("%s is not the ROM's %s: the labels beside %s.rom are another build's" % (
                    os.path.basename(path), "start" if bank is None else "bank %d" % self(bank) + (
                        " at %04Xh" % (at % PAGE) if at % PAGE else ""), os.path.basename(self.base)))

    def code_names(self, bank: str, lo: int, hi: int) -> list:
        """The code labels of a file in [lo, hi): constants are upper case, code is not."""
        return sorted((v, n) for n, v in self.by[bank].items() if lo <= v < hi and not n.isupper())

    def pc_name(self, pc: int, bank_a: int | None = None) -> str:
        """A PC as label+offset: the fixed code; the routines run from RAM (the Z80's interrupt
        routine at ISR_RAM is FAR2's isr_rom, the effects' at PCM_ISR the sound bank's pcm_isr_rom, the
        maps 2-7 overlay at RAMX_AT ramx's own);
        a far bank's code when bank_a (the bank at A000h) says which."""
        L = self
        spans = [(L("ISR_RAM"), L("ISR_LEN", "far2"), "far2", L("isr_rom", "far2")),
                 (L("PCM_ISR"), L("PCM_ISR_LEN", "snd"), "snd", L("pcm_isr_rom", "snd"))]
        if RAMX in self.by:                     # (the maps 2-7 overlay, run where it is assembled)
            spans.append((L("RAMX_AT"), L("RAMX_END") - L("RAMX_AT"), RAMX, L("RAMX_AT")))
        for at, n, bank, src in spans:
            if at <= pc < at + n:
                return self._near(bank, src + pc - at, src, src + n)
        if 0x4000 <= pc < 0x8000:
            return self._near("main", pc, 0x4000, 0x8000)
        if L("FAR_AT") <= pc < L("FAR_AT") + PAGE and bank_a is not None:
            for bank in self.far_banks():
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


PARTED = "PARTED"                   # same logic: two builds part at a known VDP gate (not a PASS: not compared to the end)


def state(ok) -> str:
    """An analyser's result as the table's word: True PASS, PARTED, anything else FAIL."""
    return "PASS" if ok is True else PARTED if ok == PARTED else "FAIL"


def verdict(ok, gate: str, text: str) -> str:
    """The verdict line: PASS, FAIL (or PARTED), the gate, its numbers. Printed last by every analyser."""
    line = "%s %s: %s" % (state(ok), gate, text)
    print(line)
    return line


def run_main(gate: str, main) -> None:
    """An analyser's entry: exit 0 on PASS, 1 on FAIL, 3 on PARTED, 2 when the gate cannot judge (FAIL
    printed): a missing label or file, or a log it cannot read."""
    try:
        ok = main(sys.argv[1:])
    except (GateError, OSError, ValueError, IndexError, KeyError) as e:
        verdict(False, gate, "the gate cannot judge: %s: %s" % (type(e).__name__, e))
        sys.exit(2)
    sys.exit(0 if ok is True else 3 if ok == PARTED else 1)


def sha256(path: str) -> str:
    """A file's SHA-256 (hex)."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# --- the logs of ticks and pictures (gate.tcl gt_ticks_on): "<time> <VBL count> <ED_PH> <cam_x> <st_map> <flow>"
# a tick, "<time> <VBL count>" a picture
LONG = 0.5                          # s: a gap between two pictures or ticks this long is no play (a stage's end,
                                    # a text, a game over) or a stop; the gates count its time against the reference


def read_ticks(path: str) -> list:
    """[(time, VBL count, ED_PH, cam_x, map or None, flow or None)] (an older log has no map nor flow)."""
    if not os.path.exists(path):
        raise GateError("no log %s" % path)
    out = []
    with open(path) as f:
        for line in f:
            p = line.split()
            if len(p) >= 4:
                out.append((float(p[0]), int(p[1]), int(p[2]), int(p[3]), int(p[4]) if len(p) > 4 else None,
                            int(p[5]) if len(p) > 5 else None))
    return out


def vbl_rate(rows: list) -> float:
    """VBLs a second from a log's (time, VBL count, ...) rows: their steps under a second (60 Hz: 59.92)."""
    t = v = 0.0
    for a, b in zip(rows, rows[1:]):
        dt = b[0] - a[0]
        if 0 < dt < 1.0:
            t += dt
            v += (b[1] - a[1]) & 255
    return v / t if t > 1.0 else 59.92


def vbls(dt: float, dv: int, rate: float) -> int:
    """The VBLs between two lines of a log: their VBL counts' difference (8 bits) under a second; over it
    the time's (the count may have wrapped, or started again with a new game or a new round)."""
    if dt >= 1.0:
        return round(dt * rate)
    return dv & 255


def window_fault(ticks: list, lo: float, hi: float, want: int) -> str | None:
    """Why the ticks of [lo, hi) are not map `want` in play: a tick on another map, a flow other than 0 (a
    stage's end, a game over), no tick at all. None when the window is what the scene must show."""
    w = [r for r in ticks if lo <= r[0] < hi]
    if not w:
        return "no logic tick in the window"
    if any(r[4] is None for r in w):
        raise GateError("the ticks log has no map nor flow (an older harness): run the gate again")
    why = []
    other = sorted({r[4] for r in w} - {want})
    if other:
        why.append("map %s from %.2f s, not map %d" % (",".join(str(m) for m in other), next(r[0] for r in w if r[4] != want), want))
    flows = sorted({r[5] for r in w if r[5]})
    if flows:
        why.append("flow %s from %.2f s (not play)" % (",".join(str(f) for f in flows), next(r[0] for r in w if r[5])))
    return "; ".join(why) or None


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


def tl_maps(path: str) -> list:
    """The map at each VBL of a timing log (tl.tcl's "V <t> M<map>"; None where an older log has none)."""
    if not os.path.exists(path):
        raise GateError("no timing log %s" % path)
    out = []
    with open(path) as f:
        for line in f:
            p = line.split()
            if p and p[0] == "V":
                out.append(int(p[2][1:]) if len(p) > 2 and p[2][:1] == "M" and p[2][1:].isdigit() else None)
    return out


def tl_texts(path: str) -> list:
    """The times of the VBLs at which the texts between the rounds hold the palette (tl.tcl's "T1" after the
    map: from x_rt_stage or x_rt_intro to the VBL after x_tx_off; none in an older log). A caller places
    them with tl_pos, as the events."""
    if not os.path.exists(path):
        raise GateError("no timing log %s" % path)
    out = []
    with open(path) as f:
        for line in f:
            p = line.split()
            if p and p[0] == "V" and "T1" in p[3:4]:
                out.append(int(p[1]))
    return out


def tl_map_fault(path: str, want: int) -> str | None:
    """Why a timing log is not of map `want`: from its first VBL on that map to its end every VBL must be
    on it, and that first VBL in the log's first tenth (a log may begin in the round's change)."""
    maps = tl_maps(path)
    if not maps:
        return "no VBL in the log"
    if any(m is None for m in maps):
        raise GateError("%s has no map at its VBLs (an older harness): run the gate again" % short(path))
    if want not in maps:
        return "no VBL on map %d (maps %s)" % (want, ",".join(str(m) for m in sorted(set(maps))))
    i = maps.index(want)
    other = [k for k in range(i, len(maps)) if maps[k] != want]
    if other:
        return "map %d at VBL %d, after map %d" % (maps[other[0]], other[0], want)
    if i > len(maps) // 10:
        return "map %d only from VBL %d of %d" % (want, i, len(maps))
    return None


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
            if not toks or toks[0] == "#":
                continue                        # (the header: tl_start)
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


def tl_start(path: str) -> dict:
    """The registers tl.tcl's header gives as they were when the log began ("# start R1=<v> ..."; since b6k):
    {register: value}; {} for an older log."""
    with open(path) as f:
        toks = f.readline().split()
    if toks[:2] != ["#", "start"]:
        return {}
    return {int(m.group(1)): int(m.group(2)) for m in (re.fullmatch(r"R(\d+)=(\d+)", t) for t in toks[2:]) if m}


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
    """{(gate, run, window): {name: value}} from a reference file: tab-separated lines
    "<gate> <run> <window> <name>=<value> ...", # comments; a value is a number, else a string (a hash:
    16 hex digits, kept a string even when they are all decimal digits)."""
    if not os.path.exists(path):
        raise GateError("no reference file %s" % path)

    def val(v):
        if re.fullmatch(r"[0-9a-f]{16}", v):
            return v
        try:
            return float(v)
        except ValueError:
            return v
    out = {}
    with open(path) as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) < 4 or line.startswith("#"):
                continue
            out[(p[0], p[1], p[2])] = {k: val(v) for k, v in (kv.split("=", 1) for kv in p[3:])}
    return out


def ref_need(r: dict, names: tuple, gate: str, run: str, window: str) -> None:
    """A reference row must hold every number the gate compares (an older reference: save a new one)."""
    miss = [n for n in names if n not in r]
    if miss:
        raise GateError("the reference row %s %s %s has no %s: save a new reference" % (gate, run, window, ", ".join(miss)))


def ref_save(path: str, gate: str, rows: list) -> None:
    """This gate's rows [(run, window, {name: number})] into the reference file, the other gates' kept."""
    keep = []
    if os.path.exists(path):
        with open(path) as f:
            keep = [l for l in f if l.startswith("#") or (l.strip() and l.split("\t")[0] != gate)]
    with open(path, "w") as f:
        f.writelines(keep)
        for run, window, d in rows:
            f.write("\t".join([gate, run, window] + ["%s=%s" % (k, v if isinstance(v, str) else ("%.3f" % v).rstrip("0").rstrip("."))
                                                      for k, v in d.items()]) + "\n")
