#!/usr/bin/env python3
"""trram.py --labels BASE_A [--labels-b BASE_B] [--trace DIR] [--mask FILE] [--gates FILE] [--strict]
         [--upto N] [--top N] A_ram.txt B_ram.txt

Same logic: two runs with the same inputs a logic tick (tools/gate/tr.tcl: A recorded or replayed, B
replayed on another build), their RAM at each tick's start compared tick by tick.

A_ram.txt, B_ram.txt: the runs' headers (OUT/TAG_ram.txt: the RAM blocks traced); the traces are
DIR/TAG.ram (DIR: the headers' folder by default). BASE_A, BASE_B: each run's ROM, its path without
the extension (its labels beside it; B's is A's by default).

Bytes are compared by NAME, not by address: each byte of A is named by the label at or below it
(within 256 bytes; every labels file of the ROM) and compared with the byte of the same name and
offset in B, wherever B's build keeps it: a build that moves its variables still compares. Bytes with
no counterpart in B are counted and listed, not compared.
A mask file's pairing words (M6b3c) compare some of A's bytes by ADDRESS instead: =NAME, =PREFIX* or
=@A..B, optionally ?NAME=V (only when A's byte at NAME is V at its first tick; it must stay V over the
record, or the verdict is a FAIL). Map 1 keeps its map's words in MAPRAM, where maps 2-7 keep overlays
whose labels a build may move (tools/gate/mask_m6.txt: =@MAPRAM..MAPRAM+3327?st_map=1).

The masks (tools/gate/mask_logic.txt by default; its header tells the syntax) leave out what is not
logic at a tick's start: the picture, the VDP's queue and jobs, the time, the sound, the build's own
addresses. Every other byte must agree.

The verdict:
  - PASS: no unmasked byte differs over every tick of A (the record): B has them all;
  - the first difference is named (the tick, each byte's name, address and two values) and classified
    with the known VDP gates (tools/gate/gates_logic.txt: logic that waits for the VDP, which two
    builds reach at different times; each rule names the fields its gate decides and the gate's own
    bytes):
      * PARTED: every differing byte is one a rule names, and that rule's own (masked) gate bytes
        differed at this tick's start or the one before: the evidence, with their values, is printed.
        The builds part there; nothing after it is compared, so this is not a PASS (--strict: a FAIL);
      * FAIL: a byte no rule explains;
  - FAIL as well: B with fewer ticks than A and no difference (not compared to the end); an unmasked
    byte of either build without a counterpart in the other (a renamed or a missing variable); with
    --map N, a trace whose first tick is not on map N (the scene's start round not applied).
A gate's verdict is an attribution, not a proof: read the bytes and the evidence it names.

Prints the ticks compared, the first difference, the names that differ most often (masked ones
marked *), then "PASS|FAIL same logic: ...".
"""
from __future__ import annotations

import argparse
import bisect
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gatelib import HERE, PARTED, GateError, Labels, run_main, verdict  # noqa: E402

REACH = 256                         # a byte is named by a label at most this far below it


def blocks(header: str) -> list:
    """[(name, first address, bytes)] from a run's header."""
    if not os.path.exists(header):
        raise GateError("no trace header %s" % header)
    out = []
    with open(header) as f:
        for line in f:
            p = line.split()
            if len(p) == 3 and not line.startswith("#"):
                out.append((p[0], int(p[1]), int(p[2])))
    if not out:
        raise GateError("no block in %s" % header)
    return out


def trace(header: str, trace_dir: str | None) -> bytes:
    tag = os.path.basename(header)[: -len("_ram.txt")]
    path = os.path.join(trace_dir or os.path.dirname(header), tag + ".ram")
    if not os.path.exists(path):
        raise GateError("no RAM trace %s" % path)
    with open(path, "rb") as f:
        return f.read()


