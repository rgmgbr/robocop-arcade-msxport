# F12 dossier: map 7 (round 9), the OMNI tower and the president's rescue

Research of 2026-11-22. V = verified (REA address, MAME capture file and frame, or file:line); I =
inferred. REA had no functions at $27's action bodies ($C4D8-$C6C8): those were read from the same
maincpu.bin with capstone (build/dossier/F12_map7/m68dis.py), after REA's
read_bytes of the jump table $C4B4 (9 longs). Seed suggestion: add $C4D8, $C4F8, $C514, $C57C,
$C58E, $C5BC, $C616, $C63C, $C692 (v27_act0-8) and $BDC6/$BE06/$BDB0 (v25 tables) to
analysis/main_68k.sym; and move v25_act2 from $BE38 to $BE32 (the table's entry; see 4).

## 1. Summary: the steps

| Step | Work | Checks | Calls |
|---|---|---|---|
| F12a: the climb | Map 7 into the ROM: `MAPS` += 7 (Makefile:134), regenerated stage7 scenery in palette (a) (8.6) with its solids (the $11 bar), spawn7, st_tab rows (tune 7, 5 minutes: tools/mkrom.py:710-711, start row :761), the 7 lifts with the checkpointed long lift (lf_tab, lf_check: msx/lift_far.asm:187), the lifts' cage picture (option A, shared with map 6), map 7's type bank (ty_m7: the F10/F11 types $1F, $1C, $18, $17, plus $01 v1/v4, $1D, $11) | the shaft walked in openMSX beside MAME (lift stops, checkpoints, camera y), 35 turrets under the still slots and EB_N, ticks a second on MSX2/MSX2+ | 120-140 |
| F12b: $25 and $26 | $25 on ED-209's engine (its 8 pod bodies, ED-209's gun cells), walk 208 px each way with stomp stops, the gun burst, the lob, the homing missile $26 in sprites, the boss point and its locks, task_01's fade and tune 2, ENEMY bar and voices, the death script, tune 9 | timings against run4/run6 logs (below), VRAM, tearing on the still camera, the reload at turns | 130-150 |
| F12c: $27, $28 and the rescue | the kidnapper (VDP actor, the $03 taker's machinery) and the president (hostage slot, $04's), the drag, the shield rule, the lean-out window, his pistol, sub-states 5/6, end states with task_09's rescue (no jingle), hand-off to the ending (F13) | MAME vs port: positions by tick, his shots, rescue distance 48, the order of sounds | 100-120 |
| F12d: audit and test build | section 3.1's fidelity audit record by record, speed of each scene, the test build with notes | section 4's checks | 80-100 |

## 2. The map

- **Size (V, tools/mapinfo.py run, build/dossier/F12_map7/mapinfo.json):** block map 3 x 6 blocks of
  256 px from world (256, 256): row 0 used across (x 256-1023, y 256-511), rows 1-5 only the first
  column (x 256-511, y 512-1791). An L: a 256-wide shaft 1,280 px tall, then a 768-wide row on top.
  Camera x 256-768, y 256-1536; start camera (256, 1520), RoboCop (384, 1760), anchor y 16.
- **Scroll path:** up the shaft on 7 lifts (V mapinfo): (480, 1768-1656), (288, 1656-1528),
  (480, 1528-1400), (288, 1400-1272), the long checkpointed lift (384, 1272-760; levels 1144, 1016,
  888; step-back levels 1272, 1144, 1016, 888), (480, 760-632), (288, 632-488); then right on y 479.
