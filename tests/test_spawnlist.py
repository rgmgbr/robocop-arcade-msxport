"""The spawn record (tools/spawnlist.py, F5a's a6: docs/F5_DESIGN.md 5.1): its 17 bytes, the format check of
tools/mkrom.py, and the Makefile making every map's list."""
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

    def test_the_arcades_lists(self):
        prog = ROOT / "build" / "arcade" / "maincpu.bin"
        if not prog.exists():
            self.skipTest("no build/arcade/maincpu.bin (the arcade's program is never committed)")
        data = prog.read_bytes()
        for stage in range(1, 8):
            at = struct.unpack_from(">I", data, spawnlist.SPAWN_TABLE + 4 * (stage - 1))[0]
            for r in spawnlist.records(data, at):
                self.assertEqual(len(spawnlist.pack(r)), spawnlist.SPAWN_LEN)


if __name__ == "__main__":
    unittest.main()
