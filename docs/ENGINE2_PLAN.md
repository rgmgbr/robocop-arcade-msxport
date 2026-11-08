# Engine 2: the hardware's limits out of the player's sight (plan, 2026-11-08)

The user (2026-11-08): players blame the port for the hardware's limits they see in play; robocop2
dealt with them well; bring its best, what worked, here ("motor novo mais eficiente"). This plan
measures where this port stands, lists robocop2's techniques that fit (its
docs/MSX_ARCHITECTURE.md and docs/PERF2_PLAN.md) and orders the work. Each step is measured before
and after, checked exact on the three machines, and ends in a test ROM.

## 1. Where the port stands (test22, measured in openMSX)

- **Enemies at once**: one on the street and one up high (the user's cap: 8 sprites a line, no
  flicker, no holes). The arcade shows thugs in twos and threes and up to five gunmen up high at
  once. The rest wait their turn and come one after another: the most visible limit.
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
