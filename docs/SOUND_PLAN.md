# The music and the sound effects: the plan (2026-11-09)

The user's order (2026-11-09, after test32): the music and the sound effects next.

## The arcade's sound (verified)

- The sound board: a Rockwell R65C02 at 1.5 MHz driving a YM2203 (OPN: 3 FM voices and 3 SSG
  voices, the SSG being the MSX's PSG), a YM3812 (OPL2: 9 FM voices) and an OKI MSM6295 (ADPCM
  samples). The 68000 sends one-byte commands through a latch (docs/ARCADE_ANALYSIS.md, "Sound").
- The capture (`make playerlog OBJS=1 LOW=1 SOUND=1`, tools/mameplayer.lua with MAMEPLAYER_SOUND=1:
  every write of the sound CPU to its chips and every command, with MAME's emulated time, into
  build/mame/player/sound.txt; the scripted walk through stage 1 to ED-209's end, 124 s):
  - 548 commands: the stage tunes $30-$35 (`stage_music_table` $3BF0), ED-209's $38, the fades $C0-$DE
    (task_01's music fade before ED-209), and the effects: $07 his shot (177 times), $3F and $48 the
    thugs' cries, $25 an explosion, $16 the bike's jump, $40 its turn, $0D a pickup, $3E his death,
    and others ($01 the reset, $03-$06, $08-$10, $18, $1D, $20, $28, $2A, $3B, $43-$4F).
  - The music plays on the OPL2 (all 9 voices key on), the OPN's FM voice 0 (its voices 1-2 less),
    the SSG's voice 0 (and voice 1 seldom); the OKI plays 289 samples.

## The approach

- Convert the chips' register stream, not the driver's data: for each command (a tune or an
  effect), the writes that follow become per-voice events (key on and off, pitch, level, the
  patch), at the arcade's timing. No 6502 driver to port; the notes, rhythm and levels are the
  arcade's by construction.
- The MSX side has what the required cartridge guarantees: the PSG (3 voices, the SSG's own
  design) and the SCC (5 wavetable voices); 8 voices for the arcade's up to 15 plus samples. The
  choices (which voices, which waveforms for the OPL2's patches, the samples' stand-ins) come with
  previews for the user to judge by ear (robocop2's lesson: judge synth sounds by pitch and by ear).
- Optional later: MSX-MUSIC (OPLL) when present, the turbo R's PCM for the OKI's samples.

## Steps

1. The capture: done (above).
2. tools/sndsplit.py: the stream split by command; per voice, its notes (OPL2 F-number and block to
   Hz, key on and off, total level; OPN likewise; SSG tone, noise, volume); a report of each tune's
   and effect's voices, ranges and lengths.
3. The voice choice per tune (by activity and register) and the SCC waveforms from the OPL2 patches;
   WAV previews of the MSX rendering beside the arcade's (MAME's -wavwrite) for the user.
4. The MSX player: driven by the interrupt (the arcade's timing scaled to 60/50 Hz), SCC and PSG
   writes, effects taking a voice from the music for their length; in the far bank or RAM.
5. The commands hooked where the arcade sends them (the port's existing sound points: tunes at the
   stage's start and ED-209's arrival, the fade, the effects).
