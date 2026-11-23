# F5a and F5: the engine for the new types, and map 2's types (implementation spec, 2026-11-12)

This is step F5a of [FULL_PORT_PLAN.md](FULL_PORT_PLAN.md) (section 3), written as a spec that the
next workflow can follow step by step, and the plan of F5 (map 2) built on it. It takes the research
of 2026-11-12 (FULL_PORT_PLAN.md section 8, above all 8.3, 8.7 and 8.10; the reports in
build/archive/w1/: engine_map.md, types_map2.md, palettes.md) and the engine's source at 5688b73
(line numbers are that commit's; F4b-1's commits 7fadd5b and 8152042, made while this was written,
moved some of them by a few lines: vram_ati in place of `di / call vram_at / ei`, checkframe.py's
field gunmen on the vertical maps). Section 9 is the order of work, each step with its check in
openMSX and the room it takes.

**V** marks a fact read in the code (the port's source; REA on the 68000 program, some reads done
today and named in section 11) or measured. **I** marks an inference or an estimate. Code sizes are
estimates (I) until a build prints them; T-states count the MSX's M1 wait (as msx/vdp.asm does).

The rules that bind every step (the user's and the workspace's):
- MSX2 (V9938) is the baseline; zero glitches; no sprite flicker; the ROM within 2 MiB.
- Stage 1's look is frozen: the title, the palettes, RoboCop, the thugs. Map 1 must run the same
  code paths and show the same pictures after every F5a step (section 8).
- The MSX Pico+ rule (nothing read at B800h-BFFFh while bank 3Fh is at 9000h), the real V9938's
  rules (no VDP write closer than 21/29 us after an S#1 read that may acknowledge FH; R#18 and R#23
  never changed while a command runs; FH by interrupt), random power-on RAM in every check.
- Every new type is stored in one facing and mirrored by code (the user, 2026-11-12). Hostages do
  not count against the cap (the user, robocop2's rule).

Depends on: F4b (the y constants of 8.2: eb_fire's window, en_fall's floor, the grenade's landing,
the spawner's y window, the removal by y) and F4c (the map tunes, P7, option A's conversions). Where
a step here needs one of them, it says so.

## 0. The decisions, in short

1. **One facing.** Sprite pictures of the new types live in a new blob, EN2, one facing each; the
   engine mirrors them at upload (a 256-byte bit-reverse table at CC00h, the 8-px halves swapped)
   and in the attribute table (x' = -dx - 14 from the anchor). VDP pictures of the new types are
   stored in one facing and mirrored while loading (a 256-byte load table at C200h: nibble swap, and
   the colour remap option A needs). Stage 1's blobs (ENE, FLD, BIKE, ED, SPR) stay byte-identical
   and are read as today.
2. **Picture ids are 16 bits** (DR_PIC and DR_SETPIC words); bit 15 of DR_PIC is DR_MIR.
3. **FAR6 is the type bank** (bank 52 since room r1, 2026-11-14: FAR4 became the set-up bank and FAR5
   the engine bank first; it was FAR4, bank 53 at HEAD, 50 once F4c moved the music blob): the
   new types' logic and their data tables, reached from x_ai3's fall-through and from one-line hooks
   in the fixed code through a helper (tyx) that maps the map's type bank. A 64-byte RAM index
   (ty_idx, E6ADh) says which types it handles; map 1 has none, so map 1 never enters it.
4. **FAR5 is the engine's new bank** (opened by room r1 with bikevdp.asm, the field objects' job,
   pground_far.asm and knock.asm; FAR4, the set-up bank, holds screen_init and sprites_init and takes
   x_map_set and the per-map palettes): the VDP movers (bikevdp.asm moved there and generalised), the
   solids of the maps read from ROM (crates, bars, the cell overlay), the VDP line loaders, and the
   source of a small code overlay copied into MAPRAM for maps 2-7. **FAR7 holds map 2's boss** (the
   van). Each map with its own boss gets a bank of its own later.
5. **The spawn record grows to 17 bytes** (+$18 the first action, +$1A's low byte its delay, +$28
   the draw list); sp_rec maps the list at 8000h, so far code may run while a record is in hand.
