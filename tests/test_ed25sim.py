"""Map 7's $25 and $26 model (tools/ed25sim.py, F12b0): its rules on their own, and against MAME's logs of the set piece
(build/dossier/F12_map7/run4 and run6, or the folder named by ED25_CAPTURES); those are skipped without the captures,
the table check without build/arcade/maincpu.bin."""
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import ed25sim  # noqa: E402

CAPS = Path(os.environ.get("ED25_CAPTURES", ROOT / "build" / "dossier" / "F12_map7"))
MAINCPU = ROOT / "build" / "arcade" / "maincpu.bin"


class RuleTests(unittest.TestCase):
    def test_dir16_axes(self):
        d = ed25sim.dir16
        self.assertEqual((d(0, 0, 10, 0), d(0, 0, 0, 10), d(0, 0, -10, 0), d(0, 0, 0, -10)), (0, 4, 8, 12))
        self.assertEqual(d(0, 0, 10, 10), 2)            # 45 degrees down right
        self.assertEqual(d(0, 0, -10, -10), 10)         # up left

    def test_missile_turns_one_step_every_5_ticks(self):
        m = ed25sim.Missile(100, 300, 1, 0, 400, 480)
        dirs, ys = [], []
        for t in range(13):
            m.tick(400, 512, t & 1)
            dirs.append(m.dir)
            ys.append(m.pos[1])
        # launched up (12), its first turn on its third run, then every 5 ticks, towards him (down right)
        self.assertEqual(dirs[:2], [12, 12])
        self.assertEqual(dirs[2], 13)
        self.assertEqual(dirs[3:7], [13] * 4)
        self.assertEqual(dirs[7], 14)
        self.assertEqual(ys[:3], [294, 288, 282])       # 24 x $70D2's up unit: 6 px a tick

    def test_walk_round_trip_and_stomp_stops(self):
        b = ed25sim.Boss()
        xs, acts, sounds = [], [], []
        for t in range(700):
            for k, v in b.tick(300, 480):               # RoboCop far left: missiles at the stomps
                if k == "snd":
                    sounds.append((t, v))
            xs.append(b.x)
            acts.append(b.act)
        self.assertEqual(acts[47], 1)                   # 48 ticks of action 0
        self.assertEqual(min(xs), 624)                  # 208 px left
        self.assertEqual(acts[xs.index(624) + 1], 2)    # then right
        self.assertEqual(max(xs[xs.index(624):]), 832)
        strides = [t for t in range(1, 700) if xs[t] != xs[t - 1]]
        gaps = {strides[i + 1] - strides[i] for i in range(len(strides) - 1)}
        self.assertTrue({5, 29} <= gaps, gaps)          # a stride every 5 ticks, 24 more at a stomp
        self.assertIn(0x20, {v for t, v in sounds})


def asm_rows(label: str, kind: str = "db") -> list[int]:
    """The numbers of msx/ed25.asm's db (or dw) rows under a label, to the next label."""
    out, on = [], False
    for ln in (ROOT / "msx" / "ed25.asm").read_text().splitlines():
        t = ln.split(";")[0].rstrip()
        if t.startswith(label + ":"):
            on = True
            continue
        if on and t and not t.startswith(" "):
            break
        if on and t.strip().startswith(kind + " "):
            out += [int(v) for v in t.strip()[3:].split(",")]
    return out


class Z80TableTests(unittest.TestCase):
    """msx/ed25.asm's tables: the model's (the program's), at 80 % where its picture is (tools/msxed209.py sc)."""

    def test_tables(self):
        sc = lambda v: int(round(v * 0.8))
        self.assertEqual(asm_rows("e5_aims"), [v for row in ed25sim.AIM for v in row + (0,)])
        self.assertEqual(asm_rows("e5_gun_at"), [sc(v) for p in ed25sim.GUN_AT for v in p])
        self.assertEqual(asm_rows("e5_muzzle"), [sc(v) for p in ed25sim.MUZZLE for v in p])
        self.assertEqual(asm_rows("e5_tubes"), [sc(v) for p in ed25sim.TUBES for v in p])
        self.assertEqual(asm_rows("e5_dtab"), ed25sim.DEATH)
        self.assertEqual(asm_rows("m26_vtab", "dw"), [v * ed25sim.SPEED26 // 256 for p in ed25sim.DIRS for v in p])
        boom = [(0, 16), (24, 8), (-24, 8), (44, 12), (-44, 12), (8, -4), (-8, -4), (16, -24), (-16, -24), (0, 16),
                (24, 8), (-24, 8), (44, 12), (-44, 12), (0, -32), (16, -40), (-16, -40), (8, -4), (-8, -4), (0, -48),
                (20, -56), (-20, -56), (16, -24), (-16, -24), (0, -64), (12, -68), (-12, -68), (28, -72), (-28, -72),
                (0, -32), (16, -40), (-16, -40)]     # $5206 (death_boom_offsets by type: $25's and $22's)
        self.assertEqual(asm_rows("e5_boom"), [sc(v) for p in boom for v in p])


@unittest.skipUnless(MAINCPU.exists(), "no build/arcade/maincpu.bin")
class TableTests(unittest.TestCase):
    def test_tables_match_the_program(self):
        self.assertEqual(ed25sim.check_tables(MAINCPU.read_bytes()), [])


@unittest.skipUnless((CAPS / "run4" / "log.txt").exists(), "no MAME captures of map 7's set piece")
class CaptureTests(unittest.TestCase):
    def check(self, run):
        res = ed25sim.run(CAPS / run)
        bad = {k: t for k, (ok, t) in res.items() if not ok}
        self.assertEqual(bad, {})
        return res

    def test_run4(self):
        res = self.check("run4")
        self.assertIn("3571 of 3571", res["walk"][1])

    def test_run6_with_the_death_script(self):
        res = self.check("run6")
        self.assertIn("death", res)


if __name__ == "__main__":
    unittest.main()
