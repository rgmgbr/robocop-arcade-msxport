# M6C: round 8's two robots on the MSX, measured and designed (M6c1, 2026-11-26)

Round 8 ends with $2A v2 and $2C v2 at once under a free camera (docs/dossiers/F11_map6.md §5). Their logic is in
FAR20 (msx/boss6.asm, dormant) and their sets at 80 % in map 6's palette are B6A and B6C (M6a5). This is the drawing's
design. Nothing in the product changed.

V = measured or read in the code; I = inferred.

**The lab** (tools/m6c1: cmdlab6.py, c1.tcl):
- **The run:** main a41c00a's M6_ON=1 cheat build (m6c, ae21b24f), openMSX 22, on the Gradiente Expert 2.0 (V9938)
  and the Sony HB-F1XDJ (V9958). M6S2i's climb (seed 7, cap 1) went to 7F. RoboCop then walked left to x 399 and back
  to x 603, the state was dumped, and the game was frozen.
- **The commands:** both robots' real frames went into VRAM. The candidate command lists then ran back to back in
  the game's own VDP state: SCREEN 5, display and sprites on, 212 lines.
- **The timing:** RD1's method. Each command is issued when CE is 0, and `machine_info time` is logged at each issue
  and end.

## 1. The arena at the fight

- **The camera:**
  - y stays 256 on 7F (V: the walk);
  - x went from 23 to 209 in the port's cam_x as RoboCop walked x 399-603 (V);
  - the map's range is cam_x 0-256, which is the arcade's world x 256-512. Row 0 of the locks is 0000 (V dossier §2);
  - the boss point is cam_y 256 and cam_x >= 128 (the arcade's x >= $180) (V dossier; I the port's offset).
  - On the V9958, cam_x = 8 R#26 - R#27: R#26 27 and R#27 7 give 209 (V).
  - The ring's x is world x - 256 and its line is world y - 256 (V: the composed robots stand on the floor in the
    preview).
- **The V9958's plane:** after the walk, the ring held the whole 7F band across its 512 px (V: preview). R#23 48 shows
  ring lines 82-255 and 0-3.
