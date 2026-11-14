"""tools/msxsprites.py's joint layout of frames shown in a row (coherent_layouts, the holster's frames since
fid2): a pixel the arcade keeps from one frame to the next keeps its colour, every pixel is drawn, the boxes
are the anchor's 16 x 16 cells, and no line passes the line budget. Synthetic frames and colour distances;
needs numpy (the venv), skipped without it."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
try:
    import numpy as np
    import msxsprites
except ImportError:                             # (numpy and Pillow: ~/.venvs/msxports)
    np = msxsprites = None


def distances():
    """dpen (256 pens x 16 entries): pen k of RoboCop's palette (1-15) nearest entry k mod 7 + 1, its
    neighbours one step off, every other entry far."""
    d = np.full((256, 16), 100.0)
    for pen in range(1, 16):
        e = (pen - 1) % 7 + 1
        d[pen, e] = 0.0
        d[pen, e % 7 + 1] = 5.0
        d[pen, (e - 2) % 7 + 1] = 5.0
    return d


def frames(n: int):
    """n frames of a 48 x 32 body of mixed pens (the anchor at its feet's middle: (16, 48)), each with its
    own 6 x 6 patch of other pens (a spinning gun) on a cell where a few pens stay."""
    rng = np.random.default_rng(1)
    body = np.zeros((48, 32), np.uint8)
    body[4:48, 6:26] = rng.integers(1, 16, (44, 20))
    out = []
    for f in range(n):
        img = body.copy()
        img[20:26, 18:24] = rng.integers(1, 16, (6, 6))
        out.append((img, 16, 48))
    return out


def look(img, lay):
    out = np.zeros_like(img)
    for y, boxes in lay:
        for b in boxes:
            for k in range(16):
                for i in range(16):
                    yy, xx = y + k, b["x"] + i
                    if 0 <= yy < img.shape[0] and 0 <= xx < img.shape[1] and b["look"][k, i]:
                        out[yy, xx] = b["look"][k, i]
    return out


@unittest.skipIf(np is None, "numpy (the venv) not available")
class CoherentLayoutTests(unittest.TestCase):
    def test_kept_pixels_keep_their_colour(self):
        conv = msxsprites.Converter(distances())
        fr = frames(4)
        lays = msxsprites.coherent_layouts(conv, fr)
        looks = [look(img, lay) for (img, _ax, _ay), lay in zip(fr, lays)]
        for (img, ax, ay), lay, lk in zip(fr, lays, looks):
            self.assertTrue((lk[img > 0] > 0).all())                    # every pixel drawn
            for y, boxes in lay:
                self.assertEqual((y - ay) % 16, 0)                      # the anchor's cells
                for b in boxes:
                    self.assertEqual((b["x"] - ax) % 16, 0)
                self.assertLessEqual(len(boxes) + sum(1 for b in boxes if b["has_b"]), msxsprites.CAP)
        for (a, _x, _y), (b, _x2, _y2), la, lb in zip(fr, fr[1:], looks, looks[1:]):
            kept = (a > 0) & (a == b)
            self.assertGreater(int(kept.sum()), 0)
            self.assertEqual(int((kept & (la != lb)).sum()), 0)        # the kept pixels in their colour

    def test_the_holster_is_the_frames_from_38_to_47(self):
        self.assertEqual(msxsprites.HOLSTER, list(range(0x38, 0x48)))
        self.assertTrue(set(msxsprites.HOLSTER) <= set(msxsprites.BODIES))


if __name__ == "__main__":
    unittest.main()