- **Camera locks (V REA t02_map7 $98B8-$99E4):** at camera x >= $200: $FFB540 |= $0F, $FFB3D1 set
  (task_01's fade, then $38). MAME stops the camera at x 515 (V run4/log.txt frame 1476). With $25
  and every $0E gone: sound $39, $FFB3CD 5, $FFB540 = 4 (right free); at camera x $300 bit 4 set
  again (corrected by verification: was "bit 4 set again"; it is value 4, bit 2, ORed in every tick from camera x
  $300, a no-op in run6: $FFB540 stays $04 from frame 2914 on, V run6/log.txt; "right free" is I). The
  camera stays at 768 (V run6 frame 3150), the map's camera range maximum (V mapinfo.json camera_range).
- **Boss point:** camera x $200; no spawner: $27's action 2 spawns $25 (V $C52E).
- **Time and tune:** 5:00 (V tools/mkrom.py:711), tune $37 = MSX tune 7 (V :710); $38 at the boss
  point (V run6/sound.txt 1599), $39 after $25 (V 2912), $33 the ending's (V 5273).
- **Palette:** option (a) chosen by the main thread (FULL_PORT_PLAN 8.6): 010 000 321 555 012 111 222
  333 122 654 344 500 421 211 221 141.
- **In the port (V):** build/conv/stage7.{map,til,pal,gnd,png} exist (2026-11-16, before the solids
  and palette (a): regenerate); build/rom/spawn7.inc (75 records); st_tab rows for map 7 in mkrom;
  but map 7 is not in `MAPS` (Makefile:134) nor `M27MAPS` (:162); ty_maps' map 7 is ty_m0
  (msx/far6.asm:1790); lifts.inc holds map 4's only (mkrom builds map 7's once it is in st_rows,
  tools/mkrom.py:809); the lift picture is map 4's platform (msx/liftvdp.asm); the cage is not
  converted.

## 3. The spawn list (V tools/spawnlist.py on $10708, build/dossier/F12_map7/spawn7.txt)

75 records:

| Type | Count, variants | Engine today |
|---|---|---|
| $1F wall turret | 35, v1 (+$1E 5, energy 2) | not yet: F10 (map 5) |
| $01 thug | 12: v1 x9 (palette 10), v4 x3 (palette 12; two with first action 255 and +$1A 128 / 160, one with action 0) (corrected by verification: was "+$1A 160") | yes (msx/enemies.asm, obj01.asm) |
| $1C dome robot | 11, v1 (palette 14, energy 8) | not yet: F10/F11 |
| $18 ceiling laser | 9: v1/v2/v3 x3 (groups of 3 at y 1647, ... 623) | not yet: F11 (map 6) |
| $1D bald thrower | 4, v1 | yes (msx/thrower.asm) |
| $17 floor spike | 1, v3 (draw list 3) | not yet: F10 |
| $11 bar | 1, v1 at (391, 439), energy 8 | yes (msx/solids.asm:31-40) |
| $27 kidnapper | 1 at (736, 479), trigger x 720, +$1E 1, energy 1 | new |
| $28 president | 1 at (736, 479), energy 32 | new |
| $25 (spawned) | by $27 at (832, 479) | new |
| $26 (spawned) | by $25 | new |

The records run bottom to top (trigger y 1759 down to 383), then $11, $27, $28 (records 73-75,
$10DC8-$10DF8). The list is strictly ordered: a teleport past the shaft holds the spawner on a shaft
record (V run3: $27 never came until $FF8DCC was moved to $10D50).

## 4. The new types

### $27, the kidnapper (obj_27 $C45C; actions $C4B4, 9 longs; V)

- Every tick: facing = RoboCop left of him; while his action is not 1 and $28 lives, $28's x speed =
  his (the drag).
- 0 ($C4D8): drawn, frame 1, $FFB758 = self. 1 ($C4F8): waits until |camera x - x| < 224.
- 2 ($C514): spawns $25 at its first tick, walks right 2.0 a tick for 256 px, frames 1-3 every 3
  ticks (V run4 frames 1474-1732: 736 to 992).
- 3 ($C57C): waits for camera x == $300.
- 4 ($C58E): +$27 = 4 (gravity, no target), sound $41, 48 ticks (V run6 3150-3246).
- 5 ($C5BC): walks left 1.5 a tick for 16-47 ticks ($FF8008 & 31 + 16), frames 1-3.
- 6 ($C616): stops 8 ticks, fires once (obj_muzzle + proj_spawn: type 1, speed 22, his loss 2,
  sound $0F; V sound.txt 3310).
- 7 ($C63C): walks right 1.5 until x > camera + 224 (V: back to 995).
- 8 ($C692): frame 4 (crouched out beside the president, on his left, to fire: V run6 snap 0076, frame 3396;
  corrected by verification: was "leaning out over the president"), 16 ticks, fires once,
  +$27 = 5 (a target): the only window he can be hit; then action 5.
