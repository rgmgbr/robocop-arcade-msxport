# The gate

Every step of the port passes the same gate: the same runs in openMSX, on the same five machines,
with the same seeds, read by the same analysers. This folder is that gate. It was the harness of
test89-test92's gates (build/archive: w2/gates89, w3/gates90, hold38), copied from folder to folder
with its RAM addresses written as numbers; here every address comes from the ROM's labels, the
folders are passed in, and each analyser ends with one line, `PASS <gate>: <numbers>` or
`FAIL <gate>: <numbers>`.

- `gate.tcl` (with `tl.tcl`, `probes.tcl`, `tr.tcl`, `cheat.tcl`, `queue.tcl`): the runs, in openMSX.
- `*.py`: the analysers (stdlib; only `frames.py` runs tools/checkframe.py, in `~/.venvs/msxports`).
- `report.py`: a whole gate as one table, `gate.md`. `negctl.py`: the negative controls.
- `ref_test92.tsv`: test92's numbers, the reference of the steps after it.
- `mask_logic.txt`, `gates_logic.txt`: the same-logic check's masks and known VDP gates.
- tests/test_gate.py: the analysers on synthetic logs (`make test`).

## 1. Running a gate

OUT is the run's folder (build/m2/<step>/gate_<name>), ROMS the folder of `game_<name>.rom` with its
labels (tools/labrom.sh's OUTDIR), TRACE a scratch folder for the same-logic RAM traces (10 MB a run;
not in iCloud). All paths absolute; this project's path has spaces, so brace them in Tcl and quote
them in the shell.

1. Build the ROM and its cheat build, each with its labels beside it:

       tools/labrom.sh "$ROMS" a1 TAG=93
       tools/labrom.sh "$ROMS" a1c TAG=93 CHEAT=1 INVULN=1

2. Start openMSX, headless: MSX-AI `msx_local_boot` with `window=false profile=basic
   config_mode=isolated`. One session, one process; the machines are switched inside it.

3. Queue the runs (`msx_local_cmd`). `gq_go` checks the labels of every ROM it is given, returns at
   once, and the runs go on by themselves:

       source {<checkout>/tools/gate/gate.tcl}
       gt_init {OUT} {ROMS} {TRACE}
       gq_go gate [gt_jobs gate a1]

4. Wait from the shell for the result file, then look at the progress file. Never chain sleeps, never
   `vwait`:

       until [ -f "$OUT/gate_res.txt" ]; do sleep 2; done; cat "$OUT/gate_prog.txt"

   24 runs take about 76 s. Every line must say `ok`; a line with `ERROR {...}` is a run the harness
   could not make or that measured nothing (a label, a machine, a dump not made, a breakpoint that
   never fired, a timeout) and fails the gate. If the wait does not end: the progress file's last
   line is the last run that ended, `msx_local_status` says whether openMSX is still there.

5. The cheat chain, the same way, with the cheat ROM:

       gq_go cheat [gt_jobs cheat a1c]
       until [ -f "$OUT/cheat_res.txt" ]; do sleep 2; done

6. When the step asks for them (each its own `gq_go NAME ...` and its own wait on
   `OUT/NAME_res.txt`):

   | Jobs | What |
   |---|---|
   | `[gt_jobs extra a1]` | map 2 to its end without a shot, a dump a second (5 runs, 225 frames) |
   | `[gt_jobs probes a1]` | the Expert's map 2 with the VDP probe (`e_m2v_vp.txt`) and the starving probe (`e_m2w_st.txt`) |
   | `[gt_jobs rec base]` | the same-logic records on the build the step started from (8 runs) |
   | `[gt_jobs play a1 n]` | their replays on the new build, tags `<l>_n<map>`; `rec` must be in OUT first |

7. `msx_local_shutdown`. Never attach to or kill another openMSX.

8. The report, from the checkout the ROM was built from (checkframe's model must be the ROM's):

       python3 tools/gate/report.py "$OUT" --roms "$ROMS" --ref tools/gate/ref_test92.tsv --trace "$TRACE"

   It writes `OUT/gate.md` and each analyser's whole output into `OUT/an/`, and ends with
   `PASS gate: ...`, `FAIL gate: FAIL ...` or `FAIL gate: INCOMPLETE ...` (a gate not run: a reference
   or a run is missing). Same-logic replays in OUT become gates of the table; `extra`'s frames are
   shown and not counted.

