"""Maps 2-7's solids blob (tools/mkrom.py solids_blob): the animated scenery's object (kind 3) carries its cells' first
and last map column in its points field (F10a2: msx/far10.asm xan_far asks no redraw while they lie off every page)."""
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import mkrom  # noqa: E402

OBJ = struct.Struct("<BBBBBHHH")


class AnimSpanTests(unittest.TestCase):

    def blob(self, text: str) -> bytes:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "m.solids"
            p.write_text(text)
            return mkrom.solids_blob(p, 16)

    def test_kind3_span(self):
        # map 5's: a crate (kind 0) and its pickup, then the $1B object over columns 49, 61-62 and 72-73
        text = ("obj 7 864 463 0 1 0\nobj 1 864 471 1280 -1 1\nobj 27 1047 431 0 0 3\n"
                "cell 49 10 2 -1 4 1 2 3 4\ncell 61 10 2 -1 4 1 2 3 4\ncell 62 10 2 -1 4 1 2 3 4\n"
                "cell 72 10 2 -1 4 1 2 3 4\ncell 73 10 2 -1 4 1 2 3 4\ncell 37 12 0 -1 2 1 2\n")
        b = self.blob(text)
        self.assertEqual((b[0], b[1]), (3, 6))
        objs = [OBJ.unpack_from(b, 2 + OBJ.size * k) for k in range(3)]
        self.assertEqual(objs[2][1], 3)
        self.assertEqual(objs[2][6:], (0, 49 | 73 << 8))      # y 0, points = first | last << 8
        self.assertEqual(objs[1][7], 1280)                     # a pickup's points as they were
        self.assertEqual(objs[0][7], 0)

    def test_ground_boxes(self):
        # (F7t2d) solid_ground_boxes $1D08's halves for every crate type: map 4's $A as its neighbours 6-9 and $B
        text = "".join(f"obj {t} {100 + 40 * k} 607 0 -1 0\n" for k, t in enumerate((6, 8, 10, 11, 12, 13, 5)))
        b = self.blob(text)
        boxes = [OBJ.unpack_from(b, 2 + OBJ.size * k)[3:5] for k in range(7)]
        self.assertEqual(boxes, [(16, 16), (16, 16), (16, 16), (16, 16), (12, 24), (8, 56), (0, 0)])


if __name__ == "__main__":
    unittest.main()
