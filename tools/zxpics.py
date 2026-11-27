#!/usr/bin/env python3
"""The pictures loaded once, packed with ZX0 (tools/zx0.py, offsets of at most 256): docs/ROM_ROOM_PLAN.md
option C1 (step R6). Each packed blob takes the plain blob's name in tools/mkrom.py (--blobhi), and its .inc
(pasted into rom.inc by mkrom: the blob's own .inc) gives the streams' offsets in it. msx/far15.asm zx_unz
unpacks a stream into VRAM through port 98h (C = the blob's first bank, DE = the stream's offset; the stream
may cross its banks, read at 8000h).

  story IN OUT   blob STORY (tools/msxfront.py story.bin: two halves of 24,576 bytes, VRAM lines 512-703 and
                 768-959): four streams, STZ_0 to STZ_3, one a picture of 96 lines (msx/far3.asm fr_spic, R6b: the
                 story's scene k waits only for its picture's stream, msx/far15.asm zj_need)
  bpp IN OUT     blob BPP (tools/msxfront.py bp_pic.bin: BP_LINES lines of 128 bytes, page 1 from BP_TOP):
                 one stream, BPZ_0 (msx/far3.asm bp_screen)
  ending IN OUT  blob END (tools/msxending.py ending.bin: the skyline strip, 32,768 bytes for VRAM 10000h,
                 then from EN_CARB the car and the atlas, 160 lines of 72 bytes at 18000h + 128 x line): one
                 stream of the strip and the 160 lines padded to 128 bytes with 0, VRAM 10000h-1CFFFh in
                 one run (page 3 is black when it loads: msx/far13.asm x_ending clears the four pages
                 first, so the padding writes the 0 already there): ENZ_0
  bonus IN INC OUT  blob BON (tools/msxbonus.py bonus.bin and bonus.inc): the tables BN_TAB to BN_LEN plain at
                 the blob's start (read at 8000h during the round: msx/far9.asm TABB 0), then the screen
                 (BN_BG, 212 lines, VRAM 10000h) and the atlas (BN_ATL, ATL_H lines, 18000h) as two
                 streams; OUT's .inc is bonus.inc with every offset moved to the packed blob (BN_BG and
                 BN_ATL the streams', BN_TAB to BN_LEN less BN_TAB), so msx/far9.asm keeps its names

  field IN LINES OUT  (R7) blob FLD, FL27 or FL28 (tools/msxfield.py's atlas, 128 bytes a line): the LINES lines
                 msx/gameinit_far.asm fo_init loads at a map's start (FIELD_LINES 96, FLD8_LINES 71) as one zero-run
                 stream from the blob's start, within one bank less KEEP (msx/far15.asm zr_vram); IN's .inc goes
                 along as OUT's (FLD's FIELD_LINES)

(R6c) BPZ_0 and BN_ATL are zero-run streams instead (zr_pack): a byte 1-127 is that many literal bytes, sent by
OTIR (never across a bank's end: a run is cut there); 80h-FFh is 1-128 zero bytes, sent by OTIR from a ring of zeros
or, where the page is black already (BEST PLAYERS' page 1, cleared before), skipped; 0 ends the stream. ZX0 costs the
Z80 about 55 T-states a byte; these streams cost OTIR's 23 and a token's 100, so the two pictures shown at once (BEST
PLAYERS at power-on and after the ending, the bonus round's atlas) load in about the plain build's time again.

Every stream is checked: tools/zx0.py unpack (or zr_unpack) gives its plain bytes back. Prints each stream's sizes.

Speed: a copy costs x_zx_unz about 300-480 T-states besides its bytes, a literal byte about 60, so short copies
are slower than literals. Each blob is packed with the largest copy penalty of PENS (bits added to every copy's
cost in tools/zx0.py's parse: fewer, longer copies) that keeps it in its banks (BANKS: the ROM room plan's C1
count) less KEEP, and the penalty is printed.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import zx0  # noqa: E402

MAX_OFF = 256                       # msx/far15.asm zx_unz: its ring holds the last 256 bytes
PENS = (64, 48, 32, 24, 16, 8, 0)   # the copy penalties tried, the fastest first
BANKS = {"story": 2, "bpp": 2, "ending": 2, "bonus": 3}     # (R6c: bpp 1 -> 2, bonus 2 -> 3, the zero-run streams)
KEEP = 2048                         # each blob's last bank keeps a 2 KiB strip slot free (tools/mkrom.py tail_slots):
                                    # the ROM's free slots no fewer than the plain blobs left
STORY_HALF = 24576
STORY_PIC = 12288                   # (R6b) a stream a picture: 96 lines, the scene k waits only for its own
BPP_LINE = 128
END_STRIP = 32768
END_CARB = 32768                    # tools/msxending.py EN_CARB
END_CAR_LINES = 160
END_CAR_W = 72


def stream(plain: bytes, label: str, pen: int = 0) -> bytes:
    z = zx0.pack(plain, 128, pen, MAX_OFF)
    if zx0.unpack(z) != plain:
        raise SystemExit(f"zxpics.py: {label} does not unpack to its plain bytes")
    print(f"  {label}: {len(plain)} -> {len(z)} bytes (penalty {pen})")
    return z


ZR_KMIN = 3                         # (R6c) the shortest zero run a token of its own (shorter: literals)
BANK = 8192


def zr_pack(plain: bytes, at: int, kmin: int = ZR_KMIN) -> bytes:
    """(R6c) plain -> a zero-run stream that starts at the blob's offset AT (its literal runs cut at the banks' ends)."""
    out = bytearray()
    i, n = 0, len(plain)
    lit = 0                                         # the literal run's start
    def flush(a: int, b: int) -> None:
        while a < b:
            room = BANK - (at + len(out) + 1) % BANK   # the bytes left in the bank after the token's byte
            m = min(b - a, 127, room if room else BANK)
            out.append(m)
            out.extend(plain[a:a + m])
            a += m
    while i < n:
        j = i
        while j < n and plain[j] == 0:
            j += 1
        if j - i >= kmin or (j == n and j > i):
            flush(lit, i)
            k = j - i
            while k:
                m = min(k, 128)
                out.append(0x7F + m)
                k -= m
            i = lit = j
        else:
            i = j + 1 if j == i else j
    flush(lit, n)
    out.append(0)
    return bytes(out)


def zr_unpack(z: bytes, at: int = 0) -> bytes:
    """(R6c) a zero-run stream's plain bytes (msx/far15.asm zr_tok's reading), its literal runs checked for the banks."""
    out = bytearray()
    p = 0
    while z[p]:
        c = z[p]
        p += 1
        if c < 0x80:
            if (at + p) // BANK != (at + p + c - 1) // BANK:
                raise ValueError("a literal run across a bank's end")
            out += z[p:p + c]
            p += c
        else:
            out += bytes(c - 0x7F)
    return bytes(out)


def zr_stream(plain: bytes, label: str, at: int) -> bytes:
    z = zr_pack(plain, at)
    if zr_unpack(z, at) != plain:
        raise SystemExit(f"zxpics.py: {label} does not unpack to its plain bytes")
    print(f"  {label}: {len(plain)} -> {len(z)} bytes (zero runs)")
    return z


def fit(parts: list[tuple[str, bytes]], budget: int) -> list[bytes]:
    """parts' streams with the largest penalty of PENS whose streams together take at most budget bytes."""
    for pen in PENS:
        zs = [zx0.pack(d, 128, pen, MAX_OFF) for _, d in parts]
        if sum(map(len, zs)) <= budget or pen == PENS[-1]:
            return [stream(d, label, pen) for label, d in parts]
    raise AssertionError


