# turbo R + V9990 feasibility — ROBOCOP arcade

Opened and done 2026-11-30. The question: can Data East's ROBOCOP (1988 arcade) have a second edition for the MSX
turbo R with a Yamaha V9990 (the chip of the Sunrise GFX9000), closer to the arcade than v1.0.0, reusing what v1.0.0
already has? This file joins the study's six investigations into a verdict, a plan and the decisions the user owns.
Findings about the original stay in [ARCADE_ANALYSIS.md](ARCADE_ANALYSIS.md). v1.0.0's own study is
[MSX_FEASIBILITY.md](MSX_FEASIBILITY.md).

**Status (2026-11-30): the study is done.** The decisions at the end are the user's.

**Marks and sources.** Every claim carries **V** (verified: read in a named source, or measured) or **I** (inferred),
with its source:
- **[A]-[F]**, the investigations' reports, in build/archive/v9k/A.md to F.md (local and git-ignored, like all of
  build/). Each report names its own sources and keeps its scripts (A_data, C_tools, D_reuse_split*.py, F_probe):
  - [A] the arcade's video: MAME 0.289's dec0 driver, REA on the 68000 program, MAME measurements of maps 1-7;
  - [B] the V9990 and the R800's I/O: Yamaha's datasheet and Programmers Manual, openMSX 22's source;
  - [C] the mapping, the data, the medium and the sound, measured from the 68000 program and the rebuilt maps;
  - [D] the reuse: an inventory of msx/ and tools/ at a738881;
  - [E] the hardware and the tests: the makers' pages, openMSX 22, MSX-AI;
  - [F] a probe in openMSX 22: the FS-A1GT with the gfx9000 extension, headless, on the R800.
- **[PM]** Yamaha's V9990 E-VDP-III Programmers Manual; **[OM]** openMSX 22's source (tag RELEASE_22_0) and its
  installed machine and extension files; **[git]** this repository's history; **[L]** the ledger,
  [ARCADE_ANALYSIS.md](ARCADE_ANALYSIS.md).

## Verdict

**Feasible, as a separate edition in the V9990's P1 mode; what stands in the way is the hardware, not the design.**
P1 has what v1.0.0 lacks (V: [B], [F]): two tile layers with their own scroll, so the arcade's parallax returns in
maps 1, 4 and 5 (V: [A]); 125 hardware sprites at 16 a line, each one an arcade 16 × 16 cell, against v1.0.0's 8 a
line; 15-bit colour; and ports that the R800 reaches without the turbo R's VDP throttle (1.92 µs a byte in openMSX,
against 8.66 to the V9958; V in openMSX: [F]; I on a real turbo R, risk 1). Every place where v1.0.0's logic waits
for the VDP goes (I: [D]), and the R800 already runs v1.0.0's capped logic at the arcade's pace (V: [D]; I with the
arcade's crowds, which no R800 profile has measured). It is not the arcade exactly (V: [A], [B], [C]): 212 lines, as
in v1.0.0; one 15-colour bank per layer (1-7 % of the front's pixels visibly off); the sprites' palettes merged per
scene; no text layer, so the HUD becomes a band or sprites; and the arcade's crowds still pass 16 sprites on a line in
17-46 % of the frames of maps 2, 3 and 5, so props move into the front layer and smaller caps stay there (I). About a
third of the game's code (the arcade's logic nearly whole, the platform and the sound) and two thirds of the tools carry
over; a renderer of 6-10 K lines replaces about 57-67 K (I: [D]). The work is about 22-36 working days in twelve steps,
3-5 weeks (I). The blockers are practical (V: [E]): the user owns no machine that runs the edition (no turbo R, no
V9990), V9990 boards are scarce and only second-hand or self-built, and openMSX models neither the V9990's waits nor
its real timing. The project's rule that candidates are tested on the user's own machines therefore needs a decision
before the work starts (decision 2).

## What the edition is

- **A separate ROM for the turbo R with a V9990, and nothing else** (the user, 2026-11-30; V: BRIEF_v9k.md):
  - the R800 and a V9990 at I/O 60h-6Fh;
  - nothing of the MSX2 or MSX2+, and nothing of the V9938/V9958 drawing;
  - the turbo R's own V9958 shows only a message (the picture is on the V9990's output) and keeps pacing the sound (I).
- **v1.0.0 stays the baseline edition** for every MSX2, MSX2+ and turbo R, unchanged (V: brief). The edition adds a
  version; it replaces nothing.
- **The user's exception to a workspace rule.** The workspace makes the MSX2 (V9938) the mandatory baseline and forbids
  MSX2+-only ports (V: msxports/CLAUDE.md). The user chose this exception for this edition only (V: brief). It belongs
  in the workspace's and this game's CLAUDE.md when the work starts (I; decision 8).
- **The aim** (V: brief): the arcade's fidelity:
  - its two tile layers (the parallax that v1.0.0 joined into one picture);
  - its sprites without the 8-a-line limit;
  - its colours;
  - its pace.
- **What it takes from v1.0.0** (I: [D]):
  - the arcade's logic as ported from the 68000 program;
  - the platform and the sound;
  - most of the tools;
  - the turbo R's work that is logic: the R800's switch, the magnets.
- **What does not change** (V: msxports/CLAUDE.md): it is free of charge; it keeps the original's names and credits; it
  never claims to be official; removal requests are honoured; the port's own work is MIT.
- **The minimum hardware** goes into its README (Requirements) and into every release's notes (V: msxports/CLAUDE.md).

## The arcade against the V9990

The arcade draws **three** tile layers, not two (V: [A]):
- a back layer, drawn opaque;
- a front layer;
- an 8 × 8 text layer above the sprites, which carries the HUD, the round texts and the shutter.

P1 is the edition's mode (see "The architecture"). Here is how each part of the arcade's picture lands on it.

