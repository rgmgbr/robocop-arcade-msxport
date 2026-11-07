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

robocop2's MSX engine is the port's base: the same author, the MIT License, and tested on real
machines. Its generic modules come over and are adapted to the arcade's data and logic:

- the cold start and banks (`cold.asm`, `bank.asm`);
- VDP and interrupts (`vdp.asm`, `isr.asm`, `split.asm`);
- the scroll engines (`scroll9938.asm`, `scroll9958.asm`);
- hardware sprites (`sprites.asm`), BOBs and the play field (`bob.asm`, `field.asm`);
- the HUD (`hud.asm`), the sound drivers (`sound.asm`, `music.asm`) and the R800 support;
- the Konami SCC ROM builder (`tools/mkrom.py`) and the test harness (`tools/msxmatrix.py`).

The arcade's game logic is ported from the 68000 program, read through REA (`analysis/main_68k.sym`).
The order of its 18 tasks no longer comes from the HuC6280, and the hit test becomes ordinary logic.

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
   - Scroll through it with robocop2's engines on the MSX2 (V9938) and MSX2+/turbo R (V9958), in a
     ROM built from robocop2's skeleton.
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
