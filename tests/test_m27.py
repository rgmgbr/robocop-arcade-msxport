"""tools/m27.py, maps 2-7's choices (no file of the original game): every palette carries the core, the
hand maps point at entries a shared picture may show, red is where the OR pairs make it, and the
palettes the user has not approved are marked."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import m27  # noqa: E402
from msxgrade import DEFAULT, grade_pal  # noqa: E402

STAGE1 = "310 000 321 555 012 111 222 333 221 500 421 344 210 430 443 141"   # stage 1's palette, R3 (cf3a)
APPROVED_2 = "100 000 321 555 012 111 222 333 444 654 110 532 421 211 221 141"   # the user's, before the red


class PaletteTests(unittest.TestCase):
    def test_every_palette_carries_the_core(self):
        self.assertEqual(sorted(m27.PALETTES), [2, 3, 4, 5, 6, 7])
        for n, text in list(m27.PALETTES.items()) + list(m27.OPTIONS.items()):
            cols = text.split()
            self.assertEqual(len(cols), 16, n)
            for e, want in m27.CORE.items():
                self.assertEqual(cols[e], want, f"map {n} entry {e}")
            m27.check_core(m27.to_bytes(m27.parse(text)), f"map {n}")

    def test_the_core_and_the_free_entries_make_the_16(self):
        self.assertEqual(sorted(set(m27.CORE) | set(m27.FREE)), list(range(16)))
        self.assertFalse(set(m27.CORE) & set(m27.FREE))
        self.assertEqual(sorted(m27.ALLOWED), sorted(set(m27.CORE) - {15}))

    def test_robocops_entries_are_stage_1s(self):
        st1 = STAGE1.split()
        for e in range(1, 8):
            self.assertEqual(m27.CORE[e], st1[e])

    def test_map_2_is_the_approved_palette_with_the_red(self):
        a, b = APPROVED_2.split(), m27.PALETTES[2].split()
        self.assertEqual([i for i in range(16) if a[i] != b[i]], [11])
        self.assertEqual((a[11], b[11]), ("532", "500"))

    def test_the_status_of_each_map(self):
        self.assertEqual(m27.STATUS[2], m27.APPROVED)
        for n in (3, 4, 5):
            self.assertEqual(m27.STATUS[n], m27.CANDIDATE)
        for n in (6, 7):                    # flagged: the user may still choose the other candidate
            self.assertEqual(m27.STATUS[n], m27.MAIN_THREAD)
            self.assertIn(n, m27.OPTIONS)
            self.assertNotEqual(m27.OPTIONS[n], m27.PALETTES[n])
        self.assertEqual(sorted(m27.STATUS), sorted(m27.PALETTES))

    def test_no_two_entries_look_alike_under_the_default_grade(self):
        # (the checks compare pictures in RGB: two entries of one colour would hide a wrong index)
        for n in m27.PALETTES:
            shown = grade_pal(m27.pal_bytes(n), DEFAULT)
            cols = [shown[2 * i:2 * i + 2] for i in range(16)]
            self.assertEqual(len(set(cols)), 16, f"map {n}")

    def test_pal_bytes_and_check_core(self):
        raw = m27.pal_bytes(2)
        self.assertEqual(raw[:4], bytes([0x10, 0x00, 0x00, 0x00]))      # 100, 000: R << 4 | B, then G
        self.assertEqual(raw[2 * 9:2 * 9 + 2], bytes([0x64, 0x05]))     # 654
        self.assertEqual(m27.from_bytes(raw), m27.pal_rgb(2))
        for e in m27.CORE:
            bad = bytearray(raw)
            bad[2 * e + 1] ^= 1
            with self.assertRaises(SystemExit):
                m27.check_core(bytes(bad))
        for e in m27.FREE:                  # a map's own entries are free
            ok = bytearray(raw)
            ok[2 * e + 1] ^= 1
            m27.check_core(bytes(ok))
        with self.assertRaises(SystemExit):     # stage 1's palette is not a maps 2-7 one
            m27.check_core(m27.to_bytes(m27.parse(STAGE1)), "stage1.pal")
        with self.assertRaises(SystemExit):
            m27.pal_rgb(1)

    def test_the_cli_writes_a_maps_palette(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "sub" / "pal5.pal"
            r = subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "m27.py"), "pal", "5", str(out)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(out.read_bytes(), m27.pal_bytes(5))
            self.assertIn("candidate", r.stdout)
            r = subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "m27.py"), "pal", "1", str(out)],
                               capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)


class GuardTests(unittest.TestCase):
    def test_maps_2_7_files_never_go_into_stage_1s_folder(self):
        with tempfile.TemporaryDirectory() as d:
            m27.guard_out(d)                            # an empty folder, a folder not made yet
            m27.guard_out(Path(d) / "m27")
            (Path(d) / "stage1.pal").write_bytes(bytes(32))
            with self.assertRaises(SystemExit):         # build/conv: stage 1's field.bin, boom.bin, ...
                m27.guard_out(d)
            m27.guard_out(Path(d) / "m27")              # (its subfolder is the place)


class HandMapTests(unittest.TestCase):
    def test_the_targets_are_entries_a_shared_picture_may_show(self):
        for e in m27.MATCH_AS.values():
            self.assertIn(e, m27.ALLOWED)
        for pal, table in m27.MATCH_AS_PAL.items():
            for pen, e in table.items():
                self.assertIn(pen, range(1, 16), pal)
                self.assertIn(e, m27.ALLOWED, f"palette {pal} pen {pen}")
        for e in m27.SHOTS_AS.values():
            self.assertIn(e, m27.ALLOWED)
        for table in m27.LIGHT.values():
            for rgb, e in table.items():
                self.assertEqual(len(rgb), 3)
                self.assertIn(e, m27.ALLOWED)

    def test_the_fire_reads_red(self):
        fire = m27.MATCH_AS_PAL[4]
        self.assertEqual([fire[p] for p in (4, 5, 6, 7)], [m27.RED] * 4)
        self.assertEqual(m27.CORE[m27.RED], "500")

    def test_red_is_where_the_or_pairs_make_it(self):
        self.assertEqual(sorted(m27.RED_PAIRS), [(1, 10), (2, 9)])
        for p, q in m27.RED_PAIRS:
            self.assertEqual(p | q, m27.RED)
        # (2|9: both shown colours are shared; 1|10: 10 is a map's own, only ever a pair's B colour)
        self.assertIn(10, m27.FREE)
        self.assertNotIn(10, m27.ALLOWED)

    def test_the_grenade_has_no_entry_0(self):
        self.assertNotIn(0, m27.GREN_PEN_TO.values())
        for e in m27.GREN_PEN_TO.values():
            self.assertIn(e, m27.ALLOWED)

    def test_the_light_maps_are_the_car_maps(self):
        self.assertEqual(sorted(m27.LIGHT), [2, 3, 4, 5])      # (maps 6 and 7 have no car)

    def test_the_bikes_table(self):
        t = m27.BIKE_REMAP
        self.assertEqual(len(t), 16)
        self.assertEqual(t[0], 0)                               # the transparent pixel stays
        for e in (1, 3, 4, 5, 6, 7):                            # RoboCop's entries: the same in every map
            self.assertEqual(t[e], e)
        for e in range(1, 16):
            self.assertIn(t[e], set(m27.ALLOWED) | {15}, e)     # never a map's own entry
        self.assertEqual(t[9], m27.RED)                         # stage 1's red
        self.assertTrue(set(m27.BIKE_USED) <= set(range(16)))


if __name__ == "__main__":
    unittest.main()
