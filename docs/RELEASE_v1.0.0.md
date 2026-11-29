# ROBOCOP (Data East, 1988 arcade) for the MSX2, MSX2+ and turbo R: release 1.0.0

An unofficial, non-commercial fan port of Data East's 1988 arcade game ROBOCOP, by Rodrigo G. M.
Garcia. Free of charge: no sales, paid tiers or donations. ROBOCOP © 1988 Data East Corporation,
licensed from Ocean Software Ltd.; RoboCop TM & © 1987 Orion Pictures Corporation. The port is not
affiliated with or endorsed by them.

**[PLACEHOLDER: the release's date.]**

## The files

| File | Size | SHA-256 |
|---|---|---|
| **[PLACEHOLDER: the ROM's file name]** | 2,097,152 bytes (2 MiB) | **[PLACEHOLDER: SHA-256]** |
| **[PLACEHOLDER: any other file of the release, or delete this row]** | | **[PLACEHOLDER: SHA-256]** |

Built from **[PLACEHOLDER: the commit]** with `make rom` **[PLACEHOLDER: the options, MAG=2 if round
4's magnets move on the turbo R]** (README.md, "Building the ROM from your own arcade set").

## Requirements

- An **MSX2 with 128 KiB of VRAM** (V9938), an **MSX2+** (V9958) or an **MSX turbo R**.
- A device that runs a **Konami SCC MegaROM** (the Konami5 mapper) of **2 MiB**; its SCC plays the
  music and the effects with the PSG. On a device that holds less, the game says so at power-on and
  stops. No original cartridge is that large: a flash or multi-ROM cartridge with the Konami SCC mapper
  and 2 MiB, an FPGA MSX that offers it, or an emulator (openMSX: `-romtype KonamiSCC`).
- **MSX Pico+:** the mapper is "ROM_KON5" (Konami SCC). The ROM carries that tag at 4010h, so the
  Pico+'s firmware picks the mapper by itself.
- **[PLACEHOLDER: MAGNETS, as in README.md's Requirements.]**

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

| Round | MSX2 (Gradiente Expert 2.0) | turbo R (Panasonic FS-A1GT) |
|---|---|---|
| 1 | 16.7 | 29.3 |
| 4 | 25.8 | **[PLACEHOLDER: MAGNETS. 29.9 if they stand still, 25.2 if they move]** |
| 8 | 14.4 | 26.8 |
| 9 | 15.7 | 28.4 |

- Round 9's lift rides: about 12.6 steps a second on the MSX2, 13.0 on the MSX2+ and 17.7 on the
  FS-A1FX with its turbo.
- Round 8's fight with the two big robots is the slowest place: about 6 steps a second on the MSX2.

## Known issues

- **[PLACEHOLDER: MAGNETS. If they move on the turbo R:]** "Round 4 on the turbo R shows fewer pictures
  a second while the magnets move (about 8 to 13 in our courses, against 22 to 29 without them); its
  game steps keep about 81 to 84 %."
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

## License

The port's own source code, tools and documentation are under the MIT License (LICENSE), copyright
2026 Rodrigo G. M. Garcia. The ROM contains material converted from the original game, whose code,
graphics, music, sounds and texts belong to their respective rights holders; it is distributed free of
charge, for non-commercial use only.
