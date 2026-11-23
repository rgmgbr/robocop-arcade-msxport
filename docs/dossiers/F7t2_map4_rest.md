# F7t2 dossier: map 4's rest (the car-lift press $1A, the leftovers, the audit checklist)

Research only, 2026-11-22. V = verified (REA address, MAME capture file and frame, file:line); I = inferred.
Captures and scripts: build/dossier/F7t2_map4_rest/ (section 6).

## 1. Summary: the steps

These come after F7t1c ($1B, $21, built elsewhere).

1. **F7t2a, the press $1A** (about 130 calls).
   - Work:
     - its logic in the type bank: cycle, waits, armour, energy 1, 2,000 points;
     - its ground box in gnd_probe's solid pass, ridden as a lift;
     - the underside's loss of 128;
     - the death: four explosions, then the press and its gantry gone;
     - the gantry as two patch states;
     - the moving part by VDP deltas, with the gantry laid over it.
   - Checks:
     - the cycle tick by tick against this dossier's traces;
     - the ride, the crush and the kill in labs;
     - dense dumps, with checkframe modelling the press;
     - a VRAM decode of both presses at their top, middle and bottom;
     - speed on 4 machines, the gate.
2. **F7t2b, the small leftovers** (about 90 calls).
   - Work:
     - projectile type 3's growing fireball;
     - the explosions' count (2 slots against the arcade's 3-4);
     - the clear's first picture: settle the arcade's truth first (section 8).
   - Checks: dumps, previews of the new art.
3. **F7t2c, the slab's home** (about 110 calls).
   - Work: a VDP mover of its own for $12, so a slab stops holding the street slot (728-744 ticks while 27 street records wait: plan line 3601).
   - Checks: the queue's waits before and after, the slab in dumps, the gate.
4. **F7t2d, map 4's audit, speed and test build** (about 100 calls).
   - Section 3's checklist, record by record.
   - Every difference fixed or written down as a port rule.
   - Speed on 4 machines, test121.

## 2. The map

