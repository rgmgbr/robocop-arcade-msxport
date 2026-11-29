# ROBOCOP (Data East, 1988 arcade) for the MSX2, MSX2+ and turbo R: release 1.0.0

An unofficial, non-commercial fan port of Data East's 1988 arcade game ROBOCOP, by Rodrigo G. M.
Garcia. Free of charge: no sales, paid tiers or donations. ROBOCOP © 1988 Data East Corporation,
licensed from Ocean Software Ltd.; RoboCop TM & © 1987 Orion Pictures Corporation. The port is not
affiliated with or endorsed by them.

Released 2026-11-29.

## Screenshots

| | |
|---|---|
| ![The title screen](https://raw.githubusercontent.com/rgmgbr/robocop-arcade-msxport/v1.0.0/docs/media/01_title.png)<br>The title screen | ![Round 1](https://raw.githubusercontent.com/rgmgbr/robocop-arcade-msxport/v1.0.0/docs/media/02_round1_ed209.png)<br>Round 1, the downtown main street: RoboCop against ED-209 |
| ![Round 4 on a turbo R](https://raw.githubusercontent.com/rgmgbr/robocop-arcade-msxport/v1.0.0/docs/media/03_round4_magnets.png)<br>Round 4, the junk yard, on a turbo R: a magnet moving on its chain | ![Round 8](https://raw.githubusercontent.com/rgmgbr/robocop-arcade-msxport/v1.0.0/docs/media/04_round8_robots.png)<br>Round 8: RoboCop against one of the two big robots |
| ![Round 9](https://raw.githubusercontent.com/rgmgbr/robocop-arcade-msxport/v1.0.0/docs/media/05_round9_last_fight.png)<br>Round 9: the last fight | |

![The 2 MiB ROM of release 1.0.0, bank by bank](https://raw.githubusercontent.com/rgmgbr/robocop-arcade-msxport/v1.0.0/docs/media/rom_map_v1.0.0.png)

## The files

| File | Size | SHA-256 |
|---|---|---|
| ROBOCOP_ARCADE_v1.0.0.ROM | 2,097,152 bytes (2 MiB) | 8057d04d4c4d1828a5c31611232236cb20ace2644b58f2e24e4a40393672b04e |

Built from the commit tagged v1.0.0 with `make rom` and its defaults (MAG=2: round
4's moving magnets on the turbo R) (README.md, "Building the ROM from your own arcade set").

## Requirements

- An **MSX2 with 128 KiB of VRAM** (V9938), an **MSX2+** (V9958) or an **MSX turbo R**.
- A device that runs a **Konami SCC MegaROM** (the Konami5 mapper) of **2 MiB**; its SCC plays the
  music and the effects with the PSG. On a device that holds less, the game says so at power-on and
  stops. No original cartridge is that large: a flash or multi-ROM cartridge with the Konami SCC mapper
  and 2 MiB, an FPGA MSX that offers it, or an emulator (openMSX: `-romtype KonamiSCC`).
- **MSX Pico+:** the mapper is "ROM_KON5" (Konami SCC). The ROM carries that tag at 4010h, so the
  Pico+'s firmware picks the mapper by itself.
- On a turbo R, round 4's magnets move on their chains as in the arcade (the R800 only; the round shows
  fewer pictures a second there while they move).

## What is in 1.0.0

- **The whole game:** the arcade's nine rounds in its order (seven maps and the shooting bonus round
  twice), the ending with the arcade's credits, and BEST PLAYERS with the name entry. Three lives a
  game and no coins; the difficulty is Normal, the arcade's factory setting.
- **The machines:** the MSX2 (V9938) as the baseline; the V9958's scroll registers on the MSX2+ and
  the turbo R; the R800 on the turbo R; the Z80's turbo (5.37 MHz) on the Panasonic FS-A1WX, FS-A1WSX
  and FS-A1FX and on the OCM-PLD machines (1chipMSX, Zemmix Neo, SX-2, SM-X) while you play. To play
  without the turbo, hold N while you switch on or reset the machine, until the title appears.
- **The sound:** the arcade's tunes on the SCC and the PSG. Its voices, the shutter, the attract's
  sounds and the jingle are the arcade's samples; the other effects are synthesized on the SCC and the
  PSG from the arcade's sounds on the MSX2 and the MSX2+, and are the arcade's samples on the turbo R.
- **The differences from the arcade** are listed in README.md ("Differences from the arcade").

## Tested

- **In emulation:** openMSX 22.0, on freshly powered machines: the Gradiente Expert 2.0 (MSX2, V9938), the Sony
  HB-F1XDJ (MSX2+), the Panasonic FS-A1FX (MSX2+, with its Z80 turbo), the Panasonic FS-A1GT (turbo R), and C-BIOS
  0.31's MSX2 and MSX2+ machines. The arcade's reference for every comparison: MAME 0.289 (driver dataeast/dec0.cpp,
  set robocop, "Robocop (World, revision 4)").
- **On real hardware, by the author:** an SX-2 (an FPGA MSX2+ with KdL's OCM-PLD firmware) with the MSX Pico+
  cartridge in slot 1, the PicoVerse 2350 cartridge, and an MSX2 Hotbit (V9938).

## The pace

Game steps a second over the same recorded courses (the arcade runs 28.7):

| Round | MSX2 (Gradiente Expert 2.0) | MSX2+ (Sony HB-F1XDJ) | turbo R (Panasonic FS-A1GT) |
|---|---|---|---|
| 1 | 16.6 | 19.8 | 29.3 |
| 4 | 26.2 | 25.9 | 28.0 (29.9 without the magnets) |
| 5 | 16.5 | 18.3 | 28.5 |
| 8 | 14.7 | 15.8 | 26.9 |
| 9 | 16.1 | 16.0 | 28.7 |

- The Panasonic FS-A1FX (MSX2+) with its Z80 turbo: 21.5 steps a second on round 8 and 22.1 on
  round 9.
- Round 9's lift rides: about 12.7 steps a second on the MSX2, 13.1 on the MSX2+, 17.9 on the
  FS-A1FX with its turbo and 24.9 on the turbo R.
- Round 8's fight with the two big robots is the slowest place: about 6 steps a second on the MSX2.

## Known issues

- Round 4 on the turbo R shows fewer pictures a second while the magnets move (about 12 to 15 in our
  courses, against 22 to 29 without them); its game steps keep about 90 to 93 %.
- On the MSX2 and the MSX2+, while a synthesized effect's noise plays, the music's PSG voice that it
  borrows pauses (it may be heard in the drums).
- When a window gunman is shot, his standing pose stays a moment before his fall shows: up to about a
  third of a second on the MSX2, sometimes longer when much is happening on the screen.
- Rarely, for a single picture, RoboCop's shot is missing.
- On the machines with the Z80 turbo, a lift of round 9 was once seen to stop several times within 2
  seconds while its cage caught up (8 game steps in a row at most).

## Problems, and removal

- Problems and questions: open an issue at <https://github.com/rgmgbr/robocop-arcade-msxport/issues>.
- Rights holders who want something removed can open an issue there: it will be taken down.

## Credits

- ROBOCOP: © 1988 Data East Corporation, licensed from Ocean Software Ltd. RoboCop: TM & © 1987 Orion
  Pictures Corporation, as the arcade's title screen states; the port shows that title screen with its
  credits.
- The arcade's own credits are kept in the ending, as the arcade shows them.
- MSX port: Rodrigo G. M. Garcia, as the port's title screen and its ending name him.

## License and legal

- The port's own source code, tools and documentation are released under the MIT License (LICENSE in
  the repository), copyright 2026 Rodrigo G. M. Garcia.
- ROBOCOP is a 1988 arcade game, © Data East Corporation, licensed from Ocean Software Ltd.; RoboCop is
  TM & © 1987 Orion Pictures Corporation. The original game's code, graphics, music, sounds and texts
  belong to their respective rights holders, and RoboCop is a trademark of its owners. This is an
  unofficial, non-commercial fan port, not affiliated with or endorsed by them.
- The repository holds none of the original game's files: its tools read the data from your own copy
  of the arcade ROM set at build time. The released ROM and the screenshots contain material converted
  from the original game; they are distributed free of charge, for non-commercial use only. The port
  has no sales, paid tiers or donations.
- Rights holders who want something removed can open an issue at
  <https://github.com/rgmgbr/robocop-arcade-msxport/issues>: it will be taken down.
