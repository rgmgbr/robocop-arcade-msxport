# The full port: maps 2-7, the bonus rounds, the ending (plan, 2026-11-11)

The user's order (2026-11-11): the complete game, stage by stage, with:
- zero glitches;
- the best speed the machines allow;
- the 2 MiB ROM respected;
- no wasted work, the essential first;
- the arcade's game as closely as possible, to its last second;
- robocop2's code and docs as the model wherever they solved the same problem.

This plan comes from three read-only scouting passes (2026-11-11) and checks of the 68000 program's
data. It is milestone M5 of [PORT_PLAN.md](PORT_PLAN.md). Facts carry their sources; inferences are
marked.

## 1. The whole game

**The rounds** (verified in the 68000 program: `FUN_3eca` takes $FFB218 from the table at $3EE2 by
the round $FFB21D; the bytes are `01 02 FF 04 03 FF 05 06 07 08`, FF a bonus round):

| Round | Map | Intro text (stage_intro, $1B505-$1B7D7) | Time ($2348) | Tune ($3BC4) |
|---|---|---|---|---|
| 1 | 1 | Riot on the downtown main street! | 3:00 | $33 |
| 2 | 2 | Disturbance in old town. Restore law and order! | 3:00 | $35 |
| 3 | bonus | (shooting) | | $3A (inferred) |
| 4 | 4 | Narcotics factory is discovered. Uphold the law. | 4:00 | $35 |
| 5 | 3 | Gangsters in junk yard. Mop them up, ROBOCOP. | 4:00 | $33 |
| 6 | bonus | (shooting) | | $3A (inferred) |
| 7 | 5 | Emergency call! OMNI Headquarters has been taken. | 4:00 | $33 |
| 8 | 6 | Code 3, OCP police. OMNI security in danger. | 5:00 | $35 |
| 9 | 7 | Code 4, code 4. OMNI president kidnapped. Protect the innocent. | 5:00 | $37 |
| 10 | the ending ($1C4C0) | | | $33 |

**Seven maps, not six.** The earlier analysis and the ROM budget left map 7 out. It has its own
block map ($301A8), spawn list ($10708) and solids ($1B144).

**Between rounds:**
- STAGE CLEAR, the voice $4C, the jingle $3B, the shutter's closing ($30);
- the round's text (`stage_text` $1A7E4; pointers $1B7D8 by map);
- the stage clear's points (`stage_award` $3BCC: 10,000, 20,000, 40,000, 30,000, 50,000 and
  60,000 for maps 1-6, none for map 7; the ending adds 270,000);
- the next intro text, PLAYER 1 READY? and the shutter's opening (stage 1's flow, test48-59).

**The bonus rounds:**
- The bonus loop (main_loop $35B8-$3612) waits one VBL a frame, where play waits two.
- It runs $12B2E until $FFB235 is no longer 0. $1381C draws "the shooting bonus".
- Its rating comes from $FFB4EA: at $100 or more, "Excellent! Your energy capacity is increased.";
  at $50 or more, "Not too bad..."; else "Too bad...".
- What the player shoots at is still to be read (MAME and REA, step F6).

**The ending:**
- the tune $33, then $01;
- the score code $37;
- intro text 8, its content unknown;
- the attract again, through the name entry (inferred). There is no second loop.

