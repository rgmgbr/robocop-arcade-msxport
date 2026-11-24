"""tools/banklint.py (LINT1): no far bank calls a fixed routine that leaves another bank at A000h, and the lint
finds map 3's crash (CR1: FAR17's o13_free called en_damage plainly; its return ran FAR6's bytes)."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import banklint  # noqa: E402


def lint(src: Path) -> banklint.Lint:
    lt = banklint.Lint(src, dict(banklint.DEFS))
    lt.hits_found = lt.run()
    return lt


class BankLint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.main = lint(ROOT / "msx")

    def summary(self, name: str) -> set:
        g = self.main.units["game.asm"]
        return set(map(str, self.main.summary(g, g.labels[name])))

    def test_tree_is_clean(self):
        self.assertEqual(self.main.hits_found, [])

    def test_summaries(self):
        """The model finds tyx's leak, en_damage's through it, and the restores of fx_keep and fx_far."""
        self.assertEqual(self.summary("tyx"), {"FAR6_BANK"})
        self.assertEqual(self.summary("en_damage"), {"FAR6_BANK", "KEEP"})
        self.assertEqual(self.summary("mapa"), {"ARG"})
        for name in ("fx_keep", "fx_far", "f4_keep"):
            self.assertEqual(self.summary(name), {"KEEP"}, name)

    def test_cr1_crash_is_found(self):
        """The negative control: o13_free's fx_keep put back to the plain call that crashed map 3."""
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "msx"
            shutil.copytree(ROOT / "msx", src)
            f17 = src / "far17.asm"
            lines = f17.read_text().splitlines()
            k = next(i for i, ln in enumerate(lines) if ln.startswith("o13_free:"))
            at = next(i for i in range(k, k + 6) if lines[i].split(";")[0].split() == ["call", "fx_keep"])
            lines[at] = "        call en_damage"
            f17.write_text("\n".join(lines) + "\n")
            hits = lint(src).hits_found
        self.assertEqual([(h[0], h[1], h[4], h[5]) for h in hits], [("far17.asm", at + 1, "en_damage", "FAR6_BANK")])

    def test_own_bank_is_allowed(self):
        """A call to a routine that leaves the caller's own bank is no hit (FAR6, the type bank, and tyx)."""
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "msx"
            shutil.copytree(ROOT / "msx", src)
            f6 = src / "far6.asm"
            f6.write_text(f6.read_text() + "\nbl_probe:\n        call en_damage\n        ret\n")
            hits = lint(src).hits_found
        self.assertEqual(hits, [])


class Far27Test(unittest.TestCase):
    """(BM1b) FAR27, the dome robots' bombs (RBV 1 builds only), is linted: its plain call of a routine that leaves
    another bank (CR1's en_damage, which leaves FAR6) is a hit, so banklint reads the RBV 1 code too."""

    def test_far27_bad_call_is_found(self):
        import shutil
        import subprocess
        import sys as _sys
        import tempfile
        from pathlib import Path as _P
        root = _P(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory() as tmp:
            src = _P(tmp) / "msx"
            shutil.copytree(root / "msx", src)
            f27 = src / "far27.asm"
            t = f27.read_text()
            self.assertIn("dbm_clr:", t)
            f27.write_text(t.replace("dbm_clr:", "dbm_clr:\n        call en_damage", 1))
            r = subprocess.run([_sys.executable, "-I", str(root / "tools" / "banklint.py"), "--src", str(src)],
                               capture_output=True, text=True, timeout=600)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("far27.asm:", r.stdout)


if __name__ == "__main__":
    unittest.main()