6. **The movers** are actors with their state in IX blocks (actor 0 at BKR, the bike's place); their
   VRAM home is chosen per map; their boxes are clipped to the rows the ring holds and trimmed
   before a row job replaces a ring row under them; a box across the ring's seam is copied in two
   parts.
7. **Map 2:** the hostage taker $03 is a mover in the street slot; the woman $04 is a sprite object
   in a hostage slot outside the cap that draws through the street slot's draw block while the
   street enemy is VDP-drawn; $09 is sprites at 75 %; $0A and $0B are tiles; $11 and the crates are
   solids drawn by cell states through an overlay; weapon 2 comes from crate 7; the van $0C is a
   boss on ED-209's pattern in FAR7, its riders and passengers are virtual spawn records it queues.

## 1. Room, RAM and banks

### 1.1 Code room (V test89's build, 2026-11-12)

| Area | Used / size | Free | F5a + F5 (I) |
|---|---|---|---|
| fixed code (banks 0-1) | 15,955 / 16,384 | 429 | about +170 in F5a (stubs 30, ids 10, mirror 26, EN2 16, type hooks 88), +60 in F5 |
| FAR (bank 50) | 8,174 / 8,192 | 18 | -1,735 (bikevdp.asm and bk_pics move to FAR5), +40 (the boss hooks) |
| FAR2 (bank 51) | 7,680 | 512 | about +150 (the tables at CC00h and C200h, the overlay's copy, stage_set's bytes, ty_init's call, the one-facing atlas load) |
| FAR3 (bank 52, front) | 7,775 | 417 | 0 |
| RAM2 (D680h-DFFFh) | to DFFEh | 2 | 0 (x_en_room: one operand changed, same size) |
| RAM3 (EA00h-F1FFh) | to F151h | 14 | +4 (x_ai3's and x_hop's fall-throughs) |
| FAR6 (new, the types) | | 8,192 | about 1.0 KB of hooks and tables, then about 2.3 KB of map 2's types |
| FAR5 (new, the engine) | | 8,192 | about 4.5-5.5 KB (section 6, 7.3) |
| FAR7 (new, map 2's boss) | | 8,192 | about 3 KB |

- Room r1 (2026-11-14, build/archive/m2/room/r1.md) measured, test92 -> r1 (TAG=93; the cheat build
  in brackets): fixed code 16,336 (16,360) -> 15,353 (15,377): 1,031 (1,007) free; FAR 8,096 ->
  6,260; FAR2 8,189 -> 6,578; FAR3 7,860 (7,924) -> 7,860 (7,920); FAR4 (set-up) 339; FAR5 (engine)
  4,326. The rows below are test89's.
- F4b and F4c spend part of the fixed code's 429 bytes first (P7's own estimate: +77 with -114 moved
  to FAR2). If fewer than about 400 bytes are free when F5a starts, its step a2 moves field.asm's
  job (fo_feed to fo_where, 1,011 bytes at 6FACh-739Eh in test89) to FAR5 first.
- The code that runs only in maps 2-7 and is hot (the mirrored upload, EN2's key search, the hostage
  step, the cell overlay's test) goes into a **MAPRAM code overlay** (section 1.3), not the fixed
  code: MAPRAM is RAM, free in maps 2-7, and map 1 never calls into it.

### 1.2 Banks

- tools/mkrom.py numbers the far banks in the order of the `--far` options (FAR<n>_BANK in rom.inc)
  and refuses one at SND_BANK (63) or above (mkrom.py:584-586). The code names them by those
  equates only, never by number.
- Since room r1 (2026-11-14, after F4c moved the music blob): RAM2 46, FAR 47, FAR2 48, FAR3 49,
  FAR4 50 (the set-up bank: once a game or a map), FAR5 51 (the engine bank: per tick). So the type
  bank FAR6 = 52 and map 2's boss FAR7 = 53 (the Makefile's sixth and seventh --far); later type
  banks FAR8 on, up to bank 62.
- FAR banks are read at A000h by instruction fetch only while the main program runs, never with bank
  3Fh mapped (snd_far and the VBL map it and put 8000h back before any return): the Pico+ rule holds
  for code anywhere in A000h-BFFFh (V engine_map 4.6).

### 1.3 RAM (V the test89 labels: no label in the ranges below)

| Address | Bytes | Holds | Maps |
|---|---|---|---|
| CC00h-CCFFh | 256 | `bitrev`: the sprites' bit-reverse table (built by game_init) | all (as built, a4: 2-7 only) |
| E6ADh-E6ECh | 64 | `ty_idx`: per type, its record's index + 1 in the map's type bank (0: the fixed code's own paths). As built (a7): so; its entry for type 0 is `ty_any`, nonzero when the bank plays any type in the map (the hot hooks' test) | all (0 in map 1) |
| E6EDh-E6FFh | 19 | `h_on`, `h_rec`, `db_own0` (word), `ene_b`, `sh_hit` (3), `vm_cur`, `vm_rr`, `vm_n`, spare. As built (a7): `sh_hit` at E6F2h-E6F4h | all |
| E2EAh on | +3 | st_tab grows from 14 to 17 bytes a map (ST_LEN): `st_xbank` (the type bank), `st_bbank` (the boss bank), `st_ebank` (EN2's first bank, 0: ENE) after st_one; st_carry and r_gnd..pg_nojump move up 3 (pg_nojump then at E2FCh; E2FDh-E2FFh free). As built (a5): so, and `ene_b` at E6F1h | all |
| E8F7h on | +6 | the two draw blocks grow by 3 each (section 3): st_strips..lf_k move up 6 (lf_k then at E8FCh; E8FDh-E8FFh free) | all |
| C0C0h-C0FFh | 64 | the cell overlay's row bits (12) and the hostage pair's state | 2-7 |
| C180h-C1FFh | 128 | `H_BLK` (41: the hostage slot's block), the movers' actors 1-2 (2 x 28) | 2-7 |
| C200h-C2FFh | 256 | `ldtab`: the VDP loaders' byte table (nibble swap and/or colour remap; map 2's look gave the bike a conversion of its own, so no remap uses it yet) | 2-7 |
| C300h-C4FFh | 512 | the code overlay (`--ramx`, msx/ramx.asm, org C300h, about 300 bytes): outm32, er2, h_step, ovl_word, the solids' stubs (its ROM copy in RAM2's bank at RAMX_SRC since a4) | 2-7 |
| C500h-C57Fh | 128 | `ty_x`: 16 bytes of extra state per logic slot (cur_slot x 16) | 2-7 |
| C580h-C6FFh | 384 | the cell overlay: up to 96 patched cells (row, column, word) | 2-7 |
| C700h-C8FFh | 512 | the map's solids (crates, bars: crates.inc's 40-byte records) | 2-7 |
| C900h-C95Fh | 96 | `PAL_RAM`: the map's palette under the three grades (map 2's look: msx/far4.asm x_map_set; the VBL reads it through pal_base) | 2-7 |
| C960h-CBFFh | 672 | kept for F7-F12 (movers 3-6, lifts A's state, the stills) | 2-7 |

- **The stack (F5's b4c, 2026-11-15):** from restart on at STK_TOP = ISR_RAM (CFCFh), down into CE52h-CFCEh:
  381 bytes no label or reference uses in any map or phase (the IM 2 table ends at CE00h, PCM_ISR's 66 bytes at
  CE51h). It began at F380h until then, over F200h-F327h's variables, and its deepest calls wrote F324h-F327h,
  the V9938's build's hold (vm_rq, vm_tj, bp_sv's last two bytes): the HB-F1XDJ's BIOS interrupt routine (IM 1,
  a set-up) under col_now's tile loads, 92 bytes deep; the play's deepest (IM 2: the VBL's music under the
  feeder's vb_again, a line interrupt of the effects within it) 80 bytes, the Expert's map 1. Measured by a
  condition on SP over every instruction from restart on, every gate scene of maps 1, 2, 3 and 5 on the six
  BIOS and CPU set-ups (build/archive/m2/f5/b4c.md); msx/ram.inc checks 32 bytes or more between STK_TOP -
  STK_DEEP and PCM_ISR's routine. F328h-F37Fh is free since then: weapon 2's drawing state takes F328h-F34Fh (7.4).
- Map 2's look (2026-11-14) took E355h-E360h (the budget's free bytes after tb_nb: pal_base, spr_hb,
  bm_b, gn_b, fld_b, fld8_b, bk_b, ms_set, fc_y, an_row: the map's set, msx/far4.asm x_map_set) and
  PAL_RAM above.
- MAPRAM holds map 1's words (C000h-CBFFh) in map 1, and in maps 2-7 only the row table
  (C000h-C0BFh) and LF_RAM (C100h-C17Dh). TXT_BUF (C000h) and the front's variables (C100h-C144h)
  are used before map_load or after the stage: none of the rows above meets them during play.
- Everything in MAPRAM is written at the map's start (game_init, FAR2) and read only behind a test
  of a byte outside MAPRAM (`ty_idx`, `h_on`, `st_ebank`, `st_one`), so map 1's words are never
  taken for them. Check: a breakpoint on execution in C000h-CBFFh never fires in map 1.
- The scripted harness of this run reads some RAM by address (build/archive/w2/gates89/run.tcl g_st:
  cam_y E8D6h, cur_r23 E8D9h): after the draw blocks grow it must take them from the labels (+6).
  tools/checkframe.py already reads labels.

## 2. One facing, mirrored by code (item 1)

### 2.1 The rule

- **V (engine_map section 0, build/archive/w1/engine/mirror_check*.txt):** every arcade picture's
  left facing is the exact mirror of its right one about the object's x, pixel p to 1 - p, for all
  35 types tested, the guns, the bike, the wheels, the explosions and ED-209's parts. So one facing
  loses nothing.
- **Sprites:** a 16-px box whose left is dx from the anchor mirrors to dx' = -dx - 14. Its pattern
  mirrors by bit-reversing each byte and swapping the two 8-px columns (pattern bytes 0-15 are the
  left column's 16 lines, 16-31 the right's). Colours are per line and unchanged; CC (the OR pairs'
  B) and EC are x-free; bands, ranks, the budget and the 216 rule depend on y only.
- **VDP pictures:** a cell or slab of width w whose left is L from the anchor mirrors to L' = 2 - L
  - w; each line is read backwards, each byte's nibbles swapped. Widths are even (padded); the pad
    pixel moves to the other side, harmless under TIMP. The converters write both facings' table
    entries; only one facing's pixel bytes reach the ROM.
- **The stored facing** is chosen per type by the converter (`--face`): the one the arcade shows
  most, counted from MAME's object log (build/mame/player/objects.txt, +$14 per frame); default
  right. $04 stores facing 0 (she is held with +$14 = 0, the bubble's facing).

### 2.2 Sprites: the code (budget.asm)

1. **en_rec** (budget.asm:5-82). For EN2 (`st_ebank` nonzero) it jumps to `er2` in the MAPRAM
   overlay (section 2.3), which returns the record as en_rec does (HL -> m, B = n, DR_BANK) and sets
   DR_PIC to id | DR_MIR << 15. ENE's path is unchanged but for its two stores of DR_PIC (now a
   word, high byte 0). Fixed code +12.
2. **en_rows** (budget.asm:1129-1149, the row's x): when `bit 7,(iy+DR_PIC+1)`, the row's dx becomes
   `cpl / sub 13` (= -dx - 14) before the 16-bit add of DR_AX. The converter asserts -dx - 14 fits a
   signed byte (|dx| <= 100). About +30 T a row, at most 28 rows a tick (0.8 kT). Fixed +12.
3. **en_upload** (budget.asm:1186-1425): the two pattern loops (`enu2` at 1217-1231 and `enuc4a` at
   1291-1297) call, when DR_MIR is set, `outm32` in the MAPRAM overlay instead of `ex de,hl / ld
   c,98h / call outi32`. outm32 takes DE (the pool entry at A000h, from pool_src_e; its 16-byte
   halves never cross a page) and sends bitrev(bytes 16-31), then bitrev(bytes 0-15):

   ```
   outm32: push de              ; DE -> the 32 pattern bytes; a pool entry is 48 bytes at 48k,
           ld hl,16             ; so its two halves may lie in two 256-byte pages (240 + 16
           add hl,de            ; crosses one), but each half lies within one
           ex de,hl             ; DE -> bytes 16-31
           ld h,0CCh            ; (bitrev's page)
           call om16            ; the right column, mirrored, first: the new left
           pop de               ; bytes 0-15: the new right
   om16:   rept 16              ; (unrolled: 16 x 6 bytes)
           ld a,(de)            ; 8
           inc e                ; 5
           ld l,a               ; 5
           ld a,(hl)            ; 8
           out (098h),a         ; 12
           endm
           ret
   ```

   38 T a byte, 1,216 T a 32-byte pattern against outi32's 576 (+640 T, 0.18 ms). A 10-sprite
   picture change costs +6.4 kT once a set (twice a change); two walking mirrored enemies about +6
   kT a tick, 2.5 % of a busy 66 ms MSX2 tick (I, engine_map 2.5). On the R800 the VDP's own wait
   hides it (I: to measure). Code: about 110 bytes of overlay; fixed +14 (two branches).
4. **DR_SETPIC** (enu0, budget.asm:1196-1208) compares and stores the word, the mirror bit included:
   the same picture turned the other way is new to the set and is uploaded again.
5. **pool_src_e** (budget.asm:1499-1510) and en_rec's map8 take the blob's first bank from `ene_b`
   (ENE_BANK in map 1, `st_ebank` in maps 2-7) instead of the constant: +3 bytes, +5 T a call.
6. **bitrev** at CC00h: built by game_init (FAR2) at every stage start, 256 bytes, a 20-byte loop.
7. **As built (a4, 2026-11-14):**
   - en_rows: `bit 7,(iy+DR_PIC+1) / jr z / cpl / sub 13` before the sign extension (9 bytes).
   - en_upload: both pattern loops call `enu_pat` (fixed code, 13 bytes): DR_MIR jumps to outm32,
     else `ex de,hl / ld c,98h / jp outi32`; the two sites lose their 6 bytes each. Fixed +16 in all
     (the estimate was +26), +40 T a pattern without the mirror.
   - outm32 as above (msx/ramx.asm, 16 lines unrolled twice by a call), behind a jump table at
     RAMX_AT (j_outm32; mkrom checks it against msx/equ.inc's outm32): the overlay is 112 bytes.
   - The overlay's ROM copy is kept in RAM2's bank at RAMX_SRC (9180h: after RAM3's room, 3.7 KB
     free there), not in FAR5: x_game_init maps that bank for RAM2's code anyway, and FAR5 keeps its
     room for the movers. tools/mkrom.py `--ramx` assembles it with the main labels and places it.
   - bitrev and the overlay copy run in maps 2-7 only (x_game_init's path for st_one = 0, FAR2 +31):
     map 1 never mirrors, and its RAM then stays the base's byte for byte (G6; the same-logic records
     of map 1 see no new byte). The gate's mask (tools/gate/mask_logic.txt) leaves out RAMX_AT ..
     RAMX_END - 1 and BITREV's 256 bytes while st_one is 0; an assembly-time check in
     msx/gameinit_far.asm keeps those places where the mask says.
   - checkframe.py: with DR_MIR the look is flipped (np.fliplr) after its cut pairs are applied, its
     anchor at W - 2 - ax: the same as flipping each pair at W - 16 - x0.
   - The lab switch is `LAB=91` (tools/mkrom.py --lab, rom.inc LAB, 0 in the product): en_rec, in maps
     2-7, takes a left-facing picture's right one (id - 1) and sets DR_MIR.

### 2.3 The blob EN2 (maps 2-7) and tools/msxenemies.py

- **Why a second blob:** option A (8.6) converts the shared sprite objects once for maps 2-7 against
  the pinned core; the new types join them. Stage 1's ENE keeps its bytes (SHA-256
  750042cf...a91e68, test89's) and its format; en_rec reads it as now.
- **EN2's format** (`--en2` in msxenemies.py; banks counted from EN2's first):
  - 8000h: `ty_ix`, 64 bytes: per type, the number of its first entry (FFh: none);
  - 8040h: word, the picture index's offset; 8042h: the entries' count;
  - 8044h: the entries, 7 bytes each, a type's entries together, its bursts'-gun entries first:
    type, pal (the +$13 its pictures carry; FFh: any), gun (0, or 2: the bursts' gun pictures, for
    frames 1..frames), flags (bit 0: one facing; bit 1: the stored facing is left), frames, first id
    (word);
  - the picture index (3 bytes an id: bank, offset), the records and the pool as ENE's
    (msxsprites.py FORMAT).
  - A picture's id: first + (frame - 1) with one facing (DR_MIR = facing xor the stored facing),
    first + 2 (frame - 1) + facing with both.
  - **As built (2026-11-13; tools/sprblob.py is the format's reference, tools/msxenemies.py --m27
    --en2 writes it, `make m27enemies`):**
    - the entries' count at 8042h is a word (under 256); one byte FFh follows the last entry, so
      er2's walk "until the type changes" ends there for the last type too;
    - the pool is tight: it starts at the 16-byte boundary after the last record and its entries
      follow one another, none across a bank, every place a multiple of 16 (outm32's page rule
      holds); an entry's bank and offset are read as before. The set is 7 banks, not 8;
    - an entry with pal FFh may also close a type's list for any +$13 its other entries do not
      name (the command line's TYPE:any): $01's and $02's palette-10 pictures, after their entries
      for 8 and 12, and $2B's. No spawn record of maps 2-7 needs it (each finds its own palette);
    - a mirrored row needs dx <= 114 (-dx - 14 is then a signed byte), not |dx| <= 100: the
      wheels' farthest row is at 111;
    - the set: $01 in 8, 12 and 10; $02 in 8, 12 and 10, each with its bursts' gun ($02 in 12 is the
      fall of a blue $01 killed on a ledge, map 7); $2B; $1D stored facing left; $05; $0E; $06.
      14 entries, 136 pictures, 946 sprites.
- **er2** (MAPRAM overlay, about 60 bytes): ty_ix[type], then the type's entries until the type
  changes; an entry matches when its pal is FFh or the object's +$13, and its gun is 0, or 2 with
  the object's +$1E 2 and frame - 1 < its frames. About 200 T a call against ENE's linear search of
  up to 9 keys (about 270 T).
- **The palette keys** beyond stage 1's +$13 = 12 come from the pal field: $01 in 10, 8 and 12; $02
  in 10 and 8 (with the bursts' gun); $04 in 9, 10, 12 and 8 (8.6).
- **msxenemies.py's one-facing mode:** `--en2` writes the format above; each type spec takes
  `TYPE[:PAL][@FACE][*SCALE]` (`04:9@0`, `09:12*0.75`); the frames are converted in the stored
  facing only (the loop `for facing in (False, True)` at msxenemies.py:256 runs once); the asserts:
  the street slot's 12 entries, 3 a line (BOB_CAP), 10 a picture, |dx| <= 100, the stored facing's
  per-line counts equal the mirrored picture's (true by construction; it guards a refactor); the npz
  keeps `look<pid>` and adds `face<pid>` (the stored facing). WHEEL_T and WHEEL_DX must equal ENE's.
  Without `--en2` the tool's output is byte-identical to today's (the Makefile's `enemies` target is
  unchanged: its SHA is part of every F5a check).
- **As built (a5, 2026-11-14):**
  - en_rec starts with `ld a,(st_ebank) / or a / jp nz,en2_rec` (7 bytes); its ENE path keeps the
    constant ENE_BANK. The overlay's search is named en2_rec (budget.asm already has a label er2):
    msx/ramx.asm, 162 bytes (the estimate was 60: absolute loads and IY stores are 3 bytes each); the
    overlay holds 277 of its 512. It maps EN2's bank 0 itself (ene_b), so pool_src_e alone reads ene_b
    (`ld a,(ene_b) / add a,(hl)`: +1 byte, +6 T an entry). Fixed code +8 in all.
  - stage_set copies 17 bytes (x 17 as x 16 + 1) and sets ene_b (E6F1h: EN2's first bank when the
    map's st_ebank is set, else ENE_BANK); st_one E2E9h, st_xbank E2EAh, st_bbank E2EBh, st_ebank
    E2ECh, st_carry E2EDh .. pg_nojump E2FCh (E2FDh-E2FFh free). FAR2 +32 (stages.inc's rows 3 bytes
    longer each).
  - tools/mkrom.py `--en2 MAPS` names EN2's first bank in those maps' rows (the Makefile's EN2MAPS
    and EN2BLOB: the blob goes in as a --blobhi, after the music, so no code bank moves); none in the
    product yet. tools/msxenemies.py `--en2` without `--m27` converts in stage 1's palette (a lab's
    blob). checkframe.py takes EN2's npz from m27/enemies2.npz beside the npz it is given when the
    dump's st_ebank is set. The gate's same-logic mask leaves out the free bytes after pg_nojump
    (named pg_nojump+1.., they would meet the other build's e_nb).
- **checkframe.py** (its enemies' model, at `pid = ram[do + lab["DR_PIC"]]`): DR_PIC as a word; with
  DR_MIR the look is `np.fliplr(look)` with the anchor ax' = W - 2 - ax, and each cut pair's
  one-layer version flipped at x0' = W - 16 - x0; the npz is EN2's in maps 2-7 (its path by the
  build's map). For the hostage, slot 0's logic block is `db_own0`'s (section 7.1).

### 2.4 VDP pictures mirrored while loading

- **The load table** `ldtab` (C200h, maps 2-7) is built before each load: ldtab[b] = R(hi(b)) << 4 |
  R(lo(b)) for a plain load with a colour remap R (option A's bike: a 16-entry remap), or R(lo(b))
  << 4 | R(hi(b)) mirrored; R the identity without a remap. About 30 bytes of FAR5, 6 kT to build.
- **The line loader** (FAR5, `ld_line`): VRAM address set once a line (vram_at), then per byte, the
  source read backwards when mirrored: `ld a,(de) / dec de / ld l,a / ld a,(hl) / out (098h),a`, 40
  T a byte unrolled (OUTI 18). A plain load without remap keeps OUTI.
- **As built (a10, 2026-11-14):** ldtab is the nibble swap alone (no remap uses it), built by
  x_game_init in maps 2-7 (its page LDT_HI: no address label, map 1's words lie there); the loader is
  msx/bikevdp.asm `ld_mir` (54 T a byte through `djnz`), called by bk_load for each row while vm_mir
  (BKT+13) is set; lab 96 checks it against tools/ldmir_check.py's model.
- **Movers' slab sets** (section 6): a set's table holds both facings' entries (each slab's VRAM
  rectangle, its first column c0 and width w in its picture, the picture's W, ax, ay for both
  facings); the slab's pixels are loaded into the same VRAM rectangle, mirrored or not, and the job
  draws a mirrored slab at c0' = W - c0 - w. Cost: the hostage taker's live set, 5,120 bytes (V
  today: frames 1, 3, 5, 6, 7 at 816, 832, 944, 880, 880 bytes of 4-bpp slabs, the bubble 768),
  loads in 205 kT mirrored (57 ms of Z80) against 92 kT plain; at ED-209's 1 KB a tick, 5 ticks.
- **The field atlas** ($02, maps 2 and 5 under option A): one facing in ROM, both in VRAM, the
  second written by the line loader at the map's start (fo_init, FAR2: +40 bytes; a few tenths of a
  second once, during READY?). msxfield.py `--one` writes the atlas of the stored facing and fld_tab
  with both facings' places.
  - Not built yet (2026-11-13): msxfield.py --m27 --opal 10 and 8 write both facings in stage 1's
    layout (12,288 bytes each; field_tab.inc is stage 1's for both). Measured for `--one`: in every
    picture the left facing is the right one's exact mirror; the 8 right-facing pictures of a palette
    are 2,995 bytes with their widths made even. Today's layout has 6 of its 16 pictures at an odd x
    and 12 of odd width, so the one-facing atlas needs a layout and a fld_tab of its own.
- **Bosses' cells** (the van never mirrors; later bosses as ED-209 does: the other facing reloaded
  at a turn, mirrored by the line loader, ED_CHUNK a tick).
- **Stage 1's VDP data** (FLD fba19b34..., BIKE c6b7a716..., ED f9fd92e7..., their SHA-256 in
  test89) stay as they are: map 1 loads them with today's loaders. Maps 2-7's bike is a conversion of
  its own since map 2's look (the blob BK27, 6 banks, 2 since R12's three set-facings a bank: the rider in olive, the option closest to the
  arcade's map 2; mean dE 7.82 against the remap's 9.73), loaded as stage 1's with OUTI (no ldtab).

## 3. 16-bit picture ids and DR_MIR (item 2)

- **Why (V):** DR_PIC is one byte (ram.inc:265) while ENE already holds 204 pictures; EN2 with maps
  2-7's shared types and new types passes 256 (I: about 300-400 by F12). Ids 256 apart would alias
  in DR_SETPIC's comparison and an upload would be skipped.
- **The layout** (ram.inc:264-285): DR_PIC a word at 1 (bit 15 DR_MIR), DR_SETPIC two words; every
  later DR_ offset moves by 1, then by 3; DB_LEN 196 -> 199; the second block and everything after
  db_blk move up 3 and 6 (section 1.3). All are symbols.
- **The sites:** en_rec's store (budget.asm:63), enu0's compare and store (1198-1208, and its
  pointer to DR_SETCUT: address it from IY and the set, no longer by `inc hl`), sprinit_far.asm
  si_db (16-28: FFh into all four bytes), checkframe.py (a word, the mirror). No other code reads
  them (V grep).
- **Cost:** about +10 bytes and +20 T a slot a tick.
- **As built (a3, 2026-11-14):** DR_PIC 1-2, DR_BANK 3 .. DR_SLOT 16, DR_SETPIC 17-20, DR_SETCUT 21-22,
  DR_FLASH 23, DR_PLACE 24, DR_ROWS 25; DB_LEN 199; db_blk E700h, st_strips E88Eh .. lf_k E8FCh
  (E8FDh-E8FFh free); DR_MIR equ 8000h (the bit's value in the word). enu0 holds the picture in BC,
  compares both bytes and finds DR_SETCUT + the set from its pointer (an assembly-time check that
  DR_SETCUT is DR_SETPIC + 4). si_db moved to FAR4 with sprites_init in room r1, so its two bytes
  more are FAR4's. Measured (TAG=93): fixed +19 (en_rec +2, enu0 +17), FAR4 +6. checkframe.py reads
  the word only when the labels have DR_MIR, so older builds' dumps are judged as before; a mirrored
  picture is "cannot judge" until a4's model.

## 4. The type banks (item 3)

### 4.1 FAR6 and the helper

- `msx/far6.asm`, assembled by mkrom after far3 (`--far msx/far6.asm`), `org FAR_AT`, its jump table
  first, at fixed offsets shared by every type bank (a later bank for maps 5-7's types keeps them):

  | Entry | Called from | Does |
  |---|---|---|
  | +0 ty_init | game_init (FAR2), maps 2-7 | fills ty_idx[64] and the map's records; nothing in map 1 |
  | +3 ty_queue | sp_slot's fall-through | C = the queue (0 street, 1 up high, 2 field), or carry: none (props, solids, the hostage's record: section 7.1) |
  | +6 ty_spawn | en_spawn's end (table types) | the first action and delay (section 5), the type's own fields |
  | +9 ty_ai | x_ai3's fall-through (RAM3) | the type's tick |
  | +12 ty_move | en_move's start (table types) | the margins by type, x and y |
  | +15 ty_hits | en_hits's start (table types) | his shots, his punch, its touch (4.4) |
  | +18 ty_death | en_death, before dscr3 | HL -> its death script (in FAR6, read at once) |
  | +21 ty_hop | x_hop's fall-through (RAM3) | its hop at death ($5CA8, $5D60 by type) |
  | +24 ty_pts | score_add's not-found path | DE = its points (BCD), then score_de |

- **tyx** (fixed code, 12 bytes): A = an entry's offset; maps `st_xbank` at A000h and jumps to
  FAR_AT + A with BC, DE, HL, IX and IY kept, A spent (`push hl / ld l,a / ld h,0A0h / ld
  a,(st_xbank) / call mapa / ex (sp),hl / ret`: the entry's own `ret` returns to the hook). Each
  hook site is `ld a,k / call tyx` behind a test of ty_idx (`ty_has`: A = type -> NZ, 8 bytes). A
  hook costs about 160 T (engine_map's far call is 94 + 11).
- **The rule** (far.asm:1-8): code at A000h must not call what maps A000h (pool_src, pool_src_e,
  map_load, fo_init; sp_rec and en_spawn no longer do: section 5). The fixed helpers it may call:
  box_hit, robo_body, abs_hl, en_damage, robo_loss, en_sfx (snd_far restores 8000h), score_de,
  gnd_probe (map_word restores 8000h), eb_fire, en_dir16, o_face, o_gwalk, o_frames, en_muzzle.
  After a hook returns, A000h holds FAR6: callers that read A000h map it again (today's convention).

### 4.2 Which types the bank handles

`ty_idx` (E6ADh) is zeroed with the RAM at every start; ty_init writes it in maps 2-7 from the
bank's `ty_list` (the types it handles, by map). Map 1 keeps it all 0: every hook falls to stage 1's
code. Stage 1's types ($01, $02, $05, $06, $0E, $1D, $2B) are never table types; their inline code
stays.

### 4.3 The hooks, site by site (fixed code unless marked)

| Site (5688b73) | Today's default for an unknown type | The change | Bytes |
|---|---|---|---|
| sp_slot, enemies.asm:814-837 | `scf / ret`: the record consumed | `jp` to a ty_queue call (the record now at 8000h stays mapped) | +6 |
| en_spawn, enemies.asm:1004-1032 | the fields | `call ty_has / ld a,6 / call nz,tyx` before the spawn voice | +9 |
| x_ai3, thrower.asm:10-20 (RAM3) | `ret` | `jp ty_ai_x` (`ld a,9 / jp tyx` in fixed code) | RAM3 +2, fixed +5 |
| en_move, enemies.asm:261-305 | x margins -128/+384 | table types: ty_move (x and y by $78EA); F4b adds the y removal for stage 1's types | +9 |
| en_hits, enemies.asm:307 | the thugs' box | table types: ty_hits instead of all three tests | +9 |
| en_death, enemies.asm:686-724 | dscr3: $2B's script | table types: ty_death's HL | +9 |
| x_hop, thrower.asm:27-61 (RAM3) | `ret nz` (no hop) | `jp nz,ty_hop_x` | RAM3 +2, fixed +5 |
| score_add, hud.asm:415-428 | not in pts_tab: none | `ld a,24 / jp tyx` at the loop's end | +5 |
| x_en_snd, sound.asm:1336-1418 | the arcade's class lists | none: thug_types and arm_types already hold the arcade's 23 types | 0 |
| tyx, ty_has, ty_ai_x, ty_hop_x | | the helpers | +30 |

About +88 bytes of fixed code and +4 of RAM3 (14 free) for the type hooks. en_rec's EN2 branch (2.2)
and x_en_room's slot-0 block (7.1) are other steps' bytes.

### 4.4 A type's record (FAR6's `ty_rec`, read only by FAR6)

| Field | Arcade source (V) | Map 2's values |
|---|---|---|
| queue | (the port's) | $03 street (0); $09 street; $04 none (the hostage path); $0A, $0B, $11, $19 none (props, solids) |
| hit boxes by frame | $D334 (touch $CCD0 alike), lists (count, dx, dy, half w, half h; dx mirrored by +$14) | $03 (0,-26,8,26), frames 5, 7 (8,-24,8,24) + the gun arm (-32,-42,10,6); $04 (0,-23,8,23); $09 the body (0,-24,8,24) + its saw by frame (types_map2 2(a)) |
| hit class gate | +$27 bits 0, 1, 3 (his shots test it) | kept by the type's tick in its block (4.5) |
| armour | $4B74 by type: $11, $12, $13, $17, $18, $1A, $20, $21 (V today) | $11: weapon 0 and 1 shots spent, weapon 2's pass through, no damage; punches and weapon 3 hurt |
| touch loss | $599C | $03 3, $04 1, $09 8, $11 0 |
| its own loss at a touch | $4D24 | $03 1; $09 none (obj_step5 skips type $09: V 2026-11-13) |
| bounce or knock-back | $585A (< 0 bounce at $58B6's speed; 0: both the knock-back and the bounce), $596E distance | $03 knock 8 and a bounce at 8.0, $04 knock 8 and a bounce at 4.0, $09 none (-1 with $58B6 0), $0C knock 48 |
| death script | $4FB8 + 4 x type | $03 (8,5)(9,16); $04 (7,5)(8,5)(9,5)(10,16); $09 (15,5)(16,5)(17,5)(18,16); $11 one explosion ($F2,1) |
| hop at death | $5CA8, $5D60 | $03 and $09 3.0 / -10.0; $04, $11 none |
| points | $1DBA + 4 x code | $03 800, $04 0, $09 600, $11 400, $0C 1,000; the freed hostage code $41: 1,000 |
| margins x, y | $78EA (words by type x 4; V today) | $03 and $04 128/64, $09 and $11 128/128, $0C 256/256, $0A and $0B 512/512 |
| energy | the record (Easy's column, as stage 1; the factory's is Normal, where $09 has 8 and $0C 12: the row is the user's call, section 10) | $03 4, $04 4, $09 4 (record 8), $11 8, $0C 6 |

$11 and the van are not slot objects here ($11 is a solid, 7.3; the van a boss, 7.6): their numbers
above serve the solids module and the boss bank.

- **ty_hits** (about 350 bytes of FAR6) is en_hits (enemies.asm:307-538) with the record's numbers:
  1. his shots: each live shot against the type's boxes for its frame, only while its hit class says
     so; the damage by weapon from $4B70 (V today: 1, 1, 4, 12 for weapons 0-3); an armoured type
     takes 0 from weapons 0-2 and spends the shot; weapons 2 and 3 pass through, each object once
     (`sh_hit`, a byte per shot: bit k = logic slot k hit);
  2. his punch: damage 4 ($11's 8 is two punches), the punch sound by thug class (x_en_snd event 3);
  3. its touch: robo_body against its touch boxes; a pause of 24 ticks after a touch, counted only
     while the object has its touch bit (cleared whenever it has not: the taker touches again as soon
     as he shows himself), not during his knock-back nor its bounce; his loss x DAMAGE_X through
     robo_loss, its own loss, then the bounce (en_bounce) or the knock-back (r_knock = the distance,
     r_kfrom = its x: msx/knock.asm takes it), both when the type's touch_bounce is 0.
- en_hits's weapon-0-only code stays for stage 1's types; weapon 2 (F5) adds the damage by the
  shot's code and the pass-through there too (+25 bytes, section 7.4).

### 4.5 Fields: the 41-byte block

SL_LEN cannot grow (V: fo_blk + 5 x SL_LEN must stay under fx_cmd at E9D0h, and E900h-E9FFh is
full). A table type owns the block's type-specific fields: en_act (+$18), en_ticks (+$1B), en_ph,
en_anim, en_fire, en_burst, en_nshot, en_scr, en_svf, en_land. Two conventions shared by every table
type:
- **en_burst holds the hit class** (the arcade's +$27: bit 0 or 1 his shots test it, bit 3 the same
  for armoured ones); ty_hits reads it.
- **ty_x** (C500h + 16 x cur_slot, maps 2-7) holds what does not fit: the hostage's pairing and
  bubble counters, $09's direction and leap state, a coupling to a carrier (the van's riders).

### 4.6 Later type banks

`st_xbank` names a map's type bank, so maps 5-7's types can live in a FAR8 with the same entry table
when FAR6 fills (I: about F8, with maps 3 and 4's types).

### 4.7 As built (a7, 2026-11-14)

- **msx/far6.asm** (FAR6_BANK 52, 945 bytes; lab 93's 1,032): the jump table of 4.1, then the generic
  entries over a record `TR_*` of 28 bytes (TR_QUEUE, TR_FLAGS: TF_CLASS (en_burst holds the class),
  TF_ARMOUR, TF_NOPUNCH, TF_NOTOUCH; TR_TICK and TR_SPAWN (code), TR_HITS and TR_TOUCH (words by frame
  - 1, each a list: count, then dx, dy, half w, half h; dx negated when en_face is 1), TR_NF, TR_TLOSS
  (x DAMAGE_X), TR_OLOSS, TR_KNOCK ($596E when $585A >= 0), TR_BOUNCE ($58B6 when $585A <= 0), TR_DEATH,
  TR_HOPX, TR_HOPY (0: no hop), TR_PTS, TR_MX, TR_MY). ty_rp lists the records, ty_maps each map's (type,
  record) pairs: empty in F5a. ty_move is en_move with the record's margins (kept while -M < d <= 256 +
  M, as en_move's 128); ty_hits is en_hits over the record's boxes, shot by shot as shot_hit (weapons 0
  and 1 spent with x_en_snd's event 4, 2 and 3 through with sh_hit's bit for the slot; the weapon is the
  shot's code bits 4-5; the damage $4B70; armoured: weapon 3 alone), then the punch and the touch as
  en_hits'; ty_spawn writes +$18 and +$1B into en_act and en_ticks, then TR_SPAWN.
- **The fixed code** (+104 bytes): ty_has (10 bytes: A kept, HL spent; `inc (hl) / dec (hl)`), tyx (12),
  the stubs, and the sites:
  - en_move and en_hits test `ty_any` first (13 + 4 + 10 T in a map whose bank plays none: test93's
    walk on map 1 made 3,526 ty_has calls in 607 ticks with the plain test, 40 with this one);
  - sp_slot's `scf / ret` is `jp ty_q_x`; en_spawn's hook before the spawn voice; en_death calls ty_dscr
    in dscr3's place; score_add's end `jp ty_pts_x`;
  - RAM3 (+4): x_ai3's end `jp ty_ai_x` (no ty_has: the spawner queues no other type), x_hop's end `jp
    nz,ty_hop_x` with ty_has (the motorcycle's death reaches it);
  - ty_init through far_go (isr.asm: far4_go's tail with A = the bank), from x_game_init after stage_set
    when st_xbank is set: FAR2 +10. mkrom writes FAR6_BANK into maps 2-7's st_xbank (map 1: 0).
- **A fault found on the way (V):** DR_SY (F4, the vertical maps) sat at offset 191, then 197, in the
  draw block, read and written as `(iy+DR_SY)`: the CPU's signed index made it IY - 59. Slot 0's went to
  E6C5h-E6C6h (ty_idx's types $18 and $19 now: map 2's start object $19 would have reached FAR6 with a
  garbage record), slot 1's into slot 0's DR_ROWS and DR_RSRC. DR_SY is now at 25, before DR_ROWS (an
  assembly check keeps it within reach); a scan of every `(ix+d)`/`(iy+d)` of the sources found no other.
- **Lab 93** (LAB=93): $2B through the table in every map (sp_slot's, en_ai's, x_hop's and pts_tab's $2B
  paths not assembled; ai_2b is its tick): the product's records replayed on it, the same logic up to
  known VDP gates in 7 of 8 runs and over every tick on map 3 (HB-F1XDJ), with a replay of map 1 whose
  keys shoot the thug from behind; the margins' boundaries forced in both builds give the same removals.
  Report: build/archive/m2/f5a/a6a7.md.
- **Not exercised yet** (no type uses them; F5's types will): TF_CLASS, TF_ARMOUR, the knock-back, the
  pass-through weapons (sh_hit is cleared where such a shot is made: F5's weapon 2), multi-box lists and
  dx's mirroring, TR_SPAWN. sp_came's en_ywin still removes a new object by en_move's 128 (a type with
  64 goes at its first ty_move instead). obj_step3's "y at least the camera's" is in neither en_hits nor
  ty_hits.

## 5. The spawn record (item 4)

### 5.1 The format

- **Today (V):** tools/spawnlist.py writes 14 of the arcade's 24 bytes (spawnlist.py:48-62): type,
  variant, trigger x, trigger y, x, y (words), +$13, +$17, +$1E, and since the map 1 fidelity step
  (2026-11-14) the first action +$18 in the byte +$20 had (never read, by the arcade either, V
  2026-11-13). en_spawn reads +$13, +$17, +$1E, and +$18 for type $02 (its $E1 replacement). Maps
  2-7's build/rom/spawn<N>.bin must be made again with `tools/spawnlist.py build/arcade/maincpu.bin
  --stage N --inc build/rom/spawn<N>.inc` (their old byte 13 holds +$20: 0, $30, $40 or $50, never
  $Ex, so an old file only lacks the replacements).
- **Grown to 17 bytes:** + the first action (+$18), the delay (+$1A's low byte: spawnlist.py asserts
  the high byte is 0; the lists hold 0-160), the draw list (+$28: 1-5, kept for fidelity; the MSX
  draws every sprite in front of the play field and the +$28 4 types become tiles, so nothing reads
  it yet. In the arcade list 4 is the front: over every sprite, RoboCop included; lists 1, 2, 3 and
  5 are behind RoboCop: 7.3).
- **The places:** spawnlist.py write_inc (SPAWN_LEN 17 in the .inc); mkrom.py's `nrec = size // 14`
  (mkrom.py:275) to SPAWN_LEN with an assert; `sp_rec` (enemies.asm:984-1002) multiplies by 17 (`x
  16 + x 1`: the same size) and **maps the list at 8000h** (`map8`, `ld de,08000h`): then far code
  can run while a record is in hand (ty_queue, ty_spawn), and gnd_probe's map_word, which puts 8000h
  back, keeps the record mapped. No other reader of SPN or S<n> (V grep).
- **ROM:** 3 bytes a record, about 1.5 KB for the seven lists.
- **As built (a6, 2026-11-14):**
  - The 17 bytes: 0 type, 1 variant, 2-9 trigger x, y, x, y (words), 10 +$13, 11 +$17, 12 +$1E, 13
    +$18 (where the map 1 fidelity step put it), 14 +$1A's low byte (+$1B, the delay), 15 +$28, 16
    +$20. The record grew by the delay, the draw list and +$20 again (read by no code, the arcade's
    either: the record holds every field obj_spawn copies, the arcade's bytes 18-23 are 0 in every
    list). spawnlist.py's `pack` refuses a +$1A whose high byte is not 0 (none in the seven lists) and
    a list of more than 255 records (st_sn and sp_idx are bytes).
  - tools/mkrom.py takes a list only with its .inc saying SPAWN_LEN 17 and SPAWN_N x 17 bytes
    (`spawn_records`, map 1's SPN too): a list of the old format is refused by name, since its size
    alone could pass (map 2's 68 x 14 = 56 x 17). The two-atlas test reads the records by SPAWN_LEN.
  - `make rom` makes every map's list (MAPS: one recipe line a map, so tools/labrom.sh writes them into
    its OUTDIR): no list made by hand any more.
  - sp_rec: `x 16 + x 1` at 8000h (`map8`), the same bytes and T-states as the old `x 14` at A000h,
    with an assembly check of SPAWN_LEN. The fixed code's size is unchanged; ROM +954 bytes for maps
    1, 2, 3 and 5 (each list still in one bank: the budget stays 170 of 256).
  - G2 (build/m2/f5a/a6a7/gate_a6): test93's records replayed on a6, maps 1, 2, 3 and 5 on the Expert and
    the HB-F1XDJ: no unmasked byte differs over every tick of the 8 records (9,906 ticks; sh_8, the bank
    at 8000h, among the masked).

### 5.2 The first action and its delay, by type (V)

| Type | +$18 | +$1A | What the arcade does |
|---|---|---|---|
| $01 | $FF (maps 2, 3, 5, 6, 7) | 0-160 | waits +$1B ticks, not drawn (+$29 0) and not hit; then $FE plays $61E2 (frames 13, 14, 15, 16, **5 ticks each**: the table's 4 is counted after the tick that loads the frame; the thug steps out of a dark doorway, shown from the feet up), not hit (+$27 0), facing right; then its variant's script from its start. With S the spawn tick and D the delay: frame 13 from S + 1 (D = 0) or S + D, the script at S + 21 or S + D + 20. Map 2 has **12** such records at five doorways, with delays 0, 32, 64, 96: one comes every 32 ticks at one spot |
| $01 | $E0/$E1 | | (FUN_696E) a walk out at 3 px a tick for 12 ticks into list 4; in no list |
| $02 | $E1 (map 1: 1615 and 1663 at y 359; map 2: 1071, 623; map 5) | 0 | **x replacements (REA today):** +$46 = x; 24 ticks into its death a new $02 at its first place, same variant, palette and fire, energy 1 on every Difficulty (obj_02_again $6A02), with one replacement less |
| $21 | 0 | 16 | map 4's magnet (F7) |
| others | 0 | 0 | |

- F5a's en_spawn hands +$18 and +$1A to ty_spawn for table types only: map 1 runs as today.
- $01's $FF/$FE come with F5 (map 2's first thugs: section 7.5). Until then maps 2-7 play as now.
- **$02's replacements** (V): the arcade's two gunmen up high at 1615 and 1663 come back once each,
  24 ticks after their death. Ported by the map 1 fidelity step (the user's answer of 2026-11-13):
  en_spawn keeps an $E1 record's number, en_damage starts its time (rp_add, rp_tab), rp_tick queues
  the replacement (bit 7: energy 1, none of its own) into the field slots' queue at the death's 25th
  tick, when obj_02_again's new object runs first (MAME build/m2/m1fid/walk/m1n).

### 5.3 The spawner's y window and removal by y (F4b)

The arcade takes a record when its trigger is within [camera x, camera x + 256] and [camera y,
camera y + 256] (its third test, above camera y - 48, cannot fail in any map), in the list's order:
a record never overtakes the one before it. It removes objects by $78EA: 128 px outside the camera
on either axis for most, the thrower $1D 144 px across, the pair $03 and $04 64 px down. F4b ports
both for stage 1's types; ty_move applies the table's margins to the new ones.

### 5.4 Virtual records: children of a boss

A boss's children (map 2's two riders and eight passengers; map 4's riders later) are records
appended to the map's list with trigger x FFFFh: the walk never takes them (the spawner stops at the
first record right of the view), and the boss queues them by index into sp_q as the spawner does.
Their x, y are offsets from the boss; ty_spawn places them from the boss's state. spawnlist.py
`--children` writes them from the arcade's tables ($9F5A for the van: $01 v1 pal 10, $01 v2 pal 8,
$09, $01 v4 pal 12, $09, $1D, $01 v4 pal 12, $01 v2 pal 8; every $01 with gun 2, the $09 with energy
8, the $1D with energy 2; the riders $01 v5 pal 10 from $9FDA: the first with gun 2, the second with
gun 1).

## 6. The VDP movers and the job queue (item 5)

### 6.1 Today (V)

- msx/bikevdp.asm (in FAR, 1,685 bytes at B66Bh-BCFFh; bk_pics 50 bytes) draws one actor, the bike
  in the street slot: per tick its wanted box (picture, facing, the part the page shows, even
  sides); when it changed and `ed_job` is free, a job (steps 48-62, a VDP command a feeder call):
  the union of the old and new boxes from the page into the scratch, the old box's background from
  the cache, the new box's into the cache, the slabs (LMMM, TIMP), the scratch onto the V9938's page
  being built, then onto the page shown (or the V9958's ring, split at its page edge: gren.asm
  gn_copy).
- Its limits on the vertical maps: the slabs live in lines 0-31 of pages 0-1 (ring rows there), its
  box's line is 8 bits from VIEW_Y (bk_box: y - 256 in 34-233), no row test, no seam. In map 2 its
  logic and touch run while it is "not shown" (8.2 item 2).
- **The one shared job:** `ed_job` (ED_PH+6): 16-31 the crates' explosion (boom.asm), 32-47 a
  grenade (gren.asm), 48-62 the bike; ED-209's picture has `ex_job`; the field objects `fo_busy`;
  the crates `cr_jk`. feed_step (scroll.asm:147-208) runs, in order: a column job's tile, the
  crates' cells, a field object's job, `edf` (ed_job, else ex_job), then the scroll's row jobs,
  V9958 columns and V9938 page builds. `pump` (isr.asm:256-296) issues ed_job 32 on and ex_job from
  the tick's long loops.

### 6.2 The generalised mover (FAR5)

1. **The move (no change in behaviour):** bikevdp.asm and bike_tab.inc go to FAR5 verbatim with
   their own copy of gn_copy/gc_go (`vm_copy`, 290 bytes); the three outside callers go through
   fixed stubs that map FAR5 and map FAR back: et_w0's `call bk_tick` (ed209.asm:109), bm_load's
   `call bk_clear` (boom.asm), x_ed_feed's `jp x_bk_feed` (ed209.asm:1349-1354; pump reaches it
   through x_ed_feed and keeps its banks). BK_ANY stays a RAM byte (gren.asm reads it). FAR gains
   1,735 bytes (the room the per-map boss hooks need).
2. **Actors.** An actor is a 28-byte block laid out as BKR (bk_res, bk_set, the drawn box dx..dpx,
   the new box nx..nf, px, the union ux..uh, bk_sl, the any flag, pw) plus 4 bytes: its logic slot,
   its class, its cache origin (line offset within its cache, section 6.4), its want flag. Actor 0's
   block is BKR (F224h, the bike's: checkframe reads it there); actors 1-N in MAPRAM (C1A9h on, maps
   2-7). The job's code addresses the current actor through IX (`vm_cur`), the temporaries BKT stay
   shared (one job at a time). About +15 % code (IX-relative accesses), +6 T an access.
3. **Classes** (FAR5 tables): per class its sets (bank, slab table: per slab VRAM x, y, w, h, first
   row, picture, c0), its pictures (per picture and facing: set, W, H, ax, ay), how it reads its
   picture from its logic block (the bike: frame 1-5 and facing; the taker: frame, facing and the
   bubble flag from the hostage's block, 7.1), its home (6.3). The bike's class is today's bk_pics
   and bike banks.
4. **The tick** (`vm_tick`, from et_w0 as bk_tick is now): for each actor whose logic slot holds its
   class's type, its wanted box (as bk_box, with the rows test of 6.4); a changed box sets its want
   flag. Then, if `ed_job` is free and the scroll has no work to start (6.5), the next actor wanting
   a job from `vm_rr` (round robin) gets it: `vm_cur`, ed_job 48. An actor whose logic slot is free
   ends (steps 60-62: its cache onto the pages) and releases its home.
5. **The job** keeps steps 48-62 and today's order (the new page first, so that a flip in between
   shows the new picture). Its copies go through vm_copy, which splits a rectangle at the V9958
   ring's page edge (x) and at the vertical maps' ring seam (page line 255 to 0): up to four HMMMs.
6. **Overlaps with grenades and the boom** follow ED-209's steps 12-19 (ed209.asm:1337-1342,
   test70): a grenade or the boom drawn where the job's union is goes over the mover's picture, and
   the job runs: the page's strip into the scratch, each such picture's cache over its part, the
   mover's background into its cache, its slabs, each such picture's cache taken again from what is
   under it now and its picture over the scratch, then the copies. A grenade's or the boom's job
   waits while a mover's job is between those steps over its box (as eg_meet). So neither picture
   ever holds the other's pixels as background. (Movers over movers: F7, the same pattern pairwise.)
7. **Room:** FAR5 1,735 (moved) + 350 (vm_copy with the seam) + about 600 (actors, classes, rows,
   trim, overlaps); RAM 32 bytes an actor beyond actor 0.

### 6.3 Homes per map (VRAM, lines of 128 bytes)

The tile cache is page 2, slot s at x 16 (s mod 16), line 512 + 16 (s / 16); held slots get tc_ref 2
(tiles.asm's clock passes them) while an actor lives, as the bike's do now.

| Map | Slabs | Cache | Scratch | Slots held / free |
|---|---|---|---|---|
| 1, 5 (one page) | pages 0-1 lines 0-31 (hidden there: today's) | x 64-143, lines 688-767 (80 x 80) | x 144-255, lines 672-767 (112 x 96) | 67 / 188 (today's) |
| 2 (vertical, has $02) | page 2 lines 624-671 (slot rows 7-9, 6 KB) | x 32-143, lines 672-767 (112 x 96) | x 144-255, lines 672-767 | 132 / 123; since map 2's look also the field caches' 56 (below): 188 / 67 |
| 3, 4, 6, 7 (vertical, no $02) | page 3 lines 768-838 (the field atlas's lines, 8.9 KB: fo_init writes no atlas there) | as map 2 | as map 2 | 84 / 171 |

- Map 2's worst 19 x 15 window of drawn cells holds 124 distinct tiles (V today: build/conv/stage2,
  columns 21-39, rows 0-14: the first hostage pair's place); maps 3 and 5's 90 and 92. With 123
  slots free the clock reloads more tiles there (a miss: a 128-byte upload, about 3 kT): F5's check
  measures the misses a new column and the camera's waits on the V9938.
- The home is the stage descriptor's choice (st_flags bit 0 and whether the map has $02); the bike
  in maps 2 and 4 uses it as the taker does (its sets are at most 2,320 bytes: V today).
- **Map 2's look (2026-11-14) took page 2's slot rows 0-3, columns 0-13 (lines 512-575, x 0-223: 56
  slots, held for the whole map)** for the field caches and scratch (fc_y = FC2_Y 512), because the
  gunman's second atlas (object palette 8) lies in their page 3 place, lines 856-926 (6.8's way 2).
  The bike holds its rows 8-15 as before: with it alive 155 slots held, 100 free (map 2's worst window
  needs 124 distinct tiles). F5's taker home (rows 7-15 here) must be placed with these 56 in mind:
  rows 4-6 are free of both.

### 6.4 Rows: boxes, the seam, field objects (the vertical maps)

On the vertical maps a world y maps to page line (y - 256) & 255 (the ring of 16 map rows, R#23), so
an object's page place never moves with the camera; only which rows the ring holds does (`dr0`,
`dr1`, vscroll_far.asm). The invariants:

1. An actor's cache holds the clean background of exactly its drawn box; the page holds its picture
   there.
2. A box never holds lines of a map row outside [dr0, dr1] nor columns outside the drawn ones.
3. **Before a row job replaces a ring row** (vr_want's next row r takes ring row r & 15, whose map
   row r - 16 or r + 16 may be drawn): every actor whose drawn box meets the departing row is
   trimmed: those lines leave its box and its cache origin moves with it (no VDP work: the departing
   row is at least a row outside the view, and the row job overwrites it). Every field object whose
   rectangle meets it is erased first (a short job: its strips' caches onto the pages in the rows
   that stay) and loses its capture (fo_cap 0); the row job waits for that job (3-4 HMMMs).
4. **When a row enters** (vr_done, vscroll_far.asm:675-708, next to `call dr_jobs`): every actor
   whose wanted box meets the new row wants a job (its box grows into it); every field object whose
   rectangle meets it is marked dirty (fo_row_done, the counterpart of fo_col_done).
5. **fo_where** (field.asm:594-694) tests the rows too: a strip is held by a page only when all its
   rectangle's rows are in [dr0, dr1].
6. A box across page line 255/0 is copied in two parts (vm_copy); the scratch and the caches are
   linear and never wrap.

Map 2's movers stand at y 479 and 735, their feet on page line 223 and their pictures in 160-223: no
seam there (its gunmen up high, y 559-623, have their rectangles in lines 16-143). Other maps cross
it: spawn points at page line 15 (map 3, y 527) and 31 (maps 3, 6 and 7: y 543, 799, 1055, 1311,
1567) put a 48-64-line picture's top above line 0 (V today, from the spawn lists).

### 6.5 The V9938's rule: no job starts while the scroll has work

bk_scroll (bikevdp.asm:209-226) stays the rule for every actor: no job starts while the V9958's ring
lacks a column, nor while the V9938's page build waits to be issued (b_state 1) or runs (b_state 2,
VDP busy). On the vertical maps it adds: no job starts while a row job is pending (`rj_on`). A job
already running keeps the VDP (feed_step runs edf before the scroll's work), so a page build can
wait a job's length (15-50 ms: one or two VBLs of a held tick on the V9938: today's bike lag). On
the vertical maps the V9938's page build copies 240 x 256 (30 KB, about 180 ms of VDP, I); during it
the taker's picture lags; he holds still most of the time while RoboCop shoots at him.

**The rule since F5's b3b (2026-11-15, the main thread's decision): a mover's job inside a page build.**
b3 measured the lag: the bike's picture still up to 335 ms while it rode 48 px (map 1), the taker's up to
670 ms (map 2: each build 370 ms, every ~0.55 s while RoboCop walks), then a jump. The arcade never shows
that. Now, while the V9938's build runs (b_state 2, its copy's bands and then its column's cells), a job
whose picture has stood VM_DUE VBLs (6: 100 ms) starts (bk_scroll sets bp_req and bp_in):
- **The park** (msx/vdp.asm vdp_busy, fixed code): at the end of the band under way, the build's band state
  (last_cmd .. cmd_bh, 19 bytes) goes to bp_sv and cmd_left to 0: the queue is the job's. feed_step and pump
  feed the job, not the column (bp_in), and the job's commands go one after another, the Z80 waiting on
  the VDP (x_bk_feed): the VDP never idles in it, so the build lengthens by the job's VDP time only. Its end
  (bj_next's bp_out) puts the band state back and issues the next band. One job between two bands at most:
  the next waits VM_DUE VBLs after a job's end (vm_tj).
- **What 6.5 protects holds:** the job's copy onto the page being built (bj52, bj60) gives the bands already
  made the new picture, and the bands to come copy it from the page shown after bj53/bj61; nothing writes
  the page being built between the job's two copies. bj52 and bj60 are skipped when the build is parked
  before the rectangle's lines (bp_skip: its bands to come carry it). The column's cells come after the
  job. gn_copy clips a left build's copy to x 16-255 (its new column is at 0-15; it clipped at 240 as for
  a right build, so a picture at the page's right edge stayed old in the page built on map 2's way back).
- **Measured** (lab build/m2/f5/b3b, the gate's m1 and m2 walks, Expert and C-BIOS MSX2; the
  longest still from the tick its object's x or frame first differs): map 2 670/570 -> 286/267 ms, map 1
  335/302 -> 267/285 ms (the game's longest gap between pictures 250-283 ms); every picture after a flip
  whose build held a job exact (48 dumps). The cost is the VDP's: a taker's job takes 35-170 ms of it
  (HMMM about 8-10 us a byte, LMMM 7-15 us a pixel; the bubble's boxes the longest), the build 370 -> 484 ms,
  and while RoboCop walks the V9938 is busy with builds back to back: map 2's ticks/s on the same course
  (30-48 s, the Expert) -15.9 %, map 1's (20-40 s) -3.1 %; the camera's holds as b3's (map 2 1 and 3 holds
  -> 2 and 2). VM_DUE 12 (200 ms) costs -11.4 % and -1.6 % with stills of 351 and 384 ms; a job fed as the
  others (no wait on the VDP) held the camera 24 times on map 2 (b3: 1).

**F5's b4 (2026-11-15): the scroll's rows give way too.** A due job (VM_DUE) that meets a row job pending
(rj_on) leaves a request (vm_rq, vbl_count + 1); vr_want then starts no row job for 6 VBLs, so that the
mover's next tick finds the rows idle and its job runs between two row jobs (the camera's y waits that long:
cya_held). And a one-facing class's set (the taker's turn) loads while the VDP runs a command that keeps off
its slabs' band (bk_bandok: the command's lines, its bands left included, against vm_by + 48), not only when
the VDP is idle.

### 6.6 Tearing

A job's last copy (the union onto the page shown) may straddle the beam: ED-209's (108 x 101, 5.5
KB) can, and nobody has measured it. A mover the size of the taker with the bubble (104 x 88, 4.6
KB) or the van (up to about 170 x 150, I) would show it more often. F5 measures it (a picture in the
shown page holding two job states in one frame); if any, the copy onto the shown page starts at the
VBL and goes in bands the beam never overtakes (robocop2's rule: the split or the VBL starts it,
fb_cq and fb_mayq in robocop2/msx/field.asm), or the van uses page flipping (6.7).

**As built (b6v, stage A): map 2's van on two alternating pages.** From the set-up's end (vf_on, msx/ram.inc) both
display pages show the arena and d_page is the page shown on either VDP (the V9958's R#26 32 x d_page, its d_base the
camera's x). Each van picture is drawn on the hidden page (msx/van.asm): the union of its box there, its box on the
page shown and the new one restored from page 2 (one HMMM), its pieces (LMMM); then, in one feed_step call, the
rectangles other objects left out of that page copied from the page shown, the grenades and item D's projectiles
drawn over its rectangle there with their caches taken again from it (D through x_pv_fix: the rectangle as a write,
page to itself, pv_due bit 5), and the flip (cur_a and nx_a's bit 5, d_page) for the next VBL. Every other VDP
object copies onto both pages (gn_copy's and fo_where's "page being built" is the hidden page), except into the
rectangle the van's job draws (vf_job: msx/pvdp.asm x_vf_hcopy keeps such a copy's rectangle in VF_DL). No van
command writes the page shown: no tear. pv_chk records none of the van's commands (vf_own). On the V9938 item D's job
parks no bands then (msx/pvdp.asm pv_vdp): no page is built, so the bands under way are the van's, and parked they
came back with D's own band height, a band longer than a frame that the HUD split's stop (R#23) restarted for ever.

**b6w (2026-11-17): every picture of the fight exact.** b6v's open class (D's shots missing on the page shown after
a flip, about 4 % of the fight's pictures) and three more faults the dense checks met:
- x_pv_fix (msx/pvdp.asm pxb_w) drew no write repair's picture since cf2f: the column check's "or a" cleared the
  carry that its "ret nc" read (the check runs only for the V9938's page being built), so every repair took the
  box's background into its cache and left the projectile off the page. The van's last step relies on it for D's
  projectiles over its rectangle: they were missing until D's next job.
- A write repair takes every box's cache before it draws any picture (two passes, as D's own job orders them): one
  box's cache took another's picture where they meet (a bullet's over his shot: a stale strip after D's next move).
- vf_sync's part (msx/van.asm vs_part) read B after vdp_wait, which loses it: the part went out at x 0 and 256 wide,
  the page shown's whole lines over the van's rectangle, D's shots there into the caches.
- A command not cut into bands leaves no band height of an earlier one (msx/vdp.asm band_cut, pvdp.asm pv_iss): the
  VBL's band_grow cut D's own copies by it when the V9938's split stopped them, their rest issued after the beam.

**b6w: the game's ticks in the fight.** D's job parks the van's bands as it parks a page build's (pv_vdp): b6v let
it wait for the van's whole command (the restore's 13 bands), the Z80 idle meanwhile. A parked van command is never
recorded for a repair when its bands come back (pv_rest): cmd_own (msx/ram.inc, the byte between last_cmd and
cmd_left, so parked with them) is vdp_cmd_go's copy of vf_own. Recorded, the repair took the restore's clean
background into the caches of the boxes on the page shown: holes in the van after D's next move. b6v's Expert hang
with the park did not come back (four dense runs of the fight; item 1's band height fix is one of the differences).

**b6w: the van's speed (stage B, part).** On the V9938 the van's commands go in bands (band_cut, about 3 ms each
for its LMMM pieces) and each band waits for the next poll of the VDP (feed_step, pump, any vdp_wait): of the Expert's
waits between the van's commands, about 79 ms a picture fell between bands, 56 ms across the HUD split's stop to the
VBL's cmd_kick (R#23 changes there: no command may run), 15 ms before a new piece, 8 ms before the last step. While
vf_on the VBL's band_grow grows LMMx bands too (two bands, an HMMx band's time): the Expert 3.69 pictures a second
(period 271 ms; b6w item 2's 3.49, b6v's 3.21). Growing by three bands stalled one lab run (a band longer than the
VBL-to-split window, stopped for ever): not kept. The V9958 has no bands (5.0 a second). 5.5 a second on the Expert
needs the polls between bands or fewer pixels (the body's opaque core, 116 x 68 px at x 26-141 of its 160 x 80, by
HMMM, with its odd-x copy): open.

### 6.7 Map 2's VDP objects

**The hostage taker $03** (a mover, class "taker", in the street slot):
- His pictures one facing, 1:1: frames 1 (= 2 = 4), 3, 5, 6, 7 (the live set, 4,352 bytes of slabs)
  and the HELP bubble (768; drawn in his box while her +$38 is set and +$43 < 14: it never mirrors),
  frames 8 and 9 (the death set, 1,264) loaded over the live set at his death. Frames 48 x 64 or 64
  x 48 at anchor (15, 63) or (15, 47); the bubble 48 x 32 at (55, 87) from her place, which is his
  while she is held: his box with the bubble is up to 104 x 88 (V today).
- Home: map 2's (6.3); in maps 3 and 4 the atlas lines.
- His facing changes only at action 1's start (walk in, toward RoboCop): a mirrored reload of 5,120
  bytes in 5 ticks at 1 KB a tick, the picture shown meanwhile as it was (ED-209's rule); he stands
  in that time (I: 0.17 s).
- A job: about 15-25 ms of VDP without the bubble, 30-50 ms with it (I); the bubble's blink asks two
  jobs every 16 ticks.

**The van $0C** (map 2's boss, FAR7, on ED-209's pattern, not a mover):
- Its parts at 100 % (V today: 4-bpp slabs): body 5,472, wheels 1 KB (one wheel's two frames, drawn
  twice 118 px apart), the window gunman 592, the muzzle flash 128, the door 1,216, the smoke about
  3 KB (one cloud's four frames, drawn three times): about 11.4 KB.
- At the boss point the camera holds still on both axes (I from the code: cam_y is at the map's last
  y, 512, and RoboCop's anchor stays within L 32 and L' 192 on map 2's floors at x >= 1280). So, as
  for ED-209: its cells in the half of the ring the view does not show (the V9958's page 1; the
  V9938's page not shown), its cache and scratch in page 2, which the tile cache gives up then. That
  fits at 100 %: cells 11.4 of about 26 KB, cache and scratch about 12.7 KB each in page 2's 32 (I).
- Page flipping against tearing would need that hidden half as the second picture: then the cells,
  the cache and the scratch all go into page 2 (about 36 KB at 100 %: over; about 23 KB at 80 %:
  fits). The van's scale is the user's call (question 6); the choice between them waits for F5's
  tearing measure.
- The van's load waits for the street actor's home to be released (a bike may still ride at x
  1215-1311 when the boss point comes): page 2 is the tile cache until then.

### 6.8 VRAM per map, the whole picture

| Lines | Maps 1, 5 | Map 2 | Maps 3, 4, 6, 7 |
|---|---|---|---|
| 0-511 (pages 0-1) | display; 0-31 the bike's slabs; 234-245 the HUD strip | display rings (all lines) | display rings |
| 512-767 (page 2) | tile cache; bike: 67 held; ED-209 at the end | tile cache; the street actor's home 132 held; the van at the end | tile cache; 84 held; bosses at the end |
| 768-838 | the field atlas ($02) | the field atlas ($02, palette 10; see below) | the street actors' slabs |
| 839-863 | 840-855 grenades | the same | the same |
| 864-927 | field caches 5 x 36 + scratch; x 216-255 free | the same | the same |
| 928-959 | the boom; the grenades' scratch | the same | the same |
| 960-1007 | the sprite tables | the same | the same |
| 1008-1023 | free | 1012-1023 the HUD strip | the same as map 2 |

**An open conflict for F4c and F5 (map 2), solved by map 2's look (2026-11-14) with way (2):** the
second atlas at lines 856-926, the field caches in page 2's slot rows 0-3 (6.3), fo_frame reading a
palette-8 object's frames 88 lines lower (msx/fojob.asm fo_atl). Under option A map 2's six $02 come
in two palettes (10 at 335 and 1455; 8 at 1071-1311). The atlas holds one palette with both facings in
71 lines, and page 3 has no second 71 lines. The ways: (1) palette 10's atlas for all six (the four gang-8 gunmen
in the other gang's clothes: a look the user decides); (2) the second atlas in page 3's 856-927 with
the field caches moved into held tile-cache slots (54) while a field object lives: 186 slots held
with a taker alive, 69 free against 124 needed in map 2's worst window: measure the scroll first;
(3) the atlas reloaded by palette when the gunmen alive change gang (fragile: 1311 and 1455 can be
on screen together). Recommended: measure (2)'s misses; if the V9938's camera waits stay as today's,
take it, else ask the user about (1).

### 6.8a Map 2's VRAM plan, to its end (b4f, 2026-11-16)

Every picture, cache, scratch and table map 2 holds, today and by its end, so that no step takes another's room.
Lines of 128 bytes (page 2 = 512-767, page 3 = 768-1023), x in pixels. The tile cache's slot s is at x 16 (s mod 16),
line 512 + 16 (s / 16) (6.3); a held slot has tc_ref 2.

**Page 2, the tile cache** (pages 0-1 stay the display rings):

| Place | Today | By map 2's end |
|---|---|---|
| rows 0-3, cols 0-13 (x 0-223, 512-575) | the field caches 5 x 36 and their scratch (FC2_Y), held the whole map: 56 | the same |
| rows 0-3, cols 14-15 | tiles: 8 | tiles |
| rows 4-5 (576-607) | tiles: 32 | tiles; from the boss point, b6's if the van needs more than the street actor's home |
| row 6 (608-623) | tiles: 16 | **the HUD strip** (608-619; 620-623 spare), held the whole map, from the second table's stage 3 |
| rows 7-9 (624-671) | the street actor's slabs (the taker; the bike's band is rows 8-9, BK_BY 640), held while it lives: 48 | the same; b6: the van's |
| rows 10-15, cols 0-1 (x 0-31, 672-767) | tiles: 12 | **the drum's picture (672-711) and cache (712-751)** while it flies: 10 held; 752-767 tiles |
| rows 10-15, cols 2-8 (x 32-143) | the street actor's cache (the bike's: x 64-143 of 688-767): 42 | the same; b6: the van's |
| rows 10-15, cols 9-15 (x 144-255) | the street actor's scratch (the bike's BK_SX/BK_SY): 42 | the same; **the drum's scratch** is its x 144-191 of 672-717 (9 slots), held by the drum while it flies when no actor holds them (one ed_job at a time: the two jobs never run together) |

Free tile slots (of 255): today 67 with a street actor alive, 199 without; by the end 51 and 183, and while the drum
flies 41 (an actor alive) or 164.

**Page 3:**

| Lines | Today | By map 2's end |
|---|---|---|
| 768-838 | the field atlas (palette 10); in its frames' gaps D's pictures (x 146-161 of 808-839, x 184-247 of 800-806), D's caches 0-1 (x 236-253 of 768-799) and D's scratch (x 164-255 of 808-839) | the same |
| 839-855 | the grenades: 4 pictures (mask and colours) at x 0-127, two caches at x 128-163; D's pictures at x 164-227 of 840-853 | the same |
| 856-926 | the second atlas (palette 8; its frames reach x 235 to line 887, x 183 to 895, x 123 after: V, field8.npz's table); D's caches 2-3 (x 236-253 of 856-887), 4-7 (x 216-251 of 888-919), 8 (x 146-163 of 896-911) | **weapon 2's pictures for D** (item 2): x 164-179 of 896-926 (up, both sprites), x 180-195 (up-right's, across right's first), x 196-211 (up-left's, across right's second), x 146-161 of 912-925 (across left's) |
| 927 | free | free |
| 928-959 | the explosion (its 6 pictures x 0-167, its cache x 168-195, its scratch x 196-223, of 928-958: BM_W 28, BM_H 31; maps 2-7's red set the same places); the grenades' scratch x 224-255 (32 x 32) | the same |
| 960-975, 992-1007 | the patterns of sets 1 and 0 | the same |
| 976-983, 984-991 | sets 1 and 0's table A (colours 4 lines, attributes 1; 981-983 and 989-991 spare) | the same |
| 1008-1011 | free | **set 0's table B** (colours at 1F800h) |
| 1012-1023 | the HUD strip (HUD_Y3) | 1012 set 0's B attributes (1FA00h), 1013-1015 spare, **1016-1023 set 1's table B** (1FC00h, attributes 1FE00h), 1021-1023 spare: the layout of maps 1 and 5 since cf4b |

**Maps 3, 4, 6 and 7** (vertical, no $02) differ: page 3's 768-838 hold the street actors' slabs (6.3); the field caches'
lines 864-927 are unused (no field object), so weapon 2's pictures take map 2's places there (x 146-211 of 896-926) and
x 0-215 of 864-895, x 0-145 of 896-927 and the 1 KB block 920-927's x 212-255 stay free; no second atlas; the HUD strip
goes to the same page-2 row 6 (their caches hold 84, 171 free). **Maps 1 and 5:** unchanged. Map 1 never has weapon 2
(its crates give weapon 1: msx/crates.asm); map 5 gets weapon 2's pictures at its step (and a palette remap, b4e.md 1).
cf4b's spare lines 1013-1015 and 1021-1023 (and the A blocks' 981-983, 989-991) are bands of 3 lines: no weapon 2
picture fits one (7 to 16 rows, each drawn by one LMMM), so map 5's place is chosen at its step.

**The choices, by measurement** (V; build/m2/f5/b4f/lab/tcwin.py on build/conv/m27/stage2.map, 19 x 15-cell windows as 6.3's):
- **Set 1's table B (the second table's stage 3):** page 3 has no 5 free whole lines in a 1 KB block on map 2 (the
  atlases, the grenades, the explosion and the tables fill it). The HUD strip moves to row 6: 16 slots held, page
  3's 1008-1023 then the same on every map (swfar's B addresses constant). Moving set 1's patterns (R#6) costs the
  same 16 slots and changes every set-1 pattern writer; the strip changes the split's R#2/R#23 values and HUD_Y3's
  users. The cost: the windows holding drum 2 (848, 455) need up to 122 distinct tiles, the first pair's 118, the
  second pair's and drum 5's 95, the bike's 71, the boss point's 61; free slots with an actor alive go 67 -> 51
  (already short of 95-122 today: misses, a 128-byte upload each). Stage 3 measures the camera's waits with it.
- **The drum's flight (SO-05):** picture 32 x 40, cache 32 x 40, scratch 44 x 46 (12 px across and 6 up a tick).
  - (b) the explosion's cache and scratch (56 x 31) cannot hold a 44 x 46 union;
  - (c) a vertical half (16 x 40) moved makes a 28 x 46 union, over the grenades' 32 x 32 scratch; quarters fit,
    but as separate jobs the V9958's one page would show a torn drum for a frame;
  - (a) the mover's actor 0 is the street slot's object, and the second taker (1087, 735) stands 33 px from drum 5
    (1120, 711): an actor 1 is not built (6.9).
  - **Chosen:** the drum's own job with (a)'s home (the table above), in the VDP jobs' order as the grenade's (ed_job,
    6.5's rule, under every sprite and every other VDP object: their pictures put back over it as 6.2 item 6).
- **As built (b4h):** the picture is the arcade's 32 x 47 (cells $AA8-$AAD from x - 15, y - 23): picture x 0-31 of
  672-718 and cache x 0-31 of 719-765 (the 12 slots of rows 10-15, columns 0-1, held from the punch to its picture's
  end), its boxes pixel-exact (the cache's copies LMMM), the scratch the street actor's whole 112 x 96 (its 42 slots
  held by the drum while no actor holds them); $F's picture takes the same place, loaded mirrored at its punch.
- **Weapon 2's pictures for D:** 10 pictures of 7-16 rows (107 rows of 16 px); map 2's only free page-3 rest that
  holds them is x 146-211 of 896-926 (52 x 31 and 18 x 15), packed exactly.
- **b5's rubble and railings in front of RoboCop (SC-01/02):** no VRAM place: a VDP picture lies behind every
  sprite, so pixels in front of his boots are sprites (or his patterns masked), in the pattern tables (I).
  **As built (b5):** the 13 pieces drawn into map 2's tiles (tools/levelprops.py, +26 tiles), RoboCop's and both
  draw blocks' sprite patterns masked where a piece is opaque (msx/pieces.asm in the new FAR7, 140 bytes of MAPRAM
  at CB74h-CBFFh): no VRAM place, no sprite on any line.
- **b6's van and boss:** from the boss point (camera x 1280, the scroll locked: the view's 61 tiles stay on the
  pages) the street actor's home (132 slots) and rows 4-5 (32); the drum is gone by then (I: b6 measures its
  pictures).
- **As built (b6v, the two pages):** the band's background is built from the tile cache into the hidden page as
  before, then (no street actor holding its home, no drum in flight) copied to page 2's x 32-215 of 624-727; once it
  is there the tile cache is no longer used, so every piece goes into page 2 around it (tools/msxvan.py PLACES: the
  body x 0-159 of 576-623 and 728-759, the gunman's frames x 160-255 of 576-607, the flash x 160-175 of 608-623, the
  wheels x 160-255 of 728-759 and x 216-247 of 624-655, the smoke x 216-247 of 656-719 and x 0-31 of 624-687, the
  door x 224-255 of 512-575 and x 0-31 of 688-727), the field caches (x 0-223 of 512-575) untouched. Free in page 2
  for b6g's riders, in pieces: x 176-255 of 608-623, x 0-255 of 760-767, x 248-255 of 624-719, x 216-255 of 720-727,
  x 16-31 of 712-727 (about 2.3 KB); the display pages' unseen lines 0-33 and 234-255 (7 KB each) are free but shown
  if R#23 ever moved there.
- **As built (b6p, the movers kept out of page 2 from the copy on):** the copy into page 2 (step 21) is where page 2's
  street actor's home and the tile cache's RAM become the van's, so vn_init's crew rule (no mover starts) holds from
  there for the movers (msx/van.asm vq_mover): step 21 waits while the street slot holds a mover's type (msx/bike_ram.inc
  VM_TY0, VM_TY1: vm_ctab's motorcycle and taker) as it waits for one holding its home, and drops the movers' records
  still waiting in the street's queue (the others kept in their order; the map's list has ended at the boss point).
  The user's session of test109 (2026-11-18): the last motorcycle (record 67), queued behind a thug at T, came 0.2 s
  after the copy and drew its sets, scratch and cache over the van's background and pieces; every later picture of
  the van restored its box from them (build/archive/m2/f5/b6p.md).

### 6.9 As built (a8, 2026-11-14)

msx/bikevdp.asm (FAR5) is the generalised mover; build/archive/m2/f5a/a8a9.md has the checks.
- **Actor 0** is the street slot's object when its type has a class. BKR stays its block (checkframe
  reads it at F224h) and the job's code keeps its absolute addresses: map 1's commands are the ones
  test93 issued. Its other state is RAM at BUD+97..BUD+127 (msx/ram.inc vm_cls .. vm_rdr): the class,
  the cache's origin (vm_org), the picture's lines above the box drawn and the new box (vm_dvt,
  vm_nvt), the class's sets' first bank, pictures' table and reader (vm_bk, vm_pics, vm_rdr: copied at
  the actor's start, so a job reads them as the bike's code read bk_b and bk_pics), the home (its
  cache's x, line, widest and highest box and its slabs' first line), and the job's temporaries
  (vm_copy's part, the over pass's object and phase, an end through the scratch, the over-object's box
  and the part it shares with the union). (As committed with a8 a home pointer stood in for vm_bk; a9's
  gate run trimmed the job's per-command work, below.)
- **Actors 1-N are not built.** No type of map 2 needs one (the taker is the street slot's), and map
  2's page 2 has no room for a second home (the field caches' 56 slots and the street actor's). When
  a later map needs one (F7), its block is parked in MAPRAM and swapped with BKR's at the round robin,
  with no job running; the job's code stays as it is.
- **Classes** (vm_ctab): the type, the pictures' table, the RAM byte of the sets' first bank, the
  picture reader (the bike's bk_frame), the homes (the maps of one page', the vertical maps'). A
  new actor takes its class's home (vm_home) and loads its set again (bk_set FFh): a second bike on
  a vertical map used to keep the first one's bk_set although its band's tile slots had been freed in
  between (the tiles could overwrite the band: a latent fault, found by reading).
- **Homes:** a record of the cache's x, line, widest and highest box, the slabs' first VRAM line and
  three rectangles of tile slots held (bk_slots). The bike keeps today's places on every map (its sets
  fit the 80 x 80 cache and the 32-line band); 6.3's map 2 home (132 slots) is the taker's, for b2.
- **The rows test** (bk_box, the vertical maps): the picture cut to dr0-dr1, the box's top at the
  rows' first line when the picture starts above them (vm_nvt lines cut), its height to the rows' end.
  The union is taken from the rows' first page line (vm_ybase), so page lines that go round at the seam
  compare right; on the maps of one page it is 0 and the union is test93's. The slabs are cut to the
  box's rows (bj51: s' = max(first row, vt), to min(first row + height, vt + box height)).
- **The trim** (msx/vscroll_far.asm vm_trim, FAR2, at vrw_go before rj_on): the ring row the new row
  takes leaves the box drawn, at its top (its cache's origin moves on: vm_org) or bottom; a box wholly
  there is no longer drawn. **vr_done's marks** need no code: the tick takes the wanted box every tick
  and a box that can grow into the new row differs from the box drawn, so a job comes.
- **6.5:** bk_scroll also waits while rj_on is set on the vertical maps.
- **vm_copy** splits a copy at the ring's seam (the lines to 255, then from line 0, the scratch's or
  the cache's side that many lines on), each part split again at the V9958's page edge by gn_copy.
- **Over-objects** (the grenades' two slots, the crates' explosion): step 55 puts each one's cache's
  part over the scratch where it meets the union (after the strips of step 48, before 49), step 56
  takes its cache's part again from the scratch after the slabs, then its picture (the grenade's mask
  AND and colours TIMP, the explosion's TIMP), before the copies of 52-53. An end with one over the box
  goes through the scratch (vm_ej: 49, 56, 52, 53, none drawn); else 60-61 as before. Their own jobs
  share ed_job, so none runs between these steps.
- **checkframe:** the box's map line from dr0 (box_line), its picture cut by vm_dvt, the explosion and
  the grenades pasted over it.
- **Size:** FAR5 4,989 -> 6,148 bytes (+1,159; 2,044 free); FAR2 +105 (vm_trim); fixed code and RAM3
  unchanged.
- **Trimmed with a9** (the HB-F1XDJ's map 1 ran +0.86 % on the same course): the maps of one page draw
  the slabs with the code before a8 (bj51: no cut there); steps 55-56 pass at once when no grenade or
  explosion is drawn (vm_oany); bk_seta, bk_pic and vm_frame read vm_bk, vm_pics and vm_rdr; the home
  record is found again (vm_hrec) only to hold or free its slots, while vm_cls still names its class
  (bkt_free frees first: a home found with vm_cls 0 walked 256 table entries and stalled the game up to
  3 s, seen in the gate before the fix). A job's commands are test93's on map 1: the Expert's replay
  issues the same commands at the same times, the same logic over all 1,389 ticks.

### 6.10 As built (a9, 2026-11-14)

msx/fojob.asm (FAR5), msx/vscroll_far.asm (FAR2); build/archive/m2/f5a/a8a9.md has the checks.
- **The rows test, once a job's start.** On the vertical maps (fo_feed tests st_flags once; the other
  maps take the path before a9, so map 1 and map 5 issue the same commands) an object's job starts only
  while all its rectangle's rows are in dr0-dr1 and none is the row a row job is about to take
  (fo_rowsc, ff_vfeed). The rows come from its field slot's y as fo_arrive takes them (y - FO_DY - 256;
  checkframe's fo_line reads the same). dr0-dr1 change only at a row job's end, no row job starts while
  an object's job runs, and no object's job starts while a row job is pending (rj_on), so one test a job
  holds for all its strips: fo_where stays the columns' test (the crates call it too). An object that
  may not be drawn gets no job: with nothing captured its picture is the wanted one, as a job with no
  strip held made it (fo_free's test; it also clears the bytes the shutter's fx_cmd and fx_addr leave in
  fo_pic, below); with captures kept it stays off.
- **The erase before a row job** (fo_depart at vrw_go): the map row that the new row's ring row holds
  (r - 16 below dr1, r + 16 above dr0, when drawn) is about to leave the pages; each object drawn there
  (a picture and captures) is erased first, while that row is still drawn, by a job of picture 0 (its
  cache into the scratch, the others' frames over it, the copies onto the pages where its strips are
  held: steps 2-5 of an object's job, none when none of its strips is on a page). The row job waits
  (vr_want returns no row) and x_vrows lets the V9958's columns run meanwhile; fo_dep keeps the row's
  objects from being drawn again before it. After the erase the object keeps its captures (the map's
  background: valid when its rows come back) and is dirty.
- **fo_rdone** (vr_done, the counterpart of fo_col_done): each object meeting the new row, with a
  picture wanted or drawn, is dirty.
- **RAM:** fo_ers, fo_ej, fo_dep at BUD+121..123 (masked with the mover's by @an_row+1..b_w0-1).
- **Size:** FAR5 +416 with the mover's trim (6,564; 1,628 free), FAR2 +228 (7,248), fixed code
  unchanged (16,080; cheat 16,104).
- **Seen, not changed:** fx_cmd (E9D0h, 15 bytes) and fx_addr (E9E0h, 3 bytes), msx/far2.asm's shutter
  and texts, lie on fo_mx..fo_dy (the comment in msx/ram.inc says the variables end at E9CDh): the
  round's shutter leaves D0h in fo_pic[2] and B4h in fo_pic[4] after fo_init. Free slots only, and a
  job (or a9's no-job rule) clears them; a gunman's slot taken during a shutter would lose its bytes.
- **What it leaves:** an object partly in the view with a rectangle row outside dr0-dr1 is not drawn
  (6.4 item 5): the visible part of a 64-line gunman up to about 48 lines from the view's edge can be
  missing until the camera brings that row in. On map 2 the camera's y moves at the drop (x about 994)
  and the gunmen there come after it, with the camera at 512 and their rows drawn; the first one (record
  5, map lines 80-143) would be cut with the camera's y in 334-365, which play does not take while he is
  in view. Maps 3, 4, 6 and 7 may show it. Drawing objects by rows (captures by strip and row) would
  remove it.


## 7. Map 2's types (item 6)

### 7.1 The hostage pair $03 + $04, with robocop2's rule

- **robocop2's way (V robocop2/msx/objects.asm:156-186, level2.asm:74-76):** the cap counts the
  object slots whose type is an enemy; `lv_noten` (a level's routine) says which types are not (45,
  the hostage); a hostage is drawn by the VDP into the play field. Here the cap is the slots
  themselves (no counter), so the hostage gets a slot of her own: **H**, outside the street, up-high
  and field slots.
- **The slot H:** `H_BLK` (41 bytes at C180h, maps 2-7), index 7 in `sl_tab` (enemies.asm:111-114 +2
  bytes; mkrom's check `SL_TABN = 2 + FO_N` becomes `3 + FO_N`, mkrom.py:587); `h_on` (E6EDh) says
  it is live. She has no queue: the spawner meets her record right after her taker's (records 3/4
  and 42/43 in map 2, one trigger) and keeps its index in `h_rec` instead of queueing it (ty_queue's
  carry); when sp_turn spawns a $03 into slot 0 with h_rec set, the H step spawns her in the same
  tick (en_spawn into the working block, then into H_BLK); a $03 dropped from the queue (256 px of
  camera) drops h_rec. This is obj_spawn's pairing ($FF9838, +$26: V) with one pair at a time, which
  the street slot already implies.
- **Drawing (no new pattern slots, no new draw block):** all 64 pattern slots are taken (V). While
  the street slot's enemy is VDP-drawn (the taker: en_hid every tick, so its en_prep leaves DR_ON
  0), she draws through the street slot's draw block and pattern slots 20-31. In en_update
  (enemies.asm:43-50) right after slot 0's `sl_out`: `ld a,(h_on) / or a / call nz,H_STEP` (fixed
  +7; H_STEP in the MAPRAM overlay: cur_slot 7, sl_in, en_step, en_prep into db_blk when its DR_ON
  is 0, e_m0, `db_own0` = H_BLK, sl_out, cur_slot 0 again; about 45 bytes). Her pairs then come
  first in e_tl, as cut_hold wants the street slot's (e_m0). `db_ptr` (enemies.asm:143-149) maps
  every slot but 1 to db_blk (+2); `bsc_ax` (budget.asm:110-129) and x_en_room take slot 0's logic
  block from `db_own0` (sl_blk unless H drew: same sizes); checkframe reads db_own0 too.
- **The street rule:** sp_turn (enemies.asm:880) gives slot 0 to no new enemy while h_on (she runs
  off at 5 px a tick: 48 ticks in the arcade's run, up to 58 across the whole view, after her
  taker's death, which itself takes 44 ticks). So she never needs slot 0's sprites while a sprite
  enemy holds them.
- **Her look:** EN2's $04 in palettes 9 and 10 (map 2), 12 (map 3), 8 (map 4); 1-2 columns, at most
  7 sprites a line with RoboCop's 5; frame 7 (32 x 64) at 8 boxes (I: within the street slot's 12).
  Sprites are drawn over the play field, as the arcade draws her over him; the arcade draws RoboCop
  over both, and the HELP bubble (48 x 32, from 55 to 8 px left of her x and 87 to 56 px above her
  feet, 14 ticks on and 2 off) over every sprite. Her hit flash is frame 7 (arms up) in the flash's
  greens for 2 ticks.
- **$03's logic** (FAR6, about 0.5 KB; types_map2 1(a), V): the script $832A by +$2E (en_scr): (1,
  FF) walk in at 1.5 px a tick toward RoboCop's side, frames 1-3 every 4 ticks, until within 88 px
  or a wall, sound $4D once when first in view (camera + 8 < x <= camera + 248), then +$38 counts to
  26 (a tick at a time, only in a walk-in and while he is 88 px or more away; cleared at each
  walk-in); three times (4, 4) expose (frame 5), (3, 2) fire (a type +$1E projectile through
  en_muzzle and eb_fire: needs F4b's eb_fire window; from 46 px ahead and 47 up, or 32 ahead when
  hidden), (5, 12) recoil (frame + 2): **he is shootable (class 7) from the first expose to the
  third recoil's end, 63 ticks in a row**; (7, FF) back off at 3 px a tick (no turn; 36 px in 12
  ticks), (2, 4) hide (frame 4), (3, 2), (5, 12), (8, FF) walk away, (6, 0) again: the next expose
  159 ticks after the first when RoboCop stands still. Within 80 px of him, hide and expose end at
  once and skip two pairs. Once his hostage is gone he is shootable for good (+$3A, hit class 7).
  Not shootable otherwise (class 4). His touch counts only while he is exposed: RoboCop -3 and
  knocked back 8, he -1 and bounces at 8.0, with no fixed pause between two touches (4.4).
- **$04's logic** (FAR6, about 0.35 KB + the glue 0.2): held: she copies his x, y and speeds every
  tick (slot 0's block, already stepped this tick: she is one step ahead of him in the way he
  moves); frames 6, 5 every 16 ticks (6 first), never mirrored; +$43 counts 0-15 (the bubble's
  blink, shown below 14); while he is exposed (his class bit 0) the bubble flag is set and she is
  not shootable; else, once his +$38 >= 25, she is (class 3): with RoboCop where the camera leaves
  him the count stops at 17 and she cannot be shot at all in that pass. Released when slot 0 no
  longer holds a live $03: sound $4F, RoboCop's energy + 6 (at most ENERGY: $3244), score code $41
  (1,000), vx 5.0 toward RoboCop's side, frames 1-3 every 2 ticks, gone outside [camera - 16, camera
  + 272) on either axis. **A shot hostage (V 2026-11-13):** every hit on her costs RoboCop 3
  energy; her death (4 damage): the sound $47 (x_en_snd already plays it for type 4), 1,000 points
  off the score, the scenery shaken 4 px up and down for 30 ticks, RoboCop held 49 ticks in his
  state 2 (frame $20), her death script, 0 points. Her touch (while class 3) costs him 4. The port
  has no state 2, no shake and no score subtraction yet. h_on follows H_BLK's en_on (H_STEP clears
  it), so a dying hostage that x_en_room makes give way also ends the slot.
- en_update sets `db_own0` = sl_blk at its start (fixed +6), so map 1 runs as today.
- **ROM and code:** the taker's slabs 6.4 KB (0.8 bank); her sprites about 2.5 KB a palette (0.6
  bank for map 2's two); FAR6 about 1.05 KB; overlay 45 bytes; fixed about +16.

- **As built (b2, 2026-11-15; build/archive/m2/f5/b2.md):** as above, with these choices: the hostage is
  spawned by h_step once the street slot holds her live taker (h_rec: her record + 1, kept by ty_queue), the
  same tick he comes; db_own0 is written every tick (sl_blk, or H_BLK when she drew), masked by address; the
  taker's picture is msx/bikevdp.asm's class $03 (one facing stored, left; a table per facing in each set's
  bank: the frames' slabs loaded mirrored for the other facing, the bubble's plain; the bubble's four
  composites with frames 1, 3, 5, 7 are pictures 10, 12, 14, 16; his home 6.3's map 2 one; his sets 5 slabs a
  tick); her death's effects run from score_add's hook (x_ty_pts: ho_died); the shake alternates per picture
  (R#23 and every sprite row by +-4, so the sprites stay still), counted per tick by FAR's x_ed_tick;
  RoboCop's state 2 in FAR4 (msx/cold_far.asm). Not done: the taker's hit flash on his VDP picture.
- **As built (b4d, 2026-11-15): RoboCop's head-down pose** (the user's yes): maps 2-7's whole-body slot $20 holds
  his standing legs $0A with the torso $20 (tools/msxsprites.py BODY_M27; stage 1's slot frozen); x_st_two
  shows it where spr_hb is maps 2-7's head, and leaves the hit's flash to run out as player_st2 does.

### 7.2 $09, the chainsaw thug (sprites at 75 %)

- EN2's `09:12*0.75`, stored in the facing MAME shows most (every frame within 3 a line and 10 boxes
  at 75 %: types_map2 2(d)); 19 frames, about 1-1.5 banks one facing. The street slot.
- Logic (FAR6, about 0.7 KB; types_map2 2(a), V): eight states by +$38 (ty_x): init (facing him,
  direction 4 or 12 of the 16 in $11322), walk in at 3 px a tick to 16 <= |x - camera| < 240, 10
  ticks still, the leap (vy -18, 5.44 px a tick across; from the first tick that begins 80 px up:
  hit class 3 and its own gravity, 1 a tick to 7, added before the move: the rise is 18, 17, 16, 15,
  14, 12, 11 ... 1, 0: **peak 158 px, 43 ticks in the air**, the table in MAP2_TRUTH.md 6.2), walk
  to him (3 px a tick, in the direction taken at landing) until 38 <= |dx| < 42 and |dy| < 56, the
  attack (frames 11, 12, 9, 10, 9, 10, 9, 10, 11, 12, 14, 13, 14, 13, 14, 13 every 2 ticks, sound
  $13 on both ticks of each frame 11, two loops: 63 or 64 ticks, always facing him), walk away
  **backwards, still facing him**, to 8 px inside the view's edge, 10 ticks still, then a leap
  again; dying stopped. State 0 sets frame 1.
- Touch: he takes 8 of RoboCop's energy and **loses nothing himself** (obj_step5 skips type $09), no
  bounce and no knock-back; three touches an attack if RoboCop stands still. Boxes by frame (the
  saw's reach). Energy 8 on the factory's Normal, 4 on Easy (section 10); 600 points; the hop
  3.0/-10.0; a hit only flashes him 2 ticks: no stun.
- In the arcade two can be on screen; with the street cap they come one at a time.
- **As built (b3b, 2026-11-15):** msx/far6.asm sw_tick and tr_09 (map 2's third record). EN2's `09*0.75`:
  his pieces carry palette 11 whatever the object's +$13 (one entry for any), stored facing right, 19
  pictures of at most 10 sprites and 3 a line. m27.TYPE_NEVER keeps the dark olive 221 off his lines (a
  line mixing his grey saw and his brown arm took it as their mean). Sound $13 in msxsfx's MAP2_CMDS (0.77
  s, SCC volume 3: the arcade's level by the effects' rule). TF_OWNY (a type bank flag): from the first
  tick 80 px above the take-off his tick's gravity, obj_after's probes off (x_ty_move adds vy alone); the
  wall probe at the new y, so that landing his x stays as MAME's (233.8 px a leap); a wall keeps the x's
  fraction too; a touch in the air flips his way every tick (en_ph bit 0). His fields: en_act the state,
  en_fire +$1C, en_anim +$3B, en_ticks +$3E, en_ph +$3D/+$3C, en_svf his way, en_svx the take-off's y,
  en_scr bit 0 the high part. The death's poses as MAME's runs (frame 18 for 16 ticks: gone 55 ticks after
  the kill; CS-10's "17" counts the tick it goes).
- **As built (b4d, 2026-11-15): his look.** The user: "todo sem paleta perdida na imagem". Bands ending on his
  line needed 3 boxes abreast on his torso (44 px), so no OR pair there: his lines averaged into map 2's dark
  brown 211 and grey. His pictures now take the free layouts of tools/m27.py FREE_LAYOUT (tools/freelay.py:
  16 x 16 boxes at any dy, each pixel drawn by one box, at most 3 sprites a line, 10 a picture, 8 bands, no box
  at dy -6 where the 216 rule would lift a frame on the streets), so most lines hold a pair; his suit's
  highlight 683800 is the orange 421 (m27.TYPE_PEN_AS). The engine is unchanged: the budget counts each band's
  rows on its own 16 lines, overlapping or not.

### 7.3 $0A, $0B as tiles; $11 and the crates as solids

- **$0A, $0B** (**in front of every sprite in the arcade**: +$28 4 is the last list copied to the
  sprite RAM, and the last entry is on top: V 2026-11-13; this section said "behind every sprite".
  As tiles they are under RoboCop and the enemies, where the arcade shows the rubble over his boots:
  a look for the user, section 10): drawn into map 2's tiles by
  tools/levelprops.py (map 2's PROPS: $0A v3 at (967, 479), v2 at (943, 591) and (879, 623); ten $0B
  at y 479 and 735), as stage 1's car and crates are; about 10-20 tiles more in E1's strips.
  ty_queue consumes their records.
- **The solids of the maps read from ROM** (FAR5, about 0.9 KB): map 1's crates.asm (RAM2, full)
  stays map 1's. For maps 2-7, game_init (after RAM2's copy) rewrites RAM2's jump table entries
  cr_init, cr_tick, cr_feed, cr_move, cr_airx, cr_land, cr_wallj (RAM2_AT + 0...27: RAM) to stubs in
  the code overlay that call FAR5's versions; no caller changes (frame.asm:45, scroll.asm:168,
  robocop.asm:212, shots.asm:331, knock.asm:94, gameinit_far.asm:33). A stub whose caller runs in a
  far bank maps that bank back before it returns: cr_wallj's (knock.asm, FAR) and cr_init's
  (game_init, FAR2). FAR5's solids keep crates.asm's record (crates.inc's 40 bytes: box, mask,
  pickup type, centres, points, 8 states' tiles), read from the map's own blob into C700h.
- **The cell overlay** (the maps from ROM cannot be patched in place): up to 96 entries (row,
  column, word) at C580h and a bit a map row at C0C0h; `map_word` (scroll.asm:35-68) tests the row's
  bit and, set, looks for the cell (`ovl_word` in the MAPRAM overlay). +6 bytes of fixed code, +25 T
  a tile in an unpatched row (the row bit), about +150 T in a patched one. A state change patches
  the overlay and the redraw job copies the cells from the tile cache, as crates.asm does (its
  cr_feed path).
- **$11, the bar** (maps 2, 3, 6, 7): a solid of one column and up to 7 rows (its cells on the 16-px
  grid in map 2: x - 7 = 784, 1008; top y - 55 = 384, 640; map 3's is 1 px off: F8). States: hidden,
  frames 1-6 (variant 1) or 1-5, gone. RoboCop within 64 px of its x and 48 of y + 40: sound $2A (an
  FM stop: nothing to play), one more frame every 2 ticks, a target 10 ticks after the trigger;
  a wall from its first frame on (its box by frame, k from 0: (0, -48 + 8k, 8, 8 + 8k), the hit box
  and the ground box alike; RoboCop stops at x 770 before the first). Armoured: weapon 0 and 1
  shots are spent on it, weapon 2's pass through it; two punches (4 each of its 8); then the boom at
  (x, y + 24) (bm_req), 400 points, the cells gone 2 ticks later. Its 2-tick hit flash left out, as the
  crates'. Code about 0.3 KB over the solids; ROM: at most 14 tiles a bar (about 3.5 KB for map 2's
  two).
- **As built (F5's b4b, 2026-11-15): by object and by cell, not stacks and an overlay table.** The
  crates' pictures overlap by a pixel (drawn from x - 15: crate 7 and the drum share column 36, crate 6
  and the crate at 1184 column 57), so a cell's picture depends on every object over it: tools/
  levelprops.py writes maps 2-7's solids as 12 objects (the 8 solids, their 2 pickups, the 2 bars) and
  56 cells, each cell's pictures by its objects' presence (one object 2, two objects 4, a bar's cell its
  background, foot and shaft); tools/msxlevel.py converts them (map 2: 50 more tiles, 347 of 512; the
  map's own tiles and palette unchanged); tools/mkrom.py puts the blob after the map's rows (sd_tab).
  - **The picture:** map_word (+9 bytes) ends in msx/ramx.asm's sd_hook (the overlay's second part,
    C500h-C6FFh): a row with cells (PAL_RAM + SDR_RIX) has its cell's tile by the states its objects take
    in the map's words (SO_MP), read from the ROM blob; a state change takes the map's words at once and
    a job copies the cells whose tile changes onto the pages (msx/solids.asm sd_feed, map 1's x_cr_feed
    by cell), waiting while a row job is pending. No table of patched cells.
  - **The ground:** gnd_probe (+22 bytes) and pg_cell answer a 0 cell inside a solid's ground box as the
    street ($181, $281 as $81: msx/ramx.asm sd_in, by the rows' object masks PAL_RAM + SDR_MSK), so his
    walls and floors (pground_far.asm), the walkers', the bullets' and the grenade's tests meet the solids
    as the arcade's ground_probe does. His knock-back's wall (cr_wallj) tests them too.
  - **The logic** (msx/solids.asm in FAR6, through RAM2's cr_tick, cr_feed and cr_wallj, which x_game_init
    points at the overlay's stubs in maps 2-7): crates and drums (his punch; a crate's explosion and its
    pickup 8 px lower; a drum's 300 points, no explosion), pickups (weapon 1 or 2 with 30 rounds, 500
    points, $0D; 320 ticks, then 192 blinking), the ITEM marker (mk_one's rule), the bars (their drop, two
    punches of 4, 400 points, the explosion, hidden 2 ticks with their ground). Not yet: the drum's
    flight (types $E, $F), weapon 2's own shot and picture.
  - **RAM:** no new name over bytes the same-logic check compares in map 1 (it names bytes by labels):
    the states at H_BLK + SDO_* (C1B0h, in the dumps' .ramc), the objects and the rows' tables at PAL_RAM +
    SDR_* (C960h-CB5Fh), the count at cr_jk + 1 (E9FFh), gnd_probe's x at lf_k + 1, the rest in the
    overlay. The routines keep their registers in RAM, not on the stack. (b4b measured the stack at F328h on
    the C-BIOS MSX2; b4c measured F324h on the HB-F1XDJ, over the V9938's build's hold, and moved the stack
    under the interrupt routine: 1.3, "The stack".)

### 7.4 Crates and weapon 2

- Map 2's solids (V types_map2 0): (816, 463) type 7 -> the weapon 2 pickup; (848, 455) $C; (800,
  719) $B; (800, 687) $B; (1120, 711) $C; (1152, 719) type 6 -> weapon 1; (1152, 687) $B; (1184,
  719) $B. **Type $C is a red drum, not a crate** (32 x 48, palette 4, its ground box 24 x 48): one
  punch sends it flying away from him (12 px a tick across, 6 up, mirrored to the left), 300
  points, no explosion, no pickup. A crate $B pays 200, crates 6 and 7 nothing. A crate's pickup
  appears 8 px lower with one boom 24 px lower. **Crate 7, alone on the street, is reached by a
  crouched punch only** (standing, his attack shoots over it). An item crate (6, 7) and its pickup
  show a blinking "ITEM" marker (two cells, $165 and $166) once he is within 63 px: MAP2_TRUTH.md
  4.8. msxlevel's `.crates` for map 2, mkrom's per-map solids blob; the pickups' wait and blink
  as weapon 1's (320 ticks, 192 blinking).
- **Weapon 2** ($FFB247 2, **30 rounds** ($30, BCD: not 48; weapon 1's pickup gives 30 too), score
  code $2A: 500 points, sound $0D at the pickup): one shot
  a press, one on screen (x_w_room already allows 1 for any weapon but 0), damage 4 ($4B70), sound
  $09, speed as weapon 0; its shots pass through, each object once (sh_hit), and have no ground
  stop (they cross crates, drums and bars), where a weapon 0 or 1 shot is spent as its point enters
  $81 ground: a crate, a drum, a bar, the street's cells. Shot codes 8-15 (aim +
  8) take the empty rows of RAM3's shot_kind3 and shot_vel3 (V: codes 8-15 are zero there). Its
  picture: 2 sprites (32 x 16 across, 16 x 32 up; 32 x 32 on the diagonals: cells $158-$15B), one
  colour a line; one on screen, so its two
  patterns go into the shots' slots 59-60 when it fires (no shot of weapon 0 is on screen then:
  x_w_room), weapon 0's put back at its next press. The HUD: a second icon cell (msxhud.py). Code:
  shot_new's weapon 2 path in FAR6 through a stub (RAM3 is full), en_hits's damage by code and
  pass-through (+25 fixed).

- **As built (F5's b4b, 2026-11-15): weapon 2's logic, its picture not yet.** Shot codes 8-15 (8 + aim:
  RAM3's empty rows, weapon 0's kinds and speeds); shot_new's weapon 2 path is msx/solids.asm sd_w2new (FAR6,
  through the overlay's stub sdc_w2: weapon 2 exists only in maps 2-7): weapon 0's shot from the muzzle, its
  code + 8, its sh_hit marks cleared, a round of 30 (BCD), at none weapon 0 again; one alive (x_w_room), sound
  $09 (r_attack's 60h + 2). The hits: the fixed code's shot_hit and FAR6's th_scan take codes 8-15 as weapon
  2 (th_wpn): their own boxes (shot_boxes2: across (0, 0, 24, 4), up (0, 0, 6, 32), the diagonals two of 8 x 8),
  through the object, once a slot (sh_hit), damage 4, no sound; no ground stop. Fixed code +154 with W2-07
  (below). **Left:** its picture (two sprites, 32 x 16 across, 16 x 32 up, 32 x 32 diagonal, in slots 59-60)
  and its HUD icon (a second cell): the shot is drawn with weapon 0's sprite for now (tools/checkframe.py
  models that), the HUD shows weapon 1's icon with the count; it is freed off the screen (camera + 8 to
  + 263) where the arcade keeps it to camera + 304.
- **Weapon 2's picture and HUD icon as built (F5's b4c, W2-06, W2-05):** tools/msxw2.py reads the arcade's
  shot_frames ($1583E, weapon 2's list $158CE, palette 4): across, direction 4, $15C from the shot's x - 16 and
  $15D from x (MAME's sprite RAM, boss/stand_w2: on screen $15C left of $15D), lines y - 8 to y + 7; up, the tall
  $156/$157 from x - 8, y - 24 to y + 7; up-right, the tall $158/$159 from x - 16 and $15A/$15B from x, y - 24
  to y + 7; the left ones are those records with the cells swapped and flipped in place, their mirrors about the
  shot's x. Each becomes two 16 x 16 sprites covering all of its pixels (166, 173, 150), placed on the fewest
  lines together (across: the shot's own 7; up and the diagonals none), one colour a line as his other shots'
  (palette 4's hand maps, m27.SHOTS_AS): w2_tab, 100 bytes a kind, in FAR6. msx/solids.asm x_sd_w2d (FAR6, through
  the overlay's stub sdc_w2d at rs_shots' end while w2_on) puts the first sprite in the shot's slot's row and the
  second in the first free slot's, patterns 55 and 56 (the grenade's frames 1-2, never shown: the grenade is
  drawn by the VDP) of the set being written, loaded when they hold another kind (w2_set), and its colour rows
  in w2_col (msx/bullets.asm sh_colours: kinds 80h and 90h); a sprite off the plane's columns is left out.
  x_w_room keeps weapon 0 to two shots while one of weapon 2 still flies (his last round's): the three rows
  hold its two sprites and one more (the arcade allows weapon 0 three with it). The HUD: cell WP2_ICON (75, after
  the others), hand-drawn 8 x 8 from the arcade's cell $163 (a red frame, a cartridge pointing right: the HUD's
  red, RoboCop's grey and white, the HUD's yellow for its tan), chosen by x_w_hud when wp_cur is 2.
  tools/checkframe.py models both.
- **W2-07 as built (F5's b4b):** in maps 2-7 a weapon 0 or 1 shot is spent where its point is $81 ground (the
  street's cells or a solid's box: gnd_probe's 3), checked after each move (shots_move); weapon 2's never.
  Map 1 keeps its shots as they are (the brief: map 1's logic unchanged). The arcade leaves a spent shot 3
  ticks where it stopped; the port takes it off at once, as for a hit.

### 7.5 $01's first action, v2 and v5; $1D v2

- $01's $FF/$FE (5.2): in o1_ai (obj01.asm:9) `ld a,(en_act) / cp 0FEh / jp nc,o1_first_x` (+7
  fixed; the wait and the intro in FAR6, 60 bytes): not drawn (en_hid) and not hit during $FF;
  frames 13-16 **5 ticks each** during $FE (frame 13 from S + 1, or S + the delay), facing right,
  not hit; then the script from its start (S + 21, 52, 84, 116 for delays 0, 32, 64, 96). Frames
  13-16 are in ENE and EN2.
- $01 v2's script ($6586) is four pairs, (1, FF) (7, 8) (4, 12) (9, FF): action 9 never ends, so the
  bytes after it are v3's and v4's scripts, and obj01.asm's o1s_v2 is already right. What is missing
  is **action 7, the kneel**: vx 0, frame 5, turned to RoboCop, for 9 ticks; he then fires from the
  kneel, 20 px above the ground (today a no-op that keeps its speed).
- $01's action 11 (variant 4, the ledges) is never turned at the camera's range: the arcade's
  routine undoes its own turn; a ledge thug turns only at his ledge's ends. With gun 2 the fire
  action lasts 17 ticks (bullets at its ticks 0, 3, 6, 9).
- $01 v5 (the van's riders): script (5, 16) (4, 12) (8) (V, today's o1s_v5); while their carrier
  lives they take its speeds and have no gravity (o1_phys skipped when en_var = 5: +6 fixed), hit
  class 3. The first rider has gun 2 (a burst of four every 35 ticks), the second gun 1 (one bullet
  every 31 ticks); they never come down; shot off the roof one becomes a falling body ($02) with the
  cry $49.
- $1D v2 (a thrower on a ledge, map 2 at (1407, 591)): its script $A874, (2, 48) (3, 1) (thrower.asm
  th_scr2 exists: V): a throw every 50 ticks; +$27 3 (no gravity). In the arcade a grenade is a
  target from its first tick (100 points when shot or when it touches him), and lands only on $81.

- **As built (b1, 2026-11-14):** o1_new (E6F5h, FAR6's o1_maps: map 2) gates the doorways (ty_o1s,
  ty_o1), the kneel (ty_o1k), the fall off $81 (o1_off, o1_dies, o1_phys, gm_ai) and the riders (ty_o1's
  speeds, en_move's em_o1); sp_turn keeps a doorway's thug at its doorway. FAR6's jump table grew by
  three entries (ty_o1, ty_o1s, ty_o1k: msx/equ.inc). The street slot's killed $01 keeps its own frames.

### 7.6 The van $0C, its riders and passengers (FAR7)

- **The boss frame for maps 2-7** (FAR, ed209.asm): et_wait (117-134) gates on `st_one`; a map with
  `st_bbank` nonzero calls that bank instead (a fixed stub mapping it and FAR back), and ED_PH keeps
  its meaning for the HUD (weapons.asm), map_end (frame.asm:102: skipped when st_bbank is set) and
  x_ed_clr. x_ed_feed's `ex_job` steps go to the boss bank in such a map. FAR +40 bytes.
- **Phases:** 1 the boss point (cam_x at st_cam_max: the left lock set for good, as $FFB540 |= 4;
  MQ_FADE), the cells' load at count 16 (when the street actor's home is free and no column, row or
  page job runs), tune 2 at T + 63 with the van's spawn, the van's first tick at T + 64 (task_01:
  the fade's 15 steps from T + 1, silence at T + 31); 2 the fight; 3 the clear.
- **The fight** (MAP2_TRUTH.md section 7, V 2026-11-13): the van comes from (1616, 735) at 2 px a
  tick; x0 - 72 = 1544 is its **right turning line**: it rocks between about x 1446 and 1545 (+$40:
  -12.0, reset to -10.0 at x >= 1544, + 0.1875 a tick, vx within +-2.0: a swing of 107 ticks; its
  sign flipped on a coin at four moments of each gun cycle); its window gunman fires ED-209's shells
  (projectile 5, sound $28, from (x - 80, y - 48), not aimed) **at its 97th tick and every 81
  ticks**; it is hit only at the window (-52, -64, 4, 16): a straight shot from the ground passes 3
  px under it, a shot fired in a jump, weapon 1's rising shot or a punch hits; its touch (0, -42,
  80, 42) costs RoboCop 1, **the van 1 too**, and knocks him back 48; any damage flashes the whole
  van 2 ticks; the ENEMY bar (b_on, b_hp 12 on Normal, 6 on Easy, b_step 1); the voice $4D at its
  ages 48, 112 and 240. At energy 0: 1,000 points, **no explosion and no sound**; from the next tick
  it is neither hit nor touched (RoboCop walks through it); vx -1.0, smoke; at x <= camera + 160 it
  stops: **sounds $19 and $1A in that one tick**, the door's first frame; **8 ticks later** the door
  open; the first passenger **40 ticks after the stop, then one every 33 ticks**.
- **Its picture:** ED-209's job pattern (ej1-ej19, with the grenades over it: a $1D passenger
  throws) adapted to body, wheels by +$38, gunman and flash by $FFB76D's nibbles, door by +$39,
  smoke by +$3A; about 1.5-2 KB. Its state lives in tc_slot's RAM (EDO's place) once the camera
  stays.
- **Riders:** two virtual records ($01 v5, pal 10; the first with gun 2, the second with gun 1)
  queued at the van's spawn, one to slot 1 and one to slot 0, placed at the van's x - 40 and x - 16,
  y - 80; coupled (7.5); they stay on the roof through the fall, the unloading and the clear.
- **Passengers:** eight virtual records in $9F5A's order, queued one every 33 ticks from 40 ticks
  after the stop, placed at the van's (x + 40, y - 24) = (1479, 711); v4 ones to slot 1 (sp_slot's
  rule), the others to the street; the street cap makes them come one at a time. In the arcade each
  one walks right 16 ticks at 2 px a tick on y 711 (not a target; under the van's body, so it shows
  only past its edge), falls 8 ticks and runs its own type from its 26th tick at (1511, 735).

### 7.7 The boss tune and the map's end

- Tune 2 ($38) at T + 63 after MQ_FADE at the boss point: the same code as map 1's (ed209.asm:126-
  130, 165-172).
- **The end** ($95EE, V): all 8 passengers out ($FFB76F = 8) and none left (no child alive in slots
  0, 1, nor queued; the van, its riders and the arena's other enemies do not hold it): the clock
  stops (t_run 0), the projectiles and grenades go, MQ_STOP, sfx 1, ED_PH 3 (map_end's tail,
  frame.asm:117- 138, made a callable `clear_go`: the same bytes), then x_ed_clr's holster (from C +
  1; $4A at C + 41), $4C at C + 65, STAGE CLEAR and the jingle at C + 111, the play's end at C +
  274, the shutter, and the clear's text: "ROBOCOP upholds the law." / "Order is maintained." /
  BONUS 20000 / "Standby for next call.".

### 7.8 Sounds

$13 (the chainsaw, 6,069 bytes of PCM), $19 (2,801), $1A (4,325), $4D (a man's voice, played at a
taker's coming and at the van's ages 48, 112 and 240: "Help!" was a guess; 9,899), $4F (5,357):
28,451 bytes, about 4.7 effects banks (V types_map2 10.5); $2A and $1D are stops (nothing to play).
tools/msxsfx.py's list; the effects' end moves and mkrom places the blobs after it. $19 and $1A are
asked in one tick and sound together; $13 is asked on two ticks in a row at each thrust.

### 7.9 What map 2 needs that 7.1-7.8 did not plan (V 2026-11-13; MAP2_TRUTH.md)

- **The start** (1.3): every map but 1 begins with the gun's draw: no gun in his hand at the
  shutter's opening, 8 picture changes 4 ticks apart, sound $4A, the objects still for 34 ticks,
  the tune at tick 37 (131 frames after the shutter's $30), control at tick 38. gameinit_far.asm
  gives him the gun and far2.asm the tune at the opening today. A lost life draws the gun again and
  restarts the tune ($38 once the boss phase has begun).
- **The texts** (1.3, 1.7): the intro "Disturbance in old town." / "Restore law and order!" at
  text rows 10 and 12; the clear's four lines with BONUS 20000.
- **The layers** (2.9): list 4 in front of every sprite, RoboCop in front of every enemy of lists 1,
  2, 3 and 5, the solids behind everything.
- **Points** (2.1, 2.6): a thug that dies of its own touch pays its points; a kill and a touch in
  one tick pay twice; a grenade shot pays 100.
- **The bike** (4.7): it jumps when the cell 72 px ahead at its y is $81-like (a crate, a drum, the
  bar), not when the ground under it ends; the second one comes from behind.
- **The enemies' bullets** (2.10): the box by direction (8 x 2 across, 2 x 8 down, 4 x 4 on the
  diagonals), his loss 2 (the shell 4); they pass $82 floors and stop on $81 ground, crates, drums
  and the bar.
- **The checklist** the audit ticks: MAP2_TRUTH.md section 10 (161 lines).

## 8. Checks

The harness of this run (build/archive/w2/gates89/: run.tcl's g_go/g_chain, chk.tcl's ck_chain,
tl.tcl's tl_go, py/split2.py, chkall.py, tickcmp.py, tickplay.py), copied into the step's own folder
under build/archive/w3/ with ::W1 pointing there; its g_st addresses from the build's labels.

| Gate | What passes |
|---|---|
| G1 pictures | tools/checkframe.py on the five machines (Gradiente Expert, HB-F1XDJ, FS-A1GT, C-BIOS MSX2, C-BIOS MSX2+), map 1's 75 frames (chk.tcl), 15 a machine per new scene: every verdict line ends in "): exact" and no line of the whole output contains "NOT grade" |
| G2 the same logic | for a step that must not change the game: the same inputs per tick on the control build and the candidate, RAM compared tick by tick (tools/tickreplay.tcl and tools/tracediff.py: F4c builds them for P7; else F5a's first step does) |
| G3 time | the longest in-play tick per scene against the control (tickplay.py); the ticks' lengths in VBLs on the busy windows (tools/ticklen.py) |
| G4 VDP | too fast 0, the VDP audit clean, the Pico+ watch 0; for movers a VRAM write watch: no write into pages 0-1 outside the scroll's jobs and the objects' boxes |
| G5 fresh machines | rg_ram_random on every run; the product ROM from the title once a step |
| G6 map 1 untouched | map 1's frames and logic equal to the control's in every F5a step; MAPRAM code never runs in map 1 (an execution breakpoint on C000h-CBFFh) |
| G7 the Hotbit | only for a step that changes R#18, R#23, R#2 flips or the VDP commands' timing: the van's page flipping, if chosen |

Each check runs on a fresh openMSX through the MSX-AI MCP, one session, at most two processes, never
the user's own emulators; the session shut down at the end and `pgrep -x openmsx` empty.

## 9. The order of implementation (item 7)

Each step is one commit (with its section-6 line in FULL_PORT_PLAN.md), its own lab tag (91-98), its
gates passed; a step that fails is kept as a patch in its folder and reverted.

### F5a: the engine (map 1 unchanged, maps 2-7 as before but for the fixes named)

| Step | Work | Check | Room (I) |
|---|---|---|---|
| a0 | Measure the room after F4b/F4c (mkrom's sizes). If F4c has not, build tickreplay.tcl and tracediff.py | the tool against itself (two runs equal) and against a known change (a diff) | none |
| a1 | FAR6 (its jump table, `ret`s) created. Done by room r1 (2026-11-14, build/archive/m2/room/r1.md): FAR4 and FAR5 created, bikevdp.asm, bike_tab.inc and a copy of gn_copy/gc_go moved to FAR5, the three stubs | G1, G2 (map 1 with its bike; map 2's bikes as before, wrong until a8 if F4b has not fixed them), G3, G4 | r1 measured: FAR -1,836; FAR5 +2,134; fixed +31 |
| a2 | Done by room r1: field.asm's job (fo_feed .. fo_go, msx/fojob.asm) to FAR5, feed_step mapping FAR5, the RAM code's calls through FAR5's jump table | G1 (map 1's and map 5's gunmen up high, map 2's six), G2, G3 | r1 measured: fixed -1,001; FAR5 +1,029 |
| a3 | DR_PIC and DR_SETPIC words, DR_MIR bit; checkframe.py's word | G1, G2 (with the layout's shift), G6 | fixed +10; RAM +6. Measured (2026-11-14): fixed +19, FAR4 +6, RAM +6 |
| a4 | bitrev at CC00h (FAR2); en_rows' mirror; outm32 and the MAPRAM overlay mechanism (`--ramx` in mkrom, its copy by game_init in maps 2-7); en_upload's branches; checkframe's mirror model. Lab 91: in maps 2 and 5, stage 1's left-facing thugs drawn as their right pictures with DR_MIR forced | lab 91: G1 exact with the mirror model on the five machines, G3 (the uploads' cost on the Expert's busy window); product: G2, G6 | fixed +26; FAR2 +40; overlay 110. Measured (2026-11-14): fixed +16, FAR2 +31, overlay 112 (in RAM2's bank) |
| a5 | EN2: msxenemies.py `--en2` and its options; er2 in the overlay; ene_b; st_ebank, st_xbank and st_bbank (ST_LEN 14 -> 17, stages.inc, stage_set); pool_src_e. Lab 92: map 2 with an EN2 of stage 1's types one facing in stage 1's palette (a lab blob, never shipped) | lab 92: G1 with EN2's npz, G3; ENE's SHA unchanged; product G2, G6 | fixed +16; overlay +60; RAM +3. Measured (2026-11-14): fixed +8, FAR2 +32, overlay +165, RAM +4 (ene_b) |
| a6 | The 17-byte record: spawnlist.py, mkrom's nrec, spawn1.inc, sp_rec at 8000h | G2 on maps 1, 2, 3, 5 | ROM +1.5 KB. Measured (2026-11-14): fixed 0; ROM +954 bytes for maps 1, 2, 3, 5 (banks unchanged) |
| a7 | The type hooks (4.3), tyx, ty_has, ty_idx and ty_init, sh_hit; FAR6's generic ty_* with an empty ty_list. Lab 93: $2B routed through the table (its record = the inline code's numbers) in maps 1 and 2 | lab 93: G2 equal to the product tick by tick; product G2, G6 | fixed +88; RAM3 +4; FAR6 about 1.0 KB. Measured (2026-11-14): fixed +104, RAM3 +4, FAR2 +10, FAR6 945 (4.7) |
| a8 | The generalised mover (6.2-6.5): actors, classes, homes by map, the rows test, the trim before a row job, vr_done's marks, vm_copy's seam split, grenades and the boom over a mover. Map 2's bikes in their home (8.2's fault 2, if F4b has not fixed it). Lab 94: a scripted climb across a bike to drive the trim and the seam | G1 (maps 1 and 2 with the bike's model), G2 map 1, G3, G4 with the VRAM write watch; lab 94: G1, G4 | FAR5 +600; RAM 32 an actor |
| a9 | The field objects by rows (fo_where's rows, fo_row_done, the erase before a row job) | G1 map 2 (its six $02 with the camera moving up and down), map 5 unchanged (G2) | FAR5 or fixed +120 |
| a10 | ldtab at C200h and the line loader; msxfield.py `--one` and fo_init's mirrored half (maps 2-7 under option A). Lab 95: map 1's atlas loaded as facing 0 plus its mirror | lab 95: G1 with the mirror model; product G2, G6 | FAR2 +40; FAR5 +80 |

### F5: map 2 (round 2 playable)

| Step | Work | Check | Room (I) |
|---|---|---|---|
| b1 | $01's first action ($FF, $FE), v2's script and action 7, v5's coupling; $1D v2 | G1 on map 2's groups at (687, 479) and (959, 735) (32 ticks apart, rising 13-16); G3 | FAR6 +0.3 KB; fixed +13 |
| b2 | The hostage slot H, the pairing, H_STEP, the street rule; $03 (FAR6 and the taker's class in FAR5, its slabs one facing) and $04 (EN2, palettes 9 and 10); sounds $4D, $4F | G1 on both pairs (checkframe: the taker's mover model and her sprites through db_own0), the bubble's blink, a release, a shot hostage; G3; G4 | FAR6 +1.05 KB; FAR5 +0.3 KB; ROM 1.4 banks + 2.5 banks of PCM |
| b3 | $09 at 75 % (EN2) and its logic; sound $13 | G1 at (431, 479) and (959, 479): the leap over him, the attack, a kill; G3 | FAR6 +0.7 KB; ROM 1-1.5 banks + 1 bank of PCM |
| b4 | The solids of ROM maps: the cell overlay, map 2's crates and pickups, the $11 bars; weapon 2 and its HUD icon | G1: a crate broken, the camera away and back (its cells broken), the bars dropped and punched twice, weapon 2's shot through two thugs; G2 map 1 (its crates untouched) | FAR5 +0.9 KB; FAR6 +0.2 KB; fixed +31; ROM about 0.7 bank of tiles |
| b5 | $0A, $0B into map 2's tiles (levelprops) | G1 at their places | ROM about 0.2 bank |
| b6 | The van: the boss frame for maps 2-7, FAR7, its cells and job, the riders and passengers (virtual records), the end; sounds $19, $1A. The tearing measure (6.6) decides the copy | G1 on the fight, the unload and the clear; G3 (the fight's longest tick); G4; G7 if page flipping | FAR7 about 3 KB; FAR +40; ROM 1.4 banks + 1.2 banks of PCM |
| b7 | A test build of round 2 for the user, with its notes (the looks of 10) | the user's machines | |

## 10. For the user, and open

- **$02's replacements in map 1** (5.2): the arcade's two gunmen up high at 1615 and 1663 come back
  once each, 24 ticks after their death; today's port shows them once. Porting it changes map 1's
  play: ask before.
- **Map 2's gang-8 gunmen up high** (6.8): one atlas (their clothes as gang 10's) or a measured
  second atlas.
- With F5's test build, on mock-ups (FULL_PORT_PLAN.md section 5, questions 4-6): the hostage pair's
  look (the taker by the VDP, the woman in sprites), $09 at 75 %, the van's scale (100 % fits
  ED-209's layout; page flipping needs 80 %).
- Measured in F5, then decided here: tearing of the big VDP pictures (6.6); the tile cache's misses
  with 132 slots held in map 2 (6.3).
- Settled 2026-11-13: the van's 1,000 points are paid by obj_damage at energy 0, once; its smoke is
  three 32 x 32 clouds of its own picture (x - 67 to - 36, y - 62 to - 31; x - 15 to + 16, y - 42 to
  - 11; x + 1 to + 32, y - 98 to - 67).
- **For the user, from map 2's truth** (MAP2_TRUTH.md 11.1): the Difficulty row the port plays
  (Normal, the factory's: $09 8, the van 12, ED-209 22; or Easy, today's: 4, 6, 11); weapon 1's 48
  rounds in map 1 against the arcade's 30; the layers (rubble and explosions over RoboCop, thugs
  behind him); the ITEM marker; the grenade as a target and the points at touch kills in map 1; what
  a lost life keeps of the arcade's continue (the gun's draw, the tune's restart).

## 11. Symbols (analysis/main_68k.sym, 2026-11-12)

Read with REA today (the session reopened with 5688b73's seeds) and recorded, the seeds regenerated
(tools/ghidra_seeds.py: 483 seeds, 340 functions, 143 labels):
- `6770 obj_02`: the first action $Ex gives x replacements; `6a02 obj_02_again` (new).
- The night's corrections (build/archive/night/report_R2.md, spec_bonus_ending.md section 4),
  checked: `12eb4` is data (`bonus_obj_recs`: the records `12e14 bonus_s0_objs` copies; no longer a
  function seed); the bonus round's states `12b44 bonus_states`: `12b50 bonus_s0` (sub-states
  `12b6c`), `12ef0 bonus_s1` (the shooting: its calls read today), `13122 bonus_s2`; `1300c
  bonus_target_sprites` (was obj_sprites: a 40-byte target table, not the objects'); `1381c
  bonus_crosshair` and its parts `1388c bonus_xhair_move`, `139d0 bonus_gun_burst`, `13a88
  bonus_lock_box`, `13afc bonus_target_at`, `13b94 bonus_lock_hit` (called $1388C, $139D0, $13A88,
  $13B94, $13AFC); `13c3a bonus_spawner`, `1413c bonus_movers`, `130c8 bonus_target_colours` (the
  night's reading, not re-read); `3ca2 best_players_entry` (was stage_intro); the tables `16eba`,
  `1794c`, `13924`.
- Two duplicate lines dropped (60b2 and 18636 named twice; +entry 18636 and a772 twice).
