"""tools/zx0.py and tools/zxpics.py (R6; R6c: the zero-run streams): ZX0 streams with offsets of at most 256 unpack to their input, and the
packed blobs keep what msx/far15.asm x_zx_unz and msx/far9.asm need (the bonus round's tables plain at 8000h)."""
import random
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import zx0  # noqa: E402
import zxpics  # noqa: E402


def far_offsets(z: bytes) -> list[int]:
    """Every new offset a stream asks (zx0.unpack's reading, offsets only)."""
    offs, pos, bits = [], 0, 0x80

    def bit():
        nonlocal bits, pos
        bits <<= 1
        if bits & 0xFF == 0:
            bits = (z[pos] << 1) | 1
            pos += 1
        v = bits >> 8 & 1
        bits &= 0xFF
        return v

    def elias(invert=False, first=None):
        v, ctl = 1, (first if first is not None else bit())
        while not ctl:
            v = v << 1 | (bit() ^ invert)
            ctl = bit()
        return v

    state = "lit"
    while True:
        if state == "lit":
            n = elias()             # (before pos is read: elias may take a byte for its bits)
            pos += n
            state = "new" if bit() else "rep"
        elif state == "rep":
            elias()
            state = "new" if bit() else "lit"
        else:
            msb = elias(invert=True)
            if msb == 256:
                return offs
            lsb = z[pos]
            pos += 1
            offs.append(msb * 128 - (lsb >> 1))
            elias(first=lsb & 1)
            state = "new" if bit() else "lit"


def sparse(lines: int, seed: int) -> bytes:
    """(R6c) an atlas-like picture: zero runs of every length between short pieces."""
    rnd = random.Random(seed)
    out = bytearray()
    while len(out) < lines * 128:
        out += bytes(rnd.choice((1, 2, 3, 7, 40, 200)))
        out += bytes(rnd.randrange(1, 256) for _ in range(rnd.choice((1, 3, 20, 150))))
    return bytes(out[:lines * 128])


def picture(lines: int, seed: int) -> bytes:
    """A SCREEN 5-like picture: runs, repeats a line above, noise."""
    rnd = random.Random(seed)
    out = bytearray()
    for y in range(lines):
        if y and rnd.random() < 0.3:
            out += out[-128:]
            continue
        row = bytearray()
        while len(row) < 128:
            row += bytes([rnd.randrange(256)]) * rnd.choice((1, 1, 2, 5, 17))
        out += row[:128]
    return bytes(out)


class Zx0(unittest.TestCase):
    def test_round_trip_near(self):
        for seed in range(4):
            d = picture(64, seed)
            z = zx0.pack(d, 128, None, zxpics.MAX_OFF)
            self.assertEqual(zx0.unpack(z), d)
            self.assertLess(len(z), len(d))
            self.assertTrue(all(1 <= o <= 256 for o in far_offsets(z)))

    def test_edges(self):
        for d in (b"\x00", b"\x01\x02", bytes(70000 % 9000), bytes(range(256)) * 3, b"\xAA" * 257):
            if d:
                z = zx0.pack(d, 0, None, 256)
                self.assertEqual(zx0.unpack(z), d)
                self.assertTrue(all(o <= 256 for o in far_offsets(z)))


class Zxpics(unittest.TestCase):
    def test_story_and_ending(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "story.bin").write_bytes(picture(384, 7))
            zxpics.do_story(t / "story.bin", t / "story_z.bin")
            z = (t / "story_z.bin").read_bytes()
            offs = [int(next(ln.split()[2] for ln in (t / "story_z.inc").read_text().splitlines()
                             if ln.startswith(f"STZ_{k}:"))) for k in range(4)] + [len(z)]
            self.assertEqual(b"".join(zx0.unpack(z[offs[k]:offs[k + 1]]) for k in range(4)),
                             (t / "story.bin").read_bytes())     # (R6b: a stream a picture of 96 lines)
            strip, car = picture(256, 8), picture(160, 9)[:160 * 72]
            (t / "ending.bin").write_bytes(strip + car)
            zxpics.do_ending(t / "ending.bin", t / "ending_z.bin")
            u = zx0.unpack((t / "ending_z.bin").read_bytes())
            self.assertEqual(u[:32768], strip)
            for n in range(160):
                row = u[32768 + 128 * n:32768 + 128 * (n + 1)]
                self.assertEqual(row, car[72 * n:72 * (n + 1)] + bytes(56))

    def test_bonus_tables_plain_first(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            bg, atl, tab = picture(212, 1), sparse(138, 2), bytes(range(256)) * 4 + bytes(40)
            (t / "bonus.bin").write_bytes(bg + atl + tab)
            a, b = len(bg), len(bg) + len(atl)
            (t / "bonus.inc").write_text(
                "; generated\nBN_BG:    equ 0             ; the screen\nBN_ATL:   equ %d\nATL_H:    equ 138\n"
                "BN_TAB:   equ %d\nBN_BOX:   equ %d\nBN_PT:    equ %d\nBN_PAL:   equ %d\nBN_LEN:   equ %d\n"
                "BN_GREEN: equ 9\n" % (a, b, b, b + 312, b + 1032, b + len(tab)))
            zxpics.do_bonus(t / "bonus.bin", t / "bonus.inc", t / "bonus_z.bin")
            z = (t / "bonus_z.bin").read_bytes()
            eq = {n: v for n, v, _ in zxpics.equates((t / "bonus_z.inc").read_text())}
            self.assertEqual(z[:len(tab)], tab)
            self.assertEqual((eq["BN_TAB"], eq["BN_BOX"], eq["BN_PT"], eq["BN_PAL"], eq["BN_LEN"]),
                             (0, 0, 312, 1032, len(tab)))
            self.assertEqual((eq["BN_GREEN"], eq["ATL_H"]), (9, 138))
            self.assertEqual(zx0.unpack(z[eq["BN_BG"]:eq["BN_ATL"]]), bg)
            self.assertEqual(zxpics.zr_unpack(z[eq["BN_ATL"]:], eq["BN_ATL"]), atl)   # (R6c: zero runs)


class ZeroRuns(unittest.TestCase):
    """(R6c) zxpics.zr_pack: zero runs and literal runs, the literals never across a bank's end."""
    def test_round_trip_at_every_bank_phase(self):
        d = sparse(138, 3)
        for at in (0, 1, 8190, 8191, 5000, 16383):
            z = zxpics.zr_pack(d, at)
            self.assertEqual(zxpics.zr_unpack(z, at), d)
            self.assertEqual(z[-1], 0)

    def test_edges(self):
        for d in (bytes(1), bytes(300), b"\x01", bytes([1, 0, 0, 2]), bytes([5]) * 400, bytes(2) + b"\x07" + bytes(2)):
            self.assertEqual(zxpics.zr_unpack(zxpics.zr_pack(d, 0)), d)

    def test_the_bank_cut(self):
        d = bytes([9]) * 300
        z = zxpics.zr_pack(d, 8100)                 # the literals reach the bank's end at 8192
        self.assertEqual(zxpics.zr_unpack(z, 8100), d)
        with self.assertRaises(ValueError):
            zxpics.zr_unpack(bytes([100]) + d[:100] + bytes(1), 8150)


if __name__ == "__main__":
    unittest.main()
