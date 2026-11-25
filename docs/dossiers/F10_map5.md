# F10 dossier: map 5 (round 7, OMNI headquarters)

Research for step F10 (2026-11-22). V = verified (REA address, MAME capture and tick, file:line), I = inferred.
Type numbers are the arcade's; "walk1" is this dossier's MAME walk (section 6).

## 1. Summary: the steps

Map 5 has 84 records. Seven of its twelve types already run in the port ($2B, $01, $02, $1D, $0F, $08, the car).
New: $1F, $17, $1B's map 5 frames, $1C, the mirrored stair flight $0A, the flamethrower (+$1E 6) and the boss $2D.

| Step | Work | Checks | Calls |
|---|---|---|---|
| F10a, the look | `make m27level STAGE=5`, map 5 in M27MAPS; palette preview (8.6's candidate); the car; solids (crate 7 weapon 2, two crate 8s energy +10); $0A v7/v135 as tiles (levelprops: map 5 in SCENERY_STAGES, mirror bit 7); an an_update list (the car's light and three $1B) | against walk1's snapshots; the colour rule; worst window's tiles and V9938 cache misses; gate courses e_m5/e_n5 | 110 |
| F10b, the fixed fighters | $1F (10) and $17 (3) as animated tile cells, logic in a type bank; $17's armour; a speed per projectile type (16, 24, 32 beside 22, 64); type-5 shells | numbers against REA (section 4); walk1's bursts (3 shells 4 ticks apart, 120 + aim); spike cycles 118/88/58; the phase kept through column jobs | 120 |
| F10c, the crowd | the flamethrower (type 6, loss 10, $11) for $01 v1 and $02 v2; $08's squadron under the user's cap (question 1: one up-high slot, or the N-slot mover, F5_DESIGN 6.2); $1C on the mover, its bombs as play-field grenades | records against walk1's timeline (waits, drops); ≤ 8 sprites a line, no layer lost; ticks a second in the crowd (arcade 14-15) | 150 |
| F10d, the boss | $2D in its own boss bank (boss5.asm, st_bbank) on boss4's page-flip job; 8 bodies one facing, mirrored while loading; states 0-2, stride, type-7 lob, type-8 shot; bar, voices, map 1's end states | walk1's fight (strides, 20-tick shots, 787 ticks at Normal); turn reloads; no tear; VDP time with the crowd alive | 140 |
| F10e, the audit | 3.1 item 4 record by record; pace on MSX2/MSX2+ (no hold); test build with notes | 3.1's list | 100 |

About 620 calls. F10b and F10e can fold into their neighbours (I: about -60).

## 2. The map

- **Size and path (V build/conv/maps.json "5"):** 96 x 16 cells from world (256, 256), 6 x 1 blocks all used;
  camera x 256-1536, y 256 fixed; RoboCop starts at (384, 480).
- **Locks (V maps.json, table $2FC4):** grid rows `000044444400`, `444444444444` (bit 2: left locked): right only.
  $FF8FA9 0E from tick 1, 0F at the boss point (V walk1 ticks 1, 629).
- **Boss point (V t02_map5 $977A, walk1):** camera x $600 = 1536, its last x, at tick 629. $2D v1 at (1856, 479)
  by boss5_spawn $C22A and tune $38 at tick 692.
- **Time, tune (V FULL_PORT_PLAN 1; tools/mkrom.py:710-711):** 4:00, $33 (MSX tune 1), boss $38.
- **Palette:** the build has stage 1's (build/conv/stage5.pal; plan 3.1). Arcade dump build/mame/stagepal5; 8.6's
  candidate 444 000 321 555 012 111 222 333 135 654 015 500 421 211 221 141.
- **Scenery in the port (V Makefile:134, 162):** map 5 is in the ROM (MAPS 5 2 3 4) from build/conv/stage5, not in
  M27MAPS (2,4): no car, no solids, no $0A, no $1B. levelprops.py:83 draws scenery for map 2 only and :96-97 stop on
  a mirrored piece (corrected by verification: was :94).
- **Solids (V levelprops.solids(5), solid_pickup $1A450):** crate 7 (864, 463) weapon 2, 30 rounds; crate 8 (896,
  463) and (1712, 463) energy +10 up to the maximum. The port has these pickups (msx/solids.asm:25-27, 661-679).
