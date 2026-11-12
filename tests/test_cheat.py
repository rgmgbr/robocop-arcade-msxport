"""The cheat build (tools/mkrom.py --cheat, --invuln; make rom CHEAT=1 INVULN=1): its options are
refused out of a test build, its code is assembled only in such builds (inside "if CHEAT" and
"if INVULN"), and the Makefile passes them and names the ROM apart."""
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import mkrom  # noqa: E402

CHEAT_NAMES = re.compile(r"\b(cheat_far|cheat_keys|x_cheat_keys|j_cheat_keys|ck_arm)\b")


def conditions(path: Path):
    """Each line of an asm file with the conditions it is assembled under (if/else/endif, nested)."""
    stack = []
    for line in path.read_text().splitlines():
        code = line.split(";", 1)[0].strip()
        word = code.split()[0].lower() if code else ""
        if word == "if":
            stack.append(code.split(None, 1)[1].strip())
            yield line, tuple(stack)
        elif word == "else":
            stack[-1] = "not " + stack[-1]
            yield line, tuple(stack)
        elif word == "endif":
            yield line, tuple(stack)
            stack.pop()
        else:
            yield line, tuple(stack)


class CheatTests(unittest.TestCase):
    def test_mkrom_refuses_a_cheat_out_of_a_test_build(self):
        for opts in (["--cheat"], ["--invuln"], ["--tag", "5", "--invuln"], ["--cheat", "--invuln"]):
            with self.subTest(opts=opts):
                self.assertEqual(mkrom.main(["mkrom.py", "a", "96", "b.asm", "c.rom"] + opts), 2)

    def test_the_cheat_code_is_in_its_if_blocks(self):
        for path in sorted((ROOT / "msx").glob("*.asm")):
            for line, conds in conditions(path):
                code = line.split(";", 1)[0]
                if CHEAT_NAMES.search(code):
                    self.assertIn("CHEAT", conds, f"{path.name}: {line.strip()}")
                # (no product code under an else of INVULN; under an else of CHEAT only FAR2's first slot,
                # the product's x_unused)
                self.assertNotIn("not INVULN", conds, f"{path.name}: {line.strip()}")
                if "not CHEAT" in conds and code.strip() and code.split()[0].lower() not in ("else", "endif"):
                    self.assertEqual(path.name, "far2.asm", line.strip())
                    self.assertIn(code.split()[0], ("x_unused:", "nop"), line.strip())
        # (the definitions: msx/equ.inc's entry point and msx/ram.inc's byte, unused by the product)
        defs = [n for n in ("equ.inc", "ram.inc") if CHEAT_NAMES.search((ROOT / "msx" / n).read_text())]
        self.assertEqual(defs, ["equ.inc", "ram.inc"])

    def test_invuln_touches_only_his_loss_death_and_time_out(self):
        where = {p.name for p in (ROOT / "msx").glob("*.asm")
                 for line, conds in conditions(p) if "INVULN" in conds}
        self.assertEqual(where, {"robocop.asm", "shots.asm"})

    def test_the_makefile_passes_the_options(self):
        r = subprocess.run(["make", "-n", "rom", "TAG=5", "CHEAT=1", "INVULN=1", "BUILD=/nonexistent/build"],
                           cwd=ROOT, capture_output=True, text=True)
        cmd = " ".join(l for l in r.stdout.replace("\\\n", " ").splitlines() if "tools/mkrom.py" in l)
        self.assertIn("game_test5_cheat.rom", cmd)
        self.assertIn("--cheat", cmd)
        self.assertIn("--invuln", cmd)
        r = subprocess.run(["make", "-n", "rom", "TAG=5", "BUILD=/nonexistent/build"], cwd=ROOT,
                           capture_output=True, text=True)
        cmd = " ".join(l for l in r.stdout.replace("\\\n", " ").splitlines() if "tools/mkrom.py" in l)
        self.assertIn("game_test5.rom", cmd)
        self.assertNotIn("--cheat", cmd)
        self.assertNotIn("--invuln", cmd)


if __name__ == "__main__":
    unittest.main()
