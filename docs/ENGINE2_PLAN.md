# Engine 2: the hardware's limits out of the player's sight (plan, 2026-11-08)

The user (2026-11-08): players blame the port for the hardware's limits they see in play; robocop2
dealt with them well; bring its best, what worked, here ("motor novo mais eficiente"). This plan
measures where this port stands, lists robocop2's techniques that fit (its
docs/MSX_ARCHITECTURE.md and docs/PERF2_PLAN.md) and orders the work. Each step is measured before
and after, checked exact on the three machines, and ends in a test ROM.

## 1. Where the port stands (test22, measured in openMSX)

- **Enemies at once**: one on the street and one up high (the user's cap: 8 sprites a line, no
  flicker, no holes). The arcade shows thugs in twos and threes and up to five gunmen up high at
  once (the restaurant's five, held there by the camera lock until they are shot:
  docs/ARCADE_ANALYSIS.md, "Spawns"). The rest wait their turn and come one after another: the most visible limit.
- **Colours cut**: a street thug that shares its lines with RoboCop and the bullets loses OR layers
  (its pairs' one-layer versions): 52 of the last 610 checked pictures (8.5 %), all in the street
  slot; the gunmen up high were never cut. Seen as the thug's colours changing for a moment.
- **Speed (Gradiente Expert, MSX2)**: 28.8-29 ticks a second walking, 19.4-22.4 in the busy
  windows (a thug, a gunman, bullets; the arcade runs 28.7). test21 had the same; type $01 costs
  up to 8 % in the busiest window. The MSX2+ is faster, the turbo R's R800 holds 30.
- **Where the MSX2's time goes** (tools/msxprof.py on rg_sample: 15,000 samples, 1 ms apart, the
  busy windows 20-35 s of the usual walk):

  | Block | Share |
  |---|---|
  | The enemies' sprites and the budget (budget.asm) | 39.1 % |
  | His patterns and colour rows into VRAM, the bullets' (bullets.asm: rs_upload 11.4) | 16.8 % |
  | The VDP feeder, the scroll (scroll.asm: feed_step 9.1) | 10.8 % |
  | His rows (robosprites.asm) | 7.9 % |
  | The enemies' logic (enemies.asm, obj01.asm) | 7.2 % |
  | The HUD's row and cells (hud.asm) | 4.5 % |
  | Waiting for the next tick (frame.asm wait_tick) | 4.1 % |
  | The interrupts | 3.4 % |

  Top routines: rs_upload 11.4, feed_step 9.1, en_upload 8.1, en_rows 7.6, robo_rows 4.5,
  add_iv 4.3, budget 3.4, vdp_busy 2.8, band_max 2.6. The game's own logic is under a tenth: the
  time goes into sprites, and most of it into the CPU's writes to VRAM (a composition's patterns
  are up to 19 x 32 bytes, sent with OTIR whenever it changes, that is nearly every tick).
- **VRAM**: pages 0-1 the display (the V9958's ring, the V9938's two pages); from 10000h the
  stage's whole tile set (392 tiles, lines 512-911); lines 912-959 free (6 KiB); 960-1023 the two
  sprite sets. No room for anything new.
- **The view**: 200 play-field lines against the arcade's 240 (the HUD strip took 12): the window
  gunman ($07, y 304) would show only his lowest ~14 px.

## 2. robocop2's techniques and their fit here

