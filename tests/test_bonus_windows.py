"""The bonus round's window figures sit in their windows as the arcade's (F6f, the user's report on test119):
each figure frame's picture (BN_PT in build/conv/bonus/bonus.bin, at bt_rec2's x and y as msx/far9.asm tg_new
places it: x + dx, y + dy - 16) must cover the lines and columns that MAME shows it on. The table was measured
from MAME 0.289's snapshots of a round with the crosshair parked (tools/mamebonus.lua's log and snapshots, every
figure frame in each of the three windows: the figure's rows in MAME's frame - 16, the screen's mapping in
tools/msxbonus.py). Skipped without a build tree (BUILD, else build/: conv/bonus)."""
import os
import re
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BON = Path(os.environ.get("BUILD") or ROOT / "build") / "conv" / "bonus"
WINDOWS = (96, 128, 160)                       # the figures' x (bonus_spawner's records $1410C)
LINES = {0: (109, 113), 1: (106, 113), 2: (102, 113), 3: (98, 113)}   # frame: our first and last line
COLS = (-4, 3)                                  # the first and last column from the window's x
FAM2 = 44                                       # the pose ids: family 2's base (+ 2 frame + facing)


@unittest.skipUnless((BON / "bonus.bin").exists() and (BON / "bonus_tab.inc").exists(), "no build/conv/bonus")
class WindowFigureTests(unittest.TestCase):
    def setUp(self):
        inc = (BON / "bonus.inc").read_text()
        self.pt = int(re.search(r"^BN_PT:\s+equ\s+(\d+)", inc, re.M)[1])
        self.blob = (BON / "bonus.bin").read_bytes()
        tab = (BON / "bonus_tab.inc").read_text().split("bt_rec2:", 1)[1].splitlines()[1:4]
        self.recs = [[int(v) for v in ln.split("dw", 1)[1].split(",")] for ln in tab]

    def test_records(self):
        self.assertEqual([r[1] for r in self.recs], list(WINDOWS))
        self.assertEqual([r[3] for r in self.recs], [2, 2, 2])

    def test_places(self):
        for rec in self.recs:
            x, y = rec[1], rec[2]
            for fr, (top, bottom) in LINES.items():
                for lock in (0, 60):
                    for facing in (0, 1):
                        _, _, w, h, dx, dy = struct.unpack_from("<BBBBbb", self.blob, self.pt + 6 * (FAM2 + 2 * fr + facing + lock))
                        with self.subTest(x=x, frame=fr, facing=facing, locked=bool(lock)):
                            self.assertEqual((y + dy - 16, y + dy - 16 + h - 1), (top, bottom))
                            self.assertEqual((x + dx, x + dx + w - 1), (x + COLS[0], x + COLS[1]))


if __name__ == "__main__":
    unittest.main()
