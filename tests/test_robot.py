"""The dome robots' pictures (tools/msxrobot.py, F10f3) and checkframe's model of them (blocks, layer, compose): the model
on small synthetic pictures, and the converter's blob against its own pictures (skipped without build/conv/m27/robot5.*,
or ROBOT_DIR's)."""
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
try:
    import numpy as np
    import msxrobot
except ImportError:                     # (the shared venv's: tools/ in Python, numpy and Pillow there)
    np = msxrobot = None

LAB = {"en_on": 0x100, "en_type": 0x101, "en_x": 0x102, "en_y": 0x104, "en_frame": 0x106, "en_face": 0x107,
       "en_dead": 0x108, "en_f1e": 0x109, "en_flash": 0x10A, "RB_BLK": 0xC100, "RB_ON": 0xC100 + 80, "RB_TK": 0xC100 + 82}


def dump(robots) -> bytes:
    """A .ramc (RAM from C100h) with the blocks RB_BLK + 40 k holding (x, y, frame, dead, flame, flash) and RB_ON set."""
    rc = bytearray(0x100)
    for k, (x, y, frame, dead, flame, flash) in enumerate(robots):
        if x is None:
            continue
        b = 40 * k - 1                  # (the block starts at en_type, one byte after en_on's address less 1)
        rc[b + 2:b + 4] = x.to_bytes(2, "little")
        rc[b + 4:b + 6] = y.to_bytes(2, "little")
        rc[b + 6], rc[b + 8], rc[b + 9], rc[b + 10] = frame, dead, flame, flash
        rc[80 + k] = 1
    return bytes(rc)


def pics():
    z = {"anchors": np.array([[k, 2, 3] for k in range(13)])}
    for k in range(13):
        z[f"p{k}"] = np.full((4, 6) if k < 9 else (6, 6), k + 1, np.uint8)
        z[f"p{k}"][0, 0] = 0
    return z


@unittest.skipIf(np is None, "numpy (the shared venv)")
class ModelTests(unittest.TestCase):

    def test_blocks(self):
        rbs = msxrobot.blocks(dump([(1700, 479, 5, 0, 10, 0), (None,) * 6]), LAB)
        self.assertEqual(rbs, [dict(k=0, x=1700, y=479, pose=4, flame=10, dead=0, flash=False)])

    def test_layer_body_then_flame(self):
        lay = msxrobot.layer(pics(), 100, 200, 8, 12)
        self.assertEqual([(a, b, e.shape) for a, b, e in lay], [(98, 197, (4, 6)), (98, 197, (6, 6))])
        self.assertEqual(int(lay[0][2][1, 1]), 9)
        self.assertEqual(int(lay[1][2][1, 1]), 13)
        self.assertEqual(int(msxrobot.layer(pics(), 100, 200, 8, 12, flash=True)[1][2][1, 1]), msxrobot.FLASH)

    def test_compose_flame_over_body_and_clip(self):
        stage = np.full((30, 40), 7, np.uint8)
        rbs = [dict(k=0, x=256 + 10, y=256 + 12, pose=8, flame=12, dead=0, flash=False),
               dict(k=1, x=256 + 1, y=256 + 1, pose=0, flame=0, dead=0, flash=False),     # clipped at the top left
               dict(k=1, x=256 + 20, y=256 + 20, pose=0, flame=0, dead=1, flash=False)]   # dying: not drawn
        out = msxrobot.compose(stage, pics(), rbs)
        self.assertEqual(int(out[12 - 3 + 1, 10 - 2 + 1]), 13)      # the flame's pixel over the body's
        self.assertEqual(int(out[12 - 3, 10 - 2]), 7)               # the flame's transparent corner: the body's one too
        self.assertEqual(int(out[0, 0]), 1)                         # pose 0's corner (-1, -2) cut: its (1, 2) pixel
        self.assertEqual(int(out[20, 20]), 7)
        self.assertTrue((stage == 7).all())


@unittest.skipIf(np is None, "numpy (the shared venv)")
class BlobTests(unittest.TestCase):
    D = Path(os.environ.get("ROBOT_DIR", ROOT / "build" / "conv" / "m27"))

    @unittest.skipUnless((D / "robot5.bin").exists() and (D / "robot5.npz").exists(), "no robot5.bin / robot5.npz")
    def test_blob_rebuilds_the_pictures(self):
        bank = (self.D / "robot5.bin").read_bytes()
        z = np.load(self.D / "robot5.npz")
        self.assertEqual(len(bank), 8192)
        _s, off, _k, n, nent = bank[0], bank[1] | bank[2] << 8, bank[3], bank[4], bank[5]
        self.assertEqual((n, nent, off), (28, 28, 0x400))
        vram = {}                           # (x, y) -> entry, as the two bands hold them
        got = {k: np.zeros_like(z[f"p{k}"]) for k in range(13)}
        at = off
        for i in range(nent):
            px, pyl, pyh, w, h, r0, k, c0 = bank[6 + 8 * i:14 + 8 * i]
            py = pyl | pyh << 8
            self.assertTrue(0 <= py % 256 < 32 and py // 256 in (0, 1) and py % 256 + h <= 32 and px + w <= 256)
            self.assertTrue(h <= 16 and w % 2 == 0 and c0 % 2 == 0)
            raw = np.frombuffer(bank[at:at + w // 2 * h], np.uint8).reshape(h, w // 2)
            slab = np.zeros((h, w), np.uint8)
            slab[:, 0::2], slab[:, 1::2] = raw >> 4, raw & 15
            at += w // 2 * h
            for yy in range(h):
                for xx in range(w):
                    self.assertNotIn((px + xx, py + yy), vram, "two slabs in the same VRAM pixel")
                    vram[(px + xx, py + yy)] = 1
            got[k - 1][r0:r0 + h, c0:c0 + w] = slab
        for k in range(13):
            self.assertTrue((got[k] == z[f"p{k}"]).all(), f"picture {k} is not rebuilt from its slabs")
            w, h, ax, ay = bank[msxrobot.PICS + 4 * k:msxrobot.PICS + 4 * k + 4]
            self.assertEqual((w, h), z[f"p{k}"].shape[::-1])
            self.assertEqual((ax, ay), tuple(int(v) for v in z["anchors"][k][1:]))
        self.assertEqual({z[f"p{k}"].shape for k in range(13)}, {(32, 32), (48, 32)})
        self.assertTrue(all(int(z[f"p{k}"].max()) <= 14 and 0 not in set(z[f"p{k}"][z[f"p{k}"] > 0].tolist()) for k in range(13)))


if __name__ == "__main__":
    unittest.main()
