# ROBOCOP arcade — findings ledger

Verified facts are kept apart from inferences, and every fact says how it was checked. MAME's
data are the emulator authors' findings: they count here as a cited source until REA or a capture
confirms them.

## Verified

### The set (2026-11-06)

- The user's set (a copy of their `robocop.zip`, SHA-256 `420ca3a0…225006d4`): TorrentZip, 27 files,
  1,281,536 bytes, dated 1996-12-24.
- MAME 0.289's `-verifyroms robocop` matched 25 of its files by CRC-32 and SHA-1. Only the two
  bipolar PROMs were reported missing, because the old dump names them differently and holds them
  at twice their size:
  - `mb7116e.12c` (1024 bytes) for MAME's `mb7116e_a-1.12c` (512 bytes);
  - `mb7122e.17e` (2048 bytes) for MAME's `mb7122e_a-2.17e` (1024 bytes).
- The first half of each old PROM file equals MAME's dump (CRC-32 and SHA-1). Its data are 4-bit:
  every byte is below 16. The second halves differ from the first and are dropped
  (`tools/fixset.py`). After `make set`, MAME reports "romset robocop is good".

### The board, as MAME 0.289's driver describes it (`mame -listxml robocop`)

- Driver `dataeast/dec0.cpp`, set `robocop`: "Robocop (World, revision 4)", 1988, Data East
  Corporation. Status: imperfect (emulation good, save states supported).
- Clones: `robocopw`, `robocopj`, `robocopu`, `robocopu0`, `robocopb` (bootleg), `automat`,
  `automatm`.
- CPUs:
  - MC68000 at 10 MHz (`maincpu`);
  - Rockwell R65C02 at 1.5 MHz (`audiocpu`);
  - Hudson HuC6280 at 1.342329 MHz (`sub`).
- Sound: YM2203 (OPN) at 1.5 MHz, YM3812 (OPL2) at 3 MHz, OKI MSM6295 (ADPCM) at 1 MHz. One
  channel (mono).
- Screen: raster with a 6 MHz pixel clock and 384 × 272 total. The visible area is 256 × 240
  (lines 8..247), at 57.444853 Hz.
- Controls: 2 players, 2 coin slots.
- Devices:
  - three `deco_bac06` tile generators;
  - one `deco_mxc06` sprite generator, with a buffered sprite RAM;
  - one palette;
  - a sound latch (`generic_latch_8`);
  - an MB8421 dual-port RAM.
- The bootleg `robocopb` ("Robocop (World bootleg)") has only the MC68000 and the R65C02: no
  HuC6280.

ROM regions:

| Region | Size | Files (load offset) |
|---|---|---|
| maincpu (68000) | 256 KiB | ep05-4.11c even, ep01-4.11b odd (0); ep04-3 even, ep00-3 odd (0x20000) |
| audiocpu (R65C02) | 32 KiB | ep03-3 (0x8000) |
| sub (HuC6280) | 512 B | en_24_mb7124e.a2 (0x1e00) |
| char | 128 KiB | ep23, ep22 |
| tiles1 | 256 KiB | ep20, ep21, ep18, ep19 |
| tiles2 | 128 KiB | ep14, ep15, ep16, ep17 |
| sprites | 384 KiB in a 512 KiB region | ep07+ep06, ep11+ep10, ep09+ep08, ep13+ep12 (a 64 + 32 KiB pair at each 128 KiB) |
| oki | 64 KiB | ep02 |
| proms | 512 B + 1 KiB | mb7116e_a-1.12c, mb7122e_a-2.17e |

### The picture: headless MAME captures (2026-11-06, `make snap`)

Frames are counted from power-on, at 57.44 Hz.

| Frame | On screen |
|---|---|
| 300 | The "BEST PLAYERS" table, over a dark red picture |
| 900 | "PRIME DIRECTIVES", typed out letter by letter |
| 1800 | The title screen |
| 3000 | Attract play in a street: a brick building with a pizza sign in front of a skyline, RoboCop, explosions. The HUD has 1UP, HI 50000 and TIME 3:00 at the top, and POWER at the bottom. |

The title screen's text, which is the credit line the port must keep:

> THE FUTURE OF LAW ENFORCEMENT — ROBOCOP — DATA EAST — © 1988 DATA EAST CORP. — LICENSED FROM
> OCEAN SOFTWARE LTD. — T.M. & © 1987 ORION PICTURES CORPORATION ALL RIGHTS RESERVED.

## Inferred (to be verified)

- **Video:** the three BAC06 layers serve as one 8×8 text layer and two 16×16 layers, with a
  12-bit palette. This comes from MAME's dec0 video code, not from `-listxml`. To be confirmed by
  the 68000's video writes in REA, and by captures with layers switched off.
- **Sound:** the R65C02 program and the 6295 samples carry the music, the effects and the speech.
- **Protection:** the HuC6280 runs logic that the 68000 depends on, through the MB8421 dual-port
  RAM. The bootleg does without it, so its work can be done by the 68000 (by extension, the Z80).