9. Once for a harness change, and whenever a gate's own code changed: `python3 tools/gate/negctl.py
   "$OUT" --roms "$ROMS" --rom a1 --trace "$TRACE" --work "$TRACE/negctl"` (needs the `rec` and
   `play ... s` runs of the same ROM in OUT; its broken copies, 20 MB, go to --work). Every gate must
   fail on its broken copy.

A step's new reference: `report.py ... --save-ref FILE` writes this run's speed, holds, stops and
R800 slots. Save one only from a run whose differences from the last reference are explained.

### The runs

Tags are `<machine>_<run>`: `e` Gradiente_Expert20 (MSX2), `x` Sony_HB-F1XDJ_128K_Lite (MSX2+), `g`
Panasonic_FS-A1GT (turbo R), `c` C-BIOS_MSX2, `p` C-BIOS_MSX2+. Each run is a freshly powered machine
with random RAM (the seed), the Z80 at 3,579,545 Hz, unthrottled.

| Run | Machines (seeds) | What it does | Logs |
|---|---|---|---|
| `m1` | e 11, x 22, g 33, c 44, p 55 | map 1's shooting walk (tools/openmsx_walk.tcl) to 130 s; dumps at 12-96 s every 6 s | ticks, pics, mus, log, hold, dumps |
| `m2` | e 5, x 6, g 7, c 9, p 8 | map 1 cleared by force at 24 s, map 2's drop, to 63 s; dumps at 48-62 s every 2 s | + tl from 24.5 s, 2,300 frames |
| `m3` | the same | cleared at 24 and 36 s, map 3's stairs, to 82 s; dumps at 62-76 s | + tl from 40 s, 2,400 frames |
| `m5` | e 5, x 6 | cleared at 24, 36 and 48 s, map 5, to 92 s; dumps at 60-90 s every 6 s | + tl from 52 s, 2,300 frames |
| `p1` | as `m1` | map 1's start, RoboCop standing, to 26 s; dumps at 20.5, 21.5, 22.5, 24 s | light, dumps |
| `wt` | e, x | the watchers' positive control: at 30 s a routine in RAM breaks the three rules of `checks` on purpose | the result line |
| `ch` | e 11, x 22 | the cheat build's F5 chain | cheat, dumps `_m1 _m2 _m5 _m1b` |
| `m2s` | as `m2` | map 2 to its end without a shot, to 100 s; a dump a second at 55-99 s | as `m1` |
| `r<map>`, `<n><map>` | e 5, x 6 | same logic: map 1 (130 s), map 2 from round 2 (100 s), map 3 from round 5 (70 s), map 5 from round 7 (85 s) | keys, st, ram header; TRACE/TAG.ram |

Files in OUT, by run: `TAG_ticks.txt` (a line a logic tick, at `tk_go`: time, VBL count, ED-209's
phase, camera x), `TAG_pics.txt` (a line a picture shown, at `vh_applied`), `TAG_mus.txt` (the tunes
asked), `TAG_log.txt` (the game's state every 0.5 s), `TAG_hold.txt` (every pass of `tick` and of
`tk_go` over the play window), `TAG_tl.txt` (the raster timing log, tl.tcl's header tells its
tokens), `TAG_dumps.txt` (the dumps made, with the map each shows), `dumps/TAG_<s>.*` (VRAM,
registers, palette, RAM: what tools/checkframe.py reads).

### One analyser by hand

    python3 tools/gate/frames.py --labels "$ROMS/game_a1" "$OUT/dumps/e_m1_0*.vram"
    python3 tools/gate/split.py "$OUT"/[excp]_m[235]_tl.txt
    python3 tools/gate/immscan.py "$OUT"/[excp]_m[235]_tl.txt
    python3 tools/gate/gap3.py --labels "$ROMS/game_a1" "$OUT"/[excp]_m[235]_tl.txt
    python3 tools/gate/idelay.py --labels "$ROMS/game_a1" "$OUT"/[excp]_m[235]_tl.txt
    python3 tools/gate/r800cmp.py --ref tools/gate/ref_test92.tsv --run g_m2 "$OUT/g_m2_tl.txt" --run g_m3 "$OUT/g_m3_tl.txt"
    python3 tools/gate/checks.py "$OUT"/*_res.txt
    python3 tools/gate/tunes.py "$OUT"/*_m[1235]_mus.txt
    python3 tools/gate/light.py --labels "$ROMS/game_a1" "$OUT"/*_p1_light.txt
    python3 tools/gate/speed.py --ref tools/gate/ref_test92.tsv --run e_m2 30 63 "$OUT/e_m2_ticks.txt" "$OUT/e_m2_pics.txt"
    python3 tools/gate/holds.py --ref tools/gate/ref_test92.tsv --run e_m2 30 63 "$OUT/e_m2_hold.txt"
    python3 tools/gate/stops.py --ref tools/gate/ref_test92.tsv --run e_m2 30 63 "$OUT/e_m2_ticks.txt" "$OUT/e_m2_pics.txt"
    python3 tools/gate/cheat.py --labels "$ROMS/game_a1c" "$OUT"/*_ch_cheat.txt
    python3 tools/gate/trram.py --labels "$ROMS/game_base" --labels-b "$ROMS/game_a1" --trace "$TRACE" "$OUT/e_r1_ram.txt" "$OUT/e_n1_ram.txt"

Each one's docstring is its manual (`head -30 tools/gate/<name>.py`). Exit 0 is PASS, 1 FAIL, 2 "the
gate cannot judge" (a missing label, log or file: also printed as FAIL).

## 2. What each verdict means

| Gate | PASS means | A FAIL means |
|---|---|---|
| `frames` | every dump's picture is, pixel by pixel, what the conversions and the RAM say it must show (the verdict line ends in "): exact"), with the stage's palette under the grade in RAM, and every dump asked for was made | pixels differ (checkframe names the box and writes `<dump>_diff.png`), a palette that is not the grade's ("NOT grade"), or a dump missing |
| `split` | in every frame the Z80's split is one, its display off lands inside line 199 after the latch and before line 200's, its display on before line 203's, and no register or colour that acts at once is written inside line 199's active area or in the strip's glyph lines | a line of the play field or of the HUD would show the wrong page, scroll or colours on a real machine: the HUD glitch family (test88, test89) |
| `immscan` | no write that acts at once (R#2, R#7, R#23, R#25-R#27, the palette) lands in a shown line with the display on, anywhere in the frame | the same family, outside the split: a VBL's write that came late, a set-up made with the display on |
| `gap3` | after every S#1 read that may take FH the next port 99h write is 21 us or more later and its register byte 29 us or more (the VBL's entry read, which cannot take FH, apart) | the Hotbit would lose that write: dots, a line above the HUD (test44-46). openMSX shows nothing |
| `idelay` | no display off came late; the number is how long the worst DI section of the main program held the split's interrupt, and the margin left before line 200's latch | a DI section grew: the split is late in some frames |
| `r800cmp` | the turbo R's split writes land where the reference's did (12 VDP ticks) | the R800's routine or what runs before it changed its timing: look at the slots that moved (the R800's split has almost no room left) |
| `checks` | no VRAM access too fast for the VDP, no VDP access of the main program the interrupt could split, nothing read at B800h-BFFFh with the SCC mapped, every run of the harness ended whole, and the three watchers counted in their positive control (`wt`) | lost VRAM bytes on a real VDP; a torn register pair; the MSX Pico+ rule broken; the harness itself failed (then nothing of that run counts); or a watcher that no longer fires (its zeros prove nothing) |
| `tunes` | each map asks for the arcade's tune first | a map's tune table or its start changed |
| `light` | every row the police car's light writes comes from FAR2's phase data, with FAR2 mapped | the bank at A000h was another's: garbage pixels at the car (test84-89) |
| `speed` | per run and window: ticks a second, pictures a second, the longest gap between two pictures and the longest tick are not worse than the reference's beyond the tolerances (5 %, 10 %, +34 ms, +2 VBLs) | slower, or a scene that changed: look, explain, and only then save a new reference |
| `holds` | the V9938's held passes (the whole game stopped while a page is built) are not more than the reference's (+2 passes) nor longer (+0) | the user's "anda e para": the page build fell behind the camera again |
| `stops` | pictures that came 7 VBLs or more late with one tick run are not more than the reference's (+2, +12 VBLs lost) | freezes of another cause than the page build |
| `cheat` | the cheat build's F5 chain goes through its maps to the title and a new game, energy 40 and 3 lives throughout, one map a press | the play-test build misleads its tester |
| `same logic` | two builds given the same inputs a tick agree on every byte that is logic, to the end or to a tick where a known VDP gate (logic that waits for the VDP) parts them; the tick and the bytes are named | "unexplained": a byte of the logic changed that no gate accounts for. The change altered the game |
| `gate` (report.py) | every gate above passed | `FAIL`: one failed. `INCOMPLETE`: none failed, one was not run |

## 3. test92's numbers (the reference)

test92 (`make rom TAG=92`, SHA-256 15deafb8e265834fa52713d2a6cefddaaf14da98b1ce178ea7cae91b6a58177e;
its cheat build 5bc106fd...), run with this harness on 2026-11-13. Every log and dump of the 22 runs
the archived harness made for the same ROM is byte for byte the same here (build/archive/hold38:
1,203 files).

| Gate | test92 |
|---|---|
| frames | map 1 75 of 75, maps 2, 3 and 5 92 of 92, the light 20 of 20, the cheat chain 8 of 8; no "NOT grade" |
| split | 23,156 splits in 10 logs (Expert, HB-F1XDJ, C-BIOS MSX2 and MSX2+: maps 2 and 3; Expert, HB-F1XDJ: map 5); none double, early or late; display off 199/634 to 199/1144, display on 202/358 to 202/868 |
| immscan | 0 in a shown line with the display on (247,422 in the blank lines, 258,902 in the vertical blank, 82 in map 2's set-up frames with the display off) |
| gap3 | 103,464 reads, none under 21/29 us; least 29.1 us and 34.6 us (iv_fh, fx_restart); 23,136 VBL entry reads outside the rule (16.5/22.1 us) |
| idelay | worst delay 69.7 T (99.9 %: 58.0 T), least margin to the latch 65.0 T |
| r800cmp | 49 slots (34 on map 2, 15 on map 3), 6 VDP ticks from test90's |
| checks | too fast 0, audit clean, Pico+ 0 on every run; the watchers' control counted 56 and 54 accesses too fast (of 1,920 writes 12 T-states apart), its pair and its read |
| tunes | map 1: 1, map 2: 6, map 3: 1, map 5: 1 |
| light | 597 writes (111-138 a machine), all FAR2's bytes |
| cheat | maps 1, 2, 5, 1 in play (map 3 skipped by the held F5's second press), the title, a new game |
| same logic | test92 replayed on itself: no logic byte differs in 8 runs (10,257 ticks). Against the control (CAD=1,8,5,1): map 1 the same to tick 435 (Expert) and 443 (HB-F1XDJ), then the explosion's start gate; map 2 to 489 and 740, then the camera's y row gate; map 3 the same throughout (632 and 691 ticks); map 5 to 170 and 169, the explosion's gate |

Speed, holds and stops, run by run (ref_test92.tsv has them all):

| Run | Window | Ticks/s | Pictures/s | Longest gap | Longest tick | Holds (passes, VBLs) |
|---|---|---|---|---|---|---|
| Expert map 1 | 20-40 s | 19.6 | 16.9 | 167 ms | 11 VBLs | 19 (28, 84) over 20-130 s |
| | 40-100 s | 14.0 | 8.2 | 268 ms | 13 VBLs | |
| HB-F1XDJ map 1 | 20-40 s | 22.3 | 17.0 | 134 ms | 7 VBLs | none |
| | 40-100 s | 14.9 | 7.8 | 250 ms | 10 VBLs | |
| FS-A1GT map 1 | 20-40 s | 29.9 | 29.9 | 67 ms | 3 VBLs | none |
| | 40-100 s | 29.2 | 28.6 | 100 ms | 5 VBLs | |
| C-BIOS MSX2 map 1 | 20-40 s | 19.0 | 17.2 | 350 ms | 21 VBLs | 21 (36, 108), one of 6 passes |
| | 40-100 s | 13.5 | 8.2 | 251 ms | 13 VBLs | |
| C-BIOS MSX2+ map 1 | 20-40 s | 22.6 | 16.9 | 134 ms | 7 VBLs | none |
| | 40-100 s | 15.2 | 7.9 | 250 ms | 10 VBLs | |
| Expert map 2 | 30-63 s | 19.4 | 13.6 | 167 ms | 9 VBLs | 4 (5, 15) |
| HB-F1XDJ map 2 | 30-63 s | 22.0 | 13.3 | 184 ms | 8 VBLs | none |
| FS-A1GT map 2 | 30-63 s | 29.9 | 29.9 | 67 ms | 3 VBLs | none |
| C-BIOS MSX2 map 2 | 30-63 s | 19.3 | 13.5 | 184 ms | 10 VBLs | 5 (8, 24) |
| C-BIOS MSX2+ map 2 | 30-63 s | 22.1 | 13.4 | 184 ms | 8 VBLs | none |
| Expert map 3 | 41-82 s | 18.9 | 9.6 | 184 ms | 9 VBLs | none |
| HB-F1XDJ map 3 | 41-82 s | 21.1 | 10.2 | 200 ms | 9 VBLs | none |
| FS-A1GT map 3 | 41-82 s | 29.6 | 29.6 | 50 ms | 3 VBLs | none |
| C-BIOS MSX2 map 3 | 41-82 s | 18.9 | 9.5 | 184 ms | 9 VBLs | none |
| C-BIOS MSX2+ map 3 | 41-82 s | 20.2 | 9.3 | 184 ms | 8 VBLs | none |
| Expert map 5 | 54-92 s | 15.1 | 12.1 | 367 ms | 23 VBLs | 2 (7, 21), one of 6 passes |
| HB-F1XDJ map 5 | 54-92 s | 20.2 | 10.7 | 184 ms | 7 VBLs | none |

A held pass under test92's pace takes 3 VBLs, not 2: the Expert's 5 held passes on map 2 are 15 VBLs
(0.25 s). The extra walk (`m2s`): 221 of 225 frames exact; the four others are the HB-F1XDJ's and the
C-BIOS MSX2+'s at 69 and 70 s (7-11 pixels at map x 974-977, display lines 73-79).

## 4. Limits

What openMSX does not model, so no gate here can see it (the rules come from the user's machines):

- **The V9938's R#18 fault** (Hotbit): R#18 or R#23 changed while a VDP command runs corrupts the
  command (dots). The code stops the command first (msx/vdp.asm cmd_stop); a change of that code, of
  the bands or of the split's order needs the Hotbit.
- **The writes lost after an S#1 read** (Hotbit): `gap3` measures the gap the rule asks for; whether a
  given V9938 needs 21/29 us or more is the real machine's to say.
- **FH lost to polls**: a real V9938 misses latched line matches polled at some phases. The code takes
  FH by interrupt; no gate checks that a new poll was not added.
- **The MSX Pico+**: `checks` watches the read rule (B800h-BFFFh with bank 3Fh at 9000h); the Pico+'s
  page cache and its other habits are not modelled.
- **Too fast** is openMSX's model of the VDP's access slots, counted only with its setting
  `too_fast_vram_access` at `real` (the gate sets it, and `wt` shows it counts: of 1,920 VRAM writes
  12 T-states apart in the game, the display and the sprites on, 54-56 were lost; 32 such writes
  during the front were not). A real V9938's slots are the model's only as far as openMSX knows them.
- **Power-on RAM**: every run fills the RAM from a seed, one pattern a run, not every pattern.
- **The raster model** is openMSX 21's (gatelib.py: a line is 1,368 ticks, R#1 acts from the next
  line's latch at tick 144 + 4 (h - 7), the active area is 258-1282 + 4 (h - 7), an IRQ probe fires
  0-200 ticks late and the grid comes from the earliest VBL probe). Another openMSX version: check
  those numbers before trusting `split`, `immscan` and `idelay`. The standard runs are 60 Hz machines
  (262 lines a frame); a 50 Hz machine's timing log needs the analysers' `lines` set to 313, which
  their command lines do not offer yet.
- **The split's own numbers** are the split's design (msx/isrfar.asm): its FH at the end of display
  line 197, R#1 = 34 and 98 for the display off and on, the play field's last line 199. A split
  moved or written otherwise shows as "0 splits" or as late display offs: a FAIL that asks for the
  analysers to follow, not a silent pass.

What the analysers trust:

- **`frames` draws the picture the engine chose.** checkframe builds the expected picture from the
  RAM of the dump: the camera, each object's picture id and place, the cuts the sprite budget made,
  the HUD's latched values. A wrong choice passes: an enemy in the wrong place, a wrong frame of the
  right enemy, a sprite the budget dropped, a thug that should not be there. It checks that the VDP
  shows what the engine meant, not that the engine meant the arcade's. Fidelity is section 3.1's
  audit (REA, MAME beside the port), not this gate.
- `frames` checks the instants dumped (15 a walk, 8 a scene), each where the VBL has just shown a
  picture. A glitch between two dumps, or one that lasts less than a picture, is not seen; the split
  between the play field and the HUD is not in a dump at all (that is `split`'s and `immscan`'s).
- A dump's RAM is read at the labels' addresses from E000h (tools/openmsx_game.tcl rg_dump,
  tools/checkframe.py): if VARS moves, both must follow. The gate does not guess then: each dump's
  map, read from its RAM, must be the one the run wrote down when it made the dump (read in openMSX
  by the label), or the frame fails.
- **`gap3`'s "took FH"** is a proxy: an FH IRQ rose since the last S#1 read. It is exact while IE1 is
  on. Its one exemption (the VBL's entry read) is found by the labels isr_rom and is_gapx.
- **`speed`, `holds`, `stops`** compare with a reference run of the same scenes. A scene that
  changes (new enemies in map 2) moves the numbers honestly: the FAIL asks for a look, and the new
  reference is saved once the difference is explained.
- **`same logic`** says two builds agree, not that either is right. Its "VDP gate" verdict is an
  attribution from gates_logic.txt: every differing byte is one a known gate decides, and that gate's
  own bytes differed at that tick or the one before. Read the bytes it names. After the builds part
  nothing more is compared. A name in mask_logic.txt masks the label's bytes up to the next label: a
  new variable put right after a masked one is masked with it. A replay holds the last tick's keys
  through a round's change, where the record's keep changing by the clock: the replay's time may
  differ there by microseconds (map 2's replays do), its logic does not.
- **The cheat chain** checks the cheat build, a different ROM from the candidate.
- openMSX's own boot scripts stay as they are in a run (the cassette player and the MSX joysticks are
  plugged, reverse collects its snapshots); the harness removes only its own breakpoints and timers.

## 5. Changing the harness

- A new address: use `[L name]`, `[B name]`, `[W name]` and add the label to `GT_NEED` in gate.tcl.
  tests/test_gate.py fails when the two disagree, and when a file here writes an address of the ROM
  as a number. `gt_labels` refuses a ROM that lacks a listed label, before any run.
- A new gate: an analyser with `run(...) -> (ok, gate, text, lines)` and `run_main`, a row in
  report.py, a negative control in negctl.py, synthetic cases in tests/test_gate.py, a line in
  section 2.
- A new scene or map: its keys in `gt_keys`, its job in `gt_jobs`, its windows in report.py
  (`WINDOWS`, `GATE_SCENES`). Never change a standing scene's keys, times or seeds: the runs stop
  being comparable with every gate before.
- The Tcl traps (build/archive/m2/AGENT_RULES.md): a new session has no procs; breakpoints and timers
  survive between runs (`gt_clean`); a breakpoint's condition that fails does so silently (hence
  `gt_fault` and the `ERROR` in a result line); openMSX's expr has no max(); "012" is octal there.