def write(out: Path, parts: list[tuple[str, bytes]], head: str, extra: list[str] | None = None,
          lead: bytes = b"", kinds: dict[str, str] | None = None) -> None:
    blob = bytearray(lead)
    lines = [f"; generated by tools/zxpics.py: {head}"]
    for name, z in parts:
        lines.append(f"{name}: equ {len(blob):<6} ; {(kinds or {}).get(name, 'ZX0')} stream, {len(z)} bytes")
        blob += z
    lines += extra or []
    out.write_bytes(bytes(blob))
    out.with_suffix(".inc").write_text("\n".join(lines) + "\n")
    print(f"{out}: {len(blob)} bytes, {(len(blob) + 8191) // 8192} banks")


def do_story(src: Path, out: Path) -> None:
    d = src.read_bytes()
    if len(d) != 2 * STORY_HALF:
        raise SystemExit(f"zxpics.py: {src} is {len(d)} bytes, not {2 * STORY_HALF}")
    pics = [(f"story {k}", d[k * STORY_PIC:(k + 1) * STORY_PIC]) for k in range(4)]
    zs = fit(pics, BANKS["story"] * 8192 - KEEP)
    write(out, [(f"STZ_{k}", z) for k, z in enumerate(zs)], "blob STORY packed (msx/far3.asm fr_spic)")


def do_bpp(src: Path, out: Path) -> None:
    d = src.read_bytes()
    if len(d) % BPP_LINE:
        raise SystemExit(f"zxpics.py: {src} is not whole lines of {BPP_LINE} bytes")
    z = zr_stream(d, "BEST PLAYERS", 0)             # (R6c) zero runs: page 1 black before it loads, its zeros skipped
    if len(z) > BANKS["bpp"] * 8192 - KEEP:
        raise SystemExit("zxpics.py: BEST PLAYERS passes its banks")
    write(out, [("BPZ_0", z)], "blob BPP packed (msx/far3.asm bp_screen)",
          [f"BPZ_LEN: equ {len(d)}            ; the plain bytes"], kinds={"BPZ_0": "zero-run"})