- **The arcade's pace (V walk1 pace.txt):** 14.0-17.7 ticks a second from 10 s to 60 s (3.2-4.1 frames a tick), up
  to 30 objects and 21 projectiles, lag passes on 48.7 % of all ticks; 28.7 outside the crowd. A port at about 15 in
  the crowd keeps the arcade's pace (8.9).

## 3. The spawn list

V: tools/spawnlist.py --stage 5 (build/dossier/F10_map5/scripts/spawn5.txt), list $F748-$FF28.

| Type | n | Variants, places | In the port |
|---|---|---|---|
| $08 trooper | 26 | v1 13, v2 13; y 335, x 527-1519, squadrons of 4-5 a trigger | far10.asm:647 (both variants); up-high slot sprites, one at a time (far6.asm:1838) |
| $02 gunman | 18 | v1 14 (y 303/367, +$1E 1/2); **v2 4 (y 319, +$1E 6)** | field gunmen (field.asm, enemies.asm:1485); +$1E 6 new |
| $1F turret | 10 | v1; x 439-1543, y 335/351/383 | new |
| $1D thrower | 7 | v1; y 415, 479 | thrower.asm |
| $2B thug | 6 | v1; x 351-575 | stage 1's |
| $01 thug | 5 | **v1 2 (+$1E 6, x 495-847)**; v2 3 (two at (455, 479) with action 255, the doorway, +$1A 0 and $20; corrected by verification: was "one a doorway: action 255, +$1A $20") | obj01.asm, far6.asm:196; +$1E 6 new |
| $17 spike | 3 | v1-v3 at x 727/743/759, y 479, +$28 3 | new |
| $1B scenery | 3 | v4 (1047, 431); v3 (1247, 431), (1423, 431); +$28 3 | map 4's v1/v2 in F7t1c (unmerged); v3/v4 new |
| $1C dome robot | 2 | v1 (1679, 479), (1727, 479), +$17 8 | new |
| $0A stair flight | 2 | v7 (983, 431); v135 (1495, 431, bit 7 a mirror: I); +$28 4 | map 2's tiles only |
| $0F sniper | 1 | (303, 479), trigger 575, from behind | F7 (tr_0f) |
| $19 car | 1 | (295, 479) | maps 2-5 via m27level (Makefile:111), but map 5 is not in M27MAPS (Makefile:162): no car on map 5 in today's ROM (clarified by verification) |

V walk1: all taken by tick 576. The arcade lost records 81 ($02) and 83 ($08) itself (object table full, ticks 556,
576). Three $01 became $02 (obj_step6+$40, ticks 359-453).

## 4. The new types