- **What was live at 7F** (V: the lab's notes at tick 2075 and at the freeze):
  - **the six lifts**, each at a stop: y 1016, 760, 488, 1144, 888 and 632, flags 136.
    - Lift 2 stands at 488, the arena's floor, in the left shaft (world x 272-305). That is inside $2C's walk
      (feet 287-431).
  - **FF_LIVE 9**: fighters and lasers' cells, which kinds not identified (I).
  - **one dome robot** still live on 6F at (435, 623), below the arena (V: e_rb.txt).
  - ED_PH 0 and st_bbank 0.
  - No turret under the arena was seen, so unknown 5 stays open. The lasers are frozen out of view (dossier §4, V).

### VRAM at the fight (bytes; SCREEN 5, 128 B a line)
| Region | Owner today (V: the cited equates) | At the fight |
|---|---|---|
| pages 0-1 | V9958: the ring (512 x 256). V9938: the shown page and the page built | the same |
| page 2, x 0-143 of 656-767: 8,064 | the cage (equ.inc CG_*) | free from the boss point (V: CG_OFF, msx/cagevdp.asm:19-20) |
| page 2's other cells: 24,192 | the tile cache (192 slots; map 6 draws from 126 tiles); RB5's shelf, x 144-207 of 720-735 (rb_h6) | V9938: kept, because page builds draw their new columns from it. V9958: retired, the ring holding the arena (I) |
| page 3, dome robots: about 12,544 | the bursts' strip (x 0-127 of 768-799), RB5's shelves, the windows and scratch (x 0-175 of 864-911), x 0-207 of 912-927 (tools/robot6homes.py, RJ_VY6, BU_VY6) | free only once no dome robot is drawn (I: one was live on 6F) |
| page 3, PV: x 164-255 of 808-839, x 216-255 of 856-919 | item D's caches (pvdp) | kept |
| 928-959 | the explosions' and grenades' scratch | kept (the death scripts) |
| 960-1023 | sprite tables, colours, HUD strip | kept |

**Need** (V by the cell tables; scratch and caches cover the worst union, 100 x 95):

| | V9938, one frame slot a robot | V9958, two slots a robot |
|---|---|---|
| scratch | 4,750 | 4,750 |
| two caches | 9,500 | 9,500 |
| $2C's slots (84 x 89) | 3,738 | 7,476 |
| $2A's slots (84 x 94) | 3,948 | 7,896 |
| $2C's three guns: one facing, or both | 1,428 | 2,856 |
| **total** | **23,364** | **32,478** |
| **free (I)** | **21,120**, plus held tile-cache slots: at least 66 spare (8,448), since the cache has 192 slots and the map 126 tiles | **45,312** |

- **The V9938 fits only** if the dome robots stand down at the boss point and the robots hold about 18 of the tile
  cache's spare slots, as rb_h6 holds RB5's shelf. The dossier's 25,472 is now 21,120, because map 6's dome robots took
  page 3.
- **The V9958 fits** with 12.8 KB to spare.

## 2. The measurements (V; Expert / HB-F1XDJ, ms of VDP)

| List | Commands | Expert | HB-F1XDJ |
|---|---|---|---|
| issue (Z80 OTIR after the CE poll), a command | - | 0.109 | 0.109 |
| HMMM 100 x 95 (a union) | 1 | 28.2 (5.94 us/B) | 27.3 (5.75) |
| LMMM TIMP 84 x 84 | 1 | 58.8 (8.33 us/px) | 59.6 (8.45) |
| **$2C's stride**: cache to scratch 88 x 88, body 2 74 x 88, gun 38 x 21, scratch to the plane | 4 | **107.2** (23.2, 54.5, 6.3, 23.2) | **106.2** |
| **$2A's stride**: cache to scratch 92 x 91, body 2's 12 strips (5,526 px), scratch to the plane | 14 | **95.3** | **96.3** |
| **both in one stride period** | 18 | **201.9** | **202.4** |
| ED-209's cache refresh (scratch into cache, a union) | 1 | 23.2-23.8 | 21.8-25.2 |
| $2C's hit flash (body and gun, TNOT then TOR) | 6 | 167.5 | 168.0 |
| $2A's hit flash | 26 | 142.8 | 141.4 |
| $2C's gun change alone (union 40 x 31) | 4 | 24.0 | 25.3 |
| the page built's copy (V9938, a union) | 1 | 25.2 | 24.0 |
| the plane copy in 3 bands of at most 32 lines | 3 | 24.5 (8.3, 9.1, 7.1) | 24.0 |
| $2A as one LMMM box (78 x 91) instead of strips | 1 | 58.7 (strips: about 48) | 60.0 |
| a union rebuilt from 42 tile cells (RD1's (b)) | 42 | 33.0, + 4.6 of issue | 32.9 |
| **V9938 page build, a 16-px camera move** (13 bands 240 x 16, 13 cells) | 26 | **155.9**, 2.8 of issue | (155.5) |
| **V9958 camera** (R#26/R#27) | 0 | - | **0** |

- **The two VDPs run commands at the same speed** in openMSX: within 1-2 % (V).
- **The worst unions** are $2C at 9,078 px and $2A at 100 x 94 (V: unions.txt). That is +17 % and +12 % over the
  lab's pairs, so about **120 and 105 ms** a stride (I).
- **The whole stride job (I)** is ED-209's steps 1-3 (the cache's part, the page's 16-px strip, the cache refresh),
  then body and gun, then the copy. That is the lab's list plus 23 ms of refresh and about 5 ms of strip:
  **$2C about 135 ms, $2A about 124 ms, both about 259 ms**, and about 285 at the worst unions.
- **The frame streaming (V by the tables):**
  - one new body a stride a robot: $2C 2,937-3,528 B, $2A about 2,650 B on average (B6A 21,172 / 8);
  - so at most 6.3 KB per 9 ticks, 0.70 KB a tick, under ED_CHUNK's 1,024 (ed209.asm:31);
  - one slot a robot (V9938) or two (V9958) moves the same bytes; two only let the next body load a stride ahead.
  - Mirrored loads at 40 T a byte against OUTI's 18 (I, the dossier's count) cost about 7.8 ms of Z80 a tick against
    3.5 ms.

## 3. The design

### On both VDPs
- **The stride job is map 1's ED-209 job** (msx/ed209.asm steps 1-10):
  1. the cache's part of the union into the scratch;
  2. the page's strip into the scratch;
  3. the scratch into the cache;
  4. the body, then the gun, by LMMM TIMP; a flash is TNOT then TOR;
  5. the scratch onto the plane or the page.

  Each robot is one record of the arbiter (arb6, M6S2a: kind 8), with its `ed_job` step swapped per record. $2A's body
  is drawn by its 12 strips (B6A's layout, BS5's method): strips save about 10 ms against one box.
  - **Why a cache and not tile cells:** the cache keeps static VDP pictures under the robot, such as the cage at the
    left shaft. Cells would erase them, and they cost 4.6 ms of issue (V).
- **Both robots stride on the same tick:** 120 - 48 = 72 = 8 x 9 (I, to be checked against w2's stomps).
  - The two jobs alternate which goes first, so neither robot always lags.
- **Tearing:** the copy onto the shown plane or page goes in bands of at most 32 lines, each issued only while the beam
  is below that band: at the VBL (cmd_kick) or at the split's interrupt, as step 77's blank gate (kind 7's gate).
  - A band takes 6.9-9.1 ms (V), under the about 14.7 ms the beam needs to come back to a 32-line band's top (I).
  - The bands cost at most 1 ms more than one copy (V).
- **Flashes:** a hit's flash is a job with TNOT then TOR (142-168 ms, V), and its end is a normal job.
- **Streaming:** ED's loader (ED_CHUNK a tick, whole lines). The next body goes into the free slot after the stride's
  job.
  - **$2A turns at stomps.** Both of its facings go in ROM (+3 banks: B6A is 3; M6_ON=1 leaves 21 empty, V), so they
    load straight.
  - **$2C turns only at its range's ends,** so it loads mirrored.
- **Projectiles** (types 5, 7 and 8) are hardware sprites through eb_fire, as on maps 1 and 5. FAR20 already makes
  them (M6a4, V).
  - RoboCop's layers are kept; sprlines checks the 8 a line.
  - VDP boxes would cost a job each and are not needed.
- **The bar, the voices, the boss point and the end:** map 5's x_b5_vt structure (FAR26), with t02_map6's states and
  FAR20's boss_pair_bar choice:
  - the locks, the fade and the tune; the spawn at w2's tick 84, 63 ticks after the locks;
  - in state 4 the locks are 0 every tick;
  - boss_voices: ED's voice, every 16 ticks by the bar's cells;
  - points: 6,000 for $2A and 1,000 for $2C;
  - each death: the explosions' script $50BC, 118 ticks, in ex_job's scratch;
  - once neither lives: the clock stops, proj_clear, objs_end_clear, then stage_clear_go when no explosion is left.

### V9958 (MSX2+ and turbo R): the arena plane
- **At the boss point:**
  - CG_OFF (V);
  - the dome robots stand down;
  - the tile cache is retired;
  - the ring's missing columns are filled in the 63 ticks before the spawn.
  Then the camera is R#26/R#27 only (0 ms of VDP, V).
- **The homes, in page 2 and page 3's freed lines:** the scratch, two caches, two body slots a robot, and $2C's guns in
  both facings: 32.5 of 45.3 KB.
- **One copy a job,** onto the plane, with no page built.
- **If unknown 2 lets RoboCop ride lift 2 down,** the camera leaves y 256 and the rows need the tile cache again. M6c2
  settles unknown 2 first.

### V9938 (MSX2): page builds, the movers parked
- **The camera's moves build pages as today:** 155.9 ms of VDP a 16-px move (V).
  - The robots' records wait at band ends (vb_park; kind 10 below kind 8), and a build carries their pictures.
  - A robot whose box meets a build's new columns is redrawn after it (kind 5, the damaged box). Its cache is refreshed
    from the new columns first.
- **While a build runs,** each copy also goes to the page built (dls_cb): +25 ms (V).
- **The homes:** one slot a robot; the cage's area, the dome robots' page-3 homes and about 18 held tile-cache slots:
  23.4 KB.
- **A flash during a body's load waits** for the load: at most its 4 ticks (I).
- **The cage at the arena's floor** (lift 2 at 488, the left shaft):
  - a build that reveals it draws tiles only, so with CG_OFF it would vanish (I);
  - on the V9938 its picture must be put back when it is revealed: the cage job's redraw, with no moves.

### The pace and the longest still (I unless marked)
- **The climb's last 400 ticks with 7F** (V: the lab's logs): 101 ms a tick on the Expert (9.9 a second), 85 on the
  HB-F1XDJ (11.7). M6S2i's whole climb: 8.8, 9.7 and 21.3 (V).
- **The fight adds** the robots' logic (about 3-5 ms a robot a tick, as RD1's 3.4), the loads (3.5-7.8 ms a tick) and
  the issue (2 ms a stride).
- **Expected: Expert about 8-9 ticks a second, HB-F1XDJ 10-11, turbo R 19-21.**
- **A stride every 9 ticks** takes 313 ms in the arcade (28.7 ticks a second). In the port: about 1.0-1.1 s on the
  Expert, 0.8-0.9 s on the HB-F1XDJ and 0.43-0.47 s on the turbo R.
- **Both robots' jobs (about 259 ms)** take 24-28 % of the VDP on the Expert, plus builds (+50 ms of built-page copies
  while one runs). They take 25-30 % on the HB-F1XDJ and 55-60 % on the turbo R.
- **The longest still** (the second robot's picture after the first's job):
  - Expert and HB-F1XDJ: 9 + 3 ticks, plus up to 2 more on the Expert behind a build;
  - turbo R: 9 + 6 ticks, since the VDP, not the R800, sets it;
  - the mean stays 9.

## 4. The build steps
1. **M6c2, the boss point and the pictures on the V9958 (about 70 calls):**
   - first, settle unknown 2 (REA: t02_map6 state 4, the lifts at the fight);
   - st_bbank = FAR20; the boss point, the locks, the fade and the tune; the stand-down (CG_OFF, the dome robots, the
     tile cache); the ring's fill; the homes;
   - the stride job: two kind-8 records, ED's steps and B6A's strips; the loader (two slots); the spawn at w2's tick.
   - **Checks:**
     - boss6lab's same logic: 5,172 of 5,172;
     - **dense dumps, every tick,** over the spawn and the first 12 strides on the HB-F1XDJ and the turbo R,
       checkframe exact with no "NOT grade" (sparse dumps once missed a broken picture);
     - a write watch over the homes over the fight: no foreign write;
     - the VRAM map, the pace, the job's lateness.
2. **M6c3, the V9938 (about 70):**
   - page builds with the robots parked, the reveal redraw, the built-page copies, one slot a robot, the cage's
     picture kept;
   - the band rule against tearing, on both VDPs.
   - **Checks:** dense dumps over three camera sweeps on the Expert, checkframe exact; a beam probe (each band's issue
     against the beam's line); the pace.
3. **M6c4, the fight (about 60):**
   - hits, flashes, the touch, the bar, the voices, the projectiles as sprites, the points, the death scripts, the
     clear and the end.
   - **Checks:**
     - the hits against boss6sim;
     - flashes seen in dense dumps;
     - sprlines PASS;
     - the whole fight on three machines;
     - m6check: prod, a1 and a1c identical to main's; same logic on maps 1-5.

## 5. Look questions (the user's; the defaults go ahead)
- **The fight's look:** both robots at 80 % in map 6's palette, drawn by the measured job on the V9958's plane.
  - Preview: build/m6c1/previews/m6c1_arena_v9958.png. In it, $2C's gun place is approximate (boss6lab's C6_GUN).
  - **Default:** as shown.
- **On the MSX2, a hit's flash that comes during a body's load** shows up to 4 ticks late.
  - **Default:** it waits; a flash is never skipped.
- **On the turbo R, both robots stride on the same tick,** so the second one's picture can come about 5 ticks late.
  - **Default:** the order alternates, so the lag is shared.

## 6. M6c2: REA's answers and what they change (2026-11-26)

M6c2 settled the four questions with REA (Ghidra on maincpu.bin) before building. Two of the design's premises do not
hold for the whole fight, so nothing was built: the main thread decides the homes first (below).

### Unknown 2: the lifts and the camera in the fight
- **t02_map6 ($980E), V:**
  - state 0 waits for camera y $100 and x >= $180, then sets $FFB540 |= $0F and $FFB3D1 = 1;
  - task_01 ($2B88) fades the tune ($FFB3CE + 2 every 2 ticks while under $E0, then sound 3), waits 30 ticks (sound
    $C0 at 8 left), plays $38 and moves to state 3;
  - at state 3, t02_map6 moves to state 4 and calls boss6_spawn ($C1E8: two obj_new, nothing else);
  - **in state 4 it writes $FFB540 = 0 every tick,** then boss_pair_bar; the clear once neither robot lives, else
    boss_voices.
- **The lifts run in the fight (V):**
  - task_1b ($19344) runs the nine lift slots every tick, with no state test;
  - the grab (FUN_19472) takes RoboCop within 16 px of a lift's x and 3 px of its y - 6, with no state test either;
  - lift 2 is x 288, top 488 (the arena's floor), bottom 632 (lift_records: build/rom/lifts.inc).
- **The camera:**
  - with $FFB540 at 0, only task_03's grid and task_06's block locks hold it (V);
  - map 6's grid (camlocks.inc) has no lock in rows 0-1 (y 256-511); row 2 (y 512-639) has only "right", in columns
    0-2 (V);
  - so when RoboCop rides lift 2 down to 6F, the camera follows him (I: the block locks were not re-read, and the
    climb scrolls through the same shaft).
- **So the camera can leave y 256 during the fight.** §3's "the camera is R#26/R#27 only" holds only while RoboCop is
  on 7F.

### Decision 2: the stand-down
- **Nothing stands down at the boss point (V):** t02_map6, task_01 and boss6_spawn remove no object.
- **The dome robot:**
  - obj_after ($76AE) removes an object whose new x <= camera x - mx or > camera x + 256 + mx, or whose y <= camera
    y - my or > camera y + 256 + my;
  - the margins come from obj_margins ($78EA) by type: $1C's are (128, 128); $2A's and $2C's are 3,840 (V: the bytes);
  - at the boss point's camera (x >= 384, y 256), the 6F robot at (435, 623) stays, since 623 <= 640 (V: arithmetic).
- **The cage:**
  - the lifts are not objects;
  - lift_draw ($1955A) draws a lift while |camera x + 128 - x| < 152 and |camera y + 128 - y| < 200 (V);
  - at camera y 256, lift 2 is drawn while camera x <= 311 (V: arithmetic). In the port that is cam_x <= 55.
- **What follows for the V9958's homes (I unless marked).** The cage's area, the tile cache and page 3's dome homes
  are free only while RoboCop stays on 7F, because only then:
  - no row is needed: the camera stays at y 256 and the ring holds the band once filled (V, M6c1);
  - no lift moves: lift 2 waits at its top, and FUN_19388 calls a lift only towards a RoboCop at or below its y (V);
  - no dome robot is in view: the 6F robot's top is about 563, below the view.
  Once RoboCop grabs lift 2, the cage job needs its area back, the rows need the tile cache, and the 6F robot may come
  into view.

### Decision 3: $2C's gun
- **The gun's place (V):**
  - FUN_B772's tail puts it at +$3C = x + vx + dx (-dx facing left) and +$3E = y + dy;
  - (dx, dy) is $BE06[frame - 1]: (35, -74), (35, -77), (35, -80), (35, -80), twice over;
  - draw_2c ($BEA0) draws the gun's record +$38 there after the body (obj_draw_at, mirrored by +$14), while +$42 is
    0 and +$38 is not.
- **boss6lab's C6_GUN** is (28, -59), (28, -62), (28, -64), (28, -64): that table at 80 %, rounded (V: arithmetic).
  With b6c_tab's gun anchors, the port's place is the arcade's within the rounding (I).
- **Against w2's snapshots: not settled.** A matcher (MAIN/build/m6c2/gunsnap_unsettled.py) found no alignment of
  $2C's body within 24 px in 18 snapshots. The snapshots' camera mapping is the unknown.

### Decision 1: the strides
- **The run:** boss6sim, re-run on w2 today, is exact: 2,516 of 2,516 ticks each and 148 of 148 stomps (V).
- **The strides:** $2A strides 263 times and $2C 271 (V: tools/m6c2/strides.py).
  - **30 strides fall on the same tick.**
  - **At the other 233, $2C strides one tick after $2A.**
- **Why:** the first strides are in phase (ticks 48 + 8 x 9 = 120). Each turn spends its tick without a stride: $2C
  turns at 129, and $2A strides at 129 while $2C strides at 130 (V). The turns then keep them one tick apart, except
  30 times (V: the counts; I: the pattern).
- **So:** both new poses share a picture 30 times in the fight. Otherwise $2C's comes one arcade frame after $2A's.

### Proposed (the main thread's to decide)
1. **Arena mode (V9958):**
   - the homes are §3's (two slots a robot, 32.5 KB), plus a second scratch (4.75 KB) for the 30 shared ticks: 37.2
     of 45.3 KB (I: §1's equates);
   - they are borrowed from the tile cache, the cage's area and page 3's dome homes;
   - only while RoboCop is on 7F, lift 2 is not ridden and no dome robot is in view.
2. **Leave mode:** when RoboCop grabs lift 2, or a dome robot comes into view:
   - the borrowed homes go back. The tile cache is reloaded from ROM: 126 tiles, 16 KB, about 16 ticks at ED_CHUNK.
     The camera's y waits for its rows, as now;
   - the cage job and the dome robots run as on the climb;
   - the robots' logic goes on, but their pictures stay as they were.
   Arena mode returns at camera y 256 with lift 2 at its top and let go:
   - the boxes under the robots are redrawn from tiles;
   - the caches are taken again and the bodies reloaded.
   - **A look question (default: they freeze).** While RoboCop is off 7F the robots do not animate, but the arcade
     animates them. The alternatives:
     - hide them;
     - keep RoboCop on 7F while they live (not the arcade's).
3. **The strides:**
   - each robot's job runs on its own tick;
   - on the 30 shared ticks, two scratches are used and both copies run back to back (decision 1).
4. **The cost (I):**
   - the two modes add about 20-30 calls to the build;
   - checkframe has no model of map 6's two robots yet, and the dense-dump check needs one (about 10 calls).
   - The V9938 (M6c3) meets the same lift 2 question.

## 7. M6c2b: the homes measured; the boss point, the homes, the loader and the away mode built (2026-11-26)

V = measured or read in the code; I = inferred. Runs: the HB-F1XDJ and the Expert, openMSX 22, M6S2i's climb (seed 7,
cap 1), M6c1's walk (x 399, then 601), then tools/m6c2b's scripts (meas.tcl, s3.tcl, an1.py).

### The homes, measured
- **The tile cache at 7F:** 255 slots, 67 held (the cage's 63, RB5's shelf 4), 188 with a tile, none empty (V: RAM).
- **The tiles the fight may need:** 76 distinct in 7F's band (map rows 0-15); 94 with lift 2's ride to 6F (rows 0-31);
  the lasers' 3 cells besides (V: stage6.map; I the lasers'). **So 94 slots are spare (12,032 B)**; M6c1 inferred 66.
- **Page 3 over the climb** (2,140 ticks, lines 768-959 compared every tick; V):
  - the dome robots' windows and scratch, lines 864-911 (x 0-253), changed in 555-922 ticks;
  - the bursts' strip (768-798) in 1-8 ticks (loads); 840-855 (x 0-145) in 17;
  - PV's boxes (808-837 x 164-235, 856-916 x 216-251) and the explosions' scratch (928-958);
  - 799-807, 838-839 and 917-927 never changed, but may hold data loaded before the first tick (I).
- **A dome robot stays drawn in the fight.** SB_D held a box (kind 3) through the whole fight on 7F. With no load of
  ours under way, page 3's windows (864-911, x 0-205) were written 51 times in 722 polls, about once a second (V: run 2).
  - So page 3's dome homes are not free in this fight (V).
  - Decision 6's return (no dome robot drawn) never came in runs 2 and 3: SB_D kept the box after the ride too (V).
- **Under the walks** (the ring at 7F against a tile-only picture of the band, cam_x 209; V):
  - under $2C's box (x 256-487, y 380-480), nothing but tiles: the cage is drawn only while cam_x <= 55 (§6), so what
    lies under $2C changes with the camera (I);
  - under $2A's right end, 2 cells (x 752-767, y 384-415) hold a non-tile picture, a fighter's or laser's (I).

### The choices
- **Decision 3: no cache.** Both robots' boxes are rebuilt from tiles through map_word, the fighters' cells with them:
  the cage under $2C comes and goes with the camera, and $2A's right end has a non-tile cell (V above). M6c1 measured
  the rebuild at 33.0 ms + 4.6 of issue a union, against 46 ms for a cache's two copies.
- **The homes in the tile cache:** rows 0-5, columns 3-15, 78 slots (9,984 B: page 2's x 48-255, lines 512-607), held
  from the spawn as rb_h6 holds RB5's shelf.
  - $2C's body at x 48 (84 x 96); the scratch at x 144 (112 x 96).
  - The cache keeps 110 slots for the ride's 94 tiles and the lasers' 3: 13 spare (1,664 B) (V: counts).
- **$2A's body and $2C's gun** were to live in page 3's windows ($2A's 12 strips at x 0-167, the gun at x 168-205) while
  no dome robot is drawn. The fight's dome robot keeps them out (above).
  - In the tile cache they need 36 + 9 more slots, leaving 65 for 97 tiles (I: counts). **This is the main thread's
    call** (the report's last section).

### Built (V: the code)
- **st_bbank = FAR20 on map 6** with M6_ON (tools/mkrom.py boss_bank).
- **x_b6_vt** (msx/boss6.asm, from j_vb_tick):
  - the boss point: camera y 256, x >= 128, no crates' explosion under way;
  - every lock and the fade for 63 ticks, then the boss tune, boss6_spawn and the ENEMY bar (energy >> 3);
  - state 4: the locks 0 every tick, both robots' logic, boss_pair_bar's choice.
  - The V9938 keeps the robots dormant: the point, the fade, the tune and the locks only.
- **b6_hold:** the 78 slots held at the spawn.
- **b6_ldr:** 1,024 B a tick, whole lines, one slot a robot; each home loaded with what its robot shows now, the left
  facing a line read backwards with its nibbles swapped.
- **b6_away:** away when RoboCop grabs lift 2 or a dome robot is drawn (page 3's homes given back); home again on 7F's
  floor, lift 2 at its top, no dome robot drawn.
- **Room:** FAR20 2,931 of 6,144 B (+1,563); RAM tc_slot + 459-477 (map 6's table past its tiles) and ED_PH + 3-4
  (B6Q_T, map 5's B5Q_T's place); no new bank; the fixed code unchanged.
- **Not built:** the pictures' job (two kind-8 records, ED's steps, B6A's strips), the ring's fill, and checkframe's
  model of the two robots. On the V9958 the robots fight unseen: their logic and shots run, nothing is drawn.

### Checked
- make rom and make test, M6_ON 0 and 1: EXIT 0, banklint 0, ramlint 0 new (B6Q_T meets bm_x and ed_mask as B5Q_T
  does: tools/ramlint_known.txt). prod, a1 and a1c identical to main's (V: m6check prep).
- **HB-F1XDJ** (the cheat lab ROM; V):
  - the boss point at cam_x 128, the spawn 63 ticks later;
  - the loader: home 1's body 4 equals B6C's cell 4, 89 lines of 89; a mirrored load ran (body 2 facing left);
  - the write watch over the homes from the spawn through a ride down lift 2 to 632 and back (2,607 polls, 52 s;
    camera y 256 to 384 and back): 0 foreign writes; the scratch untouched; no fault.
- **Expert:** the climb, the boss point (the locks, then 0; the tune), the robots dormant, no fault (V).
- **The pace on 7F in the fight** (HB-F1XDJ): about 10.5 ticks a second (I: 7 strides each in 5.98 s).
- **Not run:** the dense dumps and checkframe (nothing is drawn yet); boss6lab (the logic code is unchanged, I); the
  turbo R.

## 8. M6c2c: the suspension, the fill and the pictures' job built; the pictures not exact yet (2026-11-26)

V = measured or read in the code; I = inferred. Runs: the cheat lab ROM (M6_ON 1), openMSX 22, M6S2i's climb (seed 7,
cap 1), M6c1's walk, then tools/m6c2c/c2.tcl (a dump at every shown picture from the boss point; on the HB-F1XDJ a ride
down lift 2 and back up) and tools/m6c2c/an2.py.

### Built (V: the code, msx/boss6.asm's last section)
- **The state** lives in the tc_tile words of the slots b6_hold holds (tc_ref 2: the clock never takes them): the
  pictures drawn (tc_tile + 6, + 12: x, y, body + 16 facing left, gun), the job's picture, B6_SUS, the damage bits, the
  union and the rebuild's place, the job's command, a box's temporaries, B6_RG.
- **The suspension (decision a'):** B6_SUS is 1 while not away, no dome robot is drawn within the rows the ring holds
  and no list waits or runs. msx/rbjob.inc sb_sus6 then wants and draws as none a dome robot whose box lies wholly
  outside the rows held (no job, so no window load). B6_SUS goes to 0 once away and the job has ended. b6_dome now means
  "drawn within the rows held" (a 96-line margin), so the return from the away mode can come.
- **Page 3's homes** load only while B6_SUS is 1 (b6_want).
- **The fill:** from the boss point the ring's missing columns, one column job at a time, never while away or a job
  runs. A column job under way (the fill's or the camera's) marks each picture drawn that it meets as damaged; the
  picture is redrawn after it.
- **The job** (ex_job 1-4 through j_vb_feed, a command a feed): the union of the box drawn and the box wanted (even x,
  at most 112 x 96, else the drawn one is taken off first), rebuilt cell by cell from the tile cache (map_word, tc_get)
  into the scratch, the pieces by LMMM TIMP ($2A's strips, $2C's body and gun at c6_gun_at), then the union's part on
  the map (world x 256-767) onto the ring, in two copies across a page's edge. The robots are tried by turns; a job
  waits for the ring full, no column job and the homes holding the picture.
- **B6_RG:** each robot's box (its job's union while it runs) for the fighters' cells: msx/rjcmeet.inc rjc_b6 holds a
  cell that meets it.
- **A picture whose box leaves the rows held** is set to none (b6_dinv).
- **checkframe** composes the two pictures drawn from B6A and B6C with boss6_cells.inc's tables, cut at the map's left
  edge; the job's union is not graded while it runs.
- **Room:** FAR20 4,803 of 6,144 B (+1,872); FAR23 and FAR28 grow by sb_sus6 and rjc_b6; no new RAM outside the held
  slots' tc_tile words; the fixed code unchanged; no new bank.

### Measured (V)
- **Write watch** over the homes: 0 foreign writes (HB-F1XDJ 3,721 changes through the fight and the ride; turbo R 893).
- **The pace on 7F in the fight:** HB-F1XDJ 10.28 ticks/s, turbo R 25.09 (cr_tk over the dumps).
- **The dumps:** a picture was shown every 3 ticks on the HB-F1XDJ (272 of 297 pairs) and every 2-3 on the turbo R, so
  "a dump every tick" is a dump at every shown picture.
- **checkframe:** HB-F1XDJ 163 of 193 exact from the spawn to the ride, 1 of 49 on the ride, 3 of 106 after it; turbo
  R 140 of 191. No "NOT grade". 89 of the HB-F1XDJ's misses have no job under way, so they are real picture errors.
  Their cause is not found.
- **Lateness:** the pictures trail the logic. HB-F1XDJ: $2A 37 ticks on average (at most 108), $2C 56 (142). Turbo R:
  18 (56) and 54 (138). A job takes 7.2 ticks (HB-F1XDJ) and 11.9 (turbo R): one command a feed call.
- **The ride:** away from the grab, the 6F dome robot drawn on the ride, B6_SUS 1 and no dome robot drawn after the
  return. The robots' pictures were none by the top of the ride, and the fill restored columns 0-31 after it.
- **Expert:** the climb, the boss point and the spawn's phase, the robots dormant, no fault in the lab's log.

### Open (for the next step)
- The misses with no job under way, and the ride's: compare the dumps with the model box by box (an2.py lists them).
  The suspects (I) are the drawn record set to none while its pixels stay (b6_dinv, the oversize fallback), the
  ride's rows over frozen pictures, and the left facing's gun place.
- The lateness: several commands a feed (the 16 x 16 cells waited for, as feed_one on the V9938), and the loader's
  order (each stride's body, then the gun).
- The cage at the left shaft under $2C's union is rebuilt from tiles, so it is lost there (no damage rule for it yet).
- The non-tile cells at x 752-767 (M6c2b): the ring held columns 0-31 at the boss point in these runs, so they did not
  recur. The owner is not named (I: column 31 outside [cx - 1, cx + 17] at M6c2b's cam_x 209).

## 9. M6c2d: the misses found, the jobs chained, the ride's rows kept; the cage open (2026-11-26)

V = measured or read in the code; I = inferred. Report: build/archive/m2/f11/m6c2d.md.
- **checkframe's model holds (V):** tools/m6c2d/prove.py, on its own code, renders the pictures drawn and compares them
  with the ring at stills.
  - Where the job drew the record, every box was exact: 14 boxes, 7,593 pixels.
  - Where the ring held another pose, both tools failed it.
- **The causes and the fixes (V):**
  1. The loader wrote a home while its robot's job read it (b6_want now refuses).
  2. Lift 2's bottom dropped map row 8, and the pictures went stale: msx/vscroll_far.asm vr_want takes no margin row
     when the view's last row is 23 in this fight, so the records stay frozen and whole.
  3. Open: lift 2's cage at the left shaft against $2C's union. The rebuild from tiles erases it, and on the ride it is
     drawn over $2C's edge.
- **The feed (V):** up to 12 cells and pieces a call, each waited for (64 polls at most); the loader takes $2A's strips,
  then $2C's body, then its gun. A job takes 1.55 ticks on the HB-F1XDJ (7.19 before) and 2.73 on the turbo R (11.92).
- **Lateness (V):**
  - $2A: 3.7 ticks on the HB-F1XDJ, 5.7 on the turbo R.
  - $2C: 6.1 on the HB-F1XDJ. On the turbo R most of its pictures are skipped: its loads, 6.5 KB a stride at 1 KB a
    tick (I).
- **checkframe (V):** HB-F1XDJ 199 of 353 exact, every miss at the cage; turbo R 191 of 200.
- **Pace (V):** 8.32 and 19.49 ticks/s.
- **Next:** the cage as a piece of $2C's job; $2C's loads on the R800; the Z80's chain cap against the pace.

## 10. M6c2e: the cage in front of the robots, by REA; the loads in the job's polls; the pace open (2026-11-26)

V = measured or read in the code; I = inferred. Report: build/archive/m2/f11/m6c2e.md.
- **The order (V, REA):** sprites_build ($1816) copies its lists back to front from $187A (list 1, 2, 3, 5, the lifts'
  $FFB61E, RoboCop's, ...; the last on top). boss6_spawn ($C1E8) gives $2A and $2C +$28 1 (list 1), and lift_draw ($1955A)
  fills $FFB61E. So the cage stands in front of both robots and behind RoboCop.
- **Built (V):**
  - msx/boss6.asm b6_cage ends step 2: for each cage block whose box drawn meets the union, the union's part under it
    into the block's cache (HMMM), then the cage's picture over it (LMMM TIMP).
  - b6_pic and cagevdp.asm's x_cg_tick wait for each other's job (map 6's fight).
  - checkframe puts the cage over the robots.
  - The loads run in x_b6_feed's polls; on the R800 new ones too, and its chunk is doubled.
- **Measured (V):**
  - checkframe exact on every dump: HB-F1XDJ 354/354, lift 2's ride included; turbo R 200/200.
  - $2C's lateness: HB-F1XDJ 4.95 ticks (6.11 before). On the turbo R 38 drawn and 19 superseded (9 and 48).
  - Pace 8.52 / 19.25 ticks/s. The polls with no load are 2 % of the time; the HB-F1XDJ's target (10-11) is not met.
  - m6check PASS.
- **Next:** fewer commands a job (the HB-F1XDJ's pace, $2C's skips on the turbo R).

## 11. M6c3: the V9938 built, the band rule on both VDPs; not merged (2026-11-26)

Report: build/archive/m2/f11/m6c3.md. V = measured or read in the code; I = inferred.
- **Built (V):** the V9938's builds park for the job (b6_park, bp_out), the copy's last target is the page being built,
  a page built is held from the flip (b_state 4) for reveals (x_b6_rv from camv_rdy_w); the dome robots are suspended on
  both VDPs (on the V9938 their list wrote page 3's homes: 1,074 foreign writes, then 0).
- **The band rule (V):** bands onto a page shown issued in the blank only, sized by their display line: 0 torn of 29,152.
  Its cost: the feeds meet the blank every 60-80 ms, so most V9958 poses are superseded (a regression).
- **Open:** checkframe has no V9938 model of the two robots; the bands should be issued from the VBL (cmd_kick); the
  HB-F1XDJ's ride has 11 inexact dumps.

## 12. M6c3b: the V9938's model, the bands issued at the VBL (2026-11-26)

V = measured or read in the code; I = inferred. Report: build/archive/m2/f11/m6c3b.md.
- **checkframe's V9938 model (V):** each piece goes onto the page shown at x - 256 - d_base, cut to [d_base, d_base + 256).
  Proved on Expert stills: prove.py, which now reads the V9938's page, found 480 of 545 stills exact. The other 64 are the
  cage in front of $2C, which prove.py does not model, and 1 is a checkframe miss. With the next pose, prove.py fails 506
  and checkframe fails all 33 stills that show a robot with no job under way.
- **The bands (V):** m6c_arm keeps a band onto lines shown as cmd_kick's redo (last_cmd, cmd_redo, cmd_bh = NY) with the
  queue shut (cmd_gate). Nothing is issued over it, and the VBL issues it with the beam below the play field. A band ends
  before the beam reaches its first line L (1,100 us + 64 L; 3.25 us a pixel + 40 us a line).
  - An issue from the VBL's routine (the first build) raced callers between vdp_busy's idle test and their issue. Bands were
    lost: the Expert's stale bands and the HB-F1XDJ's ride misses.
- **Measured (V):**
  - torn 0 of 8,576 / 13,867 / 17,457 bands;
  - checkframe: Expert 847 of 852, HB-F1XDJ 554 of 554 with the ride, turbo R 410 of 410;
  - write watch: 0 foreign;
  - pace 8.62 / 8.70 / 20.65 ticks a second;
  - m6check's lanes PASS, and the product is unchanged.
- **Open:**
  - the V9958's lateness, at one band a frame: HB-F1XDJ $2C 92 skipped, turbo R 80 and 115. A second issue point (the
    split's interrupt) or banding only the columns shown are next (I);
  - the Expert's dump 668 and the ride's 736-739 at the cage.