def do_ending(src: Path, out: Path) -> None:
    d = src.read_bytes()
    if len(d) != END_CARB + END_CAR_LINES * END_CAR_W:
        raise SystemExit(f"zxpics.py: {src} is {len(d)} bytes, not the strip and 160 lines of 72")
    plain = bytearray(d[:END_STRIP])
    for n in range(END_CAR_LINES):
        row = d[END_CARB + n * END_CAR_W:END_CARB + (n + 1) * END_CAR_W]
        plain += row + bytes(128 - END_CAR_W)
    write(out, [("ENZ_0", fit([("ending", bytes(plain))], BANKS["ending"] * 8192 - KEEP)[0])], "blob END packed (msx/far13.asm x_ending)",
          [f"ENZ_LEN: equ {len(plain)}           ; the plain bytes: VRAM 10000h on"])


def equates(text: str) -> list[tuple[str, int, str]]:
    out = []
    for line in text.splitlines():
        m = re.match(r"(\w+):\s*equ\s+(-?\d+)(.*)$", line)
        if m:
            out.append((m.group(1), int(m.group(2)), m.group(3)))
    return out


def do_bonus(src: Path, inc: Path, out: Path) -> None:
    d = src.read_bytes()
    text = inc.read_text()
    eq = {n: v for n, v, _ in equates(text)}
    bg, atl, tab, end, h = eq["BN_BG"], eq["BN_ATL"], eq["BN_TAB"], eq["BN_LEN"], eq["ATL_H"]
    if not (bg == 0 and atl == 212 * 128 and tab == atl + h * 128 and end == len(d)):
        raise SystemExit(f"zxpics.py: {inc} is not the layout this tool knows (BN_BG, BN_ATL, BN_TAB, BN_LEN)")
    lead = d[tab:end]
    if len(lead) > 8192:
        raise SystemExit("zxpics.py: the bonus round's tables pass a bank")
    z_bg = fit([("bonus screen", d[bg:atl])], 2 * 8192 - KEEP - len(lead))[0]
    z_atl = zr_stream(d[atl:tab], "bonus atlas", len(lead) + len(z_bg))   # (R6c) zero runs, sent by OTIR
    if len(lead) + len(z_bg) + len(z_atl) > BANKS["bonus"] * 8192 - KEEP:
        raise SystemExit("zxpics.py: the bonus round passes its banks")
    moved = {"BN_BG": len(lead), "BN_ATL": len(lead) + len(z_bg)}
    kind = {"BN_BG": "a ZX0 stream", "BN_ATL": "a zero-run stream"}
    lines = []
    for line in text.splitlines()[1:]:
        m = re.match(r"(\w+):(\s*)equ\s+(-?\d+)(.*)$", line)
        if m and m.group(1) in moved:
            v = moved[m.group(1)]
            line = f"{m.group(1)}:{m.group(2)}equ {v}{m.group(4)} ({kind[m.group(1)]})"
        elif m and m.group(1).startswith("BN_") and tab <= int(m.group(3)) <= end and m.group(1) not in ("BN_GREEN",):
            line = f"{m.group(1)}:{m.group(2)}equ {int(m.group(3)) - tab}{m.group(4)}"
        lines.append(line)
    blob = lead + z_bg + z_atl
    out.write_bytes(blob)
    out.with_suffix(".inc").write_text(
        "; generated by tools/zxpics.py from tools/msxbonus.py's bonus.inc: blob BON packed, the tables plain at its\n"
        "; start (read at 8000h), the screen as a ZX0 stream, the atlas as a zero-run stream (msx/far9.asm x_bonus)\n"
        + "\n".join(lines) + "\n")
    print(f"{out}: {len(blob)} bytes, {(len(blob) + 8191) // 8192} banks (the tables {len(lead)} plain)")


def do_field(src: Path, lines: int, out: Path) -> None:
    plain = src.read_bytes()
    if len(plain) < lines * BPP_LINE:
        raise SystemExit(f"zxpics.py: {src} has {len(plain)} bytes, under {lines} lines")
    z = zr_stream(plain[:lines * BPP_LINE], f"field {src.name} ({lines} lines)", 0)
    if len(z) > BANK - KEEP:
        raise SystemExit(f"zxpics.py: {src.name}'s stream ({len(z)} bytes) is over a bank less KEEP")
    out.write_bytes(z)
    if src.with_suffix(".inc").exists():
        out.with_suffix(".inc").write_text(src.with_suffix(".inc").read_text())


def main(argv: list[str]) -> int:
    if len(argv) == 5 and argv[1] == "field":
        do_field(Path(argv[2]), int(argv[3]), Path(argv[4]))
        return 0
    if len(argv) == 4 and argv[1] in ("story", "bpp", "ending"):
        {"story": do_story, "bpp": do_bpp, "ending": do_ending}[argv[1]](Path(argv[2]), Path(argv[3]))
        return 0
    if len(argv) == 5 and argv[1] == "bonus":
        do_bonus(Path(argv[2]), Path(argv[3]), Path(argv[4]))
        return 0
    print(__doc__.strip(), file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
