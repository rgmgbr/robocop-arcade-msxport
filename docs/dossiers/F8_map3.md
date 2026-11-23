# F8 dossier: map 3, round 5 (the narcotics factory)

Research only (2026-11-22). V = verified (REA address, MAME capture file and frame, or file:line); I = inferred.
Captures and scripts: build/dossier/F8_map3/ (section 6). The police car ($19) is another agent's subject.

## 1. Summary: the steps

1. **F8a, the look and the front scenery (about 120 calls).** `make m27level STAGE=3` (map 3's palette from
   build/mame/stagepal3, 8.6's candidate); M27MAPS and EN2MAPS `2,4,3`; tools/levelprops.py with SCENERY_STAGES
   (2, 3), mirrored pieces (v133; today refused, levelprops.py:83, :97) and $15 in the tiles; the stair flights
   ($0A frames 4-6) in the tiles with pieces.asm's masks, shared by shape. Checks: RoboCop and the thugs behind
   every flight's mesh (dense dumps), the tile count and VRAM, the masks' cost on the Expert and the HB-F1XDJ, the
   gate.
2. **F8b, the street types (about 140 calls).** ty_m3 ($03, $04, $09, $0F, $12, $13); $12 three at a time (4.3);
   $11 v2; the clamp pair $13 with state 3 in open play (ST3's RAM out of the tile cache) and the push $FFB3C8;
   the spawner on the zigzag (sp_turn on the leftward legs, removal by y). Checks: a full walk on the four
   machines with dense dumps; the grip, his escape and his death in it; each type's numbers (section 4).
3. **F8c, the crane boss (about 150 calls).** The cab $16 by the VDP on the still camera (the van's page flipping),
   the operator in its job (van.asm:95), the ball in the job, the chain in sprites; crane_pump; the ENEMY bar; the
   end; sounds $1B, $1C. Checks: the swing tick by tick against longboss/bosslog.txt; 8 sprites a line at most;
   VDP time on the V9938; the end states.
4. **F8d, the audit, the speed, the test build (about 100 calls).** 3.1's audit record by record; maps 1-5's speed
   on the four machines; the gate's e_n3/x_n3 renewed; the test build and its notes.

## 2. The map

- **Size (V, tools/mapinfo.py on maincpu.bin; build/dossier/F8_map3/mapinfo.json).**
  - World origin (256, 256); 96 x 48 cells of 16 px; world x 256-1791, y 256-1023.
  - The used 256-px blocks by row: y 256-511 at x 1024-1791; y 512-767 at x 256-1279; y 768-1023 at x 256-767.
  - Camera start (256, 752), drawn from (768, 752); RoboCop at (384, 992). His feet 16 px above the view's
    bottom ($188B2). Camera range x 256-1536, y 256-768; lock table $2E44.
- **The path (V: walk34.lua's route, build/archive/w1/maps34/mame):** stairs from y 992 up to 880, 752, 624 and
  the top street (y 479), alternating right and left legs; the stairs are ground cells, ported (pground_far.asm).
- **Boss point (V, REA t02_map3 $9660):** at camera x >= $600, $FFB540 |= 4 (no left) and $FFB3D1 1 (the fade);
  at $FFB3CD 3 boss3_spawn ($A518); the ENEMY bar (hud_enemy); at energy 0 on the clock's tick, proj_clear and
  objs_end_clear; with no $16 and no explosion left, stage_clear_go ($99E6). The camera stays at (1536, 256),
  locks $F (V: railboss/bosslog.txt). Time 4:00, tune $33, boss tune 2, 40,000 points at the clear (plan 1, 8.8).
- **The palette:** the dump build/mame/stagepal3/frame_pal.bin (V); 8.6's candidate (FULL_PORT_PLAN.md:4255);
  today stage 1's (Makefile:162 M27MAPS ?= 2,4).
- **The scenery in the port (V):** build/conv/stage3.* (2026-11-16, stage 1's rule, 122 tiles: to recount);
  no build/conv/m27/stage3.* yet (`make m27level STAGE=3`, with the car's props: Makefile:112). Map 3 plays today
  with stage 1's types (the gate's e_n3, x_n3); st_ecut 0Fh covers it (F7g3).

## 3. The spawn list

V: `tools/spawnlist.py build/arcade/maincpu.bin --stage 3` (build/dossier/F8_map3/spawn3.txt): 117 records
$E650-$F148. The tool's "PORTED" line is stale: it names only 01 02 05 1d 2b.

| Type | Count, variants (position) | In the engine |
|---|---|---|
| $01 | 47: v1 22, v2 4, v3 6, v4 15; 24 doorway records (action $FF, delays +$1A 0, 32, 64, 96 in 10, 9, 3, 2 records: V spawn3.txt) (corrected by verification: was "delays 0/32"); +$1E 1 or 2; palettes 10, 8, 12 | yes (obj01.asm; far6.asm j_ty_o1*) |
| $2B | 33 (24 list 1, 9 list 5) | yes |
| $1D | 8 v1 | yes |
| $12 | 10 in groups: (703, 719, 735; 744), (407, 439; 527), (951, 967; 511), (1191, 1223, 1238; 376) | sprites, one at a time (tr_12); groups new |
| $0A | 6: v133 x4 (frame 5 mirrored) at (359, 799), (359, 671), (871, 671), (1127, 543); v4 (671, 919); v6 (703, 647) | new |
| $13 | 4, two pairs: (439, 623) + (615, 623) trig 655; (919, 623) + (1095, 623) trig 1135 | new |
| $09 | 3: (639, 991), (975, 623), (1135, 495) | yes (far6.asm:1794) |
| $03 + $04 | 1 pair at (1487, 479); her palette 12 | yes (palette 12: F5_DESIGN.md:1046) |
| $0F | 1 at (751, 751) | yes (F7c, far6.asm:1802) |
| $11 | 1 v2 at (1255, 472) | solids.asm (v1); v2 to check |
| $15 | 1 at (1687, 479) | new (tiles) |
| $19 | 1 at (295, 991): the police car | another agent |

Not in the list (V, boss3_spawn): $16 v1 (1855, 431), $14 v1 (1816, 320), $01 v5 (1847, 407).

**Map 4 gives (V, F7a-F7j):** weapon 3 and projectile type 3, $0F (far10.asm x_o0f10), $12's tick and armour,
state 3 (msx/st3.asm), the hostage pair and $09, the bar, the boom, EN2, the type bank. **New:** $13, state 3 in
open play with the push, $12 three at a time, the mirrored stair flights, $15, the crane set, sounds $1B and $1C.

## 4. The new types

### 4.1 $0A stair flights (V: obj_scenery $8C88, draw_scenery $8C90; ARCADE_ANALYSIS.md:1493-1501)
- No logic; frame = variant & $7F, bit 7 mirrors; palette 14: 4 = 160 x 144, 5 = 176 x 160, 6 = 96 x 112; list 4,
  over every sprite. V (m3_stairs_front.png): RoboCop climbing is behind the flight's mesh, his legs hidden.
- **MSX:** map 2's b5/b5b: into the tiles, msx/pieces.asm masking the sprites' patterns where a piece is opaque.
- **Cost (I):** b5b's keep bytes, (wb + 1) x h x 8 shifts: frame 5 29.4 KB, 4 24.2 KB, 6 11.6 KB; per record as
  today 153 KB (19 banks), shared by (frame, mirror) in mkrom's pieces_blob 65 KB (8 banks).
- **Tiles:** up to about 400 more (I: 7,580 opaque px a flight over a textured wall).
- **Risks:** the masking time while he climbs (64-line sets rewritten each picture); a page's VRAM for the tiles.

### 4.2 $15, the girder rail (V: draw_big $84FA; ARCADE_ANALYSIS.md:1502)
- **The picture:** one 192 x 48 frame, 6,299 px, at x 1591-1783, y 432-479 (I: extents and pixel count not rechecked by
  verification; ARCADE_ANALYSIS.md:1502 says x 1600-1791). MAME shows it brown (I: "green" in
  the analysis came from a render in another palette).
- **The record's +$28 is 1, so list 1: behind RoboCop** (the corrected order, ARCADE_ANALYSIS.md:1245-1248).
  MAME agrees (V, m3_rail_boss.png f540-f840): RoboCop's and the thugs' legs are over the girder's legs.
- ARCADE_ANALYSIS.md:1503 ("in front of RoboCop") and section 5's question 7 are wrong: the tiles' order is the
  arcade's.
- **MSX:** drawn into the tiles by levelprops (as the car); no logic, no ground. Cost: the tiles only (I: at most
  36 new).

### 4.3 $12 in groups (V: obj_12 $1D744; ARCADE_ANALYSIS.md:1620)
- **The arcade's numbers (V):**
  - hidden until he is within 96 px; then 1.25 px a tick, gravity 0.15625, bounce -2.25, sound $26;
  - touch -10, knock-back 32 (I: not rechecked; touch_bounce $585A gives these types $000A, knock_dist unread); armoured; 600 points; one 48 x 14 frame; list 4.
- **Map 3's slabs:** rusty beams falling from the floor above (V, m3_stairs_front.png).
- **Today's port:** one slab at a time in the street slot, 3 sprites a line (far6.asm tr_12).
- **The problem (I):** a group's slabs start 15-32 px apart on the same lines ((703, 719, 735) 16 apart, (1191, 1223, 1238) 32 and 15, the pairs 32 and 16: V spawn3.txt) (corrected by verification: was "a group's three start 16 px apart") (9 sprites + his 5); the street slot
  drops or delays two of three.
- **Proposal:** map 3's slabs as VDP movers, three slots (F5a's N-slot mover): 336 bytes of VRAM, 0.05 bank, code
  0.4 KB; behind his boots where the arcade's list 4 is in front (a written rule). Sprites one at a time lose content.

### 4.4 $13, the clamp pair (V: obj_13 $48C0, obj_13_act $1D8CC calling $1D8FE, $1D93E, $1D9C8, $1D9FA, $1DAFE, $1DA64, $1DB82)
- **Numbers (V, ARCADE_ANALYSIS.md:1628-1645):** energy 28 on every difficulty (e28 on Easy in clamps/bosslog);
  armoured (his punch 4, weapon 3); touch -8, knock-back 32 (I: not rechecked; touch_bounce $585A gives these types $000A, knock_dist unread); 600 points; frames 60 x 57 and 32 x 80 (768, 924 px),
  palette 14 (V: the records' +$13 $0E, spawn3.txt; ARCADE_ANALYSIS.md:1640 says 12), v2 = v1 mirrored, list 4; trigger |dy| <= 64 and him 88 +-16 px ahead; closes 68 px at 0.578 px a
  tick, $19 every 5 ticks.
- **MAME, him idle at x 527 (V, clamps/bosslog.txt, Easy):** spawned f534, arms up f718 (92 ticks, not 24: I; verification: $1D8FE sets +$3E 24, $1D9C8 shows frame 2 on the 25th tick after
  the trigger's +$29, and $1D93E's test (|dy| <= 64, |x + 88 - his x| <= 16) holds for v1 at 439 with him at (527, 624)
  from its first tick, so about 67 ticks stay unexplained), closed f954 ($FFB3C6 bits 2, 1), state 3 f956, free f1146 (three windows), both exploding; $19 x48,
  $0E x4.
- **MSX:** two VDP pictures, both facings in VRAM (mirrored at load): 5,980 bytes, ROM 0.4 bank, code 0.6 KB +
  0.35. ST3 lives in the tile cache's RAM (V: ram.inc:644, map 4's boss only): map 3 needs a MAPRAM home (I, 8.3).
  The push $FFB3C8 ($1DAFE) is ported nowhere (V, grep).
- **Risks:** VDP pictures are behind him where the arcade's list 4 is in front (as map 4's claws, F7h1: look
  question 2); state 3's RAM on a scrolling map.
- **Port (F8b5):** msx/far17.asm x_o13 (the type bank's tr_13, queue 3, blocks 3-4 of the slabs' five entries);
  the pictures as 15 cells in the tile cache's row 7 (held on map 3), drawn by the slabs' job (its scratch x 50-209 of
  page 3's 864-927, folded to 5 cells by 128 lines for the arm up); ST3 at MAPRAM + 0E0h. The push is applied at the
  clamp's tick as his x before the tick's moves + the push (I: the order of the push and his move).
- **Checked in play (F8b6; build/f8b6):** a lab start beside the pair (RoboCop 545 -> 529, 624; camera y 512; sp_idx 60,
  MAME's BC_SPAWN ebf0), Expert and HB-F1XDJ alike (V):
  - trigger at his first tick in 527 +-16; frame 2 and the closing 24 ticks later; closed after 118 ticks (MAME 118); the
    grip, state 3 the next tick, the pair at his x -+ 16, then -+ 21, -+ 28; three windows won free him 96 ticks after
    the grip with both clamps dead (MAME 95 and 96);
  - a window lost with none won: 4 energy; with one won: that one taken back; no presses: 4 a window to his death.
  - **The push (MAME, V):** computed from his moved x and the clamp's x before its move, it replaces his next tick's x
    step (msx/far17.asm CL_P, x_sb_tick). F8b5's inference (the same tick) was wrong.
  - **His death in the grip (REA $1DA64 + MAME, V):** $FFB254 FFh reads T's byte 255 ($1DBF9: 54): the pair at his
    x -+ 54 and sound $0E on his last tick in state 3.
  - **His next life (MAME's continue, V):** the grip comes back (state 3, x -+ 16, bit 5 set) and the pair dies when the
    objects run again after the continue's gun draw (35 ticks). The port has no draw at a new life (the user's answer 5):
    the pair dies at once, he never shows the re-grip. **A documented difference (F8b7)**, not a look question: it
    follows from the user's decision on the gun draw.

### 4.5 $11 v2 (V: obj_11 $8D02, msx/solids.asm sd_bar)
- **Map 3's bar (V):** v2 grows to frame 5 (80 px, not v1's 96); its top is at y 417, 1 px off the 16-px grid (I: not confirmed by verification; v2's last frame 5 is V by main_68k.sym obj_11 $8D02).
- **MSX:** check that sd_bar and msxlevel's .solids take v2 and its last frame (I: map 2 has only v1).
- **The offset:** draw it 1 px off (a written difference) or shift its cells.

## 5. The boss: the crane cab $16, the wrecking ball $14, the operator $01 v5

**The cab, obj_16 $A25E (V):**
- First tick: frame 1, vx -2.5, +$29 1, +$27 3, the ENEMY bar.
- It runs left to x < 1631, back at +2.5 to x > 1768, then at 2.0 both ways. +$3A (the ball's pump) is set on its
  first return.
- **Each tick:** the ball's pivot = (x - 36 + vx, y - 102 + vy); the operator ($FFB758) takes the cab's speeds,
  +$27 3, +$23 bit 0; the voice $4D (vehicle_voice).
- Dying: crane_drop_ball ($A5A6), crane_kill_op ($A580). Energy 30 (15 Easy), 2,500 points; hit at its window
  (-16, -56, 16, 24), touch boxes (-8, -72, 24, 24) and (24, -24, 40, 24) (ARCADE_ANALYSIS.md:1745-1760).
- One frame 96 x 112 (4,435 px, palettes 1 and 11), never turned; hits show a green silhouette (V: the archive's
  map3_fight.png pane 3). Its touch costs it energy (I: longboss, RoboCop idle, 15 to 0 by f2130, when its dying flag +$16 is set; the cab is gone after f2364; main_68k.sym's obj_step5 $560E: a touch costs the toucher 1) (corrected by verification: was "15 to 0 by f2364").

**The ball, obj_14 $A048 (V):** angle 64 of 256 at first, speed 2.5, radius 88; each tick the speed moves 0.15625
toward 64 (verification, $A048: + while the angle < 64, - from 64), the angle by the speed, its place the pivot + radius x sin_cos; $1C at each change of side; never
damaged (stops shots); touch -4, knock-back 32 (I: not rechecked; touch_bounce $585A gives these types $000A, knock_dist unread).
- **crane_pump $A376 (V):**
  - On each crossing of the bottom swinging out, the speed grows 0.75. At 2.5 or more it is set to 2.0 before the 0.75 is added (2.75 after that crossing) and the
    cab's +$3C is set; from the next crossing the swing counter +$3B cycles 1-4 (corrected by verification, $A376: was
    "reset to 2.0").
  - Out-swings (speed >= 0, angle >= 64) with +$3B != 1 lengthen the radius by 8 to 136 on frames with
    $FF800A even, with sound $1B at 96.
  - Back-swings shorten it by 8 to 88 on odd frames. Both only while the angle >= 64 (verification, $A376).
- **Measured (V, longboss/bosslog.txt):** 88 to 136 in 6 steps every 4 frames, then back; three swings of four;
  $1B 6 times. This settles plan section 1's open "conditions of the chain's radius".
- **draw_14 $A13E (V):** the frame (32 x 32, list 3; the object's +$13 is 10, boss3_spawn $A540 D2 $0A01, so the
  frame's palette 2 is I), then a link (cell $424, palette 2 by its X word's $2000 at $A232; 8 x 9 opaque: I) every 8 px
  from the pivot (distance 0) while the distance < radius - 8, the last at radius - 16: 10 links at 88, 16 at 136
  (corrected by verification: was "to radius - 8: 11 to 17 links"; the loop $A240-$A256 tests after adding 8;
  ARCADE_ANALYSIS.md:1761 has the same slip).

**The operator:** +$1E 2 is a submachine gun, so bursts with sound $10 (80 in longboss); it falls when the cab dies.

**MAME (V, railboss and longboss):** camera (1536, 256); the cab over x 1630-1852; the ball x 1570-1811, y
271-417 in railboss but x 1529-1811, y 271-448 in longboss (radius 136) (corrected by verification: was x 1570-1811,
y 271-417 for both); the end states $FFB235 1-7 from 14 frames after the cab is gone (longboss: dying f2130, gone
after f2364, state 1 f2378), over 550 frames.

**MSX proposal (I):**
- The cab: a VDP picture on the still camera, page flipped as the van (msx/van.asm), 2-2.5 px a tick; the
  operator drawn by its job as the van's riders (van.asm:95, no sprite), hit and falling as they do.
- The ball: a 32 x 32 VDP picture in the same job, behind RoboCop as the arcade's list 3.
- The chain: link pairs in one 16 x 16 sprite (8-px spacing, a link's ninth line under the next), one layer: one
  sprite a line, up to 8 SAT entries (16 links) (corrected by verification: was 9, from the 17-link
  count), 8 a line at most with his 5. 8.8's "ball in sprites" is rejected: 2 layers x
  2 columns + his 5 = 9 where the ball reaches his head (y 415-433; verification: the ball's y reaches 448 at radius 136, longboss).
- The hit silhouette: a green VRAM copy (5.4 KB) or none (look question 3).
- Cost: ROM 0.8 bank; VRAM 6-11 KB in page 2 (the camera still); code 1.6-2 KB in a per-map bank.
- Risks: V9938 time for the cab and the ball each tick (about 12 kpx restored and drawn); the 32-entry SAT.

## 6. MAME reference

- **The route:** build/dossier/F8_map3/m3cap.lua (from w1's bosscap.lua): the stage tap forces map 3, read taps
  move the start (camera $248A, RoboCop $24FA, spawn pointer $DB0C); BC_IDLE=1 stands still (attack only in state
  3); Easy, energy kept full. run.sh: headless, nice, -seconds_to_run 400.
- **railboss** (`BC_CAM=1280,256,1536,256 BC_ROBO=1400,480 BC_SPAWN=f010`): the top street, the rail, the fight
  won by the bot; m3_rail_boss.png (f480-f840): RoboCop in front of $15, the chain, the ball, the operator.
- **clamps** (`BC_CAM=400,512,656,512 BC_ROBO=527,624 BC_SPAWN=ebf0 BC_IDLE=1`): the first pair's grip and his
  escape. Shown in m3_clamps_grip.png (snaps f720-f1136).
- **longboss** (`BC_CAM=1536,256,1536,256 BC_ROBO=1700,480 BC_SPAWN=f0a0 BC_IDLE=1`): a long fight with the
  radius cycles and the end states.
- **m3_stairs_front.png:** frames 464-560 of build/archive/w1/maps34/mame/map3 (2026-11-12), RoboCop behind the
  first flight.
- Each run's bosslog.txt (RoboCop, $FFB3C6, $FFB3C8, camera, stage states, objects) and sound.txt are kept.
- Black areas beside the view are the redirected start's undrawn layers (I), not the map.

## 7. Look questions for the user (preview first)

1. Map 3's palette (8.6's candidate) beside the arcade.
2. The clamps behind RoboCop (VDP), the arcade's in front, as map 4's claws.
3. The cab's hit flash: a green silhouette (5.4 KB of VRAM) or none.
4. The slabs behind his boots, three at once (VDP), or in front one at a time.
5. Question 7 withdrawn: the arcade draws RoboCop in front of $15, as the tiles will.

## 8. Unknowns still open

- $13's trigger delay (92 ticks against 24): REA $1D93E/$1D9C8, then a MAME run walking into it.
- The radius's frame parity ($FF800A) on the MSX: use the measured 2-tick steps, compared tick by tick.
- The cab's loss by touch (I): REA obj_step5's touch for $16, the van's $1D394 as the model.
- The operator's fire and fall in the cab ($01 v5, +$23 bit 0): REA $65A0 and crane_kill_op $A580.
- The spawner on the zigzag: sp_turn (msx/enemies.asm:1215) drops up-high waiters left of the view, and map 3's
  camera moves left on two legs; en_ywin (enemies.asm:441) acts in maps 1 and 5 only. A lab walk with the
  queue's log.
- $1B, $1C (and $4A, $38 heard in the fight) in the sound blob: tools/msxsfx.py's output.
- The masks' cost on the stairs and the shared-shape figure: a lab first.
- $11 v2 in sd_bar and msxlevel's .solids for map 3: a build and its rows.

## Verification

Independent check, 2026-11-22 (REA's open session on maincpu.bin; the dossier's own MAME logs in
build/dossier/F8_map3/ re-parsed with short scripts in the verifier's scratch folder; no new MAME run was needed).

- **Claims checked: 118.** REA (pseudocode or assembly): obj_16 $A25E, crane_pump $A376, obj_14 $A048, draw_14
  $A13E, boss3_spawn $A518 (positions, palettes, energies, lists from its D0-D6), t02_map3 $9660, obj_12 $1D744
  with $1D76A-$1D88E, obj_13 $48C0, obj_13_act $1D8CC with $1D8FE, $1D93E, $1D9C8, $1D9FA; tables touch_loss $599C
  ($12 10, $13 8, $14 4), points_table $1DBA ($12 600, $13 600, $16 2,500, $11 400), touch_bounce $585A. Data:
  spawn3.txt (117 records, every type count, variant, position, trigger, palette and list in section 3), mapinfo.json
  (section 2). Logs: clamps (f534, f718, f954, f956, f1146; $19 x48, $0E x4), longboss (the cab's speeds 2.5, 2.5,
  then 2.0 px a tick, turns at 1630 and 1770, x 1630-1852; the radius 88-136 in 6 steps every 4 frames, three swings
  of four; $1B x6, $10 x80, $4D x3; camera (1536, 256), locks F, $FFB540 4; end states f2378-f2928), railboss.
  Picture: m3_rail_boss.png (RoboCop and the thugs over the girder's legs). Port: far6.asm:1790 (map 3 has ty_m0,
  no street types), :1794, :1799, :1802, :1861; far10.asm:271; ram.inc:644; van.asm:95; enemies.asm:441, :1215;
  solids.asm:760; gameinit_far.asm:273-279 (st_ecut 0Fh for maps 3-7); Makefile:111-112, :162; levelprops.py:83,
  :97; the push $FFB3C8/$1DAFE ported nowhere (grep msx/ tools/); build/conv/stage3.* present, build/conv/m27/
  stage3.* absent; build/mame/stagepal3/frame_pal.bin present.
- **Wrong: 7, all corrected in place** (marked "corrected by verification"):
  1. $01's doorway delays are +$1A 0, 32, 64 and 96, not 0/32.
  2. crane_pump: at 2.5 or more the speed is set to 2.0 *before* the 0.75 is added (2.75 after that crossing).
  3. draw_14 draws 10 links at radius 88 and 16 at 136 (the last at radius - 16), not 11 to 17.
  4. Hence the chain's sprite proposal needs at most 8 SAT entries, not 9.
  5. The ball's range 1570-1811 x 271-417 is railboss's only; longboss (radius 136) reaches x 1529 and y 448.
  6. The cab's energy reached 0 at f2130 (dying flag set), not f2364 (the frame after which it is gone).
  7. (I) The slab groups are 15-32 px apart, not all 16.
- **Unconfirmed, downgraded to I:** $11 v2's top at y 417; $15's extents x 1591-1783 and 6,299 px (the analysis
  says 1600-1791); the knock-back 32 of $12, $13 and $14 (touch_bounce gives $000A for them; knock_dist unread);
  the ball frame's palette 2 (the object's +$13 is 10; only the links' palette 2 is V) and the link's 8 x 9 opaque
  size. Still open as the dossier says: $13's 92-tick arm delay (the code gives 25 ticks after its trigger, and
  the trigger's test holds from v1's first tick in the clamps run).
- **Ledger slips found (not edited here):** ARCADE_ANALYSIS.md:1761 ("11 links at 88, 17 at 136": 10 and 16) and
  :1640 ($13's palette 12: its records say 14).
- **Verdict:** reliable for implementation after these corrections. The type and boss numbers that drive behaviour
  (speeds, gravity, bounce, trigger windows, energies, touch losses, points, sounds, timings, positions) match the
  code and the logs; the errors were in derived counts (links, SAT entries), one fixed-point ordering detail
  (2.75), one data field read (delays) and capture ranges. Implementers should take the knock-back figures and the
  ball frame's palette from REA before coding them.