class Names:
    """The traced bytes of a build by name: (aliases at the label, offset) for each address."""

    def __init__(self, lab: Labels, blks: list):
        self.lab, self.blks = lab, blks
        self.rec = sum(n for _, _, n in blks)
        at = {}
        for d in lab.by.values():
            for name, v in d.items():
                if any(b <= v < b + n for _, b, n in blks):
                    at.setdefault(v, set()).add(name)
        keys = sorted(at)
        self.addr, self.name, self.index = [], [], {}
        for _, base, n in blks:
            for a in range(base, base + n):
                k = bisect.bisect_right(keys, a) - 1
                if k >= 0 and a - keys[k] < REACH:
                    nm = (tuple(sorted(at[keys[k]])), a - keys[k])
                else:
                    nm = (("%04X" % a,), 0)
                self.index[a] = len(self.addr)
                self.addr.append(a)
                self.name.append(nm)

    def text(self, i: int) -> str:
        al, off = self.name[i]
        return "/".join(al) + ("+%d" % off if off else "")

    def find(self, nm: tuple) -> int | None:
        """The index of the byte another build names nm: its first alias this build has, plus the offset."""
        al, off = nm
        for a in al:
            for d in self.lab.by.values():
                if a in d:
                    return self.index.get(d[a] + off)
        if len(al) == 1 and re.fullmatch(r"[0-9A-F]{4}", al[0]):
            return self.index.get(int(al[0], 16))
        return None


def expr(text: str, lab: Labels) -> int:
    """A mask's address: labels and numbers joined by + - *, one label at least."""
    if not re.fullmatch(r"[\w+\-* ]+", text):
        raise GateError("a mask's address the gate cannot read: %s" % text)
    labels = 0

    def val(m):
        nonlocal labels
        w = m.group(0)
        if w.isdigit():
            return w
        labels += 1
        return str(lab.find(w))
    s = re.sub(r"\w+", val, text)
    if not labels:
        raise GateError("a mask's address without a label: %s" % text)
    return eval(s, {"__builtins__": {}})      # (digits and + - * only: checked above)


class Mask:
    def __init__(self, path: str, names: Names):
        if not os.path.exists(path):
            raise GateError("no mask file %s" % path)
        lab = names.lab
        with open(path) as f:
            words = [w for line in f for w in line.split("#", 1)[0].split()]
        known = set()
        for d in lab.by.values():
            known.update(d)
        self.masked = [False] * names.rec
        self.pair = []                          # (M6b3c) [(word, A's indices, (index, V) or None)]: compared by address
        self.cond = {}                          # index -> [(the index of the byte that makes it count, V or None)]: masked
                                                # when any holds (F10b4: one condition a byte until then, the file's last
                                                # winning: map 4's @PMB..PMB+7?st_map=4 unmasked those bytes of map 3's
                                                # @LF_RAM+5..LF_RAM+97?st_map=3, its slab job's)
        hit = Counter()
        for w in words:
            if w.startswith("="):               # (M6b3c) =@A..B, =NAME or =PREFIX*, ?NAME=V: by address, not by name
                pat, _, cond = w[1:].partition("?")
                if pat.startswith("@"):
                    lo, _, hi = pat[1:].partition("..")
                    idx = [names.index[a] for a in range(expr(lo, lab), expr(hi, lab) + 1) if a in names.index]
                else:
                    star, base = pat.endswith("*"), pat.rstrip("*")
                    if not any(k.startswith(base) if star else k == base for k in known):
                        raise GateError("the pairing %s names no label of %s" % (w, os.path.basename(lab.base)))
                    idx = [i for i, (al, off) in enumerate(names.name)
                           if any(a.startswith(base) if star else a == base for a in al)]
                ci = None
                if cond:
                    cn, _, cv = cond.partition("=")
                    ci = names.index.get(lab.find(cn))
                    if ci is None or not cv:
                        raise GateError("the pairing %s: its condition must be NAME=V, NAME in the trace" % w)
                    ci = (ci, int(cv, 0))
                self.pair.append((w, idx, ci))
                continue
            if w.startswith("@"):
                rng, _, cond = w[1:].partition("?")
                lo, _, hi = rng.partition("..")
                lo, hi = expr(lo, lab), expr(hi, lab)
                ci = None
                if cond:
                    cond, _, cv = cond.partition("=")   # (F5x3) ?NAME=V: masked while the byte is V
                    ci = names.index.get(lab.find(cond))
                    if ci is None:
                        raise GateError("the mask %s: %s is not in the trace" % (w, cond))
                    ci = (ci, int(cv, 0) if cv else None)
                for a in range(lo, hi + 1):
                    i = names.index.get(a)
                    if i is not None:
                        hit[w] += 1
                        if ci is None:
                            self.masked[i] = True
                        else:
                            self.cond.setdefault(i, []).append(ci)
                continue
            base = w[:-2] if w.endswith("+*") else w[:-1] if w.endswith("*") else w
            if not w.endswith("*") or w.endswith("+*"):
                if base not in known:
                    raise GateError("the mask %s names no label of %s" % (w, os.path.basename(lab.base)))
            elif not any(k.startswith(base) for k in known):
                raise GateError("the mask %s matches no label of %s" % (w, os.path.basename(lab.base)))
            for i, (al, off) in enumerate(names.name):
                if w.endswith("+*"):
                    m = base in al and off > 0
                elif w.endswith("*"):
                    m = any(a.startswith(base) for a in al)
                else:
                    m = base in al
                if m:
                    self.masked[i] = True
        self.words = words

    def is_masked(self, i: int, x: bytes, y: bytes, map_b) -> bool:
        if self.masked[i]:
            return True
        for ci, v in self.cond.get(i, ()):
            cb = map_b[ci]
            if v is not None:                   # (F5x3) masked while the byte is V in either run
                if x[ci] == v or (cb is not None and y[cb] == v):
                    return True
            elif not (x[ci] and cb is not None and y[cb]):
                return True
        return False


