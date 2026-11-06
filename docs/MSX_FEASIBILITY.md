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
2. **The board**: the 68000 program in REA (vectors, main loop, video, sound and protection I/O,
   the object table); what the HuC6280 protection computes; the sound driver on the R65C02.
3. **The content**: the levels; tiles, sprites and palettes per level; the most objects on screen
   at once; colours per frame and sprites per line. Static analysis first, then MAME captures.
4. **MSX prototypes** on headless openMSX: a level-1 scene in SCREEN 5, RoboCop in hardware sprites,
   the scroll cost (robocop2's measurements as the starting point), and a ROM budget. Then the
   verdict for each target.

## Stage 1: setup (2026-11-06)

- The user's set rebuilt for MAME 0.289 (`make set`), verified good (`make verify`).
- MAME 0.289 from Homebrew core runs the set headless; `make snap` saves snapshots at chosen frames.
  The first captures show the attract sequence and the title screen
  ([ARCADE_ANALYSIS.md](ARCADE_ANALYSIS.md)).
- Ghidra 12.1.4 offers the 68000 and the 6502/65C02, but no HuC6280.

## Open risks (hypotheses to be measured, not facts)

- **Video.** By MAME's driver, the board composes three tile layers and 16-colour sprites at
  256×240. The V9938 has one bitmap layer of up to 212 lines, 16 colours per screen in SCREEN 5,
  and sprites with one colour per line. Horizontal hardware scroll exists only on the V9958;
  robocop2 scrolls on the V9938 with R#18 and page copies. The parallax layers and the many palettes
  are the main fidelity risk. The first attract frame already shows a skyline behind the street.
- **CPU.** A 10 MHz 68000 against a 3.58 MHz Z80. The turbo R's R800 is faster, but it drives the
  same V9958, so it does not lift a video limit.
- **Sound.** The YM2203's SSG is AY-3-8910 compatible, like the MSX PSG. Its FM part and the YM3812
  need an approximation on MSX-MUSIC/FM-PAC or the SCC. The OKI samples would be PCM on the PSG (as
  in robocop2) or on the turbo R's PCM.
- **Medium.** 2 MiB is the Konami SCC mapper's limit. The set holds 1.22 MiB, but the converted
  volume must be measured.
