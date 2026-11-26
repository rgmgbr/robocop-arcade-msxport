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
