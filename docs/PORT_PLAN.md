# ROBOCOP arcade → MSX2 / MSX2+ / turbo R: the port plan

Started 2026-11-06, after the feasibility study ([MSX_FEASIBILITY.md](MSX_FEASIBILITY.md): feasible
as a capped port in robocop2's manner). The study's decisions hold for the port:

- no coins;
- SCREEN 5 with a joint palette per level;
- RoboCop in hardware sprites (OR layers);
- big sprite-built props in the play field;
- thugs as silhouette-rectangle BOBs;
- thugs at once as one easily changed parameter (1 to start, 1-4 testable during play);
- extra damage to RoboCop, also easy to change;
- no parallax: the two tile layers are joined into one (decided 2026-11-06).

## Approach

The plan was to start from robocop2's MSX engine (same author, MIT, tested on real machines).

**Changed 2026-11-06, at M1.** robocop2's modules cannot be lifted one by one:

- its V9958 scroll engine uses 46 symbols defined elsewhere, its V9938 one 71;
- its tile engine uses 87 more, its interrupt handler 93;
- those symbols are spread over its frame buffer, play-field BOBs, vats, split, sprites and even
  its ending.

Taking one means taking robocop2's whole engine with its game. So the arcade port gets a lean engine
of its own, with clear module interfaces. It uses robocop2's techniques and hardware lessons:

- the V9958's R#26/R#27 ring;
- the V9938's R#18 with page builds;
- VDP command waits with interrupts kept short;
- a split HUD, OR-layer sprites, the Konami SCC mapper, the R800 through CHGCPU.

Self-contained robocop2 parts are brought over when their turn comes: the sprite engine's OR
layers, the sound drivers (PSG/SCC/OPLL), the boot guard. The arcade's game logic is ported from the
68000 program, read through REA (`analysis/main_68k.sym`). The order of its 18 tasks no longer comes
from the HuC6280, and the hit test becomes ordinary logic.

## Milestones

Each one ends with real-picture checks (headless openMSX captures) on the MSX2, MSX2+ and turbo R,
and a run on a freshly powered machine. Release candidates go to the user for their machines.

1. **M1: level 1's play field.**
   - Read the arcade's level map format: the 68000 data behind the BAC06 column writes. (Done
     2026-11-06: block maps and blocks by stage; stage 1 rebuilt from the ROM matches MAME's frame,
     `make level`.)
   - Convert level 1 into SCREEN 5 tiles and a map: the two tile layers composited into one, and the
     joint palette.
     - Done 2026-11-06 (`make msxlevel`): 96 × 16 cells, 365 distinct tiles (47 KB), 16 colours
       with RoboCop's at 1-7.
     - The user's rule: no grotesque colour swaps. The first fits, with RGB distances, turned the
       beige facades pink and the green sign black, which was unacceptable.
     - The palette is now fitted in CIELAB, from the arcade's 24-bit colours. Hue and chroma weigh
       1.6 times lightness. Centres snap to the 512 MSX colours, then swaps are tried over all 512.
     - Stage 1: mean dE76 6.8 (by area); dE over 15 on 1.2 % of the area, none over 25.
     - The worst cases keep their hue within about 20° or lose a little saturation; no colour
       changes family.
   - Scroll through it on the MSX2 (V9938) and MSX2+/turbo R (V9958). Done 2026-11-06:
     `msx/m1view.asm` and `make rom` give `build/rom/m1view.rom`, a 128 KB Konami SCC MegaROM.
     - The engine: SCREEN 5; 365 tiles in a VRAM cache on pages 2-3; the map in RAM.
     - The camera follows the cursor keys or joystick 1, or runs to and fro by itself at 1 px a
       frame.
     - V9958: a 512-px ring with SP2, MSK and R#26/R#27.
     - V9938: two pages, R#18 within a page, and the next page built by one HMMM shifted 16 px plus
       the new column.
     - Checked on freshly started openMSX machines (Gradiente Expert 2.0, Sony HB-F1XDJ, Panasonic
       FS-A1GT). VRAM was rendered with robocop2's VDP model at the camera the registers show: the
       screen equals the converted stage on every pixel on all three. The V9958's left 8 px are
       masked, and on the V9938 the R#18 shift leaves up to 8 px of border at one side.
     - Rate: 1 px a frame, no waits.
     - A first try issued one column tile a frame. On the V9938 that made each 16-px step take
       about 24 frames, so the camera waited (0.64 px a frame); a column now goes out within one
       frame.
     - The turbo R still runs it on the Z80: the R800 comes with CHGCPU when the engine needs it.
   - Parallax: none (the user's decision, 2026-11-06). The two tile layers are joined into one
     picture that scrolls as a whole; the skyline moves with the buildings.
2. **M2: RoboCop.**
   - His sprite frames converted into OR layers with 7 colours.
   - His control and animation, ported from the 68000 (movement, jumping, shooting directions).
3. **M3: the enemies.**
   - Thug BOBs from silhouette rectangles; enemy logic ported.
   - The cap parameter with its test-build switch shown on screen, and the damage parameter.
   - The hit test, from the HuC6280's uploaded routine.
4. **M4: level 1 complete.**
   - The HUD in 212 lines.
   - Sound: the R65C02 driver's music and effects onto PSG/SCC/FM.
   - The title with the credits (Data East; licensed from Ocean Software; Orion Pictures), the
     intro, game over; no coins.
5. **M5 and on: the rest of the game.** Stages 2-6, the bosses, the shooting bonus, the ending; speed
   passes; release candidates.

## Repository

- github.com/rgmgbr/robocop-arcade-msxport, private since 2026-11-06 (the user's decision). Making
  it public is the user's call.
- Commit and push each finished step. The remote is HTTPS: SSH is not set up for this account here.
