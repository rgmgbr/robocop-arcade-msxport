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

The masks (tools/gate/mask_logic.txt by default; its header tells the syntax) leave out what is not
logic at a tick's start: the picture, the VDP's queue and jobs, the time, the sound, the build's own
addresses. Every other byte must agree.

The verdict:
  - no unmasked byte differs over the ticks both runs reached: PASS;
  - the first difference is named (the tick, each byte's name, address and two values) and classified
    with the known VDP gates (tools/gate/gates_logic.txt: logic that waits for the VDP, which two
    builds reach at different times):
      * a VDP gate: every differing byte belongs to a gate whose own (masked) bytes differed at this
        tick's start or the one before. The builds part there for a reason of time; the logic was
        the same up to that tick. PASS, unless --strict (a change that must not alter the timing
        either), saying where and at what gate;
      * unexplained: FAIL.
A VDP gate's verdict is an attribution, not a proof: check the bytes it names.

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
from gatelib import HERE, GateError, Labels, run_main, verdict  # noqa: E402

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
        self.cond = {}                          # index -> the index of the byte that makes it count
        hit = Counter()
        for w in words:
            if w.startswith("@"):
                rng, _, cond = w[1:].partition("?")
                lo, _, hi = rng.partition("..")
                lo, hi = expr(lo, lab), expr(hi, lab)
                ci = None
                if cond:
                    ci = names.index.get(lab.find(cond))
                    if ci is None:
                        raise GateError("the mask %s: %s is not in the trace" % (w, cond))
                for a in range(lo, hi + 1):
                    i = names.index.get(a)
                    if i is not None:
                        hit[w] += 1
                        if ci is None:
                            self.masked[i] = True
                        else:
                            self.cond[i] = ci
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
        ci = self.cond.get(i)
        if ci is None:
            return False
        cb = map_b[ci]
        return not (x[ci] and cb is not None and y[cb])


def gates(path: str) -> list:
    """[(logic patterns, gate patterns, text)] from the gates file: "LOGIC... | GATE... | text"."""
    if not os.path.exists(path):
        raise GateError("no gates file %s" % path)
    out = []
    with open(path) as f:
        for line in f:
            line = line.split("#", 1)[0].strip()
            if line:
                a, b, text = [p.strip() for p in line.split("|", 2)]
                out.append((a.split(), b.split(), text))
    return out


def match(pattern: str, al: tuple) -> bool:
    return any(a.startswith(pattern[:-1]) for a in al) if pattern.endswith("*") else pattern in al


def classify(first: list, before: set, rules: list) -> tuple:
    """first: [(aliases, offset)] of the first difference; before: the aliases of the masked bytes that
    differed at that tick's start or the one before. -> (the gates' texts, the names no gate explains)"""
    texts, left = [], []
    for al, off in first:
        for logic, gate, text in rules:
            if any(match(p, al) for p in logic) and any(match(g, b) for g in gate for b in before):
                if text not in texts:
                    texts.append(text)
                break
        else:
            left.append("/".join(al) + ("+%d" % off if off else ""))
    return texts, left


def run(lab_a: Labels, lab_b: Labels, hdr_a: str, hdr_b: str, trace_dir: str | None = None, mask: str | None = None,
        gates_file: str | None = None, strict: bool = False, upto: int | None = None, top: int = 20,
        gate: str = "same logic") -> tuple:
    na, nb = Names(lab_a, blocks(hdr_a)), Names(lab_b, blocks(hdr_b))
    da, db = trace(hdr_a, trace_dir), trace(hdr_b, trace_dir)
    msk = Mask(mask or os.path.join(HERE, "mask_logic.txt"), na)
    rules = gates(gates_file or os.path.join(HERE, "gates_logic.txt"))
    same_layout = na.addr == nb.addr and na.name == nb.name
    map_b = list(range(na.rec)) if same_layout else [nb.find(nm) for nm in na.name]
    only_a = [i for i, j in enumerate(map_b) if j is None]
    ta, tb = os.path.basename(hdr_a)[:-8], os.path.basename(hdr_b)[:-8]
    n = min(len(da) // na.rec, len(db) // nb.rec)
    if upto:
        n = min(n, upto)
    first = None
    count = Counter()
    prev_masked, before = set(), set()
    for t in range(n):
        x = da[t * na.rec:(t + 1) * na.rec]
        y = db[t * nb.rec:(t + 1) * nb.rec]
        if same_layout and x == y:
            prev_masked = set()
            continue
        diff = [i for i in range(na.rec) if map_b[i] is not None and x[i] != y[map_b[i]]]
        mk = {i: msk.is_masked(i, x, y, map_b) for i in diff}
        for nm in {(na.name[i][0], mk[i]) for i in diff}:
            count[nm] += 1
        now_masked = {na.name[i][0] for i in diff if mk[i]}
        um = [i for i in diff if not mk[i]]
        if um and first is None:
            first = (t + 1, um, x, y)
            before = prev_masked | now_masked
        prev_masked = now_masked
    out = ["%s vs %s: %d ticks compared (%d / %d); %d bytes a tick, %d of them masked%s" % (
        ta, tb, n, len(da) // na.rec, len(db) // nb.rec, na.rec, sum(msk.masked) + len(msk.cond),
        "" if same_layout else "; the builds' RAM differs: compared by name, %d bytes of %s have no counterpart (%s)" % (
            len(only_a), ta, ", ".join(sorted({na.text(i).split("+")[0] for i in only_a})[:8]) or "-"))]
    if n == 0:
        return False, gate, "%s vs %s: no tick to compare" % (ta, tb), out
    head = "%s vs %s: %d ticks compared" % (ta, tb, n)
    if first is None:
        out.append("  no unmasked byte differs")
        ok, text = True, head + ", no unmasked byte differs"
    else:
        tick, um, x, y = first
        out.append("  first unmasked difference at tick %d (%d bytes):" % (tick, len(um)))
        for i in um[:40]:
            out.append("    %-28s %04X  %3d %3d" % (na.text(i), na.addr[i], x[i], y[map_b[i]]))
        texts, left = classify([na.name[i] for i in um], before, rules)
        names = ", ".join(sorted({na.text(i).split("+")[0] for i in um})[:6])
        if left:
            out.append("  unexplained: %s (the masked bytes that differed at that tick's start or the one before: %s)" % (
                ", ".join(left[:12]), ", ".join(sorted("/".join(b) for b in before)[:20]) or "none"))
            ok, text = False, "%s, the same to tick %d; the first difference at tick %d is unexplained: %s" % (
                head, tick - 1, tick, ", ".join(left[:6]))
        else:
            out.append("  a VDP gate: %s" % "; ".join(texts))
            ok = not strict
            text = "%s, the same to tick %d; they part at tick %d at a VDP gate (%s): %s" % (
                head, tick - 1, tick, names, "; ".join(texts))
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
    ap.add_argument("a")
    ap.add_argument("b")
    a = ap.parse_args(argv)
    lab_a = Labels(a.labels)
    ok, gate, text, out = run(lab_a, Labels(a.labels_b) if a.labels_b else lab_a, a.a, a.b, a.trace, a.mask, a.gates,
                              a.strict, a.upto, a.top)
    print("\n".join(out))
    verdict(ok, gate, text)
    return ok


if __name__ == "__main__":
    run_main("same logic", main)
