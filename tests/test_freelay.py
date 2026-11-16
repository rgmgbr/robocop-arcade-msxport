"""tools/freelay.py's rules and its entries' search (cf3b) on synthetic pictures: no arcade data."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

try:
    import numpy as np
    import freelay as fl
except ImportError:                                     # (numpy: the shared venv)
    np = None


class Stub:
    """A Converter's box: one layer costs 10 a pixel, a pair 4 (gain 6 a pixel), when its pixels hold two pens."""

    def box(self, part, x, y):
        win = part[max(0, y):max(0, y + 16), max(0, x):max(0, x + 16)]
        n = int((win > 0).sum())
        if not n:
            return None
        two = len(set(win[win > 0].tolist())) > 1
        return {"e_one": 10.0 * n, "gain": 6.0 * n if two else 0.0, "has_b": two, "x": x}


@unittest.skipIf(np is None, "numpy (the shared venv)")
class FreeLayTest(unittest.TestCase):
    def setUp(self):
        self.img = np.zeros((32, 32), np.uint8)
        self.img[:, :16] = 1
        self.img[::2, 16:] = 2
        self.img[1::2, 16:] = 3                         # the right half: two pens, a pair gains there

    def test_mirrored(self):
        self.assertEqual(fl.mirrored(((0, -15, 1), (-20, -31, 0))), ((-14, -15, 1), (6, -31, 0)))
        self.assertEqual(fl.mirrored(fl.mirrored(((3, -6, 0),))), ((3, -6, 0),))

    def test_drops_and_nspr(self):
        lay = [(0, 0, 0), (16, 0, 1)]
        self.assertEqual(fl.nspr(lay), 3)
        self.assertEqual(sorted(fl.nspr(d) for d in fl.drops(lay)), [1, 2, 2])

    def test_gun_lines(self):
        F = fl.Free(Stub(), self.img, ay=31, gun=(-31, -16))
        lay = [(0, 0, 0), (16, 0, 1), (0, 16, 0), (16, 16, 0)]
        self.assertTrue(any("gun lines" in f for f in F.faults(lay)))
        self.assertFalse(F.faults([(0, 0, 0), (16, 0, 0), (0, 16, 0), (16, 16, 1)]))

    def test_ceiling_holds(self):
        F = fl.Free(Stub(), self.img, ay=31)
        start = [(0, 0, 0), (16, 0, 1), (0, 16, 0), (16, 16, 1)]
        e0 = F.error(start)
        F.nmax = 5                                      # one pair must go: its loss passes the ceiling
        lay, e = F.anneal(start, 400, 1, ceil=e0)
        self.assertIsNone(lay)
        lay, e = F.anneal(start, 400, 1, ceil=e0 * 1.5)
        self.assertIsNotNone(lay)
        self.assertLessEqual(fl.nspr(lay), 5)
        self.assertLessEqual(e, e0 * 1.5)


if __name__ == "__main__":
    unittest.main()
