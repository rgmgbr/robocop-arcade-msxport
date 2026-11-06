# MSX2 / MSX2+ / turbo R feasibility — ROBOCOP arcade

Opened 2026-11-06. The question: can Data East's ROBOCOP (1988 arcade) be ported to the MSX2 (V9938,
the mandatory baseline), and what do the MSX2+ (V9958) and the turbo R (R800) add? This file holds
the plan, the measurements and, at the end, the verdict for each target. Findings about the original
go into [ARCADE_ANALYSIS.md](ARCADE_ANALYSIS.md).

## Decisions so far

1. **No coins** (the user's decision, 2026-11-06). The arcade's coin and credit logic is not ported.
   How a game starts and continues on the MSX is decided later.
2. **Repository**: local only until the verdict (the user's decision, 2026-11-06).

## Plan

The study stops after each stage for the user's review.

1. **Setup** (done 2026-11-06): the repository, MAME for the original's run time, REA's seed file
   pointed at this game.
2. **The board** (done 2026-11-06): the 68000 program in REA (vectors, main loop, video, sound
   and protection I/O); what the HuC6280 protection computes; the sound driver on the R65C02.
3. **The content**: the levels; tiles, sprites and palettes per level; the most objects on screen
   at once; colours per frame and sprites per line. Static analysis first, then MAME captures.
   Also a profile of the 68000's busy time by routine (MAME's trace over game-play frames).
   (Done 2026-11-06 for level 1's attract play; the other levels remain.)
4. **MSX prototypes** on headless openMSX: a level-1 scene in SCREEN 5, RoboCop in hardware sprites,
   the scroll cost (robocop2's measurements as the starting point), and a ROM budget. Then the
   verdict for each target.

## Stage 1: setup (2026-11-06)

- The user's set rebuilt for MAME 0.289 (`make set`), verified good (`make verify`).
- MAME 0.289 from Homebrew core runs the set headless; `make snap` saves snapshots at chosen frames.
  The first captures show the attract sequence and the title screen
  ([ARCADE_ANALYSIS.md](ARCADE_ANALYSIS.md)).
- Ghidra 12.1.4 offers the 68000 and the 6502/65C02, but no HuC6280.

## Stage 2: the board (2026-11-06)

Details in [ARCADE_ANALYSIS.md](ARCADE_ANALYSIS.md).

- **Logic rate.** Game play runs at 28.72 Hz (one logic frame every two VBLs), close to
  robocop2's 25/30 Hz on the MSX.
- **CPU load.** In the attract play, the 68000 is busy about half its time, about 5 million
  68000 cycles per second. That is more than a Z80 at 3.58 MHz delivers in total, and a Z80 needs
  more cycles than a 68000 for the same 16-bit work. A one-to-one translation of everything the
  68000 does would not fit an MSX2 at 28.7 Hz. How much of that time is board bookkeeping that the
  MSX would do differently, and how much is game logic, is stage 3's profile. The turbo R's R800
  changes this picture.
- **Protection.** The HuC6280 PROM only loads a program that the 68000 sends. That program is a
  collision test of the player's shot against the enemy list. On the MSX it is ordinary logic,
  with nothing to emulate.
- **Sprites.** In attract play the game sends 15-30 sprite entries a frame (up to 44 on the
  text screens).
- **Sound.** The driver runs on a ~1 kHz YM3812 timer tick (inferred) and takes commands from a
  queue the 68000 sends at VBL.

## Stage 3: content and profile (2026-11-06)

Details in [ARCADE_ANALYSIS.md](ARCADE_ANALYSIS.md). The MSX figures below come from robocop2's
measurements ([../../robocop2/docs/MSX_FEASIBILITY.md](../../robocop2/docs/MSX_FEASIBILITY.md)):

- HMMM moves about 17-20 tiles of 16×16 per VBL, about 5,000 pixels;
- a transparent LMMM+TIMP copy moves about 2,300 pixels per VBL;
- V9938 and V9958 are equally fast, with the same command engine.

At 28.72 Hz, a game frame has two VBLs.

- **CPU: better than stage 2 suggested.**
  - About two thirds of the 68000's busy time is the protection: shuttling the object table to
    the HuC6280 and handshaking for each task. On the MSX that disappears.
  - The game's own work is about a quarter to a third of the busy time. That is about 1.2-1.5 M
    68000 cycles per second, about 40-50 thousand per logic frame. The busy instructions average
    about 11 cycles.
  - A Z80 needs more cycles than a 68000 for the same 16-bit work (assumed 2-4×). So on a
    3.58 MHz Z80 the logic alone would take most of the 125 thousand cycles of a 28.72 Hz frame,
    or more, before any drawing.
  - The MSX2 is therefore tight on the CPU side too, and needs prototypes to settle. The turbo R's
    R800 would be comfortable.
- **Sprites: the main VDP risk.**
  - Level 1's attract play shows 22-49 sprite cells of 16×16 (4 bpp, transparent) per frame, and
    up to 19 of them on one line. MSX2 hardware sprites allow 8 per line, one colour per line.
  - As software sprites, 22-49 cells are 5,600-12,500 pixels to draw, plus the background to
    restore. That is about 11,000-25,000 pixels per game frame, against about 4,600 (LMMM) to
    10,000 (HMMM) the VDP can move in two VBLs.
  - So the arcade's density does not fit, on any MSX. A port needs fewer objects at once, or most
    of them in hardware sprites (as robocop2 does for RoboCop).
- **Parallax: not affordable on one bitmap layer.** The back layer moves at half the front layer's
  speed, so every visible pixel of it would be redrawn every frame. A port would scroll both
  layers together, or keep parallax only where it forms horizontal bands.
- **Colours: 107-133 on screen against 16 in SCREEN 5.** A strong colour reduction on MSX2.
  MSX2+ YJK modes hold the colours, but at 8 bits per pixel and with 4-pixel colour blocks, which
  makes software sprites and scrolling heavier.
- **ROM: not a problem.**
  - The whole game holds about 554 KB of distinct graphics at 4 bpp: 1301 + 474 tiles, 1096
    chars, 2282 sprite cells. With code, maps and sound it fits a 2 MiB Konami SCC ROM.
  - VRAM per level is the tighter budget: level 1's attract play alone used 297 tiles and 395
    sprite cells.

**Where the study stands:** the arcade game cannot be reproduced at its density on any MSX: the VDP
limits sprites, parallax and colour. A reduced port in robocop2's manner looks possible, but only
prototypes can say at what rate and with what cuts. That is stage 4. The other levels, the sound
content and a per-task CPU breakdown are still open.

## Open risks (hypotheses to be measured, not facts)

- **Video.** By MAME's driver, the board composes three tile layers and 16-colour sprites at
  256×240. The V9938 has one bitmap layer of up to 212 lines, 16 colours per screen in SCREEN 5,
  and sprites with one colour per line. Horizontal hardware scroll exists only on the V9958;
  robocop2 scrolls on the V9938 with R#18 and page copies. The parallax layers and the many palettes
  are the main fidelity risk. The first attract frame already shows a skyline behind the street.
- **CPU.** A 10 MHz 68000 against a 3.58 MHz Z80. Stage 2 measured the 68000 at about half busy
  in play, so this is now the measured risk. The turbo R's R800 is faster, but it drives the same
  V9958, so it does not lift a video limit.
- **Sound.** The YM2203's SSG is AY-3-8910 compatible, like the MSX PSG. Its FM part and the YM3812
  need an approximation on MSX-MUSIC/FM-PAC or the SCC. The OKI samples would be PCM on the PSG (as
  in robocop2) or on the turbo R's PCM.
- **Medium.** 2 MiB is the Konami SCC mapper's limit. The set holds 1.22 MiB, but the converted
  volume must be measured.
