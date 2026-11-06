"""tools/arcadeimg.py and tools/ghidra_seeds.py on synthetic data (no file of the original game)."""
from __future__ import annotations

import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import arcadeimg  # noqa: E402
import ghidra_seeds  # noqa: E402


class InterleaveTest(unittest.TestCase):
    def test_even_bytes_first(self) -> None:
        self.assertEqual(arcadeimg.interleave(b"\x12\x56", b"\x34\x78"), b"\x12\x34\x56\x78")

    def test_build_places_the_second_pair_at_0x20000(self) -> None:
        files = {n: bytes([i]) * 0x10000 for i, n in enumerate(("ep05-4.11c", "ep01-4.11b", "ep04-3", "ep00-3"))}
        files.update({"ep03-3": b"a" * 0x8000, "en_24_mb7124e.a2": b"s" * 512})
        out = arcadeimg.build(files)
        main = out["maincpu.bin"]
        self.assertEqual(len(main), 0x40000)
        self.assertEqual(main[0x1FFFE:0x20002], b"\x00\x01\x02\x03")
        self.assertEqual(len(out["audiocpu.bin"]), 0x8000)
        self.assertEqual(len(out["sub.bin"]), 512)


class SeedsTest(unittest.TestCase):
    def image(self, vectors: dict[int, int]) -> bytes:
        img = bytearray(0x1000)
        for index, target in vectors.items():
            struct.pack_into(">I", img, 4 * index, target)
        return bytes(img)

    def test_shared_handlers_are_named_once(self) -> None:
        img = self.image({0: 0xFFC000, 1: 0x400, 2: 0x500, 3: 0x500, 30: 0x600, 31: 0x40000})
        h = ghidra_seeds.vector_handlers(img)
        self.assertEqual(h, {0x400: "vec_reset", 0x500: "vec_bus_error_address_error", 0x600: "vec_irq6"})

    def test_sym_names_win_over_vector_names(self) -> None:
        img = self.image({1: 0x400})
        lines = ghidra_seeds.seeds(img, {0x400: "cold_start", 0x800: "level_table"}, [0x900])
        self.assertEqual(lines[1:], ["0x400\tfunction\tcold_start", "0x800\tlabel\tlevel_table",
                                     "0x900\tfunction"])


if __name__ == "__main__":
    unittest.main()
