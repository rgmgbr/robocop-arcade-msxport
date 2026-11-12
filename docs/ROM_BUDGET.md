# The whole port's ROM budget (2026-11-11)

The question (the user, 2026-11-11): will the complete port, all six stages, fit a 2 MiB ROM? 2 MiB
is the Konami SCC mapper's limit (256 banks of 8 KiB): there is no larger size for this medium.

**Answer: yes, with two economies that cost no quality. They are required: without them the game sat exactly at the limit, and since test58 (below) it is a few banks over.**
With the formats stage 1 uses today the whole game comes to about 256 banks (2.00 MiB, no margin).
With the two economies below it comes to about 218 banks (1.70 MiB): 38 banks (300 KiB, 15 %)
of margin.

## Method (`tools/rombudget.py`, reproducible: `make budget`)

Everything is measured from the arcade's own data and priced at what stage 1's conversions actually
cost on the MSX (its blobs in build/conv):

- **Play fields.** Each stage's front and back layers from the 68000 program's block maps
  (docs/ARCADE_ANALYSIS.md, "Level maps"), joined as the port joins them. A joined 16 x 16 cell is
  the front tile alone where it is opaque, the back tile where the front is empty, else the pair.
  The count is an upper bound (two pairs may look alike). Stage 1 gives 371 against the port's 412
  (its props, crates and V9958 cells): the other stages get the same 11 % extra.
- **Objects.** Every type's frame set (the table at $38194), each frame rendered from the sprite
  ROM; a record shared by two types counted once. Frames over 8,000 box pixels are drawn in the
  play field (as ED-209), the others in hardware sprites (as the thugs).
- **Prices.** Hardware-sprite enemies: ENE, 90,112 bytes for about 108,300 box pixels (types 01,
  2B, 02, 1D and the composites 05, 0E, 06): 0.83 bytes a pixel, both facings included.
  Play-field pictures: ED-209, 63,488 bytes for 88,928 pixels (80 %, both facings, its gun and
  smoke): 0.71 bytes a pixel.
