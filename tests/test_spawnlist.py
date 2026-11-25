"""The spawn record (tools/spawnlist.py, F5a's a6: docs/F5_DESIGN.md 5.1): its 17 bytes, the format check of
tools/mkrom.py, and the Makefile making every map's list."""
import os
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import mkrom  # noqa: E402
import spawnlist  # noqa: E402


def arcade_record(t=0x01, v=2, trig=(687, 479), d=(-30, 0), f1e=2, f20=0x30, pal=8, hp=4, f1a=(0, 96),
                  act=0xFF, f28=4) -> bytes:
    """A 24-byte record as the arcade's lists hold it (big-endian words; bytes 18-23 zero)."""
    return bytes((t, v)) + struct.pack(">hhhh", *trig, *d) + bytes((f1e, f20, pal, hp, *f1a, act, f28)) + bytes(6)


END = bytes(24)                                 # (a list's end: type 0, trigger 0, 0)


class DifficultyTests(unittest.TestCase):
    """energy_by_difficulty ($5E18) and proj_speed_by_dip ($768A), as REA reads them (MAP2_TRUTH 2.8's table)."""

    def test_energy_by_class(self):
        e = spawnlist.energy_by_difficulty
        for cls, energy, row in ((0, 1, (1, 1, 2, 2)), (0, 2, (2, 2, 3, 4)), (0, 4, (4, 4, 6, 8)), (0, 6, (6, 6, 9, 12)),
                                 (0, 8, (8, 8, 12, 16)), (1, 8, (4, 8, 12, 16)), (1, 1, (1, 1, 2, 2)),
                                 (2, 12, (6, 12, 12, 18)), (2, 22, (11, 22, 22, 33)), (3, 8, (8, 8, 8, 16))):
            self.assertEqual(tuple(e(cls, energy, d) for d in spawnlist.DIFFS), row, (cls, energy))

    def test_projectile_speed(self):
        self.assertEqual([spawnlist.proj_speed(22, d) for d in spawnlist.DIFFS], [22, 22, 27, 33])
        self.assertEqual([spawnlist.proj_speed(22, d, ptype=7) for d in spawnlist.DIFFS], [22] * 4)

    def test_the_records_and_the_equates(self):
        prog = bytearray(0xC000)
        prog[spawnlist.CLASS_AT + 0x09] = 1
        prog[spawnlist.CLASS_AT + 0x2C] = 2
        prog[spawnlist.ED209_D2:spawnlist.ED209_D2 + 4] = bytes((0x34, 0x3C, 0x01, 0x16))
        recs = spawnlist.records(arcade_record(t=0x01, hp=1) + arcade_record(t=0x09, hp=8) + END, 0)
        hard = spawnlist.with_difficulty(recs, bytes(prog), "hard")
        self.assertEqual([r["rest"][3] for r in hard], [2, 12])
        self.assertEqual([r["rest"][3] for r in recs], [1, 8])             # (the arcade's own, untouched)
        self.assertEqual(spawnlist.difficulty(bytes(prog), "hard"), {"DIFF": 2, "ED_HP": 22, "EB_SPD": 27})
        self.assertEqual(spawnlist.difficulty(bytes(prog), "easy"), {"DIFF": 0, "ED_HP": 11, "EB_SPD": 22})
        prog[spawnlist.ED209_D2] = 0
        with self.assertRaises(ValueError):
            spawnlist.difficulty(bytes(prog), "hard")

    def test_mkrom_refuses_another_difficultys_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            inc = Path(tmp) / "spawn2.inc"
            recs = spawnlist.records(arcade_record() + END, 0)
            spawnlist.write_inc(recs, inc, 0, {"DIFF": 2, "ED_HP": 22, "EB_SPD": 27})
            self.assertEqual(mkrom.spawn_records(inc.with_suffix(".bin"), "hard"), 1)
            with self.assertRaises(ValueError):
                mkrom.spawn_records(inc.with_suffix(".bin"), "normal")
            spawnlist.write_inc(recs, inc, 0)                               # (no Difficulty at all)
            with self.assertRaises(ValueError):
                mkrom.spawn_records(inc.with_suffix(".bin"), "hard")
            self.assertEqual(mkrom.spawn_records(inc.with_suffix(".bin")), 1)


class SpawnRecordTests(unittest.TestCase):
    def test_the_seventeen_bytes(self):
        r = spawnlist.records(arcade_record() + END, 0)[0]
        b = spawnlist.pack(r)
        self.assertEqual(spawnlist.SPAWN_LEN, 17)
        self.assertEqual(len(b), 17)
        self.assertEqual(b[:2], bytes((0x01, 2)))
        self.assertEqual(struct.unpack_from("<hhhh", b, 2), (687, 479, 657, 479))
        self.assertEqual(b[10:], bytes((8, 4, 2, 0xFF, 96, 4, 0x30)))   # +$13 +$17 +$1E +$18 +$1B +$28 +$20

    def test_a_delay_over_255_is_refused(self):
        r = spawnlist.records(arcade_record(f1a=(1, 0)) + END, 0)[0]
        with self.assertRaises(ValueError):
            spawnlist.pack(r)

    def test_mkrom_takes_only_the_lists_of_this_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            prog = arcade_record() + arcade_record(t=0x2B, act=0, f1a=(0, 0)) + END
            inc = Path(tmp) / "spawn2.inc"
            spawnlist.write_inc(spawnlist.records(prog, 0), inc, 0)
            self.assertEqual(mkrom.spawn_records(inc.with_suffix(".bin")), 2)
            old = Path(tmp) / "spawn3.bin"           # an older list: 68 records of 14 bytes, 952 = 56 x 17
            old.write_bytes(bytes(68 * 14))
            old.with_suffix(".inc").write_text("SPAWN_N:   equ 68\nSPAWN_LEN: equ 14\n")
            with self.assertRaises(ValueError):
                mkrom.spawn_records(old)
            old.with_suffix(".inc").unlink()
            with self.assertRaises(ValueError):
                mkrom.spawn_records(old)

    def test_the_makefile_makes_every_maps_list(self):
        r = subprocess.run(["make", "-n", "rom", "MAPS=5 2 3", "BUILD=/nonexistent/build"], cwd=ROOT,
                           capture_output=True, text=True)
        lines = [l for l in r.stdout.splitlines() if "tools/spawnlist.py" in l]
        self.assertEqual(len(lines), 4)
        self.assertIn("DB28 --inc /nonexistent/build/rom/spawn1.inc", lines[0])
        for line, n in zip(lines[1:], (5, 2, 3)):
            self.assertIn(f"--stage {n} --inc /nonexistent/build/rom/spawn{n}.inc", line)
        for line in lines:                              # (the Difficulty: Normal by default)
            self.assertIn("--diff normal", line)
        mk = [l for l in r.stdout.replace("\\\n", " ").splitlines() if "tools/mkrom.py" in l]
        self.assertTrue(mk and "--diff normal" in mk[0])

    def test_the_arcades_lists(self):
        prog = Path(os.environ.get("BUILD") or ROOT / "build") / "arcade" / "maincpu.bin"
        if not prog.exists():                           # (the build tree's, BUILD else build/, like the conversions)
            self.skipTest("no arcade/maincpu.bin in the build tree (the arcade's program is never committed)")
        data = prog.read_bytes()
        for stage in range(1, 8):
            at = struct.unpack_from(">I", data, spawnlist.SPAWN_TABLE + 4 * (stage - 1))[0]
            for r in spawnlist.records(data, at):
                self.assertEqual(len(spawnlist.pack(r)), spawnlist.SPAWN_LEN)


if __name__ == "__main__":
    unittest.main()