- **Size and path:** 1792 x 512, vertical. The time is 4:00, the tune $35, and the boss point camera x $700 with all locks (V plan sections 1 and 8.8).
- **The street:**
  - at y 735, except x 512-735, where the floor is at y 704;
  - two steps at x 448 and 512 need a jump (MAME's walk stuck at x 434 without one: V ride run F 227);
  - ledges at 575-623, the last stretch at y 607.
- **The pit:** x 736-1007, floor y 751 (V tools/ground.py probe: row 752 $81, rows 720-736 empty).
  - The presses stand in it.
  - So do records 18-19 ($1D v2 at 927 and 975, y 751).
- **In main:**
  - converted: the play field (`make m27level`), map 4's palette (`make stagepal STAGE=4`), the lift (`m27lift`), the boss set (`m27boss4`), the rifle and weapon 3 (`m27rifle`, `m27w3`), EN2 (`m27enemies`) (V Makefile:94-130, and Makefile:61 for `m27enemies` (corrected by verification: was Makefile:94-130 for all));
  - nothing of the presses.
  - The gantry is drawn by the press object (V draw_1a $9156), so the converted scenery shows the bare pit (I).

## 3. The spawn list

62 records at $F160-$F730 (V `tools/spawnlist.py build/arcade/maincpu.bin --stage 4`; dump SP/dossier/F7t2_map4_rest/spawn4.txt).

| Type | Count (record indices) | In the port |
|---|---|---|
| $01 | 18: v4 x12 on ledges (3-7, 20, 27, 28, 30, 36, 37, 39), v3 (38, 43), v2 (40, 42), v1 (41, 51) | fixed code |
| $2B | 16 v1; 10-12, 35, 48-50, 56, 57, 59 spawn 272-304 px behind their trigger (11 and 49: 288, 50: 304, the others 272) (corrected by verification: was "56-59 spawn 272 px behind"; record 58 is the bike $05) | fixed code |
| $1D | 6: v2 (0, 9, 18, 19), v1 (53, 61) | fixed code |
| $19, $05 | the police car (295, 735); the bike (1919, 607) | fixed code |
| $03 + $04 | 1 pair (54-55) at (1695, 607) | type bank, msx/far6.asm:1796-1797 (ty_m4) |
| $09, $0F, $08 | 3 (31, 44 from behind, 60); 1 (29); 3 (45 v2, 46-47) | ty_m4 |
| $12 | 4 (13; 21-23), +$28 4 | ty_m4, sprites in the street slot |
| $1B, $21 | 2 (8, 14); 3 (2, 15, 32) | branch f7t1 only |
| **$1A** | **2: 16 v1 (807, 671), 17 v2 (919, 671); +$17 1, +$28 4** | **new** |

**The audit's checklist (F7t2d).** For each record, compare:
- the spawn moment (camera x, MAME object trace against sp_rec);
- the place and first action;
- the energy by difficulty and the points;
- the order of events against MAME's walk.

Differences known today:
- (a) $1A missing; $1B and $21 not in main.
- (b) $12 in sprites. +$28 4 puts it in list 4, in front of RoboCop (V record byte; the list rule, main_68k.sym:14), while plan 8.7 says "behind him": check it.
- (c) Projectile type 3 is drawn as the pistols' bullet.
- (d) 2 explosions at once against 3-4.
- (e) The clear's first picture has no sprites.
- (f) Map 4's street-queue rules (F7j: no drop, no expiry, the sniper first) are port rules: document them.
- (g) Records 18-19 stand in the pit, behind the presses in the arcade: check that the port spawns them there.

## 4. The new type: $1A, the car-lift press

### 4.1 Logic (V REA obj_1a $903C unless marked)

- **Set-up:** +$18 1, +$19 1, +$29 1, frame 1, +$38 = x, +$3A = y + 80.
- **The cycle:**
  - State 1: vy +2.5, +$27 2, until y >= +$3A.
  - State 2: vy -1.0, +$27 2 as well (verification: both states set it), until y + 80 < +$3A.
  - Then state 3: vy 0, +$3C = (+$3C + 1) mod 4, the wait +$1C = table[+$3C], counted down; then state 1 again.
- **The waits** ($913A: v0 and v1 → $9146 (15, 30, 30, 75), v2 → $914E (15, 30, 15, 75); V bytes).
  - The index starts at 1, so v1 waits 30, 30, 75, 15 and v2 30, 15, 75, 15, repeating.
  - V ride/trace.txt: v1's waits at F 645-2895 are 30, 30, 75, 15, 30, 30, 75, 15; v2's at F 719-1679 are 30, 15, 75, 15.
- **The travel** (V ride/trace.txt):
  - from y 671 down to 753-755: 33 moves, because the test comes before the move;
  - up to 670 at 1 px a tick.
  - The presses are out of phase only through their spawn moments.
- **The ground** ($20FC[$1A] = $21FC: frame 1's box (0, -4, 40, 4)):
  - ground_objects gives $381 over x ± 40, y - 8..y: he is snapped and carried, as on a lift.
  - V ride/trace.txt: he lands on v1 at F 513, rides it up to y 662 (the press at 670) and down to 744 (the press at 755); he jumps at F 838-853, lands on v2 at F 860 and rides it for the rest of the run, standing at x 915 from about F 900 (corrected by verification: was "from F 945 he rides v2").
- **The underside:** touch box (0, -2, 24, 2) ($CCD0 → $D096; verification: $CCD0[$1A - 1] = $D092, its frame list, → $D096, a count word, the box at $D098), touch_loss $599C[$1A] = 128: his death. Not seen in MAME (section 8).
- **The hit box:** (0, -8, 24, 8) ($D334 → $D6D0; verification: $D334[$1A - 1] = $D6CC → $D6D0, the box at $D6D2): only the platform's lower 16 px, middle 48 px.
- **Armour** ($4B74[$1A] = 1):
  - weapon 0 and 1 shots are spent, silently (sound_class $4C90[$1A] = 0);
  - weapon 2 passes.
- **Energy:** 1 (class 0: Normal and Easy 1, Hard and Hardest 2: sym 5E18/5ED0). One weapon 3 shot or one punch kills it.
- **Points:** 2,000 (V w3/trace.txt: v1 killed at F 419, score 2300 → 4300; v2 at F 499, 4600 → 6600).
- **Death:**
  - script $5102, F2,1 four times: an explosion $0E every 2 ticks, at (16, -32), (-16, -32), (32, 16), (-32, 16) ($528A);
  - sound $25 each (V w3/snd.txt F 418, 422, 426, 430);
  - (verification) w3/trace.txt shows only two of v1's four $0E objects ((-16, -32) at F 423 in slot 5, (-32, 16) at F 431 in slot 6) and three of v2's (F 499, 503, 511; the (32, 16) one missing), though $25 sounded four times for each (explosion_spawn $53D2 sends it only after obj_free found a slot: V REA). The missing ones lie about 320 px or more right of the camera x (I: freed at once by an off-screen check, not read in REA). On screen all four should show (I);
  - drawn meanwhile ($4F8A[$1A] = 1);
  - freed at F 435 (V).
  - The gantry goes too: draw_1a is its only drawer (V code; I on the picture, since both kills were off screen).
- **Sound:** none in the cycle.

### 4.2 Pictures and priority

- **The moving part** ($3A088): 80 x 119, 2,696 px.
  - Two rods, each a repeated 8-px cell $4E6 under a cap $4E7 (verification: the sprite list holds each rod as the cap and six 16-px cells $4E6, 16 px apart, at dx +24 and -40: V ride/spr_00600.txt entries 5-23 and REA $3A088 (count $13); the 8-px width is I).
  - The platform $4E3-$4E5, 80 x 16.
- **The gantry** ($3A100): 15 pieces, 80 x 112, 3,665 px: two posts and a top beam from (x0 - 39, y0 - 31) to (x0 + 40, y0 + 80) (V build/archive/w1/types_maps34.md 7).
  - That is x 768-847 and 880-959, y 640-751: 5 x 7 cells of 16 px, cell-aligned (I).
- Palette 14; never mirrored.
- **Priority** (V MAME ride/spr_00600.txt, spr_00950.txt):
  - RoboCop's entries come first, then each press's moving part (19), then its gantry (15).
  - The last entry is on top, so **both parts are in front of RoboCop and the gantry is over the moving part**. This corrects types_maps34.md.
  - Riding, his lowest 8 px are behind the platform. At the top, the beam (y 640-655) crosses him.
- **The explosions:** an explosion lives 10 ticks (V w3/trace.txt: every $0E 20 frames, $FF800A span 10).
  - The press's four overlap 4 at once for about 4 ticks: made 2 ticks apart with 10-tick lives, all four would live at F 431-438 for v1 (I) (corrected by verification: was "3-4 at once"). The run's maximum was 3 (V w3/trace.txt F 512-517) because off-screen ones were dropped (section 4.1).
  - msx/weapons.asm x_ex_spawn holds 2 (plan line 3669).

### 4.3 The MSX technique

- **The gantry: tiles with two patch states**, the $11 bar's machinery (F5_DESIGN 7.3).
  - "With" holds from the map's start, "without" from the kill.
  - At most 35 new cells (fewer: the posts repeat; I), 4.4 KB.
  - It falls behind RoboCop: look question 1.
- **The moving part: VDP deltas on msx/liftvdp.asm's pattern** (ed_job 72-78: scratch, cache, LMMM TIMP, pages, vm_copy with the edge and the seam).
  - The rods are uniform, so a move of d px changes two boxes a press: the platform's union, 80 x (16 + d), and the caps', 2 x 8 x (16 + d).
  - One more LMMM TIMP of the gantry's pixels over each box keeps the gantry in front.
  - VRAM: the gantry 4,480 bytes, the platform 640, the caps 128, the rod 32. Candidates: page 3 beside LV_* (x 80-159 of 864-975) or the movers' lines 768-838 (I: check msx/equ.inc, boss4's VRAM and F7t1c's magnet).
  - The job must not wait for row jobs (the lift lagged up to 18 px: msx/liftvdp.asm:72-75) (corrected by verification: was plan line 3161, which names ed_job 72-78 but not the lag).
- **Sprites:** none. RoboCop keeps his 4 a line.
- **The ground:** gnd_probe's gpb_air → sd_in (msx/obj01.asm:791-809, msx/ramx.asm:508 x_sd_in) (corrected by verification: was msx/obj01.asm:741-750, the ground-cell lookup) gets the presses' boxes, with lift_far.asm's ride and snap (both are the $3xx ground: I, types_maps34.md 7(e)).
- **Cost (I):**
  - ROM about 0.7 bank: cells 4.4 KB, overlay 4.5 KB unless copied from the cells at the map's start, moving part 0.8 KB;
  - code about 1.4 KB;
  - RAM about 24 bytes a press.
- **Risks (I):**
  - VDP time: two presses plus the magnet's mover (x 711) and slabs in the same views;
  - the V9938's R#18 rule;
  - tearing under a riding RoboCop;
  - the reversed priority;
  - a patch change at the kill during a page build.

## 5. The set pieces and the leftovers' truth

- The boss set and the arrest are in main (F7h1-F7h7). Left of them:
  - the death explosions at once: with pairs t + 1 = 3-7 ticks apart and 10-tick lives, about 2-4 (I);
  - the clear's first picture.
- **The sniper's fireball** (projectile type 3; V w3/trace.txt slot 0 F 1147-1182, slot 1 F 1539-1561):
  - 12 px a tick at y 690;
  - its frame (+$22's high byte) grows with age: 0 for 4 ticks, then + 1 every 3 ticks up to 5: 1 from the 5th tick, 2 from the 8th, 3 from the 11th, 4 from the 14th, 5 from the 17th (V REA task_17 $72A8: +$22 < 5, +$23 the 3-tick count; the traces show 0-2 only because both bullets hit first) (corrected by verification: was "2 from the 8th" as its last frame);
  - where it hits, it holds 4 ticks (+$1F 4 → 1, the low byte of the word at +$1E; task_17 frees it at 0) (corrected by verification: was +$1E);
  - it hit RoboCop at F 1170 (energy 20 → 0, clamped at 0) and at F 1556 (33 → 3: the loss of 30 shows there) (corrected by verification: was "20 → 0: a loss of 30" at F 1170).
  - Its picture is $3893E[3], weapon 3's growing comet.
  - The port draws the pistols' bullet, gone at the hit.
  - Proposal: frames 0-5 by age (3-5 the round ball, sym $3897A), and the hold (a preview first) (corrected by verification: was frames 0-2 in two sprite rows; a bullet that flies 11 ticks or more reaches frames 3-5).
- **The slab's home:**
  - In the arcade, $12 is independent: it starts at |dx| <= 96, rolls at 1.25 px a tick, bounces (vy -2.25, sound $26), and up to 3 are in view (V ARCADE_ANALYSIS.md:1620-1626).
  - In the port it holds the street slot.
  - A VDP mover of its own (48 x 14, one frame, never mirrored) frees it (plan line 4537).
- **The explosions' count:** 4 slots in x_ex_spawn, within the sprite budget, or a VDP boom for 3-4 (I).

### 5.1 F7t2d findings (2026-11-23)
- **Crate $A's ground box** (V): solid_ground_boxes $1D08 gives type $A the halves $10, $10, as 6-9 and $B. Map 4's one
  $A (x 1328, y 607) sits on the girders. MAME, RoboCop put at x 1328, y 560: he lands at y 592 on its top, walks on
  it to x 1356, drops from 1358 and lands on the deck at y 624 at x 1383. The port now does the same, tick for tick
  on that fall (Expert, HB-F1XDJ); main fell through it to the deck.
- **The fireball's frames** (V, weapon 3's list $1590E, direction 4): 0 31 x 16, 1 35 x 24, 2 38 x 34, 3 40 x 42,
  4 and 5 46 x 48 px. Only frame 0 exists in the port, as sprites and as item D's ten 16 x 16 VDP pictures
  (tools/msxw3.py w3_pv). F7t2c's preview shows the arcade's frames converted, not pictures in the ROM.
  - Frames 1-5 need new pictures: frames 0-2 by side and 3-5 once, about 5.7 KB at 4 bpp, plus their masks.
  - They also need a VDP mover for boxes up to 58 x 48: 46 px and 12 px a tick. gren.asm's scratch holds 32 x 32
    and pvdp.asm's boxes are 18 px wide.
- **The press's booms** (V, labs kA/kF, lab 85, pit at x 862, both Z80 machines and the FS-A1GT):
  - at both presses' kills, the two enemy slots held $2B and $1D;
  - a slot freed by force at the kill was retaken by a $2B in the next tick;
  - so a sprite explosion beside msx/boom.asm's never finds a slot on map 4.
  - 2-3 at once need boom.asm to draw two or more at a time: a second state, cache and scratch, and its turns in
    ed_job.

## 6. MAME reference (build/dossier/F7t2_map4_rest/)

- **presstrace.lua:** tools/mameobjtrace.lua plus:
  - press_ride: walk into the pit, jump onto v1 while it rises, ride it, then stand at x 915;
  - press_crush;
  - press_w3: walk right, firing;
  - walk(), which fires and jumps after 30 frames stuck.
  - Run from a new sub-folder with `MAMEOBJ_STAGE=4 MAMEOBJ_SCEN=press_ride MAMEOBJ_KEEP=1a,19 MAMEOBJ_FRAMES=3000 MAMEOBJ_SNAP=300-3000/10 MAMEOBJ_ENERGY=40 MAMEOBJ_FLOOR=20`, the Makefile's MAMEENV and MAMEHEADLESS, `-rompath "$MAIN/arcade" -nothrottle -seconds_to_run 300 -autoboot_script ../presstrace.lua robocop`. About 5 s.
- **presslog.py:** state changes and every energy loss.
- **ride/:** both cycles and the rides; snap/robocop every 10 frames from 300; spr_*.txt the shown sprite order.
- **w3/:** MAMEOBJ_WEAPON=3, no KEEP: both kills, their explosions, sounds and points; the sniper's bullets.
- **crush/:** unusable. Frozen at F 540, a watchdog reset at F 584 (I: the KEEP aid).
- **press_strip.png:** w3 F 412-440 and the ride at F 520, 600, 650, 950.
- Older press captures: build/archive/w1/maps34/mame/map4.

## 7. Look questions for the user (previews first)

1. **The press in front of RoboCop** (the arcade) or behind him (tiles and VDP under his sprites: his feet over the platform, his body over the beam).
   - Accept it, as with the rubble (plan 8.11)?
   - Or pay for a sprite overlay of the beam and the platform's top?
2. **The press in map 4's colours:** palette 14 onto map 4's greys, previewed beside MAME's ride/snap/robocop/0035.png.
3. **The sniper's growing fireball** (frames 0-5; corrected by verification: was 0-2) beside the current bullet.

## 8. Unknowns, and how to settle them

- **The crush in play:**
  - a run without KEEP: stand in the gap at x 860, step left under v1 as it descends, log the energy and the state;
  - also whether the lowered platform blocks his walk.
- **The gantry's disappearance on the picture:** kill v2 on screen (weapon 3 from x 760 while it is low), with snapshots every 2 frames for 20 frames.
- **The clear's first picture:**
  - shutter_close ($2A1A, V REA) sets $FF800C bit 2, $FF8016 0, $FF8498 1 and $FF8006 1 before its first wait_vbl1 and sound $30. Whether that empties the shown sprites is not read.
  - Dump the $30C012 list at a clear on sound $30's frame and the next two (build/mame/endfx's route).
  - Then model fx_nospr in checkframe, or fix the port.
- **The slab's priority:** a MAME sprite dump with a slab beside RoboCop.
- **Records 18-19 in the pit:** obj_1a touches only RoboCop (I). Check in a trace.
- **The VRAM homes** for the gantry overlay and the moving part: read msx/equ.inc before F7t2a.
- **The boss set's explosions at once:** count the $0E objects through its 32-pair script with the w3 tracer.

## Verification

Independent check, 2026-11-22, by a second agent: REA (the shared Ghidra session, already open on maincpu.bin), the dossier's MAME traces re-parsed with my own scripts (SP/verify/F7t2_map4_rest/v1.py, v2.py), `tools/spawnlist.py` re-run, and the port's files by line. No new MAME run was needed.

**Claims checked: 52. Wrong: 9 (all corrected in place, marked "corrected by verification"). Unconfirmed: none of those checked; the claims listed as not checked below keep the original agent's marks.**

Confirmed (V), among others:
- obj_1a $903C: the set-up (+$18, +$19, +$29, frame +$12 1, +$38 = x, +$3A = y + 80), the states and their tests, vy $28000 (2.5) down and $FFFF0000 (-1.0) up, the index +$3C mod 4 and the wait from the table, the count-down in state 3.
- The wait tables: $913A = $9146, $9146, $914E; $9146 = 15, 30, 30, 75; $914E = 15, 30, 15, 75 (bytes). ride/trace.txt: the first wait uses index 1; v1 30, 30, 75, 15, 30, 30, 75, 15 (F 645-2895), v2 30, 15, 75, 15 twice (F 719-2909); both spawn at y 671 with energy 1, frame 1; travel 670-755.
- $20FC[$1A] = $21FC (indexed by type), frame 1 = (0, -4, 40, 4); touch (0, -2, 24, 2) and hit (0, -8, 24, 8) boxes (by type - 1, chains in section 4.1); touch_loss $599C[$1A] = $80; armour $4B74[$1A] = 1; sound_class $4C90[$1A] = 0; difficulty_class $5ED0[$1A] = 0; death_boom_keeps $4F8A[$1A] = 1.
- Points: score code $1A at $1DBA + $68 = BCD 00002000; w3 scores 2300 → 4300 (F 419) and 4600 → 6600 (F 499).
- Death: death_scripts[$1A] ($5020) = $5102 = F2,01 x 4, FF; the offsets at $528A = (16, -32), (-16, -32), (32, 16), (-32, 16); sounds $25 at F 418, 422, 426, 430 (and 498-510 for v2); the press freed at F 435; a $0E lives 20 frames.
- draw_1a $9156: draw_big, then the gantry at (+$38, +$3A) by obj_draw_at. $381F8 → $3A084 → $3A088 (19 pieces, cells $4E3-$4E7); $3A0FC → $3A100 (15 pieces).
- The sprite order (ride/spr_00600.txt): RoboCop entries 0-4, a press's moving part 5-23 (19), its gantry 24-38 (15); with sym line 14's rule (the last entry on top) both parts are in front of RoboCop.
- The ride: the walk stuck at x 434 until the jump at F 227; landed on v1 at F 513; up to y 662 on the press at 670.
- The fireball: 12 px a tick at y 690; frames 0 x 4 ticks, 1 x 3, 2 at the 8th in both traces; the hold of 4 ticks.
- shutter_close $2A1A: $FF800C |= 4, $FF8016 = 0, $FF8498 = 1, $FF8006 = 1, wait_vbl1, then sound $30.
- The spawn list: 62 records $F160-$F730, every type count and record index in section 3's table but the $2B row; $1A records 16 and 17 with +$17 1, +$28 4; $1D v2 at 927 and 975, y 751.
- The port: far6.asm:1796-1797 ty_m4 = $03, $04, $09, $0F, $08, $12 (in the build without LAB 93); Makefile targets; msx/ramx.asm:508 x_sd_in; weapons.asm:183 x_ex_spawn with two at most (plan line 3669); plan lines 25 (4:00, $35), 63 (1792 x 512), 3601, 4343 ($700, all locks); ARCADE_ANALYSIS.md:1620-1626; main_68k.sym:14.

Wrong, now corrected: (1) the $2B records spawned behind their trigger (58 is the bike; 272-304 px); (2) the ride's switch to v2 (F 860, not F 945); (3) the loss of 30 (seen at F 1556, not F 1170); (4) the fireball's frame goes up to 5, not 2, so the proposal and look question 3 need frames 0-5; (5) its hold counter is +$1F, not +$1E; (6) gpb_air is at msx/obj01.asm:791-809, not 741-750; (7) the lift's 18-px lag is in msx/liftvdp.asm:72-75, not plan line 3161; (8) `m27enemies` is at Makefile:61; (9) the explosions overlap 4 at once, not 3-4 (I).

Added: w3 shows only 2 and 3 of the four death explosions, the others probably dropped off screen (I); +$27 2 in both moving states; the box tables' pointer chains; the rod's 16-px cells.

Not checked (marks left as the original agent set them): the pit's floor and the street's levels (tools/ground.py), the picture sizes in px and the VRAM byte counts, types_maps34.md section 7, palette 14, the costs and risks (I), the crush run, F7t1c's magnet.

**Verdict:** implementers can rely on it, with the corrections above. The press's logic and its numbers (cycle, waits, boxes, armour, energy, points, death script, draw order) are right. The errors are in the fireball (frames 0-5, not 0-2) and in some references and trace details, and none of them changes F7t2a's design. For F7t2b, plan the fireball's six frames, and settle the explosions' count on a kill seen on screen before sizing x_ex_spawn.