- **Sound.** All 55 commands with sound, 54 s, in the effects' format: 8-bit PCM at 7,849.9 Hz,
  6,144 bytes a bank (the MSX Pico+'s B800h rule leaves the last 2 KiB of each bank unused). Stage
  1's 31 commands take 40 banks today. The 13 tunes ($31-$3D) at stage 1's size per tick.

## The stages (measured)

| Stage | Size (px) | Joined tiles | Front / back tiles | Types it spawns |
|---|---|---|---|---|
| 1 | 1536 x 256 | 371 (port: 412) | 320 / 60 | 01 02 05 07 19 1D 2B |
| 2 | 1280 x 512 | 279 | 279 / 0 | + 03 04 09 0A 0B 11 |
| 3 | 1536 x 768 | 128 | 128 / 0 | + 0F 12 13 15 |
| 4 | 1792 x 512 | 273 | 169 / 60 | + 08 1A 1B 21 |
| 5 | 1536 x 256 | 184 | 139 / 14 | + 17 1C 1F |
| 6 | 512 x 1024 | 126 | 126 / 19 | + 18 |

The spawn lists by stage: the table at $DB0C ($DB28, $DFD8, $E650, $F160, $F748, $FF40). Bosses
and children come from code (type $2C, ED-209; the big types $25, $2A/$2D and $22 are in no list).

Not a ROM matter, but found here: stages 2, 3, 4 and 6 also scroll **vertically** (512 to 1,024
pixels high; stage 6 is a vertical stage 512 wide). The engine scrolls one 256-line page today.

## The budget (banks of 8 KiB)

| Part | Banks | Basis |
|---|---|---|
| Code: fixed 2, RAM 1, far 6, sound 1, stage logic 2 | 12 | stage 1: 6 |
| RoboCop's sprites (all his frames) | 12 | measured |
| HUD | 1 | measured |
| Tiles: about 1,511 for the six stages | 24 | counted |
| Maps (a bank a stage) and spawn lists | 9 | stage 1: 2 |
| Enemies in sprites: 317,638 box pixels | 32 | every type, at stage 1's price |
| Big objects and bosses in the play field: 472,534 pixels | 41 | at ED-209's price |
| Composites, props, effects outside the frame sets | 20 | stage 1: 10 |
| Sound effects: all 55 commands, 54 s | 69 | stage 1's 31: 40 |
| Tunes: the 13 | 8 | stage 1's 2: 9,219 bytes |
| Front: title, story, attract, bonus stage, ending | 28 | stage 1's: 10 |
| **Total, the formats as they are** | **256** | **2.00 MiB** |
| The effects' unused 2 KiB a bank, holding the tile strips | -17 | |
| Play-field pictures kept in one facing, mirrored when loaded | -21 | |
| **Total with the two economies** | **218** | **1.70 MiB** |

## The two economies

1. **The effects' banks' last 2 KiB.** The effects' PCM fills 6,144 bytes of each bank: with bank 3Fh
   at 9000h the MSX Pico+ answers B800h-BFFFh with the SCC's registers, so the player never reads
   there. A tile strip (16 tiles, 2,048 bytes: the tile cache's unit) fits each of those holes
   exactly, read with the bank at 8000h (9800h-9FFFh is plain ROM in any bank but 3Fh). The 69
   effects banks hold 1,104 tiles: most of the game's. No quality lost; fewer distinct banks in use,
   which also helps the Pico+'s bank cache.
2. **One facing for the play-field pictures.** The VDP cannot mirror, so ED-209 keeps both facings'
   cells in ROM and loads the other facing's when it turns. Mirroring a cell's bytes while loading
   it (each row reversed, the two pixels of each byte swapped through a 256-byte table) halves
   these pictures in ROM, at the cost of slower loads at a turn. No quality lost.

## Reserves, if a later stage needs more

- The hardware-sprite enemies in one facing too, mirrored at their upload (about -15 banks; costs
  the upload time each tick, to be measured on the Z80).
- The tiles run-length coded per strip (about -6 banks; costs the cache's loading time).
- The voices' PCM at a lower rate (about -10 banks; costs some clarity: the user's decision).

## Uncertainty

The tiles, the stages' sizes and the sound are counted. The enemies and bosses are priced at stage
1's rates: a stage with more colourful enemies needs more sprite layers, so allow 10-15 % either
way there. The bonus stage, the ending and the composites outside the frame sets are estimates
(28 and 20 banks). With the economies the margin, 38 banks, covers that uncertainty about twice.

Each new stage's real cost will be added to this table as it is converted.

## Measured since

**test58 (2026-11-11).** The ROM is 1 MiB: 125 of its 128 banks in use (stage 1, the whole front,
stage 1's 31 effects and its tunes). The front's pictures and film take 26 banks (title 4, story 6,
BEST PLAYERS 4, the attract's film with the title's entrance 12: tools/msxfilm.py) of the 28
allowed for the whole front, and the bonus stage and the ending are still to come. At the story's
price (a full-screen picture about 1.5 banks) they need an estimated 4-10 banks, so the front ends
at about 30-36 banks: 2-8 over its line. The totals become:

| | Banks | MiB |
|---|---|---|
| The formats as they are | 258-264 | 2.02-2.06: over the limit |
| With the two economies | 220-226 | 1.72-1.77: 30-36 banks of margin |

A further reserve found in test58's ROM: about 137 KiB of padding at the ends of partly used banks
outside the effects' 2 KiB holes (each object starts a bank of its own: banks 43-52 are half
empty). Packing the later stages' objects recovers part of it.

**test59 (2026-11-11).** The ROM is 2 MiB now: the attract's five sounds took the effects to 52
banks (64-115), the tunes' blob to 3 (the attract's $31), and the front's blobs moved past the
effects (TITLE 116, STORY 120, BPP 128 after the SCC bank 127 skipped, BPD 131, FILM1 132, FILM2
136-143). In use: about 144 banks of 256 for stage 1 and the whole front; the projection above
stands (the attract's sounds were counted in the 55 commands' 69 banks).

**Map 7 (2026-11-11).** The game has seven maps, not six (docs/ARCADE_ANALYSIS.md, "The game has 7
maps"). The table above leaves map 7 out: about 202 joined tiles (3.5 banks) and a map bank, plus its
types ($27, $28 and the ED-209 variant $25, about 100,000 px). With the economies the projection
becomes about 226-232 banks of 256. It is re-measured when the stage descriptor exists (step F3 of
docs/FULL_PORT_PLAN.md).

**Map 2 converted (2026-11-11).** Its palette came from MAME in its play (`make stagepal STAGE=2`), its
play field from the program's maps (tools/levelmap.py: no back layer, black under the front), the
conversion with stage 1's entries 1-7 (RoboCop's sprites shared) and the flash's 15 fixed
(tools/msxlevel.py): 80 x 32 cells, 274 distinct tiles (35,072 bytes, 4.3 banks; the projection's 279).
Its palette awaits the user's look (build/msx/ROBOCOP_ARCADE_stage2_palette.png).

## Measured: test80 (2026-11-12), and the projection with the real numbers

The user's order (2026-11-12): "Preste atenção no orçamento da ROM. Não podemos ultrapassar os 2MB!"
Every build now prints the banks that hold data (tools/mkrom.py: "ROM budget").

**test80: 144 banks of 256 hold data, 112 are empty** (60-62, 119, 126-127, 149-254; bank 255 holds
only the boot guard's 8 bytes).
- Of the used banks, 31.8 banks' worth is padding at bank ends:
  - the effects' 2 KiB holes (52 banks, by design: the MSX Pico+'s B800h rule);
  - each blob starting a bank of its own (banks 43-52 half empty, map 5's map and spawn list a bank
    each).

**To come, at the formats used today** (the night's real sizes for the maps and the tunes):

| Part | Banks |
|---|---|
| Maps 2, 3, 4, 6, 7: tiles as strips (5, 2, 4, 2, 3) | 16 |
| Their maps' words (1, 2, 1, 1, 2) and spawn lists (a bank each) | 12 |
| The other maps' tunes (the music blob from 3 to 10 banks: $35 10 KB, $37 15 KB, $3A, $39) | 7 |
| The new enemy types in sprites (the 32 projected, stage 1's 11 in) | ~21 |
| The bosses and big objects in the play field (the 41 projected, ED-209's 8 in) | ~33 |
| Composites, props, lifts, shutters (the 20 projected, 10 in) | ~10 |
| The other effects (the 69 projected, 52 in) | ~17 |
| The bonus rounds and the ending | ~7 |
| **Total** | **~123: over the 112 empty banks** |

**The economies are required, before the content that needs them:**

| Economy | Banks saved | When |
|---|---|---|
| E1: the maps' tile strips in the effects' 2 KiB holes (a hole holds one strip of 16 tiles, read at 8000h: 9800h-9FFFh is plain ROM in any bank but 3Fh) | ~16 (the new maps' tiles need no bank of their own) | before maps 2-7 go in |
| E3: small blobs packed several to a bank (maps' words, spawn lists, the front's small ones) | ~8 | with maps 2-7 |
| E2: play-field pictures in one facing, mirrored while loaded (ED-209 included) | ~21 | before the bosses |

**With the three: ~78 banks to come against 112 empty, a margin of ~34 banks (13 %).** The reserves
stay as above (sprite enemies in one facing about -15, tiles run-length coded about -6, the
voices' rate about -10: the user's call).


## E1 done: test81 (2026-11-12)

**test81: 134 banks of 256 hold data, 122 empty** (test80: 144). The tile strips no longer have banks
of their own: tools/mkrom.py places each map's strips (2 KiB, 16 tiles) in free 2 KiB slots and
writes their places (build/rom/strips.inc, a bank and an offset a strip). stage_set copies the
map's table into RAM (st_strips, 64 bytes), and tc_load reads a strip's bank and offset from it
(4 T more a tile load).
- The slots, in this order:
  1. the room after the blobs below the effects (stage 1's own data: banks its play selects anyway,
     so its strips add few new banks to a cartridge's page cache);
  2. the effects' 2 KiB holes (the B800h rule);
  3. the music's holes (its 6 KiB pages);
  4. the room after the blobs above the effects;
  5. whole banks after the last blob, 4 slots each, only when the others run out.
- Never in a code bank, a bank whose low 6 bits are 3Fh, or bank 255 (the guard's tag). Each slot
  is checked empty before a strip goes in.
- Map 1's 26 strips: 17 in the room after its own blobs (banks 2, 26, 28, 36-38, 45-47), 9 in the
  effects' holes (64-72). Map 5's 11: holes 73-83. 44 slots stay free for the other maps' 62 strips.
- The pictures are unchanged: map 1's 75 frames exact on the five machines, map 5's frames exact.

**E3 is mostly done by E1.** The room after each blob, in whole 2 KiB slots, now holds strips, so
packing the small blobs several to a bank would win only what is left under 2 KiB a blob. It is
dropped unless a later count needs it.

## Measured: test88-test89 (2026-11-12)

- test88 (maps 1, 2, 3 and 5): **139 banks of 256 hold data, 117 empty.** Map 2 took 2 banks (its
  words, its spawn list) and 18 strips in free slots; map 3 3 banks (its words, 9 KiB, and its spawn
  list) and 8 strips.
- test89 with map 4 too: 142 banks, 114 empty (its words and spawn list; 16 strips in slots).
- The free 2 KiB slots run out with maps 6 and 7 (15 left after map 4 against their 20 strips):
  mkrom then takes whole banks after the last blob, 4 strips each (about 2 banks).
- Maps 6 and 7 to come: about 2 banks each (words, spawn list) plus those strip banks, so about 147
  banks with every map's scenery, against the projection's line for maps 2-7 (16 + 12 = 28 banks
  from 144): the economies hold.
