"""tools/ramlint.py (BM3e): no two names of the RAM map share a byte while both can be live on a map; the lint finds
BM3d's fault (the bursts' unions rf_xb at tc_slot + 368, on bomb slot 2's DBM_S2) and two planted overlaps."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import ramlint  # noqa: E402


def lint(msx: Path, rbv: int) -> list:
    lt = ramlint.Lint(msx, rbv, ROOT / "build", ROOT / "Makefile", ROOT / "tools" / "ramlint_known.txt")
    return lt.run()


def pairs(hits) -> set:
    return {frozenset((h[1]["name"], h[2]["name"])) for h in hits}


class RamLint(unittest.TestCase):
    def test_tree_has_no_new_overlap(self):
        for rbv in (0, 1):
            hits = lint(ROOT / "msx", rbv)
            self.assertEqual([], [ramlint.describe(h) for h in hits], f"RBV {rbv}")

    def planted(self, name: str, old: str, new: str, rbv: int = 1) -> set:
        with tempfile.TemporaryDirectory() as tmp:
            msx = Path(tmp) / "msx"
            shutil.copytree(ROOT / "msx", msx)
            src = (msx / name).read_text(encoding="latin-1")
            self.assertEqual(1, src.count(old), old)
            (msx / name).write_text(src.replace(old, new), encoding="latin-1")
            return pairs(lint(msx, rbv))

    def test_finds_bm3d_rf_xb_on_bomb_slot_2(self):
        got = self.planted("rbfight.inc", "rf_xb:     equ LF_RAM+98 ", "rf_xb:     equ tc_slot+368 ")
        self.assertIn(frozenset(("rf_xb", "DBM_S2")), got)

    def test_finds_a_name_on_map_5s_tiles(self):
        got = self.planted("rbfight.inc", "BF_VY:     equ 544", "ZZ_T:      equ tc_slot+200 ; 4: planted\n"
                                                                 "BF_VY:     equ 544")
        self.assertIn(frozenset(("ZZ_T", "tc_slot")), got)

    def test_finds_two_bases_on_one_table(self):
        got = self.planted("ram.inc", "bcnt:      equ VARS+1280", "ZZ_G:      equ VARS+1152+20 ; 2: planted\n"
                                                                   "bcnt:      equ VARS+1280", rbv=0)
        self.assertIn(frozenset(("ZZ_G", "eb_tab")), got)


if __name__ == "__main__":
    unittest.main()
