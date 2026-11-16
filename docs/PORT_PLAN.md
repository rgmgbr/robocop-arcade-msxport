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
     - Colour grade (2026-11-07, after test2 on the user's SX-2: "brightness and contrast bad,
       dark; RoboCop practically dark grey"): robocop2's grade, which the user chose there, maps
       every 3-bit component of the 16 colours through (0, 1, 3, 4, 5, 6, 7, 7): shadows kept, the
       tones above a level up (`tools/msxgrade.py`, written into the ROM by `tools/mkrom.py`).
       - Why: the arcade's own colours are dark (stage 1: mean CIELAB lightness 25; RoboCop's
         pixels 37, his metal's highlights 87-91), and the fit lost a little more (the stage 23,
         RoboCop 33, nothing over 74).
       - Only colours change, never an index: tiles, sprites and the checks stay as converted.
       - A test build carries three grades on keys 1-3 (1 plain, 2 robocop2's, the default, 3 the
         middle tones two levels up), switched with the next display by the VBL hook, so that the
         user can compare them on a real screen (test3). On the previews, 2 is the closest to the
         arcade's look; 3 washes the sky out.
       - The user's choice (2026-11-07, test3 on the SX-2): 2, "practically identical to the
         arcade". The keys stay in test builds.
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
   - His sprite frames converted into OR layers with 7 colours. Done 2026-11-06 (`make sprites`,
     `tools/msxsprites.py`), robocop2's technique:
     - a composition is the legs with the torso over them (lifted as the arcade's $FFB252), or a
       whole-body frame; 199 of them (127 poses, 72 whole-body frames), mirrored ones apart;
     - bands of 16 lines ending on his feet, 16x16 boxes, one colour or an OR pair per box line,
       at most 5 sprites on a line; 790 distinct sprites in a pool, 7 banks;
     - his pens map to the approved palette's entries 1-7. Weighing his pens by their pixel counts
       in the palette's fit was tried: it turned the FOXY LADY facade olive (the brown 321 went), so
       the approved palette stays.
   - His control and animation, ported from the 68000 (movement, jumping, shooting directions).
     Under way 2026-11-06 (`msx/game.asm`, the M1 viewer's engines carried over):
     - states 0 (ground: walk 2 px a tick, crouch, punch) and 1 (the jump: lift $580, gravity 100,
       push and steering $180, falls capped at 4 px), the camera as player_camera (RoboCop at 138 px
       while walking right, 6 px a tick at most, never back in stage 1);
     - the gun draw (frames $2F-$37) at x 985, provisional until the stage's events are read;
     - the logic runs every second VBL; the VBL hook (H.TIMI) sets scroll and sprite tables in one
       VBL from double-buffered sprite sets; the main loop feeds the VDP without waiting on it.
       Since F4c-2 (P7, below) a picture shows the last of 1-3 logic ticks when the pictures are
       slow.
     - Checked: `tools/checkframe.py` finds 33 dumps exact (11 moments on the Gradiente Expert 2.0,
       Sony HB-F1XDJ and Panasonic FS-A1GT, freshly powered).
     - Shooting (weapon 0, the Auto-9): player_attack's timing (a shot every 4 ticks at most,
       three on screen), the muzzle from $186F4 (11 lower crouched), the speeds measured in MAME
       (12 px across, 16 up, 8.5/11.25 diagonal), gone off the screen. The muzzle flash is part of
       his composition on the tick he fires (50 more compositions), so his line budget stays 5; a
       shot is one sprite of one layer (3 a line at most).
     - Checked: 81 more dumps exact (27 moments of shooting each way, crouched and jumping, and the
       gun draw, on the three machines).
     - The screen's edges (2026-11-07, the user's report on test3: near an edge, shooting, pieces of
       him came round to the other side; jumping and shooting left, "broken pixels"). His sprites'
       x was 8-bit: the anchor plus a negative dx wrapped. The arcade lets him stand 16 px from the
       left edge (player_clamp) with the gun and its flash reaching 48 px further, and at the
       stage's end (camera 1280) 16 px from the right one.
       - Now x is 16 bits. A sprite at -32..-1 takes the early clock (EC, bit 7 of its colour
         rows) and x + 32; one wholly off the screen goes under the display (y = R#23 + 216),
         keeping its attribute, since the colour rows go with it. The VDP cuts the right edge
         itself. Each set remembers its EC bits; its colour rows are rewritten when they change.
       - Shots need none: they go when their centre leaves the screen, as their sprite would
         cross 0.
       - `tools/checkframe.py` cuts the expected picture at the display's edges (the V9958's 8
         masked pixels, the V9938's R#18 border), so any piece coming round shows as a
         difference.
       - Checked: 423 dumps exact, every tick of jumps shooting left and up-left mid-screen and
         of standing, walking, crouching and jumping while shooting at the left edge, on the three
         machines freshly powered; 70 more at the right edge at the stage's end.
     - Firing to the left (2026-11-07, the user's report on test4: "RoboCop breaks into pixels
       when shooting left, also jumping, always to the left"). The converter cut each band into
       boxes from its leftmost pixel, so a flash on the left moved every box of the band: his
       torso's sprites, colours and OR pairs were chosen again, and the line budget took pairs
       from them. On each shot to the left 67 of his pixels changed where the arcade changes 19
       (to the right the flash comes after the body and the boxes stayed).
       - Now a firing composition keeps the pose's boxes from the anchor: those the flash leaves
         alone are the pose's very sprites; the flash gets boxes of its own on their grid and
         loses its pairs first over the budget (`tools/msxsprites.py`, `layout_like`). Left:
         27 pixels change (the gun's box under the flash); right: 34 for the arcade's 27.
       - test5 still re-fitted the gun's box under the flash with the flash's colours: 19 pixels
         of his chest and arm (5 to 15 px before his feet' x, lines 40 to 45 up) turned cyan-grey
         or beige on each shot to the left (the user on test5: "pixels distort his chest"). My
         check then counted changes "right of the hand", which left the chest out.
       - test6: that box keeps the pose's sprites for his body; the flash's pixels in it take the
         line's own colours (p, q, p|q). Over the line budget only the flash's own boxes lose
         pairs, then their smallest ones go (none had to).
       - The converter now fails when any firing composition changes a pixel of his that the
         arcade's flash leaves alone: 0 in all 50. `tools/checkframe.py` cannot see this kind of
         fault: it checks the display against the conversion.
       - Checked: 105 dumps of standing shots to the left exact; per shot only the flash and the
         shot change (x 10 to 30 px before his feet, on the muzzle's lines); 423 more exact on the
         three machines (jumps shooting left, the edges).
     - His conversion's quality (2026-11-07, the user on test6: "the sprites' conversion is weak,
       raw; can we improve, or are we at the palette's limit?"). Measured with the converter:
       - The line budget is not what limits him: converted with no budget at all (any number of
         sprites on a line) his mean error moves 11.5 -> 11.4. Placing each band's boxes on the
         best of 18 placements, with no more sprites than before (the 32-entry sprite table is
         shared with the shots and the enemies), gives 2 %.
       - His colours are: 7 entries, 3 a box line (p, q, p|q). The joint fit had given his 1-7 a
         near-black red (100) only the street's darkest shadows used. An estimator over his 2882
         distinct box lines and every order of 7 colours found 100 -> 111 (a very dark grey: the
         step between black and 222 his metal's shading lacked) and a better order: error
         11.5 -> 9.75 (-15 %); the shading of his chest and back leg comes back (test7).
       - The near-black red moved to a street-only entry in place of a red-brown (310): the
         street's mean dE 6.83 -> 6.9, 0.8 % of it a little browner, no family changes (in place
         of the olive, the FOXY LADY sign's yellow-green went orange-brown: refused).
       - A set of 7 fitted to him alone (white highlight, no navy) gave 8.6 on the estimator but
         turned him whiter and lost the navy shading: not taken.
       - The muzzle flash (decided 2026-11-07): the arcade's is peach, cream and orange; the
         palette has no warm light colour. Previews showed a peach entry in place of the street's
         orange-brown 430 (the flash much nearer the arcade's, but the PIZZA TO GO awning and the
         traffic lights' gold went peach or olive) and conversion-only changes (one colour a line;
         matching its pens to the colours as shown; a sprite of its own over the gun). The user:
         the stage's palettes must not change, and the flash stays as in test9.
       - His gun facing right went vivid blue (the user on test7): his navy (17,34,56) is entry
         012, which the grade made 013, chroma x1.88 (the stage's other entries gain 1.54 at most).
         The grade now leaves an entry its own colour when it would gain more than 1.6 times its
         chroma (`tools/msxgrade.py` CHROMA_CAP): only 012 in stage 1. His gun is dark navy again
         (dE 10 to the arcade's navy, 35 before); the stage's blue signs a little darker, their
         letters nearer the arcade's navy.
       - The gun facing right in grey (the user's choice on test8: "the gun's pixels more to the
         grey, only the gun, not his hand just below, only facing right"): in torso $00 the gun's
         area (lines -44..-42 from x +8, -41..-39 from x +11, from his anchor) takes the greys
         of his navy pens' lightness (4 -> 10, 5 -> 12, 6 -> 13) before the conversion
         (`tools/msxsprites.py` GUN_GREY); his hand keeps its navy, the other torsos as before.
         Approved by the user on test9 (2026-11-07: "gostei muito, vamos deixar assim"): frozen,
         RoboCop's look as of test9 is not to be changed unasked.
     - Shots changing their way (2026-11-07, the user on test9: "firing constantly, the shot
       changes direction at random, mostly diagonally"). The attribute buffer sat_buf (VARS+112)
       had 88 bytes before the shots' table: test7's box placement made one composition 19
       sprites (firing up-right while walking), and with 3 shots on screen its closing 216 fell on
       the first shot's aim, which then indexed the speed table out of range. sat_buf now has its
       own room, 4 (MAXSPR + NSHOTS) + 1 bytes (E13Ch). Reproduced on test9 (5 corrupt aims in 1099
       ticks of firing up-right while walking) and gone in test10 (none, the 19-sprite picture
       shown 3 times with 3 shots); 141 dumps exact on each of the three machines.
     - The MSX2's camera (2026-11-07, the user on test7: on the MSX2 only, RoboCop moved in jolts,
       "soquinhos", while the picture was being built; robocop2 had the same, "socos", fixed by
       its CAM38). The V9938 shows a page shifted by R#18 within [d_base - 8, d_base + 7] and
       builds the next one 16 px over (a 240 x 256 HMMM copy and the new column, about 6 ticks).
       Walking, the build keeps up (a flip every 8 ticks; measured: no waits in a whole stage).
       Jumping forward the arcade's camera moves up to 6 px a tick: it waited at the page's edge
       (664 waits in a run of jumps), RoboCop ran up to 10 px ahead on the screen (x 157), and
       the camera's catching up threw him back.
       - Now the game holds its tick while the page the camera needs is being built (robocop2's
         cam_lock): RoboCop never runs ahead. The build is fed between the tick's stages too, and
         copies the 224 lines R#23 shows (16-239), not 256. A copy waits for the flip before it to
         be on screen (flip_wait, cleared by the VBL hook).
       - Measured on the Expert, the same run of jumps: no waits, 18 held ticks in 27 s, RoboCop
         at x 128-139 on the screen, no throw-back. The V9958 (MSX2+, turbo R) as before.
       - Checked: 141 dumps exact on each of the three machines.
     - To come: states 2-6 with the enemies; the gun draw's real trigger (an event of the stage: it
       came at x 985 in one run and later at x 956 in another).
3. **M3: the enemies.**
   - **Changed 2026-11-06 (night, decided alone under the user's order to follow robocop2's
     experience; for the user's review): enemies in hardware sprites, not BOBs.**
     - Why: a BOB on the picture shown must be restored and redrawn while the beam is away from
       its lines, or it vanishes for a frame (a glitch). A street thug (32x64 at screen lines
       138-202) leaves the beam a window of about 197 lines (12.4 ms) a frame, and its restore +
       draw measured 13.1 ms (0.785 VBL, the feasibility study's benchmark), before any scroll
       work. Double buffering the play field does not fit the VRAM next to the tile cache, and
       the V9938's page build copies whatever is drawn on the page shown. The study's frame
       simulation drew BOBs without looking at the beam.
     - robocop2 reached the same end ("software enemies are not viable on MSX2: the scroll uses
       ~60 % of the VDP") and shipped enemies as hardware sprites: RoboCop at most 5 a line
       (RC_CAP), an enemy at most 3 (BOB_CAP), and an adaptive budget where lines shared with
       enemies and shots overflow: RoboCop's extra OR layers drop for that picture (single-layer
       versions, no holes), never his sprites; big objects that stay put go into the play field.
     - Stage 1 (`make playerlog OBJS=1`, docs/ARCADE_ANALYSIS.md): thugs (type $2B in twos and
       threes from both sides, $01), gunmen up high ($02, $07), a fast runner ($05), debris
       ($06), explosions ($0E), up to 13 objects at once; the cap keeps one thug at a time.
   - Read so far (2026-11-06 night; docs/ARCADE_ANALYSIS.md): stage 1's spawn list (49 records,
     `tools/spawnlist.py`), the objects' scripted AI (action/ticks pairs), their death scripts,
     the projectiles' table, the 12-byte pose format.
   - The sprite budget (2026-11-07, written down before the enemies' conversion):
     - The sprite table has 32 entries: RoboCop up to 19 (one picture, 13 on average), the shots 3,
       a test build's tag 6 (to shrink to its 3 text sprites when the enemies come), the enemy the
       rest (one thug at a time by the user's cap). An enemy's picture: at most 3 sprites a line
       (BOB_CAP) and at most 10 in all.
     - A line shows 8 sprites. RoboCop and a thug stand on the same street, so their bands meet
       line for line: RoboCop 5 + the thug 3 = 8 leaves no room for a shot at the gun's height,
       which would vanish right by the enemy. So the shots go first in the table, then the enemy,
       then RoboCop; on a band where the count would pass 8, RoboCop's boxes take their
       one-colour-a-line versions for that picture (robocop2's adaptive budget: fewer colours on
       those lines, never a hole). The converter keeps each box's one-layer version for it.
     - RoboCop's approved look stays whenever no enemy shares his lines.
   - Next steps, in order:
     1. done 2026-11-07: the thugs' frames (obj_draw $7ABA; sets by type at $38194;
        `tools/enemy_frames.py`, checked against MAME) and their conversion
        (`tools/msxenemies.py`: BOB_CAP 3, bands on the feet, both facings, OR pairs over the
        frozen palette, matched to the colours as shown; type $01 10.8 sprites a picture on
        average, 14 at most; type $2B 11.3, 12; a preview for the user in build/msx).
        Their colours (2026-11-07): the frozen palette has none of their olive or orange tones
        (half their pixels are olive, the nearest entries 19-28 away; drawn pixel by pixel they
        would still be 21 away on average, 25 in sprites: the palette, not the sprites, is the
        loss). The user kept the palette (no stage change) and pointed out that the thugs' skin
        had gone dark brown, unlike the arcade's: the hue weighting sent the tanned orange to the
        darker 310 of a like hue. A lightness guard (LIGHT_TOL 10, LIGHT_W 3) and a hand map
        (MATCH_AS: the skin as 310 outlines, 431 skin, 540 highlights; the cloth's middle tone as
        the grey 333, apart from the skin) keep it light; previews in build/msx (m3_thugs_skin).
        Then the stripes (the user: "melhorou muito", the stripes still bothered): each box line
        had picked its colour or OR pair alone, flipping between far colours as the mix of shades
        changed. Converter.smooth (the enemies only; RoboCop's data byte for byte the same) picks
        a box's lines together, a step between lines costing where the original has none (one
        colour per line, and colours or pairs per line for the full version); the light olive
        goes to the grey 444 of its own lightness (the beige 554 drew the folds as bold stripes).
        200 dumps exact on the Expert; previews in build/msx (m3_thugs_stripes).
        The engine's part, in order:
        a. Done 2026-11-07: RoboCop's records keep, for each paired box, its one-layer version
           (a tail entry: pool entry, band, rank by gain); the engine emits A + B, or the A1 when
           cut_mask has the pair's bit; each row remembers its pool entry and EC bit, and a set's
           colour rows are rewritten only when they differ (the cache by composition and EC goes).
           Pattern slots: his n main entries, then the m A1s (28 at most). checkframe patches the
           cut boxes from robocop_spr.npz (a1, a1pos); dumps take E000h-E2FFh. A test build's
           key 4 held cuts all his pairs: 135 dumps exact on the HB-F1XDJ (132 with cuts), his
           look as approved without cuts. The data: 12 banks (9 before).
        b. The enemies' data as a blob (records and pool like RoboCop's, an index by type,
           frame and facing); pattern slots: RoboCop 0-25 (his A1 versions too), the enemy
           26-39, the shots 55-59, the tag 60-62 (its 3 text sprites only).
        c. The table's order: the tag, the shots, the enemy, RoboCop (done with d, 2026-11-07: the
           arcade draws the thugs in front of him, docs/ARCADE_ANALYSIS.md "Sprite priority"). His
           colour rows follow his place: rewritten when it moves (the enemy's count changes) or
           his picture changes (each set's copy keeps their place, count and rows).
        d. Done 2026-11-07: the budget each tick (msx/game.asm budget). On the enemy's lines every
           line's sprites are counted (the shots, the tag, the enemy's bands, his); where a line
           passes 8, the enemy's pair in that band that gains least goes to its one-layer
           version; when the enemy has none left there, a shot on that line is left out for the
           tick. RoboCop never loses anything (robocop2's rule): cutting his pairs had been the
           plan, but the pair it cut was the gun's box and its shading flickered blue for a tick
           every 16 while firing at a thug, on the look the user approved. The table's 32: the
           enemy's pairs, then its last rows. The enemy's rows can be cut like his (its records'
           tails; en_cut; at most 8 pairs, 27 pattern slots, 8 bands, asserted by
           tools/msxenemies.py). A test build's thug now comes once RoboCop has the gun (x 1000
           on), 200 px ahead; RoboCop firing at it while it comes: on the Expert 150 ticks, 42
           with a pair of the thug's cut, 7 with a shot left out too, his pairs never; the most
           sprites on a visible line 8 (counted on the attribute table in VRAM); 225 dumps exact
           on each of the Expert, the HB-F1XDJ and the FS-A1GT, walking past it included (the
           thug in front). The Expert keeps 28.6-29 ticks a second while firing at the thug, 30
           walking alone.
        e. Done 2026-11-07: one thug slot (the cap's 1) drawn from its type, frame (+$12) and
           facing (+$14 bit 0) at its world position. Its rows follow RoboCop's in the table (he
           is in front; the arcade's order between his list and the thugs' is still to be
           checked), pattern slots 28-41 (uploaded when its picture changes, per set), colour
           rows after his (RSPR0 + his count, each tick), its own 216 rule, EC at the left edge.
           Its bands end on its own line: obj_draw draws an object's lowest row on its y,
           RoboCop's emitter on y - 1, and the thugs walk the street at y 479 (MAME), RoboCop at
           480: their soles share a line (with the bands ending a line early, a fifth band held
           the soles alone; type $01 now 8.4 sprites a picture on average, 11 at most). A test
           build's thug comes from x 760 when RoboCop passes 560, walks to 48 px from him,
           stands and turns: 200 dumps exact on each of the Expert, the HB-F1XDJ and the FS-A1GT
           (entering at the right edge, standing, RoboCop passing in front, leaving at the left
           edge). With the tag's 3 sprites the table can pass 32 (it did before the band fix):
           the budget (d) handles it; until then the enemy's rows are capped to what fits;
     The cap (2026-11-07, the user): up to 2 enemies at once, at most one on the street, never
     flicker, no software enemies; the original's damage by default; the cap and the damage
     multiplier build constants with test-build keys. Order: RoboCop's damage (his energy and hurt
     states), the enemies above the street, then the second slot.
     RoboCop's damage, done 2026-11-07: his energy (40, the arcade's default; make ENERGY=), his
     losses times DAMAGE_X (1, the arcade's own; make DAMAGE=), a thug's touch 3; energy 0: state
     6, frames $22 and $23 for 8 ticks each, then a new life at his place with full energy and 128
     ticks without losses, blinking as the arcade's does; a test build shows his energy after
     its tag. The new life's blink stays (the user, 2026-11-07). The hit's flash, done the same
     day (the user: it must exist, green, without lag): his silhouette for 8 ticks and a hit
     enemy's for 2 in FLASH_COL, entry 15 (440 shown, an olive green: the frozen palette's nearest
     to palette 15's greens; build/msx/ROBOCOP_ARCADE_test14_flash.png compares them); only his
     and its colour rows change, once a set at the flash's start and end (the rows' cache keys
     carry it). Still to come: lives, the timer, game over (M4).
     The night of 2026-11-07 (the user asleep, "continue with the next steps"): (i) the enemies'
     bullets (their table, moves, the ground, hits on RoboCop with the arcade's boxes and
     damage x DAMAGE_X, their sprites: cells $168-$16A and the spark $167 converted like his
     shots); (ii) the gunman up high ($02) in the one slot; (iii) the second slot (1 street + 1
     above); then the HUD. RoboCop's pattern slots shrink to his main entries (his pairs are
     never cut now: the key-4 test goes), freeing slots for the bullets.
     (i) and (ii) done 2026-11-07 (test14):
     - The bullets: 6 at once (eb_tab), made by the gunman's muzzle while it is in view and he
       is in play, moved in 8.8 at speed 22 by direction (the arcade's table, its direction-5
       quirk kept), gone 8 px out of view, a 3-tick spark on the street's ground, a 4-tick spark
       on his body (task_08's box by pose against $24DA's box by direction) with his loss 2 x
       DAMAGE_X. They wait while he draws the gun, as the arcade's objects do (the thugs too).
       Pattern slots 39-47 (EBULLETS), drawn behind him.
     - The gunman ($02, obj_02): rises (variant 1) or is up at once (2), aims every 60 ticks
       (frame 1 or 2, his facing), fires single shots (+$1E 1) or bursts of 4 (+$1E 2); hit by
       his shots only once up (box (0, -12, 10, 12)); killed: frame 3, a hop, the fall (frame 4
       held while he falls) to the street, frame 5 blinking, gone. The spawner takes him in the
       one slot for now (the others wait their turn).
     - The sprite order follows the arcade (MAME, `make order`): the enemy, RoboCop, the
       bullets, his shots last (they were first, in front); a shot or a bullet takes a row only
       while it is on the plane, so the table's 32 has 3 more rows when he is not firing. The
       budget counts the window of the enemy's lines and the bullets' (bcnt, a page, unrolled
       counts) and leaves out, in order, an enemy's pair, a shot, then the bullet.
     - A fix: the enemy's colour rows were kept per set across a tick without it (his rows took
       their place), so a still enemy showed his colours in one set (the gunman, every other
       frame).
     - Checks: 330 dumps exact on each of the Expert, the HB-F1XDJ and the FS-A1GT (95-142 with
       bullets; the gunman killed and falling across him on two of them); the Expert keeps
       29-30 ticks a second.
     (iii) done 2026-11-08 (test15): two slots, the cap's 2: slot 0 for an enemy on the street
     ($2B), slot 1 for one up high ($02); each has its own queue of waiting enemies.
     - The logic is untouched: en_update copies a slot's block (SL_LEN bytes) in at en_on, runs
       it there, copies it back. The sprites read each slot through its draw block (IY, DR_):
       its picture, record, anchor, 216 rule, pattern slots, set caches and row sources.
     - Pattern slots: RoboCop 0-19, slot 0 20-31 (12: the street thugs' main entries), slot 1
       32-45 (14: the gunman's), the bullets 46-54, the shots 55-59, the tag 60-63. A cut pair's
       one-layer version goes into its A's own slot (each set's slots hold the cuts they were
       last given, DR_SETCUT): no slots for the tails.
     - The budget works on absolute lines: both slots' bands (16) and pairs (16, en_cut a word)
       in one table; the window spans them and the bullets.
     - The table's order: the slot up high (mostly still: its place and colour rows stay), the
       street's, RoboCop, the bullets, the shots.
     - Speed (the Expert, the slowest): 29.3 ticks a second walking with the thugs, 26.6 with a
       thug and a gunman at once, 30 with one; the HB-F1XDJ 28.5 and the FS-A1GT 29.9 with two.
       The budget's quick look for a full line, the rows' base and a pick of the pair without a
       shift loop gained about a tick a second there.
     - Checks: 330 dumps exact on each machine (111-145 with both enemies on the Expert and the
       HB-F1XDJ); no shot or bullet left out; the table's 32 kept by cutting enemy pairs (86 of
       344 dumps), up to 32 sprites.
     - A z80asm trap found on the way: an equate named with a register's letter and "_"
       (L_LEN) as an 8-bit operand assembles as that register (`ld b,l`), without an error. The
       offsets are SL_ and DR_ now.
     - The user's answers on test14/test15 (2026-11-08): the flash's olive green stays, the
       MSX2's ~27 ticks a second with two enemies is acceptable, and the HUD takes layout C, a
       12-line strip under the play field, with room for ENEMY (a boss's strength).
   - The HUD, layout C. Done 2026-11-08 (test16; the arcade's HUD is in docs/ARCADE_ANALYSIS.md,
     "The HUD"):
     - The play field shows page lines 34-233 on display lines 0-199 (VIEW_Y 34). The strip is
       page lines 234-245 of pages 0 and 1: 3 black lines, one row of 32 cells of the arcade's own
       text-layer characters on lines 3-10, then a black line (tools/msxhud.py, build/conv/hud.png).
       The row holds POWER and its bar (one pixel a point, 5 cells at the default energy 40), TIME
       M:SS, and 1UP with the score's 8 digits (7 since 2026-11-09: the 8th's cell went to the
       weapon's count, shown between TIME and 1UP while weapon 1 is his). In a boss fight ENEMY and
       its 8 cells take the score's place: the arcade shows both, in two rows the strip has no room
       for.
     - The values follow the arcade:
       - the bar turns red under 8 points, TIME under 0:30;
       - the clock counts a second each 61 VBLs at 60 Hz or 50 at 50 Hz (the arcade's: 58 frames
         of 57.44 Hz), from the stage's 3:00, again at each new life;
       - at 0:00 RoboCop dies (state 6);
       - the points come at a kill: 100 for the street thug, 200 for the gunman and the thug who
         shoots.
       - No boss is ported yet. A test build's key 4 shows ENEMY with a boss of 64 points that
         loses one a second.
     - Colours: entries 1-7 are RoboCop's, the same in every stage. The HUD writes its own 8-15:
       the score's green, TIME's yellow, the red, the bar's three blues and its cyan, and a pink,
       graded like the play field.
     - The split. robocop2's method (5 blank lines, calibrated delays) would have taken half the
       strip. This one keeps every write within lines that look the same whatever their timing:
       - The interrupt routine runs in IM 2 from RAM (CFCFh; the table at CD00h). The BIOS's
         interrupt routine no longer runs, so the keys come from the PPI (kb_row).
       - FH comes at the end of display line 198 and is taken by interrupt, never polled.
       - The routine turns the sprites off with R#8, which takes effect at line 200. Past line
         199's last pixel it writes the strip's scroll (V9938 R#18 0; V9958 R#26 and R#27 0, R#25
         without MSK) and its colours 8-15, all during the three black lines 200-202. Those lines
         are black on every page and at every scroll.
       - The VBL puts back the play field's registers, colours and sprites.
       - vdp_cmd_go now keeps interrupts off only for R#17, not for its 15 indirect writes.
       - Measured in openMSX, in T-states from the FH rise: the sprites' write at 124-129, the first
         scroll write at 270-277 (line 199's last pixel is at 228), the last colour at 674-703.
         The glyphs' first line starts at 969. The FS-A1GT's port writes take 19 T-states, the
         others' 18.
     - The column jobs draw tile rows 2-14 only, row 14's first 10 lines. The V9938's page build
       copies only the play field's 200 lines, so nothing overwrites the strip.
     - Checked:
       - tools/checkframe.py now also renders the strip with the split's registers and colours.
         The cells must be h_row's, and h_row must be what the latched values make.
       - Three runs of 130 dumps were exact, on the Expert, the HB-F1XDJ and the FS-A1GT, freshly
         powered. They covered POWER 40 down to 5 (red), TIME 3:00 down to 2:23, the score up to
         1200, and ENEMY.
       - The clock poked to 0:03 ran out at 0:00: RoboCop died and came back with 3:00 and full
         energy.
       - Speed: on the Expert the split and the VBL's restore cost about 0.4 ticks a second
         (test15 29.6, 25.6, 25.2, 22.0, 20.4, 26.6 against test16 29.2, 24.8, 25.2, 21.6, 20.0,
         26.2, over the same run's 5-second windows).
     - The split needs a test on the user's machines: real VDPs' timing.
     - Still to come: the HI score (the title, game over), the TV icon with ":Full" (the weapon's
       ammunition, not read yet), and the stage-clear bonuses.
     - The window gunman ($07) stands at y 304: with the play field from world y 290, most of him
       will be above the screen. To be weighed when he is ported (VIEW_Y could come down a few
       lines at the street's cost).
   - The turbo R's R800 (the user, 2026-11-08: "precisamos ter suporte"). Done 2026-11-08 (test17,
     msx/turbor.asm; robocop2's docs/TURBO_R.md gives the hardware facts):
     - `cpu_detect` runs at the start, with the BIOS in page 0.
       - It checks for a turbo R: 002Dh = 3 and CHGCPU at 0180h.
       - It copies banks 0-1 (the code, 4000h-7FFFh) into the internal RAM's segment 4 and shows
         that copy in page 1 (`code_to_ram`, through page 2, whose cartridge comes back). The R800
         fetches the cartridge at 4-5 cycles a byte and its RAM at about 1.
       - It switches with CHGCPU(81h): the R800, ROM mode, the turbo LED on.
       - The R800 must prove itself against the turbo R's timer: 256 `djnz` turns under 64 E6h
         counts. Some Z80 turbo kits answer CHGCPU too. Otherwise CHGCPU(80h) returns to the Z80.
       - `isr_install` sets IM 2 on the CPU that runs the game: CHGCPU carries I, not the mode.
     - The split on the R800 (`isr8_rom`, at D000h, ISR_RAM a jump to it). The S1990 holds any two
       accesses to ports 98h-9Bh 62 cycles (186 VDP ticks) apart, so the writes take most of the
       three black lines. The split is therefore timed from its match:
       - FH comes first at the end of line 195. The routine sets R#19 for line 198 and waits for
         that match with the interrupts on and ISR_RAM's first bytes "pop hl / ret" (robocop2's
         sp_irq), so the main program's interrupts-off spells cannot delay it.
       - Then its own delays (DLY8A, DLY8B): R#8, then R#26, R#27 and R#25, then the 16 colour
         bytes. On the R800 the VBL leaves the palette's pointer at 8 by writing colours 0-7 again
         after 8-15, which saves the burst its R#16 write.
       - Measured in openMSX (FS-A1GT), in T-states from the match: R#8 at 115-128 (limits
         57-259), R#26 at 263-277 with DLY8B 63 (limit 228), the last colour at 883-897 (limit
         969). With DLY8B 75 (test17) R#26 is at 281-294 and the last colour at 901-914: 53-68
         T-states of margin on each side.
     - Checked: 390 dumps exact, play field and HUD, on the Expert and the HB-F1XDJ (Z80) and the
       FS-A1GT (R800), freshly powered.
     - Speed (FS-A1GT, the same run's 5-second windows): the Z80 (test16) 28.8, 25.2, 25.0, 22.0,
       20.2, 25.8 ticks a second; the R800 (test17) 30.0 in all of them but one 29.8: the game's
       cap (a tick every second VBL). The heaviest windows gain about half.
     - Validation in openMSX only: the user has no turbo R (robocop2's decision 4 there).
     - Not yet: PAUSE on the R800 (its flip-flop holds only the Z80); the OPLL's write timing,
       for the music to come.
     The waiting enemies' arrival, done 2026-11-08 (test18; the user: the enemies came at fixed
     points, not as the original's). The arcade spawns each record as it comes into view, and its
     point is then just off the view's left or right edge for the walkers, or a place of the
     scenery for those up high (docs/ARCADE_ANALYSIS.md, "Spawns"). With the cap an enemy may wait
     for its slot, and test17 brought it at its own place: in a logged walk (the Expert, the
     same keys) 11 street thugs came inside the view, 11 were removed at once (behind the margin),
     and 5 gunmen came out of view on the left, holding the slot up high. Now (`sp_turn`):
     - each waiting enemy keeps the camera of the moment its record came into view (`sp_qc`);
     - on the street it comes from the edge it was to come from: its place moved by the camera's
       move since then (the arcade's own place when the slot was free);
     - up high (the scenery's place kept): right of the view, as recorded; in the view, it rises
       into it (variant 1's entrance: the arcade's own in-view gunmen rise); left of the view it is
       gone (stage 1's camera never goes back) and the next waiting one has its turn.
     - Logged (the same walk): every street thug at 255-287 px (the right edge) or -17/-33 (the
       left); the late gunmen rose at x 61 and 157 of the view.
     - Checked: 120 dumps exact on each of the Expert, the HB-F1XDJ and the FS-A1GT (the gunmen
       rising among them). checkframe now draws the bullets in the attribute table's order (the
       first in front): a burst's bullet over its forerunner's spark differed by 4 pixels in the
       check's model only.
     The police car, done 2026-11-08 (test19, test20; the user: the car was missing, it should be
     drawn with the map so as not to cost resources, its siren must flash, and on the MSX2+ it may
     stand a little further on while the MSX2 keeps it in place). Stage 1 opens with RoboCop's car,
     the spawn list's first record (type $19, docs/ARCADE_ANALYSIS.md "The police car"), which the
     spawner passed over. It never moves, so it is drawn into the play field:
     - `tools/levelprops.py` draws it as obj_draw does, from its frame record, in the arcade's
       colours, into a layer for each VDP; `tools/msxlevel.py` puts the layers on after fitting the
       palette, so the stage's palette stays frozen (identical, checked) and the car takes its
       nearest colours.
     - The V9938 shows it at the arcade's place: 7 pieces on the map's grid, columns 0-4, rows
       11-13 (12 new tiles). Its light, a 7 x 4-pixel spot at the stage's left edge, shows until
       the camera has moved 7 pixels, as in the arcade.
     - On the V9958 the light would lie under the 8 masked pixels: the car stands 8 pixels further
       on (test20), so that the MSX2+ shows it as the arcade shows it at its screen's left edge (the
       arcade has only the car's front, cut at the stage's left end: the cut lies under the mask).
       Its cells (15, columns 0-5) are the V9958's own: the map is the V9938's, `map_load` patches
       the V9958's cells in RAM (stage1.v58 -> anim.inc's map58). 27 new tiles in all (365 -> 392:
       the tiles take banks 2-8, the map moves to bank 9).
     - The roof light (its last piece; cells $4DA, $4DB, $4DC, $4DB, 4 logic ticks each) is one
       map cell (column 0, row 11) on both. Its phases go to stage1.anim and .anim58;
       tools/mkrom.py keeps the rows and bytes they change (3 x 3, at byte 0 on the V9938, 4 on the
       V9958) as anim.inc; msx/props.asm (`an_update`, each tick) writes them by the CPU, as the
       HUD's cells are written, into the V9958's ring while it holds the column or the V9938's
       shown page while it holds it. The frozen palette has one bright red (500) and a near-black
       one (100): the arcade's bright and middle reds both take 500, so the light shows red for 12
       ticks and dark for 4 (the arcade: a pulse of four steps).
     - The arcade draws the car in front of RoboCop (its list, +$28 = 1, goes before his, as the
       thugs' does: inferred from the thugs'); in the play field he passes in front of it when he
       walks back to the stage's left end (x 272).
     - checkframe takes the V9958's cells and the light's phase in RAM (an_phase). Checked: 90 dumps
       exact on each of the Expert, the HB-F1XDJ and the FS-A1GT (the start, walking back over the
       car, walking on), the light's VRAM bytes following the phases on both VDPs.
     The hit flash's green and no blinking deaths, done 2026-11-08 (test21; the user: the arcade's
     enemies do not blink when they die; the flash should be a lighter green, for RoboCop too):
     - The arcade sets MXC06's flash bit on a dead enemy's last ticks (+$30; MAME's object log): the
       chip draws it every other video frame, a shimmer at 28.7 Hz, which reads as no blinking. The
       port hid it every other tick (15 Hz, a plain blink): it now draws it steadily until it goes.
       RoboCop's new life still blinks (the user's choice, 2026-11-07).
     - The flash's entry 15 now shows the arcade's flash green, 151 (raw 141), instead of the olive
       440: the frozen palette has no light green, and entry 15 is the least used (0.37 % of stage
       1: the FOXY LADY sign's letters and the beads of MADE THE AMERICAN WAY, which turn green; a
       few pixels of some enemies' pictures; none of RoboCop's). The user chose it on
       build/msx/ROBOCOP_ARCADE_flash_options.png (options: 440, 451, 151) and confirmed the
       scenery's change. tools/msxlevel.py's SHOW_SET writes stage1.show.pal: every picture keeps
       its pixels on its entries (the converters match the fit's .pal), only the shown colour
       changes; tools/mkrom.py and tools/checkframe.py take the .show.pal.
     - Checked: 80 dumps exact on each of the Expert, the HB-F1XDJ and the FS-A1GT (39 with his
       flash, 11 with an enemy's, 84 with a dead enemy drawn).
     Type $01, the thugs who stop and shoot, done 2026-11-08 (test22; the user: "continue the
     port, following the original's logic"), msx/obj01.asm, from obj_01 read in full
     (docs/ARCADE_ANALYSIS.md):
     - The script by variant and the actions stage 1 uses: walk to him (1), aim (5: frame 6, 7 or 8
       by his direction), fire (4: one shot, or a burst of 4 for +$1E 2), jump (6), again (8),
       walk on (9), walk into view (10), walk to and fro (11); their frames, obj_face,
       obj_ground_walk (turning back where the ground ends), obj_range_back. Actions 2, 3 and 7
       are in no stage 1 script: not ported yet.
     - obj_after's gravity and ground for it: the three landing probes, the snap to the ground,
       gravity 1 px a tick up to 7, leaving the ground at a quarter of its speed, gone 128 px under
       the view. The ground: tools/ground.py's cells, per map column a mask of the solid rows and
       one of the street's (tools/mkrom.py's ground.inc), `gnd_probe`.
     - Its muzzles (dx, dy, direction by +$1E and the aim's frame) through the gunman's code
       (`en_muzzle`); its boxes by frame (9 in the air: y - 24, 8 x 24); his shots, punch and its
       touch as the street thug's (it dies of the touch, his loss 3, the bounce); no hit flash
       (FUN_4BA2 skips type $01); 200 points.
     - Its death: (10, 1), (11, 5), (12, 16). On the ledge (slot 1), killed off the street it
       becomes a falling type $02 (y - 32), as the arcade's: the gunman's death, falling through
       the ledge to the street. In slot 0 a thug killed in a jump's air keeps its own death and
       falls to the street: the gunman's falling picture has 14 sprite rows, the street slot 12
       pattern slots (a difference).
     - Slots: variants 1 and 3 on the street (slot 0), 4 on the ledge (slot 1). A ledge thug
       whose place is in the view when its turn comes comes from just off the view's right edge
       (its record's +24), else its left one, where the ledge is there; else it is skipped.
     - Variant 3 wears the object palette 12 (blue clothes, a lighter skin): converted as
       "01:12" (tools/msxenemies.py; the type byte with bit 7 in the ENE table, en_rec picks it
       by +$13), its skin pens matched by hand as the thugs' (MATCH_AS_PAL), never on the flash's
       entry 15. New content: for the user's review.
     - The street queue: with type $01 on the street too it filled up and the type $01 thugs
       came half a minute late. Now a full queue drops its oldest enemy, and a waiting street
       enemy expires once the camera has moved a screen (256 px) since its record came into view;
       a street enemy's place stays on the map's street (a right one past the map's end comes at
       its last pixel).
     - Checks (openMSX): a walk on the Expert (80 dumps exact: the variant 1 thugs walking,
       aiming, firing, dying, bounced); with test-only injections (a slot freed and a record queued
       in Tcl) variant 3 on the HB-F1XDJ and the FS-A1GT (walking in, its jump, killed in the air
       and falling) and variant 4 on the ledge (from the right edge, to and fro, aiming down and
       firing): 100 + 80 + 50 dumps exact.
     Next: the window gunman ($07, y 304: mostly above the play field), the runner ($05), the
     events ($19 is the police car; $1D, $14's camera lock), then the stage's end.
     Engine 2 (2026-11-08, the user: bring robocop2's best so that the hardware's limits do not
     show; docs/ENGINE2_PLAN.md): the measured state (the caps, the colour cuts, the MSX2's speed
     and where its time goes) and the order: steadier cuts and the HUD, a tile cache, play-field
     objects for the enemies that stay put, the sprite traffic.
     Done 2026-11-08 (docs/ENGINE2_PLAN.md, "Progress"): steadier cuts and the HUD's redraw, the
     sprite uploads through OUTIs, the tile cache, and the play-field objects: the gunmen up high are
     no longer one at a time but as many as the arcade shows, in all 16 colours.
     2. the object engine: the spawner (task_07) on the stage's list with the cap, the slots,
        `obj_after`'s moves and removal, type $2B's walk. Done 2026-11-07 for the street thug:
        stage 1's list as data (tools/spawnlist.py --inc), the walk in order with the cap 1 (a
        street thug that comes while the slot is taken waits its turn; since test18 it then comes
        from its edge, see "The waiting enemies' arrival"); the walk, frames and removal as the arcade's; the types not ported yet
        (the thugs who shoot, the gunmen, the runner) and the events are passed over;
     3. the sprite budget: RoboCop 5, an enemy 3, the shots in the rest; RoboCop's OR layers
        drop on a line that would pass 8 (robocop2's adaptive budget);
     4. hits: RoboCop's shots and punches against enemies (`obj_step3`, the death scripts), the
        enemies' bullets and contact against RoboCop (his states 2, 4, 6 and the energy), the
        damage parameter. Done 2026-11-07 on his side: his shots, his punch and the touch kill a
        street thug (the arcade's boxes and damages), its death script ($512E: frames 6, 7, 8,
        the last blinking its last 8 ticks), the bounce off him; an enemy within his fist makes
        his attack a punch. Still to come: his own loss (3 a touch, the enemies' bullets), his
        hurt states, the 2-tick flash of a hit. test12: the Expert, the HB-F1XDJ and the FS-A1GT,
        punches at the start and shots later, 355, 195 and 195 dumps exact, 8 sprites a line at
        most;
     5. types $01 (thugs who stop and shoot), $02 and $07 (gunmen), $05 (the runner), the events
        ($19, $1D), then the end of the stage. (There is no camera lock: RoboCop stops at the
        restaurant at a stack of crates, task_18's solids; $07 is an animated prop, $14 a pendulum
        not in stage 1: docs/ARCADE_ANALYSIS.md, "The solids".)
     6. The crates, done 2026-11-08 (msx/crates.asm, run from RAM): stage 1's two stacks drawn into
        the map's tiles (tools/levelprops.py, tools/msxlevel.py: each stack's cells in each state,
        20 more tiles), solid for RoboCop (he stops at x 1202 as in the arcade, stands and lands on
        them, falls off), broken by his punch (standing the crate on top, crouched the one below;
        200 points), the first stack's lower crate leaving its pickup (500 points; 320 ticks, then
        192 blinking). A state change patches the map in RAM and copies the cells that change from
        the tile cache (one VDP command a feed, the page being built first). Not yet: the debris
        (explosion kind 24), the pickup's weapon 1 (a three-way shot, player_shot_1: kept in
        wp_kind), the enemies and the bullets against the crates. Checked with test24 (after the
        checker's fix: docs/ENGINE2_PLAN.md): 160 dumps exact on each of the Expert, the HB-F1XDJ
        and the FS-A1GT (every state, him on a crate), and the usual walk's 170 on each.
   - **The code run from RAM** (msx/ram2.asm, 2026-11-08): the fixed code banks (16 KiB) were full;
     tools/mkrom.py assembles msx/ram2.asm after msx/game.asm with its labels into a ROM bank,
     init copies it to D680h-DFFFh, and its entry points are a jump table msx/equ.inc names (mkrom
     checks them).
   - Enemy logic ported.
   - The cap parameter with its test-build switch shown on screen, and the damage parameter.
   - The hit test, from the HuC6280's uploaded routine.
4. **M4: level 1 complete.**
   - The HUD in 212 lines.
   - Sound: the R65C02 driver's music and effects onto PSG/SCC/FM.
   - The title with the credits (Data East; licensed from Ocean Software; Orion Pictures), the
     intro, game over; no coins.
   - Stage 1's other objects (docs/ARCADE_ANALYSIS.md, "Past the crates"): the motorcycle ($05)
     with its explosions and flying wheels, the crates' debris, the bald thrower ($1D, $1E), the
     end boss ($2C) and ED-209.
   - ED-209, the user's decision (2026-11-09): too big as the arcade draws it for the MSX2, the
     MSX2+ and even the turbo R; the port draws it smaller, so that it costs neither speed nor play.
   - The motorcycle and the explosions, the user's decisions (2026-11-09, on
     build/msx/ROBOCOP_ARCADE_bike_sizes.png): in software the bike would cost about 50 ms of VDP
     time a frame on the MSX2 (an LMMM of 32 x 48 takes about 10 ms), so it is made of sprites,
     and the MSX shows 8 sprites a line for RoboCop, the enemy and the shots together.
     - The bike at 80 % (64 px wide, 4 sprites a line). Its wide part (wheels and body) stays below
       the height of RoboCop's shots, standing or crouched. While it is on screen it holds the
       street's enemy slot alone. When a line is full, the bike loses colour first.
     - The explosions at 2/3 (32 x 32), one at a time: each starts when the one before it ends
       (the arcade starts the bike's three 8 ticks and 1 tick apart).
5. **M5 and on: the rest of the game.** Maps 2-7, the bosses, the two shooting bonus rounds, the
   ending; speed passes; release candidates. The plan, its order of work and its checks:
   [FULL_PORT_PLAN.md](FULL_PORT_PLAN.md) (2026-11-11).

## Real machines (test44, 2026-11-10)

The user's reports on test43: the MSX2 Hotbit keeps its strokes and a line flashing right above the
HUD while the scenery scrolls, its HUD showed STAGE CLEAR at 2:54 (a photo); on the SX-2 with the
MSX Pico+ the SCC did not work; the C-BIOS MSX2 and MSX2+ did not behave normally.
- **Power-on RAM.** openMSX powers its machines on with a fixed pattern; a real machine with
  anything. Filled with random bytes at power-on (openMSX `debug write_block {Main RAM}`), the RAM
  reaches the game's start as it was (the BIOS leaves C000h-F37Fh alone): ED_PH 67, ed_job 242 in
  one try. hud_init ran before init cleared ED-209's bytes, so the HUD built its row with ED_PH >= 3:
  STAGE CLEAR in the score's place (the Hotbit's photo); test43's `pump`, called in hud_init's
  cells, ran a motorcycle job of garbage (an HMMM of 254 x 255 over pages 0-1, found on the C-BIOS
  MSX2+, whose BIOS left such values: the ring's columns 16-17 gone). Now init zeroes the game's
  RAM (C000h-F37Fh) before anything else, and every check runs with random power-on RAM, a seed
  a machine. A stray job like these writes over the strip's black lines too, in both pages: the
  likeliest cause of the Hotbit's flashing line (the pages alternate while the camera moves).
- **The split's timing**, measured (openMSX, the Expert: the FH probe and the writes): R#18 for the
  strip 1728 VDP cycles after FH (median; at most 2382), inside the strip's first black line, 360
  cycles after line 199's last pixel; the HUD's colours done 4044-4698 cycles after FH, inside the
  black lines. Left as it was in test44.
- **test45: the split as robocop2 made it for the same Hotbit** (the user's video of test44: the
  strokes and the line above the HUD unchanged; frame by frame the strokes scroll with the scenery,
  so they are in VRAM, and the line is a full-width light line in some frames only). Two of
  robocop2's Hotbit findings the split did not follow: no VDP write right after the read of S#1
  that acknowledged FH (the Hotbit lost such writes; a lost first byte of a port 99h pair pairs the
  next bytes wrongly: registers and the VRAM address pointer of a main program's transfer under way
  go astray), and the HUD's registers changed inside display-off lines. Now FH comes at the end of
  line 197 (SPLIT_R19Z, the Z80 only), SPLIT_GAP turns (195 T-states) before the first write, the
  display off from line 200, the sprites off, the strip's scroll and colours, the display on for
  line 202 or 203 (msx/isr.asm, the measures there). The turbo R's split (isr8_rom) is unchanged.
- **The SCC on the MSX Pico+** (robocop2's docs/MSX_ARCHITECTURE.md, "Stores to the SCC"): its SCC
  misses one store in four through (hl) or (de); the music's periods and volumes and the effects'
  start and volume went through (hl). Now every register store is to a fixed address (sound.asm
  scc_vol, scc_per), the channels' enable is written again every VBL, the waveforms keep ldir and
  ldi. In openMSX the music's SCC writes are the same as test43's, write for write.
- **test45 on the Hotbit: dots** (the user's video, 2026-11-10). The long strokes are gone. Dots of
  one or two bytes now appear in the scenery at random and scroll with it, so they are written in
  VRAM; openMSX never shows them. openMSX watched the VDP's ports through the whole check walk on
  the Expert, looking for port 99h pairs, status reads and palette writes made with the interrupts
  on (the interrupt routine could split them). It found none in the game's code, only the BIOS's
  at power-on. So the cause lies in something a real V9938 does that openMSX does not model.
  **VRAM LAB 1** (`make lab`, msx/lab.asm, tools/mklab.py; LAB 2 now, below) is for the user's
  Hotbit. It makes the
  game's kinds of VRAM traffic under the game's conditions, reads everything back and counts the
  wrong bytes:
  - the whole VRAM (a cell or chip fault);
  - the CPU's OUTIs from the cartridge and from RAM, with and without the game's interrupts;
  - chains of HMMMs (an error made by any copy is carried to the last), alone, with S#2 polls,
    with the CPU's writes, and with the interrupts with and without the split's blank (test45's
    display-off band, the change that came before the dots);
  - 16 x 16 tiles and LMMM TIMP (the motorcycle);
  - stray writes into the shown page or into the chains' source.

  A run takes 72 s on the Expert; the interrupt tests have 5 line interrupts and the VBL a frame,
  as the game does. In openMSX every count is 0 on the Expert, the HB-F1XDJ and the C-BIOS MSX2,
  and no access is too fast. Bytes put wrong in VRAM by the debugger during a run were counted,
  with their addresses, values and bits.

  On the user's SX-2 with the Pico+, LAB 1 showed a blue screen and nothing else. It set SCREEN 5
  with the BIOS's CHGMOD from the cartridge's INIT and printed its results with CHPUT; the game
  calls nothing of the BIOS after ENASLT, and it runs there. openMSX has no MSX2+ like the SX-2's
  BIOS here to try. **LAB 2** calls the BIOS only for ENASLT, as the game does:
  - SCREEN 5 by the game's registers (scrinit_far.asm's regtab) and its sprite set 0;
  - its own text, drawn with the font the main ROM's CGTABL points to;
  - VBLs counted by polling S#0;
  - IM 2 from the start.

  A status line at the top names the run and the test under way, so a photo of a stuck lab tells
  where it stopped; P skips that line. After an interrupt test, the VBL's registers come back, so
  the next test has the sprites on again (in LAB 1, the last split could leave them off). In
  openMSX: all 0 on the Expert, the HB-F1XDJ, the FS-A1GT and both C-BIOS machines, nothing too
  fast; a byte put wrong in the shown page during a run was found by P.

  LAB 2 showed its counts for 8 s after every run and went on; the user wants the results to stay.
  **LAB 3** behaves as follows:
  - It runs 10 times (about 11 minutes on the Expert), then shows the counts and stays there.
    The space bar starts 10 runs more, and the counts add up.
  - A short press of the space bar during a test is latched in the VDP waits. The lab stops after
    that test and shows the counts.
  - The status line reads "LAB 3  RUN 003/010  TEST x  ERRORS 00000" (the wrong bytes so far).
  - Counts are printed in decimal. The interrupt counters are the last run's: about 12,650 line
    interrupts and 2,540 VBLs at 60 Hz.
  - The first four wrong bytes get a line each.

  In openMSX: 10 runs on the Expert with all counts 0, nothing too fast, the results kept, and
  the space bar going on to 20; the stop after a test; one run each on the HB-F1XDJ and the
  C-BIOS MSX2+, all 0.

  **LAB 3 on the Hotbit** (the user's photo, 2026-11-10, 10 runs; the Pico+ in the game's mode;
  measured):
  - **No errors:** the whole VRAM (both 64 KiB halves, no bit), the CPU's OUTIs from the cartridge
    and from RAM with and without the game's interrupts (A, C, c), and the HMMM chains alone, with
    the CPU's writes or with S#2 polls (D, E, F).
  - **Errors in the chains, with the game's interrupt routine running:**
    - G 2230 wrong bytes (with the blank), g 2398 (without it);
    - H 1305 (CPU area 55), h 1198 (49);
    - K 256 (CPU area 6), L 240 (37).
  - **Stray bytes:** 2792 in the shown page (P). The chains' source page had none (S 0).
  - **The first wrong bytes** were in D2: 098CFh 1Ah>11h, 099B0h 9Dh>22h, 099B5h DEh>22h,
    09D0Eh 24h>33h. The bytes read are the shown page's band colours of lines 8-63.
  - The last run took 15,323 line interrupts and 3,076 VBLs: it ran about 20 % longer than in
    openMSX, since the Pico+'s waits slow the CPU.

  So on that V9938, something the interrupt routine does while an HMMM runs sends some of the
  command's reads and writes to other addresses, the shown page among them. That is the game's
  dots: the game's interrupts come while its scroll, tiles and motorcycle copies run. The CPU's
  own transfers are not hit, and the blank is not the cause (g = G). [inference: which register
  write or read it is]

  **LAB 4** runs the same chains (S#2 polled) under interrupt routines that each do one more thing
  than acknowledging:
  - F: no interrupts (control).
  - I0: one line interrupt a frame (S#1, S#0, R#15 only).
  - IS: the game's five line interrupts (R#19 rewritten).
  - IS plus one of:
    - 18: R#18 changed;
    - 18S: R#18 written with the same value;
    - SP: the sprites toggled (R#8);
    - SPS: R#8 written with the same value;
    - PAL: colours 8-15;
    - TAB: R#2, R#5, R#6 written with the same values;
    - BL: the blank.
  - ALL: all of them (LAB 3's G).
  - NP: ALL with no polls.

  Each test reports the wrong bytes of the last copy, the stray bytes in the shown page (the bands
  drawn again after a hit) and its first wrong byte. A run takes 51 s on the Expert. In openMSX:
  all 0. Bytes put wrong with the debugger were counted on the right rows: a shown-page byte in
  test 18 (PAGE0 1 there only); a source byte in SP (copy errors from SP on, S 1).

  **LAB 4 on the Hotbit** (the user's photo, 2026-11-10, 10 runs; measured; copy errors, then
  stray bytes in the shown page):
  - **18, R#18 changed:** 572 and 212.
  - **ALL:** 1051 and 478.
  - **NP:** 839 and 320.
  - **Every other test 0:** F, I0, IS, R#18 written with its value (18S), the sprites toggled and
    R#8 rewritten, the palette, R#2/R#5/R#6, the blank.
  - S 0.
  - First wrong bytes: 09631h 41h>11h (18), 09626h D2h>16h (ALL), 09693h C2h>CDh (NP).

  **Found:** on that V9938, changing R#18 (the display adjust) while a command runs sends some of
  the command's accesses to other addresses. The game changes R#18 at the split (the strip's 0)
  and at the VBL (the fine scroll on the V9938) while its page copy, tiles and motorcycle run:
  the dots. openMSX does not model it, and the MSX2 Technical Handbook does not mention it.
  robocop2 uses the same R#18 scroll and strip on the V9938.

  **The fix to check (LAB 5):** R#18 changes only with no command running.
  - Before changing R#18 (at the split or the VBL), the interrupt routine stops a running command
    (R#46 = 0).
  - The split shuts a gate that the VBL opens after its R#18, so no command starts between them.
  - Every command goes through cmd_go, which keeps its 15 bytes. vdp_busy issues a stopped
    command again (it is idempotent: copies and fills from areas it does not write).
  - Every command must fit between a VBL and the next split, or it is stopped every frame and
    never ends. LAB 5's first build hung on LMMM bands of 240 x 16 (30,000 stops in openMSX): its
    copies are bands of 240 x 16 for HMMM and 240 x 2 for LMMM. The game's 150-ms page copy will
    be cut into bands.

  LAB 5's tests:
  - F: control;
  - 18: unprotected (LAB 4's errors);
  - 18I: R#18 changed only when idle, else put off;
  - 18P: stopped and reissued;
  - ALP: the whole interrupt routine, protected;
  - KP: 16 x 16 tiles, protected;
  - LP: LMMM TIMP, protected.

  A run takes 35 s on the Expert. In openMSX: all 0. Stops per run: 18I 332 (put off), 18P 255,
  ALP 253, KP 62, LP 150.

  **LAB 5 on the Hotbit** (the user's photo, 2026-11-10, 10 runs; measured; copy errors, page-0
  errors, stops):
  - **18 (unprotected):** 392, 123, 0.
  - **18I:** 6, 3, 2,179 (put off). First wrong 03406h 66h>82h.
  - **18P:** 0, 0, 2,525.
  - **ALP:** 0, 0, 2,530.
  - **KP:** 0, 0, 662.
  - **LP:** 1, 0, 1,953. First wrong 12C89h 49h>40h, D1's old content: the fill had missed that
    byte.
  - S 0.

  So stopping the running command before the change works. A change with the VDP idle is not
  enough (18I): a command that starts right after an R#18 change can be hit too. [inference] LP's
  one byte is the same thing through a hole in LAB 5: the interrupt could come while the main
  program wrote a command's registers, and the command then started right after the change.

  **test46** (msx/vdp.asm, msx/isr.asm, msx/isrfar.asm):
  - **Stopping.** cmd_stop stops the running command (R#46 = 0) before R#18 changes, and shuts a
    gate.
    - The split: on the V9938 it is the gap after the S#1 read. x_isr_copy patches "nop / call
      cmd_stop" over SPLIT_GAP's loop, so the write comes 28 us after the read.
    - The VBL: when the scroll's R#18 differs from the strip's.
  - **The gate.** The VBL opens it after its writes. vdp_issue writes R#32-R#45, then starts the
    command (R#46) only with the gate open; on the V9958 the gate never shuts, so there is no
    check there.
  - **Reissue.** vdp_cmd_go keeps every command in last_cmd. vdp_busy issues a stopped or held
    command again; the game's commands are idempotent copies and fills.
  - **Bands (V9938 only).** vdp_cmd_go cuts a block command over about 5 ms into bands of its
    lines: 800 bytes for HMMM/HMMV, 640 pixels for LMMM/LMMV. vdp_busy issues the next band.
    - The game's long commands (measured in openMSX from issue to the first idle poll): the
      scroll's page copy 240 x 200 (~150 ms); ED-209's LMMM 84 x 84 and HMMM 90 x 101; HMMM
      102 x 84; the motorcycle's 62 x 69.
    - Uncut, these could never end under stops.
    - On the V9958, bands made a VBL show the motorcycle's single copy into the ring half done.
  - **Interrupt latency.** vdp_busy holds the interrupts off only for the S#2 read, as before.
    The first build held them off longer and the split's writes came up to 160 us late.
  - **Room.** The interrupt routines' sources moved to the far bank. robo_init keeps only the
    values that are not 0, since init clears the RAM. The fixed code now has ~90 bytes free, the
    far bank ~10.

  Measured in openMSX (random power-on RAM, the walk to 94 s):
  - **Pictures:** 235 exact on the Expert, the HB-F1XDJ, the FS-A1GT, the C-BIOS MSX2 and the
    C-BIOS MSX2+.
  - **The Pico+ rule:** no read of B800h-BFFFh with 3Fh at 9000h. No access too fast.
  - **VDP port audit:** only the BIOS's at power-on.
  - **On the V9938, per walk:**
    - about 8,100 cmd_stop calls and 1,600 commands really stopped (S#2's CE up);
    - about 4,000 bands;
    - the split's display-off 1968-2766 VDP cycles after FH and the display-on 5202-6000
      (test45: 2238-2760, 5472-5994; R#1's latch for line 200 at 2966, for line 203 at 7070).
  - **On the V9958:** no stops, no bands; the split 2166-2928 and 5400-6162.
  - **Speed** (displays a second, 10-90 s):
    - Expert 12.40 (test45 13.35: 7 % fewer, the price of the stops on the MSX2);
    - HB-F1XDJ 13.36 (13.65);
    - C-BIOS MSX2 12.39, C-BIOS MSX2+ 13.41, FS-A1GT 28.95.

  One check of the first V9938 build caught the motorcycle's restore of its old place a tick
  late, at a VBL that had just stopped a command. It was not seen in the final build's checks.

  **test46 on the Hotbit: unplayable** (the user, 2026-11-10). The game stopped for about a
  second at every step of RoboCop's, and the motorcycle was practically invisible. Two faults of
  test46's, neither caught by its checks (pictures, displays a second, the split):
  - **The page copy's bands were issued only when the main program polled the VDP**: between the
    tick's stages and in the motorcycle's pump, never during the VBL's interrupt (the music). The
    V9938's page build went much slower, and the game holds its tick while the page the camera
    needs is being built (cam_ready38). openMSX, from 10 to 50 s on the Expert: test45 held the
    tick 33 times, test46 225. The checks counted displays, not holds.
  - **vdp_busy lost DE and HL when it issued the next band** (band_next ran before the pushes).
    The sprites' upload and the motorcycle's feed loop call it: the bike's state lost. [inference:
    the Hotbit's invisible bike, with the starved jobs below]
  - While the page copy runs, the V9938's motorcycle gets no job (bk_scroll), so the slower copy
    starved it too.

  **test47:**
  - cmd_kick, in the VBL's interrupt after its writes, issues a stopped command or the next band,
    so the VDP works through the music.
  - The pump issues them too, from the tick's long loops.
  - cmd_lock keeps the two apart.
  - vdp_busy keeps DE and HL.
  - The V9938 split's gap is cmd_stopg: one more turn, then cmd_stop. Its first VDP write comes 32
    us after the S#1 read, its register byte 37 (robocop2 saw this Hotbit lose writes closer than
    21 and 29).
  - The bands' tables are merged into one: logical commands take half the lines.

  Bands of 400 and 1,600 bytes held the tick more often than 800 (135 and 103 against 75, test46
  with the kick).

  Measured in openMSX:
  - **Pictures:** 235 exact on the five machines.
  - **The split:** V9938 off 2070-2940, on 5304-6174; V9958 2166-2946, 5400-6180.
  - **The Pico+ rule** kept, nothing too fast.
  - **The tick held, Expert, 10-94 s:** test45 33, test47 89.
  - **At 2.5 MHz** (the Hotbit's slower CPU), 10-50 s: test45 31, test47 50, test46 225.
  - **Displays a second:** Expert 12.78 (test45 13.35), HB-F1XDJ 13.61 (13.65).
  - **The motorcycle** shows whole at 2.5 MHz.

  Lesson: a change to the VDP's work is checked by the scroll's holds and the camera too, not only
  by pictures and displays a second.

  **LAB 6** (cf4a, 2026-11-16; `make lab6`: msx/lab6.asm, tools/lab6.tcl, tools/lab6res.py) tests
  the second sprite table switched at a line (docs/CHARACTERS_FIRST.md, the user's decision of
  2026-11-16; build/archive/m2/cf/cf3b.md item 8). Table A holds the rows on lines above S+2, table
  B those from S-2; the rows within 2 lines of S are in both. A line interrupt at S-2 writes R#5 (B),
  the VBL writes it back (A); R#11 stays 3.
  - **Tables:** the game's sets (set 0 R#5 DFh R#6 3Eh, set 1 D7h 3Ch), flipped every two frames at
    the VBL as show_set does; the B tables at 1F800h (set 0, R#5 F7h) and 1FC00h (set 1, R#5 FFh),
    colours at +0 and attributes at +200h.
  - **The probe:** a pair of sprites in B only (A parks them under the display) whose one line
    overlaps on line S+k, k -6..+6, at entries 0-1 or 30-31 in turn; every other sprite has IC = 1.
    S#0's C bit, read at the VBL, says whether B was in force on line S+k; each k's share of the
    frames gives the landing line and its jitter. openMSX models the bit on this path.
  - **The scene:** V, one entry in both tables, red in A and green in B, on lines S-8..S+7; five
    barcodes crossing S in both tables (a colour a row), each with the same barcode in the bitmap
    beside it; a barcode in A only ending on S-3 and one in B only starting on S+2; a ruler (every
    line; S-2 and S+2 yellow, S white). Lines S-1..S+1 hold 8 sprites when the pair is there.
  - **The routine** (IM 2 from RAM): S#1 and its FH; the R#5 write 115 T (32 us) after that read,
    with no added loop (the dispatch alone keeps the Hotbit's 21/29 us), then R#19 for the split:
    447 T in all with the acknowledge, R#5's register byte at 221 T (about 350 T without the lab's
    counters). The split at line 197 makes the game's writes (display off and on, R#16, sprites
    off, colours 8-15); a split whose FH comes while the switch's routine runs counts as late, one
    whose FH never comes as missed.
  - **Load:** LAB 5's HMMM chains throughout (16 copies of 240 x 64 in bands of 16 lines, the last
    checked), the main program's interrupts off for 10-60 T at random places (the game's worst,
    idelay, is 64 T); the shown page's bands checked after each setting, the source page after
    each run. R#18 never changes.
  - **Settings** (at least 300 frames each; two runs, then the results stay): NO (R#5 rewritten
    with A's own value at S-2, no flip: the control); FL (the sets flipped at the VBL: the game
    today); SW at S 176 with 0, 1 and 2 lines of delay added before the R#5 write, R#23 still or
    scrolling (7 lines a display, past the values that would put a row's Y at 216); SW at S 128,
    152, 191, 196, 197 and 198; RI at S 199 and 207 (no interrupt at S-2: the split writes B first).

  **LAB 6 in openMSX** (the Expert, the HB-F1XDJ and the FS-A1GT on its Z80, freshly powered with
  random RAM; two runs, 303-309 s; the three the same within a ninth; build/m2/cf/cf4a):
  - **Landing:** B is in force from line S+1 in every frame and already on line S in 8-9 ninths of
    the frames, never before S. One line of added delay: from S+2 (S+1 in most frames); two: from
    S+3 (S+2 in most). R#23 scrolling and S 128-191 the same.
  - **Seams:** with no delay or one line, the landing stays within S..S+2: the A-only barcode ends
    whole, the B-only one starts whole, the rows in both tables are unchanged. Two lines cross the
    band (S+3 in some frames). openMSX models the fetch only by line.
  - **Commands:** 0 wrong bytes in every setting, the source page 0 (openMSX does not model the
    Hotbit's fault: the answer is the Hotbit's).
  - **The split:** the switch's FH 2 lines above the split's (S 197) or more: no split late or
    missed on both VDPs; 1 line (S 198): every split missed (651, 651, 644 in two runs). Riding on
    the split (RI), B is in force on line 199 in 8-9 ninths of the frames and never on 198; the
    sprites go off from line 200.
  - Nothing too fast; LAB 5 builds byte for byte as before.

  **LAB 6 on the Hotbit** (the user's photo, 2026-11-16, 2 runs, VDP 00, a real V9938;
  build/archive/m2/cf/lab6_hotbit_results.jpg):
  - **Wrong bytes:** NONE, FLIP, SWITCH and SOURCE all 0. A mid-frame R#5 write of another value does not harm the
    running copies on the real V9938: LAB 4/5's fault comes from R#18 only.
  - **Late and missed splits:** none, apart from row 14 (S198), whose splits are all missed by design. The switch's FH
    can come 2 lines before the split.
  - **Run size:** 5,514 frames in the last run, 8,999 samples.
  - **The probe:**
    - Rows 03-13, 15 and 16 read `*` at every k from S-6 to S+6, in both places; row 16 has a few '9's.
    - The switch cannot land 6 lines before its own FH (S-2). The FH and the write were timed as on the other
      machines.
    - Row 14, the only row whose split never runs, reads place 0 `0000000 9 *****` (S+1 in about 9 ninths, S+2
      always) and place 1 `0000000******` (S+1 always).
  - **Found (measured):** whenever the HUD's split runs (display off, R#16, sprites off, colours 8-15, display on),
    the real V9938 sets S#0's collision bit in every frame, wherever the probe's pair is. openMSX and the SX-2 do not.
    So the probe measures the switch on this VDP only when the split does not run.
  - **[inference]** The V9938's sprite logic evaluates something around the display-off/on at the split, a collision
    the screen never shows (sprites are off then). The game runs the same split today, and the user has reported
    nothing there. Asked the user whether anything odd showed during the run.
  - **The landing on the V9938 (row 14 only):** S+1 to S+2 for entries at the table's start, S+1 at its end. That is
    between openMSX (S to S+1) and the SX-2 (S+2). Entries late in the table see the new table a line sooner: the
    write lands during the line's sprite search.

  **The user's look at the Hotbit (2026-11-16):** "durante o teste no hotbit percebi pontinhos no teste na parte de
  cima da tela, mas os pontinhos sumiam e nao na area do HUD". Every wrong-byte count was 0, so the dots were not
  left in the checked VRAM: they were on the screen only, or in an unchecked area that was drawn again. Two
  candidates:
  - **LAB 6's own R#23 changes** at the VBL (regs_frame, the scrolling settings) are made while its copies run.
    LAB 6 has no stop-and-reissue, and the game always stops a command before changing R#23.
  - **The V9938's sprite logic around the split** (display off, sprites off, display on), the same thing that sets
    the collision bit in every frame, showing at the next frame's top.

  cf4b's test build tells which one it is: the game keeps its R#23 rule. Its notes ask the user to watch the
  screen's top on the Hotbit.

  **For cf4b, from the three:**
  - The switch is safe for the copies on the real V9938, and it can come 2 lines before the split.
  - The landings span S to S+2. Each line of the game's worst delay adds one.
  - Hold every row that touches S-2..S+3 (S+4 if the game's worst delay passes a line) in both tables.
  - If a finer V9938 reading is wanted, read S#0 in the split's handler before its display-off (a LAB 6b, or cf4b's
    test build). The collision bit up to the split is then the switch's alone.
  **LAB 6 on the SX-2** (the user's photo, 2026-11-16, 2 runs, VDP 02; build/archive/m2/cf/lab6_sx2_results.jpg):

  | Row | Setting | Place 0 (entries 0-1), k -6..+6 | Place 1 (entries 30-31), k -6..+6 |
  |---|---|---|---|
  | 03 | S176, D0 | `00000000*****` | `00000000*****` |
  | 04 | S176, D1 | `000000000****` | `0000000009***` |
  | 05 | S176, D2 | `0000000000***` | `0000000000***` |
  | 06-08 | R#23 scrolling, D0/D1/D2 | as 03/04/05 (`9` absent) | as 03/04/05 (`9` absent) |
  | 09-11 | S128, S152, S191 | `00000000*****` | `00000000*****` |
  | 12 | S196 | `00000000****0` | `00000000****0` |
  | 13 | S197 | `00000000***00` | `00000000***00` |
  | 14 | S198 | `00000000*****` | `00000000*****` |
  | 15 | S199, riding | `00000000*0000` | `00000000*0000` |
  | 16 | S207, riding | `*000000000000` | `*000000000000` |

  Counts and the other results:
  - **Late and missed splits:** none, apart from row 14 (S198), whose splits are all missed by design, as in openMSX.
  - **Wrong bytes:** NONE, FLIP, SWITCH and SOURCE all 0.
  - **Run size:** 4,970 frames in the last run, 8,090 samples.

  **Found (measured):**
  - Table B is in force from line S+2 in every frame, and never on S or S+1. openMSX gives S in 8-9 ninths and S+1
    always. The landing has no jitter on the SX-2: one '9' in 28 blocks.
  - Each added line of delay moves it one line later (S+3, S+4).
  - R#23 and S do not change it.
  - Riding on the HUD's split, it lands on line 201 (openMSX: 199-200).
  - The switch's FH can come 2 lines before the split (S197) with nothing late or missed.

  **For cf4b:**
  - The band must hold the landings of every VDP, S to S+2 so far, plus the game's worst delay.
  - [inference] The SX-2's FPGA VDP fetches the sprites, or raises FH, 2 lines later than openMSX's model. That is a
    property of the machine. The design covers it as a margin, never as a requirement (generic hardware).

## The game's flow (test48, 2026-11-10)

The user's order after test47 (decisions delegated): the line that scratches the HUD on the MSX2
while RoboCop walks; the stage's entry effect with its sound; the stage's end after ED-209 with the
same effect; then the opening and the rest of the arcade's start; three lives (two extra), then the
arcade's game over. The arcade's side, frame by frame: docs/ARCADE_ANALYSIS.md, "The game's flow
around the stage".

- **Room.** A second far bank, msx/far2.asm (FAR2_BANK, bank 57; tools/mkrom.py takes --far once a
  bank), and blobs after the effects (--blobhi: the title, banks 104-107). The sprite tag's code,
  unused since test28 (TAGSPR 0), is assembled only with TAGSPR: 330 bytes back in the fixed code.
- **Restart.** msx/game.asm's `restart` is init after the hardware detection: the game's RAM
  zeroed (cpu_r8 kept), the title, the screen and the stage set up, `st_prep`, the interrupt
  routine, `st_open`, the main loop. The game's end (the main loop sees `flow`) comes back there
  through `fx_restart`: the chips silent, the line interrupt off, the display off, IM 1 (the BIOS's
  interrupt while things are set up, as at power-on). A turbo R stays on its R800 (cpu_detect is not
  run again: init again hung there before).
- **The title** (`x_front`): the arcade's title screen, MAME's attract frame 1840 (tools/msxfront.py:
  its rows 14-225, its 17 colours to 16 3-bit entries, each the nearest still free, CIELAB with the
  hue weighed), its credits included; PUSH START BUTTON! (the arcade's record, row 21, palette 0)
  blinking every 32 VBLs; attack or jump starts. Its own interrupt routine: the VBL's count and the
  music's player. It returns with the display off and IM 1; the screen's set-up follows.
- **PLAYER 1 READY? and the opening.** `st_prep` (before the interrupt routine: once it runs, the
  split turns the display on every frame) copies the picture (page 0's lines 34-245: the play field
  and the strip) into page 1, fills page 0's with black and writes PLAYER 1 and READY? there (the
  arcade's font: pen 1 in entry 15, the stage's green; pen 3 in 11; the shadow black). `st_open`:
  READY? 73 VBLs, black 9, sound $30 and the clock started, 2 VBLs, the shutter (page 1's lines
  copied into page 0, a 256 x 1 HMMM each: 4 a side the first VBL, 2 after; the centre is the 212
  lines', 105.5), 3 VBLs, stage 1's tune. The sprites come with the first tick, after the shutter
  (the arcade's game runs under its shutter: a thug walks in). On the V9958 the ring's columns 16-17
  (page 1, x 0-31, under the copy) are drawn again; on the V9938 the next page is built afterwards
  (b_state 1 still).
- **Lives:** three (LIVES). At the end of a death's frames, a new life as before (player_restart),
  its sound $30 there now (time_init no longer plays it); after the last, `flow` = FL_OVER.
- **The game over.** The arcade has one life and continues with coins: CONTINUE? with a count,
  INSERT COIN, CANCEL PUSH SHOT&JUMP BUTTON over the scene, then the attract; it shows GAME OVER
  only with two players. Here: his last frame held 2 s, the tune stopped, the sprites gone, the
  shutter's closing with $30, the display unscrolled on page 0 (V9938 R#2 and R#18, V9958 R#26 and
  R#27, through the VBL's cur_a and cur_b), the arcade's GAME OVER record in palette 0 centred on
  black for 240 VBLs, then the title.
- **The stage's end.** ED-209's phase 4 counts 164 ticks more (277 from the silence: the arcade's
  shutter 554 frames after it), then `flow` = FL_CLEAR: the sprites gone, $30, the shutter's closing
  (black 256 x 1 HMMVs in both pages: the V9938's two, the V9958's ring; the lines in between from
  the edges in, 2 a side a VBL, then the others), 30 VBLs, the title (stage 2 is not ported).
- **The HUD's line on the MSX2.** Not seen in openMSX. Two changes:
  - the split's command stop (cmd_stopg, the V9938's gap) runs from a copy in RAM after the
    interrupt routine (D050h): no cartridge read in the timed part, whatever wait states a
    cartridge (the MSX Pico+) adds. The display off now lands 2070-2880 VDP cycles after FH (test47
    2070-2940; line 200's latch at 2966);
  - the V9958's gap 2 turns shorter (SPLIT_GAP 13, its first write 47 us after the read): its
    display off was 2166-2994 on the C-BIOS MSX2+ (one in 5,511 past the latch), now 1998-2826.
  - A test build's keys 9 and 0 switch a diagnosis on and off: the strip keeps the play field's
    R#18 (it then moves sideways with the scenery). If the line goes, its cause is the R#18 change
    at the split itself (the V9938 moves its picture against the sync there), which no timing fixes.
- **The intro story (test49).** After the title's start, the arcade's (docs/ARCADE_ANALYSIS.md):
  tools/msxfront.py takes MAME's frames 306, 413, 521 and 621 (the pictures, each with its own 16
  entries: black, (6, 6, 6) for the text and the flash, 14 by k-means in CIELAB seeded by the
  farthest colours, so that the gun's flash keeps its yellow), the story font's glyphs, the texts
  and each slide's steps: 16 pixels every 2 VBLs (the arcade's 8 a frame; a step's copy of up to
  160 x 96 takes more than a VBL), drawn in the page not shown and shown at a VBL by the front's
  interrupt routine (R#2 from FR_R2): an HMMV of the strip the picture left two steps before, an
  HMMM of its part on screen from its copy in pages 2-3 (loaded with the title: blob STORY, VRAM's
  lines, banks 108-113). The text a glyph a VBL behind the cursor; 15 VBLs; the flash (16 entries
  at (6, 6, 6) a VBL); black. Its tune ($32) is not converted: half of it is the YM2203's FM, which
  tools/msxmusic.py does not model yet; the story is silent.
- **The attract (test50):** PRIME DIRECTIVES (the arcade's frames 706-1038: palette 0's green
  typed at column 4, a character every 3 or 4 VBLs (its 3.5 frames), the cursor blinking 13 times)
  on page 1, then the title on page 0 for 540 VBLs with PUSH START BUTTON!, again; attack or jump
  starts at any time (fr_wait reads the inputs every VBL). The front's glyphs come from a table
  (STY_GT: the story's or the directives').
- **The tunes $32 and $3C (test52, test53).** tools/msxmusic.py models the YM2203's FM (five of the
  13 tunes use it: $31, $32, $36, $3C, $3D): four operators, the algorithms' carriers, envelopes
  timed as the YM3812's at the same 41.7 kHz sample rate, the frequency at the driver's 1/3
  prescaler; its voices go to the PSG (square waves, or noise for a roll). A slow tune is resampled
  to the 60 Hz VBL. $32 plays during the story (from 11 frames after the start, stopped before the
  riot's text), $3C at the game over (from the last death's end). Checked against MAME's audio by
  pitch classes ($32 0.93-1.00, $3C 0.75 with its bell left out) and openMSX's recordings against
  the renders (about 1.0). Stage 1's tunes are byte for byte as before.
- **The port's credit (test51)**, the user's text under the title's copyright lines: "MSX PORT OF
  THE ARCADE BY" / "RODRIGO G.M. GARCIA".
- **BEST PLAYERS (test54)**, the attract's first screen (the arcade's frames 0-706): the red
  RoboCop (MAME's frame 44: its 7 shades in entries 1-7) cycled every VBL by the measured 46-frame
  cycle (each shade the brightest's level 7 - k steps behind); the title and header typed a letter
  every 3 VBLs, the table a column a VBL over the picture (a glyph's 0 pixels keep it; the green
  cursor saves and puts back the two rows under its bar); the shades till VBL 584, the closing
  (page 1 only: the title stays in page 0), black, PRIME DIRECTIVES. Blobs BPP and BPD.
- **The front's bank (test54):** FAR2 was full; the attract, title and story moved to FAR3 (bank
  58) with copies of the helpers; FAR2 keeps the game's flow.
- **COMMAND.COM (test55)** after the title (the arcade's frames 2006-2194): typed in palette 0's
  green a character a VBL, the cursor blinking 31 times. test54's BEST PLAYERS cleared its page with
  an HMMV of NY 0 (1,024 lines to the VDP): the title and the story's pictures were lost after the
  first round; withdrawn, fixed in test55. Lesson: look at every screen of a cycle after a full
  round, not only the new one.
- **The attract's demo (test56)** after COMMAND.COM, as the arcade's (docs/ARCADE_ANALYSIS.md,
  "The demo"): stage 1 played by the arcade's own recorded inputs (its stream at $372B8, in
  build/conv/demo.inc by tools/msxfront.py, which checks that each word's new presses are its held
  inputs less the last word's), a tick's inputs a tick for the arcade's 1,024 ticks; no READY?, the
  shutter, stage 1's tune; the clock stays at 3:00 and nothing scores. Then black at once (the
  arcade has no closing there) and the attract from BEST PLAYERS. Attack or jump during the demo
  starts a game at once (the story first). RoboCop takes no loss in the demo: the port's enemies
  are not all the arcade's (one street thug at a time), so a loss would take him off the arcade's
  path; the arcade's RoboCop is hit there.
  - Its length follows the machine's speed, as the whole game's: about 35 s on the turbo R (as the
    arcade's), 52 s on the Expert (MSX2: about 20 ticks a second in that part of the stage).
  - test56's first build replayed the checks' walk at 30 ticks a second of its timeline, 1,095
    ticks: on the Expert it ran 85 s. Replaced by the arcade's stream before delivery.
- **The attract's film (test57, test58)** between PRIME DIRECTIVES and the title's PUSH START, the
  arcade's frames 1040-1636 (docs/ARCADE_ANALYSIS.md, "The attract's film", "The title's entrance"):
  tools/msxfilm.py makes a stream of commands from MAME's frames (`make film`: palettes, runs of
  bytes to VRAM, VDP commands, the page shown, waits), 93 KB in 12 banks: blob FILM1 (the 4 banks
  free under the sound's) and FILM2 (8 after the effects), the ROM still 1 MiB; msx/far3.asm fr_film
  plays it on the arcade's time (a wait is to a target VBL count: none when late). The title's
  PUSH START loop then lasts to the arcade's frame 1920.
  - The holster on page 1: its picture written while the palette is black, the fades as palettes
    (each entry's pixels' colour in the arcade's frame), the panel and the hand as the bytes that
    change each frame (up to 2 KB a frame: the Z80 writes them ahead of the beam).
  - The gun kept in page 3, its rise an HMMM a step every 2 VBLs into the page not shown (pages 1
    and 2), then shown; its palette by quotas (6 entries for the gun's greys, 9 for the flashes). The
    shots: the small and the big flash in the two pages, shown in turn.
  - The fire: one picture (the arcade's frame 1352) kept in page 3 with the silhouette, loaded
    during the shots; it rises by HMMMs into the page not shown with the silhouette over it (LMMM,
    TIMP), then brightens by the arcade's palettes to cream, black, the white frame.
  - Differences: the arcade's flames change every step (here one picture, brightened by palette);
    the gun's slide does not move between the shots; the attract's sounds ($4A, $07, $24) are not
    played (the front has no effects yet).
  - Pages 2 and 3 hold the story's pictures: the start loads them again (fr_go), about 0.3 s.
  - The title's entrance (test58) in pages 1 and 2 with the background as entry 15 (the title's 13
    pixels of 15 become 13 there), so the texts' shadows stay black while it is white or grey; the
    logo (its background as 15) kept in page 3; a step of it every 3 frames (12 rows) is an HMMM
    into the page not shown, the rows it left as 15 (HMMV), then the bytes that still differ (the
    texts over it, the cursor), then shown; the typing goes into the page shown as bytes; each
    frame's palette is each entry's pixels' colour in the arcade's frame, the background kept
    apart from the logo's light faces (white on (230, 230, 230)). At the end page 0 is shown with
    the title's own palette (the port's credit appears with it).
  - Measured: a logo step costs the V9938 about 45 ms (the HMMM of 232 x 56 alone 29 ms, an LMMM
    with TIMP of the same 79 ms: the texts are put back as bytes, not by a logical copy).
- **Not done yet:** the text typed after a clear: map 1's "Good Job ROBOCOP!" / "BONUS 10000" /
  "Standby for next call." (stage_text $1A7E4; the "Good Jo" of the first captures was that text cut
  by the bot's attack press: docs/ARCADE_ANALYSIS.md, 2026-11-13) (test59: the attract's sounds
  done; test63: no demo, the user's choice).
- **Measured** (openMSX, random power-on RAM, the walk shifted 4 s with the title's press at 6 s):
  - pictures: 215 exact (43 a machine on the five);
  - the split: Expert off 2070-2880, on 5304-6114; C-BIOS MSX2 2070-2868, 5304-6102; HB-F1XDJ
    1998-2820, 5232-6054; C-BIOS MSX2+ 1998-2826, 5232-6060; none outside its lines;
  - the tick held, Expert, the same 40 s of play at 2.5 MHz: test47 50, test48 48;
  - the Pico+ rule kept (no read of B800h-BFFFh with bank 3Fh at 9000h, title and game over
    included), nothing too fast, no port 99h pair of ours with the interrupts on;
  - the flow: title, READY?, the shutter, three deaths, GAME OVER, the title and a second game on
    the Expert and the FS-A1GT; the stage's end and the title on the Expert.
  - test56: pictures 75 exact (15 a machine on the five), the Pico+ rule kept, nothing too fast,
    the VDP's ports only the BIOS's; the demo's whole round on the Expert (38-90 s, then BEST
    PLAYERS at 92 s and the next demo at 123 s) and on the FS-A1GT (38-74 s, the Pico+ rule kept
    there too); a press at 60 s in the demo: the story at once, then a game with the clock running.
  - test57: pictures 75 exact (15 a machine on the five); the film on the Expert, the HB-F1XDJ and
    the FS-A1GT with the Pico+ rule kept, nothing too fast, the VDP's ports only the BIOS's; its
    frames against the arcade's (the Expert: 23.6-29.6 s, the arcade's 5.9 s); the story's pictures
    whole after a press that follows the film.
  - test58: pictures 75 exact; the film to the title's end on the Expert, the HB-F1XDJ and the
    FS-A1GT with the Pico+ rule kept, nothing too fast, the VDP's ports only the BIOS's; the
    entrance's frames against the arcade's.
- **test59 (2026-11-11): the user's comparison with the arcade in MAME** ("onde está o som da
  intro?", PUSH START "desalinhado e desnecessário", the stage's end "não condiz com o original").
  - The stage's end as the arcade's (player_st5 $190EA, MAME build/mame/player: his state at
    control frame 2781, the frames from 2784, $4A 2861, $4C 2909, $3B 3001, the shutter 3331):
    RoboCop's state 5 (msx/robocop.asm st_end: no control, nothing touches him) holsters his gun,
    the whole-body frames $38-$47 a step every 8 VBLs (already in robocop_spr: BODIES); the
    enemies, their bullets and the spawns wait (r_seq 2, as during the gun's draw; the spawner and
    sp_turn none in state 5). The clear runs on VBL time (msx/far2.asm x_ed_clr, ecl_tab: an MSX2
    runs some 20 ticks a second there, test58's tick counts stretched the end by half): his state
    at 4, $4A 84, $4C 132, $3B 224, the shutter 554. The shutter waits for the jingle's end (its
    PCM shares the effects' one slot; at 60 Hz 10 VBLs): test58 dropped the shutter's $30.
  - The title without PUSH START BUTTON! (the arcade shows it only with a credit).
  - The attract's sounds (MAME from power-on, every command: build/mame/attractsnd): the tune $31
    from the round's start (tools/msxmusic.py's 5th tune: SCC opl0, opl3, opl1, opl5; PSG opl2,
    opl7, the YM2203's FM 1 as noise; loop 768 ticks; gains by `calibrate`, then +3 dB: openMSX's
    recording against MAME, pitch classes 0.955); the crackle $2E every 2 frames of the statics;
    the voice $41 at the directives' "1" and $2F at their end (it waits for the voice's end: the
    one slot; fr_wait's FR_PEND); in the film (its new command 08) the holster $4A and the shots
    $07, $07, $24; the voice $46 on the title (1664); $2F twice in COMMAND.COM (2071, 2135).
  - The front plays the effects (msx/sound.asm pcm_front): its own interrupt routine takes their
    line interrupts (fisr_rom: S#1's FH first, msx/isr.asm pcm_fline), R#23 is 0 there, so the
    refills use a schedule of their own (pcm_schf, pcm_schfp; the last at line FR_R19S 198 in the
    split's place) and ISR_RAM is never patched (pcm_fr). The front's exit turns IE1 off before
    IM 1 (the BIOS's routine would not acknowledge FH).
  - The statics: BEST PLAYERS writes page 2's noise meanwhile (256 bytes a VBL, entries 8-15 at
    random: sn_step); 686-708 page 2 shown, entries 8-15 random blue greys every 2 VBLs, brightening
    (sn_show). After the title (1876) the logo alone (page 1: an HMMM of page 0's lines 36-91,
    the texts and the port's credit gone), its faces (the title's entries 2, 3, 5, 6, 7) dark
    1880-1883, then random greys every 2 VBLs with the crackle till 2003; black, COMMAND.COM at
    2006. The directives' cursor blinks 50 VBLs (990-1040; test58 104: the film came 54 late).
  - The ROM is 2 MiB: the effects set adds the attract's five (52 banks, 64-115), the tunes' blob
    3 banks; FILM1 moved up with FILM2 (tools/mkrom.py keeps the blobs read at 8000h out of banks
    whose low 6 bits are 3Fh: there the SCC's registers show).
  - Found on the way: the motorcycle's temporaries (msx/bikevdp.asm BKT) sit in the effects' unused
    second slot; the front's flag first went there, the game's PCM then lost its line interrupts
    (a quarter of its rate, the game far slower); pcm_fr is that slot's last byte, past BKT's 13.
  - test59: pictures 75 exact (15 a machine on the five, random power-on RAM), nothing too fast,
    the VDP's ports only the BIOS's; the attract's sounds at the arcade's frames (the Expert's log
    against MAME's), the Pico+ rule kept through 60 s of the attract (no read of B800h-BFFFh with
    bank 3Fh at 8000h); the stage's end on the Expert: his state 0.09 s after the silence (later
    when he lands from a jump), $4A 1.42 s, $4C 2.22 s, $3B 3.76 s, the shutter 9.27 s, its $30
    whole (0.83 s), the title 1.6 s later.
- **test60 (2026-11-11): the user on test59** ("a música da intro ficou péssima: um instrumento
  parece um ruído"; "no start da demo um ruído antes, horrível"):
  - the attract's tune without the YM2203's FM 1: in the arcade a short quiet thump a bar (30-75
    Hz, gone in 0.15 s; build/mame/tune31o), test59 played it as the PSG's noise, a hiss every bar;
  - silence before the demo as the arcade's $01 at 2192 (MQ_STOP and $01 after COMMAND.COM), and
    the chips silenced as the front exits (fr_out: snd_init): from there nothing updated them till
    the game's set-up, a tune's notes and its noise held about a second. openMSX's recording of
    test60: the music to 42.6 s, then silence (RMS 0) to the demo's shutter sound at 44.6 s.
- **test61 (2026-11-11): the attract's tune without its bass pads** (the user: "remova esse
  instrumento que parece um baixo e que na verdade soa como um ruído... fica constante na intro"):
  opl1 and opl5, held notes at 58-65 Hz (opl1's patch at MUL 0.5) under the whole tune; on the
  SCC's 32-step waveform they were a constant buzz. Energy under 100 Hz in openMSX's recording:
  test60 38 %, test61 4 % (the arcade's 53 %: its bass is gone with them, by the user's choice).
  Pictures 75 exact on the five, nothing too fast, the VDP's ports only the BIOS's.
- **test62 (2026-11-11): the attract's demo of the port's own** (the user: "o demo joga mal
  demais... só leva dano"). The arcade's recorded inputs ($372B8) do not fit the port's enemies
  (one street thug at a time, other times and places): test61's demo was hit 22 times and
  knocked back twice (openMSX, the Expert). tools/demo_port.txt holds 1,024 ticks of inputs found
  on the port: from the demo's start, every 16 ticks, openMSX (a savestate, the inputs poked over
  x_demo_in's at the tick's `call robocop`) tried walking right, standing, crouching, aiming up,
  up-right or left, all shooting (attack tapped every 4 ticks), and a jump, each for 16 ticks and
  16 more of walking on, and kept the one with the fewest hits and knock-backs that stays nearest
  the arcade demo's pace (x from 416 to 1180 in its 1,024 ticks), a jump at a small cost. Kept:
  walking 24 times, standing 25, left 8, a jump 5, crouching 2; 1 hit, no knock-back, x 1187 at the
  end. tools/msxfront.py makes the demo's script from it (the arcade's stream if the file is
  missing). The game's logic is the same tick for tick on every machine: the FS-A1GT, the Expert
  and the HB-F1XDJ replay it alike (the hit at x 1050, the end at 1187). If the game's logic
  changes, the demo must be found again.
- **test63 (2026-11-11): no attract demo** (the user on test62: "ficou uma bela porcaria a demo.
  ninguém joga assim... remova a demo"). After COMMAND.COM and its silence the attract starts
  again at BEST PLAYERS with its tune (msx/far3.asm: jp fr_cycle), a round every 37.9 s on the
  Expert. tools/demo_port.txt and tools/openmsx_demo.tcl are gone, the demo's script is empty
  (tools/msxfront.py); the game's demo hooks (x_demo_in, the demo flag) stay, never started.
  Checked: three rounds on the Expert (the tune at each, BEST PLAYERS whole), the Pico+ rule kept.
- **test64 (2026-11-11): ED-209's turns; the attract's voice and tune** (the user: "o comportamento
  do ED-209 é estranho: trava próximo do meio para a direita e reaparece do nada do outro lado";
  "o volume da voz do robocop na intro está baixa demais").
  - ED-209 turns to face RoboCop when he gets behind it (its gun's aim, ed_aims). VRAM holds one
    facing's cells (no room for both while it fights: page 2 and the free page hold one, page 3
    the gunmen's atlas and the sprite tables), so a turn loads the other facing's. test63's logic
    walked and fired on meanwhile: its picture froze for about a second, then the job erased the
    old picture and drew the new one more than a stride away (on the Expert one frame showed
    cells of both facings). Now it waits while it turns (ed_turning: a picture drawn whose facing
    is not ex_face): no stride, no shot, its hits and touch as before, and the load three times
    faster meanwhile (3 x ED_CHUNK a tick). On the Expert: turns drawn 0.17-0.62 s after they
    begin, where the old picture stood; the drawn x never more than a stride (16 px) from its x,
    no jump; the frames around the turns whole.
  - The attract's voices ($41, $46, $4A) at the SCC's full volume, soft-clipped (drive 2), and the
    attract's tune 4 dB lower: openMSX's recording has the voice $41 12.0 dB over the tune (MAME
    11.7; test63 1.1).
  - The attract's tune stops where the arcade's does: its last note at frame 1327, the fire's $24
    at 1332 (MAME, YM3812 key-ons logged: none from 1328 to the demo); the film's command 09. The
    title's voice $46, the logo's static and COMMAND.COM then play over silence, as in the arcade.
- **test65 (2026-11-11): the turbo R's game shown** (the user: "o jogo não inicia no turbo-r,
  somente a introdução"). The game ran on the turbo R, its display off: the front leaves it off
  (fr_out) and the Z80's split routine turns it on each frame (the end of its display-off band),
  but the R800's (isr8_rom) has no band and never wrote R#1. Since at least test55 (R#1 22h through
  every game frame on the FS-A1GT, test55 to test64 alike). Now game.asm turns it on after
  isr_install on the R800. tools/checkframe.py rendered VRAM and never read R#1's BL: it now calls a
  frame with the display off "the display OFF", not exact. test65: pictures 75 exact (R#1 62h),
  nothing too fast, the VDP's ports only the BIOS's.
- **test66 (2026-11-11): RoboCop's lives in the HUD** (the user: "onde está o contador de vidas?";
  chose "no lugar do 1UP": "retire o 1UP, pois o jogo só suportará 1 jogador"). The arcade has no
  lives (one, and continues). The 1UP's two cells (HUD_UP_X) hold a helmet (tools/msxhud.py
  LIFE_ICON, hand-drawn, RoboCop's white and grey) and the lives left in the score's green digits;
  hud_update latches `lives` (h_lv) and forces a new row when it changes; ENEMY covers it in a boss
  fight, as the weapon's count. A test build's TEST tag leaves it shown. tools/checkframe.py's HUD
  model reads h_lv. test66: pictures 75 exact (lives 3, 2 and 1 among them), nothing too fast, the
  VDP's ports only the BIOS's.
- **test67 (2026-11-11): the extra lives** (the user: "as vidas EXTRAS além do que ele inicia
  deveriam ser 2, que é o que o contador deveria mostrar"): the HUD shows the lives beyond the one
  he plays, 2 at the start, 0 on the last (hr_score: h_lv - 1, 0 at least).
- **test68 (2026-11-11): a black border, the V9958's HUD aligned, the helmet's skin** (the user: "por
  que o fundo... fora do gameplay é marrom?... bem citado, as bordas"; "o hud no TURBO-R está
  desalinhado com a tela"; "o ícone do capacete poderia ter a boca pintada com a cor de pele").
  - The border (R#7) was entry 0, the stage's dark olive (1, 1, 0): around the picture, in the
    V9958's masked left 8 px and the V9938's set-adjust edges, and in the Z80 split's display-off
    band. It is entry 1 (black) now, and R#8's TP is on (28h, 2Ah under the HUD) so that the
    tiles' colour 0 (10 % of stage 1's pixels) stays palette 0's olive instead of the border's.
    TP also shows colour-0 sprites: 75 dumps scanned, no visible sprite line of colour 0 with
    pixels (the engine hides sprites by y 216 or off the screen, never by colour 0).
  - The V9958 masks the play field's left 8 px (R#25 MSK) and the HUD did not: its POWER stood 8 px
    left of the picture (the turbo R showed it from test65, the MSX2+ always had it). The strip is
    masked too now (split_58's R#25 3), and hud_cell draws the cells left of HUD_GAP_X (the blank
    before the time's digits) a column right, the gap's own not at all: POWER, the bar and TIME 8
    px right, nothing lost. Measured on the FS-A1GT (port writes logged against FH at line 195):
    R#26, R#27, R#25 written 3.6-4.2 lines after it (from line 200 on, the strip's black lines),
    the colours done by 6.4 lines (before line 203's glyphs): the R800's split timing is right.
  - The helmet: its jaw in RoboCop's skin (entry 2, (3, 2, 1)), the mouth black, its cheek plates
    grey.
  - tools/checkframe.py: the V9958's strip with MSK and the shift (msxhud.strip's gap). test68:
    pictures 75 exact, nothing too fast, the VDP's ports only the BIOS's.
- **test69 (2026-11-11): the helmet as it was, its jaw in skin** (the user on test68's helmet: "era
  só para pintar a área cinza escuro na cor de pele, nada mais. o resto estava bom; agora parece
  que o robocop está chorando"). test68 had redrawn the face: grey cheek plates down its sides
  (read as tears) and a black mouth. test69 restores test66's drawing and changes only its grey
  pixels (the jaw) to skin, entry 2. The border and the V9958's HUD stay as in test68.
  LESSON: a colour request on the user's drawing changes those pixels' colour and nothing else.
- **test70 (2026-11-11): ED-209 never vanishes or jumps; its picture and a grenade's share the VDP**
  (the user on test69: "o ED-209 ... quando está andando e tomando dano: ele some da tela
  repentinamente e reaparece no início da tela. fica travado lá o sprite por um tempo").
  - Cause, from a per-tick log of its fight on the Expert (RoboCop firing, test69): its picture and
    the thrower's grenades had one VDP job between them, and gn_tick ran first in the tick: while a
    grenade flew it took the job every tick, so ED-209's picture stood still while ED-209 walked on.
    Two strides apart the old picture had to be taken off first (job 11), then drawn where it now
    was: gone for a moment, back 32-48 px on. Its retreat (a stride every 4 ticks) outran an MSX2's
    job (3-5 ticks: the VDP's time, about 160-220 ms of HMMM and LMMM, not the feeding) the same way.
  - Its picture's job has its own byte (ex_job, ED_PH + 19, cleared with its state at each game),
    apart from the one job (ed_job: the crates' explosion's, a grenade's, the motorcycle's). The feeder
    (x_ed_feed) issues the one job's command first (in the fight a grenade's: a few short commands),
    else its picture's; the pump (msx/isr.asm) feeds both too. Tried first: the job by turns, a whole
    job each (the grenade stood 5 ticks, then jumped 12-16 px), then a command each (still 5 ticks).
  - A stride waits while its picture (drawn, or its job's) is not at its x (ed_lags): the picture is
    never more than a stride behind its job's, never taken off for a lag.
  - A grenade over it: two pictures with caches of their background corrupt each other (the first
    build of test70 left a grenade's piece in its cache: a 2 x 6 px stroke by its gun, kept for
    seconds). Its job now draws a grenade over its picture: after the page's strip, each grenade's
    cache over the grenade there (steps 12-13); after its body, gun and smoke, the scratch under each
    grenade into its cache, then the grenade's mask and colours over the scratch (14-19); then the
    scratch onto the page (9). A grenade's job waits only while this job is at 12-13 or 14-19, 9, 11
    over its boxes (eg_meet); at 1-8 it runs first and these steps take its new place.
    tools/checkframe.py draws a grenade over ED-209.
  - A grenade's picture moves at most 14 px across and 16 lines a job (it catches up the next one),
    instead of being taken off when a union would pass 32 x 32 (a blink).
  - screen_init, sprites_init and the interrupt routines' copy (init only) moved from msx/far.asm to
    msx/far2.asm for the room (far.asm 8140 bytes; the fixed code 16345).
  - Checked (the fight logged tick by tick; s: he stands and fires, w: walks both ways firing and
    jumping, d: ducks and fires) on the Expert, the HB-F1XDJ and the FS-A1GT: never a jump over 16 px,
    never in view and undrawn (test69's s run: 3 of each); a grenade's picture at most 1 tick still,
    never taken off; nothing too fast. The fight's pictures with grenades over it on the Expert: 52
    exact (12 of d at 109.6-112 s, 40 of s every 0.2 s from 104 s).
- **test71 (2026-11-11): no stop before ED-209's arrival** (the user on test70: "o jogo dá uma
  travada por quase 1s pouco antes do ED-209 entrar e o HUD mudar para Enemy. Isso já acontecia
  antes").
  - Cause, from test70's per-tick logs: one tick of 567 ms (Expert; HB-F1XDJ 517, FS-A1GT 467) at
    its arrival's count 16, the tick that starts loading its cells, and one of 400-520 ms after each
    of its turns. test64 put `call ed_turning` (3 KB a tick while it turns) between ed_load's
    `ld hl,ED_CHUNK` and `ld (ed_bud),hl`; ed_turning takes HL (ex_dx, ex_dface), so outside a turn
    the budget was that address (~53 KB) and the facing's 30 722 bytes all came in one tick.
  - The budget is set after the call (`ld hl` keeps the flags): 1 KB a tick (3 KB while it turns),
    as up to test63. Its cells are in at count ~46 of 64: it arrives on time (one tick later).
  - Checked (the fight logged tick by tick, s/w/d on the Expert, s on the HB-F1XDJ, s and w on the
    FS-A1GT; ticks in 60 Hz frames): the longest tick before its arrival 118 ms (test70 567), 119 on
    the HB-F1XDJ (517), 51 on the FS-A1GT (467); in the fight 151-168 ms on the MSX2s (test70 401-516
    at its turns; the 8-10 frame ticks are the turns' 3 KB loads, as in test70), 84 on the FS-A1GT;
    never a jump or in view undrawn, nothing too fast. The pictures: 75 exact on the five machines.
- **test72 (2026-11-11): ED-209's cells load in the idle time** (the user on test71: "pouco antes do
  ed-209 entrar a travada ainda acontece, mais leve e menos perceptível agora, mas acontece").
  - Measured (each tick's work: from `tick` to the main loop's next `wait_tick`): on the FS-A1GT a
    tick's work before the load is 22.7 ms of its 33.3 (2 VBLs at 60 Hz); test71's 1 KB a tick took
    it to 31.6 ms, the VDP's port at about 9 us a byte on the R800, and 14 of the load's 30 ticks
    took 3 VBLs: the game at 2/3 speed for 1.2 s. On the MSX2s the load is about 8 % of a tick
    there (the Z80 always busy, 5-7 VBLs a tick at the stage's end), lost in their variation.
  - Now wait_tick, while it waits for the VBL in ED_PH 1, loads a line of its cells a call
    (x_ed_idle, from count 16, while no crates' cells are being drawn), and the tick loads only
    what a schedule asks: ED_SLOPE (704) bytes of credit a tick, which the idle time's lines spend
    too (ed_bud, signed: below 0 the tick loads nothing). All 30 722 bytes are in by count 60 with
    no idle time at all; it still comes at count 64, the arcade's. ed_load's line loop split:
    el_ln (a line, its bytes off ed_bud), el_run (lines till ed_bud is spent); the fight's budget
    as before (1 KB a tick, 3 KB while it turns). Main code 16359 bytes, far 8181.
  - Checked: the FS-A1GT's load ticks over 2 VBLs 1 of 30 (test71 14 of 30), their mean period
    33.9 ms (41.2), the cells in 1.6 s; the Expert's arrival ticks 79 ms on average (90), its cells
    in by count 57; the HB-F1XDJ 85 ms (92); the fight logged on the three (s, w, d on the Expert):
    never a jump or in view undrawn, nothing too fast.
- **F1 (2026-11-11): the game's set-up in FAR2** (docs/FULL_PORT_PLAN.md, step F1).
  - The set-up after the front and the routines only it calls moved from the fixed code into
    msx/gameinit_far.asm, called through game_init (FAR_AT+27): tc_init, map_load, robo_init,
    v58_start, v38_start, hud_init, an_init, fo_init, isr_install and cmd_tile0.
  - map_load and fo_init read their banks at 8000h only; the field's atlas comes a bank of 64 lines
    at a time.
  - The code that runs while snd_init has bank 3Fh at 8000h stays below B800h, the MSX Pico+'s SCC
    window. The assembler checks it.
  - Fixed code 16,359 to 15,634 bytes.
  - Checked: at the first tick the VRAM, the registers and the palette equal test72's on the
    Expert, the HB-F1XDJ and the FS-A1GT (but the tag's digit); RAM differs only in code
    addresses.
- **The boot guard (2026-11-11)**, robocop2's rom_guard (msx/guard.asm).
  - tools/mkrom.py writes "RCABANK" and 255 at bank 255's 1FF0h.
  - At boot the game maps bank 255 at A000h and compares. On a device that holds less, it stops on
    a SCREEN 0 message instead of crashing in the attract's pictures (bank 128 on).
  - Checked with a 1 MiB copy on the Expert. Fixed code 15,783 bytes.
- **F3 (2026-11-11 night): the rounds, and map 5** (docs/FULL_PORT_PLAN.md, step F3).
  - The map's values in RAM (st_*, E2DAh on) from its st_tab entry (stage_set): columns, a row's
    bytes, the camera's last x, the spawner's end, the tiles', map's and spawn list's banks and
    records, the tune, the minutes, map 1's flag. Map 1's own things (ED-209, the police car's
    light, the V9958's patched cells, the crates) run only with st_one.
  - The rounds (round_table $3EE2): a stage's clear gives the clear's points ($3BCC), then the next
    round through restart in the front's mode 2: RAM cleared but st_carry (score, lives, round), no
    attract. Passed over for now: the bonus rounds, the ending, the maps not converted yet.
  - A map without its boss yet ends when the camera is at its last x and RoboCop within 40 px of
    the right edge: the arcade's clear sequence (ED-209's phase 3), as map 1's after ED-209.
  - tools/mkrom.py --map N=prefix (Makefile MAPS): a map's tiles (cache strips), its map's words
    with the ground in bits 15 (solid) and 14 (street), its spawn list; build/rom/stages.inc holds
    st_tab's rows for maps 2-7. gnd_probe reads the other maps' ground from MAPRAM.
  - Maps are converted in stage 1's palette for now (tools/msxlevel.py --pal): the enemies', field
    gunmen's and ED-209's pictures were converted against it; a palette per map later, with the
    user's approval. (Since 2026-11-13: tools/m27.py holds each map's own palette and
    `make m27level STAGE=N` converts a map under it, map 2 first: docs/FULL_PORT_PLAN.md 8.6.)
  - test79: map 5 in (96 x 16 cells, 161 tiles, 84 spawn records; the types not ported yet are
    passed over by the spawner). Played on the Expert: map 1, a forced clear, map 5 to its end
    (its clear sequence), then the title; its five pictures exact against its conversion; map 1's
    75 exact.
  - Known gap (tonight's skeleton): RoboCop has stage 1's flat street only. In map 5 the arcade's
    raised deck (x 1040-1550) has a wall under it and stairs up and down (the arcade's ground
    cells $85/$87/$89/$8B); here he walks the street under it. The arcade's ground and
    player_ground, the stairs, the lifts and the vertical camera are the next steps (the night's
    spec: build/archive/night/spec_movement.md).
- **The test machines' C-BIOS: 0.31 (2026-11-12)**: C-BIOS_MSX2 and C-BIOS_MSX2+ now run C-BIOS
  0.31 (github.com/cbios/cbios, released 2026-11-11). Before, they ran the 0.29 bundled with
  openMSX 21 and 22. The 0.31 machine configs and ROMs sit in the openMSX homes' share folders
  (the MCP's msx-ai/.openmsx-home and ~/.openMSX) and override the bundled ones.
  - test88 rechecked on both machines: no too-fast VDP access, VDP audit clean, the 30 frames exact.
  - Against the 0.29 run with the same seeds, the game is a few pixels apart at some samples and
    reaches the same points. 0.31's keyboard scan in the BIOS interrupt is cheaper.
  - Candidate notes from test89 on name C-BIOS 0.31. Details: build/archive/cbios-0.31/.
- **test81-test88 (2026-11-12 night): E1 and F4, the vertical scroll** (docs/ROM_BUDGET.md "E1
  done", docs/FULL_PORT_PLAN.md section 7).
  - test81: the tile strips in free 2 KiB slots (134 banks in use, was 144).
  - test82: sprite set 0's colours and attributes at 1EC00h/1EE00h, page 3's lines 1008-1023 free.
  - test83: maps 2-7 read from the ROM (map_word, row tables), any height.
  - test84-86: the vertical maps' split (HUD in page 3; Z80 lists, the R800's own routine), R#23
    and the R#19s, the camera's y, the row jobs, the sprites' 16-bit windows.
  - test87: the camera both ways with the arcade's locks (task_03's grid, task_06's block cut).
  - test88: maps 2 and 3 in the ROM (rounds 2 and 5). Map 2: the camera stops at x 768 on the
    upper street, comes down with RoboCop to 512 as in MAME. Map 3: the stairs up from the bottom
    floor with the camera following up. Their frames exact on the Expert, the HB-F1XDJ and the
    FS-A1GT; map 1's 75 exact on the five machines at every step.
  - Not yet in maps 2 and 3: their own enemy types (the spawner passes over them), the shutters
    ($11), the bosses (a map ends at its camera end), their palettes and tunes (stage 1's).
- **F4c-2 (2026-11-12): P7, several logic ticks a picture** (docs/FULL_PORT_PLAN.md 8.4, "Speed" and
  section 6; the user's order: "velocidade no msx2: p7, vamos implementar, se deu certo no Robocop 2,
  aqui também deve dar").
  - The main loop: `wait_tick` gives the VBLs the last picture took; `cad_set` (msx/far2.asm
    x_cad_set) this picture's ticks; `tick` holds on the V9938 as before, then `tk_go`, the logic;
    up to 2 more `tk_go` while `tk_more` lets the next step be shown; then `picture` (his
    composition, the sprites, the HUD's row, show_set). A stage's or the game's end ends the burst.
  - The rule (robocop2's D2): 1 tick under 4 VBLs, 2 from 4, 3 from 8 VBLs at 60 Hz and 7 at 50 Hz,
    map 1 at most 2 (tools/mkrom.py `--cad`, Makefile `CAD`, default 3,8,4,2).
  - Held for the burst's picture: the muzzle flash (r_flh) and the enemies' hit flashes (DR_FLASH);
    a new life blinks every other picture (spr_set's parity).
  - The busy street on the MSX2s and MSX2+s: about 11 ticks a second to 14.3-15.1, at 7.4-7.8
    pictures; maps 2, 3 and 5 +38 to +63 %; the turbo R as before.
- **test80 (2026-11-11 night): RoboCop on the arcade's ground in the other maps** (the night's spec:
  build/archive/night/spec_movement.md; msx/pground_far.asm, in FAR2).
  - The map words carry the arcade's ground cell's byte (bits 9-14 its bits 0-5, bit 15 its bit 7;
    tools/mkrom.py --map). pg_cell reads it; gnd_probe (the enemies') too.
  - Outside map 1 (map 1 keeps its flat street and crates): player_aim by the ground's class
    ($180D4, $180E4), player_move's diagonals ($18350), player_ground ($188BA: the four probes by
    direction, the fall, the wall, the slopes' and steps' heights, the stair flights' masks
    $18AD4), $18B1E's side probes and landing, and the jump's ban on slopes and stair flights.
  - In the other maps he has his gun from the start, as the arcade's RoboCop comes from map 1 with
    it (without it, up is ignored and he could never start up a stair).
  - Map 5 as the arcade's: the stairs up at x 958 (up+right at the foot $87), the raised deck at y
    416, the stairs down at x 1458 (right or down-right on $11), the wall under the deck. Its five
    pictures exact (on the stairs and the deck too); map 1's 75 exact.
  - Not yet: the solids ($181) outside map 1, the shutters ($11), the lifts (maps 4, 6, 7), rows
    past 16 (the vertical maps).
- **test75 (2026-11-11): the music walks its voices only when a record ends.**
  - The chips' writes are the same: 121,665 in 39 s of the attract, the largest shift 581 us.
  - Measured as P0 of the speed plan (docs/FULL_PORT_PLAN.md, "Speed"). The gain is small: the
    time is spread over many routines, and the sprite budget is the largest share.

- github.com/rgmgbr/robocop-arcade-msxport, private since 2026-11-06 (the user's decision). Making
  it public is the user's call.
- Commit and push each finished step. The remote is HTTPS: SSH is not set up for this account here.
- The engine is msx/game.asm and the modules it includes, one assembly in robocop2's layout
  (split 2026-11-08 at the user's question; the ROM came out identical byte for byte): equ.inc,
  ram.inc, frame, isr, vdp, scroll, input, robocop, shots, robosprites, budget, enemies, bullets,
  sprinit and hud.
