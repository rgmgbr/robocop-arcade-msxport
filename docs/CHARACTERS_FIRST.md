# Characters first: the user's direction of 2026-11-15

## The user's words
- "eu nao congelei nada. eu so quero tentar aproximar o maximo possivel da versao original, sempre."
- "lá fizemos um bom trabalho (no robocop 2), aqui os inimigos ainda me frustram perdendo as camadas."
- "se tivermos que sacrificar partes do cenário para que isso nao aconteça seria o ideal, mas eu teria que ver
  como isso ficaria antes primeiro."
- "o robocop nunca pode perder camadas, pois normalmente o jogador está centrado olhando para ele e para os
  inimigos. o cenário é secundário em um gameplay"
- "e ai isso valeria para todos os mapas (desde o 1 até o ultimo), com os inimigos aparecendo sem perder
  camadas e com performance boa em todas as maquinas."

## The rules from now on (every map, 1 to 7)
1. **RoboCop never loses a layer.** The single-layer fallback on crowded lines (PORT_PLAN.md, the sprite budget
   of 2026-11-07, after robocop2's adaptive budget) goes.
2. **The enemies never lose a layer** at run time, and their conversion keeps the arcade's look as far as the
   hardware allows.
3. **The scenery gives way.** Palette entries, and other parts if needed, go to the characters.
   - "Frozen" in earlier briefs and memory now means "approved": a change needs a preview and the user's yes.
   - The title screen stays as it is ("NAO MEXA NISSO").
4. **Good speed on every machine,** the V9938 MSX2 included.
5. **Preview first.** The user sees the scenery and the characters (the arcade, the MSX today, the proposal)
   before any of it is built in.

## Why the enemies lose more here than in robocop2 (the facts)
- **The same technique** in both ports: RoboCop at most 5 sprites a line (RC_CAP), an enemy at most 3 (BOB_CAP), OR
  pairs (robocop2/docs/MSX_ARCHITECTURE.md; PORT_PLAN.md 2026-11-07).
- **Colours.**
  - The Amiga's ROBOCOP 2 draws its scenery and its enemies with one 16-colour playfield
    (robocop2/docs/AMIGA_ANALYSIS.md). That is SCREEN 5's own limit.
  - The arcade shows 107-133 colours at once (docs/ARCADE_ANALYSIS.md).
  - Each map's 16 entries were fitted to the scenery first. Stage 1's palette, for instance, has none of the
    thugs' olive and orange tones: the nearest are 19-28 CIELAB away (PORT_PLAN.md 2026-11-07).
- **Size.** An arcade thug takes 10.8-11.3 sprites a picture (types $01 and $2B); robocop2's enemies take 5.2 on
  average. Under the same 3 a line, fewer OR pairs fit a line.
- **Count.** robocop2 shows one enemy at a time. The arcade puts hostages, several enemy types, RoboCop's 3 shots
  and the enemies' bullets on the same lines.
- **The line budget.** RoboCop's 5 and an enemy's 3 make 8. A shot or a bullet on those lines overflows, and
  today RoboCop's OR layers drop.

## The study (after b4d; one fresh agent; no change to the build)
1. **Measure each map** (1, 2, 3 and 5 are converted; the others from the arcade's data):
   - where and how often RoboCop and the enemies lose layers today (the gate's runs: RoboCop's fallback
     pictures, the enemies' cuts);
   - each character's colour distance to the arcade with today's palettes.
2. **From MAME's records:** what shares lines with RoboCop and the enemies (shots, bullets, hostages, other
   enemies), how often, and how many.
3. **Propose, map by map:**
   - a palette with entries kept for the characters, the rest fitted to the scenery. RoboCop's entries could
     sit at the same indices in every map, so that one conversion of his serves all;
   - a sprite plan that never drops a layer. For example: draw the shots and the enemies' bullets with the VDP
     like the grenade, or re-convert the characters to fewer sprites a line once the palette has their
     colours;
   - for each, the VDP time and the speed on the V9938, the V9958 and the turbo R.
4. **Previews,** maps 1 and 2 first: the scenery, RoboCop and each enemy type, each as the arcade, the MSX today
   and the proposal, and pictures in the scene.
5. **The cost** of building it for maps 1-7, and the order.

## Also asked on 2026-11-15
- **The texts between maps.** The user: "existe um texto ou algo entre um mapa e outro quando o jogador passa de
  nível no arcade. isso ainda também nao foi implementado". MAP2_TRUTH has them:
  - ST-01: each round's typed text;
  - EN-04: "ROBOCOP upholds the law." / "Order is maintained." / BONUS 20000 / "Standby for next call.";
  - EN-05: the bonus round.
  They are b6's work, apart from EN-05 (the bonus round), which comes later.

## The study's findings (cf1, 2026-11-15; build/archive/m2/cf/cf1.md, previews in build/m2/cf/cf1/previews)
V = measured, I = inferred. Tools: tools/cf_runloss.py (the MSX's run time, from the gate's RAM traces),
tools/cf_arcade.py (the arcade's line sharing, from MAME's walks), tools/cf_colours.py (the conversions'
losses, the real converters run into a build tree of the study's own), tools/cf_palette.py (palettes and the
scenery's loss), tools/cf_preview.py (the previews, sprites through tools/msxscreen.py's sprite mode 2 model).

### Today's losses
- **At run time (V, gate b4d's eight same-logic traces, the Expert and the HB-F1XDJ, plus b4d's hostage
  lab):** RoboCop never loses a layer (cut_mask 0 on every tick; the VDP never hides a row of his). The
  enemies do, through msx/budget.asm's cuts: map 1 on 50.8 % of the ticks with an enemy shown (3.5 of its 4.6
  pairs cut on those ticks; $01 35.6 %, $2B 59.4 %), map 2 10.9 % ($01 3.4 %, the hostage of a pair 72 %),
  map 3 78.2 % ($01 48.6 %, $2B 66 %), map 5 43.0 % ($01 56.2 %). The chainsaw thug: 179 of 877 ticks while
  RoboCop fires (b4d's lab). Shots left out 118 / 12 / 32 / 12 ticks, bullets 58 / 0 / 40 / 44 (maps 1/2/3/5).
- **What shares the cut lines (V):** RoboCop on most (908 of 1132 cut ticks on map 1), then the enemies'
  bullets (736 on map 1, 547 on map 3, 627 on map 5: a thug's bullet starts at his own gun, on his own
  lines), his shots, the other enemy, the ITEM marker.
- **Characters alone never pass 8 (V, the same traced ticks re-ordered):** RoboCop and the enemies with every
  pair of theirs make at most 8 on a line on every traced tick of maps 1, 2, 3 and 5. Every cut is made for a
  shot, a bullet or the marker.
- **In the conversions (V, CIELAB dE76 to the arcade, the colours as shown):** RoboCop 12.1 (his palette
  bound 8.4: his 1-7 are near the best; RC_CAP 5 costs him 0.7). Stage 1's enemies 20.0 ($01 23.3, $2B 26.0,
  $02 25.5): the palette is the loss (no olive, no orange: their nearest entries 18-25 away), BOB_CAP 3 costs
  1.3-2.0 (uncapped: $01 22.0 with 4.6 pairs a picture instead of 3.0). Maps 2-7's EN2 18.6 ($01 19.4,
  the hostages 21.8: the teal dress 23-35 from any entry).
- **The arcade (I, from MAME's walks; each type's tallest frame):** on map 2's walk r4 RoboCop shares lines
  with an enemy on 71 % of the ticks, with two or more on 53 %, with a hostage on 10 %; his shots are on a
  character's lines on 41 %, the projectiles on 52 %; up to 11 characters on one line.

