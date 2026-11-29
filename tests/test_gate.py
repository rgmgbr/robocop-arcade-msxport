"""The gate's analysers (tools/gate/*.py) on small synthetic logs: each one passes what is right and
fails what it exists to catch; and the harness's rule that no address of the ROM is written as a
number (tools/gate/*.tcl take them from the labels, GT_NEED lists every one they use)."""
import contextlib
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GATE = ROOT / "tools" / "gate"
sys.path.insert(0, str(GATE))
import cheat  # noqa: E402
import checks  # noqa: E402
import frames  # noqa: E402
import front  # noqa: E402
import gap3  # noqa: E402
import gatelib  # noqa: E402
import holds  # noqa: E402
import idelay  # noqa: E402
import immscan  # noqa: E402
import light  # noqa: E402
import palseq  # noqa: E402
import texts  # noqa: E402
import negctl  # noqa: E402
import r800cmp  # noqa: E402
import report  # noqa: E402
import speed  # noqa: E402
import split  # noqa: E402
import stops  # noqa: E402
import trram  # noqa: E402
import tunes  # noqa: E402

TPL, PERIOD = gatelib.TPL, gatelib.TPL * 262
V0 = 50_000_000
US = gatelib.TPU

# A small ROM's labels: the fixed code, a far bank with the interrupt routine and the light's data,
# the sound bank; RAM of 16 traced bytes at D000h and 8 at D100h.
MAIN = dict(init=0x4018, vdp_busy=0x4500, tk_go=0x4184, ISR_RAM=0xC800, PCM_ISR=0xC700, MAPRAM=0xC000, ERAM=0xC900,
            IM2_TAB=0xC600, FAR_AT=0xA000, FAR_BANK=2, FAR2_BANK=3, FAR3_BANK=4, SND_AT=0x8000, SND_BANK=5, RAM2_BANK=6,
            flow=0xD00F,
            VARS=0xD000, RAM3_AT=0xD010, st_map=0xD001, ENERGY=40, AN_NR=2, AN_NB=3, AN_PH=2,
            cam_x=0xD002, rx=0xD004, vbl_count=0xD006, b_state=0xD007, r_walk=0xD008, score=0xD009, pic=0xD00A,
            GNR=0xD100, ed_vc=0xD107, ED_PH=0xD100, obj=0xD102, OBJ_LEN=4)
BANKS = dict(far={}, far2=dict(isr_rom=0xA100, is_gapx=0xA110, is_gp2=0xA170, ISR_LEN=0x90, an_data38=0xA200, an_data58=0xA20C),
             far3={}, ram2={}, snd=dict(pcm_isr_rom=0x8900, PCM_ISR_LEN=0x40))


def write_labels(folder: str, name: str = "x", main: dict | None = None) -> str:
    base = os.path.join(folder, "game_" + name)
    main = dict(MAIN if main is None else main)
    for bank in gatelib.BANKS:
        d = dict(main)
        d.update(BANKS.get(bank, {}))
        with open(base + (".labels" if bank == "main" else ".%s.labels" % bank), "w") as f:
            for k, v in sorted(d.items()):
                f.write("%s:\tequ $%04x\n" % (k, v))
    return base


def at(k: int, line: int, tick: int) -> int:
    """The time of a raster place of frame k (gatelib.tl_pos's inverse)."""
    return V0 - 212 * TPL - 202 + k * PERIOD + line * TPL + tick


def frame(k: int, off=(199, 700), on=(202, 400), extra="", mid="", fh_gap=(33.0, 38.0), close_gap=(30.0, 35.0),
          vbl_gap=(16.5, 22.1)) -> str:
    """One frame's log line: the VBL's rise and its entry read (a short gap, no FH), the palette in the
    vertical blank, then the next frame's split: the FH at the end of line 197, its acknowledge, the
    display off, then, each a fixed time after it as the interrupt routine writes them, the sprites
    off and the strip's scroll and colours (in the blank lines), the display on, the closing read.
    mid: tokens before the display on; extra: tokens at the line's end."""
    v = at(k, 212, 202)
    t = lambda ln, x: at(k + 1, ln, x)      # noqa: E731
    rd = lambda pc, tm, gap: " S1/%04x@%d w@%d W@%d" % (pc, tm, tm + int(gap[0] * US), tm + int(gap[1] * US))    # noqa: E731
    fh = t(197, 1282)
    s = "V %d" % v + rd(0xC809, v + 400, vbl_gap) + " R18=0@%d P8=1,2@%d" % (v + 3000, v + 4000)
    s += " H@%d/4500/1/02/03" % (fh + 40) + rd(0xC809, fh + 300, fh_gap)
    o = t(*off)
    s += " R1=34@%d R16=8@%d R8=42@%d R2=31@%d R23=44@%d P8=3,4@%d P9=5,6@%d%s R1=98@%d" % (
        o, o + 240, o + 800, o + 1100, o + 1400, o + 1700, o + 2000, mid, t(*on))
    s += rd(0xC87A, t(*on) + 600, close_gap) + " R19=34@%d" % (t(*on) + 2000) + extra
    return s


def tl_log(folder: str, name: str, n: int = 6, **edits) -> str:
    """A timing log of n frames; edits: {frame index: frame()'s keywords}."""
    path = os.path.join(folder, name)
    with open(path, "w") as f:
        f.write(" R0=0@%d\n" % (V0 - PERIOD))
        for k in range(n):
            f.write(frame(k, **edits.get("f%d" % k, {})) + "\n")
    return path


def quiet(fn, *a, **kw):
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*a, **kw)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name
        self.lab = gatelib.Labels(write_labels(self.d))

    def tearDown(self):
        self.tmp.cleanup()

    def file(self, name: str, text: str) -> str:
        path = os.path.join(self.d, name)
        with open(path, "w") as f:
            f.write(text)
        return path


