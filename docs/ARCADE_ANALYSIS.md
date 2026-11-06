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

## Tools for the code (decided 2026-11-06)

- **MC68000:** REA (Ghidra 12.1.4, `68000:BE:32:default`) on `build/arcade/maincpu.bin` at 0x0
  (`make seeds`; names in `analysis/main_68k.sym`, RAM and I/O in `analysis/ram_68k.tsv`).
- **HuC6280 and R65C02:** MAME's own disassemblers, through its debugger (`make dasm`,
  `tools/mamedasm.lua`). REA cannot decode either CPU:
  - Ghidra has no HuC6280;
  - REA 6.7.0's 6502 is NMOS only ("65C02 ... unsupported in this increment").

  The R65C02 program does use the CMOS and Rockwell instructions. In MAME's listing of
  $8000-$FFFF, which includes data decoded as code, there are 780 BRA, 523 SMB0, 260 SMB1, 137 TSB,
  106 RMB0, 71 TRB and 38 STZ, plus 284 unindexed (zp) loads and stores.

## Stage 2: the board (2026-11-06)

### Verified

**Address maps.** From MAME 0.289's own maps (`make map`). The 68000 side is in
`analysis/ram_68k.tsv`.

- **MC68000:**
  - program ROM;
  - three BAC06 at 0x240000, 0x246000 and 0x24C000 (control and scroll registers, column and row
    scroll RAM, tile maps of 8, 2 and 2 KiB);
  - controls at 0x30C000 and control writes at 0x30C010;
  - palette at 0x310000 and 0x314000 (1024 entries);
  - 16 KiB of RAM at 0xFF8000;
  - 2 KiB of sprite RAM at 0xFFC000 (both also at 0x318000 and 0x31C000);
  - the dual-port RAM at 0x180000, on odd bytes.
- **R65C02:**
  - 2 KiB of RAM at $0000;
  - YM2203 at $0800, YM3812 at $1000;
  - sound latch at $3000, OKI MSM6295 at $3800;
  - ROM at $8000.
- **HuC6280 (physical addresses):**
  - its ROM at 0x000000;
  - 8 KiB of RAM at 0x1F0000;
  - the dual-port RAM at 0x1F2000;
  - its own I/O (PSG, timer, port, IRQ) at 0x1FE800-0x1FF403.

**Vectors.**

- **MC68000:**
  - initial stack pointer $FFC000, reset $122;
  - IRQ6 at $1002, the only interrupt in use (VBL: `irq6_vbl`);
  - every other vector goes to $100, an endless loop.
- **R65C02:** reset $8000, IRQ $8094, NMI $80C9.
- **HuC6280:** reset $FE00, IRQ1 $FE58, timer $FE54, IRQ2 and NMI $FE57.

**The frame (REA).**

- `irq6_vbl` counts VBLs in $FF8004. When the main loop has a frame ready ($FF8006), it:
  - starts the sprite DMA by writing $30C012;
  - updates the three layers from the structures at $FF8498, $FF8928 and $FF8DB8 (0x490 bytes
    apart);
  - then acknowledges by writing $30C018.

  Seven per-frame tasks run on every VBL.
- The main loop ends each frame with `sprites_build` ($1816). It copies up to 252 sprite entries
  from ten lists into the sprite RAM, then sets $FF8006.
- The loop waits with `wait_vbl1` ($17BA, until 1 VBL) or `wait_vbl2` ($17E8, until 2 VBLs). Both
  spin on `addq.w #1,$FF8008; cmpi.w #n,$FF8004; bcs`, 50 cycles a turn.
- The game frame loop waits with `wait_vbl2`, so game logic runs at **57.44 / 2 = 28.72 Hz**.

**Load measured in MAME** (`make load`, attract sequence, two cycles, 2 s windows).

| Phase | Logic frames per VBL | 68000 idle | Most sprite entries in a frame |
|---|---|---|---|
| Text and title screens (mode byte $FF8000 = $08) | 1.00 | 77-99 % | up to 44 |
| Attract play (mode $00) | 0.50 | 48-55 % | 15-30 |

- In attract play, the 68000 is busy about half its time: about 4.5-5.2 million cycles per second.
- Idle is counted as the wait turns (reads of $FF8004, minus one per VBL and one per wait) times
  50 cycles.

**The HuC6280 PROM is a boot loader** (`build/mame/sub.dasm`).

- It switches to high speed (`csh`) and maps:
  - its I/O at logical $0000;
  - its RAM at $2000;
  - the dual-port RAM at $4000.
- It handshakes with the 68000 through DPRAM[0], then copies 0x3F0 bytes from DPRAM[3] to RAM
  $2202 (`tii`).
- If they start with `AD 00` it jumps to $2202; otherwise it halts.
- Its IRQ1 is the MB8421 mailbox, read at DPRAM[$7FF]:
  - below $80, it calls $2261 in the uploaded program;
  - $80 is answered with $7F;
  - $81 runs a RAM test.

**The uploaded program** (`build/mame/subram.dasm`, listed at frame 300).

- A service loop handles DPRAM[0] ($02 restarts the loader) and DPRAM[3] (the $80/$81 handshake).
  It also sends an 18-byte sequence from its table at $224F through DPRAM[2].
- Its mailbox routine at $2261 walks a list of DPRAM[$11] objects of 40 bytes from DPRAM[$12].
  - It skips objects with type 0, flag +$27 bit 0, or a non-zero +$1F.
  - It looks up hit boxes by type ($24DA) and by DPRAM[6] ($248A).
  - It tests each object (X at +2/+3, Y at +6/+7) against the box at DPRAM[7..10] (`jsr $233E`).
  - On a hit it sets +$1F = 4 (type 6: +$27 bit 0) and calls $2465.

**Sound.**

- The R65C02's IRQ handler re-arms YM3812 timer 1 (register 4 = $80, register 2 = $F4,
  register 4 = $01), then calls $8EEB and $82CC.
- Commands from the 68000 come in on the NMI, through the latch at $3000.
- The 68000 writes the latch ($30C014) only from:
  - $1362 (in `vbl_task_sound`, a per-VBL task);
  - $1498, $14B8 and $14D8 (in `vbl_task_sound2`);
  - $19C6.
- The reset sends command 1 ($30C015).

## Inferred (to be verified)

- **Video:** the three BAC06 layers serve as one 8×8 text layer and two 16×16 layers, with a
  12-bit palette. This comes from MAME's dec0 video code, not from `-listxml`. To be confirmed by
  the layer structures in REA, and by captures with layers switched off.
- **Protection = collision.** The HuC6280's uploaded program is the hit test of one box (the
  player's shot, by its shape index DPRAM[6]) against the enemy list. The 68000 fills that list
  and reads the hits back. The bootleg `robocopb` runs without the HuC6280, so that work fits on
  the main CPU. On the MSX it is ordinary game logic.
- **Sound tick:** timer 1 at $F4 is 12 × 80 µs, about 1 kHz. Whether the music sequencer advances
  on every tick is to be measured.
- **Sound queue:** the game queues sound commands and sends them from the VBL tasks.
- **Sprite entries:** an MXC06 entry is one column of 1, 2, 4 or 8 cells of 16×16 (MAME's video
  code), so 30 entries can cover more than 30 cells.