**Per map** (spawn lists in tools/spawnlist.py's format, block maps in tools/levelmap.py's; bosses
from `task_02`'s table $942A read as bytes):

| Map | Size, scroll | Spawn records, main types | Boss or set piece | Specials |
|---|---|---|---|---|
| 2 | 1280 x 512: right on y 479 to x 1023, down the staircases to y 735, right to 1535 | 68: 01, 2B, 0B, 02, 09, 1D, 0A (staircases), 03+04, 05, 11 | $0C v1 (unknown look) and two $01 v5 thugs | 2 hostage pairs (03 a big thug with two pistols, 04 a woman); weapon 2 pickup |
| 4 | 1792 x 512: right on y 735, ledges at 575-623, the last stretch at y 607 | 62: 01, 2B, 1D, 12, 08, 09, 21, 1A, 1B, 03+04 | $22 (tracked crane vehicle) v1 with $23, two $24, two $1D v2; a second set $22 v2 | its own stage-end states ($9AC8-$9B6C); task_09's $C828 |
| 3 | 1536 x 768, a zigzag: right at the bottom, up and left, right, up, right | 117: 01, 2B, 12, 1D, 0A, 13, 09, 03+04, 0F, 11, 15 | $16 (crane cab) and $14 (the wrecking ball) with an $01 v5 | 1 hostage pair; up to 10 enemies at once |
| 5 | 1536 x 256, right only | 84: 08, 02, 1F, 1D, 2B, 01, 17, 1B, 1C | $2D: ED-209 seen from the front, at (1856, 479), ED-209's fight sounds | up to 18 enemies at once |
| 6 | 512 x 1024, climbing | 82: 1F, 1C, 01, 11, 17, 18 | two ED-209s: $2A v2 (front) and $2C v2 (side) | |
| 7 | L-shaped: a 256-wide shaft, then a 768-wide row on top | 75: 1F, 01, 1C, 18, 1D, then $27 and $28 | $28 (inferred: the kidnapped OMNI president) whose code spawns $25 (an ED-209 variant) | the ending's special in task_09 ($C894) |

The new types' sizes are in the scouting notes (build/budget/budget.json).
- Three are big play-field pictures in ED-209's manner: $22, 16,128 px a frame; $25, 12,555 px; $2A/$2D, 13,252 px.
- The staircases ($0A, 12,288 px) and the rails, hooks and lifts ($15, $21, $1A) are scenery that
  moves or appears: tiles or play-field pictures, decided per map.

**Unknown, and how to learn it (when its map comes):**
- the bonus round's play;
- the ending and intro text 8;
- each new type's behaviour;
- the camera's limits in the vertical maps ($188B2);
- the enemy density near the bosses;
- the tunes $34, $36, $39, $3A, $3D.

The method is MAME headless with the stage tap (`make stages`, `make playerlog`), then REA on each
routine.

## 2. What the engine needs

The engine was built for one horizontal stage. Its rooms are full (test72):
- main code: 16,359 of 16,384 bytes;
- far bank: 8,181 of 8,192;
- RAM2/RAM3 code: about 20 bytes free;
- ERAM: full.

FAR2 has 5.7 KiB free and the sound bank 3 KiB. ROM banks 144-255 are free (and 60-62, 126-127).

1. **Code room** (no visible change). Free about 2.9 KiB of main code against the 1.2-1.6 KiB that
   the stage switch and the vertical scroll need:
   - stage 1's data out of the main code (palette x 3 grades, the animated cell, the ground masks,
     the gunmen's table: 837 bytes);
   - the once-a-stage code into FAR2 (init, isr_install, map_load, tc_init, v58/v38_start,
     robo_init, hud_init, an_init, fo_init's upload: about 0.75 KiB). cpu_detect stays: turbor.asm
     copies the main code into the turbo R's RAM.
   - Type code per stage in banks at A000h, through one far_call (robocop2's f2_call). The
     spawner's record then comes through 8000h.
   - RAM3 becomes a per-stage overlay, copied at the stage's start as cr_init does now.
   - A window at 6000h is no option: the turbo R runs 4000h-7FFFh from RAM.

2. **Stages** (robocop2's level descriptor: `lv_desc` copied to `lv_cur` by `lv_select`,
   docs/MSX_ARCHITECTURE.md "The level descriptor").
   - tools/mkrom.py builds every map and writes a descriptor per map, about 48 bytes:
     - banks: tiles, map, spawn list, enemies, field objects, the map's own code;
     - the camera's limits, RoboCop's start, the clock, the tune;
     - the palette x 3 grades, the V9958's patches, props, crates.
   - Maps are read from ROM, column by column (robocop2's get_tile). Map 3 alone needs 9 KiB as RAM
     words: too much for MAPRAM. Patches (crates, V9958 cells) live in a RAM overlay.
   - The flow between rounds keeps the score, the lives and the weapon.
   - Each map gets its own palette, fitted as stage 1's. RoboCop's entries 1-7 stay the same in
     every map, so his 12 sprite banks are shared. An enemy type seen under two palettes is
     converted for each, or keeps entries pinned across them (decided at map 2).

3. **Vertical scrolling** (maps 2, 3, 4, 6, 7), robocop2's way:
   - R#23 on both VDPs, the play field a ring 16 tile rows high, a row job per 16 px.
   - The HUD strip moves to page 3, so the split writes R#2 and R#23 (and R#26/R#27 on the V9958).
     One copy of the HUD instead of two. The candidate lines are 981-991 or 1013-1023, to confirm
     on a VRAM dump.
   - Every R#19 becomes (line + R#23) & 255: the split's and the PCM refills'.
   - S#1 is read after the VBL's register writes. These are robocop2's two fixes for stray FH:
     garbage at every jump.
   - Sprite clipping becomes camera-relative and 16-bit at the ~42 sites that use VIEW_Y, PLAY_H,
     WORLD_Y0 and HIDE_Y.
   - The V9938's page builds copy 240 x 240.
   - Risk: R#23 changed while a VDP command runs is untested on a real V9938 (R#18 corrupts it, LAB
     4). A LAB build goes to the Hotbit first.

4. **Speed** (robocop2's PERF2 rules):
   - Only changes that keep the logic and the pictures identical; each one prototyped, measured on
     fixed windows, gated. Changes the player would see go to the user.
   - Measured now (test71, the Expert): 22 ticks a second at the stage's start, 11-12 at its end,
     the Z80 always busy. The arcade's logic runs at 28.72.
   - Estimated shares of the Z80's time:
     - P1, the sound (an LDI chain for the PCM refills, music voices written only when they
       change): 5-8 %;
     - P2, the sprite budget (bands and maxima stored in ROM, a cheap "no line over 8" pre-test):
       3-5 %;
     - P3, the sprite rows (ROM templates, no IX): 2-3 %;
     - P4, a free slot's copies skipped, shots rejected by x first: 1.5-2.5 %;
     - P5, one S#2 read a feed_step pass, a row pointer in issue_tile: 2-4 %.
   - Together about 14-22 %: the stage's end from 12 to about 15 ticks a second on the MSX2, its
     start from 22 to about 25-27.
   - P7 is the user's decision (robocop2's D2): two ticks a picture on a machine whose tick passes
     4 VBLs.
   - **Measured (P0, 2026-11-11; test74 and test75, the Expert, the checks' walk then the fight;
     tools/ticklen.py and tools/msxprof.py with the far banks).**
     - Ticks a second:
       - 20-40 s: 22-24, the ticks 2-3 VBLs;
       - 40-130 s: 10-13, the ticks 4-7 VBLs (the busy street, ED-209's arrival and its fight).
     - The Z80 is always busy there (wait_tick about 2 % of the samples).
     - Shares in 45-64 s, by source file:
       - the sprite budget (budget.asm) 22.7 %;
       - sound 16.6 % (the effects' PCM refills about 11 %, the music about 4 %);
       - the VDP's uploads and polls (vdp.asm) 13.1 %;
       - the enemies 10.3 %, the bullets 6.6 %, the interrupts 4.8 %, the scroll 4.1 %.
     - In 20-38 s the VDP's polls (vdp_busy, feed_step, pump) take about 21 %: the V9938's page
       builds.
   - **First item done (test75): the music walks its 8 voices only when a record ends** (mus_adv's
     countdown mus_cd/mus_min, mus_out only with mus_chg). The chips get the same writes: all
     121,665 SCC and PSG writes of 39 s of the attract are equal, the largest shift 581 us. The gain
     is small (mus_adv 2.3 to 2.2 %, mus_out 1.7 to 1.3 %): the tunes' records are short, and
     reading them is the cost.
   - **Lesson: the time is spread.** Each of P1-P5 is worth 0.5-4 %; only the sprite budget
     (22.7 %) holds a large share. A free sprite slot's copies cost about 1,300 T a tick (0.4 %).
     The budget's rework (robocop2's ROM tables and pre-test) comes first among them. Above about
     15 ticks a second the MSX2 needs P7 (the user's call) or less work a tick.

5. **ROM**:
   - Map 7 enters the budget: about 3.5 banks of tiles plus a map bank (docs/ROM_BUDGET.md, to be
     re-measured at F3).
   - The two economies:
     - tile strips in the effects' 2 KiB holes;
     - play-field pictures kept in one facing and mirrored while loading (its turn cost measured
       first).
   - The boot guard (robocop2's rom_guard): a device that holds less than 2 MiB shows a message
     instead of crashing.
   - tools/mkrom.py places blobs above bank 63 (`--blobhi`), never a bank whose number ends in 3Fh
     where it is read at 8000h (the Pico+ rule).

## 3. Order of work

Each step ends with its checks, a commit and a push. A step the user should see becomes a test build
in build/msx with its notes.

| Step | Work | Visible to the player |
|---|---|---|
| F0 | This plan; the README's 2 MiB; the boot guard; the speed windows and tick histograms as tools | the guard's message on a small device only |
| F1 | Code room (section 2.1) | no |
| F2 | Speed P1-P5, one at a time | faster ticks on the MSX2/MSX2+ |
| F3 | The stage descriptor, maps from ROM, the round flow (map 1 -> map 1 to prove it) with the stage clear's points, map 7 in the budget | the round's texts and points between stages |
| F4 | Vertical scrolling, with map 2's play field as its test bed | map 2's scenery |
| F5 | Map 2 complete: types 03+04 (hostages), 09, 0A, 0B, 11, the weapon 2 pickup, the $0C set piece, tune $35 | round 2 playable |
| F6 | The bonus round (read first: MAME capture, REA $12B2E and $1381C) | round 3 |
| F7 | Map 4 (round 4): the $22 vehicle with its throwers, hooks and lifts | round 4 |
| F8 | Map 3 (round 5): the zigzag, the wrecking ball, 117 records | round 5 |
| F9 | The second bonus round | round 6 |
| F10 | Map 5 (round 7): the front-view ED-209 | round 7 |
| F11 | Map 6 (round 8): two ED-209s on a climb | round 8 |
| F12 | Map 7 (round 9): the shaft, the president, $25 | round 9 |
| F13 | The ending, then a release candidate | the whole game |

Each map step starts by reading its types (REA, MAME logs) and ends with its ROM budget measured.

## 4. Checks at every step

- **Pictures:** tools/checkframe.py, the verdict line ending in "): exact", on 15 frames on each of
  the five machines (Expert, HB-F1XDJ, FS-A1GT, C-BIOS MSX2, C-BIOS MSX2+). Each map adds its own
  scenes as they come.
- **VRAM:** no access too fast; the VDP's ports touched only by the BIOS at power-on.
- **Time:** the longest tick and the ticks' lengths in VBLs on each scene. The fight logs of
  test70-72 never measured them, and a 0.5 s stop passed test64-70.
- **Fresh machines:** random power-on RAM; the product ROM started from the title.
- **The Hotbit:** a real V9938 for anything that changes R#18, R#23 or the VDP commands' timing
  (openMSX does not model the V9938's R#18 fault).
- **Same logic:** for a change that must not alter the game, the same inputs per tick on both
  builds and their RAM compared tick by tick (to build at F1: tools/tickreplay.tcl and
  tools/tracediff.py, robocop2's tracecmp in this port's terms).

## 5. For the user's review

**The user's decisions (2026-11-12, after test88):**
- P7 goes in: several ticks a picture when the pictures are slow, as robocop2's D2 ("se deu certo
  no Robocop 2, aqui também deve dar").
- Hostages follow robocop2's rule: a hostage does not count as an enemy against the cap.
- The lifts are drawn by the VDP into the play field (section 7, option A).
- Map 2's scenery palette is approved (build/msx/ROBOCOP_ARCADE_stage2_palette.png).
- The converted map tunes go into their maps.
- Every new type: its pictures stored in one facing only, mirrored by code when it faces the other
  way.
- The police car ($19) is drawn in every map where it appears, with stage 1's rules (the MSX2's
  and the other machines' differences).
- A bug to fix first: a small glitch near the HUD's right end (its top or bottom) on the MSX2
  (Gradiente Expert), in maps 2 and 3.

Still open:
- Map 5's 18 enemies at once and map 6's two ED-209s: what the cap keeps, when their turn comes.
- The enemies' colours from map 2 on (the arcade gives types 01, 02 and 05 palette 8 there): a
  preview with map 2's types.

## 6. Progress

**2026-11-11 night** (test75-test80; the night's reports and specs: build/archive/night/):
- F1 done: the set-up in FAR2 (the fixed code 15,634 bytes then), the boot guard.
- F2 begun: the speed tools (tools/msxprof.py with the far banks, rg_ticks, tools/ticklen.py), the
  music's walk; the measurements say the time is spread, the sprite budget first.
- F3 done for the maps of one page:
  - the map's values in RAM (st_*);
  - the rounds with the clear's points, score and lives carried;
  - tools/mkrom.py --map, Makefile MAPS;
  - map 5 in (test79).
- Map 5 plays as the arcade's on its ground (test80): msx/pground_far.asm ports player_aim's
  classes, player_move's diagonals, player_ground and the landing, outside map 1.
- Data for all maps (tools/levelmap.py, msxlevel.py --pal, ground.py, spawnlist.py --stage,
  mapinfo.py): maps 2-7 converted in stage 1's palette, their ground and spawn lists.
- Their tunes converted (tools/msxmusic.py --maps: $35, $37, $3A, $39 as tunes 6-9; to switch on
  with the maps, the music blob then 10 banks with --blobhi).
- Specs:
  - RoboCop's movement, the camera, the maps' starts and ends (spec_movement.md);
  - the bonus rounds and the ending (spec_bonus_ending.md).

**F4's constraint found (2026-11-11 night):**
- The HUD's strip is 12 lines: lines 200-211 shown, the glyphs from 203.
- On the Z80's split, lines 200-202 lie under the display-off band; the R800's split has no band,
  so all 12 show.
- Page 3's largest free block is 11 lines (1013-1023); lines 1008-1012 hold sprite set 1's colours
  and attributes.
- So the strip in page 3 needs either a new arrangement of page 3 (12 free lines), or room in the
  R800's split for the band (it has none today: 4,464 of 4,448 VDP ticks).
- A test ROM of that split for the Hotbit and the turbo R comes before the engine's rows.

**Next, in this order:**
1. F4, the vertical scroll:
   - the HUD to page 3, the split writing R#2 and R#23 (the R800's split has almost no room left:
     4,464 of 4,448 VDP ticks; a test ROM for the Hotbit and the turbo R first);
   - the R#19 values with R#23;
   - the map's rows as a RAM ring with rows from ROM;
   - the camera's vertical axis with the arcade's locks (spec_movement.md 2);
   - 16-bit world y, the sprites' clipping by the camera.
2. The lifts (maps 4, 6, 7), the shutters and platforms (objects $11, $1A).
3. Maps 2, 4, 3, 6, 7 in, with their tunes.
4. Each map's own palette:
   - stage 1's turns map 5's sky and map 6's olive walls grey (D's report);
   - the enemies' colours pinned or per-map conversions: the user's call on the look.
5. The new enemy types and the bosses, map by map; the bonus rounds; the ending; the texts between
   the rounds.


## 7. F4, the vertical scroll (2026-11-12 night)

**VRAM.** Sprite set 0's colours and attributes moved below its patterns (1EC00h, 1EE00h; R#5 DFh),
into page 3's lines 984-988 that no dump had ever seen written. Page 3's lines 1008-1023 are free:
the vertical maps' HUD strip is at 1012-1023 (one copy, `hud_va`, `hud_hi`, `hud_two`). Maps 1 and
5 keep the strip in pages 0 and 1 (lines 234-245) and their split unchanged.

**The map from the ROM.** tools/mkrom.py takes maps of any height (`--map`): the map's blob starts
with a row table (a word a row: its bank in the blob, its offset), then the rows, none across a
bank's end. `map_load` copies the row table into MAPRAM for maps 2-7, and `map_word`
(msx/scroll.asm) reads a cell from the ROM with 8000h restored, for the tiles (`issue_tile`) and
the ground (`gnd_probe`, `pg_cell`, any row of the map). Map 1 keeps its words in MAPRAM (its crates
and V9958 cells patch them). A second row per map, `st_tab2` (build/rom/stages2.inc): rows, flags
(bit 0: vertical), the view's first line under the camera (34; 48 where the camera keeps his feet
240 lines down: maps 3, 6, 7), L, RoboCop's and the camera's starts ($24FA, $248A), the camera's
last y.

**The split** (the vertical maps; `st_flags` bit 0):
- The play field's R#23 is the view's first map line & 255 (`top = cam_y - 256 + st_viewy`); the
  split shows the strip with R#2 = 7Fh (page 3) and R#23 = HUD_R23 (44: its line 244 on display
  line 200).
- Z80, both VDPs: the same timed routine as maps 1 and 5 (the display off over lines 200-202); its
  list is R#2, R#23, then V9938 R#18 0 and R#16 8, V9958 R#26 32 (page 3 of the pair under SP2) and
  R#27 0. The VBL leaves R#16 at 8 on the Z80 too.
- R800 (`isr8v_rom`): R#2 and R#23 cannot both land in line 199's blank ticks at an access every
  31 T-states, so line 200 is blank too (the display off in line 199, on again for line 201), and
  R#26/R#27 go through port 9Bh with R#17 set before the wait. An interrupt that came in vdp_issue's
  indirect writes finds R#17 put back (46 - its B). Measured on the FS-A1GT (T-states from the match
  of line 198; DLY8V 20): R#8 114-129 (limits 57-259), the display off 176-191 (38-266), R#2 257-270
  (after 228), R#23 320-334, the display on 444-458 (before line 201's latch, 494), the last colour
  940-954 (before 969).
- The VBL writes R#23 first (`iv_vert`, with the R#19s' offset `r19_adj` = R#23 - VIEW_Y that
  msx/sound.asm `arm_r19` adds), then the refill arms its R#19s, then an S#1 read takes a stray FH
  (robocop2's fix). After the split, R#19 is a line already passed under the strip's R#23 till the
  VBL arms the next (`x_pcm_split`, `pv_x`). On the V9938 no command runs at the VBL: the split's
  `cmd_stopg` keeps the gate shut till then (R#23 treated as R#18, the real V9938's rule).

**The camera's y** (msx/vscroll_far.asm, FAR2): player_camera's vertical axis, the anchor ay =
(cam_y + 256 - y) & 511 read as 9 bits signed; below L down by L - ay, above L' ($C0 in the air, L
on the ground) up; the pending within +-128; 6 px a tick. `cam_y` moves only while every row the view
would show is drawn (the step stays pending).

**The rows** (msx/vscroll_far.asm): the pages are rings of 16 map rows. `dr0`-`dr1` are the rows
every drawn column holds (the view's and one more each side); a column job draws them (`cj_first`,
`cj_base`). A row the view comes near is drawn by a row job, a tile a call while no column job runs:
on the V9958 into every ring column (cut to [cx - 1, cx + 17]); on the V9938 into the shown page,
then into the other once a build has copied it (a flip under it starts the row again). The V9938's
page build copies the whole page (240 x 256) on the vertical maps.

**The sprites:** `hide_y` (a hidden row's y) is the tick's R#23 + 216 (display line 217; 217 when
that is 216), HIDE_Y in maps 1 and 5; the enemies' rows are hidden off the play field's lines by
their 16-bit screen line (DR_SY, budget.asm); the bullets, his shots and the grenades by windows from
`v_eby` and `v_shy` (16 bits). Maps 1 and 5 keep their values (v_eby 283, v_shy 264).

**The lifts' logic** (msx/lift_far.asm, 2026-11-12): task_1B ported. The records by map come from
the 68000 program (tools/mapinfo.py: $19324's records, $196B6's checkpoint levels, $19466's
step-back levels -> build/rom/lifts.inc); FUN_19388's call-down (RoboCop under a raised lift within
31 px, 40 for a checkpointed one: down 4 px a tick, FUN_19446), FUN_193FA's checkpoints (map 7's long
lift), FUN_19472's grab (within 15 px of its x, 2 of its floor - 6), its stops (his y on the 8-px
grid there) and release (15 px off its x); RoboCop's ride in st_ground (FUN_17D14, FUN_18384: at
its top only down rides, at its bottom only up, between them up/down 2 px a tick and no walking;
his aim by the stick, $18174). Checked on map 4 (FS-A1GT): grabbed at its bottom, up to its top with
the camera following, off onto the y 608 stretch and on to the map's end.

**The lifts' picture, next.** $1955A draws them in sprites: map 4's a 32 x 16 platform (codes
$4CC-$4CD, palette 1), maps 6 and 7's a 32 x 80 cage (codes $4C4/$4C8 two cells tall, $4C2/$4C3,
palette 14): a frame (its top and bottom bars, 2-px posts, two cross bars), hollow inside. The look
is the user's call between:
- (A) drawn into the play field by the VDP: the arcade's pixels; its opaque parts (the bars, the
  posts: about 900 pixels, LMMM) drawn and the lines it leaves put back from the tiles, about 18
  commands and 13 ms of the VDP a move (both pages on the V9938); a move inside the shown picture
  tears unless it goes with the V9938's page flips or the VBL, which is more work;
- (B) hardware sprites: the arcade's pixels, but 10-14 sprites with RoboCop inside it (8 a line,
  32 in all): near an enemy some sprites drop;
- (C) sprites, simplified (one colour a line on the bars, about 10 sprites).
Maps 4, 6 and 7 enter the build with it. **The user chose A (2026-11-12).**
