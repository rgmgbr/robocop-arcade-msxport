# ROBOCOP (Data East, 1988 arcade) — MSX2/MSX2+/turbo R port

An unofficial, non-commercial fan port of Data East's 1988 arcade game ROBOCOP to the MSX2, MSX2+ and
MSX turbo R, by Rodrigo G. M. Garcia.

**Release 1.0.1: the whole game.** The arcade's nine rounds in its order (seven maps and the shooting
bonus round twice) and its ending, on one 2 MiB Konami SCC MegaROM. The port keeps the arcade's logic
and graphics as far as the MSX allows; the differences are listed below. The MSX2 (V9938) is the
baseline; the MSX2+'s V9958, the turbo R's R800 and the Z80 turbo of some MSX2+ machines are used when
the game finds them. Release notes: [docs/RELEASE_v1.0.1.md](docs/RELEASE_v1.0.1.md) (1.0.1: the game
starts on machines whose disk drive starts before it, and on a MegaFlashROM SCC+ SD flashed from its menu) and [docs/RELEASE_v1.0.0.md](docs/RELEASE_v1.0.0.md).

- Arcade reverse engineering: REA (Ghidra) for the code, MAME for the original's picture, sound and run
  time.
- MSX development and testing: headless openMSX through the MSX-AI MCP.

The arcade ROM set lives in `arcade/` and **must not be committed or distributed**, and neither must
anything generated in `build/`.

## Screenshots

| | |
|:---:|:---:|
| ![The title screen](docs/media/01_title.png)<br>The title screen | ![Round 1](docs/media/02_round1_ed209.png)<br>Round 1, the downtown main street: RoboCop against ED-209 |
| ![Round 4 on a turbo R](docs/media/03_round4_magnets.png)<br>Round 4, the junk yard, on a turbo R: a magnet moving on its chain | ![Round 8](docs/media/04_round8_robots.png)<br>Round 8, OMNI security in danger: RoboCop against one of the two big robots |
| ![Round 9](docs/media/05_round9_last_fight.png)<br>Round 9, OMNI president kidnapped: the last fight | |

The pictures are the MSX's own: dumps of the game in headless openMSX, drawn as the screen shows them
(openMSX's sprite logic, `tools/msxscreen.py`; under the play field the HUD with its split's own
registers and colours) at twice the MSX's 256 x 212 pixels. Round 4 runs on a Panasonic FS-A1GT
(turbo R), the others on a Gradiente Expert (MSX2).

## Requirements

- An **MSX2 with 128 KiB of VRAM** (V9938), an **MSX2+** (V9958) or an **MSX turbo R**.
- A device that runs a **Konami SCC MegaROM** (the Konami5 mapper) of **2 MiB**. The game is a 2 MiB
  image, and the device's SCC plays the music and the effects with the PSG. At power-on the game checks
  the device: on one that holds less it shows "ROBOCOP needs a 2 MB Konami SCC MegaROM device (Konami5
  mapper). If yours is one, reset the MSX." and stops.

  No original cartridge is that large, so the game needs a flash or multi-ROM cartridge that offers the
  Konami SCC mapper with 2 MiB, an FPGA MSX that does, or an emulator (openMSX:
  `-romtype KonamiSCC`).
  - **MSX Pico+:** the mapper is "ROM_KON5" (Konami SCC). The ROM carries that tag at 4010h, so the
    Pico+'s firmware picks the mapper by itself.
  - **MegaFlashROM SCC+ SD** (Manuel Pazos): in a primary slot, not in a slot expander. Copy the ROM to its
    SD card and flash it from its menu (MultiMente: 2, then RETURN on the file), or at the DOS prompt with
    OPFXSD (`OPFXSD ROBOCOP.ROM`; the mapper is Konami SCC, `/K5` forces it), then reset. The older
    MegaFlashROM SCC+ (1 MiB) and MegaFlashROM SCC (512 KiB) cannot hold the game.
- A disk drive or a disk interface may sit in any other slot, a lower one included (since 1.0.1).
- On a turbo R, round 4's magnets move on their chains as in the arcade (the R800 only; the round shows
  fewer pictures a second there while they move).

### What each machine gets