| Part | The arcade | V9990 P1 | In the edition |
|---|---|---|---|
| Picture | 256 × 240 at 57.44 Hz (V: [A], MAME's listxml) | 256 × 212. Its own frame is about 59.9 Hz (NTSC: 59.92 computed in [B], 59.935 measured in [F]) or 50.2 Hz (PAL). Only the bitmap overscan modes show 240 lines (V: [B], [C], [F]) | **Approximated.** 28 lines fewer, as in v1.0.0. v1.0.0's camera rule keeps RoboCop in view (I: [C]) |
| Back layer | 16 × 16 tiles on a 512 × 512 ring, drawn opaque (pen 0 is the backdrop). It scrolls at 1/4 of the front's speed in maps 1, 4 and 5. It is empty or black in maps 2, 3 and 6 and in map 7's first stretch (V: [A], [C]) | Layer B: 8 × 8 patterns on a 512 × 512 ring, with its own X and Y scroll by single pixels. Its pen 0 shows the backdrop colour (V: [B], [F]) | **Kept**: the parallax returns. Its colours fit one bank: mean ΔE ≤ 1.1, none over 10 (map 5's dark back 3.8, from the 5-bit depth) (V: [C]) |
| Front layer | 16 × 16 tiles on a 512 × 512 ring, each tile with its own palette: 9-16 palettes and 48-97 colours a map (V: [C]) | Layer A: one bank of 16 (15 colours + transparent) for the whole layer. A name entry has no palette bits and no flip bits (V: [B], [F]) | **Approximated.** Mean ΔE 1.1-3.7, with 1-7 % of the pixels over ΔE 10. A second bank below a chosen line brings that to 0-2 % where a map's colours split by height (V for the errors: [C]; I for the band) |
| Text layer | 8 × 8 chars above the sprites: the HUD (rows 2-5 and 29-30), the round texts, and the shutter's comb (66 frames each time it runs) (V: [A]) | None (V: [B]) | **Approximated.** The HUD becomes a band or sprites (decision 4). The texts go on layer A in the screens between rounds. The shutter becomes a wipe made with line interrupts, documented as a difference (I) |
| Sprite size | 16 × 16 cells at 4 bpp, in columns of 1, 2 or 4 (V: [A]) | 16 × 16 at 4 bpp (V: [B]) | **Kept**: one cell becomes one sprite (I: [C]) |
| Sprite counts | Up to 141 cells and 102 entries a frame, and up to 36 cells on one line. A line passes 16 in 17.0 / 27.2 / 45.5 % of the frames of maps 2 / 3 / 5, and in at most 1.6 % elsewhere (V: [A]) | 125 a frame, 16 a line. Disabled sprites count toward the 16 (V: [B], [F]) | **Approximated.** Kept wherever a line holds 16. Elsewhere, props move into layer A and caps apply (I). v1.0.0 allows 8 a line |
| Flip | X and Y on every entry (V: [A]) | None (V: [B]) | **Kept** through mirrored copies made when a map loads. v1.0.0 already mirrors at upload with a bit-reverse table (V: FULL_PORT_PLAN.md F5a; I for the edition) |
| Sprite order | The last entry is on top. All sprites are above both playfields and under the text (V: [A]) | The first entry is on top. Each sprite is in front of layer A or behind it (V: [B]) | **Kept**: the table is written in reverse (I) |
| Flash | A blink bit at 28.7 Hz (V: [A]) | A disable bit (V: [B]) | **Kept**, in software (I) |
| Sprite colours | 16 palettes of 16. At most 5-10 of them in a frame by map (3.3-6.9 on average), up to 93 colours (89 at 15 bits) (V: [A]) | Each sprite picks 1 of the 4 banks, which the layers use too (V: [B]) | **Approximated.** RoboCop's palette 0 is exact in a bank of its own. The scene's enemies are merged into another. Layer B's bank is free for sprites where no back layer shows (I: [C]) |
| Colour depth | 24-bit, xBGR_888 (V: [A]) | 15-bit (V: [B]) | **Kept.** Rounding merges 3-9 % of a frame's colours (V: [A]) |
| Colours on screen | 100-144 (V: [A]) | 61 (4 × 15 + the backdrop), more with palette writes between lines (I: [B]) | **Approximated.** v1.0.0 has 16 |
| Pace | Logic at most 28.72 Hz (one tick every two VBLs); 18-27 Hz measured in play (V: [A]) | Frames as above | **Kept.** v1.0.0's tick at the arcade's pace, with a picture every tick (I: [D]) |
| Priorities | The layer swap bit is never set in play. Sprite palettes 8-15 go behind the front only in the attract's title sequence (V: [A]) | A/B order by screen region, and a behind-A bit for each sprite (V: [B]) | Not needed in play (I) |

- **Map 7 scrolls vertically** (V: [A]). P1's layers scroll both ways by registers. A row of the name table is
  contiguous, so it is cheap to write (I: [B]).
- **The back layer later in the maps.** Map 7's back blocks have colours in the program (V: [C]), but [A]'s sample saw
  none move apart from the front. Whether map 7 or map 2 shows parallax further in is unmeasured (I).
- **The arcade's own pace drops** in heavy scenes. The 18-27 Hz average counts the frames with RoboCop on screen, the
  shutter's idle frames included (V: [A]). The edition keeps the arcade's ceiling, not its slowdowns (I).

## The architecture

### The mode: P1

- **What P1 has** (V: [B], [F]):
  - 256 × 212 pixels;
  - two layers, A and B, of 8 × 8 patterns on 64 × 64 name tables (512 × 512 pixels);
  - 13-bit pattern numbers: 8,160 patterns for A and 7,680 for B;
  - 125 sprites;
  - 64 palette entries of 15 bits, in 4 banks.
- **Why not the other modes** (I: [B], [C]):
  - P2 has one layer, 512 pixels wide.
  - The bitmap modes have only 2 cursors of 32 × 32 at 1 bit for sprites. Every object would be drawn by the
    command engine again, as in v1.0.0: the approach this edition leaves behind.
- **Still pictures** (the title, the story) may use the bitmap mode B1 where that is simpler (I).

### VRAM for a map (512 KB)

| Range | Contents | Mark |
|---|---|---|
| 00000h-3FDFFh (layer A's area) | The front's patterns: at most 40 KB (map 1). The HUD's and the texts' characters: a few KB. Two sprite pattern windows of 32 KB each; R#25 shows one of them | V for the map ([B], [F]); V for the sizes ([C]); I for two windows |
| 3FE00h-3FFFFh | The sprite table: 125 entries of 4 bytes | V: [B], [F] |
| 40000h-7BFFFh (layer B's area) | The back's patterns: at most 7.5 KB | V: [B]; [C] |
| The free part of both areas | The map's sprite cells and their mirrored copies, about 350-400 KB free. A map shows 321-495 distinct cells (40-63 KB); all 2,282 of the game take 292 KB | I: [C]; V for the counts: [A], [L] |
| 7C000h and 7E000h | The name tables of A and B, 8 KB each | V: [B], [F] |

Every map fits with room to spare (I: [C]).

### The renderer: 6-10 K lines (I: [D])

- **The driver**, about 1 K lines: the mode, the palettes, VRAM through the ports, and the command engine for the full
  screens and the cell copies.
- **The layers**, 1.5-2.5 K lines:
  - v1.0.0's map writers, which follow the arcade's column-by-column writes (map_put_front, map_put_back), become
    name-table writers: 2 × 2 entries an arcade tile, and one set of patterns for each pair of tile and palette
    (I: [C]);
  - the scroll registers are written each tick;
  - map 7 writes rows instead of columns.
- **The sprite pass**, 2-4 K lines:
  - Each object's frame becomes table entries (a pattern slot, a bank, X, Y), in the arcade's order reversed.
  - Unused entries are parked below the picture; [F] parked them at Y = 220 (V).
  - A count per line and a lost counter feed the checks, so an overflow is always seen, never silent (I).
  - **The window**: P1 shows 256 sprite patterns at a time (V: [B]), and a frame needs at most 141 cells (V: [A]).
    Cells missing from the window come from the map's store in one of two ways:
    - copied by the command engine. LMMM takes about 0.33 ms a cell with the display on in openMSX, and runs beside
      the CPU (V for the rate: [F]; I for the use);
    - or uploaded by the R800: about 0.37 ms a cell from RAM. A P1 sprite pattern is 16 runs of 8 bytes, each with
      its own 4-OUT address set-up: 192 OUTs at [F]'s 1.92 µs (V for the rate: [F]; I for the count: [B]).
  - Two windows, switched at the V9990's blank, keep a tick's changes out of the frame on show (I).
- **The HUD**, 0.3-0.5 K lines: see decision 4.
- **The screens**, 1-2 K lines: the front, the texts between rounds, the bonus rounds, the ending and BEST PLAYERS.

### The R800 and the V9990's ports

- **No throttle at 60h-6Fh in openMSX.** openMSX's turbo R delays only ports 98h-9Bh, by the S1990's VDP throttle:
  62 R800 cycles, "based on measurements on real HW" (V: [B], VDPIODelay.cc and MSXCPUInterface.cc; measured in
  [F]).
- **Measured in openMSX** (V: [F]):

  | CPU | Transfer | µs a byte |
  |---|---|---|
  | R800 | OTIR to 60h (V9990 VRAM) | 1.92 (509 KB/s, 8.7 KB in a 60 Hz frame) |
  | R800 | OTIR to an unused port | 1.92 |
  | R800 | 16 unrolled OUTIs to 60h | 1.98 |
  | R800 | OTIR to 98h (V9958 VRAM) | 8.66 |
  | Z80 | OTIR to 60h | 6.46 |

  [B]'s 1.54-1.68 µs came from the instruction table's 11-12 cycles. The measurement is the figure used here.
- **The V9990 needs no software waits, if its board wires /WAIT.** The chip's /WAIT output holds the CPU while the
  VDP is busy (V for the chip: [B], the datasheet p. 5 and [PM]). That the boards wire it to the bus and that the
  turbo R honours it on R800 I/O cycles is unverified (I: [B] R2; risk 1). openMSX models no /WAIT, so its figures
  are lower bounds (V: [B]).
- **Upload code and data live in the turbo R's RAM.** Each R800 access to a cartridge slot costs 2-3 more cycles
  (V: [B], R800.hh). v1.0.0 already copies its fixed code into RAM (V: [D], turbor.asm code_to_ram).
- **A tick's traffic**, when something changes (I: [B]'s budget at [F]'s rate):

  | Item | Bytes | Time |
  |---|---|---|
  | The sprite table | 500 | about 1 ms |
  | A name-table column (28 entries, each with its address set-up) | about 170 OUTs | about 0.3 ms |
  | A palette | 192 | about 0.4 ms |
  | **All** | | **2-4 ms of a 34 ms tick** |

  Cells copied by the command engine cost the CPU only the command's set-up.
- **If a real turbo R throttled 60h-6Fh as it does 98h-9Bh** (open, risk 1), the same traffic would take about
  7-8 ms a tick. That is still affordable, because the cells come from VRAM, not through the port (I).

### The holds that go

| Where v1.0.0's logic waits on VRAM (V: [D], with its code references) | With the V9990 (I: [D]) |
|---|---|
| cg_hold: map 7's ridden lift waits for its cage's picture, up to 24 ticks | The cage becomes sprites or tiles, placed every picture from the lift's y |
| cam_ready38: the tick waits for the camera's page (V9938 only) | Gone: the layers scroll by registers |
| cya_held, tk_more: the vertical camera's rows | Gone, or a row upload at the blank |
| FF_SH, FF_JOB, FF_REC, FF_Q: maps 6-7's fighters' cells on the pages | Name-table writes or sprites, from FF_MP at the blank |
| sd_meet and its boxes: a solid's cell waits under a VDP picture | Gone: there is no shared bitmap. mcell_far.asm goes |
| ed_job's single command channel (143 references) and rb_lend | Gone: each object is a set of sprites in one pass a picture |
| cgmeet.inc, rjcmeet.inc: who may draw over whom | Gone: layers and sprites do not overwrite each other |
| Map 6's page parking (x_b6_rv) | Gone |
| Item D's repairs (x_pv_run, x_pv_fix) | Sprites |
| vdp_wait and vdp_busy (118 references); feed_step and vpoll (10 call sites, 8 of them in the tick) | Gone: the tick runs straight, and the uploads happen at the blank |
| fr_wait, hold_go, en_wait (34 references) | Re-hooked to the V9990's blank |

- **The proof** (V for the method: [D], rend1_plan.md section 5; planned, not built):
  - mask_render.txt would list the render bytes, and a render lint would fail any other reader. Both belong to
    REND1's first step (R1), which was never merged: tools/gate has no mask_render.txt (V);
  - trram compares the logic's RAM tick by tick against an oracle, with the opened holds as the only allowed partings.
  The oracle is v1.0.0 on the FS-A1GT, fed the same inputs (I).
- **Why it needs the proof** (V: [D], bnd1.md 4): removing cam_ready38 alone (lab 79) killed RoboCop at a lift on
  round 8 (map 6). Each hold goes with its whole chain.

### Interrupts and the tick

- **The V9990's interrupts.** It raises VI (vertical blank), HI (a chosen line) and CE (command end). openMSX ties all
  three to the MSX's /INT, and the IM 1 handler reads and clears port 66h (V: [B]). How the GFX9000 wires its INT0 and
  INT1 pins is not known (I: [B], R2). The edition therefore takes one combined interrupt and reads both chips' flags
  (I).
- **The tick runs on the V9990's VI.** The scroll registers, the window switch, and the name-table and palette writes
  all land in its blank, so a picture never tears (I: [D]).
  - The V9990's timing is set by its own R#7, apart from the MSX's (V: [B]). The edition uses NTSC timing, about 59.9 Hz:
    both turbo Rs are Japanese machines (V: region jp in [OM]'s files; I for 60 Hz).
  - v1.0.0's pacing keeps one tick at most every two frames, as the arcade's one every two VBLs (V: [A] for the
    arcade; I for the edition).
- **The PCM effects keep v1.0.0's pacing** on the V9958's line interrupts, which run whatever that chip shows (I: [C],
  [D]). Its VBL interrupt is switched off. The two chips' frames are not locked together, and the sound does not need
  them to be (I).
- **The HUD band** (decision 4) uses the V9990's HI (I).

### The medium and its budget

| Part | Size | Mark |
|---|---|---|
| Tile layers, all maps (1,376 pairs of tile and palette × 128 bytes) | at most 172 KB | V for the counts, I for the bound: [C] |
| Sprite cells, one facing (2,282 distinct) | 292 KB | V: [C], [L] |
| Text characters (the whole set) | at most 35 KB | V: [C] |
| Block maps and blocks | about 40 KB | I: [C] |
| Effects PCM (v1.0.0's, 7,849.9 Hz, 8-bit) | about 416 KB | V: [C], ROM_BUDGET.md |
| Tunes, code, the title and the pictures | 0.2-0.4 MB | I: [C] |
| **Total** | **about 1.15-1.35 MB before compression, as listed; 1.45-1.65 MB if the mirrored copies are stored too** | I (the rows' sum) |

- **The medium: a 2 MiB Konami SCC MegaROM, as v1.0.0** (I: [C]).
  - It leaves about 0.7-0.9 MB of the 254 usable banks (2,032 KB) to spare, or 0.4-0.6 MB with stored mirrored
    copies (I; the bank count: [C]).
  - The mapper, the bank tools (mkrom, the bank budget, ZX0) and the sound engine stay.
  - It needs no loader.
- **Slots.** Both turbo Rs have two cartridge slots (V: [OM], Panasonic_FS-A1ST.xml and Panasonic_FS-A1GT.xml): one
  for the ROM's device and one for the V9990 board. tnCart emulates MegaROMs and the SCC beside its V9990 (V: [E]), so
  a board of that kind might need only one slot (I; [E] did not verify that its mapper takes a 2 MiB Konami SCC ROM).
- **Disk is possible but weak** (I: [C]):
  - it needs 2-3 disks of 720 KB, or an SD card under Nextor;
  - the FS-A1ST's 256 KB of RAM cannot hold the 416 KB of effects;
  - without a cartridge there is no SCC.
- **Larger mappers** (up to 4 MiB) are needed only if stored mirrored copies or richer fronts pass 2 MiB, and they lose
  the SCC (I: [C]).

### The sound

- **v1.0.0's engine, unchanged** (I: [C], [D]).
  - Music on the PSG and the SCC. Every effect as recorded 8-bit PCM through an SCC channel used as a 32-sample ring,
    refilled at line interrupts (V: [C], SOUND_PLAN.md).
  - The R800 path is the one v1.0.0 already runs on the turbo R (V: [D], sound.asm). The Z80 machines' synthesised
    SCC effects go (I).
- **The turbo R's PCM** (port A4h) has no buffer and no timer: the CPU writes every sample, 127 µs apart at v1.0.0's
  rate (V: [C], MSXTurboRPCM.cc). It suits the front's voice and the title, not play (I).
- **MSX-MUSIC** is built into both turbo Rs (V: [OM]'s machine files; [C]). Its nine FM voices are closer to the
  arcade's YM3812 than SCC wavetables (I). It is an optional later step, as SOUND_PLAN.md already lists it (V: [C]).

## The reuse plan

| Part (D's classes) | Modules | Lines today (V) | Kept (I) | Rewritten or dropped (I) |
|---|---|---|---|---|
| L, the arcade's logic: RoboCop, enemies, bullets, the bosses' logic, solids, lifts, the flow | 27 | 15,984 | 13.6-14.4 K (85-90 %) | 1.6-2.4 K: its calls into the renderer, the enemies' slots |
| M, logic and drawing in one module: the bosses' sets, the fighters, the screens, the HUD | 25 | 38,081 | 13.3-19.0 K (35-50 %) | 19.0-24.8 K |
| R, the V9938/V9958 renderer | 47 | 36,967 | 0-2 K, as the new renderer's inputs | 35-37 K |
| P, the platform: banks, frame, interrupts, input, the RAM map | 29 | 6,390 | 4.0-4.8 K | 1.6-2.4 K: the interrupts, the VDP's set-up |
| S, the sound | 1 | 2,189 | 2.1 K | about 0.1 K: the PCM's pacing |
| T, the turbo R's switch | 1 | 105 | 0.1 K | 0 |
| **The game** (without the labs) | **130** | **99,716** | **33-42 K (33-43 %)** | **57-67 K, replaced by a 6-10 K renderer** |

All counts and estimates are [D]'s.

- **A recount for this file** found 104,004 lines in the same 135 files, labs included, against [D]'s 104,139 (V). The
  0.1 % gap changes nothing.
- **By module** (I: [D]): about 55 kept, 25 split and 47 dropped.
- **The turbo R's work** (V/I: [D]):
  - kept: turbor.asm (the R800's switch and the fixed code in RAM), about 30 cpu_r8 branches (the flag becomes a
    constant), the magnets' logic (magnet.asm, 400 lines) and the R800's PCM path;
  - dropped: MAG 2's strips (3,457 lines), the R800's timed split, the stair flights in front (pieces_r8) and TRB1.
- **The MSX compromises the edition can undo** (V for where, I for what: [D] section 5):
  - the number of thugs at once (a parameter);
  - the enemies' two block-swapped slots: "a large rewrite of enemies.asm" (SPEED_PLAN.md 2.4), the largest logic
    change of the edition;
  - ED-209's boxes at 80 %, the motorcycle's pictures at 90 %, the crates' explosion at 2/3;
  - the caps and switches (M5_CAP, RBV, FF_SLOTS, MAGNETS, MG_SLIDE, PC_R8MAPS, SCCFX_ON);
  - the cadence of 1-4 ticks a picture;
  - the crates drawn into the map's tiles.
- **The tools** (V for the counts, I for the classes: [D]): 236 files and 51,921 lines. 62-69 % of the lines outside
  the one-off studies carry over:
  - **kept:**
    - the arcade side: the MAME scripts, levelmap, spawnlist and the tick models (10,447 lines);
    - the sound converters (2,469 lines);
    - the gate's runs, queues and logic analysers (7,497 lines). Their 11 reads of the VDP move to the V9990's
      debuggables;
    - profiling (1,051 lines) and process (345 lines);
  - **adapted:** the build tools (4,341 lines);
  - **rewritten:**
    - the picture checks (4,289 lines). checkframe's picture model alone is 1.5-2.5 K new lines;
    - the converters' MSX outputs (13,193 lines in 43 files, about 8-9 K of them touched): P1 patterns, sprite cells and
      15-bit banks, instead of SCREEN 5 pictures, OR pairs and pictures for VDP commands.
- **The order** (I: [D]): the logic/render split first (K1); then the renderer, which reads only the logic's wanted
  states (K2-K9); the caps last (K10).

## The hardware and the testing

### What a player needs (the README's Requirements)

- **A Panasonic turbo R:** the FS-A1ST (1990, 256 KB) or the FS-A1GT (1992, 512 KB) (V: [E], [OM]).
  - They are the only turbo R models, so a player buys one second-hand (I).
  - No FPGA turbo R was found (V for the search; I that none exists: [E]).
- **A V9990 at I/O 60h-6Fh** (V: [E]):
  - a Sunrise GFX9000 (1994) or Video9000 (1997), second-hand;
  - a Tecnobytes Powergraph, sold in batches until 2020; the maker's site did not resolve on 2026-11-30;
  - a TRH9000, open hardware built by its owner. It needs an old-stock V9990 chip, and selling it without the author's
    authorisation is prohibited;
  - or an FPGA board with "limited V9990 support": tnCart "probably works", and HRA!'s V9968 cartridge is still in
    development.
- **A display for that board's own output**, besides the turbo R's own (V: [E], for each product):
  - 15 kHz RGB, composite or S-Video on the classic boards;
  - DVI 720 × 480 on the FPGA boards.

  The edition says so on the turbo R's own screen (I).
- **A 2 MiB Konami SCC cartridge device** for the ROM, as for v1.0.0 (I: [C]).

### What the user owns: none of it runs the edition (V: [E])

| Device | What it is | Runs the edition? |
|---|---|---|
| SX-2 | An MSX2+ FPGA (OCM-PLD) with turbo modes of 5.37/8.06 MHz; no R800, no V9990 | No. With a V9990 board in a slot it could test the V9990 side at Z80-class speed (I) |
| MSX Pico+ | A ROM cartridge: 16 MB of flash, Konami SCC | No. In a turbo R it could carry the ROM (I) |
| PicoVerse 2350 | A ROM cartridge | No. It is a medium only (I) |
| MSX2 Hotbit | An MSX2 with a V9938 | No |

### The openMSX set-up (V: [F] unless marked)

- **The machine.** openMSX 22 has both turbo Rs and the gfx9000 extension (V: [E]). MSX-AI's boot has no turbo R
  profile, so the probe booted the `basic` profile and then ran `machine Panasonic_FS-A1GT` and `ext gfx9000` in Tcl.
  The gate's runs need the same switch (I).
- **The debuggables** read back every byte the probe wrote: `Sunrise GFX9000 VRAM` (524,288 bytes), `Sunrise GFX9000
  regs` (64) and `Sunrise GFX9000 palette` (256: R, G, B, 0 per entry).
- **No picture.** MSX-AI's headless openMSX runs with `renderer none` and `videosource none`: no V9990 picture and no
  screenshot. MSX-AI's own screenshot decodes V99x8 screens only (V: [E]).
- **openMSX's gaps** (V: [B], [E], [F]):
  - no /WAIT, and no VRAM access slots for the CPU;
  - ADVN and CMMK are not implemented;
  - VRAM is not random at power-on: 00h and FFh every 512 bytes;
  - P1's command coordinates are marked TODO in the source (the pitch was measured at 128 bytes);
  - the high byte of the vertical-scroll split is "still wrong";
  - a display-off write to R#8 takes effect only at the next frame.
- **The edition's answer** (I): it avoids ADVN and CMMK, clears every VRAM area it shows, and keeps the command engine
  to plain fills and copies.

### The checker (I: [E], [F])

1. **Dump** at the V9990's blank: the VRAM tables in use (the patterns in use, the name tables, the sprite table), the
   registers, the palette and the RAM. A full VRAM dump is 512 KB, so dense dumps take only the tables.
2. **Render** with a new tools/v9990screen.py, grown from [F]'s render_p1, which transcribes openMSX 22's
   V9990P1Converter: both layers with their scroll, the priority regions, and the sprites with the 16-a-line rule and
   their banks. About 300-600 lines.
3. **Expect** the picture from the conversions: the two layers at their own cameras, the sprites from the arcade's
   list, and the HUD.
   - checkframe's zero-glitch comparison and its frame-to-frame coherence keep their rules.
   - Its V9938/V9958 model (bands, OR sprites, R#18, page flips) goes.
4. **Ground truth** for the renderer:
   - [F]'s known test patterns;
   - and once, openMSX's own V9990 picture. That needs a real renderer. openMSX run with SDL's dummy video driver,
     as MAME runs here (`SDL_VIDEO_DRIVER=dummy`), might give one without a window; this is untested (I). A window
     would need the user's leave.

### Real hardware and the release rule

- **The rule.** The user tests candidates on their own machines, and a product is tested on a freshly powered machine
  (V: msxports/CLAUDE.md). For this edition the user owns no machine that runs it (V: [E]).
- **Three ways** (I: [E]):
  - (a) buy a second-hand turbo R and a V9990 board;
  - (b) a tester who owns the set-up;
  - (c) candidates marked "tested in openMSX only". This carries the risk of faults that only real hardware shows,
    since openMSX does not model the V9990's timing (V: [E]). v1.0.0 met such faults on real machines (V:
    PORT_PLAN.md, "Real machines").
- **The first thing to run on real hardware** (I) is K0's probe ROM. It settles the three facts that openMSX cannot:
  - the S1990's delay, if any, on ports 60h-6Fh;
  - the V9990's /WAIT at R800 speed;
  - P1's command timing.

  It also checks the HUD band's split and a sprite-disable written mid-frame.

## The effort

**The MSX2 port's history** (V: [git], PORT_PLAN.md, FULL_PORT_PLAN.md): it went from the study (2026-11-06) to v1.0.0
(2026-11-29) in 24 days and 1,866 commits, 1,526 of them without merges. 1,200 of the commits (64 %) came in the last
eight days, 11-22 to 11-29.
- Level 1 came first (milestones M1-M4, from 2026-11-06; test60 on 2026-11-11).
- Map 2 followed (2026-11-13 to 11-17), then the bonus round (11-18 to 11-19) and map 4 (11-18 to 11-21).
- Maps 3, 5, 6 and 7, the second bonus round and the ending came mostly between 11-22 and 11-28, partly side by side.

These spans come from the merges' subjects and are approximate.

| Step | Work | Working days (I) | The MSX2 port's nearest step |
|---|---|---|---|
| K0 | The bench: the turbo R + GFX9000 boot in the gate, the V9990 dump, tools/v9990screen.py, and a probe ROM for real hardware | 1-2 | The study's set-up and M1's first ROM, 2026-11-06 |
| K1 | The logic/render split on v1.0.0: mask_render, the render lint, trram against v1.0.0 on the FS-A1GT; an R800 profile by part (spdprof) | 2-3 | None: new |
| K2 | Map 1 on the V9990: the driver, both layers and the parallax, the sprite pass and its windows, the banks, the HUD, the tick and the PCM, the converters' P1 outputs, the checker's model | 4-6 | M1-M4, level 1 complete: 2026-11-06 to about 11-11 |
| K3 | Map 2 and the first bonus round | 2-3 | 2026-11-13 to 11-19 |
| K4 | Map 4: the magnets become sprites or tiles | 2-3 | 2026-11-18 to 11-21 |
| K5-K8 | Maps 3, 5, 6 and 7, and the second bonus round | 6-10 | 2026-11-22 to 11-28 |
| K9 | The ending, BEST PLAYERS, the title and the front on the V9990 | 1-2 | F13 |
| K10 | The crowds: the enemies' slots rewritten, the caps set per map, props moved into layer A | 3-5 | None: v1.0.0 kept its caps |
| K11 | A release candidate: the README's Requirements, the notes, the hardware test | 1-2 | 2026-11-29 |
| | **Total** | **22-36: about 3-5 weeks** | 24 days, from nothing |

- **Why it is not much shorter than the MSX2 port** (I):
  - Each map is shorter, because the logic, its audit against the arcade and the speed work are done.
  - But the renderer, the converters' outputs, the checker and the holds' proofs are new.
  - And the crowds' rewrite is work v1.0.0 never did.
- **The first sight of the edition:** map 1 on the V9990 in openMSX, after K0-K2, about 7-11 days in (I).
- **What could move the estimate** (I):
  - [D]'s split of the mixed modules, by about 10 points either way;
  - the crowds of the bosses, the bonus rounds and the later parts of each map, which are unmeasured;
  - real-hardware findings, which can add steps after K11, as they did for v1.0.0.

## The risks

1. **The real rates and waits** are open: [B]'s R1-R4 and [F].
   - Does a real turbo R slow ports 60h-6Fh?
   - Do the boards wire /WAIT, and does the R800 honour it?
   - How many VRAM access slots does P1 leave the CPU during display?
   - What is P1's real command timing?

   The design keeps the CPU's port traffic small, so even a throttled port stays affordable (I; see "The R800 and the
   V9990's ports"). K0's probe ROM answers these questions on the first real set-up.
2. **No machine to test on** (V: [E]): decision 2.
3. **openMSX's V9990 gaps** (V: [B], [E], [F]): no waits or access timing, two missing commands, a fixed power-on
   VRAM, and P1's command mapping marked TODO. The edition avoids or clears around each of them (I). Faults that only
   real hardware shows stay possible.
4. **The checker is new** (I: [E], [F]). Its renderer transcribes openMSX's, so a transcription error would hide
   faults. It is checked against known patterns and, if possible, once against openMSX's own picture.
5. **Lifting the holds changes the logic's run** (V: [D], lab 79). Each hold goes only with K1's proof against
   v1.0.0.
6. **Crowds over 16 a line** (V: [A], [C]):
   - in 17-46 % of the frames of maps 2, 3 and 5;
   - up to 36 cells on one line;
   - more than 125 cells in 1.85 % of map 5's frames.

   The bosses, the bonus rounds, map 5's crowd and the later parts of the maps are unmeasured (I). Props move into
   layer A; caps per map cover the rest. Flicker is barred by the workspace's zero-glitch rule.
7. **The sprite palettes a frame** were measured by [A] in each map's first stretch, every 8th frame: at most 5-10
   palettes and 44-89 colours at 15 bits a frame, 3.3-6.9 palettes on average (V: [A], A_data). The boss fights, the
   bonus rounds and the later stretches are unmeasured (open). They decide how much the enemies' colours merge into
   the 2-3 banks the sprites get. One MAME count of those scenes settles it in K2.
8. **The enemies' slots** (V: [D]). More thugs at once means rewriting enemies.asm's block-swapped slots. That is the
   largest logic change, and it needs its own trram proof.
9. **Two chips' interrupts** (I: [B], [D]). The tick runs on the V9990 and the PCM on the V9958, unsynchronised, with
   the board's interrupt wiring unknown. The design takes one combined interrupt and reads both chips.
10. **The audience** (V/I: [E]). A player needs a second-hand turbo R, a scarce V9990 board and a second display. The
    edition will have few players.
11. **The FPGA boards' fidelity is unmeasured** (I: [E]). tnCart says the V9990 "probably works". It cannot be listed
    as supported until the edition is tested on one.
12. **Decisions to take again** (V: [D]): the user settled several looks and caps for v1.0.0 (the frozen title,
    HUD layout C, the caps, the palettes' looks). Each needs the user's word again for the edition.

## Corrections to earlier records (V)

- **The palette depth.** [L]'s inferred "12-bit palette" is out of date: MAME's driver sets xBGR_888, 24-bit (V: [A]).
  The ledger should be corrected.
- **The parallax ratio.** [MSX_FEASIBILITY.md](MSX_FEASIBILITY.md), stage 3, says that the back layer moves at half the
  front's speed. It moves at a quarter: the scroll sums give 4.0-4.04 (V: [A]). The ledger's "2 px / 1 px" is each
  layer's largest step, not the ratio (V: [A]).
- **The layer count.** The arcade has three tile layers (back, front, text), not two (V: [A]). The brief's "two tile
  layers" counts the playfields only.
- **The V9968.** A public source exists: HRA!'s V9968_Cartridge (in development, MIT) (V: [E]). openMSX 22 still does
  not emulate it, so it stays out of scope.
- **The upload rate.** [B]'s computed R800 rate (1.54-1.68 µs a byte) and [F]'s openMSX measurement (1.92 µs) differ.
  This file uses [F]'s.
- **The crowd percentages** of [A] (per frame: 17.0-45.5 % on maps 2, 3 and 5) and [C] (per second, by its maxima:
  3-79 %) use different units. They do not conflict (I).

## The decisions for the user

1. **Go or not.**
   - **Recommendation:** go, once decision 2 has an answer.
   - K0 and K1 need no V9990 hardware, and they settle the largest unknowns first: K0's probe ROM, as soon as a real
     set-up runs it, and K1's proof that the logic runs without its holds.
2. **Real hardware for the tests.** The ways are (a) buy a turbo R and a V9990 board, (b) a tester who owns them, or
   (c) openMSX only, said so in every release.
   - **Recommendation:** (b), or (a), before the first candidate. Develop in openMSX meanwhile.
   - (c) is not recommended. openMSX models none of the V9990's timing, and the workspace's rule asks for real
     machines.
3. **The repository.**
   - (a) This repository, on a branch of its own, with its own ROM name and tags. v1.0.x fixes merge into it. It is
     public from the start, as this repository is.
   - (b) A new repository forked at v1.0.0. It follows the workspace's one-repository layout and can stay private until
     the user opens it, but the logic forks.
   - **Recommendation:** (a), so that the logic keeps one history.
4. **The HUD.**
   - **H1:** v1.0.0's layout C, as a 12-line band under the play field. A line interrupt points layer A at the HUD's
     rows and turns the sprites off in the band, as v1.0.0's split does with R#8 (V for v1.0.0: msx/hud.asm,
     msx/isrfar.asm; I for the V9990).
   - **H2:** the HUD as sprites at the arcade's places over the play. It takes about 20-25 sprites, 5-7 on each HUD
     line, from the crowds' 16 (I: [C]).
   - **Recommendation:** H1. It costs no sprites, and the user chose it for v1.0.0. Previews of both if wanted.
5. **The title and the front.** v1.0.0's title is frozen (the user's rule).
   - **Recommendation:** v1.0.0's title converted unchanged for the V9990. A new title only on the user's order.
6. **The crowds.**
   - (a) v1.0.0's caps first, then raised map by map: props moved into layer A, and caps only where a line would pass
     16.
   - (b) The arcade's full crowds from the start, which puts the enemies' slots rewrite first.
   - **Recommendation:** (a). Either way flicker stays barred.
7. **The sound.**
   - **Recommendation:** v1.0.0's engine, unchanged.
   - MSX-MUSIC as an optional later step, and the turbo R's PCM for the front's voice, also optional.
8. **The rules and the name.**
   - Record the edition's target (turbo R + V9990 only, the user's exception of 2026-11-30) in msxports/CLAUDE.md and in
     this game's CLAUDE.md.
   - State its minimum hardware in its README and in every release's notes.
   - Choose its name.
   - **Recommendation:** do all three at the start of K0.

## Review (independent)

Reviewer V9K-R, 2026-11-30, who wrote none of the study. Checked against [A]-[F], A_data, BRIEF_v9k.md, git, the
code, ROM_BUDGET.md, SOUND_PLAN.md, rend1_plan.md, openMSX 22's installed machine files and MAME 0.289's dec0.cpp.

**What holds (V, re-checked).** The P1 mapping, the colour errors, the crowd counts, the reuse counts and the steps'
sums match their reports. The recount (104,004 lines in 135 files) is right. Both turbo Rs have two external primary
slots (Panasonic_FS-A1ST.xml, Panasonic_FS-A1GT.xml). dec0.cpp sets `xBGR_888` and `set_raw(12 MHz / 2, 384, 0, 256,
272, 8, 248)`. FULL_PORT_PLAN.md F5a has the bit-reverse table (CC00h). isrfar.asm turns the sprites off with R#8 at
the split. test60 is dated 2026-11-11. The verdict (feasible as a separate edition; the hardware is the blocker)
stands.

### Corrected in place

1. **The history's commits:** 1,866 to the tag v1.0.0, 1,526 without merges (V: `git rev-list`). The 1,872 counted
   a738881, six docs commits after the release.
2. **The sprite palettes a frame** (risk 7 and the "Sprite colours" row): [A] measured them on all seven maps' first
   stretches (A_data/map1-7.txt): at most 5-10 a frame, 3.3-6.9 on average, 44-89 colours at 15 bits. The text said
   "unmeasured on every map" (from [C], written without [A]'s data) and "3-10 at once".
3. **The medium's total:** the rows add up to 1,155-1,355 KB, not 1.2-1.7 MB. The upper end was [C]'s, which counted
   stored mirrored copies (+292 KB); this table makes them when a map loads. The spare is recomputed on [C]'s 254
   usable banks.
4. **Marks that said V for an inference:**
   - the R800 reaching 60h-6Fh without a throttle is V in openMSX only ([B] R3, [F]);
   - /WAIT holding the CPU is V for the chip only; the boards' wiring and the turbo R honouring it are I ([B] R2);
   - "the R800 already runs that logic at the arcade's pace" is V for v1.0.0's capped game only (finding 7);
   - "the proof": mask_render.txt and the render lint do not exist. They were REND1's first step (R1, planned
     2026-11-29), which was never merged (V: tools/gate has no mask_render.txt, and no tool names it).
5. **The R800's upload of a cell:** about 0.37 ms, not 0.25. A P1 sprite pattern is 16 runs of 8 bytes with a
   128-byte stride ([B] section 4), so each run needs its own 4-OUT address set-up: 192 OUTs at 1.92 µs. [F]'s
   0.25 ms was its own arithmetic on 128 contiguous bytes, marked I there.
6. **tnCart in one slot:** [E]'s caveat is restored: its mapper's size and type are unverified.
7. **The V9990's NTSC frame:** about 59.9 Hz (59.92 computed in [B], 59.935 measured in [F]), not 59.94.

### Findings, most severe first

**High**

1. **The PCM ring against the V9990's blank work (a missing risk).**
   - The claim: the uploads land in the V9990's blank, and the sound does not need the two chips locked (I).
   - What is missing: v1.0.0's effects ring is refilled at fixed V9958 lines (the VBL, 0, 50, 100, 150 and near 202)
     with the samples due by the next refill and only 5 ahead of the read point, a sample every two lines
     (V: SOUND_PLAN.md). That is about 0.6 ms of slack. The V9990's VI falls anywhere in the V9958's frame. A VI
     handler that writes the sprite table, a column and a palette (2-4 ms; 7-8 ms on a throttled port) with the
     interrupts off makes the SCC replay stale samples: clicks (I).
   - The fix: the blank's uploads run with the interrupts on, or the ring's margin grows. K2 measures the worst
     refill delay, and the checks gain a refill-latency check. Add it to the risks.
2. **How the user would test (missing and under-specified).**
   - The claim: three ways, (a) buy, (b) a tester, (c) openMSX only; K11's hardware test takes 1-2 days.
   - What is missing:
     - the user's own openMSX, with a window (the FS-A1GT, `ext gfx9000`, and its `videosource` setting switched to
       the GFX9000): the way the user can play and validate every candidate, as the working method expects, while
       no real set-up exists (I);
     - a partial bench with what the user owns: the SX-2 with a V9990 board (a used GFX9000 or Powergraph, or a
       self-built tnCart) runs K0's probe ROM at Z80 speed. It checks P1, the sprites, the HUD split, a mid-frame
       sprite disable, /WAIT and the power-on VRAM, but not the R800's port rate or the S1990 (I: [E]);
     - the lead time and cost of (a): a second-hand Japanese turbo R, a scarce V9990 board and a display for its
       15 kHz or DVI output. They fall outside the 3-5 weeks and may gate K11 (I: [E]);
     - for (b), a written protocol: the probe ROM's printed results, a video capture of the V9990's output, a run
       from a cold power-on. The "real picture" and "fresh machine" rules would then rest on the tester's evidence.
   - The fix: add these to "Real hardware and the release rule" and to decision 2. Make K0's probe ROM run on the
     R800 and on a Z80, and print its timings on the V9958's screen.
3. **The effort leaves out parts of v1.0.0's real history.**
   - The unit: 22-36 days give 3-5 weeks only at seven days a week (4.4-7.2 weeks of five). Say "days, seven a
     week, one agent at a time", so that decision 1 can weigh the cost against the budget.
   - The pace: v1.0.0's 24 days were not even. 1,200 of its 1,866 commits (64 %) came in the last eight days
     (11-22 to 11-29), when maps 3 and 5-7, the speed work and the fixes ran partly side by side (V: git). K5-K8's
     6-10 days stand for that stretch. Those maps hold the heaviest mixed modules (the crane, $2D, map 6's fight,
     the fighters, the cages), so 6-10 days is the low side (I).
   - K1's precedent is not "None". REND1 (rend1_plan.md) is the same logic/render split, planned for v1.0.0 on
     2026-11-29: R0-R6 at about 880 agent calls for the cages, the dome robots and the fighters alone, and its first
     step was never merged (V). K1 must build REND1's tools before its proof.
   - The loop: v1.0.0's steps were checked by test builds on the user's machines, and its late fixes came from
     them. The edition has no such machine (finding 2), and the 22-36 days hold no allowance for those fixes.
   - The fix: name REND1 as K1's precedent, widen K5-K8 (8-12 days), add a step for real-hardware findings after
     K11, and state the unit.

**Medium**

4. **The sprite window's refill is not in the budget.**
   - The claim: a tick's port traffic is 2-4 ms of 34 ms; the command engine's cells cost the CPU only the set-up.
   - What is missing: how many cells change each tick was never measured ([A] counted the cells on screen and the
     distinct cells a map). They bind the command engine, not the CPU. In openMSX, P1's LMMM with the sprites on
     moves about 12,950 dots a frame ([F]): about 50 cells a frame, 100 a two-frame tick. The 0.33 ms a cell is that
     frame's average; inside the display area a cell takes 0.69 ms ([B]'s table). The real timing is open (risk 1).
     With two windows, each window must receive every cell that differs from the frame two ticks earlier. [F] copied
     only inside layer A's area; a store in layer B's area needs P1's SX9 layer bit, whose mapping openMSX marks TODO.
   - The fix: a MAME count of the new cells a tick (against two ticks back) in the densest scenes before K2; a
     cells-a-tick line in the budget; the store in layer A's area where it fits.
5. **The fixed sprite table on a throttled port.**
   - The claim: a throttled 60h-6Fh would cost 7-8 ms a tick and stay affordable.
   - What is missing: P1's sprite table has one fixed place (3FE00h) and no second table to switch to, so it must be
     rewritten inside the V9990's blank, about 50 of 262 lines (3.2 ms), or the sprites tear. 500 bytes take about
     1 ms in openMSX but 4.3 ms at a throttled 8.66 µs a byte (I).
   - The fix: name it in risk 1: write only the changed entries, or order the writes behind the beam. K0's probe
     settles the rate before K2.
6. **H1's band has no place in layer A's name table.**
   - The claim (decision 4): a line interrupt points layer A at the HUD's rows.
   - What is missing: the VRAM table gives layer A's whole 64 × 64 name table to the arcade's 512 × 512 ring. [C]'s
     answer is a 256-line roll for layer A, which turns the "one to one" ring writer into a 256-line one in the maps
     that move vertically (map 7, and the block rows of 256 px elsewhere). The band would then change SCAY's high
     byte, the case openMSX's source calls "still wrong", so openMSX may not show what the hardware shows. With a
     12-line band the play field is 200 lines, 40 fewer than the arcade's, not 28.
   - The fix: settle the HUD's place in K0 (layer A at a 256-line roll; the HUD on layer B's name table inside the
     band; or H2), and test the split on hardware with K0's probe.
7. **The R800's time with the arcade's crowds** (marks fixed in place). The R800 runs v1.0.0's logic at 27.6-29.9
   ticks a second with its caps (one thug at once, M5_CAP, FF_SLOTS ...) and with the old renderer's CPU work
   included ([D] 4.1). The edition lifts the caps (K10), and no R800 profile by part exists ([D]). The fix: K1's
   spdprof run also profiles a lab build with the caps off (four thugs) on the densest maps, before K10 is planned.

**Low**

8. **The pace's ceiling.** One tick every two V9990 frames is about 29.96 a second, 4.3 % above the arcade's 28.72.
   v1.0.0 has the same on 60 Hz machines. "Kept" should say so; the turbo R's E6h timer could pace the tick exactly.
9. **The interrupt's wiring.** If a board leaves the V9990's INT pins unconnected ([B] R2), the design needs a
   fallback: polling P#5's VR bit, which [F] found works as a frame flag in openMSX.
10. **The effects' banks.** [C]'s 52 banks are test59's count (ROM_BUDGET.md; test89 had 52 too); the same file
    projected 69 for all 55 commands. Read v1.0.0's count from its bank map. The 52 banks include 104 KB of 2 KiB
    holes kept free by the MSX Pico+'s B800h rule, which v1.0.0 fills with its tile strips. The edition drops the
    strips, so it fills the holes with its own data or counts them as lost.
11. **A sprite window at 38000h** (where [F] put its sprite patterns) loses the last 4 lines of patterns 240-255 under
    the sprite table at 3FE00h. The two windows belong below 38000h.
