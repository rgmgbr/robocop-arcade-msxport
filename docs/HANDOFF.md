# Continuing the port: a handover (2026-11-23)

For an AI assistant or a developer who picks this port up in another tool. Read it whole before acting.

## 1. What this is
- **The port:** ROBOCOP (Data East 1988), the arcade game, to the MSX2, MSX2+ and MSX turbo R, on a 2 MiB Konami
  SCC MegaROM. Preservation is the goal: the arcade's logic and pictures as far as the MSX allows, with every
  difference documented.
- **The repository:** this folder (msxports/robocop-arcade), github.com/rgmgbr/robocop-arcade-msxport (private).
  The sibling folder ../robocop2 is a finished port, a read-only reference.
- **Read first, in this order:**
  1. ../CLAUDE.md, the workspace's rules;
  2. CLAUDE.md, this game's rules;
  3. docs/FULL_PORT_PLAN.md, the log of every step: its last 700 lines are the current state;
  4. build/archive/m2/AGENT_RULES.md, how steps work and share the emulators;
  5. docs/ROM_ROOM_PLAN.md, the ROM's banks;
  6. docs/dossiers/*.md, each map's facts from the arcade;
  7. docs/ARCADE_ANALYSIS.md, the findings ledger.

## 2. The user's rules (binding)
- **Language:** talk to the user in Brazilian Portuguese. Code, comments, docs and commits are in English.
- **Git:**
  - commit every finished step as `git -c user.name=rgmgbr -c user.email=350658240+rgmgbr@users.noreply.github.com`;
  - never commit ROMs, build/, data extracted from the arcade, or the MSX2 Technical Handbook;
- **Fidelity:**
  - the arcade's behaviour is implemented without asking;
  - new art goes to the user as a preview first;
  - characters first: RoboCop's and the enemies' sprite layers are never lost, with at most 8 sprites a line;
  - zero glitches: a pixel the arcade keeps between frames shown in a row must not change on the MSX;
  - the colour rule: CIELAB with hue weighted and a lightness guard. Never beige to pink, green to black, or tan skin
    to dark brown;
  - every ED-209 kind is drawn at 80 % of the arcade's size.
- **Frozen, never changed unasked:** the title screen, the HUD, READY?, the bonus round's look.
- **Hardware:** the MSX2 (V9938) is the baseline. The V9958 and the turbo R's R800 are used when detected.
- **Tools:**
  - the arcade's 68000 code: the REA MCP (Ghidra, raw binary);
  - the arcade's run time: MAME headless through the Makefile and tools/*.lua, every run with -seconds_to_run;
  - the MSX: headless openMSX only through the MSX-AI MCP (msx_local_*), at most two instances (servers msx-ai and
    msx-ai-b, the lanes a and b of tools/emulock.py), never the user's own openMSX window, only the installed machines
    (Gradiente Expert = V9938, Sony HB-F1XDJ = V9958, Panasonic FS-A1GT = turbo R, C-BIOS MSX2/MSX2+).
- **One step at a time** (the user, 2026-11-23): one working agent at a time; no parallel fan-outs unless the user
  asks.
- **Every wait has a deadline:** gate lists only through tools/gate/gqwait.py; capped runs.
- **Test builds:**
  - `make rom TAG=1NN CAD=3,8,4,2,2`, and the same with `CHEAT=1 INVULN=1`;
  - boot each on a freshly powered machine;
  - only the exact files sent go into build/msx (iCloud-synced), with a .txt of notes and the SHA-256;
  - the user tests on real machines (an SX-2 MSX2+ FPGA, an MSX Pico+, a Hotbit V9938);
  - merging into a release, tagging and publishing happen only on the user's order.
- **Merges:** merge into main only a branch whose head built the full product ROM (make rom, make test with banklint
  at 0 hits) after its last merge of main.

## 2b. The efficiency mode (measured 2026-11-23)
Measured as W = input + 1.25 x cache writes + 0.1 x cache reads + 5 x output, in millions of tokens (API price
ratios), from the session's transcripts (build/archive/meta/spend.py):
- **A step** (one agent): about 4 W, 150 calls, about an hour.
- **The two-day workflows:** 91 W, as much as about 20 steps.
- **The main thread at 690k of context:** 0.06-0.09 W a call, against about 0.03 for an agent's call.
- **The full parallel pace of 2026-11-22/23:** 20-40 W an hour.

The mode:
- one agent at a time;
- steps of at most about 100 calls, Opus only where the work is hard (engine, VDP, crashes), Sonnet for mechanical or
  offline work (previews, notes, merges, conversions);
- no workflows unless the user asks;
- /compact on the main thread, which the user's setup runs automatically after 60 minutes of inactivity:
  - on 2026-11-23 it cut the context from 705k to 80k, and a call from about 0.085 W to about 0.01 W plus output;
  - unlike a fresh conversation, it keeps the running agents attached;
  - it keeps only a summary, so the state goes into the repository's docs as it happens;
- each step's spend reported to the user.
Target: at most about 6 W an hour, about 30 W per 5-hour window. The user's meter (2026-11-23) puts the 5-hour
window at about 200 W and the week at about 600 W: the WEEKLY cap binds, so about 70 W a day at most. Ask the user
for one meter reading a day to recalibrate.

## 3. Building and checking
- **`make rom`** builds the product. The fixed code is 16,138 of 16,384 bytes, so new code goes into far banks
  (FAR*.asm), reached through fx_far or fx_keep.
- **`make test`** runs the unit tests and tools/banklint.py. banklint flags any far-bank call that comes back with
  another bank mapped: that was map 3's crash.
- **The gate** (tools/gate/README.md):
  - lists gate, cheat, front, rec/play, course; the reference is tools/gate/ref_int9_omsx22.tsv;
  - checkframe.py compares each picture with a model of what should show;
  - sprlines.py counts sprites a line as the VDP shows them;
  - trram.py replays the same inputs on two builds (masks in mask_logic.txt).
- **openMSX lanes:** `python3 tools/emulock.py acquire LABEL --lane any --wait 3600`, run in the background; it says
  which lane you hold. Call `msx_local_shutdown`, then `release LABEL --lane <a|b>`.

## 4. Where things stand
- **main:** 908606b or later (map 5's boss, troopers, rifle sniper and the flame's converter merged; the dome robots behind RBV 0, exact with RBV 1 on three machines; the page-flip sync list moved off the tile cache, RD5b). The last test build sent is test136 (e5d62ddd…, main 0cba56d: test135 plus FIX32, map 3's slab at the V9938's new column, and FIX33, no phantom dome robot at the elevator building's start; notes in build/msx/ROBOCOP_ARCADE_test136.txt; sent 2026-11-27 early). Difficulty is Normal by default since 2026-11-25 (the user: Hard was impossible); the gate's reference is tools/gate/ref_int16_omsx22.tsv (made in M6d on the head that switched mapa 8 on; build/archive/m2/f11/m6d.md); main's gate passes it whole, 22 of 22 (TB134b, after FAR2's room). build/m6ref holds M6d's ROMs (prod 1e7cf9f1, a1 a853d3e4, a1c 5b7b8155); m6check was built for a main without map 6 and must be adapted before it is used again. The user counts maps by round, with the bonus counted (memory: user-map-numbering).
- **Mapa 8 (round 8, our map 6) is in the product since M6d** (2026-11-26, build/archive/m2/f11/m6d.md): M6_ON 1 by
  default, so round 8 follows round 7 and the ending follows round 8. The gate's reference is
  tools/gate/ref_int17_omsx22.tsv (FIX33's head, 22 PASS against itself; ref_int16's speed, holds and stops
  rows fail since FIX31's timing; m7check's REF, build/m7ref, is FIX33's prod 503fa9a0, a1 991ccbba and a1c 39e1ad4b); m6check's references (build/m6ref) are
  M6d's prod, a1 and a1c, and main's before them are in build/m6d/m6ref_main_before.
- **Merged:**
  - maps 1-4, with map 4's presses, crate and rollers;
  - map 3: its street types, slabs, clamps, and the crane boss with its chain;
  - map 5: its look, wall turrets and floor spikes;
  - round 6's bonus, the ending, BEST PLAYERS;
  - the packed pictures (28 banks free), the bank lint;
  - the shared code's speed (PACE1 and PACE2, 82d2754): map 5 from 73.6 to 67.3 ms a tick on the Expert, map 4 about
    10 % faster, maps 1-3 1-4 % faster;
  - map 5's boss $2D, drawn on two pages and live (F10d3-F10d6, 830fb8a): the 428 lab pictures are exact on 4 machines.
    A fight tick takes 70.6 ms, against 79.5 on the walk (INT10);
  - map 5's troopers one at a time (the user's choice), its rifle sniper $0F and the flamethrower's logic
    (F10c-F10c4b, bdf2087).
- **In progress,** each on a branch. Clones live in the session's scratchpad; when a branch is not in the repo, its
  bundle is under build/archive/m2/**/*.bundle (`git fetch <bundle> <branch>:<branch>`).
  - **Map 6:** bundle m6a4. The robots' logic is exact but dormant; the cages' lag is 3.96 lines against a target of 3.
    Next (M6a5): the robots' own colour sets, an M6_ON flag, the cages' band job.
  - **Map 7:** $25/$26's logic is merged, dormant. Map 7 is not in the ROM yet (F12a).
  - **The user's complaints:** RoboCop's side shot, and the chainsaw thug (too small, flickering colours). The study
    is build/archive/m2/shot_chainsaw_study.json; valid previews come next (LOOK1).
