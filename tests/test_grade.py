"""tools/msxgrade.py: the colour grades map components, never indices."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from msxgrade import DEFAULT, GRADES, grade_pal  # noqa: E402


class GradeTest(unittest.TestCase):
    def test_tables(self):
        self.assertEqual(GRADES[0], tuple(range(8)))        # 1: plain
        self.assertEqual(GRADES[DEFAULT], (0, 1, 3, 4, 5, 6, 7, 7))   # robocop2's
        for t in GRADES:
            self.assertEqual(t[0], 0)                       # black stays black
            self.assertTrue(all(a <= b for a, b in zip(t, t[1:])))    # never darker, order kept

    def test_pairs(self):
        # V9938 pairs (R << 4 | B, G): R 3, B 5, G 2 -> 4, 6, 3 under robocop2's grade
        self.assertEqual(grade_pal(bytes([0x35, 0x02]), DEFAULT), bytes([0x46, 0x03]))
        # the dark blue 012 would gain chroma x1.88 under robocop2's grade (013): it keeps 012
        self.assertEqual(grade_pal(bytes([0x02, 0x01]), DEFAULT), bytes([0x02, 0x01]))
        self.assertEqual(grade_pal(bytes([0x33, 0x03]), DEFAULT), bytes([0x44, 0x04]))   # greys lift
        pal = bytes(range(32))      # plain: every component as it was (3 bits each)
        self.assertEqual(grade_pal(pal, 0), bytes(b & (0x77 if i % 2 == 0 else 7) for i, b in enumerate(pal)))


if __name__ == "__main__":
    unittest.main()