| Machine | What the game uses |
|---|---|
| MSX2 (V9938) | The baseline. The effects are synthesized on the SCC and the PSG from the arcade's sounds. Where the machine is slow, a picture shows up to 4 game steps (round 1 up to 3). |
| MSX2+ (V9958) | The V9958's scroll registers; otherwise as the MSX2. |
| Panasonic FS-A1WX, FS-A1WSX and FS-A1FX (MSX2+); the OCM-PLD machines with KdL's firmware (1chipMSX, Zemmix Neo, SX-2, SM-X) | The Z80's turbo (5.37 MHz) while you play; the title, the bonus rounds and the ending run at the standard 3.58 MHz. Faster than a plain MSX2+, still slower than the arcade on rounds 8 and 9. To play without the turbo, hold N while you switch on or reset the machine, until the title appears. |
| MSX turbo R | The R800: about the arcade's pace on most rounds. The arcade's samples for every effect; RoboCop and the enemies pass behind round 5's stair flights and the ceiling lasers are animated, as in the arcade. Round 4's magnets move on their chains, as in the arcade. |

On the MSX2 and the MSX2+ the game runs slower than the arcade: about half its pace on the busiest
rounds. The release notes give the measured figures.

### Inside the 2 MiB ROM

Release 1.0.0's image, bank by bank (256 banks of 8 KiB, each coloured by what fills most of it): 253 of
the 256 banks hold data and 3 are free. The music and the sound effects take 72 banks (576 KiB, 28 %),
the enemies, the bosses and their explosions 68 (544 KiB, 27 %), the maps 34 (272 KiB, 13 %: map grids,
spawn lists, the HUD and tile strips; the strips, 334 KiB in all, also fill 2 KiB slots of other banks),
the code 33 (264 KiB, 13 %: the fixed code, the far code banks, the RAM code and msx/guard.asm's tag in
bank 255), the pictures (the title, the story, the film, the ending and the rounds' texts) 22 (176 KiB,
9 %), RoboCop's sprite pool 21 (168 KiB, 8 %) and the two bonus rounds 3 (24 KiB, 1 %); 94 KiB are free
room inside used banks. `tools/rommap.py` draws the map from the build (mkrom's bank list, the strips'
slots and the image) as an HTML page, and headless Chrome turns the page into the picture.

![The 2 MiB ROM of release 1.0.0, bank by bank](docs/media/rom_map_v1.0.0.png)

## Tested

- **In emulation:** openMSX 22.0, on freshly powered machines: the Gradiente Expert 2.0 (MSX2, V9938), the Sony
  HB-F1XDJ (MSX2+), the Panasonic FS-A1FX (MSX2+, with its Z80 turbo), the Panasonic FS-A1GT (turbo R), and C-BIOS
  0.31's MSX2 and MSX2+ machines. Since 1.0.1, also machines whose disk drive starts before the game: the Sony
  HB-F500P (the ROM in slot 1 and in slot 2), the Gradiente Expert 2.0 with a DDX 3.0 disk interface in slot 1 and
  the ROM in slot 2 (and the reverse), and the Expert with a slot expander holding both; and a MegaFlashROM SCC+ SD (openMSX's emulation, with its
  firmware) flashed by its own OPFXSD 1.18, on the Expert (with a DDX 3.0 in slot 1 and the cartridge in slot 2, and
  with the cartridge in slot 1), the FS-A1GT and the FS-A1FX. The arcade's reference for every comparison: MAME 0.289 (driver dataeast/dec0.cpp,
  set robocop, "Robocop (World, revision 4)").
