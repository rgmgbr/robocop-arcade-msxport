# ROM room plan (2026-11-23)

Made by a read-only workflow (a census of main's banks, the needs still to come, a plan, and a skeptic who rebuilt the
ROMs to check its numbers). The skeptic's corrections follow the plan and win where they differ. V = measured,
I = estimated.


**Sources.** The bank census of main d82b82d (V). Builds of the f8c2 and f10b3 branches (V). m6a2's own ROM (V). The dossiers' estimates (I). Main has since moved to c44c2d9: F8b7 is merged, with its clamps in FAR17, so it adds 0 banks. **Unit:** 1 bank = 4 strip slots of 2 KiB.

## 1. Totals

| State | Banks taken of 254 usable | Banks free | Strip slots free |
|---|---|---|---|
| Main today | 246: 242 hold data, plus the 4 reserved FAR20-23 (V) | 8 (V): 3 at 252-254, and 5 in the hole at 186-190, usable only after the blobs are reordered | 20 (V) |
| After merging f8c2, f10b3, m6a2, f5x2 and f8b7 | 250 (V/I) | 4, only if the blobs are reordered first. Otherwise the ROM runs 1 bank over and FAR25 lands on the guard bank 255 | 8 (I) |
| Still to come | 15-21 (I), plus 0-2 (I) if the fighters' walls vary. Maps 6-7 need 21-34 strips (I) against 8 slots plus about 6 in the tails of M7 and S7 | | |

**Shortfall: 11-21 banks (I)**, if map 6's robots share map 5's $2D set and map 1's ED set. It grows to **23-33 (I)** if they need their own olive-palette sets (+8) and a second $2A facing (+4).

**Merge blocker:** f10b3 adds 79 B and f5x2 adds 66 B to FAR6. Together that is 8,254 B, over 8,192 (V sizes, I sum). Move one routine out of FAR6 into FAR17-19 before merging the second of the two.

## 2. Options

### A. Repacking partly filled banks (no CPU cost)
- **A1. Reorder the blobs:** TK27, VAN27 and DF27 before BK27. This makes the 5-bank hole usable (V: mkrom run). Makefile only. It is a prerequisite: the "4 free" above already assumes it.
- **A2. BIKE and BK27 with three set-facings per bank: -8 banks** (V: the sections are 2,315 / 2,315 / 2,362 / 2,403 / 486 / 496 B, so each blob fits 2 banks). Changes are needed in msxbike.py and in bikevdp's bank choice. Low risk.
- **A3. Slot harvest: +24 slots.** mkrom would find free slots from each bank's last data byte. There are 52 zero tails (V); 28 of them are in BIKE and BK27, which A2 removes. Risk (I): every reader's bounds must be checked (SPD, ENE, EN2, TK27, M3, M5).
- **A4. The 3Fh banks 127, 191 and 255** (below the guard tag): 0000h-17FFh can be read at 8000h, so **+6 to +9 slots (I)**. Those strips may only be read through page 8000h.
- **A5. Spawn lists into their map's last bank: -4 banks, at a cost of 15 free slots** (V sizes). The margins are tight: S2 into M2 leaves 91 B, S3 into M3 leaves 250 B. Fallback: all four lists in one bank, -3. Do it only after A3. st_tab needs an offset.
- **A6. Merging small far banks: -5 (I).** This uses up the code's growth room, so it is a last resort only.
- Byte padding in SPD and ENE overlaps A3: skip it.

### B. Sharing sets across maps
- **B1. Nibble remap at upload:** a 256-byte table and one lookup per byte (I: about 2x the upload time). One 4 bpp set then serves several palettes, pixel for pixel identical when the remap has no conflicts. There is a precedent (V): GN27 is GN remapped, with 0 conflicts. Savings (I):
  - map 6's $2A and $2C from the $2D and ED sets: 8-12;
  - one $1C blob for maps 5-7: 2;
  - $25 reusing ED's gun and smoke cells: 1.
  - If a remap has conflicts, the map gets its own set. Nothing is cut.