- Points 0 (V points_table code $57 at $1F16 = $1DBA + 4 x $57; corrected by verification: was "$1F0E+4",
  which is $26's 200); energy 1 (record; class 0). Dying: frames 8-9 seen (V run6 4388-4432). Not in
  objs_end_clear's list: $5F4C[$27] = 0 (corrected by verification: was "$5F4C[$27] 1"; REA read_bytes
  $5F4C: the table is indexed by the type byte itself ($5F2C), its 1s are $1E and $26, its 2s $13 and $24;
  ARCADE_ANALYSIS:1325 reads it as type - 1 and is off by one). His body goes with his death script (I).
- Pictures: 7 frames, 5,714 opaque px, box 16,896 (V budget.json): about 50 x 48 a frame, palette 2
  (ARCADE_ANALYSIS:1387); draw list 1 (behind RoboCop).

### $28, the OMNI president (obj_28 $C6CA; V)

- Held: frames 5-6 every 9 ticks (V run4: every 18 frames). Shield rule from $27's action 4 on: +$27
  1 (stops his shots) unless $27 shows frame 4, then 0 (V run6: 01/00 in step with the lean-out; 594 rows
  of actions 5-8, no mismatch).
- $4CC8[$28] 0: he stops shots and takes no damage (ARCADE_ANALYSIS:1228). t02_map7 still zeroes
  RoboCop's energy ($FFB242) if he is gone (V $98D8-$98E6).
- At $27's death: t02_map7 sets his +$27 0, frame 1, facing 1, sub-state 6 and $FFB235 = 1, $FF8FB9 bit 0
  cleared (the clock stops and proj_spawn makes no more projectiles: stage_clear_go's flag), no $C0/$01
  (V $98FC-$991A, $99D4-$99DC; corrected by verification: was "the fire stopped ... $98FC-$9934":
  $991E-$9934 is the camera $300 branch). In end state 4, v28_walk ($C780): to RoboCop at 1.5,
  frames 1-4 every 5 ticks; end7_rescue ($C894) drives RoboCop's joystick to him; within 48 px the
  state advances and he stops (+$47).
- 9 frames, 4,787 opaque, box 15,104 (about 32 x 52), palette 5 (ARCADE_ANALYSIS:1388); points 0.

### $25, ED-209 with a missile pod (obj_25 $BA9C, actions $BE94: $BABA, $BB22, $BE32; V)

(Corrected by verification: was "$BE38". REA read_bytes $BE94 = 0000BABA 0000BB22 0000BE32; action 2
starts at $BE32 with `tst.w $1A(a0); bne $BE44`, the guard that sets +$1A and the start x once. The
sym's v25_act2 label at $BE38 is 6 bytes inside it: entered there, the start x would be reset every
tick and he would never turn back.)

- spawn_25 ($C75E): v1 at (832, 479), palette 1, energy 60 (class 2: 30 on Easy), draw list 1;
  8,000 points (V $1F0E: 00 00 80 00).
- 0: 48 ticks, the gun at (x + 35, y - 74), +$27 3, ENEMY bar ($3418). 1: left, a 16-px stride every 5
  ticks for 208 px ($BF90 robot_stride5: +$1C 4); 2: right, the same. MAME: 832 -> 624 (frame 1836) -> 832
  (2112), action 1 again at 2162: a round trip of 592 frames (V run4 1570-2162), about 296 ticks (I: 2
  frames a tick assumed).
- The gun ($BB84): every 48 ticks; at count 32 aims (obj_dir16 from y - 80, table $BDC6: facing,
  direction, gun frame), fires at 32, 28, 24: three type-5 shells, speed 22, loss 4, sound $28 (V
  sound.txt 1600/1608/1616).
- At a stomp in frames 1 or 5 ($BDBC): stops 24 ticks; 3 ticks before the end ($BCB6): if RoboCop is
  144 px or more away (or variant 2), a $26 from one of three tubes in turn (+$40: offsets -36/-46/-56,
  -14), else a type-7 lob, speed 24, loss 6, direction $B or $D, sound $14 (V $BD54-$BDAA, sound.txt
  1818).
- Sounds: $20 at the stomps only (V: robot_stride5 $BF90 calls $B9BC, which plays $20 when $BDBC[frame]
  is 0, frames 1 and 5; run4/sound.txt 1600, 1688, 1776, ... about 88 frames apart; corrected by
  verification: was "stride $20"), voices $44, $42, $4E by the lit ENEMY cells (V sound.txt 1631, 1727,
  1919).
- Pictures: 8 frames, 48,652 opaque, box 100,442 (V budget.json); 12,555 px a frame (plan 1).

### $26, the homing missile (obj_26 $C24C, draw_26 $C3F2; V)

- Energy 1, palette 1, draw list 3, +$27 3 (shootable, touches him), 200 points (V $1F12).
- Launch: sound $21 (V sound.txt 1642), direction 12; every 5 ticks it turns one sixteenth towards
  RoboCop's y - 32 (y - 48 while $FFB249 = 4; variant 2 aims at the launch-time spot); speed 24 x
  proj_dirs' unit. MAME: 4.5-6.3 px per 2 frames, rising to y 319, then curving down at him (V run4
  1644-1760). Dies after 256 ticks or in solid ground, through $4D52 with 240 (sound $25 at its
  explosion, V 1768).
