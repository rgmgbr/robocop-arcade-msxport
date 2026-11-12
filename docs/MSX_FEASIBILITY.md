# MSX2 / MSX2+ / turbo R feasibility — ROBOCOP arcade

Opened 2026-11-06. The question: can Data East's ROBOCOP (1988 arcade) be ported to the MSX2 (V9938,
the mandatory baseline), and what do the MSX2+ (V9958) and the turbo R (R800) add? This file holds
the plan, the measurements and, at the end, the verdict for each target. Findings about the original
go into [ARCADE_ANALYSIS.md](ARCADE_ANALYSIS.md).

**Status (2026-11-06): the study is done; the user considers it a sufficient basis.** Verdict:
ROBOCOP arcade can be ported to the MSX2, MSX2+ and turbo R as a capped port in robocop2's manner.
See "Verdict" at the end, and the decisions below.

## Decisions so far

1. **No coins** (the user's decision, 2026-11-06). The arcade's coin and credit logic is not ported.
   How a game starts and continues on the MSX is decided later.
2. **Repository**: local only until the verdict (the user's decision, 2026-11-06).
3. **SCREEN 5 is the base mode, not SCREEN 8** (the user, 2026-11-06, after the stage 4 pictures).
   SCREEN 8 looks best, but it costs too much:
   - The fast VDP commands (HMMC, HMMM, HMMV, YMMM) move bytes (MSX2 Technical Handbook, 6.5.1).
     A byte is 2 dots in SCREEN 5 and 1 in SCREEN 8, so tile copies and the V9938 scroll's page
     builds cost twice as much.
   - A SCREEN 8 page takes 53 KB (D400h), so 128 KB of VRAM hold only 2 pages. That leaves no room
     for the tile and BOB caches robocop2 keeps in VRAM; SCREEN 5 has 4 pages of 27 KB.
   - Hardware sprites in SCREEN 8 take 16 fixed colours instead of the palette, which hurts RoboCop.
     This comes from the V9938's data, not the handbook's text; not yet checked on openMSX.
   - Graphics at 8 bits a pixel double the ROM (about 1.1 MB instead of 554 KB).

   SCREEN 5 lost little on level 1's street (45 colours at 3 bits → 16). Its 16 colours are shared
   with RoboCop's hardware sprites (up to 7 in an OR-closed set, as in robocop2). The background
   therefore keeps about 9-12 of them. A joint palette per level is the next picture check.

4. **Thugs at once: a cap that is easy to change, 1 to start** (the user's decision, 2026-11-06).
   - The port starts as robocop2 does: one thug at a time on screen. robocop2's ENEMY_CAP counts
     enemies only.
   - Testing 1, 2, 3 and 4 thugs at once must be easy in the port itself, to try the factor
     during play.
   - Proposed mechanism: one build constant for the default, plus a switch in test builds that
     changes the cap while playing and shows the value on screen.
5. **Extra damage compensates the cap, also easy to change** (the user's decision, 2026-11-06).
   - Fewer enemies at once means less danger, so RoboCop takes extra damage from enemies, as in
     robocop2 (its DAMAGE_X 2 on enemy bullets, with missiles and touches kept at the original's).
   - One parameter, adjustable the same way as the cap. Which hits it applies to is tuned in play.

   - **Revised 2026-11-07 (the user):** the original's damage (x1) by default, the multiplier
     easy to change (a build constant and a test-build key); no flicker ever and no enemies drawn
     by software; up to 2 enemies at once, at most one of them on the street. On the street
     RoboCop's 5 sprites and one thug's 3 fill a line's 8; an enemy above the street (the gunmen
     up high, the window gunman, the thugs on ledges) shares no line with a street one. Software
     enemies were weighed and refused: about 12-20 ms of VDP time a thug a tick, double-buffered
     against tearing, on an MSX2 whose VDP the scroll already keeps busy (robocop2 dropped them
     for the same reason).

6. **No parallax** (the user's decision, 2026-11-06, at the port's start). The arcade's two tile
   layers are joined into one picture that scrolls as a whole, the cheap option of "Parallax" above.

## Open questions (the user's)

1. **How to fit the arcade's density** (raised 2026-11-06; settled by decisions 4 and 5: a cap
   on thugs at once, 1 to start, easy to change, with extra damage). The options considered:
   - **Flicker / multiplexing:** drawing only part of the objects each frame keeps the mechanics,
     but risks looking like a glitched port. It could be limited to effects (explosions, debris),
     never RoboCop or the enemies.
   - **robocop2's recipe** (it worked there):
     - never a silhouette or a cut sprite;
     - a cap on enemies at once, with spawns waiting their turn;
     - big objects into the play field;
     - balance compensations case by case (enemy bullets' damage ×2, missiles and touches as the
       original).

     It keeps the picture clean, but changes the mechanics.
   - **A cap that scales with the machine:** lower on MSX2, higher on the turbo R. This fits the
     targets' rule: MSX2 is the baseline, the R800 is used when present.

   **Measured** (2026-11-06; each stage's first stretch, [ARCADE_ANALYSIS.md](ARCADE_ANALYSIS.md)
   "Scene density by stage"):
   - **Projectiles at once** (corrected 2026-11-12): the counts 6, 2, 10, 7, 18 and 9 in stages 1-6
     (means 0.0-5.8), read then as the most shootable enemies, are the low byte of the projectile
     count ($FF983B). The enemies were counted on 2026-11-12 in map 5's walk: the object table full
     (30), up to 26 live targets and 18 of them in view ([ARCADE_ANALYSIS.md](ARCADE_ANALYSIS.md),
     "Maps 2-7, the bosses, the palettes and the tunes").
   - **The arcade's own crowding:** sprite cells on screen peak at 83-141 (means 43-97). A line
     carries up to 20-36 cells of 16 pixels, against the MSX2's 8 sprites.
   - **Props cause much of the overflow:** in stages 3, 4 and 6, 41-44 % of the cells on overfull
     lines are big objects built from sprites (police cars, barrels, a staircase, a crane hook, a
     pillar).
     - These can go into the play field, as robocop2 does with big objects, without touching the
       mechanics. Barrels that explode or a hook that moves need a closer look.
   - **Enemies cause the rest:** in stages 1 and 5, 90 % and 68 % of the overflow is enemies, mostly
     groups of 3-4 thugs side by side. That is where a cap would change the mechanics.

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
   verdict for each target. (Done 2026-11-06: pictures in SCREEN 5/8/12, RoboCop's sprite budget,
   the budget from robocop2's measured port, a provisional verdict.)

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

## Stage 4: MSX prototypes and the budget (2026-11-06)

The user's direction (2026-11-06): 19 sprite cells on a line against the MSX2's 8 cannot be
reproduced. The port would have to cap resources as robocop2 does.

### Pictures on openMSX (headless, MSX-AI)

- The input is level 1's street at frame 3000 with the sprites hidden (`make frame`), center
  212 lines (`tools/msxproto.py`).
- Each version was loaded into VRAM under BASIC's SCREEN 5, 8 or 12 and captured with
  `msx_local_screenshot`. The files are in `build/proto/openmsx_*.png`; `openmsx_sheet.png` puts
  the arcade frame beside them.

| Machine (openMSX) | Mode | Result |
|---|---|---|
| Gradiente Expert 2.0, V9938 | SCREEN 5, 16 of 512 colours, no dithering | Faithful in the main. The background has only 45 distinct colours at the MSX's 3 bits a channel (107-133 at 24 bits), and 16 hold it; the sky's gradient goes flat, small blues turn grey. |
| Gradiente Expert 2.0, V9938 | SCREEN 8, fixed 256 | Close, with small hue shifts (2-bit blue). |
| Sony HB-F1XDJ, V9958 | SCREEN 12, YJK | Nearly the arcade's colours, with slight colour bleeding on thin edges (4-pixel colour blocks). |

The 16 SCREEN 5 colours are shared with the sprites. A level palette therefore has to hold
RoboCop's colours too, as robocop2's joint palette does.

### RoboCop in MSX2 hardware sprites

- The frame's 16 sprite entries were rendered from the set's graphics. They match MAME's frame on
  100 % of their 2,233 opaque pixels, which verifies the sprite format, the graphics layout and the
  palette decoding.
- RoboCop (palette 0's entries) is 32×53 pixels with 20 colours at 3 bits.
- With an OR-closed palette (3 colours from 2 overlaid sprites, 7 from 3) he needs up to
  **6 of the 8 sprites on a line**, and 39 of his 53 lines need 5 or more. His colours go down
  from 20 to 7.
- That is robocop2's arrangement. The other objects on his lines get at most 2 hardware sprites;
  the enemies would be software sprites (BOBs).

### A joint SCREEN 5 palette with RoboCop in hardware sprites (2026-11-06)

- **The palette:** RoboCop's colours sit at the OR-closed indices 1-7. The background may use all
  16 entries; entries 0 and 8-15 are chosen for it.
- **RoboCop:** 13 colours at 3 bits, reduced to 7. He becomes 24 mode-2 sprites: 4 bands of 16
  lines × 2 columns × 3 layers.
  - Layer l draws the pixels whose index has bit l, in colour 1 << l.
  - The upper layers have CC = 1. This follows the MSX2 Technical Handbook, figure 4.68: a CC sprite
    ORs its colour with the nearest higher-priority CC = 0 sprite, and keeps its own colour outside
    the overlap.
  - That costs 6 sprites on each of his lines.
- **Loaded on openMSX's Gradiente Expert 2.0** under BASIC's SCREEN 5,2: bitmap, palette, and
  sprite tables at 7800h, 7400h and 7600h.
  - The VRAM read back from openMSX was rendered with robocop2's `tools/msxscreen.py` (openMSX's
    sprite logic). It equals the expected picture on every pixel.
  - The MSX-AI capture showed RoboCop wrong: it does not model the CC colours.
- **Choosing the colours:**
  - RoboCop's own 7 colours alone (or plain k-means over pixel counts) leave too few entries for
    small vivid details: the pizza sign's yellow and red went brown.
  - Weighting each colour by the square root of its count, with RoboCop's colours shared with the
    background, brings back the red letters and the blues (TV icon frame, POWER bar). The sign
    stays orange instead of yellow.
  - Pictures: `build/proto/joint_sheet3.png` (`make proto`). This last variant is the model's
    picture, through the same data path as the openMSX check above.
- **Result:** SCREEN 5 holds level 1's street with RoboCop in hardware sprites. Fine colour choices
  per level (robocop2's "colour grade") are port work, not a feasibility risk.

### How many thugs a frame can draw: BOB benchmark on openMSX (2026-11-06)

**Setup.**

- An arcade thug is 32×64 pixels: 2 cells wide, 4 tall.
- `msx/bench/bobbench.asm` draws 200 of them in SCREEN 5 under BASIC (`SCREEN 5,2`, 24 hardware
  sprites shown like RoboCop) and counts the VBLs (JIFFY, 60 Hz). The VDP command wait keeps
  interrupts on between polls, so no VBL is lost.
- Three ways, each per thug:
  - **A:** restore the background (HMMM 32×64 from a clean page) + draw with transparency (LMMM
    TIMP 32×64): a complete BOB with VDP commands;
  - **B:** the transparent draw only;
  - **C:** sending a 32×64 rectangle composed in RAM through port 98h (VRAM address per row,
    OTIR of 16 bytes). This is the upload alone, without the composing.

| Machine (openMSX) | A: restore + draw | B: draw only | C: CPU upload |
|---|---|---|---|
| Gradiente Expert 2.0 (MSX2: V9938, Z80) | 250 VBLs: 1.25 a thug | 175: 0.875 | 130: 0.65 |
| Sony HB-F1XDJ (MSX2+: V9958, Z80) | 254: 1.27 | 175: 0.875 | 132: 0.66 |
| Panasonic FS-A1GT (turbo R: V9958, R800) | 248: 1.24 | 174: 0.87 | 137: 0.685 |

**Reading.**

- The three machines draw at the same speed. The limit is the VRAM's bandwidth with the display and
  sprites on, not the CPU, so the R800 does not help drawing.
- Composing in RAM (C) saves little over LMMM, and on the Z80 it adds the composing itself.
- At 30 Hz a game frame has 2 VBLs. Complete thug BOBs (A) then fit about **1.6 a frame**, with
  the VDP doing nothing else.
  - A group of 3-4 walking thugs needs 4-5 VBLs a frame: about 12-15 Hz.
  - On the MSX2 the scroll's page builds take their share too. The MSX2+ scroll registers free that
    time, but the BOB rate itself is the same.
- **Keeping the arcade's thug groups whole at 30 Hz is not technically viable on any MSX.** What
  remains is a choice among:
  - fewer thugs at once;
  - a lower rate in the dense scenes (robocop2 runs 6-10 ticks a second in its heaviest scenes);
  - smaller drawing work per thug: rectangles that follow the silhouette instead of 32×64, or
    animation updated at half rate;
  - a mix of these.

### Silhouette rectangles: the same picture with less VDP work (2026-11-06)

**The idea.** A transparent LMMM spends its time on every pixel of its rectangle, including the
transparent ones it does not write. Drawing a thug as a few rectangles that cover all its opaque
pixels gives exactly the same picture, pixel for pixel, with fewer pixels to go through. The
background restore copies back only the area those rectangles covered.

**The thugs' real frames** (`tools/bobrects.py` over the stage dumps; every opaque pixel is checked
to be covered):

- 71 distinct palette-10 frames. Their opaque pixels are 29 % of their boxes on average, and the
  rectangles cover 41 %, 2.4 rectangles each.
- The 6 whole 32×64 thug frames need 2-8 rectangles (5 on average) covering 686-1,584 of their
  2,048 pixels, 54 % on average.
- The per-row bands are chosen by dynamic programming, counting a command's setup as 24 pixels.

**Benchmark** (`msx/bench/bobrects.asm` + the generated `build/proto/bobrects.inc`).

- The setup is the earlier benchmark's: 200 thugs, cycling through the 6 real frames, under BASIC
  with 24 hardware sprites shown.
- Per rectangle, an HMMM restore (rounded out to whole bytes) and an LMMM TIMP draw.

| Machine (openMSX) | Whole 32×64 box (earlier) | Silhouette rectangles |
|---|---|---|
| Gradiente Expert 2.0 (MSX2) | 1.25 VBL a thug | 157 VBLs: **0.785** |
| Sony HB-F1XDJ (MSX2+) | 1.27 | 160: **0.80** |
| Panasonic FS-A1GT (turbo R, R800) | 1.24 | 157: **0.785** |

**Reading.**

- Silhouette rectangles cut the cost of a thug by 37 % on every machine, with the identical picture.
  The extra commands' setup does not show, not even on the Z80.
- At 30 Hz (2 VBLs a game frame) that is about **2.5 thugs** a frame instead of 1.6, with the VDP
  doing nothing else.
- A group of 3 thugs needs 2.4 VBLs: about 25 Hz. A group of 4 needs 3.2 VBLs: about 19 Hz. Both
  are before the scroll and any other object.
- Thugs that stand still need no redraw unless something crosses them. Thugs whose animation and
  movement update at half rate would halve their cost, at a visible loss of smoothness.
- On a 50 Hz machine a VBL lasts 20 ms instead of 16.7, so a 25 Hz game frame holds 2.4 of the
  60 Hz VBLs measured here: 3 thugs.

### A simulated game frame: the rate by thugs and logic load (2026-11-06)

**What one frame does** (`msx/bench/framesim.asm`, built by `make framesim` with z80asm and loaded
into openMSX by Tcl). Each game frame, capped at 30 Hz (2 VBLs at 60 Hz):

- **Thugs:** N thugs as silhouette-rectangle BOBs (restore + transparent draw, cycling through
  the real frames).
- **RoboCop:** 24 hardware sprites; attributes uploaded every frame, colours and patterns every 4th.
- **Scroll at 2 px a frame:** each 16-pixel step's work spread over its 8 frames:
  - a new tile column (11 HMMM 16×16);
  - on the V9938 also the page build (11 HMMM 256×16 bands, about 22 KB);
  - on the V9958 only the scroll registers.
- **Logic:** a calibrated CPU load of L units of about 1,000 Z80 T-states. Between units, the CPU
  feeds the VDP the next queued command whenever it is idle, as an engine that overlaps them
  would.

Game rate in Hz (60 frames each; Gradiente Expert 2.0 in V9938 mode, the HB-F1XDJ and FS-A1GT in
V9958 mode):

| Thugs | MSX2, L = 0 / 80 / 160 thousand T | MSX2+, L = 0 / 80 / 160 | turbo R (R800), L = 0 / 80 / 160 |
|---|---|---|---|
| 1 | 25.9 / 23.4 / 14.3 | 30.0 / 25.7 / 14.6 | 30 / 30 / 30 |
| 2 | 18.3 / 17.2 / 13.3 | 26.1 / 22.1 / 13.5 | 30 / 30 / 30 |
| 3 | 14.1 / 13.5 / 12.1 | 18.4 / 17.1 / 12.4 | 21.8 / 21.4 / 21.4 |
| 4 | 11.6 / 11.0 / 10.6 | 14.1 / 13.4 / 11.6 | 16.7 / 16.7 / 16.6 |

**Reading.**

- The arcade's own logic is about 40-50 thousand 68000 cycles a logic frame. On a Z80 that is
  likely 80-200 thousand T-states (2-4×), the L = 80-160 columns.
- **MSX2.** The scroll's page builds cost it 4-8 Hz against the MSX2+ at light loads. With the
  logic at L = 80 it runs about 23 Hz with one thug, 17 with two, 13.5 with three, 11 with four.
- **MSX2+.** It reaches the arcade's pace (28.7 Hz) only with one thug and light logic. At L = 80:
  about 26, 22, 17 and 13 Hz for 1-4 thugs.
- **Both Z80 machines** fall to 12-15 Hz at L = 160, whatever the thugs: the CPU sets the pace.
- **turbo R.** The logic load does not matter: the R800 does 160 units within the frame. It is
  bound by the VDP: 30 Hz with up to two thugs, about 21.5 Hz with three, 16.7 with four.

**Not in the model:**

- the real logic, still to be ported (the load here is a synthetic loop);
- the other objects: bullets, explosions, props left as BOBs;
- the HUD and the sound driver;
- 50 Hz machines.

Every thug is assumed to move every frame. The MSX2 run kept the command queue at 0E000h, which is
safe on that disk-less machine. On Disk BASIC machines the stack lives near there (the FS-A1GT's
STKTOP is 0E2C8h), so the MSX2+ and turbo R runs were redone with the queue at 0A000h.

### The budget, from robocop2's measured port ([../../robocop2/docs/PERF2_PLAN.md](../../robocop2/docs/PERF2_PLAN.md))

- **Rates in heavy scenes** (RoboCop with Cain): MSX2 6.1-10.2 logic ticks a second, MSX2+
  8.1-10.3, turbo R 13.9-19.5.
- **Where the Z80's time goes** (MSX2 / MSX2+):
  - field composition 34 %;
  - sprite engine 29-32 %;
  - interrupts 12-13 %;
  - game logic only 9.7-13.2 %.
- **What limits each machine:**
  - The MSX2+ is CPU-bound.
  - The MSX2 adds the V9938 scroll's page builds (15-22 % of the time, with view lag).
  - The turbo R is bound by the VDP (busy 51.7 %) and the picture pipeline.
- **The arcade's logic is heavier.**
  - robocop2's logic costs about 43,000 T-states a tick (9.7 % of 3.58 MHz at about 8 ticks a
    second).
  - The arcade's own work is about 40-50 thousand 68000 cycles a logic frame (stage 3), so about
    80-200 thousand Z80 T-states (2-4×), before any cap.
  - Fewer enemies at once also cut this, since most tasks walk the object table.

### Verdict (provisional, before the frame simulation)

| Target | Verdict |
|---|---|
| **MSX2 (V9938)** | **Possible only as a capped port**: RoboCop in hardware sprites, one or two enemies at a time, no parallax, 16 colours, the HUD rearranged in 212 lines. Expect robocop2's class of speed: the arcade's 28.72 Hz in light scenes, about 6-10 ticks a second in heavy ones, and somewhat lower than robocop2 where the arcade's logic is heavier. |
| **MSX2+ (V9958)** | The same caps. Its horizontal scroll registers remove the MSX2's page-build penalty. SCREEN 12 shows the arcade's colours, but at 8 bits a pixel it doubles the VDP's work for sprites and scrolling, so SCREEN 5 stays the base. |
| **turbo R (R800)** | The best target. The R800 runs the arcade's logic with room to spare, the VDP is the limit (robocop2: 14-20 ticks a second in heavy scenes), and it can afford more objects than the Z80 machines. |

Caps that need the user's decision before any port work:

1. how many enemies and bullets at once;
2. parallax: drop it, or keep it where it forms horizontal bands;
3. the colour approach (one 16-colour palette per level, joint with RoboCop's);
4. the HUD in 212 lines;
5. the logic rate in heavy scenes.

Still open: the levels after the attract play's part of level 1, the sound content, and a
per-task CPU breakdown.

## Verdict (2026-11-06)

ROBOCOP arcade can be ported as a capped port, the way robocop2 was. The basis:

- **Picture.**
  - SCREEN 5 holds level 1's street with RoboCop in hardware sprites, using a joint 16-colour
    palette (orange instead of yellow is the kind of loss).
  - SCREEN 8 costs too much (decision 3). The MSX2+'s SCREEN 12 shows the arcade's colours but
    costs VDP time.
- **RoboCop** fits in 24 hardware sprites (6 on each of his lines), as in robocop2.
- **Enemies and objects.**
  - Big props built from sprites (cars, barrels, a staircase, a crane hook, a pillar) go into the
    play field without touching the mechanics.
  - Thugs are BOBs drawn as silhouette rectangles, an identical picture at 63 % of the cost.
  - Thugs at once are capped, 1 to start, easy to change, with extra damage (decisions 4, 5).
- **The CPU.**
  - Two thirds of the 68000's busy time is the protection's traffic, which the MSX does not need.
  - The arcade's own logic, translated, would take most of a Z80 frame. The turbo R's R800 does it
    with room to spare.
- **Rates.** From the simulated frame (scroll, RoboCop, N thugs, logic), at the arcade's 28.7 Hz
  pace:
  - turbo R: full pace with up to 2 thugs, about 21 Hz with 3, 17 with 4;
  - MSX2+: near full pace with 1-2 thugs if the logic is light, 13-17 Hz with 3-4;
  - MSX2: 23 Hz with 1 thug and light logic, down to 11 with 4.

  With the cap at 1, the MSX2+ and turbo R run at the arcade's pace and the MSX2 a little below.
- **ROM.** About 554 KB of distinct graphics: the game fits a 2 MiB Konami SCC ROM.

Still to come in the port itself:

- bullets, explosions, props, the HUD and the sound will take speed on top of these figures;
- the levels' bosses and the shooting bonus are unmeasured;
- the logic's real Z80 cost decides where between the L = 80 and L = 160 columns the Z80 machines
  land.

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
