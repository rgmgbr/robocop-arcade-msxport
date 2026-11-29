# The MSX2/MSX2+ speed stage: the profile and the plan (SPD1, 2026-11-28)

The user, after test137: the game is "insuportavelmente lento" on the MSX2 and the MSX2+, mapas 8 and 9 above all; the
turbo R is fine. This is now the port's first priority. V = verified (measured or read in the code), I = inferred.

## 1. How it was measured
- **Tools** (this branch): `tools/gate/spd.tcl` samples the Z80's PC every 1 ms of emulated time over a gate run (the
  banks, the VDP's CE bit, the frame's phase: logic, picture or wait, and the logic tick's number); `tools/spdprof.py`
  splits a range of ticks by part, in ms a tick; `tools/msxprof.py` now knows FAR16-FAR29.
- **Build:** main 075ad18, TAG=93 CHEAT=1 INVULN=1 (RoboCop stays alive), the product's options otherwise (CAD 3,8,4,2).
- **Courses** (the gate's `tr` runs, random power-on RAM): mapa 8 = our map 6 (round 8) and mapa 9 = map 7 (round 9)
  on m4t's keys (walk right, shooting right and up-right by turns, from 30 s to 100 s); map 4 (m4t, round 4), mapa 5 =
  map 3 (m3t, round 5), map 1 (m1). Recorded on the Gradiente Expert (MSX2), then replayed tick by tick on the Sony
  HB-F1XDJ (MSX2+): the same inputs at every tick, the same course (V: the same tick count and the same final place on
  maps 6 and 7).
- **Not covered:** maps 2 and 5, the turbo R, the maps' bosses and ends (the courses walk 60-70 s into each map).

## 2. Where the time goes (V)

### 2.1 The pace (whole course; the slowest 10 s in brackets)
| Map (user's mapa) | Expert ms a tick | Expert ticks/s | Expert pictures/s | HB-F1XDJ ms a tick | HB-F1XDJ ticks/s |
|---|---|---|---|---|---|
| 6 (8) | 103.8 (212.9) | 9.6 (4.7) | 3.8 | 98.8 (162.3) | 10.1 (6.2) |
| 7 (9) | 100.1 (111.8) | 10.0 (8.9) | 3.4 | 96.1 (111.1) | 10.4 (9.0) |
| 4 (4) | 47.0 (52.1) | 21.3 (19.2) | 7.4 | 47.7 (50.9) | 21.0 (19.7) |
| 3 (5) | 69.5 (122.1) | 14.4 (8.2) | 5.6 | 66.3 (99.0) | 15.1 (10.1) |
| 1 (1) | 71.3 (123.5) | 14.0 (8.1) | 8.9 | 64.1 (101.8) | 15.6 (9.8) |

The arcade runs 28.7 ticks a second. The MSX2+ is only 1-10 % faster than the MSX2: both are bound by the same Z80.

### 2.2 The logic is the wall on mapas 8 and 9
The frame's phases (share of the time, and ms a tick):

| Map | logic ticks (tk_go, with their interrupts and VDP feeds) | picture (sprites, HUD, show) | wait_tick | ticks a picture |
|---|---|---|---|---|
| 6 | 77 %, 80.4 ms | 18 %, 19.1 (48 ms a picture) | 4 %, 4.3 | 2.5 |
| 7 | 83 %, 82.6 ms | 14 %, 14.1 (42 ms a picture) | 3 %, 3.4 | 3.0 |
| 4 | 69 %, 32.6 ms | 23 %, 10.8 (31 ms a picture) | 8 %, 3.6 | 2.9 |
| 3 | 60 %, 41.4 ms | 35 %, 24.2 (62 ms a picture) | 6 %, 3.9 | 2.6 |
| 1 | 42 %, 29.9 ms | 48 %, 34.1 (54 ms a picture) | 10 %, 7.3 | 1.6 (map 1 at most 2) |

- On maps 6 and 7 one logic tick alone costs about 80 ms: even with no picture at all the Z80 could run only about 12
  ticks a second. P7's cadence (up to 3 ticks a picture) already skips pictures; skipping more cannot reach the
  arcade's pace there. **Only less work a tick can.**
- On maps 1 and 3 the picture is a large share (48 % and 35 %): there more ticks a picture still pay.

### 2.3 By part, ms a tick (Expert; the HB-F1XDJ within 10 % on every row except the VDP's)
| Part | Map 6 | Map 7 | Map 4 | Map 3 | Map 1 |
|---|---|---|---|---|---|
| Interrupt: the effects' PCM (ps_refill, pcm_sync, the line events) | 11.3 | 9.8 | 5.3 | 5.5 | 8.4 |
| Interrupt: the music (mus_adv, mus_out) | 4.8 | 4.1 | 2.2 | 2.4 | 2.3 |
| Interrupt: the VBL and the split (isr_vbl, iv_vert, cmd_kick) | 4.1 | 3.7 | 1.9 | 2.6 | 2.7 |
| The VDP's queue and the objects' VDP jobs (feed_step, vdp_cmd, outi_b, cages, lifts, pump) | 15.8 | 15.9 | 5.8 | 8.6 | 12.5 |
| The Z80 polling the VDP (vdp_busy, vdp_wait) | 4.3 | 5.4 | 0.4 | 1.5 | 3.0 |
| The scroll's builders (vscroll_far, scroll, tiles) | 4.2 | 4.2 | 4.0 | 4.1 | 2.9 |
| The sprites (the budget, the uploads: en_rows, robo_rows, rs_upload, scan_bands) | 7.2 | 6.7 | 5.7 | 11.7 | 14.7 |
| The HUD | 1.1 | 1.0 | 0.9 | 1.0 | 1.6 |
| The pieces (map 2 only) | 0 | 0 | 0 | 0 | 0 |
| Bank switches and far-call stubs (map8/mapa, far4_go) | 3.5 | 3.3 | 1.9 | 1.8 | 1.0 |
| Idle (wait_tick's own loop) | 0.2 | 0.1 | 0.1 | 0.2 | 0.8 |
| Logic: the fighters' stream (FAR28 fighters.inc: ffj_walk, x_ff_tick, ff_box) | 18.7 | 16.0 | - | - | - |
| Logic: the solids (ramx x_sd_in, solids.asm, far10 sd_meet) | 12.5 | 12.4 | 8.7 | 9.1 | 2.8 |
| Logic: the enemies, bullets, lifts, thugs and the rest | 16.1 | 17.5 | 10.1 | 21.0 | 18.6 |

- **The top three costs on mapas 8 and 9:** the interrupts' sound (PCM 10-11 + music 4-5 = 14-16 ms a tick), the
  fighters' stream (16-19 ms), and the VDP jobs' Z80 side (16 ms, plus 4-5 ms of polling).
- **The VDP** is busy 8-11 % of the time on the Expert (13-23 % in the slowest windows), 5-6 % on the HB-F1XDJ. The
  Z80 waits on it 4-5 % of the time (vdp_busy, vdp_wait) and is never idle (wait_tick's own loop 0.1-0.8 ms a tick).
- **The time is spread:** the largest single routine is ffj_walk (about 7 % on maps 6 and 7); the next ones are 2-6 %.
  Free micro-changes are worth 0.5-2 % each (PACE1's lesson again).

### 2.4 The sprites' and enemies' routines, call by call (SPD6; Expert, main 3a2a505)
Calls counted by breakpoints on SPD1's courses, T-states a call from the 1 ms samples (V; build/archive/m2/pace/spd6.md).
- **Map 1:** the slots' block swap (sl_in and sl_out, 41 LDIs each way; the profile names it sl_ptr) 3.5 %, 10.4 calls a
  tick, 975 T a call; en_upload 1.9 %, 1.5, 3,589 T; en_rows 1.9 %, 1.3, 4,268 T; rs_upload 1.8 %, 0.8, 6,800 T;
  eb_update 1.5 %, 1.0, 4,328 T; robo_rows 1.3 %, 0.6, 5,921 T; scan_bands 1.1 %, 2.1, 1,486 T. **Map 3:** en_rows
  2.5 %, 1.2, 6,981 T. The uploads' bytes go through outi_b's OUTI chain (4.4 % on map 1), already the floor.
- **What stops larger free cuts (V):** the fixed code holds these routines and has about 115 bytes free in the product
  (32 in a1c), so unrolled or specialised loops do not fit there; en_upload and rs_upload read the sprite pool at A000h
  (pool_src_e, mapa), so they cannot run from a far bank; the block swap is LDI-bound, and a stack copy would need the
  interrupts off for about 540 T, where vram_ati's 148 T once showed a glitch (F4b-1).
- **Next (I):** en_rows (its record at 8000h through map8) and robo_rows as specialised loops in a far bank; the bands in
  ROM from the converters (scan_bands and band_max gone); the slots' logic through pointers instead of the block swap (a
  large rewrite of enemies.asm).

## 3. robocop2's techniques (docs/PERF2_PLAN.md there) and this port
| robocop2 | What it did | Here | What it would gain here |
|---|---|---|---|
| D2 / loop-3: several ticks a picture | up to 3 ticks a picture from 8 VBLs; level 1 at most 2 | done: P7; since CAD12 up to 4 ticks a picture, map 1 up to 3 (CAD 4,8,4,3,2); the ticks follow the VBLs a picture took (V) | done (CAD12, section 7) |
| In-game effects on SCC voices, PCM only for the title's speech | sound 2.4-4.3 % of the Z80 (V) | the effects are PCM streamed by line interrupts: 8-12 % (V) | 4.5-10 ms a tick (section 4, S1) |
| field-2, TILE-LOOKUP: the command's constant bytes once a call | HMMMs cost the Z80 three times the VDP's time | vdp_cmd writes R#32-R#46 for every command (V) | part of V1 |
| field-7: a band of pieces as one command | 3-4 fewer commands a composition | each cell its own HMMM (fighters, cages) (V) | part of V1 |
| field-1: frames trimmed to their opaque pixels | -14 to -19 % on Cain's route | to check on the cages', robots' and ED-25's pictures | small (I) |
| FC-UPLOAD: tight OUTI chains, R#14 once | -30 % a byte | done: outi_b's outi64 chains, tc_load's R#14 (PACE1) (V) | 0 |
| logic-1: skip map writes of a cell's own word | +4-10 % on tour3 | done: the fighters' walk skips a cell whose tile is the same (V) | 0 |
| logic-2: tables made at build time | +6-16 % | partly done (ff_ctab, sl_tab) (V) | small |
| spr-1/spr-4: walks bounded by the last live slot | budget micro-changes | the fighters' scan is tight (M6b5); the sprite budget is not reworked (V) | SP1 |
| scroll-1, V9938-SYNC: page builds by copies, in bursts | +5-15 % on the MSX2 | done: the V9938's page build is an HMMM band queue (band_cut, band_grow) (V) | 0 |
| D3 / LAG_X: the V9938's camera may lag | +17-18 % on the MSX2 | the V9938 holds the tick until its page is built (cam_ready38) (V) | L1, at most 1-2 ms (I) |
| Gates and measuring first | G-LOGIC, G-FIELD, G-SPEED | the gate, checkframe, tickreplay; now spd.tcl | (method) |

robocop2's modules are not lifted: its BOB composition and frame cache have no counterpart here (this port draws with
sprites and cell copies).

## 4. The plan, ranked
Gains are ms a tick on the Expert, maps 6 / 7 / 4 / 3 / 1, estimated (I) from the measured part costs of section 2.3,
unless marked measured. FREE: the same game, tick for tick and picture for picture (gate: same logic, exact pictures).
USER: the player sees or hears a difference; the user chooses, from previews or test builds.

| # | Change | Kind | Gain (6 / 7 / 4 / 3 / 1) | Cost: fidelity, RAM, ROM, risk |
|---|---|---|---|---|
| 1 | **F1: the fighters' cells by a change list.** The writers of FF_MP mark the fighter; the job walks only the marked ones (SPD2: built as that; its dry pass still runs at each try, no RAM was left for a cell cache) | FREE | **measured (SPD2)**, Expert: 5.8 / 4.9 / 0 / 0 / 0, map 5 1.5 (ticks a second 9.61 -> 10.19, 10.02 -> 10.53, map 5 12.66 -> 12.90); HB-F1XDJ map 6 5.5 (10.16 -> 10.77); FS-A1GT map 7 2.3 (24.65 -> 26.14) | none (pictures exact, the logic the same up to the VDP gates); RAM 49 B (BIOS BUF and KBUF), FAR28 +94 B; maps 1-4 untouched |
| 2 | **S1: the effects as SCC voices (robocop2's way).** No PCM streaming in play: the effects' slots driven at the VBL | USER (sound) | **bound measured** (lab 61: no effect queued, the same courses replayed): 12.4 / 10.0 / 5.8 / 4.8 / 8.1; ticks a second 9.6 -> 10.9, 10.0 -> 11.1, 21.3 -> 24.3, 14.4 -> 15.5, 14.0 -> 15.8 (HB-F1XDJ maps 6-7: 10.1 -> 11.6, 10.4 -> 11.7); a VBL voice driver gives back about 1 | the arcade's sampled effects synthesized; ROM smaller; medium (previews per effect). S1b, a sample every third line: about a third of the bound (duller) |
| 3 | **V1: cheaper VDP commands.** Write only the registers that change (from R#36 or R#38), a fighter's or a cage's adjacent cells in one HMMM, no busy-wait where a job can come back later (SPD4: built as the fighters' copies overlapping their walk: each issued once the last ends, no poll after it. Not built: the registers, as HMMM and LMMM leave SY, DY and NY changed, Handbook 4b 6.7; the merged cells, as each cell's tile lies in its own cache slot) | FREE | **measured (SPD4)**, Expert: 2.4 / 3.5 / 0 / 0 / 0, map 5 0.4 (ticks a second 10.19 -> 10.44, 10.63 -> 11.04); HB-F1XDJ map 6 2.8 (10.77 -> 11.10); FS-A1GT map 7 1.3 (26.26 -> 27.17) | none (pictures exact, the logic the same up to the VDP gates); FAR28 +9 B, FAR29 -3 B, no RAM; maps 1-4 untouched |
| 4 | **C1: caps in the heaviest stretches** (mapas 8 and 9: at most N cage or dome-robot jobs a tick, the scenery animations at half rate, fewer explosions at once). **C1 measured their targets** in the slowest 10 s of SPD1's courses (Expert, maps 6 / 7, ms a tick): the cages 3.0 / 7.5, the dome robots' list 1.1 / 1.1, the explosions 0.2 / 0.1 (one at a time already, msx/boom.asm), the animated scenery none (maps 4-5 only), its scan 0.3 / 0. Built: the scan skipped (free). Not built: the cage cap (map 6's 16-line tolerance; map 7's cg_hold turns a late cage into a lift that waits: a logic change), the robots' half rate (no robot live on the courses: nothing to gain there, its look not checkable without a boss course), the explosions' (nothing at once to thin) | USER (look) | **measured (C1)**, Expert: 0.4 / 0.5 / 0 / 0 / 0 (slowest 10 s 193.1 -> 189.2, 98.2 -> 96.3); HB-F1XDJ map 6 0.0; FS-A1GT map 7 0.1 | none (the same RAM and pictures); FAR6 +7 B |
| 5 | **G1: the ground probe and the solids' meets once a tick** (x_sd_in, sd_meet: a row cache per tick) | FREE | 2.5 / 2.5 / 1.5 / 2 / 1 | none; about 30 B of RAM; medium; SPD2, SPD4: not built (a cache per tick must follow every writer of the boxes and solid states it caches: sd_meet's boxes are written by the VDP jobs between the tick's stages, x_sd_in's solid states by the logic within the tick; SPD4 measured the ceiling: far10.asm, sd_meet and pg_cell, 2.0 / 1.4 ms a tick on maps 6 / 7) |
| 6 | **SP1: the sprite budget reworked** (robocop2's spr-1/spr-4: walks to the last live slot; FULL_PORT_PLAN's ROM tables and pre-test) | FREE | 1.5 / 1.5 / 1.5 / 3 / 4; **SPD3 measured** two FAR18 micro-cuts (lines_ok unrolled when its lines are all in the window, pjc6's colour rows unrolled): 0 within noise (sprites 7.4 / 6.8 / 5.7 / 11.7 / 14.8 -> 7.3 / 6.7 / 5.7 / 11.7 / 14.8), dropped. The walks are already short (EB_N 6, NSHOTS 3); what is left is the bands' scan, the rows and the uploads: the ROM band tables need the converters | none; fixed code bytes; medium |
| 7 | **CAD1: map 1 at 3 ticks a picture** (CAD=3,8,4,3). **Done: CAD12** (section 7) | USER (robocop2's level-1 rule) | **measured** on map 1: 71.3 -> 64.9 (Expert, +10 %), 64.1 -> 56.7 (HB-F1XDJ, +13 %); pictures 8.9 -> 8.1 and 8.5 -> 7.4 a second | the walk shows 1, 2 or 3 steps a picture; none; low |
| 8 | **B1: fewer bank switches** (the hottest far-call stubs inlined or grouped by bank) | FREE | 1.2 / 1.2 / 0.7 / 0.7 / 0.4; **SPD3 measured** (fx_far, f4_keep, fk_go: mapa inline): banks 3.5 / 3.3 / 1.9 / 1.8 / 1.0 -> 3.0 / 2.9 / 1.7 / 1.7 / 0.9, the pace 0.9 / 0.2 / 0.2 / 0.4 / -0.1 ms a tick (HB-F1XDJ map 6 with M1: 98.4 -> 98.0). The other hot sites: the solids' RAM code (SPD2's) and FAR28 -> FAR29 (zj_need, the fighters') | none; fixed code +3 bytes; low |
| 9 | **M1: the music's VBL work** (mus_adv, mus_out: only what changed, never the PSG's R#13 nor the SCC's rules) | FREE | 1.5 / 1.2 / 0.7 / 0.7 / 0.7; **SPD3 measured** (mus_out walks the changed voices only, mus_adv with HL): music 4.8 / 4.1 / 2.2 / 2.4 / 2.4 -> 4.7 / 3.9 / 2.1 / 2.3 / 2.2, the pace 0.0 / 0.4 / 0.0 / 0.2 / 0.3 ms a tick: the tunes' records are short and reading them is the cost | none: every SCC and PSG register the same values in the same order each frame (fronts, 60 and 50 Hz); low |
| 10 | **CAD2: up to 4 ticks a picture** (engine: the V9958 ring's margin, P7's hazards). **Done: CAD12** (section 7): no engine change was needed | USER (look) | **measured (CAD12)**, Expert: 2.2 / 3.6 / 2.9 / 3.8 / 0, map 5 2.5 | fewer pictures (2.5-4 a second on mapas 8-9); medium |
| 11 | **I1: the interrupts' fixed work** (the PCM's 6 line events a frame, isr_vbl) | FREE | 1 / 1 / 0.5 / 0.5 / 0.5 | none; low |
| 12 | **L1: the V9938's camera may lag** (robocop2's LAG_X) | USER (look) | 1-2 on the Expert only | the camera's edge late; medium |
| 13 | **R6: routine-level rewrites in the sprites' and enemies' code** (SPD6: eb_update's move through HL and DE, 422 -> 290 T a bullet; scan_bands's rows from B, 86 -> 63 T an entry; section 2.4) | FREE | **measured (SPD6)**, Expert: 0.5 / 0.1 / 0.2 / -0.1 / 0.5 (ticks a second 10.54 -> 10.59, 14.02 -> 14.13); HB-F1XDJ map 1 0.4; FS-A1GT map 3 0 | none (pictures exact, the logic the same up to the VDP gates); fixed code -13 B, no RAM |
| 14 | **R8: the rest of mapas 8 and 9's tick** (SPD8: the dome robots' list passes empty robots and the bursts' "none drawn, none wanted" without the far call, DL cleared three bytes a pass, cg_vel through HL; section 9) | FREE | **measured (SPD8)**, Expert: 1.1 / 1.1 / 0 / 0 / 0, map 5 0 (before the logic parts 0.7 / 0.3, map 5 0.9; ticks a second 12.39 -> 12.56, 13.01 -> 13.19); HB-F1XDJ map 6 0.8; FS-A1GT map 7 0.1; C-BIOS MSX2 map 5 0.3 | none (pictures exact on four machines, the logic the same up to the VDP gates); FAR21 +2 B, FAR23 +80 B, no RAM, fixed code unchanged |
| 15 | **LZ1: the ceiling lasers' held look on the Z80 machines** (the user's idea, robocop2's BEAM_ANIM=0: a beam shows frame 2 from turning on to turning off; the turbo R animates; section 11) | USER (look; the user asked for it) | **measured (LZ1)**, Expert: 10.3 / 15.3 / 0 / 0 / 0 (ticks a second 12.54 -> 14.40, 12.72 -> 15.79; the lasers' stretches 90.7 -> 73.8 and 86.5 -> 65.1 ms a tick); HB-F1XDJ 9.9 / 11.8 (13.42 -> 15.49, 13.37 -> 15.86); FS-A1GT 0.4 / 0.0 | the beam's shimmer gone on the MSX2 and MSX2+ (the logic, the touch, the sounds the arcade's); FAR28 +38 B, no RAM, fixed code unchanged; the FS-A1GT and map 5 part at known VDP gates (not byte for byte) |

**First five in order of work:** F1, V1, G1 (free, the heaviest maps first), S1 and C1 (previews to the user now, built
once chosen).

## 5. Targets on the MSX2 (Expert), ticks a second (I)
| Map | Today (V) | The free set (F1, V1, G1, SP1, B1, M1, I1) | With the user's choices (S1, C1, CAD1/CAD2) |
|---|---|---|---|
| 6 (mapa 8) | 9.6 | 11.5 | 15.5-16 |
| 7 (mapa 9) | 10.0 | 12 | 16 |
| 4 | 21.3 | 24.5 | 28.7 (the arcade's) |
| 3 (mapa 5) | 14.4 | 16.5 | 19.5 |
| 1 | 14.0 | 16 | 21 |

- The arcade's 28.7 ticks a second stays out of reach on maps 6 and 7 with this engine on a 3.58 MHz Z80: their logic
  tick costs about 80 ms. The free set and the user's choices together take them from 35 % to about 55 % of the
  arcade's pace; anything beyond needs deeper cuts in what those maps run at once (C1 harder).
- The MSX2+ follows the MSX2 within 10 %; the turbo R is not touched by any item (each is Z80-only or neutral).

## 6. Quick wins in SPD1
None built. The profile shows no single free change worth more than about 2 % that could be built and proven exact in
this step's budget; the measured CAD1 and S1 need the user's choice. The free items above are each a step of their own,
gated as PACE1 and PACE2 were (same logic tick for tick on recorded courses, exact pictures, ticks a second before and
after).
- **Measuring:** SPD1's records (MAIN/build/spd1: e_rN_keys.txt, the courses of section 1) replayed with
  `sp_jobs play ROM MACHINE L MAPS e_r SUFFIX` (tools/gate/spd.tcl), then `tools/spdprof.py OUT STEM e_rN TAG...`.
- **Lab 61** (msx/isr.asm sfx: a bare `ret`, never shipped): no effect is queued, the bound of S1. The product ROM is
  byte for byte the same (V: SHA-256 6822720a... with and without the hook).

## 7. SPD5: the routine level on mapas 8 and 9 (2026-11-28)
- **Profile** (V: main 921c12b's code with TAG=93 CHEAT=1 INVULN=1, SPD1's courses on the Expert, a sample every 0.25 ms,
  calls counted by breakpoints over the same course). Self time, ms a tick on maps 6 / 7, and calls a tick: the effects'
  ps_refill 6.0 / 5.1 (22, 19) and bt_vbl 3.2 / 2.9; the interrupt code in RAM (PCM_ISR, ISR_RAM, ISR8_AT, SW_RAM) about
  4.2 / 3.9; ffj_walk 2.7 / 2.8 (0.8, about 12,000 T a call); x_ff_tick 2.7 / 1.8 (1); vdp_busy 2.4 / 2.4 (220, 38 T: the
  gate-shut path); the music 3.7 / 3.0; vdp_cmd with vdp_cmd_go and vdp_issue 2.2 / 2.7 (7 / 9 commands, about 1,100 T
  each: LDIR 15 and OTIR 14); isr_vbl 2.2 / 2.0; outi_b 1.6 / 1.7; map8 1.6 / 1.5 (34 calls); sd_meet 1.6 / 1.0;
  ff_box with ff_near, ff_shots, ff_punch 1.6 / 1.7; sl_ptr 1.3 / 1.3; feed_step 1.2 / 1.1; x_sd_tick 1.2 / 1.0.
- **The ramx row of 2.3 was mostly interrupts** (V): no labels file names the RAM interrupt code at CE10h-D0FFh, so
  tools/spdprof.py put its samples under ramx's last routine, x_sd_in (4.2 of its 4.4 ms a tick on map 6). x_sd_in itself
  takes about 0.2 ms (3-4 calls a tick, its row masks hold 1-4 objects). spdprof now names that code (SPD5); G1's
  x_sd_in share is that much smaller.
- **Built (FREE):** the solids' sums without sd_hlc's call (sd_st, sd_show, sd_mark, spk_time: FAR6 +8 bytes) and the
  fighters' free slot by CPIR with ff_rec inlined (FAR28 +2). Expert mapa 8 94.9 -> 94.0 ms a tick, mapa 9 90.6 -> 89.7,
  map 4 46.7 -> 46.3, map 5 76.9 -> 77.4 (after its logic parts at tick 88; 60.8 -> 60.9 before); HB-F1XDJ mapa 8
  89.3 -> 88.6; FS-A1GT mapa 9 36.8 -> 36.5. Before the logic parts at the VDP gates the courses gain 0-0.2 ms (V): the
  whole-course figures include the courses' drift after the parting (I).
- **Main's own fault found** (V): on map 6, lift 4's cage (736,1016) is not drawn while the view's top line is at
  986-1002 (main's ROM, dumps every 5 ticks: ticks 305, 315, 320; SPD5's: 319-333). The gates' dumps every 25 ticks
  missed it. It needs a step of its own (msx/cagevdp.asm at the view's top edge).
- What is left in this area is spread thin: no routine above 2.8 ms a tick; the copies' LDIR/OTIR in vdp_cmd_go
  (about 0.3 ms) and the cages' and lifts' jobs (cg_want, fcg_in, lf_ride, 0.6-1.2 ms each) are the next candidates.
## 7. CAD12: up to 4 ticks a picture, map 1 up to 3 (2026-11-28; report build/archive/m2/pace/cad12.md)
- **Built:** the default cadence CAD=4,8,4,3,2 (test137: 3,8,4,2,2). Map 4's boss fight stays at 2. No engine change:
  tk_more checks each tick after a burst's first, so the V9958 ring and the V9938's page hold a tick at a time (V).
- **Measured** (V: tools/spdprof.py, SPD1's courses and SPD2's map 5, replayed on cheat builds of main 6acfb91 with
  3,8,4,2,2 and with CAD12). Ms a tick, ticks a second, pictures a second, before -> after:

| Map (user's mapa) | Expert | HB-F1XDJ | FS-A1GT |
|---|---|---|---|
| 1 (1), at most 3 | 70.9 -> 65.2; 14.1 -> 15.3; 8.9 -> 8.1 | 64.1 -> 56.0; 15.6 -> 17.9; 8.5 -> 7.5 | - |
| 3 (5) | 68.9 -> 65.1; 14.5 -> 15.4; 5.6 -> 4.9 | 65.7 -> 59.9; 15.2 -> 16.7; 5.4 -> 4.5 | 35.0, the same (28.6; 21.7) |
| 4 (4) | 46.5 -> 43.6; 21.5 -> 22.9; 7.4 -> 6.1 | 47.3 -> 44.0; 21.2 -> 22.7; 7.1 -> 5.8 | 33.4, the same (29.9; 28.9) |
| 5 (7) | 77.4 -> 74.9; 12.9 -> 13.4; 6.0 -> 5.5 | 69.3 -> 63.3; 14.4 -> 15.8; 5.3 -> 4.5 | - |
| 6 (8) | 94.3 -> 92.1; 10.6 -> 10.9; 4.2 -> 3.5 | 89.1 -> 85.9; 11.2 -> 11.6; 4.0 -> 3.1 | 39.7 -> 37.9; 25.2 -> 26.4; 13.5 -> 12.8 |
| 7 (9) | 90.7 -> 87.1; 11.0 -> 11.5; 3.7 -> 2.9 | 87.9 -> 83.4; 11.4 -> 12.0; 3.8 -> 3.0 | 36.9 -> 35.3; 27.1 -> 28.4; 11.1 -> 10.2 |
- **The gate** (V): the logic the same up to the known VDP gates (map 3 on every tick on the three machines, map 4 on
  the FS-A1GT); 175 pictures exact, none NOT grade; sprlines PASS. Not covered: map 2, the bosses, the maps' ends.
## 8. C1: the caps measured, and map 6's cage fault (2026-11-28)
- **The cage fault (V; fixed, 2c8afea):** on map 6 the ridden lift's block was tried first at every free tick, and a
  rising lift wants a job at nearly every one: lift 4's cage, come into the view's top edge at tick 307, waited for its
  first job till tick 326 (CAGE NOT DRAWN at ticks 304-321, dumps every tick). F12c26's turn and F12c41's ring rows were
  map 7's only; they now hold on map 6 (two blocks suffice there: one shaft's outer lifts stay 305 lines apart, the ring
  holds 256). Map 6's course every 5 ticks: Expert and HB-F1XDJ 142/142 exact (main 139/142, 140/142).
- **Where the slowest 10 s go (V; Expert, 0.25 ms samples):**
  - Map 6, ticks 162-214, 193 ms a tick: the shots drawn by the VDP (msx/pvdp.asm) 21.4, with much of vdp_busy's 10.9 and
    vdp_cmd's 6.9; the fighters 18.2; sd_meet 8.2; the PCM 23. Neither C1 target is large there.
  - Map 7, ticks 124-226, 98 ms a tick: the cages 7.5 (x_cg_step 2.1, cgb_mode 1.7, fcg_in 1.2), close to its 90 average.
- **What would pay in map 6's slowest stretch (I):**
  - **P1, the user's choice:** the shots on the VDP moved every other picture while more than N are there. No shot lost,
    they step twice as far. Estimate 10-15 ms a tick in that window, about 2 on the whole course.
  - **G1, free:** sd_meet's 8.2 ms there.
## 9. SPD8: the rest of mapas 8 and 9's tick (2026-11-28; report build/archive/m2/pace/spd8.md)
- **Profile of test138's code** (V: b0c = main a71e4e0 with TAG=93 CHEAT=1 INVULN=1, SPD1's courses on the Expert, a
  sample every 0.25 ms, calls counted by breakpoints). With S1 the effects take 3.0 / 2.8 ms a tick (11.3 / 9.8 before);
  the interrupts' VBL and split 4.9 / 4.5, the music 3.6 / 3.1, the VDP jobs' Z80 side 15.5 / 14.9, the sprites 6.3 /
  5.5, the scroll 4.1 / 4.0, the banks 2.8 / 2.7. The area's top routines, maps 6 / 7, ms a tick (calls, T a call):
  vdp_busy 2.55 / 2.48 (230, 39), vdp_cmd 2.13 / 2.45 (4-7, 1,300-1,800), mus_adv 2.0 / 1.65 (one a VBL, 1,200-1,400),
  isr_vbl 1.84 / 1.70 (1,260), ISR8_AT 1.46 / 1.41, map8 with mapa 1.41 / 1.44 (110-114 calls, 44-47 T), the far-call
  stubs 1.40 / 1.25 (30-32, 150-160), outi_b 1.36 / 1.29, the slots' swap 1.29 / 1.28 (4, 1,150), mus_out 1.16 / 0.94,
  cg_want 0.93 / 1.20 (4-5.5, 780), fcg_in 1.05 / 0.94 (6.5, 530-570; called from the fighters' ff_cgm). No routine of
  the area passes 2.6 ms a tick; the cages and lifts together 6.2 / 7.5, over 15 routines.
- **Built (FREE)**, FAR21 and FAR23 only: dl_build passes a robot with nothing drawn and nothing wanted (156 T against
  383), clears DL three bytes a pass; dl_bu tells a burst's "none drawn, none wanted" in FAR23 (210 T against 520 through
  fx_far); cg_vel walks the lifts with HL (195 T against 278). Expert ms a tick over the whole courses: mapa 8 80.7 ->
  79.6, mapa 9 76.9 -> 75.8, map 5 67.1 -> 67.1 (before the logic parts: 59.5 -> 58.8, 66.0 -> 65.7, 51.8 -> 50.9).
- **Nothing VRAM-only moves to once a picture** (V from the code): the cages' jobs feed map 7's lift holds (CG_HLD, read
  by lift_far.asm) and share the VDP channel with the robots' list; the robots' records feed the fighters' job
  (rjcmeet.inc); the row builders hold the V9938's tick (cam_ready38) and already run 55-68 % in wait_tick's idle loop;
  the sprites' uploads already run once a picture.
- **What is left (I):** larger cuts here need room or rework: en_rows and the slots without the block swap (SPD6), the
  music's record format (its walk runs at nearly every VBL), map8/mapa inlined at their 5 hottest sites (+15 fixed
  bytes, about 0.3 ms a tick).

## 10. SPD7: mapas 8 and 9's slowest stretches on the MSX2, free cuts (2026-11-28; report build/archive/m2/pace/spd7.md)
- **Base (V):** main 95d6037 with SCCFX_ON=1 (test138's sound), TAG=93 CHEAT=1 INVULN=1; SPD1's courses on the Expert,
  0.25 ms samples, calls and item D's work counted by breakpoints (the drivers in MAIN/build/spd7/runs.tar.gz).
  Mapa 8 (map 6): 80.7 ms a tick over the course, 149.4 in its slowest 10 s (ticks 157-224); mapa 9 (map 7): 76.9 and
  82.8 (ticks 365-486). The SCC effects alone took mapa 8 from C1's 93.9 to 80.7.
- **Mapa 8's slowest 10 s (V):** the Z80 polling the VDP (vdp_busy) 9.6 ms a tick; sd_meet 6.4 (8.8 calls, 2,620 T);
  item D's repairs 8.2 (2.1 a tick, 4.0 ms each, none meeting a box); item D's job once a picture (0.88 a picture, 3.1
  VDP projectiles, 2.7 groups, 17 commands; its VBL waits 1.3 ms a tick); the fighters 8.6 (ffj_walk, x_ff_tick, ff_box).
  Mapa 9's slowest stretch has no projectile on the VDP: the fighters, the cages and the VDP commands, spread.
- **Built, free (V: the same commands, the same results; pictures exact but one, below):** the repair's pass 2 only on
  the boxes pass 1 met (none when none), with x tested first (FAR4 +119 B); sd_meet's line test inline (FAR10 +36 B).
  Mapa 8: 80.7 -> 79.6 ms a tick, slowest 10 s 149.4 -> 145.5 (same ticks); mapa 9 unchanged (76.9); map 5 -0.6, map 3
  -0.1; HB-F1XDJ mapa 8 74.8 -> 74.6 (slowest 103.2 -> 101.1).
- **Not merged yet:** map 1's course shows at tick 220 a mover drawn 48 px behind its object (one dump; main's run is
  exact there but has its own 2-pixel fault at ticks 1465-1495). A VDP-timing fault exposed, to be explained first.
- **What is left is not free (V, code and gates_logic.txt):** every per-tick VDP job in these stretches is read by the
  logic (the page build's cam_ready38, the fighters' FF_JOB, the cages' cg_hold, ed_job's sharing, sd_meet's st_edh);
  item D's job runs once a picture already. The rest is the user's: P1 (shots every other picture), the caps, L1.

## 11. LZ1: the ceiling lasers' held look on the MSX2 and the MSX2+ (2026-11-28; report build/archive/m2/pace/lz1.md)
- **The user's idea** (2026-11-28): the laser as one held picture on the MSX2 and the MSX2+, as robocop2's beams
  (BEAM_ANIM=0); the turbo R keeps the animation.
- **Built** (msx/fighters.inc, FAR28 +38 B): on the Z80 machines (cpu_r8 0) ff_pic's compare shows a laser's beam frames
  2-5 as LA_HOLD (frame 2), so its cells are drawn once as the beam turns on and kept till it turns off; its steps 2-12
  ask for no compare. Its logic is the arcade's: FS_FR, the cycle, the touch, the points, the sounds (V: FF_S compared).
  Frame 2 is the nearest to the arcade's look over the lit period (mean dE76 33.3; frames 5 / 4 / 3: 37.0 / 39.4 / 40.7;
  the palette as it is, colour rule A). tools/checkframe.py fails a Z80 dump whose pages show a laser in frames 3-5.
- **Measured** (V: SPD1's courses e_r6, e_r7 replayed on main's TB139 a1c and lz1's l1c), ms a tick before -> after:

| | Expert mapa 8 | Expert mapa 9 | HB-F1XDJ mapa 8 | HB-F1XDJ mapa 9 | FS-A1GT mapa 8 / 9 |
|---|---|---|---|---|---|
| whole course | 79.7 -> 69.4 | 78.6 -> 63.3 | 74.5 -> 64.6 | 74.8 -> 63.0 | 37.5 -> 37.1 / 35.0 -> 35.0 |
| ticks a second | 12.54 -> 14.40 | 12.72 -> 15.79 | 13.42 -> 15.49 | 13.37 -> 15.86 | - |
| the lasers' stretches | 90.7 -> 73.8 | 86.5 -> 65.1 | 85.6 -> 68.8 | 81.9 -> 64.9 | - |
| slowest 10 s | 139.0 -> 129.8 | 84.2 -> 63.1 | 101.0 -> 88.5 | 86.3 -> 73.2 | - |
- **Where the frame steps cost** (Expert, maps 6 / 7, ms a tick): the fighters' stream 3.3 of 13.5 / 4.3 of 11.4 (24 % /
  38 %), the VDP jobs' Z80 side 2.5 of 15.0 / 4.8 of 16.5, the polling 0.6 / 1.7, sd_meet 0.8 / 0.9, the banks 0.7 / 0.8;
  the VDP busy 13.5 % -> 12.7 % / 9.3 % -> 4.8 %.
- **The gate:** pictures exact on SPD1's courses (Expert 290/290, HB-F1XDJ 289/289, FS-A1GT 290/290) and maps 1, 3, 4, 5
  (171/171); sprlines PASS; the logic the same up to the first beam's frame step on the Z80 machines (maps 1, 3, 4 the
  same over every tick and byte for byte); the FS-A1GT (ticks 130 and 100) and map 5 (tick 168) part at known VDP gates:
  the new tests' cycles move the fighters' job against the VDP, so those dumps are not byte for byte main's. TB139's r9
  and r8 courses: lz1.md.


## 13. TRB1: the Z80's turbo where the machine has one (2026-11-29; report build/archive/m2/pace/trb1.md)
- **The user's decision** (2026-11-28): the game switches the turbo on by itself where a machine has one, as it uses the R800.
- **Built** (FAR19 msx/cold_far.asm, at the first restart after power-on): the Panasonic FS-A1WX/WSX/FX turbo (switched I/O ID 8,
  port 41h bit 0; map.grauw.nl, openMSX MSXMatsushita) and the OCM-PLD machines (ID 212 answers 2Bh; smart command 01h, then their
  own ID 8: KdL's swioports.vhd), kept only when a VBL period confirms 1.25-1.75 times the turns. Only the main program runs at
  5.37 MHz: the split's, the switch's and the effects' interrupt routines enter through stubs (TB_RAM) that set 3.58 MHz and leave
  with the turbo; the front, the bonus rounds, the set-ups and the ending run at 3.58 MHz. Not on the R800, nor with a V9938.
  **N held at power-on: no turbo.** Fixed code +3 bytes, FAR2 +28, FAR13 +14, FAR15 +14, FAR19 +280.
- **Measured on the FS-A1FX** (V, SPD1's courses, turbo off -> on, steps and pictures a second): mapa 8 15.37 -> 21.42, 4.17 -> 6.05;
  mapa 9 15.73 -> 21.95, 3.94 -> 5.55; mapa 1 19.65 -> 23.53, 8.43 -> 11.63; map 4 25.56 -> 29.79; mapa 5 18.01 -> 23.81 (x1.39 on
  mapas 8-9; the interrupts keep 3.58 MHz). The Panasonic's VDP writes are paced by the machine (8 us in openMSX's model: too fast 0).
- **The gate:** FS-A1FX pictures exact (map 1's time-scripted dumps aside), sprlines, split, idelay, tunes, the cheat chain PASS;
  the same logic as N held up to known VDP gates; open: one R#7 write in a shown line at map 2's set-up (immscan), and e_n5's byte
  against main on the Expert (trb1.md section 5).
