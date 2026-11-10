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

1. The capture: done (above). Each command alone: `make sound` (tools/mamesound.lua; the driver's
   findings in docs/ARCADE_ANALYSIS.md, "The sound driver").
2. The music (done 2026-11-09, test36): tools/msxmusic.py converts each tune's YM3812 voices, tick
   for tick (the capture's own ticks), into 8 streams; msx/sound.asm plays them at the VBL.
3. The sound effects: next (below).

## The music on the MSX (2026-11-09)

- **The voices.** Of the arcade's 9, the SCC's 5 and the PSG's 3 (tools/msxmusic.py `TUNES`):
  - stage 1 ($33): the melody, the bass, the counter-line and the two chord voices on the SCC; the
    drums (a feedback-7 noise) as the PSG's noise on A, the bass's attack double on B, the melody's
    echo on C; its counter-line's echo left out;
  - ED-209 ($38): the bass ostinato and the four-part brass chord on the SCC (the chord's two lower
    parts share the SCC's fourth waveform, as the original SCC's channels 4 and 5 must); the snare
    as noise on A, the kick on B, the bass's echo on C; the bass's held twin left out.
- **Pitch and level** from the registers: the F-number and block; the carrier's total level and its
  envelope (the YM3812's rates at 3 MHz, simulated a tick at a time; checked against patches written
  straight to MAME's chip) as the SCC's 16 linear volumes or the PSG's 3-dB steps; a gain a voice
  (`calibrate`: each arcade voice alone against the MSX's, toward their median).
- **Timbre:** an SCC waveform a patch, its 2-operator output simulated at the chip's own sample rate
  (the feedback acts per sample) at its notes' median pitch and the modulator's level 3 ticks into a
  note, kept to harmonics 1-15 (32 samples). Feedback-7 patches lose their buzz above harmonic 15.
- **Tempo:** a tick a VBL at 60 Hz: the arcade's tick is 17.5 ms (its tempo $10FF on the timer IRQ),
  so the rhythm is exact and the tunes 5 % quicker; at 50 Hz the header's step adds ticks (the
  arcade's tempo). Stage 1 loops after its 1402-tick intro (2496 ticks), ED-209's after 6 (624).
- **The player:** msx/sound.asm in ROM bank 3Fh at 8000h (the Konami SCC mapper shows the SCC's
  registers at 9800h with it), called from the VBL (msx/isr.asm snd_isr, both CPUs); the tunes in
  blob MUS (3 banks). Every bank switch of the main program goes through map8/mapa (shadows sh_8,
  sh_a), so the VBL maps its own banks and restores them. The joystick is read from the PSG with
  interrupts off (msx/input.asm), since the VBL now writes the PSG.
- **Requests** (mus_q): stage 1's tune at the start; the fade when the camera reaches ED-209
  (task_01's $C2-$DE); ED-209's tune at its fight; silence at the clear ($C0 and $01).
- **Checked:** the 8 channels recorded per channel in openMSX against the streams (92-100 % of the
  ticks agree over 45 s, the rest the threshold's); the mix (openMSX, null sound driver) against
  MAME's by octave bands: within 2 dB up to 1-2 kHz, the MSX 3-5 dB brighter above 4 kHz.
- Not yet: the stage clear's jingle ($3B), other stages' tunes, MSX-MUSIC for the voices left out.

## The sound effects (next)

- The YM2203's SSG: its writes to the PSG directly, the period x 1.193 (its prescaler 1/2 at 1.5
  MHz); its FM voices: an SCC voice or the PSG; the OKI's samples ($3E-$4F): to be decided (the PSG
  as PCM like robocop2's speech, or the turbo R's PCM).
