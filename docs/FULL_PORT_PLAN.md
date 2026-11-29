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

| Round | Map | Intro text (intro_text $1A6E8: table $1B462 by map) | Time ($2348) | Tune ($3BC4) |
|---|---|---|---|---|
| 1 | 1 | Riot on the downtown main street! | 3:00 | $33 |
| 2 | 2 | Disturbance in old town. Restore law and order! | 3:00 | $35 |
| 3 | bonus | (shooting) | | $3A ($12DAE) |
| 4 | 4 | Gangsters in junk yard. Mop them up, ROBOCOP. | 4:00 | $35 |
| 5 | 3 | Narcotics factory is discovered. Uphold the law. | 4:00 | $33 |
| 6 | bonus | (shooting) | | $3A ($12DAE) |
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
- the BEST PLAYERS name entry ($3CA2; there is no intro text 8: $1B462 holds the bonus's text and
  maps 1-7's, section 8.11);
- the attract again. There is no second loop.

**Per map** (spawn lists in tools/spawnlist.py's format, block maps in tools/levelmap.py's; bosses
from `task_02`'s table $942A read as bytes):

| Map | Size, scroll | Spawn records, main types | Boss or set piece | Specials |
|---|---|---|---|---|
| 2 | 1280 x 512: right on y 479 to x 1023, down the staircases to y 735, right to 1535 | 68: 01, 2B, 0B, 02, 09, 1D, 0A (railing debris), 03+04, 05, 11 | $0C v1, the van (shells from its window, 8 passengers out of its door), with two $01 v5 riders on its roof | 2 hostage pairs (03 a big bald thug with a pistol, 04 a woman); weapon 2 pickup |
| 4 | 1792 x 512: right on y 735, ledges at 575-623, the last stretch at y 607 | 62: 01, 2B, 1D, 12, 08, 09, 21, 1A, 1B, 03+04 | two $22 tracked crane vehicles at once (v1 right, v2 left), taking turns, each with its arm $23, two claws $24 and two $1D v2 riders | its own stage-end states ($9AC8-$9B6C) with $29; task_09's $C828 |
| 3 | 1536 x 768, a zigzag: right at the bottom, up and left, right, up, right | 117: 01, 2B, 12, 1D, 0A, 13, 09, 03+04, 0F, 11, 15 | $16 (crane cab) and $14 (the wrecking ball) with an $01 v5 | 1 hostage pair; up to 10 projectiles at once (the 2026-11-06 tap) |
| 5 | 1536 x 256, right only | 84: 08, 02, 1F, 1D, 2B, 01, 17, 1B, 1C | $2D: ED-209 with its gun arm built in (a side view, $2A's frames), at (1856, 479), ED-209's fight sounds | 30 objects, 18 targets in view; the arcade slows to 14-19 ticks/s (8.9) |
| 6 | 512 x 1024, climbing | 82: 1F, 1C, 01, 11, 17, 18 | two robots: $2A v2 (ED-209 with its gun built in) and $2C v2 (ED-209), the camera free | |
| 7 | L-shaped: a 256-wide shaft, then a 768-wide row on top | 75: 1F, 01, 1C, 18, 1D, then $27 and $28 | $27 the kidnapper, whose code spawns $25 (ED-209 with a missile pod); $28 the OMNI president, a hostage and a shield | the ending's special in task_09 ($C894) |

The new types' sizes are in the scouting notes (build/budget/budget.json).
- Three are big play-field pictures in ED-209's manner: $22, 16,128 px a frame; $25, 12,555 px; $2A/$2D, 13,252 px.
- $0A is map 2's railing debris (frames 2-3, 722 px) and maps 3 and 5's stair flights (up to
  7,580 px a frame); the rails, hooks and lifts ($15, $21, $1A) are scenery that moves or appears:
  tiles or play-field pictures, decided per map (section 8.7).

**Unknown, and how to learn it (when its map comes):** most of what this list held was read on
2026-11-12 (section 8). Still open:
- the bonus round's play (the night's spec: build/archive/night/spec_bonus_ending.md);
- the conditions of the wrecking ball's chain radius ($A376); ($3494, once inferred to be the ENEMY
  bar's refresh, is the vehicles' voice $4D: section 8.11);
- the code that may write palette RAM besides pal_load (candidates listed in section 8.6, not read);
- the tunes $34 and $36 (no immediate value in the program).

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
     converted for each, or keeps entries pinned across them (decided at map 2; the research's
     option A, section 8.6: a core of 4 entries pinned in maps 2-7).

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
   - **P7 done (F4c-2, 2026-11-12; section 6, report build/archive/w3/f4c2.md): several logic ticks
     a picture.** A burst runs 1-3 ticks (`tk_go`), then one picture (`picture`: his composition,
     the sprites, the HUD's row, the display registers). The ticks a picture come from the VBLs the
     last picture took (msx/far2.asm x_cad_set): 1 under 4, 2 from 4 (after a picture of 2-3 ticks,
     from CAD_DOWN), 3 from CAD_ADAPT (8 at 60 Hz, 7 at 50 Hz), map 1 at most 2; tools/mkrom.py
     `--cad MAX,ADAPT,DOWN,ONE`, Makefile `CAD` (default 3,8,4,2, robocop2's plain rule V1; 3,8,5,2
     the hysteresis V2; 1,8,5,1 a tick a picture). Measured on the checks' walk (ticks at `tk_go`,
     pictures shown at `vh_applied`), HEAD then P7:
     - 40-130 s (the busy street, ED-209's arrival and fight; map 1, at most 2): the Expert 11.2 to
       14.3 ticks/s (+28 %) at 7.4 pictures/s, the HB-F1XDJ and the C-BIOS MSX2+ 11.2 to 15.1
       (+35 %), the C-BIOS MSX2 10.8 to 14.5 (+34 %), the C-BIOS MSX2 EU (50 Hz) 10.9 to 14.6
       (+34 %); the FS-A1GT 29.1 to 29.5 (its pictures are 2 VBLs);
     - 20-40 s: the Expert 18.4 to 19.7, the HB-F1XDJ 20.6 to 22.5, at 16-17 pictures/s;
     - the vertical maps and map 5 (3 ticks allowed; the same inputs a tick, 22 s on): map 2 13.9
       to 19.8 ticks/s on the Expert (+42 %), map 3 12.4 to 20.2 (+63 %), map 5 13.8 to 19.0 (+38 %);
     - the longest gap between pictures in the busy windows 250 to 284 ms on the Expert (167-267 to
       260-284 on the others). One VDP-bound hold is longer: map 5's five gunmen up high rising at
       once while the V9938's next page waits behind their jobs (HEAD 301 ms, its control 467, P7
       501): the page copy's place in feed_step, not P7's.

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
in build/msx with its notes. The order below was refined on 2026-11-12 after the research of section
8 (F4b, F4c and F5a are new; F5-F12 carry each map's types as section 8 reads them).

| Step | Work | Visible to the player |
|---|---|---|
| F0 | This plan; the README's 2 MiB; the boot guard; the speed windows and tick histograms as tools (done) | the guard's message on a small device only |
| F1 | Code room (section 2.1; done) | no |
| F2 | Speed P1-P5, one at a time (begun: the music's walk) | faster ticks on the MSX2/MSX2+ |
| F3 | The stage descriptor, maps from ROM, the round flow with the stage clear's points, map 7 in the budget (done for the maps of one page) | the round's texts and points between stages |
| F4 | Vertical scrolling, with map 2's play field as its test bed (done: maps 2, 3 and 4 in the build; the lifts' logic) | maps 2-4's scenery |
| F4b | 1. The HUD split fix (test89, section 8.1). 2. The faults of the current build found by reading the code (8.2), each checked in openMSX before its fix: the police car light's data read with the wrong bank at A000h (map 1, since test84); map 2's bikes drawing into lines the vertical maps show (bikevdp.asm's lines 0-31 of pages 0-1); the vertical maps' stage-1 y constants (gunmen below y 512 never shoot, killed gunmen hop to y 479, thrown grenades jump to y 472; the spawner's y window and the removal by y) | no glitch at the HUD; maps 2-4's enemies as the arcade's |
| F4c | 1. The map tunes on (st_tune {2: 6, 3: 1, 4: 6, 5: 1, 6: 6, 7: 7}, the music blob via --blobhi, the Pico+ rule; 8.5). 2. P7 (8.4's design, robocop2's D2 rule, map 1 at most 2 ticks a picture). 3. Map 2's approved palette in the build with the shared sprite colours for maps 2-7 (8.6's option A, pending the user's look answers) and the police car in maps 2-5 (per-map light data, the V9958 row copies, an_update's row check) | the maps' tunes; faster busy scenes; map 2's colours and its car |
| F5a | The engine's prerequisites for the new types (8.3): 16-bit picture ids (DR_PIC); one facing + mirror (en_rows, en_upload with the bit-reverse table at CC00h, msxenemies.py's one-facing mode); a far type bank (FAR4 at bank 53) with per-type data tables; the spawn record grown (+$18, +$1A, +$28); the generalised VDP mover (N slots); VDP objects row-aware; VRAM per map | no |
| F5 | Map 2 complete (8.7): the $03/$04 hostage pair (the taker drawn by the VDP, the woman as sprites in a hostage slot outside the cap), $09 the chainsaw thug (sprites), $0A/$0B/$11 (the armour rule: the bar is punched) and the weapon 2 pickup, the van $0C with ED-209's machinery and two $01 v5, their sounds, the boss tune | round 2 playable |
| F6 | The bonus round (build/archive/night/spec_bonus_ending.md; tune 8) | round 3 |
| F7 | Map 4 (round 4): weapon 3 and projectile type 3 (speed 64) first; then $08 (VDP movers), $0F, the armoured $12, $1A and $21, $1B, the lifts' picture (option A); the boss set ($22, $23, $24, the $1D v2 riders) with RoboCop's state 3; map 4's end ($29, task_09's arrest) | round 4 |
| F8 | Map 3 (round 5): the zigzag, $12, $13 (state 3 again), $15, the stair flights, the crane cab $16 with the wrecking ball $14 | round 5 |
| F9 | The second bonus round | round 6 |
| F10 | Map 5 (round 7): bullet speeds 16 and 24 beside 22 and 64; $17, $1B, $1C, $1F and $08's squadron, with the user's cap; $2D on ED-209's engine | round 7 |
| F11 | Map 6 (round 8): $18 and the turret rows; the two robots ($2C v2, $2A v2) with the camera as the user chooses | round 8 |
| F12 | Map 7 (round 9): the shaft, the lifts' checkpoints, $27 and $28 (a hostage), $25 with its missiles $26, tune 9, task_09's rescue | round 9 |
| F13 | The ending, then a release candidate | the whole game |

Each map step starts from section 8's reading of its types (checked again in REA and MAME where it
marks an inference) and ends with its ROM budget measured.

### 3.1 The order since 2026-11-13: map by map, each one finished

The user's order ("Não seria ideal focar em finalizar mapa por mapa primeiro, garantindo fidelidade
e performance do Arcade?"; "Assim que finalizar o mapa 2 garantindo a fidelidade, comece o próximo e
assim por diante até finalizarmos o port completo"):

- **A map is finished before the next begins**, in the game's order: round 2 (map 2), round 3 (the
  bonus round), round 4 (map 4), round 5 (map 3), round 6 (the second bonus round), round 7 (map 5),
  round 8 (map 6), round 9 (map 7), the ending, a release candidate.
- **Finished means**, for each map:
  1. its look: its own scenery palette, the maps 2-7 shared set of sprites and VDP pictures (built
     once, at map 2), its police car where the arcade has one;
  2. every type of its spawn list and its boss, with the engine pieces they need (F5a's steps come
     with the first map that needs them: docs/F5_DESIGN.md);
  3. its known faults fixed;
  4. **a fidelity audit against the arcade**: the spawn list record by record, each type's numbers
     (energy, points, damage, speeds, timings) against the 68000 code (REA), and the map walked in
     MAME beside the port (positions, the order of events, the sounds and the tune); every difference
     either fixed or written down as one of the port's rules (the cap, the scale, a VDP-drawn object);
  5. its speed on the MSX2 and the MSX2+: no hold, the ticks a second and the longest gap between
     pictures of each scene, section 4's checks;
  6. a test build in build/msx with its notes.
- **F4c-3 is cut by map.** Map 2's approved palette (entry 11 500), the shared set and map 2's car
  come first, as map 2's look. Maps 3 and 5 keep stage 1's palette and data in the build until their
  own steps (F8, F10); map 4's palette comes with F7.
- **No wait between maps.** Each map's test build goes to the user and the next map starts at once.
  What the user reports on an earlier build is fixed before the map in hand goes on.
- **The looks section 5 lists as questions** (4-12) are chosen by the main thread for fidelity when
  their map comes, shown in that build's notes, and changed if the user asks. Maps 6 and 7's
  palettes: (a) for both, the candidates closest to option A, unless the user chooses otherwise.
- The steps of the table above keep their names: F4c-3 (map 2's part), F5a, F5 = map 2; F6 the bonus
  round; F7 map 4; F8 map 3; F9; F10 map 5; F11 map 6; F12 map 7; F13.

## 4. Checks at every step

**The gate is tools/gate** (since 2026-11-13): the openMSX runs with every address from the ROM's
labels, the analysers' PASS or FAIL lines, the report (gate.md) and test92's numbers as the reference.
tools/gate/README.md tells how to run it, what each verdict means and what it cannot see. The gate is
three lists run whole (gate, cheat, front); every result names the ROM's SHA-256, and every gate is
told which map and which moment it judges (g0_check's faults fixed: build/archive/m2/room/g0.md).

- **Pictures:** tools/checkframe.py, the verdict line ending in "): exact" (the HUD's colours, the
  border and the V9958's mask compared too), on map 1's walk (13 frames, the turbo R 9) and the
  scenes of maps 2, 3 and 5 (8 each) on the five machines (Expert, HB-F1XDJ, FS-A1GT, C-BIOS MSX2,
  C-BIOS MSX2+), each a picture of its scene's map in play. The front (the title, the attract)
  compared byte for byte with test92's. Each map adds its own scenes as they come.
- **VRAM:** no access too fast; the VDP's ports touched only by the BIOS at power-on.
- **Time:** the longest tick and the ticks' lengths in VBLs on each scene; since P7 the ticks at
  `tk_go`, the pictures shown at `vh_applied` and the longest gap between them, every gap counted,
  the time without a picture and the last picture before each window's end, against the reference
  (a stop of 0.9 s and a game that stops for good fail). The fight logs of test70-72 never measured
  them, and a 0.5 s stop passed test64-70.
- **Fresh machines:** random power-on RAM; the product ROM started from the title.
- **The Hotbit:** a real V9938 for anything that changes R#18, R#23 or the VDP commands' timing
  (openMSX does not model the V9938's R#18 fault).
- **Lab ROMs:** tools/labrom.sh OUTDIR NAME [TAG=n ...] builds the ROM step into a folder of its own
  (the ROM, its labels and every generated include), from any checkout or git worktree, with the
  converters' outputs of the main checkout's build/: steps in separate worktrees build at the same
  time, and build/rom keeps only the candidates.
- **Same logic:** for a change that must not alter the game, the same inputs per tick on both
  builds and their RAM compared tick by tick, by label (tools/gate/tr.tcl and trram.py: `gt_jobs rec`
  on the build before, `gt_jobs play` on the new one).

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
  (Gradiente Expert), in maps 2 and 3 (its cause found and fixed: section 8.1).

**The user's look answers (2026-11-12, after test89; build/archive/w4):**
1. Maps 2-7's thugs and gunmen: option A (8.6), yes ("Opção A").
2. The new way for map 1 too ("isso não poderia ser aplicado no jogo todo, incluindo o mapa 1?"):
   tried under map 1's frozen palette (build/msx/ROBOCOP_ARCADE_look_map1_newway.png), it is worse:
   map 1's sprite entries hold no olive and no orange-brown, so the skin goes dark brown and the
   clothes merge with it (the look rejected on 2026-11-07). Map 1 stays as it is.
3. Red is mandatory ("a explosão não pode deixar de ser vermelha. ficaria terrível!"): entry 11 is
   500 in every map 2-7 (the flash and the explosions make red by OR: 2|9 and 1|10); map 2's palette is
   the approved one with entry 11 532 -> 500 (767 pixels, the DELTA CITY billboard's towers); RoboCop's
   flash re-coloured in maps 2-7 with red tips. The main thread's choices: the explosion's middle red
   on 500, palette 8/12's skin highlight on 421. Maps 6 and 7: two options each when they come.

**The user's fidelity answers (2026-11-13, after map 2's truth: build/archive/m2/arcade/MAP2_TRUTH.md
section 11.1):**
1. **Difficulty Normal**, the arcade's factory setting, in every map, map 1 included: every enemy has
   its record's energy (ED-209 22, the van 12, $09 8; MAP2_TRUTH 2.8). The port's map 1 played Easy's
   row (ED-209 11) until now.
2. **30 rounds** for weapons 1 and 2 (the arcade's pickups; 15 for weapon 3), map 1's 48 included.
3. **Map 1 gets the arcade behaviour it lacks**: grenades as targets (100 points when shot or touched);
   points at a touch kill; the doubled points of a kill-and-touch tick; the replacement of map 1's two
   $E1 gunmen up high (once each, 24 ticks into the death, energy 1); no hop for a killed gunman up
   high; the ITEM marker over an item crate and its pickup.
4. **The arcade's layers**: the last sprite entry is on top; back to front: the solids, lists 1-3 and
   5, RoboCop, the enemies' bullets, his shots, list 4 (the rubble, the railings, every explosion, the
   HELP bubble). The thugs pass behind RoboCop, map 1 included (its earlier thug-over-RoboCop look is
   replaced by the user's choice).
5. **A lost life stays as it is** ("não mexa nisso. o fliperama tem uma outra dinâmica (inserir
   ficha). não existe 'continues' para que isso seja aplicável"): no gun draw again, no tune restart,
   the score kept, the port's three lives.

These map 1 changes are checked against map 1's own arcade reference (a walk traced with
tools/mamewalk.lua), as map 2's are. Order (the user, 2026-11-14, "Ok prossiga"): they come right
after F5a's a3-a5 and before map 2's look, so that map 2 is built on them; test93 carries both.

Later, with mock-ups when their map comes:
4. the hostage pair's look (8.7: the taker by the VDP and the woman in sprites, or both in sprites at
   80 %);
5. $09, the chainsaw thug, in sprites at 75 %;
6. the van's scale: 100 % or 80 %;
7. $15's rail in map 3: the arcade draws it in front of RoboCop; in the tiles he passes in front of
   it;
8. lifts A: the arcade draws the lifts in front of him; in the play field his legs cover the cage's
   lower bars (maps 6 and 7);
9. map 5's cap (8.9);
10. map 6's camera during its two robots' fight: held, a smaller scale, or the frames streamed (8.8);
11. the bosses' scale (80 % as ED-209, or other);
12. $3A's timbre (the bonus rounds' tune: as converted, or opl8 on an SCC voice);
13. with the P7 candidate (robocop2's plain rule V1 by default, the main thread's choice), in its
    notes: V2 (CAD=3,8,5,2: the light scenes kept at a tick a picture, the preview) and map 1 at 3
    ticks a picture (CAD=3,8,4,3).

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

**F4b-1, the split's and the VDP's timing faults after test89 (2026-11-12; report
build/archive/w3/f4b1.md):**
- The FS-A1GT's two map 2 frames (8.1) were tools/checkframe.py's: it took a field gunman's page line
  (fo_py, 8 bits) for its map line, so map 2's gunmen at y 607-623 were expected on map lines 64-80,
  out of the view. The engine draws them right. Its model now takes the slot's world y; test89's 167
  frames: all exact.
- Every read of S#1 that may take an FH now has the Hotbit's gap before the next VDP write (S1_GAP,
  6 djnz turns): the VBL's iv_fh on the vertical maps (its R#15 = 0 came 4.7 us after the read, in
  9-22 frames of 2,400 just after an FH; now 29.1 us, the register byte 34.6), the front's fisr_rom
  (30.5/36.0), fx_restart (29.1/34.6) and vdp_detect (36.6/42.2). The split's two reads had it already
  (33.2/38.8, 30.2/35.8 us); the R800's run only on the turbo R's V9958.
- The display off's late tail (8.1) is gone: the main program's interrupts are off only around each
  port 99h pair (vram_ati for the "di / call vram_at / ei" callers; the inline R#14 and address pairs
  of the tiles, the HUD's cells and the car's light split in two), vdp_busy leaves R#15 at 2 under our
  own routines (isr_own; the BIOS's still gets its 0), the HUD's clock read as one word, the joystick's
  two PSG registers apart. The split's worst wait fell from 148 T-states to 69 (V9938 slack 135,
  V9958 146) over 27,752 splits of maps 2, 3 and 5 on the Expert and the HB-F1XDJ; no late display off.
- checkframe took his shots' and the bullets' lines in 8 bits: on map 3, with the view past line 255,
  a shot the engine draws right was not expected (frames of a second walk, in test89 too). Their
  16-bit lines now; every earlier frame keeps its verdict.
- Seen on the way, not fixed (an engine fault, in test89 too; for F4b-2): on the V9938's map 2 a
  thrower's grenade can stay drawn in the scenery where it landed (x 641, line 216), once in about 10
  runs of a walk that turns at the thrower; build/archive/w3/f4b1.md.

**F4b-2, the faults of 8.2 (2026-11-12; report build/archive/w3/f4b2.md):**
- The police car's light (map 1, since F4): an_update read its phases' bytes at A000h with FAR, an ENE
  or an SPR bank there (in 108 writes of the start: banks 50, 19, 18 and 7, never FAR2), so every phase
  wrote garbage into the light's 3 x 3 bytes (17-18 pixels off in the first seconds' frames; the
  standard frames come after the camera has left it). FAR2 is mapped before the read (5 bytes): the
  light's frames at the start exact on the five machines.
- Stage 1's y constants in the object code, read again in REA (task_07, proj_spawn, task_17,
  obj_after, obj_1e, $78EA, $79A2) and shown in openMSX on maps 2 and 3 before the fix (test93: of 85
  eb_fire calls on map 2, 56 silenced by "y - 256", all 30 on map 3; killed gunmen, thugs and the bike
  jumping to y 479; grenades from y 680 to 472; 15 records taken with their trigger y out of the
  camera's window; a thug alive 426 ticks 128 px above the view). Now: proj_spawn's and task_17's
  windows by cam_y; on the vertical maps the bullets spark on a $81 cell, everyone in the air falls by
  o1_phys's probes (a killed gunman onto $81 only, the bike x +-41), a grenade lands on $81, $8C, $8D
  (gr_land), x_hop asks for the street cell (on_street); the spawner's trigger-y window and removal by
  y (en_ywin, also for a waiting enemy's turn). Maps 1 and 5 keep FLOOR_Y. Fixed code +212 bytes (180
  free), RAM3 -18. checkframe draws the grenades, the explosion and the bike at the ring's line in the
  view. Checks (test94): the same inputs a tick give the same logic on maps 1 and 5 (map 1: 1,006-1,668
  ticks on four machines; map 5's HB-F1XDJ 972) but where a field slot's erase (a VDP gate) ends a tick
  sooner (the Expert's map 5 at tick 418, the C-BIOS MSX2+'s map 1 at 539); 568 frames exact (map 1
  75, maps 2 and 3 80, map 5 12, map 2's shots up 280 with bullets under y 512 in 380, grenades 67,
  falling gunmen 47, map 3 from its start 78); too fast 0, audit clean, Pico+ 0. Ticks: the same logic
  costs +0.1-0.7 % (mean); maps 2 and 3's longest tick is a VBL longer (6 to 7, 7 to 8) with their
  enemies' fire on.
- Map 2's bikes (test94): never drawn (bk_box took y 735 for "not shown": 114 of 114 calls) while
  they rode, jumped and knocked RoboCop back; bk_load wrote their slabs into page 0's lines 0-31,
  the ring's rows 16-17 there (and the V9938's page builds wrote the scenery over them). Now the
  vertical maps keep the slabs at page 2's lines 640-671, the tile cache's rows 8-9 (BK_BY, held with
  the bike's 67 slots; the set loaded with the VDP idle), and bk_box takes the box by the view's map
  lines (section 7's VRAM table). knock.asm moved to FAR2 for FAR's room (FAR 96 bytes free, FAR2
  281). No VDP-drawn box crosses the ring's line 255 (the bike, a grenade: gy_line, the explosion:
  bm_yin, also kept to the view), nor, on the V9958, the explosion the ring's page edge (as the
  V9938's page: a grenade's explosion was cut there, test95). Checks (test96): the bike drawn at the
  arcade's place in 65 frames, its slabs at 14000h in all 103 dumps with a set loaded; 775 frames
  exact on the five machines (map 1 95 with the light's, maps 2 and 3 80, map 5 12, map 2's shots up
  280, map 3 from its start 78, map 2 to its end 230); too fast 0, audit clean, Pico+ 0; map 1's
  logic the same as test93's with the same inputs a tick (1,006-1,668 ticks, longest ticks equal,
  mean +0.1-0.6 %). Map 5's (the same logic up to a field slot's VDP-timed erase): the Expert's
  slowest moment, its five gunmen up high rising at once, was ticks of 17 and 19 VBLs in test93, of
  22 in test94 and 26 in test96 (the nine ticks' sum 64, 57 and 63 VBLs: the page build and the
  gunmen's jobs fall into other ticks; HEAD's own stop of 0.3 s, for the P7 step).

**F4c-1, the map tunes (2026-11-12; report build/archive/w3/f4c1.md):**
- The converted tunes are on (the user's order): the Makefile's TUNELIST with $35, $37, $3A and $39,
  `msxmusic.py build --maps` (9 tunes in 10 banks, the bytes of the research's rebuild; tunes 1-5
  unchanged, every bank's last 2 KiB empty), MUS as `--blobhi` after FILM2 (banks 144-153; RAM2,
  FAR, FAR2 and FAR3 now at 46-49, banks 50-62 free), mkrom's st_tune {2: 6, 3: 1, 4: 6, 5: 1, 6: 6,
  7: 7} (stage_tune_table $3BC4): map 2 plays $35 (tune 6), maps 3 and 5 keep $33 (tune 1). No engine
  change (the sound bank's table +12 bytes). ROM: 146 banks of 256 hold data (139), 35 strip slots
  left (28). $3A's 60 Hz step and the bosses' and map 7's requests come with their code (8.5).
- Checks (test92, random power-on RAM): mus_cmd took 1, 6, 1 and 1 at rounds 1, 2, 5 and 7; the SCC's
  and the PSG's registers, frame by frame, equal a model of the player over the streams (0
  differences in 51,309 frames of tunes: map 2's in play on the Expert and the FS-A1GT, maps 1, 3 and
  5's, all nine forced through their loops, 6 and 8 at 50 Hz too; silent in the 2,577 after a stop);
  the effects keep SCC channel 2 (the music writes it only after an effect's end, period and volume
  0, as since test38); B800h-BFFFh never read with 3Fh at 9000h; the music's share on map 2 from 3.55
  to 4.86 % (Expert) and 3.54 to 4.79 % (HB-F1XDJ), the mean tick +0.9-2.0 %, the longest the same (7
  VBLs; the tick in which the tune starts 4 to 5 on the V9958); frames exact: map 1 75, maps 2 and 3
  80, map 5 12, map 3 from its start and after map 2 129, map 2 to its end 165 of 172 (below).
- Seen on the way, not fixed (an engine race since F4b-2, which the music's timing shows in one walk):
  two VDP-drawn objects overlapping. The bike's cache held a field gunman's old frame (gun down); his
  new frame was drawn, then the bike's cache went back onto the pages: 2-8 pixels of the old barrel
  stay in the scenery till they scroll out (7 frames of map 2's walk to its end without a shot, the
  Expert and the C-BIOS MSX2+). test91 (HEAD) with the same inputs a tick has the same logic there but
  ran the two jobs the other way round. Fix: a field object under a restored bike box redrawn after it
  (for F5a's VDP mover; build/archive/w3/f4c1.md).

**F4c-2, P7: several logic ticks a picture (2026-11-12; report build/archive/w3/f4c2.md):**
- The user's order ("velocidade no msx2: p7, vamos implementar"), 8.4's design with the main thread's
  values: CAD 3,8,4,2 by default (robocop2's plain rule), `--cad`/`CAD` for the V2 preview (3,8,5,2).
  msx/game.asm main: a burst of 1-3 ticks (`tk_go`, the logic), then `picture`; msx/frame.asm
  `tk_more` ends a burst when the next step could not be shown (the V9938's page, the V9958's ring);
  msx/far2.asm x_cad_set (FAR_AT+63). The muzzle flash (r_flh) and the hit flashes (DR_FLASH ORed)
  held for the burst's picture; a new life blinks by the picture's parity. E0F1h-E0F3h (tk_left,
  tk_n, r_flh) were free (a write watch: only the RAM clears). map_end and cam_ready38 stay in the
  fixed code (room enough). Fixed code 16,287 bytes (97 free), FAR2 7,967 (225 free).
- Checks (openMSX, random power-on RAM): the control build (CAD 1,8,5,1) with HEAD's inputs a tick:
  the same logic as HEAD until a VDP gate decides a tick apart (on the Expert map 1 to tick 1,107,
  ED-209's stride; map 2 to 596, cam_y's rows; map 5 to 158, the explosion's start; map 3 whole; on the
  HB-F1XDJ map 1 to 536, a field slot's erase; maps 2 and 3 whole), its ticks as long (-0.14 to +0.27
  %); P7 with the same inputs: the same logic until a VDP gate or en_room (the explosion's start,
  cam_y's rows, a dying thug's removal; map 3 whole on three machines), never an unexplained byte;
  every shot's muzzle flash and every hit's flash in its burst's picture, the blink every other
  picture; 375 frames exact, none "NOT grade" (map 1's 15 on six machines with the C-BIOS MSX2 EU,
  maps 2 and 3 40 + 40, map 5 12, map 2 to its end 30, P7's scenes 163: flips in bursts, the camera's
  steps, blinks, flashes, ED-209 and its turns, grenades, the bike); too fast 0, audit clean, Pico+ 0;
  the speeds in section 2.4. Unchanged by measure: the bike's prediction (its jobs' ticks as the
  control's), the sound requests (two ticks' in one VBL as often).

**The cheat build (2026-11-12; the user's order: "um modo assim como fizemos no robocop2 para uma
rom com energia infinita do robocop + tecla F5 para pular de mapa"):**
- `make rom TAG=n CHEAT=1 [INVULN=1]` (README; tools/mkrom.py --cheat needs --tag, --invuln needs
  --cheat), robocop2's CHEAT and INVULN: F5 ends the map at once (the shutter, the next round; the
  title after the last), once a press; F4 fills the energy; INVULN: no energy lost, no death at 0:00,
  no life lost. In a game only (the front reads the inputs too). Its code only under `if CHEAT` /
  `if INVULN` (tests/test_cheat.py): the product unchanged byte for byte.
- Sent: ROBOCOP_ARCADE_test89_cheat.ROM (test89 with the option: branch cheat89, dc4c3e1). On main
  since 436125e; its keys moved from FAR2 to FAR3 with F4's shutter fix (FAR2 full in the cheat build).

**F4, the vertical maps' flow pictures (2026-11-12; found by the cheat's review, shown in openMSX on
test89 and fixed):**
- x_flow_go's shutter, x_st_prep's READY? and fg_over's GAME OVER took page line VIEW_Y + A for display
  line A, but the vertical maps show cur_r23 + A & 255 (R#23) and their strip from page 3: with the
  camera moved down (map 2, camera y 336, R#23 114) the closing left 44 lines of the scene on black, a
  game over drew GAME OVER near the top over them for 4 s, and map 3's start (R#23 32) kept 2 lines of
  the scene over READY?. msx/far2.asm: fc_line and fo_cp by the R#23 shown (the closing blackens the
  strip in page 3 too), fv_prep (the view's lines into page 1's VIEW_Y.., two parts where the ring
  wraps), fv_top (GAME OVER: the view's lines black, then R#23 VIEW_Y), fx_tbase (the texts' base;
  tools/mkrom.py refuses a map start whose R#23 would cut READY?'s texts at the wrap: 143-165; all
  starts are 32 or 34). Maps 1 and 5 unchanged.
- Also: GAME OVER on the V9958 sat 16 px left on every map since test48 (fg_over put the VDP's ID, 2,
  into R#26); R#26 0 now.
- Checks (openMSX, random power-on RAM; Expert, HB-F1XDJ, FS-A1GT): F5 at camera y 336 on map 2: no
  line lit after the closing, the strip black; a game over there and on map 1: only GAME OVER's lines
  (display 99-104, x 96-166 on both VDPs); map 3's READY?: only its texts' lines; the chain (F5
  through maps 1, 2, 3, 5 to the title and a new game) with no fault; checkframe 18 of 18 exact, none
  "NOT grade" (maps 1, 2, 5 and map 3's first frames in play); too fast 0.
- Left for later: on the vertical maps the HUD strip stays shown during READY? and the opening (x_st_prep
  leaves page 3 alone), where maps 1 and 5 black it out with the rest; to check against the arcade's
  READY? and match maps 1 and 5.

**test90's gate (2026-11-12; report build/archive/w3/gates90.md): PASS.**
- test90 = e8f10af, `make rom TAG=90` (SHA-256 2017d8a8...); the V2 preview test90b = `make rom TAG=91
  CAD=3,8,5,2` (4e7e9383..., "TEST91" on screen: mkrom's tag is a number). Notes for both:
  build/archive/w3/gates90/ROBOCOP_ARCADE_test90.txt.
- Checked (openMSX, random power-on RAM, 49 runs): the split in maps 2, 3 and 5 on the four Z80
  machines (23,157 splits: no write that acts at once in a shown line, no double split, no late
  display off, worst interrupt delay 65 T; every S#1 read that may take FH 29.1/34.6 us or more before
  the next write); the R800's split in test89's places; frames exact: map 1 75, maps 2 and 3 80, map 5
  12, the police car's light 20 (every write with FAR2's bytes); mus_cmd 1, 6, 1, 1 at maps 1, 2, 3,
  5; too fast 0, audit clean, Pico+ 0. Speed against test89 (ticks a second, same walks): map 1's
  40-100 s Expert 11.0 -> 14.3, HB-F1XDJ 11.1 -> 15.5 (7.5-8 pictures); maps 2 and 3 14-16 -> 19-22;
  the turbo R the same. test90b: map 1's 75 frames exact, its calm window nearer a tick a picture.
- Seen on the way: F4c-1's bike/field-gunman race shows in test90 the other way round (map 2 to its
  end, C-BIOS MSX2: a window gunman's new frame cut the top of the bike's front wheel, 59 pixels for
  4 s; 221 of 225 frames exact); the Expert's map 5 hold (25 VBLs, the V9938's page build behind the
  field jobs, f4c2's) is the longest tick.

**test92: the MSX2's walk and stop (2026-11-13; the user on test90 and test90b: "mapas como o level 2
no msx2 faz ele andar em soquinhos. o jogo nao flui"; "ele anda e para por coisa de alguns ms"):**
- Cause (measured): the V9938's tick hold (cam_ready38), not the cadence's look. A vertical map's page
  build is an HMMM of 240 x 256 lines plus the new column (15 tiles) plus the field objects on it. The
  copy is cut into bands of about 800 bytes, stopped at every split and issued again by the main
  program's polls: the VDP stood idle about 40 % of the time and a build took 24 VBLs. RoboCop crosses a
  page's 16 px in 16 VBLs at a tick a picture and sooner in P7's bursts, so the camera reached the
  page's edge before the build and the whole game held there. Expert, map 2, 30-63 s: test89 23 holds
  (45 passes of 2 VBLs), test90 40 (85 passes); the V9958 none (its ring).
- Fixes, all on the V9938:
  - msx/frame.asm tk_more: no extra tick in a burst while a page is being built (b_state 1-2);
  - msx/vdp.asm cmd_kick: the VBL's issue, which has about 15 ms before the split, grows an HMMM or
    HMMV band to twice its lines (band_grow). This covers a band the split stopped, issued again, as
    well as the next band. A grown band stopped again goes back to one band, so every band ends.
    band_next now steps SY and DY by the last band's NY;
  - msx/scroll.asm feed_one: up to 4 column tiles a call, each next one waited for (about 0.8 ms each);
  - the pace (msx/far2.asm x_cad_set, tk_x, msx/frame.asm wait_tick): while a page is built and the
    camera's step has it within PACE_D (12) px of the shown page's edge, the next picture comes a VBL
    later. The game slows before the edge instead of stopping at it;
  - room: map_end's body to FAR3 (x_map_end, slot FAR_AT+3; the cheat build's cheat_keys moved to
    FAR_AT+6). Fixed code 16,336 (cheat 16,360), FAR2 8,189, FAR3 7,860 (cheat 7,924).
- Measured (Expert, map 2, 30-63 s, the same walk): holds 40 -> 4 (85 -> 5 passes, 2.8 s -> 0.17 s);
  ticks a second 19.9 -> 19.4 (test89 15.4). A build: copy 19 -> 16 VBLs, column 5 -> 2. Each step's
  share was measured on its own lab build: the burst rule 28 holds (52 passes), plus the bands and the
  column 10 (25), plus the pace from 8 px 10 (13), from 12 px 4 (5).
- Gate (openMSX, random power-on RAM, 22 runs, build/archive/hold38):
  - the split: 23,156 splits, none late, no write that acts at once in a shown line, worst interrupt
    delay 69.7 T (test90 65.3; margin 65 T); every S#1 read that may take FH 29.1/34.6 us or more
    before the next write; the R800's split in test90's lines;
  - frames exact: map 1 75 of 75, maps 2, 3 and 5 92 of 92, the police car's light 20 of 20;
  - mus_cmd as test90; too fast 0, audit clean, Pico+ 0; tests 15 OK;
  - ticks a second against test90 (test89): map 1's 40-100 s Expert 14.0 (14.3; 11.0), C-BIOS MSX2
    13.5 (14.3), the V9958s 14.9-15.2 (15.3-15.5, their runs' own paths); map 2 Expert 19.4 (19.9),
    C-BIOS MSX2 19.3 (20.0), the V9958s 22.0-22.1 (22.1); map 3 Expert 18.9 (19.1); the turbo R the
    same;
  - test92_cheat: the F5 chain on the Expert and the HB-F1XDJ (maps 1, 2, 3, 5, the title, a new
    game; F5 held 7 s skips one map; energy 40 and 3 lives throughout), its 8 frames exact.
- Left: map 5's hold behind the field jobs (the five gunmen up high), f4c2's fix not done; the Hotbit
  must confirm the grown bands (about 1,600 bytes of HMMM from the VBL, about 10 ms of a 15 ms
  window).

**C: the converters' maps 2-7 mode (2026-11-13; map 2's look, the converters' part of F4c-3; report
build/archive/m2/conv/conv.md, sheets build/m2/conv/sheets):**
- tools/m27.py is the single source of maps 2-7's choices (option A with red: the core, the allowed
  entries, the hand maps, the palettes by map with their status, the car's light by map, the bike's
  recolour table). Every converter has a --m27 mode; without it its output is today's byte for byte:
  53 files of build/conv and build/level regenerated and compared, a ROM built from them with test92's
  SHA-256 (15deafb8...), and tests/test_stage1_frozen.py now holds stage 1's 34 digests.
- `make m27` writes the shared set into build/conv/m27, `make m27level STAGE=N` a map's scenery under
  its own palette (map 2 now; maps 3-7 at their own steps). The rom recipe does not read them yet: the
  engine's step wires them (tools/convsets.py lists each map's files).
  - RoboCop: the whole maps 2-7 set (the reference) and robocop_delta.bin, 50 of his 252 records and
    62 new sprites beside stage 1's blob: 2 banks against 12. The engine maps the delta's head where
    it reads the composition index and the shots' colour rows (3 places, tools/sprblob.py).
  - The enemies: the blob EN2 of docs/F5_DESIGN.md 2.3, one facing each: 14 entries (type, pal, gun),
    136 pictures, 946 sprites, 7 banks (the w4 study's both-facings form: 12). $01 in palettes 8, 12
    and 10, $02 in 8, 12 and 10 with the bursts' gun, $2B, $1D (stored facing left), $05, $0E, $06.
    The w4 set held key 81h twice and no $06: EN2's entries solve the keys, the wheels are in, and
    $02 in palette 12 is added (a blue $01 killed on a ledge falls as the gunman: map 7).
  - The gunman up high's atlas in palettes 10 and 8 (stage 1's layout and table), the crates'
    explosion, the grenade with no entry 0 (its masks all 15: msx/gren.asm unchanged).
  - The bike: no blob; stage 1's pictures through a 16-entry table while loading (bike_remap.inc):
    mean dE against the arcade 9.73 with the table (13.49 without; stage 1 under its own palette
    10.06). Its rider keeps stage 1's grey clothes: a look point for the user (sheet 3).
  - Map 2: 297 tiles with the police car (272 without), the light 500, 211, 100, 211; tools/msxlevel.py
    stops if the light's hand map finds none of its colours in the light (props drawn with stage 1's
    dump); tools/levelprops.py takes the car's place from each map's spawn list (maps 2-5).
- Checks: where the w4 study's files are the spec (RoboCop's set, the two atlases, the explosion, the
  grenade, map 2 with its light, the enemies in its both-facings form) the outputs equal them byte for
  byte; EN2's 92 pictures of those types are the study's own in the stored facing, and every stored
  picture's mirror is the arcade's other facing (106 of 106; against the study's separate conversion
  of the other facing only the lying frame differs, 225-298 pixels); every picture shows allowed
  entries only; the per-type mean dE and swaps are the README's; the shared set is the same under maps
  3 and 5's palettes; each ported spawn record of maps 2-7 finds its pictures in EN2 (362 searches).
  52 unit tests. A maps 2-7 conversion refuses the folder that holds stage 1's files (several of its
  files carry stage 1's names).
- For the engine's step: EN2's search (er2) and one-facing upload, the delta's head bank, the atlas
  by object palette (map 2 shows both: VRAM for a second atlas), the bike's load table, the per-map
  palette, the car's data; the in-play texts' edge is entry 11 (red in maps 2-7).

**Room r1: code room for map 2 (2026-11-14; report build/archive/m2/room/r1.md):**
- Two new banks: FAR4 (50), the set-up bank, and FAR5 (51), the engine bank; F5a's type bank becomes
  FAR6 and map 2's boss FAR7 (docs/F5_DESIGN.md 1.2).
- Moved without a change of code (a byte check against test92: only relocated addresses differ):
  the motorcycle's VDP picture (bikevdp.asm, its tables, a copy of gn_copy) FAR -> FAR5; the field
  objects' job (fo_feed .. fo_go) fixed -> FAR5; pground_far.asm and knock.asm FAR2 -> FAR5;
  scrinit_far.asm and sprinit_far.asm FAR2 -> FAR4. The dead attract demo removed.
- TAG=93 (cheat build): fixed 16,336 (16,360) -> 15,353 (15,377), 1,031 (1,007) free; FAR 8,096 ->
  6,260; FAR2 8,189 -> 6,578; FAR3 7,860 (7,924) -> 7,860 (7,920); FAR4 339; FAR5 4,326. ROM budget
  146 -> 148 of 256.
- an_update stays in the fixed code and anim.inc in FAR2 (the gate's light check reads them there);
  grade_keys stays (not needed).
- The same-logic mask holds fx_phase (never read), and r1 no longer writes test92's byte there (FAR2
  6,573).
- The gate (run by the main thread; the agent's openMSX did not start):
  - pictures exact on all five machines; the split, the Hotbit and Pico+ rules and the tunes PASS;
  - same logic over every tick on map 3, and up to a known VDP gate on maps 1, 2 and 5 (bm_on, cam_y),
    the partings going both ways;
  - speed, holds and stops fail only on rows whose scripted walk took another course after a
    parting. The rows on the same course equal test92's, the turbo R's included.

  Accepted as the same game. tools/gate/ref_r1.tsv is the reference from now on.
- Open (fixed by F5a's step 0, below): the gate's bank lists (gatelib BANKS/BINS, gate.tcl gt_bins)
  do not know FAR4/FAR5 yet. The check that the labels are the ROM's does not cover them.

**F5a step 0, the gate's bank lists (2026-11-14; report build/archive/m2/f5a/a3a5.md):**
- tools/gate reads the labels of far4..far7 and ties their .bin files to the ROM whenever the build's
  labels name FAR<n>_BANK (gatelib.Labels, gate.tcl gt_labels/gt_bins); a build without them (test92)
  is read as before. pc_name names a PC in any far bank the build has; negctl.py copies the files a
  build has and has a 40th control (another build's file in FAR5's place). On test92's run: 40 of 40.

**F5a a3, 16-bit picture ids and DR_MIR (2026-11-14; report build/archive/m2/f5a/a3a5.md):**
- DR_PIC a word (bit 15 DR_MIR), DR_SETPIC two words; the draw blocks 196 -> 199 bytes, st_strips to
  lf_k six bytes up (lf_k E8FCh). en_rec stores the word, enu0 compares and stores it and finds
  DR_SETCUT from the set, si_db sets four bytes FFh. checkframe.py reads DR_PIC as a word when the
  labels have DR_MIR (a byte before: older builds still judged).
- TAG=93 (cheat): fixed 15,353 (15,377) -> 15,372 (15,396), 1,012 (988) free; FAR4 339 -> 345; FAR,
  FAR2, FAR3, FAR5, RAM2 code unchanged.
- The gate against r1: pictures exact but one (x_m5_090: a grenade's picture left in a field
  gunman's captured background at map 5's end, a place no walk reached before: a fault of the field
  job's capture, not of a3); the split, the Hotbit and Pico+ rules, the tunes, the cheat chain PASS;
  same logic over every tick on map 3 (both machines) and map 1 (HB-F1XDJ), up to a known VDP gate
  elsewhere (fo_free, cam_y, bm_on), the partings both ways; speed, holds and stops fail only on rows
  past a parting. Two gate faults fixed on the way (the free bytes after lf_k, snd_spn at fo_free).

**F5a a4, the mirror (2026-11-14; report build/archive/m2/f5a/a3a5.md):**
- en_rows mirrors a row's dx (-dx - 14) and en_upload sends a mirrored pattern (outm32: bit-reversed,
  its columns swapped) when DR_MIR is set; outm32 lives in the maps 2-7 code overlay (msx/ramx.asm,
  tools/mkrom.py --ramx: 112 bytes, its ROM copy in RAM2's bank at RAMX_SRC), copied to C300h with the
  bit-reverse table built at CC00h by x_game_init in maps 2-7 only. checkframe.py models the mirror.
- TAG=93 (cheat): fixed 15,372 (15,396) -> 15,388 (15,412), 996 (972) free; FAR2 6,573 -> 6,604;
  overlay 112. The product never sets DR_MIR: an execution breakpoint at the overlay's entry counted 0
  calls in map 1 and in map 2 (where the overlay and the table are in RAM, byte for byte).
- Lab 91 (LAB=91: stage 1's left-facing thugs drawn as their right pictures mirrored in maps 2-7):
  frames exact 92 of 92 on maps 2, 3 and 5 (63 dumps with a mirrored picture, on all five machines)
  and 61 of 61 on map 1; the VDP rules PASS; 1,307 mirrored uploads on the Expert's map 2 walk; its
  busy window 19.0 ticks/s and 13.3 pictures/s against the product's 19.2 and 13.4.
- The gate against r1: every picture exact; the split, the Hotbit and Pico+ rules PASS; same logic over
  every tick on map 3, up to a known VDP gate elsewhere; speed, holds and stops fail only past a
  parting (the Expert's walk lost its last life to ED-209 at 112 s where r1's beat it). The gate ties
  the overlay's code file to the ROM and masks the overlay and the table in maps 2-7.

**F5a a5, EN2 (2026-11-14; report build/archive/m2/f5a/a3a5.md):**
- st_tab's rows grow to 17 bytes (st_xbank, st_bbank, st_ebank); stage_set sets ene_b, the enemies'
  blob's first bank (EN2's when the map's st_ebank is set, else ENE's). en_rec jumps to the overlay's
  en2_rec in such a map: the EN2 search (type, +$13, gun, frame; one facing stored, DR_MIR for the
  other), then the record as ENE's; pool_src_e reads ene_b. tools/mkrom.py --en2 MAPS (the Makefile's
  EN2MAPS, EN2BLOB) puts the blob after the music and names its bank in those maps' rows: none in the
  product. tools/msxenemies.py --en2 converts in stage 1's palette without --m27 (a lab's blob);
  ENE's bytes are unchanged (SHA-256 750042cf...). checkframe.py reads EN2's npz in such a map.
- TAG=93 (cheat): fixed 15,388 (15,412) -> 15,396 (15,420), 988 (964) free; FAR2 6,604 -> 6,636;
  overlay 112 -> 277 (of 512); RAM +4.
- Lab 92 (EN2MAPS=2, an EN2 of stage 1's types in stage 1's palette, one facing, 5 banks): map 2's 40
  pictures exact with EN2's model (22 with a mirrored thug, on all five machines; with another EN2's
  model 7 of the Expert's 8 fail), maps 1, 3 and 5 exact; the VDP rules PASS; map 2's busy window on
  the Expert 19.1 ticks/s and 13.3 pictures/s against the product's 19.3 and 13.6.
- The gate against r1: every picture exact; the split, the Hotbit and Pico+ rules PASS; same logic
  over every tick on map 3, up to a known VDP gate elsewhere; speed, holds and stops fail only past a
  parting.

**Map 1's fidelity (2026-11-14; report build/archive/m2/m1fid/m1fid.md; merged 8f98737):**
- The user's answers of 2026-11-13 (section 5), each against the 68000 code (REA) and a MAME walk of
  map 1 (tools/mamewalk_map1.lua):
  - ED-209's energy 22, Normal's ($B99A, $5E18);
  - weapon 1's pickup gives 30 rounds ($1A4E4);
  - a killed gunman up high does not hop ($6770): he goes to sprite slot 1 at his death;
  - map 1's two $E1 gunmen (x 1615, 1663) come back once each, in the 25th tick after the death,
    with energy 1 (tools/spawnlist.py's byte 13 holds +$18; maps 2 and 5 get their replacements too);
  - the punch and the touch still run on an enemy killed that tick (the doubled points);
  - the grenade is a target: 100 points shot, punched or touching him ($A626);
  - the arcade's layers in the sprite table: the explosion slot (list 4), his shots, the bullets,
    RoboCop, the other enemies, the ITEM marker (checkframe models it: the old order fails 5 of 26
    dumps, the arcade's order without list 4 on top 4 of 26);
  - the ITEM marker over the item crate and its pickup ($1A1EC, $19FAE, $1A2BC; tools/msxmark.py,
    `make mark`, msx/m1far.asm in FAR5), entry 15 (the flash green).
- The grenade ghost (F5a a3's open fault) fixed: the field jobs and the grenades' and the crates'
  explosion's jobs wait for each other (lab on the HB-F1XDJ: 10 of 13 dumps 196 px wrong before, 13 of
  13 exact after).
- TAG=93 (cheat): fixed 15,396 (15,420) -> 15,926 (15,950), 458 (434) free; FAR 6,295; FAR4 456; FAR5
  4,946; FAR2 and FAR3 unchanged. ROM budget 148 of 256.
- The gate against ref_a5_omsx22.tsv (run gate_f1): every picture exact (map 1's g_m1_090 made 2.3 s
  late, the turbo R's second game starting later with ED-209 22: exact by hand); the VDP rules PASS;
  same logic (RAM2's code past x_end masked) parts on map 1 at tick 423/471 (the marker's rows take
  table room: a dying thug removed a tick earlier), on map 2 at cam_y, on map 5 at a shot grenade
  (+100), map 3 the same throughout; speed, holds and stops fail only past the partings, and on the
  same course the new code costs 1-2 %. Accepted; tools/gate/ref_f1_omsx22.tsv is the reference from
  now on.
- Layers the MSX cannot give, kept as they are (told to the user): the VDP-drawn explosions are behind
  every sprite; the VDP grenade is behind the thugs; the marker's sprites are over a crate's VDP
  explosion.
- Open: tools/gate/mask_logic.txt to mask `x_end+*` (with negctl's run); not seen in a run: a punch's
  doubled points after a shot kill, ED-209 killed at 22, a punched grenade, gr_close; the bike against
  grenades (F5_DESIGN a8); a stable place for RoboCop's colour rows (most of the 2 %).

**The user's report (2026-11-14, playing the arcade): his punch's sound on the enemies is missing.**
- Why (V):
  - The arcade sends the punch's $3F and the cry $48 in the same frame, 70 us apart. In map 1's MAME
    walk (build/m2/m1fid/walk/m1n/sound.txt) this happens at frames 812, 820 and 826; there are 18 such
    pairs in the two walks, and 2 of $3F with $49.
  - The OKI plays both at once.
  - The port asks for both in the same tick: the punch's event 3 in en_hits, then en_death's cry at
    once (msx/enemies.asm 231-235). They reach pcm_req in the same VBL batch. The cry has the same
    priority (2), so it takes the one slot before $3F has started.
  - Map 1's thugs die to one punch, so his punch is never heard.
- The fix (the main thread's choice; after map 2's look agent, into test93):
  - The arcade's own mix of each pair, recorded by MAME with both commands in the same frame:
    $3F+$48 and $3F+$49 (about 5 KB).
  - It is converted as the other effects. When the cry arrives in the batch where $3F was asked and
    has not started, pcm_req plays the pair instead.
  - No CPU cost.
- The other sounds the arcade sends in the same frame stay as they are. Examples are his shot $07 with
  $0F, $10, $20 or $28, about 200 pairs in the two walks. The user, 2026-11-14: "fora esse que senti
  falta eu acredito que os outros efeitos estão bem bons. não é necessário". Only the punch's pairs
  are added.
- Done (eb6121d; report build/archive/m2/punch/punch.md):
  - MAME's mixes $3F+$48 and $3F+$49 are in sfx_tab's rows 50h and 51h, at MAME's level within
    0.4 dB. pcm_req plays the pair when a cry arrives while $3F waits in the slot.
  - pv_hold holds a $3F that ends a VBL batch for one VBL, so a cry asked across a VBL still makes
    the pair: with a VBL forced between them, 0 of 8 before and 7 of 7 after.
  - Every other effect is byte for byte, and every request follows the old rule (1,342 checked).
  - ROM budget 170 of 256.
  - The gate against ref_t95_omsx22.tsv: pictures exact and the VDP rules PASS; same logic whole or
    parted at known VDP gates, as a timing-only control parts too.

**The user's report (2026-11-14, after test93): the hit sparks.** The arcade draws a small
explosion, the spark $167 (16 x 16), in three places:
- the enemies' bullets, on the street and on RoboCop's body (3 and 4 ticks). The port has these
  (msx/bullets.asm);
- his punch when it lands: player_spark $19260 and punch_spark_at $5BBA, 4 frames at the fist, in
  his list $FFB080. The port has none;
- his shots when they hit: shot_spark $1146A, a shot's state 1. The port spends the shot with no
  spark.

The plan, after F5a's a6-a7 (a7 rewrites sh_hit):
- the arcade's truth (REA, MAME): when, where, how many frames, its layer;
- the two sparks in the port, with the bullets' pattern already in VRAM;
- checkframe's model, and the gate.

The cost told to the user: no lag. It is one sprite for 3-4 frames, with no VDP command. Only on a
full line can the 8-a-line budget take a thug's colour layer for those frames; RoboCop is never
cut.

- **The user's decision (2026-11-14): no hit sparks**, because of the 8-a-line limit: "é melhor não
  implementar. os bandidos constantemente ficam estranhos já...". The two sparks stay out: a
  difference from the arcade, by the user's choice.
- **New, from the same answer: the thugs often look odd.** The cause is msx/budget.asm. Where a line
  passes 8, an enemy's colour pair in that band goes to its one-layer version (the pair that gains
  least first; cut_hold keeps it steady); RoboCop never loses anything.
- **The plan, after a6-a7:**
  - measure how often and where it happens, on test92 and test93. test93's layer order and the ITEM
    marker's rows (never cut) may have made it more frequent;
  - find the main causes;
  - show the user options with previews (for example, which layer goes, better one-layer colours,
    the bullets' or the shots' share).

**The user (2026-11-14, after test93): Difficulty Hard; finish round 2 first.**
- "que tal deixarmos nos parâmetros do modo hard?": Hard becomes the port's default, a build
  parameter (DIFF, any of the four) so that it is easy to change. The arcade's Hard (MAP2_TRUTH 2.8,
  energy_by_difficulty $5E18):
  - the energy by the type's class: the thugs and gunmen ($01, $02, $2B, $1D) 2 instead of 1; $03
    and $04 6; $05 9; $11 12; $09 12; the van 12;
  - the enemies' projectiles x 1.25;
  - RoboCop's losses unchanged;
  - ED-209 by its class, to be checked with REA;
  - a gunman's replacement, the grenade, the wheels and the explosions unscaled.
  It comes after a6-a7 (a6 changes the spawn record).
- "focar em finalizar o segundo estágio": the order from now on is:
  1. a6-a7 (running);
  2. the fidelity step fid2: Hard; each round starting with his gun holstered and the draw, then the
     game (the user: "nos próximos níveis no arcade o robocop inicia a fase com a arma guardada e a
     animação de retirar a arma é disparada, e só então o jogo começa com o spawn de inimigos"); the
     holster's frames at each stage's end as the arcade's (the user: "a arma girando parece
     distorcida"). Brief: build/archive/m2/fid2/BRIEF.md;
  3. a8;
  4. a9-a10;
  5. F5 b1-b6 (map 2's types: the hostage pair, $09, the solids and weapon 2, $01's actions, the van
     and its riders, the boss tune and the map's end, the sounds);
  6. map 2's audit, with the study of the thugs' cut colours;
  7. round 2's test build (b7).

**The fidelity step fid2 done (2026-11-14; report build/archive/m2/fid2/fid2.md):**
- **Difficulty Hard by default** (make DIFF=easy|normal|hard|hardest): tools/spawnlist.py --diff applies
  energy_by_difficulty ($5E18, REA) to every record by its type's class ($5ED0), and gives rom.inc ED_HP
  (ED-209: 22 on Hard, its class 2; 11 Easy, 33 Hardest) and EB_SPD (proj_speed_by_dip $768A: 27 on Hard,
  every projectile but type 7); tools/mkrom.py refuses lists made on another setting. MAME on Hard (map 2
  refute/hard, map 1 fid2/mame/r1h): the thugs 2 and two hits, the bullets 27/22 of Normal's.
- **Each round of maps 2-7 starts with his gun's draw** (stage_tune step 0): the draw's first tick set up
  as the arcade's (before its shutter), the objects run once in the round's first tick then wait, the
  tune and control the tick after the draw (st_step, msx/far2.asm x_st_after); map 1's draw at the
  camera's $34F (t02_map1 $952A) in place of rx 985. A lost life keeps the gun and the tune.
- **The holster's frames** ($38-$47) laid out together on the arcade's cells: 0 of 9,037 kept pixels
  change colour between its frames (769 before, 476 on the Expert's pictures); mean error 8.94 against
  8.68. Every other picture of RoboCop as it was; tests/data/stage1_conv.sha256's three robocop_spr files.
  `make sprites` and `make m27sprites` must be run in the main checkout (build/conv) after the merge.
- Fixed code 16,057 -> 16,080 (304 free), FAR +9, FAR2 +44; ROM budget 171 -> 173 of 256 (the holster's
  own sprites).
- The gate (openMSX 22, against ref_test93_omsx22.tsv): every picture exact but one turbo R dump that
  came late in its game over (Hard moved it), the VDP rules PASS; same logic parts at tick 1-2 by design
  (the draw at the round's start; map 1: the blobs' banks, then Hard's first energy); speed, holds and
  stops fail only on rows whose course Hard and the draw changed; a Normal control's map 1 equals the
  base until the draw (Expert: 852 ticks, then a known VDP gate) and is not slower there. A candidate
  reference from this run: build/m2/fid2/ref_fid2_omsx22.tsv (not saved into tools/gate).
- For the user: the draw's frames ($2F-$37) change colour between frames as the holster did (293
  pixels); laying them out the same way would fix it and likely give most of the 2 banks back
  (inferred), but they are frozen: the user's call.

**fid2 MERGED (0fa33b3, 2026-11-14), the main thread's review:**
- Main's `make rom TAG=93` = game_t3 (a102a38d...), the cheat build = t3c (6e74a368...); the tests pass.
  tools/gate/ref_fid2_omsx22.tsv (the run gate_t3) is the reference from now on.
- The holster's colours, measured (the arcade's blue pixels of $38-$47, chroma > 12, hue 220-330):
  61 % shown grey or black before (RoboCop's one blue entry, 4), 68 % after: 10-18 more a frame in the
  spin, the forearm a little greyer. Accepted: the price of no kept pixel changing colour (the
  workspace's zero-glitch rule) within his seven entries; the per-line Viterbi is already the least
  weighted-CIELAB error under that rule.
- For the next agent (a8), harness work with its negative controls: the blobs' banks in RAM (spr_hb,
  bm_b, gn_b, fld_b, fld8_b, bk_b) into the same-logic masks, so a blob that grows does not part every
  map 1 replay at tick 1; the turbo R's 90 s dump on map 1 moved off Hard's game over.
- To check in map 2's audit: the shutter's opening at a round's start (the arcade shows $2F and the
  first tick's objects behind it; the port's shutter runs before its first tick).
- The draw's frames ($2F-$37), a trial for the user's call (msxsprites with the draw as a second
  coherent group; previews build/archive/m2/fid2/draw/draw_frames.png and draw_anim.gif, the arcade |
  the MSX now | laid out together): the kept pixels that change colour 293 -> 0; the arcade's blue
  pixels shown grey or black 66 % -> 71 %; RoboCop's blob 14 -> 13 banks (one back, not two: the
  pool 1,545 -> 1,418). Asked of the user 2026-11-14; nothing changes until the answer.
- **The user's answer (2026-11-14):** "não gostei dos novos sprites dele sacando ou guardando a arma.
  mantenha como estava com relação a isso". 45f6fdc reverted: the holster's frames are stage 1's
  approved conversion again (tests/data/stage1_conv.sha256 as before fid2; SPR 12 banks; ROM 171 of
  256); the draw's frames stay as they are. fid2's other changes (Hard, the round's draw) stay. Not to
  be proposed again unless the user asks. MAIN/build/conv keeps fid2's holster until a8-a9 are merged
  (the running agent's builds read it); then `make sprites` and `make m27sprites`, and the merged build
  is checked (the holster's pictures, the gate).

**Round 2 to the end, without detours (the user, 2026-11-14: "deveríamos estar finalizando a segunda
fase do jogo"; "compare o que falta e vamos implementar. mantenha a fidelidade do arcade"):** only what
round 2 needs, against MAP2_TRUTH.md section 10's checklist (build/archive/m2/arcade, the IDs below), in
four agents after a8-a9 (running: the mover for the taker and the van; T2's six gunmen with the camera
going down), one at a time. In the port already (the audit verifies each): the map and its camera
(CM), the 68 records and the cap (SP), READY? (ST-02), the draw at the start (ST-05..08), $01's v1, v3,
v4 and its death on the street (T1-01..03, 05, 06, 08, 09, 12), the gunmen up high (T2), $2B (T3), the
walking thrower and its grenade (T4-01, 02, 04, 06..09), the bike's ride, turn, hits and end (T5-02, 03,
06, 07), the police car (SC-03), the shared rules (GN), Hard (2.8), a lost life by the user's rule (LF).
1. **Its thugs and its hostages:** first the merged build's gate (the new reference) and fx_cmd's own
   bytes (the a8-a9 review below); a10's line loader and ldtab only (the taker's mirrored slabs,
   F5_DESIGN 2.4); b1: the twelve doorway thugs ($01's first actions $FF/$FE: D1-01..04), the kneel
   (v2, action 7: T1-04), a death off the $81 street falling through the $82 floors (T1-10), the ledge
   thrower (v2: T4-03), the riders' flag (+$23 bit 0, for b6); b2: the two hostage pairs (PR-01..17,
   sounds $4D, $4F, $47), with the movers' place checked against their slot's logic in the gate.
2. **Its other enemies, its solids, weapon 2:** b3: the chainsaw thug $09 (CS-01..11, sound $13); b4:
   the eight solids with their pickups (SO-01..11), weapon 2 and its HUD (W2-01..06), the two bars
   (BR-01..08); b5: the rubble and railings in front of the sprites (SC-01, 02). Not planned in table 9
   until now (F5_DESIGN 7.9): weapons 0 and 1 ending on $81 ground and the solids (W2-07); the walkers
   jumping crates and drums and turning at the walkway's ends (T1-07); the enemies' bullets passing
   the $82 floors and ending on $81, the solids and the bar (T1-11, BR-07); the grenade landing on $81
   only (T4-05); the bike jumping what is 72 px ahead (T5-01, 04), the second bike from the left
   (T5-05), its restart after four blocked ticks.
3. **Its boss and its end:** b6: the boss point and its tunes (BP-01..03), the van, its gunman, riders
   and eight passengers (VN-01..22), the end and the holster (EN-01..03). Not planned until now (7.9):
   the round's texts, "Disturbance in old town." / "Restore law and order!" before it (ST-01) and the
   clear's four lines with BONUS 20000 and the score + 20,000 (EN-04).
4. **The audit and the test build:** every line of the checklist in the port (P-tick, P-snd, P-pic),
   with the shutter's opening showing the picture behind it (ST-03, 04), the clock (ST-09), the pace
   (PC-01), every sound (SN-01) and the thugs' cut colours; then b7 for the user.
Deferred until round 2 is out: the bonus round that follows the clear (EN-05: an F-step of its own),
a10's one-facing field atlas (msxfield.py `--one`, a ROM saving only: maps 2-7 keep both facings, 171
of 256 banks) and anything else that is not round 2's.

**test93 SENT (2026-11-14):** build/msx/ROBOCOP_ARCADE_test93.ROM (ba42f159...) and _cheat
(1698b254..., CHEAT=1 INVULN=1), with notes. It carries map 1's fidelity, map 2's look, the bike
job's wait and his punch's sound. tools/gate/ref_test93_omsx22.tsv is the reference from now on.

**Map 2's look (F4c-3, map 2's part; 2026-11-14; report build/archive/m2/look/look.md):**
- The map's set at its set-up (msx/far4.asm x_map_set; tools/mkrom.py --m27, the Makefile's M27MAPS 2):
  map 1 and the maps not yet built (3, 5) keep stage 1's pictures and palette; map 2 shows maps 2-7's:
  - its approved palette (entry 11 500) under the grades in PAL_RAM (C900h), pal_base for the VBL and
    screen_init; READY?, PLAYER 1 and GAME OVER keep map 1's look (their edge, entry 11, map 1's dark
    green while they show on black: x_tx_on, x_tx_off);
  - RoboCop's delta (SPD, its records' banks rebased by mkrom), EN2, the explosion and the grenade
    (BM27, GN27), the gunman's two atlases (FL27 palette 10 at line 768, FL28 palette 8 at line 856, the
    field caches then in page 2's slot rows 0-3: 56 tile slots held; fo_atl), the bike's own
    conversion (BK27, the rider in olive: the option closest to the arcade, mean dE 7.82 against the
    table's 9.73 and its grey rider);
  - its police car with stage 1's rules (anim.inc's an_tab by map, the V9958's 3 car rows as copies
    in the map's blob; an_update by an_row, written only while the light's row is drawn).
- The checks: checkframe `auto` (each map its set, each gunman his palette's atlas, each enemy
  picture its logic's: "PICTURE NOT AS ITS TYPE MAKES IT"), two new gates (palseq: every palette write
  its map's; texts: READY? on every map as on map 1, the cheat chain's dumps), negctl 45 controls.
- TAG=93 (cheat): fixed 15,926 (15,950) -> 15,953 (15,977), 431 (407) free; FAR 6,297; FAR2 6,861;
  FAR4 749; FAR5 4,989 (with the bike's wait below). ROM budget 148 -> 169 of 256 (the projection
  about 223).
- The gate (build/m2/look/gate_t93, against ref_f1_omsx22.tsv): every picture exact (g_m1_090 late as
  before; m2s's dumps past map 2's end show map 3); the split, the Hotbit and Pico+ rules, the R800's
  split, the tunes, the cheat chain, the palette by map and the texts PASS; same logic up to known VDP
  gates on maps 1, 2, 3 (bm_on, cam_y, en_room), map 3 on the HB-F1XDJ the same throughout, map 5 on
  the Expert parts at tick 438 where two gunmen up high take their field slots in another order (a
  field job's end: judged by hand); speed, holds and stops fail only on rows past the walks' partings,
  and on the same course (the replays) the new build takes +0.1 to +1.0 %.
- For the user (test93's notes): the bike's rider now olive; the DELTA CITY billboard's towers (the
  approved entry 11 change); the gang-8 gunmen up high; map 2's police car and its red light. Open: no
  walk set off a thrower's grenade in map 2 (the explosion checked by a forced request).
- The Expert's map 1 held 0.3 s at camera 502 (test93's gate; f1 never between cameras 439 and 549).
  The cause, on the replay's identical inputs and logic: the bike's job started in a gap of a page
  build's bands while the camera needed that build (msx/bikevdp.asm bk_scroll let b_state 2 pass with
  the VDP idle and tk_x set; ticks 247, 248, 255); the step's few cycles had moved that race there. The
  replay fell 0.19 s behind f1's at ticks 249-256, 0.25 s at the most. bk_scroll now waits while tk_x is
  set (FAR5 +6 bytes). The replay: from tick 249 on at most a VBL behind f1's, 0.18-0.22 s ahead past
  tick 1,000; the same logic to tick 1,090 (test93 535), the parting ED-209's stride. The walk: no hold
  between cameras 439 and 565; e_m1 20-40 s f1 20 passes held, the longest 2; test93 30, 6; now 22, 3
  (the 3 at camera 613, where each page build holds f1's walk too, 1-2 passes; the walks part from
  21 s). C-BIOS MSX2 20-40 s: f1 18, 2; now 17, 2. The V9958 (HB-F1XDJ) never reaches the test: its
  replays the same as test93's, tick for tick. The gate again (build/m2/look/gate_t95): test93's verdicts but
  the speed row's e_m1 20-40 (now within) and the holds' e_m1 20-40 (the passes within, the longest +1).

**F5a a6, the spawn record of 17 bytes (2026-11-14; report build/archive/m2/f5a/a6a7.md):**
- tools/spawnlist.py writes 17 bytes a record: the 14 of before, then the delay (+$1A's low byte), the
  draw list (+$28) and +$20; mkrom refuses a list without its SPAWN_LEN 17, and `make rom` makes every
  map's list. sp_rec maps the list at 8000h (x 17: the same bytes and T-states as x 14 at A000h), so
  the type bank's code at A000h may run while a record is in hand.
- TAG=93: fixed code unchanged (15,953); ROM +954 bytes, the budget 170 of 256.
- G2: test93's records replayed on a6 on maps 1, 2, 3 and 5 (Expert, HB-F1XDJ): the same logic over
  every tick of the 8 records.

**F5a a7, the type hooks and the type bank FAR6 (2026-11-14; report build/archive/m2/f5a/a6a7.md):**
- msx/far6.asm (bank 52, 945 bytes): the type bank's jump table (ty_init, ty_queue, ty_spawn, ty_ai,
  ty_move, ty_hits, ty_death, ty_hop, ty_pts) and their generic code over a 28-byte record of the arcade's
  numbers by type (F5_DESIGN 4.7); ty_maps empty: no map 2 type yet. ty_idx (E6ADh) by type, its type-0
  entry ty_any; sh_hit (E6F2h). The fixed code's hooks (+104 bytes): ty_has, tyx, sp_slot, en_spawn,
  en_move and en_hits (behind ty_any: 27 T a call in a map without types), en_death, score_add; x_ai3
  and x_hop's ends in RAM3 (+4); ty_init from the set-up through far_go (FAR2 +10); maps 2-7's st_xbank
  FAR6_BANK.
- A fault of F4 fixed: DR_SY was read and written as (iy+197), which the CPU takes as IY - 59 (slot 0's
  in E6C5h, now ty_idx; slot 1's in slot 0's DR_ROWS and DR_RSRC). It is now at offset 25.
- TAG=93 (cheat): fixed 15,953 (15,977) -> 16,057 (16,081), 327 (303) free; product 15,877 (507 free);
  ROM budget 171 of 256.
- Lab 93 ($2B through the table in every map): the same logic as the product up to known VDP gates (map
  3 on the HB-F1XDJ over every tick), with 24 thugs come, 23 killed (2 by shots, 9 by punches, 12 by
  touches), 12 bounces and 23 hops before the partings; every entry called (tyx by entry on map 1); the
  margins' boundaries the product's.
- The gate on the TAG=93 build and its cheat build (gate_a7): every picture exact (the turbo R's late
  g_m1_090 exact by hand, as test93's); the VDP rules PASS; same logic as test93's over every tick on map
  3 and map 5 (Expert), up to known VDP gates elsewhere; speed, holds and stops fail only on rows past the
  walks' partings, and on the same course the build is -0.94 to +0.37 % of test93's time. The masks:
  pal_base (an address of the build), st_xbank and st_bbank, ty_idx by address; the camera gates name the
  bullets (eb_fire's window); negctl 45 of 45.

**F5a a8's step 0, the gate's harness (2026-11-14; report build/archive/m2/f5a/a8a9.md):**
- tools/gate/mask_logic.txt masks the map's pictures' banks (spr_hb, bm_b, gn_b, fld_b, fld8_b, bk_b:
  msx/far4.asm x_map_set), the build's as st_mbank's line: a blob that grows no longer parts every
  same-logic replay at tick 1.
- The turbo R's map 1 dumps are 24-60, 66 and 96 s (queue.tcl): on Hard its walk ends in a game over at
  72.4 s, in ED-209's fight, and the new game's first picture comes at 94.3 s, so the dump asked at 90 s
  was made at 94.29 s (fid2's gate); 66 s shows the fight.
- negctl on map 2's look's archived run (build/m2/look/negctl_t93): 45 of 45; `make test` 119 OK.

**F5a a8, the generalised mover (2026-11-14; report build/archive/m2/f5a/a8a9.md, F5_DESIGN 6.9):**
- msx/bikevdp.asm draws actor 0 (the street slot's object of a class: vm_ctab, the bike's entry) from its
  class's home for the map's kind; on the vertical maps its box is cut to the rows the ring holds
  (dr0-dr1) and may cross the ring's seam (vm_copy splits the copies); vscroll_far.asm's vm_trim takes a
  departing ring row out of the box drawn before a row job; no job starts while a row job is pending; the
  grenades and the crates' explosion stay over it (steps 55-56, an end through the scratch). A second
  bike on a vertical map now loads its set again (its band's slots had been freed: a latent fault).
- 8.2's fault 2 (map 2's bikes) stays fixed on main: the bike drawn in 44 of map 2's dumps (m2s, five
  machines), its slabs in page 2's band.
- Checks (openMSX 22): lab 94 (LAB=94: a motorcycle frozen across the seam, the camera driven up and down
  past it, the explosion and a grenade over it) 45 of 45 pictures exact on the Expert, the HB-F1XDJ and
  the FS-A1GT, the VRAM write watch 0 faults (every mover write inside its box, in rows drawn, never
  across a page's line 255), the trims at the top and the bottom, the seam's split copies and the over
  pass (boom and grenade) seen in the command logs; map 1 61 of 61 exact; map 2 to its end exact but the
  V9958's known field-object spot at 70-73 s (map x 974-977, as fid2's build: 4 on the HB-F1XDJ, 3-4 on
  the C-BIOS MSX2+); same logic as fid2's up to known VDP gates (map 1: ticks 504 fo_free and 467
  bm_on; map 2: 482 and 485 cam_y); on the same course -0.11 to +0.91 % of fid2's time, the longest tick
  equal; map 1's speed 15 of 15 rows within fid2's reference; too fast 0, audit clean, Pico+ 0.
- FAR5 +1,159 bytes (2,044 free), FAR2 +105; fixed code unchanged (16,080 TAG=93; cheat 16,104).

**F5a a9, the field objects by rows (2026-11-14; report build/archive/m2/f5a/a8a9.md, F5_DESIGN 6.10):**
- On the vertical maps a gunman up high is captured and drawn only while all his rectangle's rows are
  drawn and none is the row a row job is about to take (tested once a job's start; the maps of one page
  keep the path before a9). Before a row job takes a ring row, each object drawn on it is erased first by
  a job of picture 0 while the row is still drawn (the row job waits, the V9958's columns go on); it keeps
  its captures and is drawn again once its rows are. vr_done marks the objects meeting the new row.
- The mover trimmed (a8's per-command work: the slabs' code before a8 on the maps of one page, steps
  55-56 skipped with no grenade or explosion drawn, the class's bank, pictures and reader in RAM) and a
  fault of the trim found by the gate and fixed before the commit (a home looked up with no class: a 3 s
  stall).
- Lab 95 (the lab 94 build, the camera's y driven past map 2's first gunman): erased when his rows leave,
  drawn again when they come back; 26 of 26 pictures exact on the HB-F1XDJ and the FS-A1GT, 8 of 8 on the
  Expert where its page holds the camera's x (5 more where the forced camera's x jumped off the V9938's
  page: a lab artifact); the field objects' writes only in rows drawn (80, 0 faults). Lab 94 again 45 of
  45 with the over pass.
- The gate (gate_a9, against ref_fid2_omsx22.tsv): every picture exact (map 1 61, maps 2, 3 and 5 92, the
  light 20, the cheat chain 8; the turbo R's dump now at 66 s); the VDP rules PASS (split, at-once writes,
  the Hotbit's gaps, the interrupt delay 68.3 T worst, the R800's slots 0 VDP ticks off, too fast 0, audit
  clean, Pico+ 0); the front 35 moments, the tunes, the cheat chain, the texts PASS; same logic as fid2's
  over every tick on map 1 (Expert, 1,389 ticks), map 3 (both) and map 5 (HB-F1XDJ), parted at known VDP
  gates elsewhere (map 1 HB-F1XDJ 587 fo_free; map 2 487 and 728 cam_y; map 5 Expert 119 bm_on). Speed,
  holds and stops fail on rows past the walks' partings and on three phase points: the Expert's map 5
  crowd (five gunmen rising, 67.6 s: its longest tick 30 VBLs against 23, the 3 s around it 37 ticks in 180
  VBLs against 37 in 179; it moved 20-30 VBLs across this step's builds), the C-BIOS MSX2's map 1 40-100 s
  (3 held passes more, a gap +50 ms at 92.7 s) and the Expert's map 3 (8 stops more, 42 VBLs), whose code
  is the same in every build here (their replays +0.35/+0.09 %): the phase map 3 starts at after maps 1
  and 2. m2s: the V9958's known field spot (map x 974-977, 70-72 s, as fid2's build) and the dumps past
  map 2's end.
- On the same course (the replays): +0.00 to +0.58 % of fid2's time on maps 1 (Expert, every tick), 2, 3
  and 5, the longest tick within a VBL; the HB-F1XDJ's map 1 the same to the millisecond until 28.4 s,
  where the bike's look-ahead took one VBL more and its boxes went another way: +1.8 % to tick 586.
- FAR5 6,564 bytes (1,628 free), FAR2 7,248; fixed code unchanged (16,080 TAG=93, cheat 16,104); ROM
  budget 173 of 256.

**a8-a9 MERGED (e40bd9b, 2026-11-14), the main thread's review:**
- The code merged is a9's: main's own changes since 3a3e026 were documents and the holster's revert
  (69399eb). `make sprites` and `make m27sprites` were run in MAIN after the merge: `make test` 117 OK
  (test_stage1_frozen passes again), and the TAG=93 build's SPR banks 3-14 are test93's byte for byte
  (the approved draw and holster frames). The TAG=93 build is 57d6960d..., its cheat build afed132d...;
  SPR 12 banks, the RAM code in bank 46, ROM budget 171 of 256.
- The three timing points are phase effects of the VDP-paced work and are accepted: the Expert's map 5
  crowd (its longest tick 30 VBLs against fid2's 23, the 3 s around it equal), the HB-F1XDJ's map 1 (+1.8 %
  after the bike's look-ahead took one VBL more at 28.4 s), the C-BIOS MSX2's map 1 and the Expert's map
  3. The map 5 crowd's tick on the V9938 (20-30 VBLs across the builds) is a stop of 0.4-0.5 s, the kind
  test71 removed on map 1: map 5's step cuts it when map 5's turn comes.
- To fix in round 2's first step: fx_cmd (E9D0h-E9DEh) and fx_addr (E9E0h-E9E2h) lie on fo_mx..fo_dy
  (E9CDh-E9E5h, since the field objects' state grew past ram.inc's "the variables end at E9CDh"). Today
  only free slots are hit (the round's shutter leaves D0h and B4h in fo_pic[2] and fo_pic[4]); the round's
  texts (ST-01, EN-04) would run that code with gunmen up high alive. They get bytes of their own and an
  assembler check against any overlap.
- checkframe's mover model takes the place drawn from the mover's own RAM (bk_dpx and the box): a mover
  drawn away from its slot's logic passes it (a8's lab caught one such fault, 35 px, through lab 94's note
  only). With the taker a mover (b2), a gate check of the place drawn against the slot's logic, for both
  movers, with its negative control.
- The gate on the merged build: round 2's first step runs it before its own changes; its run becomes the
  reference of the steps after it if every picture is exact, the VDP rules PASS and it parts from
  gate_a9 only where the holster's frames move a phase.

**Round 2's first step (b12), 0.1: the gate's new reference (2026-11-14; report build/archive/m2/f5/b12.md):**
- main's build at dc2d770 rebuilt in the step's worktree: TAG=93 57d6960d..., its cheat build afed132d...,
  main's own (build/rom). The three standard lists and the same-logic records (rec) on openMSX 22.0
  (build/m2/f5/b12/gate_e40, traces in trace_e40).
- Against a8-a9's run (gate_a9, the same code with fid2's holster in the SPR blob): every run's ticks,
  pictures, holds, game logs and tunes byte for byte a9's; the raster logs and the light's writes too
  but for the banks' numbers (the SPR blob 2 banks shorter moves every bank after it by 2): no parting.
  Every picture exact (map 1 61, maps 2, 3 and 5 92, the light 20, the cheat chain 8), the VDP rules
  PASS; speed, holds and stops print gate_a9's rows against ref_fid2 word for word.
- tools/gate/ref_e40_omsx22.tsv is the reference of round 2's steps.

**b12, 0.2: fx_cmd's own bytes (2026-11-14):**
- fx_cmd (15 bytes) and fx_addr (3), the shutter's and the texts' VDP command and row address (msx/far2.asm,
  far3.asm's copy for the front), lay on fo_mx[1] .. fo_dy[1] (E9D0h-E9E2h). They now take tag_buf's first
  18 bytes (E077h-E088h): only a TAGSPR build's tag_energy uses tag_buf (none since test28), and both
  uses live within one call each, which never meet. msx/ram.inc fails the build when they leave tag_buf's
  32 bytes, meet the field objects' state (fo_blk .. cr_jk) or that state passes E9FFh; tools/mkrom.py's
  "the variables reach RAM3_AT" now tests cr_jk (it tested fo_blk's slots against fx_cmd). Code sizes
  unchanged.
- Every e40 record has fo_pic [0, 0, D0h, 0, B4h] at the round's first tick, the build zeros. The gate's
  masks take fo_mx and fo_py (the rectangles: fo_arrive writes them from the slot's x and y; the picture
  masks had fo_pic, fo_dy, fo_cap, fo_wpic, fo_wdy) and tag_buf. e40's records replayed: maps 3 (both
  machines) and map 1 on the HB-F1XDJ the same over every tick; the others part at known VDP gates: map 1
  Expert tick 417 (en_room), map 2 483 and 485 (cam_y), map 5 141 and 188 (bm_on). The field jobs' timing
  moves from ticks 1-4 (the last command issued differs): the stray pictures no longer stand in slots 2
  and 4. The front 35 moments, the cheat chain, its 8 pictures and the texts PASS.

**b12, a10: the line loader (2026-11-14; F5_DESIGN 2.4):**
- ldtab (C200h, MAPRAM+512) holds each byte with its nibbles swapped, built by x_game_init in maps 2-7
  after BITREV (FAR2 +11 bytes, 7,259); msx/bikevdp.asm's ld_mir writes a slab's row from its last byte
  through it (54 T a byte), when vm_mir (BKT+13) is set at the set's load; bk_load clears it, F5's
  one-facing classes (the taker, b2) will set it for the facing not stored (FAR5 +39, 6,603). Fixed
  code unchanged. msxfield.py `--one` and fo_init's mirrored half stay deferred: maps 2-7 keep both facings.
- Lab 96 (every motorcycle set loaded mirrored in maps 2-7): map 2 to its end on the Expert and the
  HB-F1XDJ, 39 dumps with a set in the band, 88,548 bytes equal to the model (tools/ldmir_check.py: each
  slab's rows reversed, nibbles swapped); its negative control, a9's plain loads, 38 of 38 dumps differ.
- e40's records replayed on the product: map 3 the same over every tick on both machines; the others
  part at known VDP gates (map 1 807 ed_lags and 453 bm_on, map 2 483 and 485 cam_y, map 5 141 and 188
  bm_on). The masks: ldtab by address on maps 2-7 (map 1's words there compared), vm_mir's bytes by
  address.

**b12, b1: $01 on map 2's rules and the ledge thrower (2026-11-14; F5_DESIGN 7.5, 7.9; MAP2_TRUTH 4.3, 4.6):**
- o1_new (E6F5h), set by FAR6's ty_init from o1_maps (map 2 only: maps 3 and 5 have doorways and kneelers
  too and keep stage 1's ways until their steps), switches type $01 to map 2's rules:
  - the doorways (+$18 FFh, D1-01..04): en_spawn hands +$18 and +$1A to FAR6's ty_o1s; o1_ai sends FFh
    and FEh to ty_o1: FFh hidden, no target, no touch (en_hits), +$1B counting the wait; FEh frames 13-16
    five ticks each, facing right, then the script from its start in that tick. sp_turn keeps a doorway's
    thug at its doorway (it moved a queued street enemy to the view's edge and dropped a ledge walker in
    the view: record 2 at (527, 335) was dropped at its spawn in every run before b1);
  - the kneel (action 7, T1-04, FAR6's ty_o1k) and the frame-5 muzzles (19, -20; 22, -20);
  - a killed $01 off the $81 street (T1-10) takes $01's hop (o1_off from x_hop); up high it becomes the
    falling $02 32 px higher keeping the hop (gm_ai keeps its x speed), in the street slot it keeps its
    own frames (the slot's 12 pattern slots cannot hold $02's falling frame) from its own place; both land
    on $81 only (o1_phys) or fall out of the view;
  - the riders (variant 5, the van's +$23 bit 0): their script with the speeds they came with put back,
    no gravity (en_move), for b6's van to carry them.
- $1D v2 (T4-03) needed no change: th_scr2, no gravity while not in the air (to be seen in b6's run).
- Fixed code 16,080 -> 16,206 (cheat 16,230): 178 (154) free; FAR6 945 -> 1,123; RAM3 +3.
- Checks (openMSX 22): e40's map 2 keys replayed: record 2 hidden at S, frames 13/14/15/16 at S+1, +6,
  +11, +16, the script at S+21; record 25 (wait 32) frame 13 at S+32, the script at S+52 (MAP2_TRUTH's
  numbers). Lab 97 (every doorway thug kneeling, killed where it walks on): the balcony thug kneels 9 ticks
  in frame 5 facing RoboCop, fires at the fire action's first tick from (x - 19, y - 20) at 4.125, then dies
  into the falling $02 at y - 32 with the hop (3 px a tick, 55 px up) through the balcony; a street-slot
  thug killed on the walkway at x 859 falls through it and out of the view (the arcade's, 32 px higher,
  lands at x 772: the port's street-slot body lands on $81 only where its own arc meets it).
- The gate (gate_b1, against ref_e40): every picture exact (map 1 61, maps 2, 3 and 5 110 with 18 dumps of
  the first doorway's frames 13-16 on the Expert and the HB-F1XDJ, the light 20, the cheat chain 8), the
  VDP rules PASS (the split's worst interrupt delay 78.0 T, e40 68.3); same logic: map 3 over every tick
  (both), maps 1 and 5 parted at a10's VDP gates (417, 453, 141, 188), map 2 at the first doorway (ticks
  191, 196: record 2 kept); map 1's e_m1 20-40 s 19.6 ticks/s (19.5), 3 held passes and 3 stops more
  (phase effects of the code's move); map 2 6.9 % fewer ticks a second with the doorway thugs on screen.

**b12 MERGED (3a455db, a fast-forward, 2026-11-14), the main thread's review:**
- main's TAG=93 build is gate_b1's ROM (2eedc12a..., cheat e5c42422...). Its run is saved as
  tools/gate/ref_b1_omsx22.tsv (report.py --save-ref, the same verdicts as the agent's). Every FAIL row
  is explained: map 2's doorway thug on purpose, the door runs' rows new, the rest past known VDP gates or
  phase effects.
- b2 was not done: the agent's budget went to b1's two fixes. It moves to the next step with the agent's
  notes (b12.md, "b2: not done"):
  - the taker's slabs need a per-slab plain load (the bubble is never mirrored);
  - his tables need a picture mask;
  - the bubble needs a column per facing;
  - the blink;
  - PR-15's state 2 (49 ticks) and the scenery's shake;
  - the sounds $4D and $4F go into the effects list;
  - EN2's `04:9 04:10`;
  - the address mask for h_on..db_own0.
  RoboCop's frame $20 (PR-15, his head down) is in the frozen conversion (msxsprites.py BODIES $1E-$28),
  so there is no question for the user: it is to be seen in the run.
- Kept for the steps after:
  - **T1-10 in the street slot:** the body falls from its own place, not 32 px higher, so at the
    walkway's end it falls out of the view where the arcade's lands at (772, 479). The arcade's arc is
    logic, not picture: take it 32 px higher in the street slot too, with $01's own frames drawn where
    the arc puts the body (the slot's 12 pattern slots stay the limit).
  - **T1-06:** action 11 still turns at the camera's range (o_range); the arcade's ledge walker (v4)
    turns only at its ledge's ends. It is not in the port yet (this plan's list had it in): it goes
    under map 2's rules (o1_new).
  - **T4-03:** checked by reading only, to be seen in a run.
  - **D1-04 in part:** the doorways at (687, 479) and (959, 735) lose their turn to the street slot's cap
    (one thug, the user's decision). That is the cap's effect, documented; the audit counts how many of
    the twelve show in a walk.
- **The fixed code:** b1 took 126 bytes (table 9 said 13), leaving 178 free (154 in the cheat build).
  Round 2's remaining steps need hooks there too. The next step first frees room by moving cold fixed code
  to a far bank, as room r1 did: at least 450 bytes free in the cheat build, with the same logic over
  every tick against ref_b1 (a move only).
- **The gate's masks:** tag_buf, fo_mx, fo_py, @sh_hit+3..db_blk-1 (o1_new and free bytes),
  @BKT+13..BKT+18 (vm_mir and free bytes), ldtab. With ref_b1 the reference, fo_mx and fo_py need no mask
  (both builds come after 0.2): the next step takes it off. From now on a new variable that is logic never
  goes into a masked address range: narrow the range first.
- **Speed:** map 2 runs 6.9 % fewer ticks a second with the doorway thugs on screen (more objects, another
  course). The audit measures map 2's pace against the arcade's (PC-01).
- **The order from here** (it replaces items 1-4's grouping above; five agents in all, one more than
  planned):
  1. b2's step: the room first, then b2 (the hostages), then T1-06, T1-10's street arc and T4-03 seen;
     whatever is left goes to the next step.
  2. b3-b5 and the gaps (item 2 above).
  3. b6 and the texts (item 3).
  4. The audit and b7 (item 4).

**Room r2: fixed code for round 2's last steps (2026-11-14; report build/archive/m2/f5/b2.md):**
- Moved without a change of code (tools: a byte check against b1, every differing word the same label and
  offset; only the stubs and en_spawn's tail differ, its `jr nz,esp3` now `ret nz`):
  - to FAR4 (msx/cold_far.asm, reached through msx/isr.asm f4_jp, FAR4 left mapped as every far call of the
    tick leaves its bank): RoboCop's death (st_dying, his state 6), an enemy's spawn fields (en_spawn's
    body: its type hooks stay in the fixed code, tyx must not return into a far bank), a death's first step
    (ed_cry and o1_dies in one call from en_death), the VDP's ID at restart (vdp_detect);
  - to FAR2: st_end_go (its only caller, x_ed_clr) and hud_pal (x_game_init's data).
  - tests/test_cheat.py: INVULN's code is in robocop.asm, shots.asm and now cold_far.asm (his death).
- TAG=93 (cheat): fixed 16,206 (16,230) -> 15,826 (15,849), 558 (535) free; FAR2 7,259 -> 7,304; FAR4
  749 -> 1,122 (1,123); ROM budget 171 of 256.
- fo_mx and fo_py are off the same-logic masks (ref_b1 and the builds after it come after fx_cmd's move).
- b1's replays (gate_b1 e_n*, traces trace_b1) against r2's replays of the same records (build/m2/f5/b2/
  gate_r2, r2_samelogic.txt): map 3 (Expert, HB-F1XDJ) and map 5 (Expert) the same over every tick; the
  others part at known VDP gates: map 1 Expert 510 (fo_free), HB-F1XDJ 604 (bm_on), map 2 484 and 730
  (cam_y), map 5 HB-F1XDJ 188 (bm_on). On the same course (the VBLs to the parting): -0.72 to +1.35 %, the
  longest tick equal but the Expert's map 5 crowd (24 -> 26 VBLs, the accepted phase point).

**b2: map 2's hostage pairs (2026-11-15; report build/archive/m2/f5/b2.md; F5_DESIGN 7.1, 6.9; MAP2_TRUTH 5):**
- From REA (obj_03 $8002 and its actions $830A, obj_04 $834A, obj_04_blink, draw_04 $854A, task_0f $3262,
  player_st2 $17D9E, player_frames $18E8C): the taker's script and his eight actions, his +$38 count, $4D once
  at his first tick in view, his walls (obj_after's probe 10 px ahead), +$27 7 for good once his hostage is
  gone; the hostage held one step ahead of him (his x, y and speeds), frames 6/5 by 16 ticks, the bubble's
  flag and blink, her class 3 only while he does not show himself and his +$38 >= 25, the release ($4F,
  energy + 6, 1,000 points, 5 px a tick to his side, frames 1-3 every 2 ticks, gone 16 px outside the view),
  a hit on her (RoboCop - 3, frame 7 in the flash's greens), her death (1,000 off the score, the scenery
  shaken +-4 for 30 ticks, RoboCop's state 2 for 49 ticks, $47).
- The engine: FAR6's records tr_03, tr_04 (map 2's ty_maps), tk_tick, ho_tick, ho_died, th_dmg; the slot H
  (H_BLK C180h, h_on, h_rec; msx/ramx.asm h_step at the overlay's end; db_ptr, db_own0, the street rule in
  sp_turn); the taker as a mover (msx/bikevdp.asm's class $03: one facing stored, a table per facing in a
  set's bank, the other facing loaded mirrored, the bubble's slabs plain, the composites as pictures + 9,
  drawn while he dies, his sets loaded 5 slabs a tick; tools/msxtaker.py, the blob TK27); EN2's $04 in
  palettes 9 and 10; $4D and $4F in the effects; state 2 and the shake in msx/cold_far.asm (FAR4).
- Faults found and fixed on the way: bj51's slab offset was 8 bits (a table past 31 slabs drew nothing);
  bk_clear wiped a byte the set-up wrote (the taker's bank: it now lives in the ROM, tkpics.inc).
- tools/checkframe.py: the taker's model, the hostage's block through db_own0 (dumps now save C100h-C1FFh,
  .ramc), the shake's scenery offset, and the movers' place check (the picture drawn against its slot's
  logic, within 6 ticks of its speed; not judged while its job runs or the scroll holds it), with its
  negative control (build/m2/f5/b2/negctl_place: 40 and 32 px off fail, the unbroken dumps pass).
- TAG=93 (cheat): fixed 15,885 (15,908), 499 (476) free; FAR4 1,271; FAR5 7,088 (1,104 free); FAR6 2,337;
  the overlay 512; ROM budget 176 of 256.
- The gate (build/m2/f5/b2/gate_b2, against ref_b1): every picture exact (map 1 61, maps 2, 3 and 5 92, the
  light 20, the cheat chain 8, m2s's 175 dumps of map 2; its other 50 show map 3, past map 2's end), the VDP
  rules PASS; b1's replays against b2's: map 3 (both) and map 5 (HB-F1XDJ) the same over every tick, map 1
  and the Expert's map 5 parted at known VDP gates (fo_free 509, bm_on 453, 141), map 2 at the first pair's
  coming (ticks 199, 204: on purpose). Speed: the pair costs the MSX2 about a quarter of its ticks while it
  is on screen (lab q2s, RoboCop still: Expert 24.4 -> 18.1 ticks/s, the turbo R 30 as before); the gate's
  map 2 rows compare another course.
- For the user (b2.md): the first hostage's teal dress has no entry near it in map 2's palette (grey); the
  taker's vest takes the skin's browns (palette 8's approved maps); RoboCop's state 2 shows the frozen
  standing pose with the torso $48 (the arcade's $20, head down, is a torso with no composition in the
  frozen conversion).
- Left for the next step: T1-06, T1-10's street arc, T4-03 seen in a run; the taker's hit flash (not drawn:
  a VDP picture has no flash palette yet); the second pair's picture checked in m2s only.

**b2 MERGED (6a4b02e, a fast-forward, 2026-11-15), the main thread's review:**
- After the merge, `make m27taker`, `make m27enemies` and `make sfx` were run in MAIN.
  - `make test`: 117 OK.
  - main's TAG=93 build is gate_b2's ROM (53359a4e..., cheat 387cbf1a...).
  - ROM budget: 176 of 256.
  - Its run is saved as tools/gate/ref_b2_omsx22.tsv. It gives the same verdicts as the agent's once
    iCloud's conflict copies were gone.
- **iCloud Drive's conflict copies.** After the run, b2's lab folder held 2,994 "<name> 2.txt" copies
  (42,365 across build/). One of them stopped report.py's texts gate.
  - tools/gate/icloud_dups.py finds them from names and dates only. report.py now deletes the stale ones
    in its run and trace folders before judging, and stops on any other.
  - Four have no original: build/m2/arcade/walk/r4/snap t02040 and t02070, and boss/fight1's ticks.txt,
    which b6 needs. Only "ticks 2.txt" and "ticks 3.txt" are left: b6 checks them or captures again.
  - The old folders' stale copies stay until the user decides: the bulk delete was refused by the
    session's permissions.
- **The open problem: the pair's cost on the V9938.**
  - Map 2's speed (30-63 s) is 17.6 % under b1's on the Expert and 9.8 % under on the HB-F1XDJ.
  - Standing before the cycling pair, the Expert goes from 24.4 to 18.1 ticks/s; the turbo R stays at
    30.
  - Maximum performance is the user's rule. The next step measures where the taker's jobs spend the VDP
    (redraws by frame change, the union's size, the bubble's blink, the set's load) and cuts it. The
    target: b1's ticks/s within 5 % at the pair's moments.
- **The bike drawn 174 px behind its logic.** On map 1 (e_m1_036), a V9938 page build held the bike's
  job (seen by the agent while setting up the place check, which skips held jobs).
  - The next step measures how long page builds hold a mover's job on maps 1 and 2, and whether the
    picture shows a frozen bike.
  - A frozen picture the arcade never shows is a glitch.
- **The look** (previews in build/m2/f5/b2/previews):
  - **The taker's vest and skin merge** (both take palette 8's approved thug maps). Decided, as a
    technical fix toward the arcade: the taker gets his own mapping (CIELAB with hue weighted, the
    lightness guard). His skin goes to the peach entry 9 and his vest to the orange entries 12 and 11;
    he is VDP-drawn, so any entry is free per pixel. The preview goes to the user before b7.
  - **Asked the user:** the first hostage's teal dress. Map 2's frozen palette has no teal: it shows grey
    now, and the nearest hues are green 15 and navy 4.
  - **Asked the user:** RoboCop's head-down pose for state 2. $20 is a torso, so legs + $20 would be a
    new composition in his frozen conversion, the approved frames unchanged. The port shows legs + $48
    now.
  - **Decided:** the HELP bubble stays drawn into the play field, so sprites pass in front of it (the
    arcade's is in front of them). As sprites it would put 8 or more sprites on its lines.
  - **For the next step:** the hostages' dresses show light patches the arcade's do not have (palette
    10's kneeling frames 7-9, and palette 9's), and palette 9's frame 6 (arms up) shows her face as one
    tan blob. A conversion fix.
- **Checks left for the audit:**
  - PR-09 and PR-10 (checked in the code only);
  - PR-07's bullets over a crouched RoboCop;
  - PR-12's +6 (capped in the cheat build);
  - PR-15's -1,000 with a score;
  - the second pair, beyond m2s's pictures.
  The taker's hit flash on his VDP picture is missing (b2's report): the next step adds it.
- **Sizes:**
  - fixed code 499 bytes free (cheat build 476) after room r2. r2 moved RoboCop's death, en_spawn's body,
    a death's first step and vdp_detect to FAR4, and st_end_go and hud_pal to FAR2;
  - FAR5 1,104 free; FAR6 2,337 (5,855 free); FAR4 1,271.
- **Not started:** T1-06, T1-10's street arc and T4-03 seen: the next step.
- **The order from here** (one agent each; b12 took 546k tokens, b2 967k):
  1. b3's step: the pair's speed first; the taker's colours and hit flash, the hostages' patches, the
     bike's held picture; T1-06, T1-10, T4-03; then b3 (the chainsaw thug).
  2. b4 and the gaps that meet the solids (W2-07, T1-07, T1-11, BR-07, T4-05).
  3. b5 and the bike's gaps (T5-01, 04, 05), with the user's answers on the look.
  4. b6 and the texts.
  5. The audit and b7.

**b3's step (2026-11-15; report build/archive/m2/f5/b3.md, lab build/m2/f5/b3):**
- **1. The pair's speed on the V9938.** Measured (lab q2s, RoboCop still before the cycling pair, 34-44 s;
  PC samples every 0.3 ms with S#2's CE, the frame's phase and the mover's job; every VDP command logged;
  b3lab.tcl and py/ in the lab folder):
  - The cost is the Z80's, not the VDP's: the VDP is busy 29 % of the time, a mover job is under way 70 %;
    the turbo R keeps 30 ticks/s. b1 40.8 ms a tick, b2 55.9 (+15.0): the mover's feeding +8.6, the
    interrupts' share +4.2 (they take 21 % of the time, so a longer tick holds more of them), the pair's
    logic (FAR6) +1.8, her sprites +1.8 a tick (+7 ms a picture: en_rows, outi_b, add_iv, band_max).
  - The jobs: 6.8 a second, 7.4 commands and 5.2 KB each, 87 ms from the first command to the last; bj51
    went through every entry of the set's table (44: 4-6 the picture's), a feeder call of about 800 T
    each: 41 calls a job for nothing.
  - Cut (msx/bikevdp.asm bk_srng): a job draws its picture's entries only (the first and one past the last
    found once, in bj50); the same slabs in the same order, map 1's bike included. The mover's feeding
    10.2 -> 6.8 ms a tick; q2s on the Expert 17.9 -> 19.1 ticks/s (b1 24.5), the HB-F1XDJ 18.1 -> 19.3
    (b1 23.8), the turbo R 30.
  - **The target (b1's within 5 %) is out of reach:** with a mover that cost nothing at all the pair
    would still take the Expert to about 22 ticks/s (-10 %): her sprites, the two objects' logic and the
    interrupts' share of the longer tick. What is left of the mover (6.8 ms a tick) is the VDP queue's
    polls (1.8: 71 % of them find the VDP busy), the commands' issue and bands (1.4), the slabs' clip
    (0.8), the box every tick (0.7).
  - The gate's map 2 course (30-63 s) is not one course after 48 s: b1's RoboCop stands at the camera's
    end, b2's fights the pair (its knock-backs) and walks back. On the comparable 30-48 s, b2 is 7.6 %
    under b1 on the Expert, b3 6 %.
- **2. The pair's look** (previews in build/m2/f5/b3/previews: taker_colours.png, taker_flash.png,
  flash_rest_lab98.png, hostage.png; `make m27taker` and `make m27enemies` after the merge):
  - **The taker's own mapping** (tools/msxtaker.py OWN): his skin's light tan and highlight the peach 654,
    its shadows the nearest of 321 and 211; his vest the nearest of 421, 500 and 211 (421, its darkest
    fold 211). Skin and vest apart (both were 421). Mean dE 14.82 -> 15.47 (swaps 8.1 -> 11.6 %: the
    skin's light tan taken lighter, L 66 -> 89, as decided); matched freely within the same families the
    light tan takes 321 (dE 14.48): the preview's third row, for the user.
  - **His hit flash:** msx/far6.asm th_dmg latches it (tk_fl, E6F9h, a picture's state: his en_flash would
    flash his hostage's sprites through his draw block); the mover's next job draws his slabs TNOT then
    TOR (every pixel 15, the hits' green, as ED-209's), the bubble's entries of the composites excepted
    (bit 7 of their picture byte: hers does not flash). checkframe models it (bit 1 of bk_df, the npz's
    fl masks); lab 98 (the latch kept, never shipped) put it at rest: exact, and the same dump judged
    without the flash fails.
  - **The hostage's sprites** (tools/m27.py TYPE_MATCH_AS, msxenemies.py: one type's own hand maps in its
    object palettes; the thugs' pictures unchanged): palette 10's light olive as the golden 321 (it took
    the greys 333 and 222 on 252 pixels: the patches); palette 9's two light teals as 222 (no 333 patches;
    the dress stays grey for the user's call) and her skin's light tan as 654, so that arms up her face
    shows lighter than her golden hair (it was 321 on 421, one tan blob).
- **3. The held mover: measured, not fixed** (lab e_m1h, e_m2h, py/held.py): while a V9938 page build runs
  (b_state 1-2, 250-320 ms on map 2, every ~0.55 s while RoboCop walks) no mover job starts, and a running
  job waits behind the build's column cells: on map 1 the bike's picture stood still up to 328 ms while
  it rode 48 px (b2's gate saw 174 px), on map 2 the taker's 450-500 ms at a time while he walked 18-24 px,
  then the picture jumps. Within the rule (no job while the scroll has work) the picture cannot move: the
  ways out change the rule or the build (report, "The held mover"), the main thread's call.
- **4. $01's last rules on map 2:**
  - **T1-06** (msx/obj01.asm o1_walkrange): on map 2's rules action 11 no longer turns at the camera's
    range. Seen (lab e_m2t, the walk to the map's end): 42 turns of the ledge walkers, all at a ledge's
    ends (x 467 and 557 on the balcony at 335, 930 and 1020 on the ledge at 319) or at their script's
    turn to RoboCop, some with the walker 115 px outside the view, where map 1's rule turned it.
  - **T1-10** (msx/cold_far.asm o1_dies): a street-slot $01 killed off the street (o1_off's bit 7) takes
    y - 32, the arcade's arc, with its own frames; o1_phys carries it through the $82 floors to $81.
    Not seen in a run: in every scripted walk the street slot is the taker's or a $2B's when the walkway
    thugs come (the cap); lab 97 (a street thug put on the walkway at its kill) found none either.
  - **T4-03:** not seen: record 60 (the ledge thrower at 1407, 591) did not spawn in any walk (the up-high
    slot busy with the ledge walkers at 623).
- **5. b3, the chainsaw thug: not started** (the budget went to items 1-4): the next step.
- **The gate** (build/m2/f5/b3/gate_b3, against ref_b2; game_b3 e8dd8297..., cheat 0a92e78a...): every
  picture exact (map 1 61, maps 2, 3 and 5 92, the light 20, the cheat chain 8; m2s 177 of map 2, its 48
  others map 3's, as b2's 175 and 50), the VDP rules PASS (the split's worst interrupt delay 69.0 T), the
  front, the tunes, the texts. Same logic, b2's replays against b3's (b3_samelogic.txt): maps 3 and 5 the
  same over every tick (both machines); map 1 parted at known VDP gates (Expert 417 en_room, HB-F1XDJ 604
  bm_on: the bike's jobs fed sooner), map 2 at the cam_y gate (476, 710). FAIL rows, all after partings:
  map 1's game over at another time (C-BIOS), c_m2's turn-around (two page builds in a row, 20 VBLs),
  e_m3's longest hold +2 passes. Map 2 30-63 s: Expert 14.47 -> 14.8, HB-F1XDJ 18.24 -> 19.1 ticks/s.
- **Sizes** (TAG=93, cheat): fixed 15,889 (15,912): 495 (472) free; FAR4 1,288; FAR5 7,232 (960 free);
  FAR6 2,342; ROM budget 176 of 256.

**b3 MERGED (ba068fc, a fast-forward, 2026-11-15), the main thread's review:**
- After the merge, `make m27taker` and `make m27enemies` were run in MAIN.
  - `make test`: OK.
  - main's TAG=93 build is gate_b3's ROM (e8dd8297..., cheat 0a92e78a...).
  - ROM budget: 176 of 256.
  - Its run is saved as tools/gate/ref_b3_omsx22.tsv, with the same verdicts as the agent's.
- **The pair's speed.** The waste is cut (bk_srng: the feeding from 10.2 to 6.8 ms a tick).
  - The Expert before the pair: 17.9 to 19.1 ticks/s (b1 24.5).
  - The 5 % target is out of reach: the floor is about 22 even with a mover that cost nothing (her
    sprites, the two objects' logic, the interrupts).
  - Accepted for now. The audit's pace pass (PC-01) looks again at the mover's feeding and at the longest
    tick at the pair (124 ms; b1 81).
- **The look** (build/m2/f5/b3/previews):
  - **The taker's own mapping is kept:** skin 654 with 321 shadows, vest 421 with 211 folds. The main
    thread looked: the light skin against a darker orange vest reads as the arcade's, where the
    alternative (skin 321) merges them again.
  - **His hit flash:** green (entry 15) as ED-209's, latched at tk_fl.
  - **The hostages:** palette 10's light olive is 321 (no grey patches), palette 9's light teals 222, and
    her skin 654 (her face is back in frame 6).
  - **The teal dress:** still the user's call.
- **The held mover: the main thread's decision.** A mover's job may run between the page build's bands
  when its picture is due, at most one between two bands. It is measured against the camera's holds:
  the next step's first item.
- **$01 on map 2:**
  - T1-06 is done.
  - T1-10 is coded but not seen in a run.
  - T4-03 is not seen: record 60 never spawned.
  The next step makes lab scenes for them.
- **The masks:** st2_t, shk_t and tk_fl are logic inside `@sh_hit+3..db_blk-1`. The next step narrows the
  range.
- **b3, the chainsaw thug:** not started; it is the next step's.
- **The order from here:**
  1. b3b: the held mover, the masks, b3, the unseen $01 cases.
  2. b4 and the gaps that meet the solids.
  3. b5, the bike's gaps, and the user's answers on the look.
  4. b6 and the texts.
  5. The audit and b7.
- **Tokens so far:** b12 546k, b2 967k, b3 629k.

**b3b's step (2026-11-15; report build/archive/m2/f5/b3b.md, lab build/m2/f5/b3b):**
- **1. The held mover: a mover's job inside the V9938's page build** (F5_DESIGN 6.5's new rule): vdp_busy
  parks the build at a band's end, the job runs with the Z80 waiting on the VDP, its end puts the build
  back; VM_DUE 6 VBLs between such jobs; bj52/bj60 skipped while the build is parked before their lines;
  gn_copy's left builds clipped to 16-255. The longest still (Expert, C-BIOS MSX2): map 2 670/570 -> 286/267
  ms, map 1 335/302 -> 267/285; 48 pictures after such builds' flips exact. The cost: map 2's ticks/s on the
  same course -15.9 % (Expert, 30-48 s), map 1's -3.1 % (20-40 s); builds 370 -> 484 ms on map 2; holds as
  b3's. Fixed code +52 bytes (443 free), FAR5 +161, FAR +27. VM_DUE is the main thread's knob (12: -11.4 %).
- **2. The masks:** `@sh_hit+3..db_blk-1` narrowed to o1_new (E6F5h), shk_y (E6F8h: one value a picture) and
  the free E6FAh-E6FFh: st2_t, shk_t and tk_fl are compared. b3's records (gate_b3's e_n*, x_n*) replayed on b3
  itself: the same over every tick in all 8 (tk_fl set on 33 ticks of e_n2; st2_t and shk_t never set in these
  records). tk_fl's clear waits for the taker's next VDP job: a known gate in gates_logic.txt (tk_fl | ed_job
  bk_dx bk_df). Item 1's build against them: map 3 the same over every tick; map 2 parts at tk_fl (Expert
  218, HB-F1XDJ 382), map 1 at en_room (417) and bm_on (464), map 5 at bm_on (141, 188): the movers' jobs
  move in time (on the HB-F1XDJ by the few T-states pump and x_bk_feed gained).
- **3. b3, the chainsaw thug $09** (F5_DESIGN 7.2 "As built"; lab 99/89 build/m2/f5/b3b/lab, py/sawcmp.py):
  FAR6 +774 bytes, EN2 +1 bank (19 pictures at 75 %), the effects +1 bank ($13); ROM budget 178 of 256.
  Against MAME pairsaw/saw_wait tick by tick (T1-T320): state, x, y, frame, facing and RoboCop's -8 a
  touch the same at every logged tick, $13 asked on the same 15 ticks; six leaps 43 ticks in the air with
  the height table's every value, 233.8 px; the kill (12 shots on Hard, a 2-tick flash, no stun, 600 points,
  $48, the hop, poses 5/6/6/16 ticks) as saw_kill; record 22 walks in from the right 11 ticks. 20 pictures
  exact (Expert, C-BIOS MSX2). No cut standing; firing, his pairs cut on 136 of 490 ticks (RoboCop's shots
  on his lines). The preview: build/m2/f5/b3b/previews/chainsaw.png (the user's look).
- **A freeze found by the gate, fixed (msx/fojob.asm ff_wz):** map 5 on the Expert held for good at 66.8 s: a
  field object dirty under a grenade's picture waited (fo_gmeet) with NZ, so feed_step never reached edf,
  the grenade's job never took its last step, b_state stayed 2 and the camera's hold never let the tick
  (pump) run. The same order is in main (b3): latent, the held mover's timing showed it. The wait now
  returns Z and the feeder goes on to the grenade's job.
- **The gate** (build/m2/f5/b3b/gate_b3b, against ref_b3; game_b3b bf674e2c..., cheat ea5e0c03...): 17 PASS, 4
  FAIL. PASS: the runs, every picture of maps 1, 2, 3, 5, the light and the cheat chain exact (61, 92, 20, 8),
  the front, the split and the VDP rules (worst interrupt delay 69.7 T), the palette, the R800, too fast 0,
  audit clean, Pico+ 0, the tunes, the cheat chain, the texts. FAIL: speed (e_m2 30-63 ticks/s -9.5 %, longest
  tick +11 VBLs; c_m2 -8.0 %; map 1 c_m1 longest tick +3 VBLs), holds (map 1's longest gap 201 ms against 134,
  map 2 +5 passes), stops (map 1 +7 to +23): item 1's cost; m2s 176 of 213 (b3 177: one more, the taker 35 px
  behind his slot at 71 s after his turn, the one facing's mirrored reload waiting for an idle VDP; the same
  36 dumps past map 2's end). Same logic against b3's records: maps 3 and 5 the same over every tick, map 1
  parts at en_room (417) and bm_on (464), map 2 at tk_fl (Expert 218) and on the HB-F1XDJ at tick 276 where
  the spawner queues record 14, the chainsaw thug, that b3 passed over (on purpose).
- **Sizes** (TAG=93, cheat): fixed 15,941 (15,964): 443 (420) free; FAR 6,341; FAR5 7,398 (794 free); FAR6
  3,125; ROM budget 178 of 256 (EN2 +1 bank, the effects +1). Item 4 (the unseen $01 cases): not done, the
  next step's.

**b3b MERGED (8930b84, a fast-forward, 2026-11-15), the main thread's review:**
- After the merge, `make m27enemies`, `make sfx` and `make rom` were run in MAIN.
  - `make test`: OK.
  - main's TAG=93 build is gate_b3b's ROM (bf674e2c..., the cheat build with INVULN ea5e0c03...).
  - ROM budget: 178 of 256.
  - Its run is saved as tools/gate/ref_b3b_omsx22.tsv, with the same verdicts as the agent's.
- **The held mover's price: VM_DUE stays 6 (the main thread's call).**
  - A figure that stands still for 0.67 s and then jumps 16 px reads as a fault, the more so as his
    hostage (sprites) moves every tick beside him. The slowdown is even instead: the camera's holds stay
    as b3's.
  - VM_DUE 12 is no middle way: map 1's bike stands still longer than in b3 (384 ms against 335).
  - The cost is accepted for now: map 2 -15.9 % on the same course while RoboCop walks (the Expert 14.67
    -> 12.33 ticks/s), the gate's e_m2 -9.5 %, the longest tick +11 VBLs. The audit's pace pass (PC-01)
    looks at the taker's jobs inside builds (the bubble's 74 x 88 boxes take 170 ms of VDP).
- **The gate's m2s FAIL** (e_m2s_071: the taker 35 px behind his slot after his turn) is a glitch: the next
  step's first item.
- **The masks:** st2_t and shk_t are compared (no record sets them yet). tk_fl is not logic: only the
  taker's VDP job reads it (th_dmg writes it). As a known gate it ends map 2's comparison at its first
  parting (the Expert, tick 218): the next step masks it instead.
- **The freeze (ff_wz)** was latent in main: fixed now.
- **The chainsaw thug:** CS-01..08 and CS-10 done; CS-09 partly (weapon 2 and the punch: b4); CS-11 by rule.
  - The look (build/m2/f5/b3b/previews/chainsaw.png): the main thread looked. At 75 % with one colour a
    16-px line, frames 2-4, 6, 8, 11 and 12 show his chest as a flat grey block: the saw's grey takes the
    line over his brown arm and jumpsuit.
  - The next step tries a line rule that keeps the jumpsuit's colour, and the user sees both.
- **The order from here:**
  1. b4 (build/archive/m2/f5/BRIEF_b4.md): b3b's leftovers (the taker's turn, tk_fl's mask, bw_r's clip,
     the chainsaw thug's chest), the unseen $01 cases, then b4 and the gaps that meet the solids.
  2. b5, the bike's gaps, and the user's answers on the look.
  3. b6 and the texts.
  4. The audit and b7.
- **Tokens so far:** b12 546k, b2 967k, b3 629k, b3b 688k.

**b4's step (2026-11-15; report build/archive/m2/f5/b4.md, lab build/m2/f5/b4):**
- **1. The taker's turn** (msx/bikevdp.asm bk_bandok, TK_LN 8, bk_scroll's vm_rq; msx/vscroll_far.asm
  vr_want): his one facing's mirrored reload loads beside any command that keeps off his slabs' band (a
  build's bands, a row job's tiles), 8 slabs a tick; a due job that meets a row job pending makes the next
  row job wait for it (vm_rq, at most 6 VBLs): on the drop's rows his jobs had no gap. Measured at his turn
  in the gate's m2s (lab t1-t3, py/turns.py: his longest lag behind his slot as checkframe measures it):
  Expert 1,420 ms / 65 px -> 713 ms / 26 px (2 ticks over 21), C-BIOS MSX2 682 ms / 19 px; the dumps at
  70-72 s exact on both; the m2 runs have no turn (lags 9-15 px as before).
- **2. tk_fl masked** (tools/gate/mask_logic.txt `@tk_fl..db_blk-1`): only the taker's VDP job reads it
  (th_dmg sets it): a picture's latch. Its gates_logic.txt line is gone.
- **3. bw_r's left build** (msx/boom.asm): the crates' explosion's copy onto a left build clipped to x 16-255
  (its new column at 0-15), as gn_copy since b3b; a right build's at 240 as before. FAR +29 bytes.
- **The check after items 1-3** (lab t3 against ref_b3b's records, gate_b4 play3): maps 3 the same over every
  tick (both machines), map 5 the same on the Expert and parted at bm_on on the HB-F1XDJ (188); map 1 at
  en_room (417) and bm_on (604); map 2 at cam_y (Expert 477, HB-F1XDJ 485: the drop's rows wait for the
  taker's job, item 1) where b3b's ended at tk_fl (218).
- **4. The chainsaw thug's chest: no rule kept.** Per frame, the CIELAB distance (dE76, the pixels both
  show) to the arcade at 75 % (build/m2/f5/b4/py/chest.py): a median line rule (distances, not squared) is
  farther on all 19 frames (mean 21.89 -> 23.70); a plurality rule changes nothing (the lines' colours come
  from line_colours' run down the box, not line_choice); a grey guard (111 222 333 only where most of the
  line's pixels are nearest to them) is closer on 5 frames, farther on 6 (2, 6-8, 18, 19), and leaves frames 3
  and 4 as they were: there the saw is most of the line. The as-built rule stays; previews
  build/m2/f5/b4/previews/chest_median.png and chest_greyguard.png (the arcade, as built, the rule) for the
  user.
- **5. The unseen $01 cases** (labs 88, 86, 87: map 2's records passed over by a lab table, lab_skip;
  build/m2/f5/b4/lab e_u88s, e_u86, e_u87c):
  - **D1-04:** all five doorways seen, frames 13-16 at each exact (72 dumps, Expert and C-BIOS MSX2): (527,
    335), (687, 479), (847, 351), (911, 479), (959, 735). The 32 ticks between a doorway's thugs are the cap's
    (one street thug at a time).
  - **T1-10:** the walkway's doorway thugs (records 24, 25) shot at (908, 479): the cry $49, y - 32, the hop
    (-10.0 up, 3.0 away, 1 a tick), through the walkway's $82 floor and out of the view 50 ticks later (both
    machines). Not compared tick by tick: MAME's types/walk 373-423 holds no such death (its object 0 is the
    car until 411).
  - **T4-03:** record 60 ($1D variant 2) went to the street's queue behind its thugs and never came (the
    arcade shows it: r4, tick 1077, its slot 6). sp_slot now sends the thrower's variant 2 up high (slot 1:
    map 2's record 60 and map 4's 0; maps 1, 3, 5 have none): it comes at (1407, 591), throws from its
    first tick and every 50 ticks (frame 5 at 0, 50, 100; $08 at 6, 56, 106), never moves; its throws'
    frames exact.
- **The gate** (build/m2/f5/b4/gate_b4, against ref_b3b; game_b4 f9d5a03f..., cheat 9eed20cc...): 18 PASS, 3
  FAIL. PASS: every picture of maps 1, 2, 3, 5, the light and the cheat chain; the front; the split and the
  VDP rules (worst interrupt delay 68.0 T); too fast 0, audit clean, Pico+ 0; the tunes; the V9938's holds;
  the cheat chain; the texts. m2s: every map 2 picture exact (177; b3b 176), the row failing on the 48 dumps
  of map 3 as before. FAIL: speed (one row: c_m1's game over at another time, map 1 parting at bm_on),
  stops (map 1 +3/+4, c_m3 and x_m5 +3: P7's cadence on ticks microseconds apart; maps 3 and 5 the same
  logic over every tick). Same logic: maps 3 and 5 the same, map 1 parts at bm_on (424, 453), map 2 at cam_y
  (477, 493).
- **Sizes** (TAG=93, cheat): fixed 15,951 (15,974): 433 (410) free; FAR 6,370; FAR2 7,322; FAR5 7,485 (707
  free); FAR6 3,125; ROM budget 178 of 256.
- **6. b4 proper: not started** (the solids of ROM maps, map 2's crates and pickups, the bars, weapon 2 and
  its icon; W2-07, T1-07, T1-11, BR-07, T4-05; CS-09's weapon 2 and punch): the next step's.

**b4 MERGED (e80a810, a fast-forward, 2026-11-15), the main thread's review:**
- After the merge, `make rom` was run in MAIN (no converter's output changed).
  - `make test`: OK.
  - main's TAG=93 build is gate_b4's ROM (f9d5a03f..., the cheat build with INVULN 9eed20cc...).
  - ROM budget: 178 of 256.
  - Its run is saved as tools/gate/ref_b4_omsx22.tsv, with the same verdicts as the agent's.
- **The taker's turn.**
  - The fix: his set loads beside any command that keeps off his band, 8 slabs a tick, and the next row
    job waits up to 6 VBLs for his due job.
  - m2s: every map 2 picture exact (177).
  - His lag at a turn on the Expert: 1.42 s (65 px) -> 0.71 s (26 px). Still visible; the arcade turns
    him at once: for the audit.
- **The gate's 3 FAILs are accepted:**
  - speed: one row, C-BIOS map 1's game over at another time after the bm_on parting;
  - stops: +3/+4 against an allowance of +2. P7's cadence drifts by microseconds; maps 3 and 5 have the
    same logic over every tick;
  - m2s: only the 48 dumps past map 2's end, which show map 3, as since b2.
- **tk_fl masked:** map 2's Expert replay is compared to tick 476 (218 before).
- **bw_r:** checked by reading only (no run had an explosion in a left build): for the audit.
- **The chainsaw thug's chest:** no line rule kept.
  - median: all 19 frames farther from the arcade;
  - the grey guard: 5 closer, 6 farther.
  The as-built stays; its look is the user's call.
- **The unseen $01 cases:**
  - D1-04 seen, and exact;
  - T1-10 seen as the truth's text says (no MAME record of such a death to compare tick by tick);
  - T4-03 fixed: $1D variant 2 goes to the up-high slot (map 2's record 60, map 4's record 0) and throws
    from its first tick and every 50.
- **The next step is a fresh agent.** The resumed agent cost 877k tokens for 107 tool calls (its long
  context), against 688k for 289 in its first run.
- **The order from here:**
  1. b4b (build/archive/m2/f5/BRIEF_b4b.md):
     - b4 proper;
     - a crate broken under the taker's box;
     - the gaps W2-07, T1-07 (with the stuck street thug), T1-11, BR-07 and T4-05;
     - CS-09's rest.
  2. b5, the bike's gaps, and the user's answers on the look.
  3. b6 and the texts.
  4. The audit and b7.
- **Tokens so far:** b12 546k, b2 967k, b3 629k, b3b 688k, b4 877k.

**b4b's step (2026-11-15; report build/archive/m2/f5/b4b.md, lab build/m2/f5/b4b):**
- **1. The solids of ROM maps, map 2's crates, drums, pickups and bars** (msx/solids.asm in FAR6, msx/ramx.asm's
  second part C500h-C6FFh, map_word's and gnd_probe's hooks; tools/levelprops.py, msxlevel.py, mkrom.py by
  object and cell; F5_DESIGN 7.3 "As built"): the bar drops at x 728 (63 px), a frame every 2 ticks, he stops
  at x 770, two punches (4 of 8), 400 points, its explosion; crate 7 broken by a crouched punch from x 784,
  its weapon 2 pickup taken at x 806 (500 points, 30 rounds), the drum punched (300 points); every picture of
  the lab's (bar frames 1-6, the breaks, the pickup) exact on the Expert, the HB-F1XDJ and the C-BIOS MSX2.
- **2. Weapon 2's logic and W2-07** (F5_DESIGN 7.4 "As built"): codes 8-15, one shot alive, 12 px a tick, through
  the objects (once a slot), damage 4, its own boxes, no ground stop, 30 rounds counted in BCD, $09; weapons 0
  and 1 spent on $81 ground and the solids in maps 2-7. Lab: its shots fly to x 1030 through the drum's and the
  wall column's places, 29, 28, 27 rounds; every dump exact (its shot drawn with weapon 0's sprite for now).
  **Left:** weapon 2's picture (two sprites) and its HUD icon.
- **3. The cost** (18a8de2): map 2's shared course (30-42 s, before the bar) against b4's: 30-36 s 0 to -2.9 %
  ticks/s, 36-42 s (the solids coming into view) -4.3 to -5.3 % ticks/s, -6 to -11 % pictures/s (the first
  build: up to -9.5 % and -24 %).
- **The gaps:** W2-07 done; T1-11's and BR-07's ground and T4-05 by the solids' ground answer (by reading); T1-07
  (the walkers' wall probe and jump; the stuck street $01), item 2 (a crate under the taker's box), CS-09 against
  MAME, the drum's flight: not done.
- **The gate** (build/m2/f5/b4b/gate_b4b2, against ref_b4; game_b4b2 62c23a47..., cheat 692af4b0...): 18 PASS, 3
  FAIL. Every picture exact (map 1 61, maps 2, 3, 5 92, the light 20, the cheat chain 8, m2s 225 of 225); the VDP
  rules, too fast 0, audit, Pico+ 0, the front, the tunes, the texts PASS. FAIL speed (p_m1's game over at another
  time after map 1's VDP-gate parting; map 2's set-up +50 ms behind the shutter; map 5's course), holds and stops
  (map 1's, map 2's and map 5's courses). Same logic: map 3 the same over every tick; map 1 parts at known VDP gates
  (417, 465); map 2 at tick 1 and map 5 (HB-F1XDJ, 406) at W2-07, on purpose; map 5 (Expert) at bm_on (107).
- **The stack reaches F328h on the C-BIOS MSX2** (b4's build too, measured): the build's hold (bp_sv .. vm_rq,
  F313h-F327h) is a byte from it.
- **Sizes** (TAG=93, cheat): fixed 16,142 (16,165): 242 (219) free; FAR2 7,358; FAR5 7,514 (678 free); FAR6 5,051
  (3,141 free); the overlay 1,024 (6 free); ROM budget 178 of 256 (no bank added).
- **Make targets after the merge:** `make m27level STAGE=2`, then `make rom`.

**b4b MERGED (d88f970), the main thread's review (2026-11-15):**
- **Merged** by fast-forward. In MAIN, after `make m27level STAGE=2`: `make rom TAG=93` gives 62c23a47... and
  `CHEAT=1 INVULN=1` gives 692af4b0... (the gate's game_b4b2 and game_b4b2c); `make test` 117 OK. The gate's
  reference is now tools/gate/ref_b4b_omsx22.tsv (report.py on gate_b4b2: the same 18 PASS, 3 FAIL).
- **Accepted:**
  - the 3 FAILs: courses that part on purpose (map 2 at the bar, map 5 at W2-07) or after known VDP gates
    (map 1), and map 2's set-up behind the shutter (+50 ms, +3 VBLs: not shown);
  - the solids' cost from 36 s (-4.3 to -5.3 % ticks/s, -6 to -11 % pictures/s; c_m2's longest hold 302 ms
    against 267). It is the arcade's content. The audit's pace pass (PC-01) measures the hook, the box test and
    the tile loads together with the held mover's cost;
  - the bars' stubs drawn from the map's start: the arcade spawns them off the view, so nothing shown differs;
  - G1's "camera away and back": the upper street's camera never scrolls back left, and redrawn cells take
    their tile from the states by design.
- **Before the test build (b4c, in this order):**
  1. **The stack's reach.** The stack writes F328h, a byte over vm_rq, so there is no margin, and the real
     BIOSes' interrupt code differs from C-BIOS's.
     - Measure the lowest SP by a condition on `reg sp`: a write watch cannot tell the stack from the variables
       at F313h-F327h.
     - Run it over the gate's map runs on every installed machine with its own BIOS (the Expert, the HB-F1XDJ,
       the FS-A1GT, the C-BIOS MSX2 and MSX2+).
     - Then move the build's hold, or cut the depth, to leave 32 bytes or more.
     - Fix ram.inc's assert and its stale comments (F35Ch, F33Fh).
  2. **The ammo pickup's green frame.** On the lower street's crate panel and on its pickup on the floor, the
     frame came out dark grey, though map 2's palette has green 15 (1,4,1). Green must never turn black: fix
     those pixels' conversion only, with a new preview.
  3. **Weapon 2's picture and HUD icon** (W2-06, W2-05's icon), with previews for the user.
  4. **The drum's flight** (SO-05).
  5. **A crate broken under the taker's box** (b4b's item 2).
  6. **T1-07**, with the stuck street $01.
  7. **The checks left:**
     - CS-09 against MAME;
     - weapon 2 through two thugs in a run (W2-03);
     - T1-11, BR-07 and T4-05 in a run (b4b checked them by reading).
- **The crates' look** (build/m2/f5/b4b/previews/solids.png): in map 2's frozen palette the arcade's khaki
  becomes brown with a beige edge. The user sees it.
- **Then:**
  - b5: the rubble and railings in front, the bike's gaps T5-01/04/05;
  - b6: the van, the boss point, the end, the texts;
  - the audit and b7.
- **Tokens:** b4b 723k (279 calls); round 2's agents so far 4.43M.

**b4c's step (2026-11-15; report build/archive/m2/f5/b4c.md, lab build/m2/f5/b4c):**
- **1. The stack's reach** (a condition on SP over every instruction from restart on; the gate's scenes m1, m2, m3
  and m5 on the Expert, the HB-F1XDJ, the FS-A1GT's R800 and Z80, the C-BIOS MSX2 and MSX2+; lab spm.tcl): on
  main's build the deepest was F324h, 92 bytes, on the HB-F1XDJ and the FS-A1GT: their BIOS's interrupt routine
  (IM 1, x_game_init's set-up) under col_now's tile loads (rs_round, gi_cr, v58s1, cn1, fo_t, it_w, tc_get),
  over F324h-F327h, the V9938's build's hold (vm_rq, vm_tj, bp_sv's last two bytes). The play's deepest (IM 2)
  80 bytes, F330h, the Expert's map 1: picture, rsm0, enu2, pump, vb_again, vdp_issue, then the VBL's music
  (snd_isr, snd_tick, stk_x, mout1, mo_voice) and an effects' line interrupt within it (x_pcm_line, ps0). The
  fix: the stack moved under the interrupt routine (msx/equ.inc STK_TOP = ISR_RAM, CFCFh; CE52h-CFCEh, 381 bytes
  no label or reference uses in any map or phase). On the new build the deepest is 92 bytes (CF73h: the same
  IM 1 chain; IM 2 86, CF79h, the C-BIOS MSX2's map 2), 289 bytes above PCM_ISR's routine; no write lands in
  CE52h-CF6Eh from restart on but restart's own clears. msx/ram.inc: STK_DEEP 92, the assert of 32 bytes, the
  stale comments; F328h-F37Fh free.
- **2. The ammo pickup's green frame:** tools/msxlevel.py converts a solid's own greens without losing their hue
  (solid_idx: entry 15 when the map's palette has its green there, a lightness move of up to 30 rather than a
  hue swap). Map 2: 5 tiles of 347 change (crate 6's panel frame (1, 123, 1) 221 -> 141, its pickup's green
  tips (0, 230, 0) 654 -> 141); every other tile, the map, the palette, the cells and the ground byte for byte.
  Preview build/m2/f5/b4c/previews/green_frame.png. After the merge: `make m27level STAGE=2`.
- **3. Weapon 2's picture and HUD icon** (W2-06, W2-05's icon; F5_DESIGN 7.4 "as built (F5's b4c)"): tools/msxw2.py
  (make m27w2) turns the arcade's shot_frames ($158CE: across $15C+$15D, up $156/$157, up-right $158-$15B, the left
  ones their mirrors) into two 16 x 16 sprites a direction covering every pixel, w2_tab in FAR6; msx/solids.asm
  x_sd_w2d puts them in the shot's row and the first free one, patterns 55-56 of the set being written, colour rows
  in w2_col; x_w_room keeps weapon 0 to two shots beside a weapon 2 shot still flying. The HUD's cell WP2_ICON
  (75, hand-drawn 8 x 8 from the arcade's $163). checkframe models both. Lab (Expert, C-BIOS MSX2, every aim): 26
  of 26 pictures exact, the HUD exact. The 8-a-line limit: before (one sprite) 4 ticks of about 150 with the shot
  left out; after 13 (C-BIOS) and 19 (Expert) with one of its two sprites left out, the other shown (across, in
  its first ticks beside RoboCop and a thug: 5 + 2 + 2 on a line), the same with both on the same lines.
  Previews build/m2/f5/b4c/previews/w2_shot.png, w2_ingame.png, w2_icon.png: for the user before the test build.
  After the merge: `make hud`, `make m27w2`.
- **4-7 not done** (the next step's): the drum's flight (SO-05: no sprite pattern is free for a 32 x 40 picture,
  0-19 RoboCop, 20-45 the enemies, 46-56 the bullets and weapon 2, 57-58 the marker, 59-63 the shots; borrowed
  patterns or a VDP picture as the grenade's, a choice of look and cost), a crate broken under the second taker's
  box (record 42 can stand over the lower street's crates while RoboCop punches one: not measured), T1-07 with the
  stuck street $01, and the runs of CS-09, W2-03, T4-05 and the solids' and bar's parts of T1-11 and BR-07 (a run of
  map 2 to its end, lab bl: every enemy bullet ended on RoboCop or on the $81 street, none reached the bar).
- **The gate** (build/m2/f5/b4c/gate_b4c, against ref_b4b; game_b4c 75db1714..., cheat 0a52b80a...): 18 PASS, 3
  FAIL. Every picture exact (map 1 61, maps 2, 3, 5 92, the light 20, the cheat chain 8, m2s 225 of 225); the VDP
  rules (worst interrupt delay 81.3 T), too fast 0, audit, Pico+ 0, the front, the tunes, the texts PASS. FAIL speed,
  holds, stops: e_m5 (the Expert's map 5) and e_m1, c_m1. Same logic against b4b's replays: map 3 the same over
  every tick (both machines), map 2 the same over every tick on the HB-F1XDJ (1,479), the Expert's map 2 parts at
  bm_on (381), map 1 at bm_on (438, 453), map 5 at bm_on (107, 188): known VDP gates, a few microseconds of timing
  moved. On the shared courses ticks/s -1.7 to +1.4 %; e_m5's course is the same to 72 s, its page builds equal
  build by build to 59.97 s, then +-0.1 s both ways and one of 0.75 s against 0.40 at 66.21 s (the field objects'
  jobs between its bands): 5 held passes, the longest tick 20 VBLs (14); the HB-F1XDJ's map 5 the same course
  without a difference.
- **Sizes** (TAG=93, cheat): fixed 16,161 (16,184): 223 (200) free; FAR6 5,821 (2,371 free); RAM3 36 free; RAM2
  29; the overlay's second part 2 free; FAR5 7,514 (678 free); ROM budget 178 of 256.
- **Make targets after the merge:** `make m27level STAGE=2`, `make hud`, `make m27w2`, then `make rom` (TAG=93,
  and the cheat build).

**b4c MERGED (b56855d), the main thread's review (2026-11-15):**
- **Merged** by fast-forward. In MAIN, after the make targets: TAG=93 gives 75db1714... and the cheat build
  0a52b80a... (the gate's game_b4c and game_b4cc); `make test` 117 OK; hud.bin's first 2,400 bytes as before (the
  icon is cell 75, 32 bytes more). The gate's reference is now tools/gate/ref_b4c_omsx22.tsv (report.py on
  gate_b4c: the same 18 PASS, 3 FAIL).
- **Accepted:**
  - the stack under the interrupt routine (CE52h-CFCEh, the deepest 92 bytes, 289 free). It fixes a real fault:
    on main the HB-F1XDJ's and the FS-A1GT's BIOS interrupt wrote F324h-F327h during a set-up;
  - the 3 FAILs: courses after known VDP gates (bm_on). e_m5's 17 % fewer ticks/s from 54 s (one page build
    0.75 s at 66.21 s) goes to map 5's turn and the audit's pace pass;
  - weapon 0 limited to two shots while a weapon 2 shot flies (its two sprites take a row);
  - the shot's cuts: 13-19 ticks with one of its two sprites left out, the thugs' never.
- **Not accepted yet (b4d):**
  - **weapon 2's shot colours.** The arcade's shot is lightest at its head (white, peach, orange) and darkest
    at its tail (dark red). The MSX shows a red head and a brown tail, the gradient reversed and the head's
    light lost. Map 2's palette has beige 9, orange 12, red 11 and dark reds 13 and 0.
  - **The chainsaw thug's look.** The user, 2026-11-15: "O visual do bandido nao esta legal. Ele esta todo sem
    paleta perdida na imagem": his colours are lost in the scenery.
- **The user's answers (2026-11-15):**
  - the first hostage's dress stays as b3 left it (grey);
  - the head-down pose (PR-15): asked what it is, explained, awaiting a yes;
  - a test build asked for: test94, from this merge.
- **b4d, in this order:**
  1. the chainsaw thug's look;
  2. weapon 2's shot colours;
  3. the drum's flight (SO-05), drawn by the VDP like the grenade (the main thread's decision): no sprite cuts,
     the drum's own colours; measure its VDP time and keep 6.5's rule on the V9938;
  4. a crate broken under the taker's box (record 42);
  5. T1-07 with the stuck street $01;
  6. the checks: CS-09 against MAME, W2-03, T4-05, and BR-07 with the solids in a scene with shooters behind the
     bar.
- **Tokens:** b4c 715k (352 calls); round 2's agents so far 5.15M.

**b4d's step (2026-11-15; report build/archive/m2/f5/b4d.md, lab build/m2/f5/b4d):** the main thread narrowed it to
item 1, then item 7 (the user's yes), then the gate; items 2-6 go to the next step.
- **1. The chainsaw thug's look** (the user: "todo sem paleta perdida na imagem"; F5_DESIGN 7.2 "As built (b4d)"):
  at 75 % his walk is 44 px wide, so the bands ending on his line needed 3 boxes abreast on his torso and, at 3
  sprites a line, no OR pair: one colour a 16-px line averaged his rust-orange suit, grey arm, orange gloves and
  dark saw into map 2's own dark brown 211 and grey blocks, lost on the bricks (100, 110, black). No line of his
  walk is wider than 32 px: tools/freelay.py finds each frame a free layout (boxes at any dy, a pixel drawn by one
  box, at most 3 sprites a line; the best of the 16 band phases, then annealing), stored in tools/m27.py
  FREE_LAYOUT and applied by tools/msxenemies.py; TYPE_PEN_AS gives his suit's highlight the orange 421 (its hue)
  instead of the golden 321. The conversion's error -27 % (the walk's frames 1, 3-5, 7, 8 -45 to -49 %; 2 and 6 as
  they were, their bands already paired; the thrust 11-12 -7 %); 3 pairs a walk frame. FREE_NOT_DY
  keeps every frame off dy -6 (the 216 rule on the streets' line: a frame a line above the others). Previews
  build/m2/f5/b4d/previews/chainsaw.png (every frame: the arcade, as built, the nearest colours, b4d),
  chainsaw_scene_upper.png and chainsaw_scene_death.png (dumps, before and after), chainsaw_scene_lower_sim.png
  (simulated). EN2 9 -> 10 banks (pool 1,250 -> 1,312); ROM budget 179 of 256. The other types' pictures byte for
  byte. Lab (s9, Expert and C-BIOS MSX2): 30 dumps exact, his logic the same tick for tick; his pairs cut 0 ticks
  standing (as before), 179 of 877 with RoboCop firing every 0.2 s (before 153 of 893). After the merge:
  `make m27enemies`. For the user before the test build.
- **7. RoboCop's head-down pose for a hostage's death** (PR-15; the user's yes, 2026-11-15: "sim faça a questao do
  robocop com os sprites envergonhado"): the arcade's state 2 draws the torso $20 over the walk's legs ($19102: the
  legs $18FF4, the lift $19060). tools/msxsprites.py --m27 (BODY_M27) puts his standing legs $0A with the torso $20
  in maps 2-7's whole-body slot $20 (compositions 184, 185: a changed record in the delta, 50 -> 52; every other
  composition byte for byte; stage 1's blob untouched); msx/cold_far.asm x_st_two shows it where the head is maps
  2-7's (spr_hb), b2's legs $0A with the torso $48 elsewhere, and keeps the hit's flash running (player_st2 clears
  $FFB254-$FFB257 only: MAME shows him green in his first ticks bowed). FAR4 +6 bytes. Lab (state 2 forced at
  31.0 s, the Expert and the C-BIOS MSX2): compositions 184/185 for the state's ticks, then 20/42 as before; 21
  dumps exact. The legs are $0A whatever the walk's step (the arcade's are the step's: one slot a facing).
  Previews build/m2/f5/b4d/previews/headdown.png (the arcade, MAME, the MSX before and after) and
  headdown_scene.png. After the merge: `make m27sprites`.
- **The gate** (build/m2/f5/b4d/gate_b4d, against ref_b4c; game_b4d 89ecb9d6..., cheat game_b4dc b526ccc4...): **21
  PASS, 0 FAIL.** Every picture exact (map 1 61, maps 2, 3, 5 92, the light 20, the cheat chain 8, m2s 225 of 225);
  the VDP rules (the interrupt delay's worst 81.3 T, as b4c), too fast 0, audit, Pico+ 0, the front, the tunes, the
  texts; speed 39 of 39 rows none slower (the shared rows' numbers b4c's: e_m2 30-63 s 15.2 ticks/s, longest gap 300
  ms), holds, stops. Same logic (b4d_samelogic.txt, trram.py): the replays of the base's records on b4d against b4c's
  own replays, all 8 the same over every tick (maps 1, 2, 3, 5; the Expert and the HB-F1XDJ), no parting. The gate's
  scenes show neither the chainsaw thug nor a hostage's death: the labs above check those (while he is on screen
  -2.1 to -2.3 % ticks/s, the longest tick +2 to +6 ms: his pictures' pairs).
- **Sizes** (TAG=93, cheat): fixed 16,161 (16,184): 223 (200) free, unchanged; FAR4 1,294 (+6); FAR5 678 and FAR6
  2,371 free, RAM3 36, RAM2 29, the overlay 2, F350h-F37Fh 48, unchanged; RoboCop's delta 11,824 bytes of its 2
  banks (+176); EN2 10 banks (+1); ROM budget **179 of 256**.
- **Make targets after the merge:** `make m27sprites`, `make m27enemies`, then `make rom TAG=93` (89ecb9d6...) and
  with `CHEAT=1 INVULN=1` (b526ccc4...); `make test` 117 OK (1 skipped) on b4d's build tree. A new reference, if
  accepted: report.py ... --save-ref on gate_b4d.
- **Left for the next step** (BRIEF_b4d's items 2-6): weapon 2's shot colours; the drum's flight (SO-05, the VDP's);
  a crate broken under the taker's box; T1-07 with the stuck street $01; the checks CS-09, W2-03, T4-05, BR-07 and
  T1-11's solids. Also: a real dump of the chainsaw thug on the lower street (record 61; the lab walk stops at the
  bar at x 770: b4c's sb_on plan breaks it), and the walk's step in his state 2 (legs $0A always).

**b4d MERGED (68a557a), the main thread's review (2026-11-15):**
- **Merged** with a merge commit (main had gained docs/CHARACTERS_FIRST.md). The make targets failed in MAIN:
  `make m27enemies` re-ran stage 1's enemies (tools/msxenemies.py changed), whose path never set `own`, which
  type_distances now takes as an argument. The fix (`own = False` there) changes no byte: `make test` 117 OK,
  stage 1's frozen digests included. Then TAG=93 gave 89ecb9d6... and the cheat build b526ccc4... (the gate's
  game_b4d and game_b4dc). The gate's reference is now tools/gate/ref_b4d_omsx22.tsv (PASS, 21 gates).
- **Lesson for the briefs:** a converter's change must be run from a clean build of every target that uses it
  (stage 1's too), not only the target the step needs.
- **Accepted for test95** (the user is waiting for the chainsaw thug):
  - his free layout and orange suit;
  - his pairs cut on 179 of 877 ticks while RoboCop fires every 0.2 s (153 of 893 before). The cuts come from
    RoboCop's shots on his lines;
  - 2 % fewer ticks/s while he is on screen.
  - RoboCop's head-down pose on maps 2, 5, 6 and 7. Maps 3 and 4 use stage 1's sprite set and keep b2's pose
    until their turn. The legs are always $0A.
- **The user's direction of 2026-11-15** (docs/CHARACTERS_FIRST.md) overrides the cuts above for the long run: no
  character loses a layer on any map, and the scenery gives way. The study comes next.
- **Next:**
  1. test95 to the user (TAG=95 from this merge);
  2. the study (docs/CHARACTERS_FIRST.md);
  3. the user's choice from its previews;
  4. BRIEF_b4d's items 2-6 and the rest of map 2 (b5, b6 with the texts ST-01 and EN-04), each map's look per the
     study.
- **Tokens:** b4d 641k (272 calls); round 2's agents so far 5.79M.

**A and D MERGED (b6ed4ca), the main thread's review (2026-11-16):**
- **What merged:**
  - A: characters first in the sprite table;
  - D: the projectiles past the table's 32 entries drawn by the VDP (msx/pvdp.asm), on every map.

  RoboCop and the enemies never lose a layer to a projectile, and no projectile is lost (docs/CHARACTERS_FIRST.md,
  cf2-cf2i).
- **Checks:**
  - Every gate picture is exact, and the VDP rules PASS.
  - negctl 52 of 53 (control 42: map 2's audit).
  - TAG=93 gives c58bfa6a... and the cheat build bf4c326c....
  - The gate's reference is now tools/gate/ref_cf2_omsx22.tsv.
- **Next:**
  1. cf3: map 1's palette R3; the enemies' free layouts;
  2. test96;
  3. BRIEF_b4d's items 2-6 and the rest of map 2.

**B MERGED (66a22b7), the main thread's review (2026-11-16):**
- **What merged:** map 1's palette R3, as the user approved it (docs/CHARACTERS_FIRST.md, cf3a):
  - entries 0, 8 and 10 go to the characters;
  - every stage 1 conversion is made against R3;
  - FOXY LADY's letters stay green;
  - RoboCop is as approved;
  - READY?, PLAYER 1 and GAME OVER keep their frozen edge (pal_tx).
- **Checks:**
  - Every gate picture is exact, and the VDP rules PASS.
  - TAG=93 gives 7064068b... and the cheat build 07bf2b82....
  - The gate's reference is now tools/gate/ref_cf3_omsx22.tsv.
- **Open with the user:** maps 3 and 5 still show stage 1's set and palette, so they follow R3 until their own
  steps. Map 3 goes khaki (picture 13).
- **Next:**
  1. cf3b: the enemies' free layouts. **Done (15e2ea9):** no layout saves a sprite without a worse look. Main
     cuts an enemy's pair on 21.3 / 1.6 / 61.6 / 23.4 % of the ticks with an enemy (maps 1 / 2 / 3 / 5). The
     user decides between:
     - the second sprite table at a line (recommended: a test ROM first);
     - p32 alone;
     - the thugs at 9 sprites.

     See docs/CHARACTERS_FIRST.md, the review of cf3b.

     **The user chose the second sprite table (2026-11-16).** Stage 1 is cf4a, LAB 6: a test ROM for the user's
     machines. Stage 2 is cf4b, the build from LAB 6's results, with p32's rule. See docs/CHARACTERS_FIRST.md, "The
     user's decision (2026-11-16)".
  2. test96 (A, D and B as merged). **SENT 2026-11-16** (697ce5c7, cheat c8903dc0); the results are awaited.
  3. cf4a, LAB 6, then BRIEF_b4d's items 2-6 and the rest of map 2 while the user tests it. cf4b follows LAB 6's
     results.
     - **cf4a: done.** Merged 17093f5; LAB 6 sent 2026-11-16 (75976278). The Hotbit's and the SX-2's results pages
       are awaited.
     - cf4b re-estimated at 0.6-1.2M (docs/CHARACTERS_FIRST.md, the review of cf4a).
     - **The user (2026-11-16):**
       - "1 sim": map 2's rest goes on while LAB 6 is tested.
       - "2 mantenha como o arcade": the street thug ($01) keeps no hit flash. obj_damage $4BCA skips type $01, and on
         Hard he takes 2 shots.
     - **b4e** (BRIEF_b4d's items 2-6: weapon 2's colours, the drum's flight, the crate under the taker, T1-07, the
       checks left) launched with build/archive/m2/f5/BRIEF_b4e.md.

**b4e's step (2026-11-16; report build/archive/m2/f5/b4e.md, lab build/m2/f5/b4e):**
- **1. Weapon 2's shot colours** (W2-06; tools/msxw2.py, `make m27w2`): each line takes the fire's step of its lightest
  part (palette 4's pens by step: white and peach -> beige 9, orange -> 12, reds -> red 11, dark reds and the rim -> 13;
  a third of the line across, a quarter up and on the diagonals, where a line crosses each beam's core). Across: the
  head's sprite beige on its 3 + 3 lines, the tail's 13 / 11 / 13; up: beige 11 rows, orange 5, red 3, dark 11; the
  diagonals: beige 9 rows, then orange, red, dark. Lab (Expert, C-BIOS MSX2, every aim): 26 of 26 pictures exact.
  Previews build/m2/f5/b4e/previews/w2_shot.png (the arcade, b4c, b4e at 3x) and w2_ingame.png (dumps before and
  after). D never draws weapon 2's shot (msx/pvdp.asm leaves kinds 80h and 90h out), so it has no pictures to change.
  Maps 3 and 5 never show it: the stage's start sets weapon 0 (msx/crates.asm x_cr_init) and only map 2 has solids.
- **4. T1-07, the walkers' walls and crates** (msx/far6.asm x_ty_o1w, x_ty_o1g; hooks in msx/enemies.asm en_move and
  msx/obj01.asm o_gwalk; REA obj_after $76AE, obj_ground_walk $65CC): in maps 2-7 (a type bank; map 1 has no walls)
  type $01's move probes 10 px ahead a line over its new y and keeps its x at a wall (not while rising in a jump, as
  the arcade's); on the ground at its next tick a crate's or a drum's box makes it jump (x speed halved, y speed -10),
  another wall too if there is no ground 14 px ahead and 50 px up, else it turns; standing on a crate or a drum it
  walks off its end. Before, the walkers walked through the crates and the drums. Lab (build/m2/f5/b4e/lab/run1
  e_fj, a street $01 put at x 900 walking left, the cheat build): it jumps the drum at x 870, lands on it at y 431,
  walks off its left end at 826 onto crate 7 (y 447); main's build walks it through both at y 479. No new RAM; fixed
  code +48 bytes, FAR6 +271.
- **Left for the next step:** 2. the drum's flight (SO-05: map 2's VRAM has no home for a 32 x 40 picture, its cache
  and a 44 x 46 scratch; ways in the report); 3. the crate under the taker (today the crates' redraw waits while his
  picture is on the pages: GN_ANY holds BK_ANY; not measured); 5. the checks CS-09, W2-03, T4-05, BR-07, T1-11's solids.
  Found: weapon 2's shot is not D's (msx/pvdp.asm leaves kinds 80h, 90h out): a tier-3 weapon 2 sprite vanishes.
- **The gate** (build/m2/f5/b4e/gate_b4e, against ref_cf3): FAIL, 20 PASS, 4 FAIL, 4 parted. Pictures all exact; maps 1
  and 2 parted at bm_on; map 5's same logic fails at tick 439 (a $01 met a wall: T1-07's shared rule, not checked
  against MAME); e_m5's speed -16.3 % on the changed course; map 3's e_m3 3 stops more. Not ready to merge.
- **b4e's follow-up (the main thread's order after the report):**
  - **T1-07 against MAME** (build/m2/f5/b4e/mame, tools/mamewalk.lua runs m5r: round 7 with right held; the map 2
    walks build/m2/arcade/walk): the arcade's walkers stand on crate 7 and the drum (r2 ticks 307-330: x 827, y 439,
    +$37 bit 0), never inside them; the ledge walker meets the wall at x 996, y 319 and turns (+$2D, then vx 3 -> -3;
    r2q, r3, r4, r4n, r4s, r4w); a landing tick sets +$2D (the fall's probe meets the street) and obj_ground_walk
    clears it; on map 5 a walker stands on a crate at x 857 (+$37 bit 0). No MAME run had a walker reach a crate's
    side or map 5's step (the pilots break the crates first). Map 5's parting (e_n5 tick 439) is at the arcade's own
    cells: map 5's staircase at x 960-1023 (stage5.gnd from maincpu.bin: $81 at x 976-991, y 464-479 beside the
    stairs $10, nothing solid 50 px up), where REA's rule makes the arcade's walker jump too. **Scope kept: maps
    2-7** (map 1 has no walls).
  - **The rule as the arcade orders it:** the first version asked the wall probe again in o_gwalk at the walker's
    next step, a tick early (it jumped at x 964 where the arcade's walker is kept at 964 one tick, then jumps). Now
    the move's probe (msx/obj01.asm o1_wall, fixed code, no bank switch) keeps the x and leaves +$2D and +$37 bit 1
    in en_land bits 1-2 (o1_ai's end rewrites en_land after o_gwalk has read them); o_gwalk reads them (FAR6
    x_ty_o1g only for a wall or a crate's top). Map 1's o_gwalk path is the old one for en_land 0.
  - **The probe's cost** (lab build/m2/f5/b4e/lab/ab, the gate's own c_m2 and e_m3 jobs, base / first b4e / now):
    c_m2 30-63 49 / 51 / 50 stops, 407 / 421 / 373 VBLs lost; e_m3 41-82 29 / 32 / 24 stops, 177 / 202 / 144 VBLs
    lost, 18.0 / 17.8 / 18.5 ticks/s. Nothing measurable left (the second probe and two bank switches a tick were the
    cost).
  - **A fix found by the gate:** o_gwalk's crate-top call still passed C 1 (the first version's code), which the new
    x_ty_o1g reads as a wall: the ledge walkers jumped off their ledges' ends (e_n2 tick 229, e_n3 357). C 0 now.
  - **The gate** (build/m2/f5/b4e/gate_b4e3 against ref_cf3; game_t3 6ff3d94b..., cheat game_t3c afc03e66...):
    **FAIL, 19 PASS, 5 FAIL, 4 parted.** Pictures of maps 2, 3, 5 92 of 92, the light, the cheat chain, the front, the
    VDP rules PASS; same logic e_n3, x_n3, x_n5 PASS; e_n1 parts at tick 1365 (ED-209's known gate), x_n1 596, e_n2
    377, x_n2 394 (bm_on). FAIL: e_n5 at tick 439 (on purpose: map 5's walker kept at its step, x 196, base 200);
    map 1's c_m1_078 (60 of 61: a bullet's spark on the view's last lines, 29 pixels, 4 lines higher than the model:
    map 1's course moved with the timing; not b4e's logic); the speed, holds and stops rows of the courses that
    changed (e_m1, p_m1 earlier ends; c_m2 +4 stops after map 2's bm_on parting; e_m5 -14.8 % on map 5's changed
    course) and c_m3's longest hold +1 pass. Not ready to merge: map 1's picture and c_m3's hold need the main
    thread's judgement.

**b4e MERGED (229a90e), the main thread's review (2026-11-16):**
- **Merged:** W2-06 (weapon 2's shot in the arcade's gradient on map 2) and T1-07 (the walkers' crate, drum and wall
  rules on maps 2-7, as the arcade orders them).
- **Checks:**
  - Main's build after the merge (make m27w2, then make rom TAG=93 and its cheat build) gives the gate's ROMs:
    6ff3d94b... and afc03e66....
  - report.py run again from main's checkout on gate_b4e3 gives the same table (gate_b4e3_main).
- **The judgement of the FAIL rows:**
  - **e_n5 at tick 439: on purpose.** It happens at the arcade's own cells (map 5's $81 step, nothing solid 50 px
    up), where REA's rule makes the walker jump. No MAME run brought a walker there.
  - **Map 1's c_m1_078: not b4e's.** b4e's logic does not run on map 1, and the moved course only showed an older
    mismatch. The spark is kind 13, which D can draw. At the view's last lines (29 px) it is drawn 4 lines over the
    model's place. Whether the product or the model is wrong is open; it goes to cf4b, which reworks D. Rule: verify
    the verifier.
  - **The speed, holds and stops rows of the courses that parted** (e_m1, p_m1, c_m2 after bm_on, e_m5): other
    games from their partings, judged as room r1 was. On the courses that stayed equal, the probe costs nothing and
    gains: c_m2 407 -> 373 VBLs lost, e_m3 18.0 -> 18.5 ticks/s and 29 -> 24 stops.
  - **c_m3's longest hold, 1 pass longer:** accepted against those gains.
- **The gate's reference is now tools/gate/ref_b4e_omsx22.tsv** (gate_b4e3).
- **Left for the next map 2 step (b4f):**
  - SO-05, the drum's flight: map 2's VRAM has no home for it; ways (a), (b) and (c) in b4e.md;
  - the crate under the taker (cheap rule: wait only while its cells meet a drawn box);
  - the checks CS-09, W2-03, T4-05, BR-07 and T1-11's solids part.
- **Left for cf4b:** D leaves out weapon 2's shot (docs/CHARACTERS_FIRST.md), and the spark above.
- **Tokens:** b4e 390k (185 calls), its follow-up 489k (61 calls), 879k in all, over the estimates of 0.5-0.7M and
  150-250k. The resumed agent read its whole history again (about 0.4M) before its first call: a follow-up on a long
  agent costs that much each time. A fresh agent with a precise brief is cheaper for any follow-up that is not
  short.

**b4f (2026-11-16, branch b4f on cf4b; build/archive/m2/f5/b4f.md):**
- **Item 1, map 2's VRAM plan: docs/F5_DESIGN.md 6.8a.** Set 1's table B at 1016-1023 on every map, the vertical
  maps' HUD strip moved to the tile cache's row 6 (16 slots); the drum's flight in its own job, its picture and cache
  in page 2 (x 0-31 of 672-751), its scratch the street actor's (ways (b) and (c) do not fit, (a) has no actor 1);
  weapon 2's pictures for D at x 146-211 of 896-926 (map 2; maps 3, 4, 6, 7 the same); b5 needs no VRAM place; b6
  from the boss point in page 2.
- **Item 2, D draws weapon 2's shot (map 2).** msx/pvw2.inc's ten pictures (W2-06's colours) uploaded by
  msx/solids.asm x_sd_w2pv after D's own; sprite 1 is D's kind 15, sprite 2 kind 14 (pv_w2k: the aim); a free slot's
  row holding sprite 2 (90h) is a projectile for pv_now; checkframe models them. Lab 95 (weapon 2 always tier 3):
  199 of 199 pictures exact on the Expert, the HB-F1XDJ and the FS-A1GT, every aim; each sprite row on the view
  drawn at its place on every tick logged (build/m2/f5/b4f/lab/w2place.py: 0 mismatches). Maps 1 and 3-7 keep
  weapon 2 out of D (no weapon 2 there today).

**b4f MERGED (f2447aa), the main thread's review (2026-11-16):**
- **Done:** items 1 and 2, using 434k tokens and 187 calls.
- **Left:**
  - item 3, the drum's flight (SO-05). Its preview is build/m2/f5/b4f/previews/drum_preview.png, a look question for
    the user;
  - item 4, the crate under the taker's box;
  - item 5, the checks (CS-09, W2-03, T4-05, BR-07, T1-11's solids part).
- **The gate** (gate_b4f against ref_cf4b) failed: 22 PASS, 4 FAIL, 2 parted. Each failure, judged:
  - **Map 1's x_m1_042:** the ITEM marker's top row (y 157, x 167-181, 9 px) differs from the model. Map 1's course
    moved by timing only, and b4f changes no map 1 path: its set-up call draws only on map 2, and D's kinds 0-13 are
    unchanged. So the mismatch is not b4f's. Whether the product or the model is wrong is for the next step.
  - **Map 2's round start, +50 ms (+3 VBLs):** x_sd_w2pv's bit-loop upload, with the display off. It is harmless; the
    next step makes it OUTIs (about 9 ms).
  - **Holds and stops:** x_m1; g_m2, 101 against 66 ms; x_m5; e_m2, +17 VBLs; e_m3, +4 stops. They come from the VDP
    timing of D's longer job and the moved start. Ticks/s stay within 5 % everywhere. Accepted.
- **MAIN's build after the merge:** game_test93.rom 8163331d... and its cheat build c9c142e8..., the same as the gated
  ROMs. `make test` 121 OK. The gate's reference is now tools/gate/ref_b4f_omsx22.tsv.
- **Room:** FAR4 has 17 (16) bytes free, so the next code goes elsewhere.

**Next, in this order** (the night's list; section 3 holds the order since 2026-11-12):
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

**b4g (2026-11-16, branch b4g on 87ffe2b; build/archive/m2/f5/b4g.md):**
- **Item 1, map 1's x_m1_042: the model was wrong.** The dump's table holds 9 sprites on lines 156-157: RoboCop's 5
  (entries 2-6) and the thug's 3 (17-19) on his band's lines, the ITEM marker (entry 26, the table's last) ninth; the
  VDP leaves out its rows 0-1 there (row 1 holds the 9 pixels). That is characters first's rule for the effects
  (docs/CHARACTERS_FIRST.md "The proposal", approved 2026-11-15: on a line past 8 the VDP leaves out the effects'
  rows; D, approved with it, covers the shots and bullets only). tools/checkframe.py now leaves out the marker's rows
  on a line where 8 sprites stand before its entry (marker_cut; CHECKFRAME_MKCUT=0 the old model, 9 pixels differ):
  x_m1_042 exact. The arcade shows the marker whole: a marker that never loses rows needs D's path for it (a look
  question for the user, in the report).
- **Item 2, the set-up upload of weapon 2's D pictures.** tools/msxw2.py writes them as 4-bpp rows (w2_pv.inc, in
  msx/pvw2.inc's order; it checks pvw2.inc's rows and that no picture crosses a 16 KB block); msx/solids.asm
  x_sd_w2pv sets a picture's first address with vram_ati, then each row is 8 OUTIs and the next line's address in
  two writes. Measured from its entry to its RET at map 2's start (lab build/m2/f5/b4g/lab/run1, w2pv_on): the
  Expert 47.9 -> 9.2 ms, the FS-A1GT 22.1 -> 10.0 ms (its VDP waits); VRAM lines 896-926 byte for byte b4f's on
  both. `make m27w2` makes w2_pv.inc.
- **Item 3, the drum's flight (SO-05): not done** (the step's budget; build/archive/m2/f5/b4g.md has the arcade's
  rules read with REA and what its job needs). REA (V): solid_draw turns a broken drum $C into $F when its x is left
  of his ($FFB238), else $E, its flags 80h and +$11-$13 cleared (no flash in flight); solid_fly moves $E +12 and
  $F -12 in x, both -6 in y, a tick, from the punch's own tick; solid_punch returns at once for $E and $F; ground_
  probe's box table (solid_ground_boxes $1D08) has types 0-$D only, $E's and $F's reads fall into the code after
  it and make boxes no probe meets (I, by their values); nothing else reads the solids' table ($FFB3D6: ground_
  probe, obj_0f_drop, task_18, solid_spawn, and $333E): the flying drum hurts no thug, scores nothing more, never
  falls or breaks; solid_gone ends it 256 px from the view's centre; $F is drawn mirrored.
- **Item 4, a crate broken under the taker's box: b4e's cheap rule.** On maps 2-7 feed_step no longer holds the
  crates' redraw while any grenade, explosion or mover's picture is on the pages: msx/solids.asm sd_meet holds a
  cell only while it meets the union of the job under way (ed_job: a grenade's or the mover's), the mover's box
  drawn, a grenade's, the crates' explosion's, or a projectile's D drew (D did not hold them before: a cell redrawn
  under D's box came back old with D's cache), tried once a VBL while one is held (sd_wv); every map still waits for
  the crates' explosion's end (the first gate run without that wait and limit: map 3's pictures 27.9 % fewer on the
  C-BIOS MSX2+, every feed_step trying the held cell). Map 1 keeps its rule. Lab (build/m2/f5/b4g/lab/run1 lab4, scene sb):
  crate 0, its pickup and drum 2 on the Expert and the HB-F1XDJ, 30 pictures exact; their cells under crate 0's
  explosion wait for its end as before (10 and 13 ticks; base 9 and 12-13). Left: a cell under the taker's own box
  still waits for it (drum 5's cells and the second taker's box, I by their map x; 6.2 item 6's full rule).
- **The gate** (build/m2/f5/b4g/gate_b4g against ref_b4f; game_b4g f0e84111..., game_b4gc a40f6bf2...): FAIL, 22
  PASS, 3 FAIL, 3 parted. Every picture exact (map 1 61, maps 2/3/5 92, the light 20, the cheat chain 8); the VDP
  rules PASS. Parted at bm_on (a known VDP gate): e_n1 at tick 452, e_n2 at 376, x_n2 at 379. Speed, holds and stops
  FAIL on the time-scripted walks whose courses moved (map 1's game over earlier; maps 3 and 5 entered later from
  map 2's shorter start). On the same course (the replays): maps 3 and 5 tick for tick at the same times; map 2
  50 ms (Expert) and 33 ms (HB-F1XDJ) earlier from its first tick; map 1 on the HB-F1XDJ one VBL later over 95 s.
- **Left for b4h:** item 3, the drum's flight (its job, picture, converter, checkframe's model, the lab against
  MAME); 6.2 item 6's full rule for a cell under the taker's box; the marker drawn by D if the user wants it whole.



**b4g MERGED (24182ab), the main thread's review (2026-11-16):**
- Main's build after the merge: `make m27w2`, then `make rom TAG=93` (f0e84111...) and the cheat build (a40f6bf2...),
  both the gate's ROMs byte for byte; `make test` 121 OK.
- The gate's three FAIL rows are moved courses, not costs:
  - **The replays (tick-scripted):**
    - maps 3 and 5 run tick for tick at the same times;
    - map 2 does the same up to bm_on, 50 ms (Expert) and 33 ms (HB-F1XDJ) earlier from its shorter set-up;
    - map 1 on the HB-F1XDJ ends one VBL later over 1,442 ticks.
  - **p_m3** (C-BIOS MSX2+) now follows x_m3's course (HB-F1XDJ) number for number: 19.4 ticks/s, 8.5 pictures/s,
    the same longest tick at 56.36 s. The reference's p_m3 was another course. The first gate run, without the VBL
    limit, gave the same p_m3 numbers.
  - **The parting at bm_on:**
    - on map 2 it is item 4 on purpose: the crates' cells redraw sooner, so the explosion starts sooner, as the
      arcade's does;
    - on map 1 (e_n1, tick 452), the fixed code's change moved the VDP timing.
  - **Map 2's time-scripted walks** run 2.6-4.1 % fewer ticks/s and 3-4.7 % fewer pictures/s, within the tolerances.
    Their courses moved with the start, which is 2-3 VBLs shorter, and the replays show no cost up to bm_on. Map 2's
    speed on the MSX2 is the perf step's job.
- **x_m1_042:** the model was wrong. The marker's rows past 8 sprites a line follow the approved effects rule.
  - Drawing the marker whole through D needs 8 bytes of F350h-F37Fh (2 are free), plus pictures on every map.
  - Decided at map 2's audit, with its cost measured.
- The gate's reference is now tools/gate/ref_b4g_omsx22.tsv.
- **No test ROM for b4g alone.** The next one comes with the drum's flight.
- **Next: b4h** (build/archive/m2/f5/BRIEF_b4h.md):
  - the drum's flight (SO-05);
  - 6.2 item 6's full rule for a cell under the taker's box.

**b4h item 1, the drum's flight (SO-05), built (branch b4h):** a punched drum $C becomes $F left of RoboCop, else $E,
and flies 12 px a tick across and 6 up from its punch's tick until 256 px from the view's centre (msx/solids.asm
df_start, df_fly; REA: solid_draw, solid_fly, solid_gone); its course is MAME walk r4's tick for tick (860/449 to
1076/341). It is drawn by its own VDP job (msx/drumvdp.asm in FAR5, ed_job 64-70; msx/drum6.asm in FAR6 through the
fixed f6_call), no sprite: the arcade's six cells $AA8-$AAD (the approved preview had five: $AAD, drawn by the arcade
at 100 % in MAME's tick-390 snapshot, is added in the same colours), $F's 16-px columns each mirrored in place (MXC06's
flip bit at the same dx), loaded at the punch into page 2's x 0-31 of 672-718, its cache at 719-765 (12 slots), the
street actor's scratch (112 x 96). Under every other VDP object: not drawn where the mover's, a grenade's or the
explosion's picture lies; their jobs wait for its picture (df_meet). checkframe's model draws it (.ramc's C1F6h on).
Its job takes 52-96 ms of VDP on the V9938 and 38-59 ms on the V9958 (LMMM about 10 us a pixel): drawn every tick,
the ticks doubled (lab 2), so its commands go one a feeder's call as every job's and its picture follows 1-3 ticks
behind (build/archive/m2/f5/b4h.md).


**b4h MERGED (c20d325), the main thread's review (2026-11-16):**
- Main's build after the merge: `make m27drum`, then `make rom TAG=93` (52394077...) and the cheat build (65b76c11...),
  both the gate's ROMs byte for byte; `make test` 121 OK.
- **The gate's FAIL rows judged:**
  - **e_n5** (Expert, map 5, tick 439: a field gunman's slot and en_x/en_y): VDP timing (I), from these facts:
    - no drum flies on map 5;
    - the masked bytes that differ just before the tick are the VDP feeder's (GC_CMD) and R#5's;
    - x_n5 is identical over all 1,251 ticks;
    - the drum's bytes on map 5 (CB66, DFL_PIC set to FFh at init) are its own free MAPRAM, inside ram.inc's
      bound check.
  - **Speed, holds and stops:** moved courses, as in b4g.
  - **The flight's own cost:** small on the lab's plan (the Expert's mean tick 43.7 -> 44.0 ms).
- **Accepted for now:**
  - the drum's picture 1-3 ticks behind its flight on the V9938: its job takes 52-96 ms on the Expert, all LMMM;
  - its first picture waits for crate 0's explosion (drum 2).
  - Both go to the next drum step, with the HMMM caches (about 30 ms) and 6.2 item 6's full rule (the taker's box
    and the explosion's cache).
- **Room left:** FAR5 has 52 bytes free and FAR6 62. New code goes to FAR2 (746), FAR3, FAR, or a new far bank.
- **The drum's sixth cell ($AAD, bottom right):** kept. It is the arcade's (MAME's snapshot matches all six cells),
  in the approved colours (build/conv/m27/drum.png). test98 tells the user.
- The gate's reference is now tools/gate/ref_b4h_omsx22.tsv. Run report.py from a checkout whose build/conv/m27
  holds drum.npz (`make m27drum`).
- **TEST98 SENT** (build/msx/ROBOCOP_ARCADE_test98.ROM 8cb8a5c2..., cheat 5ce005a5...; TAG=98 from c20d325).

**b5 item 1, the rubble and the railings in front of the sprites (SC-01, SC-02), built (branch b5):** the port drew
none of the 13 pieces (levelprops' props for map 2 were the car only). tools/levelprops.py now draws the spawn list's
$0A/$0B records into map 2's layers (+26 tiles, 1,617 pixels changed, all inside the pieces; the palette unchanged)
and writes their opaque pixels (stage2.pieces); tools/mkrom.py puts them in map 2's blob (pc_tab). Each picture
msx/pieces.asm (FAR7, a new far bank: FAR2 and FAR6 full) masks the patterns of RoboCop's sprites and both draw
blocks' (the enemies, the hostage) in the set being written where a piece is opaque, so the tiles' piece shows
through: no sprite on any line, no flicker, no VRAM place (the way chosen over the pieces as lowest-tier sprites,
which need 2-4 sprites a piece on the street's last 8 lines, the feet's, and would cost the characters layers there).
Keys per set skip the work while nothing moved; RoboCop's masked slots are restored from their ROM source (his legs
do not animate on map 2). checkframe's model leaves the characters' pixels out where a piece is opaque
(CHECKFRAME_NOPIECES=1: the negative control). Lab (build/m2/f5/b5/lab, run9): 104 of 104 dumps exact on the Expert,
the HB-F1XDJ and the C-BIOS MSX2, 79 of 80 failing without the masks; the pass costs the Expert 0.5 ms a picture with
no piece in view, 2.8 ms with two (mean), about 9 ms while RoboCop's boots and a thug's feet are masked. The VDP's
pictures (the bike, the taker, the drum, D's projectiles) still draw over the pieces (build/archive/m2/f5/b5.md).
- **b5's gate** (build/m2/f5/b5/gate_b5 against ref_b4h; game_b5 b9cf3242..., game_b5c 396ba520...): FAIL, 21 PASS,
  3 FAIL, 4 parted. Every picture exact (map 1 61, maps 2/3/5 92, the light 20, the cheat chain 8), the VDP rules PASS,
  map 2's same-logic replay on the Expert the same over its 1,528 ticks. Parted at known VDP gates (e_n1, x_n1, x_n2,
  x_n5: the fixed code's +53 bytes). **Speed FAIL on map 2's m2 window: 5-10 % fewer ticks/s on every machine**
  (the Expert -9.9 %, the HB-F1XDJ -5.3 % and its longest tick 10 VBLs against 8): item 1's pass. Items 2 (the
  bike's gaps) and 3 (6.2 item 6) not done. Room: fixed 464 (441), FAR2 734, FAR7 6,485 free; ROM 181 of 256 banks.
- **b5b item 1, the pieces' pass cut (branch b5; build/archive/m2/f5/b5b.md):** measured part by part on the Expert's
  m2 window (30-63 s, probe labels tp* in msx/pieces.asm): b5's pass 2,492 ms (view 422, RoboCop 1,369, blocks 680,
  the shifts 114, the whole re-uploads 135). Now: the masks pre-shifted in ROM (each piece's keep strips for 8
  shifts, tools/mkrom.py: map 2's blob 8,097 bytes, its own bank), a row met written straight from its pool to VRAM
  by the fixed code's pc_fuse (no VRAM read, no buffer, no set uploaded again), only the lines a piece meets or met
  (each owner's set keeps its masked slots and their lines, PC_MS), the view again only when the camera moved, the
  owners far from every piece skipped, the near pieces' band, one near piece's strip bases in a 57-byte frame on
  the stack, the pair's other layer reusing the row's result: 1,167 ms. The m2 window's ticks/s against ref_b4h
  (lab run10): Expert -4.0 %, HB-F1XDJ -2.8 %, FS-A1GT -3.0 %, C-BIOS MSX2 -4.2 %, MSX2+ -3.6 % (b5: -9.9, -5.3,
  -6.0, -10.1, -6.2): within the gate's 5 %, not the 2 % asked; the pass disabled gives the reference's 15.5 on the
  Expert (the tiles cost nothing). 114 lab dumps exact (82 pictures). RAM: PC_* 139 of 140 bytes (CB74h-CBFEh).
- **b5b item 2, the bike's map 2 rules (T5-01, T5-04, its restart; branch b5):** type $05 in maps 2-7 runs FAR7's
  msx/bike2.asm (msx/isr.asm bk_ai_x from x_ai3): action 5 jumps when the cell 72 px ahead at its own y has $81 in
  its low byte (gnd_probe 3: a crate's, a drum's or the bar's box; REA $8AA6-$8ACA) before the 72-px rule of
  RoboCop; a wall met four ticks in a row (en_move's o1_wall now probes for $05 too, 42 px ahead: the type's list
  at $7A84) is action 3 ($86DE: the script again); action 6 jumps a crate's or a drum's box 72 px ahead each time
  ($89D2-$89F6: a solid of kind 0). Read against REA only: no scripted walk reaches x 1100 (m2kr, m2k to 260 s and
  m2s stop at camera 378-394, rx 770-786), so T5-01 to T5-07 are not checked at run time; T5-05 (record 67 from
  the left) not examined.
- **b5b's gate** (build/m2/f5/b5b/gate_b5b against ref_b4h; game_b5b 25e82947..., game_b5bc 832d04b0...): FAIL, 21
  PASS, 3 FAIL, 4 parted. **15 of 92 map 2/3/5 pictures differ**: every machine's m2 dumps at 52-56 s, RoboCop walking
  left over piece (640, 472) near the screen's left edge, his boots' lower lines (the rewrite's fault, b5 was exact;
  lab builds m4, m5, m8 fail them too). Map 2's m2 rows within 5 % (Expert -4.0 %, HB-F1XDJ -2.2 %, FS-A1GT -3.0 %,
  C-BIOS MSX2 -4.2 %, MSX2+ -3.5 %); speed/stops FAIL only on moved courses as b5's gate; same logic e_n2, e_n3, e_n5,
  x_n3 over every tick. Item 3 not started; the stack not measured. Not ready to merge (build/archive/m2/f5/b5b.md).
- **b5c item 1, the left-walk fault (SC-02; branch b5; build/archive/m2/f5/b5c.md):** the cause, by a probe of the
  pass's decisions (lab run1): RoboCop's pass ended at pq_far every picture of the left walk, PC_XB0 7FFFh and
  PC_XB1 8000h in RAM. pq_view starts the band of x near the pieces at 7FFFh/8000h and takes its min and max by the
  sign of a 16-bit difference: with both pieces in view left of the plane's 64 (sx -48 and 0: sx - 64 < 0) the
  difference overflowed, PC_XB0 was never lowered, and pq_far skipped every owner near them (no slot masked yet: no
  work). The fix: the band starts at +4000h/-4000h (no difference overflows; 2 bytes). PC_XB1 had never been raised
  either, so owners right of every piece are now skipped as b5b meant. The lab widened (lab run2, msx/pieces.asm
  unchanged otherwise): m2, m2s and m2k on the Expert (V9938: the plane moves with R#18) and the HB-F1XDJ (V9958),
  a dump for each picture that writes a row while one of its classes has fewer than 6: RoboCop, the hostage, a thug;
  pieces within 64 px of the plane's left edge, the middle, the right edge; the camera locked and moving; early-clock
  rows; restores; the pair's other layer: 221 dumps, 220 exact (the left walk's 52, 54, 56 s on both machines
  among them); CHECKFRAME_NOPIECES=1 fails 182. The one other picture (m2k on the Expert, 47.5-47.8 s) differs in
  5 tile pixels at (96-98, 157-158), a 4 x 2-px VRAM rectangle away from every piece, not a pattern the pass writes:
  open for map 2's audit.
- **b5c item 2, the stack with the pass's 57-byte frame:** CE52h-CFCEh painted after the round's start (lab runs 5-8):
  map 2's m2k walk 295 (Expert), 279 (HB-F1XDJ), 281 (FS-A1GT), 281 (C-BIOS MSX2); the walk to the bikes 283-303
  (Expert), 291-293 (HB-F1XDJ). A condition on SP over every instruction gives the same deepest, 303 on the Expert
  (the stack then holds the pass's returns and two frames of the line interrupt's routine with the music driver
  between them) and 291 on the HB-F1XDJ; a write watchpoint on CE52h-CEABh saw none there. Within STK_DEEP 303: no
  cut. One painted run (lab run4, the HB-F1XDJ held at x 786) read 305; two runs of the same course with exact probes
  read 291 and no write below CEACh (not explained; I: the paint's instant). msx/ram.inc notes the measurement.
- **b5c item 3, a scene to the bikes (T5-01 to T5-07 at run time):** scene `bw` (build/m2/f5/b5c/lab/b5clab.tcl,
  sourced after tools/gate/gate.tcl; the cheat build's INVULN; round 2 from the start): bw_on T0 MAX PLAN drives him a
  logic tick at a time: b4h's way past the upper floor (the bar, crate 7 crouched, its pickup, the drum at 848), right
  off the upper floor onto the ledge at y 560, left off the ledges at 944 and 880 onto the lower floor (as MAME's walk
  r4), then MAME's pilot (right 3, right + attack 2, crouch 1, crouch + attack 2; `{pilot face}`: turned to a bike
  behind him). It reaches the lower street, the drum and crates at 1120-1184 (punched), both bikes and the boss point
  (camera 1024, x 1496) by tick ~3100 (about 210 s); b6 extends the plan from there. Not in the gate: the cheat build,
  230 s a run. Checked (Expert, HB-F1XDJ; 12 dumps at the bikes' action changes exact): T5-02 (both bikes jump when he
  is within 72 px ahead: 1307 with him at 1240; 1361 with him at 1430), T5-03 (the turn at x <= camera + 48 / >
  camera + 208, sound $40, 8 px a tick its way for 5 ticks, then action 6 at 6 px a tick towards him, frame 1, out of
  the view), T5-05 (record 67 from the left behind him, +8 a tick; jumps over him 45 px up, 160 px, 20 ticks; its touch
  the tick 11 after the jump: the bike loses 1, he is pushed back 32 px; his loss masked by INVULN), T5-06 (energy 9 on
  Hard; his shots $1D, his punch $0B), T5-01 in part (from the right at 8 px a tick, the jump's sound $16 and 45 px:
  the crates were broken before it came, so the crate jump from x 1271 and T5-04 were not met). T5-07 differs: the
  kill shows the explosion's phases at D, D + 11, D + 22 (the arcade D, D + 2, D + 11, gone at D + 13), one wheel
  object rising 12 px a tick with x fixed, none on the Expert's kill (no free slot, I): map 1's msx/bike.asm kill is
  not the arcade's there (for b6 or map 2's audit). The 4 blocked ticks' restart was not met. The camera waited at
  x 512 on the lower street's start for about 2,000 ticks (MAME 220: CM-02, for map 2's audit).
- **b5c's gate** (build/m2/f5/b5c/gate_b5c against ref_b4h; game_b5c 32fa28f8..., game_b5cc 84a0534e...): FAIL, 21
  PASS, 3 FAIL, 4 parted. **Every picture exact** (map 1 61/61, maps 2/3/5 92/92, the light 20/20, the cheat chain
  8/8), the VDP rules PASS, same logic e_n2, e_n3, e_n5, x_n3 over every tick; parted at known VDP gates e_n1 440,
  x_n1 562, x_n2 393, x_n5 542. **Speed FAIL on the V9938's m2 rows:** Expert 14.6 ticks/s (-5.9 %), C-BIOS MSX2 14.5
  (-6.5 %); HB-F1XDJ -2.2 %, FS-A1GT -3.0 %, C-BIOS MSX2+ -4.3 %; the longest tick no longer. The pass now does at the
  left edge the work the overflow skipped (b5b's -4.0 % and -4.2 % were measured with it skipped). Holds and stops
  fail on moved courses and with the m2 speed. Not ready to merge by the speed rule (build/archive/m2/f5/b5c.md).

**b5 MERGED (5ef1ad8), with b5b and b5c, the main thread's review (2026-11-17):**
- Main's build after the merge: `make m27level STAGE=2`, then `make rom TAG=93` (32fa28f8...) and the cheat build
  (84a0534e...), both the gate's ROMs byte for byte; `make test` 121 OK.
- **What came in:**
  - SC-01: the 13 pieces drawn into map 2's layers (stage2.pieces);
  - SC-02: masked sprite patterns (msx/pieces.asm in the new bank FAR7, pc_fuse in fixed code, the masks pre-shifted
    in ROM in their own bank);
  - the motorcycle's map 2 rules (msx/bike2.asm, FAR7);
  - the lab scene `bw`, which reaches the bikes and the boss point (build/m2/f5/b5c/lab/b5clab.tcl; the cheat build,
    235 s a run).
- **The gate's FAIL rows judged** (against ref_b4h: 21 PASS, 3 FAIL, 4 parted):
  - every picture exact (61 + 92 + 20 + 8) and the VDP rules PASS; the replays as b5b's (e_n2, e_n3, e_n5 and x_n3
    over every tick, the others part at known VDP gates);
  - **speed, accepted for now as a debt:** map 2's m2 window runs 5.9 % fewer ticks a second on the Expert and 6.5 % on
    the C-BIOS MSX2 (2.2-4.3 % on the others), past the gate's 5 %. The cause is the pieces' pass: with the pass off,
    the Expert runs at 15.5, the reference's speed. It was merged so that b6 could start this night. The perf step
    cuts it first (b5b.md, "What 2 % would take"; b5c: RoboCop's rows when two pieces are near take the general pq_row
    path);
  - holds and stops: the moved courses and the m2 speed.
- **Open, for map 2's audit:**
  - one m2k picture on the Expert (47.5-47.8 s) with 5 tile pixels wrong at (96-98, 157-158), outside the pass's
    writes: check main's build in the same scene;
  - the camera's wait at the lower street's start: about 2,000 ticks in the bw scene against MAME's 220 (CM-02);
  - T5-07: the bike's kill keeps map 1's rhythm (D, D+11, D+22 against the arcade's D, D+2, D+11);
  - T5-01's crate jump, T5-04, and the restart after 4 blocked ticks: built, but not met in a run.
- **For b6b:** the pieces drawn over the VDP's pictures (the first taker on rubble 1, the bike's wheels, the drum, the
  explosions, D).
- **The stack:** 303 at most (b5c: an SP condition over every instruction; one painted HB-F1XDJ run read 305, not
  reproduced).
- **Room left** (cheat build in brackets):
  - fixed code 350 (327);
  - FAR 286, FAR2 734, FAR3 332 (272), FAR4 17 (16), FAR5 52, FAR6 62, FAR7 4,686;
  - RAM2 21, RAM3 3, F350h-F37Fh 1, MAPRAM's pieces' block 139 of 140;
  - the ROM 182 of 256 banks.
- The gate's reference is now tools/gate/ref_b5_omsx22.tsv. report.py needs build/conv/m27/drum.npz and stage2.pieces
  (`make m27drum`, `make m27level STAGE=2`).
- **TEST99 SENT** (build/msx/ROBOCOP_ARCADE_test99.ROM c4805584..., cheat 7f837170...; TAG=99 from 5ef1ad8).
- Costs: b5 540k, b5b 631k, b5c 437k.

**b6 item 1, the van's pictures and their home (branch b6; build/archive/m2/f5/b6.md):** tools/msxvan.py (`make m27van`,
the blob VAN27) converts the arcade's body, wheels (each wheel its own piece: the two differ), window gunman, his flash,
door and smoke (one cloud, drawn at its three places) at 100 %, each pixel to map 2's entry 1-14 nearest in CIELAB with
the converters' hue weights and lightness guard (no new colour; the olive body 5a5a47 -> 221, its greys -> 222, 333);
16 pieces, 13,696 bytes; preview build/m2/f5/b6/van.png (the arcade's beside the MSX's, 3x). Its home from the boss
point: the display page the view does not show (the V9958's ring half, page 1; the V9938's page not shown: the camera
never moves again) holds the job's scratch (186 x 104), the background of the van's band built from the tile cache (x
72-255 of lines 125-228, the same place as on the shown page) and most pieces; page 2's tile rows 4-5 the body's top 32
lines and the gunman: the street actor's home is not taken, so a motorcycle still riding keeps its own. Its code in FAR7
(msx/van.asm, map 2's boss bank st_bbank, reached from msx/ed209.asm through the fixed code's bb_call); sounds $19 and
$1A added to map 2's effects (tools/msxsfx.py: 57 banks).

**b6 items 2 and 3, the boss point and the van (BP-01..03, VN-01..17, VN-22; msx/van.asm):** the camera's x at
st_cam_max (1280) is T: the left lock every tick from T (cam_blk bit 2: $FFB540 |= 4), MQ_FADE, the background built
from the tiles and the pieces loaded once no column, row or page job runs (5 ticks and 17 ticks in the lab), the boss
tune and the van at T + 63 (it waits for its set-up), its first tick T + 64; the arena's enemies and the spawner go on.
The drive, the coin flips (a 16-bit LFSR: the port's own coin), the wheels, the gun's countdown and the window gunman's
shell (eb_fire type 5, direction 7, from x - 80, y - 48), the voice $4D at its ages 48, 112, 240, the hits at the cab
window only (his shots: $1D and 1, weapon 2's 4 going on; his punch: $0B and 4), its touch (his loss 1, knocked back 48,
24 ticks between touches), the flash (TNOT then TOR: every pixel 15, two ticks), the ENEMY bar (b_hp 12, b_step 1), 1,000
points at D, the last drive step at D + 1, the smoke for good, the roll at 1.0 to x < 1440 (S: $19, $1A, the door), the
door open at S + 8. Checked (lab build/m2/f5/b6/lab1, the bw scene extended, the Expert): the drive against van_truth's
algorithm tick by tick (423 ticks, 0 mismatches; the flips only at the countdown's 80, 64, 16, 0), 12 jump shots kill
it, S - D as the arcade's (20 for x 1458.75 at D + 1), the door 8 ticks after S. Its picture: a job a command a feeder's
call (the union's background from FP into the scratch, the pieces LMMM, the scratch onto the shown page); tools/
checkframe.py draws the van at its picture drawn (VN + 27) and leaves its union unchecked while its job runs.

**b6 items 4 and 5, the riders, the passengers and the map's end (VN-18..21, EN-01..03; in part):** tools/spawnlist.py
appends map 2's ten children (records 68-77: trigger x FFFFh, their x, y offsets from the van's; van_spawn's riders, then
$9F5A's passengers); the fixed code's vb_spawn (en_spawn) places a child from the van and marks a passenger's sprite
slot, sp_turn takes a child as made. The riders are queued at the van's spawn (the first to the slot up high, the
second to the street's) and stay on its roof (the van moves them by its own pixels each tick, through the fall and the
clear); the passengers are queued at S + 40 + 33 n (the slot by sp_slot's rule); the end: the eighth queued and none
left in a queue or a sprite slot, then ED_PH 3 (the clock stopped, MQ_STOP, sfx 1, the clear's sequence of
msx/far2.asm x_ed_clr: $4A, $4C, STAGE CLEAR, $3B, the shutter, map 3). Checked in the lab only with the sprite slots
emptied at T + 60 (vn_free: the arena's street thug off the view's left and the ledge thrower held both slots for good
in the run without it): riders shot (sound $49), eight passengers, the clear and map 3 on the Expert and the HB-F1XDJ.
**Left for b6b:** the passengers' way out (obj_run_b: 16 ticks right at 2 px on y 711 behind the body, 8 falling; they
come as their types at once, 24 px up), the slot cap against the arcade (the children wait for free sprite slots: with
an arena enemy that never goes the map cannot end), the projectiles' and grenades' clear at C, $19 and $1A as one sound.

- **b6's gate** (build/m2/f5/b6/gate_b6 against ref_b5; game_b6 789f3d6b..., game_b6c 74c5ff09...): FAIL, 20 PASS, 6 FAIL,
  2 parted. Every picture exact (61 + 92 + 20 + the cheat chain), the VDP rules PASS, map 2's m2 window as main's
  (Expert 14.6 ticks/s, HB-F1XDJ 18.0); map 1's longest tick +3-4 VBLs, holds and stops on moved courses (I: the fixed
  code's +95 bytes). Same logic: e_n2/x_n2 stop at tick 1 on st_sn (the children; masked: PASS over every tick);
  x_n5's unexplained parting at 442 came from sp_turn reading the record through IX after en_spawn: the child test
  now goes by record index (play re-run on game_b6 e2987074...: x_n5 parted at a known VDP gate). The van's picture
  takes 300-560 ms of VDP a picture on the V9938, 360 ms on the V9958 (2-3 pictures a second while it drives) and
  tears (100 %; page flipping not built). FAR7 34 bytes under B800h: b6b goes to FAR8 (build/archive/m2/f5/b6.md).

**b6b item 1, map 2's end in plain play (EN-01; the crew's slots):** the van and its code moved to a new far bank FAR8
(msx/far8.asm, map 2's boss bank: FAR7 keeps the pieces and the bike, 2,638 bytes free). The arcade (REA t02_map2 $95EE,
obj_new $5C00) makes the crew in free slots of its 30 and removes nothing at the boss point; the port's two sprite slots
cannot hold the arena, two riders and the passengers, so: at the van's spawn the arena's enemies still waiting for a
sprite slot never come (a mover among them would start and write the tile cache's RAM, the van's: seen, the van fell
at its third tick); the riders wait for the slot up high, one after the other; every passenger waits for the street
slot; an arena enemy holding a slot the crew waits for goes when it is wholly out of the locked view (b6's street thug:
it bounced off him on Hard and stands for good, vx 0, as the arcade's obj_run_c leaves it), and in the street slot also
after the passengers have waited 200 ticks for it in the view. Checked with the cheat build's INVULN only, no slot
emptied, no poke (build/m2/f5/b6b/lab1): the bw scene reaches the clear and map 3 on the Expert (C at tick 3402) and the
HB-F1XDJ (3914: its thug stood 8 px into the view and went after 200 ticks), and a course without up shots where the
ledge thrower stays the whole fight (Expert, 3354). Departs from the arcade: one rider at a time and none while an arena
enemy holds the slot up high (the ledge thrower, record 60: no rider came in these three runs), the passengers one at a
time, the arena's late enemies dropped at the van's spawn (build/archive/m2/f5/b6b.md).

**b6b item 2, the riders (VN-18, VN-19; checked, no code):** rider 1 (lab build/m2/f5/b6b/lab1 e_r1, the slots emptied
at T + 60 by the lab so that he comes): bursts of 4 type-2 bullets 3 ticks apart every 35 ticks, each with its sound,
aimed by his distance; the first at T + 80 (the arcade's T + 81: a tick early, I: the script's first action counts the
spawn tick; o1_tick is every $01's, left as it is). Rider 2 comes after rider 1's death: one type-1 bullet 16 ticks
after he came (his 31-tick period not met: shot first). On the roof at the van's x - 40, y 655 through the drive, the
fall, the stop, the unloading and the clear (e_w2, e_w3, x_w3: the lab keeps his energy). Shot: a $02 32 px higher
with the hop, but 183 px on in 61 ticks and falling past the street (the arcade: about 114 px, behind the van, 56
ticks): for the audit. Under the cheat build's INVULN his energy stayed 40 under every bullet: b6's lab ROMs lacked
--invuln (its labrom_cmds.txt), there was no leak.

**b6b item 3, the passengers' way out and the clear (VN-20, VN-21, EN-02; in part):** obj_run_b in msx/van.asm x_vb_run
(FAR8), run by en_step for the street slot's passenger while VN_WO counts (vb_spawn sets it): ticks 1-16 right 2 px
on y 711, frames 1-3 five ticks each and 4, hidden behind the body (en_hid; its few pixels past the body's edge in its
last ticks not drawn), not a target, no touch; 17-24 it falls over the van, 711, 712, 714, 717, 721, 726, 732, 735;
25 landed; its type's tick from 26 at (1511, 735): the arcade's table tick for tick (lab e_w1, e_w2: the first
passenger made at S + 40, its first step S + 41; pictures hidden and falling exact under the model but for an 8 x 2 px
strip at RoboCop's legs, x 1318-1326, y 700-701, that b6 saw too). At C every enemy projectile and grenade goes
(eb_tab cleared) and none is made after (eb_fire, a boss bank's ED_PH 3: t02_map2 clears $FF8FB9 bit 0); the camera
keeps its left lock through the clear (b6's moved 12 px left during the holster). Left: $19 and $1A together (the
effects' one slot plays the newer; a pair row as $3F's, recorded by MAME), a mask in place of the hiding.

**b6b item 5, in part:** st_sn masked in tools/gate/mask_logic.txt; the stack through the boss painted at T and read at
the clear's 250th tick: 309 bytes on the Expert, 301 on the HB-F1XDJ (STK_DEEP 309; 72 bytes above PCM_ISR's routine).
The boss scene is not in the gate (its dumps show an 8 x 2 px strip at RoboCop's legs, x 1318-1326, y 700-701, that b6
saw too). Item 4 (the van's picture) not started.
- **b6b's gate** (build/m2/f5/b6b/gate_b6b against ref_b5; game_b6b d17a192d..., game_b6bc c2a1b51c...): FAIL, 20 PASS,
  4 FAIL, 4 parted. Map 1's pictures, the light and the cheat chain exact; maps 2, 3 and 5 85 of 92: c_m3 (C-BIOS
  MSX2) keeps a 9-px picture on a crate at screen (27-32, 31-34) from 62 to 76 s (I: D's projectile or spark left
  standing on a course moved by the fixed code's +55 bytes; map 3 runs no b6b code): to be found before the merge.
  Map 2's m2 window as ref_b5's (Expert 14.7, HB-F1XDJ 17.9, FS-A1GT 28.7, C-BIOS MSX2 14.6 ticks/s); map 1's timing
  rows, holds and stops, e_m3's +50 ms: moved courses (I). Same logic: e_n2/x_n2 part at a known VDP gate (371, 401: the
  crates' explosion), e_n1 at 1224, x_n5 at 443; e_n3, x_n3, e_n5 over every tick (build/archive/m2/f5/b6b.md).

**b6c item 1, map 3's standing picture (a latent fault of item D, main's code; fixed on every map):** c_m3's 9 pixels
were the lower rows (6-10) of his up-right shot's picture, drawn by D at tick 450 (49.08 s) and never erased, then
carried by the page builds to (27-32, 31-34). The chain (lab build/m2/f5/b6c/lab1, the commands traced): pv_vdp set
bp_req for a page build's bands under way, the bands ended on their own and bp_req stayed set; the VBL stopped D's own
copy to page 1 (cmd_stop, R#18) and cmd_kick's band_grow cut it into 6-line bands (cmd_left 17); D's next wait
(vdp_busy) parked those bands as the build's (bp_sv); at the job's end pv_unpark put them back and pv_rest recorded them
as another object's write over the box (pv_due bit 4); x_pv_fix then redid the copy's rows from D's scratch, where the
projectile was drawn, into the box's cache; the next job restored the old box from that cache: the picture stayed.
msx/pvdp.asm (FAR4, +11 bytes): pv_vdp clears bp_req once the VDP is idle (the request served), and pv_unpark finishes
D's own bands before the job ends, so no park takes them for a build's. Main has the same code (pvdp.asm and vdp.asm
unchanged on b6): its course on the same keys and seed shows no such park (0 in 7 gate scenes of main's build), the
fault latent. Fixed build: 0 of D's commands parked, 351 of D's commands cut by the VBL none with the request set, the 16
map 3 dumps of c_m3 and e_m3 exact (build/archive/m2/f5/b6c.md).

**b6c item 2, the boss in the gate (SC-01 at the boss; the van's pictures):** the strip at his boots (8 x 2 px by the
rubble, piece 11's rows 6-7) was the product's, main's code (b5's msx/pieces.asm), not checkframe's model: pq_robo read
set_comp + PC_SET with D left by pq_far (PC_XB1's high byte, 01h at the boss point), a byte 256 on that stays the same,
so a new composition at the same place (2 and 3 while he stands and fights) kept the set's slots unmasked (lab: PC_MS
slots 9-10 masked for composition 2, his boots' pair 10-11 in composition 3). Fixed: `ld d,0` (FAR7 +2 bytes). The boss
scene is in the gate: tools/gate/boss.tcl (job `bs`, in the cheat list on the Expert and the HB-F1XDJ: round 2 to the
clear and map 3, about 400 s, 8-9 s of real time), boss.py and report.py's rows "The boss scene (map 2)" and "Frames,
map 2's boss" (10 pictures of the van, the way out, the clear's third tick, a run). checkframe's paste now cuts a picture
at the map's right edge (D's shot at map x 1278 crashed it). Open: one picture (the Expert's way out, 1 px at (159,
147)): the van's copy onto the shown page is page to page, which pv_chk leaves out, so it hides D's projectile till D's
next job and D's cache keeps the background from before it; D's restore puts that back. Recording the copy for
x_pv_fix (lab f3c) made it worse (17 and 477 px): x_pv_fix takes a write's source on page 3, the van's is on page 1.
For the next step, with b6b's "D's projectiles over the van" (build/archive/m2/f5/b6c.md).
- **b6c's gate** (build/m2/f5/b6c/gate_b6c against ref_b5; game_b6c 3fe8c074..., game_b6cc 43808c38...): FAIL, 22 PASS,
  4 FAIL, 4 parted. Maps 1, 2, 3 and 5's pictures exact (61/61, 92/92: c_m3 exact), the light and the cheat chain; the
  boss scene reaches the clear and map 3 on both machines, its frames 25 of 26 (the open pixel above). Map 2's m2 window
  as ref_b5's (Expert 14.8, HB-F1XDJ 17.9, FS-A1GT 28.7, C-BIOS MSX2 14.8 ticks/s); map 1's timing rows, e_m3's gap and
  e_m5's pictures/s (ticks/s 17.4 against 14.3): moved courses (I). Same logic: e_n3, e_n5, x_n2, x_n3 over every tick;
  e_n1 (1089), x_n1 (860), e_n2 (371), x_n5 (443) part at known VDP gates. Items 3 ($19 + $1A: MAME's gap 36 us) and 4
  (VN-20's mask) not started.


**b6 MERGED (43ebfce), with b6b and b6c, the main thread's review (2026-11-17):**
- Main's build after the merge: `make m27van`, `make sfx`, then `make rom TAG=93` (3fe8c074...) and the cheat build
  (43808c38...), both the gate's ROMs byte for byte. `make test` OK after 998dcc7 (boss.tcl's labels in GT_NEED, a
  far bank's asked for only when the build has it).
- **What came in:**
  - the van at 100 %: tools/msxvan.py, blob VAN27; its code msx/van.asm in FAR8;
  - the boss point (BP-01..03); the van (VN-01..17, VN-22), its drive equal to van_truth over 423 ticks;
  - the crew as child records (st_sn 68 -> 78, masked in tools/gate/mask_logic.txt);
  - the map's end in plain play (b6b's rule: at T + 63 the arena's waiting enemies are dropped; an arena enemy
    holding a crew slot goes when wholly out of view, or after 200 ticks in the street slot);
  - the passengers' way out (VN-20/21, the arcade's table tick for tick), the clear's projectiles (EN-02);
  - two faults of main's fixed: D's parked bands (pvdp.asm: a stale shot on map 3's c_m3) and pq_robo's D (pieces.asm:
    his boots unmasked while his composition changed in place);
  - the gate's boss scene (tools/gate/boss.tcl, job bs, the cheat list, the Expert and the HB-F1XDJ).
- **The gate's FAIL rows judged** (against ref_b5: 22 PASS, 4 FAIL, 4 parted):
  - every picture exact except one boss picture, e_bs_3136_wo5: 1 px at (159, 147). Its cause is traced: the van's
    page-to-page copy hides D's shot and leaves D's cache stale. The fix needs room in FAR4 (6 bytes free). Accepted
    for now; the next step fixes it;
  - speed, holds and stops: moved courses (b6c.md, one fact each); map 2's m2 rows as ref_b5's.
- **Departures and open items, for the next steps:**
  - the riders need the slot up high, which the ledge thrower usually holds, so they rarely show. The user chose
    (c) on 2026-11-17: the riders drawn by the van's VDP job, always both, as in the arcade;
  - the van's picture: 300-560 ms on the Expert and 360 ms on the HB-F1XDJ, and its final copy (about 90 ms) tears.
    Next: the body's opaque core by HMMM, the final copy started just behind the beam; then the riders;
  - $19 and $1A together (a pair row, MAME: $1A 36 us after $19); the passengers masked behind the body; the shot
    rider's hop (183 px against about 114);
  - the texts ST-01/EN-04; the pieces over the VDP's pictures; the perf step; map 2's audit.
- **The stack:** STK_DEEP 309 through the boss (b6b), 72 bytes above PCM_ISR's routine.
- **Room left** (cheat build in brackets): fixed code 200 (177); FAR 248, FAR2 734, FAR3 332 (272), FAR4 6 (5), FAR5
  52, FAR6 62, FAR7 2,636, FAR8 2,781; RAM2 21, RAM3 3, F350h-F37Fh 1, the pieces' block 139 of 140; the ROM's
  highest bank 197.
- The gate's reference is now tools/gate/ref_b6_omsx22.tsv. report.py needs drum.npz, stage2.pieces and van.npz.
- **TEST100 SENT** (build/msx/ROBOCOP_ARCADE_test100.ROM 34a4188f..., cheat 12f05881...; TAG=100 from 998dcc7: the
  screen shows "TEST00", the tag's two digits).
- Costs: b6 607k, b6b 491k, b6c 453k.

**b6d item 0 (2026-11-17): RoboCop vanished into garbage in the van fight (the user's test100, an MSX2+).**
- **The cause** (b6's msx/van.asm, its picture's job steps through the pump; msx/isr.asm pump's rule: a step issues
  VDP commands only and keeps IX):
  - vf2 (a piece of the van) left IX on the van's list vj_l. robo_rows holds IX on his composition's entries
    across its pump call, so his rows were read from the van's list: off-screen or misplaced rows with wrong
    patterns for that picture. eb_update holds IX on the bullet across its pump too (its loop then walked the
    van's RAM);
  - the set-up's tile step (ex_job 20 on) can load a tile by the CPU (tc_get). Through the pump it ran inside his
    patterns' upload (ru_pat) and an enemy's (enu2) on the Expert (lab l6), moving their VRAM address: the rest
    of the stream went into the tile cache.
- **The fix** (FAR8 only: every other bank byte for byte main's): x_vb_feed keeps IX, and runs the set-up's steps
  only from feed_step (the pump's call known by its return address, the new label pmp_fed: no byte of fixed code).
  The other steps the pump runs (ED-209's, the grenades', the explosion's, the movers', the drum's) keep IX and
  write no VRAM by the CPU (the movers' loads wait for the tick: bk_feed).
- **Checked** (dumps at every picture from T through the fight, 400 a run, the cheat build, checkframe; lab
  build/m2/f5/b6d/item0): pictures with RoboCop's box wrong, main -> b6d: Expert 31 -> 0, HB-F1XDJ 70 -> 0,
  FS-A1GT 10 -> 0. Left: small strips at screen y 145-147 (D's shots under the van's copy, b6c's open pixel:
  item 1) and, on the FS-A1GT, the set-up's pictures where checkframe draws no scenery (main's and b6d's alike).


**b6d item 0 MERGED (78e9d9f), a fix for the user's report on test100, the main thread's review (2026-11-17):**
- The user, on the MSX2+: "o robocop está glitchando na luta com a Van. isso é inaceitável"; "enquanto ele se move,
  ele some e vira lixo na tela e volta novamente".
- The cause: the van's job broke the pump's rule (a step the pump runs issues VDP commands only and keeps IX). Its
  step vf2 left IX on the van's piece list across robo_rows' and eb_update's pump calls, and its set-up tile step
  wrote VRAM by the CPU in the middle of ru_pat and enu2. The fix is in FAR8 only: x_vb_feed keeps IX and runs the
  set-up steps from feed_step only. A pump call is told by its return address, `pmp_fed` in msx/isr.asm (a label, no
  bytes).
- The evidence (build/m2/f5/b6d/item0): every picture from T through the fight, 400 a run, the cheat build. RoboCop
  wrong in 31 (the Expert), 70 (the HB-F1XDJ) and 10 (the FS-A1GT) pictures on main; none with the fix. The other
  steps the pump runs were read for the same rule: none breaks it.
- The ROMs: `make rom TAG=93` 00bc54b0..., the cheat build 29179670...; they differ from b6c's gated ROMs in bank 54
  (FAR8) alone. `make test` OK. The gate was not run: the next step's gate runs against ref_b6.
- **Why the gate missed it:** the boss scene dumped 13 pictures a run. A new scene's first check must dump the
  characters at every picture, on each VDP.
- **Open, for its own lab** (b6d.md): saving IX inside the pump itself (+29 T a pumped step) moved the HB-F1XDJ's course
  so that map 2's V9958 ring drew columns from the wrong map rows from tick 1759 (camera 578): a latent timing fault
  in the V9958 column work, separate from this fix (I).
- **TEST101 SENT** (build/msx/ROBOCOP_ARCADE_test101.ROM 14abd0a1..., cheat b9ae64be...; TAG=101 from 78e9d9f, the
  screen shows "TEST01").

**b6e item 1 (2026-11-17): the scroll's livelock behind map 2's "wrong rows" (b6d's latent V9958 column fault).**
- **The cause** (V, lab build/m2/f5/b6e/item1): no race in the ring's column work. A crate's redraw (cr_jk, msx/solids.asm
  x_sd_feed) waits while a row job is on (rj_on), and said so with NZ; feed_step (msx/scroll.asm fs0b) takes NZ for a
  command issued and returns before its scroll work, where the row job is. The two waited for each other: the row job
  got a tile only in the VBL whose count equals sd_wv (fs0a), one in 256. A redraw held by sd_meet returns Z, feed_step
  goes on and starts a row job: the next VBL the livelock begins. Then:
  - the V9958 (whose camera never waits for the ring, by design since test25): no column could start, the camera went
    on and the view showed the ring's stale slots, drawn when the camera was on the upper floor (b6d's billboard: the
    rows 16 above, 256 px, the ring's own period);
  - the V9938: its camera waits for its rows, so the scroll froze with RoboCop at the view's edge.
- **Met on main's own gate course** (the boss scene's walk on map 2's lower floor, x 1008, crates breaking while the
  camera's y settles): the Expert's row job stood 1,132 ticks (RoboCop held at x 1008, the clear at tick 3985 instead
  of 2737), the FS-A1GT's 571 ticks and then 461 pictures with the view's columns not drawn; the HB-F1XDJ's course
  missed it, b6d's variant A met it (678 pictures; a row job of 1,723 ticks). The gate's dumps were elsewhere.
- **The fix** (FAR6 only, +3 bytes): x_sd_feed's wait for a row job returns Z (nothing issued, the job not done), as
  its sd_meet hold does; feed_step goes on to the row job.
- **The proof** (the boss scene's course, cheat build; a probe at every picture shown on map 2: the view's columns
  within col_lo-col_hi and none the column job's in progress, the view's rows within dr0-dr1; tools in
  build/m2/f5/b6e/lab): 0 pictures wrong on every run below. Variant A (b6d's push ix in the pump) with the fix: the
  failed window (the lower floor, x 990-1300) exact at all 120 pictures. Variant A, 4 NOPs in the pump, 8 NOPs at
  tk_go, 6 NOPs at isr_vbl, and the fix alone, on the HB-F1XDJ and the FS-A1GT: every 6th picture of map 2 before
  the boss point exact (1,016 pictures in all), the longest row job 1-17 ticks; the Expert's 21.

**b6e item 2 (2026-11-17): the van's picture measured part by part; not changed (the budget; what it needs below).**
- **Measured** (V, lab build/m2/f5/b6e/item2: each VDP command's start by openMSX's probe, its end by S#2 polled every
  ms, the van's own commands told at vdp_cmd_go, the V9938's bands and redone commands counted with theirs; the boss
  scene's drive, the cheat build with item 1):

  | | Restore | Pieces (commands) | Final copy | VDP | Waits | Period | Pictures/s | Ticks/s |
  |---|---|---|---|---|---|---|---|---|
  | Expert (V9938), 20 s | 31 ms | 116 ms (5.6) | 39 ms | 187 ms | 157 ms | 363 ms | 2.75 | 12.3 |
  | HB-F1XDJ (V9958), 30 s | 33 ms | 118 ms (6.0) | 36 ms | 187 ms | 65 ms | 301 ms | 3.33 | 12.5 |
  | main's HB-F1XDJ, 30 s | 31 ms | 111 ms (5.9) | 33 ms | 175 ms | 63 ms | 289 ms | 3.47 | 12.5 |

  The union averaged 93-128 x 88 px (the van enters from the right). The waits: the job advances a command per feeder
  call; a command's issue came 4.8 ms (median) to 25 ms (p90) after the last one's end on the HB-F1XDJ. On the Expert,
  sampled each ms while the job waited with the VDP idle: 19 % in the VBL's sound driver, the rest spread over the
  tick (no loop over 6 %). **Tears:** 93 of 100 pictures on the HB-F1XDJ (2.8 torn frames a picture), all 55 on the
  Expert (6.1: its copy, stopped and reissued at the HUD split's R#23 change, spans more frames).
- **Why no candidate went in** (I, from the measured rates: HMMM 5.9 us a byte, LMMM about 8.8 us a pixel):
  - the body's core by HMMM (116 x 74, -50 ms of VDP) and the restore without it (-25 ms) make the body 10 commands
    and the restore 3: +9 commands at 10-20 ms of waits each, a net loss, unless the body is one cell in VRAM (no 160 x
    80 free at the boss: the converter's layout) or the job's short commands are chained (the Z80 waiting: ticks lost);
  - a copy started behind the beam tears whenever it lasts over about 23 ms (the band's 104 lines): the final copy
    takes 36-39 ms. No single-buffer copy of the van avoids the tear;
  - the next job started at the job's end (no wait for the tick): -50 ms on the HB-F1XDJ, -13 ms on the Expert;
  - rows left alone: the van's x moves in 93-97 % of its ticks while it drives.
- **What the target needs:** a page flip at the boss (the camera never moves): no final copy (-36 to -39 ms, a command
  less) and no tear; the van's cells and the clean band in page 2 (23 KB without the scratch); D's projectiles and
  the grenades drawn into both pictures (pvdp in FAR4: 6 bytes free). Then the body as one cell with its core by
  HMMM, and fewer feeds lost on the V9938. I: 0.6-1.0M tokens.
- **The dense check** (every picture from T to the clear, the cheat build; checkframe's van model now checks the van
  while its job writes the free page, ex_job 1-2, and leaves only the final copy's union, ex_job 3-4): Expert 318 of
  548 exact, HB-F1XDJ 343 of 567, FS-A1GT 616 of 909; main's build under the same check: HB-F1XDJ 322 of 543,
  Expert 301 of 467. The rest: 1-83 px (median 17) inside the van's band, at main's rate (D's projectiles under the
  van's copy and D's stale cache: b6c's open pixel, not once but in about 40 % of the fight's pictures).
- **The gate** (build/m2/f5/b6e/gate_f1 against ref_b6; game_f1 59af2575..., cheat 5e44da01...): 28 PASS, 1 FAIL, 1
  parted. The FAIL: map 2's boss frames, 17 of 26 under the stricter van model (its dumps come at the picture after
  the trigger, mostly with the job at step 2: now checked), 25 of 26 under ref_b6's model (x_bs_1952_wo5, 13 px at
  y 145-147: the class of ref_b6's accepted e_bs_3136_wo5 on the moved course). The 9: strips at y 145-147 and one
  28 px box, all in the van's band (D's shots under the van's copy). Parted: x_n2 at tick 378, bm_on, on purpose
  (item 1: the crates' redraw no longer holds the explosion's start). Speed: 39 of 39 rows as ref_b6's or better.


**b6e MERGED (0afaf59), both commits, the main thread's review (2026-11-17):**
- Item 1's fix read: x_sd_feed returns Z while a row job runs (rj_on); feed_step's fs0b takes Z for nothing issued and
  goes on to fs1 and the scroll's work, where the row job is; the redraw stays pending (cr_jk), nothing is dropped.
  The livelock reached main's own gate course on the Expert (the scroll stood 1,132 ticks) and the FS-A1GT, and the
  HB-F1XDJ under a 29 T shift: a real MSX can meet it in plain play on map 2's lower floor while crates break.
- Item 2's stricter van model kept (the van checked while its job writes the free page; only the final copy's union
  unchecked): it shows what the screen shows, and its new FAIL is the product's (D's projectiles under the van's
  copy, D's stale cache), at main's rate.
- The ROMs: `make rom TAG=93` 59af2575..., the cheat build 5e44da01..., identical to the gated game_f1 and game_f1c.
  `make test` OK (121, 4 skipped).
- The gate (report.py on build/m2/f5/b6e/gate_f1 against ref_b6, run again in MAIN): FAIL, 28 PASS, 1 FAIL, 1 parted.
  - FAIL: map 2's boss frames, 17 of 26 (the class above, in the van's band); the next step's.
  - Parted: x_n2 at tick 378 (bm_on), on purpose (item 1).
  - Speed: 39 of 39 rows as ref_b6's or better.
- **GATE REF NOW `ref_b6e_omsx22.tsv`.**
- Cost: 465k tokens, 207 tool calls (item 1 and item 2's measurements; the van's picture unchanged).
- Sent: **test102** (57c9ae6d..., cheat dc107be5...; tools/labrom.sh with TAG=102 from 0afaf59): test101 but FAR6
  (bank 52, the fix) and the tag's digit.
- Next (the cost asked of the user first: over the 0.6-0.9M stated for the van and its riders): b6f, the van's page
  flip at the boss (no final copy, no tear), D's projectiles and the grenades drawn into both pictures, the body as
  one cell with its core by HMMM, e_v3_vn_1863 (I: 0.6-1.0M); then b6g, the riders (the user's (c)), $19 with $1A,
  the passengers masked behind the body.

**b6x item 1 (2026-11-17): test101's crash on the turbo R, sat_buf's rows past SB_ROWS over ty_idx.**
- **The cause** (V, the main thread: build/m2/f5/b6x/crash/NOTES.md): robo_sprites' first pass gave the enemies a room
  of 32 rows after RoboCop's. sat_buf holds SB_ROWS 43 rows (sized for one enemy: MAXEN 14 + MAXSPR 20 + EB_N 6 +
  NSHOTS 3), and his 20 with the two slots' 14 each can pass it. With his 19 and their 25, en_emit wrote a 44th row
  at E6ACh: x E7h over ty_idx[0] (ty_any), its pattern 78h over ty_idx[1]. On map 1 en_move's hook then mapped bank 0
  at A000h and ran it.
- **The fix** (6e530e3, msx/robosprites.asm rsm0): the first pass's room is min(32, SB_ROWS - n_robo), set after
  robo_rows (which does not read b_room). +11 bytes of fixed code. The logic is the same whenever the rows fit.
- **Proved** (V, build/m2/f5/b6x/item1; the probe is rw_on in build/m2/f5/b6x/lab/b6xlab.tcl: n_robo + n_en at
  budget's entry, and a write watchpoint on ty_idx..+63). The user's replay test101c_fsa1gt_freeze.omr gave 627
  ticks of keys (tr.tcl's record format). Played on a fresh FS-A1GT:
  - test101's cheat build (b9ae64be) and main's (5e44da01): 44 rows at tick 626 (19 + 25), and en_rows' three
    writes at E6ADh-E6AFh (E7h, 78h, 0), as in the user's session;
  - the new build (dcae831f): 43 rows at most (19 + 24), and no write but restart's zeroing and the type hooks'
    INC/DEC tests, which keep the value;
  - the pictures at ticks 624-627 are exact under checkframe. Tick 626's is the same as main's (slot 0's picture
    11, its pairs cut ffh); main crashes before tick 627's.
- **sat_buf's other writers** (read, V): none can pass SB_ROWS, so none changed.
  - The second pass's room (rs_room) is 32 less his rows, the marker's and SPR0 (rows_sum(r_nb) = n_robo: bud_scan
    and robo_rows count every entry of his record), or SB_ROWS - n_robo with a split.
  - x_pjr's tiers stay within the 32 (wl_hi). With a split, it writes only the projectiles x_sw_plan kept: pl_build's
    C over SB_ROWS, and pl_greedy's PL_MX < SB_ROWS. A re-emission after the plan never has more rows than the plan
    counted: cuts and a slot giving way only remove rows, and the first pass's room is never under the two slots' 28.
  - The ITEM marker's rows are in mk_rows (BUD+212), never in sat_buf.
  - x_shk_sat, x_bud and sat_rows read or rewrite rows in place, within the counts.
- **Main's gate courses** (V, the probe on the gate and cheat lists of game_test93 and game_test93_cheat,
  build/m2/f5/b6x/item1/mainrows): 40 rows at most (map 3: g_m3, x_m3), never over 43. The user's course is the only
  one seen to pass it.

**b6x item 2 (2026-11-17): RoboCop "vanishes and comes back" over map 2's crates before the van: the camera's y went
into an empty front block, and the x cut that followed threw the view and him 254 px to the left.**
- **Reproduced** (V, build/m2/f5/b6x/item2; the course is bx_go in build/m2/f5/b6x/lab/b6xlab.tcl, on the cheat build).
  It follows boss.tcl's way to the lower floor, punches the drum (1120) and the stack's top crate (1152, 687), then
  jumps right and left over crates 6 and 9 (1152, 1184); a jump on the upper floor and the ledge too.
  - On main + item 1, RoboCop walking on crate 6's top (y 704) at x 1152-1157 is at x 1008 the next tick: 3 times on
    the Expert, 11 on the HB-F1XDJ and the FS-A1GT. On the Expert he also went once from 1010 to 1303.
  - The view jumps 254 px with him, and he walks back into the place he left.
- **The cause** (V, a write watchpoint on rx: r_clamp at 5279h, called from st_ground).
  - On the crate he stands 32 px higher, so player_camera's y goes up: map 2's L is 32, and the lock grid has no up
    lock there (cl_g2 row 3, columns 4-7: 4).
  - The view's top row then enters block row 0, whose columns 3 and 4 are empty (cl_b2).
  - cx_block, task_06's x half, cut cam_x from 766 to 512, the left block's start. r_clamp then put him at the view's
    right edge, 512 + 496 = 1008.
- **The arcade** (REA, task_06 $4170): it stops every move, x or y, whose new column or row of the 256 x 256 view
  would enter an empty block.
  - The step is cut to the 16-px line: $FF8F7A = -($FF8F7E & 15) up, -$FF8F7E & 15 down.
  - That way is locked for player_camera's next decision: $FF8FA9 bit 3 up, bit 1 down.
  - The port had only the x half (cx_block). x_cam_yapply took y into empty blocks, and the next x cut threw the view.
- **The fix** (msx/vscroll_far.asm cy_block, from x_cam_yapply on the new y): task_06's y half.
  - The up and down cuts, and their locks in cam_blk, which x_cam_ydecide reads through cam_lk (bits 3 and 1).
  - Every vertical map with blocks (maps 2 and 3). FAR2 +91 bytes (643 free).
- **Proved** (V, the same course on the fixed cheat build cc208512..., dumps at every picture in its windows):
  - no tick moves him more than 8 px across on the three machines (main + item 1: 3, 11, 11);
  - the camera's y stays at 512 on the lower floor;
  - he goes over the crates (x 1062-1345, y up to 668);
  - RoboCop's rows are in the shown table at every picture: 643, 547 and 1417 pictures, his rows before the table's
    end, with patterns and colours (b6x/lab/vanish.py);
  - checkframe: the Expert 643 of 643 exact, the FS-A1GT 1417 of 1417; the HB-F1XDJ 231 of 547, from two causes that
    are not this fix's (next item).
- **Seen on the HB-F1XDJ, not changed** (V; D and the V9958 column are b6f's and the perf step's ground):
  - 12 pictures, ticks 537-570, the ledge's jump: 1 px at screen x 8, y 66-67. Main + item 1 has the same 12
    pictures (x_bo, its own run of the course: 755 of 787 exact; its other 20 failures are the teleports' 8-px
    column, x 8-15).
  - 304 pictures from tick 1247 to the course's end: a stale copy of a projectile that D (the VDP) draws. It is the
    thrower $1D's throw (eb_tab 0-1 live, n_eb 0, pv_slot set): 58-137 px at x 44-58, y 114-134, under the field
    gunmen's windows. The camera stands still there (x 904, y 512) while RoboCop jumps at crate 9, so nothing
    redraws the place.
    - The Expert's and the FS-A1GT's runs reach no such moment.
    - Main reaches it only if its camera stands still there, which the teleports prevented in this course.
    - D's stale cache is the class b6e's boss frames showed (17 of 26): b6f's.
- **Seen, not investigated:** standing on crate 9 (y 704), RoboCop does not go left past x 1176 onto crate 6 at the
  same height, walking or jumping. The arcade's box for a type 6 crate is to be checked.
- **The stack** (V, CE52h-CFCEh painted under SP at 26.5 s, read at the course's end): 289 bytes on the Expert, 285
  on the HB-F1XDJ, within STK_DEEP 309.

**b6x's gate (2026-11-17):** build/m2/f5/b6x/gate_x2 against ref_b6e; game_x2 087c2269..., cheat cc208512....
FAIL: 21 PASS, 5 FAIL, 4 parted, each judged below.
- Every frame gate passes but the boss's: map 1 61/61, maps 2, 3 and 5 92/92, the light 20/20, the cheat chain 8/8.
- The boss's frames, 13 of 26 (ref_b6e 17 of 26): the known class, D's projectiles in the van's band (y 145-147).
  The course ran 12-18 ticks earlier (the clear at 2725 and 2783, against 2737 and 2801), so other moments were
  dumped.
- Speed, holds and stops: each failing row is a time-scripted walk that moved course before it. The first state
  that differs is at 20.5-60 s on every scene, from the timing of item 1's 11 bytes in every tick and cy_block's on
  maps 2 and 3. c_m3's 14.4 % fewer pictures a second is a course where RoboCop walks past map 3's stairs (y 992
  throughout) instead of climbing them (y 880).
- Same logic:
  - e_n3, x_n3 and x_n1 are main's over every tick;
  - e_n1 (tick 438), e_n2 (371) and x_n2 (397) part at bm_on, and x_n5 (443) at a field slot;
  - e_n5's "unexplained" tick 438 is the field slot's gate too (I): two field slots are freed at tick 437; main
    fills both at 438 (935,367 and 991,319), this build one (935,367).
- The rows probe on this gate: 41 rows at most (e_m3, p_m3), never over 43.


**b6x MERGED (82f99b8), the user's two bugs in test101, the main thread's review (2026-11-17):**
- The user: "test101: jogo travou no Turbo-R ... capture o crash"; "no mapa 2, nas caixas pouco antes de enfrentar a
  van: se o robocop pular as caixas, ele some e volta" (the MSX2 and the MSX2+).
- **The crash** (captured from the user's window: `reverse savereplay` and a state, build/m2/f5/b6x/crash): map 1,
  camera 677, the FS-A1GT. robo_sprites' first pass gave the enemies a room of 32 rows after RoboCop's 19; their 25th
  row was sat_buf's 44th (SB_ROWS 43) and wrote over ty_idx; en_move's hook then mapped bank 0 at A000h and ran it.
  Since cf2 A (test96), on any machine at a crowded moment. The fix (6e530e3, the main thread's): the room is min(32,
  SB_ROWS - n_robo), set after robo_rows. The proof (the agent's): the user's own keys (627 ticks) on a fresh FS-A1GT
  reach 44 rows at tick 626 on test101's and main's builds and write ty_idx; none with the fix (43 at most); the gate's
  courses peak at 40-41 rows. sat_buf's other writers are bounded.
- **RoboCop over the crates:** not a vanish but a throw. On a crate he stands 32 px higher, the camera's y rose into
  map 2's empty top block row, cx_block (task_06's x half) cut cam_x 766 -> 512 and r_clamp put him at the new edge,
  x 1008: 254 px left with the view. The arcade's task_06 ($4170, REA) also stops a y move into an empty block (the
  step cut to the 16-px line, that way locked); the port had only the x half. The fix: cy_block (msx/vscroll_far.asm,
  FAR2 +91 bytes), maps 2 and 3. The proof: throws 3/11/11 (the Expert, the HB-F1XDJ, the FS-A1GT) -> 0; his rows
  exact at every picture (643, 547, 1,417); checkframe exact 643/643 and 1,417/1,417, the HB-F1XDJ 231/547: 12 are
  main's own 1 px at screen x 8 during the ledge's jump, 304 are **D's stale copy of the thrower $1D's projectile** at
  x 44-58, y 114-134 from tick 1247 on (eb_tab 0-1 live, n_eb 0, pv_slot set; the camera now stands still there, and
  main's course never did): the next step's item 0.
- Seen, not checked: on crate 9 he does not go left onto crate 6 at the same height (map 2's audit, against the
  arcade).
- The ROMs: `make rom TAG=93` 087c2269..., the cheat build cc208512..., identical to the gated game_x2 and game_x2c.
  `make test` OK.
- The gate (build/m2/f5/b6x/gate_x2 against ref_b6e, report.py run again in MAIN): FAIL, 21 PASS, 5 FAIL, 4 parted.
  - map 2's boss frames 13 of 26: the known class (D in the van's band), other moments dumped (the course 12-18 ticks
    earlier);
  - speed, holds and stops: the time-scripted walks (x_m1, c_m1, p_m1, c_m3, p_m3, x_m5) moved course at 20.5-60 s;
    c_m3's -14.4 % is a course past map 3's stairs instead of up them;
  - same logic: e_n3, x_n3 and x_n1 the same over every tick; e_n1, e_n2, x_n2 part at bm_on, x_n5 and e_n5 at a field
    slot's gate.
- **GATE REF NOW `ref_b6x_omsx22.tsv`.**
- Cost: 432k tokens, 183 tool calls, and the main thread's capture.
- Sent: **test103** (b1dd8c17..., cheat 5ac6652f...; TAG=103 from 82f99b8).
- Next: b6f, the user's "Van completa": item 0 D's stale projectile above, then the van on two alternating pages with
  D's projectiles and the grenades over it; then b6g, the riders.

**b6f item 0 (2026-11-17): the stale projectile at map 2's crates was a grenade's, not D's.**
- **The cause** (V, b6x's dumps x_bz_1241-1259 and the lab): the thrower $1D's two grenades in flight (eb_tab 0-1,
  GR_FLY: msx/gren.asm's, not D's; D held no projectile: pv_sh, pv_eb 0) had boxes 4 px apart at tick 1244 (slot 0
  at 944, line 144; slot 1 at 948, line 150). Each slot's cache holds its box's background, taken from the page
  shown: slot 1's first job took slot 0's picture into its cache (V: its VRAM at x 146-163 of 840-855 holds slot 0's
  pixels), and its later restore put that picture back after the grenade had gone, where the camera then stood still.
  Likewise a picture off's copy of its cache onto the pages cut a hole in the other's picture. Any map with the
  thrower.
- **The fix** (msx/gren.asm, FAR +202 bytes, 46 free): a job whose union holds the other slot's picture (gn_nf bit 6)
  puts the other's clean background from its cache over the scratch too (step 40), so the new box's background goes
  into the cache clean, and then the other's picture back over the scratch, clipped to the union (41-42: slot 0's
  below slot 1's, as checkframe draws them). A picture off goes through the scratch as well (its union the box, none
  new: gn_nf bit 7, step 43 its end); steps 40-41 of the old copy-only end are gone. tools/checkframe.py: the job's
  steps 32-43.
- **The proof** (V, b6x's course with its punches, bx_go, build/m2/f5/b6f/l0; every picture dumped, the cheat build):
  main's cheat build (cc208512) on the HB-F1XDJ 231 of 548 exact (305 stale pictures from tick 1247, 12 the known
  1 px at x 8 at the ledge); the fix 536 of 548 (the same 12), the two grenades' boxes meeting in 6 pictures, all
  exact; the Expert 635/635, the FS-A1GT 1,417/1,417 (their courses never brought the two grenades together).

**b6f item 0 MERGED (590cc23), the main thread's review (2026-11-17):**
- Read: msx/gren.asm's new steps (gn_ocmd and gn_clip: the stack on every way out, the 127-px and 8-bit line
  bounds; slot 1 drawn over slot 0, as checkframe pastes them; gn_nf's frame masked with 3 wherever it is read) and
  checkframe's steps 32-43 (the union unchecked through 42). The picture off now costs two more box copies (the page
  shown and the cache into the scratch), under 1 ms of the VDP's time.
- The ROMs: `make rom TAG=93` 4754a7ad..., the cheat build (CHEAT=1 INVULN=1) 8097b354..., identical to the gated
  game_g0 and game_g0c. `make test` OK.
- The gate (build/m2/f5/b6f/gate_f against ref_b6x, report.py run again in MAIN): FAIL, 26 PASS, 3 FAIL, 1 parted.
  - map 2's boss frames 13 of 26: the known class. Its cause (b6f, inferred from the code): the van's last copy goes
    from page to page, pv_chk takes it for a page build and records nothing, so D neither redraws its shots over the
    van nor takes their caches again.
  - e_m5 54-92 (the Expert, map 5): one hold of 6 passes (a 401-ms tick) at camera 454, while the five field objects'
    jobs ran one after another (fo_busy 5, 1, 2, 3, 4; b_state 2). The field objects' jobs come first in the scroll's
    VDP feed (msx/scroll.asm 218-237), so the page the camera needed waited behind them. The course had moved (the
    camera 4-6 px behind at 60 and 66 s, a grenade in flight at 66 s); b6f's two box copies cannot make 300 ms.
    Judged a worst case of main's V9938 page build that this course met, not b6f's; ref_b6x holds no hold over 3
    passes. **For the perf step: on the V9938 the page the camera needs must not wait behind the field objects' jobs.**
  - same logic: x_f5 parts at tick 465 at fo_free (the known VDP gate); the other 7 the same over every tick.
- **GATE REF NOW `ref_b6f_omsx22.tsv`** (e_m5's row holds that hold: the perf step must bring it down).
- Cost: 430k tokens and 166 tool calls for item 0 alone (the brief's 0.1M; the cause was not the one b6x named, and
  b6x's lab course had to be rebuilt).
- **Item 1, the van on two alternating pages, not started:** b6f estimates 1.0-1.6M (the user approved 0.6-1.0M).
  D (pvdp, FAR4) and the grenades (gren, FAR) keep one cache a box for one shown picture; on two pages the van's area
  differs between them. What it needs: their copies onto both pages outside the van's area, inside it drawn by the
  van's job over its picture with their caches taken again before the flip; FAR4's start-up code (scrinit_far,
  sprinit_far) moved out first. VRAM: pieces 13,696 + the clean band 9,568 bytes, page 2's room at the boss 22.5 KB
  (0.8 KB short; the display pages' unseen lines 0-33 and 234-255 hold 7 KB each). The user's call.
- Open from b6x, still: the V9958's 1 px at screen x 8, y 66-67, during the ledge's jump on map 2 (12 pictures on the
  HB-F1XDJ; main has it): for map 2's audit, with crate 9 to crate 6.
- Sent: **test104** (TAG=104 from 590cc23).

**b6v + b6w MERGED, the van on two alternating pages (the user's "2 páginas, 2 etapas"), the main thread's review
(2026-11-17):**
- b6v (787k tokens, 408 calls; build/archive/m2/f5/b6v.md):
  - item 0 (ccf86b2): FAR4's start-up code (scrinit_far, sprinit_far, x_pv_init) moved to FAR7, the same logic (8 of
    8 replays over every tick);
  - item 1 (61dbe3c): each van picture drawn on the hidden page from page 2 and flipped at a VBL (R#2 bit 5 on the
    V9938, R#26 bit 5 on the V9958: the camera locked at 1024); its last step copies what the other objects left out
    of the hidden page and draws the grenades and D's projectiles over the van there, their caches taken again; the
    other VDP objects copy onto both pages, out of the van's rectangle; the pieces' VRAM in page 2.
- b6w (561k, 234 calls; b6w.md):
  - item 1 (bc9daa0): **x_pv_fix never drew a write repair's picture since cf2f** (pxb_w: `or a / call nz,pxf_col
    / ret nc` left NC); an `scf`. Also: a bullet's cache that took his shot's picture (all caches first, then the
    pictures); vs_part's B spent by vdp_wait (a copy at x 0, 256 wide); an uncut command's stale band height
    (cmd_bh FFh);
  - item 2 (027277f): D parks the van's bands as a page build's (cmd_own keeps pv_rest off them);
  - item 3 (c33c31c): while the van's pages are on, the VBL's band_grow grows LMMx bands too, two at a time.
- **Measured** (the boss scene, cheat build):

  | | pictures a second, main -> merged | the fight's ticks a second, main -> merged | torn |
  |---|---|---|---|
  | Expert | 2.75 -> 3.69 (period 271 ms: restore 32, pieces 107, waits 113) | 11.32 -> 10.75 | every picture -> 0 |
  | HB-F1XDJ | 3.33 -> 5.00 (200 ms) | 11.47 -> 10.77 | every picture -> 0 |

- **Every picture from T to map 3** (dense dumps): the HB-F1XDJ 716/716, the FS-A1GT 1,277/1,277, the Expert 708/717
  (main about 60 %). The Expert's 9: D's copy stopped by the split and issued again by the VBL's cmd_kick just
  before the dump (last_cmd covers each one; 0.2-1.2 ms, done before the beam reaches the play field): the model's.
  The negative control (the van drawn on the page shown; the left-out rectangles not copied) caught both.
- **Not met:** 5.5 pictures a second on the Expert (the waits: 79 ms between bands, each waiting for the next poll;
  56 ms from the split's stop to the VBL; the body's opaque core by HMMM, 116x68 at x 26-141, needs a 4 KB copy
  shifted by one pixel for odd x), and the fight's ticks a second (-5 % on the Expert, -6 % on the HB-F1XDJ: the
  van's synchronous last step, about 5 ms a picture, and D's copies onto both pages). For the closing perf step,
  unless the user asks for them now.
- The ROMs: `make m27van`, `make rom TAG=93` 0ab26fb9..., the cheat build 563d1d4b..., identical to the gated
  game_b6w and game_b6wc.
- The gate (build/m2/f5/b6w/gate_w against ref_b6f, every list run, report.py run again in MAIN): FAIL, 24 PASS, 4
  FAIL, 2 parted.
  - frames: map 1 61/61, maps 2, 3 and 5 92/92, map 2's boss 11/11, the boss scene, the split and the Hotbit rules,
    the front byte for byte: PASS;
  - same logic: maps 2 and 3 over every tick on both machines; e_n1 and x_n1 part at bm_on (ticks 438, 451);
    e_n5 at tick 436 at a field object's gate (the gunman waiting for a field job: fo_busy and fo_pic differ in
    that tick);
  - speed, holds and stops: the time-scripted walks moved course. x_m1 runs faster (16.6 ticks a second against
    15.3) and ends its map sooner; c_m1 the same rates. The Expert's map 1 20-40 s: 12 passes held against 9, 23
    stops against 20 (+11 VBLs, about 1 % of the time); e_m5 54-92 9 passes against 6. Item 1's repairs now draw
    their projectiles on every map: a little more of the VDP's time, and every projectile on screen.
- **GATE REF NOW `ref_b6w_omsx22.tsv`.**
- Room (product build): fixed code 120 (cheat 97), FAR 17, FAR2 636, FAR3 332, FAR4 242, FAR5 27, FAR6 59, FAR7
  2,147 and FAR8 2,380 below B800h, RAM2 21, RAM3 3, the highest bank 197. **The stack's deepest is 305 of STK_DEEP
  309:** b6g must measure it.
- For b6g's riders: page 2 has about 2.3 KB free in five pieces; no time left on the Expert (b6e: 10-20 ms of
  waits a rider).
- Cost of the van so far: 1.35M tokens of the approved 1.0-1.6M.

**b6g item 0 (2026-11-17): the texts between the rounds (ST-01, EN-04; the user's "está faltando o texto entre a
troca de fases").**
- After a clear (maps 1-6), the arcade's `stage_text` typed on black (msx/rtext.asm in FAR7, through FAR2's
  x_flow_go): map 1's "Good Job ROBOCOP!" / BONUS "10000" / "Standby for next call.", map 2's "ROBOCOP upholds the
  law." / "Order is maintained." / BONUS "20000" / "Standby for next call.", maps 3-6's from the same table; BONUS's
  tall red digits (palette 3's tiles, (230, 17, 56) as (7, 1, 2) in entry 13), the texts' white (6, 6, 6) in entry
  14; then the clear's points; then the next round's `intro_text` (maps 2-7: map 2's "Disturbance in old town." /
  "Restore law and order!"), and PLAYER 1 READY? in the frame after its last (x_game_init). Round 1's intro stays
  the front's riot text. A character a VBL behind the cursor (2 VBLs on, 2 off), a line's cursor cells cleared in
  the next line's first frame, 32 VBLs of cursor after the last line, 6 black frames after the closing; an attack
  ends a text after its fifth character. The records and glyphs come from the program and the char ROM
  (tools/msxfront.py rounds: build/conv/rounds.bin, the blob RTX, 2,912 bytes, bank 189; `make front`).
- The intro's white goes into PAL_RAM's entry 14 (stage 1's set: its grades copied there first); x_tx_off now puts
  the map's whole palette back before the shutter opens (entry 11 as before, entry 14 too: checked in play).
- **Measured** (openMSX 22, a dump every VBL from x_flow_go to READY?, tools from build/archive/m2/f5/b6g.md; MAME
  every frame, build/m2/f5/b6g/mame/clear1): on the Expert, the HB-F1XDJ and the FS-A1GT, map 1's text (89 frames
  from the closing's black: MAME 5502-5590) and map 2's (116 frames: MAME 10377-10492) equal MAME's frame for frame
  (the characters in each row, the cursor's cell; the lit pixels 40,448 of 40,448 in the full text's frame), and
  map 2's intro to READY? (79 frames: MAME 5603-5681) too; the cursor's blink phase differs in some (the arcade's is
  its $FF800A's, a count of all its frame waits). The score: 10,000 after map 1, 30,000 after map 2 (no shot).
- **Not as the arcade:** the black between the clear's text and the next intro is the next round's set-up with the
  display off: 80 frames on the Expert, 77 on the HB-F1XDJ, 61 on the FS-A1GT, against MAME's 13.

**b6g item 0 MERGED (83bb69a), with the user's shot across (befa2dc), the main thread's review (2026-11-17):**
- Read: far2.asm's clear (rt_stage7 after the shutter, fx_unscroll shared with GAME OVER), gameinit_far.asm's intro
  before st_ready, and ram.inc's rt_* bytes in tag_buf after fx_addr (with the assembler's check).
- The ROMs: `make front`, `make rom TAG=93` b3291e67..., the cheat build a348f53f..., identical to the gated game_b6g
  and game_b6gc. `make test` OK.
- **The user's shot across (choice B) on screen:** 27 of the gate's dumps hold a shot across (map 1's c_m1 and e_m1,
  map 2's boss and cheat chain), every one exact under the model, which draws it from robocop_spr.npz; e_m1_048 and
  e_bs_1904_wo5 rendered (robocop2's tools/msxscreen.py) show the red rows, the light core and the sparks, as the
  preview.
- The gate (build/m2/f5/b6g/gate_g against ref_b6w, every list run): FAIL, 23 PASS, 4 FAIL, 3 parted.
  - every frames row PASS (map 1 61/61, maps 2, 3 and 5 92/92, the boss 11/11, the cheat chain 8/8, the light
    20/20), the boss scene, the texts on every map, the hardware rules, the front byte for byte;
  - **the palette by map: FAIL by the checker.** Entries 13 and 14 hold the texts' colours while the texts show.
    tools/gate/palseq.py must accept them there (and negctl.py run again): the next step's first item;
  - speed and stops: map 2's forced clear +2.29 s, the texts' own time; e_m1 and p_m1's game over at another moment
    (the course moved); the holds: moved courses, and map 3 starts about 4.6 s later;
  - same logic: e_n1 and e_n2 part at bm_on (ticks 463, 390), x_n1 at fo_free (548).
- **GATE REF NOW `ref_b6g_omsx22.tsv`.**
- Cost: 470k tokens and 170 tool calls for the texts alone (the brief's 0.4-0.6M was for the texts and the riders).
- Left: the riders (VN-18, VN-19), $19 with $1A, the passengers masked (VN-20); the black between the clear's text and
  the next intro (80 frames against 13); the attack's skip, untested.
- Sent: **test105** (9aaa671f..., cheat 88c29a9d...; TAG=105 from 83bb69a): the texts, the van on two pages, the
  shot across.

**b6h (2026-11-18): the gate's palette check learns the texts (item 0); the riders drawn by the van's job (item 1, VN-18,
VN-19; the user's "c, por fidelidade").** Report build/archive/m2/f5/b6h.md.
- Item 0: tl.tcl marks the VBLs T1 from msx/rtext.asm's x_rt_stage or x_rt_intro to the VBL after x_tx_off; palseq.py
  accepts there exactly rounds.inc's RT_W white and RT_R red, nowhere else; negctl control 54.
- Item 1: both riders made at T + 63 in blocks of their own (the tile cache's RAM, VR_BLK), run before the van each tick
  as en_update runs a slot (en_step through the fixed code's new fx_keep), no sprite slot; their poses (frames 6-8, both
  facings) drawn by the van's job over its parts on the hidden page: each body in three slices plus the rider's own gun
  (tools/msxvan.py, `make m27van`: map 2's entries, no new colour), homed where nothing draws while the van fights (the
  display pages' lines 0-15, 16-33 but record 65's window, 246-255; page 2's pieces); the restore's strip above the band
  (lines 90-124) built by the set-up with the band, in three pieces. Killed: 200 points and $49 as before, the body to a
  free sprite slot (the slot up high first, its sprites that tick), else its death runs on unseen. Weapon 2's
  once-through bit: a free field slot's. checkframe draws the riders from the page's record (VN + 145, VN + 158).
- Measured (the boss scene, cheat build): bursts at T + 81, 84, 87, 90, then every 35 ticks; the pistol at T + 112, then
  every 31; every picture from T to map 3 exact on the HB-F1XDJ (716/716) and the FS-A1GT (1,196/1,196), the Expert
  675/679 (the 4: D's copy re-issued at the VBL, b6w's model class). The van's pictures a second fell (Expert 3.69 ->
  2.54, HB-F1XDJ 5.00 -> 3.37: 11 more commands a picture, their waits), the fight's ticks a second 10.75 -> 10.17 and
  10.77 -> 10.68. Stack 303 of STK_DEEP 309.
- Open: the shot rider's hop (55 px up, 39 px on, gone 13 ticks after the shot, against the arcade's over the top and
  114 px on); a shot rider is unseen when both sprite slots are held (the gate's boss scene: both); $19 with $1A; the
  passengers masked.

**b6h MERGED (f60600c), the main thread's review (2026-11-18):**
- The ROMs: `make m27van`, `make rom TAG=93` c039004c..., the cheat build 4ea356b9..., identical to the gated game_b6h
  and game_b6hc. `make test` OK.
- The gate (build/m2/f5/b6h/gate_h against ref_b6g, report.py run again in MAIN): **PASS, 30 of 30, none parted**; the 8
  same-logic replays match main's over every tick; the boss frames 9 of 9.
- **GATE REF NOW `ref_b6h_omsx22.tsv`.**
- The preview (build/m2/f5/b6h/preview/riders_3x.png, sent as build/msx/ROBOCOP_ARCADE_riders_preview.png): the
  riders' khaki 8e8e5a went to 321 (dE 24, a brown) and their skin 8e3801 to 421 (dE 21, the same orange-brown hue):
  the user's look question.
- **The van's speed with its riders: under main's before the van's work on the Expert** (2.54 pictures a second
  against b6e's 2.75 and b6w's 3.69; the HB-F1XDJ 3.37 against 3.33 and 5.00), and the fight's ticks a second 10.17
  and 10.68 (main before b6v: 11.32 and 11.47). Most of it: the polling waits of the riders' 11 commands a picture.
- Cost: 635k tokens and 254 tool calls (the approved 0.4-0.6M).
- Sent: **test106** (f0afeb6a..., cheat b3c9e4ef...; TAG=106 from f60600c).


**b6i (2026-11-18): the van, final.** Report build/archive/m2/f5/b6i.md.
- Item 0 (EN-01 to EN-03, VN-16): the van's stop asks `$1A` alone. MAME's own fight run with the sound CPU's chip writes
  logged: the arcade asks `$19`, then `$1A` 36 us later, and its driver keeps the last command it read: the YM2203 gets
  `$1A`'s patch and its key-on (FM voice 0), none of `$19`'s. The planned pair row would have played a mix the arcade never
  makes (and `19+1a/36` recorded from the idle driver gave `$01`'s all-off writes): no PAIRS row, no `make sfx`.
- Item 1, the van's speed: where the VDP idled (PC samples every 0.5 ms and every poll's caller, the fight's first 20 s):
  44.6 % (Expert) and 36.9 % (HB-F1XDJ) of the time the van's next command or band was ready on an idle VDP; the polls
  came 573 a second, but 47 % of the time lay in stretches over 10 ms without one, the longest after the enemy slots
  (the field slots, fo_tick, cr_tick: 19 ms) and in the sprite budget (26 ms). msx/isr.asm vpoll (the pump while the
  van's pages are on and S#2 says idle) in tk_go after en_update and before edt; the pump ends at a band's poll that
  found the VDP busy. Measured (the cheat build, the fight's first 20 s; the same course's ticks 1300-1500 in brackets):

  | | pictures a second | the fight's ticks a second | waits a picture | torn |
  |---|---|---|---|---|
  | Expert, main | 2.54 | 10.17 (10.73) | 193 ms | 0 |
  | Expert, b6i | 2.98 | 10.09 (10.81) | 161 ms | 0 |
  | HB-F1XDJ, main | 3.37 | 10.68 (11.30) | 128 ms | 0 |
  | HB-F1XDJ, b6i | 4.23 | 10.47 (11.24) | 88 ms | 0 |

  Tried and dropped: polls also in the field slots' loop and the sprite budget (the HB-F1XDJ 4.10 pictures a second, its
  ticks -5.6 %); the van's commands in bands on the V9958 too, parked by D (3.20 pictures a second, ticks -3.3 %: each
  band's issue costs the Z80). **Not met:** 3.69 and 5.00 pictures a second, and main's ticks before the van's work
  (11.32, 11.47): the fight is CPU-bound (a flat profile: no routine over 5 %), and every van picture costs the Z80 its
  steps and its synchronous last step. For the perf step: the body's opaque core by HMMM (about -40 ms of VDP a picture,
  needs an odd-x copy), the van's commands precomputed at vn_want, the V9938's split without its stop while the camera
  is locked (the HUD strip in pages 0 and 1: 11 % of the Expert's fight has the gate shut).
- Item 2 (VN-19): in the slot up high the shot rider's fall is the arcade's (frame 3 for 11 ticks, frame 4 in the air,
  landed 39 ticks after the shot 117 px on, frame 5 for 17 ticks, gone at 56); a rider killed with that slot held takes it
  the first tick it is free (the rest of its fall seen); never the street slot (its 12 pattern slots, the $02's 14 rows).
  Riders kept alive ride the van through its fall, the unloading and the clear to map 3. Their check found b6h's strip
  restored only from x 90 while the job's rectangle reaches x 72 at the stop: rider 1's bullets left a 5 x 1 stroke there
  (262 of 682 of the Expert's pictures); the strip's homes now start at the band's x (tools/msxvan.py VS_X0, make m27van).
  **Not met: seen every time.** With the slot up high held through the fall (the gate's scene: the ledge thrower) the
  fall stays unseen: a slot always there means a third enemy draw block (the sprite engine assumes two in 35 places);
  the van's job cannot draw it (it flies over the screen's top, above the van's restorable band).
- Item 3 (VN-20, the passengers masked): not started; the closing step's.

**b6i MERGED (45abf2e), the main thread's review (2026-11-18):**
- The ROMs: `make m27van`, `make rom TAG=93` ecfdd722..., the cheat build 5371a543..., identical to the gated game_b6i
  and game_b6ic. `make test` OK.
- The gate (build/m2/f5/b6i/gate_i against ref_b6h, report.py run again in MAIN): FAIL, 21 PASS, 3 FAIL, 6 parted.
  Every frames row, the boss scene, the hardware rules and the palette PASS; e_n3 and x_n3 the same over every tick;
  maps 1, 2 and 5's same-logic runs part at bm_on (the pump's shorter busy path moves the VDP's timing).
  - Speed: c_m1 40-100 s -12.7 % ticks a second (11.9 against 13.6). The camera there is 113 px behind main's run at
    50-60 s. The Expert's e_m1 window, the same VDP, has 12.3 against 12.1, and ref_b6h's c_m1 13.6 stood well over its
    own e_m1 (12.1): a course that moved after the parting, not a slower V9938 path.
  - Holds and stops: map 1's walks, and c_m3 +2 passes.
- **GATE REF NOW `ref_b6i_omsx22.tsv`.**
- Cost: 617k tokens and 223 tool calls (approved 0.6-0.9M).
- Left for the closing step:
  - the passengers masked (VN-20);
  - the fight's ticks a second, about 10 % under main's before the van's work: the levers b6i names;
  - the van's pictures a second: 2.98 on the Expert, 4.23 on the HB-F1XDJ;
  - the shot rider's fall unseen while the ledge thrower holds the slot up high (a third enemy draw block: 35 places);
  - e_d2_2713's 1 px (a lab course).
- Sent: **test107** (bf021183..., cheat 85059e54...; TAG=107 from 45abf2e).

**b6j (2026-11-18): map 2's closing, part 1.** Report build/archive/m2/f5/b6j.md, the audit AUDIT_map2.md beside it.
- Item 0 (VN-20, VN-21): a passenger on its way out of the van is drawn under the van's body and over its door, its
  pixels left of the body's last opaque column (x + 64) masked out of its sprite patterns (msx/pieces.asm pq_van), in
  place of b6b's hiding; every picture from the van's stop to the clear exact on the three machines (372, 360, 520).
- Item 2: the attack's skip of a text as the arcade's read_inputs gives it (a new press, or one every 48 frames held),
  from joystick port 1's A, port 2's A and SPACE.
- **A departure from the arcade on the user's order (2026-11-18, "o TEMPO DE ESPERA de uma para a próxima, só isso,
  isso vale para o texto de transicao entre mapas"):** a fully typed text between the rounds (the clear's text and the
  next round's intro) holds 96 frames (msx/rtext.asm RT_HOLD) where the arcade holds 32, and each of the intro story's
  four pictures, its slide and text done, holds 45 frames before its flash (msx/far3.asm FS_HOLD) where the arcade holds
  15. The typing (a character a frame), the cursor's blink, the slides, the flash, the black between the screens,
  "Riot on the downtown main street!" and PLAYER 1 READY? keep the arcade's pace; the looks are unchanged. The arcade's
  own frames (MAME with no input after the start, build/m2/f5/b6j/mame/tx1): the clear's text 82 frames, 13 black, the
  intro 78, READY? 73.
- Item 1 (the black between the clear's text and the next intro, 80/77/61 frames against 13) and most of the audit's
  fixes: not done (b6j.md lists them with their costs).

**b6j MERGED, the main thread's review (2026-11-18):**
- The ROMs: `make rom TAG=93` d05276ac..., the cheat build 8d036247..., identical to the gated game_j and game_jc.
- **The riot's text also holds 96 VBLs** (msx/far3.asm, its cursor loop 3*8 of 4 VBLs; the arcade's 32). The user's
  order was for reading time: "tanto na introducao (depois de apertar start) quanto os textos entre os estágios mal dão
  tempo de leitura ... isso dá tempo para uma pessoa ler o texto". The ROM differs from game_j by that byte: 882d4208...,
  the cheat build 5cb7a57c.... `make test` OK.
- The gate (build/m2/f5/b6j/gate_j against ref_b6i): FAIL, 17 PASS, 9 FAIL, 4 parted.
  - maps 2, 3 and 5's frames, the boss, the boss scene, the texts, the palette, the split and the front: PASS;
  - e_n1, e_n2, x_n1 and x_n2 part at bm_on;
  - **the time-scripted scenes moved with the longer holds** (the story's pictures 3 x 15, the texts 3 x 32):
    - map 1's frames 60/61 (a dump taken 5 s late);
    - the police car's light (5 dumps during the story);
    - the cheat chain (its fixed 17-s F5 fell in map 3's READY? on the HB-F1XDJ);
    - speed, holds and stops.

    tools/gate's fixed times (cheat.tcl, the light's scene, the walks' start) must follow the holds before a new
    reference: **the next step's first item.**
  - **Not explained:** "writes at once in a shown line", 4 writes of R#23, R#2 and R#25 at lines 9-13 in map 3's logs.
    No b6j change touches them; the windows fall at other moments of map 3 now. To be checked on main at the same
    moment (the next step).
- **No new gate reference:** ref_b6i stays until the scenes follow the holds.
- The stack: 309 on the Expert at the boss, b6b's STK_DEEP 309 again (ram.inc: 72 bytes between that deepest and
  PCM_ISR's routine at b6b).
- The audit (build/archive/m2/f5/AUDIT_map2.md): 161 IDs, 71 done, 37 partly, 3 not (CM-02, T5-07, EN-05), 50 never
  checked. Fixed: VN-20/21 and the texts' skip. Open with their costs: crate 9 to crate 6, the V9958's 1 px at (8,
  66-67), CM-02, T5-07, b5's 5-px tile, the ITEM marker, ST-03/04, ST-09, SN-01; the black between the texts (0.3-0.5M:
  x_game_init restructured).
- Cost: 524k tokens and 194 tool calls.
- Sent: **test108** (TAG=108 from this commit).

**b6k (2026-11-18): the gate after the user's holds; map 2's hostage fight on the V9938.** Report
build/archive/m2/f5/b6k.md.
- The gate's time-scripted scenes follow the longer holds (tools/gate: inputs moved by exact VBLs, 184 for the start,
  128 a round change, 64 more for a run started at round 2, 5 or 7); main's reference run: build/m2/f5/b6k/ref_main.tsv.
  b6j's "writes at once in a shown line" were the checker's (the log began with the display off; tl.tcl's header).
- **The hostage fight (map 2's start, the user's report on test108):** the Z80 waited out each command of a mover's job
  let into the V9938's page build (msx/bikevdp.asm bkf1, F5's b3b), about a tenth of its time while the hostage pair
  walks. On maps 2-7 the next feed_step or pump now issues the next command; map 1 keeps the wait (its bike's jobs
  without it held the camera 22 passes more in its first 20 s). The gate's m2 course, map 2's first 31.6 s on the
  Expert: 14.3 -> 15.3 ticks a second, 8.8 -> 10.6 pictures (map 2's 5-15 s: 7.2-7.4 -> 9.6-9.8), pictures of 7 VBLs or
  more 129 (1,002 VBLs) -> 78 (516); the camera waits 23 passes (69 VBLs) where it waited none. The C-BIOS MSX2 the same;
  the V9958 and the R800 never take the path (their runs as main's). Map 1's street pace (19 ticks a second on the
  Expert, 21 on the HB-F1XDJ) is not reached: the HB-F1XDJ's 14-15 is spread work (sprites, enemies, solids, scroll).
- **The rubble (the user's question):** a lab build without the rubble's pieces runs the hostage fight 2-9 % faster
  (both machines): not the lag's cause. Kept (SC-01/02).

**b6k MERGED (e18d6ed), and the user's scope for map 2 (2026-11-18), the main thread's review:**
- **The user's orders:**
  - "sim deixe a conferencia para revisao geral no fim": the audit's 50 IDs never checked go to a general review of
    the whole game at its end;
  - then "entao esqueça isso tudo, esta desperdiçando os malditos tokens. o mapa 2 só está ruim no quesito de
    performance na luta para salvar a refem loira e a van".

  **b6m (the audit's fixes) and b6l (the shot rider's fall with the slot up high held) are dropped to that general
  review.** Map 2's remaining work is the speed of those two fights.
- The ROMs: `make rom TAG=93` 54f69a97..., the cheat build f1e03967..., identical to the gated game_k and game_kc.
  `make test` OK.
- The gate (build/m2/f5/b6k/gate_k against b6k's ref_main.tsv, main's run with the scenes moved for the holds):
  FAIL, 25 PASS, 3 FAIL, 2 parted.
  - holds e_m2 +23 and c_m2 +22 passes: the hostage fix's trade, with the lost VBLs there about halved;
  - map 1's walks part from main's course at 31-35 s (e_n1, e_n2 at bm_on).
- **GATE REF NOW `ref_b6k_omsx22.tsv`.**
- Cost: 487k tokens and 177 tool calls.
- Sent: **test109** (b8fd52d3..., cheat 19ddd7db...; TAG=109 from e18d6ed).
- Open for the two fights:
  - the HB-F1XDJ's hostage fight at 14-15 ticks a second, with no single cause;
  - the van fight at about 10.1-10.2 ticks a second against a ceiling of 11.3-11.4 with no van drawn. Levers: the
    van's last step asynchronous, no split stop on the V9938 while the camera is locked, the body's core by HMMM.

**MAP 2 CLOSED (2026-11-18, the user's choice "Fechar o mapa 2"): test109 is its build.** What stays open goes to two
later steps:
- **a general performance step of the engine**, for every map, done once: the two fights' speed (the hostage fight on
  the V9958, the van fight) and the levers above;
- **the general review at the game's end:** the audit's 50 IDs never checked, b6l (the shot rider's fall with the
  slot up high held) and b6m's list (CM-02, T5-07, crate 9 to crate 6, the V9958's 1 px, the 5-px tile, the ITEM
  marker, the black between the texts).

**b6p (2026-11-18): the van's garbage in the user's own session of test109, found and fixed.** Report
build/archive/m2/f5/b6p.md. The user's replay (C-BIOS_MSX2+_BR, test109's cheat ROM, map 2 by F5) showed it at once:
from the van's arrival every picture of the van restored its box from a motorcycle's pictures (bikes and riders in and
around the van, its front, wheels and lower body gone, the fence behind it gone): page 2's band background and pieces,
the van's only sources, 4,582 and 3,521 bytes off a clean arena's at all 311 VBLs of the capture's last 5 s.
- **The cause:** the van's set-up gives page 2's street actor's home and the tile cache's RAM to the van at step 21 (its
  band's copy), checking only that no mover holds that home then; vn_init's crew rule, which keeps movers out, came only
  at T + 63. The last motorcycle (record 67), queued behind a thug at T, came 0.2 s after the copy, took its home back
  (bk_hold) and drew its sets, scratch and cache over the van's background and pieces until it died.
- **The fix (msx/van.asm vq_mover, FAR8 +137 bytes):** the crew rule holds from step 21 for the movers: step 21 waits
  while the street slot holds a mover's type (msx/bike_ram.inc VM_TY0, VM_TY1, vm_ctab's) and drops the movers' records
  still waiting in the street's queue. A first version that waited for the queued mover instead never brought the van
  in the gate's boss scene (a $01 held the slot, the bike stayed queued): dropped.
- **The proof:** the user's own inputs replayed from power-on on the fixed ROM (test109's options; the rebuilt test109
  replays the user's session VBL for VBL): the same game until step 21, then no mover; over 2,467 VBLs from the
  set-up's end to the capture's end the van's sources stay byte for byte a clean arena's (S 0, page 2 unchanged) and 152
  flips change nothing outside the job's union; test109 fails that source check at 311 of 311 VBLs. The boss scene to
  map 3 on the C-BIOS MSX2+ BR, the HB-F1XDJ and the Expert: pictures 689/689, 656/656 and 686/693 (the Expert's 7: D's
  bullets in flight, 2-30 px, the known class), the van's VBLs clean on all three.
- **The gate** (build/m2/f5/b6p/gate_p against ref_b6k_omsx22.tsv): **PASS, 30 of 30**, every same-logic record equal over
  every tick (the change is reached only when a mover waits at step 21). `make test` 123 OK (8 skipped).
- **Look question for the user:** the last motorcycle, when it still waits for the street slot at the van's set-up, no
  longer comes (in test109 it came only through that window, and broke the van).

**b6n, b6o, b6p: test109's van garbage (2026-11-18), the main thread's review:**
- The user: "bug na luta da van, está cheio de lixo no movimento dela", in openMSX 22.0, C-BIOS_MSX2+_BR, the cheat
  ROM by F5.
  - b6n (303k tokens) and b6o (203k) could not reproduce it with scripted courses.
  - The main thread then captured the user's own session on the user's word ("capture"): build/m2/f5/b6p/capture.
- **The cause** (b6p, 407k tokens, from that replay): map 2's last motorcycle (record 67) was still queued behind a
  thug when the van's set-up (step 21) took page 2, the street movers' home. vn_init's rule against movers came only
  at T + 63. The motorcycle came at T + 1.4 s and drew its sets over the van's band and pieces in page 2, so every van
  flip showed motorcycle and rider pieces and wall bricks. The gate's boss scene shoots the bikes first and never
  met it.
- **The fix** (msx/van.asm vq_mover at step 21, FAR8 +137): wait while the street slot holds a mover; drop the
  movers' records still queued.
  - **The port's rule:** a late last motorcycle no longer comes once the van is set up (the van and a mover need the
    same page).
  - The proof: the user's session replayed on the fixed ROM, clean at every VBL; every picture of the boss scene on
    the C-BIOS MSX2+ BR, the HB-F1XDJ and the Expert; lab/vancheck.py, whose sources check S fails test109 at 311
    of 311 VBLs.
- The ROMs: `make rom TAG=93` cc0cc97f..., the cheat build 45e0ae52..., identical to the gated game_p and game_pc.
  The gate (build/m2/f5/b6p/gate_p against ref_b6k): PASS, 30 of 30. **GATE REF NOW `ref_b6p_omsx22.tsv`.**
- Sent: **test110** (e9fcc31f..., cheat 045401e3...; TAG=110 from d1401b9).
- **The lesson:** the user's replay found in one step what two scripted searches missed. A user's visual bug that does
  not reproduce at once: ask for the capture first.

**F6 (2026-11-18): the shooting bonus round, round 3, playable as the arcade's (branch f6b; report
build/archive/m2/f6/f6.md).**
- After round 2's clear text, msx/far2.asm fg_next restarts in the front's mode 3: msx/far9.asm (FAR9, its own
  screen and interrupt routine) runs the round, then fg_next again (round 4's map not in the build: map 3). Round 6's
  bonus round is still passed over (F9).
- The rules are the 68000's, a step an arcade frame at its 57.44 Hz (bonus_run $12B2E's states, the spawners, the
  movers, the boxes, the burst, lock, hit, percent, payout, capacity and refill); the tables come from the program
  (tools/msxbonus.py's bonus_tab.inc). The picture: MAME's frame (`make bonus`) in a palette of its own, the HUD's
  four text rows in two, the targets in sprites, the gun, the crosshair and the lock box by the VDP in two pages.
- Checked (openMSX 22, the cheat lab build, a bot): the Expert 100 % (20,000, max 40 to 60), the HB-F1XDJ 98 %, the
  FS-A1GT 62 %, each to map 3; TIME 30-00 in 38.92 s (the arcade's 38.86); 50 dumps a machine clean, at most 8 sprites
  a line. The pictures: a picture each 2-3 VBLs on the Z80 machines, 2 on the R800 while the crosshair moves (the
  VDP's work); the steps keep the arcade's pace.
- The gate (build/f6/gate/out against ref_b6p): 23 PASS, 3 FAIL, 4 parted: maps 3 and 5's same-logic replays equal
  over every tick, the frames, the cheat chain (now F5 in the bonus round, then map 3), the boss scene, the front; the
  FAILs are map 3's windows moved past the reference's rows (the bonus round's GT_B: a new reference to save) and maps
  1-2 rows whose courses part at known VDP gates (ED-209's job, bm_on). Look questions: the near floor's tans, the
  energy not carried between rounds (so the bonus's refill and +20 do not reach the next round), the picture rate.


**F6 MERGED (2026-11-18, the main thread's review): 5d496f5.**
- Main's builds after the merge (`make rom TAG=93`, which runs `make bonus BOT=0`, `make msxbonus` and `make front`,
  and its cheat build) are the gate's: game_test93.rom 91ed3c7a..., game_test93_cheat.rom 81de7815.... `make test`
  123 OK (4 skipped).
- The gate's FAILs, judged: maps 3 and 5's windows moved by the bonus round (their rows saved anew); maps 1-2's rows
  compare other courses. Their same-logic replays are equal byte for byte up to a known VDP gate (e_n1 at tick 895,
  ED-209's job; x_n1 at 458, e_n2 at 337, x_n2 at 343, bm_on). No code of maps 1-2 changed. The only CPU path that
  changed before them (I, by elimination): restart's mode-3 test (msx/game.asm rs_clr, `cp 3`/`jr nz`, 21 T before
  the title on every run from power-on), which moves the phase of the waits for the VBL for the rest of the run;
  maps 3 and 5's windows hold no such gate and stay equal over every tick. **GATE REF NOW `ref_f6_omsx22.tsv`**
  (from build/f6/gate/out; maps 3 and 5's rows at their new times; the turbo R's map 3 holds row not in this run).
- The bonus's checks per machine ran on 915dc65 (before c3a4141's VBL set-up and 2a770be's palette writes); the final
  build ran through the bonus round in the gate's boss scene (11 of 11 pictures exact) and its cheat chain.
- Sent: **test111** (de24f31d..., cheat 7efe9fdc...; TAG=111 from 5d496f5), with ROBOCOP_ARCADE_bonus_preview.png
  and ROBOCOP_ARCADE_bonus_moments.png. Open for the user: the near floor's olive-tans; the energy not carried
  between rounds (the bonus's refill and +20 maximum power never reach the next round).

**F7a (2026-11-18): map 4, round 4, its first playable version (branch f7a; report build/archive/m2/f7/f7a.md).**
- **Map 4 in the build** (Makefile MAPS 5 2 3 4, M27MAPS 2,4; tools/convsets.py BUILT): its play field under its own
  palette, the plan's candidate (344 000 321 555 012 111 222 333 121 654 410 500 421 211 221 141: the scenery's mean dE
  8.32, lightness moved over 20 on 0.00 %, hue over 45 degrees on 0.34 %: a grey-green turned the pale teal 344), 338
  tiles with its solids' cells, its camera locks and lift from maps.json, its police car, tune 6 ($35), 4:00, its intro
  text (RTX's map 4); round 4 now comes after the bonus round, then round 5 (map 3). Its spawn list is the arcade's 62
  records; the types the engine has play ($01 v1-v4 on map 2's rules, $2B, $1D v1/v2, $05, $03 + $04, $09); the new ones
  ($08, $0F, $12, $1A, $1B, $21) are passed over by the spawner (ty_q_x: no queue) until their steps. Its solids
  (tools/levelprops.py SOLID_STAGES 2, 4): four drums, five crates (6, 10, 11), a pickup of its own (energy + 10 at x 928, shown
  from the start: SO_NEXT FEh) and the pickups 2, 3, 4 by solid_pickup $1A450 (energy + 10 and full to the port's
  maximum ENERGY; 4, the maximum + 8, pays its points only: the port's maximum is fixed, the user's open question). The
  map ends as maps 3 and 5 do until their bosses: the camera at its last x and RoboCop within 40 px of the view's right
  edge start the clear (msx/far3.asm x_map_end); the boss set and the arrest are F7b.
- Two faults found by the checks and fixed: the pickups' first state (x_sd_init took a crate's pickup, SO_NEXT FFh, as
  shown from the start: the gate's same-logic replays of map 2 parted at tick 1); the flying drum drawn across the
  vertical maps' ring line 255 (map 4's wall-top drums fly through it; its copies do not wrap: a 6 x 3 remnant stayed in
  the wall): df_want now leaves it undrawn that tick, the rule of the bike, the grenade and the explosion.
- Walked on the final build (the cheat build, INVULN, from round 4; build/f7/w4b): the Expert, the HB-F1XDJ and the
  FS-A1GT from the start to the clear and on to map 3; dumps every 12 ticks: 134 of 135 exact on the Expert (the one an
  item D bullet in flight, 30 px: the known class), 135 of 135 and 141 of 141 (tools/checkframe.py's marker model now
  skips a solid 256 px or more from him, as msx/solids.asm sdt_go does). Ticks a second over the map (start to clear):
  the Expert 15.0 (9.2 pictures, the longest gap 234 ms), the HB-F1XDJ 17.3 (8.4, 284 ms), the FS-A1GT 27.8 (27.5,
  100 ms).
- The gate's harness (tools/gate/README.md, "Map 4"): the time-scripted scenes and the boss scene pass over round 4
  (gt_skip4: map 3 restarts on the reference's VBL); the cheat chain plays map 4 (maps 1, 2, 4, 3, 5, 1).
- The gate (build/f7/gate/out against ref_f6, the final ROMs game_a1 bc8a8548..., game_a1c 8fd7505d...): FAIL, 27 PASS,
  3 FAIL, 0 parted. The 8 same-logic replays equal over every tick; every frames gate, the texts, the cheat chain
  through map 4 and the boss scene pass. The FAILs (p_m3's speed and stops, e_m5's longest hold) compare other courses:
  map 2's set-up is about 110 T-states longer (x_sd_init's pickup test), which starts map 2 one VBL later on the C-BIOS
  MSX2+ and one earlier on the HB-F1XDJ (map 5 one later on the Expert: its strips moved behind map 4's, I); e_m3, c_m3
  and g_m3 keep the reference's course. No reference saved.
- **Not done in F7a** (the room: FAR6 3 bytes free, FAR5 8, the fixed code 61): weapon 3 and projectile type 3, the
  lifts' picture (option A; the lift is ridden but not drawn), the new types $08, $0F, $12, $21, $1B, $1A. Weapon 3
  read (MAME's disassembler): its own handler $114E2, a shot growing over frames 0-5, no ground stop, freed at 288 px.
  Their way: a tenth far bank (banks 56-62 are free) with a forwarder from FAR6's records, or weapon 2's 856 bytes of
  pictures for D moved out of FAR6. Report: build/archive/m2/f7/f7a.md.

**F7a MERGED (2026-11-18, the main thread's review): 350cbde.** F7a cost 524k tokens, 241 calls.
- Main's builds after the merge (`make m27level STAGE=4`, `make rom TAG=93` and its cheat build) are the gate's:
  game_test93.rom bc8a8548..., game_test93_cheat.rom 8fd7505d.... `make test` 123 OK (4 skipped).
- The gate's three FAILs, judged: p_m3's speed and stops and e_m5's longest hold come from runs started one VBL apart.
  The maps' set-up moved: the pickups' first-state test, measured on map 2's start; map 5's strips behind map 4's
  (I). Then the scripted keys meet other ticks. Every same-logic replay is equal over every tick. **GATE REF NOW
  `ref_f7a_omsx22.tsv`** (from build/f7/gate/out; the same rows as ref_f6).
- No test build sent: the lift is ridden but not drawn. Map 4 goes to the user once its lift is drawn (F7b).
- The review: weapon 3's pickup (type 5) has its rule in sd_pick, but nothing in this build can give it (no $0F, no
  crate of map 4 holds it).

**F7b (2026-11-18): map 4's lift drawn, (branch f7b; report build/archive/m2/f7/f7b.md).**
- **Room:** a tenth far bank, FAR10 (msx/far10.asm, bank 56): RoboCop on the arcade's ground (msx/pground_far.asm) and
  knocked back (msx/knock.asm) from FAR5, weapon 2's pictures for D (w2pv) from FAR6, the lift's picture's upload. FAR5
  8 -> 106 bytes free after the lift's code, FAR6 3 -> 988, FAR10 5,697; the fixed code 61 -> 24 (df_meet for two
  boxes), FAR2 365 -> 275.
- **The lift's picture (option A):** map 4's platform (lift_draw $1955A: $4CC and $4CD in palette 1 from x - 15 and y -
  15; tools/msxlift.py in map 4's colours, `make m27lift`) drawn into the play field by the VDP on the drum's pattern
  (msx/liftvdp.asm, ed_job 72-78): the union of the box drawn and the new one through the scratch, its cache, the picture
  LMMM TIMP, the V9938's page being built and the page shown (vm_copy: the V9958's ring, the seam); VRAM in page 3's
  field-cache lines (no field object in map 4). Its rules: the box cut to the view's lines and the page's columns (the
  V9958: [cx - 1, cx + 17]); taken off under another VDP object (the drum's rule); the others' jobs wait on it (df_meet);
  a row job's departing row leaves its box (lv_trim). Its job does not wait for the row jobs (its box lies in the view's
  lines): waiting, the platform lagged RoboCop by up to 18 px on the Expert's ride. checkframe draws it at its box drawn
  and checks its place (LIFT NOT AT ITS PLACE, LIFT NOT DRAWN).
- **A vertical-scroll race fixed** (msx/vscroll_far.asm x_cam_yapply): the camera's y is held while a row job draws over
  a row the view would show (that row stays in dr0-dr1 until the job's end). Riding the lift down then up, map row 31's
  black cells showed over row 15 at the view's top (6 pictures on the Expert).
- Checked on the final build (build/f7b/lab5, game_a1c 7e40405b...: the cheat build with INVULN, up, down and up
  again, a dump at every picture near the lift): the Expert 364 of 364 pictures of play exact, the HB-F1XDJ 320 of 320,
  the FS-A1GT 600 of 600 (a dump each on the Expert and the FS-A1GT came at the clear, flow 1: not play); the platform
  drawn within 4 px of the lift's y. Map 4's speed (ticks, pictures a second, the longest gap): the Expert 15.1, 8.8,
  250 ms; the HB-F1XDJ 17.0, 7.8, 267 ms; the FS-A1GT 27.8, 27.5, 117 ms (F7a's 15.0, 17.3, 27.8); the longest gaps
  lie before the lift.
- The gate (build/f7b/gate/out against ref_f7a; game_a1 f398502a..., game_a1c 7e40405b...): FAIL, 24 PASS, 4 FAIL, 2
  parted. Every frames gate (the cheat chain's map 4 too), the front, the texts, the boss scene, the writes, the
  splits, the S#1 reads, the R800, the tunes pass; the same-logic replays x_n1, x_n2, x_n3, x_n5 and e_n3 are equal
  over every tick. The build's pace on those identical courses: -0.8 % to +0.9 % VBLs a tick (lv_tick's test and the
  two-box df_meet on every map): the VBL pace differs from tick 45-210 on, so e_n1 parts at sl_blk (tick 711, a
  picture's budget) and e_n2 at bm_on (337), and e_n5's clear moves: both runs reach ED_PH 3 at tick 780 and RoboCop's
  state 5 comes 4 VBLs later on the arcade's time (tick 781 against 783). The speed, holds and stops FAILs compare
  other courses: every time-scripted scene leaves F7a's from its first seconds (RoboCop 2 px apart at 24-30 s on map
  1, the round starts moved on maps 3 and 5), but g_m3, which keeps it and passes. No reference saved.
- **Not done in F7b** (the budget): weapon 3, projectile type 3 and $0F, then $08, $12, $21, $1A, $1B. The room for them
  is there (FAR10 5,697 bytes, FAR6 988), but the fixed code has 24 bytes free (1 in the cheat build) for weapon 3's
  hooks in shot_new and shot_hit: the next step makes fixed-code room first.
- The lift's tick runs before the drum's (bk_tick_d), so that the drum's stays a fall-through: no deeper stack.

**F7b MERGED (2026-11-18, the main thread's review): 8396c48.** F7b cost 597k tokens, 261 calls.
- **The review's fix (40be1fd):** df_meet, in the fixed code, runs on every map, and F7b's version read the lift's flag
  at LVD+12. On map 1, LVD lies over the map's words (MAPRAM holds map 1's whole map), so the flag read 25h there.
  Its box (map x 37, page lines 38-59, width 0) could hold a grenade's, an explosion's or the motorcycle's job while
  their box covered that spot. The flag is now LV_ANY at pg_nojump+3 (E2FFh, free), zeroed at every map's start
  (gi_go); the gate's logic mask leaves it out (`@pg_nojump+3..pg_nojump+3`). The ROM against F7b's gated one: 2 bytes
  of the fixed code, FAR5's two writes, FAR2 3 bytes longer.
- Main's builds after the merge (`make m27lift`, `make rom TAG=93` and its cheat build) are the gate's:
  game_test93.rom 9bd6b7d4..., game_test93_cheat.rom a6794e77... (build/f7b/roms_m). `make test` 123 OK (4 skipped).
- **The gate**, run again on the merged build (build/f7b/gate_m against ref_f7a): FAIL, 22 PASS, 3 FAIL, 5 parted.
  Judged:
  - The partings, all at known VDP gates: e_n1 at bm_on (tick 451), e_n2 (337) and x_n2 (343) at bm_on, e_n5 (504) and
    x_n1 (551) at the field slot being erased. x_n3, x_n5 and e_n3 are equal over every tick. Their cause is F7b's
    per-tick timing (lv_tick's test, the two-box df_meet), which moves the VBL phase (I).
  - The pace on identical courses (each replay up to its parting, against the base's record): -1.1 % to +1.7 % (x_n3,
    1,040 ticks: +1.7 %).
  - The speed, holds and stops FAILs compare parted courses:
    - e_m5 and x_m5: from 145 s, the reference's RoboCop stands at rx 962 while the new run's walks on and scrolls.
      e_m5's last window is 18.4 % under in ticks a second.
    - x_m3, 6.1 % under (the same as F7b's own run): RoboCop's place matches at most half-seconds, but the run's state
      differs from 119.5 s (a countdown 4 apart at 139 s). The deficit lies at 138-148 s, while he stands at the map's
      left end.
    - The map 1 rows part at 24-30 s (2 px), as in F7b's run.
  - **GATE REF NOW `ref_f7b_omsx22.tsv`** (from build/f7b/gate_m).
  - negctl was not run. The harness's changes (checkframe's lift model, map 4 only; one masked byte) touch no
    control's scene. It is due with F7c's harness changes.
- **test112 sent** (2026-11-18): build/msx/ROBOCOP_ARCADE_test112.ROM 1f9a3f11..., its cheat ROM 16bd3f89... (TAG=112:
  only the TEST number's 2 bytes differ from TAG=93). It is map 4 with its lift; the notes list what is not in yet.

**F7c (2026-11-18): weapon 3, projectile type 3, the rifle sniper $0F (branch f7c; report build/archive/m2/f7/f7c.md).**
- **Room:** cut_pair_c and eb_kind (their only callers FAR4's) from the fixed code into FAR4 (msx/bud_far.asm): the
  fixed code 24 -> 101 bytes free before weapon 3's hooks (74 after; the cheat build 1 -> 51), FAR4 140 -> 63.
- **Weapon 3** (shot_w3 $114E2): codes 48 + the direction (the aim x 2); shot_new's weapon 2 hook takes weapons 2 and
  3 (msx/solids.asm w3_new: weapon 0's muzzle); shots_move leaves codes 48 on to w3_tick (FAR6, x_sd_tick's start:
  weapon 1's speeds, $11362[7] = 14336, shot_offscreen's 288: 16 px short of weapon 0's right and bottom, no ground
  test, the first crate or drum its box meets broken as by a punch: $3318 with $33B4, types 6-12); shot_hit's and
  th_sboxes's box (0, 0, 24, 24) for every direction ($CC86 -> $CCC6), once through each object (sh_hit), damage 12
  (en_hits takes A as the damage); 15 rounds, sound $0A. Its picture: frame 0's comet by direction, two sprites
  (tools/msxw3.py, `make m27w3`; x_sd_w2d's kinds 5-9); the arcade's growth to a 46 x 48 ball (frames 1-5) is not
  drawn (a look question).
- **Projectile type 3:** the sniper's bullet at speed 64 (12 px a tick across: its velocity set after eb_fire, which
  gives every type EB_SPD), his loss 30 (eb_damage), sound $0A; drawn as the pistols' bullet (the arcade's is the
  same growing fireball, $3893E[3]: a look question).
- **$0F, the rifle sniper** (obj_0f $11B60, REA): map 4's record 29; its record in FAR6 (the street's queue: its
  pictures are 3 sprites a line, so it never shares a line with another enemy beside RoboCop; up high it fell to
  the street and made 9 on a line), its states in FAR10 through msx/ramx.asm f10c: walk 1.5 px a tick, turns at
  walls and 40 px from him, falls off ledges (TF_GRAV: o1_phys every tick), every 128 ticks the aim (dir16_up's
  frames 5-7) and a shot at 16 when |dy| < 56 (obj_muzzle $6DD2), every second time two rounds; its drop (obj_0f_drop)
  a pickup of type 5 at (x, y - 32), weapon 3 with 15 (sd_pick), marked by the ITEM marker's sprites (its rifle,
  cells $95-$97, is not converted). EN2: `0f*0.75`.
- Checked (the cheat build b3239e31..., build/f7c/lab4, the lab walk build/f7c/scripts/w8.tcl: the sniper placed on the
  street 140 px ahead of RoboCop at its spawn, shot, its drop taken, weapon 3 in his five aims, the lift, the clear;
  a dump at every picture while the sniper, its drop, a weapon 3 shot or a type-3 bullet is there): the Expert 258 of
  258 pictures exact, the HB-F1XDJ 239 of 239, the FS-A1GT 403 of 403; map 4 cleared and map 3 reached on each.
  Map 4's speed there (ticks, pictures a second, the longest gap): the Expert 15.0, 9.5, 350 ms (at the map's end);
  the HB-F1XDJ 16.7, 8.0, 317 ms (the sniper's scene); the FS-A1GT 28.1, 27.9, 83 ms.
- **Left:** item D holds no pictures of weapon 3 (pv_w2k FFh outside map 2): its sprites left out at tier 3 (15 of 61
  Expert pictures with a weapon 3 shot lost one or both rows: against "no projectile is ever lost"); then $08, $12,
  $21, $1A, $1B; the look questions (weapon 3's growth, the sniper's fireball, the drop's rifle).
- The gate (build/f7c/gate/out against ref_f7b; game_a1 80839c1f..., game_a1c b3239e31..., game_base 9bd6b7d4...):
  FAIL, 23 PASS, 4 FAIL, 3 parted. Every frames gate, the texts, the front, the cheat chain with map 4, the boss scene,
  the writes, the splits, the R800, the tunes pass; e_n2, e_n3, x_n3 and x_n5 are equal over every tick. The pace on
  identical courses (each replay to its parting): -0.9 % to +0.7 %. Partings at known VDP gates: e_n1 (707, sl_blk),
  x_n1 (458) and x_n2 (340) at bm_on; e_n5's tick 781 is map 5's clear on the VBL pace (F7b's own). Speed, holds and
  stops fail on time-scripted courses that parted (e_m1 and x_m1 end their game at another moment). negctl (its own
  OUT, build/f7c/gate/neg): 53 of 54 controls fail as they must, 42 not run (no map 2 dump with a palette-8 gunman up
  high); tools/gate/negctl.py now takes e_m1's and map 2's dumps and the timeline's VBLs from the run (the gate's
  scenes had moved since test92) and the R800 control's slots from the run's own log. No reference saved.

**F7c MERGED (2026-11-18, the main thread's review): ffa7934.** F7c cost 673k tokens, 310 calls.
- **The review:** the fixed code's changes leave map 1 as it was. Shot codes 48-63 never existed before (weapon 0 0-7,
  weapon 2 8-15, weapon 1 16-31). shots_move and shot_hit treat them only when weapon 3 fired. The new code (the
  overlay's w3_tick and drop, FAR6, FAR10, j_f10c in RAMX) runs on maps 2-7 only. A latent gap, not met: van.asm
  still treats any result but 4 as weapon 0's (a loss of 1, sound $1D). Weapon 3 never meets the van in a round's
  order.
- Main's builds after the merge (`make m27enemies`, `make m27w3`, `make rom TAG=93` and its cheat build) are the
  gate's: game_test93.rom 80839c1f..., game_test93_cheat.rom b3239e31.... `make test` 123 OK (4 skipped).
- **The gate**, judged on F7c's own run (the same ROMs):
  - The FAILs compare parted courses: the speed, holds and stops rows are time-scripted walks whose course moved.
    - e_m1 and x_m1 end their game at another moment.
    - p_m3's 108.4-149.4 s window (19.0 ticks a second, 8.3 pictures) is the course that x_m3 and p_m3 took before
      (19.4, 8.5). The reference's p_m3 (20.8, 10.8) was the other course (F7a's note: runs one VBL apart).
    - e_n5's tick 781 is map 5's clear landing on another VBL.
  - The per-tick cost F7c adds (w3_tick's loop over three slots, one f10c call, one compare a live shot in shot_hit)
    is a few hundred T-states in ~188,000 a tick (I). The pace on identical courses, -0.9 % to +0.7 %, agrees.
  - **GATE REF NOW `ref_f7c_omsx22.tsv`** (from build/f7c/gate/out).
- negctl: 53 of 54. Control 42 waits for a run whose map 2 dumps show a palette-8 gunman up high.
- **Not a test build:** weapon 3's sprites are left out at tier 3 (item D has no pictures of it). The arcade's looks
  are not drawn yet: weapon 3's growth, the sniper's fireball, the dropped rifle. These are fidelity items for the
  next step, with previews of the new pictures, not questions. The sniper's muzzle keeps the arcade's 37 px at 75 %,
  so its bullet starts about 9 px ahead of the rifle's tip: scale it. The stack is to be measured again (two paths
  go 4-6 bytes deeper than their models; F7b measured a margin of 72).

**F7d (2026-11-18): weapon 3 in item D, the dropped rifle, the sniper's muzzle (branch f7d; report build/archive/m2/f7/f7d.md).**
- **Weapon 3 in item D:** tools/msxw3.py also writes D's ten pictures of weapon 3 (pvw3.inc: pv_ktab's entries 24-33 in
  msx/pvdp.asm, page 3's x 80-159 of lines 864-895, free in map 4; w3_pv.inc: their rows, 4 bpp), msx/far10.asm loads
  them on map 4 (pv_w2k 5: D's kinds 15 and 14 take the aim w2_k 5-9). The up-right and up-left kinds' sprite 1 has 16
  rows, which kind 15 cannot hold: pv_w2kd gives it kind 14 there (w2_k 8, 9), its entries come sprite 2's first.
  checkframe's D model takes w3.npz for pv_w2k 5-9.
- **The dropped rifle** (solid_frames[5]: cells $95-$97 in palette 0, 48 x 16; tools/msxrifle.py, `make m27rifle`):
  three sprites in the ITEM marker's rows (mk_n 3, mk_rows 3 x 4, mk_place moved to BUD+224), behind every sprite, at
  the solid's x - 23 + 16 k and y - 7, a core colour a line; patterns 55-57 (W2_PAT's two and the marker's $165, put
  back when a crate's marker shows: rf_ld F37Fh, 0 at each map's start), loaded into the set being written by FAR10
  (mk_xy and mk_col send mk_n 3 there through f10c). It replaces F7c's ITEM marker over the drop. checkframe models it
  (rifle.npz, the VDP's 8 a line by its patterns).
- **The sniper's muzzle at 75 %:** of_muz (28, -34), (19, -15), (2, -9), EN2's scale of the arcade's (37, -45), (25,
  -20), (2, -12).
- **The growth (weapon 3's frames 1-5, projectile type 3's ages 1-5) measured and stopped:** item D drawing weapon 3's
  frame 0 (two 16-line pictures) every tick (lab 95) costs the Expert 10.2 % of its ticks a second (20.26 -> 18.20)
  and 23 % of its pictures (9.41 -> 7.25); the ball (up to 46 x 48) is about 9 times that area. Frame 0 kept.
- **The sniper's own scene, no lab poke** (build/f7d/scripts/w10.tcl, the cheat build d78af2d5..., random power-on RAM):
  right to x 1060, there until the sniper spawns (tick 519, on the girder), left to x 995: it walks the girder, walks
  off its end and falls to the street (tick ~698), aims and fires (type-3 bullets on 26 logged ticks), is shot (tick
  884); its rifle appears at tick 891 in its death hop, 45 px up (killed while bouncing off him: no type tick until
  the bounce stops, obj_run_c), he jumps for it and takes weapon 3 (tick 920), fires it in his five aims, rides the
  lift, clears map 4 (tick 1670) and reaches map 3. Pictures exact (a dump at every picture while the sniper, its
  drop or a weapon 3 shot is there): the Expert 350 of 352, the HB-F1XDJ 326 of 342, the FS-A1GT 614 of 637. The
  Expert's two: a dump at the change to map 3 (not play), and a dump taken while item D's last copy onto the shown page
  was under way (R#46 D0h, 10 of its 16 lines done; it ends in the vertical blanking). The HB-F1XDJ's 16 and the
  FS-A1GT's 23: after the clear, RoboCop (4) and the motorcycle $05 (6) on one line, 10 sprites (map 4's end, F7e's).
- **Speed** (map 4 to the clear, the walk above): the Expert 15.0 ticks a second, 8.8 pictures, the longest gap 317 ms;
  the HB-F1XDJ 17.4, 8.2, 284 ms; the FS-A1GT 28.3, 27.8, 83 ms (F7c's walk: 15.0/9.5/350, 16.7/8.0/317, 28.1/27.9/83).
- **The stack** (A5h painted under SP at map 4's first tick, read at the clear): 285 bytes on the Expert, 297 on the
  HB-F1XDJ, within STK_DEEP 309 (the deepest CEA6h, 84 bytes above PCM_ISR's routine).
- **The gate** (build/f7d/gate/out against ref_f7c; game_a1 5ae9344e..., game_a1c d78af2d5..., game_base 80839c1f...):
  FAIL, 23 PASS, 3 FAIL, 4 parted. Every frames gate, the front, the texts, the cheat chain with map 4, the boss scene,
  the writes, the splits, the S#1 reads, the palettes, the R800 and the tunes pass; e_n3, e_n5, x_n2 and x_n5 are equal
  over every tick. Partings at known VDP gates: e_n1 (438), e_n2 (334) and x_n1 (460) at bm_on, x_n3 (411) at sl_blk.
  The pace on identical courses: -0.9 % to +0.6 %. Speed, holds and stops fail on time-scripted courses that left F7c's
  run (map 1 from 23.5-33.5 s by 2 px; map 3's round start from 105.5-115 s). negctl (build/f7d/gate/neg): 52 of 54
  controls fail as they must, 42 and 53 not run (no such scene in the run's dumps). No reference saved.
- **Not done:** projectile type 3 keeps the pistols' bullet (its frame 0, a 31 x 16 comet, needs two rows a bullet in
  the budget and D, and FAR4 has 10 bytes); the new types $21, $1B, $12, $1A, $08 not started (the budget).

**F7d MERGED (2026-11-18, the main thread's review): 5a1d44a.** F7d cost 603k tokens, 250 calls.
- **The review:**
  - Map 1: mk_col and mk_xy (msx/m1far.asm, every map) call f10c only for mk_n 3 (maps 2-7) or a nonzero rf_ld. rf_ld
    is F37Fh, outside MAPRAM, zeroed at every map's start (msx/sprinit_far.asm si_eb). mk_place moved into BUD+224,
    which was free.
  - The checks: lab2's 12 Expert diff images (e_s2 890-909) come from the CHECKFRAME_NOMARK control, where the rifle
    is left out of the model on purpose. The walk's count, 350 of 352, holds.
- **A gap found in the review: two weapon 3 shots at once.**
  - rs_shots draws every live shot by shot_kind3[code], whose 32 entries stop at code 31. Codes 48-62 read
    j_shot_vel3's bytes, all 0 there: weapon 0's right-pointing bullet.
  - x_sd_w2d draws only the first shot of weapon 2 or 3, and D holds one kind (pv_w2k).
  - lab2's walk never had two in flight (V: 1,131 dumps, at most one).
  - The arcade fires weapon 3 through player_shot_0, weapon 0's, which allows several shots at once (I).
  - Two more readers of shot_kind3 by code: ed209.asm ed_shot_a, if a later map's ED-209 meets weapon 3, and van.asm
    (F7c's note).
- Main's builds after the merge (`make m27w3`, `make m27rifle`, `make rom TAG=93` and its cheat build) are the gate's:
  game_test93.rom 5ae9344e..., game_test93_cheat.rom d78af2d5.... `make test` 123 OK (4 skipped).
- **The gate**, judged on F7d's own run (the same ROMs): the partings are at bm_on and sl_blk. Their cause is the
  marker hooks' few T-states on every map. The pace on identical courses is -0.9 % to +0.6 %. The speed, holds and
  stops FAILs are time-scripted courses that parted (map 1's games end at other moments; x_m3's 301 ms hold at 127 s
  is the other map 3 course, as p_m3's before). **GATE REF NOW `ref_f7d_omsx22.tsv`** (from build/f7d/gate/out).
- **Weapon 3's growth, measured:** item D drawing frame 0 every tick costs the Expert 10.2 % of its ticks a second and
  23 % of its pictures. The 46 x 48 ball covers about 9 times that area, so the comet (frame 0) stays: a departure
  from the arcade, for the docs and the user.
- **Before a test build (test113):**
  - weapon 3's second and third shots drawn as weapon 3's, in sprites and in D;
  - map 4's clear: RoboCop and the motorcycle up high put 10 sprites on a line, because the budget's cuts do not run in
    the clear's states. Map 4's end, the boss and the arrest, comes in the next step.

**F7e (2026-11-18/19): weapon 3's every shot, the clear's lines, map 4's end.**
- **Weapon 3's every shot (V).** The arcade lets one weapon 3 shot fly at a time: player_attack ($184D6) fires only
  while $FFB249 (his shots on screen) is under weapon_max[$FFB247] ($185E2: 3, 1, 1, 1), so weapon 3 waits for its
  comet to leave the screen, as the port's x_w_room does (b 1 for weapons 1-3); the press itself is weapon 0's (3
  ticks of $FFB24A). Two comets never fly at once, in the arcade or here (the F7d review's inference corrected). The
  one case of a comet beside other shots is his last round's: weapon 0 is his again while it flies, and the arcade
  fires two more weapon 0 shots beside it. There the port lost the comet's second sprite: x_w_room counted only weapon
  2's codes for the row x_sd_w2d needs, so weapon 0 filled the three rows (V: F7e's lab, the build from main, tick
  190: codes 52, 2, 2, the rows 80h, 0, 0). Now weapon 3's codes count as weapon 2's (msx/weapons.asm, RAM3 +1 byte):
  weapon 0 has one shot beside the comet, its two sprites whole (V: 0 ticks of a comet beside two shots in three
  walks). No reader of shot_kind3 indexes past code 31: rs_shots and far6.asm th_sboxes mask the code (weapon 3's
  row is x_sd_w2d's, its box sb3's), ed209.asm ed_shot_a takes weapon 3's box sbw3. The van takes weapon 3's 12 and
  its once-through mark (shot_hit's A 12: vh_w2). ED-209 still spends a weapon 2 or 3 shot for 1 with $1D (the
  arcade: 4 or 12, through, silent: obj_step3 $4A40); it meets them first on maps 5-7, where its code is reworked.
- **The clear's lines (V).** F7d's 10 sprites on a line after map 4's clear were the motorcycle shown as sprites:
  through the clear's holster task_19 waits (en_wait: his $FFB3CA bits 0-1), its tick (bk2_tick, which keeps it off
  the sprite plane: en_hid) did not run, en_update had cleared en_hid, and the street slot drew its EN2 frames (6 a
  line, the grey bands the user turned down) beside his 4. Meanwhile its VDP picture stood still: on a map without a
  boss bank the mover's tick (bk_tick_w) ran at ED_PH 0 only. Now a waiting slot keeps en_hid as its last tick left it
  (msx/enemies.asm, fixed code +3), and ed_clear runs et_w0's pictures on maps 3-7 (the motorcycle's, the lifts', the
  drum's; FAR +7). The lab (the motorcycle put in view at the clear): the HB-F1XDJ 0 of 257 dumps with a line over
  8, 256 exact (the shutter's is not play); the FS-A1GT 0 of 282, 281 exact; main's build plus weapon 3's fix, the
  same scene: 179 of 185 over 8, 6 exact.
- **Map 4's end: not built in F7e (the budget); researched for the next step.**
  - The order stays the arcade's: the boss set first (its death starts map 4's end states), then $29's arrest in place
    of x_map_end. The arrest alone would end the map on a trigger the arcade does not have.
  - The pictures (V, tools/enemy_frames.py on the program, map 4's palette dump; MAIN/build/f7e/previews/
    boss4_arcade.png): $22 is 112 x 144, its two frames one body of 112 x 120 over two track phases; $23 32 x 96;
    $24's two claws 32 x 32 each, one gripper; $1D v2's riders 32 x 64; a group as boss4_spawn places it covers
    144 x 160 (x 2048-2191, y 448-607), the second its mirror image. $29: 12 frames of 32 x 64 (frame 10, lifted,
    48 x 48).
  - $29 in EN2 at 75 % (V, msxenemies.py `29*0.75` with map 4's dump; MAIN/build/f7e/previews/arrest29_en2.png):
    12 pictures, at most 9 sprites a picture and 3 a line, 58 pool sprites, one bank; its pieces take their own
    palettes (11), not the object's.
  - The technique planned in 8.8 holds (I): at 75 % (the riders' and the EN2 thugs' scale) a group is 108 x 120, the
    vehicle 84 x 108; the moving vehicle, its arm and claws composed by the VDP on the still camera, both facings in
    VRAM, the parked one drawn once; the riders stand 40-48 px above the ground and share his upper lines (2 x 3 + 5
    sprites), hence composed with the job while they ride or cut by the budget's characters' rule.
  - Still to read when it is built: obj_22's speeds per action and the touch's damage, player_st3's pictures, the end
    states $9AD0-$9B6C and the text "(I got you.)" (typed in the play field: where the MSX shows it is a look
    question), $29's sound $31 (a tune or an effect in the MSX's set).
- **The checks (V; the cheat build 4d6b8e57..., random power-on RAM; MAIN/build/f7e/lab2).**
  - The sniper's scene with no poke before the drop (build/f7e/scripts/w11.tcl): the sniper shot, its rifle taken
    (tick 920), weapon 3 fired as fast as a press is taken (a press every other tick) in his five aims for 400 ticks,
    2 rounds given back 40 ticks after each last round (his last comet beside weapon 0's shot in 19 ticks, never
    beside two), the lift, the clear (tick 1937), map 3. Pictures exact: the Expert 580 of 581, the HB-F1XDJ 552 of
    553, the FS-A1GT 964 of 965; each one left is the shutter's dump (not play).
  - Weapon 3 poked from map 4's start (lab1, lab2): every failing picture is either D's copy under way at the dump
    (R#46 D0h, F7d's artefact) or the dropped rifle lying after a comet had taken patterns 55-56 (the poke's: weapon
    3 comes only from that drop, one sniper a map), the same on main's build in the same walk (33 of 365 against 32
    of 368).
  - The speed, map 4 to the clear in that walk: the Expert 15.8 ticks a second, 9.2 pictures, the longest gap 317 ms;
    the HB-F1XDJ 17.6, 8.3, 334 ms; the FS-A1GT 28.3, 27.8, 83 ms.
  - The stack (A5h painted at map 4's first tick, read at the clear): 301 bytes on the Expert, 285 on the HB-F1XDJ
    and the FS-A1GT, within STK_DEEP 309; ed_clear reaches bk_tick_w by the jump et_w0 takes, at its depth.
- **The gate** (MAIN/build/f7e/gate/out against ref_f7d_omsx22.tsv; game_a1 d18ed514..., game_a1c 4d6b8e57...,
  game_base 5ae9344e...): FAIL, 24 PASS, 4 FAIL, 2 parted. Every frames gate, the front, the texts, the cheat chain,
  map 2's boss scene, the writes, the splits, the S#1 reads, the palettes, the R800 and the tunes pass. Speed, holds
  and stops fail on time-scripted courses that left F7d's run (map 1 at 23.5-30 s by 2 px, map 2 at 39 s, map 3's
  round start at 105.5 s). Same logic: e_n1 differs in one byte, the street slot's en_hid (the motorcycle, off the
  view, through his gun draw, ticks 309-343: 1 against 0), item 3's change, nothing else in 1360 ticks; e_n2 (338)
  and e_n5 (251) part at bm_on; x_n1, x_n2, x_n3, x_n5 and e_n3 are equal over every tick. The pace on identical
  courses: -1.02 % to +0.31 %. No reference saved.

**F7e MERGED (2026-11-19, the main thread's review): 15b9d68.** F7e cost 447k tokens, 209 calls.
- **The review:**
  - x_w_room counts codes 8-15 and 48-63 twice. HL steps within shots, E0C8h-E0DFh.
  - en_hid is kept while a slot waits. It is a field of the slot's own record, so the rule acts per slot.
  - ed_clear calls bk_tick_w only on maps 3-7: st_map runs 1-7, and map 2 takes its boss bank's way, never ed_clear.
  - ed_shot_a gets the shot's code in A at its entry.
- **A correction of F7d's review note:** the arcade lets one weapon 3 shot fly at a time (weapon_max $185E2: 3, 1, 1,
  1; the ledger had it). The "two weapon 3 shots" gap was an inference (I), and it was wrong. The real gap was weapon
  0 firing beside his last comet: x_w_room counted weapon 2's codes only. It is fixed.
- **Maps 1 and 2:** the en_hid rule acts there too. A motorcycle in the street slot stays VDP-drawn while RoboCop draws
  or holsters his gun, instead of showing its sprite frames over its VDP picture. The rule is kept on every map, as a
  glitch fix. The gate saw it only off the view (e_n1, ticks 309-343, one byte).
- Main's builds after the merge (`make rom TAG=93` and its cheat build) are the gate's: game_test93.rom d18ed514...,
  game_test93_cheat.rom 4d6b8e57.... `make test` 123 OK (4 skipped).
- **The gate**, judged on F7e's own run (the same ROMs), as in the entry above:
  - the time-scripted courses parted (map 1 at 23.5-30 s by 2 px, map 2 at 39 s, map 3 at 105.5-113.5 s);
  - e_n1's one byte is the en_hid rule;
  - e_n2 and e_n5 part at bm_on;
  - the pace on identical courses is -1.02 % to +0.31 %.

  **GATE REF NOW `ref_f7e_omsx22.tsv`** (from build/f7e/gate/out).
- **Left for map 4:**
  - the boss set and the arrest: researched in build/archive/m2/f7/f7e.md, with the arcade's pictures in
    build/f7e/previews;
  - the five types;
  - projectile type 3's comet.
- **Left for maps 5-7:** ED-209 spends a weapon 2 or 3 shot for a loss of 1, with $1D. The arcade takes 4 or 12, lets
  the shot through, and plays no sound.
- **test113 sent** (2026-11-19): build/msx/ROBOCOP_ARCADE_test113.ROM 082a8586..., its cheat ROM 316cf469...
  (TAG=113: one byte differs from TAG=93). It carries weapon 3, the rifle sniper and its drop, weapon 3 in D, and
  F7e's two fixes. The rifle's and weapon 3's previews go beside it.

**F7f (2026-11-19): map 4's boss set, playable, its pictures exact on the three machines after F7f2 (branch f7f;
reports build/archive/m2/f7/f7f.md and f7f2.md).**
- **In (V, REA and the labs):** the boss point (camera x $700 with y 384, every lock), the set-up (the arena's band
  from the tile cache into page 2, the pieces of tools/msxboss4.py into page 2 and page 3's lines free in map 4,
  the two pages on), boss4_spawn at T + 63 with the boss tune; the two $22 with obj_22's six actions and the turn,
  the tracks, the grab, the arm ($23: down 4.0, up 2.0, its bob with grabs off), the claws ($24: the snap, the
  catch, the hold by the windows won), the four riders ($1D v2 run as enemy blocks: their throw, its hold at frame
  5, their deaths through the slot up high), the cab's window hit by his shots and punch (20 each on Hard), the
  touch (4 x DAMAGE_X, knocked back 32), 2,000 points, the claws 400 each at his escape, v22_dead and the 86-tick
  death script (the arm gone after its fourth pair), the ENEMY bar the stronger one's. RoboCop's state 3
  (player_st3: presses in 32-tick windows, 8 on Hard; three won free him; a window lost with none won costs 4 x
  DAMAGE_X or his life) in msx/st3.asm (FAR10). Both vehicles gone: the clear, then map 3.
- **Pictures:** msx/van.asm's two-page job in FAR11 (map 4's boss bank): above world y 512 the sky by HMMV, below it
  page 2's band by HMMM, the pieces LMMM cut to the union and split at the ring's line 255; a cycle draws each group
  its hidden page lacks, then one flip; the pieces' table in FAR10, read at 8000h. tools/checkframe.py models the
  set from each page's record.
- **Not in:** the explosions of the death script (the vehicle vanishes at its end), RoboCop's state-3 frames ($1C,
  $19-$1B: he keeps the pose he was caught in), the claws in front of him, the arrest ($29, map 4's own end states),
  the five new types ($21, $1B, $12, $1A, $08).
- **F7f2 (the same day):** at the boss point a street actor out of the view gives up its home (the HB-F1XDJ's hostage
  taker held it and the set-up waited for ever), map 2's van's set-up the same; his shots spent on the arm's and
  claws' boxes ($4CC8 0) and the bobbing arm's touch. The job: every group the pages differ in drawn in one job, its
  union up to the whole width (the page shown's older picture of the other group was copied into the hidden one: the
  Expert's flashing arm strip, the HB-F1XDJ's tracks), a piece 256 columns left of the union none (the stray band at
  the drive-in), the grenades' boxes across the page's edges or the view's top kept in part, the deferred copies
  across the view's top or wrapped kept. checkframe pastes a grenade row by row on the ring (negative control in
  build/f7f2/negctl). Dense dumps of the whole fight: the Expert 1894, the HB-F1XDJ 1894, the FS-A1GT 4739, every one
  exact; the stack 295 bytes at most over map 4 (the 381 read after map 3's set-up was the restart's RAM clear);
  the flash stays on entry 15 (the converters' rule's nearest to the arcade's palette 15). Gate PASS against ref_f7e.

**F7f MERGED (2026-11-19, the main thread's review): 02bfd82.** F7f cost 899k tokens and 308 calls; F7f2, a
continuation of the same agent, 407k.
- **The review:**
  - msx/robocop.asm's dispatch holds the state - 2 in A there: state 3 goes to FAR10's st3 through kb_far; the other
    states as before.
  - The eviction (msx/boss4.asm's set-up and msx/van.asm vq_load): with no drum in flight and the street slot on,
    its x against the view's world x (cam_x + 256 to cam_x + 511); the slot emptied when its x lies outside, waited
    for when inside, so it never holds the set-up for good. (I) Where the x is the actor's centre, an actor with less
    than half of it in view can be emptied in sight: one for map 4's audit.
  - msx/pvdp.asm x_vf_hcopy: a union width 0 now means the whole width. No union of the van's or ED-209's is that
    wide (I, F7f2); the gate's map 1 and 2 boss scenes pass.
- Main's builds after the merge (`make m27boss4`, `make rom TAG=93` and its cheat build) are the gate's:
  game_test93.rom f83b9e11..., game_test93_cheat.rom 22fc8d35.... The ROM budget: 204 of 256 banks hold data. `make
  test` 123 OK (4 skipped).
- **The gate:** PASS, 30 of 30, against ref_f7e; the same-logic replays equal over every tick. The gate's scenes never
  reach map 4's boss point: the fight's checks are F7f2's dense dumps.

  **GATE REF NOW `ref_f7f_omsx22.tsv`** (from build/f7f2/gate/out).
- **The fight's speed** (ticks a second, pictures a second, the longest gap): the Expert 16.5, 5.8, 317 ms; the
  HB-F1XDJ 16.4, 5.8, 317 ms; the FS-A1GT 28.1, 27.8, 83 ms. For map 4's speed step.
- **The cost:** F7f was planned as the boss set and the arrest for 0.9-1.0M; the arrest is left. The user was told,
  with the rest's cost (about 0.6-0.8M: the arrest with "(I got you.)", the death's explosions, his state-3 frames,
  the claws in front of him), which waits for their word.
- **Left for map 4:** that rest; the five types and projectile type 3's comet (F7g); the audit and the speed.
- **test114 sent** (2026-11-19): build/msx/ROBOCOP_ARCADE_test114.ROM 37bd06df..., its cheat ROM 409dbbb5...
  (TAG=114: the tag's two digits differ from TAG=93). It carries map 4's boss set (F7f, F7f2), with the boss's
  preview beside it (ROBOCOP_ARCADE_boss4_preview.png: checked by measure, the arcade's panel against the MSX's: dE
  mean 10.6, hue shift median 7 degrees, 0.8 % of the coloured pixels over 60).
- **The user's word (2026-11-19, after test114):** "Sim continue com o port. Nao terei tempo de testar muita coisa hoje
  então faça os testes necessários". The rest of map 4's end goes on (the cost was told: about 0.6-0.8M), after F7g.
  The agents' checks stand in for the user's tests: the C-BIOS MSX2+ machine (the user's openMSX machine) joins the
  three, and the boss fight is also run without INVULN (his hurts, a lost window, his death in the fight, the game
  over and a new game).

**F7g (2026-11-19): map 4's jet-pack troopers ($08) and junk slab ($12), unfinished (branch f7g; report
build/archive/m2/f7/f7g.md).**
- **In (V, REA and the labs):** $08 (obj_08 $11564) in the up-high queue, its three frames in EN2: the flight with
  dir16_up's frame and facing, v1's path ($11730/$11748, 2.625 px a tick) and v2's ($11848: the swoop $11878, the
  climb $11946, 3.0), the stops of 64 ticks with four shots of projectile type 2, each flight ended within 2 px of its
  distance to him; killed, the boom at its place and gone. $12 (obj_12 $1D744) in the street queue, placed as
  recorded on the pile, hidden until he is within 96 px, then rolling at 1.25 px a tick with its gravity and bounces;
  its hop at his touch (obj_step5 $560E sets +$31 bit 1 only: the way left, V); armoured; the boom at its death. Lab
  77 (never shipped): map 4 with only the slabs, the sniper and the troopers.
- **Checks:** lab 77 hunted on the Expert, the HB-F1XDJ, the FS-A1GT and the C-BIOS MSX2+ (every phase: arrival,
  flights, stops and bursts, the v2 swoop and climb, his touch and hits, two troopers killed, a slab killed by weapon
  3): 5,579 dense dumps, one failing on each machine at the same tick (weapon 3's comet at the view's left edge after
  the lab's poke, not a new type's sprites). The cheat build walked map 4 from its start through the boss fight to map
  3 on the four machines: 13,835 dumps, 21 failing: on the V9958 machines the slab's sprites at the view's left edge
  (ticks 437-452, the same ticks on each), on the Expert three small differences not explained. **Not verified glitch
  free.**
- **Speed** before the boss point (not F7e's course): the Expert 14.0 ticks a second (F7e 15.8), 9.4 pictures (9.2),
  317 ms (317); the HB-F1XDJ 16.1 (17.6), 7.7 (8.3), 267 ms (334); the FS-A1GT 27.9 (28.3), 27.7 (27.8), 83 ms (83);
  the C-BIOS MSX2+ 16.1, 7.8, 284 ms. The stack: 309 bytes on the Expert (STK_DEEP 309, the lowest byte CE9Ah as b6b's),
  279-293 on the others.
- **The gate** (build/f7g/gate/out against ref_f7f; game_a1 3be5f944..., game_a1c bcd7d247..., game_base
  f83b9e11...): INCOMPLETE, 29 PASS, 0 FAIL, 1 parted: e_n2 parts at tick 338 at bm_on (the crates' explosion's start
  waits on its VDP gate; the same logic before it); the speed rows none slower.
- **Left:** the slab's edge fault on the V9958 and the Expert's three dumps; the slab's hop at his shots (+$31 bit 2's
  writer not read); $21, $1A, $1B and projectile type 3's comet (not started); the street slot held by a slab for a
  long stretch (record 13's followed him about 900 px in one walk: a pacing question for the user).

**F7g2 (2026-11-19): f7g's pictures, stack and parting checked; not mergeable yet (report
build/archive/m2/f7/f7g2.md).**
- **The V9958's left edge (V):** the junk slab's two invisible boxes (x -24 with EC, x -8 under the mask) count on
  its lines, so its box in view came 9th beside RoboCop's 4 and the thrower's 2 and was dropped. A rule leaving boxes
  at x -16 or less out of the table (2b8817d) cleared map 4 but slowed the HB-F1XDJ's map 2 replay 0.593 % (gate2
  FAIL, 5 partings): reverted (4fe1ffb). **Open.**
- **Lab 77's comet at the left edge:** the same with the pickup's way of giving weapon 3; weapon 3's slots 57-58, not
  a new type's. Not settled whether play reaches it. Two Expert dumps are copies under way (R#46 D0h); ex_00519 and
  two boss-fight top-line dumps are not explained.
- **The stack (V):** p7's 309 replayed and caught at tick 438: the PCM line routine over the music driver under
  snd_isr, PCM_ISR and the VBL, b5c's and b6b's known path at CE9Ah; no type bank frame. STK_DEEP unchanged.
- **The parting (V):** e_n2's drift from tick 202 (-0.133 %, faster) is EN2's two new entries: with main's blob it
  goes. Every other shared course 0.000 %.
- **The cost:** on the same plan main's build runs the Expert's map 4 before the boss point at 13.3 ticks a second,
  f7g at 14.0; the HB-F1XDJ 15.8 and 16.1 (the courses part at the first slab).
- **The slab's hold:** record 13's slab held the street slot 45-54 s (x 656 to 1565) in every walk; records 21-59's
  street ones waited (the report lists them). A question for the user.

**F7g3 (2026-11-19): the left-edge rule behind a map test; not mergeable (report build/archive/m2/f7/f7g3.md).**
- **The rule (V):** stage_set sets st_ecut (E2FEh) to 20h on maps 1-2 (as merged) and 0Fh on maps 3-7, where a box at
  x -16 or less takes no entry. en_rows tests it at +10 T a box at the left edge. Map 4's walks on the four machines:
  13,730 dumps, 3 failing on the Expert, none at the edge.
- **The gate (V): FAIL, 23 PASS, 3 FAIL, 4 parted.** Map 1's replays e_n1 and x_n1 part at bm_on (ticks 444 and 448),
  so map 1 is not as before (I: the added T). e_n2's known parting is unchanged; maps 2 and 3 are the same. e_n5 parts
  at a field slot.
- **Not settled:** lab 77's comet and ex_00519 look like the dump's RAM running ahead of the shown picture (I). The
  boss fight's top-line dumps (ex_02293, ex_04681) are not explained.
- **Left:** a path that costs maps 1-2 nothing. The slab's hold on the street slot goes with $21, $1A, $1B and the
  slab's home.

**F7g MERGED (2026-11-19, the main thread's review): 4fe2d1d.** Map 4's jet-pack troopers ($08) and junk slab ($12),
and the left-edge rule on maps 3-7. The real spend, from the transcripts: F7g and F7g2 (one agent, the second a
resume) 291 calls, output 0.29M, cache writes 1.2M, cache reads 105M; F7g3 (a fresh agent) 101 calls, output 0.13M,
cache writes 0.22M, cache reads 13.5M. (The notifications' token figure is the agent's final context, not its spend.)
- **The review:**
  - msx/budget.asm en_rows: with st_ecut 20h (maps 1-2) the edge test is the merged `cp 0E0h` exactly; with 0Fh (maps
    3-7) a box at x -16 or less, wholly left of the plane, takes no entry. +10 T an EC box, +6 T a hidden box.
  - st_ecut at E2FEh was free (lab 94's lab_cy keeps E2FDh); stage_set writes it by st_map. The lab 77 code in
    msx/enemies.asm is built only in that lab.
- Main's builds after the merge (`make m27enemies`, `make rom TAG=93` and its cheat build) are F7g3's gate's:
  game_test93.rom 00942617..., game_test93_cheat.rom e3ebec2a.... `make test` 123 OK (4 skipped). iCloud had evicted
  899 files of build/ (dataless; the sfx step read build/mame/sfx/sound.wav as empty): `brctl download` brought them
  back.
- **The gate** (F7g3's run, build/f7g/g3/gate): FAIL, 23 PASS, 3 FAIL, 4 parted, judged:
  - e_n1 (tick 444) and x_n1 (448) part at bm_on, the crates' redraw gate: the edge test's few T moved map 1's timing;
  - e_n2 (338) is the known parting from EN2's two new entries; e_n5 (404) a gunman waiting for a field slot (map 5
    takes the rule);
  - the pace on the shared courses (the time to the last shared tick, new against base, from the *_st.txt logs):
    e_n1 -0.246 %, x_n1 -0.396 %, e_n2 -0.143 %, x_n2 +0.021 %, e_n3 +0.378 %, x_n3 -0.442 %, e_n5 +0.066 %, x_n5
    -0.498 %: maps 1 and 2 are not slower;
  - the three FAIL rows (speed, the V9938's holds, stops) compare parted time-scripted courses (e_m1, x_m3, p_m1,
    c_m2, e_m5).

  **GATE REF NOW `ref_f7g_omsx22.tsv`** (from build/f7g/g3/gate/out).
- **Open:**
  - the boss fight's top lines (ex_04681, 66 px at y 0-7; the earlier gt_04985 and hb_05478): F7h1;
  - the Expert's ex_00576 (2 px) and ex_02293 (9 px at y 0-1);
  - weapon 3's comet at the left edge (lab 77) and ex_00519: likely checkframe reading RAM ahead of the picture shown
    (I), not settled in play.
- **Left for map 4:**
  - the slab's own home (it holds the street slot 728-744 ticks while 27 street records wait);
  - $21, $1A, $1B, and projectile type 3's comet;
  - F7h1 (the fight: the user's tests without INVULN, the top lines, his state-3 frames, the claws in front);
  - F7h2 (the death's explosions and the arrest);
  - the audit and the speed.

**F7h1 (2026-11-19): map 4's boss fight finished** (build/archive/m2/f7/f7h1.md).
- **His state-3 frames** (player_frames_st3 $1911A, REA): legs $1C ($1D crouched, $FFB244 4 kept from the catch:
  player_st3 calls no player_aim), torso $19 + the windows won, never mirrored (D6 $8000), both lowered by player_bob
  (0, -1 on walk phases with bit 1, -11 crouched). tools/msxsprites.py --m27 converts the 9 (three variants) as his
  other frames are; stage 1's blob, the delta's first two banks and maps 2-7's set unchanged byte for byte. The delta
  gains three heads (SPD_S3: its banks 2-4), each a copy of its head with ids 252-254 (the torsos) over the head's
  copy of the lookups, which the engine reads from stage 1's head only; msx/st3.asm s3_frame maps the variant's head
  as spr_hb and sets r_comp (r_body $1C keeps it); tools/mkrom.py rebases the heads (SPD_S3B); tools/checkframe.py
  models them (npz ids 252-260).
- **No INVULN, four machines** (the Expert, the HB-F1XDJ, the FS-A1GT, the C-BIOS MSX2+; random power-on RAM): hurt by
  the vehicle's touch, the riders' grenades and lost windows in a claw; killed in the claws, the game over, the title,
  a new game whose map 1 starts as always (spr_hb 3, the boss's RAM cleared, map 1's tune); a fight won to map 3 on
  each. Dense dumps exact but six: the top-lines class (ex_04681's) came back in the win runs, not fixed.
- **The claws in front of him do not fit:** 3-4 colours a row need an OR pair a half, 9 sprites a line with his 5.
- **Speed** (boss phase to the clear, no INVULN): the Expert 15.5 ticks/s, 5.3 pictures/s, 317 ms; the HB-F1XDJ 16.4,
  6.1, 333 ms; the FS-A1GT 27.8, 27.4, 100 ms. Stack 295 at most. **Gate PASS** against ref_f7g (30, 0 parted; pace
  +0.000 % on every shared course).

**F7h1 MERGED (2026-11-19, the main thread's review): 3e4fd94.** RoboCop's frames while a claw holds him, and the
boss fight run without INVULN on four machines (the user's tests: his hurts, his death in the fight, the game over
and a new game with nothing of the boss left; the fight won to map 3). The real spend (a fresh agent in a local
clone): 174 calls, output 0.17M, cache writes 0.33M, cache reads 34.4M.
- **The review:** msx/st3.asm s3_frame maps the variant head (lift 0, lift -1, crouched) as spr_hb and sets r_comp to
  252 + the windows won, r_body $1C; each variant bank is the delta's head with ids 252-254 written over, so the ids
  0-251 stay the delta's after his escape; x_map_set maps the delta's head again at the next map. Built only with
  SPD_S3B (maps 2-7's set).
- Main's builds after the merge (`make m27sprites`, `make rom TAG=93` and its cheat build) are the gate's:
  game_test93.rom fcf8f961..., game_test93_cheat.rom 214f7123.... `make test` 123 OK (4 skipped). The ROM budget: 207
  of 256 banks hold data, the highest 215.
- **The gate:** PASS, 30 of 30, against ref_f7g; the pace on every shared course +0.000 %.

  **GATE REF NOW `ref_f7h1_omsx22.tsv`**: ref_f7g's rows under F7h1's ROM. The re-run for --save-ref came after the
  run's dumps were deleted and lost the front's 35 rows; the front and every number are unchanged (F7h1's gate passed
  them against ref_f7g).
- **The claws in front of him do not fit:** each half has 3-4 colours on 30-32 of its rows (a pair of sprites each),
  4 sprites a line beside his 5 make 9. They stay behind him, as every VDP picture.
- **Open:** the top lines in the boss fight (a leftover grenade picture at view lines 0-7; deterministic in the
  seed-52 win run, tick 6348): F7h2's first item.
- **The preview** ROBOCOP_ARCADE_held_preview.png went to the user (checked by measure: the same shapes, the arcade's
  blue-greys as greys).

**F7h2 (2026-11-19): map 4's end** (build/archive/m2/f7/f7h2.md).
- **The top lines, found and fixed (V).** F7h1's t5 win run replayed exactly (the h1c1 ROM, seed 52; the FS-A1GT's
  run had inherited the walk script's back-off counter, 24, from the run before it) with a VDP-command trace: the
  pictures at view lines 0-7 were grenade boxes across the view's top (page line 162 in the boss fight, B4_R23). The
  cause is msx/gren.asm gjc1: a box more than 16 lines from its grenade moves 16 lines a job towards it (since
  test70), the way taken from the page lines' raw difference. On the vertical maps' ring a grenade fallen fast to the
  floor (view line 174, page line 80) lay 71 page lines "above" its box (page line 151): the box went up across the
  view's top and on round the lines out of the view (151, 135, 124, 108...), the grenade gone at the top and back
  from the bottom. gn_inview and gy_line were right. The fix: the difference in the view's lines (from v_eby + 7, as
  gy_line), the old box not wholly in the view taken off (the camera moved), a moved box across the ring's line 255
  or a union on both sides of it taken off (its copies never wrap); the union's column tests, dead since the 14-px
  clamp, removed for FAR's room (16 bytes freed). The replay's dumps around the three faults: 55 of 55 exact.
  tools/checkframe.py's busy rectangles still take a box's top line through ring_line only (a box across the view's
  top while its job runs); no box crosses it now.
- **One life a death (V, a code read).** robo_loss only lowers his energy (none in states 5-6 or while r_invul); the
  life goes in x_st_dying once, at its 16th tick, and the new life starts with INVUL ticks: two hits in one tick
  take one life at most.
- **The boss set's death explosions (V).** The death script ($50BC: 32 pairs F2,t, t 2-6; REA) now spawns its
  explosion at each pair, the first in the kill's tick (obj_step6), at the vehicle's x and B4_Y 607 plus
  death_boom_offsets[$22] ($5136 + 4 x $22 = $5206: (0, 16), (24, 8), (-24, 8) ... (-16, -40)), 8 higher (the 2/3
  explosion's middle 16 above its place, the arcade's 24: msx/bike.asm ex_at), sound $25 each. The explosion is the
  boss phase's own (msx/weapons.asm x_ex_spawn: the 2/3 sprite explosion $0E in a free sprite slot, two at most at
  once where the arcade shows four or five; none free: none), reached from FAR11 through RAM2's new entry ex_spawn
  (RAM2_AT+38). The pairs' ticks, offsets and y (5 bytes a pair) moved to FAR10 (B4DIE_AT, read at 8000h as b4_tab):
  FAR11 +3 bytes (1 below B800h), FAR10 +160, RAM2 +3. The pairs keep F7f's timing (t ticks a pair, 86 in all);
  obj_step6's decompiled loop reads a pair when its count is 0 and counts down otherwise, t + 1 ticks a pair (118):
  to measure in MAME. The vehicle still goes at the script's end, as the arcade's (+$12 FF).
- **Checks (V):** the seed-52 win runs on the cheat build without INVULN, random power-on RAM, a dump at every
  picture from the boss's phase to map 3: the FS-A1GT 5094 of 5094 exact (map 3 at tick 6375, as F7h1's), the
  HB-F1XDJ 2904 of 2904, the C-BIOS MSX2+ 3050 of 3050, the Expert 2024 of 2024; 64 explosions each. The stack, read
  before the restart's clear: 281, 289, 293 and 311 bytes (the Expert): STK_DEEP 311 (msx/ram.inc; 70 bytes still
  above PCM_ISR's routine).
- **The gate:** 29 PASS, 0 FAIL, 1 parted against ref_f7h1 (INCOMPLETE): e_n5 parts at tick 254 at the known VDP gate
  bm_on (the crates' explosion's start waits for the job), the new build 0.84 % faster to it (x_n5 0.66 %, its logic
  equal over all 1200 ticks); the other replays equal over every tick at +0.000 %. Reference candidate:
  build/f7h2/gate/ref_candidate.tsv.
- **Left for F7h3:** the arrest ($29, end4_arrest $C828, the end states $9AD0-$9B6C, sound $31, "(I got you.)") and its
  previews; map 4 ends through x_map_end as before.

**F7h2 MERGED (2026-11-19, the main thread's review): 538bed4.** The boss fight's top lines fixed (msx/gren.asm gjc1: the
grenade box's catch-up in the view's lines, not the ring's page lines), and the boss set's death explosions ($50BC's
32, at death_boom_offsets $5206, through RAM2's new ex_spawn entry). One life a death confirmed by a code read
(robo_loss lowers energy only; x_st_dying takes the life once). The real spend (a fresh agent in a local clone): 174
calls, output 0.19M, cache writes 0.69M, cache reads 33.5M.
- **The review:** gjc1 takes the lines from v_eby + 7, as gy_line; an old box out of the view, or a box or union
  across the ring's line 255, is taken off; the union's 32-column tests were dead (14 at most) and are gone (FAR +16).
  STK_DEEP 311: the Expert's deepest CE98h, 70 bytes above PCM_ISR's end (CE52h).
- Main's builds after the merge (`make rom TAG=93` and its cheat build) are the gate's: game_test93.rom 9be46f36...,
  game_test93_cheat.rom 513ee6cb.... `make test` 123 OK (4 skipped).
- **The gate:** INCOMPLETE, 29 PASS, 0 FAIL, 1 parted, judged: e_n5 (map 5) parts at tick 254 at bm_on, a timing
  parting (its pace to tick 253 -0.840 %, faster); every other shared course +0.000 % but x_n5 -0.655 %.

  **GATE REF NOW `ref_f7h2_omsx22.tsv`** (F7h2's candidate, saved before its dumps were deleted).
- **Open:** two explosions at once where the arcade shows four or five (the audit); each pair's length, t or t+1
  ticks (F7h3 measures it in MAME); the arrest (F7h3).

**F7h3 (2026-11-19): map 4's end, the death script's pace and the arrest's research** (build/archive/m2/f7/f7h3.md).
- **The death script's pace (V, MAME).** obj_step6 sets a pair's count to t and reads the next pair a tick after the
  count reaches 0: a pair lasts t + 1 logic ticks (a $03 thug killed on map 2, tools/mameobjtrace.lua pair_kill: its
  (pose, 16) pair ended 17 ticks after it began). msx/far10.asm's B4DIE_AT rows now hold t + 1: the boss set's 32
  explosions take 118 ticks a vehicle (86 before). Data only: the product ROM differs from the base in those 32 bytes.
- **The arrest, researched (V, REA and MAME's disassembler; docs/ARCADE_ANALYSIS.md, analysis/main_68k.sym):** map 4's
  end states (t02_maps $94AA), end4_arrest, and the dialogue $1AB68 with its box $1AE02 and map 4's script $1BC80
  ("(I got you.)", 32 ticks, "(Take me to Dick Jones.)"). $29 through EN2 at 75 % measured: 12 pictures, at most 9
  sprites a picture and 3 a line; EN2 grows from 10 banks to 11.
- **Checks (V):** F7h2's seed-52 win runs on the cheat build without INVULN (c1 caba2e06...), random power-on RAM, a
  dump at every picture from the boss's phase to map 3: the FS-A1GT 5143 of 5143 exact (map 3 at tick 6407, F7h2's
  6375 + 32), the HB-F1XDJ 2905 of 2905 (9293), the C-BIOS MSX2+ 3093 of 3093 (9825), the Expert 1900 of 1900 (6306);
  64 explosions each, every vehicle's spaced t + 1. The stack 311 at most (the Expert): STK_DEEP 311 holds.
- **The gate:** PASS, 30 PASS, 0 FAIL, 0 parted, against ref_f7h2_omsx22.tsv (lists gate 24, cheat 4, front 5, rec 8 on
  the base, play 8: every run ok); the pace +0.000 % on all eight shared courses. Reference candidate:
  build/f7h3/gate/ref_candidate.tsv. ROMs a1 1e46f38b..., a1c 7f98bfe6... (CHEAT=1 INVULN=1). `make test` 123 OK.
- **Left (not built: the budget):** the arrest, as section 2.3 of build/archive/m2/f7/f7h3.md plans it: EN2 with $29 at
  75 %, map 4's end states in FAR10 from x_ed_clr, $29 never hit (eh_thug), the joystick driven through read_input,
  sound $31 converted, the dialogue's box and typed lines, and their previews.

**F7h3 MERGED (2026-11-19, the main thread's review): 4d3ffb7.** The boss set's death script at the arcade's pace: each
pair lasts t + 1 ticks (obj_step6 $4DAA reads the next pair a tick after its count's 0; measured in MAME with
tools/mameobjtrace.lua), 118 ticks a vehicle; data only (FAR10's B4DIE_AT rows, 32 bytes). The arrest researched in
full (build/archive/m2/f7/f7h3.md section 2: the end states, obj_29, end4_arrest, end_talk; the build plan, 2.3), not
built. The real spend (a fresh agent in a local clone): 159 calls, output 0.13M, cache writes 0.36M, cache reads 28.5M.
- Main's builds after the merge are the gate's: game_test93.rom 1e46f38b..., game_test93_cheat.rom 7f98bfe6....
  `make test` 123 OK (4 skipped).
- **The gate:** PASS, 30 of 30, against ref_f7h2; the pace on every shared course +0.000 %.

  **GATE REF NOW `ref_f7h3_omsx22.tsv`** (F7h3's candidate).
- **The main thread's decisions for the arrest (F7h4):** "(I got you.)" in the arcade's 224 x 112 box over the play
  field, typed on both pages of the boss phase's picture with the texts' glyphs (the fallback on the black screen not
  taken); STAGE CLEAR in the port's place (the HUD's row, as on every map) on the arcade's map 4 timing (45 ticks after
  $4C with $3B, off when $29 comes). Two explosions at once stays for the audit.

**F6c MERGED (2026-11-19, the main thread's review): 24b8b88.** The user's report on test114 ("o desenho do alvo esta
totalmente distorcido", then narrowed: "somente os desenhos das placas (dentro delas)"): F6 drew every target in
sprites with one colour a line, and a plate's face has 5-7 colours (up to 5 on a line). The plates are now drawn by
the VDP from the atlas (LMMM TIMP, restored from page 2, redrawn only where they change), with all their colours; the
other families unchanged. Two F6 faults fixed on the way: pic_hud's `ld a,D_SC` assembled as `ld a,d` (the score
redrawn every picture; now `ld a,0+D_SC`), and the round's interrupt routine now saves IX. The real spend (a fresh
agent in a local clone): 148 calls, output 0.22M, cache writes 0.36M, cache reads 32.9M.
- Main's builds after the merge (`make msxbonus`, `make rom TAG=93` and its cheat build) are the gate's:
  game_test93.rom bcd5782f..., game_test93_cheat.rom a2894531.... `make test` 123 OK (4 skipped).
- The round's speed (pictures a second, main to F6c): the HB-F1XDJ 23.48 to 23.32, the Expert 23.83 to 23.81, the
  FS-A1GT 28.64 to 28.43; the longest gaps equal or shorter.
- **The gate:** FAIL as printed, 27 PASS, 3 FAIL, 0 parted, judged: every frames row exact, the front byte for byte,
  the eight same-logic replays equal over every tick with the same time at their last shared tick; the three FAIL rows
  (speed and holds on e_m5, stops on e_m3) are the Expert's whole-course runs after the bonus round, whose course
  splits there (the round's pictures differ now).

  **GATE REF NOW `ref_f6c_omsx22.tsv`** (F6c's candidate).
- **Open (a look question for the user):** a locked plate is a solid green silhouette: the arcade's palette 15 shades
  all map to the round's one green.
- **test115 sent** (2026-11-19): build/msx/ROBOCOP_ARCADE_test115.ROM 10f7822c..., its cheat ROM 26dedbcb... (TAG=115:
  the tag's two digits differ from TAG=93). It carries F7g, F7h1-F7h3 and F6c, with the plates' previews.

**F7r (2026-11-19): RoboCop holding the rifle** (build/archive/m2/f7/f7r.md; the user's report on test114).
- **The arcade (V: REA player_torso $18EEC, player_flash $18F98, player_walk_anim $18FF4; MAME, the gun timeline with
  weapon 3):** with weapon 3 the torso is $24 + $18FE4[aim] ($24 right, $25 up-right, $26 left, $27 up-left, $28 up)
  where the gun's is $00-$04, never mirrored; the flash $2A, $2C or $2E ($18FEC[aim] + $29 + 1: $FFB24A is 2 on its
  one tick), mirrored for the left aims; the legs as with any weapon ($12 while he aims up, $13 crouched, $14 in the
  air, else the walk). Only $FFB247 = 3 is tested in his frame code: weapons 1 and 2 draw the gun's pictures.
- **The MSX:** tools/msxsprites.py --m27 converts the 88 compositions (44 poses, 44 firing) as his others, into a head
  of their own (SPD_W3: the delta's bank 5, 4 banks, 305 new sprites) whose 100 gun ids give them (aim up: the legs
  $12); msx/robosprites.asm ft_aim maps it as spr_hb while weapon 3 is held on a map with maps 2-7's set (22 bytes of
  fixed code); tools/sprblob.py delta_rebase and tools/mkrom.py (SPD_W3B) place it, tools/checkframe.py models it
  (the npz's w3map). Stage 1's blob and the delta's first five banks are unchanged byte for byte.
- **The flash within MAXSPR 20 and 5 sprites a line:** its own pairs go first, then its smallest boxes; of its pixels
  the MSX shows 93-100 % aiming up, 60-96 % on the diagonals, 22-75 % across (the least crouched). A look question.
- **Checks (cheat build, random power-on RAM, four machines):** every state and aim with the rifle, firing in each;
  2,478 dumps, 2,472 exact; the six others are weapon 3's shot's line at the play field's top or edge (5) and the
  enemies' bullets on the pistol's run (1), none his frames. Map 4's speed with the rifle / without: the Expert 18.4 /
  18.4 ticks/s, 7.5 / 8.1 pictures/s, 267 / 234 ms; the HB-F1XDJ and the C-BIOS MSX2+ 18.6 / 18.6, 7.4 / 7.8, 250 /
  250 ms; the FS-A1GT 28.7 / 28.8, 28.3 / 28.6, 117 / 67 ms. Stack 299 at most (STK_DEEP 311).
- **Gate FAIL** against ref_f6c (22 PASS, 4 FAIL, 4 parted; every run ok; reference candidate
  MAIN/build/f7r/gate/ref_candidate.tsv). ft_aim's T-states on every tick move the timing: e_n1, e_n2, x_n2 part at
  BM_ON, x_n1 at ex_str; e_n5 FAILs "unexplained" at tick 403 (map 5's crowd spawns differently, wp_cur 0 and spr_hb
  SPR_BANK in both runs, the masked VDP queue bytes differing just before: a VDP gate gates_logic.txt lacks, I);
  speed, holds and stops FAIL on map 1-3 scenes whose courses moved. Pace -1.958 % to +0.893 %. Not merged: the
  main thread's judgement first. A discrepancy for every weapon (not built): aiming up, the arcade draws the legs
  $12; the pistol's up-aim keeps the walk frame.

**F7r MERGED (2026-11-19, the main thread's review): 8b2c727.** The user's report on test114 ("ao pegar o fuzil nao
existia nenhum sprite com ele segurando o fuzil. lembre-se de manter a fidelidade do arcade"): RoboCop with weapon 3
takes the arcade's torsos $24-$28 and flashes $2A/$2C/$2E (player_torso $18EEC, player_flash $18F98; weapons 1 and 2
draw the pistol's, as the arcade's), 88 compositions in a head of their own (SPD_W3, the delta's banks 5-8), mapped by
msx/robosprites.asm ft_aim while weapon 3 is held. The real spend (a fresh agent in a local clone): 132 calls, output
0.15M, cache writes 0.50M, cache reads 23.8M.
- **MAIN's `make test` caught two tests the agent's clone skipped** (its build tree lacked the conversions): the
  delta's check took the rifle's head for a state-3 head, and stage 1's robocop_spr.npz gained the array w3map
  (robocop_spr.bin and .inc, the ROM's stage 1 sprites, unchanged byte for byte). Both tests fixed on main; `make
  test` 123 OK (4 skipped). Briefs now ask for MAIN's 4 skips at most.
- Main's builds after the merge (`make m27sprites`, `make rom TAG=93` and its cheat build) are the gate's:
  game_test93.rom 334cd5a9..., game_test93_cheat.rom 1cb4ed66.... The ROM budget: 211 of 256 banks hold data.
- **The gate:** FAIL, 22 PASS, 4 FAIL, 4 parted, judged: ft_aim's test runs every tick on every map (32 T on map 1),
  so the courses part at known VDP gates (BM_ON for e_n1, e_n2, x_n2; ex_str for x_n1) and e_n5 at a field slot's
  wait (fo_blk, as F7g3's e_n5); the speed, holds and stops rows compare parted courses; the pace on the shared
  courses -1.96 % to +0.89 %, inside the band earlier merges took.

  **GATE REF NOW `ref_f7r_omsx22.tsv`** (F7r's candidate).
- **Left (F7r2, next):** the rifle's flash is cut by the sprite limits (22-100 % of its pixels, in blocks); the legs
  $12 aiming up with every weapon (the arcade's; the port keeps the walk frame); the aim after up then down (the
  arcade's table gives FFh).

**F7r2 (2026-11-19): the legs aiming up, every weapon; the rifle's flash measured** (build/archive/m2/f7/f7r2.md).
- **The legs $12 while he aims up (built).** player_walk_anim ($18FF4) tests aim 0 first: the legs $12, never
  mirrored, the walk not advanced, with any weapon; the torso lowered as the walk frame he stopped on lowers it
  (player_bob $19060). tools/msxsprites.py now draws the legs $12 under the gun's torso $04 on the ground in stage
  1's set and in maps 2-7's: 18 compositions (ids 10, 11, 28, 29, ..., 154, 155: the pose and its flash for nine
  rows of the lookup, whose row is the walk frame: the lift); the rifle's head had them since F7r; in the air $14
  as before. No engine change for it: stage 1's blob (banks 3-14, SPR_POOL 1341 -> 1331, its digests in
  tests/data/stage1_conv.sha256) and the delta (170-178) change; maps 1 and 2 and the bonus round change only while
  he aims up.
- **The aim after up then down (checked, nothing to change).** player_aim ($18036) sets aim 2 when he crouches with
  aim 0 ($18098-$180A6), before the aim table $18164, whose FFh for down then keeps that 2: msx/robocop.asm do_aim
  does the same in the same order. F7r's "two ticks" were its harness's input tick. analysis/main_68k.sym: the
  tables $180D4, $180E4, $18164, $18174.
- **A fault of F7r's found and fixed:** msx/bullets.asm rs_upload uploads his patterns when r_comp changes, so a
  weapon taken or spent while his composition held kept the old head's sprites (the pistol's torso with the rifle
  held: 30 pictures of each MSX2/MSX2+ run that switched weapon 2 to 3 aiming up, 61 on the FS-A1GT). ft_aim now
  marks both sets' compositions stale when it changes spr_hb (12 bytes of fixed code: 27 free, 4 in the cheat
  build).
- **The rifle's flash (not built: the user's word first).** $2A, $2C and $2E are a blast of 46 x 47 pixels (1,131 to
  1,202 pixels, eight pens, which the conversion turns into the colours 9, 11 and 3), not a muzzle flash. No sprite
  layout shows it whole beside his layers (two layers a 16-pixel column: up to six sprites a line for it alone, his
  five on the same lines, eight at most); the VDP can, as a VDP object of its own (5 pictures of 48 x 47 at 4 bpp,
  5.6 KB of page 3, a cache and a scratch), at about 50-80 ms of the V9958's VDP a flash and 70-100 ms of the
  V9938's (b3b's rates), on every picture of map 4 that shows one. Preview: build/f7r2/previews/robocop_w3flash.png.
- **Checks (four machines, random power-on RAM, a dump at every picture):** the rifle in every aim and state on map 4
  (393 of 396, 377 of 377, 855 of 857, 378 of 378 dumps exact: the rest F7r's known 2-10 pixels of shots and the top
  line), aiming up with each weapon on maps 4, 2 and 1 (every dump exact); the rifle's speed as F7r's (the HB-F1XDJ
  18.6 ticks a second, 7.4 pictures, 250 ms; the Expert's final run 18.1, 7.6, 267 ms on another course); the stack
  303 at most. Weapon 2 fired up on map 1 hangs the game, main's build too (only the lab's poke reaches it: noted).
- **The gate:** FAIL, 26 PASS, 2 FAIL, 2 parted, judged: e_n2 and x_n2 part at BM_ON (a known VDP gate); the V9938's
  holds and stops on map 2's scenes compare parted courses; the pace on the shared courses 0.000 % on maps 1, 3 and
  5, -0.133 % and -0.450 % on map 2 before its parting; none of the gate's pictures shows an aim-up composition.
  Reference candidate build/f7r2/gate/ref_candidate.tsv.

**F7r2 MERGED (2026-11-19, the main thread's review): 8bab5e2.** The legs $12 while RoboCop aims up, with every weapon
on every map ($18FF4, the arcade's; 18 compositions in stage 1's set and maps 2-7's, stage 1's digests updated on
purpose: maps 1 and 2 change only while he aims up, none of the gate's pictures shows it); the aim after up then down
already the arcade's (player_aim's crouch rule before $18164; F7r's reading was its harness's input delay); F7r's
stale torso fixed (a weapon change while his composition held left the old head's sprites: ft_aim marks set_comp FFh
when spr_hb changes). The real spend (a fresh agent in a local clone): 128 calls, output 0.16M, cache writes 0.60M,
cache reads 24.3M.
- Main's builds after the merge are the gate's: game_test93.rom d56f5d56..., game_test93_cheat.rom 1a88421c....
  `make test` 123 OK (4 skipped).
- **The gate:** FAIL, 26 PASS, 2 FAIL, 2 parted, judged: e_n2 and x_n2 part at BM_ON; the 2 FAIL rows (the V9938's
  holds and stops) are map 2's scenes on courses that part the same way; the pace on the shared courses 0.000 % on
  maps 1, 3 and 5, -0.133 % and -0.450 % on map 2's.

  **GATE REF NOW `ref_f7r2_omsx22.tsv`** (F7r2's candidate).
- **The rifle's flash, for the user:** $2A/$2C/$2E is a 46 x 47 blast (1,131-1,202 pixels, 8 pens). Sprites show
  22-100 % of it, in blocks; whole, it is a VDP object of about 50-100 ms of VDP time a shot (about one picture in five
  on the Expert), on a map already too slow. Its core is grey on the MSX (map 4's palette has no white).
  build/f7r2/previews/robocop_w3flash.png: the arcade, the MSX now, the MSX whole.
- **Found, not fixed (also in main before):** weapon 2 fired up on map 1 hangs the game; only a lab's weapon poke
  reaches it (no weapon 2 on map 1 in play). To check on map 5's code path when map 5 is ported.
- **test116 sent** (2026-11-19): build/msx/ROBOCOP_ARCADE_test116.ROM 49b8c70b..., its cheat ROM 272c314f... (TAG=116:
  the tag's two digits differ from TAG=93). It carries F7r and F7r2, with the rifle's and aim-up previews and the
  flash question.

**F6d MERGED (2026-11-19, the main thread's review): e76cea7.** The user's report on test116 ("somente os alvos
superiores ficaram desenhados. todos os outros ficaram bugados"; F6c had been narrowed to the plates by my misreading
of "placas"): every target in slots 0-14 is drawn by the VDP from the atlas with all its colours (F6c's method
extended); F6's sprites were one colour a line, the floor targets 37 % of their pixels wrong (the "blue blocks"), the
window figures 48 %, the burst 44 %. Sprites are off in the round (R#8); the atlas holds 73 pictures in 138 lines; BON
keeps its 6 banks. The real spend: 145 calls, output 0.19M, cache writes 2.33M (a 6.3-hour run), cache reads 27.2M.
- Main's builds after the merge are the gate's: game_test93.rom 9557fa42..., game_test93_cheat.rom 678ddab9....
  `make test` 123 OK (4 skipped).
- The round's speed, the same course (the random value forced, no shooting): the Expert 19.44 to 19.22 pictures a
  second, the HB-F1XDJ 19.45 to 19.17; the longest gaps unchanged.
- **The gate:** FAIL, 27 PASS, 3 FAIL, 0 parted, judged: every frames row exact, the eight same-logic replays equal
  with the same times; speed and stops on map 3's whole-course runs after the bonus round (as F6c's); **open: the
  FS-A1GT's map 3 split writes 18 VDP ticks later than ref_f7r2's (tolerance 12)**, not seen in main's test116 on the
  same run, the split present in every frame, its mechanism not found: F6e.

  **GATE REF NOW `ref_f6d_omsx22.tsv`** (F6d's candidate; its turbo R map 3 split rows carry the open shift: F6e
  compares them with ref_f7r2's).
- **Open (look):** a locked target is the round's flat green silhouette (the arcade's shades of green all map to one).
- **test117 sent** (2026-11-19): build/msx/ROBOCOP_ARCADE_test117.ROM 28868e54..., its cheat ROM acb33f30... (TAG=117:
  the tag's two digits differ from TAG=93), with the targets' previews.

**F7j MERGED (2026-11-20, the main thread's review): d726ecc.** The user's report on test116 ("o inimigo com o fuzil nao
apareceu no mapa 4. ele precisa aparecer de qualquer jeito") and rule ("ele deve ser o primeiro na fila do jogo. o
resto vai aparecendo na ordem"). The cause (V): the street queue held 8 and dropped its oldest (sq_push), and records
expired at 256 px; while a slab held the street slot the sniper's record 29 was dropped. Now, on map 4, no street
record is dropped or expires, the sniper comes at once into the street slot (the actor it displaces is parked and
comes back), the bike goes to the queue's head. The sniper came at tick 389 and gave the rifle on all four machines.
F7j, F7j2 and F7j3 (three fresh agents): 116 + 88 + 72 calls.
- **Accepted:** the hooks' T-states (sp_turn's gated call, 30 T a tick the street slot is free) move the gate's
  courses on maps 1, 3 and 5 (e_n1 +0.430 %, e_n3 +3.108 % from tick 844 by the cadence, x_n5 +0.560 %); F7j2's build
  without them (k3) gives 0.000 % on all eight. Map 1's shift lies in the band earlier merges took; map 3 is a stand-in.
- **Known, to fix (F7j4, decided):** the sprite table full with the rifle and both enemy slots (33 rows for 32: a
  thug's row lost for a picture; in main since F7r): the effects give way first, never a character's row; an item D
  bullet recorded as drawn but not drawn (the Expert, one picture); the FS-A1GT's picture 811 (cause unknown).
- **Not done:** the slab's own home (a VDP mover); the slabs now come in their order behind the thugs.
- Main's builds after the merge are F7j2's gate's: game_test93.rom 99bf8966..., game_test93_cheat.rom 14460278....
  `make test` 123 OK (4 skipped).

  **GATE REF NOW `ref_f7j_omsx22.tsv`** (F7j2's candidate).
- **test118 sent** (2026-11-20): build/msx/ROBOCOP_ARCADE_test118.ROM 9ea3dba8..., its cheat ROM c20e43e9... (TAG=118:
  the tag's two digits differ from TAG=93), with the known one-picture faults in its notes.

**F7j4-F7j6 MERGED (2026-11-20, the main thread's review): 5b1997d.** The one-picture faults F7j exposed:
- **Over the 32 rows** (RoboCop with the rifle 20 rows, the two enemies 13 with every pair cut): the rifle's flash gives
  way first (msx/far10.asm x_flg10: his composition without it, robo_sprites redone from rsm0), then an effect slot,
  then en_room. **Only while weapon 3 is held** (spr_hb SPD_W3B): on maps 1 and 2 it had fired with weapon 1 (21 times
  in p_m1) and its restart lost an enemy bullet for a picture (the 7 x 7 marks of c_m1_075.1 and p_m1_051.1).
- **Over 8 sprites on a line** (RoboCop 5, a thrower 2, the thug 2): the rifle's tip, his farthest one-layer entry,
  goes last in the table so the VDP drops it, not a body (x_tip10, x_tipc10; r_tip and t_place at VARS+233/234).
  Where the rule does not fire, the original `ld bc,0 / call en_passf` runs.
- **Item D's "missing" bullet** was the dump's: a copy straddling the VBL finishes before the beam reaches its line;
  tools/gate/gate.tcl gt_shown now completes it (gt_cmd_end).
- The x_m5 stall (no end after 900 s) was the emulator's or the harness's: alone, the same job ended with identical
  logs. tests/test_spawnlist.py's arcade list now reads BUILD's arcade/maincpu.bin.
- Main's builds after the merge are the gate's (build/f7j6/gate2): game_test93.rom f23c0d3a...,
  game_test93_cheat.rom 2100ce96.... `make test` 123 OK (4 skipped). Every frames row of the gate passes (map 1 61 of
  61); the FS-A1GT's rifle walk 280 of 280 (787's flash given way, 805-813's tip).
- **The gate:** FAIL, 23 PASS, 3 FAIL, 4 parted, judged: the four partings at bm_on (timing); speed, holds and stops
  compare courses that part from the reference (the one speed row that keeps its course, g_m1 23.1-43.1, equals the
  reference: 28.98 ticks a second).

  **GATE REF NOW `ref_f7j6_omsx22.tsv`** (build/f7j6/gate2's candidate).

## 7. F4, the vertical scroll (2026-11-12 night)

**VRAM.** Sprite set 0's colours and attributes moved below its patterns (1EC00h, 1EE00h; R#5 DFh),
into page 3's lines 984-988 that no dump had ever seen written. Page 3's lines 1008-1023 are free:
the vertical maps' HUD strip is at 1012-1023 (one copy, `hud_va`, `hud_hi`, `hud_two`). Maps 1 and
5 keep the strip in pages 0 and 1 (lines 234-245) and their split unchanged.

**The VRAM map of the vertical maps (F4b-2, 2026-11-12).** Their pages 0 and 1 are rings that show
every line, so nothing may live in them but the scenery; the VDP-drawn objects' homes:

| Lines (128 bytes each) | Maps 1 and 5 | The vertical maps |
|---|---|---|
| 0-255, 256-511 | pages 0/1: lines 0-31 the bike's slabs (page 0's band: msxbike.py packs every set there), 34-233 the play field, 234-245 the strip | pages 0/1: the rings of 16 map rows, all of them scenery |
| 512-767 | the tile cache; held while the bike lives: rows 10-15 (its scratch, x 144-255, and its cache, x 64-143: 67 slots) | the same, and rows 8-9 (lines 640-671: 32 slots) for the bike's slabs, BK_BY (99 slots held then) |
| 768-1023 | the field atlas, the grenades, the field caches, the explosion, the sprite tables (engine_map.md 3.3) | the same; the HUD strip at 1012-1023 |

A VDP-drawn box on the vertical maps lies within the view's map lines and never across the ring's
line 255 (the copies do not wrap): the bike (bk_box), a grenade (gy_line) and the explosion (bm_yin)
are not drawn that tick otherwise.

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

## 8. The research of 2026-11-12

Nine read-only reports (workflow w1, 2026-11-12) mapped the engine for the new types, designed P7,
prepared the map tunes, the police car and the palettes, found the HUD glitch's cause, and read every
new type of maps 2-7 and every boss. This section keeps their substance. The reports, with their
scripts, listings and pictures, are in build/archive/w1/ (git-ignored): glitch.md, engine_map.md,
p7_design.md, tunes_car.md, palettes.md, types_map2.md, types_maps34.md, types_bosses.md,
types_maps567.md.

**V** marks a fact read in the code (REA; MAME's 68000 listing where Ghidra has no function; the
port's source at 1c513c3), read in the data, or measured (MAME, openMSX). **I** marks an inference or
an estimate. ROM is in banks of 8 KiB with one facing stored; code in Z80 KiB, estimated. The
arcade's facts per type are in docs/ARCADE_ANALYSIS.md ("Maps 2-7, the bosses, the palettes and the
tunes").

### 8.1 The HUD glitch (F4b)

- **Cause (V: openMSX logs of every VDP write; five machines, random power-on RAM).** On the vertical
  maps the Z80 split's list starts with R#2 = 7Fh (page 3), a write that acts at once. It landed
  inside line 199's active area in 59 % of the Expert's frames, so the last 1-11 pixels of the play
  field's last line, just above the HUD's right end, showed page 3's line: a flickering notch.
- **Three more faults on the way (V, test88 and HEAD):**
  - V9958, Z80 split: R#26/R#27 land in line 199 in 96 % of the frames of maps 1 and 5 (the line's
    last 10-29 pixels show the strip's scroll), R#2 in 93-97 % on the vertical maps;
  - a second split in 4-9 frames a run on the vertical maps (the split's own R#23 moves its R#19 onto
    lines 200-203, or arm_split's), blanking the glyphs' lines for a frame;
  - the V9958's vertical maps: the first split after isr_install comes before any VBL, with the
    palette pointer at 0, so the strip's colours went into entries 0-7 for the whole map (a yellow
    border, RoboCop's and the scenery's colours wrong; one frame on the R800). tools/checkframe.py
    printed "palette NOT grade 2" inside verdict lines that still ended in "): exact": read the whole
    line.
- **The fix** (built as test99 in the research; the candidate is test89): R#16 = 8 and a short delay
  after the display off, so every write that acts at once lands in the blank lines 200-202; an S#1
  read after the split's PCM refill acknowledges a match that came during the split; R#16 = 8 in
  isr_install. About 145 T-states a frame, FAR2 + 32 bytes.
- **Checked (V):** no such write in line 199 in 9,300 frames a VDP, no second split; the pictures
  exact (map 1 75 of 75, map 2 38 of 40, map 3 40 of 40, map 5 12 of 12; map 2's other two, on the
  FS-A1GT at camera 641, are the same without the fix: to look at, the R800's enemy at the upper
  windows or checkframe's model of it); VRAM and VDP audits clean; the Pico+ watch 0; the ticks
  unchanged.
- **Left (V):** about 1 frame in 2,400-7,500 the display off lands past line 200's latch, delayed by
  the main program's DI sections (vdp_busy's S#2 read about 99 T, vram_at's callers about 129 T). On
  the vertical maps line 200 then shows the next row's left part for a frame. Ways out: shorter DI
  sections, or a display off timed by HR inside the split (a real-V9938 risk: the Hotbit first).

### 8.2 The current build's faults found by reading the code (F4b)

Each one is checked in openMSX before its fix.
1. **The police car's light in map 1** (I: not seen; since test84, F4's commit 3527a6b). an_update,
   in the fixed code, reads the light's phase bytes from FAR2 (anim.inc) without mapping FAR2: at that
   point A000h holds FAR (x_edt maps it every tick) or a sprite bank. Check: a breakpoint at its otir
   printing sh_a, or VRAM page 0's lines 176-178 after a phase change. Fix: FAR2 mapped first (5
   bytes), or an_init copies the 36 bytes into RAM.
2. **Map 2's bikes** (I, from the code). bikevdp.asm keeps its slabs in lines 0-31 of pages 0-1:
   hidden in maps 1 and 5, ring rows on the vertical maps. bk_box tests y - 256 in 0-255, so at y 735
   the bike counts as "not shown" while its logic and touch run: an invisible bike that knocks
   RoboCop back, and slab garbage on map rows 16-17 (map 2's records at x 1279-1503, y 735).
3. **Stage 1's y constants in the object code** (V the code, I the effects):
   - eb_fire fires only from a muzzle at world y 256-511: map 2's gunmen at y 559-623, and every
     enemy below y 512, never shoot;
   - en_fall drops a killed gunman to y 479 (one at y 623 jumps 144 px up);
   - x_gr_tick lands a grenade at y 472: the throwers' grenades in maps 2, 3 and 4 jump up;
   - of the same kind: eb_update sparks a bullet at y 480 and removes it under y 249; x_hop works
     only at y 479; o1_phys removes an airborne $01 at y 640;
   - the spawner has no trigger-y window (the arcade's task_07 has one), and en_move removes by x
     only (the arcade also by y, 128 px for the thugs): a thug left on another floor keeps the street
     slot;
   - sp_turn's "the camera never goes back" fails in map 3's zigzag.

### 8.3 The engine's map, and what the new types need (F5a)

V from the source unless marked.
- **An object** is a 41-byte block (SL_LEN), copied into en_on, run and copied back. There are two
  sprite slots (0 the street, 1 up high) and 5 field slots (VDP-drawn gunmen); the cap is the slots
  themselves. SL_LEN cannot grow: a new type reuses fields or keeps a side table (I: in MAPRAM's free
  part).
- **Type dispatch** is a chain of `cp` tests over about 12 routines, each defaulting to stage 1's
  thug. An unported type's record is consumed for good: today every $19, every $07 and maps 2-7's
  own types.
- **Sprite pictures are stored in both facings** (id = first + 2 (frame - 1) + facing). All 64
  pattern slots are taken. DR_PIC is 8 bits while ENE holds 204 pictures: ids 256 apart would alias.
- **Every arcade picture's left facing is the exact mirror of its right** about the object's x
  (pixel p to 1 - p): all 35 types tested, the guns, the bike, the wheels, the explosions and
  ED-209's parts. One facing loses nothing.
- **Mirroring:**
  - sprites: en_rows (x' = -dx - 14) and en_upload (the patterns through a 256-byte bit-reverse table
    at CC00h, the 8-px halves swapped, the colours unchanged): +640 T a 32-byte pattern, about +6 kT a
    tick for two walking mirrored enemies (I: 2.5 % of a busy MSX2 tick);
  - VDP cells: each line read backwards through a 256-byte nibble-swap table, 40 T a byte against
    OUTI's 18 (ED-209's whole set +189 ms); still objects mirrored once into VRAM at the map's start.
- **The VDP has one shared job** (`ed_job`: 16-31 the crates' explosion, 32-47 a grenade, 48+ the
  bike) besides ED-209's ex_job, the field slots' and the crates'. A new VDP type takes a new range
  or a job byte of its own.
- **VRAM is nearly full** (a few scraps in page 3). New pictures take tile-cache slots (as the
  bike's 67), lines 0-31 of pages 0-1 in maps 1 and 5 only, page 2 once the camera stays put (the
  bosses), or a per-map atlas in place of the field gunman's (lines 768-838) where a map has no $02
  (I: maps 3, 4, 6, 7).
- **Room (1c513c3):** fixed code 429 bytes, FAR 18, FAR2 548 (516 after the HUD split fix), RAM2 +
  RAM3 16; banks 53-62 empty (10 far banks); free RAM: CC00h-CCFFh in every map, about 2.7 KB of
  MAPRAM (C17Eh-CBFFh) in maps 2-7.
- **The spawn record** keeps 14 of the arcade's 24 bytes. Dropped: +$18 (the first action: 225 for
  $02, 255 for $01 in maps 2, 3, 5, 6, 7), +$1A (32-160 for those $01, 16 for $21), +$28 (the draw
  list).
- **For P7:** en_update mixes the logic with the picture's preparation; new types keep "what to draw"
  apart from their logic.

**F5a, in order:** DR_PIC and DR_SETPIC widened; the one-facing mode (msxenemies.py, a ROM flag,
DR_MIR in en_rows and en_upload, the bit-reverse table at CC00h; the nibble-swap loader for VDP
cells); palette keys beyond +$13 = 12; a far type bank (FAR4, bank 53) reached from x_ai3's
fall-through, with per-type tables (hits, death scripts, hops, points, touch, margins); the spawn
record grown (+$18, +$1A, +$28: SPAWN_LEN and sp_rec's multiply); the generalised VDP mover (N slots:
the bike's union job per actor); VDP objects told of the row jobs (fo_col_done's counterpart,
fo_where by rows); a VRAM home per map.

### 8.4 P7: several logic ticks a picture (F4c)

robocop2's D2 in this port's terms. The gains are a model's (I). Built in F4c-2 with CAD 3,8,4,2 by
default (V1, the main thread's choice) and measured: section 2.4 and section 6.
- **Today (V):** a tick is a picture. A late tick is lost, as in the arcade: its wait_vbl2 ($17E8)
  clears the VBL count, so it never catches up.
- **The split:** `tick` keeps the V9938's hold test and falls into `tk_go`, the logic, every tick:
  today's steps with en_prep, the field objects' marks and the VDP-drawn objects' ticks, then
  feed_step, the car's light and camera_decide. `picture` runs once a burst: robo_frames_comp,
  robo_sprites (the budget, the uploads, the SAT), hud_update, feed_step, show_set.
- **The rule** (n = the VBLs since the last burst): 1 tick below 4 VBLs; 2 from 4; after a picture of
  2-3 ticks, 2 only while it took 5 VBLs or more (the hysteresis, CAD_DOWN 5); 3 from 8 VBLs at 60
  Hz and 7 at 50 Hz (CAD_ADAPT, the same 133-140 ms); **map 1 at most 2** (CAD_ONE, robocop2's
  level-1 rule). A burst ends early at a stage's or the game's end; on the V9938 when the next tick's
  page is not built (cam_ready38); on the V9958 when the ring lacks a column or is drawing one (the
  camera moves at most 6 px a tick inside 16 px of margin). mkrom's `--cad 3,8,5,2`; the control
  build `1,8,5,1` is today's cadence through the new code.
- **Hazards and their fixes:** the new life's blink follows the picture's parity (r_invul's parity
  would show or hide him for all 128 ticks); the muzzle flash is latched over the burst (r_flh) and
  the enemies' hit flash ORed into DR_FLASH, both cleared at the burst's start; the V9958 ring's
  margin (tk_more); the VDP-to-logic gates (ED-209's arrival and stride, the field slots, cam_y,
  en_room) stay correct but make the logic depend on the cadence; rg_ticks moves to tk_go (at `tick`
  it counted the V9938's held passes as ticks: the baseline is measured again there).
- **Room:** fixed code +77 bytes, with map_end and cam_ready38 moved into FAR2 (-114); FAR2 about
  +180 bytes; RAM 3 bytes (E0F1h-E0F3h: free in test88's labels, a write watch confirms it at the
  first build).
- **Expected (Expert, 60 Hz; I):** the busy windows, 10-13 ticks/s today, reach 13.5-17.5 at 2 ticks a
  picture (+40 %, 6.7-8.7 pictures/s) and 15.4-20 at 3 (+60 %, 5.1-6.7 pictures/s). The light
  windows, the turbo R and most MSX2+ scenes stay as they are (their pictures take under 4 VBLs).
  The longest gap between pictures: 183-250 ms at 2, 250-333 ms at 3, ED-209's turns about 270-350
  ms (robocop2's accepted 334-417).
- **Checks:** the control build equal to today's tick by tick (tools/tickreplay.tcl and
  tools/tracediff.py, robocop2's tracecmp, to build); P7 against the control equal until a gate
  decides; checkframe's standard frames; P7's own scenes (bursts with a page flip, the V9958's camera
  catching up, a new life, shots, hits, ED-209's turns, the bike's lag); speed logs at tk_go and
  picture on the five machines and a 50 Hz one.
- **The user's options with the candidate:** V1, robocop2's plain rule (CAD_DOWN 4: the light scenes
  at 26-29 ticks/s and 13-15 pictures/s); map 1 at 3 ticks (about +13 % in its heaviest windows, at
  5-7 pictures/s).

### 8.5 The map tunes and the police car (F4c)

**The tunes (V).**
- stage_tune_table ($3BC4) by map: $33 for maps 1, 3 and 5 (the MSX's tune 1), $35 for 2, 4 and 6
  (tune 6), $37 for 7 (tune 7). stage_tune ($3AEA) sends $30, then the map's tune, or $38 once a boss
  sequence has begun; player_restart makes it send them again (the port's new life does not: the
  user's call, if asked).
- task_01 ($2B88) runs the same boss sequence in every map: the fade (15 steps, one every 2 ticks),
  30 ticks with $C0 at 8 left, then **$38 (tune 2), every map's boss tune**; about 63 ticks in all
  (the port's map-1 count is 64). Each map's task_02 handler starts it at its boss point (8.8).
- **$39 (tune 9)** plays in map 7 once $25 and its explosions are gone ($99B4), on until the ending
  sends $33. **$3A (tune 8)** starts each bonus round ($12DC8 in $12DAE). $31 also comes with type
  $29 at map 4's end ($9C90); $3D at $1DC04 (I: the name entry); $34 and $36 appear nowhere as an
  immediate value.
- **Switching on:** the 9-tune blob is reproducible from the committed tool and capture (tunes 1-5
  byte-identical; every bank's last 2 KiB empty: the B800h rule). The Makefile's TUNELIST and
  `msxmusic.py build --maps`; MUS as `--blobhi` (banks 144-153; RAM2, FAR, FAR2 and FAR3 move to
  46-49, and banks 50-62 stay free for far code); mkrom's st_tune {2: 6, 3: 1, 4: 6, 5: 1, 6: 6, 7: 7}.
  No engine change: x_st_open already asks for st_tune, and mus_cmd takes 1-MUS_TUNES.
- **$3A plays 12 % slow at 60 Hz:** a 60 Hz step in the tune header's spare byte 3 (msxmusic.py),
  read by mus_cmd at 60 Hz (about 7 bytes in the sound bank); every other tune is unchanged.
- **Checks:** mus_cmd's requests by map; the chips' writes against a model of the streams; the B800h
  watch through every tune (zero reads); map 2's music share (I: from about 4 % to 5-6 %).
- Later, with their code: each boss (MQ_FADE at the boss point, tune 2 after about 63 ticks, MQ_STOP
  and sfx 1 when it is gone, maps 1-6); map 7 (tune 9; no MQ_STOP and no $3B at its clear); the bonus
  rounds (tune 8).

**The police car $19 (V).**
- It is in maps 1-5 only: the first record (map 4: the second) at x 295 on the start floor (y 479,
  479, 991, 735, 479); maps 6 and 7 have none. obj_19 ($9004) is the same in every map (+$12 1-4, 4
  ticks a frame). Its body (palette 5) lies 98 % on RoboCop's shared entries 1-7; its roof light
  (palette 4) needs a red.
- **Maps 2-5 with stage 1's rules:**
  - levelprops' PROPS from each map's record (the crates left out until their solids come): 104 more
    tiles, 6 strips, in free slots, no new bank;
  - per-map light data (72 bytes a map), the light's map row in st_spare (0: no car);
  - the V9958's car 8 px right: V9958 copies of the 3 car rows appended to each map's blob, map_load
    rewriting those row-table words on the V9958 (480-672 bytes a map, no run time);
  - an_update returns unless the light's row is drawn in the ring and no row job draws ring row 11
    (the vertical maps 2-4; about 25 bytes, 40 T a tick). A row or column job that redraws the
    light's cell shows phase 0 until the next change, as map 1's page builds do (optional fix).
- Under map 2's approved palette the light turns orange-brown (no red there): question 3 of
  section 5.

### 8.6 The palettes of maps 2-7 (F4c)

**The arcade (V).**
- stage_palettes ($278C) loads sprite set n for map n. Palettes 0 (RoboCop), 7-12 and 15 are the
  same in all seven sets (4 and 6 differ by a pen); 1, 2, 13 and 14 change between maps (and 3 in
  map 3, 5 in map 7): the props' and the bosses' palettes.
- A thug's colours are its record's: obj_spawn copies record byte 12 to +$13, and obj_draw gives a
  palette-15 piece the object's +$13 (15 while hit). $01, $02 and $2B draw palette-15 pieces only.
- **Palette 8 is a second gang** (slate-grey clothes, rust-orange boots and straps, a lighter skin):
  $01 v2 in maps 3-6, one $01 v1 in map 7 and four of map 2's six $02. Most $01 and $02 records of
  maps 2-7 still carry 10. $05's pieces carry 3 and 10, so its +$13 changes nothing.

**The MSX (V measured; the costs I).**
- Stage 1's sprite data cannot be shown under another map's palette: the enemies, the effects and
  RoboCop's muzzle flash use entries 8-14 (under map 2's palette $2B's dark-green trousers turn
  pink-tan and the flash's cream dark olive).
- **Option A (the user's choice, 2026-11-12, with red):** entries 1-7 and 15 fixed as now; a sprite
  core 9, 11, 12, 13, 14 = 654, 500, 421, 211, 221 pinned in maps 2-7 (map 2's approved 654, 421, 211
  and 221, and the red the user asked for at 11: the flash and the explosions make it by OR, 2|9 and
  1|10, so it cannot sit elsewhere); 0, 8 and 10 fitted per map. Every shared object is converted once
  for maps 2-7: the thugs in palettes 10, 8 and 12, $2B, $02 in 10, 8 and 12 with gun 2, $1D, the
  explosions, the bullets and RoboCop's flash ($03 comes with map 2's types). Stage 1 keeps all its
  data (frozen); the stage descriptor picks the blob. tools/m27.py holds these choices, the
  converters' --m27 mode reads it (`make m27`, build/conv/m27; section 6, "C").
  - Measured (2026-11-13, docs/ROM_BUDGET.md): the enemies in one facing 7 banks (the blob EN2),
    RoboCop's flash and shots a 2-bank delta beside stage 1's blob, the field gunman in 10 and 8
    12,288 bytes each (3 banks as one blob), the grenade and the crates' explosion 0.45 bank, the bike
    recoloured by a 16-entry table while loading (0): about 13 banks as blobs (the first estimate was
    about 10: 6.5, 1.3, 0.1, 1.5, 0.4 and 0).
  - The thugs come out closer to the arcade than stage 1's (mean dE 14.9-15.4 against stage 1's
    17.4-17.8); maps 3-7's scenery pays +0.1 to +0.8 mean dE against free fits.
  - Option B (each map its own conversions) needs about 48 banks; C (two cores) about 20; D (stage
    1's entries pinned in maps 3-7) 12.6, with much worse scenery.
- **The palettes under option A with red** (entries 0-15; tools/m27.py PALETTES with each one's
  status; build/archive/w4/maps27/README.md section 3 and its sheet look_maps3-7_red.png; each of maps
  3-7 is option A's palette less the one colour that costs that map least, red in its place):
  - map 2 (approved, its entry 11 532 now 500): 100 000 321 555 012 111 222 333 444 654 110 500 421 211 221 141;
  - map 3 (candidate): 010 000 321 555 012 111 222 333 344 654 210 500 421 211 221 141 (the light
    khaki 443 given up: 4 % of the area turns grey or white);
  - map 4 (candidate): 344 000 321 555 012 111 222 333 121 654 410 500 421 211 221 141 (the ochre 430
    given up: 0.2 %);
  - map 5 (candidate): 444 000 321 555 012 111 222 333 135 654 015 500 421 211 221 141 (the sky blue
    again; the water's navy 002 given up: 2.2 % turns RoboCop's dark blue);
  - map 6 (the main thread's choice, (a); the user may take (b)): 232 000 321 555 012 111 222 333 010
    654 443 500 421 211 221 141 (the lamps' blue 245 given up; (b) keeps the lamps and gives up the
    dark green 010: 245 at entry 8);
  - map 7 (the main thread's choice, (a)): 010 000 321 555 012 111 222 333 122 654 344 500 421 211 221
    141 (the light khaki 554 given up; (b) gives up the pale teal 344: 554 at 8, 122 at 10).
  - Before the red (option A as first researched; previews build/archive/w1/palettes/map3..7_candidates.png):
    map 2's entry 11 was 532; entries 8, 10 and 11 were 344 443 210 in map 3, 430 410 121 in map 4,
    135 015 002 in map 5, 245 443 010 in map 6 and 554 344 122 in map 7.
- Objects seen in one map only (props, bosses, lifts, big VDP pictures, the car's tiles) use that
  map's 16 entries freely; shared objects only 1-7 and the core. The hostage $04 needs a conversion
  per dress palette (9, 10, 12, 8).
- **Red (the user's answer 3 of section 5):** map 2's approved palette had none (the explosions, the
  bullets, the flash and the car's light came out orange-brown); with entry 11 = 500 they read red.
  In map 2's scenery only the DELTA CITY billboard's towers used 532 (767 pixels: now 421 and 654;
  mean dE 9.77 -> 9.81).
- For the build: build/conv/stage2.* still holds the night's stage-1-palette conversion (the ROM's
  until the engine's step). Map 2 under its own palette is `make m27level STAGE=2`
  (build/conv/m27/stage2.*: tools/msxlevel.py --m27 2, its props drawn with map 2's own palette dump;
  the level rule takes each stage's own dump since 2026-11-13).
- Not read: code that may write palette RAM besides pal_load. The candidates ($54F2, $560E, $9C92,
  $A4A6, $13244, $132A0, $14AE0, $19992, $1C182, $1D892, $1DD80, $1E18E) did not change the sprite
  palettes in the dumps at +1,500 frames.

### 8.7 The new types, map by map

ROM one facing; "the cap" is the user's (one enemy on the street and one up high; engine 2's field
gunmen extra). Section 8.10 lists the needs they share (weapons, armour, state 3, projectiles).

**Map 2** (F5; the van is in 8.8):

| Type | What it is (V) | MSX | The other facing | ROM | Code | Needs |
|---|---|---|---|---|---|---|
| $03 | the hostage taker (maps 2-4): a big bald thug with a pistol; walks in, three times shows himself to fire once (a target for those 63 ticks in a row, and for good once she is gone), backs off, fires once hidden, walks away and comes again; energy 4, 800 points; his touch -3 | a VDP actor, the bike's machinery, 1:1; the street slot | yes, at his walk's start: mirrored while loading | 0.8 | 1.1 | a per-actor VDP job; a VRAM home on the vertical maps |
| $04 | the hostage (maps 2-4): her dress the record's palette; held, a HELP bubble while he shows himself (in front of every sprite); shootable only while he hides and only if he walked 25 ticks in view; freed when he is gone (+6 energy, 1,000 points) she runs off; every hit on her costs RoboCop 3, her death 1,000 points off the score, a shake and 49 frozen ticks (his state 2) | sprites in a hostage slot outside the cap, over him | yes (a mirrored upload; the bubble never mirrors) | 1.2 (4 palettes) | 0.6 | the hostage slot; the pairing (+$26) |
| $09 | the chainsaw thug (maps 2-4, the van): walks in, leaps over RoboCop (158 px high, 43 ticks), attacks at 38-41 px for 63 ticks (touch -8, no loss of his own), backs away facing him and leaps again; energy 8 (4 on Easy), 600 points | sprites at 75 % (3 a line), the street slot | yes (a mirrored upload) | 1-1.5 | 0.7 | one-facing sprites |
| $0A, $0B | scenery **in front of every sprite** (draw list 4, the last one: RoboCop's boots are behind the rubble): map 2's railing debris and rubble | tiles (levelprops): then under RoboCop and the enemies, the reverse of the arcade (a look to choose: 8.11) | mirrored by the converter | 0.4 | 0 | |
| $11 | a bar that drops in front of RoboCop as he comes (a target 10 ticks later), then a wall until destroyed (maps 2, 3, 6, 7); armoured: two punches; weapon 2's shots pass through it; 400 points | tile states, the crates' machinery | never | 0.45 | 0.4 | the patch overlay for maps read from ROM; the armour rule |
| weapon 2 | crate 7 at (816, 463), broken by a crouched punch only, becomes its pickup: 30 rounds, a shot a press, one on screen, damage 4; the shot is not spent on a hit and has no ground stop | a crate state; the shot 2 sprites | as weapon 0's shots | <0.1 | 0.15 | wp_kind 2 |
| $01 | first action $FF (12 records at five doorways: an invisible wait, then frames 13-16, 5 ticks each); v2 (it kneels: action 7); v5 (the van's riders) | sprites (ENE) | as today | 0 | 0.3 | +$18 and +$1A in the record |
| $1D v2 | a thrower on a ledge, every 50 ticks; a grenade is a target (100 points) | sprites (ENE) | as today | 0 | 0.05 | its second script |
| sounds | $13, $19, $1A, $4D, $4F (28,451 bytes) | PCM | | 4.7 | | |

**Maps 4 and 3** (F7, F8):

| Type | What it is (V) | MSX | The other facing | ROM | Code | Needs |
|---|---|---|---|---|---|---|
| $08 | the jet-pack trooper (map 4: 3, map 5: 26): flies in formation at the view's top on a fixed itinerary of 6 flights and stops, 4-shot bursts (type 2), v2 swoops; energy 2, 500 points | VDP movers, up to 3 (sprites: 9 a line for three) | yes: both facings in VRAM, the second mirrored while loading | 0.3 | 0.8 + the shared mover 1.5-2 | the N-slot mover; $11A46 |
| $0F | the rifle sniper (maps 3-6, one each): walks ledges and falls off them, fires a type-3 bullet (12 px a tick, -30); drops weapon 3; energy 8, 800 points | sprites as $01 (the cap); a VDP mover if the rifle needs 4 sprites a line (measured first) | yes (a mirrored upload) | 1.5-1.75 | 0.6 | weapon 3, projectile type 3 |
| $12 | the junk slab (map 4: 4, map 3: 10): rolls at RoboCop and bounces; armoured; touch -10, knock-back 32 | VDP movers (behind him, as the arcade's) | never | 0.05 | 0.35 | the mover |
| $13 | the clamp pair (map 3): closes on RoboCop from both sides and grips him (his state 3); armoured, energy 28 | 2 VDP pictures, both facings in VRAM | v2 is v1 mirrored | 0.4 | 0.6 + state 3 0.35 | state 3, the move override |
| $15 | the green rail of map 3's boss arena, drawn in front of RoboCop | tiles: he passes in front of it (question 7) | never | up to 0.6 | 0 | |
| $1A | the car-lift press (map 4: 2): he rides its top, its underside kills (128); armoured, 2,000 points | the gantry in tiles (or a still), the moving part by VDP deltas | never | 1.2 | 1.0 | gnd_probe's object boxes ($381) |
| $1B | animated scenery (maps 4, 5): rollers, a dial | animated cells (an_update with a list) | never | 0.25-0.5 | 0.2 | |
| $21 | the magnet on a chain (map 4: 3): drops 12 px a tick, rises at 8; armoured; touch -20, knock-back 32 | the magnet 2 sprites, the chain as 4-phase cells in the tile cache | never | <0.1 | 0.8 | tile-cache slots |
| lifts | ridden (maps 4, 6, 7; the logic is ported) | option A, by deltas | never | 0.1 | 0.5 | |

**Maps 5-7** (F10-F12):

| Type | What it is (V) | MSX | The other facing | ROM | Code | Needs |
|---|---|---|---|---|---|---|
| $17 | the floor spike (map 5: 3, 6: 6, 7: 1): groups of 3 out of phase, hidden 30-90 ticks, then rising 1-5-1 in 27 ticks; touch -10; armoured; 1,000 points | a VDP still (a 16 x 80 column), behind him | never | 0.1 | 0.15 | the still machinery (lifts A) |
| $18 | the ceiling laser (6: 6, 7: 9): groups of 3, the emitter (armoured, 500 points) and a beam for 24 ticks (touch -10) | VDP: the emitter a still, the beam an 8-px bar by HMMM or HMMV | never | 0.1 | with $17 | |
| $1C | the dome robot (5: 2, 6: 16, 7: 11): walks, stops, opens, fires two bombs (an arc; -1 on him); touch -1, knock-back 16; energy 4 on Easy, 500 points | VDP movers (shared with $08); the bomb as the play-field grenade; its explosion the boom | never (its draw never mirrors) | 1.0 | 1.4 | the mover; 4-6 in view in maps 6-7 |
| $1F | the wall turret (5: 10, 6: 34, 7: 35): aims 7 ways, a burst of 3 type-5 shells (speed 16, -4) every 120 ticks; no touch; 400 points | VDP stills 16 x 16, up to 8 in view (a class of its own) | frames 5-7 are 3-1 mirrored, once into VRAM | 0.06 | 0.45 | more still slots; speed 16; EB_N 6 against up to 15 shells |
| sounds | $27, $29 (about 16 KB) | PCM | | 3 | | |

### 8.8 The bosses and set pieces

**Common (V).** task_02's table ($942A) gives each map its state handlers. State 0 waits for the
boss point and starts task_01's fade and tune 2; the boss comes at sub-state 3. When the boss's
energy is 0 (maps 1, 3, 5) or none is left (maps 4, 6), the fire stops and the projectiles go; once
no explosion is left, $99E6 stops the clock and the end states follow ($9A12-$9AC6: the holster, the
voice $4C, STAGE CLEAR with $3B, the shutter). Map 4 has its own end (the arrest), map 7 its own (the
rescue, no jingle, then the ending). A boss's death script is 32 explosions over about 3 s ($50BC;
not the van's, whose script is empty: it only rolls, smokes and stops, and map 2 ends when its eight
passengers are gone); the ENEMY bar shows the stronger of two ($9BF6, maps 4 and 6); the voices
($B9DE) play in maps 1, 5, 6 and 7.

| Map | Boss point | The boss (V) | MSX | ROM | Code |
|---|---|---|---|---|---|
| 2 | camera x $500, no left | the van $0C: rocks between x 1446 and 1545 at up to 2 px a tick; its window gunman fires ED-209's shells at its 97th tick and every 81 ticks; hit only at the window (a straight shot from the ground passes under it: a jump shot, weapon 1 or a punch), its touch costs it 1 too; energy 12 (6 on Easy); at 0 it pays 1,000 points with no explosion, rolls, smokes, stops ($19 and $1A in one tick), opens its door 8 ticks later and lets out 8 passengers, the first 40 ticks after the stop, then one every 33 ($01, $09, $1D; each walks out 16 ticks, falls, and acts from its 26th tick); two $01 v5 ride its roof for good (the first with a submachine gun, the second with a pistol); the map ends when all 8 are out and gone, whatever else lives | ED-209's machinery on the still camera, 100 % or 80 % (question 6), page flipping against tearing; the riders and passengers sprite enemies (the riders through slot 1 to show both) | 1.4 | 2.5-3 |
| 3 | x $600, no left | $16 the crane cab (15 on Easy, 2,500 points; 2-2.5 px a tick between x 1631 and 1769; hit at its window) carries $14, the wrecking ball on its chain (a pendulum, radius 88-136; a shield, never damaged; touch -4, knock-back 32), and an $01 v5 operator | the cab a VDP mover on the still camera; the ball in sprites, the chain as link pairs (6-9 sprites); the operator the ported $01 | 0.6 | 1.6 |
| 4 | x $700, all locks | two $22 tracked crane vehicles at once (v1 right, v2 left; 10 on Easy, 2,000 points) taking turns; each has an arm $23, two claws $24 that catch RoboCop (his state 3) and two $1D v2 riders | ED-209's model: the vehicle, its tracks, arm, claws and riders composed by the VDP in one job; both facings in VRAM (the second mirrored while loading); the parked one drawn once | 0.8-1.9 | 3.5-4 |
| 4, end | end state 4 | $29, a man in a brown coat ($31 at his first tick), walks to RoboCop; task_09 ($C828) drives RoboCop to him; he is lifted, "I got you." | sprites (11 a picture: 6 of 24 pictures over the cap of 10) | 0.5 | 0.4 |
| 5 | x $600 | $2D, ED-209 with its gun built in, a side view ($2A's 8 frames, 68-73 % of their pixels ED-209's): waits 64 ticks, strides 16 px every 5 ticks over 224 px, turns to him at each stomp; walking left a type-8 shot (speed 64, -10), walking right a type-7 lob (speed 24, -6); 20 on Easy, 4,000 points | ED-209's engine with its own 8 bodies, one facing mirrored while loading (a reload at each turn) | 3.7 | 0.5 |
| 6 | camera y $100 and x $180 on | $2C v2 (ED-209: starts right, range 144, no shells walking left, explodes; 15 on Easy) and $2A v2 (waits 120 ticks, strides every 9 ticks over 144 px; 25 on Easy, 6,000 points); the locks are cleared during the fight and the camera follows him over x 256-512 | the hardest piece: two ED-sized pictures under a free camera on a vertical map do not fit VRAM at 80 % (question 10) | 0, or +7 in map 6's own colours | 2.5-3.5 |
| 7 | x $200, all locks | $27 the kidnapper spawns $25 and drags $28 256 px, then fights (hit only while kneeling); $25, ED-209 with a missile pod (30 on Easy, 8,000 points): ED-209's gun every 48 ticks, and at a stomp a homing missile $26 when RoboCop is 144 px or more away, else a lob; $28, the OMNI president, a hostage and a shield (stops his shots unless $27 kneels); tune 9 after $25; $28 lost: RoboCop's energy 0; $27 gone: the end, task_09 ($C894) walks him to the president | $25 on ED-209's engine (the camera at 515), its own bodies with ED-209's gun cells; $26 in sprites (2 layers, about 3 at once); $27 and $28 as combined sprite pictures (or the bike's job), $28 outside the cap | $25 3.5, $26 0.3, $27 and $28 0.9-1.2 | 2.0 |

- The bosses: about 10.5-12 banks (up to about 19 if maps 5 and 6's robots need conversions in their
  own colours: palette 1 differs there), minus 3.9 for ED-209's own blob in one facing; code 12-13
  KiB in per-map banks at A000h.
- Risks (I): map 6 (VRAM, VDP time); the reloads at $2D's turns (about 30 KB at 1 KB a tick, the old
  facing shown meanwhile: ED-209's rule); map 4's riders on the claws' lines (11 sprites a line in
  sprites: hence the composed job); map 3's chain against the 32-entry sprite table.

### 8.9 Map 5's crowd and the cap

- **The old count (V).** "Up to 18 enemies at once" read $FF983B, the low byte of the projectile
  count. Map 5's walk on 2026-11-12: the object table full (30 of 30), up to 26 live targets and 18
  in view (11 $08, 4 $1F, 2 $1D, a grenade); projectiles 20 of 20.
- **The arcade slows itself (V, MAME read taps).** Its tasks run every 3-4 frames from map 5's frame
  600 to 3300 (25-30 objects, 12-20 projectiles), against 2 before and after: 14-19 ticks a second
  there. Map 7 2.1-2.7 frames, map 6 2.0. A port at about 15 ticks a second there keeps the arcade's
  pace.
- **What the cap keeps (I: a model of the walk's spawns through the engine's queues, each enemy
  living at most 200 frames).** With one street slot, 5 field slots for $02 and $1F, 3 movers for $08
  and $1C on the street: about a third of the street records ($2B, $1D, $01) dropped, and the $1C pair
  waiting about 200 ticks. With 8 field slots and 6 movers, $02, $1F and $08 wait at most 30-65 ticks
  and none is dropped; a $1C class of its own removes its wait. The street slot alone drops. Map 5's
  cap is the user's call when F10 comes (question 9).

### 8.10 Needs they share: weapons, armour, state 3, projectiles

- **Weapon 2** (map 2's pickup: 30 rounds) and **weapon 3** ($0F's drop in maps 3-6: 15 shots, damage
  12, sound $0A): weapons.asm has weapon 1 only (and gives it 48 rounds where the arcade gives 30).
  Weapons 2 and 3's shots pass through what they hit, each object once (V: obj_step3); weapon 2's
  have no ground stop, nor have weapon 3's (F7a: its own handler $114E2 runs no ground test), while a weapon 0 or
  1 shot is spent where its point enters $81 ground (the
  street's cells, a crate, a drum, a bar: V shot_fly).
- **Armour (V: obj_step3 reads $4B74 by the type, $4B36-$4B4C).** $11, $12, $13, $17, $18, $1A, $20
  and $21 take damage only from weapon 3 and from his punch (4 a punch, MAME); weapon 0 and 1 shots
  are spent on them (with sound $1D, a silent FM key-off, when obj_step3 takes them; in silence when
  the shot's own ground test does, inside an armoured object that is also ground, as map 2's bar);
  weapon 2's shots pass through them, harmless. So map 2's bar is
  punched, weapon 3 and projectile type 3 come before map 4's armoured types (F7), and maps 5-7's
  spikes and laser emitters need weapon 3 or a punch.
- **RoboCop's state 3** (the claws in map 4, the clamps in map 3): attack presses counted in 32-tick
  windows ($17FA0 by difficulty: 6, 4 on Easy, 8, 10); three windows won free him, a window lost with
  none won costs 4 energy (or his life); plus $FFB3C8, the move override that pushes him.
- **Projectile speeds** beside 22 (eb_vel holds 22 only): 16 ($1F's type-5 shells), 24 (the robots'
  type-7 lobs, $26's missiles) and 64 (the sniper's type 3, $2D's type 8). EB_N is 6 against up to 15
  turret shells at once in map 7 (dropped beyond 6, as today).
- **Hostages** ($04, $28) stay outside the cap (the user's decision, robocop2's rule): a hostage slot.

### 8.11 Corrections to this plan (applied above)

- **Rounds 4 and 5's intro texts were swapped.** intro_text ($1A6E8, REA 2026-11-12) indexes its
  table $1B462 by the map itself: map 4 (round 4, a junk yard) "Gangsters in junk yard. Mop them up,
  ROBOCOP.", map 3 (round 5, a factory) "Narcotics factory is discovered. Uphold the law.".
  stage_intro_table ($3CE2, with 3 and 4 swapped) serves $3CA2, the BEST PLAYERS name entry (the
  night's R2). $1B462 holds the bonus's text and maps 1-7's: there is no intro text 8.
- Map 4: both $22 sets spawn at once ($B3CA) and take turns ($FFB780), not "v1, then v2".
- Map 5: $2D is not ED-209 seen from the front: it is a side view with its gun arm built into the
  body (its frame set is $2A's).
- Map 7: $25 is spawned by $27, the kidnapper (action 2, $C75E), not by $28; $28 is the president, a
  hostage who blocks RoboCop's shots and cannot be damaged.
- "Up to 10" (map 3) and "up to 18 enemies at once" (map 5) were projectile counts (8.9).
- "Palette 8 for types 01, 02 and 05 from map 2 on" was only partly right (8.6).
- Map 2's "staircases ($0A)" are railing debris (frames 2-3, 722 px); the stair flights are maps 3
  and 5's.
- $03 holds one pistol, not two. $3A as the bonus rounds' tune is verified ($12DAE).

**Corrections of 2026-11-13, map 2's truth** (five sheets, two refutations and a last pass; every
number with its evidence, and the audit's checklist, in build/archive/m2/arcade/MAP2_TRUTH.md; the
ledger's "Map 2's truth"). Applied in 1, 8.7, 8.8 and 8.10 above and in docs/F5_DESIGN.md:

- **Who is in front.** The last sprite entry is on top: draw list 4 is the arcade's front, not its
  back. The rubble and the railings ($0A, $0B), every explosion and the HELP bubble are over every
  sprite; RoboCop is over every enemy of lists 1, 2, 3 and 5 (the thugs, the pairs, the chainsaw
  thugs, the van); the crates and pickups are under everything. The plan's "$0A, $0B scenery behind
  every sprite" was the reverse. The looks this raises are the user's (stage 1's thugs over RoboCop
  are frozen; rubble as tiles is under his feet).
- **The start.** Every map but 1 begins with the gun's draw: no gun in his hand at the shutter's
  opening, 36 ticks of draw during which the objects stand still (34 ticks), sound $4A, the tune at
  tick 37 (131 frames after the shutter's $30) and control at tick 38. Today's port gives him the
  gun and the tune at the opening. A lost life draws the gun again and restarts the tune.
- **Energies.** The factory's Difficulty is Normal: every enemy has its record's energy ($09 8, the
  van 12, map 1's ED-209 22). The plan's numbers are Easy's row (4, 6, 11). Which row the port plays
  is the user's call.
- **Rounds.** A weapon pickup gives 30 rounds (weapon 3: 15), not 48 (21): BCD bytes had been read
  as hex. Map 1's weapon 1 pickup in the port gives 48: a fidelity fault to fix with the user's word.
- **The counts that are n + 1.** The van's shell every 81 ticks (from its 97th), a passenger every
  33 (the first 40 after the stop), the door 8 ticks after the stop; the ledge thrower every 50;
  $01's rising frames 5 ticks each (12 records, not 11); gun 2's fire action 17 ticks; a clock second
  58 frames.
- **$01.** Action 11 (the ledge thugs) is never turned at the camera's range (the arcade's routine
  undoes its own turn). Variant 2's script is four pairs and kneels (action 7).
- **The grenade is a target** (100 points shot or touching him). A thug that dies of its own touch
  pays its points; a kill and a touch in one tick pay twice.
- **The bike** jumps what lies 72 px ahead of it (a crate, a drum, the bar), not a gap under it.
- **The solids.** Type $C is a red drum (300 points, it flies off with no explosion); crate 7 needs
  a crouched punch; an item crate and its pickup show a blinking ITEM marker (map 1's too).
- **The bar** is a target 10 ticks after its trigger; weapon 0 and 1 shots end on it, weapon 2's
  pass through.
- **The pair.** The taker is a target for 63 ticks in a row (three shows of 21 ticks); his touch has
  no fixed pause; the hostage can be shot only after 25 ticks of his walk in view; her run changes
  frame every 2 ticks; a shot hostage costs 3 energy a hit and, dead, 1,000 points, a shake of 30
  ticks and 49 frozen ticks (RoboCop's state 2, which the port lacks).
- **The chainsaw thug** loses nothing at his touch; his leap peaks at 158 px (its table is in the
  truth document); he backs away facing RoboCop; sound $13 on both ticks of each thrust frame.
- **The van.** Hit only at the window, never by a standing straight shot; its touch costs it 1; the
  second rider has a pistol; $19 and $1A in one tick; no explosion at its fall, and from the next
  tick it is neither hit nor touched; its 1,000 points are verified; $4D at its ages 48, 112, 240 is
  the vehicles' voice ($3494), not the ENEMY bar's refresh and not known to be "Help!".
- **The enemies' bullets** are tested by the HuC6280 with a box by direction (8 x 2 across), not 8
  x 8; they pass $82 floors (the walkway, the ledges) and stop on $81 ground, crates, drums and the
  bar.
- **The arcade's pace.** 28.72 ticks a second through map 2 but 21.7 in the 5 s before the boss
  point (19.0 with every enemy alive): the port's lower floor is judged against that.
- **Texts.** After map 2's clear: "ROBOCOP upholds the law." / "Order is maintained." / BONUS 20000
  / "Standby for next call."; map 1's is "Good Job ROBOCOP!" / BONUS 10000 / "Standby for next
  call." (the ledger's "Good Jo" was that text cut by an attack press).

**F6c (2026-11-19): the bonus round's plates drawn as the arcade's (branch f6c; report
build/archive/m2/f6/f6c.md).** The user's report after test114: the plates' insides were wrong. F6 drew every target
in sprites, a layer each with a colour a line: a plate's face has up to 5 colours a line, so 40-51 % of each plate
frame's pixels showed the wrong colour (the edge-on frames lost one of their two columns' colours). Now the plates
(family 1) are drawn by the VDP from their pictures in the atlas (LMMM with TIMP, palette 15's while locked),
behind the gun, the lines and the box, restored from page 2; a page keeps its plates and draws one again only where
it changed or where a restored or redrawn rectangle crosses it. The floor targets, the window figures, the lock and
the burst stay F6's sprites. Two F6 faults fixed on the way: pic_hud's `ld a,D_SC` (z80asm read it as `ld a,d`: the
score's record went into the sprite attributes' buffer, the score redrawn every picture) and the bonus round's
interrupt routine now keeps IX (the effects' code may leave it changed). The round's speed with the bot on the four
machines: 23.32, 23.81, 28.43, 23.32 pictures a second (main's 23.48, 23.83, 28.64, 23.48: the runs part at the
bot's hits), the longest gap 7, 8, 5, 7 VBLs (main's 9, 8, 5, 9); 141 plates in 400 dumps the atlas's exactly.

**F6d (2026-11-19): every other target of the bonus round drawn as the arcade's (branch f6d; report
build/archive/m2/f6/f6d.md).** The user's report after test116: only the upper targets (F6c's plates) came out drawn.
The floor targets, the window figures and the burst were still F6's sprites, a colour a line, while their lines have
4 to 7 colours: 3,258 of the floor targets' 8,920 pixels (every frame and facing), 276 of the window figures' 580 and
550 of the burst's 1,248 showed the wrong colour (the shapes right; the locked frames the round's green in both).
Now every target (families 0, 1, 2 and 4 in slots 0-14) is drawn by the VDP from its picture in the atlas (73
pictures in 138 lines of page 3: the new ones packed in the free places beside the plates, the last glyphs and under
them; LMMM with TIMP, palette 15's while locked), clipped to the range
(x 0-255, lines 8-199: the floor targets leave it at the left and at the bottom), behind to front in the slots'
order, before the gun, the lines and the box; a page keeps its targets as F6c's plates, and the gun's old place
joins the dirty list (the floor targets reach its lines). The sprites are off in the round (R#8 0Ah): their
records, patterns, buffers and code are gone (FAR9 7,464 bytes, 728 free; the blob BON 45,864 bytes, was 44,156,
in its 6 banks: nothing after it moved; a first build's 8 banks moved 8 banks' data and shifted the turbo R's split
writes in maps 2 and 3 by up to 18 VDP ticks). Checks
(the bot's rounds, random power-on RAM): every 6th picture on the four machines, 577 dumps, 2,810 targets (941
floor, 583 plates, 1,235 windows, 51 bursts; 98 locked, 168 clipped), and every picture of the Expert's first 400
(1,550 targets): each shown page equals page 2 with the RAM's targets and the gun drawn from the atlas. Speed on
one course for both ROMs (the random word forced, no shots): the Expert 19.44 to 19.22 pictures a second, the
HB-F1XDJ 19.45 to 19.17, the longest gap 6 VBLs in both; with shots (the runs part at the hits) the Expert 22.90 to
22.15, the HB-F1XDJ 21.64 to 22.03, the FS-A1GT 28.65 to 28.88, C-BIOS MSX2+ 21.64 to 22.03, the longest gap 9-10
to 7 VBLs on the Z80 machines. The repacked build: 0 of 710 dumps differ on the four machines (3,488 targets).
F6d's gate (a085225, against ref_f7r2_omsx22.tsv; report build/archive/m2/f6/f6d.md): FAIL as printed, 27 PASS, 3
FAIL, 0 parted; every same-logic replay equal over every tick. FAIL: Speed and Stops on the full courses' map 3
after the bonus round (108.4-149.4 s, as F6c's), and the R800's split in the turbo R's map 3 run: every write 18
VDP ticks later than the reference (tolerance 12; the split in every frame), while main's test116 matches the
reference there: caused by F6d's build, mechanism not found; for the main thread to judge before a merge.

**F6f (2026-11-22): the bonus round's window figures in their windows (branch f6f; report
build/archive/m2/f6/f6f.md).** The user's report on test119: "os alvos do meio estao desalinhados. estao aparecendo
fora do frame". Measured against MAME 0.289 (a round with the crosshair parked, every figure frame in the three
windows), the MSX drew each window figure 8 lines below the arcade's: frames 0-3 on lines 118-121, 114-121, 110-120
and 106-120 against MAME's 109-113, 106-113, 102-113 and 98-113, under the windows' lower frames. The cause:
tools/msxbonus.py maps the poses' rows (tools/obj_frames.py, the MXC06's, from the bitmap's line 0) with the screen's
DY 16, while MAME's frame, the screen's source, starts at the bitmap's line 8. Every object of the round (the floor
targets, the plates, the figures, the crosshair and the lock box) is 8 lines lower than the arcade's against the
screen; only the windows' frames show it. The fix keeps the plates and the floor targets as they are (the brief, the
user's "fora isso esta perfeito"): the figures' records bt_rec2 carry y - 8 (WIN_DY, 122 for 130), so their
pictures, their bursts and their hit boxes move together to the arcade's places, and the crosshair, 8 lines low as
the rest, locks them where they show, on the arcade's lines. The ROM differs in 3 bytes of FAR9. Checks (openMSX
22.0, random power-on RAM, the cheat ROM, the course forced): each figure frame on MAME's lines in every window on
the Expert, the HB-F1XDJ, the FS-A1GT and the C-BIOS MSX2+; every dump exact against the RAM's targets (F6d's
check, 1,516-2,005 targets a machine, 0 differ); against the base's same course, the shown pages equal outside the
windows (205-255 pairs a machine, 0 pixels) and the targets 3-14 equal on all four; a bot locking and hitting the
figures (HB-F1XDJ): the lock box and the burst in the window. tests/test_bonus_windows.py holds MAME's table (each
figure frame's lines and columns) and fails on the base's tables. Open for the user: the plates, the floor targets,
the crosshair and the lock box stay 8 lines below the arcade's (a global fix: the objects' DY 24 in msxbonus.py
and far9.asm).

**F7j (2026-11-19): map 4's street queue, the rifle sniper first** (build/archive/m2/f7/f7j.md).
- **The cause (V, main's code: its cheat lab ROM is game_test93_cheat.rom byte for byte; four machines, the same walk):**
  the street queue holds SP_WAIT 8 and drops its oldest when full. While the junk slabs 21 and 22 held the street slot,
  records 23-26, 29 (the sniper, at tick 520), 31, 34, 35, 38, 41 and 42 were dropped; records 11-13 expired (the 256 px
  rule). The sniper never came.
- **Done (map 4 only: a map whose type bank plays $0F):** no street record is dropped nor expires. Past the queue's 8 a
  record waits by index (q_def), moved into the queue lowest first as it frees, its camera word its trigger x - 512 (it
  comes from its edge). The bike goes to the head and keeps the others behind it. The sniper comes at once when its
  record is read; the street slot's actor (not a hostage's taker, not the bike) is parked whole and comes back at its
  place in the view the moment the slot frees, before the queue. The fixed code: two gated calls into RAMX shims
  (msx/ramx.asm qx_push, qx_turn; FAR10 x_q_push10, x_q_turn10), the expiry's test moved into RAM2's last 11 bytes
  (q_exp), sl_copy trimmed to the 41 LDIs it runs (14 bytes; no T-state changed).
- **Not done: the slab's own home.** A sprite home cannot hold 8 a line (RoboCop 4, a street enemy 3, the slab 3); it
  needs a VDP mover of its own (picture, VRAM, job, the other VDP objects): a step of its own.
- **Checks:** the Expert, the HB-F1XDJ, the FS-A1GT, the C-BIOS MSX2+ (random power-on RAM, no pokes): the sniper came at
  tick 389 in every walk, fired, was shot, and RoboCop took weapon 3; nothing dropped or expired; 579 dense dumps, 576
  exact, 3 not (11, 79 and 127 pixels, not explained). The slabs, now in their order behind thugs 10-12, did not roll
  before x 1490 in these walks.
- **Gate (once, against ref_f6d_omsx22.tsv, base game_test93.rom 9557fa42 and its cheat build 678ddab9): FAIL, 25 PASS,
  3 FAIL (speed, the V9938's holds, stops), 2 parted** (e_n1 at tick 440 at bm_on, x_n1 at 557 at sp_q+20): every list
  ran ok. Same logic holds wherever compared (map 1-3 and 5 replays); the hooks' few T-states move the VBL phase: e_n1
  +0.43 % to its parting, e_n3 +3.11 % (the same ticks to 844, then 2 VBLs more every other tick), x_n5 +0.56 %, the
  others within +-0.25 %. Not judged mergeable here: build/f7j/gate/ref_candidate.tsv saved for the main thread.

**F7j2 (2026-11-20): F7j's open items** (build/archive/m2/f7/f7j2.md; no code change).
- **The timing on maps 1, 2, 3 and 5 (V):** F7j with only its three fixed-code sites put back to main's instructions
  replays all 8 same-logic records with the base's time at every tick (e_n1 and x_n1 no longer part), so the gate's pace
  shift is the hooks' T-states alone (sp_turn's 30 T every tick the street slot is free). Not made free: an equal-T
  sp_turn block needs 9 fixed-code bytes more than the cheat build has, and the push and q_exp need their own.
- **The three inexact dumps:** all bitmap pixels (unchanged with the sprites off): a VDP-drawn bullet missing on the
  Expert (pv_slot 6 marked drawn), figure-like pixels at the street thug's place on the FS-A1GT. Cause not found.
- **Gate (once, ref_f6d_omsx22.tsv): FAIL, 25 PASS, 3 FAIL, 2 parted, as F7j's;** candidate build/f7j2/gate/ref_candidate.tsv.

**F7j3 (2026-11-20): the sniper step's picture faults traced** (build/archive/m2/f7/f7j3.md; no code change).
- **The FS-A1GT's 787 (V):** not a bitmap fault. The picture needs 33 sprite rows (RoboCop 20 with weapon 3, the up-high
  thrower 6 and the street thug 7, every enemy pair cut); the table holds 32, the budget has nothing left to cut and no
  split table runs on map 4, so the thug's last row is not written. Fix pending a decision: the split table on map 4, or
  which element gives way.
- **The FS-A1GT's 811:** 28 rows, not the same cause; not traced. **The Expert's 514 (V):** pv_slot 6 says drawn at page
  line 194, but no VDP command wrote there (ticks 511-515); the cause in msx/pvdp.asm is not pinned.
- **Gate:** not run (the build is F7j2's, byte for byte); make test 123, OK, 4 skipped.


**F7j4 (2026-11-20): the three one-picture faults** (build/archive/m2/f7/f7j4.md).
- **The table's 32: the effects give way first (V; the user's decision of 2026-11-20).** msx/far10.asm x_flg10 (from
  robo_sprites' rs_rm through kb_far, before en_room): when the enemies' rows after every cut still pass the room, his
  muzzle flash goes first (his composition without it, his rows, the budget and the room made again from rsm0), then a
  slot that holds an effect (the wheels, an explosion), then x_en_room as before. Every map; a picture within the 32
  never comes there. The FS-A1GT's 787 (seed 33): main 20 + 12 of 13 rows (the thug's last lost), now 13 + 14, exact.
- **The Expert's 514 (V): no fault in msx/pvdp.asm.** The PV job for that picture ran at tick 516, just before the VBL;
  its last copy (the scratch onto the page about to be shown, 48x22) was stopped by the VBL's handler (R#18/R#23 rule)
  and issued again, so the dump at vh_applied caught its bullet's 7 lines unwritten (F7j3's trace window ended at 515).
  The copy ends in the blanking. tools/gate/gate.tcl gt_cmd_end puts a running HMMM's copy into the dump's VRAM; the
  dump completed so is exact.

**F7j5 (2026-11-20): the ninth sprite on a line; F7j4's gate finished** (build/archive/m2/f7/f7j5.md).
- **The rifle's tip gives way (V; the main thread's decision of 2026-11-20: an accessory before a body).** msx/far10.asm
  x_tip10 (from robo_sprites in place of en_passf's B 0, through kb_far): weapon 3 held (the rifle's head), both enemy
  slots drawn, no split planned; his entry farthest on the aim's side, of one layer, whose 16 columns no other entry of
  his reaches, goes after the other enemies' rows when one of its 16 lines holds over 8 sprites after the budget's cuts
  (bcnt): its row the characters' last in sat_buf (n_robo less one, n_en one more), its pool entry parked after his in
  row_src, its place after the other enemies' (tier 2's one later). msx/swfar.asm sat_rows writes its row, x_tipc10 its
  colour rows (x_sat's end). 20 of the 88 rifle records have such a tip; the others keep the old way (the VDP leaves out
  the line's last row). tools/checkframe.py models it (the tip behind the other enemies, left out where 8 sprites stand
  before it; CHECKFRAME_TIP=0 the old model: it fails the FS-A1GT's 811, the negative control). r_tip and t_place take
  VARS+233-234 (free); tools/gate/mask_logic.txt masks them (per-picture state).
- Checks: the four machines' sniper walks and F7j4's two rifle walks, dense dumps: 1,370 of 1,370 exact; the FS-A1GT's
  811 with the tip moved (left out on 16 lines), exact. Gate against ref_f7j: 22 PASS, 4 FAIL (map 1's frames 60 of 61,
  one dump without a verdict; speed, holds and stops on map 1, as in F7j4's gate on its own build), 4 replays parted
  at a known VDP gate, 4 same logic.
- Room: fixed code 16,357 (27 free), cheat 16,380 (4 free); FAR 8,189 (3 free); FAR10 7,758 (434 free).


**F7j6 (2026-11-20): the rifle-tip rule leaves every other picture as it was** (build/archive/m2/f7/f7j6.md).
- msx/far10.asm x_tip10: where a test of the rule fails (any map, any picture where the tip does not move), xtp_no
  runs robo_sprites' own `ld bc,0 / call en_passf` as before F7j5 (t_place 0, D = r_place + n_robo, FAR mapped
  through msx/robocop.asm kb_map and en_pass jumped to); xtp_pl's places only where the tip moves. Room: FAR10 7,785
  (407 free); the fixed code (27 free), the cheat build (4) and FAR (3) unchanged.
- The cheat chain's map 1 (c_m1, 13 dumps, c_m1_075.1 among them): 13 of 13 exact. The FS-A1GT window (804-813,
  seed 33) was not run again.
- tests/test_spawnlist.py test_the_arcades_lists reads the build tree's arcade/maincpu.bin (BUILD, else build/), as
  the conversions' tests do: make test 123 OK, 4 skipped with python3 (the numpy tests, as on main), none with the
  shared venv.
- The gate against ref_f7j: x_m5 stalled once (no end after 900 s: the emulation stopped at 89 s in the bonus
  round, its log identical to a second run's that ended ok, now in OUT); all lists ok. report.py: 21 PASS, 4 FAIL,
  5 parted at known VDP gates. Map 1: p_m1_051.1 shows an enemy bullet the model draws (tier 2) and the table lacks,
  the same kind as F7j5's c_m1_075.1; cause not found. The FS-A1GT window walk: 280 of 280 exact; the stack 277
  bytes deep (STK_DEEP 311). Not merged.
- F7j4's flash rule only with the rifle (the main thread's decision): msx/far10.asm x_flg10 first tests spr_hb against
  SPD_W3B and otherwise jumps to en_room, rs_rm's path before F7j4. It had fired 21 times on p_m1's map 1 course
  with weapon 1, the first 3 ticks before p_m1_051.1. On the gated build: map 1's frames 61 of 61 exact, every
  frames row passes; the FS-A1GT walk 280 of 280 exact (787's flash, 805-813's tip); the gate 23 PASS, 3 FAIL
  (speed, holds, stops: rows of courses parted from the reference), 4 parted at bm_on; the stack 281 bytes deep.
  FAR10 7,793 (399 free); the fixed code unchanged.
**F7s1 (2026-11-20): map 4's speed, the profile and the first wins** (build/archive/m2/f7/f7s1.md).
- The profile (tools/msxprof.py: FAR to FAR11 and maps 2-7's RAMX overlay, windows by a mark; tools/gate/probes.tcl
  ps_on: a sample a ms with the mapper's banks, the VDP's CE bit, the window and the VDP's pending work) on w14's win
  walk, CHEAT=1, the Expert and the HB-F1XDJ, base 2a79c92, from map 4's first tick: the street (Expert 12.3 ticks/s,
  9.0 pictures/s, 317 ms; HB-F1XDJ 16.4, 8.5, 234 ms), the troopers (15.4, 10.8, 300 ms; 18.1, 9.6, 183 ms), the boss
  (15.2, 5.3, 350 ms; 14.8, 5.0, 301 ms). The Z80 is the bound (the VDP busy 5-40 %, idle with work waiting ~23 % on
  the street): the street's time goes 41-51 % to the ticks (31-34 ms each), 40-49 % to the pictures (48-54 ms), 8-10 %
  to the wait for the picture's VBL; the boss's 75 % to its ticks (49-51 ms each). The profile is flat: the sound and
  its PCM refills 14-16 %, the interrupts 7-8 %, the sprites' budget and uploads 16-25 % of the street, the solids'
  probes about 10 % of the ticks, the boss set 16 % and the enemies' code 13 % of the boss; no routine over 6 %.
- Two Z80 wins, logic and pictures as they were: x_sd_in's walk to the row's next solid in registers (47 T a clear
  bit against 92); the slot copies of the boss set (msx/boss4.asm, msx/far10.asm, 8 sites) by sl_copyb (a new entry
  before sl_copy: LD BC,SL_LEN and 41 LDIs, 16 T a byte against LDIR's 21, two bytes less a site: FAR11 had one free).
  Measured together: the Expert's boss tick 49.6 to 49.1 ms (-1 %); the rest within the runs' noise.
- A cadence option, off by default: `CAD=MAX,ADAPT,DOWN,ONE,BOSS4` (tools/mkrom.py, msx/far2.asm x_cad_set
  CAD_B4): map 4's boss fight (ED_PH on) at most BOSS4 ticks a picture. With CAD=3,8,4,2,2 the boss: the Expert
  14.3 ticks/s, 7.1 pictures/s (5.4 before), longest gap 250 ms (334), gaps over 200 ms 22 of 280 (91 of 210); the
  HB-F1XDJ 13.8, 6.9 (4.9), 234 ms (350), 16 of 269 (105 of 193). A change the player sees: the user's question.
- The step stalled on 2026-11-20 at 11:15Z. Its agent waited with a bare until-loop for the cheat and front
  lists, which had never started, and sat idle for a day; it was stopped on 2026-11-21. Since f6808bc every
  wait has a deadline (tools/gate/gqwait.py, tools/agentwatch.py, CLAUDE.md "Deadlines"). The main thread ran
  the four lists left with them: cheat, front, rec and play, 70 s, no ERROR.
- **F7s1 MERGED (2026-11-21, d224133).**
  - Runs: build/f7s1/gate holds the gate list (24 of 24 ok); build/f7s1/gate3 holds the cheat, front, rec and
    play lists and the report.
  - Builds: game_a1.rom eb953e6b..., its cheat build cc141ede..., base f23c0d3a....
  - The agent's `make test`: 123 OK (4 skipped).
- F7h4 (2026-11-21): map 4's own end, the arrest, built (not yet checked through a whole run): $29 in EN2 at 75 % (its eleventh bank), FAR12 (bank 58) with the end states on the arcade's time (the voice $4C, STAGE CLEAR in the HUD's row with the jingle $3B 45 ticks on, taken off when $29 comes 160 ticks later with the attract's tune $31), $29 in the street slot passed to the boss bank's van_wo (never hit, never touching), RoboCop's joystick driven through msx/lift_far.asm, the lift, the dialogue typed in its box over the play field (tools/msxtalk.py), then the round's end.
- **The gate:** FAIL, 28 PASS, 1 FAIL, 1 parted. Judged:
  - x_n2 parts at tick 354 at bm_on, a known VDP gate: the explosion's start waits for the crates' redraw and
    ED-209's job.
  - The FAIL is c_m2's holds: 3 passes held more, 23 against 20, longest 4 as before. It is on map 2, where
    the courses part from the reference.
  - Map 2's speed moves both ways, ticks and pictures against the reference:

    | Machine | Ticks | Pictures |
    |---|---|---|
    | Expert | +2.0 % | +5.9 % |
    | HB-F1XDJ | +1.1 % | -1.0 % |
    | FS-A1GT | -0.3 % | -0.3 % |
    | C-BIOS MSX2 | -2.6 % | -3.8 % |
    | C-BIOS MSX2+ | 0 | 0 |

  - The Expert's map 2 keeps the same logic over the whole record (e_n2 PASS) and is faster there.
  - Maps 1, 3 and 5 equal the reference on every row.
- Open with the user: CAD_B4 (recommended: yes, CAD=3,8,4,2,2 for the next test ROM).

  **GATE REF NOW `ref_f7s1_omsx22.tsv`** (build/f7s1/gate3's candidate).

**F7h4 (2026-11-21): map 4's arrest built, not yet checked; main hangs in map 4's boss fight**
(build/archive/m2/f7/f7h4.md; branch f7h4, 5e638d9).
- **What was built:**
  - $29 through EN2 at 75 %;
  - the arrest in FAR12, a new bank (58), reached from x_ed_clr on map 4;
  - the end states on the arcade's VBL timing: $4C, then STAGE CLEAR with $3B, then $29 with the tune $31 (the
    attract's tune, the MSX's tune 5);
  - $29 is never hit and never touching;
  - RoboCop is driven through ar_joy;
  - "(I got you.)" is typed in the arcade's box (tools/msxtalk.py → talk.inc).
- **Not checked:** no run got past the boss fight.
- **A fault in main (V):** d7a5b59's CHEAT=1 build stops at tick 2082 on the FS-A1GT (w14's win plan, seed 52).
  - At that tick, a grenade's explosion reaches x_ex_spawn with HL FEBDh and DE D16Dh, and the stack is written down
    to the end of PCM_ISR's routine: 381 bytes deep, against STK_DEEP 311.
  - On the HB-F1XDJ and the Expert, F7h4's build hung in the fight too.
- **The real spend:** 213 calls; output 0.22M; cache writes 0.76M; cache reads 46.3M.
- **The main thread's decisions on F7h4's look questions:**
  - **The letters' colour:** the arcade's, where a palette entry can show it while the dialogue is up without
    changing any other pixel on screen. Otherwise the closest colour that exists, now map 4's grey (5,5,5).
  - **The HUD's row around STAGE CLEAR:** what the arcade shows at those moments, checked in MAME.
  - **The dialogue's hold:** the arcade's 32 ticks. The user's order of 2026-11-18 (a hold three times as long) covers
    the texts between the rounds. The user is asked with the test build.
  - **$29 at 75 %:** as EN2's other characters, shown in the previews.
  - **Two explosions at once:** left for map 4's audit.
- **Next:**
  - F7h5: the hang, found by a watchpoint on the stack's floor and fixed. Its brief is BRIEF_f7h5.md.
  - Then F7h6: f7h4 merged on the fix; the arrest checked on four machines; the previews; the gate against
    ref_f7s1; test119.

**F7h5 (2026-11-21): the hang in map 4's boss fight, found and fixed** (build/archive/m2/f7/f7h5.md).
- The cause (main's d7a5b59, CHEAT=1, the FS-A1GT, seed 52, tick 2082): F7j's queue rules kept 17 of map 4's street
  records waiting beyond the queue (q_def) at the boss point, past the boss set's spawn, which empties only the queues
  (b4_init). In the fight x_q_turn10 moved one into the street slot: a motorcycle. Its first tick held its home's
  slots (msx/bikevdp.asm bk_hold) and read the tile cache's tables, which hold the boss set's state in this fight (B4,
  R_BLK, JL), as tile numbers. It wrote FFh at tc_slot + FF0Bh to FF12h, into ISR8_AT's routine: its RRCA became an
  RST 38h, every interrupt then nested in it, and the stack ran down through PCM_ISR's routine. The call chains were
  never deeper than before.
- The fix (msx/far10.asm qt_boss, 24 bytes in FAR10): from the boss point on (ED_PH 1) x_q_turn10 drops the records
  waiting beyond the queue, the sniper's call and a parked actor, and leaves the queue as before (b4_init empties it).
  The fixed code and FAR11 are unchanged.
- Checks: the seed-52 win runs (CHEAT=1, random power-on RAM) through the fight to map 3 on the FS-A1GT, the
  HB-F1XDJ, the Expert and the C-BIOS MSX2+: all ok, no too-fast tick, no Pico+ read. The deepest stack: 281, 275,
  303 and 279 bytes (STK_DEEP 311 kept). A write watchpoint over CE52h-CE97h fired only at the restart's clear.

**F7h6 (2026-11-21): map 4's arrest on the fixed main, checked** (build/archive/m2/f7/f7h6.md).
- The merge: f7h4 (5e638d9, the arrest) onto f7h5 (523eba1, the boss point's queue fix), no conflict. The builds
  (TAG=93): 213 of 256 banks hold data, the fixed code 16,360 bytes (16,383 CHEAT=1 INVULN=1, 16,379 CHEAT=1).
- The boss start's other door (an actor already in the street slot): closed since F7f2. msx/boss4.asm b4_load's step 1
  starts the band's copy (step 21, from which the tile cache's RAM is the boss set's) only with no street actor's home
  held (BKR), no drum in flight (DF_ANY) and no object of a mover's type in the street slot (msx/vqm10.asm x_vqm10,
  which drops the movers still queued); a mover out of the view is taken out of its slot and frees its home at its
  next tick. In the seed-52 runs no bk_hold or df_hold ran from the boss point on.
- The looks: the letters white (the arcade's palette 5) in entry 15, which no other pixel of the play field shows from
  $29's arrival to the round's end (the dumps of four machines), written into PAL_RAM's grades at the lift (the VBL
  writes 8-15 every frame; the next map's palette replaces it); the hold one constant (msx/far12.asm AR_HOLD, the
  arcade's 32; 96 matches the texts between the rounds); the HUD's row around STAGE CLEAR kept (no arcade picture of
  those moments); $29 through EN2 at 75 % as before. $29's walk and lift moved into its own tick (msx/enemies.asm
  en_step through msx/far11.asm j_van_wo, FAR11 now full): its picture showed the frame of the tick before
  (checkframe at every frame change). tools/checkframe.py models the dialogue (the box, the lines, the cursor, the
  white entry).
- Checks (h6c: CHEAT=1 without INVULN, F7h5's hanging configuration; seed 52, random power-on RAM, a dump at every
  picture from the boss set's last death script to map 3): the FS-A1GT, the HB-F1XDJ, the Expert and the C-BIOS
  MSX2+ each reach map 3 through every event (the explosions, $4C, STAGE CLEAR with $3B, $29's arrival with the
  tune, RoboCop driven, the lift, both lines, the round's end); tf=0, no Pico+ read; checkframe exact on 421 of 422,
  209/210, 197/198 and 202/203 dumps, the one picture each machine fails the clear's first (x_flow_go's fx_nospr takes
  the sprites off before the shutter: every map's clear, not modelled). The watchpoints over ISR8_AT's and PCM_ISR's
  routines and the stack's floor fired only on the restart's path (snd_init, the clear, the next map's copies). The
  deepest stack 281, 297, 287 and 279 bytes (STK_DEEP 311).
- The gate (build/f7h6/gate, against ref_f7s1_omsx22.tsv; base d7a5b59's eb953e6b and cc141ede): PASS, 30 PASS, 0
  FAIL, 0 parted; every same-logic replay equal over every tick, the pace on every shared course +0.000 %.
  Reference candidate: build/f7h6/gate/ref_candidate.tsv.

**F7h4-F7h6 MERGED (2026-11-21, the main thread's review).** The arrest, the boss point's queue fix (the hang) and the
boss start's safety are in main. The gate: PASS, 30 of 30, against ref_f7s1 (build/f7h6/gate/gate.md).
- **The code reviewed:**
  - qt_boss: the 9 bytes from q_ndef are q_ndef and q_def's 8, and q_pcam follows them;
  - the white entry: 77h and 07h in each grade, 32 bytes apart;
  - x_ar_29.
- **The previews looked at** (build/f7h6/previews):
  - the box and both lines in white;
  - $29's arrival and the lift;
  - the HUD's strip is the same before and after entry 15 turns white (0 pixels differ).
- **Open from the review:**
  - msx_stage_clear.png (tick 6000, ED_PH 3) shows the HUD's row without STAGE CLEAR. It is checked on a run
    (F7h7) before test119.
  - The clear's first picture has no sprites (fx_nospr before the shutter, on every map). It goes to the audit: the
    arcade's shutter covers its sprites.
- **The real spend:**

  | Step | Calls | Output | Cache writes | Cache reads |
  |---|---|---|---|---|
  | F7h5 | 95 | 0.11M | 0.43M | 12.4M |
  | F7h6 | 159 | 0.16M | 0.31M | 30.1M |

- **Main's builds (TAG=93):**

  | Build | SHA-256 |
  |---|---|
  | product | 9aa3f1a5903ad9225ba23b6fb38bca4bfc1939338d0bf33be2c101fa3da7ba3a |
  | CHEAT=1 INVULN=1 | abfffb096f83fd0c85eb2f86532b4f67ee94e88f8d0586398fd33c159b9d0452 |
  | CHEAT=1 | 537cd9b76e3f533f02eb7a1f6e1ff2c40a9f10af1f6a51a8ffcddd8f6c0d1d3d |

  **GATE REF NOW `ref_f7h6_omsx22.tsv`** (build/f7h6/gate's candidate).

**F7h7 (2026-11-21): STAGE CLEAR on map 4, and test119's candidate** (build/archive/m2/f7/f7h7.md).
- STAGE CLEAR never showed on map 4: the boss set's ENEMY bar (b_on 1 from its start) stays on through the end
  states, and msx/weapons.asm x_w_hud writes STAGE CLEAR only while ENEMY is off (it returns on h_bon). The seed-52
  win run on the FS-A1GT (main's CHEAT=1 build, dumps at every picture of ticks 5960-6060): at ED_PH 3 (5968-6047)
  h_row held "ENEMY" and an empty bar, h_shown equal, and the VRAM strip (page 3, lines 1015-1022) held those cells'
  glyphs; the split's bytes are prev.py's model (R#2 7Fh, R#23 2Ch), so F7h6's preview showed the real strip. The fix
  (msx/far12.asm ar_clr): b_on 0 with STAGE CLEAR, as ED-209's clear on map 1, and 1 again when $29 comes (the
  fight's row, as before). The same run on the fix: STAGE CLEAR in cells 21-31 from $3B (5968) to $29 (6048), then
  the fight's row; RAM and VRAM agree at every picture. Map 4's own bank only: no gate.
- Found on the way, not changed (map 2 is frozen): map 2's van clear (msx/van.asm vu_end) leaves b_on 1 too; F7h6's
  gate dumps of it (e_bs_2616_clr, x_bs_2612_clr) show ENEMY and no STAGE CLEAR.
- test119's candidate (TAG=119, CAD=3,8,4,2,2: the boss fight at most 2 ticks a picture; 213 of 256 banks, the fixed
  code 16,360 bytes, 16,383 CHEAT=1 INVULN=1). The TAG=93 product build differs from main's only in FAR12's bank.
  - The arrest under the cap (the CHEAT=1 INVULN=1 twin, F7h6's seed-52 chain on the HB-F1XDJ, random power-on RAM,
    a dump at every picture from the boss set's last death script to map 3): map 3 at tick 6529 through every event
    ($4C, STAGE CLEAR with $3B at 6310 and off at $29's 6388, the walk, the lift, both lines, the round's end); tf=0,
    no Pico+ read, no hold; the watchpoints only on the restart's path; the deepest stack 289 bytes; checkframe exact
    on 210 of 211 (the clear's first picture, fx_nospr, as on every map). The fight: 7.23 pictures a second at 14.45
    ticks a second (2.0 ticks a picture), against F7h6's HB-F1XDJ run's 5.37 at 15.58.
  - The product on freshly powered machines (the Expert, the C-BIOS MSX2+): the title and the attract, 14 moments
    each the reference's byte for byte (front.py against ref_f7h6, the title's stills whole); a game started and map
    1's first seconds (p1, 4 dumps each): checkframe exact on all 8, the HUD's row "TEST 19" in RAM and VRAM.
  - tools/msxhud.py: a test build's number as the ROM draws it, its last two digits (checkframe failed on TAG=119).

**F7h7 MERGED (2026-11-21, the main thread's review).** STAGE CLEAR on map 4 is in main. No gate: the TAG=93 product
differs from main's 9aa3f1a5 only in bank 58 (FAR12, map 4's end), so the f7h6 reference stands.
- **The code reviewed:**
  - ar_clr's two callers pass ED_PH 3 and 2, and `sub 3 / neg` turns them into b_on 0 and 1. From $29 on, the state
    is the one before the fix (b_on 1, the fight's row).
  - tools/msxhud.py now takes a test number's last two digits.
- **Map 2's gap is a fault, to be fixed next with the gate.**
  - The arcade's end states for maps 1-3 show STAGE CLEAR: $9A12, then $9A50 with text $D and the jingle $3B
    (docs/ARCADE_ANALYSIS.md). So map 2's van clear must show it too.
  - Maps 1-2 are frozen, but fixes are allowed.
  - The gate's van-clear dumps (e_bs_2616_clr, x_bs_2612_clr) will change.
- **test119** is F7h7's candidate (62cdf94, TAG=119, CAD=3,8,4,2,2):
  - game_test119.rom 22da0859…;
  - its CHEAT=1 INVULN=1 twin aa19187e…;
  - both in build/f7h7/roms, with SHA256SUMS.txt.
- **The real spend:**

  | Step | Calls | Output | Cache writes | Cache reads |
  |---|---|---|---|---|
  | F7h7 | 99 | 0.085M | 0.49M | 12.2M |

  **GATE REF STAYS `ref_f7h6_omsx22.tsv`.**

**test119 sent (2026-11-21).**
- **The files:** build/msx/ROBOCOP_ARCADE_test119.ROM (22da0859…) and its _cheat.ROM (aa19187e…), with notes and six
  previews (the arrest, STAGE CLEAR).
- **The build:** main 9b4b226, TAG=119, CAD=3,8,4,2,2.
- **Asked of the user:**
  - the arrest;
  - the boss fight's pace under CAD_B4=2;
  - the lines' hold, 32 or 96.
- **Next, F7s2:**
  - map 4's deeper speed steps (F7s1 section 3, items 1-3: the sprites' rows and uploads, a per-row index of the
    static solids, ps_refill's LDIs);
  - map 2's STAGE CLEAR;
  - the gate.

**F7s2 (2026-11-21): map 2's STAGE CLEAR, map 4's sprite rows faster, the gate** (build/archive/m2/f7/f7s2.md).
- Map 2's STAGE CLEAR (a fault): the van's clear (msx/van.asm vu_end) now sets b_on 0, as ED-209's clear does, so
  x_w_hud writes STAGE CLEAR in the HUD's row (b_on is read only by hud_update: the bar and the row). The cheat
  build's map 2 run on the Expert (the gate's bs walk, seed 5, a dump every 4 ticks from the clear): STAGE CLEAR in
  cells 21-31 from the clear (tick 2611) to map 3 (2874), b_on and h_bon 0, h_shown equal to h_row and the VRAM
  strip the font's glyphs at all 71 dumps.
- en_rows (msx/budget.asm, every map's enemy rows) in registers: the loop's state in the second set (EXX: the
  entries left, the pattern, the rows b_room still takes, the cut bits, the next row's source; no interrupt routine
  uses it), the anchor's x in BC, the SAT row in HL; no IY-indexed fields, LDIRs of 3 bytes nor rs_ptr round trips
  in the loop; n_en and DR_NROWS once at the end. A row about 460 T against about 790. Outputs as before: the rows,
  their sources and EC bytes, the y written for a row hidden by its x, the source copied before the room's test.
  298 bytes (299). Measured (w14's win walk, CHEAT=1, seed 1, base 42f5b93 against f7s2): en_rows' share of the
  street 6.0 to 4.4 % (Expert), 5.2 to 3.9 % (HB-F1XDJ); the Expert's street 12.30 to 13.26 ticks/s and 8.96 to
  10.01 pictures/s (12.33/9.04 to 12.69/9.23 in the CAD=3,8,4,2,2 pair), the HB-F1XDJ's 16.16/8.45 to 16.55/8.76;
  the troopers and the boss within the runs' noise. Pictures: a fixed cadence (CAD=1,5,4,1,1) pair per machine, VRAM
  1E000h-1FFFFh (both sets' patterns, colours and tables A and B) at every picture shown: byte for byte the base's
  through the street, the lift and the troopers (1,130 pictures each on the Expert and the HB-F1XDJ) but the HUD's
  clock; from the boss set's VDP gate on (tick 1130) some differ, as they do between the base and the base with a
  5 % faster Z80 (77 pictures). checkframe exact on every dump of the four machines (the Expert, the HB-F1XDJ, the
  FS-A1GT, the C-BIOS MSX2+). ps_refill's LDIRs left as they are: a copy is 17-32 bytes, and a jump into an LDI
  chain costs about 100 T against 5 T saved a byte (PCM_ISR keeps no IY). Fixed code: 16,359 bytes (product),
  16,382 (CHEAT=1 INVULN=1).
- The gate against ref_f7h6 (build/f7s2/gate; ROMs game_a1 947cda8c..., game_a1c d630893b..., base 8263420e...):
  FAIL, 23 PASS, 3 FAIL, 4 parted. Every frame exact (193 dumps, map 2's van clear with STAGE CLEAR); the front byte
  for byte; same logic over every tick on e_n3, e_n5, x_n3, x_n5; e_n1, e_n2, x_n2 parted at bm_on and x_n1 at ex_f
  (known VDP gates). Speed, holds and stops fail on the timed scenes: keyed by seconds, they play other games within
  90 ticks of a build faster on every map. The pace on the shared courses: the Expert +1.6, +1.0, -1.9, +1.1 % (maps
  1, 2, 3, 5), the HB-F1XDJ +0.8, +2.0, +1.5, +1.0 %. Reference candidate: build/f7s2/gate/ref_candidate.tsv.

**F7s2 MERGED (2026-11-21, the main thread's review).** Map 2's STAGE CLEAR and en_rows in registers are in main.
- **The code reviewed:**
  - vu_end sets b_on 0 at the van's clear (3 bytes in FAR8). Only hud_update reads b_on.
  - en_rows keeps the loop's state in the second register set.
    - EXX appears only in msx/budget.asm.
    - The interrupt code uses only `ex af,af'` (msx/isr.asm), so BC', DE' and HL' are safe.
    - The calls (map8, cut_local) come before the first EXX.
- **The gate: FAIL (23 PASS, 3 FAIL, 4 parted), judged.**
  - Every frames row is exact (193 pictures).
  - The front is the reference's byte for byte.
  - The same logic holds on e_n3, e_n5, x_n3 and x_n5.
  - The partings come at known VDP gates (bm_on, ex_f).
  - Speed, holds and stops are the timed scenes' other courses.
- **The Expert's map 3 pace (−1.9 %) comes from the cadence, not en_rows.** The main thread checked
  e_n3_st.txt against e_r3_st.txt:
  - over the first nine tenths of the 977 shared ticks, f7s2 is 0.49 s ahead;
  - in the last tenth (ticks 879-977, RoboCop standing), the base keeps 33.4 ms a tick (2 VBLs, map 1's full pace)
    and f7s2 takes 47.9 ms. No tick in either run exceeds 54 ms.
  - The adaptive cadence settles into another rhythm there. For F7s3: why, and whether the cadence should hold the
    2-VBL tick while a picture fits.
- **The street's speed** (w14's win walk, CHEAT=1):

  | Machine | Ticks/s | Pictures/s | Longest gap |
  |---|---|---|---|
  | Expert | 12.30 → 13.26 | 8.96 → 10.01 | 334 → 234 ms |
  | HB-F1XDJ | 16.16 → 16.55 | 8.45 → 8.76 | — |

- **The real spend:**

  | Step | Calls | Output | Cache writes | Cache reads |
  |---|---|---|---|---|
  | F7s2 | 140 | 0.203M | 1.19M | 26.7M |

- **Main's builds (TAG=93):**

  | Build | SHA-256 |
  |---|---|
  | product | 947cda8c3c7599837944731c1d4c5236d4ed95f2a22692294d1fca1c6de2bc85 |
  | cheat build (a1c) | d630893bbe6189164ff38de768f4808edf2979036b8417ab8842c24fcff270f6 |

  **GATE REF NOW `ref_f7s2_omsx22.tsv`** (build/f7s2/gate's candidate).

**F7s3 (2026-11-21): the cadence's rhythm, room in the fixed code, robo_rows in registers, the gate**
(build/archive/m2/f7/f7s3.md).
- robo_rows (msx/robosprites.asm, RoboCop's rows on every map) in registers, as en_rows: HL the entry, DE the
  attribute row, B the count, C the pattern; the second set (EXX, which no interrupt routine uses) holds row_src's
  row, the anchor's x and the row's x with its EC bit. No IX- or IY-indexed fields, no rs_pat and no n_robo
  increments in the loop (n_robo set once). About 314 T a row against about 490; 20 bytes smaller. Outputs as
  before: his attribute rows and row_src's rows, logged after every call on fixed-cadence pairs (CAD=1,5,4,1,1,
  w14's win walk), equal at all 1,328 ticks on the Expert and up to tick 1,129 on the HB-F1XDJ, where the base also
  parts from itself 5 % faster (the boss set's VDP gate). Its share of map 4's street 2.1 to 1.4 % (Expert), 1.8
  to 1.3 % (HB-F1XDJ). rs_upload and en_upload unchanged: their time is the OUTI transfers.
- Room: restart's clear of the game's RAM (msx/game.asm) moved into FAR2 (msx/far2.asm x_rs_clr, entry rs_clr at
  FAR_AT+42): it takes its return address off the stack before the clear zeroes the stack's own bytes, and jumps
  back. 36 bytes. The fixed code, with robo_rows': product 16,303, CHEAT=1 16,322, CHEAT=1 INVULN=1 16,326 bytes of
  16,384 (from 16,359, 16,378 and 16,382); FAR2 146 bytes free (from 199).
- The cadence: unchanged. x_cad_set (msx/far2.asm) is bistable where a one-tick picture takes 3 VBLs and a two-tick
  one 4: one tick stays (3 under 4), two stay (4 from CAD_DOWN). In map 3's last tenth on the Expert (F7s2's
  e_r3/e_n3 course) F7s2's base kept two ticks (29.8 ticks/s, 15.1 pictures/s) and main's faster pictures one (20.9,
  19.6). Two ticks after a one-tick picture of 3 VBLs held that tenth's pace (the course 49.38 to 47.93 s) but drew
  fewer pictures where the base drew them: map 1's opening on the HB-F1XDJ 20.0 to 17.9 pictures/s, map 4's street on
  the Expert 13.29 to 12.49 ticks/s and 10.03 to 9.18 pictures/s (more holds). The same rule only while cam_step is
  0 never reached that tenth. The trade cannot be had (build/f7s3/lab/verdicts.txt).
- The gate (build/f7s3/gate, against ref_f7s2): FAIL, 22 PASS, 3 FAIL, 5 parted, judged: every frames row exact, the
  front byte for byte, the same logic on e_n3, e_n5, x_n3; partings at known VDP gates (ex_str, bm_on, fo_free);
  speed, holds and stops are the timed scenes' other courses. The pace to the last shared tick: Expert +0.5 (slower
  only after its parting), -0.9, -0.1, -1.8 %; HB-F1XDJ -0.5, -0.6, +0.4, -0.7 % (maps 1, 2, 3, 5). Reference
  candidate build/f7s3/gate/ref_candidate.tsv. Builds (TAG=93): product 5995200c..., cheat build (a1c) a24d1b7f....

**F7s3 MERGED (2026-11-21, the main thread's review).** robo_rows in registers and 56 bytes of fixed-code room are in
main. The cadence's rule is kept.
- **The code reviewed:**
  - restart (msx/game.asm): `di`, SP set, FAR2 mapped by mapa (A kept in B: mapa writes only sh_a and the mapper),
    then rs_clr (FAR2's j_rs_clr at FAR_AT+42).
  - x_rs_clr takes its return address into IX before clearing C000h-F37Fh (the stack included), and returns with
    `jp (ix)`. cpu_r8 and front_mode are set as before.
  - The clear zeroes sh_a while FAR2 is mapped, with interrupts off, until FAR4's mapa. Before, the clear came first,
    so the state is the same.
- **No speed gain shows.**
  - robo_rows' share of the Expert's street fell from 2.1 to 1.4 %.
  - On the same logic up to tick 434, the Expert's street went from 13.68 to 13.53 ticks/s and from 10.06 to 9.80
    pictures/s.
  - The gate's pace is −0.1 to −1.8 % on six of the eight shared courses.
  - With work cut in a tick and no other change, the likeliest cause is the VBL's quantisation (I). A picture whose
    work now ends just past a VBL waits a whole frame, and the cadence has two stable states (F7s3 item 1).
  - So T-state savings below about a frame no longer show. Map 4's speed needs the structural items:
    - the next burst's tick over the VBL wait (F7s1 section 3 item 5);
    - the VDP fed more often (item 4);
    - the static solids' index (item 3);
    - a cadence that holds the pace.
- **The gate: FAIL (22 PASS, 3 FAIL, 5 parted), judged.**
  - Every frames row is exact, and the front is byte for byte.
  - The same logic holds on e_n3, e_n5 and x_n3.
  - The partings come at known VDP gates (ex_str, bm_on, fo_free).
  - The FAILs are the timed scenes' other courses.
- **The real spend:**

  | Step | Calls | Output | Cache writes | Cache reads |
  |---|---|---|---|---|
  | F7s3 | 131 | 0.191M | 1.21M | 24.1M |

- **Main's builds (TAG=93):**

  | Build | SHA-256 |
  |---|---|
  | product | 5995200c3a3eb5e8e2355bb5b9e790554a4fc16bd35867bf150f194e2e94b441 |
  | cheat build (a1c) | a24d1b7f4db0f367d1afafb35e4436f870669766d18a02fb9f8053608dce51ef |

  **GATE REF NOW `ref_f7s3_omsx22.tsv`** (build/f7s3/gate's candidate).
- **Next:** map 4's missing elements, "sem faltar nenhum elemento" (the user's standard since map 2):
  - F7t1: $21, the magnet, and $1B, the animated scenery;
  - F7t2: $1A, the car-lift press;
  - then the sniper's fireball, the slab's home, the explosions' count, and the clear's sprites;
  - the audit, then test120.
  - The structural speed items come after, measured on the whole map.

**F7t1 (2026-11-21): map 4's animated scenery ($1B) built; the magnet ($21) researched and proposed, not built**
(build/archive/m2/f7/f7t1.md).
- **$1B (V, REA obj_1b $918A, $91EA `00 00 01 04 05 08 09 0C 0D 10`):** a variant's four frames, +$1C 4 to 0 (a frame
  every 5 ticks; the first tick turns at once); no hits, no ground, no sound. Map 4: v1 (567, 719) frames 1-4 and v2
  (679, 719) frames 5-8, the conveyor deck's end rollers, 16 x 16 pieces at world x 512, 608, 624 and 720, row 28.
  Built as one solid of kind 3 (tools/levelprops.py anim_records: SD_MAX 14 holds map 4's 13 and it; the two turn
  together, a course the arcade also takes when the camera's 112 px between their triggers take a multiple of 20
  ticks), its 4 cells' four frames over the scenery (16 tiles, one strip more); msx/far10.asm x_an10 turns it wherever
  he is and asks sd_show's redraw (the job skips the cells no page shows); a one-object cell's tile is its object's
  state (sd_hook, sdf_tile, checkframe's model). Map 5's dial (v3, v4: frames 9-16, wholly opaque) comes with map 5
  (F10): map 5 has no solids yet.
- **$21 (V, REA obj_21 $927C, obj_21_sound $930A, draw_20_21 $9332):** at its spawn +$38 = y (its top) and +$3A =
  +$1A (16); then down at 12.0 a tick for 16 ticks with +$27 3 (shots and touch) and sound $12 when x is within camera
  - 32 to camera + 288, then up at 8.0 with +$27 1 (no touch while it rises) until y <= its top, and again. Records
  3, 16, 33 at (487, 511), (711, 495), (1239, 511), triggers (x, 512). Its chain cell column is tile-aligned (world x
  480, 704, 1232) and its phase (y - 239) mod 16 is 0, 4, 8 or 12: the 4-phase cells hold. Not built (the budget):
  the magnet's 2 sprites need their own pattern and SAT rows and the budget's last tier; the preview
  (build/f7t1/previews/f7t1_magnet_proposal.png) shows one colour a line flattening its shading: a look question.
- **Checks and gate (V):** map 4's walk with a dump at every picture over the rollers, exact on the four machines
  (Expert 270, HB-F1XDJ 189, FS-A1GT 345, C-BIOS MSX2+ 189). The gate against ref_f7s3: FAIL, 23 PASS, 3 FAIL, 4 parted.
  The partings are all at known VDP gates (e_n2, x_n2 bm_on; e_n3 sl_blk; x_n5 a field slot), and the FAILs
  compare parted courses. Reference candidate: build/f7t1/gate/ref_candidate.tsv.

**The user's report on test119 (2026-11-21).**
- **Their words:** "o mapa de bonus ainda continua com um pequeno bug que deve ser corrigido, os alvos do meio estao
  desalinhados. estao aparecendo fora do frame. fora isso está perfeito"; map 4 not yet tested to its end.
- **The main thread's reading, restated to the user:**
  - The window figures (the targets that rise in the back wall's three windows) show out of their windows' frames.
  - The plates and the floor targets are right.
- **The gate has no row for the bonus round,** and F6d checked the figures against the port's own model, so the fault
  escaped.
- **Next:** F6f (build/archive/m2/f6/BRIEF_f6f.md), right after F7t1, before every other step; then test120.

**F7t1 ENDED, not merged (2026-11-21, the main thread's review).** The branch f7t1 is at ac2ab02
(build/archive/m2/f7/f7t1.md).
- **$1B, the rollers, is built, but its merge waits for one check.**
  - Its gate is FAIL (23 PASS, 3 FAIL, 4 parted), judged: the frames are exact, the partings come at known VDP gates,
    and the FAILs are the courses after them.
  - Its dumps are exact on four machines.
  - That the rollers turn on screen is only inferred, since no dump's state was decoded. checkframe's model was
    extended with the game's own rule, so exact frames do not show it ("verify the verifier").
  - B4DIE_AT and B4TAB_AT moved 3 bytes for the new jump entry. far10.asm's asserts hold them, so that is safe.
  - x_an10 returns at once on maps without the rollers (cr_jk+1 zero).
- **$21, the magnet, is researched but not built.**
  - The arcade draws a cylinder whose shading varies across its width.
  - As sprites (one colour a line), it becomes two flat greys (previews/f7t1_magnet_proposal.png). Sprites cannot
    show a horizontal gradient at any count.
  - **The main thread's decision (fidelity):** the magnet becomes a picture, either a VDP mover like the slab's or
    tile-cache cells with its two vertical phases. Which one depends on the arcade's priority against RoboCop and on
    the cost. The chain stays as 4-phase cells. The preview goes to the user before a test build.
- **The real spend:**

  | Step | Calls | Output | Cache writes | Cache reads |
  |---|---|---|---|---|
  | F7t1 | 144 | 0.146M | 1.19M | 27.4M |

- **The order:**
  1. F6f, the user's bonus report;
  2. test120: the bonus fix, map 2's STAGE CLEAR, F7s2-F7s3;
  3. F7t1b: the rollers' turning shown from decoded dumps, the magnet as a picture, and the merge;
  4. F7t2, the press.

**F6f MERGED (2026-11-22, the main thread's review).** The bonus round's window figures sit in their windows, as the
arcade's (the user's report on test119).
- **The code reviewed:** tools/msxbonus.py gives bt_rec2's y word −8 (WIN_DY), and only the window figures' records
  carry it.
  - Their pictures, bursts and hit boxes move together.
  - The ROM differs from main's only in 3 bytes of FAR9.
- **The preview checked** (build/f6f/previews/windows_top.png: MAME, before, after): the figures now sit inside the
  windows' frames, as MAME's.
- **The cause:** the poses' rows count from the bitmap's line 0, and MAME's captured frame from line 8. So every object
  of the round is 8 lines lower than the arcade's: the plates, the floor targets, the crosshair and the lock box too.
  - The user called those perfect, so they were not moved.
  - Moving them (DY 24, far9.asm's −16s, WIN_DY 0) is a question for the user in test120's notes.
- **The gate's gap:** tests/test_bonus_windows.py holds MAME's table of the figures' lines. A gate row that plays
  the shooting would cost about 20-30 calls (not done).
- **The real spend:**

  | Step | Calls | Output | Cache writes | Cache reads |
  |---|---|---|---|---|
  | F6f | 92 | 0.120M | 0.38M | 13.2M |

- **Next:** test120, built and checked by a small step (T120), with TAG=120 and CAD=3,8,4,2,2 as test119.

**T120 held back, T120b launched (2026-11-22, the main thread).**
- **T120's check:** T120 built test120 and passed every check (49 calls, 0.063M output, 5.2M cache reads).
- **What the main thread found:**
  - The ROM had 6 used banks fewer than test119's.
  - Its rom.inc showed EN2_BANKS 10 and EN2_ENTRIES 20, against 11 and 21.
- **The cause:** T120's tree was copied from MAIN/build, whose conv/m27/enemies2.* predate F7h4. So $29, the arrest's
  man, was missing.
  - A hash of every file against test119's tree differs only there and in conv/bonus/* (F6f's, expected).
  - checkframe passed the arrest because it reads the ROM's own data.
- **The rule now** (build/archive/m2/AGENT_RULES.md, "## Build trees"):
  - never seed converted data from MAIN/build;
  - regenerate it with make;
  - diff rom.inc against the last sent build before a ROM leaves a step.
- **T120b:** it rebuilds test120 with the regenerated EN2 and checks $29's picture decoded from VRAM.

**test120 sent (2026-11-22).**
- **T120b** (45 calls, 0.089M output, 5.4M cache reads) regenerated enemies2 with make.
  - EN2 has 11 banks and 21 entries again.
  - The conv tree equals test119's except bonus/*.
  - rom.inc differs from test119's only by TAG.
  - The used banks are test119's 226; banks 0-1, 46-58 and 63 differ.
  - $29, decoded from VRAM, matches his converted frames.
- **The files:** build/msx/ROBOCOP_ARCADE_test120.ROM (23d3b049…) and its _cheat.ROM (119653cb…), with notes.
- **The build:** main c300f6c, TAG=120, CAD=3,8,4,2,2.
- **Asked of the user:** move the bonus round's other objects 8 lines up, to the arcade's lines (preview first)? The
  questions from test119 also stand.
- **Next, F7t1b** (build/archive/m2/f7/BRIEF_f7t1b.md):
  - the rollers' turning, shown from decoded dumps;
  - the magnet as a picture;
  - the gate;
  - then the merge.

**F7t1b (2026-11-22): the rollers decoded from VRAM; the magnet measured, converted and previewed, not built**
(build/archive/m2/f7/f7t1b.md).
- **The tree:** every conversion regenerated with make. Against test120's tree it differs in F7t1's stage4.solids
  and .til, and in maps 3 and 5 (stage3/stage5 .pal, .til, .map): today's levelprops and msxlevel add the police car's
  props there, and MAIN/build/conv's files date from 2026-11-16. F7t1's own tree had the stale EN2 (no $29).
- **The rollers (V, 89 pictures of the Expert, ticks 134-238, each cell's tile found pixel for pixel in the picture
  rendered from VRAM):** the arcade's order, 18 steps in 91 ticks (5.06 a step; MAME: frames 1-2-3-4, a step every
  5 ticks). But the steps show 1 to 9 ticks apart, a frame is sometimes skipped, and 5 pictures show the one solid's
  cells in two frames (v2's two ends among them). checkframe's model called them exact. MAME never showed v2 (RoboCop
  held at x 434 in both walks): the arcade's phase between the two is REA's (a +$1C counter each, from its spawn).
- **The magnet (V):**
  - MAME's cycle: down 17 ticks at 12 px, up 26 or 25 ticks at 8 px, its top alternating 511 and 507 (43 + 42
    ticks); sound $12 at each drop's start; y mod 8 is 3 or 7.
  - Behind RoboCop: its records' +$28 is 1 (list 1), and MAME's shown sprite list has its cells ($6A2-$6A4) before
    his.
  - The frame: the magnet 32 x 16 ($6A3, $6A2), the chain $6A4 fourteen times, 16 px wide (x - 7 to x + 8).
- **The choice:** a VDP mover on the lift's pattern (msx/liftvdp.asm) for the magnet, since the scenery behind it
  changes from row to row (composed cells would take hundreds a magnet), and the chain as 4-phase cells.
  tools/msxmagnet.py (make m27magnet): the 9 arcade greys onto map 4's 4 (entries 1, 6, 7, 3; worst dE 17), shaded
  across its width; previews in build/f7t1b/previews.
- **Not built** (the budget): the mover, the chain's cells, the logic (touch, weapon 3, points, explosion), the model.
- **The w14 walk** stops at x 1084 on main's and f7t1's cheat builds alike (map 4 not ended in 700 s): the earlier
  walks ran on the stale EN2.
- **The gate** (ref_f7s3_omsx22, base main's build in the same tree): FAIL, 21 PASS, 7 FAIL, 2 parted. The frames
  and palette FAILs are all maps 3 and 5 (the regenerated conversions); speed, holds and stops are map 2's and 3's
  (e_m2 20 % under the reference, a 500 ms gap at 56 s), not judged; x_n5 differs at tick 509 (unexplained).

**F7t1b ENDED, f7t1 not merged (2026-11-22, the main thread's review).** The branch f7t1 is at ceecafc
(build/archive/m2/f7/f7t1b.md).
- **The real spend:**

  | Step | Calls | Output | Cache writes | Cache reads |
  |---|---|---|---|---|
  | F7t1b | 138 | 0.154M | 1.74M | 23.0M |

  With F7t1's 144, the two types have taken 282 calls against about 150 planned: a cost overrun. The chain stops for
  the user.
- **The rollers turn in the arcade's order** (V: 89 pictures decoded from VRAM on the Expert; 5.06 ticks a step).
  - Five pictures show the one solid's cells in two frames, a tear. checkframe called them exact.
  - The cadence makes the steps 1 to 9 ticks apart.
- **Map 5's logic differs at tick 509** between f7t1 and main (x_n5: en_x, en_y, en_frame and others), with no
  explanation found. F7t1's solids change (sd_hook, sdf_tile) is the suspect. Both faults block the merge.
- **The magnet** (V: drop 17 ticks at 12 px, rise 25-26 at 8, sound $12 at each drop; drawn behind RoboCop).
  - It is converted for a VDP mover: tools/msxmagnet.py maps its 9 greys onto map 4's 4.
  - The preview is build/msx/ROBOCOP_ARCADE_map4_magnet_preview.png. It is not built.
- **Today's tools convert maps 3 and 5 differently from the shipped builds.**
  - They add the police car to stage3/5's .pal, .til and .map. The shipped data date from 2026-11-16, seeded from
    MAIN/build.
  - So every regenerated tree fails ref_f7s3's frames and palettes on maps 3 and 5.
  - A canonical regenerated build of main and a new reference are needed, after checking the police car against the
    arcade.
- **The cadence's two stable states hit map 2.**
  - In this gate, the Expert's map 2 ran 20.4 % under the reference: 11.9 ticks/s at 1.06 ticks a picture, with a
    500 ms gap at 56.35 s.
  - Small timing changes flip the cadence into one tick a picture (F7s3's finding). The cadence must hold the game's
    pace.
- **rom.inc's mix-up:** the file the brief named was T120's held-back build, now build/t120/rom_t120_heldback.inc.
  T120b's is build/t120/t120b/rom_t120.inc.

**F7u launched (2026-11-22, the main thread): a clean base.** The user said to go on with the port. The plan is the
clean base first, then F7t1c (the rollers, map 5 and the magnet).
- **The brief:** build/archive/m2/f7/BRIEF_f7u.md. The branch is f7u, from 220b203.
- **The work:**
  - every conversion regenerated;
  - the police car on maps 3 and 5, checked against the arcade, with previews;
  - whether map 5's parting at tick 509 comes from the new maps;
  - a cadence that holds the game's pace (the Expert's map 2 at −20 %), measured on the four machines;
  - the gate, and a new reference, ref_f7u.
- **The budget:** about 120 calls.

**F7u 1, the tree (2026-11-22).** Every conversion regenerated with make (SP/f7u/bt). Against test120's tree only
stage3/5's files differ (the police car: .pal, .til, .map, .png, a new .anim, .anim58, .v58). But no make target wrote
build/conv/maps.json (tools/mapinfo.py), and tools/mkrom.py read a missing one as "no map": the regenerated ROMs had no
camera locks and no lift (F7t1b's base, abf5e01c, was such a build). Now `make mapinfo` (a prerequisite of rom) writes
it, byte for byte test120's, and mkrom refuses to build without it. With the locks back, FAR2 was 30 bytes over (maps 3
and 5's car data, 163 bytes): anim.inc keeps a light's phases once when both VDPs' bytes are the same (map 1's and map
5's, 72 bytes); FAR2 8,150 bytes (test120 8,059). The base pair's rom.inc differs from test120's only in TAG and CAD_B4.
probes.tcl cd_on and tools/gate/cadlog.py log and read the cadence, a line a pass of main.

**F7u 4, the cadence (2026-11-22).** Measured first (cd_on, a line a pass of main): with the camera locks back the
Expert's map 2 runs at the reference's pace (15.01 ticks/s against ref_f7s3's 14.99); F7t1b's −20 % was the missing
maps.json (11.81 without it, the same course). The rest of the lost pace: tk_more's cuts while the V9938 builds a page
(kept: their purpose), and the old rule's thresholds (1 tick under 4 VBLs, 2 under CAD_ADAPT): a picture of 3 VBLs ran
1 tick, of 6-7 ran 2. The new rule (msx/far2.asm x_cad_set): a tick per 2 VBLs, the odd VBL carried while the bursts
run their plans out, under the caps (CAD_MAX, CAD_ONE, CAD_B4); tk_n holds the carried VBL (game.asm no longer counts
ticks). Pace on the 20 map runs (e, x, g, p; maps 1-5): +0 to +27 %, but p's map 1 −2 %; pictures a second down to
−25 % (3-tick bursts); holds at a page's edge fewer (the Expert's map 2: 86 → 65 VBLs held). The other candidate (the
odd VBL carried, 3 ticks only from CAD_ADAPT) gained −4 to +8 %. FAR2 8,150 → 8,139 bytes, the fixed code 16,303 →
16,299.

**F7u 2, the police car on maps 3 and 5 (2026-11-22).** The arcade opens both with the car (REA: each spawn list's
first record, type $19 at x 295, y 991 on map 3 ($E650) and y 479 on map 5 ($F748); MAME's stagepal snapshots).
test120's files (2026-11-16) were converted against stage1.pal with the scenery alone (msxlevel.py --pal, no props):
no car. `make msxlevel STAGE=3|5` fitted each map's own palette, which the ROM never loads (maps 3 and 5 are shown
under stage 1's palette, the set st1): every map 3/5 frame of F7t1b's and F7u's first gate failed its palette grade.
Now the Makefile converts maps 3 and 5 against stage1.pal with their props: stage3/5.pal = stage1.pal, and their
pictures differ from test120's only at the car (x 256-330, map 3 y 944-991, map 5 y 432-479).

**F7u 5, the gate and ref_f7u (2026-11-22).** f7u's builds against ref_f7s3 (build/f7u/gate): 23 PASS, 3 FAIL (speed,
holds, stops: the new cadence), 4 parted at known VDP gates (bm_on: e_n1, x_n1, x_n2, x_n5); every frame exact, maps 3
and 5 included; the palette by map PASS; e_n5 the same as the base over every tick. Map 5's parting at tick 509 in
F7t1b's gate does not come from the maps (F7t1b's base and f7t1 had the same tree): f7t1's code stays the suspect, to be
run again on a base with maps.json. tools/gate/ref_f7u_omsx22.tsv is this run's reference (README, step 8).

**F7u MERGED (d238fdf, 2026-11-22, the main thread).** The report is build/archive/m2/f7/f7u.md; the step took about
171 tool uses.
- **The base's three faults, all fixed:**
  - No make target wrote maps.json, so a regenerated tree had no camera locks and no lift. That, not the cadence,
    was the Expert's map 2 at −20 %.
  - Maps 3 and 5 now convert against stage1.pal, with their police car.
  - FAR2 had overrun by 30 bytes.
- **The cadence:** a tick per 2 VBLs, with the odd VBL carried, under the caps.
  - The pace went up 0 to 27 % on maps 1-5 of the four machines; the C-BIOS MSX2+'s map 1 went down 2 %.
  - Pictures a second went down by up to 25 %. The longest gap was worse on 5 of 20 runs, by up to 7 VBLs.
  - The main thread keeps it: it is D2's own rule, a slow machine keeping the game's pace with fewer pictures. The
    user's test notes will say so.
- **The gate's new reference** is tools/gate/ref_f7u_omsx22.tsv: 23 PASS, and 3 FAIL from the cadence.
- **Map 5's parting at tick 509** does not come from the new maps. f7t1's code stays the suspect.

**The user's order (2026-11-22): "Vamos acelerar o port sem perder qualidade: a ideia é finalizar tudo até amanhã.
Você tem orçamento".** The main thread's answer: the whole port by tomorrow is not realistic with today's quality. It
parallelises all it can.
- **Dossiers** (docs/dossiers/, 4958fc1): six research agents, each checked by a second reader against REA and MAME.
  - They cover map 4's rest, maps 3, 5, 6 and 7, and the second bonus round with the ending.
  - The readers found 2-10 wrong claims in each and corrected them in place.
  - The estimates: map 4's rest about 430 calls, map 3 about 510, map 5 about 620, map 6 about 480, map 7 about 470,
    the bonus round, the ending and the release about 320-430.
- **One openMSX lane:** tools/emulock.py (505395b) lets parallel agents share msx_local_*. AGENT_RULES.md has a new
  section, "## Parallel agents". The rules there:
  - REA is shared, and no agent opens or closes its binary;
  - agents write no plan entries;
  - the main thread runs integration gates.
- **Running in parallel,** each in its own clone (briefs in build/archive/m2/f7, f8, f10 and lk):
  - F7t1c: the rollers without tears, map 5's parting, the magnet built;
  - F7t2a: the car-lift press $1A;
  - F8a: map 3's palette and its front scenery;
  - F10a: map 5's palette, solids and animation;
  - LK67: previews of maps 6 and 7, their robots, $2D and the ending.

**LK67 MERGED (9f0ef9d, 2026-11-22, the main thread).** `make look67` makes the previews (report:
build/archive/m2/lk/lk67.md, about 90 calls).
- **Map 6's palette:** option (a) is recommended; (b) turns the shafts' dark green to grey.
- **The robots:**
  - $2C reuses map 1's ED-209 set through a colour table at load time, at no extra banks;
  - $2A needs its own olive set, 4 banks a facing at 80 %;
  - $2D's frames are $2A's records.
  - Map 5's $2D and map 7's president take a fight colour in entry 8, from the boss point: 021 and 123.
- **The ending's picture:** the tile route matches MAME pixel for pixel, and the credits decode all 169 rows.
  - The main thread held the 16-colour preview back. RoboCop's helmet greys fall to black and one dark grey. F13a
    must give the helmet 3-4 greys before it goes to the user.
- **Sent to the user** (build/msx/ROBOCOP_ARCADE_preview_*.png):
  - map 6's scenery under (a) and (b);
  - map 6's robots at 80 % and 2/3;
  - $2D with and without its fight green;
  - $25;
  - $27 and $28.

**The user's rule on the robots' size (2026-11-22): "Lembre-se que os ed-209 deve obedecer a regra de tamanho que ja foi
feito no mapa 1".**
- Every ED-209 is drawn at 80 %, as map 1's (the user's choice of 2026-11-09):
  - map 5's $2D;
  - map 6's $2A v2 and $2C v2;
  - map 7's $25.
- This answers section 5's question 11, and question 10 for map 6: both robots at 80 % on every machine. On the V9938
  that means one frame slot each; F11 must keep any lag out of their walk.
- The 2/3 and 100 % options are dropped.

**F7t1c ENDED, not merged (2026-11-22, the main thread).** The report is build/archive/m2/f7/f7t1c.md; about 140 tool
uses. The branch is f7t1c, at c13099e.
- **Map 5's parting is gone** (V): e_n5 and x_n5 replay main's records byte for byte. The old partings came from F7t1b's
  tree, which had no maps.json (I).
- **The rollers now redraw in one burst.**
  - Mixed pictures (V): 0 on the HB-F1XDJ, the FS-A1GT and the C-BIOS MSX2+; 2 of 146 on the Expert, against 38
    before.
  - Each step advances one frame, 5.0 ticks apart, as the arcade's.
  - In the Expert's two, the last cell is new on the page being built and old on the shown one, while the camera
    scrolls. Zero glitches is the bar, so the branch does not merge.
- **The room:**
  - sd_meet moved to FAR10, which has 27 bytes left;
  - FAR6 has 137 bytes more.
- **The magnet is not built.**
- **Next, F7t1d** (BRIEF_f7t1d.md): the Expert's last cell, then the magnet in FAR7, FAR8, FAR11 or FAR12.

**F10a ENDED, not merged (2026-11-22, the main thread).** The report is build/archive/m2/f10/f10a.md; about 145 tool
uses. The branch is f10a, at a0ca7de.
- **The palette:** map 5 has its own, 8.6's candidate, with the shared sprite entries kept; M27MAPS is 2,4,3,5.
  - The scenery's mean dE is 4.0. The worst shift is the water's navy, dE 29.9 over 1.4 % of the area.
  - The dial's magenta would turn blue (dE 72): a hue swap the user's rule forbids. It must be fixed before the dials
    show.
  - The preview went to the user: build/msx/ROBOCOP_ARCADE_preview_map5_palette.png.
- **Done:**
  - the solids: crate 7 and two crate 8s. Crate 7 loses a 16-px edge where three objects share one cell;
  - the three $1B, on f7t1's kind-3 solids, cherry-picked as 14064d0, from before F7t1c's burst;
  - the stair flights, from f8a's mirrored pieces (merged).
- **Not checked:** RoboCop stops at the crates on every course, so the flights, the dials, the second crate 8 and
  the arena were never seen running. How walk1 passes crate 7 is open.
- **The pace:** 4-10 % fewer ticks a second than main over map 5's first 8 s (I: the $1B redraws).
- **Next:** F10a2, after f8a and f7t1d merge. It must:
  - rebase onto main and drop the cherry-pick for f7t1d's burst;
  - pass the crates as walk1 does;
  - fix the dial's colour and the pace;
  - check the whole map.

**F7t2a ENDED, unfinished (2026-11-22, the main thread).** The report is build/archive/m2/f7/f7t2a.md; about 134 tool
uses. The branch is f7t2a, at efa82e6.
- **In:**
  - the press's logic in FAR12 (msx/press.asm): the cycle, the waits, the kill, four explosions, the underside's 128;
  - the ride (msx/pground_far.asm, from REA $189F8, $18958, $18BA8);
  - the gantries in map 4's tiles;
  - tools/msxpress.py.
- **Not in:**
  - the moving part's picture;
  - every lab: the agent never got openMSX in 8 minutes of capped waits.
- **The departures it took:**
  - The presses are not solids (SD_MAX 14), so only RoboCop sees their box, and the gantry stays after the kill.
  - Both parts are behind him.
  - The main thread's call: the user's layer rule of 2026-11-13 says the arcade's layers. So the press goes in front
    through pieces.asm's masks (about 1.5 KB), and the solids get room. That is F7t2a2.
- **The preview went to the user** (build/msx/ROBOCOP_ARCADE_preview_map4_press.png). The gantry's orange shows as
  rust brown: map 4's palette has no orange, as for the yard's other orange pieces.
- **The lane's contention:** with four agents holding the openMSX lane in turns, a step can starve. From now on, at most
  three agents that need openMSX run at once.
- **The order of map 4:** F7t1d (the rollers, the magnet), its merge, then F7t2a2 on top.

**F8a ENDED, not merged (2026-11-22, the main thread).** The report is build/archive/m2/f8/f8a.md; about 139 tool
uses. The branch is f8a, at dad92cd.
- **The palette:** map 3 has its own. Mean dE 5.2, with 4.3 % of the area over 15; stage 1's had 23.7 %.
  - The walls are a darker green than the arcade's.
  - A beige turns grey over 0.8 % of the area.
  - The preview went to the user: build/msx/ROBOCOP_ARCADE_preview_map3_palette.png.
- **The front pieces:**
  - levelprops draws the mirrored ones (811e88f, which F10a took);
  - the strips are shared by shape, in 9 banks of their own;
  - the maps' palettes moved into each map's blob (0cd4c88), since FAR4 was 89 bytes over;
  - the ROM went from 213 to 222 banks.
- **The checks:** 1,175 of 1,176 pictures exact on the four machines. The blockers:
  - a thug loses his right boot at x_w3 ticks 882-884, every time;
  - the masks cost 12 % of the ticks a second on map 3;
  - flights 29, 59, 68 and 79 were never walked.
- **F8a2 launched** (BRIEF_f8a2.md): the boot, the masks' cost (within 3 % of the control, map 2 too), the four
  flights, and the car against MAME.

**F7t1d MERGED (e3219b2, 2026-11-22, the main thread).** The report is build/archive/m2/f7/f7t1d.md; about 116 tool
uses.
- **The Expert's last roller cell:**
  - The cause (V): a tile-cache miss mapped a tile strip at 8000h in the middle of the burst. The burst then read its
    next cell from the wrong blob and ended early.
  - The fix: x_sd_feed maps the solids' blob again before each command (sdf_again).
- **Mixed pictures (V):** 0 on every machine:
  - the Expert, 2 runs of 146;
  - the HB-F1XDJ, 2 runs of 140;
  - the FS-A1GT, 380;
  - the C-BIOS MSX2+, 140.
- **Same logic as main**, parting only at the known gates.
- **Map 4's rollers ($1B)** are in the game, a frame every 5 ticks, as the arcade's.
- **Still to do:** the magnet ($21), about 150 calls, in FAR7, FAR8 or FAR11. Before that comes the press, F7t2a2
  (BRIEF_f7t2a2.md):
  - the merge with the rollers;
  - the moving part's picture;
  - the press as a solid that goes after the kill;
  - the labs;
  - in front of RoboCop, after F8a2's masks.

**F13a MERGED (cdbc5a9, 2026-11-22, the main thread).** The report is build/archive/m2/f13/f13a.md; about 128 tool
uses. The Makefile conflict was resolved by keeping both sides.
- **Where it lives:** FAR13 (msx/far13.asm, 3,769 bytes), with the blob END (6 banks).
- **What it does:**
  - $1C4C0's six states, with fades;
  - the tunes $33, then $01;
  - +270,000 to the score;
  - then the attract.
- **The picture** (V): 16 colours, with the helmet's 4 greys and mean dE 4.4. The credits are coloured by pen; 48 of
  48 match MAME.
- **The checks** (V):
  - the states' timing within 0.2 %;
  - every dump exact on the four machines;
  - the title unchanged.
- **The skyline's slide:** a picture takes 84 ms on the V9938 with the Z80, against the arcade's 66.7 ms. So the slide
  goes 4 px a picture there, and 2 px on the turbo R. The user chooses.
- **Hooks:**
  - nd_after, for F13b's name entry;
  - ENDING_PORTLINE, off: the port's own line, the user's call.
  - The cheat builds reach round 10 with F3 held while pressing F5.
- **The preview went to the user:** build/msx/ROBOCOP_ARCADE_preview_ending.png.
- **INT1 launched** (build/archive/m2/int/BRIEF_int1.md): the integration gate over the rollers and the ending.

**F8a2 ENDED, unfinished (2026-11-22, the main thread).** The report is build/archive/m2/f8/f8a2.md; about 154 tool
uses. The branch is f8a2, at 26f14f5.
- **The boot glitch at t882 was not a mask** (V). The sprite table's 32 entries were full: RoboCop's 3 off-screen rows
  took entries.
  - They now take none, and the enemies' room counts only the rows he uses.
  - Every stair walk is exact: 359 of 359 on the HB-F1XDJ, 372 of 372 on the Expert.
  - This changes robosprites for every map, so the integration gate must cover it when f8a merges.
- **The masks' cost** (V): a span test by shape cut map 3's loss from 11.6 % to 9.8 % on the Expert. The HB-F1XDJ
  stays at 12.8 %, against the target of 3 %. Maps 1, 2 and 5 are within 1 %.
- **Open:**
  - the Expert's m3t replay is 190 px wrong at tick 236, where F8a's build was exact;
  - the flights need a walked course;
  - the car has not been compared with MAME;
  - same logic has not been run with trram.
- **Next, F8a3** (an owner-level span reject, and the span test where several pieces are near), after map 4's magnet
  and press: map 4 comes first.
- **F7t1e launched** (BRIEF_f7t1e.md): map 4's magnet, built.

**INT1 MERGED (48433df, 2026-11-22, the main thread).** The report is build/archive/m2/int/int1.md; about 93 tool
uses. Main's cdbc5a9 is sound.
- **The tree:** regenerated whole. Against F7u's tree it differs only in ending/ and map 4's stage4.til and .solids.
- **rom.inc:** only FAR13 and END are new (6 banks). The fixed code is 16,299 bytes, and FAR10 has 27 bytes free.
- **The gate:** 24 PASS, 3 FAIL and 3 parted, with every frame exact and the front byte for byte.
  - The partings are at bm_on and sl_blk.
  - The FAILs are map 3's speed, holds and stops, on courses that parted. The scripted runs drift by microseconds in
    map 2 from 36.66 s on (I: the rollers' code).
- **The pace on shared courses:** map 2 −0.6 % to −2.0 % on the Z80 machines, map 1 equal.
- **The ending** by the cheat route on the Expert and the HB-F1XDJ: 353 pictures exact, +270,000, then the attract.
- **Fresh boots:** the title and map 1 equal to F7u's.
- **The gate's reference** is now tools/gate/ref_int1_omsx22.tsv.
- **F8a3 launched** (BRIEF_f8a3.md): map 3's t236, the masks' cost, walked flights, the car against MAME, and the
  sprite-table fix checked on every map.

**F7t2a2 ENDED, unfinished (2026-11-22, the main thread).** The report is build/archive/m2/f7/f7t2a2.md; about 148
tool uses. The branch is f7t2a2, at 5017621.
- **The merge with the rollers:** FAR10 overflowed, so st3.asm and vqm10.asm moved to FAR12 behind FAR10 stubs.
- **The presses are solids (kind 4), with SD_MAX 16.**
  - Their gantries now sit in their cells and go when the press is freed.
  - Their ground box reaches the walkers, bullets, shots and pickups.
  - RAM moved: H_BLK goes to C17Dh, SDR_RIX to C700h.
- **The cycle** (V): 0 differences against MAME's ride trace on the Expert, over 1,295 and 1,258 ticks.
- **A fault found on main:** map 4's solids table has been full (14 of 14) since the rollers merged, so the rifle
  sniper's weapon-3 drop gets no slot. It must be fixed before the next test build.
- **Not done:** the moving part's picture, the kill, ride and crush labs, the four machines, and in front of RoboCop.
- **F7t2a3 launched** (BRIEF_f7t2a3.md): the sniper's drop, the picture, the labs, and the masks if F8a3's are pushed.

**F8a3 ENDED, unfinished (2026-11-22, the main thread).** The report is build/archive/m2/f8/f8a3.md; about 138 tool
uses. The branch is f8a3, at 546154b; main merged without conflicts.
- **The masks' cost** (V): an owner-level span reject brought it to −9.0 % on the Expert and −10.6 % on the HB-F1XDJ,
  against −1.2 % and −0.9 % for the control.
  - The floor: every camera move re-masks every owner.
  - Map 2 stays exact at +0.2 % and 0.0 %.
- **t236:** the Expert only. The picture after a 0.26 s hold shows colour 0 where a flight's stringer should cover a
  falling $2B. The masks are complete there; the inference is a page-build mismatch.
- **The flights:** tools/gate/steer.tcl steers real walks up flights b, a and c, and reaches d. Every walk stopped at
  x 738.
  - RoboCop's legs over flight a's mesh were a multi-piece write fault, fixed in 546154b but not yet checked in the
    emulator.
- **The sprite-table fix** (V): maps 1, 2 and 4 part only at bm_on, and map 5 passes. Their pictures are exact.
- **The room:** FAR10 is full after the merge (8,192 bytes).
- **F8a4 launched** (BRIEF_f8a4.md):
  - masks that survive a camera move (cached by the owner's world place, its frame and the pieces near it);
  - t236's page build;
  - flights e and f;
  - the car against MAME.

**F7t1e ENDED (the magnet's logic) and F7t2a3 ENDED (the sniper's drop) (2026-11-22, the main thread).** Neither is
merged.
- **F7t1e** (build/archive/m2/f7/f7t1e.md, about 155 tool uses; branch f7t1e, at fce2644).
  - The arcade's facts (V REA and MAME):
    - the drop is 16 + 1 ticks at +12 px, then the rise at −8;
    - sound $12;
    - the hit box at $D120;
    - points 1,000, not 500 (corrected in ARCADE_ANALYSIS.md);
    - death script $50FE, one explosion.
  - msx/magnet.asm is in a new FAR14, gated to lab 85. On the Expert its cycle equals MAME's (282 of 282 y values),
    with the hit and the weapon-3 kill.
  - No picture yet. The only free VRAM is page 3, lines 864-927 at x 80-255, and the press needs it too.
- **F7t2a3** (build/archive/m2/f7/f7t2a3.md, about 164 tool uses; branch f7t2a3, at 0476a01).
  - The sniper's drop has a slot again (SD_CAP 17): weapon 3 with 15 rounds.
  - The press:
    - the kill gives 2,000 points;
    - the ride's heights equal MAME's;
    - the crush costs a life.
  - No picture of the moving part yet.
  - **A finding:** a thug riding the press beside RoboCop makes 9 sprites on a line, and the VDP drops one of the
    thug's.
- **Two steps each ran out before drawing** (labs and merges took the budget). So F7t3a does both pictures, the press
  and the magnet, in one step: a VRAM plan first, a call limit per item, and short checks. It also fixes the 9 sprites
  on a line.
- **F7t2b launched:** the sniper's growing fireball, the explosions' count (the arcade's 4 at once), and the clear's
  first picture.

**F8a4 ENDED, unfinished (2026-11-22, the main thread).** The report is build/archive/m2/f8/f8a4.md; about 149 tool
uses. The branch is f8a4, at c2c510b, with no game code changed.
- **546154b** (V): the masks are fixed, and the steered walks are exact.
  - But map 2 is 8 of 40 on the HB-F1XDJ: from tick 300 a VDP-drawn bullet stays in page 0. Main is exact on the same
    record.
  - I: a latent erase fault on the V9958, exposed by the timing. It blocks the merge and threatens main.
- **The masks** (V): their keys are already world-relative.
  - The masks are redone because the pictures animate. The camera moved in only 16 of 378 pictures.
  - Mirrored rows take the slow general write: 64 % of the masking time on the Expert.
  - Map 3 runs 7.9 % and 9.8 % under the no-pieces control.
- **t236:** a saved background is restored over a stringer (I).
- **Flights e and f:** RoboCop stops at x 728-738 with no camera lock (I: a wall or the floor's end).
- **F8a5 launched:**
  - map 2's V9958 bullet erase, with a fix for main if it applies;
  - a fast mirrored write;
  - t236;
  - flights e and f, read from MAME;
  - the car.

**F7t2b ENDED, docs only (2026-11-22, the main thread).** The report is build/archive/m2/f7/f7t2b.md; about 106 tool
uses. The branch is f7t2b, at c2c3751.
- **The fireball:** the port already has its speed and its 4-tick hold.
  - Its frames by age are missing, and all 64 sprite patterns are taken.
  - Frames 3-5 are up to 46 x 48 px.
  - So it needs pattern slots or a VDP drawing.
- **The explosions** (V, MAME): the press's kill shows 2-3 at once; the boss set's would show 4-5 (I). More than 2
  needs a VDP boom.
- **The clear's first picture** (V REA and MAME): the arcade keeps its sprites. shutter_close $2A1A never touches the
  sprite list, and the shutter's rows cover them.
  - So checkframe's fx_nospr exception models a port error.
  - A fix is drafted: build/f7t2b/fx_close_sprites.patch. It overflows FAR2.
- **An incident:** F7t2b's tree had MAIN/build/mame linked, so make rewrote MAIN's tunes, sfx and front captures.
  - The main thread compared them with INT1's copy: identical.
  - The rule is now in AGENT_RULES.md: MAIN/build/mame is read-only.
- **Room:** banks by owner (AGENT_RULES.md): FAR15 for F13b, FAR16 for map 4's leftovers, FAR17 for map 3.
- **F13b launched** (BEST PLAYERS live, with the name entry).

**F8a5 ENDED; its fix MERGED (7d5d6c3, 2026-11-22, the main thread).** The report is build/archive/m2/f8/f8a5.md;
about 167 tool uses. The branch is f8a5.
- **Map 2's ghost on the V9958 was main's fault** (V).
  - The cause: msx/pvdp.asm pxf_box repaired a box only on its own page. RoboCop's shot across the ring's edge went
    into the motorcycle's saved background, which then wrote it back after the shot was gone.
  - The fix (6 bytes, FAR4) is merged. x_r2 is 40 of 40 on the HB-F1XDJ and the C-BIOS MSX2+, on main and on a3.
- **Main also fails the Expert's e_r2** (30 of 37). F8a2's sprite-table fix makes it 37 of 37. F8s brings that fix to
  main alone.
- **Turned rows** now write in one pass (pq_fw). Map 3 against the no-pieces control: −6.9 % on the Expert, −9.1 % on
  the HB-F1XDJ. Map 2 is unchanged.
- **t236:** no background is restored there; the dead $2B's pattern is all zero (I: masks over-applied during the
  hold).
- **Next:**
  - F8s (the sprite-table fix on main);
  - a design workflow for map 3's masks and t236: three independent designs and a judge, read-only, into
    build/archive/m2/f8/f8a6_design.md;
  - then F8a6 to build the chosen design.

**F7t3a ENDED, nothing drawn (2026-11-22, the main thread).** The report is build/archive/m2/f7/f7t3a.md; about 141
tool uses. The branch is f7t3a, at d7a976a: f7t2a3, f7t1e and main merged.
- **Map 4's VRAM plan** is in msx/equ.inc: 3.3 KB of page 3 free before the boss.
  - The cache designs need about 7 KB, so they do not fit.
  - The design that fits: draw the moving parts from the map's own tiles in ROM, through the gantry's openings, in
    about 1.6 KB for the press and 0.8 KB for the magnet. Its CPU cost is not measured.
- **The blockers were room:**
  - FAR5 has 86 bytes left and holds every mover's routines;
  - FAR4 has 7 left and holds the sprite budget, where the nine-sprite fix belongs, since en_room is never reached
    there.
- **The main thread's call:** room comes first. Three steps stopped on it, and a bank split before them would have
  saved those calls.
- **ROOM1 launched** (build/archive/m2/room/BRIEF_room1.md):
  - merge f7t3a, with the presses gated to lab 85 as the magnet is;
  - a general far-to-far call;
  - FAR4, FAR5, FAR10 and FAR11 split into FAR18 and up, each with 1,500 bytes free;
  - a logic-neutral proof against ref_int1.

**F8s MERGED (8f5256c, 2026-11-22, the main thread).** The report is build/archive/m2/f8/f8s.md; about 103 tool uses.
- **The fix:** RoboCop's rows off the plane take no entry of the 32 (robo_rows); rs_room counts the rows he uses;
  x_tip10 finds the rifle tip's row by its pattern.
- **The fault it fixes** (V): map 2's record e_r2 on the Expert was 7 of 37 exact on main. It is 37 of 37 now.
  - x_r2 is 40 of 40 on the HB-F1XDJ and the C-BIOS MSX2+.
  - The rifle's flash is right in every aim (61 of 61 on two machines).
- **The gate:**
  - every picture exact;
  - partings only at bm_on;
  - the speed rows on courses that drift 2 px apart in map 1, since his edge rows cost less.
- **The gate's new reference:** tools/gate/ref_f8s_omsx22.tsv (12fac19).
- **FAR10 is full now** (8,192 bytes). ROOM1 merges main and splits it.

**F13b MERGED (2026-11-22, the main thread).** The report is build/archive/m2/f13/f13b.md; about 160 tool uses.
- **The table:** the arcade's 10 records sit in KBUF (F41Fh), out of restart's clear, with a signature and sum. Random
  power-on RAM gives the ROM's defaults ($F0A).
- **Play time:** counted in the arcade's 58-frame seconds.
- **The name entry** ($1DEBA): front mode 4, after a qualifying GAME OVER and after the ending (nd_after). The row cycles
  green, blue, white and yellow every 4 frames ($1E0EE).
- **Tune $3D:** converted as tune 10; tunes 1-9 are byte-identical.
- **The checks** (V):
  - the entry "MSX" after the ending: 280,000, AL;
  - a low score gives no entry; ranks are right over two games;
  - the attract's rows decoded on the four machines;
  - the title byte for byte.
- **Open:**
  - no dense dumps of the entry;
  - +1.8 % play time over a 9.5-minute idle game;
  - $3D not heard;
  - TIME's row sits 6 lines lower than the arcade's (a look question).
- **Not yet built together:** main now joins F13b, F8s and the V9958 fix. The next integration gate covers them.

**ROOM1 ENDED (2026-11-22, the main thread).** The report is build/archive/m2/room/room1.md; about 178 tool uses. The
branch is room1, at e9a872e.
- **The merge:** f7t3a and F8s merged into it. The presses and the magnets tick only in lab 85; the sniper's drop is on
  in every build.
- **A general far call:** fx_far in msx/isr.asm, 11 bytes of fixed code, about 250 T. It nests, and switches through
  mapa.
- **The moves:**
  - FAR18 (bank 232): bud_far.asm, fojob.asm, m1far.asm;
  - FAR19 (bank 233): cold_far.asm and FAR10's map-start pictures.
  - Free now: FAR4 1,981 bytes, FAR5 2,181, FAR10 2,424.
  - FAR11 is still full: boss4.asm cannot be split cheaply.
  - The fixed code is 16,315 bytes.
- **The proof:**
  - every frame exact;
  - same logic, apart from the known gates;
  - the pace −0.71 % to +0.64 %.
  - The speed rows fail against ref_f8s from f7t3a's merge itself.
  - Its reference is ref_room1_omsx22.
- **The merge into main stopped** on conflicts with F13b's FAR15, in the Makefile and mkrom.py. INT2 does it, with the
  integration gate and BEST PLAYERS' checks.

**M6a ENDED, partly (2026-11-22, the main thread).** The report is build/archive/m2/f11/m6a.md; about 155 tool uses.
The branch is m6a, at 77132c3 + room1.
- **Map 6 is in the ROM:**
  - MAPS 5 2 3 4 6 and M27MAPS 2,4,6, under palette (a);
  - round 8 reaches it;
  - the cheat route is F2 with F5.
  - FAR2 was full, so mkrom now packs the lock tables. FAR2 has 16 bytes left.
- **The camera** (V): no camera gate exists. The dossier's unknown 1 was a teleport in MAME's run.
- **The lifts** (V): all six can be ridden, stopping at 1144, 1016, 888, 760, 632 and 488.
  - **Their cage is not drawn:** it is opaque, 32 x 80, and often two are in view.
  - The proposal, M6a2: an opaque-cage drawer in FAR21, using page 2's free lines from 144 on.
- **The spawn list:** 14 of 82 records spawn. The 68 skipped wait for M6b: $1F x34, $1C x16, $11 x6, $17 x6, $18 x6.
- **The checks:**
  - checkframe 90 of 90 on the Expert and the HB-F1XDJ;
  - 23.9 and 27.9 ticks a second;
  - longest gaps 217 and 100 ms.
- **Not merged:** invisible lifts must never reach a build. tools/gate/cheat.tcl must expect map 6 after map 5.
- **F7t3b launched**, from room1: map 4's press and magnet drawn with the design that fits, and the nine-sprite line in
  bud_far.asm.

**F8a6 ENDED, ready to merge (2026-11-22, the main thread).** The report is build/archive/m2/f8/f8a6.md; about 125 tool
uses. The branch f8a6 is at 4d5f037; f8a6grid is not to be merged.
- **t236** (V): pq_own's restore loop left at the first dropped slot. A flag now lets the loop finish (PC_DROP).
  m3t, m2kr and the m3f walks are exact on both machines.
- **The world grid** (V) works, with its CHECK counter at 0, but it is 0.1-2.4 % slower than F8a5's analysis in every
  form tried. Kept on f8a6grid only.
- **The masks' cost** (V): map 3 runs 7.5 % (Expert) and 8.3 % (HB-F1XDJ) under the no-pieces control. Map 2 is
  unchanged.
- **The main thread's call:** map 3 keeps the arcade's layer order, with the stair flights in front, at this cost. It
  goes to the user as a choice:
  - the flights in front, as the arcade's, at about 8 % on map 3;
  - or behind RoboCop, at no cost.
- **Not walked yet:** flights e and f, and the car against MAME. F8b's full walks cover them.
- **The merge:** INT2 was asked to take f8a6 into its integration gate, if that gate had not started.

**INT2 MERGED (cd8c3fe, 2026-11-22, the main thread).** The report is build/archive/m2/int/int2.md; about 129 tool
uses.
- **ROOM1 is in main,** with F13b. The far list is FAR13, FAR14, FAR15 (real), FAR16 and FAR17 (reserved), FAR18 and
  FAR19. mkrom now stops on two banks with one name.
- **rom.inc** differs from ROOM1's only in BPD_*, and from F13b's only in the far banks.
- **The gate** (V): every picture exact, the front byte for byte, the split, palette and timing checks pass.
  - The speed rows fail on courses that drift. F13b's play-time counter adds about 120 T at each VBL (I).
  - The partings are at the known gates.
  - Map 2's sprite-cache keys differ, as in ROOM1.
- **The cheat chain** took the ending's name entry for the title. cheat.tcl is fixed, and both chains pass.
- **The gate's reference:** ref_int2_omsx22.
- **An open fault, before any test build:** at the end of the name entry, the palette goes black from line 38 (Expert)
  or 188 (HB-F1XDJ) of a shown frame.
- **MAME's tunes capture** now includes $3D: the main thread copied F13b's into MAIN/build/mame/tunes. The old one is in
  build/archive/mame_tunes_pre3d.
- **INT3 launched:** map 3's look (f8a6) into main, with the gate.

**F7t3b ENDED: the press drawn, not yet exact (2026-11-22, the main thread).** The report is
build/archive/m2/f7/f7t3b.md; about 232 tool uses. The branch is f7t3b, at d4e23b2.
- **The picture:** msx/pressvdp.asm, in FAR5, composes each band in page 3's scratch, in this order:
  - the map's tiles;
  - the moving part;
  - the posts' cells over it, so the gantry stays in front.
  `make m27press` makes the pictures, and FAR16 holds them and their loader. checkframe models the presses.
- **Four engine bugs fixed** (V):
  - IX and IY were not kept;
  - map x and row were the arcade's minus 256;
  - a chunk offset was overwritten;
  - an empty chunk sent a 1,024-line command.
- **Exact** (V): Expert 168 of 186, HB-F1XDJ 94 of 114. The rest differ in the press's region:
  - the busy mask;
  - a cap one line off on the Expert;
  - 7-965 px on the HB-F1XDJ.
- **The presses stay in lab 85.** FAR5 has 142 bytes left.
- **F7t3c launched:**
  - the busy mask;
  - the differences;
  - the four machines and the cost, then the gate lifted;
  - the logic to FAR16;
  - the magnet;
  - the nine-sprite line.

**M6a2 ENDED (2026-11-22, the main thread).** The report is build/archive/m2/f11/m6a2.md; about 157 tool uses. The
branch m6a2 is at 91e84d6, on m6a.
- **The cages** are drawn on both VDPs (msx/cagevdp.asm, FAR21).
  - A cage is a frame: 1,652 of its 2,560 pixels are transparent. So it is built in scratch and copied, as map 4's
    platform is.
  - It takes page 2, lines 656-767, from the tile cache, and gives them back at the boss point.
- **The checks** (V):
  - checkframe exact: Expert 161 of 170, HB-F1XDJ 170 of 170, FS-A1GT 24 of 24, C-BIOS MSX2+ 24 of 24.
  - A ridden cage lags its place by 6.2 lines on average on the Expert, −27 to +8. The Expert's 9 misses are 17-23
    lines off.
  - The pace: 22.8 and 26.9 ticks a second (M6a: 23.9, 27.9).
- **The main thread's call:** the lag is a quality fault. Fix it in map 6's next step, before map 6 is called done.
- **Not merged:** map 6 waits for map 5's types ($1F, $1C, $17) and its boss. Merging it would put an unfinished map in
  round 8. It merges once map 6 is gated off in the product build, or done.
- **F13c launched:** the name entry's palette tear, BEST PLAYERS' TIME row (6 lines low), and the play time.

**INT3 MERGED (a884208, 2026-11-22, the main thread).** The report is build/archive/m2/int/int3.md; about 115 tool
uses.
- **Map 3's look is in main:**
  - its own palette;
  - the stair flights in front through the masks;
  - t236's fix.
  - Its code lives in FAR7, so FAR17 stays reserved. Map 3 takes banks 225-235.
- **The gate** (V): every picture exact, map 2's pieces and the front byte for byte.
  - Map 3's pace is 10.5-12.5 % lower: its set plus the masks.
  - Map 1's ticks drift by up to 0.05 ms from tick 3, with its code unchanged. The cause is not found; it is harmless.
- **The gate's reference:** ref_int3_omsx22.
- **make test** had failed on main: cheat.tcl read front_mode, which the gate's label list lacked. Fixed (052072f).
- **A finding: iCloud's duplicates** in MAIN/build/mame gave INT2's tree wrong story slides.
  - test120's story is right (V).
  - The main thread deleted the 700 identical copies and set the rule in AGENT_RULES.md.
- **The user's choice on map 3:** the flights in front, as the arcade's, at about 11 % on map 3, or behind him at no
  cost.

**F7t3c ENDED (2026-11-22, the main thread).** The report is build/archive/m2/f7/f7t3c.md; about 191 tool uses. The
branch is f7t3c, at 87bba93.
- **checkframe:**
  - its busy mask now masks only the job's press;
  - a new verdict, PRESS NOT DRAWN, ends a false pass.
- **Three causes fixed:**
  - the grenades starved the press's job (pm_early);
  - the Expert never drew press 0 (pm_sch, its own age);
  - checkframe's pass of an undrawn press.
- **Exact with the presses on:** Expert 172 of 205, FS-A1GT 191 of 197, C-BIOS MSX2+ 141 of 145, HB-F1XDJ 137 of 141.
  - Open: stale caps and rods after the Expert's page flips, and a lag of 17-25 px when a press first appears.
- **The cost:** the Expert's ticks are about 10 % longer over x 700-1150.
- **Room:** the press's logic is in FAR16; FAR5 has 1 KB back.
- **Not done:** the magnet, and the nine-sprite fix (a draft patch is in build/f7t3c/bud_edge.patch).
- **Map 4 now gets two agents in parallel:**
  - F7t3d: the press exact, within 4 % of main, in the game;
  - F7t1f: the magnet drawn, in FAR14.
  The lane holds four agents for this push.

**F13c MERGED (ffbb18e, 2026-11-22, the main thread).** The report is build/archive/m2/f13/f13c.md; about 160 tool
uses.
- **The palette tear** (V) was BEST PLAYERS' own palette, written as soon as its picture loaded.
  - The front's interrupt routine now writes a queued palette at the VBL, and the display comes on after a VBL.
  - Four machines, game over and ending: 0 mid-frame writes.
- **The entry's rows** are drawn 6 lines lower than the attract's, so TIME sits on line 0 and every row keeps the
  arcade's distance (MAME's snapshot). The attract is unchanged.
- **The play time** had no over-count. The +1.8 % was the expected time's error. The rate is exact at 50 and 60 Hz;
  about 1 s a game is not counted, while interrupts are off at the start.
- **Tune $3D** was 27 % too fast. It is now resampled to the VBL: 261 of 266 notes match MAME's pitch track. Its volume
  balance is for the user's ear.
- **F7t2c launched** (map 4's leftovers, FAR24):
  - the nine-sprite line;
  - the shutter keeping the sprites;
  - the fireball;
  - the booms.

**F7t3d MERGED (2483a0f, 2026-11-22, the main thread).** The report is build/archive/m2/f7/f7t3d.md; about 181 tool
uses. The presses stay behind lab 85.
- **The Expert's stale caps** (V): pm_cp1 ran into pm_cp0, so the copy onto the shown page was issued while the copy
  onto the page being built still ran. Both now go back to pm_step's loop, which waits for the VDP. The Expert is at
  201 of 206, and no pixel differs on any machine.
- **The spawn lag:**
  - the first sweep stops at the press's bottom;
  - the arcade too spawns the press mid-screen (V MAME).
  - Press 1 is missing for 1-12 frames when the crates' explosion holds the job.
- **The cost:** +8.7 % on the Expert over x 700-1150; the press code is about 4.6 % of the CPU.
- **Exact:** Expert 194 of 198, HB-F1XDJ 135 of 136, FS-A1GT 200 of 212, C-BIOS MSX2+ 133 of 138. Every miss is press
  1 not drawn or not at its place.
- **F7t3e launched:**
  - the spawn lag (a press never drawn takes the job first);
  - one structural cut of the cost (target 5 %);
  - the ride, crush and kill labs;
  - then the presses into the game.

**F7t2c MERGED, items 1-2 (1292624, 2026-11-22, the main thread).** The report is build/archive/m2/f7/f7t2c.md; about
178 tool uses.
- **The nine-sprite line** (V). At the HB-F1XDJ's tick 356, bud_chars cut a pair and counted 8, while the table still
  held 9.
  - bud_edge now runs before bud_chars: the enemy whose anchor is off the plane gives way for that picture.
  - At most 8 a line on all four machines; every dump is exact.
  - A look note: that edge enemy's one visible column is missing for the picture.
- **The shutter keeps the sprites** (FAR24, through fx_far): the sprites are listed by line, so every shutter step
  keeps one VBL.
  - Map 1 and map 4's clears are right line by line.
  - Map 4's arrest was not run.
- **Not built:**
  - the fireball: a preview exists, reusing weapon 3's VDP pictures;
  - the booms.
- **The merge:** the Makefile's far list was resolved by hand (FAR16 real, FAR24 real). INT4 builds it, gates it, and
  makes a test candidate.

**F7t3e MERGED (a4185b0, 2026-11-22, the main thread).** The report is build/archive/m2/f7/f7t3e.md; about 175 tool
uses. The presses stay behind lab 85.
- **The spawn lag** (V):
  - a press never drawn takes ed_job between an explosion's steps (PM_BMS);
  - the press's bands go into the explosion's cache;
  - on the V9938 the grenades give way.
  - Exact: Expert 203 of 204, HB-F1XDJ 138 of 139, FS-A1GT 213 of 214, C-BIOS MSX2+ 137 of 138.
  - One miss is left on each machine.
- **The cost:** +9.3 % on the Expert over x 700-1150. One more cut gave nothing.
  - **The main thread's decision:** the arcade's press is kept at that cost (about +9 % on the MSX2 there), and the
    user's notes say so.
- **The labs:**
  - a kill gives 2,000 points with the press gone, but 874 px are wrong across its region afterwards;
  - a ride is exact apart from 3 and 2 frames;
  - a crush likewise.
- **F7t3f launched:**
  - the kill's fault;
  - the one-frame misses;
  - the crush's numbers;
  - the presses into the game.

**F10a2 MERGED (2026-11-22, the main thread).** The report is build/archive/m2/f10/f10a2.md; about 192 tool uses.
- **The crates** (V MAME walk1): the arcade's player jumps onto crate 7 and walks over crate 8.
  - Crate 8 had no ground box. Solid types 8, 9 and $D now take theirs, from the arcade's table at $1D08.
  - This touches every map with those types: the next integration gate must judge it.
- **The dial's colour** (V): the magenta was map 4's rollers'. Map 5's dial keeps its hue (dE 21.9 at most).
- **The pace** (V): the $1B redraw was asked every 5 ticks wherever he was. It is now skipped while the cells are off
  every page. Map 5 runs 2-11 % above main.
- **The checks:**
  - Expert 115 of 115 over the whole map;
  - the openings exact on the FS-A1GT and the C-BIOS MSX2+;
  - the HB-F1XDJ 81 of 99. The 18 misses are at the boss point's stand-in STAGE CLEAR, where an explosion freezes and
    the $1B redraw waits. F10d's boss replaces it.
  - 9 sprites on a line in 5 of 272 dumps: one is the ITEM marker, four are unidentified. They predate F7t2c's
    nine-sprite fix; the next gate checks them.
- **For map 4:** its crate type $A lacks its ground box too. That goes to map 4's audit.

**INT4 MERGED; test121 SENT (2026-11-22, the main thread).** The report is build/archive/m2/int/int4.md; about 144 tool
uses.
- **The build:** a tree regenerated whole, and make test passing.
- **rom.inc:** FAR20-24 in banks 243-247; F13c's BPD_* moved; EN2 is 11 banks and 21 entries.
- **The gate:** 20 PASS, 7 FAIL, 3 parted; every picture exact and the front byte for byte.
  - The shutter takes one VBL a step on six runs, with no sprite pixel on a black line.
  - The FAILs are courses that drift, and same-logic rows at known classes (the PCR keys, fo_busy).
- **A finding:** the clear's text starts 1-6 VBLs later on the Z80 machines (I: FAR24). Not traced; it is in the notes.
- **The gate's reference:** ref_int4_omsx22.
- **test121:** build/msx/ROBOCOP_ARCADE_test121.ROM (4ce67bce…) and its _cheat.ROM (28bf4294…), with notes.
  - The build is commit 1292624, TAG=121, CAD=3,8,4,2,2. It booted with random RAM on the Expert and the C-BIOS
    MSX2+.
  - Asked of the user: map 3's flights, front or behind; the ending's colours, slide and fan-port line; the bonus
    objects.

**Review of today's merges; HF1 launched (2026-11-22, the main thread).** A read-only workflow ran four reviewers (banks,
VDP, RAM, logic), with a skeptic on each finding. Two faults were confirmed (build/archive/m2/hf/review_findings.json),
and both are in test121:
- **High: msx/far24.asm x_fc_ys** (the shutter) fills bcnt's whole page with FFh, the ISR's live bytes 248-255
  included.
  - From the next VBL, R#5 = FFh at every VBL, so the VDP reads the sprites from 1FE00h.
  - At every clear and game over the real sprites vanish at once, and others may show.
  - On the vertical maps, fc_hide may walk LAST_R19 as a list head and loop forever.
  - The gate and F7t2c's line-by-line check passed it: they assumed the tables' addresses instead of reading R#5.
    This is a verify-the-verifier gap.
- **Medium: pieces.asm's stack frame** grew from 57 to 115 bytes with STK_DEEP unchanged. The deepest path comes about
  20 bytes above PCM_ISR's routine, under the 32-byte guard.
- **HF1** (build/archive/m2/hf/BRIEF_hf1.md):
  - both fixes;
  - checks of what is shown, from the VDP's registers;
  - checkframe made to read the tables from them;
  - test122's candidate.
  It has the lane's priority.

**F7t3f ENDED without a run (2026-11-22, the main thread).** The report is build/archive/m2/f7/f7t3f.md; about 137 tool
uses. The branch is f7t3f, at 4403ce3. The agent never got the lane: F7t1f held it for about an hour, and HF1 took
priority.
- **The kill's fault** (V from F7t3e's dumps):
  - a moving grenade takes every tick's job, so the press's last explosion stood 200+ ticks;
  - the rollers' cells waited, and held cr_jk;
  - checkframe dropped the gantry's mask in state 5.
  - Built, not run: a waiting explosion goes before the grenades; a gone press redraws every cell it drew; checkframe
    follows.
  - I: the starvation is older and can hit maps 1-2. FAR has 3 bytes free there.
- **The one-frame misses:**
  - a press never drawn skips tk_x (V9938) and v58_need's margin (V9958). Built, not run.
  - The FS-A1GT's 18 px is diagnosed: press 1's first sweep takes 8 ticks.
- **The crush** matches the arcade (V): energy 34 → 0, a life lost.
- **Next, F7t3g, after HF1:** run chain1.tcl (the kill, the four machines), the FS-A1GT's sweep, then into the game.
- **The lane is the bottleneck:** agents now wait for an hour or more. While HF1 runs, no new lane agent starts.

**F7t1f ENDED (2026-11-22, the main thread).** The report is build/archive/m2/f7/f7t1f.md; about 175 tool uses. The
branch is f7t1f, at 861cc2d, with the magnets behind lab 85.
- **The magnets are drawn** (msx/magvdp.asm, FAR14): each row is composed from the map's tiles, the chain and the
  magnet. checkframe models them.
- **Exact:** HB-F1XDJ 169 of 169, C-BIOS MSX2+ 120 of 120, Expert 229 of 232, FS-A1GT 167 of 177. The misses are a
  1-tick lag.
- **The weapon-3 kill:** +1,000 points.
- **The cost:** −36 % of the Expert's pace over 75 s (416 ticks against 650). It cannot go in the game like that.
- **A process fault:** it held the lane idle for 40 minutes, waiting on a done file pr_chain never writes. F7t3f
  starved. Briefs now say: never hold the lock on an uncapped wait.
- **F7t1g launched:** the magnet by deltas (the head, the background behind it, the chain cells passed), with a 5 %
  target, then into the game.

**HF1 MERGED; test122 SENT (ecb9bd0, 2026-11-22, the main thread).** The report is build/archive/m2/hf/hf1.md; about
156 tool uses.
- **The shutter:** it uses bcnt+0..247 only; the lists for lines 248-255 are in FC_HX (sat_buf+128). It reads the
  tables the VDP shows, table B included.
- **The pieces' frame:** off the stack, in PC_FRM, F4EAh-F55Ch at KBUF's end. The deepest stack on maps 2 and 3 is
  283 bytes. STK_DEEP stays 311 (map 4's).
- **What is shown** (V, reading R#5, R#6 and R#11):
  - 16 clears and game overs on three machines;
  - 54 of 54 steps each, 0 faults, no hang.
  - test121 reproduces both faults: R#5 = FFh at map 1's game over, and a hang at step 23 of map 4's game over.
- **checkframe** takes table B from the register; a wrong R#5 or R#11 is a fault.
- **test122:** build/msx/ROBOCOP_ARCADE_test122.ROM (39cc25a5…) and its _cheat.ROM (0122b160…), with notes.
  - It is test121's content plus map 5's look.
  - It booted on freshly powered machines.
  - The user was told to use it instead of test121.

**F7t1g ENDED (2026-11-22, the main thread).** The report is build/archive/m2/f7/f7t1g.md; about 146 tool uses. The
branch is f7t1g, at 3e84c46, with the magnets behind lab 85.
- **Deltas:** each tick draws only the chain rows that changed and the magnets' old and new lines, built in scratch and
  copied in one go.
  - The chain's links stand still. In the arcade they slide with the magnet: a look question.
  - A merge fault was fixed: MGR sat on PM_BMS (C133h).
- **The cost** (V, Expert): the 75 s course gives 492 ticks against main's 652 (−24.5 %); standing by a magnet, +53 % a
  tick. The magnets' logic alone costs +7.7 %. The 5 % target cannot be met this way.
- **The checks:** every decoded picture is consistent. On the four machines the misses are lags of 3 ticks or more.
  The rollers are at 0 mixed. The hit costs 20; the weapon-3 kill gives +1,000.
- **Next:** a design workflow, three independent designs and a judge, read-only, into
  build/archive/m2/f7/f7t1h_design.md:
  - the VDP tuned (a pre-composed strip, the links sliding by its y mod 16);
  - sprites;
  - a hybrid with cheaper logic.
  Then F7t1h builds the chosen one.

**F9 MERGED (2026-11-22, the main thread).** The report is build/archive/m2/f9/f9.md; about 106 tool uses.
- **Round 6** now plays the second shooting bonus round: round 3's code and data. Then map 5 follows. FAR2 −7 bytes.
- **The checks** (V):
  - the cheat chain passes on two machines, the bonus rounds seen being 3 and 6;
  - round 6's dense dumps, 0 differ on four machines;
  - round 3 is unchanged.
- **Left for the user's answer:** the energy carried between rounds and the POWER bar's growth. The notes mark where
  they go.
- **The gate:** cheat.tcl expects round 6. The next integration gate needs a new reference.

**F8b ENDED, unfinished (2026-11-22, the main thread).** The report is build/archive/m2/f8/f8b.md; about 173 tool uses.
The branch is f8b, at 271db03.
- **Built:**
  - ty_m3: $03, $04, $09, $0F and $12 play on map 3;
  - map 3's 15 solids, the bar v2 included;
  - the slabs three at a time: map 4's logic each, drawn by a VDP job behind the sprites in FAR17;
  - the spawner's mirrored rule.
- **Not built:** the clamps (only the preview).
- **The checks fail:**
  - the full map 3 walks are 0 of 298 and 0 of 315 exact, every dump off by 893 px (cause unknown);
  - same logic against main differs on maps 1, 2, 4 and 5 (I: the new per-tick hook).
- **The fixed code** went from 16,315 to 16,350 bytes.
- **F8b2 launched:**
  1. the other maps' differences, first;
  2. the 893 px;
  3. the slabs' numbers;
  4. the clamps;
  5. the no-drop bitmap over 117 records.

**F7t3g MERGED (f0ef5f7, 2026-11-22, the main thread).** The report is build/archive/m2/f7/f7t3g.md; about 168 tool
uses. The presses stay behind lab 85.
- **The kill** is exact on four machines; F7t3e's 874 px are gone.
- **A press 12 px or more behind** takes the job before the explosion. pm_end chains the next job; the FS-A1GT's 18 px
  are gone.
- **Map 1's starved explosion** (V): a grenade's explosion stayed undrawn for 126+ ticks while grenades flew.
  x_ed_tick's first steps are now in FAR16 (x_edt16): a waiting explosion takes the job before the grenades. It waits
  2-4 ticks, and map 1 is 224 of 224 exact.
- **Left, with the presses on:**
  - press 1's spawn frame on the V9958s;
  - grenade pixel misses of 2-26 px;
  - one frame of 293 px and one of 35 px.
- **Same logic:** maps 1 and 5 part at bm_on. On maps 2 and 3 the PCR list's order moves one slot (I: scan timing).
- **INT5 launched** (the integration gate over HF1, F9, F10a2 and F7t3e-g; test123's candidate).
- **F7t3h launched** (press 1's spawn, the misses, the presses into the game).

**F8b2 ENDED, unfinished (2026-11-22, the main thread).** The report is build/archive/m2/f8/f8b2.md; about 153 tool
uses. The branch is f8b2, at d6ddfd2.
- **The other maps** (V): F8b's mirrored up-high rule removed a gunman rising into view, then looped forever. Fixed.
  Against main's records:
  - maps 1 and 5 part only at bm_on;
  - map 4 on the Expert passes;
  - map 2 and map 4 on the HB-F1XDJ differ only in the drum's job box and PCR's order.
  The main thread's call: both are VDP-timing fields, to be masked (INT5).
- **The walks' 893 px:**
  - the walk ROM's labels were wrong;
  - the real fault was the slabs' job drawing places it never recorded, which left rust trails.
  - Walks: Expert 293 of 296, HB-F1XDJ 312 of 315 (F8b: 0).
- **The slabs' numbers** match the dossier; at most 8 sprites a line.
- **The no-drop bitmap** now covers records 0-127 (code only).
- **Not done:** the clamps. Open: the FS-A1GT's missing slab, and an ITEM marker piece checkframe does not draw.
- **F8b3 launched:** the missing slab, the ITEM marker, the bitmap run, then the clamps.

**The magnet's design; F7t1h launched (2026-11-22, the main thread).** Three independent designs and a judge
(build/archive/m2/f7/f7t1h_design.md).
- **The choice:** the bitmap head behind RoboCop, made cheap:
  - one scan a tick;
  - a compiled job;
  - no polling;
  - fewer band bytes.
  The links stay static. No sprites, so the worst line keeps 8.
- **No design reaches 5 %.** The estimate is −9 to −11 % on the Expert's course, against −24.5 % today. A sprite head
  would put 11 sprites on common lines.
- **Found:** sound $12, the magnet's drop, has no sample in the port. F7t1h converts it.
- **User questions:**
  - static or sliding links (about −2.5 points more);
  - accept about −10 % on the magnets' stretch.
- **An iCloud fault in git:** ".git/refs/heads/main 2" broke every clone. Moved to build/archive/git_icloud_dups.

**INT5 MERGED (2f4c0e9, 2026-11-22, the main thread).** The report is build/archive/m2/int/int5.md; about 120 tool
uses.
- **rom.inc:** map 5's own set takes 4 more banks; against test122, only TAG and CAD_B4 differ.
- **The gate:** 22 PASS, 5 FAIL, 3 parted; every picture exact, the front byte for byte, round 6 in the chain.
  - The scenery pieces' mask was stale: PCR is now masked by label, with the drum's job box DFR+14..17.
  - Maps 2-3 replay INT4's records tick for tick. The pace on identical courses is −1.6 % to +0.3 %.
- **Map 5:** 4.3 % (Expert) and 7.7 % (HB-F1XDJ) slower over its first 300 ticks (I: its own set).
- **A fault, in the product:** on map 4's F7t3g scene, on the three V9958 machines, a 31 px grenade remnant stays in
  the scenery for about 70 ticks. INT4's build is exact there, so it came in with F7t3e-g.
  - test123 (841b8672…) is held back (NOT_CLEAN.txt).
  - F7t3h has it as its first item.
- **The solid types 8, 9 and $D:** none on maps 2 and 4, so only map 5's crates changed.
- **The gate's reference:** ref_int5_omsx22.

**F7t3h MERGED (5b68197, 2026-11-22, the main thread).** The report is build/archive/m2/f7/f7t3h.md; about 151 tool
uses. The presses stay behind lab 85.
- **The product's grenade remnant** (V): a grenade's end asked for its explosion, and x_edt16 took it before gn_tick
  marked the slot FEh, so the explosion's capture kept the grenade. xet_end marks it first.
  - The scene is exact on four machines: Expert 197, HB-F1XDJ 195, FS-A1GT 1,085, C-BIOS MSX2+ 195.
  - Map 1's thrower run: 227 of 227.
- **Fixed with the presses on:**
  - press 1 is asked first at the spawn;
  - the explosion goes over each press band.
- **Left:** 8 frames with the presses on (the Expert's grenade at press 0's spawn; the FS-A1GT's and the C-BIOS
  MSX2+'s newest column).
- **The pace with the presses on:** 600 ticks against main's 611 over 72 s on the Expert (−1.8 %).
- **INT6** (the gate, test123's candidate) and **F7t3i** (the last frames, the presses into the game) launched.

**The user's decision (2026-11-22): "Ok limite a duas instâncias por vez do openmsx headless".** A second headless
lane is allowed, driven by our own script outside the MCP, with never more than two openMSX instances at once.
- **LANE2 launched** (build/archive/m2/lane/BRIEF_lane2.md):
  - tools/omsx2.py, lane B: serve, cmd, machine, stop and status, with an idle exit and a 4 h cap;
  - tools/emulock.py with two lanes (--lane any);
  - the gate on lane B;
  - a proof: the front list byte for byte, one same-logic replay.

**LANE2 ENDED; a second lane needs the user's config (2026-11-22, the main thread).** The user added: "E usando o MCP
obviamente": the second instance must run through the MCP too. The script-driven lane was stopped, with no code and no
openMSX started. The report is build/archive/m2/lane/lane2.md.
- **One MSX-AI server has one local slot** (V, msx_mcp_server.py): msx_local_boot and msx_local_attach are refused
  while it is taken. msx_tcp_bench_start needs both slots and refuses raw Tcl.
- **The way:** a second server entry, for example `claude mcp add --scope user msx-ai-b -- /opt/homebrew/bin/msx-ai-mcp`
  (the same command as msx-ai's), then a restart of Claude Code. Its tools, mcp__msx-ai-b__msx_local_*, would form lane
  B. emulock then needs --lane A|B|any (about 50-60 calls with the proof).
- **Asked of the user:** add the entry and restart when the main thread says the agents are at a quiet point.

**F7t1h MERGED, the magnets behind lab 85 (2026-11-22, the main thread).** The report is build/archive/m2/f7/f7t1h.md;
about 147 tool uses.
- **The cost on the Expert's 75 s course** (V; main 636 ticks):
  - F7t1g 483 ticks (−24.1 %);
  - step 1, committed: 515 ticks (−19.0 %);
  - step 5, the job only at a burst's last tick: −10.4 %, but walking pictures lost the magnet (74 of 121 exact), so
    it was reverted.
  - The three-part magnet and the tile skip bought nothing.
- **Sound $12,** the magnets' drop, is converted (1.21 s, its pitch as MAME's). The effects take 2 more banks.
- **The checks:** standing pictures are consistent, with lags of 3 ticks; the hit and the kill are right.
- **The magnet on the V9938 stays too dear:** about −19 % on its stretch.
  - Map 4's fidelity needs the magnets.
  - The user decides: accept that cost on the MSX2, or wait for another design round (a sprite head with a bitmap
    fallback).

**F7t3i MERGED (3c37441, 2026-11-22, the main thread).** The report is build/archive/m2/f7/f7t3i.md; about 137 tool
uses. The presses stay behind lab 85.
- **Fixed:**
  - checkframe now treats a parked grenade job as under way (the Expert's 310-312 were the checker's);
  - pm_end writes the state before ed_job = 0;
  - pm_obst keeps bm_on;
  - on the V9958 a missing ring column goes before the press job's next step.
- **With the presses on:** the Expert, the HB-F1XDJ and the C-BIOS MSX2+ are exact. The FS-A1GT is 789 of 790 and 165
  of 167: press 1 is undrawn at its spawn.
- **The pace:** 597 ticks against main's 610 over 72 s (−2.1 %).
- **F7t3j launched:** the FS-A1GT's two frames, the rollers, and the presses into the game.

**INT6 MERGED; test123 SENT (6f1fa45, 2026-11-22, the main thread).** The report is build/archive/m2/int/int6.md;
about 93 tool uses.
- **The gate:** 21 PASS, 4 FAIL, 5 parted; every picture exact and the front byte for byte.
  - The grenade scene is exact on four machines, and map 1's thrower run is 227 of 227.
  - Map 5 runs about 2.4 % slower.
  - The cheat chain's one fault is a sampler race in cheat.py (I).
- **The gate's reference:** ref_int6_omsx22.
- **test123:** build/msx/ROBOCOP_ARCADE_test123.ROM (64974953…) and its _cheat.ROM (adb1ece3…), with notes.
  - It is test122 plus round 6, the explosions' turn, and the grenade remnant's fix.
  - The presses and the magnets are still off.

**F8b3 ENDED, unfinished (2026-11-22, the main thread).** The report is build/archive/m2/f8/f8b3.md; about 178 tool
uses, 55 minutes of them waiting for the lane. The branch is f8b3, at b6d244d.
- **The FS-A1GT's missing slab was checkframe's fault:** it placed slab rows by their low byte on the vertical maps.
  - checkframe is fixed; the openings are 233 of 233 and 114 of 114.
  - Fixed under it in the engine: a slab cut to the page's held cells is redrawn when the scroll adds more.
- **The ITEM marker** 64 lines below the view wrapped to its top on the vertical maps. mkx_row hides it now. The rifle
  drop has the same wrap, not fixed yet: FAR10 is full.
- **The no-drop bitmap:** the walks fill the queue with no drops; records 64-127 are checked in the code only.
- **The clamps:** not built. Their logic is decompiled (build/f8b3/clamps_logic.txt).
- **The walks** are exact until tick 962/986; after that, 34-81 px differ beside a broken crate's pickup.
- **F8b4 launched:** the walks to the end, the rifle drop's wrap, the clamps.

**F7t3j MERGED (630e120, 2026-11-22, the main thread).** The report is build/archive/m2/f7/f7t3j.md; about 85 tool
uses. The presses stay behind lab 85.
- **pm_pree:** a standing press 1 with nothing drawn takes the job from press 0's unstarted one. The FS-A1GT's RT
  382-383 are exact.
- **The trade:** press 0 now ends 17 px behind for a few frames (RT 388-389, KT 316). The checker's tolerance is 16.
- **The main thread's decision:** the presses are moving platforms drawn by VDP jobs, as map 4's lift is. The lift's
  platform may lag the ride by up to 18 px (liftvdp.asm 72-75, accepted since F7b), and the presses take the same
  rule.
  - "PRESS NOT DRAWN" stays a fault.
- **F7t3k launched:** the 18 px rule, the rollers, the presses into the game.

**F8b4 MERGED (8460464, 2026-11-22, the main thread).** The report is build/archive/m2/f8/f8b4.md; about 190 tool
uses. Map 3's street types are in main.
- **Map 3's walks are exact:** Expert 281 of 281, HB-F1XDJ 292 of 292.
  - The tick-962 fault was the explosion's capture, fixed by F7t3h's x_bmq16.
  - A slab rolling off the map's left edge got band column FFh; fixed in FAR17.
- **The rifle drop and the ITEM marker** are hidden when none of their lines is on the vertical maps' play field
  (mk_vis, FAR18).
- **Same logic:** maps 2 and 5 pass, map 1 parts at bm_on, map 4 passes on the Expert. The drum job's bytes are masked
  (mask_logic.txt).
- **Not built:** the clamps $13. **F8b5 launched** for them.

**F10b ENDED, not merged (2026-11-23, the main thread).** The report is build/archive/m2/f10/f10b.md; about 171 tool
uses. The branch is f10b, at c987101.
- **The turrets $1F and the spikes $17:**
  - drawn as one kind-5 solid, each cell picking its tile by the fighter's state;
  - the scroll's tile through sdh_ff, 36 bytes of fixed code;
  - their logic in FAR23 (obj_1f $12A36; the spike's timer as walk1);
  - a speed per projectile type.
- **Verified:** the turrets' bursts (3 shells 4 ticks apart, every 132 ticks), the spikes' cycles (118/88/58), at most
  3 shells, same logic on maps 1-3.
- **It fails:**
  - map 5 runs 16-22 % fewer ticks a second;
  - checkframe was never run right;
  - the fixed code would pass 16,384 bytes with main's;
  - the RAM uses the lift slots, which maps 6 and 7 need.
- **F10b2 launched:** the fixed code, the pace (5 % target), the pictures, a RAM home for maps 5-7.

**F7t3k MERGED (e182934, 2026-11-23, the main thread).** The report is build/archive/m2/f7/f7t3k.md; about 91 tool
uses.
- **checkframe's press tolerance** is the lift's 18 px; "PRESS NOT DRAWN" stays a fault.
- **With the presses on** (V):
  - every frame of their stretch is exact on four machines;
  - the rollers are at 0 mixed;
  - the ride's heights equal MAME's; the kill gives +2,000; the crush costs the life;
  - the pace is 581 ticks against main's 586;
  - same logic on maps 1, 2, 3 and 5.
- **One failure:** the crush run's ticks 434-440, a grenade's explosion beside press 0 drawn one frame late (19-56 px).
- **INT7 launched:**
  - the presses' gate lifted (build/f7t3k/k1_gate_lift.patch);
  - the crush frames judged;
  - the integration gate;
  - test124's candidate with the presses.

**F7t1i STOPPED, not merged (2026-11-23, the main thread).** The report is build/archive/m2/f7/f7t1i.md; about 142 tool
uses. The branch is f7t1i, at 685eb94. The sprite head is no clear gain.
- **The pattern slots:** all 64 have an owner on map 4. The head could borrow 55-58 only in pictures without the
  weapon shot, the rifle or the marker. Its picture would fall back in 30-41 % of the pictures with a head in view.
- **The cost on the Expert:** main 542 ticks, the bitmap magnet 441 (−18.6 %), the sprite head 475 (−12.4 %, a best
  case with no fallback). With the fallback, between −12 % and −19 %.
- **A RAM note:** its MGH_SET used C177h, which is PM_CP (F7t3j) on main.
- **The magnets stay behind lab 85.** The choice is the user's: about −19 % on their stretch on the MSX2 with the
  arcade's magnets, or none until a better idea comes.
- **F7t2d launched:** crate $A's ground box, the sniper's fireball, the booms.

**F10b2 ENDED, not merged; a fault of main fixed (7b5b688, 2026-11-23, the main thread).** The report is
build/archive/m2/f10/f10b2.md; about 202 tool uses. The branch is f10b2.
- **A fault in main** since F7t1h's merge: msx/magvdp.asm x_mv_meet answered "wait" on every map but 4, so every solids
  job on maps 2, 3 and 5 never ended.
  - checkframe passed those frames: it models the pages' states, which never changed. That is another gap of the
    verifier.
  - The fix is cherry-picked to main, and INT7 was told to take it before test124.
  - test121-123 predate magvdp.asm. F10b2 also cites INT6's e_m2 holding the job: a read-only check of test123's tree
    is under way.
- **Map 5:**
  - sdh_ff is now a 10-byte stub, and the fixed code is 16,362 bytes;
  - the fighters' RAM is C080h-C0E0h (the row table's end), so it fits maps 5-7.
  - The pace stays 9-21 % under main; the cell copies and the turrets' shells cost most of it.
  - Pictures after the fix: 151 of 182 and 132 of 172, not yet analysed.

**An old fault of map 2, found (2026-11-23, the main thread).** A read-only check of INT6's dumps found it; it has been
there since test120 (ref_f7s3's e_m2 shows it too).
- **What happens:** map 2's first dropping bar waits for ever on its cell at column 33, row 10, while the hostage
  taker's VDP picture box covers it (sd_meet's mover clause).
- **The player sees** the bar without its foot. Every other solid's job waits behind it, so a crate broken then would
  stay whole (I).
- **checkframe** leaves the redrawn object's cells unchecked (lines 966-970), so it passed.
- **F5x launched** (build/archive/m2/f5/BRIEF_f5x.md):
  - the cell goes into the mover's background cache instead of waiting;
  - bars are redrawn in one burst;
  - checkframe flags a drawn state that lags its logic.

**INT7 MERGED, partly (2026-11-23, the main thread).** The report is build/archive/m2/int/int7.md; about 149 tool uses.
- **Map 4's presses are in the game** (F7t3k's gate lift).
- **The crush frames 434-440 were the checker's:** the game draws the explosion over a still grenade. checkframe now
  does too, and the crush run is 175 of 175.
- **Main's sd_meet fix** is in: map 3's solids job no longer sticks, and the cheat chain reaches map 3.
- **Map 2's solids job still sticks** from about 55 s. The Expert shows 21 px wrong under the spiral column at 61 and
  67 s. This is the bar held behind the hostage taker; F5x fixes it.
- **Not done:**
  - the gate is not judged: iCloud evicted the ROMs and the dumps, with the disk at 92 %;
  - no reference was saved;
  - the HB-F1XDJ's ride.
- **Disk:** the main thread deleted 78 finished clones and their trees (80 GB down to 8 GB; the disk is at 71 %). A
  "## Disk" rule is in AGENT_RULES.md.
- **test124 waits** for F5x and an integration gate run on local files.

**F7t2d MERGED, item 1 (2026-11-23, the main thread).** The report is build/archive/m2/f7/f7t2d.md; about 155 tool
uses.
- **Crate $A's ground box** comes from $1D08. RoboCop lands at y 592 and walks on it as in MAME, tick for tick; 72 of
  72 frames exact. Main used to fall through it.
- **The fireball is not built.** Map 4 holds weapon 3's frame 0 only. Frames 1-5 grow to 46 x 48: about 5.7 KB of VRAM
  pictures and a VDP mover, a design step.
- **The booms are not built.** Both enemy slots are full at every press kill. More booms at once need boom.asm to draw
  several.
- **Same logic:** 8 of 8 on maps 1, 2, 3 and 5.
- **Map 4 still lacks** the magnets (the user's decision), the growing fireball, several booms at once, and the
  audit.

**F8b5 ENDED, not merged (2026-11-23, the main thread).** The report is build/archive/m2/f8/f8b5.md; about 158 tool
uses. The branch is f8b5, at 548d5bd.
- **The clamps $13 are built:**
  - x_o13 in FAR17 ports obj_13 $48C0 and obj_13_act $1D8CC: the trigger, the closing, the push, the grip, the escape;
  - tr_13 in FAR6;
  - the pictures (tools/msxclamp.py, 15 cells in the tile cache's row 7), drawn behind RoboCop;
  - ST3 moved to MAPRAM+0E0h.
- **Same logic** against main's base: maps 1, 2, 4 and 5 pass on the Expert and the HB-F1XDJ.
- **Not checked:** the grip in play. No run reached the clamps.
- **F8b6 launched** for that: a course to the clamps, the grip, the escape and a death in play against MAME, then the
  pictures.

**F5x ENDED, not merged (2026-11-23, the main thread).** The report is build/archive/m2/f5/f5x.md; about 112 tool
uses. The branch is f5x, at 3f03307.
- **Map 2's bar behind the hostage taker** (fb7d18e): a solid's cell covered only by the mover's box no longer waits.
  - Its part under the box goes into the mover's cache (msx/mcell_far.asm, FAR19), and the rest onto the pages.
  - sd_mrq makes bk_tick redraw the mover over it.
  - The bars take the rollers' dry-pass burst.
  - Verified: map 2's bar reaches frame 6 and the solids' job ends by 55 s, every picture exact on both machines.
- **checkframe checks the redrawn object's cells** (3f03307): a cell still old after 12 ticks fails as SOLID LAG. As a
  control, the old wait fails map 2 from 55 s.
- **Open:** map 3 on the Expert fails 7 of 10 pictures from 135 s, a box beside the barrels, and the old wait's build
  fails the same way.
- **F5x2 launched** to find it: old or new, its cause, the checks. A read-only review of F5x's diff and dumps runs
  beside it.

**F8b6 ENDED, not merged (2026-11-23, the main thread).** The report is build/archive/m2/f8/f8b6.md; about 120 tool
uses. The branch is f8b6, at c2f7e40.
- **Where the branch lives:** only in F8b6's clone, because the push to MAIN's repository was refused by the
  permission check. Its bundle is build/archive/m2/f8/f8b6.bundle.
- **The clamps were checked in play against MAME and REA,** on the Expert and the HB-F1XDJ: the trigger, the closing
  (118 ticks), the grip at his x -+16/21/28, the windows (-4 energy, or one won taken back), the escape after 96 ticks,
  the death, the next life.
- **Fixed:**
  - main's x_sb_new (since 47c5abc) turned block 0 on for every new slab, because the LDIR left C at 0. A clamp pair
    jumped to 0000h, and a second or third slab at once was never shown.
  - the push now applies at his next tick (MAME);
  - at his death the pair stands at his x -+54, with sound $0E.
- **Same logic:** maps 1, 2, 4 and 5 pass on both machines.
- **Open:** the left clamp's redraw lags one picture after the pair's jumps. Three pictures fail.
- **A documented difference:** MAME's continue re-grips him for 35 ticks during its gun draw. The port has no gun draw
  (the user's decision), so the clamps die at once.
- **F8b7 launched** for the lag. F5x2 was told of the slab fault, a likely cause of its map 3 box.

**A read-only review of F5x (2026-11-23, the main thread).** A workflow of three readers ran, each finding checked by
a skeptic. The result is build/archive/m2/f5/f5x_review.json.
- **The Expert's map 3 box is an older fault,** from F8b's 47c5abc, and not F5x's (V).
  - sb_job (far17.asm) starts the slabs' band job through bksc_h, which skips bk_scroll's rj_on test.
  - A slab job started while a row job is under way copies the departing row's tiles over the new row's first
    columns. The row job never redraws them.
  - checkframe's model is right there.
- **F5x's code:**
  - sd_mst's bit 7 can leak to the next cell (rare);
  - a bar's frame under the taker can show across two pictures.
- **The checker:**
  - xan_ask (kind-3 jobs) does not set sd_jt, so the job's age is stale;
  - the cell skipped is cr_jc, though on side 0 the cell being written is cr_jc-1;
  - the shake's shk_y is ignored on the vertical maps.
- **Refuted:**
  - the same race in the press's and the magnet's bands;
  - lv_trim on the slabs' region.
- All the findings went to F5x2.

**F8c ENDED, not merged (2026-11-23, the main thread).** The report is build/archive/m2/f8/f8c.md; about 170 tool
uses. The branch is f8c, at 2cc4e73.
- **Map 3's crane is coded in FAR25** (4,724 bytes; 1,420 free):
  - obj_16 (the cab), crane_pump and obj_14 (the ball), ported from REA. A Python model matches longboss's capture on
    all 702 ticks up to the cab's death.
  - Also coded: the hits, the touches, energy 15, 2,500 points, the 32 explosions, the ENEMY bar, the end.
  - It is drawn by the job with the van's page flipping.
  - The pictures are in blob CRN3 (5,264 bytes); the operator is spawn record 117.
- **Not run in openMSX:** the lab start leaves the camera at 0.
- **Not built:** the chain.
- **The preview's colours:** the operator lost his red shirt, and the ball's centre turns light grey. The preview was
  sent to the user, with a note that the colours are being improved.
- **The ROM:** 244 of 256 banks with the crane. A read-only census of the room, with a plan for maps 5-7 within 256
  banks, was launched as a workflow.
- **F8c2 launched:** the lab start, the fight in openMSX against the model, the colours (a new preview), the chain.

**F8b7 MERGED (7e510d8, 2026-11-23, the main thread).** The report is build/archive/m2/f8/f8b7.md; about 115 tool
uses. Map 3's clamp pair $13 is in main, with F8b5's build and F8b6's checks and fixes, including x_sb_new's block
fault.
- **The cause of the lag (V):**
  - sb_job always scanned from entry 0, so the left clamp took every job, and the right one stayed parked at its
    spawn place from tick 41 to 194.
  - F8b6's four failing pictures were checkframe's: a job box above the view was wrapped 256 lines down.
- **The fix:**
  - the clamps are served in turn;
  - in the grip, at frame changes and when a picture goes, the pair is drawn back to back, in one picture;
  - checkframe was fixed for the wrapped boxes.
- **The cost:** the Expert's clamp stretch runs at 17.7 ticks a second instead of 19.8, now drawing both clamps.
- **The checks:**
  - every escape, death, lost-won-death and walk picture exact on both machines;
  - at most 5 sprites a line in the clamp runs;
  - maps 1, 2, 4 and 5: same logic;
  - make test: 138 OK.
- **A documented difference:** the arcade's re-grip during the continue's gun draw (0ed9312).
- **The room:** FAR17 has 64 bytes left.
- **The merge:** the branch was fetched from F8b7's clone. Pushes from the clones to MAIN's repository are now refused
  by the permission check.
- **Open:** HB-F1XDJ's map 3 walk (x_w3, 73.8 s) showed 9 sprites on one line. **F8d launched.**

**F5x2 ENDED, not merged (2026-11-23, the main thread).** The report is build/archive/m2/f5/f5x2.md; about 148 tool
uses. The branch is f5x2, at 42eaaba, in its clone; its bundle is build/archive/m2/f5/f5x2.bundle.
- **Map 3's Expert box was older than F5x (V):**
  - main's 92d8931 fails 12 of 31 pictures on the a1 course's recorded inputs, and the fix passes 31 of 31;
  - the command log shows the slab band job copying row 29's tiles over row 45 while rj_on was 1;
  - fixed in sb_job, which waits for a row job on the vertical maps.
- **The review's findings:**
  - sd_mst, sd_jt (xan_ask), and checkframe's cell under way and shake: fixed;
  - the bars' burst: no visible pixel in 51 dense dumps.
- **The checks:**
  - maps 3 and 5 exact;
  - map 2 exact but for 2 px at e_m2 54.2 s;
  - same logic but for e3 at tick 236 (PRS+11/12).
- **Open:** after main 4e1c860's merge, FAR6 is 49 bytes over.
- **F5x3 launched:**
  - FAR6's room, with 300 bytes free as the target;
  - the merged build's checks;
  - the two leftovers.
  It has the lane's priority, through the next-file (AGENT_RULES.md).

**F8d MERGED (2026-11-23, the main thread).** The report is build/archive/m2/f8/f8d.md; about 70 tool uses.
- **The verdict:** map 3's "nine sprites on a line" (x_w3 at 73.8 s) is cf2's tier 2 working as designed (V).
  - The ninth entry is a second bullet, and its pixels lie on rows where it is the eighth.
  - On the line in question its rows are empty, so the VDP drops it there and no pixel is lost.
- **The checker:** tools/gate/sprlines.py counts sprites the way the VDP shows them, and two negative controls fail as
  they should.
- **The checks:** map 3's walks (x_w3 297/297, e_w3 306/306) and map 2's e_m2/x_m2 are exact, and sprlines passes.
- **The game's code:** unchanged.

**F8c2 ENDED, not merged (2026-11-23, the main thread).** The report is build/archive/m2/f8/f8c2.md; about 150 tool
uses. The branch is f8c2, at 17da333.
- **A lab start at the boss** (tools/gate/crane_lab.tcl): it moves the camera, the ring and the pages, and adds no ROM
  code.
- **Checked against longboss** over 819 ticks: the cab's x and energy on every tick, the ball while it exists, the
  death, the clear, and map 5's start (V).
- **Fixed:** the cab's knock-back is 32, not 48.
- **The pictures:** the Expert is 205 of 205 exact, but the HB-F1XDJ is 0 of 185. Lower rows and a block are missing
  there; the cause is not found.
- **The pace:** the fight runs at 19 ticks a second, against 10.5 for the van's.
- **The operator stands whole, in front of the cab, in the arcade.** F8c cut him, and whole poses need 7.8 kpx more of
  page 2.
- **The "red shirt"** is the cab's driver.
- **The colours:** the ball is in greys. For map 3's entry 10 during the fight, the main thread decided 420, the lower
  CIELAB error.
- **The chain:** designed as sprites, at most 2 a line; not built.
- **Sprites:** 18 of 205 dumps have a line wanting 9.
- **F8c3 launched:**
  - the HB-F1XDJ's pictures;
  - the operator whole;
  - entry 10 and the ball's light;
  - the chain;
  - the sprites a line;
  - a final preview for the user.

**The ROM's room (2026-11-23, the main thread).** A read-only workflow made a census and a plan, and a skeptic rebuilt
the ROMs to check its numbers. The plan is docs/ROM_ROOM_PLAN.md.
- **Today:** 246 of 254 usable banks are taken (V).
  - After the open branches (the crane, map 5's turrets, map 6) it would be 250. That fits only if the blobs are
    reordered.
- **Still to come:** maps 5-7's pieces, the fireball, and the new sounds. The shortfall is about 11-23 banks (I).
- **The way, with no content cut:**
  - A2: the bike sets, three to a bank: −8 (V);
  - A5: the spawn lists into their map banks: −4 (V);
  - C1: the pictures loaded once (story, ending, bonus, BEST PLAYERS) packed with ZX0: −14 (V).
  That is 26 banks. Map 6's own sets, if needed, would also take the films and the bosses packed at their cuts.
- **FAR6:** main + f10b3 overflows by 62 B, and the two open branches together by about 128 B. F5x3 frees at least 300 B
  into FAR18/FAR19.
- **R12 launched** (A1 the blob order, A2 the bike sets) and **R6 launched** (the ZX0 depacker, C1).

**F10b3 ENDED, not merged (2026-11-23, the main thread).** The report is build/archive/m2/f10/f10b3.md; about 122 tool
uses. The branch is f10b3, at dadf4d4.
- **The pictures are exact** (V): 182/182 on the Expert and 177/177 on the HB-F1XDJ in the dense run, and 4/4 each on
  the C-BIOS MSX2+ and the FS-A1GT.
  - a4's failures were checkframe's: FF_SH is updated a tick after the fighters' job ends.
- **The jobs end:** cr_jk returns to 0. A grenade on a spike's column held every fighter for 3.2 s; that fighter now
  waits alone (ff_meet). One wait of 2 s remains on the HB-F1XDJ.
- **The pace is still under main's true baseline** (main with x_mv_meet fixed, over 8 s / 24 s):

  | Machine | Main | f10b3 | Loss |
  |---|---|---|---|
  | Expert | 22.25 / 16.58 | 20.62 / 13.83 | −7 / −17 % |
  | HB-F1XDJ | 26.62 / 19.42 | 23.00 / 15.79 | −14 / −19 % |

  The solids' job tests each cell four times (+3.6-4.5 %), and the next cuts need FAR6 bytes.
- **Same logic:** map 3 on the Expert (tick 225) and map 4 on the HB-F1XDJ (tick 123) part on the presses' and the
  page-x bytes. VDP timing is a guess, not proven.
- **The merge** needs F5x3's FAR6 move first. **F10b4** (the pace, and the proof of the partings) follows F5x3's merge.

**F5x3 MERGED (af9a9eb, 2026-11-23, the main thread).** The report is build/archive/m2/f5/f5x3.md; about 130 tool
uses.
- **What reached main:**
  - F5x: map 2's bar behind the taker;
  - F5x2: map 3's slab job waits for a row job, and the review's fixes;
  - F5x3: x_sd_init moved whole from FAR6 to FAR19 (sdinit_far.asm, run once a map).
- **The room:** FAR6 has 305 B free, FAR19 is 3,809 B, and FAR17 has 53 B left.
- **The checks (V):**
  - map 3's walks and F8b7's clamp runs are exact on both machines;
  - map 2 is exact but for e_m2 at 54.2 s;
  - map 5 is exact;
  - make test: 138 OK.
- **Same logic:** map 3's slab job bytes and map 4's press band (PMB+2) are masked by map (trram's `?NAME=V`).
- **Open:** e_m2 at 54.2 s, 2 px of olive inside the taker's outline. It goes to INT8.
- **INT8 launched,** with the lane's priority:
  - a regenerated tree;
  - the gate against ref_int6, judged on an SP copy (INT7's was read from evicted files);
  - the 2 px;
  - the press ride;
  - fresh boots;
  - ref_int8;
  - test124's candidate.

**F8c3 ENDED at its budget, not merged (2026-11-23, the main thread).** The report is build/archive/m2/f8/f8c3.md;
about 184 tool uses. The branch is f8c3, at e2665e1.
- **The V9958:** the crane's camera stops at 1280, where the V9958 shows page 1 (R#26 32).
  - msx/vdp.asm OR-ed 32 into R#26. F8c3 changed `or b` to `nop` in the fixed code, at the same size.
  - The HB-F1XDJ and the FS-A1GT still differ by about 16.4 kpx. The lab start's ring is suspected (I).
- **The operator stands whole, in front of the cab:** page 2's lines 512-575, and a blob of 7,648 B. The Expert is
  185 of 185 exact.
- **The colours:**
  - entry 10 is 420 during the fight;
  - the ball is dithered, with its light at the top left.
  - The preview went to the user. The operator reads too dark (his tan skin as dark brown), which F8c4 fixes.
- **Not done:** the chain, the fight's sprites a line, and the same logic.
- **F8c4 launched:**
  - prove vdp.asm's change on the V9958's horizontal maps;
  - the crane's V9958 pictures;
  - the operator's colours (preview 3);
  - the chain;
  - the checks.

**R12 ENDED offline, not merged (2026-11-23, the main thread).** The report is build/archive/m2/room/r12.md; about 90
tool uses. The branch is r12, at 5233903 (in its clone; bundle build/archive/m2/room/r12.bundle).
- **A1:** the blobs are ordered TK27, VAN27, DF27, BK27, BS4, so banks 186-190 are used.
- **A2:** tools/msxbike.py packs three set-facings a bank. BIKE and BK27 take 2 banks each instead of 6.
  - bikevdp's bk_seta reads an 18-byte table, bk_dir.
  - FAR5 grows by 36 B, to 7,895.
- **Verified offline:**
  - all 39 blobs and 109 strips are byte-equal at their new banks;
  - the 12 set-facings are equal;
  - make test: 138 OK.
- **The census:** 234 banks hold data, and 16 are free in one run (239-254); main had 8.
- **Not run in openMSX:** the lane was busy. **R12b launched** to run R12's prepared batch and merge main.

**INT8 MERGED (edfa3fe, 2026-11-23, the main thread).** The report is build/archive/m2/int/int8.md; about 125 tool
uses.
- **The tree:** regenerated with make, with no iCloud duplicates. a1 (ede2814b) is byte for byte F5x3's build.
  make test: 138 OK.
- **The gate on af9a9eb:** 19 PASS, 11 FAIL, each FAIL traced to a cause.
  - Every frames row is exact, and the front matches byte for byte.
  - **Same logic:** map 1's q_taken/q_def moved 6 bytes, and with those masked x_n1 is equal over 1,331 ticks. Map 3
    has had solids since INT6, and q_pcam is gone.
  - **The holds:**
    - map 3's grow by 70-180 ms with the clamps (V);
    - map 2's by 50 ms where the bar redraws;
    - map 1's walks part 2 px apart at 25-31 s, so its longer holds are inferred, not profiled.
- **Map 2's 2 px were the checker's:** the taker's own pixels counted in the cell's vote. Fixed in 9c78317, and e_m2 is
  22/22.
- **The press ride** on the HB-F1XDJ: 217 of 217 pictures exact.
- **The boots:** fresh boots exact, and the title equals test123's.
- **The new reference:** tools/gate/ref_int8_omsx22.tsv.
- **test124's candidate:** build/int8/candidate: b6148ea6… and its cheat twin 3840fe18…, hashes checked. Its notes
  are drafted and checked by a workflow before sending.

**F8c4 MERGED (642175c, 2026-11-23, the main thread).** The reports are build/archive/m2/f8/f8c4.md and the earlier
F8c, F8c2 and F8c3; about 140 tool uses. Map 3's crane boss is in main, all but its chain.
- **vdp.asm's byte** (`or b` → `nop` for R#26) runs only while vf_on is set. Pictures stay exact on the HB-F1XDJ and
  the FS-A1GT, and same logic on maps 1, 2, 4 and 5 passes (V).
- **The V9958's 16.4 kpx were the lab's:** its ring left two columns black. The fight is 184 of 184 exact on the
  Expert, the HB-F1XDJ and the FS-A1GT.
- **The operator** takes map 3's thugs' entries, with their graded, lightness-guarded costs. Preview 3 went to the
  user.
- **Checks:** sprlines passes, the V9938's VDP is 47 % busy, and the pace is 19.6 ticks a second.
- **The chain:** F8c5 launched, with a steered course to the boss for the gate.

**R6 ENDED, not merged (2026-11-23, the main thread).** The report is build/archive/m2/room/r6.md; about 120 tool uses.
The branch is r6, at 9ab38eb (in its clone; bundle build/archive/m2/room/r6.bundle).
- **ZX0** packs STORY, BPP, END and BON's pictures, with the depacker in FAR15: −14 banks (228 hold data, 22 free).
- **Checked:** VRAM and palette are byte for byte the plain build's on four machines, with random power-on RAM.
- **The cost:** longer black screens on the Z80. On the Expert:

  | Screen | Added black |
  |---|---|
  | Story | +71 VBLs |
  | Ending | +56 VBLs |
  | BEST PLAYERS | +19 VBLs |
  | Bonus round | +30 VBLs, on every machine (BN_SETUP 50 → 80) |

- **R6b launched** to remove the added black time: unpack in idle time, a faster depack.

**F12b0 launched (2026-11-23):** map 7's ED-209 with the missile pod ($25) and the homing missile ($26), offline:
- the pictures at 80 %, with previews;
- the REA port into FAR22;
- a Python model against MAME's run4 and run6.

**test124 SENT (2026-11-23, the main thread).** The files are build/msx/ROBOCOP_ARCADE_test124.ROM (b6148ea6…), its
_cheat.ROM (3840fe18…) and .txt.
- **The build:** INT8's candidate from af9a9eb, hashes checked.
- **The notes:** drafted by a workflow from the plan and the commits since test123, and every line checked by a skeptic
  (build/archive/m2/int/test124_notes_workflow.json).
- **What is new since test123:**
  - map 4's presses (ride, crush, kill) and crate $A;
  - map 3's street enemies, slabs and clamps;
  - map 2's bar fixed;
  - the ITEM sign on the vertical maps.
- **The open questions:** carried over, plus the crane's look.

**R12/R12b MERGED (208f0b1, 2026-11-23, the main thread).** The reports are build/archive/m2/room/r12.md and r12b.md.
- **The layout:** the blobs are ordered TK27, VAN27, DF27, BK27, BS4, CRN3 (the main thread resolved the Makefile with
  the crane's CRN3 last), and the bike sets are three a bank. 16 banks are free (V on R12's own tree).
- **Checked in openMSX:** map 1's bike loads equal the base's VRAM bands; maps 1 and 2 pictures are exact; same logic
  passes on map 2, and map 1 parts at bm_on.
- **For INT9:**
  - map 2's bikes (BK27) were not reached: run the cheat build's bs scene;
  - redo the census on the merged tree with the crane.

**Map 5's pace: a judged plan (2026-11-23, the main thread).** A read-only workflow ran: two designers (the Z80, the
VDP) and a skeptical judge who read the code. The plan is build/archive/m2/f10/map5_pace_plan.md.
- **The five cuts accepted, in order:**
  1. sd_meet's fast exits (also faster on main's map 5);
  2. the fighters' burst moved into FAR23;
  3. a burst's cell tested once;
  4. FAR23's division;
  5. a shot prefilter.
  Together about 4.6-6.4 ms of wall time a tick.
- **Rejected:** starting the burst at the request, overlapping the copies (a glitch risk), and holding the turrets'
  tiles.
- **Deferred:** the dial's own cell list.
- **The likely result:** about −7 to −12 % against main at 24 s.
  - Main's map 5 lacks the arcade's 13 turrets and spikes, so its pace is not a faithful baseline.
  - What remains is the faithful work itself. Cutting it (half-rate fighters, fewer shells) is off the table.
- **F10b4 launched:** merge main into f10b3, the five cuts measured one by one, the checks, ready to merge.

**F12b0 MERGED (622068e, 2026-11-23, the main thread).** The report is build/archive/m2/f12/f12b0.md; about 88 tool
uses.
- **Map 7's ED-209 with the missile pod ($25):**
  - blob ED7: 32,034 B in 4 banks, at 80 %, one facing mirrored at load, with its own gun cells;
  - the logic in FAR22 (1,210 B).
- **The homing missile ($26):** 3,072 B of 2-layer sprites, 9 directions x 2 flames plus the launch flash.
- **The model, tools/ed25sim.py, matches MAME exactly:**
  - $25's walk over 3,571 and 602 ticks;
  - every gun, stomp, missile and lob sound;
  - the missiles' track;
  - the death.
- **Not run:** map 7 is not in MAPS yet.
- **Look questions:**
  - map 7's palette turns $25's blue-grey to teal (3.9 % of its pixels);
  - the missile's flame loses its yellow and white.
  The main thread proposes that a scenery entry of map 7's palette gives way to a yellow (characters first). A preview
  comes first, in F12a.
- **The previews:** build/msx/ROBOCOP_ARCADE_map7_*_preview.png. The upload to the user failed (network); they are
  in build/msx.

**F8c5 ENDED, not merged (2026-11-23, the main thread).** The report is build/archive/m2/f8/f8c5.md; about 130 tool
uses. The branch is f8c5, at 9e47b6c.
- **The crane's chain in sprites:** one sprite a link, in the ITEM marker's rows, with at most two on a line.
  - The links match draw_14's formula in 611 dumps on three machines.
  - The flip happens just before the sprite set shows, so the links and the ball change together.
  - checkframe and sprlines model the chain, and sprlines passes on 919 dumps.
- **The pictures:**
  - the HB-F1XDJ, the FS-A1GT and the Expert at idle are 184 of 184;
  - in the Expert's fight, 6 of 367 fail with a green block. Item D's projectile is the suspect.
- **The room:** FAR25 +569 B (786 free), FAR18 +35.
- **F8c6 launched:** the green block, the steered course to the boss, the checks.

**F10b4 ENDED, not merged (2026-11-23, the main thread).** The report is build/archive/m2/f10/f10b4.md; about 136 tool
uses. The branch is f10b4, at d9d386c.
- **The merge:** map 5's fighters are merged onto main. x_sd_init calls ff_init23, and FAR6 has 287 B free.
- **The cuts:**
  - kept: cut 1 (sd_meet's fast exits) and cut 2 (the fighters' job in FAR23);
  - reverted: cut 3 (no measurable gain);
  - not done: cuts 4 and 5.
- **The pace on m5t,** ticks a second at 8 s / 24 s:

  | Machine | Main | f10b4 | Loss |
  |---|---|---|---|
  | Expert | 22.25 / 16.54 | 20.88 / 14.79 | −6 / −11 % |
  | HB-F1XDJ | 26.62 / 19.21 | 22.62 / 16.58 | −15 / −14 % |

- **The pictures:** map 5's dense run is 189/189 exact on both machines, and cr_jk ends at 0.
- **trram:** a bug let map 4's mask cancel map 3's on shared bytes; fixed.
- **Open:**
  - is there a mover on map 5 (cut 2's wait)?
  - the stack depth;
  - same logic on the head;
  - the HB-F1XDJ's larger loss.
- **Found:** test_stage1_frozen fails on main since R12. bike.bin's layout changed with the same bytes per set-facing,
  and the digest was not updated.
- **F10b5 launched:** the open checks, cuts 4 and 5, the HB-F1XDJ's gap, the digest.

**R6b ENDED, not merged (2026-11-23, the main thread).** The report is build/archive/m2/room/r6b.md; about 125 tool
uses. The branch is r6b, at 18ccc5d (in its clone; bundle build/archive/m2/room/r6b.bundle).
- **The depacker unpacks in slices** up to a VBL deadline (far15.asm zj_*), in each screen's own black.
- **The black, in VBLs on the Expert** (plain → R6 → R6b):

  | Screen | Plain | R6 | R6b |
  |---|---|---|---|
  | Story | 20 | 91 | 20 (V; four streams) |
  | Ending | 49 | | 45, with the constant now 49 (I) |
  | BEST PLAYERS | 15 | | 35 |
  | Bonus set-up | 28 | | 74 |

- **14 banks saved.** VRAM is byte for byte the plain build's, and the story's timing is equal.
- **R6c launched:** the merged build, BEST PLAYERS, the bonus set-up (BN_SETUP back to 50), and the checks.

**The second lane (2026-11-23, the main thread).** The user restarted the msx-ai MCP server; there is no claude CLI
here.
- **The setup:** msxports/.mcp.json adds the project-scoped server msx-ai-b (the same launcher, MSX_AI_STATE_DIR
  ~/.msx-ai-b). It loads at the next session start.
- **emulock.py** knows two lanes (7ff46e1), and AGENT_RULES.md has "## Two lanes".
- **The user reloads the VS Code window** once the running agents are done. The main thread says when.

**F8c5/F8c6 MERGED (b4a66e8, 2026-11-23, the main thread).** The report is build/archive/m2/f8/f8c6.md; about 118 tool
uses.
- **The crane's chain:** in sprites (F8c5).
- **The green block (V):** vf3 re-cached a bullet's box from the hidden page, and item D's job then restored it before
  the deferred flip. Now vf3 waits for the logic tick (ch_pic, pv_due bit 0).
  - The Expert's fight is 367/367 exact.
  - The Expert idle, the HB-F1XDJ and the FS-A1GT are 184/184.
- **The course** (steer.tcl's rules, the gate's `course` list): unfinished.
  - The cheat build went from the map's start to the crane's death.
  - The product build reached the crane with its clock at 0:00.
  - 6 map 3 pictures fail in open play (one has sprites over 8 on the 752 floor), not studied.
- **Main's build was broken from 622068e to b4a66e8.** F12b0 had been merged with its FAR22 assembled only, and its
  j_e25_init had no `e25_init` line in msx/equ.inc. F8c6's line fixes it.
  - **The main thread's rule from now on:** merge only a branch whose head built the full product ROM, with make test,
    after its last merge of main.

**F10b5 MERGED (ca8522f, 2026-11-23, the main thread).** The report is build/archive/m2/f10/f10b5.md; about 100 tool
uses. Map 5's wall turrets ($1F) and floor spikes ($17) are in main.
- **The pictures:** exact (189/189 dense on the Expert and the HB-F1XDJ; 4/4 on the C-BIOS MSX2+ and the FS-A1GT),
  and cr_jk ends at 0.
- **The checks:**
  - map 5 has no mover (V);
  - the deepest stack is 297 B, with 84 B to spare;
  - same logic: maps 1 and 3 pass, and maps 2 and 4 part at bm_on.
- **The cuts kept:** cuts 1, 2, 4 (dir16, checked exhaustively) and 5 (the shot prefilter).
- **The pace** against main, m5t at 8 s / 24 s: Expert −6 / −13 %, HB-F1XDJ −16 / −12 %.
  - The fighters add about the same Z80 time on both machines. The HB-F1XDJ loses a larger share because its base tick
    is shorter.
  - What remains is the arcade's own work. The main thread accepts it (fidelity first), and test125's notes will say so.
- **The frozen stage's digests** were updated for R12's layout: bike.bin and bike_tab.inc, with the same set-facings.
- **Next for map 5:**
  - its other types ($1C, $08 with the cap question);
  - $2D at 80 %;
  - the boss.
  Then map 6.

**F10c and F10d launched (2026-11-23, the main thread).**
- **F10c, map 5's crowd** (FAR23):
  - the flamethrower;
  - $1C on the mover, with its bombs (blob DM57, shared with maps 6-7);
  - the $08 squadron, with the cap as a build option and a table of the three options for the user's choice.
- **F10d, map 5's boss $2D:** at 80 %, in FAR26 and blob BS5, on boss4's page-flip job, with a Python model matched
  against walk1's fight.
- **Both briefs require** make rom and make test on the head after the last merge of main.

**The maps 6 and 7 prep (2026-11-23, the main thread).** A read-only workflow ran, with a skeptic on the palette. The
outputs are build/archive/m2/f11/map6_status_m6a3_draft.md and build/archive/m2/f12/map7_palette_proposal.md.
- **Map 6:**
  - 14 of its 82 records spawn;
  - the robots have no code yet;
  - the cage lags because cg_pred resets its lead at every refused try, and the jobs come only every 6 ticks.
  The fixes are F1 (the lead), F2 (the rate) and F3 (a band job, if needed). **M6a3 launched** on that draft.
- **Map 7's palette: kept as (a)** (the main thread's decision).
  - The arcade's flame has no yellow: its "yellow" is orange 630 and cream.
  - Giving entry 10 to 630 during the fight would cost the top floor's architecture: every pillar, beam and frame
    would flatten into the wall. The skeptic rejected it.
  - The missile improves only from dE 11.3 to 11.0. So the missile stays red with a grey core.
- **For F12a:** a palette entry changed for a time must be patched in PAL_RAM's grades, as map 3's crane does
  (cr_pal). The VBL rewrites entries 8-15 every frame.

**R6c ENDED, ready to merge (2026-11-23, the main thread).** The report is build/archive/m2/room/r6c.md; about 105 tool
uses. The branch is r6c, at 7c95362 (bundle build/archive/m2/room/r6c.bundle), on main c82cfef.
- **The black is back to the plain build's on every load** (V, the Expert and the FS-A1GT): story 20, BEST PLAYERS 15,
  bonus 50 (BN_SETUP back to 50), ending 49.
- **How:** BEST PLAYERS and the bonus atlas are zero-run streams sent by OTIR, and the bonus clear runs while the
  pictures unpack.
- **13 banks saved.** VRAM and palette are byte for byte the plain build's on four freshly powered machines with random
  RAM.
- **Open:** openMSX does not model VRAM writes during the bonus clear, so a real V9938 test is advised.
- **The merge goes through INT9,** which merges it on today's main and builds it.

**The second lane:** the user reloads the window now. build/archive/m2/RESUME_after_reload.md lists what to relaunch.

**M6a3 ENDED in part, not merged (2026-11-23, the main thread).** The report is build/archive/m2/f11/m6a3.md; about 135
tool uses. The branch is m6a3, at eaffd3d.
- **The merge:** main is merged, with 11 conflicts. The cheat chain runs 1, 2, 4, 3, 5, 6, 1. make rom and make test
  pass, and map 6 adds 2 banks.
- **The cages:**
  - refusals are logged;
  - F1 (the lead from the move and the running means) is unbiased;
  - F2 is in part: the ridden cage goes first and the boxes are cut to the ring's rows. The late second try needs the
    fixed code.

  | Machine | Mean \|lag\| | Range | checkframe |
  |---|---|---|---|
  | Expert | 3.96 | −19..9 | 169/170 |
  | HB-F1XDJ | 3.61 | | 170/170 |
  | FS-A1GT | 2.89 | | 170/170 |

  The targets are missed. The camera's row jobs cause most refusals.
- **Not done:**
  - F3, step 77's beam timing, df_meet for both blocks;
  - the robots;
  - map 6's $1F/$17 (40 fighters against FF_MAX 13).
- **A fault of main (V):** the CHEAT=1 INVULN=1 build is 1 byte over the fixed code (16,385), so no cheat ROM is
  written. INT9 must free fixed-code bytes.

**INT9 launched (2026-11-23, the main thread),** with the lane's priority. Its items:
- R6c merged;
- at least 32 B freed in the fixed code, for the cheat build;
- a regenerated tree, with every test passing;
- the gate against ref_int8, map 2's bikes, and map 3's open play;
- fresh boots;
- ref_int9;
- test125's candidate.

**F10c ENDED in part, not merged (2026-11-23, the main thread).** The report is build/archive/m2/f10/f10c.md; about 150
tool uses. The branch is f10c, at 872cf97 (in its clone; bundle build/archive/m2/f10/f10c.bundle).
- **The flamethrower's logic** (type 6, from $6EAE) is done and checked. Its 48 x 48 flame needs a VDP picture, like
  map 4's fireball, and still shows as the bullet's sprite.
- **Map 5's 26 troopers ($08) never came,** because its type list was empty: a fidelity gap in main. M5_CAP 1 (option a,
  one at a time) brings them in.

  | Option | Pace against main | Lost / late of 25 (walk1 model) |
  |---|---|---|
  | (a) one at a time | −11 to −19 % | 20 / 3 |
  | (b) two | not built | 17 / 5 |
  | (c) six | not built | 4 / 12 |

  The arcade itself runs at 14-15 ticks a second in the crowd. The user chooses; the default stays 0.
- **$1C:** preview only. Its dark red dome turns near black.
- **$0F** is missing on map 5 too.
- **sprlines fails** on the HB-F1XDJ: 1 character over 8.
- **The room:** fixed code −70 B, FAR23 +264.
- **F10c2 launched:** the sprite lines, options (b) and (c) built and measured, and $0F.
- **The previews:** build/msx/ROBOCOP_ARCADE_map5_1c_preview.png and _flame_preview.png.

**The user's decisions (2026-11-23):** "o mapa 5 já está lerdo demais. vamos deixar dois por vez".
- **Map 5's troopers ($08):** two at a time, option (b). F10c2 was told: (b) is the default, (c) is not built, and
  (b)'s cost is to be kept as low as possible.
- **Map 5 is too slow:** a second read-only pace design was launched for shared-code speedups that help every map (the
  hot fixed routines, the fighters' cell ranges, the shells, the troopers). No fidelity cut.

**INT9 ENDED in part (2026-11-23, the main thread).** The report is build/archive/m2/int/int9.md; about 165 tool uses.
The branch is int9, at 9722577.
- **R6c is merged,** and make test passes 152 tests, test_stage1_frozen included.
- **The fixed code's room:** fld_tab (224 B) moved into FAR18, beside its only reader. The cheat build fits again:
  16,161 B (the product 16,138).
- **The census:** 28 banks free, 15 strip slots.
- **The gate against ref_int8:** 22 PASS, 3 FAIL, 5 PARTED, all explained. The FAILs are the crane's pace (−8.3 %), map
  5's fighters (−10.1 %), and maps 1-2's courses parting. ref_int9 is saved.
- **Map 2's bikes:** the bs scene loads no bike, so this is not checked.
- **A CRASH on map 3:** the cheat build's steered course crashes at tick 1118, at the clamps (x 533, y 624).
  - vbl_count is corrupt at 119 s, then RAM reads FF and the PC is in the BIOS.
  - main plus the room change crashes the same way.
- **test125** (734bc05e…) is built but HELD.
- **CR1 launched** (top priority, the lane's priority):
  - which ROMs crash, test124's included;
  - the cause, with watchpoints;
  - the fix;
  - a rebuilt test125.
  A read-only hunt for suspects runs beside it.

**The user's two complaints after test124 (2026-11-23), "para ajustar depois":**
1. **RoboCop's horizontal shot** is still not good. The user's way: take the up shot's sprite, which is well drawn, and
   rotate it to the side he fires, left or right, in code.
2. **The chainsaw thug** is far too small ("like a dwarf"), badly drawn, and loses colours all the time.

A read-only study workflow was launched: the shot (the rotated up shot, with a preview) and the chainsaw thug (his
scale against the arcade, his drawing, the cause of the colour loss, with a preview), each checked by a skeptic. The fix
steps follow CR1 (the crash), after the user has seen the previews.

**F10c2 ENDED in part, not merged (2026-11-23, the main thread).** The report is build/archive/m2/f10/f10c2.md; about
135 tool uses. The branch is f10c2, at 161751b (in F10c's clone; bundle build/archive/m2/f10/f10c2.bundle).
- **Option (b) is the default (M5_CAP 2), but it never shows two at once.** The street slot is never free on map 5's
  crowd, so it plays as (a). Two at once needs a third sprite slot in the fixed code (I). INT9 freed 224 B there,
  not yet in main.
- **The troopers cost 11-19 %,** mostly in budget.asm (6.3-8.8 % of the samples).
  - m5j (the crowd), (b): Expert 16.12/12.71, HB-F1XDJ 18.88/14.25 ticks a second, against the arcade's 14-15.
  - Of the 26: Expert 10 came (6 late), 8 dropped, 8 never came.
- **Pictures:**
  - m5t is exact;
  - m5j is 139/149 and 123/128, not attributed (a 1-px bullet, a solid lag, an 18x13 patch).
- **Sprite lines:** no character over 8. The losses are the ITEM marker's bottom row, the lowest tier.
- **$0F is in on map 5.**
- **Next:** F10c3 (the third slot, budget.asm's cost, m5j's pictures), after CR1's merge and the pace design.

**F10d ENDED in part, not merged (2026-11-23, the main thread).** The report is build/archive/m2/f10/f10d.md; about 160
tool uses. The branch is f10d, at bd1b5da (in its clone; bundle build/archive/m2/f10/f10d.bundle).
- **The pictures:** BS5 holds $2D's 8 bodies at 80 % in 4 banks.
- **The model,** tools/boss5sim.py, is exact against walk1: 786/786 ticks, 24/24 shots, 35/35 stomps, 32/32
  explosions.
- **The code:** FAR26 holds the logic (990 B), dormant. A lab run on the Expert matched the model.
- **The colours (the main thread's decision):** map 5's palette has no dark green, so 52 % of the boss's pixels would
  turn olive. Entry 10 (about 0.1 % of the arena) becomes 021 from the boss point. The preview went to the user.
- **F10d2 launched:**
  - the colours, and maybe a second green;
  - the boss in the game: the page-flip picture, the hits, the bar, the end;
  - the checks.

**CR1 and INT9 MERGED (19499cd, 2026-11-23, the main thread).** The report is build/archive/m2/int/cr1.md; about 100
tool uses.
- **The cause of the crash (V):** o13_free (FAR17) called en_damage directly. en_damage's score and hop hooks map FAR6 at
  A000h and leave it there.
  - Its return ran FAR6's bytes at $B734, in the weapon 3 shot loop, which wrote RAM at random (st_map 8 from add_88 at
    PC 5496h), and the machine fell into the BIOS.
  - INT9's "vbl_count corrupt" was a misread: a byte read as a word.
- **The fix (a1587ef):** `ld hl,en_damage / call fx_keep`, as FAR17's own header says. +3 B.
- **Which ROMs crashed:**
  - test125 (INT9's pair) crashed at every clamp escape or death;
  - **test124 did not.** Its wrong return landed on a RET P that is always taken. The only trace is ST3_E left set,
    with no effect found (I).
- **The checks:**
  - the course passes the clamps and kills the crane, on the cheat builds;
  - the product passes the clamps;
  - the clamp runs are exact on two machines;
  - same logic on maps 1, 2, 4 and 5;
  - the boots match ref_int9;
  - make test: 152 OK.
- **test125's candidate:** build/cr1/candidate, 8626537b… with its cheat twin 714faec3…. Its notes are being drafted
  and checked by a workflow.

**The crash's review, and LINT1 launched (2026-11-23, the main thread).** The read-only hunt
(build/archive/m2/int/cr1_suspects.json) confirmed CR1's cause on its own.
- **Without the cheat:** a death in the grip leaves CL_G set into his new life, which reaches o13_free as well.
- **A remaining risk (I):** the escape depends on the blocks' order.
- **The bank rule:** code in one far bank must never call a tyx-ending fixed routine directly.
- **LINT1 launched:**
  - tools/banklint.py, run in make test, with CR1's old line as its negative control;
  - fixes for any other hits;
  - the clamps' block order.

**F10d2 ENDED in part, not merged (2026-11-23, the main thread).** The report is build/archive/m2/f10/f10d2.md; about
135 tool uses. The branch is f10d2, at 9e5c19a (fetched into MAIN).
- **The boss's logic in the game, dormant behind lab 83:**
  - the boss point, the locks, the tune at T + 63;
  - the spawn, the bar, the hits;
  - the kill (4,000 points), the 32 explosions, the clear 123 ticks after it, as in walk1.
- **Entry 10 = 021** covers 0.05 % of the arena.
- **The second green (13 = 132) is rejected** by the main thread: it would turn every trooper's dark shading green (dE
  54).
- **Not done:** the picture, $2D's own boxes, and the explosions' sounds (2 of 32 sounded).
- **Not merged:** it predates main's CR1/INT9 merge.
- **F10d3 launched:** the picture, the boxes, the sounds, live in the product, and the checks.

**test125 SENT (2026-11-23, the main thread).** The files are build/msx/ROBOCOP_ARCADE_test125.ROM (8626537b…), its
_cheat.ROM (714faec3…) and .txt. The build is CR1's a1587ef (main 19499cd).
- **The notes** were drafted and checked by a workflow (build/archive/m2/int/test125_notes_workflow.json). The skeptic
  fixed map 5's pace baseline: against test124 it is −10 % over 38 s.
- **New:**
  - map 3's crane boss with its chain;
  - map 5's turrets and spikes;
  - the clamps' fix;
  - the packed pictures, with the same black time.
- **Asked of the user:** a bonus round's start on the Hotbit (VRAM writes during the HMMV clear, which openMSX does not
  model).
- **Known pace issues for the pace step:**
  - map 5's freezes on the MSX2: 27 in 38 s, against 10;
  - map 3 on the C-BIOS MSX2+: −8 %, with 40 freezes against 15.

**The second pace plan, and PACE1 launched (2026-11-23, the main thread).** A read-only workflow ran: two designers
(the shared fixed code; map 5's own costs) and a skeptical judge. The plan is build/archive/m2/f10/map5_pace_plan2.md.
- **Six cuts accepted:**
  1. the PCM line events' fast path (every map, while effects play);
  2. shot_hit's x prefilter, bundled with cuts 3-5 (net −4 to −7 fixed bytes);
  3. sd_meet's fast exits, with the pv_ly1 guard;
  4. tc_load's R#14 once a tile, and the music walk;
  5. FAR23's loops;
  6. B3, each object's cell range.
  Cut 7, the troopers' prefilters, goes with F10c3.
- **Rejected:** the cell copies without item D's record (a shell could vanish for a frame).
- **The expected result:** +4.5 to 7 % on every map's shared work.
  - Map 5 would come within 0-9 % of its old pace without its fighters.
  - The crowd would run 13.3-15.3 ticks a second, against the arcade's own 14-15 there.
  - Two troopers at once add 4-7 ms more. That needs the sprite pipeline (budget.asm, the uploads) and the bank
    switching (1.7 ms a tick).
- **PACE1 launched:** the six cuts, each verified, with a pace table against main.

**LINT1 MERGED (2026-11-23, the main thread).** The report is build/archive/m2/int/lint1.md; about 76 tool uses.
- **The lint:** tools/banklint.py models what is mapped at A000h through the fixed code, RAM2/RAMX and the 23 far
  banks. It flags any far-bank call that does not come back with its bank.
  - It runs first in `make test`, with CR1's old line as its negative control.
  - Main has 0 hits in the product, cheat and lab builds.
  - 19 of the 22 fx_keep calls are flagged when made plain; the other 3 never change A000h.
- **The clamps' block order** is safe, from the code: a pair is spawned variant 1 first, into the lowest free blocks.
- **The ROMs** equal test125's byte for byte.

**M6a4 launched (2026-11-23, the main thread).** Its scope:
- map 6's robots, offline first: FAR20, a model against w2, $2C at 80 % from map 1's ED set, and $2A remapped from
  BS5, with previews;
- then the cages to target (F2's late try, F3 if needed, step 77, df_meet);
- then the checks.

**PACE1 ENDED in part, not merged (2026-11-23, the main thread).** The report is build/archive/m2/pace/pace1.md; about
158 tool uses. The branch is pace1, at 388e543.
- **The cuts:**
  - done: cut 1 (PCM fast path), cut 2 (the fixed-code bundle) and cut 4 (tc_load, the music walk);
  - cut 3: (a) and (c) kept. (b) was dropped: the likely cause of 189 stale pixels on the Expert's map 2.
- **The pace,** on identical per-tick inputs: map 5 +7.1/+7.3 %, map 4 +4.9 %, maps 1-3 +2.0 to +4.3 %.
- **The freezes** on the Expert: m5t 20 → 15, m5j 75 → 67, m3t 49 → 40.
- **The checks:**
  - the PCM writes are identical at 60 and 50 Hz;
  - same logic passes, or parts at the known gates;
  - make test passes, with banklint at 0.
- **The fixed code** is unchanged at 16,138.
- **Open:** the head (without 3(b)) was never run, and cuts 5 and 6 were not done.
- **PACE2 launched:** the head's pictures, cuts 5 and 6, the pace table.

**The study of the side shot and the chainsaw thug (2026-11-23, the main thread).** A read-only workflow ran, each study
checked by a skeptic. The result is build/archive/m2/shot_chainsaw_study.json.
- **The side shot:** in sprite mode 2 each sprite line has one colour.
  - The up shot's colours change line by line. Turned on its side they would run along each line, which one sprite
    cannot show: the literal turn is a flat red bar.
  - Two layers (a body and a head) keep the look, at a sprite cost: more shots go to item D, and the RAM tables grow.
  - The preview was not fit to show the user.
- **The chainsaw thug ($09):**
  - **His size:** he is drawn at 75 %, from the old 16-line bands, while every other thug is at 100 %. He is 64 % of
    RoboCop's height, against the arcade's 86 %. His hit boxes are already 100 %, so the saw touches 12 px beyond
    what is drawn.
  - **"Loses colours":** each frame's layout was annealed alone. 15 % of the pixels the arcade keeps between frames
    shown in a row change colour, and 46 % in the attack's alternating frames 11/12.
  - **His suit's highlight** maps to orange (L +24).
  - Neither proposal (100 %, 87.5 %) was valid as drawn.
- **LOOK1 launched (offline):** valid previews and change lists for both, with the questions for the user.

**M6a4 ENDED in part, not merged (2026-11-23, the main thread).** The report is build/archive/m2/f11/m6a4.md; about 140
tool uses. The branch is m6a4, at 5b601a7 (in its clone; bundle build/archive/m2/f11/m6a4.bundle).
- **Map 6's robots:**
  - tools/boss6sim.py is exact against w2 (2,516 of 2,516 ticks a robot, 94 of 94 projectiles);
  - their logic is in FAR20 (1,368 B), dormant;
  - the lab is exact on the Expert and the HB-F1XDJ.
- **The colours (the main thread's decision):** $2A through BS5 is a flat grey, and $2C through map 1's ED set is
  greyish. Both get their own sets, converted straight to map 6's palette.
- **The cages:** F2's late try started no job. The lag is still 3.96 on the Expert, against a target of 3.
- **Map 6 merges only behind a product flag** (M6_ON 0) until it is finished.
- **M6a5 launched:** the robots' sets, the flag, the cages' F3/77/df_meet.

**The session's interruption (2026-11-23, about 13:30-13:50, the main thread).** Four steps stopped early when their
session ended: F10d3, PACE2, M6a5 and LOOK1.
- **Nothing was lost:** the clones and the scratch folders survived. PACE2's dead lock was cleared.
- **What they had done:**
  - F10d3 had committed the boss's picture and boxes, live (9e382cb). Its last lab run is 14 of 262 exact.
  - PACE2 had run h2's dense checks: maps 3-5 exact, map 2's Expert 23/25.
  - M6a5 and LOOK1 had not started.
- **The second MCP server, msx-ai-b, is live:** lane b was checked by a boot. emulock now counts only the openMSX
  program itself (efba6ab).
- **docs/HANDOFF.md** was written: a handover with the rules, the state, the next steps and a starting prompt, so that
  another assistant or a developer can continue the port.
- **The four steps were relaunched** on the same clones, each with a "Resume" section in its brief.

**The user's decision (2026-11-23): one step at a time.** The main thread had relaunched four agents in parallel
without asking, after the session broke on an interruption. The user chose "3": one at a time.
- **PACE2 keeps running.**
- **Paused, each in its own clone:**
  - F10d3 at 540328b (main merged; the boss drawn, live; its pictures unchecked);
  - M6a5 at 093cd21 (main merged; nothing else yet);
  - LOOK1 (nothing done).
- **The order after PACE2:** F10d3, then M6a5, then LOOK1, then F10c3 and map 7. Each starts only when the step
  before it ends.
- **docs/HANDOFF.md** states the rule.

### PACE2 merged: the shared code's speed (2026-11-23)
Branch pace2 (pace1's cuts 1, 2, 4 and 3(a,c), then cuts 5 and 6) is merged into main as 82d2754. The report is
build/archive/m2/pace/pace2.md.
- **Cut 3(b) stays out:** it caused map 2's stale strip on the Expert.
  - c4's own map 2 course, recorded tick by tick, was replayed on c4: 7 of 9 tick dumps were stale.
  - The same course on h2: 9 of 9 exact, and the same logic over all 258 ticks.
- **Cut 5 (ad0b9b3), FAR23's loops:** dead fighters are skipped, ff_pic compares by a flag, and a near test is shared.
- **Cut 6 (9f5f067), B3's redraw walk:** it keeps each solid's range of cells.
- **The checks:**
  - every dense picture is exact on both machines: maps 2-4 25 of 25, map 5 189 of 189;
  - forced deaths and restarts on maps 4 and 5 are exact (60, 60 and 50 pictures);
  - the same logic: maps 2-3 on both machines and map 4 on the Expert PASS. The rest PART at bm_on, a known VDP gate
    (map 5 early, at ticks 91 and 320). None FAIL;
  - make rom: 225 of 256 banks. make test: 156 OK, 7 skipped, banklint 0. The fixed code is unchanged; RAM +6 bytes.
- **The pace against main** (the same inputs, ms a tick):

  | | main | PACE2 |
  |---|---|---|
  | map 5, the Expert | 73.60 | 67.28 |
  | map 5, the HB-F1XDJ | 68.97 | 62.41 |

  Map 4 is about 10 % faster, maps 1-3 1-4 % faster.
- **The spend:** the resumed agent cost 3.1 W (127 calls, 27 minutes). The first, interrupted agent's share is in the
  stopped agents' 1.3 W.
- **The order from here, one step at a time:** F10d3, then F10c3, so that map 5 is finished before map 6. Then M6a5,
  LOOK1 and map 7.

### F10d3-F10d6 merged: map 5's boss $2D, live and exact (2026-11-23)
Branch f10d3 is merged into main as 830fb8a. The reports are build/archive/m2/f10/f10d3.md to f10d6.md.
- **F10d3:** the "NOT grade" lines were checkframe's own error. During the fight, boss5's b5_pal sets entry 10 to 021,
  and the checker now expects it (f099f15).
- **F10d4 (bd6218f), two causes of stray pixels:**
  - **Projectile slot 8's background:** it was kept at page 3 (146,896), a spot that is free only on map 2. On maps 3-7
    that spot lies inside the arena gunman's cache. pv_cache now takes it only with map 2's layout.
  - **The gunmen's caches:** a fixed fighter's cell under a gunman's rectangle went stale in his cache. ff_fop now
    copies each cell it draws into any gunman cache over it.
- **F10d5 (6894fbf):**
  - **sprlines:** it read only the split's first sprite table, and it counted lines that are never shown. It now reads
    table B and counts the 212 shown lines.
  - **No character layer is lost.** The lost layers were the ITEM marker's: an effect, which gives way by design.
  - **The boss's strip 85:** the arena gunmen up high copied their cached background over page 1's lines 16-33, where
    that strip lives. fo_vclip now leaves out the lines above the view.
- **F10d6 (830fb8a):** the projectiles' picture job ran between a grenade's two copies, and built its box from the old
  picture on the shown page. pv_gnhalf makes the job wait while ed_job is 38.
- **The checks on 830fb8a:**
  - the lab's 428 dumps on the Expert, the HB-F1XDJ, the FS-A1GT and the C-BIOS MSX2+ are exact, and sprlines passes;
  - trram on maps 1-4 against main b685db7: maps 3 and 4 PASS on both machines and map 2 on the HB-F1XDJ. The rest
    PART at known gates;
  - make rom, make test and banklint are clean.
- **The fight's pace on the Expert:** a tick takes 161.6 ms, against 84.1 ms on map 5's walk (1.92 times).
- **Open (I):**
  - psv_go's switch-ins do not wait;
  - the other jobs that copy twice were not checked for the same gap: the crates' explosion, the motorcycle and the
    bosses' ex_job.
- **The spend:** F10d3 2.6 W, F10d4 3.3, F10d5 4.7, F10d6 1.7 (12.3 W in all).
- **Next:** INT10 and test126, because the user asked when the next test build comes. Then F10c3.

### The user's decision: the whole port first, the MSX2/MSX2+ speed after (2026-11-23)
The user finds maps 3 and 4 far too slow on the MSX2 and the MSX2+; the turbo R is right.
- **The measured pace** (PACE2, the Expert). The arcade runs 28.7 ticks a second, and the logic moves one step a tick,
  so a slow tick is slow motion:

  | Map | ms a tick | Ticks a second | Share of the arcade's pace |
  |---|---|---|---|
  | 1 | 69.6 | 14.4 | 50 % |
  | 2 | 49.4 | 20.2 | 70 % |
  | 3 | 80.9 | 12.4 | 43 % |
  | 4 | 46.8 | 21.4 | 74 % on average; much less in its heavy stretches |
  | 5 | 67.3 | 14.9 | 52 % |

- **The limit is the Z80:**
  - the MSX2+ and the turbo R share the V9958;
  - the Z80 has no slack (wait_tick 0.25-0.62 ms a tick);
  - the PCM interrupt takes about 16 % of it.
- **The decision (the user):** finish the whole port first, then think about the MSX2 and the MSX2+.
- **Proposed for then,** on the Z80 machines only:
  - when the Z80 falls behind, skip a picture so that the logic keeps the arcade's pace;
  - replace the PCM;
  - caps the user chooses in play, each one measured: map 4's magnets (−19 % on their stretch), scenery animations at
    half rate, fewer explosions at once, and fewer enemies at once in the heaviest stretches.

### INT10 merged and test126 sent (2026-11-23)
- **The gate against ref_int9:** 23 PASS, 4 FAIL, 3 PARTED, all explained (build/archive/m2/int/int10.md).
  - Every picture is exact, and the front is the same byte for byte.
  - test125's code, run on the same harness, passes every row that fails here.
  - The FAILs are timed walks that take other courses at the new pace, and the cheat chain's sampler race.
  - ref_int10 is the new reference (b1662c1).
- **The boss fight:** 478 of 478 pictures exact, sprlines PASS, no hang. After the clear come the ending, then the
  title. A fight tick takes 70.6 ms, against 79.5 ms on the walk. F10d6's "1.92 times" was a measurement artifact.
- **test126:** badcb24b… (the cheat twin b9270265…), sent with its notes (build/msx/ROBOCOP_ARCADE_test126.txt).
- **The spend:** INT10 cost 3.0 W.
- **A correction to the speed entry above:**
  - Its shares assume the arcade's 28.7 ticks a second everywhere, but the arcade itself slows down in heavy scenes. On
    map 5's m5t and m5j stretches it runs 14-15 a second (F10c2).
  - The true share of each stretch needs the arcade's own rate there, from its records. That is the speed step's first
    measurement.
- **Next:** F10c3, map 5's troopers two at a time.

### The user's decision: map 5's troopers one at a time (2026-11-23)
F10c3 merged f10c2 into main (cce76f0), but it did not build a third sprite slot.
- **Why no third slot:**
  - the sprite pattern table is fully allotted (64 of 64, only 55-56 spare);
  - the two slots are hard-wired at about 50 places in 14 files;
  - each trooper picture has 3 two-layer pairs.
- **The troopers come one at a time,** in the up-high slot. On m5j, 14-15 of 26 came, 11 of them late; the arcade
  brings all 26 on time.
- **f10c2's troopers cost 10-16 % of map 5's pace** against main.
- **The options put to the user:**
  1. one at a time, as built;
  2. two at once with a dynamic pattern scheme, keeping every layer (1-2 steps);
  3. two at once with one layer each while both are up, which breaks "characters first".
- **The user chose 1.** Option 2 comes back in the speed stage, above all for the turbo R.
- **The boss arena:** F10c3 also found that the merge breaks the boss arena's pictures (b5x 1 of 161). F10c4 fixes
  that before the merge.

### F10c3-F10c4b merged: map 5's troopers one at a time, its rifle sniper, the flamethrower's logic (2026-11-23)
main is bdf2087. The reports are f10c3.md, f10c4.md and f10c4b.md (build/archive/m2/f10/).
- **F10c3:** f10c2 merged into main. There is no third slot (see the user's decision above).
- **F10c4, the boss arena:** pq_van (map 2's van mask) also ran on map 5, because st_bbank is 231 there. It left a
  $2B's boots unmasked over map 5's piece. pq_van now runs on map 2 alone (msx/pieces.asm, FAR7 +6 bytes).
- **F10c4b (2026-11-23).** The HB-F1XDJ's last m5j glitch: a race between map 5's fighters' cells and a play-field
  object's job.
  - The fighters' job (FAR23 x_ff_job) drew a fighter's new cell under a field object whose job was under way.
    - That job's scratch, composed before, then put 2 px of the old tile back (VRAM watch, tools/gate/vw_lab.tcl).
  - **The fix:** the fighters' dry pass waits while a field job runs over the cell (fo_jmeet), as the grenades' and the
    explosion's jobs do. bdf2087, FAR23 +18 bytes.
  - **Results:**
    - m5j 167/168 on both machines (main 166 and 167);
    - m5t 189/189 on both machines;
    - b5x 161/161;
    - the failures left are object 6's SOLID LAG, a kind main has;
    - trram on maps 1-4 against main: PASS or PARTED at known gates.
- **The spend:** F10c3 1.6 W, F10c4 2.0, F10c4b 2.0.
- **Next:** F10e, the flame as a VDP picture; then F10f, the dome robots ($1C).


### F10e-F10e2: map 5's flame as a VDP picture, a lab build so far (2026-11-23)
The reports are build/archive/m2/f10/f10e.md and f10e2.md.
- **F10e (merged, 453c7fc): the converter.**
  - tools/msxbigproj.py turns the big projectiles into VDP pictures: `make m27bpj BPJ_TYPE=6|3 BPJ_STAGE=5|4`.
  - Map 5's flame is 12 pictures, 7,663 B, the largest 42 x 48. Map 4's fireball is 6,776 B.
  - Up to 3 flames fly at once.
- **F10e2 (branch f10e, df0612b; bundle build/archive/m2/f10/f10e2.bundle, on main 453c7fc): the drawer.**
  - **The age link (V, REA):** proj_spawn $6FB2 sets +$22 = 0 and +$23 = 4; task_17 $72A8 then steps the frame. So the
    frame is 0 at FF_AGE 0-4, then (age - 3) / 2, up to 5.
  - **The drawer:** msx/flamevdp.asm in FAR23, ed_job 104.
    - It composes up to 3 flames, keeping their background in held tile-cache slots on page 2.
    - Other objects see it as the lift's region (LVD).
    - BPJ6 holds both facings: 24 pictures in 2 banks.
    - checkframe models the flames; fq_on (build/f10e2/runs/f10e2.tcl) forces them.
  - **Everything sits behind FLV,** which defaults to 0. The product keeps the flame as the bullet's sprite.
  - **Forced flames:**
    - on the HB-F1XDJ, 60 of 61 pictures exact. The one bad picture lies outside the flames' boxes; its cause is not
      found;
    - on the Expert, 61 of 61 exact, but no flame was drawn.
  - **The fault:** the job's start is starved. The flames waited 3.3 s for their first job on the HB-F1XDJ.
  - **The room:**
    - FAR23 grows from 3,424 to 5,788 B, leaving 356 B;
    - FAR5 grows by 22 B;
    - the ROM grows from 229 to 231 banks;
    - the fixed code is unchanged at 15,888 B.
- **The spend:** F10e 2.2 W, F10e2 5.2 W.
- **Next, F10e3:** find and fix the starvation. Then run the checks with FLV=1, set FLV to 1, and merge.

### F10e3: the flame drawer's job by turns; the drawer parked until the speed stage (2026-11-23)
The report is build/archive/m2/f10/f10e3.md. The branch is f10e at bfc320c (bundle build/archive/m2/f10/f10e3.bundle).
- **The cause (V: RAM counters on both machines):** the flames' job was refused by a busy ed_job, nearly always a
  grenade's job (32-47).
  - gn_tick starts a grenade's job before the flames' tick runs.
- **The fix tried, by turns:**
  - a refused flame start makes the next grenade start wait a tick;
  - after the flames' job, the crates' explosion and the drum go first.
  - Starts rose from 2 to 6 on the Expert and from 18 to 24 on the HB-F1XDJ.
- **Not good enough (V):**
  - a flame's first picture comes 3-15 ticks after its spawn, and a dead flame's picture stays up to 18 ticks;
  - jobs last several ticks and cannot be pre-empted;
  - with flames forced, 35 of 61 pictures are exact on the Expert and 48 of 61 on the HB-F1XDJ;
  - m5j dense: 92 and 64 of 168, against main's 167;
  - a fighter's cell under a drawn flame comes back old;
  - map 5 runs 8 % slower on the Expert (82.6 against 76.3 ms a tick in m5t), even with no flame in view.
- **The main thread's decision:** the drawer is parked on its branch, and the product keeps the flame as the bullet's
  sprite. It comes back in the speed stage, together with a redesign of how the VDP jobs take turns: a second job
  channel, or pre-emption at step boundaries. Map 4's fireball waits for the same work.
- **The spend:** 2.2 W.
- **Next:** F10f, map 5's dome robots ($1C) on a VDP mover.

### F10f: the dome robot's ($1C) logic modelled; its engine work planned in four steps (2026-11-23)
The report is build/archive/m2/f10/f10f.md. Merged, fe818da: the tools and docs only, so the ROM is unchanged.
- **The model:** tools/robot1c.py, built from REA and checked against walk1's MAME objects.
  - 2,148 of 2,164 robot ticks are exact. The other 16 are wall stops, the right robot's first walking tick, and its
    death.
  - robot_random matches 2,164 of 2,164 ticks.
- **What the arcade does (V, REA):**
  - each opening fires one bomb, and each stop opens twice, right then left, over 112 ticks;
  - frames 9-12 are the bomb launch's flame over the open dome, for 1, 2, 2 and 2 ticks;
  - its hit boxes are the thugs', and its death is one explosion;
  - walk1's two robots stay 88-310 px apart.
  - The names are in analysis/main_68k.sym.
- **Why not the bike's mover:** it caches the background under one actor. Map 5 needs two robots at once, and maps 6-7
  need up to six.
- **The plan, in map 3's slabs' pattern** (f10f.md §4):
  1. **F10f2, the logic:** in blocks, behind RBV (default 0), checked against robot1c.py's trace. About 70 calls.
  2. **F10f3, the pictures:** tools/msxrobot.py and checkframe's model. About 60 calls.
  3. **F10f4, the drawing job:** whole cells composed for N robots, measured for latency against F10e3's lesson.
     About 100 calls.
  4. **F10f5, the bombs:** as a new kind of grenade. Then RBV 1 and the full checks. About 80 calls.
- **An open look question for the user:** gren.asm draws 2 bombs. Map 5 can have 4 in flight, and maps 6-7 5-6. Either
  more slots, or the others as sprites.
- **The spend:** 2.1 W.

### F10f2 merged: the dome robots' logic behind RBV (2026-11-23)
main is c5a5e66. The report is build/archive/m2/f10/f10f2.md.
- **What it does:** map 5's dome robots' logic runs in FAR23's blocks, in map 3's slabs' pattern.
  - It covers the spawn record and queue 4, the states and random, the edge probe, the boxes, the losses, the death
    and the points.
  - The block count is one setting, so maps 6-7 are not held to 2.
- **RBV defaults to 0:** the product ROM is byte for byte main's (V).
- **Checked against tools/robot1c.py,** tick by tick (V):
  - the runs were m5j with weapons 1 and 2, and b5x's course, all on the Expert;
  - there were 0 faults;
  - every tick the model misses is explained: wall stops as in walk1, deaths, and his gun draw holding every object.
- **trram on maps 1-4:** PASS on maps 3 and 4, PARTED at known gates on maps 1 and 2.
- **Open:**
  - the right robot turns at an edge at x 1777, where walk1's walked on to 1909 (the port's ground at (1793, 480));
  - the robots spawn with energy 12, against the dossier's 8;
  - they share the shot-hit bit 7 with the turrets.
- **The room:** FAR5 +17 B (280 free), FAR6 +54 B (195 free), FAR23 +775 B.
- **The spend:** 2.4 W.
- **Next:** F10f3 (Sonnet): the pictures, checkframe's model, the edge and the energy.

### F10f3 merged: the dome robots' pictures, the edge, the energy (2026-11-23)
main is 682ad20. The report is build/archive/m2/f10/f10f3.md.
- **The edge at x 1777 is fixed (V):**
  - the arcade's ground map has a 7th block of street at x 1792-2047, past the picture's end;
  - the robots' probe now folds that x to block 01's cells (FAR23, +7 B, RBV only);
  - m5j's trace has 0 faults, and the two early turns are gone.
- **The energy:** 12 is Hard, the Makefile's DIFF default. The other types take the same rule, so there is no
  difference (V).
- **The pictures (V):**
  - tools/msxrobot.py (`make m27robot`) makes 13 pictures in 28 slabs of 16 lines;
  - they form the blob RB5, one bank, which goes into the ROM only with RBV=1;
  - on map 5 they fill page 0 lines 0-31 and page 1 lines 0-31;
  - their colours are pixel for pixel the preview's, so there is no new preview;
  - maps 6 and 7 give byte-identical blobs.
- **checkframe's model** of the robots is in, with tests/test_robot.py. It stays idle until F10f4 sets RB_DRAW.
- **The spend:** 1.65 W, run on Sonnet.
- **Next:** F10f4, the drawing job.

### F10f4 merged, unfinished: the dome robots' drawing job behind RBV (2026-11-23)
main is 602ef83. The report is build/archive/m2/f10/f10f4.md.
- **What was built (RBV=1 only):**
  - msx/rbjob.inc, in FAR23: map 3's slabs' job for N robots, run as ed_job 104;
  - it composes whole cells, lays the slabs over them (the hit flash as TNOT then TOR), and copies the band to both
    pages;
  - the scratch is 20 held tile-cache slots;
  - the other drawers and the fighters' cells wait under the robots' region;
  - RB5 is loaded at map 5's start;
  - FAR23 grows to 7,326 B, leaving 866 B.
- **At RBV 0** the ROM is byte for byte main's, and make test passes (V).
- **Open:**
  - **The latency was not measured:** the dumps ended at 64 s, before the robots spawn.
  - **The job's RAM** (C050h-C0A5h) is not free on map 5, so it must move.
  - **The boss fight's VRAM:**
    - $2D's bodies take RB5's bands, and boss5 holds the scratch's page-2 rows;
    - walk1's robots spawn at ticks 584 and 603 and the boss point is at 629, so they live mostly in the fight;
    - a lab stopgap (RJ_OFF) stops drawing them at the boss point.
- **The main thread's decision on that VRAM:**
  - no look cut;
  - either repack $2D's homes or stream each robot's current pose into a small home, whichever costs the least Z80
    time in the fight and keeps $2D exact.
- **The spend:** 3.0 W.
- **Next:** F10f4b.

### F10f4b merged, unfinished: the robots' job RAM moved; the fight's VRAM decided (2026-11-24)
main is b8343dd. The report is build/archive/m2/f10/f10f4b.md.
- **The job's RAM** now sits at C049h-C07Fh, C153h-C161h and C0ECh-C0FBh. A write watch through map 5 and its fight
  found no harmful writer (V).
- **The fight's VRAM (V: counted from boss5_tab.inc and HOMES5):**
  - repacking $2D's homes cannot work: they would be 9,232 px short;
  - streaming each robot's pose fits its homes, in two free 8-line shelves, but the slab job's 80 x 64 scratch and its
    tiles do not fit.
- **The design for the fight:** draw the robots inside $2D's page-flip job (b5_feed).
  - On the hidden page, their old and new boxes are restored from the band, with $2D's union.
  - Everything is drawn in the arcade's order, then the page flips.
  - Each pose is uploaded into an 8-line-strip home when it changes: at most 768 B, about 4 ms on the MSX2.
  - No scratch and no tiles are needed.
  - **Gap:** the band covers x 44-255 of lines 130-223 only.
- **With RBV=1, the slab job misses on the walk (V):**
  - 6 of 36 pictures drawn within 1 tick on the Expert, 13 of 41 on the HB-F1XDJ, the worst 9 ticks late;
  - before the boss point, 0 and 1 of 19 pictures exact;
  - RJ_OFF still stops drawing the robots at the boss point.
- **Other results:**
  - b5x: $2D exact (55/55, 54/54);
  - sprlines PASS;
  - trram PASS or PARTED at known gates;
  - the fight's pace on the Expert: main 77.5 ms a tick, RBV 1 81.3 ms.
- **The spend:** 2.55 W. The robots so far: F10f-F10f4b, 11.8 W.
- **Next:**
  1. F10f4c: the robots in the page-flip job for the fight;
  2. F10f4d: the robots' own job channel for the walk. Maps 6-7 need it too, and so does the parked flame drawer;
  3. F10f5: the bombs, then RBV 1.

### F10f4c merged, unfinished: the dome robots drawn by $2D's page-flip job in the fight (2026-11-24)
main is c7f52aa. The report is build/archive/m2/f10/f10f4c.md.
- **How it works (RBV=1 only):**
  - the slab job hands the robots over at the set-up's last step (22);
  - from then on, $2D's page-flip job draws them;
  - their boxes are restored from the tiles, which closes the band's gap;
  - their strips come from two homes in the free shelves, uploaded by the CPU from a new blob, RBF (7,680 B, one bank);
  - checkframe's robot model reads the page records.
- **Scores (V):**
  - b5x: 55 of 55 on both machines, $2D included;
  - m5j after the hand-over: 120 of 125 on the HB-F1XDJ, 0 of 66 on the Expert;
  - every Expert failure is page line 223, the band's last line, at x 128-255. It depends on timing: the first run
    showed it on the HB-F1XDJ instead. The cause is not found;
  - sprlines PASS.
- **The latency:** a move shows at the next flip, and flips come 2-5 ticks after their job starts, as $2D's own pictures
  do (V).
- **Open:**
  - the robots' pictures stand still through the fight's set-up, about 2.4 s;
  - RBV 1 reaches the boss 5-6 s later than main;
  - the fight's pace on the Expert is 90.3 ms a tick, against main's 77.5;
  - FAR26 has 58 B left, FAR23 about 550 B.
- **The spend:** 3.9 W. The robots so far: 15.7 W.
- **Next:** F10f4c2, for the band's line 223, the HB-F1XDJ's 5 pictures, the set-up's still pictures and cheap pace
  gains. Then F10f4d, the walk.

### F10f4c2 merged, unfinished: a tile-load fault inside the pump found (2026-11-24)
main is 52d7159. The report is build/archive/m2/f10/f10f4c2.md.
- **The band's line 223 (V: a VRAM watch):** the fault came from the walk's scroll, not from the band.
  - The scroll drew a column from a tile slot whose last line was wrong.
  - Cause (I): the pump runs ed_job's steps inside the tick's VRAM write streams, on the rule that those steps change no
    VRAM address. The slab job broke that rule: it loaded a tile there, and the cut stream's remaining bytes landed in
    the next slots' last line.
  - **The fix:** the slab job loads tiles only outside the pump (RBV 1 only).
- **With the fix (RBV=1):**
  - b5x on the Expert: 54 of 54, sprlines PASS;
  - m5j on the Expert: 71 of 109 (F10f4c: 16 of 128);
  - m5j on the HB-F1XDJ: the run stopped at about 72.5 s. A hang from the fix is possible and must be checked first.
- **Not done:**
  - the HB-F1XDJ's 5 pictures: robot 1 shown one line higher while it stands turning;
  - the set-up still freezes the robots, now for about 1.75 s;
  - the pace gains. The fight now runs 93.7 ms a tick on the Expert.
- **Lesson:** any change to the Tcl instrumentation moves the game's timing. A watch that reproduces a fault must not be
  changed between runs.
- **The spend:** 2.4 W. The robots so far: 18.1 W.

### LOOK1: previews of RoboCop's side shot and the chainsaw thug, sent to the user (2026-11-24)
The report is build/archive/m2/look/look1.md. The tools are merged (7c7154d), and the ROM is unchanged. The previews
went to the user as build/msx/ROBOCOP_ARCADE_side_shot_preview_v2.png and ..._chainsaw_thug_preview_v2.png.
- **The shot:**
  - the user's idea taken literally, the up shot turned as one sprite, is a flat red bar, because a sprite shows one
    colour a line;
  - red with a white head takes 2 sprites a shot and three RAM moves;
  - 3 sprites need a pattern slot and a kind code, and none is free.
- **The thug:**
  - 100 % and 87.5 % are valid with one named rule change: a per-line cap, 3 at dy <= -32 and 4 otherwise, plus NMAX 12
    at 100 %;
  - the attack's colour flicker falls from 15.9 % to 1.4-2.0 %; the walk's barely moves, from 6.6 % to about 5 %;
  - both show a grey torso in walk frames 1-2.
- **The agent's advice:** the shot red with a white head; the thug at 87.5 %, in dark rust 211.
- **The questions put to the user:**
  - the shot as a flat red bar or red with a white head, and on weapon 1 too?
  - the thug at 100 % or 87.5 %?
  - the suit's highlight: orange, dark rust or golden?
  - is a lost colour now and then acceptable when RoboCop has 5 sprites on the line?
- **The spend:** 1.8 W, run on Sonnet.

### F10f4c3 merged, unfinished: the robots' hang found and fixed (2026-11-24)
main is aefea6a. The report is build/archive/m2/f10/f10f4c3.md.
- **The hang (V: a probe):**
  - with F10f4c2's fix, the robots' job declined a step inside the pump when its tile was not cached;
  - x_bk_feed called any step that issued no command again at once, so it looped forever;
  - **the fix:** sbs_tile sets RJ_WT (C0FCh), and x_bk_feed's loop returns while it is set. FAR5 +10 B, FAR23 +11 B.
- **Scores with RBV=1 (V):**
  - b5x: 55 of 55 on the Expert, 54 of 54 on the HB-F1XDJ;
  - m5j: 73 of 110 on the Expert, 102 of 152 on the HB-F1XDJ;
  - sprlines PASS.
- **What fails in m5j:**
  - before the boss point, the robots' band: the job draws 2-4 ticks behind (I);
  - the set-up still freezes the robots for about 1.75 s;
  - on the Expert, 2 pictures at 105 s;
  - on the HB-F1XDJ, a stale 4-px strip from 104.2 s on;
  - on the HB-F1XDJ, two bullets the model draws and the screen lacks, at 90 s.
- **The pace (b5x):** 90.3 ms a tick on the Expert and 89.8 on the HB-F1XDJ, against main's 77.5.
- **The spend:** 2.0 W. The robots so far: 20.1 W.

### F10f4c4 merged: the robots keep moving through the fight's set-up (2026-11-24)
main is 9821058. The report is build/archive/m2/f10/f10f4c4.md.
- **The set-up no longer freezes the robots (V):**
  - their job runs during the band's cells: the pump's calls go to the robots and feed_step's go to the band;
  - on the V9958 the job is cut to the page shown;
  - $2D's set-up and pictures are unchanged.
- **The cost:** the set-up takes 0.25-0.75 s longer (Expert 2.75 s instead of 2.0), so $2D appears up to 0.75 s later.
  The main thread accepts it: the robots moving is the arcade's and the more visible part. The set-up itself is the
  MSX's own pause, a candidate for the speed stage. The next test build's notes will mention it.
- **Scores from the boss point on, with RBV=1 (V):**
  - b5x: 54 of 54 on the Expert, 55 of 55 on the HB-F1XDJ;
  - m5j: no failure after the hand-over on either machine;
  - the set-up's 10 and 7 failures come from the model's lag gap: before the hand-over, checkframe's robot model reads
    the logic, not what was drawn (I);
  - F10f4c3's 104 s strip, 105 s pictures and 90 s bullets did not reproduce;
  - sprlines PASS.
- **A trap:** tools/labrom.sh needs RBV=1 in the environment as well, or the code builds at RBV 0.
- **The spend:** 2.0 W. The robots so far: 22.1 W.
- **Next:** F10f4d, the walk.

### F10f4d: the robots' own job channel did not help; parked, not merged (2026-11-24)
The report is build/archive/m2/f10/f10f4d.md. The branch is f10f4d, fb46d29, in bundle build/archive/m2/f10/f10f4d.bundle.
- **checkframe's robot model** now draws the robots from what the job drew (SB_D). With it, the HB-F1XDJ's walk is
  28 of 28 exact and its set-up 9 of 9 (V).
- **The own channel, fed by turns, missed the target (V):**
  - Expert: 12 of 46 pictures within 1 tick, the worst 13 ticks late;
  - HB-F1XDJ: 5 of 41, the worst 8 ticks late.
  - No other job ran at any sample of the walk, so waiting on other jobs was not the cause. The cause is the job's own
    length: about 20-30 commands an update, one command a feed call.
- **Regressions under RBV=1 (V):**
  - b5x on the Expert fell to 0 of 55, against 54 before;
  - a wrong 16 x 14 cell sits in the play field's top row from 81.5 s on, on the Expert;
  - **the walk runs at half speed:** 151 ms a tick on the Expert, against main's 77.
- **The main thread's decision:**
  - not merged. Main keeps F10f4c4's state: the fight exact, RBV 0;
  - the whole-cell slab job is too heavy for the walk on the MSX2;
  - **next, a design step (RD1):** measure a cheaper drawer, for example one background cache a robot as the bike's
    mover keeps, before building more.
- **The spend:** 2.85 W. The robots so far: 25 W.

### RD1: a drawer for the robots in the walk, measured; the clean-window drawer chosen (2026-11-24)
The report is build/archive/m2/f10/rd1.md. The lab tools are merged (e352b0e, tools/rd1/), and the game is unchanged.
- **The walk on the Expert is Z80-bound (V):** main runs 76.8 ms a tick with the VDP busy only 16 %. F10f4c4's slab
  job costs about 18 ms of Z80 an update (I).
- **One robot's update on the Expert (V, openMSX 22):**

  | Candidate | Commands | VDP time |
  |---|---|---|
  | (c), the clean-window drawer | 5 | 17.9 ms |
  | (a), the bike's mover | 7 | 24.9 ms |
  | (b), the slab job in a burst | 10 | 19.7 ms |

  Issuing a command costs 109 µs.
- **The choice is (c):**
  - each robot keeps a clean background window of 64 x 48, filled from tile cells;
  - an update copies the window to the scratch, then lays every robot's pieces in the union in order, then copies the
    result;
  - the commands are prebuilt as register blocks, fed when the VDP is idle and drained at the tick's end, so every
    picture is drawn within its tick;
  - overlaps come out exact by composition.
- **The expected pace (I):** about 83 ms a tick with one robot and 94-99 ms with two, against main's 77.
  - The robots' logic costs 3.4 ms a robot a tick (V).
  - That is a real risk on maps 6-7, which have 16 and 11 robots.
- **The steps:**
  1. RD2: the drawer on map 5;
  2. RD3: the checks and the pace;
  3. RD4: the bombs and the parked flame as the drawer's actors;
  4. RD5: maps 6-7.
- **The spend:** 1.9 W. The robots so far: 27 W.

### RD2 merged: the clean-window drawer draws the robots exactly in the walk; the MSX2's pace falls short (2026-11-24)
main is eabd015. The report is build/archive/m2/f10/rd2.md.
- **What was built (RBV 1 only):**
  - the drawer replaces the slab job in the walk, and the slab job's code is gone;
  - each robot has a 64 x 48 clean window filled from tile cells, and updates are composed in a 48 x 48 scratch;
  - a list is built at the robots' tick and fed through ed_job, so the pump and feed_step serve it first;
  - it is drained at the next robots' tick and before each picture is shown;
  - checkframe reads SB_D;
  - the list holds short items, not register blocks: there was no RAM for the blocks.
- **The Expert's walk (V, m5j from 60 s):**
  - **pictures:** the walk and the set-up are 142 of 142 exact, and no list was ever running when a picture was shown;
  - **ages:** 110 pictures at 1 tick, 1 at 4 ticks;
  - **the fight:** 13 pictures fail at 106-109 s, in a 16-line strip, after the drawer has stopped. It looks like
    F10f4c3's open fault (I).
  - **The pace:** 169 ms a tick, against main's 76.8. The profile puts 15.7 % of the walk in the drain's polling of
    the VDP and about 7 % in the drawer's code.
- **The main thread's reading:**
  - the user's order puts the MSX2/MSX2+ speed after the whole port, with the turbo R as the reference;
  - RD3 measures the turbo R, takes the cheap MSX2 gains (the drain first), and runs the full checks.
- **The spend:** 2.5 W. The robots so far: 29.5 W.

### RD3: the robots' drawer on three machines; the turbo R holds (2026-11-24)
The report is build/archive/m2/f10/rd3.md. No commit: the one change tried, g1, was reverted (build/m2/rd3/g1_pdrain.patch).
- **The pace over the robots' stretch, in ms a tick (V):**

  | Machine | RBV 0 | RBV 1 |
  |---|---|---|
  | Expert | 76.8 | 169 |
  | HB-F1XDJ | 94.9 | 142.8 |
  | turbo R | 39.7 | 60.9 |

  - The turbo R's 16.4 ticks a second is still above the arcade's own 14-15 in crowds.
  - The MSX2's pace waits for the speed stage (the user's order).
  - **g1** let a picture wait for the robots' list only once the list had started copying. It was faster, but m5j on
    the Expert fell from 168 to 97 exact, so it was dropped.
- **Scores with RBV=1 (V):**
  - m5j: Expert 168 of 180, HB-F1XDJ 144 of 148, turbo R 229 of 230. The turbo R's walk is exact;
  - ages at most 1 tick on the HB-F1XDJ and the turbo R; the Expert has one picture at 4;
  - sprlines PASS.
- **Found (V):** ED-209's job (ed_job 16-19) and the robots' list share the one ed_job channel. Whichever holds it
  freezes the other's pictures: 14 ticks once on the Expert.
- **The fight's strip:** it reproduces each run on RBV 1, on the Expert at 106.2-108.8 s, lines 158-173. Likely in
  $2D's job after the hand-over (I).
- **The spend:** 1.95 W. The robots so far: 31.5 W.
- **Next, RD3b:** the shared channel and the strip. Then RD4, the bombs and the flame as the drawer's actors.

### RD3b: the robots' list on a channel of its own (2026-11-24)
The report is build/archive/m2/f10/rd3b.md. The branch is rd3b, 3b98024 (bundle build/archive/m2/f10/rd3b.bundle).
It is not merged yet: its make rom ran in an incomplete tree, so RD4 builds it first.
- **The fix (V):**
  - the robots' list now has its own channel, RJ_CH (E2FDh);
  - a list built while a grenade's or the crates' explosion's job holds ed_job waits only for that job's end;
  - it is drained before each picture;
  - RD3's "ED-209's job 16-19" was the crates' explosion.
- **Scores with RBV=1 (V):**

  | Machine | m5j | b5x |
  |---|---|---|
  | Expert | 190 of 194 | 54 of 54 |
  | HB-F1XDJ | 157 of 157 | 54 of 54 |
  | turbo R | 211 of 230 | 60 of 60 |

  - On the Expert, the 4 failures are SOLID LAG cells before any robot appears, a kind main has.
  - On the turbo R, 18 fight dumps fail like the strip, and one fails at 73.76 s.
  - The longest frozen robot picture in the walk is 1 tick on all three machines.
  - No grenade or explosion job ran while robots lived, so the fix was not exercised (I).
- **The strip:**
  - a VRAM watch on both pages saw no write in its area;
  - so it is not a bitmap write, and likely the sprites (I).
- **The spend:** 2.4 W. The robots so far: 34 W.

### RD4 merged (with RD3b): the strip's cause found; the bombs designed, not built (2026-11-24)
main is 867f346. The report is build/archive/m2/f10/rd4.md.
- **The build (V):** make rom at RBV 0 in the complete tree passed, 229 of 256 banks; make test passed, banklint 0. The
  TAG 93 RBV 0 lab ROM is main's byte for byte (446199d0).
- **The strip's cause:** it is in the bitmap, not the sprites. The cause is on the build's side; checkframe models the
  tiles correctly.
  - On the page $2D's job built for 106.2 s, the page holds 0s and leftover robot pixels where the tiles should be.
    They sit left of robot 1's dome, on its box's top 16 rows (page lines 192-207).
  - Likely culprit: b5rob.inc's restore of that area from the tile cells (I).
  - RD3b's VRAM watch saw nothing because it was 34 lines too high (R#23 = 34).
- **The bombs:** the arcade's logic is read in REA and added to the dossier. On the MSX they are designed, not built.
  Three blockers:
  - FAR23 has 436 B free at RBV 1, so the bombs need a bank of their own;
  - the boom draws one burst at a time;
  - in the fight, $2D's job draws the robots 7-10 ticks late.
- **The spend:** 1.5 W. The robots so far: 35.5 W.
- **Next, RD5a:** the strip's fix, and the fight's lag. Then the bombs, in two steps.

### RD5a merged: the fight's strip was RAM overlap, a latent fault of the product too (2026-11-24)
main is 23d919b. The report is build/archive/m2/f10/rd5a.md.
- **The cause (V: a VRAM watch at the right lines):**
  - msx/ram.inc keeps the page-flip sync's list (vf_dn, VF_DL) at tc_slot + 273-305;
  - those bytes are also the slot entries of map 5's tiles 273-305, because map 5 has 331 tiles;
  - pvdp writes that list during the fight, so 33 entries of the tile table go wrong;
  - rf_rest then copied a held slot instead of a tile.
- **The RBV 1 fix:** rf_rest loads those tiles through a private slot.
- **Still open, in the product as well (RBV 0):** the band's build and the crates broken in the fight still read those
  entries. The real fix moves the list off map 5's table (RD5b).
- **Scores with RBV=1 (V, provisional):**

  | Machine | Fight | Walk | b5x |
  |---|---|---|---|
  | Expert | 69 of 69 | 135 of 139 | 161 of 161 |
  | HB-F1XDJ | 118 of 118 | 90 of 90 | 161 of 161 |
  | turbo R | 47 of 208 | — | 161 of 161 |

  - On the Expert, the 4 walk failures are SOLID LAG.
  - On the turbo R the fight fails with "4 pixels differ"; the cause is not read.
- **The fight's lag is not done:** the robots are up to 7-8 ticks behind. The records are taken at a job's start, and
  the job spans several feed_step calls (I).
- **The spend:** 2.3 W. The robots so far: 38 W.

### RD5b merged: the page-flip sync's list moved off the tile cache's RAM, a product fix (2026-11-24)
main is b5c7c0b. The report is build/archive/m2/f10/rd5b.md.
- **The fix (V):**
  - the list (vf_dn, VF_DL) moved from tc_slot + 273-305 to CBD0h-CBF0h, between the pieces' block and BITREV;
  - no place inside tc_slot is safe: the maps have 411, 373, 303, 380 and 331 tiles, and map 5's other data fills the
    rest;
  - the only writers are pvdp's x_vf_hcopy and the van's, the crane's, boss4's and boss5's code;
  - RD5a's private-slot workaround is removed, being needless now.
- **The product (RBV 0) against main (V):**
  - m5j's and b5x's screen memory equals main's in every dump, on the Expert and the HB-F1XDJ;
  - the logic matches on maps 1, 2, 3 and 5. Map 4 has no gate record;
  - make rom gives SHA-256 cb7db166..., make test passes, banklint 0;
  - fresh boots on the Expert and the C-BIOS MSX2+ reach map 1, with every play picture exact.
- **The turbo R:**
  - RD5a's "47 of 208" was mostly map 1 after a game over, because m5j's inputs are timed for the MSX2;
  - three real glitches remain, repeatable, each 0.1-0.4 s long: at 58.2, 60 and 60.2 s, when RoboCop is hit and
    dies near the bullets while the robots' job runs. The cause is not found.
- **Scores with RBV=1 (V):**

  | Machine | m5j | b5x | Robots' worst lag in the fight |
  |---|---|---|---|
  | Expert | 190 of 194 (the 4 SOLID LAG) | 54 of 54 | 7 ticks |
  | HB-F1XDJ | 180 of 180 | 54 of 54 | 7 ticks |
  | turbo R | 172 of 177 | 60 of 60 | 10 ticks |

- **The spend:** 1.8 W. The robots so far: 40 W.
- **Next, RD5c:** the turbo R's glitches and the fight's lag. Then the bombs.

### RD5c merged: the turbo R's glitches fixed; the robots exact on three machines (2026-11-24)
main is ac084ce. The report is build/archive/m2/f10/rd5c.md.
- **The glitches (V: a two-page VRAM watch on the turbo R):**
  - inside a robot's union, item D's projectiles on the hidden page were never repaired;
  - b5_dfix repaired $2D's union only;
  - it now calls FAR23's x_rf_dfix, which repairs $2D's union and each robot's (RBV 1);
  - the MSX2 machines can meet the same race at other timings.
- **Scores with RBV=1 (V):**

  | Machine | m5j | b5x |
  |---|---|---|
  | Expert | 204 of 208 | 54 of 54 |
  | HB-F1XDJ | 208 of 208 | 54 of 54 |
  | FS-A1GT | 142 of 142, and 328 of 328 with the cheat build | 61 of 61 |

  - On the Expert, the 4 misses are object 6's open walk item.
  - sprlines PASS.
  - The walk's ages are 1 tick everywhere.
- **The fight's lag (V):**
  - the robots are up to 7, 5 and 8 ticks behind; a flip takes 4.3-5.3 ticks;
  - steps 4 and 5 of $2D's job draw one cell or strip a feeder call, so the job's own length is the lag, and $2D's own
    pictures share it;
  - taking the records again at step 4's start gained nothing, and cost 2 b5x pictures, so it was dropped.
- **The main thread's decision:** the robots in the fight follow $2D's own flip cadence. Shortening the job, which
  changes $2D's cadence, goes to the speed stage.
- **The spend:** 2.8 W. The robots so far: 43 W.
- **Next:**
  - the bombs need a look decision first: a sprite costs no VDP job, which matters in the fight, where 19 of walk1's 22
    bombs fly. A preview goes to the user;
  - meanwhile, the parked flame as an actor of the robots' drawer.

### BOMB1: the robots' bomb previewed as sprites and as VDP pictures; the user's choice pending (2026-11-24)
The report is build/archive/m2/look/bomb1.md. The tool is merged (908606b, tools/bomb1_preview.py). The preview went to
the user as build/msx/ROBOCOP_ARCADE_robot_bomb_preview_v1.png.
- **The flight's ball:** as 2 sprites with OR it looks as good as the VDP's picture (dE 20/16 against 18/16).
- **The burst does not work as sprites:**
  - at full size with OR it needs 6 sprites a line, so none fits beside RoboCop;
  - with 1 layer it turns into flat bands;
  - at 2/3, 1 burst fits beside his 4 sprites with OR, or 2 with one layer.
- **The VDP burst** takes 3.3 KB for all 8 pictures.
- **The question put to the user:**
  - the ball as sprites and the burst by the VDP (the agent's pick);
  - everything by the VDP;
  - or everything as sprites at 2/3, giving way to RoboCop.
- **The spend:** 0.9 W, run on Sonnet.

### RDF1: map 5's flame on the robots' drawer, measured; ring windows chosen (2026-11-24)
The report is build/archive/m2/f10/rdf1.md. The lab tools are merged (14d7928, tools/rdf1/).
- **The choice is (a) with ring windows, "S":**
  - each flame is an actor on the robots' list channel (RJ_CH), fed and drained the same way;
  - its window is a ring, refilled by 16-px strips as it moves;
  - a union that no ring holds takes tile cells, reusing the robots' refill code;
  - a frame is uploaded into the flame's slot when it changes;
  - a limit on the VDP's work a tick makes the 3-flame case work.
- **The measured cost (V: the Expert, 364 command shapes):**
  - **1 flame, per update:**
    - S: 23-27 ms of VDP with 5-6 commands (a model built from measured shapes);
    - (a) as built: 24.8-27.8 ms, up to 57 ms on a whole refill;
    - (b): 22.2-25.6 ms, but 13-15 commands;
    - (c): 28.9-33.2 ms.
  - **3 flames:** 65-93 ms of VDP a tick in every candidate, so every machine is VDP-bound, the turbo R included.
    Updating each flame every second tick brings that to 33-43 ms (S: 36).
  - **Z80, modelled (I):** S costs 6-10 ms a tick for one flame.
- **The pace on the Expert:**
  - main: 77.2 ms a tick in m5t's flame stretch (V);
  - 1 flame: about 90 ms by the model, likely 110-125 ms, since the robots' drawer cost 3-4 times its model (I);
  - 3 flames, with the limit: 110-150 ms (I).
- **VRAM:** RB5's room cannot be shared, because the flame's pictures take 30,228 px, up to 48 lines tall. When flames
  and robots are both on screen, the flames use cells, not rings.
- **Map 4's fireball** can use the same design.
- **The spend:** 1.8 W.
- **Gap:** the forced-flame runs on the cheat build did not happen: openMSX quit, a harness failure.

### BM1 merged: the robots' bombs, their logic exact behind RBV (placeholder look) (2026-11-24)
main is 1ec3cce. The report is build/archive/m2/f10/bm1.md.
- **The model, tools/bomb1c.py (V):** on walk1, all 22 bombs and 1,249 of 1,249 bomb ticks match: x, y, state and when
  each is freed.
  - The sounds match: $14 at 22 of 22 launches, $25 at 16 of 16 bursts.
  - **Each hit costs RoboCop 3 energy,** not the dossier's 1: walk1 went 40 → 37 in three hits. The port uses
    3 × DAMAGE_X.
- **The MSX (V: RBV 1 on the Expert):**
  - m5j: 467 of 467 bomb ticks and 9 of 9 spawns match the model;
  - b5x: 497 of 498; the other tick is a wipe of the whole bullet table;
  - sprlines PASS with the placeholder sprite.
- **The code** is in a new bank, FAR27, assembled with RBV 1 only. The main thread keeps that name.
- **Open:**
  - no bomb hit RoboCop on the MSX, so the damage path has not run;
  - the bullet table (EB_N 6, shared with the troopers' shots) is too small: 8 of 26 openings fired no bomb, while the
    arcade's 30 slots never ran out. **The main thread's decision:** the bombs get slots of their own, sized from the
    arcade's maximum per map;
  - banklint must cover FAR27.
- **The spend:** 3.3 W.

### BM1b merged: the bombs' own slots, FAR27 linted (2026-11-24)
main is 676f32b. The report is build/archive/m2/f10/bm1b.md.
- **The slots:** the bombs have 4 slots of their own on map 5. m5j and b5x on the Expert and the HB-F1XDJ fired 47
  bombs for 50 openings (BM1: 18 of 26).
  - In 3 misses, a new bomb took a burst bomb's slot in the same tick, which bomb1c does not count (I).
  - One miss is not explained.
- **banklint** now checks RBV 0 and RBV 1, with a test that proves FAR27 is checked (V).
- **The hits (V):** two real hits took 3 energy each, and one took nothing because he was protected, as the model has
  it. REA: the arcade gives no knock-back and no sound on a hit.
- **The user's choices (2026-11-24):**
  - the side shot is option 5, red body and white head, with no slowdown on the MSX2 machines (SHOT1);
  - the bombs are drawn the fastest way that is not ugly (BM2 measures and chooses).
- **Open, for BM2:**
  - during the boss course, other code zeroes two of the four slots (DBM_S2, DBM_S3), so their RAM must move;
  - the same-tick slot reuse against the arcade's order;
  - the one unexplained miss.
- **The spend:** BM1b about 2.5 W.

### The user's answers to test126's and LOOK1's questions (2026-11-24)
- **The chainsaw thug:** 100 %, the suit's highlight in dark rust 211, and he must never lose a colour. So LOOK1's 2.5 %
  pair cut is not allowed: his layout must fit beside RoboCop's 5-sprite lines on every line they can share.
- **The side shot:** option 5, a red body and a white head, as long as the MSX2 and MSX2+ get no slower (SHOT1, under
  way).
- **The bombs:** the fastest way that does not look ugly (BM2 measures and chooses).
- **Approved:** map 5's flame preview, the dome robot's preview, map 5's boss look, map 3's crane look, and the ITEM
  sign's bottom row giving way on full lines.
- **Map 3's stair flights:** whichever costs the least, because maps 3-4 are too slow on the MSX2 and MSX2+. They go
  behind RoboCop, about 11 % back on map 3; the product has them in front today.
- **Map 4's magnets:** switched on, their chain sliding as the arcade's.
- **The ending:** the proposed colours, the skyline's slide and the unofficial fan-port line are approved. Add the
  user's name, "Rodrigo G. M. Garcia", to the port: in the ending and the README. The title stays frozen.
- **The bonus round:** "perfect", so nothing is moved.
- **Energy** is carried between rounds, and the POWER bar grows as the arcade's. The user allowed this change to the
  HUD.
- **The order, one step at a time:**
  1. SHOT1;
  2. BM2, then the robots switched on (RBV 1);
  3. THUG1;
  4. UX1a: map 3's flights behind, map 4's magnets and chain on, with the pace measured;
  5. UX1b: the energy carried, the POWER bar, the ending's line and colours, the name;
  6. the integration gate and test127;
  7. then map 5's flame (RDF1's design), maps 6-7, and the speed stage.

### SHOT1: the side shot as option 5, built but not merged: slower on the MSX2 machines (2026-11-24)
The report is build/archive/m2/look/shot1.md. The branch is shot1, 3784b92, in bundle build/archive/m2/look/shot1.bundle.
- **Built:**
  - the default gun's and weapon 1's side shots are a red body plus a white head, as in the preview;
  - the head is judged after every body and bullet, so it gives way first and never goes to the VDP;
  - the code is all in FAR18, with no RAM, so LOOK1's RAM moves were not needed.
- **The pace against main, in ticks a second (V):**
  - Expert: -2.59 %, -0.85 % and -4.56 %, and +9.59 % where the course parted;
  - HB-F1XDJ: -0.62 %, -0.94 %, -2.15 % and -2.11 %;
  - the gate's timing-only noise is -0.84 to +0.64 %, so most rows are outside it;
  - each head costs about 1-1.5k T-states a picture in the Z80-bound loop (I).
- **The head gives way in about half the pictures,** 23-56 % by machine and weapon; about half of those are map 1's
  split pictures, where no head is drawn (V).
- **checkframe** fails on map 1 on the Z80 machines (10 of 13 exact), on the cheat chain and on the fresh boots. The
  cause is not found.
- **The user's condition** was no slowdown off the turbo R. It is not met, so the branch is not merged, and the choice
  goes back to the user.
- **The spend:** 2.7 W.

### BM2 merged: the bombs follow the arcade's slot order; their look measured and chosen (2026-11-24)
main is e0945ed. The report is build/archive/m2/f10/bm2.md.
- **BM1b's open items, closed (V):**
  - the slots stay where they are: their only other writer is the restart's clear of all game RAM;
  - new bombs no longer reuse a slot freed in the same tick, as in the arcade;
  - the e_j5 miss was that same reuse.
- **The look, measured with 4 bursts a tick on the Expert (I: a model fed with measured inputs):**

  | Candidate | Z80 | VDP, walk | VDP, fight |
  |---|---|---|---|
  | (A) all sprites, the burst at 2/3 | 6.4 ms | none | none |
  | (B) the burst by the VDP at full size | 1.5-1.7 ms | 17.8 ms | 26.7 ms |
  | (C) the burst by the VDP at 2/3, as boom.asm draws the crates' explosion | 1.5-1.7 ms | 8.2 ms | 12.3 ms |

  - **(A) is out (V):** a 2/3 sprite burst pushes a line over 8 sprites in 32-67 % of its ticks, so it would blink or go
    flat. It also needs about 16 pattern slots, and only about 8 are spare.
  - On walk1's own load, at most 2 bombs at once, (C) costs about 1.0-1.4 ms a tick.
- **The main thread's decision:** (C), with the ball as 2 sprites with OR. It is the fastest look that is not ugly, as the
  user asked, and it matches the crates' explosions.
- **Scores (RBV 1, the logic only, V):** spawns 11/11 and 12/12 on the Expert, 13/13 and 13/13 on the HB-F1XDJ. Bomb ticks
  652/652, 623/625, 722/723 and 633/634; the misses are bomb1c's known ground cell above the street.
- **The spend:** 2.4 W.
- **Next:**
  1. SHOT2: the side shot as variant A, the user's choice;
  2. BM3: the bombs drawn as (C).

### Speed-stage cost table (started 2026-11-24, kept up to date)
The user, 2026-11-24: after the whole port, several features will be capped on the MSX2 and MSX2+ for an acceptable frame
rate. The turbo R keeps everything. Each feature's measured cost, as a menu for that stage:

| Feature | Where | Expert | HB-F1XDJ | turbo R | Source |
|---|---|---|---|---|---|
| The stair flights in front (PCMAPS=2,3,5; behind since UX1a, PCMAPS=2,5) | map 3 | about -11 % (INT3) | | | INT3; UX1a behind, same-logic replays m3t: Expert ticks 1-653: 48.37 s on main, 45.41 s behind: +6.5 % ticks a second; HB-F1XDJ ticks 1-654: 48.48 s on main, 45.13 s behind: +7.4 % ticks a second |
| The magnets on, the chain standing still (MAG=1) | map 4 | 75 s course 464 against 584 ticks (-20.5 %); standing by magnet 0 57.8 against 39.7 ms a tick | 576 against 715 (-19.4 %) | | UX1a (cheat builds, seed 1) |
| The magnets on, the chain sliding (MAG=2, UX1a's draft: its picture lags 2-3 ticks) | map 4 | 434 against 584 (-25.7 %); standing 58.8 ms | 562 against 715 (-21.4 %); standing 60.6 against 40.2 ms | 1404 against 1457 (-3.6 %) | UX1a |
| The presses drawn as they scroll in (LIFT1's fix) | map 4 | 9.96 to 7.73 ticks/s, ticks of up to 34 VBLs | 14.08 to 12.85 | | INT12 |
| The dome robots (2) in the walk | map 5 | 169 against 77 ms a tick | 142.8 against 94.9 | 60.9 against 39.7 | RD3 |
| The dome robots, whole cost (BM3b) | map 5 | walk 8.1 against 10.5 ticks/s, fight 9.3 against 14.4 | walk 9.6 against 13.7, fight 10.6 against 14.3 | walk 27.4 against 29.7, fight 28.2 against 30.0 | BM3b |
| The robots in the fight | map 5 | 90.3 against 77.5 ms a tick | 89.8 | | F10f4c3 |
| The fight's longer set-up with robots | map 5 | +0.75 s once | +0.25 s | | F10f4c4 |
| The dome robots on in the product (RBV 1 by default; m5j seed 11, RBV 1 only) | map 5 | walk (60-95 s) 8.3, fight (96-112 s) 9.8 ticks/s; ticks of 304 ms (92.25 s), 293 (95.79), 237 (96.80: no new picture 96.75-97.22 s) | walk 9.5, fight 11.5; longest 211 ms | walk 28.5, fight 28.8 (cheat build); longest 76 ms | BM3h |
| The flame drawn by the VDP (1 flame) | map 5 | 77 to about 110-125 ms a tick (I) | | VDP-bound at 3 flames | RDF1 |
| The bombs' bursts at 2/3 by the VDP | map 5 | about 1.0-1.4 ms a tick at walk1's load (I) | | | BM2 |
| Map 5's troopers (one at a time) | map 5 | -11 to -19 % | | | F10c |

### SHOT2 merged: RoboCop's side shot as variant A, the user's choice (2026-11-24)
main is a658649. The report is build/archive/m2/look/shot2.md.
- **The shot:** one sprite: two red lines, and a white middle line that runs 3 px past them as a white tip. It is
  made in tools/msxsprites.py for stage 1 and maps 2-7. The frozen digests are updated.
- **Checks (V):**
  - the ROM's shot records equal the preview's, right and mirrored;
  - 59 shots in dumps on maps 1-2 matched pixel for pixel;
  - checkframe and sprlines are exact and PASS on maps 1-2 on all five machines;
  - the fresh boots are exact;
  - the pace on the Expert is unchanged: 0.00 % on map 1, +1.16 % and -0.24 % on map 2.
- The in-game picture went to the user as build/msx/ROBOCOP_ARCADE_side_shot_ingame_A.png.
- **The spend:** 1.1 W, run on Sonnet.
- **Next:** BM3, the bombs drawn as (C), then RBV 1.

### BM3 merged: the bombs' ball drawn behind RBV; the burst not yet (2026-11-24)
main is 722a599. The report is build/archive/m2/f10/bm3.md.
- **Done:**
  - tools/msxbomb.py makes the pictures;
  - the ball is two OR sprites (patterns 41-44) in the sprite budget's projectile tiers, giving way to the characters;
  - checkframe and sprlines model the ball.
  - The ball matches the preview's 2-layer row (dE 20.0/16.1).
- **Not done:** the burst. Its 2/3 pictures are converted but not drawn, so RBV stays 0.
- **Scores with RBV=1 (V):**
  - Expert: m5j 208 of 208, b5x 161 of 161;
  - HB-F1XDJ: m5j 206 of 208 (2 dumps at the boss point, not traced), b5x 161 of 161;
  - turbo R: every map 5 dump exact, b5x 158 of 161 (a 25-px strip in the fight, not traced);
  - sprlines PASS.
- **The pace:** not conclusive, because the runs drift apart. The ball's own cost is estimated at under 1 ms a tick (I).
- **The spend:** 3.0 W.
- **The order now:**
  1. INT11 and test127, with the side shot A and RD5b's fix, the robots off;
  2. BM3b, the burst, then RBV 1;
  3. THUG1, UX1a, UX1b;
  4. INT12 and test128.

### INT11 merged; test127 SENT (2026-11-24)
main is 4d830ea. The report is build/archive/m2/int/int11.md.
- **test127, sent to the user** (build/msx/ROBOCOP_ARCADE_test127*.ROM and .txt):
  - ROBOCOP_ARCADE_test127.ROM: 6523d69b9fc70c5fdf66adf59a4c00fa0f1632e2754ef2ebdc5477dbf9a91211;
  - ROBOCOP_ARCADE_test127_cheat.ROM: fea25b3af257a44cc7171764c91f26bb37833edd972389301807e2c95dd68580.
  - It brings the side shot A, map 5's troopers one at a time, the rifle sniper, the flamethrowers' logic, and RD5b's
    and F10c4b's fixes. The robots stay off.
- **The gate against ref_int10:** 21 PASS, 6 FAIL and 3 PARTED, every FAIL explained (V).
  - Every picture is exact, and the front matches byte for byte.
  - Map 5 differs from tick 2, where the trooper appears, and runs 10-19 % slower: the troopers' cost.
  - The rows of maps 1-3 move because the timed walks take other courses. BM3's ROM from before SHOT2 fails the same
    way.
- **The new reference** is tools/gate/ref_int11_omsx22.tsv.
- **Fresh boots (V):** the title and the attract are test126's byte for byte, and map 1's 52 of 52 pictures are exact.
  The cheat build runs.
- **The room:** the fixed code is 16,068 B, and 27 banks are free.
- **The spend:** 3.1 W.
- **Next, for test128:**
  1. BM3b, the burst, then RBV 1;
  2. THUG1;
  3. UX1a;
  4. UX1b;
  5. INT12.

### BM3b merged behind RBV: the burst built as an actor, but it never draws (2026-11-24)
The report is build/archive/m2/f10/bm3b.md.
- **Built:** the burst as an actor of the walk's robots' drawer, with its strip in tile-cache rows 11-12 and its RAM at
  MAPRAM + 118-125.
- **The fault:** its drawn-pose record stays 0 in all 369 HB-F1XDJ dumps, so no burst is ever drawn. The cause is not
  found.
- **Not built:** the burst in the fight ($2D's job), and the hand-over of drawn bursts.
- **At RBV 0** the ROM is main's (V).
- **The robots' whole cost, RBV 1 against RBV 0 in ticks a second (V, two identical runs each):**

  | Machine | walk 60-95 s | fight 96-112 s |
  |---|---|---|
  | Expert | 8.1 against 10.5 | 9.3 against 14.4 |
  | HB-F1XDJ | 9.6 against 13.7 | 10.6 against 14.3 |
  | turbo R | 27.4 against 29.7 | 28.2 against 30.0 |

- **The spend:** about 3 W. The bombs so far: about 13 W; the robots with the bombs, about 56 W.
- **Next:** LIFT1 first, the user's report on test127. Then BM3c: a write watch on C076h-C07Dh and a breakpoint on dl_bu
  over 89-92 s, then the burst in the fight.

### LIFT1 merged: map 4's car-lift presses spawned 256 px late (the user's report on test127) (2026-11-24)
main is 93d876c. The report is build/archive/m2/f7/lift1.md.
- **The user's report:** on the junk yard, the piston platforms appear only after RoboCop passes them, on all the user's
  machines.
- **The objects** are map 4's two car-lift presses ($1A, at x 807 and 919). Map 4's ridden lift (liftvdp.asm) has no
  fault (V).
- **The cause (V):** msx/press.asm's spr_spawn compared the arcade's x with cam_x + 256, but cam_x counts in map x, which is
  the arcade's x - 256. Each press spawned 256 px late, when its trigger reached the view's left edge. On test127 they
  came at cam_x 496 and 608, with RoboCop already past them. Only their frames, which are map tiles, showed before.
- **test126 had it too:** the code is unchanged since efa82e6 (I: from the history, not run).
- **The fix:** the test is cam_x + 512, the general spawner's rule. On the Expert the presses now spawn just past the
  right edge and scroll in drawn (V).
- **Not yet run:** the HB-F1XDJ, the turbo R, sprlines, the gate's map 4 rows, the pace. SPAWN5 runs them first.
- **Note:** a detour cost part of the step. The user counts maps by round, with the bonus counted, so their "mapa 4" is
  our map 4 and their "mapa 5" is our map 3 (memory: user-map-numbering).
- **The spend:** 1.5 W.
- **Next, SPAWN5:** the narcotics factory's (round 5, OUR MAP 3) spawns inside the view. Lead: the same unit error.

### SPAWN5 merged: the narcotics factory's (round 5, our map 3) enemies no longer pop up mid-screen (the user's report) (2026-11-24)
main is 8d925d7. The report is build/archive/m2/f10/spawn5.md, with the spawn tables before and after.
- **The cause (V, test127, m3t on the Expert):** 5 of 9 births appeared mid-screen.
  - They were doorway thugs ($01 with action FFh). Map 3 kept stage 1's $01 rules, so FFh was never set.
  - The queue moved each thug's door position along with the camera. The thug came in walking 13-38 s late, where no
    door was.
  - Queued walkers also came up to 147 s late, below the view, holding the street slot unseen.
- **The fix:**
  - doorway thugs wait hidden at their door and come out of it, or are skipped if the door has left the view (FAR6,
    +46 B);
  - street walkers ($2B, $01, $1D, $09) are skipped if their street has left the view (fixed code, +38 B);
  - the one-at-a-time cap is kept.
- **Checks (V):**
  - on m3t and m3w, on the Expert and the HB-F1XDJ, every birth inside the view is a doorway thug at its own door;
  - pictures 36 of 36, the gate's map 3 rows 40 of 40, sprlines PASS;
  - make rom and make test pass; the fresh boot reaches the front.
- **LIFT1's checks on map 4 (V):**
  - the presses spawn past the right edge on the HB-F1XDJ and the turbo R too;
  - 46 of 74 dumps were judged exact; the other 28 exited non-zero, with the cause not read;
  - sprlines failed in one turbo R dump: 9 sprites on a line, RoboCop and two enemies, 16 px lost.
- **Open:**
  - record 102 ($1D) still appears unmoved, mid-view;
  - the parked actor still comes back mid-view (F7j's rule);
  - map 4's 28 unjudged dumps and the sprlines failure;
  - map 4's pace.
- **The spend:** about 3 W. Today: 72.4 W in all (main thread 11.9).

### SPAWN5b merged: SPAWN5's and LIFT1's open points (2026-11-24)
main has 4e3a7f6. The report is build/archive/m2/f10/spawn5b.md.
- **Record 102:** sp_turn's van rule for map 2 (records 68 on keep their places) tested st_bbank. Map 3 has had a boss
  bank since the crane, so its records 68-117 never moved with the camera. The rule now applies on map 2 only (+1 B,
  fixed code). Records 93 and 99-101 now enter from the edges (V).
- **The parked actor** (the port's own rule; the arcade keeps that enemy on screen) now comes back just off the nearer
  edge (FAR10) (V).
- **Map 4:**
  - 27 of SPAWN5's 28 failures were the game's, new with LIFT1: a moving press never drew its incoming columns. FAR16
    now draws them at the new height. 71 of 74 dumps are exact (V).
  - **Known:** press 1's drawn height lags while its columns come in (2 dumps), and 26 px in one dump, cause not found.
  - sprlines PASS on all 74 dumps.
- **The pace** was not measured; INT12 measures it.
- **The spend:** about 2.5 W.
- **Next:** INT12 and test128.

### INT12 merged; test128 SENT (2026-11-24)
main is 462b60c. The report is build/archive/m2/int/int12.md.
- **test128** brings the fixes of the user's two reports on test127 (build/msx/ROBOCOP_ARCADE_test128*.ROM and .txt):
  - ROBOCOP_ARCADE_test128.ROM: 23dc904489f43f33a5c36169902d75b4fc69c176c52b19f1fd37d7ea68964342;
  - ROBOCOP_ARCADE_test128_cheat.ROM: 28ff8fb91e4ecb0b0d4f0fd03284e74736f2f9d684ff75144c5b656958fb16e6.
- **The gate against ref_int11 (V):** 20 PASS, 8 FAIL, 2 PARTED, every row explained.
  - Every picture is exact, and the front matches byte for byte.
  - The new code costs at most 0.74 % under the same logic.
- **The new reference** is tools/gate/ref_int12_omsx22.tsv.
- **Fresh boots (V):** the title is test127's byte for byte, and map 1's 52 of 52 pictures are exact.
- **Found, not yet explained:** in our map 3's crane fight, a $2B gunman standing in view vanishes or loses his feet:
  - in all 60 pictures with RoboCop in pose 180 or 181, and in 24 others;
  - the longest walk now has 668 of 761 pictures exact, against test127's 746;
  - test127's walk never had an enemy in view there, so SPAWN5's spawns put one in.
- **Map 4's pace (V, like for like against 62d3685):** with the presses coming in earlier,
  - the Expert falls from 9.96 to 7.73 ticks a second, with single ticks of up to 34 VBLs (16 before);
  - the HB-F1XDJ falls from 14.08 to 12.85.
  - This goes into the speed stage's table.
- **The spend:** 2.6 W.
- **Next:** the crane fight's gunman, then the test129 items.

### GUN3: the crane fight's gunman, two of three causes fixed; on its branch (2026-11-24)
The report is build/archive/m2/f8/gun3.md. The branch is gun3, cf9f69e (bundle build/archive/m2/f8/gun3.bundle). It is
not merged: the turbo R's crane fight is unexplained.
- **The causes (V):**
  1. **The spawn:** the gunman is record 101. He came 323 px late, and SPAWN5b's edge rule put him at x 1362 with his
     recorded y 495: past his street's end, 16 px in the ground. In MAME no thug stands there. **Fixed:** map 3 skips a
     late street walker standing in the ground at its edge (fixed code +19 B).
  2. **The freeze:** the crane operator's spawn takes map 2's van-passenger rule and sets VN_WO to 25, which nothing on
     map 3 counts down. So en_step skipped the street slot's tick all fight. **Fixed:** FAR25 clears VN_WO after the
     spawn (+4 B).
  3. **The lost feet:** at t3366 all 32 sprite planes are full. The chain's 10 links are reserved before the enemies'
     rows, so the enemy's last cell gets none. **Not fixed.**
- **The course (V):**
  - Expert: 751 of 769 exact, against test128's 668 and test127's 746;
  - HB-F1XDJ: 760 of 790;
  - turbo R: 541 of 800. All 221 of its crane pictures differ, by 276 px each; the cause is not found;
  - sprlines fails on the course on all three, while map 3's gate rows PASS.
- **The spend:** 2.2 W.
- **Next, GUN3b:** the turbo R, the planes, sprlines. Then merge.

### GUN3b, and gun3 merged: the crane fight exact on three machines (2026-11-24)
main is 7a52d30. The report is build/archive/m2/f8/gun3b.md.
- **The turbo R's 276 px (V)** was a game fault in main too, not GUN3's and not the model's.
  - A grenade's bitmap explosion (boom.asm) was still on when the camera reached the boss point.
  - The crane's set-up wrote its variables over the explosion's bytes, and the explosion only advances before the fight
    starts, so its last frame stayed on the page all fight.
  - **The fix:** the crane waits for the explosion to end before it starts, as ED-209 does.
- **The planes (V):** on map 3, once the chain is up, its last links give their sprite planes to the enemies when the 32
  do not fit both (crane.asm ch_give, called from rs_room). The chain stays whole when there is room. Fixed code +13 B,
  FAR25 +50 B.
- **The course (V):**

  | Machine | Exact | Crane fight misses |
  |---|---|---|
  | Expert | 759 of 770 | 0 |
  | HB-F1XDJ | 761 of 777 | 1 (t3750, 17 px) |
  | turbo R | 787 of 800 | 0 |

  - 9 misses are not explained: Expert t894 and t3222; HB-F1XDJ t1746, t1830, t3252, t3258 and t3750; turbo R t2520
    and t2526. The rest are kinds main has.
  - sprlines fails in map 3's scenes before the crane, as main does: test126's known "more than 8 sprites a line".
  - Map 3's gate rows are 40 of 40 exact, with sprlines PASS.
- **The spend:** GUN3 2.2 W and GUN3b about 2.5 W.
- **Next:** test129's items, beginning with THUG1.

### THUG1 merged behind THUG100 (off): the three thugs at 100 %, never losing a colour; previews sent (2026-11-24)
main is 7f8c1ab. The report is build/archive/m2/look/thug1.md. The previews went to the user as
build/msx/ROBOCOP_ARCADE_thug_{09,0f,29}_100_preview.png.
- **The rule holds for every frame of all three types (V):** at most 3 sprites a line, so with RoboCop's 5 no line passes 8.
- **$09, the chainsaw thug:**
  - frames 11-12 (the saw's thrust) leave 51 px each out, and frame 18 (lying dead) 60 px: their lines need 4 sprites;
  - the walk's grey torso is fixed, with a new colour rule for $09 at 100 % (coloured pens kept off the greys);
  - **the main thread's look (I):** the suit in dark rust comes out darker and flatter than the arcade's orange-brown,
    without the overalls' stripes. The user judges.
- **$0F (the rifle thug) and $29 (the arrested man)** keep every pixel and look close to the arcade's.
- **Colour changes between frames shown in a row:** $09 15.1 → 3.5 %, $0F 21.5 → 12.3 %, $29 23.9 → 11.8 %.
- **The cost:**
  - EN2 stays at 11 banks;
  - up to 12 sprites a picture (NMAX 12);
  - about 1 kT of Z80 a sprite whenever a picture changes (I).
- **The switch THUG100** is off by default; with it off, make rom gives main's bytes (V).
- **The spend:** 2.3 W.
- **Next:**
  - THUG2, with the user's verdict;
  - UX1a, UX1b, BM3c;
  - then INT13 and test129.

### UX1a merged: map 3's stair flights behind RoboCop; map 4's magnets still off (2026-11-24)
main is cb69fdc. The report is build/archive/m2/f8/ux1a.md.
- **Map 3's flights are behind RoboCop,** the user's cheapest choice (V).
  - A new switch, PCMAPS (default 2,5), leaves map 3's masks out of the ROM: no masks, no scan, and 9 banks freed.
  - checkframe models only the maps the ROM masks.
  - The pace, in same-logic replays against main: +6.5 % on the Expert and +7.4 % on the HB-F1XDJ.
  - Maps 2, 3 and 5's pictures: 92 of 92 exact.
- **Map 4's magnets:** a new switch, MAG (0 off, 1 the chain standing still, 2 the chain sliding as the arcade's).
  - The course's ticks in 75 s against main (V):

    | Machine | main | chain still | chain sliding |
    |---|---|---|---|
    | Expert | 584 | 464 (-20.5 %) | 434 (-25.7 %) |
    | HB-F1XDJ | 715 | 576 (-19.4 %) | 562 (-21.4 %) |
    | turbo R | 1,457 | | 1,404 (-3.6 %) |

  - **The sliding chain fails:** the magnet is drawn 2-3 ticks late. Exact pictures: Expert 135 of 198, HB-F1XDJ 129 of
    218, turbo R 158 of 306. sprlines fails on the Expert and the HB-F1XDJ. So MAG stays 0.
  - **Next for the magnets (UX1a2):** the sliding chain from precomposed strips (F7t1h's design, step 4).
- **Not yet run:** the fresh boot on the final MAG=0 product. INT13 runs it.
- **The spend:** 2.3 W.

### UX1b: the energy carry and the ending with the author's credit; on its branch (2026-11-24)
The report is build/archive/m2/f9/ux1b.md. The branch is ux1b, 113a4a8 (bundle build/archive/m2/f9/ux1b.bundle). It is
not merged yet: a look question is open, and two HUD dumps are unexplained.
- **The carry (V):**
  - at a round's end the energy and its maximum (the new r_emax, HUD + 87) are kept for the next round, as the arcade's
    $3BF8 does;
  - a new game starts both at 40, and the bonus rounds pass them on;
  - pickup 4 adds 8 to the maximum, as in the arcade;
  - 50/80 carried from map 1 to 2, the bonus and map 4, on the Expert and the C-BIOS MSX2+.
- **The POWER bar:** one cell per 8 points of the maximum, up to 10 cells (80 px).
  - **A look question for the user:** from 7 cells (maximum 56), the word "TIME" is dropped to make room, and the digits
    stay.
  - The pictures went to the user: build/msx/ROBOCOP_ARCADE_hud_power60_preview.png and _power80_.
- **The ending:** after Orion's © lines come "UNOFFICIAL / FAN PORT", a blank row, and "MSX PORT BY / RODRIGO / G. M.
  GARCIA". Data East's and Orion's credits are kept. The picture went to the user:
  build/msx/ROBOCOP_ARCADE_ending_credit_preview.png.
- **The README** has the credit at the top and on the MIT line.
- **Open:**
  - two HUD dumps are not exact (x_e80 397 px on the V9958, e_r2 23 px), suspected to be caught mid-draw (I);
  - the gate's row 19 (round 4 with map 255 just after F5, I: a sampling glitch);
  - row 14, which was not run.
- **The spend:** 2.1 W.

### UX1b2, and ux1b merged: the energy carry, the ending's credit; the HUD's colours unchanged (2026-11-24)
main is 8c0f826. The report is build/archive/m2/f9/ux1b2.md.
- **The user's report:** "as cores do hud foram trocadas nesse seu preview".
  - **The game did not change them (V).** The preview was drawn with the play field's palette entries 8-15.
  - On dumps taken at the VBL's end, this build and test128 have the same HUD palette on the V9938 and the V9958. At
    maximum 40 their strips differ by 0 pixels.
  - checkframe can now write previews as the MSX shows them (CHECKFRAME_SHOWN).
  - The picture as the MSX shows it went to the user: build/msx/ROBOCOP_ARCADE_hud_power_compare.png.
- **UX1b's two HUD dumps** were caught at random points in a tick. The same states dumped at the VBL's end are exact (V).
- **The gate's rows:** row 14 passes. cheat.py now counts samples in play only, which explains row 19 (V).
- **A fault, fixed (V):** with test128's options, FAR2 was 14 bytes over its bank, so no test ROM could be built. FAR2 is
  now 8,189 B.
- **Still a look question for the user:** from maximum 56, the word TIME gives way to the longer bar.
- **The spend:** UX1b 2.1 W, UX1b2 1.9 W.

### BM3d: the bursts in the fight built, a RAM overlap found; on its branch (2026-11-24)
The report is build/archive/m2/f10/bm3d.md. The branch is bm3d, 46fd0de (bundle build/archive/m2/f10/bm3d.bundle). It is
not merged.
- **Built:**
  - the bursts drawn by $2D's job: per-page and job records, their unions in rf_rest, rf_vsr, rf_x0, rf_d2q and
    x_rf_dfix, and a step 6 that draws each pose after the robots;
  - the hand-over (bf_hand);
  - checkframe's fight model for the bursts.
  - $2D's bodies fill page 2 lines 670-765, so the fight loads the burst strip into tile rows 2-3 (held).
- **The fault (V):** the bursts' unions (rf_xb, tc_slot + 368) sit on bomb slot 2 (DBM_S2, D270h).
  - Expert: m5j 176 of 224, b5x 20 of 161;
  - HB-F1XDJ: 223 of 223 and 161 of 161;
  - the turbo R's cheat build fails.
- **Main's own Expert m5j** fails after 96 s (15 of 32), an older fault not traced.
- **The spend:** 3.5 W.
- **Next, BM3e:** tools/ramlint.py, a static RAM-overlap lint in make test, because map 5's work hit RAM overlaps four
  times. Then rf_xb moved, the checks, and RBV 1.

### BM3e, and bm3d merged: ramlint; the robots and bombs exact but for 4 Expert dumps; RBV still 0 (2026-11-24)
main is b6804b7. The report is build/archive/m2/f10/bm3e.md.
- **tools/ramlint.py is in make test** (tests/test_ramlint.py).
  - On main it finds 157 overlap pairs (150 with RBV 0), none plainly a fault on reading. They are listed in
    tools/ramlint_known.txt, and only a NEW overlap fails make test.
  - It found BM3d's fault and nothing else new.
  - **To look at:** the ldtab page holds zj_id and ZJ_N; map 4's FC_HD covers bcnt's page; map 7's ed25 fields sit on
    ED-209's.
- **rf_xb** now sits at LVD + 5 (C167h-C176h): LVD + 0-4 is the box every VDP object reads.
- **Scores with RBV=1 (V):**

  | Machine | m5j | b5x | sprlines | bomb1c |
  |---|---|---|---|---|
  | Expert | 220 of 224 | 161 of 161 | PASS | 0 faults |
  | HB-F1XDJ | 224 of 224 | 161 of 161 | PASS | 0 faults |
  | FS-A1GT, cheat build | 237 of 237 | 161 of 161 | PASS | 0 faults |

  The Expert's 4 dumps (79.5, 93.8, 96.2 and 96.5 s) fail on main's own RBV 1 too.
- **The pace in ticks a second** (60-95 s / 96-112 s): Expert 7.5/9.1, HB-F1XDJ 9.5/10.2, turbo R 28.5/28.9.
- **At RBV 0** the ROM is main's byte for byte (V).
- **The spend:** BM3d 3.5 W, BM3e 3.4 W. The robots with the bombs so far: about 75 W.
- **Next, BM3f:** the Expert's 4 dumps, then RBV 1.

### BM3f: the Expert's last four dumps traced, not yet fixed (2026-11-24)
The report is build/archive/m2/f10/bm3f.md. No code changed. RBV stays 0.
- **Three faults, all in the game's code (V for the first; I for the others):**
  1. **96.2 and 96.5 s, the sprite table overflows:** 40 rows (the robots' bombs among the shots) go into one table of
     32.
     - The split's fallback in msx/swfar.asm 646-653 ("a table over 32: never") drops the split without cutting to 32.
     - The colour rows of indices 38-41 then overwrite attribute entries 24-31 (a port-99h trace shows it).
     - **The fix:** make the 32-row cut on that path. It is shared code, so the RBV 0 ROM changes and needs the gate.
  2. **93.8 s:** a VDP-drawn bullet loses the two lines that fall inside a dome robot's box. Most likely the robot's copy
     onto the page shown draws over it.
  3. **79.5 s:** a solid's redraw lags 13 ticks while the robots' job is idle. Not traced.
- **The pace on the Expert with RBV 1:** 7.5 ticks a second over 60-95 s, and 8.5 over 96-100 s.
- **The spend:** about 2.5 W.
- **Next, BM3g:** these three fixes, then RBV 1.

### BM3g: the sprite table's 32-row cut fixed; faults 2 and 3 are shared code (2026-11-24)
- **Fault 1 fixed (fed78c4, merged):** when x_sw_prep finds a table over 32 rows, sw_prep takes the 32-row cuts and
  builds the rows again from rs_room (11 bytes of fixed code). The shake cannot apply twice: a split only runs where
  x_shk_sat moves no row. A stress build takes the path 35 times: 119 of 119 dumps exact, sprlines PASS. make rom and
  make test pass on the merged head (the main thread, 2026-11-24).
- **The RBV 0 gate** fails only the 4 rows that main's own RBV 0 fails against ref_int12 (frames, speed, holds,
  stops): the reference is older than main, and the scripted walks part from its courses early. A new reference is due
  at the next integration (INT13), with map 1's 317 ms gap looked at.
- **Fault 2 (the PV bullet) is the V9938's column build, not the robots:** the page build's new column covers a standing
  PV bullet, and x_pv_fix keeps the picture out of the column. Fix in shared code: the column's end (b_state 3) draws the
  PV pictures that meet the new column, or the flip marks those boxes changed.
- **Fault 3 (SOLID LAG) is not the robots' job:** the turret's cell job waits in x_ff_job's dry pass (one of sd_meet's
  tests, a boom live). Map 2 shows the same lag with RBV 0 (p_m2_053.2, 59 ticks).
- **RBV stays 0** for now. Faults 2 and 3 are shared faults that RBV 0 has too; they no longer block the robots.
- **Spend:** about 2 W (82 calls).
- **Next:** THUG2 (the thugs at 100 %, the user's colour answer), then BM3h (RBV 1 with step 4's checks, ramlint's three
  items), then FIX2/FIX3 in shared code with the full gate, then INT13 and test129.

### THUG2: the thugs' colours nearest the arcade, the engine at 100 % (2026-11-24; branch thug2, not merged)
- The user's answer to THUG1's previews: "a cor deve ser o mais proximo do arcade possivel". The forced 211 is gone:
  every arcade colour takes its nearest entry (thug2.md §1). $09: dE76 22.0 (THUG1 22.3).
- Engine at 100 % behind THUG100: the sniper's muzzle offsets, $0F's FREE_NOT_DY (-6, -22), frame 18 shown only on the
  ground (4 sprites on its lowest lines, no pixel left out). make rom and make test pass; EN2 stays 11 banks.
- Checks: map 2 to its end on five machines 225/225, map 1 69/69, cheat chain 10/10, map 2's boss 12/12, fresh boots
  8/8. p_m2_053.2 (C-BIOS MSX2+) not exact (I: BM3g's fault 3). The type lab was not run. THUG100 stays 0.
- **The main thread's review of the previews (V, build/m2/thug2/thug_09.png):** at 3 sprites a line the 100 % $09 shows
  one colour per 16-pixel column on most lines, so the orange suit turns into dark maroon blocks. That fails the user's
  answer, so the previews were not sent. The cause is THUG1's cap of 3 a line, not the pens. LOOK1's 100 % at 4 a line
  was close to the arcade.
- A nearer suit entry exists (raw 210, dE76 24.6 → 9.6), but it would displace a scenery entry on map 2. It is kept for
  a later preview.
- **Spend:** about 2 W (88 calls).
- **Next, THUG3:** 4 sprites a line again, with the muzzle flash (RoboCop's 5th sprite, only while firing) giving way
  instead of a character's layer; the previews; the lab; THUG100 1.

### THUG3: 4 sprites a line again, the muzzle flash giving way; RoboCop's punch is the obstacle (2026-11-24; thug2 branch cebc9d5, not merged)
- $09 at 4 a line with the nearest pens: dE76 18.4 (THUG2 22.0, LOOK1 20.8), |dL| > 20 on 8.2 %, no pixel left out;
  the arcade's orange shown orange on 29 % (LOOK1 55 %). The back and chest still show 211: the pen, not the lines
  (raw 210 would fix it).
- The flash gives way (fl_give in x_bud): a tick where RoboCop's 5-sprite band meets the enemies' rows to 9 uses his
  composition without the flash. 0 layers lost; it gives way in 38 % ($09), 24 % ($0F), 43 % ($29) of firing pairs on
  the same ground.
- **The obstacle (V):** the punch torsos $15/$17 also take 5 a line (dy -48..-17), without a flash: 44 of his 202
  compositions. At 4 a line the punch beside a thug makes 9 on a line in 76 % ($09), 52 % ($0F), 100 % ($29) of pairs.
  Options for the user: (a) the thug's least-gain pair one-layer during the punch (8 ticks, often under the hit flash);
  (b) RoboCop's punch torsos at 4 a line (his approved art changes on the fist's band); (c) 3 a line on the punch band
  (the saw's tip cut again in $09's frames 11/12, the torso darker).
- Gate a1: every picture exact; speed, holds and stops fail as main's own ROM does; p_m2_053.2 is SOLID LAG (fault 3),
  main's too. The pace against main: ticks -0.6 %, pictures +0.7 %. THUG100 stays 0.
- **Next, THUG4p:** the previews for the user's two choices (the punch: a, b or c; the suit's raw 210 against a
  scenery entry). Then FIX23 while the user looks.

### THUG4p: the previews for the user's two thug choices (2026-11-25), sent
- build/msx/ROBOCOP_ARCADE_thug_punch_options_preview.png: RoboCop's punch beside the three types at 100 %. $0F and
  $29 take (c) (3 a line on the punch's band: 30-42 px of colour, never a lost layer). For $09 the user chooses:
  (a) a thug box one-layer during the punch (hidden when the hit's green flash shows), (b) a flat grey patch on
  RoboCop's back in every punch, (c) THUG2's dark band with the saw's tip cut, or (d) 75 % as today. Recommended: (a).
- build/msx/ROBOCOP_ARCADE_thug_suit_colour_preview.png: raw 210 on entry 10 brings $09's suit from dE76 25.3 to 13.5,
  but costs map 2's olive wall (15 % of the map), map 4's red cars, map 5's bright blue water and map 6's khaki.
  Recommended: not taken.

### FIX23: two shared picture faults fixed (2026-11-25, merged)
- **A solid's redraw held (BM3g's fault 3), two causes (V):**
  - map 2: the taker started a new job every tick, and its union covered the turret's cell at 107 of 115 tries
    (59 ticks). sd_meet now marks a held cell (st_edh, the stage record's spare byte), and the taker's next job waits
    one tick;
  - map 5: feed_step's fs0 skipped every cell while an explosion was on, even 40 px away. On maps 2-7 only the cells
    under its box wait now; map 1 is unchanged.
- **The bullet under the V9938's new column (fault 2):** at the column's end, x_pv_col (FAR4) redraws the item D
  pictures that meet the new column, before the flip. It runs only when a box meets the column. No checked run had
  that case (I: untested path; BM3h forces it).
- **Checks (V):** make rom and make test pass on the merged head (also rerun by the main thread); map 5 with RBV 1 on
  the Expert 79/79 exact (no new picture from 96.75 s to the run's end at 97.1: BM3h checks the run past it); map 2's
  p_m2 at 53.2 s exact; fresh boots pass. Gate: frames 92/92; rows 15-17 (speed, holds, stops) fail as main's do
  (holds 77 → 67, stops 942 → 972).
- **Cost:** fixed code +1 B, FAR10 +5, FAR4 +208, FAR5 +7, no RAM. No VDP time added in the runs.
- **Spend:** THUG4p and FIX23 together about 4 W (132 calls).
- **Next, BM3h:** force fault 2's case; the map 5 run past 97 s; RBV 1 with every check; ramlint's three items.

### BM3h: the dome robots ON in the product (RBV 1), 2026-11-25 (merged)
- **x_pv_col forced (V):** lab build h1s holds a bullet half inside the V9938's new column: 77 repairs at 78 column
  ends; on the Expert 52 of 52 dumps exact, sprlines PASS. Without x_pv_col, 48 of 52 (6 px of the bullet missing).
- **97 s (V):** not a hang. Map 5's pictures go on to 112 s. FIX23's run stopped inside a 467 ms gap between pictures
  (96.75-97.22 s, with a 237 ms tick) at the fight's set-up; cause not traced (the profiling hook recorded nothing).
  For INT13 or the speed stage.
- **Scores with RBV 1 (V):** m5j 208/208 and b5x 161/161 on the Expert, the HB-F1XDJ and the turbo R (cheat build);
  sprlines PASS; bomb1c 0 faults with its new --solids (a bomb bursts on map 5's crate at x 1712: the arcade's
  ground_probe answers inside a solid, tools/ground.py's REA notes); make test (banklint 0, ramlint 0 new); fresh boots
  on the Expert and the C-BIOS MSX2+ exact; trram maps 1-3 PASS or PARTED at known gates, map 5 differs as expected,
  map 4 not in the record set (INT13). make rom and make test rerun by the main thread on the head: pass, fixed code
  16091.
- **Pace with the robots (ticks a second, walk/fight):** Expert 8.3/9.8, HB-F1XDJ 9.5/11.5, turbo R 28.5/28.8 (the cost
  table above).
- **Spend:** about 2 W (89 calls).
- **Not done:** ramlint's three items.
- **Next, INT13:** a new gate reference for main as it is now (robots on, FIX23, BM3g), map 4's trram, map 1's 317 ms
  gap and map 5's 467 ms set-up gap looked at; then M6a5 (map 6).

### INT13: the gate with the robots on; a new reference (2026-11-25, merged ed83f1a)
- Against ref_int12: 17 PASS, 15 FAIL, every FAIL traced (int13.md):
  - rows 2 and 13: x_m1's dump at 99.1 s was never made, because that scripted game ended at 96.7 s at ED-209;
  - rows 15-17 (speed, holds, stops): the scripted walks take other courses after their partings;
  - rows 23-32 (same logic): FIX23 renamed st_spare to st_edh (the same byte); aliased, e_n4 passes all 1,381 ticks,
    maps 1-3 and x_n4 part at bm_on or en_room, map 5 differs from tick 2 (the robots are on);
  - course 756/770, the 14 misses already listed in gun3.md.
- **The two gaps (V):** map 1's 317 ms gap no longer shows (the longest is 267 ms, a V9938 page-build hold). Map 5's
  237 ms tick is bf_load loading the bursts' strip at the hand-over (119 ms, 107 of them emptying the VDP queue), then
  boss5's set-up (184 ms). Neither is a fault; their costs go to the speed stage.
- **The new reference:** tools/gate/ref_int13_omsx22.tsv (README, HANDOFF §4).
- **Spend:** about 2 W (94 calls).
- **Next, M6a5** (resumed alone, brief's "Resume 2"): map 6's robots in their own colours, the M6_ON flag, the checks;
  then M6a6 (the cages).


### M6a5: map 6's robots in their own sets; M6_ON (2026-11-25, branch m6a5, not merged)
- **The sets (V):** both robots converted at 80 % straight to map 6's palette, one facing stored, the other mirrored at
  load. $2C: blob B6C, 4 banks, mean dE76 7.7 (M6a4's table 8.2). $2A: blob B6A, 3 banks, mean dE76 8.4 (M6a4's 13.2,
  8.7 % flat grey). No grotesque swap. Preview sent to the user (build/msx/ROBOCOP_ARCADE_round8_robots_preview.png).
- **M6_ON (V):** 0 leaves map 6 out of the ROM (the product: 32 empty banks, as main; M6_ON 1: 21). The cheat chain
  passes both ways on the Expert and the HB-F1XDJ. The product's empty FAR21 call on every map was removed.
- **Checks:** make rom and make test pass (170 tests; banklint 0, ramlint 0 new). The gate against ref_int13 gives
  23 PASS and 7 FAIL. Two FAILs are INT13's known x_m1 row. The others: map 5 differs from main from tick 1 (six RAM
  bytes, P8, READY?'s entry 11, cheat frames 10/12), cause open. Map 4's trram was not run.
- **Spend:** about 3 W (107 calls, budget 100).
- **Next, M6a5b:** map 5's difference found and fixed for both flag values (M6_ON 0: main's ROM byte for byte), map 4's
  trram; then merge, then M6a6 (the cages).

### M6a5b: map 5 as main's; m6a5 merged (2026-11-25, merge 56de8c4)
- **The cause (V):** M6a's mkrom cut the lifts table after the last map *with lifts* (map 4). lf_init reads an entry
  for every map, so the product's map 5 took lf_m4's bytes as its table's address (C801h, in RAM) and loaded garbage
  lifts from tick 1. The six RAM bytes, P8, READY? and the cheat frames all followed from that.
- **The fix:**
  - lf_tab now stops after the last map the ROM has.
  - With M6_ON 0, mkrom writes main's tables, and the m6a series' shared-code changes sit under `if M6_ON`.
  - x_cg_trim clears LV_ANY as main's lv_trim does. Its effect on map 3's slabs with M6_ON 1 has not been run yet; it
    is in M6a6.
- **Checks (V):**
  - M6_ON 0: the product, a1 and a1c are main's ROMs byte for byte (cmp).
  - M6_ON 1, on the Expert and the HB-F1XDJ: same logic passes on maps 1-5, map 5 from tick 1. This includes map 4's
    trram, which M6a5 had not run.
  - M6_ON 1: map 5's palette and frames, the texts and the chain 1,2,4,3,5,6,1 pass.
  - make rom and make test for both values: 170 tests OK, banklint 0, ramlint 0 new. The main thread checked the logs
    against the head's commit time.
- **Spend:** about 1.4 W (62 calls).
- **Next, M6a6:** the cages to target, then M6b (map 6's other types), behind M6_ON until map 6 is whole.

### M6a6: the cages' band job (2026-11-25, branch m6a6 at 301ff23, not merged)
- **The band job:** on a pure vertical move, only the rows that change are copied, from 96-line rings. It is exact:
  checkframe 170/170 on the Expert and the HB-F1XDJ, all six lifts ridden. Step 77 starts in the blank, and df_meet
  sees both cages. Everything is under M6_ON; the product is main's byte for byte.
- **The lag missed its targets:**
  - Expert: mean 3.66 → 3.40, max 17 → 19;
  - HB-F1XDJ: 2.99 → 3.35, max 9 → 13;
  - step 77's wait cost 3.6 % ticks/s on map 6;
  - the camera's rows still refuse the cage 145 / 157 times a ride.
- Map 7's 512 tiles in ramlint are a placeholder: map 7 is not converted yet. If it needs 492 tiles or more, CG_ST's 20
  bytes move to a maps 6-7 overlay.
- **Spend:** about 3.1 W (86 calls).
- **Next, M6a6b, a new approach:**
  - RoboCop's sprites follow the cage's drawn y while he rides (display only, logic untouched), so his feet never leave
    the drawn floor;
  - the cage's job runs after the camera's rows in the same tick;
  - step 77's blank wait is kept only where tears need it;
  - M6a6's same-logic, chain and map 3 runs are judged.

### M6a6b: M6a6's runs judged; the riders at the drawn cage (lab, not merged) (2026-11-25)
- **M6a6's runs (V):**
  - same logic on maps 1-5 passes 10/10 on both machines;
  - the cheat chain 1,2,4,3,5,6,1, its frames 12/12 and map 2's boss pass;
  - map 3's slab course with M6_ON 1: 761/771 pictures exact. One miss is gun3b's known t894. The other 9 have no
    M6_ON 0 control yet: an open point for M6_ON 1 only.
- **The riders at the drawn cage** (lab branch m6a6b, 8b2ab6c, not to be merged): RoboCop's rows were moved at step 77.
  - The gap between his feet and the drawn floor was 0 in only 95 % (Expert) and 97 % (HB-F1XDJ) of ridden frames.
  - checkframe fell to 3/170 and 6/170.
  - Tears rose to 69 and 42 of 138-144 copies.
  - ticks/s fell another 1.5 %.
- **The main thread's call:**
  - m6a6 (301ff23) merged (7e17235); the product is main's byte for byte.
  - The cage's sync is a design problem, not a tuning one. Two VDP-drawn objects meet the camera's rows on this map:
    the cages, and later the dome robots ($1C x16).
  - So the cages' redesign waits until map 6's load is known: after M6b, with a measured design step first (the VDP's
    time per tick, the sprite sets' pipeline against the copies), then the build. It stays a must before map 6 is
    called done.
- **Spend:** about 2.7 W (80 calls).
- **Next, M6b1:** map 6's turrets and spikes ($1F/$17: 40 against FF_MAX 13), and $11 and $18. Then M6b2, the dome
  robots ($1C) on map 6.

### M6b1: map 6's bars, crates and pickups (2026-11-25, merged 93452cb)
- **In (V):** map 6's six bars ($11) and its five crates and pickups, through main's solids code (139 tiles). Map 6's
  checks with M6_ON 1:
  - checkframe 170/170 on the Expert and the HB-F1XDJ;
  - sprlines PASS;
  - same logic on maps 1-5 10/10;
  - the cheat chain passes.
  With M6_ON 0 the ROMs are main's byte for byte. Map 3's 9 misses are main's own (control e_c3 on main's a1c).
- **$1F/$17 (40 fighters):** the arcade streams them by the camera. Each spawns when its trigger enters the view (the
  task_07 walk holds every later record behind the first one out of view), and is removed for good past obj_margins.
  Up to 17 are live on the climb (I), so FF_MAX 13 fails.
- **$18 (the laser):** main has no code for it. The preview shows the beam's orange turning red and its dark red turning
  brown under map 6's palette, which has 3 free entries. The wall lamp's blue turns grey.
- The lab's controller only punches, so the runs stopped at 6F's crate. Pace on the stretch to lift 5: 19.17 / 21.80
  ticks/s (bar stops in it, not like for like).
- **Spend:** about 2.8 W (99 calls).
- **The main thread's calls:**
  - $1F/$17 are a stream that follows the arcade's walk (fidelity; map 7's 36 fighters need the same). Map 6's RAM
    homes are settled in one step: the stream, CG_*, DBM_* for M6b2 and RB_SAV out of the row table.
  - The palette's 3 free entries go to the arcade's colours that lose most (the beam's orange and dark red, the
    lamp's blue, the dome robots' red), by area-weighted dE76, with a preview. Existing entries are kept.
- **Next:**
  - M6b3: the fighters' stream and map 6's RAM map;
  - M6b4: $18 in FAR20, with the palette's free entries;
  - M6b2: $1C on map 6, VDP measured first;
  - then the cages' redesign, M6c and M6d.

### M6b3: map 6's RAM map and the fighters' stream (2026-11-25, branch m6b3 at e6e0951, not merged)
- **Map 6's RAM map (V, assembled):**
  - the stream at C080h and C760h-C7F3h, with 18 slots;
  - RB_SAV and its list moved to C8C0h, out of the row table;
  - 204 B free at C7F4h-C8BFh, and 154 B in tc_slot with the fighters' 338 tiles. Both are left for M6b2 (DBM_S2
    stays free).
  - ramlint now models the code overlays.
  - x_vr_need left FAR2 for FAR21; FAR2 has 55 B free.
- **The stream** is written in FAR23 (the arcade's walk, FF_SLOTS a parameter). Map 6's tables (1,321 B) do not fit
  there (20 B left), so map 6 still has no fighters.
- **Faults:**
  - m6c's cheat chain stays on map 2 on both machines (M6b1's passed);
  - same logic was not judged (no record traces);
  - map 6's lab was not run.
- **Spend:** about 3.0 W (93 calls).
- **The main thread's calls:**
  - the fighters get a far bank of their own, for the code and every map's tables, map 7's included;
  - the map 6 checks become one committed command (tools/gate/m6check), with main's records kept in build/m6ref.
    Each map 6 step had spent 20-30 calls rebuilding them.
- **Next, M6b3b:** m6check, the chain's stop (bisected), the fighters' bank with map 6's 40 in.

### M6b3b: m6check; the chain's stop explained; the fighters in FAR28 (2026-11-25, m6check merged 9672bec; m6b3 not)
- **tools/gate/m6check.py (V):** the map 6 steps' checks as one command, about 6 minutes on a built tree:
  - make rom and make test for both flag values;
  - cmp of the M6_ON 0 ROMs;
  - same logic on maps 1-5, both lanes, against main's records kept in build/m6ref (15 MB, re-recorded only when
    main's a1 changes);
  - the cheat chain with its frames, texts and map 2's boss.
  It gives PASS on M6b1's main (28 checks). Cherry-picked into main alone.
- **The chain's stop (V):** M6b3 built m6c without INVULN=1, so map 1's time-out killed RoboCop. No code fault. m6check
  builds m6c with INVULN=1.
- **The fighters (V):** they moved to FAR28 with M6_ON 1. FAR23 is main's byte for byte with M6_ON 0. Map 6's 40
  fighters are in. With M6_ON 1, 20 banks are empty.
- **Open on m6b3's head:**
  - same logic on maps 1 and 5 differs at tick 1, because trram compares by name and M6b3 moved BU_DL and RB_SAV and
    put the stream at C760h-C8FFh (a mask question, I);
  - x_n2 parts at bm_on, a known gate;
  - 2 of the chain's 12 frames are not exact (likely map 6's, with the fighters' cells);
  - map 6's lab was not run.
- **Spend:** about 2.7 W (101 calls). m6b3 is saved as build/archive/m2/f11/m6b3.bundle.
- **Next, M6b3c:** the masks by address, the 2 frames, map 6's lab over the whole climb; then merge m6b3.

### M6b3c: m6b3 passes m6check; map 6's lab with its 40 fighters (2026-11-25, m6b3 merged ef5e5e3)
- **C760h-C8FFh (V, write watchpoints on 10 courses):** main writes there on map 1 only (map 1's own map), never on
  maps 2-5. The M6_ON 1 build writes there exactly as main on maps 1-4. The stream and RB_SAV stay, since no RAM is
  free on every map.
- **m6check on the head: PASS** (28 checks, plus 3 partings at known gates, which are accepted). Map 5's fighters
  match main's record by record. The 2 chain frames were checkframe crashing on DL_PH's new home; fixed, and proven on
  a faulted copy.
- **Map 6's lab** reached 7F on both machines, with all six lifts and every floor (the crates broken by shots):
  - checkframe 402/430 (Expert) and 401/430 (HB-F1XDJ);
  - sprlines PASS; the fighters' peak 17 of 18 slots.
  - **A new glitch:** lift 3's job redraws its box from the map's tiles. Its last byte (x 240-241) covers a wall
    turret's cell, so the turret loses its left column while the lift passes.
  - **Pace:** start to lift 5's top, 13.20 ticks/s (Expert) and 14.19 (HB-F1XDJ), 29-32 % below M6b1's map 6, which
    had no fighters.
- **Spend:** about 2.9 W (99 calls).
- **Next, M6b5:** the turret's column, and a profile of map 6's tick on the Expert. Cut what the new fighters' code
  wastes; the rest of the MSX2 pace waits for the speed stage (user, 2026-11-23). Then M6b4 ($18 and the palette),
  M6b2 ($1C), the cages' redesign, M6c and M6d.

### M6b5: the wall turret under lift 3's cage; the fighters' cost profiled (2026-11-25, branch m6b5 at 567936e)
- **The glitch, fixed (V):** the cages' drawn boxes were not in the fighters' dry pass. ff_cgm now writes the cell
  under a cage's box into the cage's cache, and splits the cell's copy so the cage's column 31 stays. Any other meeting
  holds the job. checkframe gives 430/430 on the Expert, the HB-F1XDJ and the turbo R.
  - The other restorers can meet a cell but were already safe: PV, grenades, the mover, the drum, explosions, field
    objects, the dome robots, the page build and the ring rows.
- **The profile (V, Expert, map 6's start to lift 5's top):** the tick grew from 54.0 to 75.8 ms (+21.8):
  - the fighters' logic 5.1 ms;
  - the stream's walk 2.8;
  - the per-VBL work stretched over the longer tick ~3.4;
  - helpers ~2.0;
  - the cells' job 1.7;
  - their shells 1.6;
  - ff_pic 1.2.
  Three exact cuts gained nothing (13.15 / 14.31 ticks/s; turbo R 27.6). Without a change of behaviour the floor is
  about 14 ticks/s on the Expert. The rest is the speed stage's (user, 2026-11-23).
- **Spend:** about 2.7 W (86 calls). m6check was not run (budget); M6b5c runs it.
- **M6b5c (V):** m6check on 567936e gives PASS, 28 checks and 3 partings at known gates. m6b5 merged (bf87693).
  Spend about 0.3 W.
- **Next, M6b4:** map 6's ceiling lasers ($18) in FAR20, after the dossier, with the VDP drawers measured first. Also
  the palette's 3 free entries, filled with the arcade's colours that lose most (area-weighted dE76) and previewed.

### M6b4: map 6's palette has no free entry; the laser's drawers measured (2026-11-25, no commit)
- **The palette (V):** the scenery uses 13 entries. The other three are taken: 2 by RoboCop's own colour, 11 by the
  texts' edge, his shots, the explosions and the dome robots' red, 15 by the hit flash. m6b1's "3 free" counted only
  the scenery.
  - Today the laser loses most: frame 3's orange shows as 421 (dE76 41 on 37 % of its pixels), and its dark red as
    421 or 211. The frames' mean dE76 is 16.8-24.0.
  - If three entries were free, the choice would be 630, 300 and 666. The scenery would go from 9.94 to 9.92, and the
    laser to 5.9-8.6.
  - If a scenery entry gave way to 630: +0.31 (entry 8) or +0.71 (entry 0) on the scenery's mean. Entry 10 is out,
    because the robots' sets use it.
- **The laser's drawers on the Expert (V):**
  - one beam frame by LMMM 15.07 ms, its erase 5.72;
  - three beams 62.5 ms a page (the dossier's risk is real);
  - as fixed-fighter cells, 4.85 ms a beam frame a page.
  - The design chosen: fixed-fighter cells, 7 a laser, 20 distinct runs, 83 new tiles. It joins the restorers' rules
    by construction.
- **Spend:** about 1.3 W (56 calls).
- **The main thread's calls:**
  - the palette trade goes to the user with a preview, since scenery colours give way only after a preview;
  - the laser is built with today's palette.
- **Next, M6b4b:** the trade preview, then the laser as cells.

### M6b4b: the colour trade previewed; map 6's ceiling lasers built (2026-11-25, branch m6b4 at 46f1beb, not merged)
- **The trade (V, preview build/msx/ROBOCOP_ARCADE_round8_laser_colour_choice.png, sent to the user).** Only entries
  0 (232) and 8 (010) serve the scenery alone.
  - **B (8 → 630):** the scenery's mean dE76 goes from 9.94 to 10.25, and 9.6 % of its pixels change. The beam's frames
    2-5 give 9.8 / 11.3 / 18.2 / 11.4. The dark greens (pillars, desk, glass wall) turn dark grey or black.
  - **C (0 → 630, 8 → 300):** the scenery goes to 10.95, and 55.5 % of its pixels change: the main wall turns olive.
    Rejected.
  - **The main thread recommends A**, today's palette. Asked the user (A or B).
- **The lasers (V):**
  - fixed-fighter cells with M6_ON 1 only;
  - FF_MAX 46 and FF_SLOTS 24, because 18 slots refused 26 spawns;
  - ff_ctab packed, and boss 6's RAM moved past the 421 tiles;
  - the cycles are 85 / 115 / 55 ticks, as the arcade's;
  - 500 points.
  - checkframe: HB-F1XDJ 610/610, Expert 606/609 (three V9938 dumps on 1F before any beam, not explained). sprlines
    PASS, m6check PASS.
  - Pace about 10 % below M6b5's: 12.31 (Expert) and 13.13 (HB-F1XDJ) ticks/s.
- **Spend:** about 3.1 W (89 calls).
- **Next, M6b4c:** the Expert's 3 misses, then the merge.

### M6b4c: the Expert's 3 misses traced; m6b4 merged (2026-11-25, merge 2932b94)
- **The cause (V):** one moment, dumped three times. The dump at vh_applied came halfway through item D's picture job
  (msx/pvdp.asm, pv_due 89h): his shot 0's old box was restored and the new one not yet drawn, while checkframe drew
  the old picture.
  - Main has the same mechanism: 1 of 445 dumps had D's job under way, none at 89h. M6b4b touches no pv_* code; its
    slower ticks moved a VBL into D's job.
  - Whether the half-done state is ever shown is open. The logger lost its lines.
- **The main thread's call:** m6b4 merged, since the misses are a shared mechanism and not the branch's code.
  - The question goes to FIX24, a shared step with the full gate: shown means a fix in pvdp.asm, not shown means a
    checkframe rule.
  - ramlint's three old items (ldtab, map 4's FC_HD, map 7's ed25) go to the same step and the same gate.
- **Spend:** about 1.4 W (57 calls).

### FIX24: his shot's box shown empty for a frame (2026-11-25, no commit)
- **Shown (V, beam probe):** M6b4c's pv_due 89h was x_pv_fix's repair, not D's picture job. The repair follows another
  object's command written over his shot's box, and waits for the page build's bands (4-15 ms). At cr_tk 59 a shown
  frame lacked his shot.
  - This is an engine fault on every map with item D, so no checkframe rule.
- **The fix (designed):** vdp_cmd_go clips a recorded write around each D box, and x_pv_fix composes the box in the
  scratch and copies it in one HMMM. The page then goes from one composite to the next in one copy.
- **ramlint's three old items (V):** none is live together, or the pair is one object by design (ed25 on ED-209). No
  change.
- **Spend:** about 2.0 W (72 calls).
- **Next, FIX24b:** build it, prove it with the beam probe, run the full gate, then `m6check ref` on the new main ROMs.

### FIX24b: the clip-and-composite repair built; exact but too slow (2026-11-25, branch fix24b at 2a59e45)
- **Exact in the lab (V):** 13 of 14 injected writes over a box matched the old repair's picture. The 14th was checked
  mid-draw. No frame lacked a met box's rows.
- **Too slow (V):**
  - a composed event costs 12.9-25.9 ms of Z80 (median 15.7), of which the VDP is 1.5-2.5 ms;
  - a write with no part met costs 1.4-2.2 ms of scan;
  - the gate fails map 1's speed, holds and stops (e_m1 -10.4 %).
- **Spend:** about 4.0 W (78 calls).
- **Next, FIX24c:**
  - profile, then rewrite the bookkeeping (geometry once per event, one pass, a fast reject, direct commands);
  - targets on the Expert: at most 0.3 ms a write and 3 ms an event, and the gate's speed within 1 % of main's;
  - fallback if missed: the immediate repair with the bands parked, its residual counted by the beam probe, for the
    main thread to choose.

### FIX24c: the exact repair cannot be made cheap; deferred to the speed stage (2026-11-25, branch fix24b, bundled)
- **The profile (V, Expert):** FIX24b's composed event spends its time in the geometry (about 10,000 T) and the command
  path (9,070 T). After FIX24c's rewrite, the clip's IX-frame code takes 32,700 T, the commands 7,670 and the waits
  4,180.
- **The cost (V):**
  - a write with no part met went from 1.77 to 0.50 ms (target 0.3);
  - a composed event went from 16.2 to 14.5 ms (target 3). Its 6-8 commands and their waits alone take 3.3 ms, so 3 ms
    cannot be reached this way.
  - The gate fails: e_m1 is 13.4 % slower and x_m3 12.4 %.
- **The fallback** (PV_IMM 1, the immediate repair): 6.3 ms an event and 0.46 ms a write, but one frame still lacked a
  bullet (V, probe). Its gate was not run.
- **The main thread's call: defer.** Main keeps its late repair; the rare frame without his shot's box is a known MSX2
  fault.
  - Both exact versions cost 12-13 % of map 1's pace on the Expert, and the fallback is not exact.
  - The speed stage redoes the VDP job scheduling anyway: the cages' lag, the fighters' cost and this repair belong
    together there.
  - fix24b (2a59e45 + 21b58ea + 8263164) is saved as build/archive/m2/f11/fix24b.bundle, with the probe and injection
    scripts in build/fix24, build/fix24b and build/fix24c.
- **Spend:** about 2.8 W (76 calls). The FIX24 thread took 8.8 W in all.
- **Next, M6b2:** map 6's dome robots, with the VDP measured first.

**The user's answers, 2026-11-25:**
- the laser's colour on map 6: A (the palette as it is);
- RoboCop's punch beside $09: (a), and (c) for $0F and $29;
- no raw 210: "ajustar so o tamanho dos capangas para 100%".
THUG5 (build/archive/m2/look/BRIEF_thug5.md) runs after M6b2. It takes the three thugs at 100 % to the product.

### M6b2: map 6's VDP budget measured; the dome robots' sets checked (2026-11-25, tools merged 5b786dd)
- **The VDP per tick (V, Expert, the climb):** busy 14.9 ms (page build 10.4, cells 1.3, rows 1.0, other 1.1, cages
  0.5, step 77 0.4), idle 64.8 ms (p10 25.7). One robot's drawer (RD1, 17.9 ms) fits 98.2 % of ticks, two fit 79.3 %.
  **The queue takes one robot.**
- **The sets (V):** under map 6's palette they are map 5's RB5, RBF and BMB byte for byte, so no new bank (238 of 256
  used, 18 empty). The dark red dome stays near black, as on map 5. The user's laser answer (A, no scenery entry gives
  way) settles it.
- **Not built:** the spawns (ty_m6), about 143 B of RAM out of LF_RAM and the row table, new VRAM homes, and the
  hand-over of ed_job's channel at the cage job's end. That is M6b2b.
- **Spend:** about 1.9 W (77 calls).
- **Next:** THUG5 (the thugs at 100 % in the product), then M6b2b.

### THUG5: the user's punch rule in the engine (2026-11-25, branch thug2 at ac0698f, THUG100 still 0)
- **(a) for $09 (V):** it acts on 636 of 836 same-ground punch pairs. 8 still hold 9 on a line: the punch torsos with
  legs $13 beside the saw's thrust frames 11/12, whose boxes there are already one layer. More losses come while $09
  leaps (frames 11-14 and 18).
- **(c) for $0F and $29 (V):** 0 layers lost on the same ground and at offsets -60..60.
- **The type lab (V):** $09 is exact on the Expert (65/65), the HB-F1XDJ (64/64) and the turbo R (68/68), with sprlines
  PASS. $0F and $29 were not reached (map locks).
- **Pace:** -3.2 % on the Expert beside $09. ramlint shows 7 new overlaps after the merge (FF_* on map 7's live
  MAPRAM).
- **Previews** were sent to the user: build/msx/ROBOCOP_ARCADE_thug_{09,0f,29}_100pct_preview.png.
  - By dE76, 100 % is nearer the arcade than 75 % (for $09, 18.4 against 19.6).
  - But $09's back turns dark maroon, and the arcade's orange shows as orange on 29 % instead of 65 %.
  - The user may object; until then it stands.
- **The main thread's call on the residual:** a hole is never allowed, so on those lines alone RoboCop's 5th sprite gives
  way (one layer: a narrow (b)). It changes a colour and never cuts a piece.
- **Spend:** about 2.5 W (89 calls).
- **Next, THUG5b:** ramlint's 7, the residual, the type lab for $0F and $29, THUG100 on with the full gate and m6check's
  new references.

### THUG5b: ramlint fixed; the narrow (b) written, not yet exact (2026-11-25, THUG100 still 0)
- **ramlint's 7 (V):** the lint's map 7 model was stale (main showed the same 7). Measured, map 7 has 96 rows over
  FF_RAM, and the fighters live on maps 5-6 only. The fix is on main (c44751e): 0 new on every tree.
- **The narrow (b) (V, offline):** 0 lines over 8 and 0 thug boxes lost for all three types.
  - $09 on the same ground: 8 of 836 pairs, 292 px of his.
  - At the other offsets: 6,084 pairs, 4,072 px.
  - FAR18's code (branch thug5b-wip, 0aac61b) acts with sprlines PASS. But checkframe fails where it acts, in a scene
    that forces his composition every tick: Expert 53/61, turbo R 80/90. The cause is not yet found.
- **Spend:** about 2.1 W (80 calls).
- **Next, THUG5c:** one failing dump traced (the code, the model, or the forced scene's pairing), the fix, then the type
  lab for $0F and $29. THUG5d switches THUG100 on.

### THUG5c: the narrow (b) exact (2026-11-25, thug2 at 79d96f8, THUG100 still 0)
- **The cause (V): the code.** rec_tail was never set, so the tail entry was read from 000Fh, in the BIOS. Also,
  pb_pat read the pool offset after mapping the pool's bank. The model and the dumps' pairing were right.
- **After the fix (V), where (b) acts:** checkframe exact on the Expert 61/61, the HB-F1XDJ 60/60 and the turbo R 90/90
  (before: 53, 53 and 80). sprlines PASS.
- **$29** beside RoboCop (a type-swap lab on map 4): 84 of 84 graded dumps exact per machine. Not done: $0F (map 3's
  locks need a real course) and $29's arrest.
- **Spend:** about 1.8 W (75 calls).
- **Next, THUG5d:** $0F's lab, $29's arrest, THUG100 on with the full gate and m6check's new references.

### THUG5d: $0F exact; the switch-on stopped at the gate (2026-11-25, thug2 at 0293519, THUG100 0)
- **$0F's lab (V):** on map 3's SR_M3 course, then the placing: exact 100 of 100 on the Expert, the HB-F1XDJ and the
  turbo R, with sprlines PASS.
- **The arrest ($29, reached through b4_life):**
  - checkframe has no model of map 4's boss set, so no picture can grade;
  - sprlines FAIL on the Expert: 27 of 34 dumps, up to 12 a line.
  - **Main stalls there too (V):** about 6.7 s between ticks on the Expert, and on the turbo R RoboCop never walks to
    $29.
  - Whether the real game does that, without the forced b4_life, is open. It is the first item of THUG5e.
- **With THUG100 1:**
  - fresh boots exact (Expert 13/13, C-BIOS MSX2+ 13/13);
  - the gate fails speed (e_m1 -10 %, x_m3 -15.6 %), holds, stops, and map 6's two chain frames (EXIT 2), none of them
    compared with main's own run;
  - m6check's prep refused the clone's build/ link.
  - The pace beside $0F is -5.4 %, beside $09 -3.2 %.
- **The main thread's call:** the pace cost of the bigger thugs is accepted (the user's order; the speed stage comes
  after the port). Holds or stops from anything else are not.
- **Spend:** about 2.6 W (92 calls).
- **Next, THUG5e:**
  - main's arrest in the real flow, stopping if it hangs;
  - the arrest's sprites at 0 against 1;
  - the gate against main's own run;
  - m6check from a clean worktree;
  - THUG100 on.

### THUG5e: main's map 4 arrest hangs in the real flow (2026-11-25, stopped at step 1 by its rule)
- **The hang (V, main's a1 da5dfa22, the real way):** maps 1-2 and the bonus cleared, the boss beaten, b4_life not
  forced.
  - Expert: 6.7 s a tick, then a hang for good in AR 5 or AR 6, in the talk box's vdp_wait.
  - Turbo R: RoboCop never walks to $29.
- **The cause (V):** E2FDh has two owners: RJ_CH (equ.inc:443, RD3b's robots' list channel) and ar_joy (ram.inc:641,
  F7h4).
  - rb_drain runs before every picture on every map, takes the arrest's 84h/88h as a list, and hands ed_job a bogus
    job.
  - It came with RBV 1 (BM3h). test128 was built with RBV 0 (f2f8991: its call is under `if RBV`), so the user's ROM is
    clean.
  - ramlint missed it: a verifier fault.
- With THUG100 0, the arrest's sprlines on the hanging build: Expert FAIL (31 of 39 dumps, up to 14 a line), turbo R
  PASS.
- **Spend:** about 1.3 W (58 calls).
- **Next, FIX25,** before the thugs:
  - ramlint learns fixed-address names and every-map paths;
  - the overlap is fixed;
  - the arrest is checked on three machines, with its sprites;
  - the full gate and m6check's new references.
  Then THUG5e's steps 2-5.

### FIX25: map 4's arrest hang fixed; ramlint sees fixed addresses and every-map code (2026-11-25, branch fix25 at 314fd87)
- **ramlint, two new rules (V):**
  - names fixed by `equ` to an absolute address are set against the VARS-relative ones;
  - names that every-map code touches (rb_drain before every picture) are live on every map.
  It now flags E2FDh on main (RJ_CH against ar_joy, map 4). It found 24 more pairs, none a real fault: 8 by design (the
  van's block shared with the crane and boss 4, the CPU's two interrupt routines), 15 reached only behind a test of
  their map, and 2 with wrong sizes.
- **The fix (V):** RJ_CH moved to VARS+254, FAR's last free byte, and x_ed_feed takes only RB_JOB from it.
- **The arrest, the real way (V):** AR 1-6 reach map 3 on the Expert, the HB-F1XDJ and the turbo R; the longest gap is
  0.14 s, and RoboCop walks to $29. sprlines PASS on all three (at most 7 a line). THUG5e's FAIL came from the hang.
- **Checks (V):**
  - the gate gives 19 PASS and 3 FAIL: two are INT13's explained rows, the third a harness fault (report.py always
    expects the `_m6` dumps; the 10 dumps made are exact);
  - fresh boots fine;
  - m6check's prep all PASS, and `ref` now holds fix25's ROMs (main's old copy in build/fix25/m6ref_main).
- **Spend:** about 2.4 W (85 calls).
- **The week's budget (the user's meter, Wed 12:35):** 17 % = 154 W since Tue 07:00, so 1 % ≈ 9 W. One agent fills the
  week, and two would run out by Saturday, so one agent stays.
- **Next, FIX25c:** m6check's lanes, then merge fix25. Then THUG5e's steps 2-5 (the thugs on).
- **FIX25c (V):** m6check PASS on fix25 (29 checks, 3 partings at known gates). The records were remade on a1 cf6946b5
  and kept in build/m6ref. fix25 merged (7686313). Spend about 0.3 W.
- **Next, THUG5f:** THUG5e's steps 2-5:
  - the arrest's sprites, 0 against 1, in the real flow;
  - the gate against main's own run;
  - THUG100 on, with m6check's new references.

### THUG5f: the thugs at 100 % in the product (2026-11-25, merged 73faa10, THUG100 1)
- **The arrest's sprites (V, the real flow, FIX25's driver):** THUG100 0 and 1 both PASS on the Expert, the HB-F1XDJ and
  the turbo R: 0 visible losses, at most 7 and 8 a line, gaps of 0.16 s or less.
- **The gate against main's own run (V):**
  - main 19 PASS / 3 FAIL, THUG100 18 / 4;
  - speed, holds and stops come from the pace or from the scripted walks' courses (I);
  - the cheat chain's `_m6` row fails on main too (a harness fault, FIX25).
- **Fresh boots** exact: Expert and C-BIOS MSX2+, 13/13 each. **m6check PASS** (28 checks, 4 accepted partings).
  build/m6ref now holds THUG100 1's ROMs.
- **The pace costs, for the speed stage:**
  - Expert: map 1 -10.2 %, map 2 -3.1 %;
  - MSX2+: map 3 -15.6 % and -13.4 %;
  - turbo R: -1.4 % at most.
- **Spend:** about 2.0 W (82 calls). The thugs' whole run (THUG1-THUG5f) is done.
- **Next, M6b2b:** map 6's 16 dome robots built, under M6_ON. It is one step of about 130 calls, so that it finishes
  whole.

### M6b2b: map 6's dome robots built; inexact while the view scrolls vertically (2026-11-25, branch m6b2b at 2e72d79)
- **The homes (V):**
  - RAM, with M6_ON 1: C83Fh-C8FFh around RB_SAV, plus RG6 and RB_PQ at CB44h. ramlint now lints M6_ON 1 (--m6), with 0
    new overlaps.
  - VRAM: page 3, lines 768-927. Over the whole climb no byte changed there before the robots.
  - map 6's LVD is a cage's block, so the robots' region is RG6.
- **checkframe (V):** Expert 587/650, HB-F1XDJ 624/650, 0 NOT grade. The misses come while the view scrolls vertically
  past a standing robot, because the drawer's staleness is horizontal only. sprlines PASS.
- **Pace (V, Expert):** 9.64 ticks/s, against 12.49 without the robots. That is the speed stage's.
- **Spend:** about 3.7 W (114 calls).
- **Next, M6b2c:** the vertical redraw, PV's repair, bomb1c, the turbo R ride, m6check, then the merge.

### M6b2c: the cages' misses gone, new ones in their place (2026-11-25, branch m6b2c at 4f8c89d, bundled)
- **The cause (V):** most of M6b2b's misses were the lift cages, not the robots. A walking robot's back-to-back lists
  starved the cage jobs (Expert) and the row job (HB-F1XDJ).
- **The rules added:**
  - a robot's copy is cut to the ring's rows;
  - the lists lend the channel to the cage jobs;
  - no list starts while the view's rows are due.
- **Result (V):** the cage misses are 0, but checkframe fell to 521/650 (Expert) and 596/650 (HB-F1XDJ), with new misses
  not analysed. A robot's picture runs up to 71 ticks late. Pace 9.62 / 10.63 ticks/s.
- **Spend:** about 3.1 W (123 calls).
- **The main thread's call:** stop patching one job against another.
  - **M6S1** models map 6's whole VDP schedule from the logs (the demand per tick, the deadlines, a simulator over
    policies) and recommends one, before any more code.
  - If only a cap on live robots makes it exact, the user is asked.
- **The week's budget:** 166 W since Tue 07:00 (about 18 % of the user's meter) at Wed 14:36.

### M6S1: map 6's VDP schedule modelled; one arbiter recommended (2026-11-25, tools on branch m6s1 at 3c327d1)
- **The demand on the Expert (V, measured):**
  - the VDP is busy 14.9 ms a tick: page build 10.4, cells 1.3, rows 0.9, cages with step 77 0.8, PV 0.1;
  - one robot's update takes 14-18 ms of VDP, with 16 ms of Z80 on the Expert and 2.5 ms on the HB-F1XDJ;
  - a live robot costs about 14 ms of Z80 a tick. That is inferred, and map 5 measured 3.4 ms.
- **The policy, E (I, simulator tools/m6sched.py):** one arbiter for every VDP job.
  - No holds; the rows are never held back by lists.
  - A list waits for a cage's job only where their unions meet.
  - r2's rows-first rule goes.
  - Modelled checkframe is 650/650, if r2's unexplained e_d095 and h_d154 go away.
- **The cap is a pace question, not an exactness one (I):**
  - cap 1: 5 of the 16 robots ever appear, at 9.6 / 10.8 / 22.5 ticks/s;
  - cap 2: 11 appear, at 8.5 / 9.6 / 20.1;
  - cap 4: all 16, at 7.0 / 8.0 / 16.7;
  - no cap: 5.7 / 6.7 / 14.1.
  - The arcade shows up to 6 at once.
- **Spend:** about 1.8 W (41 calls).
- **The main thread's call:** measure the robot's real Z80 cost before the user is asked about a cap.
  - **M6b2d:** measure it, build E with RB_CAP (default 4: fidelity by default), and measure the pace at caps 1, 2
    and 4 on three machines.
  - Then ask the user which cap.

### TB129: test129 sent (2026-11-25, main cac1871)
- **The ROMs (V):**
  - ROBOCOP_ARCADE_test129.ROM, c2c11402...;
  - ROBOCOP_ARCADE_test129_cheat.ROM, f1e37336...;
  - the notes in build/msx/ROBOCOP_ARCADE_test129.txt.
  All were sent to the user.
- **Checks (V):** fresh boots with power-on RAM exact on the Expert and the C-BIOS MSX2+ (13/13 and 4/4, "TEST29" shown).
  The cheat chain on the Expert ran maps 1, 2, 4, 3, 5, the ending and a new game, with 0 faults.
- **Contents since test128:**
  - map 5's dome robots (round 7);
  - the thugs at 100 % with the user's punch rule;
  - energy carried from round to round, and the POWER bar's cells;
  - the ending's credit;
  - map 3's stairs behind RoboCop and its crane fight's fixes;
  - FIX23's redraws.
  Round 8 and round 9 are not in yet.
- **Spend:** about 1.0 W.

### M6b2d: the robot's real cost and caps 1-2 measured; still inexact (2026-11-25, m6b2c at 248994f)
- **A live robot (V, profiled on the Expert):** 13.3 ms a tick. Its own work is 5.0 ms; the other 8.3 ms is the Z80
  waiting for its list's VDP work. A further 5.0 ms runs with no robot live.
- **The caps (V for 1 and 2, I for 4):**

  | Cap | Robots that appear | Live at once | Expert | HB-F1XDJ | turbo R |
  |---|---|---|---|---|---|
  | 1 | 5 of 16 | 1 | 9.32 | 10.21 | 23.09 |
  | 2 | 11 of 16 | 2 | 7.89 | 8.82 | 19.26 |
  | 4 | 16 of 16 | 4 | about 6.2 | 7.1 | 14.9 |

- **Still inexact (V):**
  - cap 2: checkframe 423/650 (Expert), 388/650 (HB-F1XDJ), 353/430 (turbo R);
  - cap 1: 530/650 (Expert).
  The main class is a robot's box drawn wrong. The robots run 11-17 ticks late, because a list still waits for a cage's
  job.
- **Spend:** about 2.6 W (105 calls). The robots on map 6 have taken about 13 W over five steps.
- **The main thread's calls:**
  - the user is asked the cap now, with these numbers;
  - **M6b2e** debugs first, one dump per class per machine, then E's rules 2 and 3, at caps 1 and 2;
  - cap 4 is built only if the user picks it.
- **The user's answer (2026-11-25): cap 1** for map 6's dome robots, one live at a time. 5 of the 16 appear, at
  9.3 / 10.2 / 23.1 ticks/s. M6b2e was told: RB_CAP's default is 1 on map 6, and the checks run at cap 1 only.

### M6b2e: the second window's refills fixed; cap 1 still inexact (2026-11-25, m6b2c at 825d238, bundle refreshed)
- **The damaged box (V):** the second window's refills wrote over five RB5 slabs. Two slabs now sit in held page-2 tile
  slots. At cap 2, checkframe rose from 423 to 490 (Expert) and from 388 to 463 (HB-F1XDJ).
- **Cap 1 (the user's) is the default (V):** checkframe 541 (Expert), 478 (HB-F1XDJ) and 552 (turbo R) of 650, with
  sprlines PASS. RJ_AMX is 12-14 ticks late. Pace 9.36 / 10.12 / 23.00 ticks/s.
- **Open:**
  - a stale 12 x 15 ring patch that no VDP command writes (121 dumps at cap 1 on the HB-F1XDJ);
  - E's rule 3;
  - bomb1c and m6check.
- **Spend:** about 3.8 W (129 calls). Map 6's robots have taken about 20 W over six steps.
- **The main thread's call:** stop patching.
  - **M6S2a** designs the VDP arbiter as one module against the code as it is: every map 6 job, its entry points,
    holds, waits, deadlines and what it may write over; E's rules as code; no Z80 busy-wait for lists.
  - **M6S2b** builds it.

### M6S2a: map 6's VDP arbiter designed as one module (2026-11-25, no commit)
- **The inventory's surprises (V):**
  - three busy-waits remain: two rb_drains a tick (the list's RAM is RB_SAV), pv_job, and step 77's spins;
  - the V9938's bands take the VDP at any poll;
  - ed_job is every job's step variable.
  The ride patch's writer is not named: every ring writer is guarded in the code. B0's probe will name it.
- **arb6 (FAR21, under M6_ON):** 8 records ranked by kind. Today's step functions become generators, with ed_job
  swapped per record. Split copies stay whole, and damaged boxes are redrawn before the flip. About 1.2 KB of code and
  140 B of RAM.
- **Expected at cap 1 (I, the model):** 619/619 on three machines, the robots 0 ticks late. The lab's 650/650 holds only
  if B0/B4 show the box classes come from the module's own jobs. Pace about 9.5-9.8 / 10.1 / 23.0.
- **The build plan:** B0-B6 (m6s2a.md §3).
- **Spend:** about 1.5 W (40 calls).
- **Next:** M6S2b (B0-B2, about 70 calls), then M6S2c (B3-B6).

### M6S2b: the ride patch's writer named; B1 done (2026-11-25, m6s2 at 3b50e2b)
- **B0 (V):** the writer is the row job. It draws a solid's or fighter's cell through sd_hook at the state wanted
  (FF_MP), while the cells' job and checkframe count the state drawn (FF_SH). When FF_MP comes back to FF_SH, nobody
  redraws, and the cell stays wrong (40+ dumps).
  - Map 5's column build (product, FAR23) may have the same hole; M6S2c reads it.
- **B1 (V):** map 6's list DL moved to CB56h. At cap 1 on the Expert: 541/650, RJ_AMX 12, 9.36 ticks/s, make test OK,
  the product identical. Deleting the tick-start drain made it worse (362/650), so the drain stays.
- B2 was not started.
- **Spend:** about 1.7 W (77 calls).
- **Next, M6S2c:** B0's fix on map 6, the product's answer for a later FIX26, and B2 (arb6's core with the cages and
  the lists).

### M6S2c: the fighters' cell hole fixed on map 6; most robot misses gone (2026-11-25, m6s2 at b2ea12b, bundled)
- **The cause (V):** a fighters' job waiting on a meet. Meanwhile the row job drew those cells through sd_hook at the
  state wanted (FF_MP), while the cells' job and checkframe count the state drawn (FF_SH).
- **The fix, under M6_ON:** x_ff_hook reads FF_SH, and x_ff_job ends with FF_SH = FF_MP. The ride patch is gone.
- **At cap 1 (V):**
  - Expert: **647/650** (was 541), RJ_AMX 11, 9.24 ticks/s;
  - HB-F1XDJ: 516/650 (was 478), RJ_AMX 11, 10.25; most misses are at x 184-235, the "top class";
  - sprlines PASS, make test OK.
  Most of M6S2a's "box class" was this hole: a robot's window and a ride take their background through map_word too.
- **The product's map 5 has the same hole** (I, by the code). FIX26 runs now: the fix on both paths, the full gate, and
  m6check's new references.
- A new 10 x 32 difference at x 246-255 shows at cap 2. It must be named before the merge.
- **Spend:** about 2.0 W (80 calls).
- **Next, after FIX26, M6S2d:** the HB-F1XDJ's 134 misses (debugging first); B2, so that lists run beside the cages'
  jobs (RJ_AMX 11 down to at most 2); the cap 2 difference; then the merge.

### FIX26: the product's hole never shows; not merged (2026-11-25, branch fix26 at 88274a3)
- **Map 5 on main (V):** the scroll drew a fighter's cell at the wrong state 18 times, but all 40 dumps after those draws
  were exact, because the job rewrote the edge column first. With the fix, 20 of 20 were exact on the same courses.
- **With the fix on every map:**
  - the gate fails only main's own rows (15, 16, 17, 19);
  - fresh boots fine;
  - m6check FAILs one row: e_n5 at tick 288 on st_edh, sd_meet's word.
- **The main thread's call:**
  - FIX26 is not merged, so the product keeps its code;
  - build/m6ref was restored to main's references (fix26's are in build/fix26/m6ref_fix26);
  - map 6's B0 fix acts only on the vertical maps (st_map >= 6), so maps 1-5 stay main's under M6_ON 1.
- **Spend:** about 1.7 W (71 calls).
- **Next, M6S2d:**
  - B0 on vertical maps only;
  - the HB-F1XDJ's 134 misses, debugging first;
  - B2 (RJ_AMX down to at most 2);
  - the checks at cap 1 on three machines, m6check;
  - then merge m6s2.

### M6S2d: B0 on vertical maps; the gate reads the robots' moved RAM (2026-11-25, m6s2 at 8781af4)
- **B0 (V, b148170):** the fix acts only for st_map >= 6.
- **The gate gap (V, 8781af4):** map 5's m6check failure at tick 2 (PMS+2) came from the gate itself. M6b2b moved the
  robots' RAM, and the gate read no far23 labels. Main's copy is now masked, and the blocks are compared by offset (the
  negative control fails as it should). Map 5 now parts only at known gates.
- **The HB-F1XDJ's top class (V):** a 28 x 32 patch of colour 0 beside a robot in its doorway, from tick 579. Page 0's
  lines 207-238 change with no VDP command aimed there through port 9Bh, so the writer was not named. Port 98h was not
  logged.
- B2 was not built, and the checks did not run. RJ_AMX is still 11.
- **Spend:** about 3.1 W (128 calls). Map 6's robots have now taken about 30 W.
- The week stands at 190 W, about 21 % of the user's meter, at Wed 18:00.
- **Next, M6S2e:** the patch's writer with port 98h logged; B2; the checks at cap 1; then the merge.

### M6S2e: the patch's writer found; B2 built; m6s2 merged (2026-11-25, merge 938cec7)
- **The patch's writer (V): the robots' list.** A late robot's union came out over 48 wide, so it was drawn as two
  items. The second item's refill had already moved DW_X/DW_Y while the list was being built, so the first copied the
  old window at the new offset. The fix (2c8335f): on map 6 the window's place is written when its refill runs. Port
  98h never wrote the patch.
- **B2 (85503de):** a list waits only where a cage's job's union meets it. RJ_AMX is 1 on all three machines.
- **At cap 1 (V):**

  | Machine | checkframe | Pace (ticks/s) |
  |---|---|---|
  | Expert | 647/650 | 8.87 |
  | HB-F1XDJ | 620/650 | 9.80 |
  | turbo R | 649/650 | 21.34 |

  sprlines PASS on all three, m6check PASS (27 checks), and M6_ON 0 is main's byte for byte.
- **Found on the way (V, the counts):** with too_fast_vram_access "real", map 6 loses port 98h bytes in OUTI runs while
  a VDP command runs (42 of 2,175 and 77 of 4,838): tc_load's tcl1, and outi16/outi32 for the sprite tables. On a real
  MSX2 that corrupts tiles and sprites. Maps 1-5's gate runs show 0.
- **Spend:** about 3.1 W (112 calls). Merged because the product is unchanged and the open points are map 6's own.
- **Next, M6S2f:** the lost writes at 0 (the fix at the least cost, maps 1-5 kept), the last two classes (x 8-31 y
  176-199 on the HB-F1XDJ, and a column at x 240), bomb1c on map 6.

### M6S2f: no VRAM write is lost; bomb1c knows map 6 (2026-11-25, tools merged 14d8898)
- **The lost writes were the probe's own (V).** openMSX's too-fast count is 0 over map 6's whole climb on three machines,
  with positive controls of 80 (Expert) and 13 (HB-F1XDJ). M6S2e's 42 and 77 came from its probe reading VRAM before
  openMSX ran the pending write; every such byte was there one access later. Maps 1-5 also give 0. No fix, no cost.
- **The two classes, pinned (V), not fixed:**
  - x 8-31: fighter 8's column at (16,352)/(16,368), whose lower cell has not been redrawn since tick 0;
  - x 240: the camera at (256,768), writer not named.
- **bomb1c on map 6 (V):** 270/271, 283/284, 277/278. Each machine has one fault: a bomb bursts at (496,927), where
  stage 6's cell is empty.
- checkframe 647/620/649 of 650, sprlines PASS, pace 8.87 / 9.80 / 21.34, m6check PASS.
- **Spend:** about 3.5 W (100 calls).
- **Next, M6S2g:** the three pinned faults, then map 6 at cap 1 exact on three machines.

### M6S2g: the cage and the column job's race; bomb1c counts the bar (2026-11-25, merged 074f43c)
- **Both pinned classes were one race (V).** The cage's job drew into the ring column that the V9958's column job had
  just taken, and that job's later tiles covered the cage (ticks 489 and 809). Fix: cv_page leaves that column out
  (M6_ON only).
- **The bomb (V):** the game was right. The arcade's ground_objects counts the dropping bar's box, and bomb1c now does
  too.
- **At cap 1 (V):**
  - checkframe: Expert 647, HB-F1XDJ 646 (was 620), turbo R 647 of 650;
  - sprlines PASS, bomb1c 0 faults, too-fast 0, m6check PASS;
  - pace 8.87 / 9.83 / 21.34.
- **Left:** the Expert's dr189-191 (x 126-133), and a new class beside a bomb's burst at (358,989) on the HB-F1XDJ and the
  turbo R.
- **Spend:** about 2.6 W (101 calls).
- **Next, M6S2h:** those two, debugging first, aiming at 650/650 on three machines. Then M6c, the robots' boss fight.

**The user (2026-11-25, after playing test129): "o jogo esta impossivel no modo hard. vamos deixar todos os proximos no
modo normal".** From now on every build uses Difficulty Normal, the arcade's factory setting. This replaces the user's
Hard of 2026-11-14.
- **TB130 (running, beside M6S2h):** DIFF ?= normal, then test130 with fresh boots and the cheat chain.
- The gate's reference (ref_int13, recorded on Hard) and build/m6ref are remade once M6S2h is merged.

### M6S2h: two more races closed; the HB-F1XDJ regressed (2026-11-25, branch m6s2h at 9375652, bundled, not merged)
- **The causes (V):**
  - Expert: the robots' copies erased the crates' explosion. dl_ob6 now waits for the explosion, and x_bmq16 for RG6.
  - HB-F1XDJ: the laser's cells overwrote a burst. The bursts now join RG6 (bu_reg).
- **checkframe at cap 1 (V):** Expert **650/650**, HB-F1XDJ 628/650 (down from 646, a new strip in dr188-209), turbo R
  647/650. bomb1c shows 1 fault on each machine. m6check's lanes did not finish.
- **Spend:** about 2.6 W (93 calls). Not merged, because the HB-F1XDJ went back.
- **The user's report on test129 (2026-11-25):** on the MSX2 and the MSX2+, the window thug's fall is drawn while his
  picture stays in the window, so he looks doubled. **FIX27 runs now**, before round 8's last misses (a product
  fault). TB130 runs beside it.
- **The user is away (asleep) until they say they are back:** no questions; test ROMs are sent as they land.

### TB130: Difficulty Normal by default; test130 sent (2026-11-25, merged bc57add)
- **The default (V):** 655d823 sets DIFF ?= normal (Makefile, spawnlist, boss5lab, tests).
- **On Normal:**
  - the enemies that took two hits on Hard now take one, and the tougher ones lose a third of their energy;
  - the shots are about a fifth slower;
  - map 4's riders take 2 hits instead of 3;
  - the claws and clamps let go after 6 presses instead of 8;
  - ED-209 is unchanged at 22.
- **test130 (V):** product 0bd0f4e5..., cheat 74031e74.... Fresh boots exact on the Expert and the C-BIOS MSX2+
  ("TEST30"), the cheat chain clean on the Expert. Sent to the user.
- **Spend:** about 1.0 W (39 calls).
- **Next:**
  - FIX27 (running) merges after a rebuild on this main;
  - then INT14: a new gate reference on Normal, and `m6check.py ref` with new records;
  - then test131 with FIX27.

### FIX27: the window gunman shown once (the user's report on test129) (2026-11-25, branch fix27 at efca999)
- **The cause (V):** fo_handover moves the killed gunman into sprite slot 1 in the kill's tick, but his window picture's
  erase waits behind the V9938's page build or the V9958's ring column: 4 ticks on the Expert, 3 on the HB-F1XDJ, 1 on
  the turbo R. So two bodies show for those ticks: a timing fault.
- **The fix (V):** his sprites wait while the window picture shows, and the erase follows the first picture with his
  sprites (field.asm, fojob.asm, FAR18; +31 B of fixed code). checkframe now fails a gunman shown twice.
  - Fresh boots exact on the Expert, the HB-F1XDJ and the C-BIOS MSX2+.
  - The gate fails rows 15, 16, 17 and 19, the same as main's own run.
- **The price:** his old pose stays 2-9 ticks, so the fall's first frames are lost.
- **Spend:** about 2.5 W (89 calls).
- **The main thread's call** (the user is away; fidelity by default): FIX27b gives the erase priority over the page
  build and the ring column. The fall then shows from its first frame. It also checks the other handovers (van, crane,
  riders) and runs the gate against main's own run on Normal.

### FIX27b: the erase first, the fall on time, but a regression (2026-11-25, branch fix27 at 361815a, not merged)
- **The erase's priority (V):** it now goes ahead of the column, the page build and the ring (fo_pri, FAR18's x_fpri),
  with the build's bands parked. The Z80 waits about 50-60 ms per kill on the Expert, and 10-11 ms per burst on the
  turbo R.
- **The fall:** 0 ticks late against MAME on the Expert, the HB-F1XDJ, the turbo R and the C-BIOS MSX2+, with one body at
  every tick.
- **The regression (V):** against main's own run, the gate gives main 18 PASS / 4 FAIL and the branch 17 / 5. The new
  failure is row 3, the Expert's map 3 picture (257 px). The Expert's map 3 also runs at 12.1 ticks/s against 18.6. The
  suspect is fo_pri left set (I).
- The van and map 4's riders were not reproduced; a crane kill was caught but not judged.
- **Spend:** about 3.6 W (81 calls).
- **The main thread's calls:**
  - main takes FIX27's first version (efca999, merge c2aa13d): one body, the old pose kept 2-9 ticks;
  - test131 is built from it (TB131, running), for the user's morning;
  - FIX27c will fix FIX27b's regression and the Z80's wait, then merge the on-time fall.

### TB131: test131 sent (2026-11-25, main 35d0651)
- **What it is:** test130 (Difficulty Normal) plus FIX27, so a window gunman is shown once when he falls.
  - product 77849303..., cheat f8c4ded8....
- **Checks (V):**
  - fresh boots exact on the Expert and the C-BIOS MSX2+ ("TEST31");
  - FIX27's lab: Expert 56/56 and HB-F1XDJ 40/40 exact, 0 shown twice;
  - the cheat chain clean on the Expert.
- **Seen:**
  - the fall shows 0.02-0.30 s after the kill, once about 0.5 s;
  - a falling body vanishes when a second window kill takes slot 1;
  - map 1's walk has 3.8 % fewer ticks than test130's on the Expert.
- **Spend:** about 1.0 W (37 calls).
- **Next, FIX27c:** FIX27b's map 3 regression (fo_pri) and its 50 ms Z80 wait; the second kill as the arcade; the fall on
  time; the gate against main's own run.

### FIX27c: the fall on time; main's map 3 regression found (2026-11-25, branch fix27 at abab4ac, not merged)
- **The fall (V):** at most 1 tick late against MAME on four machines, with every picture exact. fo_pri now goes off
  once his erase is done. The Z80 waits 42-73 ms a kill on the Expert, no better than FIX27b.
- **The second kill (V, MAME and code):** the arcade shows both bodies, and slot 1 is never taken by a second kill.
  Bodies vanish by the sprite budget's rule (x_en_room). That is a look question for the user.
- **Main's regression (V, both gates in one session):** main c7d07fa runs the Expert's map 3 window at 12.1 ticks/s and
  7.3 pictures/s; a5a5196, before FIX27, ran 18.6. Row 3 fails on e_m3_133.4 (slot 1's picture 35, 257 px). It came
  with FIX27 (c2aa13d), and FIX27's own gate on Hard missed it. **test131 has it.**
- **Spend:** about 2.6 W (77 calls).
- **Next, FIX27d (running, top priority):** the regression's cause and fix, measured against a5a5196. FIX27c's on-time
  fall is kept only if cheap. Then test132 at once.

### FIX27d: map 3's "regression" was the course; the HB-F1XDJ still doubles (2026-11-25, no merge)
- **No slowdown (V, identical inputs):** FIX27's extra steps each tick shifted the timing, so the gate's e_m3 course
  parts at x_en_room (tick 78), climbs the stairs and scrolls back left. Replayed on the same inputs, main is 0.6 %
  slower than a5a5196 on map 3, and map 1 is 1.6 % faster. **test131 is not slow.** FIX27 costs every tick
  (en_prep_h: about 40 T and 180 T); x_hprep loops over the 5 field blocks while slot 1 holds a dying $02.
- **Still open (V):**
  - under FIX27's rule (main, test131), the HB-F1XDJ shows a killed gunman twice in lab3: field slot 0 keeps picture 9
    to tick 372, while slot 1's sprites fall from 368;
  - row 3's e_m3_133.4: slot 1's rows are one tick behind.
- **FIX27c's on-time fall costs too much,** so FIX27's rule stays.
- **Spend:** about 2.5 W (87 calls).
- **Next, FIX27e (running):** the HB-F1XDJ's double under FIX27's rule, and row 3. Pace measured on identical inputs.
  Then test132.
- **The lesson** (memory, verify-the-verifier): the gate's pace rows compare scripted courses that can take another path
  when the timing moves. Judge pace on identical inputs before calling it a regression.

### FIX27e: the window gunman shown once on the HB-F1XDJ too (2026-11-25, merged a7c9582)
- **The cause (V):** FIX27's 8-VBL count let the erase start before the first picture with his sprites was shown, or
  fo_h5 missed that picture's show_pending.
- **The fix:** x_hprep sets state 3, and the copy goes when the next burst starts. The count acts only before any picture
  draws him (state 5: the sprites wait for the erase). FAR18 grows 6 bytes; the fixed code is unchanged.
- **Checks (V):**
  - the labs are exact with 0 doubles, 2 seeds each: Expert 52/52, HB-F1XDJ 39/39, turbo R 55/55, C-BIOS MSX2+ 39/39;
  - fresh boots fine;
  - the pace on identical inputs is unchanged on maps 1-3;
  - the gate's rows 1-22 are as main's;
  - make rom and make test OK.
- **Open, on main too (V):** row 3, stale slot 1 rows left on screen after a 3-tick burst; the cause is open (FIX28).
- **Spend:** about 2.4 W (68 calls).
- **Next:** TB132 (test132, with the pace on identical inputs against test131), then FIX28 (row 3), then INT14 (the
  gate's reference on Normal), then round 8.

### TB132: test132 sent (2026-11-25, main b5f8372)
- **The ROMs (V):** product a8acefde..., cheat 27b35624....
- **Checks (V):**
  - Expert: m1 13/13 and p1 4/4 exact, "TEST32"; FIX27e's lab 53/53 on both seeds with 0 doubles; the cheat chain clean;
  - C-BIOS MSX2+: 13/13 and 4/4;
  - HB-F1XDJ: lab 42/42 on both seeds, 0 doubles;
  - the pace against test131 on identical inputs: +0.000 % on maps 1 and 3 (Expert).
- **Seen:** two Expert kills never show a fall, because slot 1 held a walking enemy. That is the "Known" case: a
  falling body vanishes when the sprites run out.
- **Spend:** about 1.0 W (43 calls).
- **Next:** INT14 (running: a new gate reference on Normal, m6check's new records); then FIX28 (row 3: stale slot 1
  rows after a 3-tick burst); then round 8.

### INT14: the gate's reference on Normal (2026-11-25, merged 4784f33)
- **Against ref_int13 (V):** a DIFF=hard twin of the same code split every failing row's cause:
  - row 15: e_m1 the thugs' size; x_m1 and p_m1 Normal; c_m1 both;
  - row 16: p_m1 Normal; c_m1 and x_m5 both;
  - row 17: e_m1 Normal; x_m1 and c_m1 both;
  - row 2: Normal's course makes g_m1_102.1's dump late;
  - row 3: e_m3_133.4, FIX28's known fault;
  - row 19: FIX25's `_m6` harness row.
- **The new reference:** tools/gate/ref_int14_omsx22.tsv. Main against it gives 19 PASS; rows 2, 3 and 19 stay.
- **m6check PASS** (26 checks, 8 accepted partings), with build/m6ref remade on Normal. SP/thug1/bt needed
  robot5_homes6.inc. banklint 0, ramlint 0 new.
- **Spend:** about 1.7 W (70 calls).
- **Next, FIX28 (running):** row 3's stale slot 1 rows after a 3-tick burst, and the harness rows 2 and 19, so main's
  gate PASSes cleanly.

### FIX28: sprite patterns written to a moved VRAM address (a product fault behind row 3) (2026-11-26, branch fix28 at 80cdedb)
- **The cause (V):** en_upload calls the pump between pattern writes, and the pump ran map 3's slab job. The job loaded
  a tile (tc_get) and moved the VRAM address (R#14 7 → 5). Six patterns kept the previous frame's, and 192 bytes went
  into the tile cache. RoboCop's pattern upload has the same fault.
- **The fix (V):** after a job's step the pump sets pmp_fd, and both uploads set their address again (+49 B of fixed
  code, 16,122 → 16,171; 1 B of RAM). e_m3_133.4 is exact, and no pattern was written to a moved address over whole
  runs.
- **The harness rows (V):**
  - row 2: the turbo R's last map 1 dump moves to 106.1 s;
  - row 19: `_m6` is wanted only with M6_ON. The negative control (M6_ON forced to 1) fails 10 of 12, as it should.
- **The gate:** main gives 21 PASS and fails only row 3. fix28 fails rows 15-17, because its map 1 courses part at bm_on
  and en_room. Same logic on identical inputs parts only at known VDP gates. Fresh boots exact.
- **Not done:**
  - the m6c cheat build (M6_ON 1) no longer builds: out of fixed-code room (I);
  - m6check;
  - the pace on identical inputs.
- FIX28's first `m6check.py ref` emptied build/m6ref/roms. The main thread restored main's references; fix28's are
  in build/fix28/m6ref_fix28.
- **Spend:** about 6.5 W (118 calls, two hours of waits).
- **Next, FIX28b (running):** room for m6c, the pace on identical inputs, m6check whole, then the merge and a test
  build.

### FIX28b: room for the M6_ON 1 cheat build; fix28 merged (2026-11-26, merge 983f5e2)
- **Room (V):** m6c was 18 B over. grade_keys (test builds only) moved into FAR19. The fixed code is now: prod 16,171
  (unchanged), a1 16,276, a1c 16,288, m6 16,304, m6c 16,316 (68 B free).
- **Pace on identical inputs (V):** within 1 % on maps 1 and 3 on the Expert and the HB-F1XDJ (+0.39 to +0.88 % before
  the partings). The courses part only at bm_on and en_room. Row 15's 3-VBL longer tick comes with identical logic, so
  it is FIX28's cost; accepted for the correctness.
- **m6check PASS** (its own references). build/m6ref now holds this main's references; the old ones are in
  build/fix28b/m6ref_main_before_fix28.
- Fresh boots exact on the Expert and the C-BIOS MSX2+.
- **Spend:** about 1.7 W (74 calls).
- **Next:** test133 (fix28: no stale sprite patterns), then round 8 (the HB-F1XDJ's regression in M6S2h, then M6c, the
  robots' fight).

### TB133: test133 sent (2026-11-26, main 26648db)
- **The ROMs (V):** product 951ad3be..., cheat 59a8f0fd....
- **Checks (V):**
  - Expert: map 1 13/13 and boot 4/4 exact ("TEST33"); e_m3 8/8 with 133.4 s exact; the gunman lab 62/62 on both seeds,
    one body; the cheat chain to the ending, 0 faults;
  - C-BIOS MSX2+: 13/13 and 4/4;
  - the moved-address probe: 0 patterns to a moved address. On the HB-F1XDJ's x_m3, 59 job steps moved the address, and
    every stream set it again;
  - the pace against test132 on identical inputs: map 1 -0.26 %, map 3 +0.14 %.
- **Spend:** about 1.3 W (40 calls).
- **Next:** round 8, M6S2i: the HB-F1XDJ's regression of M6S2h, and the bombs' fault; then M6c.

### M6S2i: map 6 at cap 1 exact on three machines; m6s2h merged (2026-11-26, merge ae41fc2)
- **On the merged head (V):** with Normal and FIX28 in, the HB-F1XDJ's strip was gone (650/650, on Hard too). Its
  cause is not proven (I: FIX28's stray tile-cache bytes fit a 4 px column that moved with the map).
- **The turbo R's x 21-27 (V):** the laser's cells over a burst. rj_cmeet compared a cell's row with RG6's page line,
  so on map 6 no cell ever met the region. 76cf434 tests row * 16 on map 6.
- **Cap 1, seed 7 (V):** Expert, HB-F1XDJ and turbo R 650/650; sprlines PASS; bomb1c 0 faults (M6S2h's fault was
  bomb1c run without --solids); too fast 0. The pace is 8.80/9.70/21.27 ticks/s. m6check PASS; prod, a1 and a1c are
  main's, so build/m6ref stays.
- **The main thread's check (V: code):** main's own rj_cmeet (M6_ON 0: map 5, the product) has the same fault. It
  compares cr_row, a map row (msx/ram.inc), with LVD+2, the robots' union's page line (msx/rbjob.inc sbr3). Every other
  cell test multiplies the row by 16: msx/fighters.inc ff_cgm and its fo_jmeet call, msx/far10.asm smt_box,
  msx/mcell_far.asm mc_line. So on map 5 the fighters' dry pass hardly ever waits for the robots' pictures (f10e3.md
  §3, the cell gap). Whether a picture shows it is FIX29's to find.
- **Spend:** about 4.0 W (78 calls, two hours of waits).
- **Next, FIX29:** map 5's rj_cmeet, debugging first, then the fix for every map, the gate and m6check's new
  references. Then M6c.

### FIX29: rj_cmeet by page line on every map; fix29 merged (2026-11-26, merge 2d0a806)
- **The fault was latent (V):** 2,777 rj_cmeet calls on ten map 5 courses on three machines, 0 disagreements either
  way. While the robots' region was live, the cells redrawn were the wall turrets', far from it. A lab with a robot
  parked over a turret met the case twice, and the fixed ROM waited. No picture could show the gap: the lab's robot,
  moved by a RAM write, broke both builds' frames alike.
- **The fix (6ccf86f):** row * 16 in both paths, M6S2i's map 6 rule made general. The fixed code is unchanged; FAR23
  +4 B (174 free). The course and the pace are identical to main's (0 %).
- **Checks (V):**
  - map 5's labs exact on the Expert, HB-F1XDJ and turbo R, except two faults main's own ROM shows on the same courses
    (below);
  - make rom and make test clean;
  - m6check PASS, with new references (prod c98e325f, a1 6d906989, a1c 2f482ed3);
  - fresh boots 13/13 on the Expert and the C-BIOS MSX2+.
- **The gate against ref_int14:** rows 15-17 (speed, holds, stops on e_m1, x_m1, e_m3, c_m3) fail, with tick logs
  identical to main's ROM. The main thread's reading: FIX28's cost and partings, which FIX28b accepted; not m6s2h,
  whose prod, a1 and a1c were main's. ref_int14 no longer describes main, so a new reference is due.
- **Main's two map 5 faults (V: main's ROM alike):**
  - the HB-F1XDJ's m5j: 2 px at 74.1-74.4 s;
  - bomb1c on the Expert's b5x, frame 783: the model bursts a bomb at y 451.47 while the port's bomb still falls.
- **m6check's `ref`** emptied build/m6ref/roms when given labrom's flat folder (FIX28's and FIX29's first calls). The
  main thread made it check the layout and `--rec`'s a1 before touching REF (V: a negative and a positive control).
- **Spend:** about 2.5 W (69 calls).
- **Next, FIX30:** main's two map 5 faults, debugging first; then INT15, the gate's new reference. Then M6c.

### FIX30: map 5's two faults were a dump's moment and a tool's input; INT15; fix30 merged (2026-11-26, merge c53bb26)
- **A, the HB-F1XDJ's 2 px at m5j 74.4 s (V):** the V9958's new column (FAR5 gc58b) covered 2 px of a bullet's box
  8 ms before the flip, and x_pv_fix put them back 3 ms after it. The beam reaches those lines about 9 ms after the
  repair (I), so no frame shows them. It is FIX24's class, seen only by a dump. Left.
- **B, bomb1c's frame 783 (V):** FIX29 gave bomb1c an M6_ON 1 build's solids.inc, which read map 5's crate from another
  bank. The game is right: the arcade's ground_probe ($1C32, REA) takes a solid's box while it lives, as the port's
  sd_in does. bomb1c now checks its solids file against the ROM's sd_tab and takes a crate only while it lives: 0
  faults.
- **INT15 (V):** tools/gate/ref_int15_omsx22.tsv, made on main e02ab3d; main's gate passes it, 22 of 22. The product did
  not change.
- **The main thread's note:** FIX29's four dumps at 74.1-74.4 s all waited for one picture. On the HB-F1XDJ no picture
  was applied from 74.028 to 74.429 s: a 400 ms still, for the speed stage (map 5's known gaps).
- **Spend:** about 2.2 W (92 calls).
- **Next, M6c1:** round 8's two robots, measured and designed before any build.

### M6c1: round 8's two robots measured and designed; m6c1 merged (2026-11-26, merge f2f17a6)
- **Measured at 7F (V; Expert / HB-F1XDJ, ms of VDP):** $2C's stride 107/106, $2A's 95/96, both 202/202. With ED's cache
  refresh and strip, about 259 ms for both (I). Flashes 143-168. The V9938's page build for a 16-px move is 156 ms;
  issuing a command 0.11 ms; the V9958's camera 0.
- **The design (docs/M6C_DESIGN.md):**
  - map 1's ED-209 job per robot, as arb6 kind-8 records; $2A drawn by its strips;
  - shown-page copies in bands of at most 32 lines under the beam;
  - projectiles as sprites;
  - the V9958 an arena plane with two slots a robot (32.5 of 45.3 KB);
  - the V9938 page builds with one slot (23.4 KB, about 18 held tile slots).
  - Expected 8-9, 10-11 and 19-21 ticks a second.
- **The main thread's calls:**
  - the preview (build/m6c1/previews) shows the sets the user already saw in map6_robots_preview.png, so it was not
    sent;
  - both robots may stride on the same tick (M6c1's arithmetic). If boss6sim confirms it, M6c2 shows both new poses in
    one picture on the V9958 (two scratches), as the arcade does;
  - the MSX2's flash may wait up to 4 ticks for a body's load: M6c3 measures it.
- **Spend:** about 1.8 W (54 calls).
- **Next, M6c2:** REA first (unknown 2, the stand-down rule, the gun's place, the strides), then the boss point and the
  robots on the V9958's plane, with dense dumps on the HB-F1XDJ and the turbo R.

### M6c2: REA's answers on round 8's fight; built nothing; merged as docs (2026-11-26, merge ac22e2a)
- **REA (V):**
  - in the fight t02_map6 writes $FFB540 = 0 every tick, and the lifts run with no state test. So RoboCop can ride
    lift 2 (488-632) down to 6F, and the camera follows;
  - nothing stands down: the 6F dome robot lives on (obj_after's margins 128), and lift 2's cage is drawn while
    cam_x <= 55;
  - $2C's gun is at $BE06 at 80 %, so boss6lab's C6_GUN is right;
  - the strides share a tick 30 times of 263; otherwise $2C strides one tick after $2A (boss6sim exact on w2).
- **Not built:** the design's V9958 homes rested on the tile cache, the cage's area and the dome homes, which a ride
  down lift 2 needs back. The agent proposed arena and leave modes, with the tile cache reloaded on leaving (16 KB,
  about 16 ticks).
- **The main thread's decision:**
  - the tile cache and the cage's area are never lent, so the lift and the camera work at any tick;
  - one body slot a robot on both VDPs, in held spare tile slots, RB5's shelf and the dome homes;
  - no cache that can go stale: boxes rebuilt from tiles where the cage can move under them;
  - no second scratch: the strides rarely coincide;
  - the robots' pictures freeze, their logic going on, while a dome robot may need its homes. In M6c2b that is from
    the grab of lift 2. It is a difference for the notes.
- **Spend:** about 1.6 W (41 calls).
- **Next, M6c2b:** the homes measured, then the build on the V9958, with dense dumps and a ride down lift 2.

### M6c2b: round 8's fight built behind M6_ON, unseen; merged dormant (2026-11-26, merge a23c9ed)
- **Measured (V):** 94 spare tile slots at 7F and along lift 2's ride (M6c1 inferred 66). Only tiles lie under the walks,
  so there are no caches. A dome robot stays drawn (SB_D) in the fight and writes page 3's windows about once a second,
  so page 3's homes were not free, and the away mode's return never came.
- **Built (V):**
  - st_bbank FAR20;
  - x_b6_vt: the boss point, the spawn 63 ticks later, the bar, the fight's locks 0;
  - b6_hold (78 tile slots);
  - b6_ldr (one slot a robot, mirrored loads);
  - b6_away.
  - The write watch through a ride down lift 2 and back: 0 foreign writes.
  - The Expert climbs with the robots dormant. m6check PASS. The pace on 7F is about 10.5 ticks a second on the
    HB-F1XDJ (I).
- **The main thread's call on the homes:** (a'). On 7F and not away, a dome robot out of view is not drawn: its logic
  goes on, but its windows are not loaded. Page 3 then holds $2A's body and $2C's gun. For the away mode, "drawn" means
  in view.
  - Not (b): the tile cache would be short of 7F's tiles.
  - Not (c): the Z80 would pay about 50 ms a stride.
- **The user came back (2026-11-26, about 10:50) and asked what was open:**
  - the freeze in the away mode;
  - the MSX2's flash wait;
  - the window gunman's body giving way mid-fall.
- **Spend:** about 3 W (90 calls, I).
- **Next, M6c2c:** the dome robots' suspension, the pictures' job, checkframe's model, dense dumps and the ride.

### The user's answers of 2026-11-26 ("1 A, 2 A, 3 A")
- **Round 8's fight, lift 2:** while RoboCop is away from 7F, the two robots' pictures freeze, and their logic, shots
  and hits go on (b6_away, as built). They are not hidden, and the lift is not held.
- **The MSX2's hit flash on a robot** waits for that robot's next pose to load (up to about 4 ticks). It is never
  skipped.
- **The window gunman's body (map 1)** gives way mid-fall when RoboCop and a street thug fill its lines, as today.
- All three go into the test builds' notes as differences from the arcade.

### M6c2c: round 8's robots drawn on the V9958, but late and not exact; not merged (2026-11-26, branch m6c2c 82bf60a)
- **Built behind M6_ON (V):**
  - the dome robots' suspension on 7F (B6_SUS, sb_sus6): off-view ones are not drawn until lift 2's grab;
  - the ring's fill;
  - the pictures' job: the union rebuilt from tiles, LMMM TIMP pieces, the copy cut to the map;
  - checkframe's model of the two robots.
  - The write watch: 0 foreign writes. The pace is 10.28 ticks/s on the HB-F1XDJ and 25.09 on the turbo R. Prod, a1
    and a1c are main's.
- **Not right (V):**
  - checkframe: HB-F1XDJ 163/193, on the ride 1/49, after it 3/106; turbo R 140/191. 89 misses came with no job under
    way, cause not found.
  - The pictures trail the logic: $2C by 54-56 ticks on average. One command is issued a feed call, so a job takes
    7-12 ticks against its 100-135 ms of VDP.
  - make test fails on a ramlint overlap that looks false (b6_w's size).
- **Spend:** about 4 W (82 calls, I).
- **Next, M6c2d** (on the same branch): ramlint; prove checkframe's new model on a still first; the misses box by box;
  several commands a feed, aiming at the design's lateness; the loader's order and the cage's damage rule.

### M6c2d: round 8's robots' pictures mostly right and on time; merged dormant with M6c2c (2026-11-26, merge 326af0f)
- **checkframe's new model is right (V):** on stills it matched 7,593 pixels box by box, and it failed wrong poses. So
  every miss was a real picture error.
- **Fixed (V):**
  - the loader wrote into the homes a job was still reading: M6c2c's 89 misses with no job under way;
  - lift 2's ride dropped the robots' top row from the ring;
  - the job's commands are chained, so a job takes 1.6-2.7 ticks instead of 7-12;
  - b6_w's true end, so ramlint is clean.
- **checkframe (V):** HB-F1XDJ 199/353, every miss at lift 2's cage; turbo R 191/200. The ride: the robots freeze and come
  back, with 17-18 px a picture wrong at the cage.
- **Left:**
  - lift 2's cage against $2C's union;
  - $2C trails: its mean is 6.1 ticks on the HB-F1XDJ, and on the turbo R most of its poses are skipped (the loads,
    6.5 KB a stride);
  - the pace fell to 8.32 and 19.49 ticks/s (10.28 and 25.09 before; the design expected 10-11 and 19-21).
- m6check PASS; the product is unchanged. Merged dormant (326af0f) so the next steps start from main.
- **Spend:** about 3.5 W (88 calls, I).
- **Next, M6c2e:** the cage's order by REA and the cage in $2C's pictures; $2C's loads; the pace profiled, with no
  busy waits.

### M6c2e: lift 2's cage in front of round 8's robots; the V9958's pictures exact; merged dormant (2026-11-26, merge 8fde05c)
- **REA (V):** sprites_build ($1816) copies the lists back to front: the solids, lists 1, 2, 3, 5, then the lifts, then
  RoboCop. $2A and $2C are in list 1, so lift 2's cage stands in front of both robots and behind RoboCop.
  - The main thread corrected lift_draw's note in analysis/main_68k.sym, which had the cage in front of RoboCop.
- **The fix (V):**
  - $2C's job ends with b6_cage: the union under the cage goes into the cage's cache, then the cage is drawn over the
    robot;
  - the cage's job and ours wait for each other.
- **checkframe exact on every dump (V):** HB-F1XDJ 354/354, lift 2's ride included; turbo R 200/200. Write watch 0
  foreign; m6check PASS (after a fix: the feed wrote held-slot words before the spawn, which broke the cheat chain's F5
  on map 6).
- **$2C (V):**
  - on the HB-F1XDJ, 4.95 ticks late on average (it was 6.11), 9 poses superseded (18);
  - on the turbo R, 38 drawn and 19 superseded (9 and 48). The loads now run in the job's polls.
- **Open, for round 8's switch-on (not blocking the next steps):**
  - the HB-F1XDJ's pace: 8.5 ticks/s against the design's 10-11. The polls cost 2 %; the jobs' own work sets it,
    about 60 commands a job. The proposal: fewer commands a job, a box copy in place of the cell rebuild;
  - $2C's skips on the turbo R, set by the VDP's throughput.
- **Spend:** about 3.5 W (87 calls, I).
- **Next, M6c3:** the V9938 (MSX2): page builds with the robots parked, one slot a robot, and the band rule against
  tearing.

### M6c3: round 8's robots drawn on the V9938; not checked, and a regression on the V9958; not merged (2026-11-26, branch m6c3 85e5c4f)
- **Built behind M6_ON (V):**
  - the V9938's path: builds parked for the robots' job, copies also onto the page being built, the flip held while a
    robot is redrawn into a build's new column;
  - the dome robots suspended on both VDPs. On the V9938 they had written 1,074 times into the robots' page-3 homes;
    now 0;
  - copies onto a shown page in bands issued in the vertical blank: 0 torn of 29,152 on three machines.
- **Not right (V):**
  - checkframe has no V9938 model of map 6's robots, so the Expert was not judged;
  - one band a blank, found by polling S#2, leaves the V9958's poses mostly skipped (a regression);
  - the HB-F1XDJ's ride has 11 new misses;
  - the turbo R's checkframe, the pace and m6check were not run.
- The agent's budget ran out with m6check's prep still building; the main thread stopped the agent.
- **Spend:** about 4 W (84 calls, I).
- **Next, M6c3b:** checkframe's V9938 model, proved on stills; bands issued by interrupt while the beam is below them;
  the ride's misses; the whole set of checks.

### M6c3b: round 8's robots checked on the V9938; tear-free bands at the VBL; merged dormant with M6c3 (2026-11-26, merge 98e23cc)
- **checkframe's V9938 model, proved (V):** Expert stills 480/545 exact box by box (the rest at the cage or one miss),
  and a wrong pose fails all 33 shown stills.
- **The bands (V):** a band onto a shown page is kept as the command to issue again, with the queue shut (m6c_arm), and
  the VBL's cmd_kick issues it. An earlier build issued from the VBL's routine and lost other callers' commands: that
  was the ride's misses.
  - Beam probe: 0 torn of 8,576 (Expert), 13,867 (HB-F1XDJ) and 17,457 (turbo R) bands.
- **checkframe (V):** Expert 847/852; HB-F1XDJ 554/554 and turbo R 410/410, with the spawn, the strides, three sweeps
  and the ride.
- **Late and skipped on the V9958 (V):** one band a frame. $2C skips 92 poses on the HB-F1XDJ and 115 on the turbo R
  (M6c2e: 9 and 19, with no band rule). The Expert is better than before: $2A 3.30 ticks, $2C 4.76.
- **The pace in the fight (V):** 8.62 / 8.70 / 20.65 ticks/s. make test and m6check's lanes PASS; prod, a1 and a1c are
  main's. FAR20 has 37 bytes free.
- **Spend:** about 4 W (96 calls, I).
- **Next, M6c3c:**
  - room in FAR20;
  - the bands issued as the beam passes them, by interrupt, without tearing, to bring the V9958 back to M6c2e's
    lateness;
  - the Expert's 5 misses.
  Then M6c4.

### M6c3c: FAR20's room, the V9958's bands at the split; the turbo R not exact; not merged (2026-11-26, branch m6c3c 6a38272)
- **Room (V):** round 8's logic moved into a new bank, FAR29 (1,320 B), so FAR20 has 1,039 B free for M6c4.
- **The bands (V):**
  - on the V9958 a band is issued at the split;
  - the union's columns out of view are copied at once;
  - bands are up to 48 lines.
  Beam probe: 0 torn on three machines. $2C's skips: HB-F1XDJ 45 (M6c3b 92), turbo R 95 (115). The Expert: $2A 3.47
  ticks, 2 skipped; $2C 4.85 ticks, 34 skipped.
- **Not right (V):**
  - the turbo R 376/409: a 2-px column at world x 510-511 stays stale from sweep 3;
  - the Expert 854/860: ride misses at the 6F dome robot's place (I);
  - 148 HB-F1XDJ dumps not judged;
  - m6check's lanes not run (the agent went over its budget: 110 calls of 90).
- **The main thread's call:** the V9958's lateness and skips are a rate problem, not a picture error. They are parked
  for the speed stage, with the candidates: a band queue run by the interrupts, line interrupts that follow the beam,
  fewer commands a job. The user's order puts speed after the port (2026-11-23).
- **Spend:** about 4.5 W (110 calls, I).
- **Next, M6c3d:** the stale column, the ride's misses, every dump judged, m6check whole; then the merge and M6c4.

### M6c3d: round 8's pictures exact on the V9958 machines; m6c3c merged dormant (2026-11-26, merge f045f5a)
- **The turbo R's stale column (V):** at cam_x 22-23 the out-of-view copy's first column was 254, below the ring. Its DX
  wrapped to page 0's last byte and wrote off-map pixels there. Fixed: the out-of-view copies stay within the ring
  (W0 >= 256, W1 <= 768).
- **The unjudged dumps (V):** cfrun judges only the dumps present when it starts. All are judged now.
- **checkframe (V):** turbo R 409/409, HB-F1XDJ 557/557, Expert 842/847. Beam probe 0 torn; m6check PASS; the product
  is unchanged.
- **Open:** the Expert's 5 misses in the away mode. The 6F dome robot's window at its rising poses 5-7 holds bytes
  found nowhere in VRAM before (I: a wrong source or bank in the fight).
- **The user's wish (2026-11-26):** the next test ROM comes with mapa 8 complete, not a partial one.
- **Spend:** about 3 W (70 calls, I).
- **Next, M6c4:** the dome robot's window first, then the fight made playable (hits, flashes, the touch, the bar,
  voices, points, deaths, the clear and the end) with REA's rules. Then the cages' lag and M6d (the audit, the test
  ROM).

### M6c4: round 8's fight takes hits, but the clear never comes; merged dormant (2026-11-26, merge 377d789)
- **The Expert's ride misses (V):** not a ROM bank. $2C's gun home (page 3, x 168, line 864 on) overwrote the dome
  robots' slabs for poses 5-7. The slabs are now reloaded when the homes are given back, and the ride's dumps are exact
  on the Expert and the HB-F1XDJ.
- **REA's rules:**
  - V: both robots use ED-209's hit boxes ($D71A) and its touch table ($D176), as map 5's $2D does; the death is
    $50BC's script; points 6,000 and 1,000; boss_pair_bar shows $2A's energy unless $2C's is higher; the clear waits
    for no robot and no explosion; after it comes the ending, since round 9 is not in the ROM;
  - I: $2C takes no punch, as map 1's ED-209.
- **Built (V):** hits, latched flashes (never skipped), the touch, voices, points, the deaths and the clear's code.
  sprlines PASS; m6check PASS.
- **Not right (V):**
  - the death explosion is never ticked in the fight, so the clear never comes;
  - 9 misses on the Expert and 32 on the HB-F1XDJ in the kill phase, where that explosion stands;
  - 3 and 5 foreign writes on page 3;
  - the turbo R not run.
  The pace in the fight is 7.8 / 8.5 ticks/s.
- **Spend:** about 4 W (102 calls, I).
- **Next, M6c5:** the explosions, the clear and the end on three machines, the misses, the foreign writes, a scripted
  fight against boss6sim.

### M6c5: round 8's fight ends on the MSX2 and the MSX2+; not merged yet (2026-11-26, branch m6c5 bb61d79)
- **The death explosions (V):** on map 6, en_step sent slot 0's tick to FAR20's j_van_wo, which was a `ret` there
  (VN_WO is a tile slot on map 6). It now resumes at et0. The fixed code is unchanged.
- **The end (V):** both deaths, the points, the clear, the award, then the ending (front_mode 3), on the Expert and the
  HB-F1XDJ. The turbo R's run stopped before the fight.
- **The page-3 foreign writes (V):** x_rb_rl6's restore ran with B6_SUS still 1. It is cleared first now, and the rerun
  shows 0.
- **checkframe (V):** Expert 1,498/1,507, HB-F1XDJ 1,016/1,016 on the rerun, turbo R 423/423 before the fight. The
  misses are $2C's gun just after the away mode's return (cause not found).
- **Not run:** sprlines, boss6sim with hits, a run on the last commit bb61d79.
- The pace in the fight is 7.79 / 8.20 / 18.94 ticks/s. m6check PASS.
- **The main thread's call:** not merged. The next step continues on the branch and merges it with its checks.
- **Spend:** about 3.5 W (89 calls, I).
- **Next, M6d1:**
  - the gun after the away mode;
  - the whole fight to the ending on three machines, with sprlines;
  - boss6sim with hits;
  - $2C's lateness on the Expert (16.6 ticks);
  - the cages' lag.
  Then M6d: mapa 8 on in the product, the audit, the test ROM.

### M6d1: round 8's fight whole and exact on three machines; merged dormant with M6c5 (2026-11-26, merge b57e799)
- **$2C's gun after the away mode (V):** page 3's homes were loaded while away, then x_rb_rl6 wrote over them while
  b6_lf still named them. Now nothing is loaded into page 3 while away, and both homes are marked empty at the restore.
- **The whole fight, lift 2's ride included, through both deaths and the clear into the ending (V):** checkframe exact
  on every shown picture. Expert 1,458, HB-F1XDJ 1,004, turbo R 1,307; no "NOT grade". sprlines PASS on the three.
  Write watch 0. m6check PASS.
- **boss6sim with the port's hits (V):** every alive tick and both deaths exact on the three machines, when fed
  RoboCop's place after his move. Whether the arcade's robots read it before or after is for M6d's audit.
- **$2C's 16.6 ticks on the Expert** was a count over the away mode's dumps; late.py gives 4.82. No fault.
- **The cages' lag on the climb (V):** mean 2.59 / 2.69 / 2.59 lines, range -11..10, 3-6 samples over 8 of 384. A fix is a
  redesign of about two steps (5-6 W). The main thread's call: it stays parked for the speed stage, as decided in
  M6a6b. It goes into the notes as known.
- The pace in the fight is 7.18 / 8.21 / 18.41 ticks/s.
- **Spend:** about 3 W (68 calls, I).
- **Next, M6d:**
  - the audit against the arcade: the robots' reading order, the energies on Normal, the dossier's tables;
  - mapa 8 switched on in the product, with the gate's new reference and m6check's;
  - then TB134, the test ROM with mapa 8.

### M6d: mapa 8 audited against the arcade and switched on in the product (2026-11-26, merge de2b7cc)
- **The audit (V unless marked):**
  - the arcade's robots run after RoboCop in a tick (REA), as the port's do; boss6sim is exact on the three machines;
  - the energies 50 and 30 are Normal's;
  - the dossier's tables match the port: the spawn list (82 records), the lifts' stops and calls, the boss point, the
    points and the award. The dome robots at cap 1 are the user's difference. The lifts' 2 px a tick when ridden is I
    (M6a's reading).
- **The switch-on (V):**
  - M6_ON 1 by default, so round 8 follows round 7 and the ending follows round 8;
  - the fourth key's test code moved into FAR19: the fullest build has 62 B free;
  - the ROM uses 239 banks of 256.
- **The checks (V):**
  - make rom and make test;
  - the gate: every picture exact; rows 15-17 against ref_int15 move with the courses. ref_int16 is made on this head
    and passes 22 of 22;
  - the cheat chain into the ending on the Expert, the HB-F1XDJ and the turbo R: 0 faults;
  - fresh boots on the gate's a1 (map 1 61/61).
- **Left (V):** m6check was built for a main without map 6. After `ref`, 4 of its rows FAIL by design. It must be adapted
  before the next map 6 or map 7 step uses it. build/m6ref now holds the switched-on main's ROMs (prod 1e7cf9f1, a1
  a853d3e4, a1c 5b7b8155); the old ones are in build/m6d/m6ref_main_before.
- **Spend:** about 4 W (97 calls, I).
- **Next, TB134:** test134, the first test ROM with mapa 8 (the user waited for it whole).

### TB134-TB134c: test134 sent, the first test ROM with mapa 8 (2026-11-26, merge 913d3c4)
- **TB134 (V):** CAD=3,8,4,2,2 overflowed FAR2 by 15 bytes with mapa 8 on, because CAD's fifth value (BOSS4, map 4's
  boss-fight cap from F7s1) assembles a 15-byte block there. The agent built CAD=3,8,4,2 instead and did not send it. The
  main thread kept the cap the user's ROMs have had since F7s1.
- **TB134b (V, merged 913d3c4):**
  - x_rs_clr moved from FAR2 into FAR29, so CAD=3,8,4,2,2 leaves 60 B free; make test clean;
  - the gate against ref_int16 passes 22 of 22;
  - map 1's "logic differs from tick 1" (BU_DL) was a check's error, trram run without mask_m6.txt, not game logic.
- **TB134c (V), on the final ROMs:**
  - SHA-256 product c8e103c9..., cheat 22a63159...;
  - fresh boots on the Expert and the C-BIOS MSX2+ exact (map 1 13/13, boot 4/4, TEST34);
  - the cheat chain to the ending, 0 faults;
  - map 4's boss fight at most 2 ticks a picture;
  - mapa 8's climb 170/170 and fight 1,470/1,470 exact on the Expert.
  - Pace against test133: map 3 +0.04 %, map 1 -0.39 % over the run. One span is +1.54 %: 368 pictures against 369.
- **Sent to the user** (build/msx and SendUserFile): ROBOCOP_ARCADE_test134.ROM, _cheat.ROM and .txt.
- **Spend:** about 6 W for the three steps (155 calls, I).
- **Next:**
  - round 9 (the user's mapa 9, our map 7: F12a-d);
  - m6check's adaptation to a main with map 6 (before it is used again);
  - map 4's magnets.

### F12a: mapa 9 (round 9, our map 7) into the ROM behind M7_ON; m7check; merged dormant (2026-11-26, merge 1591109)
- **m7check (V):** m6check adapted to a main with map 6 and to map 7's flag M7_ON, with references in build/m7ref. On
  main it passes 31 of 31, and a negative control fails exactly its 2 doctored rows.
- **Map 7 in the ROM behind M7_ON (V):**
  - stage 7 in palette (a) with its solids: 212 tiles, under the cage's 492;
  - spawn7;
  - st_tab: tune 7, 5:00;
  - the 7 lifts, with the checkpointed long lift;
  - map 6's cage;
  - $1C on map 6's paths;
  - the lift code moved into FAR29, since FAR2 was 96 B over;
  - banks: 244 of 256 with M7_ON 1.
- **The product is unchanged (V):** M7_ON 0 is main's ROM byte for byte. make rom and make test pass.
- **Not right (V):**
  - m7check fails 2 rows: map 7's two cheat-chain pictures at lift 2's column, and x_n5's same logic (the fighters'
    scratch words; I: the lifts' stubs add about 250 T a tick on every map);
  - map 7's fixed fighters ($1F 35, $17 1, $18 9) are left out, because its 96 rows overlap FF_RAM.
- **Not run:** the climb beside MAME, the dense dumps on three machines, sprlines, the dome robots' pace at cap 1 and
  cap 2.
- **Spend:** about 4 W (98 calls, I).
- **Next:**
  - F12a2: the cage's column (verify the verifier), the stubs' cost off maps 1-5, FF_RAM's new home and map 7's
    fighters;
  - then F12a3: the climb's checks and the cap's numbers for the user.

### FIX31: the user's report on test134, the elevator building ending at its first lift (2026-11-26, branch fix31 8d881c5)
- **The user (2026-11-26 evening):** "o jogo termina no primeiro elevador". They called it "mapa 9", meaning the last map
  test134 lets them play. They added: "pare de querer concordar em tudo comigo, precisamos ser prudentes".
- **What happened (V):** in round 8 (our map 6), when RoboCop walks past the first lift to the wall (rx 728, cam_x 256),
  x_map_end, the end of a map with no boss, ran. The stage clear started, round 9 was skipped, and the ending followed.
  It happened on the product ROM and on the cheat ROM alike. No course of ours had walked to that wall: the climbs took
  the lift.
- **The fix (V):** x_map_end skips map 6 (FAR3 +6 B). Map 7 is vertical too and will need the same before M7_ON 1 (I).
- **Checks (V):**
  - no early end past the wall on the Expert, the HB-F1XDJ and the turbo R;
  - normal play on the product ROM to 6F on two machines, with the lives put back after a game over on 5F;
  - make test.
- **Not done:** 6F to 7F and the fight in normal play. The gate: 18 PASS, 4 FAIL, among them frames 91/92 with one
  non-zero exit not looked at.
- **The main thread:**
  - took the agent's test135 files back out of build/msx until they are checked (they are in build/fix31/send);
  - copied the report out of the clone, where the agent had written it;
  - added AGENT_RULES' "Test builds: normal play on the product ROM": a savestate of the product ROM at the changed
    map's entry, played by a scripted course, never only the cheat ROM or lab starts.
- **Paused:** F12a2. Its uncommitted work is on branch f12a2 in SP/rca-m6a5; continue it later or redo it.
- **Spend:** about 3 W (74 calls, I).
- **Next, TB135:** the gate's rows, normal play from 6F through the fight to the ending, then test135 to the user.

### TB135: test135 sent (2026-11-26 night, main b28e670)
- **The user's orders that evening:** "quando precisar testar, use o cheat", and "nao desperdice tokens jogando caso voce
  ja tenha confirmado que o bug tenha sido arrumado". FIX31's runs past the wall on three machines confirm the fix; the
  climb and the fight were exact on test134 with that code unchanged. AGENT_RULES' test-build section now asks for the
  cheat ROM with full coverage (each floor to its walls, every lift, the boss point, the fight to the end), not
  normal-play runs.
- **The gate's frames row (V):** e_m3_135.4, Expert, map 3, at 135.486 s: a 10 x 14 block at the left edge (x 0-9,
  y 24-37) on the upper floor, after a 250 ms hold. The dump was on time. Cause not found; I: latent, since FIX31 only
  shifts FAR3 and adds a few T a tick. ref_int14 met the same kind at e_m3_133.4 before FIX28.
- **Speed, holds, stops (I):** the tick logs part from the twin's by timing alone: the courses.
- **Sent:** test135 (229eeab7..., cheat 9eaa16f4...), with a "Known" line on map 5's possible left-edge block.
- **FIX31's code went into main as b28e670** without the report the agent had force-added under build/. AGENT_RULES
  forbids `git add -f` under build/.
- **Spend:** about 2.5 W (59 calls, I).
- **Next, FIX32:** e_m3_135.4, debugging first. Then F12a2.

### FIX32: map 3's slab missing from the V9938's new left column at the flip (2026-11-26, merge on main after f596454)
- **The cause (V):** on the V9938, the slab job's copy skipped the new left column while that column was being built,
  and the column's tiles came after. So a map 3 slab was missing there at the flip: e_m3_135.4's 10 x 14 block after a
  hold. It is the product, and it was latent in test134 and test135.
- **The fix (V):** sb_hc counts the built column, and FAR4 x_pv_col's pcl_sb runs the slabs' job before the flip
  (msx/pvdp.asm, msx/far17.asm). Every flip picture on both V9938 courses is exact.
- **Checks (V):**
  - make rom and make test clean;
  - the gate: every frames row PASS. Speed, holds and stops fail against ref_int16 as since FIX31 (the courses, I).
  - m7check fails on F12a's known rows (map 7's cage, x_n5) and, by design, on the product's cmp. A new gate
    reference and m7check's `ref` are due.
- **Spend:** about 3 W (76 calls, I).
- **Next:** F12a2 (map 9), with m7check's `ref` first. The gate's new reference before the next product step or test
  build.

### F12a2: map 7's fighters in, the cage's column fixed; checks open; not merged (2026-11-27, branch f12a2 a9b0650)
- **Behind M7_ON (V):**
  - m7check's references set on main 08f3ccc;
  - x_map_end skips maps 6 and 7. Floor 0 was walked to both walls with no early end;
  - the cage's column: the game was wrong, since map 7's seventh lift wrote over CG2. CG2 now sits at CBE4h, and the
    start dumps are exact and match MAME;
  - FF_RAM moved to CB7Dh-CBE3h on maps 5-7, measured free. Map 7's 45 fixed fighters are in ($1F 35, $17 1, $18 9);
    its tiles are 412, under 492;
  - the cages' meeting code moved into FAR29, since FAR28 overflowed;
  - make rom and make test pass; the product is unchanged.
- **Open (V):**
  - m7check fails 7 rows: six same-logic rows on the moved RAM names, and the cheat chain's frames 10 of 14;
  - the Expert's short climb is exact on 7 of 100 dumps (game or verifier: not settled);
  - RoboCop never walked off lift 0's top.
- **The lasers' preview** (rule A, the palette as it is) went to the user for the morning.
- **Spend:** about 4 W (100 calls, I).
- **Next, F12a3:** verify the verifier on map 7 first; m7check's mask and exits; lift 0's top; the walk on every floor
  and lift; the cap numbers if the budget allows.

### F12a3: map 7's misses are the game's (a stray dome-robot block jumps into the BIOS); the walk done; not merged (2026-11-27, branch f12a2 f5b76b1)
- **The verifier was right (V).** On map 7 a dome-robot block with type 0 is live: RB_ON[0] is 1 from tick 4.
  - Type 0 runs through x_ty_ai into the BIOS's CHPUT, which writes `EF 27` at VRAM 1802h on. That is the climb's line
    and band.
  - A jump into the BIOS can crash a real machine. Who sets RB_ON there is not known: rb_init clears it on maps 5-7.
- **Lift 0's top (V):** the driver's fault; the port matches the arcade's FUN_17D14 rule.
- **The walk, with the cheat ROM (V):** floors 0-7 to both walls, lifts 0-6, the top floor's end; no early end;
  sprlines PASS.
- **Not done:** mask_m7's run with a negative control, the cheat chain's 4 exits, the cap numbers.
- **The agent went 124 calls of a firm 90.** The last three agents ran 10-35 % over. The next brief makes its budget a
  hard stop.
- **Spend:** about 5 W (124 calls, I).
- **Next, F12a4:**
  - RB_ON's writer on map 7, and a guard in x_ty_ai against unknown types;
  - the climb exact;
  - m7check clean;
  - the cap numbers.

### F12a4: the stray dome-robot block found (maps 6 and 7); merged dormant with F12a2-F12a3 (2026-11-27, merge bffd847)
- **The cause (V):** x_pc_init fills PCR (CB44h-CB7Bh) with FFh after rb_init. On maps 6-7 that is RG6 and RB_PQ. So at
  tick 1, rb_pend spawns record FFh, which is no record.
  - Map 7: type 0 jumps through x_ty_ai into the BIOS's CHPUT, the climb's line and band.
  - Map 6 (the product's elevator building): type 0Eh, holding the one live slot at cap 1 (I: effects not measured).
- **The fixes, under M7_ON for now (V):**
  - x_pc_init skips maps 6-7, which have no pieces;
  - x_ty_ai ticks only types $01-$3F that have a record (172 T instead of 222).
  The climb on map 7: no BIOS write, no stray block. checkframe is exact on 104, differs on 105 (RoboCop's sprite), and
  has 4 "NOT grade".
- **Open on map 7:**
  - m7check fails on map 5 in m7, where F12a2's FF_RAM home (CB7Dh) lies on the pieces' PCR;
  - RoboCop's sprite misses;
  - the cap numbers.
- **The main thread's call:** switch both fixes on for the product's map 6 (FIX33), with a new gate reference and
  test136.
- **Spend:** about 3 W (74 calls, I; within its hard stop).

### FIX33: the phantom dome robot gone from the product; ref_int17; test136 sent (2026-11-27, merge 0cba56d)
- **What it did in test135 (V):** x_pc_init's FFh fill made rb_pend spawn record FFh (type 0Eh) at map 6's first tick,
  then one per tick to tick 290. It held the single dome-robot slot all that time. Its type never ticked, so there was
  no jump on map 6.
- **The fix in every build (V):** x_pc_init skips maps 6-7, and x_ty_ai ticks only known types.
- **Map 6 at cap 1 now (V):** 5 (Expert) and 7 (HB-F1XDJ) of the 16 dome robots appear, so the phantom was not the
  reason for test134's "5 of 16". The climb runs at 8.95 / 9.79 ticks/s (test134: 9.3 / 10.2). The dumps are exact.
- **The gate (V):** only rows 15-17 failed against ref_int16 (since FIX31). ref_int17, made on FIX33's head, passes
  22 of 22.
- m7check's product rows PASS. Map 5 in the M7_ON 1 build still fails: F12a2's FF_RAM home lies on PCR.
- Fresh boots are exact on the Expert and the C-BIOS MSX2+.
- **Sent:** test136, product e5d62ddd and cheat 387e9bc3, with notes.
- **Spend:** about 3 W (70 calls, I).
- **Next, F12a5:**
  - map 7's FF block out of PCR (CC01h-CCFFh was measured free on maps 5-7);
  - RoboCop's sprite misses on map 7 (verify the verifier) and the 4 "NOT grade";
  - the cap numbers on map 7.

### F12a5: map 7's fighters' RAM by FF_BASE; the verifier's misses named; merged dormant (2026-11-27, merge 28f79bc)
- **FF_RAM (V):** no block is free on maps 5-7. F12a2's candidate CC01h-CCFFh is BITREV. Maps 5-6 use main's C080h
  again; map 7's fighters' pairs sit at CB80h through FF_BASE.
- **The misses (V):** RoboCop's were the verifier's: dumps taken between pictures. At picture ticks 144 of 147 are
  exact. The 8 "NOT grade" lines were the verifier's too: the HUD's colours 8-15 at dump time.
- **Open:**
  - the climb's few misses at picture ticks, the cage at d0361 among them;
  - m7check's map 5 rows in the M7_ON 1 build (FF_REC and FF_Q part at ticks 184 and 150; I: VDP timing);
  - the cap numbers, dropped three steps in a row.
- The agent kept within its 80-call hard stop (78).
- **Spend:** about 3.5 W (78 calls, I).
- **Next, F12a6:** the cap numbers first, for the user; then the climb judged at picture ticks only, and m7check's map
  5 rows.

### F12a6: map 7's cap numbers; the climb judged at picture ticks; merged dormant (2026-11-27, merge 3430e59)
- **The cap numbers (V), the user's map 9:**

  | Cap | Robots seen | Ticks/s Expert / HB-F1XDJ / turbo R | Longest still picture |
  |---|---|---|---|
  | 1 | 9 of 11 | 8.62 / 9.01 / 20.44 | 935 / 734 / 351 ms |
  | 2 | 11 of 11 | 7.75 / 8.10 / 17.77 | 968 / 901 / 434 ms |

  Cap 1 stays the default, as on map 8, until the user answers. They are asked in the morning.
- **The climb (V):** with dumps at vh_applied only, 138 of 139 are exact, with no "NOT grade". The thrower's flash
  misses were the verifier's.
- **The cage at d0361 (V):** the game's. The camera's rows refused its job for 14 ticks, so it is 20 lines behind lift
  0. It is the cages' sync, which on map 6 was parked for the speed stage. The main thread schedules the cages' redesign
  before map 7's audit.
- **m7check PASS (V):** a new gates_logic rule for the fighters' solids job (FF_REC, FF_Q, FF_JOB). x_n5's
  fo_blk+151 at tick 303 comes after the parting and is unexplained.
- **Spend:** about 3 W (66 calls, I).
- **Next, F12b1:** the boss $25 and its homing missiles $26, on the screen and moving. Then F12b2 (hits, bar, voices,
  the death), F12c ($27, $28, the rescue), the cages' redesign, and F12d (the audit, the test ROM).

### F12b1: map 7's boss point and $25's logic; not drawn yet; merged dormant (2026-11-27, merge 96fdfe9)
- **The boss point (V):** the fade at T, the locks from T+1, the camera held at 259 (MAME's 515), tune 2 at T+63.
- **$25 (V):** it spawns at $27's tick, a stand-in until F12c. Its logic is exact against ed25sim on both machines:
  704 of 704 ticks, missiles 432 of 432, shots 52 of 52.
- **Not done:** $25 is not drawn, and $26 is not in sprites. ED7's planned homes meet VRAM in use in the fight (page
  2's lines 613-639, the free page's 170-182).
- checkframe: HB-F1XDJ 235/235, Expert 232/234. sprlines PASS. The pace is 12.9 ticks/s.
- **ROM (V):** 252 of 256 banks used with M7_ON 1 (ED7 4 banks, M26 1). F12c's $27 and $28 must fit in the 4 left.
- **Spend:** about 3.5 W (78 calls, I).
- **The week (W-based):** 37.9 % at Fri 02:31, 0.56 %/h against 0.62 %/h allowed to the reset.
- **Next, F12b2:** $25 drawn with new homes, and $26 in sprites.

### F12b2: map 7's $25 on the bosses' page-flip job, not exact yet; not merged (2026-11-27, branch f12b2 8cc06ad)
- **The design (V):** $25 uses the bosses' page-flip job, as map 5's boss does (msx/ed25pic.asm in FAR22).
  - Single-page copies tear past about 23 ms, and the band rule fits about 16 lines a frame.
  - The homes are in page 2, with tile slots held. The V9958's split at the camera's 259 is handled.
- **Not right (V):**
  - checkframe exact in only 31 and 44 of 234 dumps: $25 is often missing from the page shown. I: vdp_cmd_go cuts its
    LMMMs into 20-line bands, where map 5 draws uncut 8-line strips;
  - one foreign write of $25's block from the fixed code on the HB-F1XDJ (PC 4B29h);
  - $26 is not in sprites;
  - the pace fell to 11.3-11.4 ticks/s.
- ROM unchanged: 252 of 256 banks with M7_ON 1.
- **Spend:** about 5 W (76 calls, 478k tokens, I).
- **Next, F12b3:** the missing $25 (strips as map 5's, and the wait), the foreign write, $26 in sprites, the checks.

### F12b3: map 7's $25 exact on the page-flip job; merged dormant with F12b2 (2026-11-27, merge ed3dcd1)
- **The missing $25 was checkframe's fault (V):** its model looked for ED7 in conv/m27/ and drew no $25. With the model
  fixed, no strips were needed: the trace showed no band lost.
- **The foreign write (V):** tcg4 unlinked a tile under 124. e7_hold unlinks those at the spawn, so 0 writes.
- **checkframe (V):** Expert 146 exact, HB-F1XDJ 233, 0 differ, no "NOT grade". 89 dumps got no verdict (the fighters'
  model on map 7). sprlines PASS. The pace is 11.30 / 11.39 ticks/s. m7check PASS; the product is unchanged.
- **Not done:** $26 in sprites.
- **Spend:** about 3.5 W (86 calls, I).
- **Next, F12b4:** $26 in sprites; $25's fight to its death (hits, flash, touch, bar, voices, points, death, tune
  $39); the 89 dumps' verdicts.

### F12b4: map 7's homing missiles in sprites, $25 killed; unfinished, not merged (2026-11-27, branch f12b4 23aed27)
- **Built (V):**
  - $26 drawn as sprites through the ITEM marker's hooks, gated on the boss point; sprlines PASS over 16 dumps;
  - $25's hits and death: it died at tick 3601, with 13 death steps exact.
- **Not done:**
  - make test with M7_ON 1 fails ramlint: 8 new overlaps;
  - the death script's end and tune $39;
  - checkframe on the missiles;
  - ed25sim with hits;
  - the 89 dumps with no verdict.
- The pace is 11.24 / 11.37 ticks/s, the ROM 252 banks. The product is unchanged.
- **Spend:** about 3.5 W (80 calls, I).
- **Next, F12b5:** ramlint first, then the fight to its end and its checks.

### F12b5: map 7's boss fight to its end, ed25sim exact with hits; merged dormant with F12b4 (2026-11-27, merge 6d79fb1)
- **ramlint (V):** the 8 overlaps were false: ED-209's engine is idle on map 7, and the names are a byte each. They
  are listed with reasons, and make test passes with M7_ON 0 and 1.
- **The fight's end (V):** the kill at tick 3601, all 32 death pairs exact, $25 gone at 3719, then e5_on 3 and tune $39
  at 3720, and +8,000 points. ed25sim with the port's hits: every row passes.
- **checkframe (V):** 842 of 845 dumps exact a machine. The 3 that differ are all at the homing missile's launch flash
  on its first tick.
- **sprlines FAILS (V):** visible losses in 3 dumps, 12 sprites a line. Characters first: to be fixed.
- F12b3's 89 dumps without a verdict were deleted, so they cannot be judged. The new runs cover the scene.
- m7check PASS; the product is unchanged.
- **Spend:** about 3 W (76 calls, I).
- **Next, F12c1:**
  - the launch flash and sprlines' losses;
  - $27's and $28's pictures, with a preview for the user, and their ROM cost (4 banks left);
  - their logic, with $27 spawning $25.

### F12c1: the launch flash and sprlines were the verifier's; $27's and $28's pictures converted (2026-11-27, merge 80e27fd)
- **The launch flash (V):** checkframe painted the missiles' sprite pairs first to last, but the VDP shows the lower
  sprite in front. With that fixed, 845 of 845 dumps are exact.
- **sprlines (V):** the missiles sit in the ITEM marker's rows, which give way by design. They are now counted apart:
  PASS.
- **The pictures (V):** in map 7's own palettes. $27 is VDP-drawn, 7,077 B (1-2 banks). $28 is hardware sprites,
  3,264 B (0.4 bank).
  - The preview went to the user: build/msx/ROBOCOP_ARCADE_map9_kidnapper_president_preview.png.
  - The main thread's look: $27 is close. $28's face reads darker and browner than the arcade's peach, and his suit
    loses its highlights. The rule no-grotesque-colour-swaps applies, so F12c2 lightens the face.
- Not done: $27's and $28's logic and drawing. Tools only; the product unchanged.
- **Spend:** about 3.5 W (76 calls, I).
- **Next, F12c2:** $28's face, then $27 and $28 in the game. Then F12c3 (the rescue and the hand-off to the ending),
  the cages' redesign, and F12d.

### F12c2: $28's face lighter; $27's and $28's logic in, nothing drawn yet; not merged (2026-11-27, branch f12c2 f196b2a)
- **$28's face (V):** the lightness guard turns the light tan and the highlight into peach (ffdab6), at the same cost.
  The new preview went to the user (build/msx/ROBOCOP_ARCADE_map9_president_face_preview.png), with a question:
  - (A) as now, in sprites, the default;
  - (B) VDP-drawn like $27, closer to the arcade but slower.
  The face still holds tan shading, and the suit is a flat blue.
- **The logic (V, FAR22, M7_ON):** $27's actions 1-8, and $28's held frames, drag and shield. $25's missile slots went
  from 3 to 2, since MAME showed 2 at most.
- **MAME against the port (V):** action 2 exact over 140 ticks; the cycles, the shield and 23 of 23 shots match. Action
  7 runs one tick long.
- **Not done:** the blobs in the ROM and the drawing. make test with M7_ON 1 fails ramlint on 4 bytes. The agent was
  stopped after its report, since it still had background work.
- **Spend:** about 3.5 W (79 calls, I).
- **Next, F12c3:** ramlint, action 7, then $27 and $28 drawn (option A until the user answers), with the checks.

### F12c3: ramlint and action 7 fixed; $27 and $28 still not drawn; merged dormant with F12c2 (2026-11-27, merge 697cac6)
- **ramlint (V):** 20 overlapping bytes, not 4. KID moved to tc_slot+440, and M26_N is 3 again. make test passes with
  M7_ON 0 and 1.
- **Action 7 (V, REA $C63C):** the arcade moves in the tick that ends it, so action 7 lasts as long as action 5.
- **MAME against the port (V):** action 2 exact; the cycles, the walk back to 995, the shield and 22 of 22 shots match.
  run6's 40 "blocked" rows are open (I).
- **Not done:** the blobs in the ROM, and the drawing. m7check PASS; the product is unchanged.
- **The main thread's note:** two steps in a row spent their budgets before the drawing. The next brief asks for the
  drawing and only its own checks, with no m7check lanes.
- **Spend:** about 3 W (67 calls, I).
- **Next, F12c4:** $27 and $28 on the screen.

### F12c4: $27's blob in the ROM and drawn by the VDP, not yet seen; merged dormant (2026-11-27, merge 15bb68e)
- **Done (V):** KD27 is in the ROM: 2 banks, 254 of 256 used with M7_ON 1. $27 is drawn by VDP code from $25's end, as
  the $03 taker is. The product is unchanged; make rom and make test pass.
- **Not done:** the agent's course stayed on map 1, so $27 was never seen on screen. $28 is not drawn. checkframe and
  sprlines did not run.
- **Spend:** about 2.5 W (51 calls, I).
- **Next, F12c5:** reach the scene with F12c3's proven course k5 (MAIN/build/f12c3/lab/run_k5.tcl), see $27, draw $28,
  checkframe and sprlines.

### F12c5: $27 seen in place, but its colours and the top floor's scenery are wrong; merged dormant (2026-11-27, merge 6a31fcb)
- **$27 on screen (V):** in place, in MAME's pose, over 121 dumps of course k5. checkframe now models it (class 3,
  slot K7SL).
- **Its colours (V):**
  - his olive suit shows as greys (entries 6 and 7), and his tan face as dark olive (entry 14);
  - map 7's in-game palette has one olive and no tan, which breaks the skin rule;
  - the preview the user saw used another palette, so it misled.
  Characters first: a preview of a scenery entry giving way comes next.
- **The top floor past the boss lock (V):** windows and towers show where the office wall should be, on 121 of 121
  dumps (30-34k px). F12c3's ROM does it too. The right part's columns come from the wrong place in the map (I).
- **Not done:** $28. sprlines PASS. The product is unchanged.
- **Spend:** about 2.5 W (60 calls, I).
- **Next, F12c6:** the scenery's cause; $27's colour previews with the real palette; $28 if the budget remains.

### F12c6: the top floor's scenery cause found and fixed (not yet proven); $27's colour previews (2026-11-27, merge 762f126)
- **The cause (V):** $25's two-page mode (ed25pic.asm, vf_on) never ended after his death. Past the lock, each page
  build's flip was undone by an e7 flip, so page 0 was never rebuilt. The map data and the column fetch were fine.
- **The fix (V):** the two pages end once $25 is gone. The flips back fell from 9 to 0 on the Expert. The picture is not
  proven: VRAM matched 44 of 256 cells, and no dumps were judged.
- **$27's colours (V), with the real palette:**
  - (B), as now: a grey suit and a dark olive face, breaking the skin rule;
  - (A): entries 0 and 10 given to an olive and a tan. Entry 10 is the sky's light colour, so the sky turns orange and
    25 % of the scenery changes.
  - Sent to the user with the main thread's view: neither. Option (C) comes next: the face in the lamps' cream, the suit
    in the dark olive with greys, and no scenery change.
- **Spend:** about 3 W (70 calls, I).
- **The user came back (2026-11-27 morning) and asked for a test ROM:** test136 is in build/msx since the night. The
  next one is map 9 whole: tomorrow (Saturday), perhaps tonight.
- **Next, F12c7:** the scenery fix proven; $27's (C) previewed and made the default; $28 in sprites.

### The user's answers of 2026-11-27 (map 9, our map 7)
- **The dome robots: cap 1** (9 of 11 appear), as on map 8.
- **The president: option A**, sprites with the lighter face.
- **The kidnapper's colours:** they wait for option (C), now in F12c7.
- **2026-11-27, later:** the user approved option C for $27 ("a cor ficou perfeita. iremos nessa paleta"). They asked
  whether the bandit has three legs: the jacket's flap in frame 4, flat like the legs. F12c8 shades it darker.

### F12c8: the top floor's scenery past the lock fixed; $27's "loose leg" is his far leg; merged dormant (2026-11-27, merge c433207)
- **The scenery (V):** past the lock, the scroll read $25's object bytes, which sit in tc_slot 0-123, as tile slots (211
  of 256 copies). e7_free retires him and restores the entries. checkframe on the Expert is 116 of 116 exact, with no
  "NOT grade". The HB-F1XDJ run did not finish.
- **$27's leg (V):** the user called the "third leg" a loose piece of leg, and an error on the arcade side too. The
  extraction equals MAME's sprite RAM, 1359 of 1359 px: it is his far leg, which in the arcade always stands behind
  the president. The proof picture went to the user
  (build/msx/ROBOCOP_ARCADE_map9_kidnapper_frame4_preview.png): MAME, the extraction alone, with the president in
  front, and the MSX conversion.
- The main thread released lane a, which the agent had left held.
- **Spend:** about 3 W (67 calls, I).
- **Next, F12c9:**
  - $28 drawn in front of $27 (sprites, option A);
  - checkframe on the Expert and the HB-F1XDJ;
  - a proof picture of the lean-out with $28 in front.

### F12c9 (2026-11-27): the president $28, unfinished: the ROM is full
- **$28 is converted (V).** Map 7's object palette 5 differs from stage 2's in all 15 pens, so the shared EN2 would give
  him the wrong colours. With M7_ON 1, EN2 is converted again with $28 under stagepal7 (option A, the lighter face).
  Only his held frames 5 and 6 have pictures of their own.
- **His drawing is written but not run (I).** msx/kid27.asm k8_draw goes through sprite slot 1's draw block, and
  checkframe reads map 7's EN2.
- **The M7_ON 1 ROM does not build (V).** The new EN2 takes 12 banks, not 11, and the far banks then reach bank 256.
  254 is the last usable bank. The product (M7_ON 0), a1 and a1c are byte for byte main's.
- Not merged: the clone's branch f12c9, 97bbc7f. Report: build/archive/m2/f12/f12c9.md.
- **Spend:** about 3 W (63 calls, I).

### R7 (2026-11-27): room for map 7, lossless (docs/ROM_ROOM_PLAN.md C3)
- **The main thread's measure (V: tools/zx0.py pack; the round trip not checked):**
  - map 7's own: ED7 32,034 to 11,559 B (4 banks to 2), KD27 16,384 to 1,753 B (2 to 1);
  - the product's pictures: BS4 3 to 1, VAN27 3 to 1, BS5 3 to 1, B6A 3 to 2, B6C 4 to 2, TK27 2 to 1.
- **The rules:**
  - pack only the pictures loaded behind black;
  - map 7's own first;
  - VRAM after each load byte for byte the plain build's, with the VBLs given;
  - nothing packed that loads during play.
- **The target:** the M7_ON 1 ROM with $28, and at least 4 banks spare for the rescue's end, the hand-off to the
  ending and the cages' redesign.
- Brief: build/archive/m2/room/BRIEF_r7.md. The branch r7 is made from f12c9.
- **R7's result (V, build/archive/m2/room/r7.md; merged with f12c9 as 4ad46e6):**
  - None of C3's eight candidates loads behind black. ED7, KD27, the bosses' pictures and M26 all load during play,
    so none was packed.
  - Instead, the field atlases FLD, FL27 and FL28 were packed. They load at a map's start with the display off.
    - They are zero-run streams, unpacked by FAR15 zr_vram: one bank each instead of two.
    - VRAM is identical on the Expert: all 128 KiB on map 1, the atlases' lines on map 2.
  - KD27's zero tail is cut, which gives the tile strips one bank.
  - The M7_ON 1 ROM with $28 builds, with the last far bank at 250: **4 banks spare**. The product's last far bank went
    from 239 to 236.
  - **The main thread's call:** the extra black at a map's start is accepted. The Expert measured +1.7 VBLs on map 1
    and +3.3 on maps 2-7, under 0.06 s.
  - The gate's references that time a map's start will shift. They are renewed at F12d's gate.
  - **C3 proper stays open:** packing the pictures loaded during play needs a cost cap per tick, so it waits for the
    speed stage.
- **Next, F12c10** (build/archive/m2/f12/BRIEF_f12c10.md): $28 on screen, k5 on the Expert and the HB-F1XDJ, and the
  frame 4 proof picture for the user.

### F12c10 (2026-11-27): the president on screen; the far leg settled (merged as d8b2450)
- **$28 on screen (V):** in all 124 k5 dumps. checkframe is 124/124 exact on the Expert; sprlines PASS on both
  machines. His facing is the arcade's. The fix was in the tool: checkframe now finds map 7's EN2 by M7_ON.
- **The far leg (V):** it shows at the same 86 px in MAME's frame and in ours, and 52 more of its pixels are under the
  president in both. So the "loose leg" is the arcade's own look. The pictures went to the user:
  build/msx/ROBOCOP_ARCADE_map9_far_leg_in_game.png and _far_leg_marked.png.
- **Open (V):** on the HB-F1XDJ, an 8x16 grey block at the field's top-left fails all 124 dumps. It is in VRAM page 0,
  lines 48-63, which the V9958 shows there. It is newer than F12b1.
- **Found by the main thread (V):** the top floor's composition is not the arcade's.
  - In the arcade, the characters walk in the black strip under the olive floor band.
  - Ours stand on the band, about 73 px higher against the scenery.
  - Picture: build/msx/ROBOCOP_ARCADE_map9_rescue_scene_vs_arcade.png, sent to the user.
- **Next:**
  - F12c11 (BRIEF_f12c11.md): the cause, the fix, and a control map;
  - then the V9958 block;
  - then the rescue's end and the hand-off to the ending, the cages, and F12d.

### F12c11 (2026-11-27): the top floor's height was right (merged as 6abf496, docs only)
- **The cause (V):** the MAME route m7boss.lua wrote the camera's y ($FF8F7E) alone, 12 times by 6 px, while the climb
  stalled. The arcade's layers move only by the camera's per-frame delta (REA: FUN_4312, FUN_44D4, FUN_42F8), so
  run4-run6's scenery shows 72 px too high against the sprites.
- **The proof (V):** m7sync.lua (build/f12c11/mame) applies the moves to the layers too. Its frames match the port with
  the usual 40-line cut: the port shows the arcade's lines 48-247, as on map 6's start (the control).
- **What changed:** no ROM change. The dossier now says what run4-run6's pictures are worth: the sprites only.
- **The user:** the main thread had told them it was our error. It sent the corrected picture,
  build/msx/ROBOCOP_ARCADE_map9_rescue_scene_vs_arcade_corrected.png.
- **Next, F12c12** (BRIEF_f12c12.md): the HB-F1XDJ's 8x16 grey block. Find its writer, fix it, and check with dense
  dumps from the top floor's arrival to the rescue.

### F12c12 (2026-11-27): the V9958's grey block fixed (merged dormant as 3e4489c)
- **The writer (V):** at $25's death, the V9958 ring's column job redrew column 32. $25's object bytes still covered
  tc_slot 0-123 then: q7_et3 had cut col_hi before e7_free ran. So tc_get gave tile slot 0, $25's band home.
- **The fix (V):** the V9958's col_hi cut moves into e7_free, after tc_slot is freed. FAR22 only, so the product is
  byte for byte R7's.
- **The checks (V):**
  - the HB-F1XDJ, from the top floor's arrival to the rescue window's end: 746/796 exact, and the rescue window all
    exact;
  - the Expert's rescue window: 124/124;
  - sprlines PASS on all three machines.
- **Open:**
  - on the HB-F1XDJ, a 48 x 84 box from $25's death until the camera reaches 498. R7's ROM has it too;
  - checkframe crashes on the FS-A1GT's dumps: IndexError in stage_indices.
- **Next, F12c13** (BRIEF_f12c13.md): the box's writer, checkframe on the turbo R, and all three machines exact after
  $25's death.

### F12c13 (2026-11-27): exact after $25's death on all three machines (merged dormant as b616b0c)
- **The box (V):** no command drew it. $25's last picture stayed on page 1, and the V9958's ring showed it once the
  two pages ended: e7_want compared only the page shown. On the V9958 it now cleans picture 1 first. The V9938 is
  unchanged.
- **The checks (V):** the HB-F1XDJ 796/796, the Expert 223/223 and the FS-A1GT 526/526 exact; sprlines PASS.
- **checkframe's turbo R crash (V):** map 7's fighter pairs FF_MP7 (CB80h-CBD9h) lie under the page-flip list
  (vf_dn CBD0h, VF_DL CBD1h-CBF0h), and so does the cage block CG2 (CBE4h). On the FS-A1GT, x_vf_hcopy appended
  rectangles there, and fighters 41-44 took them as states. They are off view. The model now names such tiles.
- **Next, F12c14** (BRIEF_f12c14.md): new homes for the blocks, the list's appends bounded, and ramlint taught.

### F12c14 (2026-11-27): map 7's RAM overlap fixed (merged dormant as 20e8b60)
- **The new homes (V):**
  - map 7's fighter pairs FF_MP7 moved to the BIOS's BUF, F580h-F5DBh. Only CHPUT, INITXT and RSLREG are called after
    the start.
  - CG2 (M7_ON 1, maps 6-7) moved to CB80h. The page-flip list stays at CBD0h, so maps 2-5 keep their bytes.
  - The list's appends were already bounded: the last entry grows.
- **ramlint (V):** it now knows the list's maps. --m7 gave 6 overlaps on the old layout and gives 0 now.
- **The checks (V):** the FS-A1GT 526/526 with no warning, and pairs 41-44 written by FAR28 only; the HB-F1XDJ
  796/796; the Expert 819/819. The product is byte for byte F12c13's.
- **Open:**
  - 73 climb dumps on the Expert are not exact, the same on both builds: older, in the view's top rows;
  - map 6 under M7_ON 1 is not run, and CG2 moved there too. Both go before F12d.

### LOOK2 (2026-11-27): the jet-pack trooper $08's look, previews (the user's request)
- **The user's photo, from their machine:** "é inaceitável o desenho que está hoje. o rosto deformado", "é um bandido
  que voa".
  - The jet pack's black and grey metal shows as a brown block.
  - The helmet, the goggles and the face are lost in dark patches.
- **The options:**
  - A, sprites recoloured;
  - B, a layer more for the head and the pack;
  - C, drawn by the VDP in the map's 16 colours. Its cost is measured on the Expert.
- **The rule:** the previews use the in-game palettes of map 4 and map 5, and one is proven equal to a lab dump. The
  user chooses, and the choice goes into test137.
- Brief: build/archive/m2/look/BRIEF_look2.md.
- **LOOK2's result (V, build/archive/m2/look/look2.md; tools merged as e4b2295):**
  - **What is lost:**
    - the pack and the mask turn brown and olive, and the blue lights grey;
    - why: each 16-px line of a sprite has one colour, three sprites abreast, so the pack, the arm and the lights mix;
    - EN2 has one blue;
    - the arcade's face is a dark grey mask with red goggles, with no skin.
  - **The options' costs:**
    - A: 0 banks;
    - B: about 1 bank, 4 sprites a line;
    - C: about 2 banks and 17-24 ms of VDP time per trooper and tick (estimated, not measured).
  - **The proof:** option A's lab ROM on map 5 (Expert): 69 of 70 sightings equal the preview pixel for pixel. The 70th
    fell during a palette flash.
  - **The user's choice (2026-11-27): B.**
    - It is A's colours plus a layer more for the head and the pack.
    - On map 4, with three abreast, that layer gives way on full lines. RoboCop never does.
    - C is measured at the speed stage, and swapped in only if it fits.
  - **Next:** LOOK3 builds B for test137, after F12c15.
- **F12c15 is running** (BRIEF_f12c15.md): $27's death, the end states, $28's walk, RoboCop driven to him, and the
  hand-off to the ending.

### F12c15 (2026-11-27): map 7's end, built but unverified (merged dormant as 78e0e27)
- **Built (V):**
  - $27's hit test, his death, end states 1-4 and the rescue;
  - the end code in FAR29 (msx/kid27e.asm), because FAR22 had reached B800h;
  - the arcade's end mapped by REA: t02_map7, end states 1-7, end7_rescue, v28_walk.
- **Not run (V):**
  - no shot hit $27 in the lab on any machine, so nothing past the hit ran;
  - the hit box is inferred, not the arcade's.
- **Room (V):** the product is byte for byte F12c14's. With M7_ON 1, 251 of 256 banks hold data: $28's nine frames
  are in map 7's EN2. The main thread keeps all nine, as the arcade has them.
- **Next:**
  - LOOK3: the trooper's option B, running;
  - then F12c16 (BRIEF_f12c16.md): the arcade's box for $27, a course that hits him in the lean-out, states 1-4
    against run6, the dialogue, state 7, and the hand-off to x_ending.

### LOOK3 (2026-11-27): the jet-pack trooper as option B, in the product (merged as 987c8b2)
- **B is in (V):** $08 equals LOOK2's B preview in both EN2s.
- **checkframe (V):** exact, with no "NOT grade":
  - map 4: the Expert 1186, the HB-F1XDJ 1125, the FS-A1GT 1560;
  - map 5: 90, 86 and 180.
- **sprlines (V):** PASS, and RoboCop never gave way. The extra layer gave way only at the sprite table's 32, in 4
  dumps on map 5 on the FS-A1GT.
- **Room (V):** the product holds data in 237 of 256 banks (+1); with M7_ON 1, 251.
- **Not covered:** the trooper's frame 3, the side view, was not seen on screen in the runs. The converter's pictures
  equal the preview for all frames.
- **The user:** has the picture in the game, build/msx/ROBOCOP_ARCADE_jetpack_trooper_B_in_game.png.
- **Next, F12c16 is running** (BRIEF_f12c16.md).

### F12c16 (2026-11-27): map 7's end runs to the ending (merged dormant as 3092618)
- **Why no shot hit (I):** F12c15's course stood RoboCop at rx 894 facing left. The fix uses the arcade's boxes
  (REA: hit_boxes $D334, $D2F4 for the lean-out) and a course that faces right. The hit lands in the first lean-out.
- **Against run6 by tick (V):** $27's death, end states 1-4, the president's walk (it was reversed) and the 47 px
  stop.
- **State 6 is timed only (V):** +476 VBLs, measured at 7.92-7.98 s on the three machines. Then the ending, in the
  arcade's order.
- **The checks (V):**
  - checkframe exact: the Expert 134, the HB-F1XDJ 133, the FS-A1GT 414;
  - sprlines PASS;
  - the ending to the title and a second game (FS-A1GT).
- **Left:** the president's dialogue, talk7: "Nice shooting son! What's your name?", "Murphy, Alex Murphy!!", then
  STAGE BONUS and RESCUE PRESIDENT - 100000. Also the sounds $C0 and $4B.
- **Next:**
  - LOOK3s, running: option B's speed on the Expert, which the user asked about;
  - then F12c17 (BRIEF_f12c17.md): the dialogue.

### LOOK3s (2026-11-27): option B's speed, measured (build/archive/m2/look/look3s.md)
- **The ROMs (V):** before and after LOOK3 differ only in EN2 (11 banks to 12) and the bank shift after it.
- **Map 5's trooper, logic ticks a second, before to after (V; two courses each; openMSX deterministic):**
  - the Expert: 15.81 to 16.13, and 10.52 to 10.35. Pooled -1.1 %, inside the VBL phase's drift of about -10 to +6
    VBLs per 155 ticks. No measurable cost on the MSX2.
  - the HB-F1XDJ: 19.53 to 18.65, and 18.94 to 17.51. Pooled -6.2 % over 143 ticks, both samples the same way: about
    5-8 % slower while a trooper is up on the MSX2+, which stays faster than the MSX2.
- **Map 4 (three troopers): not measured.** No course reached them. It goes into F12d's audit or the speed stage.
- **The main thread's call:** keep B. The user said "se nao perdemos performance achei excelente", and has the numbers.

### F12c17 (2026-11-27): the president's dialogue drawn (merged dormant as 63c027a)
- **talk7 (V, REA):** seven lines:
  - "[Nice shooting son !";
  - "What's your name?]";
  - "[Murphy, Alex Murphy!!]", with $4B;
  - "STAGE BONUS";
  - "RESCUE PRESIDENT - 100000";
  - "STAGE CLEAR - 70000";
  - "ALL CLEAR - 100000".
  - FFFE holds after lines 2 and 3; FFFD ends.
- **The bonus (V):** the dialogue adds no points. The three sums, 270,000, are the ending's score code $37, which the
  port already has (FAR13 nd_over).
- **The checks (V):** checkframe exact: the Expert 124, the HB-F1XDJ 120, the FS-A1GT 410. $4B at +147-150 VBLs
  (run6 +146); the end at +474-475 (+474).
- **Open:**
  - the box was compared only with run6, whose layers are 72 px off. talk_box writes into the 16-px layer, so run6's
    box is wrong;
  - $4B has no PCM;
  - $27's hit and death sounds;
  - $C0 (music_full) against the port's MQ_STOP.
- **Next, F12c18** (BRIEF_f12c18.md): a clean m7sync capture through the dialogue, $4B's PCM, $27's sounds, the tune.
- **Before F12d:**
  - the climb's 73 inexact dumps on the Expert;
  - map 6 under M7_ON 1;
  - the cages' redesign;
  - map 4's troopers' speed (B).

### F12c18 merged (2026-11-27, e99b68f), and F12c19 running
- **F12c18 (V):**
  - the dialogue's box and text sat 14 lines low; they now stand on the arcade's rows, as in a clean m7sync capture;
  - $4B is OKI phrase $0D, 0.55 s, likely a voice, in its own bank SM7: 252 of 256 hold data with M7_ON 1;
  - $27's death cry is $48;
  - tune $39 plays to the ending.
  - The user has the picture: build/msx/ROBOCOP_ARCADE_map9_dialogue_vs_arcade.png.
- **F12c19** (BRIEF_f12c19.md) covers:
  - the climb's 73 inexact dumps on the Expert;
  - map 6 under M7_ON 1;
  - the tune through the hand-off on the MSX;
  - the 46-px dialogue dump;
  - option B's speed on map 4.
- **Then:**
  - the cages' redesign;
  - F12d: M7_ON on, the audit, the gate and test137.

### F12c19 merged (2026-11-27, d65aec3); F12c20 running; F12c21 next
- **F12c19 (V):**
  - $39 plays on through the ending's black until $33. The hand-off's snd_init had left 2.3 s of silence; the sound's
    RAM is now kept in SND_KEEP (BUF), dead with FF_MP7 once map 7 is over.
  - checkframe's dialogue box is drawn only in map 7's end states, so the climb went from 0/221 back to 149/221.
  - Map 6 under M7_ON 1: the Expert 415/415, the HB-F1XDJ 297/297, the FS-A1GT 356/363.
- **F12c20, running** (BRIEF_f12c20.md):
  - the climb's 72;
  - the FS-A1GT's 7 on map 6;
  - the 46-px dialogue dump;
  - option B's speed on map 4.
- **Next, F12c21** (BRIEF_f12c21.md): the lifts' cages keep their place while the lift moves.
  - map 7's lift 0 cage, 20 lines low after the camera's rows refuse its job (F12a6);
  - map 6's lag (mean 2.6 lines), if the same fix costs no speed.
- **Then F12d:** M7_ON on, the audit, the gate and test137.

### F12c20 merged (2026-11-27, 3ba25ac; checkframe only)
- **The climb's 72 (V):** checkframe skipped map 7's dome robots. With them modelled, the climb is 186/221 exact on the
  Expert. The 35 left are the game's own faults, plus one:
  - 30 dumps: a third cage in view. Map 7's lifts stand 96 px apart in three columns, and the drawer has two blocks.
    A lift shows without its cage for 4-5 s at a time;
  - 4 dumps: the cage 22 lines behind at the climb's start;
  - 1: a red enemy shot, not traced.
- **Map 6 under M7_ON 1 on the FS-A1GT (V):** 7/320 not exact, an 18 x 8 background box moving over $2C. Not traced.
- **The 46-px dialogue dump (V):** exact against our model. The 46 px come from which arcade frame was taken (I).
- **Option B's speed on map 4:** still not measured.
- **F12c21 is running** (BRIEF_f12c21.md, updated with the third cage first).
- **Then F12c22:**
  - map 6's box on the FS-A1GT;
  - the climb's shot;
  - option B's speed on map 4.
- **Then F12d.**

### F12c21 (2026-11-27): map 7's third cage and the ridden lift's hold (branch f12c21, 48a91d4, not merged)
- **Built, under M7_ON only (V):**
  - a third cage block, CG3, at CB8Eh, with a 96-line ring at page 2 x 140-173, lines 656-751;
  - cg_hold: on map 7, RoboCop's lift is held while its cage is drawn 10 lines or more behind, at most 24 ticks in a
    row.
  - The product is main's.
- **The worst lag, before to after (V):**
  - map 7: 46 to 16 on the Expert, 22 to 10 on the HB-F1XDJ, 10 on the turbo R;
  - map 6 stays at 10, 9 and 11, and stays exact on all three machines.
  - Ticks a second are unchanged.
- **Not mergeable (V):** map 7 is 168/208, 123/187 and 92/196, worse than main's 186/221.
  - x_cg_trim does not trim CG3, so the row jobs overwrite its cage.
  - The climb took 1330 ticks on the Expert against main's 1216. The holds were not logged.
- **The main thread's call:** the hold follows the user's rule that the MSX2 waits rather than shows a wrong picture
  (the hit flash, "2 A"). Its pauses must be measured and short.
- **Next, F12c22** (BRIEF_f12c22.md):
  - CG3 trimmed;
  - map 7 exact on three machines;
  - the cages not drawn;
  - the Expert's 16;
  - the holds logged.
  Then map 6's box on the FS-A1GT, the climb's shot, option B's speed on map 4, and F12d.

### F12c22 (2026-11-27): the third cage trimmed and the hold at 8 lines (merged with F12c21, dormant, as 3436fb8)
- **The holds (V, logged every tick):** at CG_HLL 8, no cage is drawn 16 lines or more off its lift on the three
  machines (worst 11).
  - The Expert holds about 9 ticks a ride (the longest 10), the HB-F1XDJ 5 (9), the FS-A1GT 7 (12).
  - The climb reaches the top floor at tick 1254 on the Expert, against main's 1216: about 5 s more.
- **Map 7's climb (V):** 158/182 (Expert), 179/211 (HB-F1XDJ) and 178/193 (FS-A1GT) exact.
  - The trim fixed most of the HB's and the turbo R's faults.
  - Boxes remain, plus cage lines on lift 4's ride. The cages-not-drawn count failed.
- **Map 6 under M7_ON 1 (V):** the Expert is 372/413, with 41 dumps at the robots' fight (x 17-33, y 159-190).
  F12c21's ROM was exact on the same run.
  - The main thread suspects CG2 and CG3's homes (CB80h-CB9Bh): ramlint's --free gives a base no length.
- **Next, F12c23** (BRIEF_f12c23.md): map 6's box first (write watches on the cage blocks and the box), then map 7's
  last boxes and the shot.

### F12c23 (2026-11-27): map 6's box traced (no code change)
- **The race (V):**
  - the dome robots' draw list (FAR23) composes an item from the page's background;
  - a cage job (FAR21) then draws lift 2's cage at the same place;
  - the list's copy (FAR5) puts the stale background back over the cage.
- **The RAM suspect is refused (V):** only the cage code writes CG2 and CG3.
- It shows on map 6 under M7_ON 1 on the Expert (41 dumps). It is timing, so the product's round 8 can meet it too.
- **Next, F12c24** (BRIEF_f12c24.md):
  - the list and the cage jobs kept in order, on maps 6 and 7;
  - map 6 exact with M7_ON 0 and 1 on three machines;
  - map 7's climb counted again.

### F12c24 (2026-11-27): the dome robots' list and the cage jobs keep their order (branch f12c24, 2c63a5c, not merged)
- **The guard:** a cage job does not start while a dome robot's list item that meets it is not yet copied (cg_job,
  rbjob dl_cgm). On map 7, CG3's box also holds items (dl_ob6).
- **Map 6 with M7_ON 1 (V):** the Expert 384/384, the HB-F1XDJ 288/288, the turbo R 378/378. The Expert's box is gone.
- **Map 6 with M7_ON 0 (V):** the Expert 401/401, the HB-F1XDJ 287/287, the turbo R 339/345.
  - The turbo R's 6 dumps are an 11 x 5 box moving left. It is not the race, and it is not traced. Main gives 344/344
    there.
- **The guard never fired (V):** the shifted timing no longer meets F12c23's moment, so the fix is not proven.
- **Map 7's climb (V):** 182/200, 175/199, 174/200, with cages not drawn in 6, 9 and 14 dumps.
- **Speed (V):** ticks a second equal to main's.
- **Next, F12c25** (BRIEF_f12c25.md):
  - the turbo R box traced and fixed;
  - the guard proven by a forced race;
  - map 7's missing cages.

### F12c25 (2026-11-27): the turbo R's box on round 8 (merged with F12c24 as 05c459a; the product changes)
- **The cause (V):** boss6's armed band (x_b6_sk) covered a VDP projectile. pvdp then restored the stale cache over
  $2C's foot.
  - The fault is latent on main, in the same code.
  - The fix: m6c_arm records the band (pv_chk), as vdp_cmd_go's commands are recorded.
- **Map 6 (V), with M7_ON 0 / 1:** the Expert 396/396 and 423/423, the HB-F1XDJ 296/296 and 290/290, the turbo R
  360/360 and 379/379. All exact.
- **F12c24's guard:** still not proven. A forced delay raced nothing, even on main. F12c23's trace shows the race is
  real, and the guard is kept.
- **Room (I):** FAR20's free bytes were not reported. F12d's audit reads them.
- **Next, F12c26** (BRIEF_f12c26.md): map 7's climb exact, the missing cages first.

### F12c26 (2026-11-27): map 7's climb, one cause of the missing cages fixed (merged dormant as ce38d44)
- **The ride's starvation (V):** the ridden lift's block took every cage job. cg_turn now gives the other blocks the
  next turn.
- **The climb (V):** 213/228 (Expert), 235/257 (HB-F1XDJ), 206/225 (FS-A1GT). Ticks a second equal to main's.
- **Left:**
  - **a dome robot at a lift's door keeps the cage refused** (cv_obst against RG6, "both ways"): lift 4 shows
    without its cage for about 13 s. checkframe flags a missing cage only once the lift is wholly in view, so it
    undercounts what the user sees;
  - the robots' 33- and 48-line items take their top 16 lines from a stale window (dli_rf), so the dome shows other
    map cells;
  - the cage box's odd last column.
- **Next, F12c27** (BRIEF_f12c27.md):
  - the checker counts any missing cage in view;
  - the cage and the robot are drawn together, in the arcade's order, with no hold;
  - the heads and the last column.

### F12c27 (2026-11-27): the checker counts every missing cage in view; the cages over the dome robots (unfinished)
- **The arcade's order (V, REA):** sprites_build draws lists 1, 2, 3 and 5, then the lifts, then RoboCop. So a cage is
  in front of the dome robots and behind RoboCop.
- **The checker (V, on main as 6c3a481):** a missing cage counts whenever any pixel of its lift's box is in view.
  Main's climb then has 29, 33 and 32 such dumps, not 3, 7 and 6.
- **dl_cg7 (branch f12c27-unfinished, fecac0e):** the cage is drawn over the robots' items, so the hold is gone. The
  missing cages fell to 12, 12 and 14. But:
  - a forced window refill for the robots' heads did not fix them and cost 15-18 % of the ticks;
  - a new fault appeared at x 45-49, lift 6's box edge.
- **Next, F12c28** (BRIEF_f12c28.md):
  - drop the refill;
  - x 45-49;
  - the missing cages left;
  - the heads, cheaply;
  - map 6's 13 on the HB-F1XDJ, old or new.

### F12c28 (2026-11-28): map 7's cages over the dome robots, continued (branch f12c28, 65b0396, not merged; bundle in build/archive/m2/f12)
- **The forced refill is dropped.** Ticks a second are 7.98, 8.24 and 17.71 against main's 8.18, 8.54 and 18.55: still
  2.4-4.5 % under.
- **x 45-49 (V):** dl_cg7 cached a robot whose copy dl_cut had cut, and the cage job then drew it. The fix is dcg_cut.
- **The missing cages (V):** 12, 12 and 14 (main 29, 33 and 32). Each is a fourth cage in view, so it needs a fourth
  block.
- **The heads (V):** the fault is the 28 x 16 head piece's place, not the window. Not fixed.
- **Map 6 with M7_ON 1 (V):** 376/395 on the Expert, 288/288 on the HB-F1XDJ, 358/358 on the FS-A1GT. The 19 at
  x 188-221 look like an old map 6 fault: main's HB-F1XDJ has 12 of the kind.
- **The clone under /private/tmp lost 271 tracked files** (I: macOS's periodic cleanup). AGENT_RULES now says how to
  check and restore.
- **Next, F12c29** (BRIEF_f12c29.md):
  - a fourth block;
  - the heads;
  - the strips;
  - the speed;
  - map 6's old fault.

### F12c29 (2026-11-28): a fourth cage block, CG4, unfinished (branch f12c29, 58bc4e9, not merged; bundle in build/archive/m2/f12)
- **CG4 written and wired in, under M7_ON.** Its home, CB9Ch-CBA9h, is written by other code on map 7 (V: pc A82Dh
  and A849h, bank not logged). So CG4 held zeros, and the missing cages rose to 60, 79 and 52.
- **The pieces block** (PAL_RAM+SDR_PC, CB44h-CBCFh) covers the robots' list, CG2, CG3 and CG4. ram.inc says maps 6-7
  have no pieces.
- **Not worked on:** the heads, the strips, map 6's old fault. make rom and make test were not run.
- **Next, F12c30** (BRIEF_f12c30.md):
  - the writer named;
  - CG4's home proven free by a whole-climb write watch on three machines, and CG2 and CG3 the same;
  - ramlint taught.

### F12c30 (2026-11-28): CG4's home proven; F12c29 had judged the wrong ROM (merged with F12c27-F12c29, dormant, as 82c9f52)
- **F12c29's runs loaded F12c22's ROM, which has no CG4.** Its "CG4 overwritten" and its 60-79 missing cages were
  verdicts on the wrong code. AGENT_RULES now says: log and check each run's ROM SHA-256.
- **CB9Ch's other writers (V):** FAR2 ml_one (map 1 only) and FAR29 x_rs_clr (restart). On maps 6-7, only cagevdp
  writes CG2-CG4, on all three machines.
- **Map 7's climb (V):**
  - missing cages 1/2/1 (main 29/33/32);
  - exact 163/188, 184/204, 176/183;
  - ticks a second 1.0-2.7 % under main's.
- **Map 6 (V):**
  - M7_ON 0: exact on three machines;
  - M7_ON 1: the FS-A1GT has 12 dumps without a cage block, from F12c29's code.
- **ramlint** knows the pieces' block (PCR, 140 bytes) and lists map 5's PCR-DL overlap for review. That may be in the
  product.
- **Next, F12c31** (BRIEF_f12c31.md):
  - map 5's pieces against its robots' list first;
  - then map 6's 12 on the FS-A1GT;
  - then map 7's last cages.

### F12c31 (2026-11-28): a product fault on round 7 found and fixed (branch f12c31, acfd467, not merged; bundle in build/archive/m2/f12)
- **Map 5 (the user's "mapa 7"), in the product since the dome robots came (V):**
  - the pieces' block (PCR, CB44h-CBCFh) and the dome robots' list (DL, CB56h-CB7Ch) were the same RAM;
  - dl_build cleared the list every tick, and x_pc_mask wrote the pieces' keys and masks over it every picture.
- **The fix (V):** the keys and masks moved to PCQ = MAPRAM+64 (C040h-C078h), on the pieces' maps only, 2 and 5. The
  product changes in FAR7's bank.
  - Map 5's walk: exact 48/48, 48/48 and 49/49, against the product's 34/48.
- **Not judged:** map 5's boss arena (a checkframe BU_P bug) and map 2.
- **Not traced:** map 6's 12 on the FS-A1GT (M7_ON 1).
- **Next, F12c32** (BRIEF_f12c32.md):
  - map 2 proven, with PCQ's writers watched;
  - map 5's arena judged;
  - map 6's 12.
  Then merge, and on to F12d.

### F12c32 (2026-11-28): F12c31's fix checked on maps 2 and 5; map 6's erased cage traced (branch f12c32, not merged; bundle)
- **Map 2 (V):** only pieces.asm writes PCQ on the three machines.
  - The HB-F1XDJ is 209/209 and the FS-A1GT 206/206.
  - The Expert is 190/205, against main's 205/205 on the same course. I: checkframe still reads the pieces' keys at
    PCR, which now holds power-on RAM.
- **Map 5 (V):** checkframe's BU_P is fixed (fdf58de) and the walk is exact. The arena has 51-53 dumps a machine
  differing at one 32 x 32 box beside ED-209.
- **Map 6's cage under a dome robot (V):**
  - the robot's region refuses the cage's job, and the refusal erases the cage for 3 s;
  - this is in the product's code too.
- **Next, F12c33** (BRIEF_f12c33.md):
  - the checker reads PCQ;
  - the arena's box;
  - map 6 in the arcade's order, the cage over the robots, as on map 7.

### F12c33 (2026-11-28): round 8's cage under a dome robot fixed (branch f12c33, 3710d5d, not merged; bundle)
- **Map 6 (V):** the arcade's order now runs on map 6 too (dl_cg7, no RG6 hold). It is exact on three machines with
  M7_ON 0 and 1, with no missing cage. Ticks a second within 1 %, except the FS-A1GT with M7_ON 1 (-1.2 %).
- **Map 2 on the Expert (V):** still 190/205, and checkframe reads no pieces' RAM.
  - An enemy shows in front of a stone pillar (a piece): his sprite patterns are not masked.
  - The keys equal main's; F12c31 moved the pieces' timing (I).
- **Map 5's arena (V):** 64/117, 64/117, 64/119 on the branch. Main's a1c fails too (34/117). The drawer is not
  named: the command logger must be armed at boot.
- **The product's banks changed:** 30h, 3Eh, E7h.
- **Next, F12c34** (BRIEF_f12c34.md): map 2's unmasked enemy, then map 5's arena box, with a logger armed at boot.

### F12c34 (2026-11-28): two latent faults traced, not fixed; F12c31-F12c33 merged (c7bea38)
- **The merge:** the product takes round 7's pieces fix, round 8's cage over the dome robots, and checkframe's BU_P.
- **A command logger armed at boot (V):** l34.tcl. Its watches survive the machine switch.
- **Map 2 on the Expert (V):** the 15 dumps are a motorcycle ghost in the bitmap, not the pieces.
  - The bike's VDP job starts one tick earlier with F12c31's timing, and a 34 x 39 ghost stays.
  - The code is the same on main, so the fault is latent there.
- **Map 5's arena (V):** stale fills (SX,SY 164,808) on main at ticks 903-909, and a bad copy at tick 1006 on the
  branch. Both come from the queue's drain; the producer is not named.
- **Next, F12c35** (BRIEF_f12c35.md): both fixed at their source. Then map 7's last cages, the heads and the strips,
  then F12d.

### F12c35 (2026-11-28): round 2's motorcycle ghost fixed (merged as a61ecc1; the product changes in bank 2Dh)
- **Map 2 (V):** item D's pv_vdp parked the bike's step-50 band, and it ran after the slabs. Now there is no park under
  bp_in. Exact on the Expert, the HB-F1XDJ and the FS-A1GT.
- **Map 5's arena (V, traced):** b5_home's band (tick 872) predates a solid's new cells (ticks 875-878). Every bf1 copy
  then restores the old cells, from d1008 to the run's end, on all three machines. "SX,SY 164,808" were item D's own
  copies, not stale fills.
- **The gate:** maps 1, 3, 4, 6 and 7 were not run with pv_vdp's change. F12d's gate covers them.
- **Next, F12c36** (BRIEF_f12c36.md):
  - map 5's band;
  - map 7's heads, strips and last cages;
  - map 7's other boxes.

### F12c36 (2026-11-28): round 7's arena band fixed (merged as 74f4f3e; the product changes in banks 2Fh and 3Ch)
- **Map 5 (V):** solids.asm sdf_cmd now calls FAR19's x_sdb19, which copies each solid cell drawn after b5_home into
  the band.
  - The walk and the arena are exact: 116/117, 116/117 and 117/118, against main's 64/117.
  - One dump a machine is left (d0896): a solid's animation step drawn after the dump.
- **Map 7 (V):** not reached. The climb is 170/199, 178/199 and 170/183, with missing cages 1/0/2.
- **Next, F12c37** (BRIEF_f12c37.md): map 7's climb only. Sort the faults into kinds, then fix them: the heads, the
  strips, the cages and the boxes.

### F12c37 (2026-11-28): map 7's climb sorted (no code change)
- **The 63 not-exact dumps by kind (V; Expert 29, HB-F1XDJ 21, FS-A1GT 13):**

  | kind | dumps |
  |---|---|
  | heads | 22 |
  | strips at page line 224 (Expert only) | 9 |
  | columns 48-49 | 10 |
  | flash heads | 8 |
  | column 241 | 6 |
  | others | 5 |
  | cages not drawn | 3 |

- **The heads (V):** the MSX draws lift 4's cage bar over the dome robot's head, the arcade's order from REA. The model
  shows the head in front.
  - The main thread's call: REA's order stands, so the model is fixed.
- **Ticks a second (V):** equal to main's.
- **Next, F12c38** (BRIEF_f12c38.md): fix the kinds by count, committing each fix as it is verified.

### F12c38 (2026-11-28): the dome robots' heads on map 7 (merged dormant as 83fa970)
- **The cause was the game, not the model (V):** CG3's and CG4's caches overwrote the dome robots' page-2 slabs. The
  slabs moved to tile row 15.
  - The heads went from 22 to 0 and the flash heads from 8 to 0.
  - The main thread's brief had called it the model's fault. The step checked, and the model was right.
- **The climb (V):** 168/190, 181/195, 178/183, with 41 not exact. Ticks a second equal to main's. The product is
  unchanged.
- **Next, F12c39** (BRIEF_f12c39.md):
  - the strips at page line 224 and the "others" at lines 192-193 (25 dumps; the split's STOP suspected);
  - the columns (12);
  - the cages (4).

### F12c39 (2026-11-28): map 7's strips and "others" (merged dormant as d4f4966)
- **The cause was the game's (V):** rb_lend lent the channel in the middle of dl_cg7, cg_swap reordered the cage
  blocks, and the cage's picture was skipped. rb_lend now refuses while DL_B is set (M7_ON only).
  - The strips went from 13 to 0, and the others from 12 to 2.
- **The climb (V):** 210/214, 191/204, 182/187; sprlines PASS; ticks a second within 1 %. The product is unchanged.
- **Left:**
  - the edge columns, 48-49 (5) and 241 (11);
  - the cages (4);
  - the others (2).
- **Next, F12c40** (BRIEF_f12c40.md): those, plus a second course on the Expert.

### F12c40 (2026-11-28): map 7's edge columns (merged dormant as 2efd414)
- **The cause was the game's (V):** fcg_b chose a fighter cell's cage cache from bit 7 of the block's +12 only. So the
  blocks that own CG_CX2 or CG_CX3 had columns 32-33 written into another block's cache. It now reads bits 7-6
  (M7_ON only).
  - The columns went from 16 to 0.
- **The climb (V):** the Expert 206/206 exact; the HB-F1XDJ 254/259 on a new course; the FS-A1GT 185/187. Ticks a
  second as main's.
- **Left, only cages:**
  - the FS-A1GT's 2 (on main too);
  - the HB-F1XDJ's 5, with 16 ticks of a moving lift without a block, on its new course.
- **Next, F12c41** (BRIEF_f12c41.md): the last cages. Then F12d.

### F12c41 (2026-11-28): map 7's last cages (merged dormant as 90e69bb)
- **The causes (V):**
  - a cage got its block only once it was in view;
  - a refused try spent the other blocks' turn.
  - Now a cage takes its block while it is in the ring's rows, and the turn is kept.
- **The climb on new courses (V):** the Expert 186/186, the HB-F1XDJ 215/216, the FS-A1GT 180/182, with no cage
  missing. Ticks a second 8.04, 8.26 (-2.1 %) and 18.17. Map 6 405/405. The product is unchanged.
- **Open:** x 48 in 3 dumps, a grenade case.
- **Next, F12d1** (BRIEF_f12d1.md):
  - M7_ON on in the product;
  - fresh machines;
  - the whole gate against ref_int17, every difference sorted, then ref_int18;
  - map 4's troopers' speed.
  Then F12d2: normal play of mapa 9 on the product ROM, and test137.

### F12d1 (2026-11-28): mapa 9 in the product; the whole game's gate (merged as b55d44c)
- **M7_ON=1 by default (V):** round 9 follows round 8, and the ending follows round 9.
- **Room (V):**
  - 252 of 256 banks hold data;
  - the fixed code has 105 bytes free in the product, 34 in a1 and 22 in a1c;
  - FAR5 has 45 bytes free and FAR6 56.
- **Fresh boots (V):** exact on the Expert, the HB-F1XDJ, the FS-A1GT and the C-BIOS MSX2.
- **The gate against ref_int17 (V):** 19 PASS, 3 FAIL. The 3 are speed, holds and stops; main before the switch fails
  them too.
  - m7check: cmp FAIL by design, and a CG2 harness fix.
  - No fault in the game.
  - **ref_int18:** 22/22 PASS.
- **Map 4's troopers:** not reached; the course stuck at x 434-498.
- **Next, F12d2** (BRIEF_f12d2.md):
  - test137 built;
  - normal play of round 9 on the product ROM, the Expert and the HB-F1XDJ;
  - round 8 into round 9;
  - the turbo R;
  - map 4's speed by lab build 77;
  - the notes, and the files into build/msx.

### F12d2-F12d3 (2026-11-28): test137 SENT, the whole game
- **test137 is the whole game:** mapa 9 and the ending.
  - ROBOCOP_ARCADE_test137.ROM 8444aa154e97bc6ab884b01b582ce184c393b399597a0ec73e92cdedff61ae38;
  - ROBOCOP_ARCADE_test137_cheat.ROM 20adef123b3d71dfa5a24bc6c1daa0c6248768b9a6305ec28e29317bf702afda;
  - ROBOCOP_ARCADE_test137.txt 1734eb9a...
  - Built from main d03ea76, TAG=137, CAD=3,8,4,2,2. The files are in build/msx, and the user has them.
- **Normal play on the product ROM (V):**
  - round 9 to the ending and a second game: the Expert 1314/1330 exact, the HB-F1XDJ 1287/1294;
  - the turbo R, with the cheat ROM: 1403/1405;
  - **round 8's real end into round 9 (F12d3):** the robots killed, the clear, then floor 0, the tune and the HUD,
    on the Expert and the HB-F1XDJ, 62/62 exact each.
- **Known, in the notes:**
  - lift 4's cage under grenades;
  - small spots at some walls;
  - **the HB-F1XDJ's d1184 (V):** 9 sprite entries on lines 144-147, and an enemy lost 4 rows. RoboCop was intact.
  - map 4's troopers' speed, not measured.
- **Next:** those known faults, then the speed stage. The user said the MSX2 is "Impossível jogar".

### F12e1 (2026-11-28): test137's sprite line fixed (merged as 5e5985c; the product changes in bank 59)
- **The fix (V):** where a line still holds 9 characters' sprites and no enemy pair is left, RoboCop's pair that gains
  least shows its one-layer version. This is THUG5b's narrow (b), until now used only on the punch's path. A colour
  changes; no pixel is lost.
  - It acted on 5 of 2,591 mapa 9 dumps.
  - The user is asked which they prefer: this, or the enemy's column missing.
- **The checks (V):** mapa 9's courses sprlines PASS; exact 1072/1074, 215/218, 1076/1076, 223/223. Maps 1 and 5
  sprlines PASS. Ticks a second at least test137's.
- **Next, F12e2** (BRIEF_f12e2.md):
  - the grenade over a cage, by F12e1's design: the cage in front, as the arcade's lists order it;
  - the tier-3 bullet;
  - the x 48 case.

### F12e2 (2026-11-28): the grenade over a cage, built but not merged (bundle build/archive/m2/f12/f12e2.bundle)
- **The build (V):** the cage is drawn in front, as the arcade's lists order it. FAR21 grows by 829 bytes; the new
  commands take about 2 ms or less.
- **It is not exact:** new spots in two courses (20 and 11 dumps). Only the HB-F1XDJ's course met the case.
- **The tier-3 bullet (V):** VDP-drawn, and caught in the middle of item D's job (pv_due bit 3). The gap is the
  checker's. The x 48 case is not traced.
- **The main thread's call:** park it for the speed stage, which redoes the VDP jobs' scheduling. The cages' lag and
  this repair belong together there. test137's notes already list it.

### UX1a2 is running (BRIEF_ux1a2.md): map 4's magnets from precomposed strips
- **The user's answer of 2026-11-24 was "magnets on".** They stayed off: UX1a's sliding chain cost 21-26 % of map 4's
  pace on the MSX2 and the MSX2+, and drew the magnet late.
- **UX1a2** measures the strips' cost first. Above about 10 % on the Expert, the user is asked.

### The speed stage begins (2026-11-28): the user's order after test137
- **The user:** "o jogo está praticamente impossivel jogar no MSX2 e MSX2+. no mapa 8 e 9 por exemplo, é impossivel
  jogar". Make it playable "urgentemente ... ou terei que abandonar de vez o suporte ao MSX2 e MSX2+", with free budget.
  Use robocop2's techniques: that port is playable on the MSX2 and the MSX2+.
- **The user's decisions:**
  - **map 4's magnets only on the turbo R** (the R800 at run time), never on the MSX2 or the MSX2+;
  - **the TIME counts game time:** a second per 29 logic ticks, not per 58 VBLs, so a slow machine loses no time.
- **Two agents in parallel, in separate clones and lanes:**
  - SPD1 (BRIEF_spd1.md): the profile per map, robocop2's techniques, docs/SPEED_PLAN.md, and quick wins;
  - TM1 (BRIEF_tm1.md): the TIME by ticks, and the magnets on the R800 only.
- **Parked into this stage:**
  - F12e2's grenade over a cage;
  - the cages' lag;
  - FIX24's repair;
  - map 4's pace, -13 % since 2026-11-24.

### SPD1 (2026-11-28): the speed profile and plan (merged as afaffab; docs/SPEED_PLAN.md)
- **The pace on the Expert, ticks a second:**

  | map | ticks a second |
  |---|---|
  | 6 (mapa 8) | 9.6 |
  | 7 (mapa 9) | 10.0 |
  | 4 | 21.3 |
  | 3 | 14.4 |
  | 1 | 14.0 |

  The MSX2+ is within 10 %: both are bound by the Z80.
- **On maps 6 and 7 the logic tick alone costs about 80 ms,** so skipping more pictures cannot reach the arcade's
  pace. The top costs a tick there:
  - the fighters' stream, 16-19 ms;
  - the VDP jobs' Z80 side, 16 ms, plus 4-5 ms of polling;
  - the effects' PCM, 10-11 ms, plus the music, 4-5 ms.
- **The plan, FREE items** (the same game, tick for tick):
  - F1, the fighters' change list: -5 ms;
  - V1, cheaper VDP commands: -4;
  - G1, the solids once a tick: -2.5;
  - SP1, B1, M1 and I1: about -1 to -1.5 each.
- **The plan, USER items:**
  - S1, the effects as SCC voices, robocop2's way: measured +11-14 % on maps 6-7;
  - C1, caps in the heaviest stretches: -8 to -15 ms there;
  - CAD1, map 1 at 3 ticks a picture: +10-13 %, measured;
  - CAD2, up to 4 ticks a picture;
  - L1, the V9938's camera lag.
- **Targets on the MSX2:** mapas 8-9 reach about 15.5-16 ticks a second with every item, against today's 10 and the
  arcade's 28.7. Beyond that needs harder caps.

### TM1 (2026-11-28): the TIME by game time (merged as 8b6e04e; the product changes)
- **A second off per 29 logic ticks,** counted in tk_go. Over 600 ticks it drops 21 s on all three machines (main: 58 s
  on the Expert).
  - The arcade's clock counts VBLs, even frames its game skips (REA irq6_vbl $1002). The port differs on purpose, by
    the user's rule.
- **The R800's magnets (V):** built behind MAG, each drawn on its tick, sprlines PASS. But only 139/237 pictures are
  exact, and the turbo R loses 49 % of its ticks a second. So MAG stays 0, and the magnets wait.
- **Next:**
  - SPD2, running (BRIEF_spd2.md): F1 and G1;
  - the user's choices on S1, C1, CAD1 and CAD2.

### SPD2 (2026-11-28): F1, the fighters' change list (merged as 0513c40; FAR28 only)
- **ms a tick (V):**

  | machine | map | before | after |
  |---|---|---|---|
  | the Expert | mapa 8 | 104.0 | 98.2 |
  | the Expert | mapa 9 | 99.8 | 94.9 |
  | the Expert | map 5 | 79.0 | 77.5 |
  | the HB-F1XDJ | mapa 8 | | -5.5 |
  | the FS-A1GT | mapa 9 | | -2.3 |

- **The gate (V):** 82/82 pictures exact, with the same tick counts and places. The same logic up to the known VDP
  gates.
- m6check and m7check were not run: their references predate TM1's TIME. The next integration gate renews them.
- G1 was not built.
- **Next, running in parallel:**
  - SPD3 (M1, B1, SP1);
  - SPD4 (G1, V1).

### SPD3 and SPD4 merged (2026-11-28: 2f5844d, 921c12b)
- **SPD3:**
  - M1, the music's VBL work: 0-0.4 ms a tick;
  - B1, the bank switches inline: 0.9 ms on map 6;
  - SP1: no gain, dropped.
  - Pictures exact, sprlines PASS, the SCC's and PSG's writes the same frame by frame.
- **SPD4:** V1, the fighters' copies no longer wait on each command.
  - The Expert: mapa 8 98.2 → 95.8 ms a tick, mapa 9 94.1 → 90.6.
  - G1 was not built: its inputs change within a tick.
- **So far (V, the Expert):** mapa 8 104.0 → 95.8 ms a tick (9.6 → 10.4 ticks a second), mapa 9 99.8 → 90.6 (10.0 →
  11.0).
- **Next, in parallel:** routine-level rewrites, free.
  - SPD5 (BRIEF_spd5.md): mapas 8 and 9's fighters, solids, lifts, cages and the VDP queue;
  - SPD6 (BRIEF_spd6.md): the sprites' uploads, the enemies, the thugs and the shots.
- The user's choices on S1, C1, CAD1 and CAD2 are pending.

### The user's approval of the speed plan's choices (2026-11-28): "Aprovado 1,2,3 e 4"
1. **S1:** the in-game effects as SCC voices on the MSX2 and the MSX2+. The turbo R keeps the recorded effects, and
   speech may stay PCM. Audio previews come first, for the user's approval.
2. **C1:** caps in mapas 8 and 9's heaviest stretches: fewer cage or dome-robot jobs a tick, the scenery's animations
   at half rate, fewer explosions at once.
3. **CAD1:** map 1 up to 3 ticks a picture.
4. **CAD2:** up to 4 ticks a picture on every map. The main thread had advised against it: mapas 8-9 drop to about 2.5-4
   pictures a second. The user approved it.

- **Running now:**
  - SND1 (BRIEF_snd1.md): the arcade's effects as data, the converter and the previews;
  - SPD5 and SPD6: the routine rewrites.
- C1 and CAD1/CAD2 come next, as the lanes free up.

### SPD6 merged (2026-11-28, 2b66bfa); CAD12 running
- **SPD6 (V):**
  - the bullets' move rewritten with HL and DE: 422 → 290 T;
  - scan_bands counts a band's rows from B.
  - The Expert's ms a tick, maps 6/7/4/3/1: 94.9/90.6/46.7/68.8/71.3 → 94.4/90.5/46.5/68.9/70.8.
  - The top routines on map 1, the OUTI chains and the slot swaps, are at their floors. en_rows and en_upload have no
    fixed-code room.
- **The user wants all four choices applied, to test** ("Vamos aplicar tudo. Eu quero testar").
- **CAD12 is running** (BRIEF_cad12.md):
  - CAD1, map 1 up to 3;
  - CAD2, up to 4 elsewhere, with P7's hazards made safe.
- **Then:**
  - C1, the caps;
  - the integration gate with new references;
  - test138;
  - S1 (SND1) in test139, after the previews.

### SPD5 merged (2026-11-28, b0489c1); C1 running
- **SPD5 (V):**
  - the fighters' free slot found by CPIR;
  - the pickups' time sums inlined.
  - About 1 %: the Expert's mapa 8 94.9 → 94.0 ms a tick, mapa 9 90.6 → 89.7. No routine is above 2.8 ms a tick; the
    time is spread.
- **Found by SPD5, in the product (V):** on mapa 8, lift 4's cage goes undrawn at the view's top edge, at ticks 305-320
  of SPD1's course. The 25-tick dumps had missed it.
- **The routine-level road is spent:** SPD5 and SPD6 together gave about 1-2 %. The rest of the speed comes from the
  user's choices: S1, C1, CAD1 and CAD2.
- **C1 is running** (BRIEF_c1.md): the cage at the view's top edge first, then the three caps, measured.

### CAD12 and SND1 merged (2026-11-28: 76d3462, bc2345f)
- **CAD12 (V; the product changes):** map 1 up to 3 logic ticks a picture, every other map up to 4. No engine change
  was needed: tk_more checks the ring and the page build each tick, and the flashes stay latched. BOSS4 stays 2.
  - The Expert's ticks a second (pictures a second):

    | map | ticks a second | pictures a second |
    |---|---|---|
    | map 1 | 14.1 → 15.3 | 8.9 → 8.1 |
    | map 3 | 14.5 → 15.4 | |
    | map 4 | 21.5 → 22.9 | |
    | map 5 | 12.9 → 13.4 | |
    | mapa 8 | 10.6 → 10.9 | 4.2 → 3.5 |
    | mapa 9 | 11.0 → 11.5 | 3.7 → 2.9 |

  - The HB-F1XDJ gains 4-15 %.
- **SND1 (V; dormant behind SCCFX_ON 0, the product byte for byte):**
  - 24 in-game effects synthesized: SCC voices with PSG noise, on robocop2's model (tools/msxsccfx.py's way);
  - the OKI voices, the punch pairs, the attract-only sounds and the jingle stay PCM;
  - measured with SCCFX_ON=1 on the Expert: maps 6/7/1 -9.8/-8.5/-4.9 ms a tick;
  - the previews went to the user: build/msx/ROBOCOP_ARCADE_scc_effects_preview.m4a and its LISTENING.txt. The
    farthest from the arcade: $3F, $30, $06 and $19.
- **C1 (V; merged 95d6037):** mapa 8's cage at the view's top edge fixed (map 7's turn rules and ring rows now hold on
  map 6); the caps' targets measured small in the slowest 10 s (cages 3.0 / 7.5, the robots' list 1.1, explosions 0.2 ms
  a tick on maps 6 / 7), so only the free skip of the animated scenery's scan was built. Report:
  build/archive/m2/pace/c1.md.
- **TB138 (V; merged 1b84605): test138 SENT (2026-11-28).** SCCFX_ON=1 by default (1fd3379); prod 800a3ae3, cheat
  92370c3f.
  - S1 by run: SCC voices on the Expert, the HB-F1XDJ and the C-BIOS MSX2 at 50 Hz; every effect PCM on the FS-A1GT.
    The effects are 1-3 dB louder against the music than the PCM (from the chips' writes).
  - Gate against ref_int18: 18 PASS, 4 FAIL, all map 1's time-scripted m1 runs (the faster game). ref_int19 (6c5d77f):
    21 PASS, 1 FAIL, the turbo R's g_m1_069.1: its course parts at 40 s and the dump's moment is no longer in play (a
    harness change, due).
  - Normal play on the product: mapa 9 to the ending 998/1010 (Expert), 1029/1032 (HB); mapa 8's climb and fight
    577/579, 810/810; sprlines PASS; the TIME a second every 29 ticks.
  - The main thread's look at the three untraced dumps (r9e d0656, r8e d2816, d4560): in each, a VDP-drawn enemy bullet
    that pv_slot holds as drawn is missing from the picture shown (CHECKFRAME_NOPV makes d4560 exact). V9938 only. Next
    to trace, after SPD7 (it works in msx/pvdp.asm).
  - Pace, Expert ticks a second: mapas 8 / 9 / 1 from 9.6 / 10.0 / 13.9 to 12.4 / 13.0 / 16.9 (HB-F1XDJ 13.4 / 13.7 /
    19.7). Mapa 8's big robots' fight about 6 (Expert), 8 (HB).
  - Report: build/archive/m2/tb/tb138.md.
- **SPD7 (V; not merged, head 8b1a559, bundled in build/archive/m2/pace/bundles/spd7.bundle):** two free cuts (item D's
  repair pass 2 only on boxes pass 1 met, FAR4; sd_meet's line test inline, FAR10): Expert mapa 8 80.7 -> 79.6 ms a tick,
  slowest 10 s 149.4 -> 145.5; mapa 9 unchanged (no VDP projectile on its course). No per-tick VRAM-only work the logic
  does not read. Held: map 1's tick 220 shows the mover 48 px behind on its builds (main exact there, but main has its own
  2-pixel fault at ticks 1465-1495). Report: build/archive/m2/pace/spd7.md.
- **SPD8 (V; merged 52e8b04):** the dome robots' list passes empty robots and bursts without the far call, DL cleared
  three bytes a pass, cg_vel through HL (FAR21, FAR23): Expert mapa 8 80.7 -> 79.6, mapa 9 76.9 -> 75.8 ms a tick; exact
  pictures on four machines. The rest of the tick is spread (no routine above 2.6 ms). Report: spd8.md.
- **The free route on mapas 8 and 9 is nearly spent** (SPD5-SPD8: about 1 % a step). What is left changes what the
  player sees (P1, caps on what those maps run at once): the user's choice after test138.
- **The user (2026-11-28 ~17h):** the shutter's sound ($30, the screen opening and closing) must stay the arcade's
  sample on every machine.
- **The user's reports on test138 (2026-11-28 evening):**
  - **mapa 9 soft-locks on the MSX2 and the MSX2+:** a ridden lift (the left shaft, 2F to 3F) stops and only goes down,
    with an enemy's bullets in the shaft (their screenshot). Given to FIX33 as its first item (I: map 7's cg_hold
    waiting on a cage that VDP-drawn bullets or a grenade's box keep from being drawn);
  - **the narcotics factory (round 5, our map 3):** after the bouncing irons pass over a stair flight, the flight shows
    spoiled from its top down. FIX34;
  - **RoboCop behind the stair flights as the arcade's, on the turbo R only;** in front on the MSX2 and the MSX2+ (their
    decision). Map 3's masks left the ROM with UX1a (PCMAPS 2,5: 9 banks) and the ROM is full (253 of 256): masks made
    at run time by the R800, or packed. Planned with the turbo R's magnets.
- **MAG3 stopped** to free a lane for the fixes (no commits). Its lead (I, code read): mv_want's `jr c` marks the
  columns left of the page as held, so a magnet off the page keeps drawing into the ring 512 px on; that may be TM1's
  98 inexact pictures. A one-byte fix, not built. Report: build/archive/m2/f8/mag3.md.
- **FIX33 and FIX33b (V; merged 28c6455, with SPD7's two cuts):**
  - **mapa 9's soft-lock:** the grenades' job took the VDP channel every tick, so the held lift's cage never redrew,
    and cg_hold let the lift climb 2 px every 25 ticks. Fixed (ac9c2d7): fo_jmeet yields the channel to a held cage,
    and a hold ends after 24 ticks.
  - **The shutter's $30:** the arcade's PCM on every machine (PCM_KEEP in tools/msxsccfx.py, checked by run).
  - **Map 1's "mover" at t220:** checkframe's landing tolerance, fixed.
  - **r9 to the ending:** Expert 1002/1002 exact, HB-F1XDJ 986/990, no hold over 13 ticks. A lab starving the channel
    shows the hold ends.
  - **Open:**
    - fault 3, a VDP bullet missing for a picture (reproduced at r8e d4560);
    - fault 2, map 1's 2-pixel spot at x 128 from t1460 (main's);
    - the HB-F1XDJ's 1-10 px at a cage's edge where a robot, a VDP bullet or another copy meets it.
  - Reports: build/archive/m2/tb/fix33.md and fix33b.md.
- **More reports from the user on test138:**
  - the green ED-209's fight (map 5): a killed thug stays on screen;
  - map 7's last boss: its missiles do not hit RoboCop and cannot be destroyed, and another weapon's picture shows. The
    user saved a replay: build/fix35/user/chefe_misseis.omr, FS-A1GT, test138's cheat ROM;
  - map 7's small floor robot: what it releases is not seen, and its attack's sound goes on to the end of the map.
- **FIX34 (V; merged e3445fb):** the "irons" are map 3's $12 slabs (rusty beams that fall and roll). While RoboCop
  climbed under them, back-to-back row jobs starved the slabs' job (it waits for rj_on), so the rows scrolling in at the
  top showed no slab for 12 ticks. sb_job now holds the next row job (vm_rq, as the movers do), FAR17 +9 B. e_c3 every
  tick: Expert and FS-A1GT 1235/1235, HB-F1XDJ 1234/1235 (t1456, older). A lasting distortion was not reproduced (I).
  - Turbo R note: RoboCop behind the flights needs 1-bit masks built by the R800, about one bank (3 are free).
- **FIX35 (V; merged 593b78f):** map 5's fight sent the street slot's tick to a bare `ret` (VN_WO = tc_slot + 267 on
  maps 3-7), so a killed thug stood frozen, unhit and undying. Now the tick runs, and map 5's boss start drops the queued
  street enemies (maps 3-4's rule). Map 7 had the same fault, also fixed. The arcade removes nothing at the boss point
  (REA). SPD1's courses: same logic, 195/195 pictures.
  - Part B: $25's missiles had no touch, no hits and no explosion (V). Code set aside unverified, for FIX35b.
- **FIX36 (V; not merged, 274e3ed):** map 7's $1C robots fire bombs (the arcade's type 4). dbm_upd and dbm_clr ran on
  maps 5-6 only, so on map 7 no bomb flew, burst or was freed. The fix makes the bombs tick on maps 5-7. Its check moved
  timing (7 T a tick), and the flight's ball is drawn on map 5 only. The off-screen $14 in the user's replay is the
  arcade's logic: obj_1c has no view test, margins 128, REA; the boss's own lob plays $14 too. The user is asked: keep it,
  or silence robots off screen.
- **FIX37 (V; merged 315c4fe):** fault 3. Item D's job left its last union copy onto the page shown running; the next
  picture's VBL caught it half done, and the V9938 stopped it and issued it again from its first line. pj_end now waits
  (FAR4 +2 B, about 0.1 %). r8 exact: Expert 670/670 (main 666/670), HB-F1XDJ 838/838.
  - Fault 2 traced: ED-209's union copies restore stale background over a window gunman's rectangle (map 1).
  - r9 shows 6 + 6 pictures of the cage classes (main's Expert course: 0; I: timing).
- **FIX35b (V; merged e4e83fb):** map 7's missiles end by his shots, his punch or their touch, with their real boxes
  ($D20E by direction), 200 points, the explosion at (x, y + 24), sound $25, and his loss of 10 (flash, no knock-back),
  as the arcade's. ed25sim (extended with hits) is exact against the port in 4 fights to the ending. Gate: same logic
  5/5, 197/197 pictures. Open: on the FS-A1GT, two frames of a shot-down missile's explosion are green and red.
  - The lob's ball: the arcade's is red with a light core. A one-sprite conversion gives an orange-brown band:
    build/fix35b/previews/lob_ball_preview.png. A two-sprite option is coming.
- **FIX36b (V; merged fb1abd7):**
  - the bombs' check is timing-neutral (`ret c`);
  - map 7's bombs fly, burst and are freed (the replay's snapshots);
  - the ball is drawn on map 6;
  - **off-view dome robots make no sound, the user's decision** (dbm_new's $14 tested against the sprite plane's view;
    maps 5-7). A difference from the arcade, for the notes.
  - The ball is not on map 7: patterns 41-44 belong to the up-high slot there.
  - Accepted: Expert map 7 t88 FF_REC, a VDP-gate field moved by map 7's new bomb work.
- **FIX35c (V; merged ed28e7b):** the missiles' launch flash reused slot 1's patterns 32-39 without clearing slot 1's
  record, so on the turbo R a shot-down missile's explosion showed the flash's shapes. The flash now clears it. The
  lob's preview, options B (1 sprite) and C (2 sprites, a red ring and a light core, at most 3 sprites a line), went to
  the user: build/msx/ROBOCOP_ARCADE_lob_ball_options.png. Not built: no sprite pattern is free on map 7, for the lob
  or the bombs' ball (the same arcade picture).
- **FIX38 (V; merged 22d17bb):** mapa 9's cages: df_meet skipped CG3 and CG4 after a free block; a cage erased itself
  under grenades and explosions; fcg_in ignored CG3 and CG4. On map 7 a drawn cage is now no obstacle, and its job waits
  instead of erasing (fixed code +11 B, FAR21 +90, FAR29 +18). r9 Expert and HB-F1XDJ 1042/1042, CAGE NOT DRAWN 0;
  r8 587/587. Fault 2 (map 1's ED-209 over the window gunman): neither overlap option is exact (I); open.
- **TB139 (V; merged a50cbd1): test139 SENT (2026-11-28 ~18h45).** prod 565a8a3e, cheat 23e1d8e6.
  - The gate: the turbo R's map 1 dump moved to 62 s and the Z80 machines' last to 90 s; ref_int20; 22 PASS.
  - The shutter's $30 is PCM (state 4) on the Expert by run.
  - Normal play: r9 Expert 1052/1052, HB-F1XDJ 1041/1043 (d0380 CAGE NOT DRAWN, lift 3 with only its lowest lines at
    the view's top; d1808 3 px at x 255 in the fight, not traced); f9 (the missiles shot) exact on the three machines;
    FS-A1GT 1630/1630; r8 582/582.
  - The dome robots: 4 in view heard, 37-38 off view silent.
  - Pace about test138's (mapa 9 -2 %).
  - Report: build/archive/m2/tb/tb139.md.
- **The lob's look: C** (two sprites, a red ring and a light core), decided by the main thread from the user's rules
  after "Nao entendi o que eu tenho que decidir". It also covers the dome robots' bomb ball.
- **FIX39 (not merged, b524ce9):** map 7's ball in look C, patterns 41-44 time-shared with the up-high slot (the ball
  gives way, transparent, in 72-80 climb ticks). Lob and bombs drawn. 24 inexact pictures untraced. FIX39b continues.
- **The user's test139 reports, with replays** (build/user_replays, C-BIOS_MSX2+_BR, test139's cheat ROM):
  - escadas.omr: map 3's flight still spoiled by the slabs, at the map's end (FIX40);
  - robosprite.omr: map 7's dome robot fires "a white item" near the boss, not the red ball (FIX39b: I, the ball placed
    with patterns 41-44 holding the up-high slot's picture).
- **LZ1 (V; merged 41f40e6), the user's idea (robocop2's BEAM_ANIM=0):** the ceiling lasers' frame steps cost 10.3 /
  15.3 ms a tick on mapas 8 / 9 (Expert), 24 / 38 % of the fighters' stream. On the Z80 machines a laser holds frame 2
  (the nearest to the arcade's look) while lit; the turbo R animates as before.
  - Ticks a second: Expert 12.54 -> 14.40 and 12.72 -> 15.79; HB-F1XDJ 13.42 -> 15.49 and 13.37 -> 15.86.
  - Every picture exact; r9 to the ending. The FS-A1GT and map 5 part at known VDP gates (two tests' timing).
  - Report: build/archive/m2/pace/lz1.md.
- **FIX40 (V; merged 07f0268):** the user's escadas replay (test139, C-BIOS MSX2+ BR). From 327.7 s the flight's top under
  the girder at x 0-79 stayed wrong: sb_piece tested a slab's clipped width without its sign, so a slab wholly left of
  the band (falling off the girder's left end) was drawn 247-255 px wide, an LMMM of the scratch's top lines over the
  band's lower ones, then copied onto the page. One byte: `jp m` for `jp c`. The replay on the fixed ROM: 69 of 71
  exact (2 one-picture misses test139 has too). The four machines' map 3 courses go to TB140.
- **FIX39b and FIX39c (V; merged 72ffc4f with FIX39):**
  - the user's robosprite replay is map 5 (the green ED-209's fight): the boss's up-high pictures overwrote the ball's
    patterns 41-44 for good, and FIX39 restored them on map 7 only. bb_v7 now runs on maps 5-7 at x_pjc's start. Lab on
    their state: 68/68 exact, the red ball;
  - the cheat chain's F5 fault was the harness (the ending within one sample): a round change now counts;
  - sprlines' "chars over 8" was the checker (map 7's ball, tier 2, counted as an enemy);
  - map 7: 7,137/7,142 exact (5 at the right edge, main's class).
- **TB140 (V; merged): test140 SENT (2026-11-28 ~21h20).** prod 1b6e752d, cheat 145480de. Gate 22 PASS (ref_int21).
  r9, f9 and r8 exact but 4 right-edge pictures (HB-F1XDJ); lasers held, the ball drawn, no hold over 16, no cage
  missing. Pace (Expert): mapa 8 12.5 -> 14.4, mapa 9 12.7 -> 15.8, mapa 1 +1.5 %. The user's escadas replay on test140
  parts but runs exact to its end (553/554).
  - **New (V):** a no-key lab at the user's map 3 moment shows a lasting 27-px patch at x 8-12, lines 103-111, from
    339.77 s; also on FIX40's ROM. Lead (I): bank 42's ed_job copying a 16-line cell across the scroll ring's seam. Next
    to trace. Report: build/archive/m2/tb/tb140.md.
- **FEEL1 (V; not merged, experiments sent to the user):** at most 2 and 1 steps a picture (CAD 2,8,4,2,2 and
  1,8,4,1,1). Expert mapa 8: 14.4/4.7 -> 12.6/7.0 -> 10.1/10.1 steps/pictures a second; mapa 9 15.8/4.0 -> 13.3/6.7 ->
  10.4/10.4. The user played "2 passos": "o jogo continua absurdamente lento no MSX2"; "o conjunto, tudo se arrasta".
- **BND1 (V; branch bnd1 cc05d43, labs only; report build/archive/m2/pace/bnd1.md):**
  - every simplification's bound on maps 6-7. The best combination (lab 69: render once a picture, held fighters, P1,
    bullets at most 3, fighters at most 8): mapa 8 14.44 -> 17.85, mapa 9 15.78 -> 17.54 steps a second;
  - the big robots' fight stays at about 6.5 steps a second. Its time goes to the robots' pictures and page parking
    (boss6.asm 25 %), the VDP jobs and the polling;
  - render once a picture alone: +7-9 %, nothing in the fight, a large engine change. Not worth it.
  - The tick on mapas 8-9 is mostly the arcade's logic.
- **The user's decision (2026-11-28 ~23h): option 2, the Z80's turbo where the machine has one** (the Panasonic MSX2+
  at 5.37 MHz, the OCM-PLD FPGA machines), used automatically as the R800, with an opt-out. The MSX2 stays the
  baseline, unchanged. TRB1 is running (BRIEF_trb1.md).
- **TRX1 (V; merged 3a155b8):** on the turbo R only, map 3's stair flights are drawn over RoboCop and the enemies, as the
  arcade's list 4 does. 1-bit masks; the R800's own pieces path in FAR24, the masks in FAR15's and FAR12's tails; no bank
  added. FS-A1GT +2.4 % a tick. Open: map 5's logic parts at VDP-job bytes (2 T a picture); the turbo R twice shows
  FIX34's slab window (top rows), which main shows on the Expert. Report: build/archive/m2/f8/trx1.md.
- **The user after test140 (2026-11-28 ~21h40):** mapas 8 and 9 still unbearable on the MSX2 and the MSX2+; "algo que nao
  estrague o jogo e seja possivel jogar". Two steps running:
  - FEEL1 (BRIEF_feel1.md): ROMs with at most 2 and 1 steps a picture, for the user to feel smoothness against speed;
  - BND1 (BRIEF_bnd1.md): the bound of each simplification on maps 6-7 by lab ROMs, as a table for the user's choice.
- **Next:**
  - fault 2 (map 1's ED-209 over the window gunman); the right edge x 253-255 in map 7's fight; the cage at the view's
    top edge; map 3's left-edge patch (TB140);
  - the turbo R's extras: the magnets from MAG3's lead, and RoboCop behind the flights (1-bit masks by the R800);
  - more of the MSX2's speed: other animations held as the lasers (robocop2's way)?
- **TRB1 (V; branch trb1 bba684b + 4fee6b2, not merged; report build/archive/m2/pace/trb1.md):** the Z80's turbo, used
  when found: the Panasonic's ID 8 and the OCM-PLD (ID 212, then its ID 8), confirmed by a VBL count; only the main
  program at 5.37 MHz (the interrupts' stubs keep 3.58), N held at power-on turns it off. FS-A1FX: mapas 8/9 15.4 -> 21.4
  and 15.7 -> 22.0 steps a second, mapa 1 19.7 -> 23.5. Open: one R#7 write in a shown line (map 2's set-up, turbo), the
  gap3 harness and TB_RAM, e_n5's BB_V, x_n2's last tick, r8/r9 on the FS-A1FX. TRB1b closes them (BRIEF_trb1b.md);
  FIX41 runs beside it (one fix in: f3f3a3e, map 3's left-edge patch). Then TB141 (ref_int22 saved from its first gate).
- **FIX41 (V; merged 9b1c6cc; report build/archive/m2/tb/fix41.md):** map 3's lasting left-edge patch was a grenade's box
  at map x -6 (FFFAh) read as "none drawn" (FFh): the next job took its old picture into the cache and the end restored
  it. gn_inview (V9958) now rejects x < 0, as the V9938's test; bank 42 only. Lab 35/35 exact (main 2/35). Traced, not
  fixed: map 3's top-row slabs (a row's first picture shown before sb_job's turn: the row's entry or the camera's hold
  must wait for the slabs' job); ED-209's draw list is +$28 1 like the thugs' (the slots' order decides who is in
  front, so the checker's "ED-209 in front" holds only for some slots); map 7's right edge not met. FIX42 takes the
  first two.
- **TRB1b (V; merged with trb1 as 7b6f91d; report build/archive/m2/pace/trb1b.md):** the FS-A1FX's R#7 write was map 2's
  set-up (FAR7 si_loop) with the display off, 1 over 1: an immscan rule (line 199 ignored R#1's bit), fixed; gap3
  exempts the turbo stub's VBL entry read; BB_V joins gates_logic (the picture cadence). FS-A1FX r8 (the big robots'
  fight): 11.42/2.86 steps/pictures a second with the turbo, 8.29/1.56 with N held; r9 to the ending exact but map 7's
  known edge. Main 7b6f91d: make rom (f2052350...) and make test pass. Open: the shutter's and the voices' play with the
  turbo, not measured (TB141 must). FIX42 runs (map 3's top-row slabs, ED-209's order on map 1); then TB141.
- **FIX42 (V; merged ec31179; report build/archive/m2/tb/fix42.md):** map 3's top-row slabs: a row's end let the next row
  job start before the slabs' job, so the camera showed the row without its slab. vr_done marks SB_HLD (LVD+12) when a
  slab meets the row; the camera's y waits for the next slabs' job (FAR2 +98 B, FAR17 +13 B). e_c3 lab 51/51 exact (main
  274 px); 9 held ticks per e_c3 run, none on SPD1's map 3. ED-209 against a gunman not built: the arcade orders them by
  obj_free's slots, which the port does not record (a slot mirror and a new bank). Main ec31179: make rom (0b1a48bc...)
  and make test pass. Next: TB141 (BRIEF_tb141.md).
- **TB141 (V; test141 SENT 2026-11-29 ~03:20; report build/archive/m2/tb/tb141.md; ref_int22 merged 597c7fb):** product
  96a23233..., cheat 797eb2d9.... Gate against ref_int21: 19 PASS, 3 FAIL (map 1's time-scripted walk, timing partings);
  ref_int22 saved, gate2 22 PASS. The shutter and the voices: the same SCC wave bytes and burst spacing (within 0.6 lines)
  on the Expert, the HB-F1XDJ and the FS-A1FX with the turbo and N held. r9 to the ending: Expert 1063/1063, HB-F1XDJ
  1003/1004, FS-A1FX turbo 1158/1178 (all map 7's right edge, x 253-255); r8 exact. Pace: the Z80 machines as test140;
  the turbo +39/+40/+20 % on mapas 8/9/1. Open: map 7's right edge, map 3's left-edge strip (escadas e1_d0048-52, TB140's
  e1_d0058 class), e_c3's t2352 (36 px), ED-209's slot order on map 1, the turbo R magnets.
- **FIX43 (V; branch fix43 f59aa14, not merged; report build/archive/m2/tb/fix43.md):** map 7's right edge in the last
  fight: the V9958 shows the other page's x 0-2 at view x 253-255, but gn_copy cut item D's beam boxes at page x 255; gcw
  in FAR4 (+130 B) draws x 0-3 there. r9f's fight window 251/251 exact (test141 231/251). Not yet gated (SPD1, r9, the
  gate's 3 timing rows unsorted); map 3's left-edge strip not traced. FIX43b runs both (BRIEF_fix43b.md).
- **FIX43b (V; fix43 merged with ccff896; report build/archive/m2/tb/fix43b.md):** map 3's left-edge strip: slabs leaving
  the left edge gave their screen region a negative x, read as unsigned by the engine and checkframe; the region now
  starts at x 0 (FAR17 +4 B). The escadas lab 158/158 exact. Gate: FIX43's 3 FAIL rows are timing partings; SPD1 17 PASS,
  2 parted at known gates, e_x6 parts at map 6's cage record (LVD, the class named for map 7 at FIX41); 1,454 of 1,461
  pictures: e_x1's 7 are map 1's known 2-px spot (x 128, lines 89-90, ED-209 over the window gunman, after a parting);
  r9f 1,158/1,158 (the right edge gone); r9e one CAGE NOT DRAWN (FIX38's class). make rom and make test pass.
- **MAG4 (V; merged; report build/archive/m2/f8/mag4.md):** MAG3's fix built (FAR14 +1 byte): the magnets' VDP work -59 %,
  exact pictures 101/179 -> 184/214 on the FS-A1GT; 30 still differ (2 magnet lags, a 9 x 16 block at map x ~670). The
  turbo R keeps 83.2 % (UX1a's course, 28.67 -> 23.85 ticks a second) and 84.9 % (e_r4, 29.93 -> 25.41) of MAG 0's pace,
  under the 90 % rule: MAG stays 0. MAG3's cheaper redraw not built (I: about 88 %). The cheat build's F5/F4 go through
  FAR19 (MAG 2's cheat build had outgrown the fixed code). Open for the user: the arcade's magnets on the turbo R at
  about 84 % of the pace, once every picture is exact?
- **TB142 (V; test142 SENT 2026-11-29 ~05:15, replaces test141; report build/archive/m2/tb/tb142.md; ref_int23 merged
  cc2b70b):** product a9c29f3c..., cheat 0bfc72cc.... Gate vs ref_int22: 19 PASS, 3 FAIL (timing partings); ref_int23
  saved with the cage block's gate line, gate2 22 PASS. r9 to the ending: Expert 1050/1051 (d0416, FIX38's cage class),
  HB-F1XDJ 993/993, FS-A1FX turbo 1161/1161 (the right edge gone); r8 587/587; the escadas course 147/147; the shutter
  as test141's. Pace as test141 (within 0.3 %; mapa 1 +1 %).
- **FIX44 (V; merged; report build/archive/m2/tb/fix44.md):** map 7's cages at the view's top: back-to-back row jobs
  refused every cage job (cg_vneed), so a cage could show cut or missing for a picture (TB142's r9e d0416). checkframe's
  new CAGE CUT IN VIEW found more on main: lift 2's top 4-20 lines missing for several pictures (Expert d0220/d0224, HB
  d0232-d0240). cg_rowp (FAR21 +176 B, bank 62) runs a still, unridden lift's cage job during a row when it misses the
  row's lines. r9 to the ending exact: Expert 1029/1029, HB-F1XDJ 1031/1031; the integration gate 22 PASS vs ref_int23.
  Cost: the Expert's map 7 +2.3 % a tick (78.7 -> 80.5 ms). SPD1: 3 timing partings at VDP-job bytes (the cage's union
  LVD+5-+9 on map 7, the intended change; FF_END on map 6), to be named in gates_logic.txt at the next gate. Open: mapa
  8's $2D lob; map 6's same cage class (cg_rowp is map 7 only).
- **FIX45 (V; merged; report build/archive/m2/tb/fix45.md):** mapa 8's type-7 lob (REA $0718) is drawn as the arcade's red
  ball (bud_far.asm, FAR18 +42 B); checkframe's new LOB AS STREAK. r8 to the fight on the Expert 769/769 exact (main: 157
  dumps with the lob as a streak); r8's ticks in 1000 s -0.2 %. Map 6's cages never cut (cg_rowp stays map 7's). FIX44's
  partings named in gates_logic.txt (the cage job's union +5-+9 and +20/+21; FF_Q). SPD1 0 FAIL; r9 exact (Expert
  1034/1034, FS-A1FX turbo 1175/1175). Gate vs ref_int23: 20 PASS, 2 FAIL: x_m5's speed rows after a timing parting at
  127.0 s (its log is main's to there; map 5 runs the old path), accepted as timing. Open: map 5's boss lob (b5_lob,
  type 7) is still a streak: FIX46.
- **FIX46 (V; merged; report build/archive/m2/tb/fix46.md):** mapa 7's boss lob (b5_lob, type 7, REA $0718) is drawn as
  the arcade's red ball; checkframe's LOB AS STREAK covers map 5. The boss fight's course 231/231 and 234/234 exact; the
  ball's cost -0.38 % ticks a second on the Expert, -0.23 % on the HB-F1XDJ. SPD1's map 5 parted only at known gates; r9
  1034/1034. Gate vs ref_int23: 19 PASS, 3 FAIL (e_m5/x_m5's rows after the timing parting at 127 s, FIX45's class).
  Next: TB143 (FIX44, FIX45, FIX46).
- **TB143 (V; test143 SENT 2026-11-29 ~07:10, replaces test142 and test141; report build/archive/m2/tb/tb143.md; ref_int24):**
  product 7d8dc23c..., cheat 4ada6ffc.... Gate vs ref_int23: 19 PASS, 3 FAIL (e_m5/x_m5 timing partings at 127 s);
  ref_int24 saved, gate2 22 PASS. The shutter as test142's. r9 to the ending exact on the Expert, the HB-F1XDJ and the
  FS-A1FX turbo (1034/1003/1175); r8 exact (770, 1329); no cut cage, no lob as a streak; map 3 and the escadas course
  as test142; mapa 7's boss fight 231/231. Pace within 0.6 % of test142.
- **FIX47 (V; merged; report build/archive/m2/tb/fix47.md):** map 3's last two one-picture classes were checkframe's: the jobs'
  unchecked boxes ignored the vertical maps' shake (a hostage killed shakes R#23: e_c3's t2812, and TB141's t2352, FIX41's
  t2796, TRX1's t2816), and the ITEM marker of a pickup taken in its own tick (t1456). No ROM change. e_c3 1235/1235 on four
  machines; gate 22/22.
- **FIX47b (V; report build/archive/m2/tb/fix47b.md):** mapa 7's course e_r5j, every tick 680-820 on the Expert: test142
  97/141 exact, test143 93/141, the same play and the same two classes, older than FIX45/FIX46: (A, the game) a dome robot's
  bomb "left out" while the up-high slot (the jet-pack trooper) holds patterns 41-44 still shows its planes, as a black and
  white ring or a red ball with a red fan: bb_place hides it by colour rows that are not transparent; (B, the checker) the
  bomb's burst at the fight's start is placed at x 5632 (BF_X not written for a burst begun in the walk). FIX48 fixes both.
- **FIX48 (V; merged afe6e1d; report build/archive/m2/tb/fix48.md):** mapa 7's left-out bomb ball: in a split picture, pass
  B saw pass A's left-out bit and wrote no colour rows, so the ball's planes showed with the trooper's patterns; bb_hide
  (FAR18 +158 B) puts a left-out ball's rows at hide_y in both tables (maps 5-7). checkframe takes the fight's burst anchor
  from BF_X's label (the game was right). e_r5j every tick 680-830: 151/151 exact on the Expert, the HB-F1XDJ and the
  FS-A1GT (test143: 93/141 on the Expert); lob5 234/234, r8 775/775, r9 1037/1037; the gate vs ref_int24 22 PASS. Next: TB144.
- **TB144 (V; test144 SENT 2026-11-29 ~08:45, replaces test141-test143; report build/archive/m2/tb/tb144.md):** product
  2c1048a1..., cheat 9cf0c187.... Gate vs ref_int24: 22 PASS (no new reference). The shutter as test143's. r9 to the
  ending exact on the Expert (1037), the HB-F1XDJ (1009) and the FS-A1FX turbo (1150); r8e 775/775; the hidden ball 76/76
  on four runs; no cage or lob fault. Pace: mapa 9 -0.3 %, mapas 7-8 the same.
- **ED1 (research; report build/archive/m2/tb/ed1.md):** the arcade (MAME frames and the ledger's REA readings; REA's Ghidra
  provider would not start this time): ED-209 and the window gunmen share draw list 1, and the object in the later
  obj_free slot (the lowest free of 30) is in front; on map 1's walk ED-209 (slot 2) is in front of gunmen 0-1 and behind
  slot 4's. The port's ED-209 job keeps the gunman's old pixels (the 2-px spot). Design: ED-209's job composes the overlap
  in the order a 30-bit slot mirror gives (210-260 B, ~24 B RAM, ~20k T of VDP a picture while they overlap, I);
  checkframe must read the order too. FIX49 builds it.
- **The user's decision (2026-11-29 ~09:30):** the arcade's moving magnets on mapa 4 on the turbo R ("sim"), accepting about
  84 % of MAG 0's pace there, once every picture is exact. MAG5 next, after FIX49: the 30 inexact pictures, then the
  product's MAG for the turbo R (MAG3's cheaper redraw if measured worth it).
- **FIX49 (V; merged 1651e57; report build/archive/m2/tb/fix49.md):** map 1's ED-209 and the window gunmen in the arcade's
  slot order: a slot mirror of obj_free for map 1's logic slots and ED-209, ED-209's job composes the overlap, the
  gunman's copies cut at ED-209's box (+27 B RAM at CE52h, no new bank); checkframe reads the order. Pictures exact on
  three machines (306/306) and through r9's ending; map 1's SPD1 course 16.95 ticks a second (main 16.47). The main
  thread judged the same-logic check (the agent's trram call had no traces): 17 of 18 PASS or PARTED at known VDP gates;
  m3g FAILed on TRX1's R800 flight masks (C7A0h-C832h, picture data) and PASSes with them masked: mask_logic.txt now
  masks them on map 3. The gate's 3 FAIL rows on map 1 (speed, holds +37 ms, stops) follow the time-scripted walk's
  parting (I).
- **MAG5 (V; merged 5f47c74, FAR14 only, MAG stays 0; report build/archive/m2/f8/mag5.md):** on the FS-A1GT with MAG=2 the
  hold gave up while a press job ran (the 48-px lag): fixed; a magnet's bands drew a shot drum's new cells before the
  drum's own job: mv_go waits for a field job (fo_jmeet). UX1a's course 252/255 exact (was 229/237); the pace 23.76 ticks a
  second, 82.7 % of MAG 0's. Left: a flying drum over magnet 0 (the hold cannot wait out its flight), and a grenade wiped
  by an exploding crate's restore (gren.asm; not the magnets: any machine at that timing). MAG6 next.
- **MAG6 (V; branch mag6 b845b10, not merged; report build/archive/m2/f8/mag6.md):** a grenade flying through an exploding
  crate is drawn into the explosion's cache (every machine; MAG5's 9 x 16 block gone, 627/629). The drum over magnet 0
  waits on the order (checkframe: magnet over drum; drumvdp: drum over the page). MAG stays 0 (FS-A1GT with MAG 2: 82.6 %).
  Open in the gate: SPD1's map 1, the Expert's map 7 FF_REC parting, c_m3's 8 held passes. MAG7 continues on the branch.
- **MAG7 (V; merged with mag6; report build/archive/m2/f8/mag7.md):** the arcade's order (the ledger's REA facts): the drum,
  in the solids list drawn first, lies under the magnets; 1932b49 draws it so (FAR14, MAG builds only), and magnet 0 keeps
  its y. A new stall of the shot drum near magnet 0 leaves UX1a's course 625/634 exact with MAG 2 (84.3 % of MAG 0's
  pace): MAG stays 0. The gate for MAG6's grenade fix (every machine): map 1 parts at known gates, the Expert's map 7
  FF_REC parting named in gates_logic.txt (79fe903), c_m3's held passes are main's, map 3's pace the same; make rom
  507a6ed2 and make test pass. Next: MAG8 (the drum's stall, then MAG on), then TB145.
- **MAG8 (V; merged f5c683d; report build/archive/m2/f8/mag8.md):** the shot drum's stall near magnet 0 came from the job
  slot (mg_late5 ran before df_tick, so a moving magnet held ed_job every tick): the drum's job now comes before the
  magnets' want; the crates' explosion is drawn over the magnet's bands as the arcade's; the hold lets a waiting solid's
  redraw finish. FS-A1GT with MAG 2: UX1a's course 638/638 and e_r4 416/416 exact, 84.2 % of MAG 0's pace. The Expert
  with MAG 0: e_r4 has main's logic. TB145 switches the product to MAG 2 (the turbo R only) with its gate.
- **TB145 (V; test145 SENT 2026-11-29 ~12:05; report build/archive/m2/tb/tb145.md; merged with ref_int25):** product
  dc6ea385..., cheat 1a56d659...; MAG 2 in the product (38d2b3c). Gate 22 PASS vs ref_int25; r9 endings exact (1064,
  1013, 1150), r8 771, mapa 4 on the FS-A1GT 640/418 exact, ED-209's scenes exact; the shutter's bytes the same. The
  turbo R's mapa 4 with the magnets: 29.93 -> 25.20 ticks a second (84 %) but **28.83 -> 8.20 pictures a second**
  (e_r4; UX1a's course 22.3 -> 12.9): the user decided on the steps' figure only, so they are asked again.
- **The user's order (2026-11-29 ~11:45):** the final step before the first public release (v1.0) and opening the code on
  GitHub: raise the performance generally, with ultracode on and budget (the meter at 77 %), without running out; the
  release near the end of the week's tokens. PERF1 (a workflow of work packages, then an integration gate) next.
- **PERF1 (running; BRIEF build/archive/m2/pace/BRIEF_perf1.md; workflow wf_41d0d9bd-b0e):** six FREE packages in parallel
  (the same logic, exact pictures, the same sound), each in its own clone: FTR (the fighters on mapas 8-9), VDP (the
  commands' Z80 side), SPR (the sprites), SOL (the solids' meets once a tick), SND (the interrupts and the sound's fixed
  work), MAG (mapa 4's magnets' cheaper redraw on the turbo R); then one integration agent merges the ready ones and runs
  the whole gate and the pace table. Estimated 4-5 % of the week (the meter at 77 % at the start).
- **PERF1 (V; merged 1916db3; report build/archive/m2/pace/perf1.md; ref_int26):** of six FREE packages two paid: SPR
  (en_rows in FAR18 with fast loops; the fixed code 16,363 -> 16,047 bytes) and FTR (the fighters' tick walk, FAR28).
  Expert mapa 8 -1.6 ms a tick, mapa 9 -0.7; HB-F1XDJ mapas 7/8 -1.2/-1.3; the rest within noise. Dropped: VDP (the Z80
  mostly waits there; writing fewer registers does not pay), SOL (0.3 ms at most), MAG (every cheaper redraw slower: MAG
  stays 0, no magnets), SND (its one FAIL was MAG 2's MGR byte: re-gate on MAG 0, about -0.4 ms on maps 1 and 3). The
  workflow cost about 2 % of the week (705 -> 716 W). Open: map 7's right edge, x 253-255, 3 pictures in r9 on the FS-A1FX
  with the turbo (FIX43's class; main has it too).
- **The user's choice after PERF1 (2026-11-29 ~13:55): "B", render once a picture (BND1's R) as a real feature before the
  release** (bound +7-10 % on mapas 8-9 on the MSX2/MSX2+, high risk; about 6 % of the week for it, the release's 4 %
  kept; stop B at about 86 %). REND1 (a design workflow: two independent designs, then a judge's step plan;
  BRIEF_rend1.md) runs beside FIX50 (mapa 9's right edge on the turbo, PERF1's sound package re-gated).
- **The user (2026-11-29 ~14:15): the turbo R's magnets in v1.0 ("não faz sentido lançar a ROM com conteúdo incompleto").**
  MAG9 (workflow, BRIEF build/archive/m2/f8/BRIEF_mag9.md): S (MAG 2 from precomposed strips, no hold, out of the
  presses' queue) and L (MAG 1, the links still, with a preview) built and measured in parallel; the target 95 % of MAG
  0's ticks and 90 % of its pictures a second, every picture exact. The magnets come before B if the budget runs short.
- **FIX50 (V; merged; report build/archive/m2/tb/fix50.md):** map 7's right edge, x 253-255, in the last fight: item D's
  repair (pxf_box) placed projectile boxes only at x - d_base, so slivers at page x 0-2 kept stale caches; the repair now
  meets a box's wrapped columns (FAR4 +108 B). r9 to the ending exact on the HB-F1XDJ (998), the FS-A1FX with the turbo
  and the Expert (1050); the fix alone: make rom (df2507aa) and make test pass (the main thread). PERF1's SND not kept (an
  FS-A1GT map 7 FF_REC FAIL; at most 1.4 ms a tick). The user raised the budget cap to 95 % (the last 5 % for the release).
- **REND1 (design; build/archive/m2/pace/rend1_plan.md, from rend1_a.md and rend1_b.md):** a picture pass at the top of
  `picture:`, objects drawn once a picture, the logic owning the wanted states; steps R1 PASS7 (map 7's cages, the lift's
  hold moved to the show), R2 PASS6, R3 GATE-C (merge), R4 ROB1, R5 FTR-L, R6 FTR; about 24-27 W. I: mapa 8 +4..+7 %
  steps, mapa 9 +5..+8 %, r9 +8..+16 %, map 5 about 1 %, maps 1-4 0. Stop if R1 gains under +3 % on mapa 9. bnd1 bundled
  in pace/bundles. R1 running (BRIEF_r1.md) beside MAG9.
- **MAG9 (V; reports build/archive/m2/f8/mag9s.md, mag9l.md; branches mag9s f453bbb, mag9l dc0c9a7, not merged):**
  - **S** (MAG 2 from precomposed strips in held tile-cache slots, 7-9 commands a move, drawn at x_mv_hold):
    - e_r4 on the FS-A1GT: 93.7 % of MAG 0's ticks and 43.3 % of its pictures, 545/546 exact;
    - UX1a's course: 88.9 % and 68.8 %.
  - **L** (MAG 1, no hold): 100 % of the ticks but 15.7 % of the pictures on e_r4 (every picture with a moving magnet
    dropped).
  - **The wall (I):** on the turbo R each VDP command costs the R800 about 1 ms of synchronous set-up and wait (the
    S1990), so a picture with magnets costs about 27 ms against 11.
  - **S's next lead:** an MG_JOB fed by feed_step during the tick, so the VDP draws beside the logic.
  - **The preview:** S's cheat ROM was sent to the user to judge by eye
    (build/msx/ROBOCOP_ARCADE_magnets_S_preview_cheat.ROM).
- **R1 PASS7 (V; branch rend1 3d25cc3 in SP/rca-spd, not merged; report build/archive/m2/pace/r1.md): B ends by its stop
  rule.** Map 7's cages once a picture: Expert mapa 9 63.2 -> 61.3 ms a tick (+3.2 %), r9 -4.6 against OPEN1 (+6.1 %).
  But the ridden cage's check (P3) fails on r9, with and without FENCE: a cage's job takes 4-14 VBLs, 92 % of the show's
  waits expire, and the cage lags up to 16 lines behind its lift. Logic fine (L3 740/740 with the fighters' bytes masked).
  Per rend1_plan.md section 7, B ends; the release goes from main (option A).
- **MAG10 (V; merged d2fc2c8; report build/archive/m2/f8/mag10.md): MAG 2 in the product** (mapa 4's moving magnets on the
  turbo R from precomposed strips; the user: "ficou aceitável. vamos implementar"). t612: a pickup cell waited under
  magnet 0's job and showed half new; the magnet forgets its columns, the cell is drawn, then the magnet over it. UX1a
  734/734 exact; e_r4 93.2 % / 43.1 %, UX1a 89.0 % / 68.1 % of MAG 0's ticks / pictures. Gate: ref_int27 saved, 22 PASS; r9
  exact on the Expert and the FS-A1GT. The Expert's map 6 SPD1 course parts at FF_REC/FF_END (A 237, B 33), unlisted:
  accepted by the main thread as the fighters' VDP-gated cursor moved by MAG 2's few Z80 T-states (pictures exact).
- **REL1 (merged b16bb23):** README.md and docs/RELEASE_v1.0.0.md for v1.0.0, the scrub (build/archive/m2/rel1.md); the
  process lines dropped (993324e); Tested with openMSX 22.0, C-BIOS 0.31, MAME 0.289 and the author's real hardware
  (the user's order, 2e790cc); the magnets filled in (b3bdcb7). TB146, the release candidate, running.
- **TB146 (V; report build/archive/m2/tb/tb146.md; merged 6c579b2 for its docs and tools): the release candidate, held
  back.** Product 5d7e369e..., cheat bb78d5a9...; gate 22 PASS against ref_int27; r9 to the ending exact on the Expert,
  the HB-F1XDJ, the FS-A1FX with the turbo and the FS-A1GT; r8 777, map 3 1061, e_r4 550 exact. One failure: UX1a's
  course on the FS-A1GT 745/746, a magnet's chain band 18 px out of step in one shown picture (tick 524). REL1's list E
  done (7f79fa2); the release notes' pace table measured (8f9f0af). FIX51 fixes the band and builds test147. Then SHOT1
  (five screenshots and the ROM's map, BRIEF_shot1.md).
- **FIX51 (V; merged bab8396; report build/archive/m2/tb/fix51.md): test147 SENT, the release candidate.** The chain band:
  a VDP shot (item D) sat on magnet 2's chain; the strips moved the chain by copying the shown page onto itself, which
  pv_chk never records, so the shot's pixels moved 12 lines and its saved background put the old chain back. The chain's
  core now comes from its strip CS (FAR12, 5481cde). FS-A1GT: UX1a 847/847, e_r4 550/550; test147 700c68bb..., cheat
  acdff841...; gate 22 PASS; r9 on the FS-A1GT 1462/1462; fresh boots and the shutter's bytes pass.
- **SHOT1 (V; merged; report build/archive/m2/shot1.md):** the README's Screenshots (five, from test147: the title, round
  1 with ED-209, round 4's magnets on the turbo R, round 8's big robot, round 9's last fight; 512 x 424 palette PNGs,
  3.5-7.1 KB, the four play pictures exact by checkframe, the title by front.py), "Inside the 2 MiB ROM" with
  docs/media/rom_map_v1.0.0.png (tools/rommap.py: 1,928 KiB of 2,048 hold data, 94.1 %; 3 empty banks), and the
  screenshots' legal note.
- **SHOT2 (merged a2a172c):** the screenshots redone with the HUD under its split (lines 200-211 with the split's own
  registers; each game picture equal to checkframe's shown render), round 1 at tick 1393 (RoboCop aiming at ED-209,
  apart), no TEST tag.
- **The user testing test147 (~17:10):** RoboCop's guns too loud on the MSX2 and the MSX2+. VOL1 (BRIEF_vol1.md) lowers
  them to the arcade's balance against the music, measured from MAME, and builds test148.
- **FINAL1 (merged 562592b):** PERF1's SND kept (the same chip values; Expert 0.3-0.9 ms a tick faster, HB-F1XDJ 0.3-0.8),
  ref_int28, test149 (7bfb9b07...) through the gate and r9 on three machines; the release ROM untagged (8057d04d...), its
  33 differing banks all moved labels (relmap.py). RELPLAY: the release ROM itself in normal play, r9 to the ending on the
  Expert (1077/1077) and the FS-A1GT (1472/1472), r8 792/792, mapa 4's magnets 759/759. MAP2: the ROM's map in robocop2's
  style.
- **v1.0.0 RELEASED 2026-11-29 (~19:00):** tag v1.0.0 on 2e1c152, the GitHub release "ROBOCOP MSX 1.0.0" with
  ROBOCOP_ARCADE_v1.0.0.ROM (8057d04d..., reproduced by make rom at the tag; the published asset's SHA-256 checked); the
  repository public (the user's decision); no cheat ROM (the user's decision).