def gates(path: str, lab: Labels | None = None) -> list:
    """[(logic patterns, gate patterns, text)] from the gates file: "LOGIC... | GATE... | text". A pattern
    is NAME (a byte's label), PREFIX* (a label that starts so) or @EXPR (the one byte at that address:
    labels and numbers, A's labels; a field of a block, as @sl_blk+SL_LEN)."""
    if not os.path.exists(path):
        raise GateError("no gates file %s" % path)
    out = []
    with open(path) as f:
        for line in f:
            line = line.split("#", 1)[0].strip()
            if line:
                a, b, text = [p.strip() for p in line.split("|", 2)]
                out.append(([compile_pattern(p, lab) for p in a.split()], [compile_pattern(p, lab) for p in b.split()], text))
    return out


def compile_pattern(p: str, lab: Labels | None):
    if p.startswith("@"):
        if lab is None:
            return ("addr", p, None)
        return ("addr", p, expr(p[1:], lab))
    if p.endswith("*"):
        return ("prefix", p, p[:-1])
    return ("name", p, p)


def match(pattern, al: tuple, addr: int | None = None) -> bool:
    if isinstance(pattern, str):                # (a plain pattern: a name or PREFIX*)
        pattern = compile_pattern(pattern, None)
    kind, _, v = pattern
    if kind == "addr":
        return v is not None and addr == v
    if kind == "prefix":
        return any(a.startswith(v) for a in al)
    return v in al


def classify(first: list, before: list, rules: list) -> tuple:
    """first: [(aliases, offset, address, A, B)] of the first difference; before: [(aliases, address, the
    values (A, B) a tick before, the values at this tick)] of the masked bytes that differed at this tick's
    start or the one before. -> ([(the byte's name, A, B, the rule's text, [its gate's bytes that differed,
    with their values])], [the bytes no rule explains]). A byte is explained only by a rule that names it
    on the left and whose own gate bytes on the right differed: the evidence."""
    found, left = [], []
    for al, off, addr, va, vb in first:
        name = "/".join(al) + ("+%d" % off if off else "")
        for logic, gate, text in rules:
            if not any(match(p, al, addr) for p in logic):
                continue
            ev = [(b_al, b_addr, prev, now) for b_al, b_addr, prev, now in before if any(match(g, b_al, b_addr) for g in gate)]
            if ev:
                found.append((name, va, vb, text, ev))
                break
        else:
            left.append(name)
    return found, left


def evidence(ev: list) -> str:
    def vals(v):
        return "-" if v is None else "%d/%d" % v
    return ", ".join("%s %04X (A/B before %s, at it %s)" % ("/".join(al), addr, vals(prev), vals(now)) for al, addr, prev, now in ev[:4])