- **On real hardware, by the author:** an SX-2 (an FPGA MSX2+ with KdL's OCM-PLD firmware) with the MSX Pico+
  cartridge in slot 1, the PicoVerse 2350 cartridge, and an MSX2 Hotbit (V9938).

## Playing

The game, in the arcade's order:

1. The attract: BEST PLAYERS, PRIME DIRECTIVES and the arcade's title screen, with the port's credit.
   There are no coins: attack or jump starts a game.
2. The rounds; between two of them, STAGE CLEAR, its points and the next round's text:

   | Round | The arcade's text | TIME |
   |---|---|---|
   | 1 | Riot on the downtown main street! | 3:00 |
   | 2 | Disturbance in old town. Restore law and order! | 3:00 |
   | 3 | *(the shooting bonus round)* | |
   | 4 | Gangsters in junk yard. Mop them up, ROBOCOP. | 4:00 |
   | 5 | Narcotics factory is discovered. Uphold the law. | 4:00 |
   | 6 | *(the shooting bonus round)* | |
   | 7 | Emergency call! OMNI Headquarters has been taken. | 4:00 |
   | 8 | Code 3, OCP police. OMNI security in danger. | 5:00 |
   | 9 | Code 4, code 4. OMNI president kidnapped. Protect the innocent. | 5:00 |

3. After round 9, the arcade's ending with its credits, then the port's line.
4. BEST PLAYERS: a score among the ten best is entered after the ending or the game over, then the
   attract comes back. The table is kept until the machine is switched off.

RoboCop has three lives a game. A life ends when his energy runs out or the TIME does; with none left,
GAME OVER.

**Controls.**
- Joystick in port 1: the stick walks, crouches (down) and aims (up: straight up; up with a side:
  diagonally up); button A attacks (RoboCop punches or shoots, as with the arcade's attack button);
  button B jumps. An attack held repeats, as in the arcade.
- Keyboard: the cursor keys as the stick, SPACE attacks, M jumps.
- The bonus rounds are played with the same stick and buttons.
- BEST PLAYERS' entry: left and right choose a character (the letters, the digits, a space, rub out and
  end); attack or jump enters it.
- On the machines with a Z80 turbo: N held at power-on (or at a reset) plays without it.

## Differences from the arcade

- **No coins.** Attack or jump starts a game, and the title has no PUSH START BUTTON! (the arcade shows
  it only with a credit). RoboCop has three lives a game; the arcade has one, and continues with coins.
- **The difficulty** is Normal, the arcade's factory setting.
- **The picture:** the screen shows 200 of the arcade's 240 lines (its lines 48 to 247), on every map.
  Every kind of ED-209 is drawn at 80 % of the arcade's size.
- **The pace:** on the MSX2 and the MSX2+, where the machine is slow, a picture shows up to 4 game steps
  (round 1 up to 3). The TIME counts game time, a second every 29 game steps as the arcade's, so on the
  MSX2 and the MSX2+ it runs slower than a clock.
- **Round 5's stair flights:** on the MSX2 and the MSX2+ RoboCop and the enemies pass in front of them;
  the arcade and the turbo R draw the flights over them.
- **The ceiling lasers:** on the MSX2 and the MSX2+ a lit laser keeps one picture; the arcade and the
  turbo R animate it. The lasers are drawn with the map's own colours, as its MSX palette has them.
- **Sprites shared on rounds 7, 8 and 9:** while a big enemy high up needs the same sprite shapes, the
  red ball or a dome robot's bomb is not drawn in those pictures (it gives way rather than show wrong
  shapes); the arcade always draws it. A falling window gunman may vanish when the sprites on his lines
  run out, as other enemies do.
- **One at a time:** round 7's troopers come one at a time. So do the dome robots: on round 8 how many
  of them appear depends on how you play, and on round 9 they come one at a time too. A dome robot that
  is completely off the screen opens without its sound; the arcade plays it anyway.
- **Round 8's two big robots:** while RoboCop rides lift 2 away from the fight, their pictures stand
  still; their moves, their shots and the hits go on. On the MSX2 a big robot's hit flash may wait up to
  about 4 game steps for its body to be drawn (it is never skipped). On the MSX2+ and the turbo R the
  fight skips some of their poses when a newer pose arrives before the older one is drawn.
- **The lifts:** the lift cages trail the scrolling picture by about 3 to 4 lines on average, 16 at
  most; on round 9 a lift waits while its cage catches up (about a second at most).
- **The sound:** on the MSX2 and the MSX2+ the effects are synthesized on the SCC and the PSG from the
  arcade's sounds; the shutter, the voices, the attract's sounds and the jingle stay the arcade's
  samples. The turbo R plays the arcade's samples for every effect.
- Round 4's magnets move on their chains on the turbo R only; on the MSX2 and the MSX2+ round 4 has no
  magnets (a 3.58 MHz Z80 cannot draw them at a playable pace). On the turbo R each picture waits for
  them, so round 4 shows fewer pictures a second there while they move.

The known issues are in the release notes.

## Building the ROM from your own arcade set