- **Open questions for the user:** none. The user's answers of 2026-11-26 ("1 A, 2 A, 3 A"):
  - round 8's fight: while RoboCop rides lift 2 away from 7F, the two robots' pictures freeze; their logic, shots and
    hits go on;
  - the MSX2's hit flash on a robot waits for a body's load (up to about 4 ticks), never skipped;
  - the window gunman's body gives way mid-fall when RoboCop and a street thug fill its lines.
  All three go into the test builds' notes as differences from the arcade. test125's and test126's questions were
  answered on 2026-11-24 (FULL_PORT_PLAN).

## 5. The next steps, in order
1. **F10e:** map 5's flamethrower's flame as a VDP picture, built so that map 4's fireball can reuse it.
   - The converter is merged.
   - The drawer is on branch f10e (bundle build/archive/m2/f10/f10e3.bundle), behind FLV, which defaults to 0.
   - F10e3 found its job starved by the grenades' jobs. The fix by turns was not enough, so the drawer is parked until
     the speed stage (item 7), with a redesign of how the VDP jobs take turns.
2. **F10f:** map 5's dome robots ($1C), which maps 6 and 7 reuse. Map 5 is finished before map 6.
   - **Merged behind RBV, which defaults to 0** (F10f2-F10f4c2):
     - the logic, exact against tools/robot1c.py;
     - the pictures (RB5, RBF);
     - the slab job for the walk;
     - in the fight, the robots drawn by $2D's page-flip job.
   - **Done since:**
     - the clean-window drawer for the walk (RD1-RD3b);
     - the fight's fixes (RD5a-RD5c);
     - the bombs' logic (BM1-BM2), the ball (BM3), and the burst in the walk and the fight (BM3b-BM3e);
     - tools/ramlint.py in make test.
     - With RBV 1, every picture is exact on the HB-F1XDJ and the turbo R, and on the Expert but for 4 dumps.
   - **BM3g fixed** the sprite table's 32-row cut (shared code, merged). Faults 2 (a PV bullet under the V9938's new
     column) and 3 (a solid's lag in x_ff_job's dry pass) are shared faults that RBV 0 has too: fix them in FIX2/FIX3
     with the full gate. They no longer block the robots.
   - **FIX23** fixed both (merged). **BM3h switched the robots ON (RBV 1 by default, 2026-11-25)**: exact on three
     machines in m5j and b5x.
   - **Then:** INT13 (a new gate reference; map 1's 317 ms gap; map 5's 467 ms set-up gap; map 4's trram), and a test
     build.
   - See FULL_PORT_PLAN's F10f entries.
3. **Map 6 is on main behind M6_ON** (0 in the product; merge 56de8c4). It brings the robots' own sets (M6a5) and the
   lifts table fix (M6a5b). With M6_ON 0 the product is the previous main's ROM byte for byte.
   - **M6a6** merged (7e17235): the cages' band job, exact; the lag targets are still open. M6a6b's rider lab is not
     to be merged.
   - **Next:**
     - M6b1 merged (93452cb): the bars ($11), crates and pickups.
     - M6b3/M6b3b/M6b3c merged (ef5e5e3): the RAM map, the fighters' stream in FAR28 (map 6's 40 in), and
       tools/gate/m6check.py, one command for every map 6 step's checks.
     - M6b5 merged (bf87693): the turret under lift 3's cage fixed (checkframe 430/430 on three machines). Map 6's
       pace with the fighters is about 13-14 ticks/s on the Expert and 27.6 on the turbo R; that is the speed
       stage's (profile in FULL_PORT_PLAN's M6b5).
     - M6b4 merged (2932b94): the lasers as fixed-fighter cells. Map 6's palette has no free entry. The laser's
       colour is the user's call: A (today's) or B (a scenery entry gives way). The preview was sent, with A
       recommended.
     - FIX24-FIX24c: his shot's VDP box can show empty for a frame when another command writes over it
       (engine-wide, rare). The exact fix costs 12-13 % of map 1's pace on the Expert, so it is **deferred to the
       speed stage** (bundle build/archive/m2/f11/fix24b.bundle). ramlint's three old items are closed.
     - Map 6's dome robots are merged (938cec7), at the user's cap 1, with the VDP arbiter (M6S1-M6S2i). **Since
       M6S2i (merge ae41fc2), map 6 at cap 1 is exact on the Expert, the HB-F1XDJ and the turbo R:** checkframe
       650/650 each, sprlines PASS, bomb1c 0 faults, m6check PASS. The pace, 8.8/9.7/21.3 ticks/s, is the speed
       stage's. (M6S2e's "lost VRAM writes" were a probe's artifact: M6S2f.)
     - FIX29 merged (2d0a806): rj_cmeet tests a cell's page line on every map. Map 5's case was latent: no course met
       it. m6check's references are main's again.
     - FIX30 merged (c53bb26): neither map 5 fault shows on screen. A dump caught x_pv_fix's repair about 9 ms before
       the beam came, and bomb1c had been given another build's solids file (it now checks it). INT15: ref_int15,
       22 of 22 on main.
     - M6c1 merged (f2f17a6): the robots' fight ($2A/$2C) measured and designed, docs/M6C_DESIGN.md. ED-209's job per
       robot as arb6 records; the V9958 an arena plane (two slots a robot), the V9938 page builds (one slot, held tile
       slots); projectiles as sprites.
     - M6c2 merged as docs (ac22e2a): REA showed that lift 2 can be ridden down in the fight, so the camera can leave
       y 256; nothing stands down (the 6F dome robot, the cage); the strides share a tick 30 times of 263. Nothing was
       built: the V9958's homes had rested on the tile cache, the cage and the dome homes.
     - **The main thread's decision (BRIEF_m6c2b):** the tile cache and the cage's area are never lent; one body slot
       a robot on both VDPs, in held spare tile slots, RB5's shelf and the dome homes; no cache that can go stale; the
       robots' pictures freeze (logic going on) while a dome robot may need its homes, from the grab of lift 2.
     - M6c2b merged (a23c9ed), dormant: the boss point, the spawn, the bar, the loader and the away mode, behind
       M6_ON. A dome robot stays drawn in the fight, so page 3 was not free; the main thread's choice: dome robots out
       of view are not drawn on 7F, and page 3 holds $2A's body and $2C's gun.
     - M6c2c-M6c2d merged dormant (326af0f): the robots drawn on the V9958 behind M6_ON, the job chained (1.6-2.7
       ticks), checkframe's model proved. Exact but for lift 2's cage against $2C (HB-F1XDJ 199/353, turbo R 191/200);
       $2C trails; the pace fell to 8.3 / 19.5 ticks/s.
     - M6c2e merged dormant (8fde05c): lift 2's cage in front of the robots (REA), and the V9958's pictures exact on
       every dump (HB-F1XDJ 354/354 with the ride, turbo R 200/200). Open for the switch-on: the HB-F1XDJ's pace in
       the fight (8.5 ticks/s against 10-11) and $2C's skips on the turbo R.
     - M6c3-M6c3b merged dormant (98e23cc): the V9938's path, checkframe's V9938 model, tear-free bands issued at the
       VBL. Exact: HB-F1XDJ 554/554, turbo R 410/410, Expert 847/852. But one band a frame makes the V9958 skip most of
       $2C's poses, and FAR20 has 37 bytes free.
     - M6c3c-M6c3d merged dormant (f045f5a): the logic in FAR29 (FAR20 1,039 B free), the V9958's bands at the split.
       Exact on the HB-F1XDJ (557/557) and the turbo R (409/409); the Expert 842/847, its misses the 6F dome robot's
       window in the away mode. The V9958's lateness and skipped poses are parked for the speed stage.
     - M6c4 merged dormant (377d789): the robots take hits (REA's rules: ED-209's boxes and touch for both), with
       flashes, the touch, voices, points and deaths; the away mode's dome slabs reloaded. But the death explosion is
       never ticked, so the clear never comes.
     - M6c5-M6d1 merged dormant (b57e799): round 8's fight whole to the ending, exact on the Expert, the HB-F1XDJ and
       the turbo R with lift 2's ride; boss6sim exact with the port's hits; sprlines PASS. The cages' lag on the climb
       (mean about 2.6 lines, at most 11) is parked for the speed stage.
     - **M6d merged (de2b7cc): mapa 8 is ON in the product** (M6_ON 1): round 8 follows round 7, and the ending follows
       round 8. The audit matched the arcade; the gate's reference is ref_int16. m6check must be adapted to a main with
       map 6 before it is used again.
     - TB134-TB134c: test134 sent with mapa 8 (2026-11-26 evening).
     - **FIX31 (the user's report on test134):** round 8 ended at its first lift (x_map_end ran on map 6). Fixed
       (b28e670) and sent as test135. TB135 found one inexact picture in the gate: e_m3_135.4, a 10 x 14 block at the
       left edge on map 3 after a 250 ms hold. **FIX32 merged:** a map 3 slab missed the V9938's new left column at
       the flip (latent since before test134); the slabs' job now runs before the flip. The gate's speed, holds and
       stops rows fail against ref_int16 since FIX31 (the courses): a new reference is due before the next product
       step or test build. **Next, F12a2.**
     - **test137 SENT (2026-11-28): the whole game, mapa 9 in the product (M7_ON=1).**
     - **v1.0.0 RELEASED (2026-11-29 ~19h): https://github.com/rgmgbr/robocop-arcade-msxport/releases/tag/v1.0.0**, tag
       v1.0.0 (on 2e1c152), ROBOCOP_ARCADE_v1.0.0.ROM 8057d04d... (make rom at the tag reproduces it; the published asset
       checked). The repository is public (the user's decision). After test149's gate and RELPLAY's normal play of the
       release ROM itself (r9 to the ending on the Expert and the FS-A1GT, r8, mapa 4's magnets: every picture exact).
     - **test147 SENT (2026-11-29 ~16h30, 700c68bb): the release candidate for v1.0.0.** MAG 2 (the moving magnets on
       the turbo R, candidate S), PERF1, FIX50, FIX51; test146 held back (one chain picture). Next: the user's tests
       on the real hardware, SHOT1 (five screenshots and the ROM's map), then the release on the user's order
       (docs/RELEASE_v1.0.0.md's placeholders: the date, the files, the SHA-256s, the commit).
     - **test145 SENT (2026-11-29 ~12h05, dc6ea385; replaces test144):** MAG 2 in the product (mapa 4's moving magnets
       on the turbo R), map 1's ED-209 in the arcade's slot order (FIX49), the grenade over an explosion (MAG6). ref_int25.
       Turbo R mapa 4: 84 % of the steps but 8.2 pictures a second against 28.8 (e_r4): the user is asked again.
       The user's order (~11h45): raise the performance generally with ultracode (budget at 77 %), then release v1.0
       and open the code, near the end of the week's tokens.
     - **test144 SENT (2026-11-29 ~08h45, 2c1048a1; replaces test141-test143):** mapa 7's left-out bomb ball hidden
       (FIX48); map 3's last one-picture classes were the checker's (FIX47). Gate 22 PASS vs ref_int24; r9 exact on three
       machines; the shutter as before. Asked the user: the meter; the magnets on the turbo R (~84 % pace); the SX-2
       with the Pico+ under the turbo. Next: the user's reports; ED-209's slot order on map 1.
     - **test143 SENT (2026-11-29 ~07h10, 7d8dc23c; replaces test142 and test141):** mapa 9's cages at the view's top
       (FIX44), the red ball for mapa 8's $2D lob (FIX45) and mapa 7's boss lob (FIX46). ref_int24. Gate 22 PASS; r9
       exact on three machines; pace within 0.6 %. Asked the user: the meter; the magnets on the turbo R (~84 % pace).
       Next: the user's test reports; ED-209's slot order on map 1; the magnets' 30 pictures if the user wants them.
     - **test142 SENT (2026-11-29 ~05h15, a9c29f3c; replaces test141):** test141 plus mapa 9's right edge in the last
       fight (FIX43) and mapa 5's left-edge strip (FIX43b); MAG4's magnets fix dormant (MAG 0: 84 % of the turbo R's
       pace, 30 pictures not exact). ref_int23. Asked the user: the arcade's magnets on the turbo R at ~84 % of the pace?
       Next: the user's test reports; the magnets' 30 pictures and cheaper redraw; ED-209's slot order on map 1.
     - **test141 SENT (2026-11-29 ~03h20, 96a23233):** the Z80's turbo (Panasonic MSX2+, OCM-PLD; N held at power-on
       turns it off; FS-A1FX mapas 8/9 +39/+40 %), RoboCop behind map 3's flights on the turbo R, map 3's left-edge patch
       (FIX41) and top-row slabs (FIX42). ref_int22 is the gate's reference. Asked: the SX-2 with the Pico+ under the
       turbo, and what the Pico+'s and PicoVerse's own turbo options do. Next: map 7's right edge (20 pictures on the
       turbo's r9), map 3's left-edge strip (escadas e1_d0048-52), ED-209's slot order on map 1, the turbo R magnets.
     - **test140 SENT (2026-11-28 ~21h20):** the lasers held on the MSX2/MSX2+ (the user's idea: mapa 8 +15 %, mapa 9
       +24 %), the red ball on mapas 7-9, the stairs' fix. Next: the map 3 left-edge patch, fault 2, the turbo R's extras.
     - **test139 SENT (2026-11-28 evening): the fixes for the user's test138 reports** (mapa 9's lift soft-lock and
       cages, the shutter's sample, mapa 5's slabs, mapa 7's frozen thug, the last boss's missiles, the dome robots'
       bombs and their silence off view, the missing VDP bullet). Next: the user's report, the lob's ball (their
       choice), fault 2, the turbo R's extras.
     - **test138 SENT (2026-11-28): the speed stage's first test build** (docs/SPEED_PLAN.md; FULL_PORT_PLAN "The
       speed stage begins"): the SCC effects on the MSX2 and the MSX2+, the TIME by game ticks, up to 4 ticks a
       picture (map 1: 3). Expert mapas 8 / 9 / 1: 12.4 / 13.0 / 16.9 ticks a second (the arcade 28.7). Next: SPD7
       (mapas 8-9's slowest stretches), the missing VDP bullet on the V9938, the user's report.
     - **Round 9 (mapa 9, our map 7), 2026-11-27:** F12a-F12c8 are merged dormant behind M7_ON: the climb (dome
       robots cap 1), $25/$26 to his death, $27 in option C's colours, the top floor's scenery past the lock.
       - **F12c9 and R7 are merged (4ad46e6).**
         - F12c9 put $28 into EN2 under map 7's palette and wrote his drawing.
         - R7 found the room: the field atlases are packed and loaded at a map's start, and KD27's tail is cut. The
           M7_ON 1 ROM builds, with 4 banks spare.
         - Every map's start is +1.7 to +3.3 VBLs longer on the Expert. The gate's references are renewed at F12d.
       - **F12c10 merged (d8b2450):** $28 on screen; the far leg is the arcade's own look (the user has the proof).
       - **Then:**
         - F12c11: the top floor's characters stand about 73 px higher against the scenery than the arcade's;
         - the HB-F1XDJ's 8x16 grey block at the field's top-left (VRAM page 0);
         - the rescue's end and the hand-off to the ending;
         - the cages' redesign;
         - F12d: the audit, M7_ON on, the test ROM.
   - Map 7 must stay under 492 tiles while the cage's CG_* sits in tc_slot 492-511 (ramlint's ALLOW), or the
     cage's RAM must move.
4. **LOOK1:** the side shot is done (variant A, SHOT2). The thugs: THUG1 made the converter and previews at 100 % (branch
   thug1, not merged). The user's answer (2026-11-24): the colours as near the arcade's as possible (no forced 211),
   never losing a colour. THUG2-THUG4p: the colours, the flash giving way, the previews (branch thug2, cebc9d5).
   - **The user's answers (2026-11-25):**
     - RoboCop's punch beside $09: (a), one layer only on the meeting lines during the punch, hidden by the hit's
       flash. $0F and $29: (c).
     - No raw 210: only the size goes to 100 %.
     - The laser's colour on map 6: A (the palette as it is).
   - FIX25 merged (7686313): map 4's arrest hung since RBV 1 (E2FDh was both RJ_CH and ar_joy). It is fixed, and
     ramlint now sees fixed addresses and every-map code. test128 (RBV 0) was clean.
   - **The thugs are at 100 % in the product** (THUG5-THUG5f, merged 73faa10, THUG100 1), with the user's punch rule.
     The pace costs on MSX2/2+ (up to -10 % on map 1, -15 % on map 3) are the speed stage's. It brings the rules into the engine, the
     type lab, THUG100 1 in the product, the full gate and m6check's new references.
   - The TIME word: the user asked what the matter was. It was explained: in the arcade TIME is at the top and the bar
     at the bottom; our strip has both, so from max 56 the word gives way and the digits stay. Kept as UX1b built it.
   - The user cannot test now and ordered "nao pare o port nunca": never pause the port; one step after another.
5. **Map 7:** F12a (into the ROM), F12b, F12c, F12d.
6. **Map 4:** the fireball, and several explosions at once.
7. **The MSX2/MSX2+ speed,** with the VDP jobs' turns and map 5's flame drawer (FULL_PORT_PLAN, F10e3), after the whole port (the user's order, 2026-11-23): see FULL_PORT_PLAN's entry of that
   day for the diagnosis and the proposals. Also two troopers at once on map 5, with a dynamic pattern scheme.
8. **An integration gate,** then the next test build with notes, then the release, on the user's order.

Each step has a brief (build/archive/m2/<area>/BRIEF_<step>.md) with its order, checks and budget, a report beside
it, and an entry in docs/FULL_PORT_PLAN.md.

## 6. A prompt to start with
> You are continuing an MSX2 port of the arcade game ROBOCOP (Data East 1988). The repository is
> msxports/robocop-arcade. Read, in order: ../CLAUDE.md, CLAUDE.md, docs/HANDOFF.md, the last 700 lines of
> docs/FULL_PORT_PLAN.md, and build/archive/m2/AGENT_RULES.md. Talk to me in Brazilian Portuguese; write code and docs
> in English. Follow HANDOFF.md's rules strictly: fidelity to the arcade, previews before new art, zero glitches, two
> headless openMSX at most through the MSX-AI MCP, every wait with a deadline, commits as rgmgbr. Start with step 1 of
> HANDOFF.md section 5, and report each finished step to me before the next.
