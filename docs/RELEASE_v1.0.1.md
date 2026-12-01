# ROBOCOP (Data East, 1988 arcade) for the MSX2, MSX2+ and turbo R: release 1.0.1

An unofficial, non-commercial fan port of Data East's 1988 arcade game ROBOCOP, by Rodrigo G. M.
Garcia. Free of charge: no sales, paid tiers or donations. ROBOCOP © 1988 Data East Corporation,
licensed from Ocean Software Ltd.; RoboCop TM & © 1987 Orion Pictures Corporation. The port is not
affiliated with or endorsed by them.

Released 2026-12-01. Release 1.0.0's notes: <https://github.com/rgmgbr/robocop-arcade-msxport/releases/tag/v1.0.0>.

## What is new in 1.0.1

- **The game starts on machines whose disk drive starts before it.** On the Sony HB-F500P (its drive
  sits in slot 0-1), or on an MSX2 with a disk interface in a lower slot than the game (a Gradiente
  Expert with a DDX in slot 1 and the game in slot 2, for one), release 1.0.0 stopped at a black
  screen. Two causes, both fixed at the game's start:
  - the drive's start-up looks for RAM by writing into every slot, the game's included, and that
    switched one of the game's ROM banks: the game now sets its four banks itself;
  - the drive's timer ran at every picture on memory the game uses: the game now empties the BIOS's
    interrupt hooks before it takes that memory.
- **The game starts on a MegaFlashROM SCC+ SD flashed from its menu.** The OPFXSD that the cartridge's
  menu runs (1.18 on older cartridges) leaves out a 2 MiB ROM's last 8 KiB. Release 1.0.0 looked for its
  mark there, and said it needed a 2 MB Konami SCC MegaROM device. The mark now sits 8 KiB lower; the
  game never uses those last 8 KiB.
- Nothing else changed: the game is 1.0.0's.

## Screenshots

| | |
|---|---|
| ![The title screen](https://raw.githubusercontent.com/rgmgbr/robocop-arcade-msxport/v1.0.1/docs/media/01_title.png)<br>The title screen | ![Round 1](https://raw.githubusercontent.com/rgmgbr/robocop-arcade-msxport/v1.0.1/docs/media/02_round1_ed209.png)<br>Round 1, the downtown main street: RoboCop against ED-209 |
| ![Round 4 on a turbo R](https://raw.githubusercontent.com/rgmgbr/robocop-arcade-msxport/v1.0.1/docs/media/03_round4_magnets.png)<br>Round 4, the junk yard, on a turbo R: a magnet moving on its chain | ![Round 8](https://raw.githubusercontent.com/rgmgbr/robocop-arcade-msxport/v1.0.1/docs/media/04_round8_robots.png)<br>Round 8: RoboCop against one of the two big robots |
| ![Round 9](https://raw.githubusercontent.com/rgmgbr/robocop-arcade-msxport/v1.0.1/docs/media/05_round9_last_fight.png)<br>Round 9: the last fight | |

## The files

| File | Size | SHA-256 |
|---|---|---|
| ROBOCOP_ARCADE_v1.0.1.ROM | 2,097,152 bytes (2 MiB) | a1276cd4634ccd0d24afa6a3b49801042c415995e9601bb692e089691cb2eae2 |

Built from the commit tagged v1.0.1 with `make rom` and its defaults (MAG=2: round
4's moving magnets on the turbo R) (README.md, "Building the ROM from your own arcade set").

## Requirements

- An **MSX2 with 128 KiB of VRAM** (V9938), an **MSX2+** (V9958) or an **MSX turbo R**.
- A device that runs a **Konami SCC MegaROM** (the Konami5 mapper) of **2 MiB**; its SCC plays the
  music and the effects with the PSG. On a device that holds less, the game says so at power-on and
  stops. No original cartridge is that large: a flash or multi-ROM cartridge with the Konami SCC mapper
  and 2 MiB, an FPGA MSX that offers it, or an emulator (openMSX: `-romtype KonamiSCC`).
- **MSX Pico+:** the mapper is "ROM_KON5" (Konami SCC). The ROM carries that tag at 4010h, so the
  Pico+'s firmware picks the mapper by itself.
- **MegaFlashROM SCC+ SD** (Manuel Pazos): in a primary slot, not in a slot expander. Copy the ROM to its
  SD card and flash it from its menu (MultiMente: 2, then RETURN on the file), or at the DOS prompt with
  OPFXSD (`OPFXSD ROBOCOP.ROM`; the mapper is Konami SCC, `/K5` forces it), then reset. The older
  MegaFlashROM SCC+ (1 MiB) and MegaFlashROM SCC (512 KiB) cannot hold the game.
- A disk drive or a disk interface may sit in any other slot, a lower one included (since 1.0.1).
- On a turbo R, round 4's magnets move on their chains as in the arcade (the R800 only; the round shows
  fewer pictures a second there while they move).

## The game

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

- **In emulation:** openMSX 22.0, on freshly powered machines with random RAM:
  - for 1.0.1's fix: the Sony HB-F500P (the ROM in slot 1 and in slot 2), the Gradiente Expert 2.0
    with a DDX 3.0 disk interface in slot 1 and the ROM in slot 2 (and the reverse), and the Expert
    with a slot expander holding the DDX 3.0 and the ROM in two of its subslots; a MegaFlashROM SCC+ SD (openMSX's emulation, with its firmware) flashed by its own OPFXSD 1.18, on the
    Expert with a DDX 3.0 in slot 1 and the cartridge in slot 2, the Expert with the cartridge in slot 1,
    the Panasonic FS-A1GT and the Panasonic FS-A1FX;
  - the Gradiente Expert 2.0 (MSX2, V9938), the Sony HB-F1XDJ (MSX2+), the Panasonic FS-A1FX (MSX2+,
    with its Z80 turbo), the Panasonic FS-A1GT (turbo R), and C-BIOS 0.31's MSX2 and MSX2+ machines.

  The arcade's reference for every comparison: MAME 0.289 (driver dataeast/dec0.cpp, set robocop,
  "Robocop (World, revision 4)").
- **On real hardware, by the author:** release 1.0.0 on an SX-2 (an FPGA MSX2+ with KdL's OCM-PLD
  firmware) with the MSX Pico+ cartridge in slot 1, the PicoVerse 2350 cartridge, and an MSX2 Hotbit
  (V9938). 1.0.1 changes only the game's start; it was tested in emulation.

## The pace

As release 1.0.0's (its notes, "The pace": <https://github.com/rgmgbr/robocop-arcade-msxport/releases/tag/v1.0.0>): 1.0.1 changes only the
game's start.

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