Nothing of the original is in this repository: the tools read the arcade's data from your own copy of
its ROM set when you build. They need Python 3; numpy and Pillow in the shared venv
`~/.venvs/msxports` (or `VPYTHON=<a python that has them>`); MAME 0.289, which the build runs headless
to capture the arcade's palettes, some of its screens, its sound and its ending; and z80asm 1.8.

```sh
make set SRC=<your robocop.zip>   # your set in MAME 0.289's layout, as arcade/robocop.zip
make verify                       # every ROM checked against MAME's database
make rom                          # build/rom/game.rom: the 2 MiB Konami SCC MegaROM
make test                         # the tools' unit tests
```

The set is MAME's `robocop`, "Robocop (World, revision 4)". Old dumps carry the two PROMs at double
size; `make set` takes their first halves. Releases 1.0.0 and 1.0.1 are built
with `make rom` and its defaults (MAG=2: round 4's moving magnets on the turbo R).

From a fresh clone, `make rom` makes everything it reads under `build/`. MAME runs headless 15 times
(no window, no sound, each run with a time cap) and records into `build/mame` each play round's
palette, the title, the story, the attract's film, the bonus round, the ending, the tunes and the
effects; the converters turn them and the set's graphics into `build/conv`, and the ROM is assembled.
The whole build takes about 7 minutes on an Apple silicon Mac, MAME's runs under 2 of them (MAME
0.289, measured 2026-11-30). From the commit tagged v1.0.1 it gives release 1.0.1's ROM byte for byte (SHA-256
`a1276cd4634ccd0d24afa6a3b49801042c415995e9601bb692e089691cb2eae2`). A later `make rom` keeps the
captures and the later rounds' conversions (`build/mame`, `build/conv/m27`) and takes about a minute
and a half; after a change to one of those converters, run its target (`make m27`, `make m27level
STAGE=N`) or delete its files.

## Working with the original

- `make snap FRAMES=300,900`: headless snapshots of the original in `build/mame/snap/robocop/`.
- `make images` / `make seeds`: the CPU images for REA in `build/arcade/` and the Ghidra seed
  file (from `analysis/main_68k.sym`).
- `make map`: MAME's address maps of the three CPUs (`build/mame/maps.txt`).
- `make load`: the 68000's logic rate, idle share and sprite count through the attract sequence
  (`build/mame/load.txt`).
- `make dasm`: MAME's listings of the HuC6280 and R65C02 code, which REA cannot decode.
- `make scene`: colours, sprites per line, scroll, palettes and tile codes of the attract play
  (`build/mame/scene.txt`).
- `make profile`: where the 68000's busy time goes, by routine (MAME trace; `build/mame/profile.txt`;
  needs `build/rea/procedures.tsv`, REA's procedure list).
- `python3 tools/gfxcount.py arcade/robocop.zip`: graphics cells per region (all, non-empty,
  distinct).
- `make frame` / `make proto`: one captured frame (with and without sprites, palette and sprite
  RAM) and its MSX picture prototypes in `build/proto` (SCREEN 5, 8 and 12 VRAM images to load
  into openMSX, previews, RoboCop's hardware-sprite estimate; needs the shared venv's numpy and
  Pillow).
- `make play` / `make stages`: a scripted player (`tools/mameplay.lua`) measuring the scene density,
  through the game or each stage started directly (`build/mame/stage<N>/summary.txt`);
  `tools/palboxes.py build/mame OUT.png` draws each stage's densest frame with its sprite cells by
  palette.
- `make level` / `make msxlevel STAGE=1` / `make sprites` / `make rom`: a stage rebuilt from the
  program ROM and converted for the MSX, RoboCop's sprites (`build/conv`), and the game's ROM
  (`build/rom/game.rom`, Konami SCC; `TAG=n` for a test build showing "TEST n").
  `make rom TAG=n CHEAT=1 INVULN=1`: a test build for play tests (`build/rom/game_test<n>_cheat.rom`,
  robocop2's CHEAT and INVULN): F5 ends the map at once (the shutter, then the next round; the title
  after the last), F4 fills RoboCop's energy; with `INVULN=1` no hit takes his energy, no death a life
  and the time out kills no more (the clock stays at 0:00). Never in a release.