Energies by difficulty_class $5ED0 and energy_by_difficulty $5E18 (V): class 0 unchanged on Easy, + half on Hard, x 2 on Hardest; class 1 halves on Easy (1 stays
1), + half on Hard (1 becomes 2), x 2 on Hardest; class 2 halves on Easy, unchanged on Hard, + half on Hardest
(V REA $5E18-$5ECE; corrected by verification: was "class 0 halves on Easy; class 1 halves on Easy, + half on
Hard; class 2 + half on Hardest"; the numbers below were already right). Given as Easy/Normal/Hard/Hardest.

**$1F, the wall turret** (obj_1f $12A36; ARCADE_ANALYSIS "Maps 5-7's types"; V)
- State 0 sets +$1C 120; 1 aims every 4 ticks (turret_frames $12ADA); 2 fires 3 type-5 shells 4 ticks apart
  (turret_muzzles $6E92), speed 16, loss 4, sound $28; 3 dead. No touch. walk1: 28 type-5 shots.
- Energy 2, class 1 (1/2/3/4); 400 points.
- Frames: 7, 16 x 16, 139-148 px, 9 colours, palette 0 (RoboCop's: shared entries); 5-7 mirror 3-1 (V frames5.py).
- MSX: each record's x - 7, y - 15 lies on the 16-px grid (V: 528/368, 432/336, 576/368, 1024/320, ...; corrected by verification: was 432/320, but the
  record at x 439 has y 351). One animated tile cell
  (7 phases a background) through an_update's list, cheaper than 8.7's VDP still. Killed: the map's tile and the boom.
- Cost: under 0.1 bank, 0.45 KB, 7-14 cache slots. Risk: a column job must draw the current phase (8.5's car note).

**$17, the floor spike** (obj_17 $8DCE, spike_times $8E86, spike_frames $8ED2; V)
- Frozen outside obj_in_view_low; hidden 91/61/31 ticks (v1-v3), then sound $29, frames 1-5-1 at 3 ticks: cycles
  118, 88, 58. Touch -10, armoured. Energy 1, class 0 (1/1/2/2); 1,000 points.
- Frames: a 16 x 80 column, frame f its top 16f lines, palette 12, 812 px (V type17.png).
- MSX: on the grid (x 720/736/752, floor 479): tile cells, up to 5 a column, behind him (+$28 3; 8.11).
- Cost: under 0.1 bank, 0.15 KB, about 15 slots. Risk: the boxes grow with the frame; walk1 passed them untested.

**$1B v3/v4** (obj_1b $918A; V): no hits; a frame every 5 ticks: v3 frames 9-12 (32 x 16, a dial), v4 13-16 (16 x
16); palette 0. On the grid, behind him: 12 animated cells. About 0.2 bank.

**$1C, the dome robot** (obj_1c $12400, robot_states $12446, bomb_tick $12886; V)
- Walks 2 px a tick, stops, opens (poses 2-8 every 3 ticks), fires two type-4 bombs (right, then left; $14); a bomb
  bursts on the ground or on him (loss 3: walk1's three hits took him from 40 to 37 each, on the hit tick, V, BM1; 1 until BM1b; $25, walk1's explosion sound by explosion_spawn; the $0E cells I: not re-checked by verification). Touch: him -1, it -1, knock-back 16. Never mirrored.
- Energy 8, class 1 (4/8/12/16); 500 points. walk1: both alive into the boss fight, one killed; 22 bombs, 19 of
  them after the boss came.
- Frames: poses 0-8 32 x 32 (palette 13, 7-10 colours a 16-px column a line), 9-12 the flame 32 x 48 (palette 4).
- MSX: sprites would need 6-8 a line on his lines: a VDP mover (F5_DESIGN 6.2); the bomb as gren.asm's grenade, its
  burst the boom. Cost: 1.0 bank, 1.4 KB, a mover home (6.3: map 5 shares map 1's one-page layout).
- (F10f, V: REA and tools/robot1c.py on walk1's objects, 2148 of 2164 robot ticks exact; 14 others are wall
  stops, one the first walking tick, one the death) One bomb an opening: robot_walk's stop sets +$40 1, so a stop opens twice (open, bomb, flame, close), the first
  bomb right ($12614[1] 0), the second left ($12614[0] 4). robot_random: +$3C = $774B mod ((+$3C x $403) mod $774B),
  every tick but dying; after a stop the walk's budget +$3E is its low 7 bits (at least 16) and the facing its bit 2.
  **Frames 9-12** are the flame of the bomb's launch: robot_flame shows +$1F 9, 10, 11, 12 for 1, 2, 2 and 2 ticks over
  the open dome (pose 8), drawn after the body by draw_1c (32 x 48, anchors -16, -48: 16 px above the body's top).
  Its boxes are the thugs' ($D334[$1C] = $D3E8, $CCD0[$1C] = $CD84), its death script one explosion ($4FB8[$1C] =
  $510C: F2,1 FF). walk1: the left robot lives ticks 556-1875 at x 1547-1685 (16 openings), the right one 576-1421 at
  x 1727-1909 (10; killed at 1420); both alive for 846 ticks, 88-310 px apart (never overlapping).
- (RD4, V: REA bomb_tick $12886, bomb_fly $1293A, bomb_explode $129EA, robot_bomb $12598) **The bomb, tick by tick.**
  robot_bomb takes the first free one of the 30 projectile slots ($FF983C, $28 bytes; the count $FF983A; none free:
  no bomb) and writes $12608's record: type 4, state 0, at (x, y - 24), +$1D bit 2 by +$40 ($12614). bomb_tick runs
  the state (0 bomb_fly, 1 bomb_explode), then, while the slot lives, pose_emit, then: while +$1C bit 0 is clear, the
  ground probe: ground -> +$1C bit 0, y - 24, state 1 (no test of him that tick); otherwise, unless +$1C bit 1,
  proj_hit_robo: a hit -> +$1C bit 1, state 1 (a burst in the air keeps its y). A ground burst so tests him every tick
  until one hit. bomb_fly: the first tick +$22 = 6.0 (8.8), the pose timer +$1E 2; each tick the move = +$22 x 240/256
  rising (y - move), x 288/256 falling (y + move), +$22 = the move; falling from the tick whose move is under 1 px;
  x +- 1.375; the pose 0/1 every 2 ticks; freed when x or y leaves camera + [0, 272) (both axes: $FF8F7C, $FF8F7E).
  bomb_explode: its first call sound $25, pose 2, timer 4, counted down in the same call: pose 2 shows 3 ticks, poses
  3-7 4 ticks each (23 ticks), freed at the 24th call (not drawn). The launch's sound is the robot's $14 (state 5).

**The flamethrower** (+$1E 6; ARCADE_ANALYSIS 1559; V)
- obj_01_fire fires one type-6 projectile: loss 10, $11, frames by age ($3893E[6]-$389AA). walk1: 13 type-6 shots, ticks
  185-449: 2 at speed 32 (directions 0 and 8) from the $01s at (770, 431) and (797, 431), 11 at speed 22 (directions
  2, 4, 6) from the $02 v2s at x 959-1183, y 343/349 (V walk1 timeline; corrected by verification: was "speed 32
  straight from the $01 at (770, 431), 22 diagonal from the $02 v2 at (959, 343) (ticks 185-311)"). REA: $6BB6[6] =
  $6BB6[5] = $6EAE, whose records at $6EB6 carry speed 32 (directions 0, 2, 4) and at $6ED6 speed 22 (directions 2,
  4) (V read_bytes); which record list each type takes is I.
- MSX: today +$1E 6 takes the single-shot path (I: obj01.asm:224, enemies.asm:1560). Needs its frames and speed.
  Under 0.1 bank, 0.3 KB (I).

**$0A, the stair flights** (V): frame 7, 112 x 96, 4,200 px, palette 0, +$28 4 (in front of every sprite); the
second record its mirror. Tiles with the mirror bit: under him, the reverse of the arcade (question 3).

**$08 here** (V): squadrons of 4-5, up to 11 in view (8.9; I: not re-checked by verification); 32 x 48, palette 12, up to 3 sprites a line. Two fit as
sprites on lines he does not share (I); more need the mover (question 1). walk1: 3 of 25 killed, the rest flew off.

**Sounds** $11, $14, $20, $25, $28, $29, $0A and voices: msxsfx.py converts every command $05-$30 and the OKI's (V
Makefile:252); whether each is in the ROM set is I.

## 5. The boss: $2D

V: obj_2a $BFD2 (actions $C1DC), $BFF0, $C048, $C162, v2a_attack $C0CA, robot_stride5 $BF90, boss5_spawn $C22A; walk1.

- **Spawn:** (1856, 479), energy 40, class 2 (20/40/40/60); 4,000 points; +$1E 8.
- **State 0:** frame 1, facing left, +$27 3, the ENEMY bar; waits 64 ticks (map 6's v2: 120).
- **States 1, 2:** walks left, then right. While +$41 is 0, a stride every 5 ticks (vx ∓16 for one tick, +$1C 4; v2
  every 9). Frames 1-8 step forward, or back when facing and motion disagree, then $B9BC (the stomp $20, I). It turns
  around after 224 px ($C0C4[1]).
- **Attack:** on a stride's tick whose frame has $BDBC[frame] = 0 (frames 1 and 5: every 20 ticks), +$14 turns to
  RoboCop.
  - Walking left: obj_muzzle and a type-8 shot (speed 64, loss 10, $0A).
  - Walking right: a type-7 lob ($718: speed 24, loss 6, $14) from $BE06[frame] - (40, 34), mirrored by the facing,
    direction 11 when he is left of it and 13 when right.
- **walk1:** alive from tick 692 to 1479 (787 ticks at Normal, hits of 1 and punches of 4); 14 type-7 and 10 type-8
  shots; voices $44, $42, $43, $4E (boss_voices $B9DE). The clock stopped at 1479; then $4A at 1643, $4C at 1667, $3B
  at 1713, the round's end at 1875. Meanwhile 209 type-2 shots came from surviving $08 and $02: the crowd stays.
- **Pictures:** 8 frames, 99-115 x 121-127, 5,489-6,422 px, 15 colours, palette 1 (map 5's dark green), stored once.
  68-73 % of the pixels equal ED-209's (frame sizes, pixels, colours and palette V by a rerun of
  scripts/frames5.py; the 68-73 % share I: not re-checked by verification).
- **MSX:** its own boss bank (st_tab's boss column, as FAR8/FAR11).
  - Uses boss4's job (msx/boss4.asm:13-20: composed on the hidden page, union restored, flip) for one ED-sized group.
  - One facing in VRAM and the other loaded at a turn (ed209.asm:1-13), or both if VRAM allows. Map 5 has map 1's
    VRAM homes (I: fits as ED-209 does at 80 %).
  - 80 % matches ED-209 (the user's 2026-11-09 choice; question 2). Logic about 0.5 KB.
- **Cost:** 3.7 banks (8.8), less if ED-209's cells can be shared (unknown 3).
- **Risks:**
  - turns at every firing stomp mean reloads of about 30 KB (8.8);
  - one ed_job is shared with the living gunmen and movers;
  - EB_N is 6 against up to 21 projectiles.

## 6. MAME reference

Under MAIN/build/dossier/F10_map5/:
- **walk1/**: trace, timeline, pace, sound, keys, raw, and snap/t00000-t01850.png every 50 ticks. Round 7 from its
  start, Normal, energy medium, poke energy,clock; it clears the map with no pilot in 1875 ticks (98.6 s of game time
  from line 0, 5665 frames; about 6 s of wall-clock time at -nothrottle, run.log 1849 %: clarified by verification). Run inside walk1/:
  ```
  SDL_VIDEO_DRIVER=dummy SDL_AUDIO_DRIVER=dummy MAMEWALK_ROUND=7 MAMEWALK_KEYS="0 R 40 [R*6 RA*2 RJ*4 R*2 DA*3 RA*2]" \
  MAMEWALK_POKE=energy,clock MAMEWALK_TICKS=4000 MAMEWALK_SNAPEVERY=50 MAMEWALK_RAW=1 MAMEWALK_DIFF=normal \
  MAMEWALK_ENERGY=medium nice -n 15 mame $MAMEHEADLESS -rompath "$MAIN/arcade" -nothrottle -seconds_to_run 400 \
  -autoboot_script "$MAIN/tools/mamewalk.lua" robocop
  ```
  Then `tools/walkline.py timeline` and `pace`. Replay with MAMEWALK_KEYS=@walk1/keys.txt or `make walk WALKROUND=7
  ...` from a worktree.
- **montage_walk1.png**, ticks 150, 300, 550, 800:
  - the spikes;
  - the crates, the left flight and 8 troopers;
  - the right flight over the water, the turrets;
  - $2D with the ENEMY bar, troopers still firing.
- **type08/0A/17/1B/1C/1F/2A.png**: each type's frames under map 5's palette. **scripts/frames5.py** gives the
  frame stats; **scripts/spawn5.txt** is the list.
- Older: build/mame/stage5 (stage tap), build/mame/stagepal5 (palette), build/m2/f5/b4e/mame/m5r (right only: it
  stalls at x 834).

## 7. Look questions (previews first)

1. **The squadron's cap** (8.9, question 9), the same on every machine:
   - (a) one $08 at a time (most of the 26 late or lost);
   - (b) two in sprites;
   - (c) 3-6 VDP movers (none dropped with 6 movers and 8 field slots).
2. **$2D** at 80 % like ED-209, or 100 %, and its dark green in map 5's 16 colours: an arcade/MSX preview.
3. **The stair flights:** the arcade has them in front of RoboCop; as tiles he passes in front (as map 2's railings).
4. **Map 5's palette:** the candidate with the car, crates, $1C (dark red dome, flame) and turrets, beside walk1.

## 8. Unknowns, and how to settle them

1. **How often $2D turns** (the reload cost): a MAME tap on slot 1's +$14 (a copy of tools/mameobjtrace.lua) over
   walk1's keys.
2. **Type 6's frames, and where speed 32 comes from:** obj_muzzle $6BB6[5] and $3893E[6] in REA. Partly settled by
   verification: $6BB6[6] = $6BB6[5] = $6EAE, records at $6EB6 speed 32 and at $6ED6 speed 22 (section 4); the
   frames by age remain.
3. **ED-209's cells for $2D:** possible only if map 5's palette keeps their pen indices. Compare msxed209.py's cells
   with the $2A frames.
4. **The tile cache:** turret, spike and $1B cells, the flights and the car against map 5's worst window (92 tiles
   today, 6.3), from msxlevel.py's report.
5. **The $01 to $02 retype** (obj_step6+$40): whether the port does it (grep, then a port trace against walk1).
6. **VDP time** in the boss fight with the crowd on the V9938: the gate's map 5 courses after F10d.

## Verification

Independent check, 2026-11-22, against REA (the shared Ghidra session on maincpu.bin; no names written), walk1's
timeline/pace/run.log, scripts/spawn5.txt, a rerun of scripts/frames5.py (output in the verifier's scratch folder),
build/conv/maps.json, tools/levelprops.solids(5), and the port's files. No new MAME run was needed: walk1 covers every
visual and timing claim checked.

**Claims checked: about 120** (about 50 against REA, 30 against walk1, 20 spawn list and map, 20 port file:line, 8 frame
statistics). Confirmed by REA among them: points $17 1,000, $1C 500, $1F 400, $2D 4,000 (points_table $1DBA, code
type + $30 from $20); difficulty_class bytes ($17 0, $1C 1, $1F 1, $2D 2); every Easy/Normal/Hard/Hardest tuple;
touch_loss $599C ($17 10, $1C 1), touch_self_loss $4D24 ($1C 1), knock_dist $596E ($1C 16); spike_times 90/60/30 then
2s ($8E86) and the cycles 118/88/58 (also walk1's $29 at ticks 126/244, 132/220, 138/196/254); $1B a frame every 5
ticks, v3 9-12, v4 13-16 ($91EA); robot_walk 2 px, robot_open every 3 ticks, sound $14, a bomb at (x, y - 24) right then
left ($12608, $12614); turret_muzzles speed 16, directions 7-1; huc_proj_damage (type 5 4, 6 10, 7 6, 8 10) and
proj_sounds (5 $28, 6 $11, 7 $14, 8 $0A); v2a_act0 64/120 ticks, frame 1, +$14 1, +$27 3, the bar; v2a_act1 a stride
when +$1C is 0 (vx -16, +$1C 4, v2 8), the turn at $C0C4[1] = 224; robot_stride5's frame step; v2a_attack on +$1C = 4
with $BDBC[frame] = 0 (frames 1 and 5), type 7 as $718 from $BE06[frame - 1] - (40, 34), direction 11/13;
obj_01_fire's single shot for any +$1E but 2 (and the port's obj01.asm:226-235). Confirmed by walk1: ticks 1, 629, 692,
1479 (787 ticks), 1643, 1667, 1713, 1875; $2D at (1856, 479); voices $44 $42 $43 $4E; 28 type-5 shots in bursts of 3
four ticks apart (period 132 from one turret); 14 type-7 (speed 24), 10 type-8 (speed 64); 22 bombs, 19 after tick
692; 209 type-2 shots in the fight; records 81/83 lost; 3 retypes; $1C one killed, $08 3 of 25.

**Wrong: 5, all corrected in place** (marked "corrected by verification"):
1. The difficulty rule's text (class 0 does not halve on Easy; class 0 and 1 get + half on Hard, x 2 on Hardest; class 2
   halves on Easy). The tuples were right.
2. The turret grid example 432/320 (the x-439 record is at y 351: 432/336). The grid fit itself holds for all 10.
3. The flamethrower's walk1 ticks (185-449, not 185-311).
4. Its shots by source: 2 at speed 32 from two $01s, 11 at speed 22 in directions 2/4/6 from four $02 v2 places.
5. Two $01 v2 doorway records (action 255 at (455, 479)), not one; and a line reference (levelprops.py:96-97, not :94).
Clarified (not wrong): walk1's "6 s" is wall-clock (98.6 s of game time); the car row (m27level handles map 5, but map 5
is not in M27MAPS, as section 2 says).

**Unconfirmed, downgraded to I:** the 68-73 % pixel share with ED-209; "up to 11 $08 in view"; the bomb's "$0E cells".
Not re-checked but not V-tagged (left as written): the cost and bank estimates, the palette candidate, map 4's $1B in
F7t1c, $2D's energy 40 (the sym's reading of boss5_spawn; Ghidra hides obj_new's registers), $1F's state handlers
($12A7A/$12A88/$12AFC are not Ghidra functions: their numbers rest on the sym and walk1's burst period).

**Verdict:** implementers can rely on it. Every type and boss number checked (energy, points, damage, speeds, timings,
sounds, counts, places) is right; the errors were in one prose rule (with correct numbers beside it), one example,
one walk1 description and one record count, none of which changes the plan's steps or costs.
