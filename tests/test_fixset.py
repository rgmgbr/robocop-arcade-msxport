"""tools/fixset.py: the PROM rebuild, on synthetic data (no file of the original game)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import fixset  # noqa: E402


class RebuildTest(unittest.TestCase):
    def test_missing_prom_is_an_error(self) -> None:
        with self.assertRaises(ValueError):
            fixset.rebuild({"ep00-3": b"\0" * 16})

    def test_wrong_prom_data_is_an_error(self) -> None:
        files = {"mb7116e.12c": b"\1" * 1024, "mb7122e.17e": b"\1" * 2048}
        with self.assertRaises(ValueError):
            fixset.rebuild(files)

    def test_other_files_are_kept(self) -> None:
        saved = dict(fixset.PROMS)
        try:
            # stand-in PROMs whose expected hashes are those of the synthetic data
            import hashlib
            import zlib
            a, b = bytes(range(16)) * 32, bytes(range(15, -1, -1)) * 64
            fixset.PROMS.clear()
            fixset.PROMS["new_a"] = ("old_a", 512, zlib.crc32(a), hashlib.sha1(a).hexdigest())
            fixset.PROMS["new_b"] = ("old_b", 1024, zlib.crc32(b), hashlib.sha1(b).hexdigest())
            out = fixset.rebuild({"old_a": a + b"\7" * 512, "old_b": b + b"\7" * 1024, "ep02": b"x"})
            self.assertEqual(out, {"new_a": a, "new_b": b, "ep02": b"x"})
            self.assertEqual(fixset.rebuild(out), out)  # already rebuilt: unchanged
        finally:
            fixset.PROMS.clear()
            fixset.PROMS.update(saved)


if __name__ == "__main__":
    unittest.main()