def run(lab_a: Labels, lab_b: Labels, hdr_a: str, hdr_b: str, trace_dir: str | None = None, mask: str | None = None,
        gates_file: str | None = None, strict: bool = False, upto: int | None = None, top: int = 20,
        gate: str = "same logic", want: int | None = None) -> tuple:
    """-> (ok, gate, text, lines); ok is True (PASS: no logic byte differs over the record's every tick),
    PARTED (the builds part at a known VDP gate, with its evidence: not compared after it) or False."""
    na, nb = Names(lab_a, blocks(hdr_a)), Names(lab_b, blocks(hdr_b))
    da, db = trace(hdr_a, trace_dir), trace(hdr_b, trace_dir)
    msk = Mask(mask or os.path.join(HERE, "mask_logic.txt"), na)
    rules = gates(gates_file or os.path.join(HERE, "gates_logic.txt"), lab_a)
    same_layout = na.addr == nb.addr and na.name == nb.name
    map_b = list(range(na.rec)) if same_layout else [nb.find(nm) for nm in na.name]
    paired, pfaults = [], []
    for w, idx, ci in msk.pair:                 # (M6b3c) compared by address while A's condition holds (its first tick)
        if ci is not None:
            vals = da[ci[0]::na.rec][: len(da) // na.rec]
            if not vals or vals[0] != ci[1]:
                continue
            moved = next((t for t, v in enumerate(vals) if v != ci[1]), None)
            if moved is not None:
                pfaults.append("the pairing %s holds at tick 1 but not at tick %d (compared by address throughout)" % (w, moved + 1))
        for i in idx:
            map_b[i] = nb.index.get(na.addr[i])
        paired.append("%s (%d bytes)" % (w, len(idx)))
    only_a = [i for i, j in enumerate(map_b) if j is None and not msk.masked[i]]
    msk_b = Mask(mask or os.path.join(HERE, "mask_logic.txt"), nb) if not same_layout else msk
    hit_b = set(j for j in map_b if j is not None)
    only_b = [j for j in range(nb.rec) if j not in hit_b and not msk_b.masked[j]]
    ta, tb = os.path.basename(hdr_a)[:-8], os.path.basename(hdr_b)[:-8]
    n_a, n_b = len(da) // na.rec, len(db) // nb.rec
    n = min(n_a, n_b)
    if upto:
        n = min(n, upto)
    out = ["%s vs %s: %d ticks compared (%d / %d); %d bytes a tick, %d of them masked%s" % (
        ta, tb, n, n_a, n_b, na.rec, sum(msk.masked) + len(msk.cond),
        "" if same_layout else "; the builds' RAM differs: compared by name")]
    if paired:
        out.append("  compared by address: %s" % "; ".join(paired))
    if n == 0:
        return False, gate, "%s vs %s: no tick to compare" % (ta, tb), out
    head = "%s vs %s" % (ta, tb)
    faults = list(pfaults)
    if only_a:                                  # (a renamed or a missing variable: not compared, so a fault)
        faults.append("%d unmasked bytes of %s without a counterpart in %s (renamed or gone: %s)" % (
            len(only_a), ta, tb, ", ".join(sorted({na.text(i).split("+")[0] for i in only_a})[:6])))
    if only_b:                                  # (B's new bytes: listed; their effect shows in A's bytes)
        out.append("  %d unmasked bytes of %s without a counterpart in %s (new in it: %s)" % (
            len(only_b), tb, ta, ", ".join(sorted({nb.text(j).split("+")[0] for j in only_b})[:8])))
    if want is not None:                        # (the scene's map at the first tick of both: the start round applied)
        for nm, names, data, tag in ((("st_map",), na, da, ta), (("st_map",), nb, db, tb)):
            i = names.index.get(names.lab("st_map"))
            if i is None:
                raise GateError("st_map is not in %s's trace" % tag)
            if data[i] != want:
                faults.append("%s's first tick is on map %d, its scene's is map %d (the start round not applied?)" % (tag, data[i], want))
    first = None
    count = Counter()
    prev_x = prev_y = None
    prev_masked = []
    for t in range(n):
        x = da[t * na.rec:(t + 1) * na.rec]
        y = db[t * nb.rec:(t + 1) * nb.rec]
        if same_layout and x == y:
            prev_masked, prev_x, prev_y = [], x, y
            continue
        diff = [i for i in range(na.rec) if map_b[i] is not None and x[i] != y[map_b[i]]]
        mk = {i: msk.is_masked(i, x, y, map_b) for i in diff}
        for nm in {(na.name[i][0], mk[i]) for i in diff}:
            count[nm] += 1
        now_masked = [i for i in diff if mk[i]]
        um = [i for i in diff if not mk[i]]
        if um and first is None:
            def at(i, xx, yy):
                return None if xx is None else (xx[i], yy[map_b[i]])
            before = [(na.name[i][0], na.addr[i], at(i, prev_x, prev_y), at(i, x, y)) for i in sorted(set(prev_masked) | set(now_masked))]
            first = (t + 1, um, x, y, before)
        prev_masked, prev_x, prev_y = now_masked, x, y
    if first is None:
        out.append("  no unmasked byte differs over %d ticks" % n)
        if n < n_a:
            faults.append("the same for %d ticks, but %s has %d of %s's %d: not compared to the end" % (n, tb, n_b, ta, n_a))
        if faults:
            ok, text = False, "%s: %s" % (head, "; ".join(faults))
        else:
            ok, text = True, "%s: %d ticks compared, the record's every tick, no unmasked byte differs" % (head, n)
    else:
        tick, um, x, y, before = first
        out.append("  first unmasked difference at tick %d (%d bytes):" % (tick, len(um)))
        for i in um[:40]:
            out.append("    %-28s %04X  %3d %3d" % (na.text(i), na.addr[i], x[i], y[map_b[i]]))
        found, left = classify([(na.name[i][0], na.name[i][1], na.addr[i], x[i], y[map_b[i]]) for i in um], before, rules)
        if left or faults:
            out.append("  unexplained: %s (the masked bytes that differed at that tick's start or the one before: %s)" % (
                ", ".join(left[:12]) or "-", ", ".join(sorted("/".join(b[0]) for b in before)[:20]) or "none"))
            ok = False
            text = "%s: the same for %d ticks; the first difference at tick %d %s" % (
                head, tick - 1, tick, "is unexplained: %s (A %s, B %s)" % (
                    ", ".join(left[:6]), x[um[0]], y[map_b[um[0]]]) if left else "is at a known gate, but: %s" % "; ".join(faults))
            if left and faults:
                text += "; " + "; ".join(faults)
        else:
            for name, va, vb, rule, ev in found:
                out.append("  %s A %d B %d: %s; the gate's own bytes: %s" % (name, va, vb, rule, evidence(ev)))
            ok = False if strict else PARTED
            rules_seen = []
            for _, _, _, rule, _ in found:
                if rule not in rules_seen:
                    rules_seen.append(rule)
            text = "%s: the same for %d of %d ticks; at tick %d they part at a known VDP gate, not compared after it: %s; %s" % (
                head, tick - 1, n_a, tick, "; ".join("%s (A %d, B %d)" % (nm, va, vb) for nm, va, vb, _, _ in found[:4]),
                "; ".join("%s, its bytes %s" % (r, evidence(next(f[4] for f in found if f[3] == r))) for r in rules_seen[:2]))
    out.append("  names differing (ticks), masked ones marked *:")
    for (al, mk), c in count.most_common(top):
        out.append("    %s%-28s %d" % ("*" if mk else " ", "/".join(al), c))
    return ok, gate, text, out


def main(argv: list) -> bool:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[1])
    ap.add_argument("--labels", required=True)
    ap.add_argument("--labels-b")
    ap.add_argument("--trace")
    ap.add_argument("--mask")
    ap.add_argument("--gates")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--upto", type=int)
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--map", type=int, help="the map both traces' first tick must show (the scene's)")
    ap.add_argument("a")
    ap.add_argument("b")
    a = ap.parse_args(argv)
    lab_a = Labels(a.labels)
    ok, gate, text, out = run(lab_a, Labels(a.labels_b) if a.labels_b else lab_a, a.a, a.b, a.trace, a.mask, a.gates,
                              a.strict, a.upto, a.top, want=a.map)
    print("\n".join(out))
    verdict(ok, gate, text)
    return ok


if __name__ == "__main__":
    run_main("same logic", main)