- `make m27` / `make m27level STAGE=2`: maps 2-7's look (`tools/m27.py`: their palettes and the colours
  they share), in `build/conv/m27`. Stage 1's conversions stay byte for byte
  (`tests/test_stage1_frozen.py`). `make stagepal STAGE=2` makes the palette dump they read.
- `make playerlog [LONG=1]`: RoboCop's record under scripted inputs in MAME
  (`build/mame/player/player.txt`; `tools/playerlog.py` prints it).
- Picture checks: `tools/openmsx_game.tcl` (a freshly powered machine, scripted keys, dumps where a
  tick's display has just been set) and `tools/checkframe.py`, which compares a dump with the
  conversions pixel by pixel and the VDP's palette with the colour grade in RAM (`tools/msxscreen.py`
  models the VDP, from robocop2).
- `tools/msxgrade.py`: the colour grades (robocop2's method) and a preview of them on a dump, next to
  an arcade frame.

The map numbers in the code and the docs are the arcade's own (its seven maps); the rounds above are
the order the game plays them in: round 4 is map 4, round 5 map 3, rounds 7 to 9 maps 5 to 7.

## Documentation

- [docs/RELEASE_v1.0.1.md](docs/RELEASE_v1.0.1.md): release 1.0.1's notes.
- [docs/RELEASE_v1.0.0.md](docs/RELEASE_v1.0.0.md): release 1.0.0's notes.
- [docs/PORT_PLAN.md](docs/PORT_PLAN.md): the port's approach, milestones and the game's flow.
- [docs/FULL_PORT_PLAN.md](docs/FULL_PORT_PLAN.md): the whole game (maps 2-7, the bonus rounds, the
  ending), step by step; the maps' research in [docs/dossiers/](docs/dossiers/).
- [docs/ARCADE_ANALYSIS.md](docs/ARCADE_ANALYSIS.md): findings about the arcade game, with verified
  facts kept apart from inferences.
- [docs/MSX_FEASIBILITY.md](docs/MSX_FEASIBILITY.md): the feasibility study's plan, measurements and
  verdict.
- [docs/ROM_BUDGET.md](docs/ROM_BUDGET.md) and [docs/ROM_ROOM_PLAN.md](docs/ROM_ROOM_PLAN.md): the 2 MiB
  ROM's budget and room.
- [docs/SOUND_PLAN.md](docs/SOUND_PLAN.md): the music and the sound effects.
- [docs/SPEED_PLAN.md](docs/SPEED_PLAN.md): the MSX2/MSX2+ speed stage.
- [docs/HANDOFF.md](docs/HANDOFF.md): the state of the work, for whoever continues it.
- The design notes of single steps: [ENGINE2_PLAN](docs/ENGINE2_PLAN.md),
  [F5_DESIGN](docs/F5_DESIGN.md), [M6C_DESIGN](docs/M6C_DESIGN.md),
  [CHARACTERS_FIRST](docs/CHARACTERS_FIRST.md).

## Credits

- ROBOCOP: © 1988 Data East Corporation, licensed from Ocean Software Ltd. RoboCop: TM & © 1987 Orion
  Pictures Corporation. So the arcade's title screen states, and the port shows that title screen with
  its credits.
- The arcade's own credits are kept in the ending, as the arcade shows them.
- MSX port: Rodrigo G. M. Garcia, as the port's title screen and its ending name him.

## License and legal

- The port's own source code, tools and documentation in this repository are released under the
  MIT License ([LICENSE](LICENSE)), copyright 2026 Rodrigo G. M. Garcia.
- ROBOCOP is a 1988 arcade game, © Data East Corporation, licensed from Ocean Software Ltd.;
  RoboCop is TM & © 1987 Orion Pictures Corporation (as the game's title screen states). The
  original game's code, graphics, music, sounds and texts belong to their respective rights holders,
  and RoboCop is a trademark of its owners. This project is an unofficial, non-commercial fan port,
  not affiliated with or endorsed by them.
- The repository holds none of the original game's files: the tools read its data from your own copy
  of the arcade ROM set at build time. The released ROM and the screenshots contain material converted
  from the original game; they are distributed free of charge, for non-commercial use only. The port
  has no sales, paid tiers or donations.
- Rights holders who want something removed can open an issue at
  <https://github.com/rgmgbr/robocop-arcade-msxport/issues>: it will be taken down.
