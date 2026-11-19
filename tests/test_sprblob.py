"""tools/sprblob.py on synthetic data (no file of the original game): the records' and the pool's
layout, RoboCop's maps 2-7 delta (stage 1's blob plus the delta give the whole set back) and EN2 (its
entries, the engine's search, the limits the engine needs). The same checks run on the converters'
real outputs when a build tree holds them (BUILD, else build/: conv/m27)."""
import os
import random
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import sprblob as sb  # noqa: E402

CONV = Path(os.environ.get("BUILD") or ROOT / "build") / "conv"
M27 = CONV / "m27"


def entry(rng: random.Random) -> bytes:
    return bytes(rng.randrange(256) for _ in range(32)) + bytes(rng.randrange(1, 16) for _ in range(16))


def record(rng: random.Random, pool: list, bands: int = 3, pairs: int = 1, dx0: int = -8):
    """A record of `bands` bands, two boxes each, the first `pairs` boxes OR pairs."""
    main, tail = [], []
    for k in range(bands):
        for j in range(2):
            dy, dx = -16 * (bands - k), dx0 + 16 * j
            if len(tail) < pairs:
                tail.append((rng.choice(pool), dy, len(tail)))
                main.append((dy, dx, rng.choice(pool), 0x80 | (len(tail) - 1)))
                main.append((dy, dx, rng.choice(pool), 0x40))
            else:
                main.append((dy, dx, rng.choice(pool), 0))
    return main, tail