1. **Play-field objects** (robocop2's decision 13, `field.asm`): objects that stay put are drawn
   into the play field by the VDP, in all 16 colours, composed off the screen (the background's
   tiles, then the objects with LMMM/TIMP) and copied onto the page in one HMMM; the scroll's new
   cells where one stands are composed instead of drawn. Here: the gunmen up high ($02: they rise,
   aim and fire where they stand) and the window gunman ($07). Gains: several of them at once, as
   many as the arcade shows; their exact colours; their sprites and pattern slots freed. Their
   fall when killed is the one movement: drawn there too (a moving rectangle) or handed to a
   sprite slot. robocop2's engine is 4,700 lines with two scroll engines and big items; here a
   lean one for still objects, with its lessons (compose off the screen, one copy, never half
   old and half new; the V9938's builds carry the objects).
2. **A tile cache with replacement** (robocop2: 256 tile slots, clock replacement, tiles from
   ROM): the stage's 392 tiles need not all sit in VRAM. 256 slots (lines 512-767) free lines
   768-959 (24 KiB) for the play-field objects' frames and composing, and for sprite patterns.
3. **The sprite pipeline's VRAM traffic** (robocop2's performance campaign 2: decision-identical
   items, each measured): the patterns of his walk's compositions and the street thug's frames
   kept in VRAM (in the freed lines) and copied into the sprite tables by the VDP (HMMM) instead of
   the CPU's OTIR; colour rows and attributes written only where they change; the budget's
   per-tick passes trimmed (its band and pair tables kept from tick to tick when nothing moved
   between bands).
4. **A steadier budget**: when the street thug must lose OR layers, keep the same pairs cut for a
   while and choose the least visible ones (robocop2 cuts by the pairs' visual gain), so its
   colours do not flick from one picture to the next.
5. **Smaller wins**: the HUD's row rebuilt only when a value changes (4.5 % now); the feeder's
   polls (vdp_busy 2.8 %).

Not possible without flicker or holes: more than one street thug beside RoboCop on the same lines
(RoboCop up to 5 sprites a line, a thug 2-4, the line's 8). robocop2 found moving software
enemies too slow on the MSX2 (its scroll took ~60 % of the VDP); here the V9958's ring leaves the
VDP more room, a question for later (an MSX2+ extra must never cost the MSX2 anything).

## 3. Order (proposal)

1. **Small, visible**: the budget's steadier cuts (2.4) and the HUD's redraw (2.5); measured.
2. **The tile cache** (2.2): the VRAM room everything else needs; decision-identical (the same
   picture), checked exact.
3. **The play-field objects** (2.1): the gunmen up high several at once, as the arcade's; then the
   window gunman (with a choice on the view for him).
4. **The sprite traffic** (2.3): his and the thug's patterns by VDP copies; target the MSX2 at
   the arcade's 28.7 ticks a second in the busy windows.

Each step: the profile before and after (tools/msxprof.py), checkframe exact on the Expert, the
HB-F1XDJ and the FS-A1GT, a test ROM for the user's machines.

## 4. Progress

- **Step 1, done**: the HUD's row was rebuilt every tick by a z80asm misparse (`ld b,h_bstep+1-h_e`
  assembled as `ld b,h`: an operand starting with a register's letter and `_`); written `0+...`, it
  is rebuilt once a second. `cut_hold`: the street slot keeps its cut pairs for CUT_HOLD (8) ticks
  after it last needed them (the least gain first): consecutive pictures show runs of 4-8 the same
  instead of a cut every other picture.
- **Step 4, first part, done**: the sprite uploads of 32 and 16 bytes and the attribute table go
  through unrolled OUTIs (robocop2's outi32: 18 T a byte against OTIR's 23); openMSX's
  too_fast_vram_access (tools/openmsx_game.tcl rg_too_fast) counts no lost write on the Expert.
  Tried and dropped: skipping a pattern slot that already holds the entry (rp_key, ek_key): his
  compositions and the thug's frames share almost no entry at the same slot, and the comparisons
  cost more (rs_upload 12.3 -> 12.6 %).
- Measured on the Expert (ticks in 5-second windows of the usual walk, test22 -> now): 145 -> 146,
  112 -> 118, 104 -> 109, 97 -> 117. A busy tick that passes 33 ms waits for a third VBL (20 ticks
  a second); about a sixth of the busy windows' time is that wait (feed_step, vdp_busy,
  wait_tick).
- **Step 2, done**: the tile cache (msx/tiles.asm, robocop2's clock replacement): 255 slots in VRAM
  lines 512-767, the stage's tiles loaded from the ROM's strips as the column jobs want them (16
  lines of 8 bytes by the CPU while the VDP is idle; a new column brings about 4 new tiles, about
  3,600 T-states each); its tables at D100h (ERAM). VRAM lines 768-959 are free. Checked: 80 dumps
  exact on each of the Expert, the HB-F1XDJ and the FS-A1GT (the start, cameras to 1186), no
  VRAM write lost (rg_too_fast); the Expert's windows 143, 114, 109, 107 ticks.
- **Fixes found on the way**: z80asm gives an `equ` that refers to a symbol defined later the value
  0, silently: the tile cache's `tc_ref`/`tc_hand` (after `TC_SLOTS`, then defined in tiles.asm) sat
  at address 0 (the BIOS ROM: its writes lost; the cache's clock read ROM bytes), and step 2's
  checks passed by luck. TC_SLOTS now comes first; after a build no RAM-map equate is 0 but those
  meant so. A blob's .inc is appended to rom.inc before `org 4000h`: data there (the field's first
  table) took the ROM's header. The attribute table's 129 bytes (32 rows) through outi_b passed the
  shortened chain's end; it now goes 64 at a time.
- **Step 3, done**: the play-field objects (msx/field.asm, tools/msxfield.py): the gunmen up high are
  drawn into the play field by the VDP, in all 16 colours, as many at once as the arcade shows (five
  field slots running the same logic: obj_02). Each has a still rectangle, 32 x 64; its strips (one
  a map column) are captured once into its cache from a page where the column was drawn and the
  object never was, then the object is composed in a scratch (its cache, then its frame with LMMM,
  TIMP) and copied onto the pages that show its strips (the V9958's ring; the V9938's shown page and
  the page being built once copied). The tick marks the objects whose picture changed, a column the
  scroll has drawn marks those it holds, and the feeder runs one object's whole job when the VDP is
  idle, after any column being drawn (a column at the screen's edge must not wait: found when the
  HB-F1XDJ showed a stale right edge for two pictures). The hit flash shows frame 3's silhouette in
  FLASH_COL; the hop stays in the rectangle; the fall (frame 4) goes to sprite slot 1 when it is
  free, else the gunman is gone. VRAM: the atlas at lines 768-863, the caches and the scratch at
  864-927. The spawn list moved to a ROM bank (SPN) to give the code room; the ROM is 512 KiB.
  Checked: 170 dumps exact on each of the Expert, the HB-F1XDJ and the FS-A1GT (up to five gunmen at
  once, gunmen hit, flashing, handed over and falling), no VRAM write lost.
- **Step 4, second part, done**: the field objects first cost the MSX2 speed in the busy windows
  (the Expert's windows 129, 110, 92, 77 ticks: up to five gunmen running their logic, firing, their
  pictures redrawn). Measured and cut:
  - Each object's job waited on the VDP between its commands: 32 jobs in 15 s of the busy windows,
    19 ms of waiting each on average (30 at most: an HMMM of 32 x 64 takes about 6 ms on the VDP,
    the LMMM of a 32 x 48 frame about 10 ms). The job is now a state machine (fo_feed, fo_st):
    one command each time the feeder finds the VDP idle, the CPU never waits; its captures go to
    fo_jcap until the job is done (the checks read fo_cap and fo_pic as the strips that show the
    picture drawn); its copies go onto the page being built before the shown one, so that a flip
    in between shows the new picture; no new scroll work starts while a job runs. The feeder is
    called between the tick's stages on both VDPs now (six places, the budget's end and his upload
    among them), so that a job ends within about a tick.
  - A field slot is taken by a waiting gunman only once its last gunman's picture is erased
    (fo_free): a gunman coming at once would have left the old picture on the screen.
  - The slots' blocks: a pointer table (sl_tab) instead of a multiplication, 48 LDIs instead of
    LDIR (16 T a byte against 21), and a free field slot with none waiting passed over (the copies
    were 4.3 ms a tick with five gunmen: now 3.4).
  - tools/mkrom.py stops the build on a label at 0 that is not meant so (an equ's forward
    reference), on SL_LEN over the LDIs and on sl_tab not matching FO_N.
  - checkframe leaves out only an object whose job is copying at the dump (fo_st 4-5): 25 of the
    Expert's 170 dumps; before, every running job's rectangle (39).
- Measured on the Expert with test23 (the four windows, ticks in 5 s): 142, 100, 86, 73 with up to
  five gunmen at once (the arcade's number); with at most three, 142, 113, 88, 75; with one, 142,
  129, 84, 83 (test22, the gunmen as sprites one at a time: 145, 112, 104, 97). The HB-F1XDJ:
  141, 103, 82, 76; the FS-A1GT (R800): 150, 150, 148, 150 (30 a second, the most). The work of
  a tick in the busy windows (20-35 s, up to five gunmen): median 45 ms, a tenth over 57 ms; a
  tick over 50 ms waits for a fourth VBL (15 a second). In those windows 4.2 gunmen are up on
  average (five in 45 % of the ticks), 3.2 enemy bullets, 12 sprite rows of RoboCop's and 12 of the
  enemies'. Where the time goes (ms a tick): the sprite uploads 10.9 (outi_b 5.2), the budget 8.5,
  the rows 5.5, the slots' copies 3.4, the enemies' logic and hits about 4, the bullets about 4.
  The number of gunmen is not the main cost: the sprites are.
- **Test builds** take keys 6, 7 and 8 for at most 1, 3 or 5 gunmen up high at once (fo_lim), to
  weigh the arcade's number against the Z80's speed on a real machine. The product keeps all five.
- **Left for later** (the sprite traffic, 2.3): his and the thug's patterns copied by the VDP need
  VRAM the field objects now take (lines 928-959 are free: 4 KiB); the budget's band tables kept
  from tick to tick while no sprite moves vertically; colour rows written only where they change.
  Overlapping a tick's logic with the VBL wait of the one before was looked at and dropped: the
  V9938's flip (flip_wait) and the checks (RAM matching the picture shown) both rely on the display
  being set before the next tick starts.
- **A hole in the checks, found 2026-11-08 night** (fixed in tools/checkframe.py): step 3's model of
  the play-field objects reused the names w and h for a frame's size, and the comparison's loop
  over the picture's lines then ran to that frame's height: in a dump with a gunman drawn, only the
  play field's top 16-48 lines were compared. Every "exact" since step 3 (e9 to test23) checked
  only those lines. Rechecked with the fix (test23's own dumps against the stage without the
  crates): the Expert 168 of 170, the HB-F1XDJ 161 of 170, the FS-A1GT 170 of 170. The
  differences: a street thug's legs missing for a few pictures while a gunman killed up high
  falls or lies in slot 1 beside him and RoboCop shoots (a big composition): the enemies' rows
  pass the attribute table's room even with all their pairs cut, and en_rows drops slot 0's last
  rows. Fixed (en_room, msx/ram2.asm): then a dying enemy gives way, gone at once (slot 1's
  first). Also found by the fixed check: the crates' cells were never redrawn (their strip's x
  given in world, not map, coordinates); fixed before any ROM was sent with them.
- **The gunmen's guns and a strip left undrawn (test25, 2026-11-09).** The user, from test24's
  pictures: the window gunman facing left looked cut, and the gunmen had no guns.
  - The cut: on the V9938 a play-field object's strip in the column the scroll had just drawn was
    never captured. fo_col_done marks the objects there when the column's job ends, but b_state is
    still 2 then (the scroll's next step sets 3), and fo_where refused the build page's new column
    in state 2: the job ran, captured nothing there and was done; nothing marked the object again
    until its picture changed. test24's crate run: the brick building's gunman showed one of his
    two strips for 22 dumps in a row. Fixed: in state 2 the new column counts as drawn once its
    job is done (cj_row at CJ_END). The V9958's ring was not affected (its column range is set
    before the column's job).
  - The guns: the arcade draws them as a second record over the frame (`obj_draw_armed`, the
    ledger's "The guns"); the port's pictures held the bodies only. tools/msxfield.py now composes
    the gunman's frames 1-2 with the single shots' pistol (+$1E 1) and, in their unused
    silhouette slots, the bursts' gun (+$1E 2; fo_want's bit 4), each picture cropped to its
    pixels and packed in shelves. The bursts' gun reaches 18 px from the anchor: the rectangle
    grew from 32 x 64 at (x - 15, y - 31) to 36 x 64 at (x - 17, y - 31) (3 or 4 strips, caches
    at 36 k, the scratch at 180).
  - Shared columns: stage 1's restaurant has its gunmen 32 px apart, so neighbours' rectangles
    now share 4 px, and a job copying its whole strips wiped a neighbour's gun tip there (seen by
    the checks at once: 2 pixels a picture). msx/fieldnb.asm (run from RAM): a strip captured
    from a page takes its part inside another object's rectangle from that object's cache when
    it has captured that column (the caches stay clean: the first to capture a column found it
    clean), and the job draws the others' frames over the scratch in their order, in each of its
    strips where they have captured that column, clipped to its rectangle; its own frame whole.
    Any job then leaves the shared columns as tools/checkframe.py draws them (a later object on
    top), whichever object ran last.
  - The street thugs (type $01, sprites): their frames 1-8 hold the gun too. tools/msxenemies.py
    can draw it (the pistol's pictures, then the bursts' gun as the type with bit 6 set; en_rec
    picks them by +$1E), but on the lines the gun shares with the body their clothes lose colour
    (each enemy has 3 sprites a line) and the pictures take more sprite rows: in test25's first
    checks a thug lost his legs for a tick beside another (the rows past the table's room). The
    thugs' look is frozen: test25 keeps test24's thug pictures (SPRITE_GUNS: the gunman only) and
    the user decides on build/msx/ROBOCOP_ARCADE_test25_thug_guns.png.
  - The jobs' turns: a job's end now returns to feed_step (the scroll's turn before the next job:
    jobs back to back, a hop's on every tick and another object waiting, kept the V9958's ring
    from its next column, found by the HB-F1XDJ's kill walk), and the next job is the next dirty
    object after the last one (the lowest first starved the others while one hopped).
  - The V9958's ring and the jobs: test25's first build lost a column at the screen's right edge
    on the HB-F1XDJ for 12 ticks (the kill walk: two gunmen killed up high hop, a job on every
    tick, and the longer jobs, 3-4 strips and the neighbours' frames, took every feed): the scroll
    only starts new work when no job is running or waiting, and the camera never waits for the
    ring. Now on the V9958 a column the ring lacks (v58_need: [cx - 1, cx + 17]) starts before a
    new job. The V9938 is unchanged: its camera waits at the page's edge.
  - Speed (ticks in 5 s, the kill walk's keys, emulated 20-25, 25-30, 30-35, 35-40 s): the Expert
    test24 100, 99, 123, 135, test25 98, 99, 120, 134; the HB-F1XDJ test24 108, 107, 125, 137,
    test25 107, 104, 124, 137.
  - Checked with test25's ROM on freshly powered machines (the Expert, the HB-F1XDJ, the
    FS-A1GT): the crates' walk (160 pictures each) and the kill walk (170 each), 990 exact, no
    lost VRAM write.
- **No green dots on the thugs (test26, 2026-11-09).** The user saw fluorescent green dots on the
  thugs who come running at the start. Since test21 the hit flash's entry 15 shows the arcade's
  flash green (tools/msxlevel.py SHOW_SET), while the sprite converters match against the fit's
  olive: 100 pixels of the enemy pictures (types $01 and $2B, the gunman's sprite pictures; none of
  RoboCop's) were OR pixels of two layers whose colours make 15. tools/msxsprites.py's
  `Converter.never` gives such a pixel the nearer of its pair's two colours; every other pixel, the
  pairs, the sprites and their number stay as approved (42 bytes of patterns changed). Banning 15
  from the thugs' colours instead re-chose lines: 590 other pixels changed, so it was not used.
  The scenery keeps its few pixels on 15 (approved 2026-11-08); the crates' lower stack shows
  some too (64 of them are the arcade's own green sign).
- **The motorcycle and its explosions (test27, 2026-11-09).** The user: the crates' explosion and
  the motorcycle with its explosion were missing; "continue o port". Read with REA
  (docs/ARCADE_ANALYSIS.md, "The motorcycle"); sizes chosen by the user on
  build/msx/ROBOCOP_ARCADE_bike_sizes.png (docs/PORT_PLAN.md, M4).
  - Software drawing was out (the bike's restore, capture and LMMM about 50 ms of VDP time a frame
    on the MSX2). In sprites the attribute table's 32 decide: RoboCop takes 12-14 most of the time,
    up to 19, and a test build's tag 4. The bike has 12 at most, like a street thug, in slot 0.
  - tools/msxenemies.py COMPOSITES: types drawn from several tables, scaled (PIL's BOX, then each
    pixel matched back to the picture's own arcade pens), with their own caps. The bike at 80 %
    (4 boxes a band and pairs on top, 12 sprites; the line colours by distance, a median, so its
    black frame and chrome are not averaged into a light grey block; the top band's pairs, the
    rider's face, first); an assert keeps 4 boxes only in the band on its own line (RoboCop has
    at most 4 a line on his lowest 16 lines and 5 above: the budget never needs his sprites). The
    explosion at 2/3 (32 x 32). The wheels at 80 %, both in one picture a tick of their flight.
  - msx/bike.asm, run from RAM: the fixed code banks had 75 bytes left, RAM2 234. RAM3 (EA00h-
    F1FFh, above the variables, below the stack) is ram2.asm's second part, after RAM2's room in
    its bank; cr_init copies it at boot. The fixed code holds only the hooks (13 bytes left).
  - The bike: actions 5, 2, 6 as the arcade's, the jump by en_fall (the gunmen's gravity: the
    arcade's own curve), its box, energy 6, 800 points, its touch (6 off his energy, 1 off its own,
    no bounce). Its record goes to the head of the street's queue and the thugs waiting there go
    (a full queue drops its head; a thug's wait would let the bike's expire).
  - Its death: the slot becomes each explosion in turn at the arcade's places (11 ticks each, one at
    a time: the user's choice); when the second begins the wheels fly as one object in sprite slot 1
    (when free), gone above the view.
  - The give-way rule (ram2.asm x_en_room) now also takes a line still over 8 after the budget's
    cuts: test27's first checks had a gunman fallen to the street beside a street thug and RoboCop
    (6 and 12 of 170 pictures with his legs in part: his sprites follow the enemies' in the table);
    a dying enemy, the explosions and the wheels give way, slot 1's first.
  - Checked with test27's ROM on freshly powered machines (the Expert, the HB-F1XDJ, the FS-A1GT):
    the crates' walk (160 pictures each) and the kill walk (170 each), 990 exact, no lost VRAM
    write; the bike's own run on the Expert (in, the jump, riding, the three explosions, the
    wheels), 22 exact.
  - Speed (Expert, ticks in 5 s, the kill walk's keys, emulated 10-15, 15-20 (the bike), 20-25,
    25-30, 30-35 s): test26 133, 133, 98, 99, 120; test27 129, 115, 107, 101, 115.
  - Not yet: RoboCop's knock-back by its touch (his state 4), the sounds, the 4 blocked ticks (no
    wall where it rides), the crates' debris.
- **The motorcycle's look, a study (2026-11-10).** The user: its size and drawing bother him, it is
  distorted when it comes in; "o mais próximo do arcade". Cause: in sprites each 16-pixel line of a
  sprite has one colour (three with an OR pair), and the bike's lines hold chrome, black tyres, the
  grey engine and the rider's skin, green trousers and orange vest: its 12 sprites at 80 % show
  grey and black bands, the wheels as striped blocks, and the wheelie (taller: 4 bands) a black
  block at its foot. Drawn in the play field by the VDP (as ED-209, the grenade and the crates'
  explosion), every pixel takes its own entry of the stage's palette: the arcade's shapes, the
  trousers grey with dark green (no khaki or olive in the frozen palette). Mock-up:
  build/msx/ROBOCOP_ARCADE_bike_vdp_mockup.png (arcade, sprites 80 % now, VDP 100 % and 80 %).
  Its cost, from the measured speeds (HMMM ~170 KB/s, LMMM ~146 kpx/s): a tick restores the box
  it left (the bike moves 8 px a tick, 16 between the two pages) and draws the new picture with
  LMMM TIMP: riding 100 % (80 x 49) ~41 ms, the wheelie (66 x 77) ~53 ms; at 80 % 26 and 35 ms.
  The turbo R's 33 ms a tick: at 100 % about 20-25 ticks a second while it rides, at 80 % about
  its 30; the Z80's ticks (~70 ms, the CPU's) overlap the VDP's. It would pass behind the
  sprites (RoboCop, the shots). The user to choose the size.
- **The motorcycle drawn by the VDP at 90 %: plan (the user's choice, 2026-11-10).**
  - Measured on test40 while it rides (the walk's 11-21 s): the FS-A1GT 29.9 ticks a second with
    the VDP's command engine busy 7.8 % of the time (about 31 ms free a tick), the HB-F1XDJ 20.1
    and 2.8 %. Its job at 90 % (riding 72 x 44, the wheelie 59 x 69): the V9938 about 35-50 ms a
    tick, the V9958 45-65 ms (below): the turbo R about 15-21 ticks a second while it rides, the
    MSX2+ 15-20, the MSX2 about as now. Told to the user before the work.
  - VRAM: outside ED-209's fight lines 0-31 and 246-255 of pages 0-1 are free (lines 32-33 are the
    column jobs' tile row 2; ED-209 uses the pages' unseen part; a dump of the walk at 8, 16, 40,
    75 and 90 s). The current action's two pictures (its wheels' frames) live there, cut into
    slabs of at most 32 lines, loaded from the ROM when its action changes (the wheelie, the turn,
    riding); one LMMM (TIMP) a slab.
  - The V9938 (two pages): the bike drawn straight into the page being built: the box it left in
    that page back from that page's cache, the new box's background into the cache, the picture.
  - The V9958 (the ring, shown): composed off the screen and copied in one HMMM: the scratch (the
    union of the old and new boxes) and the background's cache need 69 lines together, so a block
    of the tile cache (about 20 of its 255 slots) is reserved while the bike is on the screen.
  - Colours: the field objects' matching (never 0 nor 15); the rider's olive trousers, a hue the
    frozen palette lacks, on one family of greys instead of grey and dark green speckles.
  - It passes behind the sprites; its explosions and wheels stay sprites.
  - Steps: tools/msxbike.py (the pictures, slabs, table, preview); the VRAM loads; the V9938 job;
    the V9958 job; tools/checkframe.py's model of it; checks on the three machines and the speed.
  - Done (test41, 2026-11-10): msx/bikevdp.asm in the far bank (its state BKR at F224h, its
    temporaries BKT at F2FAh, the effects' unused second slot), its job ed_job 48-62, the tile
    cache's slots held while it rides (msx/tiles.asm: tc_ref 2 passed by the clock),
    tools/checkframe.py's model (the box drawn and its picture; unchecked while a job runs). Found on
    the way: a state that overwrote RAM2's code (moved to F224h), a set loaded by the feeder while
    bank 8000h held another's (bk_feed), the jobs back to back starving the V9958 ring's columns
    (bk_scroll), an odd box start (the part shown kept apart from the even box).
  - Checked: the shooting walk's 43 frames on each of the Expert, the HB-F1XDJ and the FS-A1GT, plus
    6 in the bike's touch, 147 exact; denser frames of its ride (every 0.2-0.4 s) exact before.
  - Speed: the game's ticks are as before: the Expert's walk 1071 ticks from 10 to 90 s with the
    bike alone, 1086 with the knock-back below (the walk then differs; test40 1070); in its ride
    (11-21 s) the FS-A1GT 29.7 a second (the cap 30), the HB-F1XDJ 22.3 (test40 20.1 with the same
    keys: its bike in sprites cost the CPU more; 10-90 s 1107 ticks on both).
  - Its picture lags: a job (the union page -> scratch, the cache, the slabs, the copies back) takes
    the VDP 2-4 ticks, so the picture is redrawn every 2-4 ticks, in steps of 16-32 px, and shows
    where it was then. Measured per tick of its ride as the distance between its place and its last
    picture drawn: the Expert median 18 px (p90 32), the HB-F1XDJ 30 (p90 40), the FS-A1GT 18 (p90
    32); it rides 6-8 px a tick. Its hits and touch count where it is. To do next: draw it where it
    will be when the job lands (its speed times the job's ticks) and copy from the page only the
    strips the old box does not cover.
  - Its death: the slot becomes the explosion at once; the picture goes when the job under way and
    the restore end (a few ticks under the first explosion).
- **The motorcycle's motion (test43, 2026-11-10).** The user on test41: "o movimento não é fluido,
  ele salta em pulos na tela e mal dá para ver a moto se aproximando. isso é um problema".
  - Measured on the HB-F1XDJ (openMSX: each VDP command's issue, the tick's stages, the feeder's
    calls, S#2's CE every 0.25 ms): a job took 80-185 ms (2-4 ticks), the VDP busy in it only 50-75 %
    of that time. Two causes: the work (the union copied from the page whole, the picture's slabs as
    wide as its box though 31-42 % of it is opaque; the lag made the union grow, the job longer) and
    the feeder (called between the tick's stages only: the VDP waited 5-17 ms at a time while the
    tick uploaded sprites or ran the enemies).
  - Done: (1) the slabs cut 16 lines tall and only as wide as their lines' opaque pixels
    (tools/msxbike.py; riding 2264 px to draw instead of 3168, the wheelie 2278 instead of 4140; 8
    lines cut more but doubled the commands, each waiting for the feeder); each set's slab table moved
    into its own data bank (the far bank was full); (2) step 48 copies from the page only the strips
    of the union the old box does not cover (its own part comes from the cache anyway); (3) steps
    that issue no command go on at once in the same call; (4) `pump` (msx/isr.asm): the bike's next
    command from inside the tick's long loops (his and the enemies' pattern uploads, the bullets, the
    enemy slots, his rows, the HUD's cells), when the VDP is idle and no scroll column is being drawn,
    every register but IX and both banks kept; its steps issue VDP commands only, so it is safe
    within a stream of VRAM writes; (5) the picture drawn where the bike will be when it shows: its
    speed (en_vx, in the air en_vy) times the last job's ticks (0-3) ahead. Room: the screen's set-up
    moved to the far bank (msx/scrinit_far.asm).
  - (6) The V9938: no job starts while the page's copy for the scroll runs (25.6 KB, 150 ms of the
    VDP): one started then waited for it and drew where the bike had been 4-5 ticks before.
  - Result (the shooting walk, 12-19 s; the picture's distance from the bike's place each tick, the
    steps between its pictures): the HB-F1XDJ a job 58 ms (median; was 92-98), a new picture every
    2 ticks in steps of 12 px (was 3-4 ticks, 24-32 px), 6 px from its place (median, p90 16; was
    30); the FS-A1GT every 1.9 ticks, 12 px, 8 px (p90 18; was 18, 32); the Expert 12 px steps,
    12 px from its place (p90 32; was 18, 64), but no new picture while the scroll's page copies run
    (every 3.2 ticks on average): the V9938's scroll itself. The game's speed unchanged (the
    walk's ticks 10-90 s: Expert 1083, HB 1122, FS-A1GT 2304; in the ride the HB 24.0 a second, was
    22.3). 150 frames exact; no read of B800h-BFFFh with the SCC on; no VRAM access too fast.
    The rest is the VDP's own work: riding about 45 ms a job (the cache's two copies 19 ms, the
    slabs 15, the union onto the page 10), the wheelie about 65.
  - Next, if it is still not enough: a ring of the street's clean background in world x (instead of
    the cache's two copies, one copy of the union from it) would save about 8-12 ms a job.
- **RoboCop knocked back (test41, 2026-11-10).** The user: "o robocop deveria gesticular diferente
  quando sofrer dano da moto, nao? ao menos no arcade isso ocorre". His state 4 (docs/
  ARCADE_ANALYSIS.md, "Knocked back"), msx/knock.asm in the far bank: the bike's and ED-209's touch
  push him 32 px away from them in 17 ticks (2.25 px a tick less a slowing of 10/256 px more each
  tick), with no control, in the frame $1E ($1F crouched); an edge of the view or a crate ends it.
  - robocop.asm's hit check (kb_hit) and state 4 (kb_tick) call the far bank; the touch writes
    r_knock and r_kfrom (msx/bike.asm x_bk_loss, msx/ed209.asm ed_touch, which now also waits in
    his state 4 as obj_step5 does); the crates' wall through RAM2's jump table (cr_wallj). Fixed
    code 35 bytes left, RAM2 2, RAM3 9.
  - Checked with per-tick logs on the three machines: 17 ticks and 32.8 px; knocked in the air he
    keeps his height, then falls (state 0's fall, as the arcade's player_ground); at the view's
    edge (ED-209's fight) it ends in its first tick; a touch that empties his energy knocks him back
    before he dies (state 0's check, as the arcade). Frames in the knock-back exact.
- **The crates' explosions, the pickup's weapon and its counter (test28, 2026-11-09).** The user:
  "explosão das caixas; também falta o item que passa a funcionar ao pegar da caixa"; "a arma do item
  da caixa modifica a arma principal do robocop, além de ter um contador daquela arma".
  - A broken crate: the bike's 2/3 explosion, one, in a free sprite slot (slot 1 first;
    msx/weapons.asm x_ex_spawn), its middle where the arcade's is (its position 8 above the arcade's:
    the bike's three moved alike). Its 4-tick flash is not drawn. Known limit: the lower crate's
    explosion gives way when the street's lines are full (a thug and RoboCop crouched).
  - Weapon 1 (msx/weapons.asm): the fan of three, 7/8 of weapon 0's speed, only with no shot of
    his on screen, 48 fans, then weapon 0. A shot's code is its aim (weapon 0) or 16 + its direction
    (weapon 1); its speed and sprite come from shot_vel3 and shot_kind3, moved to RAM3's end (the
    fixed code had 13 bytes left: the old tables' 72 bytes came back). Its in-between directions use
    weapon 0's sprites (across, up, diagonal).
  - The HUD: while weapon 1 is his, its icon (an 8 x 8 magazine in the HUD's green) and its count
    in red between TIME and 1UP (with ":" where there is room); weapon 0's strip unchanged; a boss's
    ENEMY takes the place first. hud_tick makes the row again when the count changes (w_chk).
  - A test build's tag left the sprites (TAGSPR 0): its number in 1UP's place, his energy only in
    the POWER bar. A test build now has the product's 32 sprites: with the tag's 4 the crate's
    explosion gave way at once beside a thug (the attribute table full).
  - checkframe: weapon 1's shot codes, the HUD's count and the tag in the strip. The crates' check walk
    (chain) now breaks both crates, takes the pickup and fires the fan each way (keys kw).
- **The HUD after test28 (2026-11-09).** The user on test28's strip: "o que é esse número 28? o hud
  com o número de tiros ficou péssimo, colado do tempo". Mock-ups of two places for the count
  (build/msx/ROBOCOP_ARCADE_hud_options.png); the user's choices:
  - the weapon's count between TIME and 1UP with a blank cell either side (HUD_WP_X = TDIG_X + 5);
    1UP one cell right (23-24) and the score's 7 digits from cell 25 (the 8th, 10 000 000 points,
    out of reach, gave its cell; hud.asm hr_score skips it);
  - a test build's tag: TEST and its number in the score's place while the score is 0, 1UP left out
    (three new cells, T, E and S from the arcade's characters in TIME's yellow); then the final
    game's strip.
  - Checked (Expert, freshly powered): the crates' walk (160 pictures) and its start (10), exact;
    TEST29 up to the first points, the count 48 down to 44 beside the time's gap.
- **The bald thrower, his grenade and the killed enemies' hop (test29, 2026-11-09).** The user's list:
  "o careca que arremessa coisas" (then ED-209 and the sounds); decisions left to me while away.
  - The thrower ($1D, msx/thrower.asm in RAM3): his script and actions as the arcade's (docs/
    ARCADE_ANALYSIS.md, "The bald thrower and his grenade"): he walks to the view's middle or a crate,
    then throws every 49 ticks; killed before his first throw he drops it. The street slot's, palette
    12 (his pieces' own: the blue thugs' approved matching), 24 pictures (tools/msxenemies.py), 300
    points. Stage 1's first waits in the street queue behind the four thugs that come from behind.
  - His grenade is one of the enemies' bullets on the MSX (eb_tab types GR_FLY/GR_ROLL, msx/bullets.asm
    hands it to x_gr_tick after the bullets' move): both sprite slots are taken where he throws (his,
    and the ledge's thug), the bullets' table holds several at once as the arcade's objects do. One
    sprite, one colour a line (tools/msxsprites.py GRENADE, kinds 14-17, patterns 55-58: the shots'
    moved to 59-63, the test tag's old place), never entry 15. Its explosion is the 2/3 one in a free
    sprite slot; with none free, the bullets' spark (known limit: with the thrower and the ledge's thug
    on screen the spark is what shows).
  - The hop of a killed street thug ($2B, $01 on the street) and thrower (FUN_5C64: 3 px a tick away
    from RoboCop, -10 up, the first pose held until they land): not ported before (the thugs fell where
    they stood). x_hop at the death, x_dh each tick in the air (the x speed back, the pose held).
  - Code: RAM3 is nearly full (67 bytes left); en_ai's RAM3 types go through one dispatcher (x_ai3),
    which gave the fixed code 15 bytes (53 left). The bosses' code needs another place (a banked code
    page, to come).
  - Checked (test29's ROM, freshly powered, Expert, HB-F1XDJ, FS-A1GT): the crates' walk (160 each)
    and the kill walk (170 each), 990 exact, no lost VRAM write; the thrower's walk (keys kt, scratch
    cc.tcl: facing the thugs from behind at the second stack until he comes, then shooting him).


## ED-209 (stage 1's boss): the plan (2026-11-09, decisions taken while the user was away)

The arcade's facts: docs/ARCADE_ANALYSIS.md, "ED-209, stage 1's boss, type $2C". The user's
decision (2026-11-09): "teremos que diminuir o tamanho dele para os sprites não acabarem com a
performance e a jogabilidade".

- Its body is 96-112 x 106-112 px of 20-23 cells: in sprites even at half size it would take half
  the attribute table beside RoboCop's 12-19. It is drawn in the play field instead, as the
  gunmen up high (msx/field.asm's technique: the background kept, the frame drawn over it with a
  transparent copy, composed in a scratch and copied onto the page(s) in one go). The camera stops
  at the map's end (1536) for the whole fight and the stage ends with it, so the tile cache's VRAM
  (page 2, lines 512-767) is free then. Its 8 frames all differ (5-8 the other leg forward). At
  2/3 (frames 55-69 x 70-74 px) they pack in two rows of four (148 lines); beside them a cache of
  the background under it (its rectangle and a stride, 85 x 74) and the scratch (85 x 74): page 2
  holds it all. At 3/4 the frames alone take 249 lines (three rows of three): no room for the
  rest. So 2/3, as the explosions (the user asked for it smaller; build/msx/
  ROBOCOP_ARCADE_ed209_sizes.png shows 2/3, 3/4 and the arcade's size).
- A stride: the cache shifted 16 px, the strip it walks onto captured from the shown page (the
  street's background there: sprites are not in it, the gunmen's rectangles and the HUD are out of
  its band), the cache into the scratch, the frame over it (LMMM, TIMP), the scratch onto the shown
  page (the V9958's ring; the V9938's both pages): about 6 VDP commands, 20 ms of VDP work, 3 times
  a second. No hit flash on its body (no room for silhouettes; known limit).
- It walks in strides (one every 9 ticks): a redraw 3 times a second, about 20 ms of VDP work each.
- Its gun (3 frames) and its smoke (4) are sprites in slot 1, at 2/3; its shells (fireballs that
  grow) enemy bullets.
- The world keeps the arcade's places (its x, its strides and walk distances); the picture, its
  boxes and its gun's offsets are 2/3 of the arcade's about its feet.
- Its code goes into a banked code page (a ROM bank mapped at A000h while it runs: nothing keeps
  data mapped there across the enemies' tick), as RAM3 is full.
- Its arrival as the arcade's: 64 ticks after the camera stops at the map's end (no sound yet: the
  fade and the boss's music come with the sound work). Its slot: sprite slot 1 (its gun and smoke),
  taken from whatever is there (the ledge's thug, a falling gunman: the arcade has room for all).
- The stage's end: "STAGE CLEAR" in the HUD's strip a few seconds after it leaves, then the title
  (stage 2 is not ported).
- Steps: the converter (tools/msxed209.py) and a preview; the banked code page; the camera's stop and the
  ENEMY bar; its logic and drawing; its gun, shells and smoke; the stage's end; checkframe's model.
- **ED-209 done (test30, 2026-11-09)**, as planned above, with these findings:
  - its arrival waits for the play field's work to be over (a column being drawn, a V9938 page
    being built, the crates' cells: their tiles come into page 2), then 64 ticks;
  - the job's last command is waited for (ed_job 7) before a picture counts as drawn; the cache
    holds the new box alone; strides piled up during an atlas reload take the old picture off first
    (a union stays within ED_BOX_W);
  - after STAGE CLEAR the game stays there (init again hung on the turbo R, its game running from
    its RAM; stage 2 is not ported);
  - checkframe models it from PREFIX.ramd (D000h-D6FFh, tools/openmsx_game.tcl's rg_dump);
  - checked on the three machines: 990 + 210 + the walk to ED-209 (150 each), 1650 exact, no lost
    VRAM write (keys ke: scratch cc.tcl).
  - Not yet: its smoke, its fireballs' look, its hit flash, RoboCop's knock-back by its touch.
- **ED-209 at 80 % (test31, 2026-11-09)**: the user found it too small at 2/3, missing the arcade's green
  flash and its flames, and its energy too weak (2/3 boxes sat low: his shots across hit its body).
  Their choice: 80 % (build/msx/ROBOCOP_ARCADE_ed209_sizes2.png).
  - Its pictures (tools/msxed209.py, v2): 15 cells per facing (body frames 1-8, gun frames 1-3,
    smoke frames 1-4 of palette 4), about 30 KiB a facing, never on colour 0 (TIMP leaves it out)
    nor 15 (the flash's green). Its box (body, gun and smoke at their places) is 92 x 89, the cache
    and the scratch 108 x 89 (a box and a stride) at page 2's top.
  - Its cells take page 2 under the cache and the scratch and a part of the display page not shown
    (x 32-239, lines 0-233: the V9958's ring half off screen, page 0 once the camera stays at the
    map's end; the V9938's page not shown, no page being built there any more), placed by a
    depth-first shelf packer (a greedy pass found no room). At its arrival (count 16) the V9958's
    drawn columns start at the view's (col_lo = CAM_MAX/16 - 1): no play-field object's or crate's
    strip goes into that half.
  - Loading: a cell at a time, a line at a time, about 1 KiB a tick; when it turns, the other
    facing's cells, those of its picture first (its frame, its gun's, its smoke's, then the frames
    next to its own): its picture holds still for a few ticks instead of the whole set's second.
  - The flash (FUN_4BA2's +$2B = 2: two ticks after each hit, its touch included): its body and gun
    drawn with LMMM TNOT, then TOR, over the scratch: every pixel of theirs becomes 15 (src | ~src),
    the transparent ones untouched. The arcade's palette 15 for a flashing object, here the stage's
    entry 15 (green).
  - The smoke (+$43, its energy 0): frames 1-4, a step every 2 ticks, at (x, y + $BF40[frame]), drawn
    over its gun; a new picture each step.
  - Its boxes at 80 % of the arcade's: his shots across now pass under its body (16 px apart against
    15 of half heights), as in the arcade, where RoboCop shoots up or jumps. His punch is left out:
    in the arcade his fist's box ends a pixel under its body's; at 80 % it would reach.
  - Power-on RAM left FFh in ed_job: the feeder ran a job step with garbage, a 16 x 16 block of the
    tile cache onto a window (found by the checks); init clears it, and a step out of range ends the
    job.
  - Checked: the walk to ED-209 through its smoke, retreat and STAGE CLEAR (the bursts g, h, i
    triggered by its energy 0, its retreat and the clear).

## The arcade's crowd, and the turbo R (the user's question, 2026-11-09)

The user: on the turbo R the port runs almost as the arcade; could it spawn the arcade's numbers
exactly there, and then take the arcade's damage too?

- The arcade's numbers (MAME's object log of stage 1's scripted play, build/mame/player/objects.txt,
  every 4th frame; street thugs: types $01 and $2B at y 470 and down, in the camera's view): none in
  60 % of the frames, 1 in 8 %, 2 in 15 %, 3 in 7 %, 4 in 7 %, 5 to 7 in 3 %. Up high, the gunmen in
  the windows: the port already shows the arcade's (FO_N = 5, drawn by the VDP).
- The port: one street enemy (sprite slot 0), one more in slot 1 (the ledge's thug, a falling
  gunman, the bike, the thrower, an explosion), the gunmen up high in the play field.
- The limit is the VDP's, not the CPU's: 8 sprites on a line. RoboCop takes up to 5 on a line
  (tools/msxsprites.py), an enemy up to 3 (tools/msxenemies.py BOB_CAP), and the street's enemies
  share his lines: a second street thug beside him makes 11. The R800 speeds up the Z80's work only;
  the turbo R's VDP is the V9958, with the same 8 a line, 32 a screen and the same command engine.
- What the arcade's numbers would take: flicker (the user's decision: none), colour layers cut while
  they share his lines (the thugs' look is frozen), or the extra thugs drawn into the play field by
  the VDP as the gunmen up high and ED-209 are (a background cache, a scratch and transparent copies
  for each change of picture, most ticks for a walking thug), in VRAM's few free lines and the
  command engine's time the scroll's columns share: not measured, a new engine.
- The same limit hides the crates' explosion (test31's finding): an effect gives way when the
  sprites cannot all be drawn (msx/ram2.asm x_en_room), and beside a punching RoboCop and a thug it
  always must (5 + 3 + 3 on a line). Drawing it into the play field needs a small compositor of its
  own (page 3's free lines 928-959 for its frames).
- The damage: DAMAGE=1, the arcade's, on every machine since test28 (the user's decision).
- The user's decisions (2026-11-09, on test31): the crates' explosion drawn into the play field by
  the VDP (a small compositor of its own); for the crowd, a study first of thugs drawn by the VDP
  (measure what the command engine can draw, on the V9958 and the V9938), no promise.
- **The study (2026-11-09): thugs drawn by the VDP do not fit.** Measured in openMSX on the Gradiente
  Expert (V9938) and the Sony HB-F1XDJ (V9958), SCREEN 5, sprites on, the commands back to back (a Z80
  loop polling S#2, the BIOS's 60 Hz count): HMMM 256 x 212 x 10 in 95 jiffies (about 170 KB/s),
  LMMM (TIMP) 256 x 212 x 10 in 223 (about 146 000 pixels/s); 40 x 64 boxes, 400 of each: HMMM 8.3 ms
  a copy, LMMM 17.9 ms. The same on both chips (the V9958 keeps the V9938's command engine; the turbo
  R's R800 does not touch it). A walking thug drawn into the play field without a visible gap needs,
  each tick its picture moves: its cache into the scratch, the strip it walks onto, the scratch into
  the cache, its frame (LMMM, TIMP) and the scratch onto the page (and onto the V9938's other page):
  about 43 ms on the V9958, 52 on the V9938, more than a tick (33 ms at 30 ticks a second) for one
  thug alone, before the scroll's columns (16 tiles, about 13 ms a column) and the V9938's page
  copies (240 x 200, about 150 ms each 16 px of scroll). ED-209 (a redraw every 9 ticks, about 145 ms
  of commands) and the crates' explosion (28 x 31, about 17 ms a picture, a picture every 2 ticks)
  fit because they redraw seldom or small. So the arcade's crowd cannot come from the VDP either:
  sprites are the only way, and they give 8 a line.
- The user's decision on the study (2026-11-09): one street enemy at a time stays (no flicker, no
  colour cuts); next, the music and the sound effects.

## The thugs' colours, against robocop2's (the user's question, 2026-11-09)

The user: the bald thrower's grenade was unrecognizable, and why do the thugs here look so much
further from the original than robocop2's enemies did?

- The grenade: one sprite, one colour a line, each line's colour the best over all its pixels
  (the olive body, its black outline, its white highlight and the blue-grey pin): stripes of tan,
  grey and white. test34 made its body solid in the tan (entry 2) with the pin grey on its own
  lines; the user: brown, a blob ("MARROM! inaceitável", "é um borrão"). One sprite cannot do
  better, and the sprite table has no room for a pair (RoboCop 0-19, the enemies 20-45, the bullets
  46-58, the shots 59-63).
- **The grenade drawn into the play field (test35, the user's choice on
  build/msx/ROBOCOP_ARCADE_grenade_mockup.png)**: tools/msxgren.py, msx/gren.asm. Its 4 pictures at
  1:1 in all their colours: the olive body in entry 0, the scenery's dark olive (sprites cannot show
  0; LMMM TIMP leaves 0 out, so each picture has a mask: LMMM AND puts the 0s, then TIMP the other
  colours), its light olive in the beige 14, its outline black, its highlight white, its pin dark
  blue and grey. Two can fly at once: two slots, each with its own cache (one shared cache left
  trails: each update took the other's background). Each update composes the union of its old box
  and its new one (18 x 16 each, 32 x 32 at most) in a scratch (the page under it, the old box's
  clean background over it, the new box's background into the cache, the picture) and copies it
  onto the V9938's page being built, then onto the page shown (the V9958's ring: two copies across
  a page's edge): the grenade never goes missing in between. VRAM: page 3's free lines 840-855 (the
  pictures, the caches), the scratch at (224, 928). RAM: F200h on (under the stack's lowest:
  F35Eh on the Expert, F35Ch on the turbo R). Its explosion is the crates' (msx/boom.asm) while
  ED-209 has not come. Its job shares ed_job (32-42) with ED-209's and the explosion's.
- Colours: the Amiga's RoboCop 2 drew scenery and characters in one small palette, so robocop2's
  16 MSX entries held the enemies' colours too (RoboCop's 7 at 1-7, OR-closed). The arcade gives
  every sprite type its own 16-colour palette (the thugs: khaki, olive camouflage, tanned skin)
  over hundreds of scenery colours; here all of it shares stage 1's 16 entries, chosen for the
  scenery (frozen by the user) and RoboCop: black, white, three greys, dark blue, light cyan-grey,
  red, dark red, dark green, brown, tan, gold, beige, and the olive 15 that shows the hits' green
  since test21. The thugs' khaki and olive have no entry: they fall to grey. Their shapes are the
  arcade's (1:1); their colours are not.
- Sprites a line: RoboCop takes up to 5 of the 8, so a thug gets 3 (BOB_CAP) and only one 16-px
  column a line has its 3-colour OR pair. robocop2 re-cut RoboCop into 16-line bands so most of
  his poses took 4 a line, which left the enemies more.
- The big ones into the play field (robocop2's decision 13) does not carry over to walking thugs:
  the VDP's time (the study above).
- The levers, each against a frozen look, for the user to decide on mock-ups: entries of the
  stage's palette for the thugs' khaki and olive (rare scenery colours merged; the scenery
  changes a little), and RoboCop re-cut to 4 sprites a line (his look changes where a pair goes).
- The 4-a-line mock-up (build/msx/ROBOCOP_ARCADE_4a_line_mockup.png, the real converters with
  RoboCop's CAP 4 and the thugs' BOB_CAP 4): the thugs gain little (a boot no longer blue, more
  green in the trousers; the vest stays grey: the palette has no khaki), RoboCop loses colour in
  70 of his 252 compositions (his arm and gun flat grey). The user's decision (2026-11-09): keep
  the sprites as they are; next, the music and the sound effects.