- Frames: direction + 1, + 16 when bit 0 of $FF800B (the low byte of the tick counter $FF800A,
  wait_vbl1 $17BA) is clear: the flame alternates every tick (V $C38C-$C39A; corrected by verification:
  was "+ 16 on odd frames"): 32 frames of 16 x 16, 2,440 opaque (V); a launch flash ($3ACE0, 4 frames,
  one every 2 ticks, V $C39E-$C3B8) at the launch spot (+$3A, +$3C).

### The MSX techniques (8.7/8.8's plan, the engine's machinery)

- **$25:** ED-209's engine (msx/ed209.asm) with its own 8 bodies and ED-209's gun cells, on the still
  camera (515), page-2 home as map 1's ED-209; one facing mirrored while loading. It turns (the aim
  table sets +$14): ED-209's rule, the old facing shown during the reload (I). 3.5 banks, code ~0.5
  KiB.
- **$26:** hardware sprites, 2 layers, at most 3 at once (I, 8.8); 16 directions x 2 flames; left
  directions mirrored (I: 9 unique directions). Projectile slots: EB_N 6 (8.10). 0.3 banks.
- **$27:** a VDP actor with the $03 taker's machinery (tools/msxtaker.py, TK27), the street slot;
  **$28:** sprites in the hostage slot outside the cap, as $04 (msx/far6.asm tr_04). Side by side
  they need about 5-6 columns x 2 layers: over 8 a line in sprites (I), hence the split. The camera is
  still (768) during their fight. 0.9-1.2 banks, code ~1.5 KiB.
- Shared: type 1 and type 7 projectiles exist (types 5 speed 22 too); speed 24 is new for the lob
  (8.10).
- **Risks (I):** VRAM with the map's scenery cache and the lift cage (page 2 free once the camera is
  locked); $25's turn reloads; 35 turrets plus 11 robots on a tall map (the cap, still slots).

## 5. The set piece: the order of events (V run4, run6)

1. Camera x 465: $27 and $28 spawn at 736; camera 513: $27's action 2, $25 at 832 (frame 1476).
2. Boss point: fade (sounds $C2-$DE, $03), $38 at 1599; $27 drags $28 to 992 by 1732 and waits.
3. $25's fight: 48-tick start, strides, bursts, missiles when far, lobs when near.
4. $25's death: 30 explosions (corrected by verification: was "32"; actions 3-32 are 30 steps, log
   frames 2680-2902, 30 requests of sound $25 in run6/sound.txt 2678-2892), then $39 (2912), sub-state 5
   (2914), camera free to 768 (2918-3150).
5. Camera $300 (3150): $41; $27 cycles 5-6-7-8 (one cycle 128-180 frames: the gaps between every second
   $0F in run6/sound.txt 3310-4286; corrected by verification: was "140-160"; by the code 2 x (16..47)
   + 24 ticks, I): two pistol shots a cycle,
   a 16-tick lean-out at x 995 where he can be hit; $28 shields otherwise.
6. $27 dies: sub-state 6, end states 1, 2 (voice $4C at 4562), 3 ($9B84, 45 ticks, no jingle), 4
   (the rescue, 4656), 6 (4720), 7 (5196; sound $C0 at 5195, V run6/sound.txt), then the ending (the
   STAFF roll, tune $33 at 5273).
   Sounds $4A (4514) and $4B (4866) unidentified.