- **B2. Small art into spare room**, 0 banks each (I):
  - $26 and the flame frames into EN2's spare 6 KB;
  - $28 into TK27's spare 5.9 KB;
  - the $18 laser into FAR20 or FAR21;
  - the fireball into FAR24. That is tight: about 5.7 KB of art against 5,826 B usable.

### C. Packing tile and sprite sets
All of these use ZX0 with offsets of at most 256, unpacked to VRAM by robocop2's pho_unz.
- **C1. Pictures loaded once: -14 banks** (STORY -4, END -4, BON -4, BPP -2). Packed sizes (V): 13,040 / 8,711 / 9,501 / 4,004 B. The only cost is load time between screens. Low risk.
- **C2. FILM1 and FILM2: -6** (V: 41,157 B packed). Needs a streaming depacker in fr_film that keeps the film's frame rate. Medium risk.
- **C3. Boss pictures** loaded at a scene start: VAN27, BS4 and TK27 save -5; the new $2D and $25 blobs save about -4 (I). Only where the load falls at a cut.
- **TITLE:** the title screen is frozen, so it is packed only if the user asks.
- **Not advised (CPU cost in play):**
  - ZX0 on every sprite upload (-17);
  - ZX0 per tile (-15 banks of slot room; the cost lands in the scroll);
  - pieces with fewer shifts (-11);
  - MUS (-6);
  - a lower SFX rate (-10). That is a quality cut, so only the user can decide it.

### D. Moving data out of fixed banks
- CODE (banks 0-1) has 212 B free (V), or 202 after f10b3. This saves no bank. New hooks and the depacker go into far banks.
- Turning GN27 into GN plus a remap table frees 1,016 B in a bank shared with strips: 0 banks.

**Sum.** A2 + A5 + C1 = **26 banks**. Slots: 8 + 24 (A3) + 6 (A4) - 15 (A5) = 23, against 15-28 needed (I); the bank margin covers any overrun.
- That covers the 11-21 shortfall.
- If the remap has conflicts (23-33 needed): add C2 (6) and C3 (9), for 41 in total.

**Nothing is dropped.** A piece is at risk only in one case: B1 has conflicts and C2 or C3 also fail their time checks. Then map 6's own olive sets (8-12 banks) would need the user's call on the SFX rate or packing the title.

## 3. Order of steps (one agent each, on the openMSX lane)
1. **R1:** blob reorder, the FAR6 routine move, then the merges of f8c2 and m6a2. Check mkrom's bank count, and that VRAM dumps at fixed ticks are identical to the pre-reorder build on every map.
2. **R2:** BIKE and BK27 repack. Check the VRAM after each set and facing load, byte for byte, plus bike runs on maps 1 and 2.
3. **R3:** slot harvest and the 3Fh slots. Check:
   - a script proves no table points past its owner's last byte;
   - the tile caches are identical during scroll runs on maps 1-5.
4. **R4:** spawn lists into the map banks. Check that the spawn traces are identical on maps 2-5 (tracecmp).
5. **R5:** remap conflict check, as a tool only ($2D/$2A, ED/$2C, $1C across palettes 13 and 4). Its result decides B1.
6. **R6:** port the depacker into FAR15 and pack C1. Check:
   - the depack time on an MSX2 (V9938) machine, timed from a marker to the end of the picture. It must stay outside every play tick, and the time added at a map's load must be reported in frames;
   - the VRAM pages and palette equal the plain build's, byte for byte;
   - on turbo R as well.
7. **R7** (only if needed): C3. Check the load time in frames, that no play tick runs long (fight logs), and identical VRAM.
8. **R8** (only if needed): C2. Check each film frame's timing and VRAM.

## 4. Bank names
- **Far banks already reserved:**
  - FAR20: boss6 and the $18 laser;
  - FAR21: the cage;
  - FAR22: ty_m7, $25 and the rescue;
  - FAR23: the fighters (about 4.3 KB left);
  - FAR24: map 4's leftovers and the fireball;
  - FAR25: the crane.
