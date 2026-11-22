# F11 dossier: round 8, map 6 (research, 2026-11-22)

V = verified (REA address, MAME capture file and tick, file:line); I = inferred. REA's session was already open
on the arcade's main program (no reopen). Captures: `build/dossier/F11_map6/` (git-ignored).

## 1. Summary: the steps

One new spawn type ($18) and the hardest boss set: $2A v2 and $2C v2 at once under a free camera. The rest
comes from earlier maps ($11 F5; $0F, lifts F7; $17, $1C, $1F F10). The whole map uses only **126
distinct cells** (V budget.json stage 6): the tile cache holds it all. The arena is **512 x 256**, the
V9958's two-page ring: there the free camera costs no VDP time, and the robots fit at 80 % with frames
streamed (34.0 KB of 41.9 free). On the V9938: 80 % with one frame slot each, or 2/3.

| # | Step | Work | Checks | Calls |
|---|---|---|---|---|
| 1 | M6a: look and climb | `make m27level STAGE=6` with palette (a) (section 2); stage descriptor (time 5:00, tune 6, award 60,000, boss bank); `--map 6=` in mkrom; the lock grid and the camera's gate (unknown 1); the six lifts with maps 6-7's 32 x 80 cage (lift_frames[1], palette 14) on liftvdp.asm | the climb beside a MAME play route (unknown 3); tile misses 0; ticks/s and longest still (MSX2, MSX2+); coherence on the lifts | 110-130 |
| 2 | M6b: the spawn list | $18 (new, section 4); F10's $1F, $1C, $17 classes at map 6's counts (34, 16, 6: the in-view peaks measured); $11 x6 (F5's bar), $0F x1 (F7), $01 v1/v2 at doorways (+$18 $FF), $1D, $2B | the list record by record (REA); MAME walk vs port; at most 8 sprites a line, no layer lost | 100-120 |
| 3 | M6c: the two robots | FAR bank `boss6`: obj_2a v2 and obj_2c v2 logic, boss_pair_bar, voices, the explosions' script, the end; the V9958 "arena plane"; two actors with frames streamed one ahead; projectile types 5, 7 and 8 (speeds 22, 24, 64) | section 5's numbers; w2's trace vs the port's; a VRAM overlap check; dense dumps; VDP job lengths | 140-150 |
| 4 | M6d: V9938 path, speed, audit, test build | the V9938's page builds with both movers parked (F5 6.5 b3b), the one-slot mode; the fidelity audit; test build with notes | longest still per robot (Expert, MSX2+); fresh-machine boot; notes, SHA-256 | 90-110 |

Total 440-510 calls. Step 3 needs questions 2-3's answers (section 7) and unknown 4 (80 % or 2/3).

## 2. The map

- **Size**: 512 x 1024 (32 x 64 cells of 16 px), world origin (256, 256); no parallax (layer shifts 0) (V
  tools/mapinfo.py on maincpu.bin: SP/dossier/F11_map6/mapinfo.json).
- **Start**: camera (256, 1008), RoboCop (384, 1248), anchor y 16 (V mapinfo).
- **Scroll path**: a zigzag climb over floors 1F-7F (V build/level/stage6_joined.png), 128 px a floor,
  by six lifts: left shaft x 288 (1144->1016, 888->760, 632->488), right shaft x 736 (1256->1144,
  1016->888, 760->632) (V mapinfo lifts). Camera range x 256-512, y 256-1024 (V).
- **Locks** by 128-px cell (task_03, table $3044), rows from y 256: `0000 0000 1110 0444 1110 0444 1110
  4444` (V mapinfo; bit 0 no right, bit 2 no left).
- **Camera gate (V w1, I cause)**: RoboCop pinned on 7F (560, 488) with no lift ridden, the camera held
  at **y 760** from tick 79 to the run's end at tick 2,600 (2,522 ticks; V w1/trace.txt) (corrected by verification: was "for 2,600 ticks"). Something bounds it by the climb's progress, not the lifts'
  records ($193FA, $19388 update only their levels, V REA). Unknown 1.
- **Boss point** (t02_map6 $980E, V REA): camera y == $100 and x >= $180: all locks ($FFB540 |= $0F), the
  fade (task_01), then at $FFB3CD 3 `boss6_spawn` ($C1E8); in state 4 $FFB540 = 0 every tick (the camera
  free); boss_pair_bar ($9BF6) for the ENEMY bar; once neither lives: the clock stops, proj_clear,
  objs_end_clear, and `stage_clear_go` when no explosion is left; else `boss_voices`. MAME w2: $FFB540 = $0F at
  tick 21 (the tick after the camera pin at 20), $FFB3CD 1 at tick 52, both robots made at tick 84 (V
  w2/trace.txt) (corrected by verification: was "locks $0F at tick 60, both robots by tick 120").
- **Time** 5:00; **tune** $35 (st_tune 6); intro "Code 3, OCP police. OMNI security in danger."; award
  60,000 (V FULL_PORT_PLAN 1; stage_award_codes $3BF0). **No police car** (V obj_19: none in maps 6-7).
- **Palette**: section 3.1 (a): `232 000 321 555 012 111 222 333 010 654 443 500 421 211 221 141` (the
  lamps' blue 245 given up; (b) keeps 245 at entry 8 and gives up 010) (FULL_PORT_PLAN 8.6).
- **Port status**: done: `make level STAGE=6`, `make stagepal STAGE=6` (2026-11-11), `make stages`'s tap.
  Not done: `make m27level STAGE=6` (build/conv/m27 has stages 2, 4). mkrom takes `--map 6=` (V
  tools/mkrom.py:313, 447). No map 6 code in msx/.

## 3. The spawn list

82 records, $FF40-$106F0 (V tools/spawnlist.py --stage 6: SP/dossier/F11_map6/spawn6.txt):

| Type | Count | Variants, notes | In the engine today |
|---|---|---|---|
| $1F wall turret | 34 | v1, +$1E 5 (muzzle), energy 2, list 1 | no (F10) |
| $1C dome robot | 16 | v1, palette 14, energy 8 | no (F10) |
| $01 thug | 10 | v1, v2 (kneels); 9 at doorways (+$18 $FF) and 1 v2 placed (corrected by verification: was 8 at doorways), delays 0/32 | yes: enemies.asm:470, 1409 |
| $11 dropping bar | 6 | v1/v2, energy 8 | yes: pground_far.asm:94 |
| $17 floor spike | 6 | v1-v3 in two groups of 3, list 3 | no (F10) |
| $18 ceiling laser | 6 | v1-v3, two groups of 3 (y 1135, 1007), list 3 | **new** |
| $1D bald thrower | 2 | v1 | yes (stage 1) |
| $0F rifle sniper | 1 | v1, +$1E 3 | yes: far10.asm:265 (F7c) |
| $2B street thug | 1 | v1 | yes (stage 1) |

The robots are in no record: `boss6_spawn` makes them (section 5).

## 4. The new type: $18, the ceiling laser

- **Logic** (V sym `obj_18` $8EDC, `laser_times` $8F98, `laser_frames` $8FF6): +$29 1. It is frozen outside
  `obj_in_view`. The emitter shows alone (frame 1, +$27 1: a target, no touch) for laser_times[v][0] + 1
  ticks (v1 60, v2 90, v3 30). Then sound $27 and the beam: frames 2-5 three times, 2 ticks each (24
  ticks, +$27 3: touch costs him 10, V touch_loss $599C[$18] = 10). **The cycle starts with the beam**
  (corrected by verification: was emitter first): on the first in-view tick after the set-up +$1C is 0, so
  sound $27 and the beam come at once (V $8F14-$8F32); the emitter-alone wait follows each beam (I: the
  spawner leaves +$1C at 0, as obj_new's slot clear at $5C0E does). The hit box is the emitter only. Armoured: only weapon 3 and the
  punch hurt it (V armour_table $4B74[$18] = 1, read by obj_step3 $4A40) (corrected by verification: was
  "obj_step3 $4B74"). 500 points (V points_table $1DBA, code $18's entry $1E1A = $0500 BCD).
- **Frames** (V SP frames6.py on records $39F26-$39FB2): f1 16 x 16 (196 px, 6 colours); f2-f5 16 x 112
  (966-994 px, 11-14 colours). Pieces in palette 4 (I, downgraded by verification: all six $18 spawn
  records set +$13 = $0A, palette 10, V spawnlist --stage 6; which palette the pieces use is unconfirmed); anchor 111 px below the top, so the object's y is the
  floor and the beam spans ceiling to floor. Draw list 3: behind RoboCop.
- **MSX**: the emitter is a 16 x 16 VDP still (F10's $1F still class). The beam is 4 pre-converted
  16 x 112 cells (4 x 896 B = 3.6 KB VRAM), drawn by LMMM TIMP (1,792 px: about 13-27 ms) and erased from
  the column's cache by HMMM (896 B, 7-9 ms). Only one group's beams run at once: the variants' waits
  differ (I; verification: a group's three emitters share one trigger, so their first beams can coincide). Not sprites: 14 entries a beam against the 32-entry table.
- **Cost** (I): ROM 0.1 bank, code 0.3 KB, VRAM 3.6 KB + 0.9 KB a beam's cache in lines 768-838 (free
  there: the lasers are far below the arena). **Risk**: a new beam frame every 2 ticks; three beams at
  once would take ~100 ms of VDP in 80 ms.

## 5. The set piece: $2A v2 and $2C v2 under a free camera

**The arcade (V unless marked):**
- `boss6_spawn` $C1E8 (REA asm): $2A v2 at (735, 480), D2 $0132 (palette 1, energy 50); $2C v2 at
  (287, 480), D2 $011E (energy 30); both D4 1 (draw list 1: behind RoboCop). By difficulty class 2:
  $2A 25/50/50/75, $2C 15/30/30/45 for Easy/Normal/Hard/Hardest. MAME w2 (Hard): e50, e30.
- **$2A v2** (obj_2a $BFD2, actions $C1DC: $BFF0, $C048, $C162):
  - action 0: frame 1, facing left, the bar, 120 ticks ($78; v1 64);
  - actions 1 (left) and 2 (right): a 16-px stride (vx 16.0 for a tick; `robot_stride5` $BF90: frame +-1
    by facing, 1-8 round), +$1C = 8 for v2 (every 9 ticks); turns at |x - home| >= $C0C4[2] = 144 (home = x where the walk began, V $C04E, $C168);
  - `v2a_attack` $C0CA fires when +$1C == 4 (4 ticks after a stride) on a stomp frame (table $BDBC is 0 at
    frames 1 and 5). It turns to RoboCop. Walking left it fires `obj_muzzle` + `proj_spawn` (type 8,
    speed 64, -10: his loss, huc_proj_damage[8] = 10 per sym $D8A5; the muzzle (58, -52 to -58) by frame,
    direction 0, 8 mirrored: V $6F92 via $6BB6). Walking right it lobs a type 7 (D6 $0718: speed 24) from table $BE06[frame] + (-40,
    -34), direction $0B or $0D by his side;
  - 6,000 points (V points_table $1DBA, code $5A's entry $1F22 = $6000 BCD) (corrected by verification: was
    "points_table $1F22").
- **$2C v2** (obj_2c $B606, ed209_actions $B946):
  - its first 48 ticks ($30) facing = variant & 1 = right, then action = variant = 2: walks right first;
  - range $B76C[2] = 144 (REA read: 0, 208, 144); a stride every 9 ticks;
  - ED-209's gun ($B772): a 64-tick cycle, aims at 32, type-5 shells (speed 22, his loss 4) at 32, 28 and
    24, none while walking left (v2);
  - no smoke or retreat at 0: the explosions' script $50BC (118 ticks);
  - 1,000 points (code $5C = $1000).
- **MAME w2**: $2C paced x 287-431, $2A x 591-735; $2A fell 50 -> 21 under his standing shots (first loss at tick 268,
  21 at tick 2564, 20 at tick 2590; V w2/trace.txt) (corrected by verification: was "ticks 120-2580"). Their boxes never overlap (I: $2C to ~501, $2A from ~541), but together they span ~247-785,
  wider than a view: the free camera is part of the play (camera seen at 387, 512, 256, 486:
  ARCADE_ANALYSIS "Map 6").
- **Frames** (V frames6.py): $2A 8 frames 99-115 x 121-127, 48,707 opaque px, 15 colours, palette 1;
  $2C 8 frames 96-112 x 106-112, 40,117 px; ED-209's gun 3 frames (64 x 32, 48 x 48, 32 x 64). In map 6
  palette 1's entries 8-15 differ from map 1's (olive; ARCADE_ANALYSIS).

**VRAM (bytes; 4 bpp; 128 B a line):**

| Item | 80 % | 2/3 |
|---|---|---|
| $2A one frame (box avg 13,252 px) | 4,241 | 2,945 |
| $2C one frame (box avg 11,116 px) | 3,557 | 2,470 |
| all 8 frames, one facing, both + gun 2 KB | 64,400 | 45,300 |
| caches (union box + 13-px stride) x2 + one shared scratch | 16,400 | 11,400 |
| **all frames resident** | **80,800** | **56,700** |
| **two frames each (streamed)** | **34,000** | **23,600** |
| **one frame each (streamed)** | **26,200** | **18,200** |

Free in the fight (I, F5_DESIGN 6.8):
- **V9958 and turbo R, the arena plane**: at camera y 256 the rings hold world x 256-767, y 256-511: the
  whole arena. The free camera is then R#26/R#27 only, and the tile cache is not needed: page 2 + lines
  768-838 = 41,856 B free (50,048 with lines 864-927: map 6 has no $02). The ring's missing columns (up to
  256 cells, ~300 ms) fill during the 64-tick wait before the spawn.
- **V9938**: page builds go on (F5 6.5: ~370 ms each, every ~0.55 s while he walks); the tile cache stays
  (126 cells, lines 512-639). Free: lines 640-838 = 25,472 B (33,664 with lines 864-927).

So 80 % with all frames resident does not fit anywhere (question 10 confirmed). **Proposed**: V9958 at 80 % with two frames a robot (34.0 KB of 41.9); V9938 at 80 % with one (26.2 KB of
33.7: the next frame loads after the stride's job, a flash during a load waits); or 2/3 everywhere
(23.6 KB).

**Streaming**: both robots need 7.8 KB per 9 ticks (0.87 KB a tick), under ED_CHUNK (1,024 B, V
ed209.asm:31) (corrected by verification: was ed209.asm:36). Mirrored loads (40 T a byte) cost about 35 kT a tick, 29 % of a 119 kT Z80 tick (I);
unmirrored (OUTI, 18 T) 13 %. Recommended: both facings in ROM for $2A (it turns at every stomp, +8 banks),
one facing for $2C (it turns only at its range ends).

**VDP time (I; F5 6.5's rates: HMMM 8-10 us a byte, LMMM 7-15 us a pixel)**: a robot's stride job is its
cache to the scratch (43-54 ms), its slabs by LMMM TIMP (39-83 ms) and the scratch onto the ring
(43-54 ms): **125-190 ms**. Two robots in a stride period (313 ms at the arcade's pace, 360 ms at 25
ticks/s) need **70-120 % of the VDP**, plus a job per hit flash; 49-85 % at 2/3. On the V9938 the builds
come on top (movers parked in builds, b3b). Unknown 4 decides.

**Code and ROM** (I): logic 2.5-3.5 KB in a boss bank, as boss4.asm. ROM: 0 extra banks with map 5's $2D
and map 1's ED-209 sets reused, +7 in map 6's own palette 1 (FULL_PORT_PLAN 8.8), +8 for $2A's second
facing.

**Risks**: tearing (no spare page on the plane: copy a scratch while the beam is below its box, F5 6.6);
flashes doubling jobs; turrets under the arena (unknown 5); the lift out of the arena (unknown 2).

## 6. MAME reference

- `mamewalk6.lua`: tools/mamewalk.lua plus `MAMEWALK_TELE="from,to,x,y"` (RoboCop pinned) and
  `MAMEWALK_TELECAM="x,y"` (the camera pinned too). w2's run: `MAMEWALK_ROUND=8 MAMEWALK_POKE=energy,clock
  MAMEWALK_TELE=20,200,560,488 MAMEWALK_TELECAM=432,256 MAMEWALK_TICKS=2600 MAMEWALK_SNAPEVERY=40
  MAMEWALK_DIFF=hard`, the Makefile's MAMEENV and MAMEHEADLESS, `-seconds_to_run 300` (96 s). Round 8
  starts with `MAMEWALK_ROUND=8` (line 0 at frame 290, V w1/run.log).
- `w1/`: the pin only. The camera held at (256, 760) (unknown 1).
- `w2/`: both pins. $FFB540 = $0F at tick 21, $FFB3CD 1 at tick 52, robots at tick 84 (corrected by
  verification: was "boss point at tick 60, robots by 120"); trace.txt has their walks, energies and shots.
  snap/t*.png show the robots and the ENEMY bar, but **the scenery is wrong** (1F's office: the pinned
  camera does not redraw the BAC06 layers). RoboCop could not walk after the pin; his shots worked.
- `type{18,2A,2C,17,1F}_frames.png`: right shapes, colours from stagepal6's level-start dump.
- Earlier: build/mame/stage6, build/mame/stagepal6, build/level/stage6_*.png.

## 7. Look questions (previews first)

1. Map 6's palette: (a) dark green 010 kept, or (b) the lamps' blue 245.
2. The robots in map 6's own palette 1 (olive, +7 banks), or map 1/5's sets reused.
3. Question 10: 80 % everywhere (one frame slot on the MSX2) or 2/3; a preview of both scales beside MAME.
4. The lift cage (32 x 80) and the laser beam in map 6's colours.

## 8. Unknowns and how to settle them

1. **The camera gate at y 760**: REA on player_camera $18772 and task_06 $4170; a MAME write watch on the
   camera's bound.
2. **The camera leaving the arena in the fight** (the x-288 lift down, locks cleared): REA, or a pilot.
3. **A true picture of the arena and the fight**: a pilot (`mamewalk_map6.lua`, as mamewalk_map2.lua)
   riding the six lifts, energy poked; snapshots and a palette dump at the fight (point 6).
4. **ED-209's job length in the port** (openMSX profile of ed_job in map 1, Expert and an MSX2+): sets
   80 % or 2/3.
5. **Turrets under the arena** (y 543, inside $1F's 256-px margin) firing into view: w2's P lines, REA
   obj_1f.
6. **Palette 1 at the fight**: a palette dump at w2's tick 300 for the robots' conversion.
7. **RoboCop frozen after the pin** (w2): matters for the route only.

## Verification

Independent check, 2026-11-22: REA (the shared Ghidra session on maincpu.bin, sha256 cfcced63..., no rename)
on $C1E8, $BFF0, $C048, $C0CA, $C162, $BF90, $B606, $B688, $B772, $5C00, $5E18, $8EDC, $980E, $6B4A and the
tables $8F98, $8FF6, $BDBC, $BE06, $C0C4, $5ED0, $4B74, $599C, $1E1A-$1F2D; the pointer chain $6BB6 -> $6EDE ->
$6F92 and $B76C, $C1DC, $B946, $3BF0 read from the same file; tools/mapinfo.py and tools/spawnlist.py --stage 6
re-run into SP/verify/F11_map6/; the w1 and w2 traces parsed by script; the port's files by grep. No MAME run
(the dossier's captures were enough; the lasers stay out of view, frozen, in both runs).

- **Claims checked**: 102 (every number in the section 3 and 5 type and boss tables, 46 V claims against
  REA, 9 against the MAME traces, 11 against the port's files, the VRAM, free-space and streaming arithmetic).
- **Confirmed (V)**: boss6_spawn's records (types, positions, D2/D4, +$1E 8 and 5); energy_by_difficulty
  ($5E18, class 2 for $2A and $2C at $5ED0): 25/50/50/75 and 15/30/30/45; $2A: actions $BFF0/$C048/$C162,
  120 ticks (v1 64), facing left, stride vx -+16.0, robot_stride5 (+$1C 4, frames 1-8 by velocity vs facing),
  +$1C 8 for v2 (strides every 9 ticks in w2), range 144, fire at +$1C == 4 on frames 1 and 5, type 8 at speed
  64, type 7 D6 $0718 from $BE06 + (-40, -34), direction $0B/$0D, 6,000 points; $2C: 48 ticks, facing right,
  action 2 first, range table 0/208/144, gun cycle 64 with shots at 32/28/24, D6 $0516 (type 5, speed 22),
  none in action 1 for v2, the smoke and retreat only for v1, 1,000 points; w2: x 287-431 and 591-735, shot
  types/speeds 7/24, 8/64, 5/22; $18: +$29 1, frozen out of view ($935E), laser_times 60/90/30 then 12 x 1,
  laser_frames 1, 2-5 x 3, sound $27, +$27 1/3, armoured, touch loss 10, 500 points; t02_map6's whole sequence;
  the map (size, origin, starts, camera range, locks, six lifts); the spawn list (82 records, every count, the
  $1F/$1C/$11/$0F/$17/$18 fields); the award (code $35 = 60,000); 126 cells; m27 has stages 2 and 4 only; no
  map 6 code and no $1F/$1C/$17/$18 handler in msx/; the cited port lines (enemies.asm:470/1409,
  pground_far.asm:94-95, far10.asm:265-266, mkrom.py:447); the VRAM table and the free-VRAM sums.
- **Wrong and corrected (8)**: w1's hold (2,522 ticks from tick 79, not 2,600); w2's timeline (locks at
  tick 21, robots at 84, not 60/120; sections 2 and 6); thugs at doorways 9, not 8; "obj_step3 $4B74" (the
  armour table; obj_step3 is $4A40); "points_table $1F22" (the table is $1DBA); ED_CHUNK at ed209.asm:31,
  not 36; the laser's cycle order (the beam comes first, then the wait); $2A's loss span in w2 (first loss
  at tick 268, 21 at 2564, 20 at 2590).
- **Unconfirmed, downgraded to I (1)**: the laser's pieces in palette 4 (the records set +$13 = $0A).
- **Clarified**: "-10" for the type-8 shot is his loss (huc_proj_damage, per sym, not re-read); the walk's
  "home" is where each walk began.
- **Not re-checked** (left as written): the frame sizes, pixel counts and colours (frames6.py); the camera
  gate's cause and $193FA/$19388; the explosions' script length ($50BC, 118 ticks); no police car; the
  palette strings, time, tune and intro (FULL_PORT_PLAN); the camera positions quoted from ARCADE_ANALYSIS;
  the VDP job times (I by design).

**Verdict**: implementers can rely on it. Every gameplay number in the type and boss tables matched the
code. The errors were in the MAME timeline, one count, labels and one line number. The laser's cycle order
is the one correction that changes the code: start with the beam. Note that a group's first beams can then
coincide, which is the "three beams at once" risk in section 4.