## 6. MAME reference

Route: build/dossier/F12_map7/m7boss.lua (MAME 0.289 headless, env M7_*; run from a fresh folder):
the stage tap forces map 7; after the start, RoboCop is held 40 px under the view while the camera
climbs (forced 6 px a frame after a 20-frame stall); at the top he is put at (470, 470) and the
spawn pointer $FF8DCC is set to $10D50 (records 68-75); a bot walks right, keeps 200 px from $25
(700 frames), then 100 px; his energy is written back to 56. **Shortcut:** the bot's shots never hurt
$25 or $27, so run6 sets their dying flag (+$16) after 1,200 frames (`forced_kill25`,
`forced_kill27`): the death scripts and the end then run as the game's.

**The route's forced camera moves leave the layers behind (F12c11, V).** The route writes the camera's y
($FF8F7E) by hand when it stalls; the tile layers move only with the camera's per-frame delta: FUN_4312
($4312) adds $FF8F7A to the camera and to the front's y ($FF8F84 -> $FF84A2), FUN_44D4 to the back's
($FF8F94 -> $FF8932), and FUN_2358 starts them equal. run4-run6 made 12 such moves of 6 px
(snaps.txt `teleport_done_forced12`), so from the first one on their layers stand below the camera, 72 px
at the top floor: $FF8F84 = 328 with the camera at 256 (F12c11's run A), and tools/levelmap.py --check
puts run6's snap 0076 at world y 336 (camera + 80) instead of camera + 8. Their pictures show the
scenery 72 px too high against the sprites: the characters seem to walk in a black strip under the olive
band. In the game the layers never leave the camera: with the route's moves applied to $FF8F84 and
$FF8F94 too (F12c11's m7sync.lua, M7_SYNC=1), the snaps put the front at camera + 8, as at the starts of
maps 3, 4 and 6, and the characters stand on the band, as in the port (its view: the arcade's lines
48-247, 40 rows under the snapshot's top). Any check of the scenery against run4-run6's pictures past
the long lift is off by the moves made so far (sprites against sprites are not: both follow the camera).

| Capture | What |
|---|---|
| run4/log.txt, sound.txt | the drag, $25's first 3,000 frames, the first missile's track |
| run5/ | the same with facing fixes (shots still harmless) |
| run6/log.txt, sound.txt, snaps.txt, snap/robocop/*.png, spr_*.bin, pal_*.bin | the whole set piece to the ending; snaps 0006 ($25), 0013 (missile), 0076 ($27 leaning out), 0133-0140 (rescue), 0144+ (ending) |
| pair_fight.png, quad_end.png | $25 with missiles and shells; kidnapper/president, rescue, ending |

Artifact: in run6 $27 was killed while walking left, so $28 kept his 1.5 px drag speed and slid off
the view (4434-4656); a real kill comes in action 8 (speed 0).

## 7. Look questions (previews first)

1. $25's pod bodies in palette 1 with ED-209's map 1 colours, 100 % or 80 % as map 1's.
2. The kidnapper (olive suit) as a VDP actor and the president (blue suit, white hair) in sprites.
3. The lift cage of maps 6-7 (32 x 80, option A).
4. The missile $26 in 2-layer sprites and its launch flash.

## 8. Unknowns and how to settle them

- **Hit boxes:** why straight and up shots never damaged $25 or $27 (runs 5-6): read obj_step3 with
  $D334[$24], [$26] and the shot heights in REA; a MAME scene with jump shots.
- **The camera's clamp at y 1264** when he was put above it (run2): read player_camera $18772 and
  FUN_193FA's checkpoint state in REA; the port's camera must keep the same floor.
- $28's death path (who could remove him); $4A, $4B, $41's identity (`make sound` dumps); at most how
  many $26, shells and turret shells at once (a MAME count over a real climb); the tick rate along the
  climb (8.9 gives 2.1-2.7 frames a tick); $25's turn frequency (reloads) in a real fight. $26's touch
  loss: settled by verification, 10 (V bytes $599C+$23..$28 = 04 04 0A 0A 00 00: 10 whether the table
  is read by type or type - 1).

## Verification

Independent check of 2026-11-22 (another agent; no openMSX, no new MAME run: the dossier's own captures
were re-read with a script, SP/verify/F12_map7/chk.py). Code: REA (Ghidra, the shared session on the same
maincpu.bin, identical by `cmp`): read_bytes $BE94, $5F4C, $1F0E and t02_map7's pseudocode ($98B8), plus
a capstone listing of the same file for $BA9C-$BFD0, $C24C-$C8EE, $5EFE-$5F4A, $6B4A-$6BB4, and the
tables $C4B4, $BDBC, $BDC6, $BE06, $BDB0, $5ED0, $4CC8, $599C, $70C8 and muzzle_table's entry for $27
($6BB6 -> $6BD6 -> $6CAE: dx 36 / dy -46 in frames 1-3, dx 50 in frame 4, speed 22, direction 0).

- **Claims checked:** about 115: every number in the type tables of 3 and 4 (energy, points, speeds,
  timings, sounds, counts, addresses), 48 code claims ($27's nine actions and every-tick drag, $28,
  spawn_25, $25's actions, gun, stomp, missile and lob, $26, t02_map7, v28_walk, end7_rescue), 30 MAME
  claims (run4/run6 logs and sound.txt: camera 515 at 1476, $27 736 -> 992 in 1474-1730, $28 every 18
  frames, $25 832 -> 624 -> 832, $41 at 3150 and action 4 3150-3244, the shield in step over 594 rows,
  end states 4434/4436/4564/4656/4720/5196, all 13 sound frames quoted, the missile track 1644-1770, the
  slide 4388-4656), 19 port file:line claims (Makefile:134/:162, mkrom.py:710/711/761/809,
  far6.asm:1790 and tr_04, lift_far.asm:187, solids.asm:31-40, the stage7 conversions of 16/11,
  spawn7.inc's 75, lifts.inc map 4 only, liftvdp.asm's platform and no cage, EB_N 6 in ram.inc:185,
  msxtaker.py's TK27, ed209/enemies/obj01/thrower present, no $1F/$1C/$18/$17 handler in msx/), and the
  data files (spawn7.txt counts and records, mapinfo.json, budget.json, palette (a) at
  FULL_PORT_PLAN:4264).
- **Wrong, corrected in place (10):** $25's action-2 entry ($BE38 -> $BE32); $27's points address
  ($1F0E+4 -> $1F16); $5F4C[$27] (1 -> 0; the table is by type, ARCADE_ANALYSIS:1325 is off by one);
  $25's death explosions (32 -> 30); $27's cycle (140-160 -> 128-180 frames); $FFB540 at camera $300
  ("bit 4 set again" -> value 4, a no-op); $25's $20 (every stride -> the stomps only); $26's flame
  parity (odd frames -> the tick counter's bit 0 clear); $27's frame 4 (over -> beside the president);
  the $01 v4 records (+$1A 160 -> 128 and 160). Also tightened: the V range of $27's death branch
  ($98FC-$991A, $99D4-$99DC) and "the fire stopped" (= $FF8FB9 bit 0: the clock and proj_spawn).
- **Added:** $C0 at 5195; $26's touch loss 10 (was an unknown); seed note for v25_act2.
- **Unconfirmed, now I:** "about 296 ticks" (the frames are V; 2 frames a tick assumed); "right free"
  for $FFB540 = 4. Not checked: the opening line's "REA had no functions at $C4D8-$C6C8"; the cell
  counts and bank estimates of the MSX techniques (already I or the plan's); the snaps other than 0076.
- **Elsewhere, not edited (outside this dossier):** analysis/main_68k.sym puts v25_act2 at $BE38 (it is
  $BE32) and says $26 turns "every 4 ticks" (the code, $C2CE: +$1A = 4, turns every 5 ticks, as this
  dossier says); ARCADE_ANALYSIS:1325 reads $5F4C as type - 1 ($1F and $27 should be $1E and $26).
- **Verdict:** reliable for implementers after these corrections. Every behaviour the steps depend on
  ($27's script, the shield, $25's walk, gun, stomp and missile/lob rule, $26's homing, the end states,
  the port's starting point) checked out in the code and the captures; the errors were addresses,
  counts and wording, none of which changes the design of F12a-F12d. Use $BE32 for $25's action 2.
