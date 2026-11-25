# ROBOCOP (Data East, 1988 arcade) — MSX2/MSX2+/turbo R port

MSX2/MSX2+/turbo R port by Rodrigo G. M. Garcia.

**Status: the port has started (2026-11-06).** The feasibility study found it feasible as a
capped port ([docs/MSX_FEASIBILITY.md](docs/MSX_FEASIBILITY.md)); the milestones are in
[docs/PORT_PLAN.md](docs/PORT_PLAN.md). Stage 1 scrolls and RoboCop walks, jumps, crouches,
punches and draws his gun in it; there are no enemies yet.

Goal: port Data East's 1988 arcade game ROBOCOP to the MSX2, MSX2+ and MSX turbo R. The port would
keep the original's logic and graphics as far as the MSX allows, and document every difference. The
MSX2 (V9938) is the mandatory baseline; the MSX2+ (V9958) and the turbo R's R800 are used when
present.

- Arcade reverse engineering: REA (Ghidra) for the code, MAME for the original's picture and run
  time.
- MSX development and testing: headless openMSX through the MSX-AI MCP.

The arcade ROM set lives in `arcade/` and **must not be committed or distributed**, and neither
must anything generated in `build/`.

## Requirements

- An MSX2 with 128 KiB of VRAM (V9938), an MSX2+ (V9958) or an MSX turbo R; the game uses the
  V9958's scroll registers and the turbo R's R800 when it finds them.
- A Konami SCC MegaROM device (the Konami5 mapper) that holds 2 MiB: the test builds have been
  2 MiB images since test59 (stage 1, the front, the arcade's sound effects and voices), and the
  whole game is planned within that size (docs/ROM_BUDGET.md). The minimum hardware is listed
  here and in every release's notes.

## Working with the original

- `make set SRC=<your robocop.zip>`: copies your set into `arcade/robocop.zip` in the layout of MAME
  0.289. Old dumps carry the two PROMs at double size; their first halves are the PROMs.
- `make verify`: checks every ROM against MAME's database.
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
  they share), in `build/conv/m27`: the pictures those maps share (RoboCop's muzzle flash and shots as
  a delta beside stage 1's, the enemies in one facing, the gunman up high, the explosion, the grenade,
  the motorcycle's recolour table) and a map's scenery under its own palette. Stage 1's conversions
  stay byte for byte (`tests/test_stage1_frozen.py`). `make stagepal STAGE=2` makes the palette dump
  they read.
- `make playerlog [LONG=1]`: RoboCop's record under scripted inputs in MAME
  (`build/mame/player/player.txt`; `tools/playerlog.py` prints it).
- Picture checks: `tools/openmsx_game.tcl` (a freshly powered machine, scripted keys, dumps where a
  tick's display has just been set) and `tools/checkframe.py`, which compares a dump with the
  conversions pixel by pixel and the VDP's palette with the colour grade in RAM (`tools/msxscreen.py`
  models the VDP, from robocop2).
- `tools/msxgrade.py`: the colour grades (robocop2's method) and a preview of them on a dump, next to
  an arcade frame.
- `make test`: the tools' unit tests.

## Documentation

- [docs/PORT_PLAN.md](docs/PORT_PLAN.md): the port's approach and milestones.
- [docs/MSX_FEASIBILITY.md](docs/MSX_FEASIBILITY.md): the study's plan, measurements and verdict.
- [docs/ARCADE_ANALYSIS.md](docs/ARCADE_ANALYSIS.md): findings about the arcade game, with verified
  facts kept apart from inferences.

## License and legal

- The port's own source code, tools and documentation in this repository are released under the
  MIT License ([LICENSE](LICENSE)), copyright 2026 Rodrigo G. M. Garcia.
- ROBOCOP is a 1988 arcade game, © Data East Corporation, licensed from Ocean Software Ltd.;
  RoboCop is TM & © 1987 Orion Pictures Corporation (as the game's title screen states). The
  original game's code, graphics, music, sounds and texts belong to their respective rights holders,
  and RoboCop is a trademark of its owners. This project is an unofficial, non-commercial fan port,
  not affiliated with or endorsed by them.
- The repository holds none of the original game's files: the tools read its data from the user's
  own copy of the arcade ROM set. Anything released from this project will be free of charge, for
  non-commercial use only.
- Rights holders who want something removed can open an issue on the project's repository: it will
  be taken down.
