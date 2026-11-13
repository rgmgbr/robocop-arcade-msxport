"""Stage 1's conversions are frozen: every converter output of build/conv that the ROM or the checks
read must keep the digest recorded in tests/data/stage1_conv.sha256 (.bin, .inc and the scenery's files
byte for byte, .npz by their arrays). Skipped without a build tree (BUILD, else build/: conv); the
digests' own code (tools/convsets.py) and the sets' table are tested on synthetic data. The HUD's two
files are the product's (ENERGY 40): a build tree made with another ENERGY fails here until `make hud`."""
import io
import os
import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import convsets  # noqa: E402

CONV = Path(os.environ.get("BUILD") or ROOT / "build") / "conv"
DIGESTS = ROOT / "tests" / "data" / "stage1_conv.sha256"


def npy(descr: str, shape: tuple, data: bytes, version: int = 1) -> bytes:
    """An .npy file's bytes (format 1.0 or 2.0), as numpy writes one."""
    head = f"{{'descr': '{descr}', 'fortran_order': False, 'shape': {shape!r}, }}"
    pre = 10 if version == 1 else 12
    head = head.ljust(-(-(pre + len(head) + 1) // 64) * 64 - pre - 1) + "\n"
    size = struct.pack("<H", len(head)) if version == 1 else struct.pack("<I", len(head))
    return b"\x93NUMPY" + bytes([version, 0]) + size + head.encode() + data


def npz(path: Path, arrays: dict, level: int = 6, date=(2026, 11, 13, 0, 0, 0), version: int = 1) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=level) as z:
        for name, (descr, shape, data) in arrays.items():
            z.writestr(zipfile.ZipInfo(name + ".npy", date), npy(descr, shape, data, version))


class DigestTests(unittest.TestCase):
    ARRAYS = {"look0": ("|u1", (2, 3), bytes(range(6))), "anchors": ("<i8", (1, 2), struct.pack("<qq", 5, 9))}

    def test_an_npz_is_digested_by_its_arrays(self):
        with tempfile.TemporaryDirectory() as d:
            a, b, c = (Path(d) / n for n in ("a.npz", "b.npz", "c.npz"))
            npz(a, self.ARRAYS)
            npz(b, dict(reversed(list(self.ARRAYS.items()))), level=1, date=(1988, 1, 1, 0, 0, 0), version=2)
            self.assertNotEqual(a.read_bytes(), b.read_bytes())         # other zip bytes,
            self.assertEqual(convsets.digest(a), convsets.digest(b))    # the same arrays
            self.assertEqual(convsets.npy_arrays(a)["look0"], ("|u1", (2, 3), bytes(range(6))))
            for change in ({"look0": ("|u1", (2, 3), bytes([9, 1, 2, 3, 4, 5]))},   # a pixel
                           {"look0": ("|u1", (3, 2), bytes(range(6)))},            # its shape
                           {"look0": ("|i1", (2, 3), bytes(range(6)))},            # its type
                           {"look1": self.ARRAYS["look0"]}):                       # its name
                arrays = {k: v for k, v in self.ARRAYS.items() if k != "look0" or "look1" not in change}
                arrays.update(change)
                npz(c, arrays)
                self.assertNotEqual(convsets.digest(c), convsets.digest(a), change)

    def test_other_files_are_digested_strictly(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.bin"
            p.write_bytes(b"abc")
            self.assertEqual(convsets.digest(p), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")

    def test_the_digest_file_and_the_check(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "x.bin").write_bytes(b"abc")
            npz(d / "y.npz", self.ARRAYS)
            lines = ["# a comment", f"{convsets.digest(d / 'x.bin')}  x.bin", f"{convsets.digest(d / 'y.npz')}  y.npz  # by its arrays",
                     f"{'0' * 64}  gone.inc"]
            (d / "f.sha256").write_text("\n".join(lines) + "\n")
            digests = convsets.read_digests(d / "f.sha256")
            self.assertEqual([n for _h, n in digests], ["x.bin", "y.npz", "gone.inc"])
            self.assertEqual(convsets.differing(d, digests), ["gone.inc (missing)"])
            (d / "x.bin").write_bytes(b"abd")
            self.assertEqual(convsets.differing(d, digests), ["x.bin", "gone.inc (missing)"])


class SetTests(unittest.TestCase):
    def test_which_set_each_map_shows(self):
        self.assertEqual(convsets.set_of(1), convsets.ST1)              # stage 1: its own, frozen
        for n in convsets.BUILT:
            self.assertIn(n, range(2, 8))
            self.assertEqual(convsets.set_of(n), convsets.M27)
        for n in set(convsets.MAPS) - set(convsets.BUILT):              # (until their own steps)
            self.assertEqual(convsets.set_of(n), convsets.ST1)
        with self.assertRaises(ValueError):
            convsets.set_of(8)

    def test_the_files_of_a_map(self):
        conv = Path("build/conv")
        f1 = convsets.files(conv, 1)
        self.assertEqual(f1["stage"], conv / "stage1")
        self.assertEqual(f1["enemies"], conv / "enemies_spr.npz")
        self.assertEqual(f1["enemies_format"], "ENE")
        self.assertEqual(f1["field"], {10: conv / "field.npz"})
        m = convsets.BUILT[0]
        f2 = convsets.files(conv, m)
        self.assertEqual(f2["stage"], conv / "m27" / f"stage{m}")
        self.assertEqual(f2["enemies"], conv / "m27" / "enemies2.npz")
        self.assertEqual(f2["enemies_format"], "EN2")
        self.assertEqual(f2["field"], {10: conv / "m27" / "field.npz", 8: conv / "m27" / "field8.npz"})
        for role in ("robocop", "boom", "gren", "bike"):
            self.assertEqual(f2[role].parent, conv / "m27")
        for f in (f1, f2):                                              # ED-209 and the HUD: stage 1's
            self.assertEqual(f["ed209"], conv / "ed209.npz")
            self.assertEqual(f["hud"], conv / "hud.bin")

    def test_the_frozen_list_is_the_digest_files(self):
        self.assertEqual([n for _h, n in convsets.read_digests(DIGESTS)], list(convsets.STAGE1_FILES))
        for h, _n in convsets.read_digests(DIGESTS):
            self.assertRegex(h, r"^[0-9a-f]{64}$")
        self.assertFalse([n for n in convsets.STAGE1_FILES if n.endswith(".png")])


class FrozenTests(unittest.TestCase):
    @unittest.skipUnless(CONV.is_dir(), "no build tree (BUILD, else build/)")
    def test_stage_1s_conversions_are_as_frozen(self):
        self.assertEqual(convsets.differing(CONV, convsets.read_digests(DIGESTS)), [])


if __name__ == "__main__":
    unittest.main()
