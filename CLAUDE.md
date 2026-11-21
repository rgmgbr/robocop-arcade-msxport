# Project rules (ROBOCOP arcade → MSX2/MSX2+/turbo R port)

The shared rules are in the workspace's CLAUDE.md (`msxports/CLAUDE.md`): preservation, credit,
non-commercial, tools, target, conventions, working method. This file adds what is specific to this
game.

## Phase
- Feasibility study, opened and done 2026-11-06. Verdict: feasible as a capped port in robocop2's
  manner (`docs/MSX_FEASIBILITY.md`, "Verdict"). Findings about the original:
  `docs/ARCADE_ANALYSIS.md`.
- Port rules from the study's decisions:
  - no coins;
  - SCREEN 5;
  - the number of thugs at once is one easily changed parameter (1 to start; 1-4 testable during
    play);
  - extra damage to RoboCop compensates it, also easy to change;
  - no parallax: the two tile layers are joined into one picture (2026-11-06).
- The port started 2026-11-06: plan and milestones in `docs/PORT_PLAN.md`.
  - A lean engine of its own with robocop2's techniques and lessons. robocop2's modules are too
    entangled to lift; self-contained parts come over when needed.
  - Work files go to build/conv and build/rom. build/msx (iCloud-synced) holds only the files sent
    to the user.
- GitHub: rgmgbr/robocop-arcade-msxport, private (the user's decision, 2026-11-06). Making it
  public is the user's call.
  - Commit and push each finished step.
  - The remote is HTTPS: SSH is not set up for rgmgbr here.
  - This repository is separate from robocop2's: never mix them.

## The original
- ROBOCOP, © 1988 Data East Corporation, licensed from Ocean Software Ltd.; RoboCop TM & © 1987
  Orion Pictures Corporation (its title screen). MAME 0.289 driver `dataeast/dec0.cpp`, set
  `robocop`, "Robocop (World, revision 4)".
- The user's set lives in `arcade/robocop.zip` (git-ignored). `make set SRC=<zip>` rebuilds an old
  (1996) dump in MAME 0.289's layout, and `make verify` checks it. Never commit the set or anything
  extracted from it.

## Mandatory tools
- The arcade's code: REA MCP with the Ghidra provider, raw-binary mode.
  - Main CPU: MC68000 (`68000:BE:32:default`), the four program ROMs interleaved.
  - Sound CPU (Rockwell R65C02) and protection CPU (HuC6280): REA cannot decode them. REA 6.7.0's
    6502 is NMOS only, the program uses 65C02 and Rockwell instructions, and Ghidra has no HuC6280.
    Their listings come from MAME's own disassemblers through its debugger (`make dasm`; decided
    2026-11-06, docs/ARCADE_ANALYSIS.md "Tools for the code").
- The original's run time (the picture, its RAM and video state, measurements): MAME from Homebrew
  core (`brew install homebrew/core/mame`, 0.289), headless through the Makefile and `tools/*.lua`.
  It never replaces REA on code questions.
- The MSX side: MSX-AI MCP with headless openMSX (`msx_local_*`).

## MAME gotchas
- Headless on macOS needs `SDL_VIDEO_DRIVER=dummy SDL_AUDIO_DRIVER=dummy` and the input providers
  set to `none` (Makefile `MAMEENV`, `MAMEHEADLESS`). Without them MAME showed up on the user's
  desktop. Every run carries `-seconds_to_run` as a cap.
- Keep a Lua notifier subscription in a global. Held by a local, it is garbage-collected and the
  callback silently stops: the first capture never ended (100 % CPU until killed).
- When `-seconds_to_run` expires, MAME saves a snapshot of its own.

## MSX-side gotchas
- `msx_local_screenshot` decodes VRAM itself and does not model sprite mode 2's CC (OR) colours.
  To check sprite pictures, dump VRAM, the VDP registers and the palette from openMSX and render
  them with robocop2's `tools/msxscreen.py`, which follows openMSX's sprite logic (stage 4,
  docs/MSX_FEASIBILITY.md).

## Deadlines
- Every wait has a deadline (the user's order, 2026-11-21). An agent had sat idle for a day, waiting
  on a gate list that had never started. The rules:
  - gate queues are waited for only with `tools/gate/gqwait.py` (tools/gate/README.md);
  - shell waits carry a cap;
  - the main thread runs `tools/agentwatch.py` in the background beside each agent, on the agent's
    transcript, its clone and its gate folder. Thirty minutes with no change wakes the main thread,
    which stops an idle agent and its openMSX.

## Conventions
- Names and comments: `analysis/*.sym` → `analysis/ghidra_seeds.tsv`. REA_GHIDRA_SEED_FILE points
  at it while this is the current game.
- Findings ledger: `docs/ARCADE_ANALYSIS.md` (verified facts apart from inferences).