class LibTests(Base):
    def test_a_missing_label_is_an_error_that_names_it(self):
        with self.assertRaisesRegex(gatelib.GateError, "no label nosuch"):
            self.lab("nosuch")
        with self.assertRaisesRegex(gatelib.GateError, r"isr_rom \(main\)"):
            self.lab("isr_rom")
        self.assertEqual(self.lab("isr_rom", "far2"), 0xA100)
        self.assertEqual(self.lab.find("an_data58"), 0xA20C)

    def test_a_missing_labels_file_is_an_error(self):
        os.remove(os.path.join(self.d, "game_x.snd.labels"))
        with self.assertRaisesRegex(gatelib.GateError, "no labels file"):
            gatelib.Labels(os.path.join(self.d, "game_x"))

    def test_an_analyser_that_cannot_judge_prints_fail_and_exits_2(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as e:
            sys.argv = ["split.py", os.path.join(self.d, "none_tl.txt")]
            gatelib.run_main("split", split.main)
        self.assertEqual(e.exception.code, 2)
        self.assertTrue(out.getvalue().startswith("FAIL split: the gate cannot judge"))

    def test_pc_names(self):
        self.assertEqual(self.lab.pc_name(0x4512), "vdp_busy+18")
        self.assertEqual(self.lab.pc_name(0xC809), "isr_rom+9")             # (run from ISR_RAM)
        self.assertEqual(self.lab.pc_name(0xC70C), "pcm_isr_rom+12")
        self.assertEqual(self.lab.pc_name(0xA175, 3), "is_gp2+5")           # (FAR2 at A000h)
        self.assertEqual(self.lab.pc_name(0xA175), "A175")

    def test_tcl_lists_and_the_timing_log(self):
        self.assertEqual(gatelib.tcl_list("g t C-BIOS_MSX2+ e_m1 m1 11 130 {12 18} 0 0 0 {hp_on 20 130}"),
                         ["g", "t", "C-BIOS_MSX2+", "e_m1", "m1", "11", "130", "12 18", "0", "0", "0", "hp_on 20 130"])
        self.assertEqual(gatelib.tcl_list("tr t m x_s5 m5t 6 85 play {} 7")[8], "")
        fr = gatelib.tl_frames(self.file("a_tl.txt", "V 100 H@200/45b0/1/1a/30 S1/ce1c@300 w@400 W@500 R19=184@500 "
                                                     "P8=19,6@600 S?/4000@650 s67\n"))
        self.assertEqual(fr, [(100, [("H", None, "45b0/1/1a/30", 200), ("S", 1, 0xCE1C, 300), ("w", None, None, 400),
                                     ("W", None, None, 500), ("R", 19, "184", 500), ("P", 8, "19,6", 600),
                                     ("S", None, 0x4000, 650)])])
        self.assertEqual(gatelib.tl_pos(at(3, 199, 700), V0, PERIOD), (3, 199, 700))


class SplitTests(Base):
    def test_a_good_split_passes(self):
        log = tl_log(self.d, "a_tl.txt")
        for mod, args in ((split, ([log],)), (immscan, ([log],)), (gap3, (self.lab, [log])), (idelay, (self.lab, [log]))):
            ok, gate, text, _ = mod.run(*args)
            self.assertTrue(ok, "%s: %s" % (gate, text))
        self.assertIn("4 splits in 1 logs", split.run([log])[2])         # (the log's first split and the one after its
                                                                        # last VBL are outside the frames judged)
        self.assertIn("worst interrupt delay 0.0 T", idelay.run(self.lab, [log])[2])

    def test_a_late_display_off_fails_split_and_idelay(self):
        log = tl_log(self.d, "a_tl.txt", f2=dict(off=(200, 150)))
        ok, _, text, _ = split.run([log])
        self.assertFalse(ok)
        self.assertIn("late display off 1", text)
        ok, _, text, _ = idelay.run(self.lab, [log])
        self.assertFalse(ok)
        self.assertIn("late display offs 1", text)

    def test_a_long_interrupt_delay_fails_only_over_the_bound(self):
        log = tl_log(self.d, "a_tl.txt", f2=dict(off=(199, 1000)))        # 300 ticks = 50 T later, not late
        self.assertTrue(idelay.run(self.lab, [log])[0])
        self.assertIn("worst interrupt delay 50.0 T", idelay.run(self.lab, [log])[2])
        self.assertFalse(idelay.run(self.lab, [log], max_t=40)[0])

    def test_early_off_double_split_and_late_on_fail(self):
        for edit, word in ((dict(off=(199, 100)), "early display off 1"), (dict(on=(203, 150)), "late display on 1"),
                           (dict(extra=" R1=34@%d R1=98@%d" % (at(3, 205, 0), at(3, 207, 0))), "double split 1"),
                           (dict(extra=" R1=34@%d" % at(3, 205, 0)), "display off in the picture 1")):    # (a black frame)
            ok, _, text, _ = split.run([tl_log(self.d, "a_tl.txt", f2=edit)])
            self.assertFalse(ok, word)
            self.assertIn(word, text)

    def test_every_frame_has_its_split_where_it_belongs(self):
        """M1: a frame without its split, a split elsewhere, a split without its display on, blank lines in
        the picture, a log shorter than its job asked: each fails."""
        self.assertTrue(split.run([tl_log(self.d, "a_tl.txt", n=8)], frames={os.path.join(self.d, "a_tl.txt"): 8})[0])
        nosplit = os.path.join(self.d, "b_tl.txt")
        with open(tl_log(self.d, "b0_tl.txt", n=8)) as f, open(nosplit, "w") as g:
            for k, line in enumerate(f):          # (frame 4's split, its FH and its writes gone)
                if k == 4:
                    line = line.split(" H@")[0] + "\n"
                g.write(line)
        for path, word in ((nosplit, "frame without its split 1"),
                           (tl_log(self.d, "c_tl.txt", n=8, f3=dict(off=(139, 700), on=(142, 400))), "frame without its split 1"),
                           (tl_log(self.d, "d_tl.txt", n=8, f3=dict(on=(230, 400))), "late display on 1"),
                           (tl_log(self.d, "e_tl.txt", n=8, f3=dict(extra=" R1=34@%d R1=98@%d" % (at(5, 100, 600), at(5, 103, 600)))),
                            "display off in the picture 1")):
            ok, _, text, _ = split.run([path])
            self.assertFalse(ok, word)
            self.assertIn(word, text)
        never = os.path.join(self.d, "f_tl.txt")
        with open(tl_log(self.d, "f0_tl.txt", n=8)) as f, open(never, "w") as g:
            for k, line in enumerate(f):          # (frame 4's display on never written: off from then on)
                g.write(line if k != 4 else re.sub(r" R1=98@\d+", "", line))
        ok, _, text, _ = split.run([never])
        self.assertFalse(ok)
        self.assertIn("split without its display on 1", text)
        ok, _, text, _ = split.run([tl_log(self.d, "g_tl.txt", n=8)], frames={os.path.join(self.d, "g_tl.txt"): 16})
        self.assertFalse(ok)
        self.assertIn("8 VBLs of the 16 asked", text)
        # the R800's split is counted too (r800cmp): a frame without it fails
        ref = tl_log(self.d, "r_tl.txt", n=8)
        self.assertTrue(r800cmp.run([(ref, ref)])[0])
        ok, _, text, _ = r800cmp.run([(ref, nosplit)])
        self.assertFalse(ok)
        self.assertIn("frame without its split", text)

    def test_the_raster_logs_must_be_of_the_scenes_map(self):
        """M2: the timing log's VBLs carry the map (tl.tcl "V <t> M<map>")."""
        log = tl_log(self.d, "a_tl.txt", n=8)
        with open(log) as f:
            text = f.read()
        for m, name in ((2, "m2_tl.txt"), (1, "m1_tl.txt")):
            with open(os.path.join(self.d, name), "w") as g:
                g.write(re.sub(r"^V (\d+)", r"V \1 M%d" % m, text, flags=re.M))
        good, wrong = os.path.join(self.d, "m2_tl.txt"), os.path.join(self.d, "m1_tl.txt")
        self.assertIsNone(gatelib.tl_map_fault(good, 2))
        self.assertIn("no VBL on map 2", gatelib.tl_map_fault(wrong, 2))
        for mod, args in ((split, ([wrong],)), (immscan, ([wrong],)), (gap3, (self.lab, [wrong])), (idelay, (self.lab, [wrong]))):
            self.assertTrue(mod.run(*args)[0])
            ok, gate, text, _ = mod.run(*args, maps={wrong: 2})
            self.assertFalse(ok, gate)
            self.assertIn("not map 2", text)
        with self.assertRaises(gatelib.GateError):        # (an older log: no map at its VBLs)
            gatelib.tl_map_fault(log, 2)

    def test_a_write_at_once_in_line_199_fails_split_and_immscan(self):
        log = tl_log(self.d, "a_tl.txt", f2=dict(extra=" R23=5@%d" % at(3, 199, 1100)))
        self.assertIn("at once in line 199 1", split.run([log])[2])
        self.assertFalse(split.run([log])[0])
        self.assertFalse(immscan.run([log])[0])
        past = tl_log(self.d, "b_tl.txt", f2=dict(extra=" R23=5@%d" % at(3, 199, 1300)))      # past its active area
        self.assertTrue(split.run([past])[0])
        self.assertTrue(immscan.run([past])[0])

    def test_a_write_at_once_in_line_199_of_a_frame_blanked_before_it_passes_immscan(self):
        # (TRB1b: map 2's set-up on the FS-A1FX with the turbo wrote R#7 at line 199/342 with the display off since
        # the play exit; line 199 was counted as shown whatever R#1's display bit)
        off = tl_log(self.d, "a_tl.txt", f2=dict(off=(150, 700), extra=" R7=1@%d" % at(3, 199, 342)))
        ok, _, text, out = immscan.run([off])
        self.assertTrue(ok, text)
        on = tl_log(self.d, "b_tl.txt", f2=dict(extra=" R7=1@%d" % at(3, 199, 342)))     # (the display on: a glitch)
        self.assertFalse(immscan.run([on])[0])
        split_line = tl_log(self.d, "c_tl.txt", f2=dict(extra=" R7=1@%d" % at(3, 199, 1000)))    # (after the split's
        self.assertFalse(immscan.run([split_line])[0])                                          # display off: shown)

    def test_a_palette_write_in_a_shown_line_fails_immscan_only_with_the_display_on(self):
        shown = tl_log(self.d, "a_tl.txt", f2=dict(extra=" P3=1,1@%d" % at(3, 100, 600)))
        ok, _, text, _ = immscan.run([shown])
        self.assertFalse(ok)
        self.assertIn("1 writes at once in a shown line with the display on", text)
        strip = tl_log(self.d, "b_tl.txt", f2=dict(extra=" R2=7@%d" % at(3, 205, 600)))
        self.assertFalse(immscan.run([strip])[0])
        self.assertIn("at once in the strip 0", split.run([strip])[2])        # (after the display on: immscan's)
        off = tl_log(self.d, "c_tl.txt", f1=dict(on=(205, 400)), f2=dict(extra=" P3=1,1@%d" % at(2, 204, 600)))
        self.assertTrue(immscan.run([off])[0])                                 # (line 204 of a frame still blanked)

    def test_a_log_begun_with_the_display_off_takes_r1_from_its_header(self):
        # (b6k: map 3's logs began inside the round change's set-up, the display off since fx_restart, before
        # the log's first R#1 write: its R#23, R#2 and R#25 writes were counted as shown)
        def setup_log(name, header):
            path = os.path.join(self.d, name)
            with open(path, "w") as f:
                f.write(header + " R0=0@%d\n" % (V0 - PERIOD))
                for k in range(4):
                    f.write("V %d R23=32@%d R2=63@%d\n" % (at(k, 212, 202), at(k + 1, 18, 1108), at(k + 1, 100, 400)))
                f.write(frame(4) + "\n" + frame(5) + "\n")
            return path
        self.assertEqual(gatelib.tl_start(setup_log("a_tl.txt", "# start R1=34\n")), {1: 34})
        ok, _, text, _ = immscan.run([setup_log("a_tl.txt", "# start R1=34\n")])
        self.assertTrue(ok, text)
        self.assertIn("shown line, display off 8", immscan.run([setup_log("a_tl.txt", "# start R1=34\n")])[3][0])
        self.assertFalse(immscan.run([setup_log("b_tl.txt", "# start R1=98\n")])[0])
        self.assertFalse(immscan.run([setup_log("c_tl.txt", "")])[0])           # (an older log: the display on)
        self.assertEqual(gatelib.tl_start(setup_log("c_tl.txt", "")), {})

    def test_the_hotbit_rule(self):
        ok, _, text, _ = gap3.run(self.lab, [tl_log(self.d, "a_tl.txt")])
        self.assertTrue(ok)
        self.assertIn("least w 30.0 us, least W 35.0 us", text)
        self.assertIn("6 reads at the VBL's entry outside the rule", text)
        for edit in (dict(fh_gap=(14.0, 19.0)), dict(fh_gap=(25.0, 28.0)), dict(close_gap=(20.0, 35.0))):
            ok, _, text, _ = gap3.run(self.lab, [tl_log(self.d, "a_tl.txt", f2=edit)])
            self.assertFalse(ok, edit)
            self.assertIn("1 under 21/29 us", text)

    def test_the_vbl_entry_exemption_needs_no_fh_and_the_entry_read(self):
        # a short gap with no FH pending anywhere but the interrupt routine's entry fails
        log = tl_log(self.d, "a_tl.txt", f2=dict(extra=" S1/4500@%d w@%d W@%d" % (at(3, 50, 0), at(3, 50, 100), at(3, 50, 200))))
        self.assertFalse(gap3.run(self.lab, [log])[0])
        # the entry read with an FH pending is under the rule
        t = at(3, 60, 0)
        log = tl_log(self.d, "b_tl.txt", f2=dict(extra=" H@%d/4500/1/02/03 S1/c809@%d w@%d W@%d" % (t, t + 50, t + 150, t + 250)))
        self.assertFalse(gap3.run(self.lab, [log])[0])

    def test_the_vbl_entry_through_the_turbos_stub_is_exempt(self):
        # (TRB1b: with a Z80 turbo the split's routine is entered through TB_RAM's stub tbs_sp, whose read of S#1 is the
        # VBL's entry read moved there: 20.1/26.0 us on the FS-A1FX)
        base = write_labels(self.d, "t", main=dict(MAIN, TB_RAM=0xC86A))
        Path(base + ".far19.labels").write_text("tb_stubs:\tequ $a282\ntbs_sp:\tequ $a282\ntbs_sw:\tequ $a291\n")
        lab = gatelib.Labels(base)
        stub = tl_log(self.d, "a_tl.txt", f2=dict(extra=" S1/c874@%d w@%d W@%d" % (at(3, 230, 0), at(3, 230, 420), at(3, 230, 550))))
        ok, _, text, _ = gap3.run(lab, [stub])
        self.assertTrue(ok, text)
        self.assertFalse(gap3.run(self.lab, [stub])[0])                     # (a build without the stubs: under the rule)
        t = at(3, 60, 0)                                                     # (the stub's read with an FH pending: under it)
        fh = tl_log(self.d, "b_tl.txt", f2=dict(extra=" H@%d/4500/1/02/03 S1/c874@%d w@%d W@%d" % (t, t + 50, t + 150, t + 250)))
        self.assertFalse(gap3.run(lab, [fh])[0])
        past = tl_log(self.d, "c_tl.txt", f2=dict(extra=" S1/c883@%d w@%d W@%d" % (at(3, 230, 0), at(3, 230, 420), at(3, 230, 550))))
        self.assertFalse(gap3.run(lab, [past])[0])                           # (the switch's stub: under the rule)
        Path(base + ".far19.labels").write_text("tb_stubs:\tequ $a282\n")
        with self.assertRaisesRegex(gatelib.GateError, "no labels file with tb_stubs and tbs_sw"):
            gap3.run(gatelib.Labels(base), [stub])

    def test_gap3_needs_its_labels(self):
        base = write_labels(self.d, "y")
        far2 = Path(base + ".far2.labels")
        far2.write_text(far2.read_text().replace("is_gapx", "is_other"))
        with self.assertRaisesRegex(gatelib.GateError, "no label is_gapx"):
            gap3.run(gatelib.Labels(base), [tl_log(self.d, "a_tl.txt")])

    def test_the_r800s_split_against_a_reference(self):
        ref = tl_log(self.d, "a_tl.txt")
        same = tl_log(self.d, "b_tl.txt")
        ok, _, text, _ = r800cmp.run([(ref, same)])
        self.assertTrue(ok)
        self.assertIn("the largest shift 0 VDP ticks", text)
        moved = tl_log(self.d, "c_tl.txt", **{"f%d" % k: dict(on=(202, 406)) for k in range(6)})
        self.assertTrue(r800cmp.run([(ref, moved)])[0])
        self.assertIn("the largest shift 6 VDP ticks", r800cmp.run([(ref, moved)])[2])
        far = tl_log(self.d, "d_tl.txt", **{"f%d" % k: dict(on=(202, 440)) for k in range(6)})
        self.assertFalse(r800cmp.run([(ref, far)])[0])
        more = tl_log(self.d, "e_tl.txt", **{"f%d" % k: dict(mid=" R27=1@%d" % at(k + 1, 202, 300)) for k in range(6)})
        ok, _, text, _ = r800cmp.run([(ref, more)])
        self.assertFalse(ok)
        self.assertIn("only in", text)
        # the same against a reference file
        tsv = os.path.join(self.d, "ref.tsv")
        self.assertTrue(r800cmp.run([], runs=[("g_m2", ref)], save=tsv)[0])
        self.assertTrue(r800cmp.run([], runs=[("g_m2", moved)], ref=tsv)[0])
        self.assertFalse(r800cmp.run([], runs=[("g_m2", far)], ref=tsv)[0])
        self.assertFalse(r800cmp.run([], runs=[("g_m3", ref)], ref=tsv)[0])       # (no reference row: no gate)


class RunTests(Base):
    RES = "e_m1 ok checks=tf,audit,pico tf=0 pico=0 {} audit_non_bios={} dumps=15/15 ticks=10 pics=9\n"

    RES = RES + "e_wt ok checks=none tf=55 pico=1 {c006} audit_non_bios={pair,c00a/c00c=1} dumps=0/0 ticks=0 pics=0 watchers=tf:55,audit:1,pico:1\n"

    def test_the_checks(self):
        ok, _, text, _ = checks.run([self.file("a_res.txt", self.RES + "e_ch ok checks=tf tf=0 pico=0 {} audit_non_bios={} dumps=4/4 ticks=0 pics=0 step=7\n"
                                                             "END gate: 3 jobs, the queue finished\n")])
        self.assertTrue(ok)
        self.assertIn("3 runs: too fast 0 (2 runs), VDP audit clean (1 runs), MSX Pico+ watch 0 (1 runs)", text)
        self.assertIn("each watcher counted (e_wt tf 55, audit 1, pico 1)", text)
        # without the watchers' positive control the checks prove nothing
        plain = self.RES.splitlines()[0] + "\n"
        self.assertFalse(checks.run([self.file("p_res.txt", plain)])[0])
        self.assertTrue(checks.run([self.file("p_res.txt", plain)], watchers=False)[0])
        dead = plain + "e_wt ERROR {no VRAM access counted as too fast} checks=none tf=0 pico=1 {c006} audit_non_bios={} dumps=0/0 ticks=0 pics=0 watchers=tf:0,audit:1,pico:1\n"
        self.assertFalse(checks.run([self.file("d_res.txt", dead)])[0])
        for bad in ("e_m2 ok checks=tf,audit,pico tf=3 pico=0 {} audit_non_bios={} dumps=8/8 ticks=1 pics=1",
                    "e_m2 ok checks=tf,audit,pico tf=0 pico=2 {4abc 4abd} audit_non_bios={} dumps=8/8 ticks=1 pics=1",
                    "e_m2 ok checks=tf,audit,pico tf=0 pico=0 {} audit_non_bios={pair,4a00/4a02=3} dumps=8/8 ticks=1 pics=1",
                    "e_m2 ERROR {dumps 7 of 8} checks=tf,audit,pico tf=0 pico=0 {} audit_non_bios={} dumps=7/8 ticks=1 pics=1",
                    "e_m2 ERROR {no label tk_go (main)} checks=none",
                    "e_m2 tf=0 pico=0 {} audit_non_bios={}"):
            self.assertFalse(checks.run([self.file("b_res.txt", self.RES + bad + "\n")])[0], bad)
        with self.assertRaises(gatelib.GateError):
            checks.run([os.path.join(self.d, "none_res.txt")])

    def test_the_tunes(self):
        good = self.file("a_mus.txt", "5.3 A 5 map 0 round 0\n15.5 A 255 map 0 round 0\n20.0 A 1 map 1 round 1\n"
                                      "63.8 A 254 map 1 round 1\n68.4 A 2 map 1 round 1\n28.9 A 6 map 2 round 2\n")
        ok, _, text, _ = tunes.run([good])
        self.assertTrue(ok)
        self.assertIn("map 1: 1 (1 runs); map 2: 6 (1 runs)", text)
        self.assertFalse(tunes.run([self.file("b_mus.txt", "20.0 A 6 map 1 round 1\n")])[0])
        self.assertFalse(tunes.run([self.file("c_mus.txt", "5.3 A 5 map 0 round 0\n")])[0])
        self.assertTrue(tunes.run([self.file("b_mus.txt", "20.0 A 6 map 1 round 1\n")], {1: 6})[0])

    def logs(self, name: str, hold_at: float | None = None, vbls: int = 20):
        """Ticks every 4 VBLs and a picture each, 30-60 s; hold_at: the game stops there for vbls VBLs."""
        tk, pc = [], []
        t, v = 30.0, 0
        while t < 60:
            if hold_at is not None and abs(t - hold_at) < 0.03:
                t, v = t + vbls / 60.0, v + vbls
            tk.append("%.5f %d 0 0" % (t, v & 255))
            pc.append("%.5f %d" % (t + 0.001, v & 255))
            t, v = t + 4 / 60.0, v + 4
        return self.file(name + "_ticks.txt", "\n".join(tk) + "\n"), self.file(name + "_pics.txt", "\n".join(pc) + "\n")

    def test_speed_against_a_reference(self):
        tk, pc = self.logs("a")
        ref = os.path.join(self.d, "ref.tsv")
        ok, _, text, _ = speed.run([("e_m2", 30, 60, tk, pc)])
        self.assertFalse(ok)                                    # (nothing to judge against)
        self.assertTrue(speed.run([("e_m2", 30, 60, tk, pc)], save=ref)[0])
        ok, _, text, out = speed.run([("e_m2", 30, 60, tk, pc)], ref)
        self.assertTrue(ok)
        self.assertIn("15.0 ticks/s,  15.0 pictures/s", out[0])
        tk2, pc2 = self.logs("b", hold_at=45.0)                 # a 20-VBL stop
        ok, _, text, _ = speed.run([("e_m2", 30, 60, tk2, pc2)], ref)
        self.assertFalse(ok)
        self.assertIn("longest tick +20 VBLs", text)
        self.assertIn("longest gap +333 ms", text)
        self.assertFalse(speed.run([("e_m9", 30, 60, tk, pc)], ref)[0])      # (no reference row: not judged)

    def test_slower_ticks_fail_over_the_tolerance(self):
        tk, pc = self.logs("a")
        ref = os.path.join(self.d, "ref.tsv")
        speed.run([("e_m2", 30, 60, tk, pc)], save=ref)
        slow = self.file("s_ticks.txt", "".join("%.5f %d 0 0\n" % (30 + k * 4.4 / 60, (k * 4) & 255) for k in range(410)))
        slowp = self.file("s_pics.txt", "".join("%.5f %d\n" % (30.001 + k * 4.4 / 60, (k * 4) & 255) for k in range(410)))
        ok, _, text, _ = speed.run([("e_m2", 30, 60, slow, slowp)], ref)
        self.assertFalse(ok)
        self.assertIn("ticks/s 9.1 % under", text)
        self.assertTrue(speed.run([("e_m2", 30, 60, slow, slowp)], ref, tol_ticks=10, tol_pics=10)[0])

    def hold_log(self, held: int) -> str:
        """Passes of `tick` every 2 VBLs from 30 s; one hold of `held` passes at the 20th."""
        rows, v, t = [], 0, 30.0
        for k in range(60):
            rows.append("T %.4f vbl %d b_state %d fo_busy 0 cam 5" % (t, v & 255, 2 if k == 20 else 3))
            if k == 20:
                for _ in range(held - 1):
                    t, v = t + 2 / 60.0, v + 2
                    rows.append("T %.4f vbl %d b_state 2 fo_busy 0 cam 5" % (t, v & 255))
                t, v = t + 2 / 60.0, v + 2
                rows.append("T %.4f vbl %d b_state 3 fo_busy 0 cam 5" % (t, v & 255))
            rows.append("G %.4f vbl %d" % (t + 0.0001, v & 255))
            t, v = t + 2 / 60.0, v + 2
        return self.file("h%d_hold.txt" % held, "\n".join(rows) + "\n")

    def test_the_holds(self):
        m = holds.measure(self.hold_log(2), 30, 60)
        self.assertEqual((m["holds"], m["passes"], m["longest"], m["longest_vbl"]), (1, 2, 2, 4))
        ref = os.path.join(self.d, "ref.tsv")
        self.assertTrue(holds.run([("e_m2", 30, 60, self.hold_log(2))], save=ref)[0])
        self.assertTrue(holds.run([("e_m2", 30, 60, self.hold_log(2))], ref)[0])
        ok, _, text, _ = holds.run([("e_m2", 30, 60, self.hold_log(10))], ref)      # a 20-VBL hold
        self.assertFalse(ok)
        self.assertIn("the longest hold 8 passes longer", text)
        self.assertFalse(holds.run([("e_m2", 30, 60, self.hold_log(10))], max_longest=2)[0])
        self.assertTrue(holds.run([("e_m2", 30, 60, self.hold_log(2))], max_passes=2, max_longest=2)[0])
        self.assertFalse(holds.run([("e_m2", 30, 60, self.hold_log(2))])[0])       # (nothing to judge against)
        self.assertFalse(holds.run([("e_m2", 30, 60, self.file("empty_hold.txt", ""))], max_passes=5)[0])

    def test_the_stops(self):
        tk, pc = self.logs("a")
        ref = os.path.join(self.d, "ref.tsv")
        self.assertTrue(stops.run([("e_m2", 30, 60, tk, pc)], save=ref)[0])
        self.assertEqual(stops.measure(gatelib.read_rows(tk, 2), gatelib.read_rows(pc, 2), 30, 60)["stops"], 0)
        tk2, pc2 = self.logs("b", hold_at=45.0)
        m = stops.measure(gatelib.read_rows(tk2, 2), gatelib.read_rows(pc2, 2), 30, 60)
        self.assertEqual((m["stops"], m["lost"]), (1, 22))
        ok, _, text, _ = stops.run([("e_m2", 30, 60, tk2, pc2)], ref)               # one stop more is within the
        self.assertFalse(ok)                                                        # tolerance, its 22 VBLs are not
        self.assertIn("22 VBLs lost more", text)
        self.assertTrue(stops.run([("e_m2", 30, 60, tk2, pc2)], ref, tol_lost=30)[0])
        self.assertFalse(stops.run([("e_m2", 30, 60, tk2, pc2)], ref, tol_stops=0, tol_lost=30)[0])
        self.assertFalse(stops.run([("e_m2", 30, 60, tk2, pc2)], max_stops=0)[0])

    def play_logs(self, name: str, stall_at: float | None = None, stall: int = 0, cut_at: float | None = None,
                  where: tuple = (2, 0)) -> tuple:
        """Ticks (with the map and flow), pictures and the holds probe's passes every 4 VBLs, 30-60 s; the game
        stopped for `stall` VBLs at stall_at, or for good at cut_at; where: each tick's map and flow."""
        tk, pc, hd = [], [], []
        t, v = 30.0, 0
        while t < 60 and (cut_at is None or t < cut_at):
            if stall_at is not None and abs(t - stall_at) < 0.03:
                t, v = t + stall / 59.92, v + stall
            tk.append("%.5f %d 0 0 %d %d" % ((t, v & 255) + where))
            pc.append("%.5f %d" % (t + 0.001, v & 255))
            hd += ["T %.4f vbl %d b_state 3 fo_busy 0 cam 0 map %d flow %d" % ((t, v & 255) + where), "G %.4f vbl %d" % (t + 0.0001, v & 255)]
            t, v = t + 4 / 59.92, v + 4
        return (self.file(name + "_ticks.txt", "\n".join(tk) + "\n"), self.file(name + "_pics.txt", "\n".join(pc) + "\n"),
                self.file(name + "_hold.txt", "\n".join(hd) + "\n"))

    def test_a_long_stop_or_a_game_that_stops_for_good_fails_speed_stops_and_holds(self):
        """B1: every gap counted, the time without a picture, the last picture against the window's end."""
        tk, pc, hd = self.play_logs("a")
        ref = os.path.join(self.d, "ref.tsv")
        self.assertTrue(speed.run([("e_m2", 30, 60, tk, pc, 2, 63)], save=ref)[0])
        self.assertTrue(stops.run([("e_m2", 30, 60, tk, pc, 2, 63)], save=ref)[0])
        self.assertTrue(holds.run([("e_m2", 30, 60, hd, 2, 63)], save=ref)[0])
        self.assertTrue(speed.run([("e_m2", 30, 60, tk, pc, 2, 63)], ref)[0])
        self.assertTrue(stops.run([("e_m2", 30, 60, tk, pc, 2, 63)], ref)[0])
        self.assertTrue(holds.run([("e_m2", 30, 60, hd, 2, 63)], ref)[0])
        for name, kw, words in (("stall", dict(stall_at=45.0, stall=54), ("longest gap +", "pauses more", "no pass of `tick` for")),
                                ("stall10", dict(stall_at=45.0, stall=600), ("longest gap +", "pauses more", "no pass of `tick` for")),
                                ("hang", dict(cut_at=45.0), ("the game stopped", "the game stopped", "the game stopped"))):
            tk2, pc2, hd2 = self.play_logs(name, **kw)
            for (fn, args), word in zip(((speed.run, (tk2, pc2)), (stops.run, (tk2, pc2)), (holds.run, (hd2,))), words):
                ok, gate, text, _ = fn([("e_m2", 30, 60) + args + (2, 63)], ref)
                self.assertFalse(ok, "%s %s: %s" % (name, gate, text))
                self.assertIn(word, text, "%s %s" % (name, gate))
        # a window of another map or out of play is not judged as the scene's (M2)
        for where, word in (((1, 0), "not map 2 in play: map 1 from 30.00 s"), ((2, 1), "flow 1 from 30.00 s")):
            tk3, pc3, hd3 = self.play_logs("w%d%d" % where, where=where)
            self.assertIn(word, speed.run([("e_m2", 30, 60, tk3, pc3, 2, 63)], ref)[2])
            self.assertIn(word.split(" from")[0], stops.run([("e_m2", 30, 60, tk3, pc3, 2, 63)], ref)[2])
            self.assertFalse(holds.run([("e_m2", 30, 60, hd3, 2, 63)], ref)[0])
        # a run and window the reference has no row for fails
        self.assertIn("no reference row", speed.run([("e_m9", 30, 60, tk, pc, 2, 63)], ref)[2])
        self.assertFalse(stops.run([("e_m9", 30, 60, tk, pc, 2, 63)], ref)[0])
        self.assertFalse(holds.run([("e_m9", 30, 60, hd, 2, 63)], ref)[0])

    def test_each_scenes_log_asks_its_maps_tune(self):
        """M2: a scene's log must hold a tune asked on its own map."""
        m2 = self.file("e_m2_mus.txt", "20.0 A 1 map 1 round 1\n28.9 A 6 map 2 round 2\n")
        self.assertTrue(tunes.run([m2], maps={m2: 2})[0])
        ok, _, text, _ = tunes.run([m2], maps={m2: 3})
        self.assertFalse(ok)
        self.assertIn("no tune asked on map 3, the scene's", text)

    def test_the_light(self):
        rom = bytearray(8 * gatelib.PAGE)
        data = bytes(range(0x30, 0x30 + 24))                # the two tables: 2 phases x 2 rows x 3 bytes each
        rom[3 * gatelib.PAGE + 0x200:3 * gatelib.PAGE + 0x200 + 24] = data
        with open(os.path.join(self.d, "game_x.rom"), "wb") as f:
            f.write(rom)
        row = lambda ph, b, sha=3, table=0xA200, bytes_=None: "20.5 sha %d ph %d hl %04x de 1800 hi 1 b %d bytes %s\n" % (   # noqa: E731
            sha, ph, table + (ph * 2 + 2 - b) * 3, b, " ".join("%02x" % x for x in (bytes_ or data[(table - 0xA200) + (ph * 2 + 2 - b) * 3:][:3])))
        good = self.file("a_light.txt", row(0, 2) + row(0, 1) + row(1, 2) + row(1, 1))
        ok, _, text, _ = light.run(self.lab, [good, self.file("b_light.txt", row(1, 2, table=0xA20C))])
        self.assertTrue(ok, text)
        self.assertIn("5 writes in 2 logs", text)
        for bad in (row(0, 2, sha=2), row(0, 2, bytes_=b"\xff\x7e\x7e"), "20.5 sha 3 ph 0 hl a203 de 0 hi 1 b 2 bytes 33 34 35\n",
                    row(0, 2) + row(0, 2, table=0xA20C), ""):
            self.assertFalse(light.run(self.lab, [self.file("c_light.txt", bad)])[0], bad)

    def cheat_log(self, **bad) -> str:
        st = "%.2f round %d map %d flow %d energy %d lives 3 state 0 time %s arm 0 ed 0 hurt %d demo 0 musq 0 run 1 tf %d"
        rows, t = [], 10.0

        def play(rnd, m, secs, f5=None, clock="2:59"):
            nonlocal t
            if m != 255:                                    # (the bonus rounds: no note)
                rows.append("%.2f NOTE map %d in play" % (t, m) if m else "%.2f NOTE the title" % t)
            for k in range(int(secs * 4)):
                e = bad.get("energy", 40) if (m == 2 and k == 12) else 40
                rows.append(st % (t, rnd, m, 0, e, clock, 1 if k == 9 else 0, bad.get("tf", 0) if m == 5 else 0))
                t += 0.25
            if f5:
                rows.append("%.2f NOTE F5 down" % t)
                rows.append(st % (t + 0.1, rnd, m, 0 if bad.get("deaf") and m == 1 else 1, 40, clock, 0, 0))
                rows.append("%.2f NOTE F5 up" % (t + 0.15))
                t += 0.25
        play(1, 1, 5, f5=True, clock="0:00")
        play(2, 2, 5, f5=True)
        play(3, 255, 2, f5=True)
        if not bad.get("nob6"):
            play(6, 255, 2, f5=True)
        play(7, 5, 5, f5=True)
        play(0, 255, 1)                                     # (a restart's round 0, then the ending: not bonus rounds)
        play(10, 255, 2)
        play(0, 0, 2)
        if not bad.get("short"):
            play(1, 1, 3)
        return self.file("c_cheat.txt", "\n".join(rows) + "\n")

    def test_the_cheat_chain(self):
        ok, _, text, out = cheat.run(self.lab, [self.cheat_log()], [1, 2, 5, 1])   # (its chain: the maps before F6, 1, 2, 5, 1)
        self.assertTrue(ok, out)
        self.assertIn("energy 40 and 3 lives throughout", text)
        for bad in (dict(energy=28), dict(tf=2), dict(deaf=True), dict(short=True), dict(nob6=True)):
            self.assertFalse(cheat.run(self.lab, [self.cheat_log(**bad)])[0], bad)
        self.assertFalse(cheat.run(self.lab, [self.cheat_log()], [1, 2, 3, 5, 1])[0])


class FrameTests(Base):
    def test_the_map_comes_from_the_dumps_ram_by_the_label(self):
        prefix = os.path.join(self.d, "e_m2_048")
        with open(prefix + ".ram", "wb") as f:
            f.write(bytes([0, 2, 0, 0]))
        self.assertEqual(frames.dump_map(prefix, self.lab), 2)
        with open(prefix + ".ram", "wb") as f:
            f.write(b"\x00")
        with self.assertRaisesRegex(gatelib.GateError, "st_map is outside"):
            frames.dump_map(prefix, self.lab)

    def test_the_verdict_counts_exact_not_grade_exits_and_the_dumps_expected(self):
        conv = os.path.join(self.d, "conv")
        os.mkdir(conv)
        results = {"a": dict(lines=["x: (...): exact"], rc=0, verdict="V9938 (palette grade 2, HUD exact (...)): exact"),
                   "b": dict(lines=["palette NOT grade 2", "x"], rc=1, verdict="V9938 (palette NOT grade 2, HUD exact (...)): exact"),
                   "c": dict(lines=[], rc=1, verdict="V9938 (palette grade 2, HUD exact (...)): 17 pixels differ"),
                   "d": dict(lines=[], rc=0, verdict="V9938 (no palette, no HUD): exact")}
        real = frames.check_one
        frames.check_one = lambda p, lab, c, i=None, w=None: dict(name=os.path.basename(p), map=1, **results[os.path.basename(p)])
        try:
            ok, _, text, _ = frames.run(self.lab, [os.path.join(self.d, "a")], conv, expect=1)
            self.assertTrue(ok)
            self.assertIn("exact 1 of 1 pictures", text)
            self.assertFalse(frames.run(self.lab, [os.path.join(self.d, "a")], conv, expect=2)[0])
            ok, _, text, out = frames.run(self.lab, [os.path.join(self.d, n) for n in "abc"], conv)
            self.assertFalse(ok)
            self.assertIn('exact 1 of 3 pictures (3 dumps; maps 1); lines with "NOT grade": 1; non-zero exits: 2', text)
            self.assertFalse(frames.run(self.lab, [os.path.join(self.d, "b")], conv)[0])      # exact, but not the grade
            self.assertFalse(frames.run(self.lab, [os.path.join(self.d, "d")], conv)[0])      # (M3: the palette, the HUD
                                                                                                # not compared)
        finally:
            frames.check_one = real

    def test_a_dump_whose_ram_disagrees_with_the_runs_list_fails(self):
        conv = os.path.join(self.d, "conv")
        os.mkdir(conv)
        prefix = os.path.join(self.d, "e_m2_048")
        for ext in (".vram", ".regs", ".pal"):
            self.file("e_m2_048" + ext, "")
        with open(prefix + ".ram", "wb") as f:
            f.write(bytes([0, 2, 0, 0]))
        for text in ("e_m2_048 48.1 map 3 round 5\n", "e_m2_050 50.0 map 2 round 2\n"):
            ok, _, _, out = frames.run(self.lab, [prefix], conv, index=[self.file("e_m2_dumps.txt", text)])
            self.assertFalse(ok)
            self.assertIn("the dump's RAM says map 2, the run's list", out[0])
        self.assertEqual(frames.read_index([self.file("e_m2_dumps.txt", "e_m2_048 48.1 map 2 round 2\n")]), {"e_m2_048": 2})

    def test_a_missing_dump_is_not_exact(self):
        conv = os.path.join(self.d, "conv")
        os.mkdir(conv)
        ok, _, text, _ = frames.run(self.lab, [os.path.join(self.d, "none_012")], conv)
        self.assertFalse(ok)
        self.assertIn("exact 0 of 1 pictures", text)


class PaletteTests(Base):
    """palseq.py: each palette write the map's of its frame, the HUD's in the split's band."""
    def conv(self) -> str:
        sys.path.insert(0, str(ROOT / "tools"))
        import m27
        d = os.path.join(self.d, "conv")
        os.makedirs(os.path.join(d, "m27"))
        st1 = bytes(range(32))                  # (any 16 colours: map 1's)
        with open(os.path.join(d, "stage1.pal"), "wb") as f:
            f.write(st1)
        with open(os.path.join(d, "m27", "stage2.pal"), "wb") as f:
            f.write(m27.pal_bytes(2))
        self.p2 = palseq.map_palette(d, 2)
        self.p1 = palseq.map_palette(d, 1)
        return d

    def log(self, name: str, vbl=None, n: int = 4, tx=()) -> str:
        """n frames of map 2: the VBL's 8-15 (vbl: {frame: {entry: (rb, g)}} in place of map 2's), the
        split's band with the HUD's 8-15 (lines 199-202); the frames of tx marked T1 (the texts' palette)."""
        hud = palseq.msxhud.hud_palette()
        lines = [" R0=0@%d" % (V0 - PERIOD)]
        for k in range(n):
            s = "V %d M2" % at(k, 212, 202) + (" T1" if k in tx else "")
            for e in range(8, 16):
                rb, g = (vbl or {}).get(k, {}).get(e, (self.p2[2 * e], self.p2[2 * e + 1]))
                s += " P%d=%d,%d@%d" % (e, rb, g, at(k, 214, 100 * e))
            s += " H@%d/4500/1/02/03 R1=34@%d" % (at(k + 1, 197, 1300), at(k + 1, 199, 700))
            for e in range(8, 16):
                s += " P%d=%d,%d@%d" % (e, hud[2 * (e - 8)], hud[2 * (e - 8) + 1], at(k + 1, 200, 100 * (e - 8)))
            s += " R1=98@%d" % at(k + 1, 202, 400)
            lines.append(s)
        return self.file(name, "\n".join(lines) + "\n")

    def test_the_maps_palette_and_the_huds_pass(self):
        conv = self.conv()
        ok, _, text, _ = palseq.run([self.log("a_tl.txt")], conv)
        self.assertTrue(ok, text)
        self.assertIn("map 2's 24", text)                 # (the first frame left out: partial)
        self.assertIn("the HUD's 32", text)

    def test_another_maps_colour_fails_the_texts_edge_passes(self):
        conv = self.conv()
        stale = self.log("a_tl.txt", vbl={2: {8: (self.p1[16], self.p1[17])}})
        ok, _, text, _ = palseq.run([stale], conv)
        self.assertFalse(ok)
        self.assertIn("P8=%d,%d, not map 2's" % (self.p1[16], self.p1[17]), text)
        edge = self.log("b_tl.txt", vbl={1: {11: tuple(palseq.TX_EDGE_SHOWN)}})
        self.assertTrue(palseq.run([edge], conv)[0])        # (READY?'s edge: main's 010, tools/convsets.py TX_EDGE)
        if (self.p1[22], self.p1[23]) not in (tuple(palseq.TX_EDGE_SHOWN), (self.p2[22], self.p2[23])):
            old = self.log("d_tl.txt", vbl={1: {11: (self.p1[22], self.p1[23])}})
            self.assertFalse(palseq.run([old], conv)[0])    # (map 1's own entry 11 is not the edge since R3, cf3a)
        hud = palseq.msxhud.hud_palette()
        e = next(e for e in range(8, 16) if hud[2 * (e - 8):2 * (e - 8) + 2] != self.p2[2 * e:2 * e + 2])
        mixed = self.log("c_tl.txt", vbl={1: {e: (hud[2 * (e - 8)], hud[2 * (e - 8) + 1])}})
        self.assertFalse(palseq.run([mixed], conv)[0])      # (the HUD's colour in the play field)


    def test_the_texts_colours_pass_only_while_the_texts_hold_the_palette(self):
        conv = self.conv()
        with open(os.path.join(conv, "rounds.inc"), "w") as f:     # (tools/msxfront.py rounds' equates)
            f.write("RT_W: equ 14             ; the white's entry, (6, 6, 6)\nRT_R: equ 13\n"
                    "RT_WRB: equ 066h\nRT_WG: equ 6\nRT_RRB: equ 072h\nRT_RG: equ 1\n")
        txt = {k: {14: (0x66, 6), 13: (0x72, 1)} for k in (1, 2)}
        ok, _, text, _ = palseq.run([self.log("a_tl.txt", vbl=txt, tx=(1, 2))], conv)
        self.assertTrue(ok, text)
        self.assertIn("the texts' 4", text)
        self.assertFalse(palseq.run([self.log("b_tl.txt", vbl=txt, tx=(1,))], conv)[0])   # (frame 2 not the texts')
        swap = {1: {14: (0x72, 1)}}                         # (the red in the white's entry)
        self.assertFalse(palseq.run([self.log("c_tl.txt", vbl=swap, tx=(1,))], conv)[0])
        other = {1: {12: (0x66, 6)}}                        # (the white in another entry)
        if (self.p2[24], self.p2[25]) != (0x66, 6):
            self.assertFalse(palseq.run([self.log("d_tl.txt", vbl=other, tx=(1,))], conv)[0])
        os.remove(os.path.join(conv, "rounds.inc"))         # (no rounds.inc: no texts' colours)
        self.assertFalse(palseq.run([self.log("e_tl.txt", vbl=txt, tx=(1, 2))], conv)[0])


class TextsTests(Base):
    """texts.py: each round's READY? picture equals map 1's."""
    def dump(self, name: str, m: int, poke=None, pal11=None) -> str:
        p = os.path.join(self.d, name)
        vram = bytearray(0x20000)
        for x in range(40, 60):                 # (a text's row: entry 15 at display line 100, page 0)
            vram[100 * 128 + x] = 0xFF
        if poke:
            vram[poke] ^= 0x11
        regs = [0] * 64
        regs[1], regs[2], regs[8], regs[9] = 0x62, 0x1F, 0x0A, 0x80
        pal = list(range(32))
        pal[22:24] = pal11 if pal11 else list(palseq.TX_EDGE_SHOWN)     # (the texts' edge: tools/gate/texts.py)
        for ext, data in ((".vram", bytes(vram)), (".ram", bytes([0, m] + [0] * 14))):
            with open(p + ext, "wb") as f:
                f.write(data)
        with open(p + ".regs", "w") as f:
            f.write(" ".join(map(str, regs)))
        with open(p + ".pal", "w") as f:
            f.write(" ".join(map(str, pal)))
        return p

    def test_every_rounds_texts_as_map_1s(self):
        a, b = self.dump("e_ch_rdy1", 1), self.dump("e_ch_rdy2", 2)
        ok, _, text, _ = texts.run(self.lab, [a, b])
        self.assertTrue(ok, text)
        bad = self.dump("x_ch_rdy2", 2, poke=100 * 128 + 41)
        ok, _, text, _ = texts.run(self.lab, [self.dump("x_ch_rdy1", 1), bad])
        self.assertFalse(ok)
        self.assertIn("2 pixels", text)
        red = self.dump("c_ch_rdy2", 2, pal11=[80, 0])      # (entry 11 red under a text's edge)
        with open(red + ".vram", "r+b") as f:
            f.seek(100 * 128 + 70)
            f.write(b"\xbb")
        ok, _, text, _ = texts.run(self.lab, [self.dump("c_ch_rdy1", 1), red])
        self.assertFalse(ok)
        ok, _, text, _ = texts.run(self.lab, [self.dump("p_ch_rdy1", 2), self.dump("p_ch_rdy2", 2)])
        self.assertFalse(ok)                    # (the first READY? is not map 1's)
        self.assertIn("not map 1", text)


class SameLogicTests(Base):
    MASK = "pic vbl_count b_state\n@obj..obj+OBJ_LEN-1?ED_PH\n"
    GATES = "cam_x | b_state | the camera waits for the page\n"

    def trace(self, tag: str, ticks: list, lab_main: dict | None = None) -> str:
        """ticks: a dict a tick {label: value} over a RAM of zeros; the header and the trace of a run."""
        main = lab_main or MAIN
        with open(os.path.join(self.d, tag + ".ram"), "wb") as f:
            for d in ticks:
                a, b = bytearray(16), bytearray(8)
                for k, v in d.items():
                    (a if main[k] < main["GNR"] else b)[main[k] - (main["VARS"] if main[k] < main["GNR"] else main["GNR"])] = v
                f.write(bytes(a) + bytes(b))
        return self.file(tag + "_ram.txt", "# %s\nVARS %d 16\nGNR %d 8\n" % (tag, main["VARS"], main["GNR"]))

    def run_(self, a, b, lab_b=None, **kw):
        return trram.run(self.lab, lab_b or self.lab, a, b, mask=self.file("mask.txt", self.MASK),
                         gates_file=self.file("gates.txt", self.GATES), **kw)

    def test_the_same_logic_passes_whatever_the_masked_bytes(self):
        a = self.trace("a", [dict(rx=k, vbl_count=k, pic=1) for k in range(8)])
        b = self.trace("b", [dict(rx=k, vbl_count=2 * k, pic=7, b_state=1) for k in range(8)])
        ok, _, text, _ = self.run_(a, b)
        self.assertIs(ok, True)
        self.assertIn("8 ticks compared, the record's every tick, no unmasked byte differs", text)

    def test_a_pass_only_over_the_whole_record(self):
        """M5: a replay that ends before its record is not a PASS."""
        a = self.trace("a", [dict(rx=k) for k in range(8)])
        b = self.trace("b", [dict(rx=k) for k in range(6)])
        ok, _, text, _ = self.run_(a, b)
        self.assertIs(ok, False)
        self.assertIn("b has 6 of a's 8: not compared to the end", text)

    def test_a_renamed_variable_and_the_wrong_map_fail(self):
        """M5, M2: a logic byte with no counterpart in the other build; a trace not on the scene's map."""
        renamed = {("r_power" if k == "rx" else k): v for k, v in MAIN.items()}
        lab_b = gatelib.Labels(write_labels(self.d, "y", renamed))
        a = self.trace("a", [dict(rx=5) for k in range(8)])
        b = self.trace("b", [dict(r_power=5 + (k > 4)) for k in range(8)], renamed)
        ok, _, text, _ = self.run_(a, b, lab_b)
        self.assertIs(ok, False)
        self.assertIn("without a counterpart in b (renamed or gone: rx)", text)
        m = self.trace("m", [dict(st_map=1, rx=k) for k in range(8)])
        ok, _, text, _ = self.run_(m, m, want=2)
        self.assertIs(ok, False)
        self.assertIn("first tick is on map 1, its scene's is map 2", text)
        self.assertIs(self.run_(m, m, want=1)[0], True)

    def test_a_logic_byte_that_differs_is_named_and_unexplained(self):
        a = self.trace("a", [dict(rx=k) for k in range(8)])
        b = self.trace("b", [dict(rx=k + (k >= 4)) for k in range(8)])
        ok, _, text, out = self.run_(a, b)
        self.assertFalse(ok)
        self.assertIn("the same for 4 ticks; the first difference at tick 5 is unexplained: rx (A 4, B 5)", text)
        self.assertTrue(any("rx" in ln and "D004" in ln for ln in out))

    def test_a_known_vdp_gate_is_named_with_its_evidence_and_is_not_a_pass(self):
        a = self.trace("a", [dict(cam_x=k, b_state=3) for k in range(8)])
        b = self.trace("b", [dict(cam_x=min(k, 4), b_state=3 if k < 4 else 1) for k in range(8)])      # waits from tick 6
        ok, _, text, _ = self.run_(a, b)
        self.assertEqual(ok, gatelib.PARTED)
        self.assertEqual(gatelib.state(ok), "PARTED")
        self.assertIn("the same for 5 of 8 ticks; at tick 6 they part at a known VDP gate, not compared after it: cam_x (A 5, B 4); "
                      "the camera waits for the page, its bytes b_state D007 (A/B before 3/1, at it 3/1)", text)
        self.assertIs(self.run_(a, b, strict=True)[0], False)
        # the same difference without the gate's own bytes differing is unexplained
        c = self.trace("c", [dict(cam_x=min(k, 4), b_state=3) for k in range(8)])
        self.assertFalse(self.run_(a, c)[0])
        # and a gate explains only its own logic bytes
        d = self.trace("d", [dict(cam_x=min(k, 4), b_state=3 if k < 4 else 1, score=k >= 5) for k in range(8)])
        ok, _, text, _ = self.run_(a, d)
        self.assertFalse(ok)
        self.assertIn("unexplained: score", text)

    def test_a_conditional_range_counts_once_its_byte_is_set_in_both(self):
        a = self.trace("a", [dict(obj=5, ED_PH=k >= 4) for k in range(8)])
        b = self.trace("b", [dict(obj=9, ED_PH=k >= 6) for k in range(8)])
        ok, _, text, _ = self.run_(a, b)
        self.assertFalse(ok)
        self.assertIn("first difference at tick 5 is unexplained: ED_PH", text)
        b = self.trace("b", [dict(obj=9 if k < 4 else 5, ED_PH=k >= 4) for k in range(8)])
        self.assertTrue(self.run_(a, b)[0])
        b = self.trace("b", [dict(obj=9, ED_PH=k >= 4) for k in range(8)])
        self.assertIn("tick 5 is unexplained: obj", self.run_(a, b)[2])

    def test_a_build_that_moves_a_variable_compares_by_name(self):
        moved = dict(MAIN, rx=0xD00C, score=0xD004)             # rx and the score change places
        lab_b = gatelib.Labels(write_labels(self.d, "y", moved))
        a = self.trace("a", [dict(rx=k, score=7) for k in range(8)])
        b = self.trace("b", [dict(rx=k, score=7) for k in range(8)], moved)
        ok, _, text, out = self.run_(a, b, lab_b)
        self.assertTrue(ok, out)
        self.assertIn("compared by name", out[0])
        c = self.trace("c", [dict(rx=k + (k == 5), score=7) for k in range(8)], moved)
        self.assertIn("tick 6 is unexplained: rx", self.run_(a, c, lab_b)[2])

    def test_a_gate_rule_names_single_bytes_by_address(self):
        """M5: a rule's @EXPR names one byte (a field of a block), not the label's every byte."""
        self.GATES = "@obj+1 | b_state | a field the gate decides\n"
        a = self.trace("a", [dict(obj=1, ED_PH=1, b_state=3) for k in range(8)])      # (ED_PH set: obj's bytes count)
        b = self.trace("b", [dict(obj=1, ED_PH=1, b_state=3 if k < 4 else 1) for k in range(8)])
        at_obj = 16 + MAIN["obj"] - MAIN["GNR"]                 # (obj's place in a tick's 24 bytes)
        with open(os.path.join(self.d, "b.ram"), "r+b") as f:     # (obj+1 differs from tick 6, then obj+2 as well)
            for t in range(5, 8):
                f.seek(t * 24 + at_obj + 1)
                f.write(b"\x07")
        self.assertEqual(self.run_(a, b)[0], gatelib.PARTED)
        with open(os.path.join(self.d, "b.ram"), "r+b") as f:
            f.seek(5 * 24 + at_obj + 2)
            f.write(b"\x07")
        ok, _, text, _ = self.run_(a, b)
        self.assertIs(ok, False)
        self.assertIn("unexplained: obj+2", text)

    def test_a_mask_must_name_labels(self):
        a = self.trace("a", [dict(rx=1)])
        for bad in ("nosuch", "nosuch*", "@nosuch..rx", "@53252..53253"):
            with self.assertRaises(gatelib.GateError, msg=bad):
                trram.run(self.lab, self.lab, a, a, mask=self.file("m.txt", bad), gates_file=self.file("g.txt", ""))

    def test_the_repositorys_mask_and_gates_files_read(self):
        words = [w for line in (GATE / "mask_logic.txt").read_text().splitlines() for w in line.split("#", 1)[0].split()]
        self.assertGreater(len(words), 200)
        self.assertGreater(len(trram.gates(str(GATE / "gates_logic.txt"))), 5)


class ReportTests(Base):
    def test_the_jobs_of_a_run_folder(self):
        self.file("gate_jobs.txt", "g t92 Gradiente_Expert20 e_m2 m2 5 63 {48 50} 24.5 2300 0 {hp_on 30 63}\n"
                                   "p1 t92 C-BIOS_MSX2+ p_p1 55\n")
        self.file("same_jobs.txt", "tr t92 Sony_HB-F1XDJ_128K_Lite x_r2 m2kr 6 100 rec {} 2\n"
                                   "tr t92ctl Sony_HB-F1XDJ_128K_Lite x_c2 m2kr 6 100 play x_r2 2\n")
        jobs = report.jobs_of(self.d)
        self.assertEqual([(j["queue"], j["kind"], j["rom"], j["tag"]) for j in jobs],
                         [("gate", "g", "t92", "e_m2"), ("gate", "p1", "t92", "p_p1"), ("same", "tr", "t92", "x_r2"),
                          ("same", "tr", "t92ctl", "x_c2")])
        self.assertEqual((jobs[0]["dumps"], jobs[0]["tl"], jobs[0]["extra"]), (["48", "50"], True, ["hp_on", "30", "63"]))
        self.assertEqual((jobs[3]["mode"], jobs[3]["rec"]), ("play", "x_r2"))
        self.assertEqual([report.dump_name("e_p1", t) for t in ("12", "20.5", "24.0")], ["e_p1_012", "e_p1_020.5", "e_p1_024"])
        with self.assertRaises(gatelib.GateError):
            report.jobs_of(os.path.join(self.d, "conv"))


class NegativeControlTests(Base):
    """negctl.py's edits, on a synthetic log: each makes its gate fail."""

    def test_the_timing_logs_edits(self):
        log = tl_log(self.d, "a_tl.txt", n=1010)
        late = os.path.join(self.d, "late_tl.txt")
        self.assertIn("a line later", negctl.edit_tl(log, late, negctl.late_off))
        self.assertTrue(split.run([log])[0] and idelay.run(self.lab, [log])[0])
        self.assertFalse(split.run([late])[0])
        self.assertFalse(idelay.run(self.lab, [late])[0])
        pal = os.path.join(self.d, "pal_tl.txt")
        negctl.edit_tl(log, pal, negctl.pal_shown)
        self.assertTrue(immscan.run([log])[0])
        self.assertFalse(immscan.run([pal])[0])
        gap = os.path.join(self.d, "gap_tl.txt")
        negctl.edit_tl(log, gap, negctl.short_gap)
        self.assertTrue(gap3.run(self.lab, [log])[0])
        self.assertFalse(gap3.run(self.lab, [gap])[0])


class MomentTests(Base):
    """M2: a dump of another map, out of play or late is not judged as the moment asked."""

    def test_the_map_the_flow_and_the_time_of_a_dump(self):
        conv = os.path.join(self.d, "conv")
        os.mkdir(conv)
        prefix = os.path.join(self.d, "e_m2_048")
        for ext in (".vram", ".regs", ".pal"):
            self.file("e_m2_048" + ext, "")
        ram = bytearray(16)
        ram[1] = 2
        with open(prefix + ".ram", "wb") as f:
            f.write(ram)
        index = [self.file("e_m2_dumps.txt", "e_m2_048 48.123 map 2 round 2 flow 0\n")]
        out = frames.run(self.lab, [prefix], conv, index=index, want={"e_m2_048": 3})[3]
        self.assertIn("(map 2 shown, the scene's is map 3: another moment)", out[0])
        out = frames.run(self.lab, [prefix], conv, index=[self.file("l_dumps.txt", "e_m2_048 50.5 map 2 round 2 flow 0\n")],
                         want={"e_m2_048": 2})[3]
        self.assertIn("(made at 50.500 s, 2.50 s after its second: not that moment)", out[0])
        ram[MAIN["flow"] - MAIN["VARS"]] = 1
        with open(prefix + ".ram", "wb") as f:
            f.write(ram)
        out = frames.run(self.lab, [prefix], conv, index=index, want={"e_m2_048": 2})[3]
        self.assertIn("(flow 1: a stage's end or a game over, not play)", out[0])
        self.assertEqual([frames.asked_second(n) for n in ("e_m1_024", "e_p1_020.5", "e_ch_m1b", "e_r1_t300")], [24.0, 20.5, None, None])


class FrontTests(Base):
    """M4: the front's moments byte for byte against the reference's."""

    def dump(self, name: str, poke: dict | None = None, pal: int = 0) -> str:
        vram = bytearray(0x20000)
        for at, v in (poke or {}).items():
            vram[at] = v
        regs = [0] * 64
        regs[1], regs[2], regs[8], regs[9] = 0x60, 0x1F, 0x0A, 0x80     # (the display on, page 0, no sprites, 212 lines)
        prefix = os.path.join(self.d, name)
        with open(prefix + ".vram", "wb") as f:
            f.write(vram)
        self.file(name + ".regs", " ".join(str(r) for r in regs))
        self.file(name + ".pal", " ".join(str(pal if i == 2 else 0) for i in range(32)))
        return prefix

    def test_the_shown_area_byte_for_byte(self):
        ref = os.path.join(self.d, "ref.tsv")
        good = [self.dump("e_fr_014.5"), self.dump("e_fr_035")]
        self.assertTrue(front.run([("e_fr", good, ["35"])], save=ref)[0])
        self.assertTrue(front.run([("e_fr", good, ["35"])], ref)[0])
        line10 = 10 * 128 + 40
        for name, poke, pal, ok in (("e_fr_014.5", {line10: 0xFF}, 0, False),       # (a byte of the title's picture)
                                    ("e_fr_014.5", {2 * 0x8000 + line10: 0xFF}, 0, True),     # (page 2: not shown)
                                    ("e_fr_014.5", None, 0x77, True),               # (the palette cycles there)
                                    ("e_fr_035", None, 0x77, False)):               # (the title: its palette too)
            d = self.dump(name, poke, pal)
            others = [g for g in good if os.path.basename(g) != name]
            r = front.run([("e_fr", sorted(others + [d]), ["35"])], ref)
            self.assertEqual(r[0], ok, (name, poke, pal, r[2]))
        self.dump("e_fr_014.5")
        os.remove(os.path.join(self.d, "e_fr_035.vram"))
        ok, _, text, _ = front.run([("e_fr", good, ["35"])], ref)
        self.assertFalse(ok)
        self.assertIn("e_fr 35 s: no dump", text)
        ok, _, text, _ = front.run([("x_fr", [good[0]], [])], ref)
        self.assertFalse(ok)
        self.assertIn("no reference row", text)
        with open(ref, "a") as f:                   # (a hash of decimal digits only stays a hash)
            f.write("front\te_fr\t99\tvram=5423542431568852\tpic=0123456789012345\n")
        self.assertEqual(gatelib.ref_load(ref)[("front", "e_fr", "99")], {"vram": "5423542431568852", "pic": "0123456789012345"})


class QueueTests(Base):
    """M6: every result tied to its ROM, its machine and its list; M7: an extra row counts."""
    JOBS = ["g x Gradiente_Expert20 e_m2 m2 5 63 {48 50} 24.5 2300 0 {hp_on 30 63}", "p1 x C-BIOS_MSX2+ p_p1 55"]

    def folder(self, res_lines=None, header="# list gate whole: game_x.rom", bins=True) -> str:
        rom = bytearray(8 * gatelib.PAGE)
        for bank, name in ((0, "code"), (2, "far"), (3, "far2"), (4, "far3"), (6, "ram2"), (5, "snd")):
            rom[bank * gatelib.PAGE:bank * gatelib.PAGE + 16] = bytes([bank + 1]) * 16
            if bins:
                with open(os.path.join(self.d, "game_x.%s.bin" % name), "wb") as f:
                    f.write(bytes([bank + 1]) * 16)
        with open(os.path.join(self.d, "game_x.rom"), "wb") as f:
            f.write(rom)
        sha = gatelib.sha256(os.path.join(self.d, "game_x.rom"))
        run = os.path.join(self.d, "run")
        os.makedirs(run, exist_ok=True)
        with open(os.path.join(run, "gate_jobs.txt"), "w") as f:
            f.write(header + "\n" + "\n".join(self.JOBS) + "\n")
        if res_lines is None:
            res_lines = ["e_m2 ok checks=tf,audit,pico tf=0 pico=0 {} audit_non_bios={} dumps=2/2 ticks=1 pics=1 rom=%s "
                         "machine=Gradiente_Expert20 list=gate" % sha,
                         "p_p1 ok checks=tf,audit,pico tf=0 pico=0 {} audit_non_bios={} dumps=4/4 ticks=0 pics=0 light=3 rom=%s "
                         "machine=C-BIOS_MSX2+ list=gate" % sha, "END gate: 2 jobs, the queue finished"]
        res = os.path.join(run, "gate_res.txt")
        if res_lines is False:
            if os.path.exists(res):
                os.remove(res)
        else:
            with open(res, "w") as f:
                f.write("\n".join(res_lines) + "\n")
        return run

    def faults(self, run: str) -> list:
        return report.queue_faults(run, self.d, report.jobs_of(run))[0]

    def test_the_results_are_the_roms_and_the_queues_end(self):
        run = self.folder()
        self.assertEqual(self.faults(run), [])
        self.assertEqual(report.queue_faults(run, self.d, report.jobs_of(run))[1], {"gate"})
        good = open(os.path.join(run, "gate_res.txt")).read().splitlines()
        for lines, word in ((good[:1] + good[2:], "p_p1: 0 result lines"), (good[:2], "does not end with the queue's end line"),
                            ([re.sub(r"rom=[0-9a-f]{64}", "rom=" + "0" * 64, good[0])] + good[1:], "e_m2 ran a ROM of SHA-256 000000000000"),
                            ([good[0].replace("machine=Gradiente_Expert20", "machine=C-BIOS_MSX2")] + good[1:], "e_m2 ran on C-BIOS_MSX2"),
                            (False, "the queue gate did not end")):
            run = self.folder(lines)
            f = self.faults(run)
            self.assertTrue(any(word in x for x in f), (word, f))
        run = self.folder(header="# list gate NOT whole (2 jobs, the list's 24): game_x.rom")
        self.assertIn("the queue gate ran the list gate, not whole", self.faults(run))
        run = self.folder(header="# list gate custom: game_x.rom")         # (a queue of its own: no standard list)
        self.assertEqual(self.faults(run), [])
        self.assertEqual(report.queue_faults(run, self.d, report.jobs_of(run))[1], set())
        run = self.folder()
        with open(os.path.join(self.d, "game_x.far2.bin"), "wb") as f:      # (another build's labels beside the ROM)
            f.write(b"\xee" * 16)
        self.assertTrue(any("game_x.far2.bin is not the ROM's bank 3" in x for x in self.faults(run)))
        with self.assertRaisesRegex(gatelib.GateError, "not the ROM's bank 3"):
            self.lab.check_rom()

    def test_far4_on_are_the_builds_when_its_labels_name_their_banks(self):
        """F5a step 0: far4..far7's labels and code files are read and tied to the ROM when the build's
        labels name FAR<n>_BANK (room r1 on); a build without them (test92) passes as before, whatever
        lies beside it."""
        run = self.folder()
        for name in ("far5", "far4"):                                       # (stray files beside an older build)
            with open(os.path.join(self.d, "game_x.%s.bin" % name), "wb") as f:
                f.write(b"\xee" * 16)
        self.assertEqual(self.faults(run), [])
        self.assertEqual(gatelib.Labels(os.path.join(self.d, "game_x")).banks, list(gatelib.BANKS))
        main = dict(MAIN, FAR4_BANK=7, FAR5_BANK=8)
        base = write_labels(self.d, "y", main)
        for bank, extra in (("far4", {}), ("far5", dict(x_mover=0xA040))):
            with open(base + ".%s.labels" % bank, "w") as f:
                for k, v in sorted(dict(main, **extra).items()):
                    f.write("%s:\tequ $%04x\n" % (k, v))
        rom = bytearray(10 * gatelib.PAGE)
        for bank, name in ((0, "code"), (2, "far"), (3, "far2"), (4, "far3"), (6, "ram2"), (5, "snd"), (7, "far4"), (8, "far5")):
            rom[bank * gatelib.PAGE:bank * gatelib.PAGE + 16] = bytes([bank + 1]) * 16
            with open(base + ".%s.bin" % name, "wb") as f:
                f.write(bytes([bank + 1]) * 16)
        with open(base + ".rom", "wb") as f:
            f.write(rom)
        lab = gatelib.Labels(base)
        self.assertEqual(lab.banks[-2:], ["far4", "far5"])
        self.assertEqual(lab.far_banks(), ["far", "far2", "far3", "far4", "far5"])
        lab.check_rom()
        self.assertEqual(lab.pc_name(0xA045, 8), "x_mover+5")                # (FAR5 at A000h)
        with open(base + ".far5.bin", "wb") as f:                           # (another build's FAR5 beside the ROM)
            f.write(b"\x04" * 16)
        with self.assertRaisesRegex(gatelib.GateError, "game_y.far5.bin is not the ROM's bank 8"):
            lab.check_rom()
        os.remove(base + ".far5.bin")
        with self.assertRaisesRegex(gatelib.GateError, "no .*game_y.far5.bin: the labels cannot be tied"):
            lab.check_rom()
        os.remove(base + ".far5.labels")
        with self.assertRaisesRegex(gatelib.GateError, "no labels file .*game_y.far5.labels"):
            gatelib.Labels(base)

    def test_the_maps_2_7_overlay_is_tied_to_ram2s_bank_when_the_build_has_it(self):
        """F5a a4: the overlay's code file (tools/mkrom.py --ramx) lies in RAM2's bank at RAMX_SRC - 8000h;
        its labels name a PC run from RAMX_AT."""
        self.folder()                                                       # (game_x: RAM2's bank 6)
        main = dict(MAIN, RAMX_SRC=0x9180, RAMX_AT=0xC300, RAMX_END=0xC500)
        base = write_labels(self.d, "z", main)
        with open(base + ".ramx.labels", "w") as f:
            for k, v in sorted(dict(main, j_outm32=0xC300, x_outm32=0xC303).items()):
                f.write("%s:\tequ $%04x\n" % (k, v))
        for ext in [".rom"] + [".%s.bin" % n for n in ("code", "far", "far2", "far3", "ram2", "snd")]:
            shutil.copy(os.path.join(self.d, "game_x" + ext), base + ext)
        with open(base + ".rom", "r+b") as f:
            f.seek(6 * gatelib.PAGE + 0x1180)
            f.write(b"\xc3\x03\xc3" + b"\x77" * 13)
        with open(base + ".ramx.bin", "wb") as f:
            f.write(b"\xc3\x03\xc3" + b"\x77" * 13)
        lab = gatelib.Labels(base)
        self.assertEqual(lab.banks[-1], "ramx")
        lab.check_rom()
        self.assertEqual(lab.pc_name(0xC305), "x_outm32+2")
        with open(base + ".ramx.bin", "wb") as f:                           # (another build's overlay)
            f.write(b"\xc3\x03\xc3" + b"\x76" * 13)
        with self.assertRaisesRegex(gatelib.GateError, "game_z.ramx.bin is not the ROM's bank 6 at 1180h"):
            lab.check_rom()

    def test_the_verdict_counts_the_extra_rows_and_the_partings(self):
        a = type("A", (), dict(ref=None, r800_ref=None))()
        rep = report.Report(self.folder(), self.d, a)
        rep.shas = {}
        rep.rows = [("Frames, map 1", "PASS", "exact")]
        self.assertEqual(rep.write("x", report.jobs_of(rep.run), os.path.join(self.d, "g.md"))[0], True)
        rep.extra = [("Frames, scene m2s", "FAIL", "exact 221 of 225 pictures")]
        ok, text = rep.write("x", report.jobs_of(rep.run), os.path.join(self.d, "g.md"))
        self.assertFalse(ok)
        self.assertTrue(text.startswith("FAIL: "))
        rep.extra = []
        rep.rows.append(("Same logic, e_n1", "PARTED", "they part at tick 436"))
        self.assertTrue(rep.write("x", report.jobs_of(rep.run), os.path.join(self.d, "g.md"))[1].startswith("INCOMPLETE: "))

    def test_the_report_removes_its_old_verdict_and_never_judges_a_run_against_itself(self):
        run = os.path.join(self.d, "empty")
        os.mkdir(run)
        old = self.file("empty/gate.md", "# PASS from before\n")
        with self.assertRaises(gatelib.GateError):
            report.main([run, "--roms", self.d])
        self.assertFalse(os.path.exists(old))
        with self.assertRaisesRegex(gatelib.GateError, "judged against itself"):
            report.main([run, "--roms", self.d, "--ref", "r.tsv", "--save-ref", "r.tsv"])


class HarnessTests(unittest.TestCase):
    """tools/gate/*.tcl: every address from the labels."""

    def test_every_label_the_tcl_reads_is_in_gt_need_and_the_other_way(self):
        text = {p.name: p.read_text() for p in sorted(GATE.glob("*.tcl"))}
        need = re.search(r"set ::GT_NEED \{(.*?)\n\}", text["gate.tcl"], re.S).group(1)
        listed = set()
        for bank, names in re.findall(r"(\w+)\s*\{([^{}]*)\}", need):
            listed |= {(bank, n) for n in names.split()}
        used = set()
        for name, body in text.items():
            code = "\n".join(line.split(";#")[0] for line in body.splitlines() if not line.lstrip().startswith("#"))
            for n, bank in re.findall(r"\[L (\w+)(?: (\w+))?\]", code):
                used.add((bank or "main", n))
            for n in re.findall(r"\[[BW] (\w+)\]", code):
                used.add(("main", n))
            for n in re.findall(r"gt_bank_is (\w+) (\w+)", code):
                used |= {("main", n[0]), ("main", n[1])}
        used -= {("main", "at"), ("main", "bank"), ("main", "n"), ("main", "f"), ("main", "from"), ("main", "to")}     # (proc arguments)
        used |= {("main", n) for n in ("VARS", "RAM3_AT", "ERAM", "RAM2_AT", "GNR", "ed_vc", "MAPRAM", "IM2_TAB",     # (tr.tcl's blocks,
                                       "en_on", "en_type", "en_x", "en_y", "en_dead", "en_air", "en_var")}             # tr_slot's fields)
        self.assertEqual(used - listed, set(), "labels the Tcl reads that gt_labels does not check")
        self.assertEqual(listed - used, set(), "labels in GT_NEED that the Tcl no longer reads")

    @unittest.skipUnless(shutil.which("tclsh"), "no tclsh")
    def test_gt_labels_ties_far4_on_to_the_rom_when_the_build_has_them(self):
        """gate.tcl's gt_labels and gt_bins (in tclsh, openMSX's commands not called): far4..far7 read and
        checked when the main labels name FAR<n>_BANK, ignored in a build without them."""
        with tempfile.TemporaryDirectory() as d:
            need = dict(MAIN)
            text = (GATE / "gate.tcl").read_text()
            body = re.search(r"set ::GT_NEED \{(.*?)\n\}", text, re.S).group(1)
            names = {}
            for bank, ns in re.findall(r"(\w+)\s*\{([^{}]*)\}", body):
                names.setdefault(bank, set()).update(ns.split())
            labels = {b: {n: 0x100 for n in ns} for b, ns in names.items()}
            for b in labels:
                labels[b].update(MAIN)
            banks = {"code": 0, "far": 2, "far2": 3, "far3": 4, "snd": 5, "ram2": 6}
            for tag, opt in (("old", {}), ("good", {"far4": 7, "far5": 8}), ("new", {"far4": 7, "far5": 8}),
                             ("rx", {}), ("rxbad", {})):
                base = os.path.join(d, "game_" + tag)
                every = dict(MAIN, **{k.upper() + "_BANK": v for k, v in opt.items()})
                rx = tag.startswith("rx")
                if rx:
                    every.update(RAMX_SRC=0x9180, RAMX_AT=0xC300, RAMX_END=0xC500)
                for bank in list(gatelib.BANKS) + list(opt) + (["ramx"] if rx else []):
                    with open(base + (".labels" if bank == "main" else ".%s.labels" % bank), "w") as f:
                        for k, v in sorted(dict(every, **labels.get(bank, {})).items()):
                            f.write("%s:\tequ $%04x\n" % (k, v))
                rom = bytearray(10 * gatelib.PAGE)
                for name, bank in list(banks.items()) + list(opt.items()):
                    rom[bank * gatelib.PAGE:bank * gatelib.PAGE + 16] = bytes([bank + 1]) * 16
                    with open(base + ".%s.bin" % name, "wb") as f:
                        f.write(bytes([bank + 1]) * 16)
                if rx:
                    rom[6 * gatelib.PAGE + 0x1180:6 * gatelib.PAGE + 0x1190] = b"\x55" * 16
                    with open(base + ".ramx.bin", "wb") as f:
                        f.write(b"\x55" * 16 if tag == "rx" else b"\x56" * 16)
                with open(base + ".rom", "wb") as f:
                    f.write(rom)
                if tag in ("old", "new"):
                    with open(base + ".far5.bin" if tag == "old" else base + ".far4.bin", "wb") as f:
                        f.write(b"\xee" * 16)      # (old: a stray file, ignored; new: another build's FAR4)
            script = os.path.join(d, "t.tcl")
            with open(script, "w") as f:
                f.write("cd {%s}\nsource tools/gate/gate.tcl\nset ::GT_ROMS {%s}\nproc gt_header {rom} {}\n"
                        "proc rg_labels {p} {}\nforeach n {old good new rx rxbad} {\n if {[catch {gt_labels $n} e]} "
                        "{ puts \"$n ERR $e\" } else { puts \"$n OK [gt_far_opt]\" }\n}\n" % (ROOT, d))
            out = subprocess.run(["tclsh", script], capture_output=True, text=True, timeout=60).stdout.splitlines()
        self.assertEqual(out[:2], ["old OK ", "good OK far4 far5"])
        self.assertRegex(out[2], r"^new ERR gate: game_new.far4.bin is not the ROM's bank 7")
        self.assertEqual(out[3], "rx OK ramx")
        self.assertRegex(out[4], r"^rxbad ERR gate: game_rxbad.ramx.bin is not the ROM's bank 6")

    def test_no_address_of_the_rom_is_written_as_a_number(self):
        for p in sorted(GATE.glob("*.tcl")) + sorted(GATE.glob("*.py")):
            for n, line in enumerate(p.read_text().splitlines(), 1):
                code = line.split("#")[0] if p.suffix == ".py" else line.split(";#")[0]
                if p.suffix == ".tcl" and line.lstrip().startswith("#"):
                    continue
                for m in re.findall(r"0x[0-9A-Fa-f]{4}\b", code):
                    self.assertIn(m.upper(), ("0X4000", "0X8000", "0XB800", "0XBFFF", "0XFFFF"),     # (the MSX's, the Pico+'s)
                                  "%s:%d: %s (an address of the ROM as a number: take it from the labels)" % (p.name, n, m))


if __name__ == "__main__":
    unittest.main()