- **New far banks** (6,144 usable bytes each, because of the B800h rule):
  - **FAR26:** boss5 ($2D);
  - **FAR27:** map 7's overflow from FAR22;
  - **FAR28:** only if the laser overflows FAR20 or FAR21.
- **Data blobs:**
  - **DM57:** $1C, maps 5-7;
  - **BS5:** $2D, also map 6's $2A v2;
  - **ED7:** $25's bodies;
  - **KD7:** $27 and $28;
  - **M6/S6** and **M7/S7**;
  - **FB4:** only if the fireball misses FAR24.
- Packed blobs keep their names. After R4 the S banks become sections of their M banks.
- **Placement rule:** list blobs of 5 banks or fewer before any blob that would straddle bank 191 or 255; the far banks go last.

Files: none written. Inputs read: MAIN's Makefile and tools/mkrom.py, and the Makefiles of rca-f8c2, rca-f10b3 and m6a2.

## The skeptic's check

ROM ROOM PLAN: SKEPTIC CHECK (read-only; nothing written in MAIN or in any rca-* clone)

Method: I cloned MAIN, now at cde7954 ("docs: F8d merged"). Since c44c2d9 the only change is tools/gate/sprlines.py, so the ROM is the same. I ran the plan author's mkrom command in my own copy of the build inputs (bt plus clamppic.inc from f5x3's build). Two more builds in a scratch clone:
- main + f10b3, merged with `git merge --no-commit`, using f10b3's inputs;
- the f5x2 tip 42eaaba, which already contains main 4e1c860 (F8b7).

Files are under /private/tmp/claude-501/-Users-rodrigogarcia-Library-Mobile-Documents-com-apple-CloudDocs-Projects-VSCode-Projects-msxports/7b14b162-83e2-4077-bca6-1d4010268986/scratchpad/romroom/sk/ (mk_main.log, mk_merge_f10b3.log, mk_f5x2.log, cen.py, used.py, pk.py).

A. Banks used today: the plan is right (V)
- mkrom on cde7954 says "242 of 256 banks hold data, 14 empty" and "20 slots left".
- The empty banks are 127, 186-191, 247-250 and 252-254. 247-250 are the reserved FAR20-23, built with 0 bytes.
- So 246 banks are taken of 254 usable (127 and 191 are the 3Fh banks). 8 are free: 186-190 and 252-254. 20 strip slots are free.
- The F8b7 ROM (build/f8b7/roms/game_a.rom) has the same census. "F8b7 adds 0 banks" holds.
- CODE is 16,172 B, so 212 B are free (V).
- After the merges, 250 holds (V/I):
  - f8c2 tip 17da333: +2, the CRN3 blob and FAR25 at 4,729 B (V).
  - f10b3: FAR23 at 1,779 B uses an already reserved bank. It needs 5 more strips, so 15 slots are left (V).
  - m6a2: M6 is 4,224 B (the whole 32x64 map, V) and S6 is 1,394 B (V), so +2.
  - Without A1 the ROM is 1 bank over. mkrom skips 255 and stops with an error.

B. Errors, each with the right number
1. Merge blocker: wrong, and worse than the plan says.
   - FAR6 on main today is 8,175 B, not 8,109 (V). F8b7 added 66 B.
   - main + f10b3 alone stops with "msx/far6.asm: 8254 bytes, over a bank's 8192" (V).
   - The f5x2 tip alone gives FAR6 = 8,241 B, so f5x2's own HEAD does not build (V).
   - Both together come to about 8,320 B, 128 B over (I).
   - Right: move at least 128 B (about 200 for margin) out of FAR6 before merging either branch, not before the second one.
   - Don't use FAR17. After F8b7's clamps it holds 6,080 of 6,144 B (V), so only 64 B are left, and f5x2 adds about 11 B there.
   - Use FAR18 (3,737 B, so 2,407 free, V) or FAR19 (2,991 B, so 3,153 free, V; f5x2 also adds mcell_far.asm there).