### The proposal
- **Characters first (the sprite table):** RoboCop, the enemies, then the explosions, the shots, the bullets
  and the marker. No pair of an enemy is ever cut for an effect; on a line past 8 the VDP leaves out the
  effects' rows there. On the traced ticks: no character row past 8 on any map; a shot or bullet loses a line
  of its pixels on 7.0 % of map 1's ticks, 1.8 % of map 2's, 2.7 % of map 3's, 9.1 % of map 5's (V, modelled).
  The effects pass behind the characters where they overlap (the arcade draws them in front). The budget's
  line work (22.7 % of the Expert's time in the busy street, P0) mostly goes (I: faster).
- **Map 1's palette:** entries 0, 8 and 10 to the characters (310, 221, 421: the greedy choice over the
  characters' colours as shown); red 500 and RoboCop's 1-7, 9, 13, 14 kept (his sprites byte for byte; his
  shots' table re-matched: entry 10). Stage 1's enemies 20.0 -> 16.3 ($01 23.3 -> 17.6, $2B 26.0 -> 17.8,
  $02 25.5 -> 17.5); the scenery 9.4 -> 10.0 (area over 15: 2.6 -> 5.3 %, over 25: 0.2 -> 1.6 %; the tan walls
  read dark olive). Maps 2-7's core on map 1 too (one conversion for all) was weighed and is refused: the
  scenery over 15 on 13.8 %, and the beige signs turn peach (a grotesque swap).
- **Maps 2-7's palettes:** unchanged (13 of 16 entries are the characters' already); the hostage's teal is the
  user's question still.
- **Refused:** the shots and bullets drawn by the VDP (the V9938's page builds block every job: 6.5's rule;
  1.5-3 ms of VDP an object a tick, I); RoboCop at 4 a line everywhere (the 4-a-line mock-up of 2026-11-09).

## The user's decisions (2026-11-15, after cf1's previews)
- **Projectiles never vanish.** Losing shots or bullets is not acceptable either: "nao tem de maneira alguma como
  NAO perder os sprites dos tiros? isso inviabiliza o jogo também". The target is three things at once: no
  character layer lost, no projectile lost, no flicker.
- **"1 sim 2 sim"** to the main thread's plan:
  - **A: characters first in the sprite table.** No character's pair is ever cut.
  - **D: a projectile that does not fit as a sprite on its lines is drawn by the VDP** in the play field, like
    the grenade. On the V9938 it follows 6.5's rule during page builds. Box re-layouts that keep every pixel
    (b4d's free layouts) cut how often it is needed.
  - **A prototype on map 1 first,** measured on the V9938, the V9958 and the turbo R. If a case remains that
    cannot be drawn, its frequency is reported before the other maps.
  - **B: map 1's palette R3** (cf1): entries 0, 8 and 10 go to the characters (310, 221, 421). The olive and
    orange thugs come with it; the tan facades turn dark olive; the FOXY LADY letters keep their green on
    entry 15.
- **The order:**
  1. cf2: A and D;
  2. cf3: B;
  3. a test build for the user;
  4. map 2's remaining steps.

## cf2, item A: characters first, built (2026-11-15; build/archive/m2/cf/cf2.md)
V = measured on the lab runs (build/m2/cf/cf2/lab3: b4d's same-logic records replayed, the gate's scenes).
- **The table, front to back:** an explosion's slot (list 4, as the arcade), the shots and bullets with room
  on all their 16 lines (tier 1: in front of the characters, as the arcade draws them), RoboCop, the enemies
  (the slot up high, then the street's: the arcade's order between them, kept), the shots and bullets with
  room for their pixels' lines only (tier 2: behind the characters; the VDP leaves out only their empty
  lines), the ITEM marker. A shot or bullet with no room for its pixels is not a sprite that tick (tier 3:
  until item D draws it, it is left out as before).
- **Tier 2 in the table's count** (F8d, 2026-11-23, V): a tier-2 row is by design a 9th entry on its empty
  lines; the VDP leaves it out there and the picture loses no pixel. A plain count of the table calls that a
  9-sprite line (F8b7's x_w3_t568: a tier-1 bullet, 4 of RoboCop's rows and 3 of an enemy's on display line
  144, the second bullet's empty rows 9-15 there, its pixels in rows 6-8 on lines 141-143 as the 8th). Count
  dumps with tools/gate/sprlines.py: never past 8 with the explosions, tier 1 and the characters, and no
  entry left out where it has pixels.
- **msx/budget.asm cut to what it needs** (its line work now msx/bud_far.asm in FAR4): the lines are counted
  from the characters' rows as the table holds them, in the window of the projectiles' lines; no enemy pair
  is cut for a shot, a bullet or the marker; a pair goes only where the characters alone pass 8 (both enemy
  slots beside him) and for the table's 32. An enemy's rows off the plane take no entry and count on no
  line (the motorcycle's parked rows and every enemy entering from an edge: cf1's side finding).
- **The enemies' pairs cut** (ticks with a cut, of the ticks with an enemy, V, b4d -> cf2): map 1 76.1 ->
  19.1 %, map 2 14.5 -> 0 %, map 3 79.4 -> 63.0 %, map 5 41.7 -> 33.3 %. What still cuts them is the
  table's 32: RoboCop (12-14 rows) and two enemies with every pair pass it by themselves on 8 % of map 1's
  ticks and 24 % of map 3's (cf1 counted the lines only), and the projectiles' entries come first.
- **The projectiles** (V, the replays): tier 2 on 1-3 % of the ticks; tier 3 (no room for their pixels) map 1
  336 on 252 ticks (8.5 %: 191 with one, 42 with two, 19 with three or more), map 2 76 on 74 (2.6 %), map 3
  128 on 86 (4.5 %), map 5 290 on 231 (9.1 %): more than b4d left out (it cut the enemies' pairs for them).
  Item D (the VDP) is what keeps them.
- **Speed on the same course** (V, ticks/s over each replay's stretch before it parts): Expert +3.1 % (map 1),
  +4.4 % (2), +3.2 % (3), -0.6 % (5); HB-F1XDJ +2.9, +2.0, +4.4, +2.7 %. The sprite code's share of the
  Expert's time in the street was 23.2 % before and after a first cut (msx/prof samples): the line work
  shrank, the tiers' work came in; the budget was not the 22.7 % of P0 any more.
- **Logic:** the same over every tick, apart from known VDP gates (bm_on, fo_free) and en_room, where a dying
  enemy no longer gives way to a projectile's line (gates_logic.txt: bcnt is now that gate's own bytes).

## cf2, item D: the VDP for the projectiles with no room (designed and measured, not built)
- **Where it is needed** (V, cf2's replays): tier 3 above. One VDP projectile at a time on 191 / 72 / 57 /
  178 ticks (maps 1 / 2 / 3 / 5), two on 42 / 2 / 19 / 47, three or more on 19 / 0 / 10 / 6. Mostly a thug's
  bullet or RoboCop's level shot on the lines where his gun band (5) and a thug (3) meet; map 5's are
  bullets (289 of 290).
- **The rule (as the brief):** a tier-3 shot or bullet becomes a VDP object for the rest of its life (no way
  back to a sprite: a frame with neither or both). Each picture, one job for all of them: every old box's
  background back from its cache, every new box's background into its cache, every picture drawn (LMMM
  TIMP from its 4-bpp copy in page 3: the shots' and bullets' colours hold no entry 0). The sprite that
  becomes a VDP projectile is first drawn by the VDP where the sprite stands, under it, the picture before.
  The V9958 and the turbo R draw on the ring's columns drawn (none past col_lo-col_hi); the V9938 draws on
  both pages as one job between two bands of a page build (6.5's park, but at every band's end instead of
  VM_DUE 6: a projectile moves every picture), so the bands to come copy the right picture and none is
  copied stale.
- **Its cost** (I, from b3b's measured rates on the V9938, HMMM 8-10 us a byte, LMMM 7-15 us a pixel; the
  V9958's engine the same; the R800 shortens the CPU's part only): a level bullet (9 x 3) about 0.6 ms of
  VDP a picture on the V9958 and the turbo R, 1.1 ms on the V9938 (both pages); a level shot (15 x 3) 1.0 and
  1.7 ms; a diagonal shot (11 x 11) 2.0 and 3.4 ms; the spark (12 x 13) 3.4 and 5.9 ms; the CPU 0.1 ms a
  command to set up (3 a projectile, 5 on the V9938). Three at once: 2-6 ms of the V9938's VDP in a picture
  of 60-110 ms on the 8.5 % of map 1's ticks that need it.
- **What it must solve before it is built:** its job against the other VDP objects that share the street
  (the grenades, the motorcycle, the crates' cells and explosion, ED-209): as their over-object (F5_DESIGN
  6.2 item 6), or it waits and the projectile stands a picture; its pictures in checkframe (pasted as the
  grenades are); its VRAM (14 kinds x 16 x 16 at 4 bpp, 1.8 KB, and 3-6 caches: page 3's free lines differ
  by map); the job's place in feed_step and in the V9938's park. About 700-900 bytes of FAR4 and a step of
  its own (300-450k tokens).
- **Fewer cases (item 3), not done:** RoboCop's look stays byte for byte, so only the enemies' boxes can make
  room: a thug's free layout (tools/freelay.py) with at most 2 boxes on the lines of RoboCop's gun band
  would turn most of tier 3 into tier 1 or 2. Not measured.
- **The table's 32 is the other open question:** it cuts the enemies' pairs on 19 / 0 / 63 / 33 % of the
  ticks with an enemy (maps 1 / 2 / 3 / 5). Sending the projectiles past the 32 to the VDP instead (the
  enemies whole whenever they fit alone) would leave cuts on 8 % (map 1) and 24 % (map 3) of the ticks and
  give the VDP 1,519 / 99 / 1,875 / 648 projectiles over the replays (three or more at once on 8 % of map 1's
  ticks, 19 % of map 3's: cf2's model on b4d's traces, the tools in build/m2/cf/cf2). Fewer sprites a thug
  (a conversion step) or a thug drawn by the VDP when the table is full are the other ways.

## The main thread's review of cf2 (2026-11-15)
- **A is accepted as built** (pictures e_tick378 and x_tick390 checked: the thugs keep their layers) but **is not
  merged until D is built:** alone it loses more shots and bullets than b4d did.
- **The table's 32 (decided here: the user's rules already settle it):** a projectile with no entry left in the
  table goes to the VDP, as one with no room on its lines does (D). An enemy's pair is never cut for a projectile.
- **What the 32 still cuts** (RoboCop and two whole enemies over 32 by themselves: 8 % of map 1's ticks, 24 % of
  map 3's) goes to cf3, with B: the enemies' free layouts (tools/freelay.py) on every converted map, made after
  map 1's new palette since the palette changes the layers. The goals are fewer entries a character and room on
  RoboCop's gun lines. If that cannot close it, cf3 studies a second sprite table switched at a line (R#5/R#11),
  with its Hotbit and V9938 risks, before anything is built. A thug drawn by the VDP stays refused (about 43 ms
  each a tick).
- **The holds on map 1's walks** are judged in cf2d on an identical course (a same-logic replay with the timing
  log): courses that part do not compare.
- **The order:**
  1. cf2d: D built, the holds, negctl, the stack;
  2. A and D merged;
  3. cf3: B and the free layouts;
  4. test96;
  5. map 2's remaining steps.
- **Tokens:** cf1 442k, cf2 587k (227 calls); round 2's agents so far 6.82M.

## cf2d, item D: the projectiles with no room drawn by the VDP, map 1 (2026-11-15; build/archive/m2/cf/cf2d.md)
V = measured on the same-logic replays of b4d's records (build/m2/cf/cf2d/lab2), I = inferred.
- **Built (msx/pvdp.asm, FAR4), map 1 only:** a shot or bullet the table leaves out (tier 3: no room for its
  pixels' lines, or no entry in the 32) is the VDP's for the rest of its life (pv_sh, pv_eb; the tiers give it no
  row). At the picture that leaves it out, the VDP draws it at once where its sprite stood, before show_set
  (under the sprite still shown). After the picture's VBL, one job (feed_step's first work) moves every VDP
  projectile: the boxes that change in groups (unions meeting), each group composed in a scratch (x 164-255,
  lines 840-863) and copied once onto the page being built and the page shown (gn_copy: the V9958's ring split,
  the V9938's pages clipped); its pictures 4 bpp at lines 1008-1023, its caches at x 216-251 of lines 864-927
  (and x 224 of 1008), the kinds' rows at x 244-251 of 1008-1014. Its commands go one after another; on the
  V9938 it parks a page build at its band's end and puts it back before it returns (a park left across
  feed_step let the column's cells finish first and the camera flipped to a half-built page: found in the lab).
  No job when no projectile is the VDP's.
- **Counts (V, map 1, pictures with a job / with D on):** Expert 22.5 %, C-BIOS MSX2 14.2 %, HB-F1XDJ 6.8 %,
  C-BIOS MSX2+ 6.2 %, FS-A1GT (R800) 5.1 %. A job's length with its waits on the VDP and the interrupts (one
  projectile / two / three): Expert 10.8 / 17.9 ms, C-BIOS MSX2 11.3 / 18.5 / 36.3 ms, HB-F1XDJ 8.4 / 20.5 / 32.1
  ms, C-BIOS MSX2+ 8.6 / 20.3 ms, FS-A1GT 4.5 / 9.9 ms; a switch-in 4-10 ms.
- **Speed and holds on an identical course** (V, from 20 s to the replays' parting tick: Expert 417, C-BIOS
  MSX2 448, HB-F1XDJ 452), b4d / A / A+D: Expert 17.35 / 17.89 / 17.41 ticks/s, held passes 23 / 24 / 24, the
  longest run 3 / 3 / 3; C-BIOS MSX2 17.10 / 17.46 / 17.09, held 21 / 18 / 15, longest 2 / 3 / 2; HB-F1XDJ 21.54 /
  21.90 / 21.38; C-BIOS MSX2+ A 21.76, A+D 21.33; FS-A1GT A 29.76, A+D 29.63. **The holds:** A and D hold no
  more than b4d on the same course (cf2's +8 passes compared walks that had parted). D costs A's gain back
  (-2.0 to -2.7 % against A; the same as b4d).
- **Not settled (V):** (1) **frames:** with D the frames check finds enemy layers missing on the Expert's ticks
  375-379 and the HB-F1XDJ's 388-391 (13-74 pixels): a bullet that A left out now gets a tier-1 row, and the
  VDP then shows 9 sprites on some of its lines (suspected: a row the tiers' count misses; the model assumes 8);
  (2) a picture whose job never ran (its projectiles stood a picture): Expert 33 of 874, C-BIOS MSX2 19 of 954
  (another object's job half done: ed_job, ex_job, mostly in ED-209's fight), the V9958 machines 0-1;
  (3) switch-ins not drawn (the projectile missing until the job): 3 and 8; (4) a VDP projectile over a field
  object's rectangle (a ghost when his job captures it): about 20 jobs on the Expert; the other objects' jobs
  do not yet wait for D's pictures (6.2 item 6 not built); (5) maps 2-7: D off (their VRAM not placed).
- **The stack:** 177-201 bytes deep in map 1's play with D (V; STK_DEEP 201).
- **The gate** (V, build/m2/cf/cf2d/gate_cf2d, TAG=93 f2a53d93..., cheat c5a9aa9f..., against ref_b4d): **FAIL, 16 PASS,
  4 FAIL.** PASS: the VDP's rules (split, writes at once, S#1 gaps least 29.1 us, interrupt delay worst 69 T, palette,
  the R800's split, too fast 0, audit clean, Pico+ 0), frames of maps 2, 3, 5 92/92 (D off there), the light, the
  front byte for byte, the cheat chain 8/8, the texts. FAIL: **map 1's frames 44 of 61 exact** (e 6, x 7, c 2, g 2;
  the HB-F1XDJ's 66-96 s the same 69 pixels in five dumps: a picture left behind), and speed, holds and stops on
  walks that part from b4d's. Same logic: the 8 replays part where cf2's did (en_room 418, bm_on, fo_free) or match
  over every tick (e_n3, e_n5, x_n3). **D must not reach a test build as it is.**

## The main thread's review of cf2d, and the user's decision (2026-11-15)
- **Seen:** e_tick378 (b4d, A, A+D). With D the shot and the spark show and the thug keeps his layers. The holds,
  judged on an identical course, show no regression.
- **The user chose "1"** among the main thread's options:
  1. finish D on every map, then cf3, then test96;
  2. cf3 first and a test build without D;
  3. pause this work and close map 2 first.
- **The cost:**
  - so far: cf1 442k, cf2 587k, cf2d 613k (1.64M in all); round 2's agents 7.43M;
  - estimated: D's completion 0.6-0.9M, cf3 0.45-0.65M.
- **cf2e, D's completion** (build/archive/m2/cf/BRIEF_cf2e.md):
  1. negctl first;
  2. the tiers' line count, so the tiers never add a 9th sprite on a line;
  3. no projectile stands a picture or misses one (switch-ins, other objects' half-done jobs, big groups);
  4. the other objects' jobs wait for, or compose over, D's pictures (F5_DESIGN 6.2 item 6);
  5. D on maps 2-7;
  6. the FS-A1GT in Z80 mode;
  7. the gate.

  Then A and D are merged into main.

## cf2e, item D completed (2026-11-15; build/archive/m2/cf/cf2e.md)
V = measured, I = inferred.
- **1. The verifier first** (V, tools/gate/negctl.py on cf2d's gate run and four same-logic runs of its ROM,
  build/m2/cf/cf2e/neg_d4): every control that ran failed on its broken data and passed on the unbroken, 49 of
  53, cf2's masks, tr.tcl's EXTRA, the .ramf to F37Fh and the tiers' and D's models among them. New controls
  (M10, 46-53): D's pictures left out of the model (CHECKFRAME_NOPV), a 9th sprite on a line (transparent sprites
  put in front of the table: the VDP's 8 a line leave a character's layer out), pv_due's new flags (PV_FLAGS:
  the last picture's job never ran, a switch-in not drawn: checkframe fails such a dump whatever its pixels), an
  old dump's .ramf, tier 1 behind the characters (CHECKFRAME_ORDER=behind), tier 2 in front (notier), the byte
  beside the solids' map-word mask. Not run for lack of data: 42 (no map 2 dump of the gate's scenes shows a
  gunman up high in object palette 8 since fid2's courses: b4d's run neither), 48-49 (the flags are new) and 52
  (no tier-2 projectile over a character in the run's dumps): run on the final build. cf2's budget mask lies inside
  RAM the older words already mask (E3E8h-E40Fh), so no control can stand beside it.
- **2. The tiers' line count** (V): cf2d's test of pv_sh in bud_tiers took A, so every shot was judged at y 0: tier 1
  with its lines never counted, and a later projectile (or the characters) made a 9th sprite on them (the Expert's
  ticks 375-379, the HB-F1XDJ's 388-391). Its y is loaded again before bt_one. Every picture of the lab's replays
  checked as the VDP shows the table (build/m2/cf/cf2e/tools/tiers9.py: the characters and tier 1 never past 8 on a
  play-field line, tier 2's pixel lines with room): 0 faults in 10,848 pictures (map 1 on the six machines, maps 2,
  3, 5 on the Expert and the HB-F1XDJ; cf2d's build: 431-640 a replay). The tick dumps e 374-379 and x 388-392 exact.
- **3. No projectile stands a picture or misses one** (V, map 1, the six machines): D's job and its switch-ins no
  longer wait for another object's job half done; they run between its commands, gn_copy's state (GNR+23-35) kept
  in the job's frame (130 bytes). Pictures whose job never ran 0 (cf2d: Expert 33, C-BIOS MSX2 19), switch-ins not
  drawn 0 (3 and 8). Big groups (old and new boxes past the scratch: the old ones restored, then the new ones
  drawn apart) remain: Expert 15, C-BIOS MSX2 36, V9958 3, the FS-A1GT's Z80 17, R800 0 a replay.
- **4. The other objects' commands over D's boxes** (V in part): a generic repair instead of one per job.
  vdp_cmd_go records a command onto a shown page, or from one, whose lines meet the boxes drawn (pv_chk, the
  boxes' lines in pv_ly0-pv_ly1, its first band's DY in pv_dy0, pv_due bit 4); once it is done (the next
  vdp_cmd_go, feed_step, or D's own job first) x_pv_fix does, for each box it met, the command's own operation
  again into the box's cache (a write: the background now under the projectile) and the projectile's picture over
  the page there, or from the cache onto the copy (a read: the copy gets no projectile). Repairs a replay: 129-133
  checks and 9-19 boxes on the V9938, about 35 checks and 1 box on the V9958 and the turbo R. **Not settled:** on
  the V9938, in ED-209's fight, pictures around a repair still differ on the shot line (18-104 pixels at 46 of 48
  dumps of the Expert's and the C-BIOS MSX2's replays; cf2d's build at the same ticks 10 of 10 with larger areas):
  a level shot's picture left on a page, or ED-209's pixels where a box was restored. Not found in this step.
- **6. The FS-A1GT's Z80** (V, cpu_detect made to read MSXVER < 3 in the lab): map 1's replay 20.92 ticks/s, D's
  jobs on 12.5 % of its pictures (one projectile 9.5 ms, like the V9958 machines), no picture left undone.
- **The gate** (V, build/m2/cf/cf2e/gate_cf2e, game_e4.rom f1d5d281..., its cheat build 8926cc29..., against ref_b4d):
  **FAIL, 18 PASS, 4 FAIL, 6 parted.** PASS: the runs, maps 2, 3 and 5's frames 92/92, the light, the front byte for
  byte, every VDP rule (split, writes at once, S#1 least 29.1/34.6 us, interrupt delay worst 68 T, palette, the
  R800's split, too fast 0, audit clean, Pico+ 0), tunes, the cheat chain, texts, same logic e_n3 and x_n3. FAIL:
  map 1's frames 43 of 61 (the V9938's: e 7, c 8; the R800's 2; the HB-F1XDJ's 1; most on the shot line in
  ED-209's fight: item 4's open case), speed, holds and stops on courses that part (b4d's records from tick 130-571
  at bm_on and fo_blk, known VDP gates). negctl on its run: 52 of 53 (42 has no data).
- **Not done in this step (the budget):** item 5 (maps 2-7 keep cf2's tier 3: D is off there; the VRAM found free
  in the gate's dumps is in build/archive/m2/cf/cf2e.md), the big groups, the direct restore of small boxes,
  the V9938's open case of item 4.

## The main thread's review of cf2e (2026-11-15)
- **Accepted:**
  - item 1: negctl holds, and controls 46-53 were added;
  - item 2: the tiers never make a 9th sprite on a line;
  - item 3: no picture is left without its job, and no switch-in is missed;
  - item 6: the FS-A1GT in Z80 mode was run.
- **Open:**
  - item 4 is built, but the V9938 in ED-209's fight is still wrong (case 1);
  - the big groups;
  - D on maps 2-7.
- **The budget:** cf2e stopped believing it had spent 0.85M tokens; the harness counted 0.59M. The next briefs set
  the budget in tool calls: recent steps cost 2.4-3.0k tokens a call.
- **Control 42** needs a gunman up high in palette 8 on map 2. No gate scene shows one since fid2. cf2f adds a scene
  if its budget allows; if not, map 2's audit does.
- **Tokens:** cf2e 589k (242 calls). This work so far: 2.23M. Round 2's agents: 8.02M.
- **Next:** cf2f (build/archive/m2/cf/BRIEF_cf2f.md): case 1, the big groups, D on maps 2-7, and the gate. Then A
  and D are merged, the reference is saved, and cf3 follows.

## cf2f, item D finished (2026-11-15; build/archive/m2/cf/cf2f.md)
V = measured on the lab runs (build/m2/cf/cf2f/lab1: the gate's map 1 walk on the five machines, a picture
every second from 24 s and every half second over ED-209's fight on the V9938 machines), I = inferred.
- **1. Case 1, the V9938 in ED-209's fight (V):** three causes, none of them ED-209's own.
  - A projectile whose box did not change was no item of the job: a group drawn over it took its picture into
    a cache, and its own restore erased the other's pixels; that cache gave a ghost later (two sparks at 69.8 s:
    the 56-pixel ghost of every later picture). An unchanged projectile is now an item (bit 5) that joins any
    group its box meets and never starts one; a switch-in takes every other drawn box in the same way. A group's
    caches never hold another projectile's picture.
  - The page being built's column (x 240-255 of a right build): a repair drew a picture's part there that no
    restore took off (gn_copy keeps every copy out of it while it is drawn), and the caches' parts past the page
    shown's right edge were never taken (the capture is clipped there), so a box restored once the build was
    ready wrote stale pixels that the flip then showed. The repair keeps its picture out of the column (PXF_BB);
    every capture takes the part past the edge again from the column (pv_beyond, read as when ready).
  - A command parked across D's job and recorded by none (no box on its lines when issued): its bands to come
    are checked against the boxes the job drew (pv_rest, pv_chk on NY + cmd_left).
  - The model (tools/checkframe.py) puts D's pictures over ED-209, as the sprites they stand for are and as the
    repairs draw them (one pixel at 89 s).
  - cf2e's probes never saw a read: their `in {0xD0 0x90}` compared strings (pvlab.tcl ar_hit and ovc_hit);
    cf2e's "no other object read a box" and "ED-209 never read that place" were not measured.
  - **Result:** every lab picture exact, the fight's included: Expert 111/111, C-BIOS MSX2 111/111, C-BIOS
    MSX2+ 39/39, FS-A1GT 19/19; HB-F1XDJ 38/39 (44 s: 35 pixels after a group of four, below).
- **2. The big groups (V):** a group past the scratch of one or two projectiles is held (pv_hold): each old
  box's background into the scratch, each new box composed there (the page under it, the old boxes' parts
  over the places they share, into its cache, every member's picture in the slots' order), all onto the page
  being built, then after the next VBL (pv_sync) all onto the page shown, back to back, the old boxes first.
  A group of three or more (pv_bigm): after the VBL, the old boxes restored, every new box's background taken,
  then each drawn. Counts a replay (one or two / three or more): Expert 12/0, C-BIOS MSX2 21/2, HB-F1XDJ 10/14,
  C-BIOS MSX2+ 12/8, FS-A1GT 8/7. Of 63 held groups the copies onto the page shown ended in the blanking or
  above the boxes' top line in all 63 (54 ended in the display's first lines, above the boxes): no frame shows
  a held projectile missing or twice. The groups of three or more still show their projectiles missing for part
  of the frame that follows (I: their compositions run into the display).
- **The stack (V):** 217-229 bytes on map 1's walks (the frame grew by 21 bytes: two boxes and the members);
  STK_DEEP 229.
- **3. Maps 2-7: not done (the budget).** D stays off there (x_pv_init: map 1 only); tier 3 is still lost on
  maps 2-7 as in cf2. The VRAM zero in every gate dump of cf2e's run (V; to be checked against the code):
  page 3's x 146-255 of lines 808-855 on maps 2, 3 and 5 (a scratch of 92 x 24 at x 164, lines 808-831, and six
  caches at x 146-253 of 832-847); x 216-255 of lines 888-927 on all three (four caches); page 2's lines
  728-767 on maps 3 and 5 only (the tile cache's last rows: the pictures, 224 x 16); map 2 has no 16-line band
  for the pictures (packed to their 113 rows with pixels they need a 16 x 113 strip, or 48 x 40). The work
  left: the places as per-map values (pv_cache, pv_sxy, pv_p3's page, the pictures' line), the kinds' rows
  table replaced by pj_pix (spr_hb mapped), the vertical maps' ring (a box across page line 255: vm_copy's
  split, pv_box's window from cur_r23, pv_span and pxf_y01 on ring lines), then tier 3 and D's jobs measured.
- **4. The gate** (V, build/m2/cf/cf2f/gate_h1, game_h1.rom d19c5b5f..., its cheat build 9776c56d..., against
  ref_b4d): **FAIL, 19 PASS, 3 FAIL, 6 parted.** PASS: map 1's frames **61/61** (cf2e 43/61), maps 2, 3, 5
  92/92, the light, the front byte for byte, every VDP rule (split, writes at once, S#1 least 29.1/34.6 us,
  interrupt delay worst 68 T, palette by map, the R800's split, too fast 0, audit clean, Pico+ 0), tunes, the
  cheat chain 8/8, texts, same logic e_n3 and x_n3 over every tick. FAIL: speed, holds and stops, on walks
  that part from b4d's at bm_on (e_n1 449, e_n2 390, e_n5 154, x_n1 453, x_n2 400, x_n5 131: a known VDP
  gate). On the identical courses (the replays to the parting tick): map 1 Expert -2.3 %, HB-F1XDJ -4.8 %
  against b4d; maps 2, 3 +2.3 to +3.3 %, map 5 -1.4 / +8.3 % (D off there). negctl on its runs (neg_h1):
  52 of 53, 42 not run (no map 2 dump with a palette-8 gunman up high).

## The main thread's review of cf2f (2026-11-15)
- **Accepted:**
  - **Case 1 is fixed.** It had three causes, none of them ED-209's own. The lab's Tcl `in` compared strings, so
    cf2e's probes never saw a VDP read.
  - **Groups of one or two projectiles are held to a VBL.** In the 63 measured, the copies ended before the beam
    reached any box.
  - **Map 1's frames: 61 of 61.**
  - **negctl: 52 of 53.**
- **Open:**
  - D on maps 2-7;
  - groups of three or more (0-14 a replay, depending on the machine);
  - the HB-F1XDJ's picture at 44 s (35 pixels, after a group of four);
  - map 1's speed with D: -2.3 % on the Expert and -4.8 % on the HB-F1XDJ against b4d;
  - map 1's holds and longest tick on identical courses, not measured (jobs run up to 81-92 ms);
  - control 42, which goes to map 2's audit.
- **Tokens:** cf2f 626k (197 calls, 3.2k a call). This work so far: 2.86M. Round 2's agents: 8.65M.
- **Next:** cf2g (build/archive/m2/cf/BRIEF_cf2g.md):
  1. D on maps 2-7;
  2. groups of three or more, and the 44 s picture;
  3. map 1's holds, longest tick and speed on identical courses;
  4. the gate.

  Then A and D are merged.

## cf2g, item D on every map (2026-11-15; build/archive/m2/cf/cf2g.md)
V = measured on the lab runs (build/m2/cf/cf2g: the gate's scenes, and b4d's same-logic records replayed with
dumps at D's moments), I = inferred.
- **1. D on maps 2-7 (V).** The same VRAM places on every map, checked against the code (msx/pvdp.asm's header):
  the field atlas's upload covers page 3's lines 768-863 on every map, but its frames (one table for every
  map's atlas) leave x 146-255 of 808-838, x 184-255 of 800-807 and x 236-255 of 768-799 free; the grenades'
  pictures and their two caches end at x 163 of 840-855; the field caches and scratch end at x 215 of 864-927
  (map 2: its second atlas at 856-926, its frames left of x 236 to line 887); the HUD strip 1012-1023, ED-209,
  the boss, the mover and the tile cache lie elsewhere. The scratch is x 164-255 of 808-839; the pictures are
  packed to their rows with pixels (pv_ktab, the kinds' rows table gone); the nine caches are pv_ctab's (slot
  8 elsewhere in map 2). The pictures are written after fo_init's atlas (x_pv_pics). No tile-cache slot taken.
- **The vertical ring (V):** a job works in a frame of its own (PVF_RF: the page's lines less the shown view's
  first line + 6), so no box of the job passes the frame's line 255; its copies onto the pages go in two at
  the ring's page line 255 (pv_gcopy), the repairs take a box's part past it apart (x_pv_fix, PXF_PT), and
  pv_span's FFh tells pv_chk the boxes reach the page's end. On the vertical maps no box is cut at the view's
  edge (its lines past the view lie in the rows drawn beside it). checkframe pastes D's pictures by dr0.
- **Two faults found on the way, both before cf2g but met only on map 2 (V):** x_pv_fix, run inside another
  object's vdp_cmd_go, left IX and IY on its own frame (map 2's solids and movers use them: the replays of map
  2 crashed); and a mover's command over a box, recorded while a page build was parked, lost its repair when
  bp_out put the build's band back into last_cmd (the V9938's map 2: holes of 9 x 3 pixels where the taker's
  picture met a bullet, 35 of 36 pictures). pv_fix_w and pv_run_w keep IX and IY; bp_out repairs first.
- **Pictures (V, a3):** with VDP projectiles in the dumps, map 2 Expert 36/36, C-BIOS MSX2 36/36, HB-F1XDJ
  32/32; map 3 HB-F1XDJ 17/17, Expert 24/26 (1-2 pixels at a vertical bullet's last line, below); map 5
  45/45 and 44/44; map 1's walk 39/39 on both.
- **D's work (V, a3, pictures with a job / mean / longest; switch-ins):** map 2 Expert 9.9 % 11.8 / 25 ms, 2;
  HB-F1XDJ 8.2 % 10.5 / 37 ms, 8; map 3 13.6 % 25.7 / 92 ms, 16 and 9.5 % 21.7 / 82 ms, 16; map 5 14.8 % 22.5 /
  63 ms, 28 and 15.2 % 19.6 / 59 ms, 32. No picture whose job never ran, no switch-in missed.
- **2. Groups of three or more (V):** held as one or two were (pv_hold): the scratch's two rows hold five
  places each (R_N above, R_O below), so up to PV_HK = 5 members; pv_bigm is left for six or more and ran in
  no lab run (cf2f: 0-14 a replay). The copies onto the page shown now go member by member: every old box a
  member's new box meets (its own first), then the new box, then the old boxes left (cf2f's order, every old
  box then every new one, kept a projectile missing for all the group's copies while the beam ran down).
  Held groups (a4, the gate's scenes and the replays): 8-20 a run on map 1, 11-17 on map 3, 7-17 on map 5, 0-1
  on map 2, by members 1-4. The HB-F1XDJ's picture at 44 s (cf2f: 35 pixels after a group of four) is exact on
  the same walk (a group of four held at 43.92 s), and so are its 39 pictures. Left (I): a member's own two
  copies can still meet the beam, as a single group's copy can (any VDP object's copy onto the page shown).
- **3. Map 1's speed on identical courses (V; b4d's same-logic records replayed to the parting tick, the hold
  probe; a5 = the final code on map 1):**

  | Machine | Ticks/s b4d -> D | Held passes (holds), longest | Longest tick |
  |---|---|---|---|
  | Expert (ticks 1-462) | 17.07 -> 16.71 (-2.1 %) | 24 (14), 4 passes -> 20 (16), 2 passes | 266 -> 301 ms |
  | HB-F1XDJ (2-452) | 21.52 -> 20.77 (-3.5 %) | none (V9958) | 107 -> 156 ms |
  | C-BIOS MSX2 (1-448) | 17.10 -> 16.72 (-2.2 %) | 21 (16), 2 -> 16 (12), 2 | 249 -> 235 ms |

  The holds are no worse; the longest tick is, on the Expert and the HB-F1XDJ. No held group's VBL wait lies in
  those ticks: the Expert's (43.57 s) holds three switch-ins (15, 18, 18 ms) and a job for seven VDP
  projectiles (100 ms), the HB-F1XDJ's (39.55 s) a switch-in and two jobs (51 ms). D's commands come 1-2 ms
  apart even for 27-byte boxes (the CPU's work a command), and 6-12 ms pass before a job's first command
  (its items, groups and the build's park). Tried and taken back: leaving out a copy onto the page being
  built while its parked build's bands were still to copy those lines (bp_skip's rule) changed none of
  these numbers and broke two of the gate's pictures on the C-BIOS MSX2 (42 and 48 s, ghosts on the shot
  line: a build's bands do not always come in line order). Left (I): fewer commands a projectile, switch-ins of
  one picture as one job, or fewer VDP projectiles (cf3's free layouts) would bring the longest tick down.

## The main thread's review of cf2g (2026-11-16)
- **Accepted:**
  - **D runs on every map.** One set of VRAM places, checked against the code. The vertical ring's copies and
    repairs are cut at page line 255.
  - **Two older faults are fixed,** both met only on map 2: x_pv_fix's IX and IY (the crash) and bp_out's lost
    repair (the V9938's holes).
  - **Groups of up to five are held,** their copies member by member. The HB-F1XDJ's picture at 44 s is exact.
  - **The gate:** maps 2, 3 and 5's frames 92/92 with D on; map 1's 60/61 (g_m1_096 not judged: its dump came
    3.93 s late, as in b4d's run); the VDP rules PASS; negctl 52/53.
- **A correction:** the table in cf2g's item 3 above holds a5's numbers (the copy left out, taken back in
  85493f0). The final code's numbers (a4 = g2; build/archive/m2/cf/cf2g.md) are:

  | Machine (ticks) | Ticks/s b4d -> D | Held passes (holds), longest | Longest tick |
  |---|---|---|---|
  | Expert (1-463) | 17.09 -> 16.74 (-2.0 %) | 24 (14), 4 passes -> 21 (15), 2 passes | 266 -> 301 ms |
  | HB-F1XDJ (2-453) | 21.53 -> 20.80 (-3.4 %) | none (V9958) | 116 -> 157 ms |
  | C-BIOS MSX2 (1-601) | 15.72 -> 14.87 (-5.4 %) | 22 (17), 2 -> 19 (15), 2 | 249 -> 248 ms |

  On the C-BIOS MSX2, D costs -2.2 % to tick 448 and about -12 % from tick 449 to 601 (I, from the two
  windows). It costs most where the street is busiest.
- **Not ready to merge:**
  - map 1's longest tick is worse on the Expert (+35 ms) and the HB-F1XDJ (+41 ms);
  - four of the Expert's pictures are not analysed: map 3's two with 1-2 pixels and one with 19 (a4's course),
    and map 2's one of 36;
  - no picture has caught the vertical ring while the scroll moves, or a box across page line 255;
  - the held groups' copies were checked against the beam by group, not copy by copy.

  Control 42 still goes to map 2's audit.
- **Tokens:** cf2g 693k (234 calls, 3.0k a call). This work so far: 3.55M. Round 2's agents: 9.34M.
- **Next:** cf2h (build/archive/m2/cf/BRIEF_cf2h.md):
  1. D's cost, on identical courses;
  2. the Expert's pictures left;
  3. the vertical ring on pictures;
  4. the beam, copy by copy;
  5. the gate.

  Then A and D are merged.

## cf2h, D's cost, the last pictures, the gate (2026-11-16; build/archive/m2/cf/cf2h.md)
- **Item 1, D's cost (V, profiled, then cut):** a sample of the PC every 20 us inside every D job on map 1's
  same-logic replays (b4d's records): the VDP is busy only 10-13 % of a job's time. The Z80 is the cost: the
  interrupts (music, PCM, the split) 20-23 %, the commands' issue in the fixed code 15-17 % (vdp_cmd_go's copy
  into last_cmd, band_cut, the OTIR), their set-up in FAR4 9-10 %, the polls 5-6 %, the job's own logic 31-38 %
  (the groups made pair by pair, each item's union made again for every pair). Cut: each item's union made once
  a job (PVI 17, the frame 215 bytes); D's commands written straight into last_cmd and issued without the copy,
  the repair check and band_cut where no band is cut (pv_iss; gncopy.asm's GC_CMD and GC_ISSUE per bank); a
  picture's switch-ins in one job, none when no sprite stood there. D's time a command -8 to -15 % on maps 1, 2,
  3 and 5, the switch-in jobs fewer. Map 1 on identical courses (b4d -> cf2g -> cf2h): the Expert 17.09 ->
  16.74 -> 16.56 ticks/s, 14.17 -> 14.20 pictures/s, longest tick 266 -> 301 -> 284 ms, holds 24 (14) -> 21
  (15) -> 23 (14); the HB-F1XDJ 21.44 -> 20.72 -> 20.44 ticks/s, 16.81 -> 17.27 pictures/s, longest 116 -> 157
  -> 138 ms; the C-BIOS MSX2 15.72 -> 14.87 -> 14.96, longest 249 -> 248 -> 236 ms, holds 22 (17) -> 19 (15) ->
  21 (17). Not met: the longest tick on the Expert and the HB-F1XDJ (I: D's job runs inside the tick, so a tick
  that is long already grows by it; only a job that overlaps the logic would remove that). STK_DEEP 303.
- **Item 2, the Expert's pictures left (V):** on cf2h's code, the same replays with the same dump moments: map 3
  26 of 26 exact (cf2g's 41.8 and 52.0 s, 1-2 pixels, and the 19 pixels at 24.7 s no longer occur: the course's
  pictures moved with the timing). In cf2g's dumps both map 3 cases lie inside one VDP vertical bullet's box (kind
  11, page lines 212-222, its 9th row) beside a spark sprite; their cause is not established. Map 2: 35 of 36, the
  one (52.2 and 52.3 s, after the logic parts) is not D's: a pickup's lower 4 lines (page 1, x 153-168, lines
  213-216) show the crate's wood for two pictures while the solids' block steps (sl_blk+6 0Bh to 0Ch); no VDP
  command wrote there from 50 s on. It goes to map 2's audit with control 42.
- **Item 3, the vertical ring on pictures (V):** lab 97 (msx/bud_far.asm, never shipped: every shot and bullet
  the VDP's) on map 2's walk with jumps (m2b): the scroll moving (R#23 43 to 104) with 1-5 VDP projectiles on
  screen, 8 pictures in a row on the Expert (64.0-65.8 s) and 8 on the HB-F1XDJ (57.7-58.9 s), all exact under the
  model. A box across page line 255 never happened: 12 runs on maps 2 and 3 (b4d's replays and the m2, m2b,
  m2g, m2k, m3, m3b walks, R#23 up to 114 on map 2), so that path (pv_gcopy's two copies, x_pv_fix's PXF_PT) has
  no picture yet.
- **Item 4, the beam, copy by copy (V, the same-logic replays of maps 1, 2, 3 and 5):** each copy D makes onto a
  page shown, from its start to its end (S#2's CE), against the beam's line (from vbl_count's write): Expert 75
  of 762 / 18 of 206 / 38 of 252 / 45 of 428 copies meet the beam (maps 1 / 2 / 3 / 5), the HB-F1XDJ 14 of 207 /
  3 of 104 / 6 of 112 / 29 of 240, the C-BIOS MSX2 77 of 844 / 15 of 193 / 34 of 238 / 8 of 77: 6-15 % of the
  copies. A held group's copies (after the VBL) meet it 0-3 times a replay (3 on the Expert's map 3, 1 on the
  HB-F1XDJ's, 2 on the C-BIOS MSX2's maps 1 and 3). Not fixed: a copy meeting the beam can show its box half
  old, half new for one picture. The long copies (4-8 ms: unions up to 92 px wide, a copy issued in the blanking
  that runs into the play field) meet it most.
- **Item 5, the gate (V; h4 = h3, TAG=93 77e40fe2, cheat 74723114; against ref_b4d):** 20 PASS, 3 FAIL, 5 parted.
  Every picture exact: map 1 61/61, maps 2, 3 and 5 92/92, the light 20/20, the cheat chain 8/8, the texts. The
  VDP rules PASS: writes at once 0, S#1 least 29.1 / 34.6 us, the split's worst delay 89.3 T, Pico+ 0, audit
  clean, R800 split shift 12 (tolerance 12). Same logic over every tick e_n3, x_n3, x_n5. Parted at bm_on, a known
  VDP gate: e_n1 449, e_n2 390, e_n5 123, x_n1 453, x_n2 388. FAIL: speed, holds and stops, which compare walks
  that part from b4d's. negctl on a run of h4's own (rec and play s): 51 of 53. Control 42 has no map 2 dump with
  a gunman up high (map 2's audit). The R800 split's control fails on its unbroken run (r800cmp against
  ref_test92: the shift went past 12 there, while it is 12 in the gate).

## The main thread's review of cf2h (2026-11-16)
- **Accepted:**
  - **D's cost is cut:** 8-15 % a command, and a picture's switch-ins run as one job. The C-BIOS MSX2's longest tick
    is under b4d's (236 against 249 ms).
  - **Every gate picture is exact:** map 1 61/61, maps 2, 3 and 5 92/92. The vertical scroll moving with VDP
    projectiles is exact on both VDPs (lab 97).
  - **Map 2's pickup** (52.2 and 52.4 s) is not D's. It goes to map 2's audit, with control 42.
- **Accepted for now; the user judges them on their machines in the next test build:**
  - **Map 1's longest tick:** 284 against b4d's 266 ms on the Expert, and 138 against 116 on the HB-F1XDJ. Both
    are within the spread between builds (about ±20 ms). Ticks/s are 1-5 % under b4d's.
    - Closing the gap needs D's commands fed between the logic's steps. That is a redesign (est. 0.6-1.0M tokens),
      done only on the user's call.
  - **The beam:** 6-15 % of D's copies onto the page shown meet it, so a box can show half old, half new for one
    frame.
- **To fix before the merge (cf2i):**
  - **The splits' timing moved:**
    - The R800's split had a largest shift of 12 VDP ticks in the gate (cf2g: 6), and 72 on negctl's unbroken run
      of control 21.
    - The Z80 split's worst interrupt delay rose from 67.7 to 89.3 T.
    - Every frame still had its one split.
    - Not the suspect: band_cut. It returns at once on the V9958, and never cuts a box under NX 32 and NY 26.
  - **A box across page line 255** still has no picture.
- **Tokens:** cf2h 492k (188 calls, 2.6k a call). This work so far: 4.04M. Round 2's agents: 9.83M.
- **Next:** cf2i (build/archive/m2/cf/BRIEF_cf2i.md):
  1. the splits' timing back to cf2g's;
  2. a box across page line 255, on pictures;
  3. the gate and negctl.

  Then A and D are merged.

## cf2i, the splits' timing, a box across page line 255, the gate (2026-11-16; build/archive/m2/cf/cf2i.md)
- **Item 1, the splits' timing: D's code did not move them.**
  - The R800's split lands on the same VDP ticks in every build from b1 to h4 (machine time mod the frame: R#8's
    earliest, median and latest 316614, 316692, 316698 on maps 2 and 3). r800cmp's 12 ticks are the log's grid:
    tl_grid takes the frame's phase from the earliest VBL probe, which the R800's instruction then delays by 0, 6
    or 12 ticks, run by run (map 3: cf2g's grid +6, cf2h's +12). negctl's 72 is a slot of one frame (map 2's
    colours 0-7 written once in the split) against test92's run: the same in cf2g's logs; cf2g's negctl took its
    own run as the reference.
  - The Z80 split's worst delay is an FH that fell into the input's DI sections, the same in every build: cf2h's
    89.3 T in C-BIOS's keyboard read (GTSTCK and GTTRIG: 93 T with the interrupts off), cf2g's 67.7 T in kb_row
    (65 T). Fixed: read_input reads row 8 itself (kb_row, the cursor keys through GTSTCK's own table, C-BIOS
    0.31's at 1820h); kb_row and vram_ati hold the interrupts off only for their port pairs (40 and 51 T).
- **Item 2, a box across page line 255** (lab 97, the projectiles moved by the debugger onto page line 254: lab only).
  On i1 the Expert's map 2 showed 26 such pictures, 17 of 18 dumps exact: in one the box's part from line 0 came
  a picture late. The split's gate kept the job's last command (vi_later) and the job ended; the next VBL's
  cmd_kick issued it with the next picture. Fixed: pj_end waits for a gated last command (cmd_redo). On i2: the
  HB-F1XDJ's map 2, 18 of 18 exact (26 pictures), its map 3 6 of 6; D's time a command 1.874 ms (cf2h 1.869).
- **Item 3, the gate** on i2 (c58bfa6a; cheat bf4c326c) against ref_b4d: FAIL 20 PASS, 3 FAIL (speed, holds,
  stops: walks parting from b4d's), 5 parted at known gates (bm_on, sl_blk). Every picture exact; the VDP rules
  PASS; the split's worst delay 65.0 T (cf2g 67.7, cf2h 89.3); the R800's split 6 ticks. negctl 52 of 53 (control
  21 PASS against ref_b4d; 42 not run: map 2's audit). Not done: the Expert's crossing on i2v, map 1 on identical
  courses.
- **Checks after the hand-back:** pj_end's wait on the Expert: i1 left 5 (map 1) and 3 (map 2) gated last commands
  to the next interrupt (e_q2's 16 ms late); on i2 all 7 were issued and done before the job ended. Map 1 on
  identical courses, i2 against h4: the Expert 16.85 / 16.56 ticks/s, longest tick 257 / 284 ms, held 21 / 23;
  the HB-F1XDJ 20.45 / 20.44, 135 / 138 ms. Room: fixed code 990 (967), FAR4 217 (216). The stack's deepest
  in play 301 (STK_DEEP 303 holds). Ready to merge.

## The main thread's review of cf2i, and A and D merged (2026-11-16)
- **Accepted:**
  - **Item 1:**
    - The splits' "move" was the measuring grid, not the code.
    - The input change was reviewed. kb_dir is a 16-byte table in the ROM, holding the values of C-BIOS 0.31's
      GTSTCK table (opposite keys cancel). Nothing reads the BIOS at 1820h, so the input is the same on every
      machine, and the same-logic replays, which press the keys through the matrix, agree.
    - vram_ati's PUSH AF runs with the interrupts on (+2 bytes). Painted: 301 on the Expert's map 1 and 295 on the
      HB-F1XDJ, so STK_DEEP 303 holds.
  - **Item 2:**
    - The fault and the fix are the V9938's alone. The V9958's gate never shuts: vdp_issue goes straight to vi_go.
      So the HB-F1XDJ's pictures cannot show the fix.
    - The Expert's probe does show it. On i1, 5 last commands (map 1) and 3 (map 2) were left to the next
      interrupt, one of them 16 ms late (the torn box). On i2, all 7 were issued and done before the job ended.
- **Map 1 on identical courses** (b4d's records; b4d / cf2h / cf2i):

  | Machine | Ticks/s | Longest tick |
  |---|---|---|
  | Expert | 17.09 / 16.56 / 16.85 | 266 / 284 / 257 ms |
  | HB-F1XDJ | 21.44 / 20.44 / 20.45 | 116 / 138 / 135 ms |

  - The longest tick accepted in cf2h's review is now:
    - under b4d's on the Expert;
    - 19 ms over it on the HB-F1XDJ, within the spread between builds.
  - Ticks/s are 1.4 % (Expert) and 4.6 % (HB-F1XDJ) under b4d's, the cost of D's jobs.
- **Merged (b6ed4ca):**
  - `make rom TAG=93` and `make rom TAG=93 CHEAT=1 INVULN=1` give the gate's ROMs byte for byte: c58bfa6a... and
    bf4c326c....
  - `make test`: 117 OK.
  - **The gate's reference is now tools/gate/ref_cf2_omsx22.tsv** (from gate_i2). Its speed, holds and stops
    are this run's own, since the walks part from b4d's at A and D's VDP gates (bm_on, sl_blk).
- **Still open:**
  - the beam: 6-15 % of D's copies onto the page shown, accepted for now; the user judges it in test96;
  - x_pv_fix's PXF_PT across page line 255, still unseen;
  - map 2's pickup (lower 4 lines) and negctl's control 42: map 2's audit;
  - cf2g's map 3 pixels: not reproduced.
- **Tokens:**
  - cf2i: 420k (138 calls, the checks included);
  - this work so far: 4.46M;
  - round 2's agents: 10.25M.
- **Next:**
  1. cf3: B, map 1's palette R3; the enemies' free layouts on every map;
  2. test96 to the user.

## cf3a, item B: map 1's palette R3 (2026-11-16; build/archive/m2/cf/cf3a.md)
V = measured (build/m2/cf/cf3a/measure.txt: dE76 to the arcade as the screen shows it, the default grade).
- **Item 1, the palette and stage 1's conversions** (tools/msxlevel.py STAGE1_PAL, fixed:
  `310 000 321 555 012 111 222 333 221 500 421 344 210 430 443 141`):
  - The scenery as --pal maps it (entries 0-14, the lightness guard of 20); the 8 arcade colours the frozen palette
    put on 15 (STAGE1_ON15: the FOXY LADY letters, the beads of MADE THE AMERICAN WAY) keep the green 141. The
    scenery alone, cf1's plain measure: mean dE 9.48 -> 9.99, over 15 2.4 -> 4.4 %, over 25 0.5 -> 1.6 %, hue past
    45 degrees 0.8 -> 1.2 %, lightness past 20 0 -> 0.
  - Stage 1's hand maps that named the frozen palette's gaps are gone or moved: the thugs' MATCH_AS and MATCH_AS_PAL
    (skin to browns, olive cloth to greys) and the rider's TROUSERS (greys): each pen its nearest entry, as cf1's
    approved previews; the grenade's olive body from entry 0 (the scenery's dark olive 110) to the olive 221 (8).
  - RoboCop's compositions are matched against the palette they were approved in (msxsprites.py FROZEN1): his blob
    is byte for byte the same but for 4 colour bytes of his shot up (lines 12-15 on the near-black red 100, now
    210, 210, 210 and black). His looks show only 1-7, 9, 13 and 14, which R3 keeps.
  - Objects (dE as shown, before -> after): $01 23.30 -> 17.56, $2B 26.01 -> 17.78, $02 25.49 -> 17.51, $1D 16.12
    -> 13.87 (the skin: 32.1 -> 20.3 on $01); the gunman's atlas 21.66 -> 12.33; the motorcycle 10.07 -> 7.32 (VDP),
    17.43 -> 16.16 (sprites); the car's light 15.15 -> 10.69; ED-209 8.82 -> 9.02; the crates' explosion 15.66 ->
    17.46 and the explosion $0E 19.88 -> 21.59 (the near-black red 100 goes); the grenade 11.64 -> 14.26 (its body
    lighter); the ITEM marker the same (entry 15). Pairs a picture as before but the motorcycle's sprites (3.60 ->
    3.40).
  - Maps 2-7's conversions (build/conv/m27) are byte for byte the same (every file, the .npz by their arrays).
    The maps that still show stage 1's set and palette in the ROM (3 and 5; their sceneries build/conv/stage<N>,
    made with --pal stage1.pal) are converted again against R3: their old tiles under R3 would swap colours.
- **Item 3, the gate's model:** no code change is needed. checkframe, the "palette by map" gate (palseq), the
  light's writes and the car light's rows read the build tree's stage1.show.pal, stage1.anim and .anim58 and the
  ROM's light tables: on cf3a's build (889f12e6, cheat 7c69c733) every picture is exact under R3 and palseq passes.
  The controls the change touches still fail on their broken copies (44: a VBL's entry 8 as map 1's, now 221; 45:
  READY?'s edge as map 2's red). The same-logic check compares map 1's map words in MAPRAM (tile numbers): R3's
  conversion numbers stage 1's tiles anew, so a replay of main's records fails at tick 1 on them (named om16+n,
  the overlay's label); with them masked (lab mask, build/m2/cf/cf3a/mask_cf3a.txt) the replays are main's to the
  crates' explosion's VDP gate (bm_on). Not a gate change: both sides of later comparisons hold R3's tiles.
- **Item 4, the gate** (build/m2/cf/cf3a/gate_r3, against ref_cf2): FAIL 26 PASS, 7 FAIL, 3 parted. Every picture
  exact (map 1 61 of 61, maps 2, 3 and 5 92 of 92, the light 20 of 20, the cheat chain 8 of 8); the front byte for
  byte (35 moments); the VDP rules PASS (the split's worst delay 65.0 T, S#1 reads 0 under 21/29 us, the R800's
  split shift 0); the HUD the same pixels under its own colours. FAIL: speed, holds and stops (the time-scripted
  walks part from ref_cf2's at 24.4 s: other courses) and map 1's same logic (the map words above). Same logic with
  main's records: maps 2 PASS (e, x), 3 PASS (e) and parted at sl_blk tick 412 (x: a dying enemy's room at a
  picture's budget), 5 PASS (x) and parted at bm_on tick 715 (e); map 1 masked: parted at bm_on, ticks 463 (e)
  and 587 (x). negctl 51 of 53 (42 and 52 not run: no such dump in the run).
  Map 1 on identical courses (main's records, ticks to the parting; main / cf3a): the Expert 16.57 / 16.62
  ticks/s, longest tick 217 / 199 ms; the HB-F1XDJ (ticks 2-453) 21.34 / 21.40 ticks/s, 132 / 132 ms (cf3a.md).
- **Item 5, the pictures** (build/m2/cf/cf3a/previews, ROBOCOP_ARCADE_cf3a_01 to 14): main's records replayed on
  both builds, the same logic tick dumped (tr.tcl KDUMPS), rendered by tools/msxscreen.py, the arcade's scenery at
  the same camera. **Look questions for the user:** READY?, PLAYER 1 and GAME OVER's edge (entry 11, 18 pixels)
  turns from the dark green 010 to R3's 344 on every map (picture 12; keeping it needs map 1's palette in PAL_RAM
  and a fixed edge colour: not built); maps 3 and 5, which show stage 1's set and palette until their own steps,
  follow R3 (pictures 13, 14: map 3's area over 15 7.6 -> 53.6 %).
- **The texts' edge, kept (the main thread's call, 2026-11-16):** READY?, PLAYER 1 and GAME OVER show main's dark
  green 010 in entry 11 on every map (tools/convsets.py TX_EDGE). Map 1 has no PAL_RAM (MAPRAM holds its words), so
  mkrom writes pal_tx beside pal_grades in the fixed code (map 1's grades with that entry 11, 96 bytes); x_tx_on
  points pal_base at it on map 1 and copies its entry 11 into PAL_RAM on maps 2-7, x_tx_off points map 1 back at
  pal_grades (FAR4 +14 bytes; no RAM; the palette is written where it was). palseq takes TX_EDGE as the edge;
  texts.py requires it in every READY? dump. On 7064068b (cheat 07bf2b82) the READY? dumps equal main's pixel for
  pixel (map 5's strip under them follows R3); frame by frame (every frame the edge was set: map 1 and 2's READY?
  on the Expert, the HB-F1XDJ and the FS-A1GT, map 1's GAME OVER on the first two) no frame with the display on
  shows an entry but 1, 11 and 15. Gate: every picture exact, the VDP rules, palseq, the texts, the front and the
  light PASS; the broken copies (palseq: an edge as R3's 344, entry 8 as map 1's; texts: the edge as 344, as map 2's
  red) fail.

## The main thread's review of cf3a, and B merged (2026-11-16)
- **Accepted: B as the user approved it.** Checked on pictures 02, 06, 07, 08, 12 and 13.
  - The thugs show orange skin and olive cloth, nearer the arcade.
  - The tan facades read dark olive, and the FOXY LADY letters stay green.
  - RoboCop, the HUD, ED-209's greys and the title do not change.
  - The explosions stay red. They lose their near-black red, the cost cf1 named.
- **The texts' edge was the main thread's call, not a look question:** the user froze the texts' look.
  - The code was reviewed. In x_tx_on, the LD HL between the CP and the JR Z leaves the flags alone. Only
    isr.asm's pal_of and scrinit read pal_base, and nothing compares it with pal_grades. pal_tx's high byte can
    never be PAL_RAM's.
  - Maps 3 and 5 also take pal_tx while the texts show: they still use stage 1's palette.
- **Not built here: a make rule for the placeholders.** The maps that show stage 1's set (3 and 5) have their
  sceneries made by hand with `--pal build/conv/stage1.pal`. The merge ran them as cf3a's report writes them
  (build/m2/cf/cf3a/merge_build.sh). A make rule is due when a map's step next touches them.
- **Asked the user (2026-11-16, pictures 07, 02 and 13 sent):** maps 3 and 5's placeholders follow R3 until their
  own steps. Map 3 goes khaki: the area over 15 rises from 7.6 to 53.6 %. The options:
  - accept it until map 3's step, the main thread's recommendation;
  - an interim palette for map 3, about 100-150k tokens.
- **Merged (66a22b7):**
  - The make targets in MAIN (merge_build.sh) give the gate's ROMs byte for byte: 7064068b... and 07bf2b82....
  - `make test` OK.
  - **The gate's reference is now tools/gate/ref_cf3_omsx22.tsv** (from gate_t3). Its speed, holds and stops are
    this run's own: the new tiles move the walks' courses from 24.4 s.
- **Tokens:**
  - cf3a: 554k (232 calls, the texts' follow-up of 39 calls included);
  - this work so far: 5.01M;
  - round 2's agents: 10.80M.
- **Next:**
  1. cf3b: the enemies' free layouts (tools/freelay.py) on stage 1's set and on maps 2-7's set. The goal is the
     32-entry residual: RoboCop and two whole enemies over the table's 32 on 8 % of map 1's ticks and 24 % of
     map 3's, and fewer projectiles sent to D.
  2. test96.

## cf3b, the enemies' free layouts (2026-11-16; build/archive/m2/cf/cf3b.md)
V = measured on main's own same-logic records (5ebfee1, game_t3 7064068b: maps 1, 2, 3 and 5 on the Expert and the
HB-F1XDJ, build/m2/cf/cf3b/gate_fl and trace), I = inferred. Lab tools in build/m2/cf/cf3b/tools.
- **Item 1, the cases on main (V; % of the ticks with an enemy, maps 1 / 2 / 3 / 5):** an enemy's pair is cut on
  21.3 / 1.6 / 61.6 / 23.4 %. By cause (cutwhy.py):
  - the table's 32 by the characters alone (RoboCop's rows, the marker's, both slots whole): 5.5 / 0.2 / 20.0 / 0.5 %;
  - the table's 32 with the projectiles kept: 7.3 / 0.1 / 19.7 / 3.4 %. msx/bud_far.asm bud32 counts n_pj (tier 1
    and 2's rows) before it cuts the enemies' pairs, so a pair is cut for a projectile, against the rule decided in
    the review of cf2 ("an enemy's pair is never cut for a projectile");
  - the characters' 8 on a line: 0 / 0 / 0 / 0.5 %;
  - cut_hold's steadier cuts (the street slot keeps its pairs cut CUT_HOLD 8 ticks after the need): 8.5 / 1.3 / 22.0 /
    19.1 %.
  - D's projectiles: 844 / 339 / 295 / 326 projectile-ticks, three or more at once on 73 / 15 / 27 / 7 ticks.
  - RoboCop's gun lines with no room (his 5 and the characters' 8 on a line): 6.3 / 4.5 / 0.1 / 1.2 % of the ticks,
    always the lines -47..-32 of a thug on the street (his chest band); 125 / 121 / 0 / 0 of D's projectile-ticks
    cross them.
  - The 32's frames: $01 (frames 6, 1, 4, 2, 3 and 7 most) on map 1; $01 and $2B (3, 1, 4) on map 3; $1D 9 and
    $02 4 on map 5. Stage 1's thugs stand on the sprite line 223 (and 127, 111, a jump's arc): FREE_NOT_DY1 -6.
- **Item 2, the search's objective (tools/freelay.py --entries, --ceiling, --gun, --stage1):** the fewest sprites a
  picture whose colour error (Converter.box's) stays within the band layout's, then the least error: each count is
  searched from the last one's layout, from its sure candidates (a pair or a box less: never worse than the
  budget's own cut) and 3 seeds of 10,000 steps; --gun LO,HI keeps 2 sprites at most on RoboCop's gun lines;
  --ceiling F studies what fewer sprites would cost. Stage 1's converter (tools/msxenemies.py without --m27) applies
  FREE_LAYOUT1 by (type, object palette), the left facing as the stored layout mirrored (dx -> -14 - dx).
  tests/test_freelay.py: the rules on synthetic pictures. With FREE_LAYOUT1 empty both converters give main's
  outputs byte for byte (enemies_spr.*, m27/enemies2.*; the .npz by their arrays).
- **Item 3, stage 1's set (V; 3 seeds of 10,000 steps a count, from the sure candidates; build/m2/cf/cf3b/search4):**
  within the band layout's error, of $01's 16 frames and $2B's 8 only $01's frame 2 has fewer sprites: 8 for 9, error
  347,205 -> 345,733. Its pixels are worse: 78 against 69 whose lightness is 20 or more from the arcade's, 7 against 6
  whose hue turns past 45 degrees (lookcmp.py), and 12 more seeds at 8 sprites found none within the error. **None is
  stored:** FREE_LAYOUT1 stays empty, and stage 1's conversions and the ROMs are main's byte for byte (7064068b,
  07bf2b82 from this branch). The thugs' band layouts are already tight: a free layout gains 0-3 % of the error at the
  same count (frame 11: 9 %), and one sprite less costs 4-38 % (curve5.txt). RoboCop's gun lines at 2 sprites
  (--gun -47,-32) hold within the error on frames 2, 3, 4 and 8 only, at the same counts; not stored.
- **What fewer sprites would close (V, model32.py on main's traces):** with the thugs ($01, $2B) at most 10 / 9 / 8
  sprites a picture, the 32 by the characters falls from 5.6 to 4.0 / 1.8 / 0.5 % of map 1's ticks with an enemy, and
  from 20.0 to 15.4 / 7.2 / 3.1 % of map 3's. $01's frame 2 alone at 8 would close 19 of map 1's 142 and 47 of map 3's
  394.
- **A look question for the user (picture 05):** the thugs at 9 sprites. The free layout of 9 costs 2-27 % of the
  band layout's error on every tick (dE as shown +0.0 to +1.5). On a 32 cut, though, today's picture is the band
  layout less its least-gain pairs, 4-68 % over it, and the free layout of 9 is never worse than that (frame 5 of
  $2B: +1.8 against +68.2 %).
- **Item 4, maps 2-7's set:** not searched. Map 2's 32 cuts 0.2 % of its ticks with an enemy, and its thugs are the same
  shapes. The chainsaw thug's b4d layout stays.
- **The 32 with the projectiles kept, a lab (V; build/m2/cf/cf3b/p32.patch, game_p32 9a19e5cd, never shipped):**
  bud32 without n_pj, so that a projectile past the 32 goes to D as cf2's review decided.
  - Cuts (maps 1 / 2 / 3 / 5): 21.3 / 1.6 / 61.6 / 23.4 -> 12.1 / 1.6 / 51.4 / 2.1 %.
  - D: 844 / 339 / 295 / 326 -> 2,173 / 376 / 1,904 / 1,282 projectile-ticks; three or more at once on 73 / 15 / 27 / 7
    -> 328 / 36 / 348 / 199 ticks.
  - Identical courses (main's records replayed; ticks/s, main -> p32): map 1 the Expert 16.63 -> 16.56, the HB-F1XDJ
    16.84 -> 16.49; map 2 14.22 -> 14.52 and 18.59 -> 18.60; map 3 18.55 -> 16.96 (-8.6 %) and 19.14 -> 16.90 (-11.7 %).
  - The logic is main's to known VDP gates (bm_on, sl_blk) or over every tick.
  - Pictures 01-04: map 3's thug up high keeps his layers.
- **Item 8, the study of a second sprite table switched at a line (no code; build/archive/m2/cf/cf3b.md):** on main's
  traces every tick over 32 on every map fits two tables split at one line (rows within 2 lines of it in both), the
  characters alone and with every projectile, D's too. The line falls at 128-207, mostly 144-191. Its risks are the
  switch's window on the three VDPs and the Hotbit's rules; its cost is about 400-700k tokens and a test on the
  user's machines.
- **For the main thread:** p32 is the rule cf2's review decided, at map 3's speed; the thugs at 9 sprites are the
  user's look call; the second table is a study, not built.

## The main thread's review of cf3b, merged (2026-11-16)
- **Accepted as a finding.** The thugs' band layouts are already tight: no stage 1 picture loses a sprite without a
  worse look, so nothing is stored. The tooling, the tests and the measurements are merged (15e2ea9); the ROMs are
  unchanged (7064068b, 07bf2b82).
- **A correction to what the user was told:** "8 % of map 1's ticks, 24 % of map 3's" was cf2's model of the 32 by
  the characters alone. Measured on main, an enemy's pair is cut on 21.3 / 1.6 / 61.6 / 23.4 % of the ticks with an
  enemy (maps 1 / 2 / 3 / 5). The causes are:
  - the 32 by the characters alone;
  - bud32 counting the projectiles kept (n_pj), against cf2's review;
  - CUT_HOLD's 8 ticks after each need.
- **Confirmed in the code:** msx/bud_far.asm bud32 adds n_pj to RoboCop's, the enemies' and the marker's rows before
  it cuts a pair. Its own comment says so, so A was built this way, and the review of cf2 missed it.
- **The decision goes to the user (2026-11-16), with test96 as merged:**
  1. **The second sprite table switched at a line** (R#5/R#11). On main's traces it fits every tick over 32 on every
     map, the projectiles included, which also removes most of D's copies.
     - The main thread's recommendation, in two stages:
       - a test ROM for the user's machines (the switch's window, the Hotbit's rules), about 60-100k tokens;
       - then the build, about 350-600k tokens.
     - p32's rule (no pair cut for a projectile) is built into it.
  2. **p32 alone** (the decided rule; about 150-250k tokens).
     - Cuts fall to 12.1 / 1.6 / 51.4 / 2.1 %.
     - The cost is D's copies (x2.6 on map 1) and map 3's speed (-8.6 % on the Expert, -11.7 % on the HB-F1XDJ).
  3. **The thugs at 9 sprites** (a look question, cf3b picture 05).
     - The characters' 32 falls from 5.6 to 1.8 % (map 1) and from 20.0 to 7.2 % (map 3).
     - Every tick pays 2-27 % more colour error.
- **Tokens:**
  - cf3b: 392k (123 calls);
  - this work so far: 5.40M;
  - round 2's agents: 11.19M.

## The user's decision (2026-11-16): the second sprite table
- **The user chose option 1** ("1", after test96 was sent): the second sprite table switched at a line (R#5), in two
  stages.
  1. **cf4a, LAB 6:** a test ROM for the user's machines and openMSX's three. It answers what openMSX cannot model:
     - where a mid-frame R#5 write takes effect on the real V9938 (the Hotbit) and the SX-2's V9958, and how much it
       jitters;
     - whether the 2-line band held in both tables hides every seam;
     - whether the Hotbit's running commands survive a mid-frame R#5 change to another value.
     About 60-100k tokens.
  2. **cf4b, the build,** designed from LAB 6's results: about 350-600k tokens. It includes p32's rule: no enemy pair
     is cut for a projectile (bud32 stops counting n_pj).
     - **Its speed bar** (the user asked about speed, 2026-11-16):
       - The split runs only on the pictures that need it: more than 32 entries, or a projectile sent to D for want
         of an entry. Every other picture keeps one table and costs nothing new.
       - Measure ticks/s and the longest tick against main on identical courses (the Expert, the HB-F1XDJ, the
         FS-A1GT). Maps 1 and 3 are where D's copies are replaced.
       - Any loss goes to the user before a merge.
- **Map 3's interim palette:** no answer. It stays as merged until map 3's own step (the recommendation).
- **test96:** the user's results are awaited.
- **While the user tests LAB 6:** map 2's rest (BRIEF_b4d items 2-6, b5, b6), one agent at a time. cf4b follows
  LAB 6's results.
- **cf4a, LAB 6 built (2026-11-16):** build/m2/cf/cf4a/ROBOCOP_ARCADE_lab6.ROM and its notes (docs/PORT_PLAN.md,
  "LAB 6"). openMSX: B in force on line S in most frames and from S+1 always; a switch 2 lines above the HUD's split
  works, 1 line misses it. The Hotbit's and the SX-2's results decide cf4b.

## The main thread's review of cf4a, LAB 6 sent (2026-11-16)
- **Accepted (merge 17093f5):** msx/lab6.asm, `make lab6`, tools/lab6.tcl and tools/lab6res.py.
  - Main builds the same ROM: 75976278..., 131,072 bytes.
  - The product's ROMs are unchanged.
  - The switch's first VDP write comes about 105 T after its S#1 read, plus the M1 waits: 32-36 us, over the
    Hotbit's 29 us. Riding on the HUD's split it comes about 106 T after. Checked in the source.
- **openMSX's answers** (the Expert, the HB-F1XDJ and the FS-A1GT agree within a ninth):
  - B is in force on line S in 8-9 ninths of the frames, and from S+1 always. It never lands before S.
  - Each line of added delay moves the landing one line later.
  - 0 wrong bytes anywhere.
  - The switch can come within 2 lines of the HUD's split; at 1 line every split is missed. Above S 197 the switch
    rides on the split.
- **Sent to the user 2026-11-16:** build/msx/ROBOCOP_ARCADE_lab6.ROM with its notes. The Hotbit's and the SX-2's
  results pages are awaited. Those pages give cf4b its band, the FH's line, and whether the V9938 needs R#18's
  stop-and-reissue for the switch.
- **Tokens: cf4a 388k (36 calls), against 60-100k estimated.**
  - The estimate counted calls at cf3b's rate (about 3k a call). This step's calls carried a 2,100-line source and
    three 5-minute openMSX runs: about 10.8k a call.
  - cf4b's 350-600k was estimated the same way. Measured against A's build (cf2, about 0.6M) and D's six steps
    (3.4M), cf4b is 0.6-1.2M, likely in two steps. The user hears this before its launch.
  - The characters-first work so far is 5.79M; round 2's agents total 11.58M.

## A defect found by b4e (2026-11-16): weapon 2's shot can vanish
- **Found (V, b4e):** D draws kinds 0-13 only (pv_ktab; msx/pvdp.asm leaves out kinds 80h/90h). A weapon 2 shot that
  gets tier 3 (no room) is drawn by nothing. That breaks the user's rule that no projectile ever vanishes. Not
  measured yet; weapon 2 shows only on map 2 today.
- **Assigned to cf4b.** The second sprite table gives room to most projectiles. D must still take weapon 2's shot for
  the lines that hold 8. Page 3 is full on map 2 (b4e's map: field atlas, grenades, the second atlas, the boom's
  scratch, the sprite tables, the HUD strip, D's scratch), and cf4b also needs 2 KB there for the B tables. So cf4b
  starts with a VRAM plan for map 2 and the vertical maps.
- **Maps 3 and 5:** weapon 2's colour indices are map 2's. A map that gets weapon 2 later needs its own remap
  (b4e's w2_shot.png, fourth column).

## The user's answers after LAB 6 (2026-11-16)
- Dots showed at the screen's top on the Hotbit during LAB 6 and went away, never in the HUD (docs/PORT_PLAN.md,
  "LAB 6 on the Hotbit").
- **"2 sim":** cf4b is approved at 0.6-1.2M tokens, in two steps.
- **"3 segunda tabela e ai depois precisamos finalizar o mapa 2 de qualquer maneira. isso está tomando muitos
  tokens e tempo":** cf4b first, then map 2 is finished (b4f, b5, b6, the audit, b7) without detours. Every brief
  from here keeps its scope tight.

## cf4b, stage 1: the second sprite table in the game (2026-11-16; build/archive/m2/cf/cf4b.md)
- **Built (maps 1 and 5, the Z80):** a picture whose rows pass the 32 is split at a line S chosen per picture
  (msx/swfar.asm); table B (R#5 = A's ^ 28h: 1F800h, 1FC00h) from a line interrupt at S-2 (msx/isr.asm sw_arm,
  the RAM routine sw_isr; on an effects' line, inside its interrupt first: sw_pcm), the VBL puts A back. Rows
  touching S-2..S+3 are in both tables at one index; bud32 counts no projectile (p32). The vertical maps and the
  R800 keep one table. The model (tools/msxscreen.py split_band, tools/checkframe.py) renders the split and fails a
  band that differs; lab 41 (the band a line short) fails it.
- **Measured (V, the gate's same-logic replays of b4e's records, Expert + HB-F1XDJ; cf3b's cuts.py):** pairs cut on
  ticks with an enemy, maps 1 / 2 / 3 / 5: main 20.9 / 3.3 / 19.5 / 25.7 %, cf4b 0.0 / 2.4 / 15.7 / 1.0 %. D's
  projectile-ticks 770 / 496 / 205 / 692 -> 726 / 546 / 852 / 754; ticks with 3+ at once 86 / 28 / 11 / 24 -> 89 / 57 /
  153 / 38 (maps 2 and 3: p32 without a split). The planner keeps every projectile a line holds, else the characters'
  line and each projectile while both tables hold it.
- **Speed on identical courses (ticks before each replay's parting):** map 1 -1.0 % (Expert) / -2.1 % (HB-F1XDJ),
  map 2 -2.1 / -1.1 %, map 3 -9.7 / -6.8 %, map 5 -3.0 / -1.3 %. The gate: every picture exact (61/61, 92/92, 20/20,
  8/8; 12 split pictures), the VDP rules PASS; speed, holds and stops FAIL against ref_b4e on map 1's scripted runs
  (e_m1 -7.1 %, the turbo R's pictures -18 %: p32's D load there, no split on the R800).

## cf4b stage 1, the main thread's review (2026-11-16; build/archive/m2/cf/cf4b.md, branch cf4b e87ec34, not merged)
- **Built:** the second table on maps 1 and 5 on the Z80.
  - The band is S-2..S+3, with padded tables in A's order.
  - The planner is msx/swfar.asm. The switch rides on the effects' interrupts when near them (sw_pcm); sw_isr is
    in RAM.
  - Table B is at 1F800h/1FA00h (R#5 F7h) and 1FC00h/1FE00h (FFh), and R#11 stays 3.
- **Pairs cut** (main -> cf4b; maps 1 / 2 / 3 / 5):

  | | Map 1 | Map 2 | Map 3 | Map 5 |
  |---|---|---|---|---|
  | main | 20.9 % | 3.3 % | 19.5 % | 25.7 % |
  | cf4b | 0.0 % | 2.4 % | 15.7 % | 1.0 % |

  D's projectile-ticks go 770 / 496 / 205 / 692 -> 726 / 546 / 852 / 754.
- **Speed on identical courses** (Expert / HB-F1XDJ, ticks/s):
  - map 1: -1.0 / -2.1 %, the longest tick 234 -> 250 ms / 122 -> 141 ms;
  - map 2: -2.1 / -1.1 %;
  - map 3: -9.7 / -6.8 %;
  - map 5: -3.0 / -1.3 %;
  - the turbo R on map 1: -18 % pictures/s.
- **Gate:** FAIL on speed, holds and stops. Every picture is exact (12 split pictures among them), every VDP rule
  PASSes, and the 7 partings are at known VDP gates.
- **Room and stack:** fixed code 268 free (from 726), FAR 801 (from 1,822). STK_DEEP was not re-measured.
- **Judged (main thread):**
  - Map 3's and the turbo R's losses are p32 running where no split exists: the planner cannot hold those
    projectiles, so D draws them. Stage 2 makes p32 apply only where the split runs (sw_can's no-split path counts
    n_pj as main does) until the vertical maps and the R800 get the split.
  - Maps 1 and 5's loss is the split's own cost: 2-20 planner passes of about 2 kT, and both tables written in
    full. Stage 2 reduces it. What is left goes to the user.
- **Tokens:** stage 1 568k (180 calls). The approved 0.6-1.2M leaves stage 2 about 0.6M.

## cf4b stage 2, item 1: merge-ready for maps 1 and 5 (2026-11-16; build/archive/m2/cf/cf4b.md, "Stage 2")
- **p32 only where the split runs:** bud32's path with no split counts the projectiles as main does. The vertical
  maps and the R800 budget as main: map 3 on identical courses -9.7 / -6.8 % (stage 1) -> -0.0 / -1.0 %; pairs cut
  on maps 2 and 3 3.3 / 19.7 % (main 3.3 / 19.5 %), D's projectile-ticks 483 / 214 (main 496 / 205).
- **The split's cost cut:**
  - the planner takes the first line that holds every row, the last picture's first, the candidates made only when
    it fails; with no such line the characters' line is still the best one, so that projectiles keep their room;
  - x_sw_map writes each row's two entries instead of clearing 128 bytes;
  - the colour writers skip a row that is not in the pass's table (no junk line); they call two RAM hooks
    (msx/ram2.asm), live only in a split's passes.
- **Identical courses** (main's records replayed; Expert / HB-F1XDJ, ticks/s against main, the longest tick):
  - map 1: -1.0 / -1.1 % (stage 1 -1.0 / -2.1 %), 233 / 137 ms (main 234 / 122);
  - map 5: -0.9 / -1.3 %, 100 / 96 ms (main 89 / 84);
  - maps 2 and 3, no split: -1.9 / -0.1 % and -0.0 / -1.0 %.

  Left for the user: about 1 % ticks/s, and one VBL more on a heavy tick with a split picture (its second pass).
- **Fixed code** 651 bytes free (cheat build 628): the attribute table's writers are FAR's. STK_DEEP 303 holds
  (279-299 measured on the replays). Pairs cut on maps 1 / 5: 0.0 / 1.0 %, as stage 1.
- **Gate (ref_b4e):** every picture exact (61/61 with 8 split, 92/92, 20/20, 8/8), the VDP rules PASS, the front
  byte for byte; speed, holds and stops FAIL on the scripted runs, which part from main's course (the 8 replays part
  at known VDP gates, bm_on and sl_blk+41, after 118-563 identical ticks). `make test` 121 OK.

## cf4b stage 2, the main thread's review; test97 sent before the merge (2026-11-16)
- **Done:** item 1 only, merge-ready for maps 1 and 5 (dbe74f5 on `cf4b`, not merged). Stage 2 used 374k tokens and
  185 calls, so cf4b has used 942k of the approved 1.2M. Items 2-6 are left: build/archive/m2/cf/cf4b.md, "What is
  left (stage 3)".
- **Checked:**
  - The gate's rows (gate_c2): the pictures exact, the VDP rules PASS, the gated ROMs' SHA-256s as reported.
  - Speed, holds and stops FAIL only on the scripted runs, whose courses part from main's at the known VDP gates.
    x_m1 40-100 is 13.3 % under main (stage 1: 13.0 %, unchanged by stage 2's cost cuts). Whether that is the course
    or the split is unproven for map 1's ED-209 part: the real machines decide.
- **test97, sent from dbe74f5 before the merge.** The user asked: "consigo testar o mapa 1 rapidamente com essa nova
  mudança antes de aplicar para todos?"
  - The ROMs: game_test97.rom 92eab4f8..., its cheat build eccc553c... Each differs from the gated TAG=93 build only in
    the TEST number's byte.
  - What to watch: the Hotbit's screen top (LAB 6's dots), the rows at the switch's line on the Hotbit and the SX-2,
    and map 1's speed (ED-209's part) against test96.
- **Waiting on the user:**
  - the merge, after test97;
  - the order of the rest:
    - the vertical maps' table B and the R800 now, at about 0.4-0.7M, over the approval;
    - or at map 2's end, with b4f's map 2 VRAM plan keeping its room. The plan covers table B, the drum's flight,
      weapon 2's pictures for D, and the boss and van.
- **Merged after test97** (2026-11-16). The user, on test97 against test96: "sim parece sim. nao vi diferença", the
  same speed. The gate's reference is now tools/gate/ref_cf4b_omsx22.tsv. On the Hotbit: "testei. joguei normal no
  hotbit": no dots at the screen's top and no wrong rows reported.