class RecordTests(unittest.TestCase):
    def setUp(self):
        self.rng = random.Random(1988)
        self.pool = [entry(self.rng) for _ in range(400)]

    def test_pack_and_read_back(self):
        recs = [record(self.rng, self.pool, 1 + i % 4, i % 3) for i in range(300)]
        head = bytes(range(256)) * 4 + bytes(3 * len(recs))
        blob = sb.pack(head, 1024, recs)
        self.assertEqual(len(blob) % sb.BANK, 0)
        self.assertEqual(blob[:1024], head[:1024])
        self.assertEqual(sb.records(blob, 1024, len(recs)), recs)
        self.assertEqual(sb.pack(blob[:len(head)], 1024, sb.records(blob, 1024, len(recs))), blob)
        last = 0
        for (bank, off), rec in zip(sb.index(blob, 1024, len(recs)), recs):
            self.assertLessEqual(off + sb.record_size(rec), sb.BANK)       # none crosses a bank
            self.assertGreater(bank * sb.BANK + off, last)
            last = bank * sb.BANK + off

    def test_the_pool_is_in_first_use_order_each_entry_once(self):
        a, b, c, a1 = (entry(self.rng) for _ in range(4))
        recs = [([(-16, 0, a, 0x80), (-16, 0, b, 0x40), (-16, 16, c, 0)], [(a1, -16, 0)]),
                ([(-16, 0, c, 0), (-16, 16, a, 0)], [])]
        self.assertEqual(sb.first_use(recs), [a1, a, b, c])
        blob = sb.pack(bytes(6), 0, recs)
        pool_at = sb.BANK
        self.assertEqual(blob[pool_at:pool_at + 4 * sb.ENTRY], a1 + a + b + c)
        self.assertEqual(blob[pool_at + 4 * sb.ENTRY:], bytes(sb.BANK - 4 * sb.ENTRY))
        with self.assertRaises(ValueError):                                 # a tail entry no A points at
            sb.first_use([([(-16, 0, a, 0)], [(a1, -16, 0)])])

    def test_the_tight_pool(self):
        # EN2's: from the 16-byte boundary after the last record, an entry after another, none crossing
        # a bank, every entry's place a multiple of 16 (each 16-byte part within a 256-byte page)
        recs = [record(self.rng, self.pool, 1 + i % 4, i % 3) for i in range(120)]
        head = bytes(100) + bytes(3 * len(recs))
        blob = sb.pack(head, 100, recs, tight=True)
        loose = sb.pack(head, 100, recs)
        self.assertEqual(sb.records(blob, 100, len(recs)), recs)
        self.assertLessEqual(len(blob), len(loose))
        end = max(b * sb.BANK + o + sb.record_size(r) for (b, o), r in zip(sb.index(blob, 100, len(recs)), recs))
        places = set()
        for bank, off in sb.index(blob, 100, len(recs)):
            main, tail = sb.raw_record(blob, bank * sb.BANK + off)
            places |= {(b, o) for _dy, _dx, b, o, _l in main} | {(b, o) for b, o, _band, _rank in tail}
        self.assertEqual(len(places), len(sb.first_use(recs)))
        self.assertEqual(min(b * sb.BANK + o for b, o in places), -(-end // 16) * 16)
        for b, o in places:
            self.assertEqual(o % 16, 0)
            self.assertLessEqual(o + sb.ENTRY, sb.BANK)
        self.assertEqual(sb.pack(head, 100, [], tight=True), bytes(sb.BANK))    # (no record, no pool: the head's bank)

    def test_equates(self):
        text = "; a comment\nSPR_BANKS:  equ 12\nSPR_LOOK:   equ 756   ; x\nX: equ 0A0h\nlabel:\n        db 1\n"
        self.assertEqual(sb.equates(text), {"SPR_BANKS": 12, "SPR_LOOK": 756, "X": 0xA0})


class DeltaTests(unittest.TestCase):
    N, LOOK = 60, 3 * 60

    def sets(self):
        """A stage-1 blob and a maps 2-7 one: every third composition's record changed (new sprites
        beside stage 1's), the shots' colour rows changed, the lookups and the patterns alike."""
        rng = random.Random(2)
        pool = [entry(rng) for _ in range(300)]
        fresh = [entry(rng) for _ in range(40)]
        recs = [record(rng, pool, 2 + i % 3, i % 2) for i in range(self.N)]
        new = list(recs)
        for i in range(1, self.N, 3):
            main, tail = record(rng, pool + fresh, 2 + i % 3, 1)
            main[-1] = main[-1][:2] + (fresh[i % len(fresh)],) + main[-1][3:]      # (one new sprite at least)
            new[i] = (main, tail)
        look = bytes(rng.randrange(256) for _ in range(100))
        shots = [entry(rng) for _ in range(sb.SPR_NSHOTS)]
        shots2 = [s[:32] + bytes(11 for _ in range(16)) for s in shots]           # the same patterns, red
        head_len = self.LOOK + len(look) + sb.ENTRY * sb.SPR_NSHOTS
        base = sb.pack(bytes(self.LOOK) + look + b"".join(shots), 0, recs)
        full = sb.pack(bytes(self.LOOK) + look + b"".join(shots2), 0, new)
        return base, full, head_len, recs, new

    def test_the_round_trip(self):
        base, full, head_len, recs, new = self.sets()
        rel = len(base) // sb.BANK
        delta = sb.delta_make(base, full, self.N, head_len, rel)
        self.assertEqual(sb.delta_apply(base, delta, self.N, head_len, rel), full)
        self.assertLess(len(delta), len(full))
        got, own = sb.delta_records(base, delta, self.N, rel)
        self.assertEqual(got, new)                      # read as the engine reads them
        self.assertEqual(own, [i for i in range(self.N) if new[i] != recs[i]])
        self.assertEqual(own, list(range(1, self.N, 3)))

    def test_the_delta_keeps_stage_1s_head_layout_and_records(self):
        base, full, head_len, recs, new = self.sets()
        rel = len(base) // sb.BANK + 3
        delta = sb.delta_make(base, full, self.N, head_len, rel)
        self.assertEqual(delta[self.LOOK:head_len], full[self.LOOK:head_len])     # lookups, maps 2-7's shots
        for i, (bank, off) in enumerate(sb.index(delta, 0, self.N)):
            if new[i] == recs[i]:
                self.assertEqual((bank, off), sb.index(base, 0, self.N)[i])      # stage 1's own record
            else:
                self.assertGreaterEqual(bank, rel)
                at = (bank - rel) * sb.BANK + off
                main, tail = sb.raw_record(delta, at)
                self.assertLessEqual(off + sb.record_size((main, tail)), sb.BANK)
                for _dy, _dx, b, o, _l in main:
                    if b >= rel:                        # the delta's own pool: 16-byte places, in a bank
                        self.assertEqual(o % 16, 0)
                        self.assertLessEqual(o + sb.ENTRY, sb.BANK)

    def test_rebase(self):
        base, full, head_len, _recs, _new = self.sets()
        rel = len(base) // sb.BANK
        delta = sb.delta_make(base, full, self.N, head_len, rel)
        moved = sb.delta_rebase(delta, self.N, rel, 151)
        self.assertEqual(moved, sb.delta_make(base, full, self.N, head_len, 151))
        self.assertEqual(sb.delta_apply(base, moved, self.N, head_len, 151), full)
        self.assertEqual(sb.delta_rebase(moved, self.N, 151, rel), delta)
        with self.assertRaises(ValueError):
            sb.delta_rebase(delta, self.N, rel, 256)

    def test_what_a_delta_cannot_hold_is_refused(self):
        base, full, head_len, _recs, _new = self.sets()
        rel = len(base) // sb.BANK
        with self.assertRaises(ValueError):             # inside stage 1's banks
            sb.delta_make(base, full, self.N, head_len, rel - 1)
        bad = bytearray(full)
        bad[self.LOOK + 5] ^= 1                         # a lookup byte: the tables must be stage 1's
        with self.assertRaises(ValueError):
            sb.delta_make(base, bytes(bad), self.N, head_len, rel)
        bad = bytearray(full)
        bad[head_len - sb.ENTRY * sb.SPR_NSHOTS + 3] ^= 1   # a shot's pattern: loaded from stage 1's
        with self.assertRaises(ValueError):
            sb.delta_make(base, bytes(bad), self.N, head_len, rel)

    def test_an_unchanged_set_gives_a_head_alone(self):
        base, _full, head_len, _recs, _new = self.sets()
        rel = len(base) // sb.BANK
        delta = sb.delta_make(base, base, self.N, head_len, rel)
        self.assertEqual(len(delta), sb.BANK)
        self.assertEqual(delta[:head_len], base[:head_len])
        self.assertEqual(sb.delta_apply(base, delta, self.N, head_len, rel), base)

    @unittest.skipUnless((M27 / "robocop_delta.bin").exists() and (CONV / "robocop_spr.bin").exists(),
                         "no maps 2-7 conversions in the build tree")
    def test_the_real_delta(self):
        eq = sb.equates((CONV / "robocop_spr.inc").read_text())
        dq = sb.equates((M27 / "robocop_delta.inc").read_text())
        n, head_len = eq["SPR_COMPS"], eq["SPR_SHOTS"] + sb.ENTRY * sb.SPR_NSHOTS
        base, delta = (CONV / "robocop_spr.bin").read_bytes(), (M27 / "robocop_delta.bin").read_bytes()
        self.assertEqual(len(delta), dq["SPD_BANKS"] * sb.BANK)
        self.assertGreaterEqual(dq["SPD_REL"], eq["SPR_BANKS"])
        full = sb.delta_apply(base, delta, n, head_len, dq["SPD_REL"])
        self.assertEqual(full, (M27 / "robocop_spr.bin").read_bytes())
        _recs, own = sb.delta_records(base, delta, n, dq["SPD_REL"])
        self.assertEqual(len(own), dq["SPD_RECS"])
        if "SPD_S3" in dq:      # (F7h1) state 3's heads: their ids 0 to n - 1 bank 0's; rebased there and back
            s3 = dq["SPD_S3"]
            for h in range(s3, dq.get("SPD_W3", len(delta) // sb.BANK)):
                self.assertEqual(delta[h * sb.BANK:h * sb.BANK + 3 * n], delta[:3 * n])
            if "SPD_W3" in dq:  # (F7r) the rifle's head: bank 0's ids but the gun's, which name the rifle's records
                w = dq["SPD_W3"] * sb.BANK
                diff = [i for i in range(n) if delta[w + 3 * i:w + 3 * i + 3] != delta[3 * i:3 * i + 3]]
                self.assertTrue(0 < len(diff) <= 100, len(diff))
            w3 = dq.get("SPD_W3")
            moved = sb.delta_rebase(delta, n, dq["SPD_REL"], dq["SPD_REL"] + 7, s3, w3)
            self.assertNotEqual(moved, delta)
            self.assertEqual(sb.delta_rebase(moved, n, dq["SPD_REL"] + 7, dq["SPD_REL"], s3, w3), delta)


class En2Tests(unittest.TestCase):
    ONE = sb.F_ONE

    def blob(self, entries=None, recs=None, dx0=-8):
        rng = random.Random(3)
        pool = [entry(rng) for _ in range(60)]
        if entries is None:
            entries = [(0x01, 8, 0, self.ONE, 4, 0), (0x01, 12, 0, self.ONE, 4, 4), (0x01, sb.ANY_PAL, 0, self.ONE, 4, 8),
                       (0x02, 8, 2, self.ONE, 2, 12), (0x02, sb.ANY_PAL, 2, self.ONE, 2, 14),
                       (0x02, 8, 0, self.ONE, 5, 16), (0x02, sb.ANY_PAL, 0, self.ONE, 5, 21),
                       (0x1D, sb.ANY_PAL, 0, self.ONE | sb.F_LEFT, 3, 26), (0x2B, 10, 0, 0, 2, 29)]
        n = max(e[5] + sb.en2_pics(e) for e in entries)
        if recs is None:
            recs = [record(rng, pool, 2 + i % 3, i % 2, dx0) for i in range(n)]
        return sb.en2_pack(entries, recs), entries, recs

    def test_the_layout(self):
        blob, entries, recs = self.blob()
        self.assertEqual(blob[0x01], 0)                 # ty_ix: each type's first entry
        self.assertEqual(blob[0x02], 3)
        self.assertEqual(blob[0x1D], 7)
        self.assertEqual(blob[0x2B], 8)
        self.assertEqual(sum(1 for b in blob[:64] if b != 0xFF), 4)
        index_at, count = struct.unpack_from("<HH", blob, 0x40)
        self.assertEqual((index_at, count), (0x44 + 7 * 9 + 1, 9))
        self.assertEqual(blob[index_at - 1], 0xFF)      # the end mark
        self.assertEqual(sb.en2_entries(blob), (entries, index_at))
        self.assertEqual(sb.records(blob, index_at, len(recs)), recs)
        self.assertEqual(sb.en2_check(blob), [])

    def test_the_engines_search(self):
        blob, _e, _r = self.blob()
        find = lambda *a: sb.en2_find(blob, *a)         # (type, palette, gun, frame, facing)
        self.assertEqual(find(0x01, 8, 1, 1, 0), (0, 0, 0))
        self.assertEqual(find(0x01, 12, 0, 3, 1), (6, 1, 1))        # the other facing: mirrored
        self.assertEqual(find(0x01, 10, 2, 4, 0), (11, 0, 2))       # (the thugs' pictures hold no gun)
        self.assertEqual(find(0x01, 9, 0, 1, 0), (8, 0, 2))         # an unknown palette: the any entry
        self.assertEqual(find(0x02, 8, 2, 2, 0), (13, 0, 3))        # the bursts' gun, frames 1-2
        self.assertEqual(find(0x02, 8, 2, 3, 0), (18, 0, 5))        # past them: the plain pictures
        self.assertEqual(find(0x02, 8, 1, 2, 1), (17, 1, 5))
        self.assertEqual(find(0x02, 10, 2, 1, 0), (14, 0, 4))
        self.assertEqual(find(0x02, 12, 1, 5, 0), (25, 0, 6))
        self.assertEqual(find(0x1D, 8, 0, 2, 1), (27, 0, 7))        # stored facing left
        self.assertEqual(find(0x1D, 8, 0, 2, 0), (27, 1, 7))
        self.assertEqual(find(0x2B, 10, 0, 2, 1), (32, 0, 8))       # both facings stored: no mirror
        self.assertIsNone(find(0x2B, 8, 0, 1, 0))                   # its palette alone, no any entry
        self.assertIsNone(find(0x05, 0, 0, 1, 0))
        self.assertIsNone(find(0x3F, 0, 0, 1, 0))

    def test_entries_out_of_order_are_refused(self):
        one = self.ONE
        for bad in ([(1, 8, 0, one, 2, 0), (1, 8, 0, one, 2, 2)],                         # twice
                    [(1, sb.ANY_PAL, 0, one, 2, 0), (1, 8, 0, one, 2, 2)],                # after the any entry
                    [(2, 8, 0, one, 2, 0), (2, 8, 2, one, 2, 2)],                         # gun 2 after plain
                    [(1, 8, 0, one, 2, 0), (2, 8, 0, one, 2, 2), (1, 12, 0, one, 2, 4)],  # a type apart
                    [(1, 8, 1, one, 2, 0)],                                               # a gun not 0 or 2
                    [(0x40, 8, 0, one, 2, 0)],                                            # a type past ty_ix
                    [(1, 8, 0, sb.F_LEFT, 2, 0)],                                         # left without one facing
                    [(1, 8, 0, one, 2, 0x7FFF)]):                                         # ids into bit 15
            with self.subTest(bad=bad):
                self.assertTrue(sb.en2_order(bad))
                with self.assertRaises(ValueError):
                    sb.en2_head(bad, 4)
        with self.assertRaises(ValueError):                 # the ids leave a hole
            self.blob([(1, 8, 0, one, 2, 0), (1, 12, 0, one, 2, 3)])

    def test_the_engines_limits(self):
        rng = random.Random(4)
        pool = [entry(rng) for _ in range(30)]
        one = self.ONE

        def faults(typ, main, tail=()):
            blob = sb.en2_pack([(typ, sb.ANY_PAL, 0, one, 1, 0)], [(list(main), list(tail))])
            return sb.en2_check(blob)
        row = lambda dy, dx, link=0: (dy, dx, rng.choice(pool), link)
        self.assertEqual(faults(0x01, [row(-16, 16 * k - 24) for k in range(4)] * 1), [])
        self.assertTrue(faults(0x01, [row(-16, 16 * k - 40) for k in range(5)]))              # 5 boxes in a band
        twelve = [row(-16 * (1 + k // 3), 16 * (k % 3) - 24) for k in range(12)]
        self.assertEqual(faults(0x01, twelve), [])
        thirteen = twelve + [row(-80, 0)]
        self.assertTrue(faults(0x01, thirteen))                                               # the street slot's 12
        self.assertEqual(faults(0x02, thirteen), [])                                          # the slot up high: 14
        self.assertTrue(faults(0x06, [row(-16, 16 * k - 40) for k in range(4)] + [row(-32, 0)]))   # the wheels' 4
        self.assertTrue(faults(0x01, [row(-16, 115)]))               # cannot be mirrored: -115 - 14 = -129
        self.assertEqual(faults(0x01, [row(-16, 114), row(-16, -128)]), [])      # -128 and 114: signed bytes
        self.assertTrue(faults(0x01, [row(16 * k - 128, 0) for k in range(9)]))                # 9 bands
        self.assertTrue(faults(0x01, [row(-16, 0), row(-32, 0), row(-16, 16)]))               # a band in two parts
        pair = [row(-16, 0, 0x80), row(-16, 0, 0x40)]
        self.assertEqual(faults(0x01, pair, [(pool[0], -16, 0)]), [])
        self.assertTrue(faults(0x01, [row(-16, 0, 0x40)]))                                    # a B alone
        # (one facing off: a wide dx is fine with both facings stored)
        blob = sb.en2_pack([(0x01, sb.ANY_PAL, 0, 0, 1, 0)], [([row(-16, 120)], []), ([row(-16, -120)], [])])
        self.assertEqual(sb.en2_check(blob), [])

    @unittest.skipUnless((M27 / "enemies2.bin").exists(), "no maps 2-7 conversions in the build tree")
    def test_the_real_blob(self):
        blob = (M27 / "enemies2.bin").read_bytes()
        self.assertEqual(sb.en2_check(blob), [])
        entries, _at = sb.en2_entries(blob)
        self.assertEqual(len({e[:3] for e in entries}), len(entries))          # unique (type, pal, gun)
        for e in entries:
            self.assertTrue(e[3] & sb.F_ONE, e)                                 # one facing, every type
        eq = sb.equates((M27 / "enemies2.inc").read_text())
        self.assertEqual(eq["EN2_ENTRIES"], len(entries))
        self.assertEqual(eq["EN2_PICS"], max(e[5] + sb.en2_pics(e) for e in entries))
        self.assertEqual(eq["EN2_BANKS"] * sb.BANK, len(blob))
        self.assertLess(eq["EN2_PICS"], 0x8000)


if __name__ == "__main__":
    unittest.main()