2. "S3 into M3 leaves 250 B": the right number is 267 B (V: 11 x 8192 - 87,856 - 1,989). S2 into M2 leaving 91 B is right (V). The 15-slot cost is right (V).
3. Shortfall arithmetic: the plan's own figures give 15-21 plus 0-2, minus 4 free, which is 11-19 and not 11-21 (I). Strips can't explain the upper end without also raising the lower one.
4. The plan names no bank for map 5-7's new sounds, $27 and $29.
   - They are about 16 KB, or 3 banks (I, docs/ROM_BUDGET.md:225-226).
   - They are not yet in tools/msxsfx.py STAGE_CMDS (V).
   - If they are not in the 15-21, add 3 (I). They also shift every blobhi bank up by 3, so A1's hole has to be redone.
5. Possible double count (I):
   - M6/S6 are in the post-merge 250 (through m6a2) and are listed again under "new data blobs".
   - "Maps 6-7 need 21-34 strips" also seems to include map 6's strips, which the "8 slots after merging" already spent.
   - Map 6's strips: the plain conversion is 110 tiles, or 7 strips (V, build/conv/stage6.til). m27 conversions run 1.3-1.6 times that (stage 5: 161 to 251 tiles, V), so about 11 strips (I).
   - M6's and S6's tails give back about 4 slots. So about 9 slots are left after the merges (I), close to the plan's 8.
6. C1's BON is not purely "loaded once".
   - Its 1,064 B of tables and palette (BN_TAB 44,800 to BN_LEN 45,864) are read at 8000h during the round (far9.asm:141-143, 352, 418).
   - Its pictures pack to 9,045 B (V, zx0 with offsets up to 256). The tables must stay plain after the stream in the second bank. That is still 2 banks, so -4 holds, but it needs a layout change.

C. Three estimates for pieces still to come
1. $2A's second facing, +4: holds as a low estimate.
   - The ED blob holds two facings in 63,488 B (V, msxed209.py docstring), so one facing is about 3.9 banks.
   - $2A's frames at 80 % are about 1.2-1.3 times ED's area, so +4 to +5 (I).
   - The dossier F11_map6.md:149/158 says +8. That looks like both facings.
2. Fireball in FAR24: tight, probably does not fit.
   - 6,144 - 318 = 5,826 B usable (V).
   - The art is 5,716 B with byte-wide rows, or 5,204 B without frame 0, which already exists (I).
   - F7t2_map4_rest.md:186 says "plus their masks", and the mover's code would go there too.
   - Expect FB4: add 0-1 bank to the range.
3. Spare room: holds (V).
   - EN2's last bank (170) uses 2,160 B, so 6,032 B are free.
   - TK27's bank 199 uses 2,288 B, so 5,904 B are free.
   - FAR23 has 4,365 B left at the committed f10b3. But rca-f10b3 has uncommitted far23.asm edits in progress, so this may shrink.
   - M6/S6 are 2 banks (V, from m6a2's ROM).

D. One packing saving checked
- STORY, using robocop2/tools/zx0.py (offsets up to 256, roundtrip OK) on the whole story.bin: 13,054 B, against the plan's 13,040 (trimmed). That is 2 banks instead of 6, so -4 holds (V).
- As a proxy check, zlib deflate with a 512-byte window gives 11,964 B, also 2 banks.
- END: 8,714 B, 2 banks, -4 holds (only 522 B over one bank).
- A2 is right too (V): BIKE's and BK27's banks hold 2,315 / 2,315 / 2,362 / 2,403 / 486 / 496 B. Three per bank means 2 banks each, so -8. That leaves 14 zero tails per blob, 28 in all.

E. Does the conclusion hold? Yes.
- Corrected need: 15-23 still to come, plus 0-3 for the sounds, plus 0-1 for FB4, minus a possible 2 for the double count, minus 4 free. That is a shortfall of about 11-23 banks (I).
- A2 + A5 + C1 = 26 banks, all measured (V). That still covers it, with BON's tables kept plain.
- The olive case (+12, so about 23-35) still needs C2 + C3 (41 in total), as the plan says.
- What changes is R1: before any merge, move at least 128 B from FAR6 into FAR18 or FAR19, not FAR17. f5x2's tip does not build today.
