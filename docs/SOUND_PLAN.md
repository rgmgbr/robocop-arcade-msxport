# The music and the sound effects: the plan (2026-11-09)

The user's order (2026-11-09, after test32): the music and the sound effects next.

## The arcade's sound (verified)

- The sound board: a Rockwell R65C02 at 1.5 MHz driving a YM2203 (OPN: 3 FM voices and 3 SSG
  voices, the SSG being the MSX's PSG), a YM3812 (OPL2: 9 FM voices) and an OKI MSM6295 (ADPCM
  samples). The 68000 sends one-byte commands through a latch (docs/ARCADE_ANALYSIS.md, "Sound").
- The capture (`make playerlog OBJS=1 LOW=1 SOUND=1`, tools/mameplayer.lua with MAMEPLAYER_SOUND=1:
  every write of the sound CPU to its chips and every command, with MAME's emulated time, into
  build/mame/player/sound.txt; the scripted walk through stage 1 to ED-209's end, 124 s):
  - 548 commands: the stage tunes (by map: `stage_tune_table` $3BC4, $33 for stage 1; `stage_music_table` $3BF0 was a misreading: it holds the stage clear's score codes, 2026-11-11), ED-209's $38, the fades $C0-$DE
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

- **The voices.** Of the arcade's 9, four of the SCC's 5 and the PSG's 3 (tools/msxmusic.py
  `TUNES`); the SCC's channel 2 (0-4) is the sound effects' own since test38:
  - stage 1 ($33): the melody, the bass and the two chord voices on the SCC; the drums (a
    feedback-7 noise) as the PSG's noise on A, the bass's attack double on B, the counter-line on C;
    the melody's and the counter-line's echoes left out;
  - ED-209 ($38): the bass ostinato and three parts of the four-part brass chord on the SCC (two of
    them share the SCC's fourth waveform, as the original SCC's channels 4 and 5 must), its fourth
    part on the PSG's C; the snare as noise on A, the kick on B; the bass's held twin and its echo
    left out.
  - test37 lent the effects SCC channels 3-4 and 2 while they played: the chords and the
    counter-line came and went with every shot (the user: "o volume de alguns instrumentos ...
    ficou fora do original").

- **Pitch and level** from the registers: the F-number and block; the carrier's total level and its
  envelope (the YM3812's rates at 3 MHz, simulated a tick at a time; checked against patches written
  straight to MAME's chip) as the SCC's 16 linear volumes or the PSG's 3-dB steps, silent under
  20 Hz (a key-off's release: see test39), a PSG tone at the note's octave nearest its carrier; a gain a voice
  (`calibrate`: each arcade voice alone against the MSX's, toward their median). The PSG's voices
  then 4 steps down (`PSG_SHIFT`, -12 dB, a sound never below volume 1): the music's 9 dB under the
  effects (below) and 3.67 dB that `render()` had wrong: openMSX's PSG square at volume 15 is
  1.93 dB over an SCC square (+-127) at 15 (measured 2026-11-10, Gradiente Expert), `render()` had
  it 1.74 dB under, so test36-37 played the PSG's voices 3.67 dB louder than calibrated.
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
- **test38** (2026-11-10): a tune's start wrote the PSG's mixer (R7) from C after `snd_quiet`, which
  uses BC since test37: R7 got 20h (tone A on under the drums' noise, noise B on over the kick, and
  port B an input; openMSX and most MSX engines ignore the port bits) instead of the tune's B1h; it
  is written from `psg_mix` now. Recorded per channel (stage 1, 6-48 s) against test36: the SCC's
  voices -9.0 dB, the PSG's -12.0 dB, the same with the effects playing; the octave bands against
  MAME's music (62 Hz-16 kHz, each mix to its median) 1.68 dB RMS apart (test36 2.56, test37 3.41).
- **test39** (2026-11-10; the user: an instrument in stage 1's theme distorts it, out of tune, louder
  in test38):
  - the arcade's driver keys a note off by writing 0 to its B0 register, the block and the
    F-number's top with it, so the release sounds at 0.2-18 Hz (none heard). test36-38 played those
    releases at the SCC's and the PSG's lowest, 27.3 Hz: a buzz after the notes (stage 1's PSG B
    518 ticks, its melody 214; ED-209's bass 312 of its 573). A voice under 20 Hz is silent now
    (tools/msxmusic.py SUB_HZ);
  - a PSG tone played its carrier's multiple: stage 1's bass attack (opl8: carrier x5 over a
    modulator x0.5, the note's pitch the bass's) sounded a major third over each bass note. The
    PSG now plays the note's octave nearest its carrier (x4). test38's mixer fix had uncovered it
    (test37's noise on B masked it);
  - every voice of both tunes within 16 cents of its arcade pitch (the SCC's step at the melody's
    top); recorded in openMSX: PSG B's strongest 523, 699 and 932 Hz (test38: 29-35 Hz), the
    melody's energy under 35 Hz 0 % (1.35 %); the bands 1.62 dB RMS from MAME's (without the bass
    attack 1.64).
- Not yet: the stage clear's jingle ($3B), other stages' tunes, MSX-MUSIC for the voices left out.

## The sound effects and voices (2026-11-10, test37)

- **The choice.** The arcade's effects come from the YM2203 (FM voices, often in its 3-slot mode:
  metallic hits and explosions no SCC waveform can make, and the SSG) and its voices from the OKI
  (cries, ED-209's words). The user (2026-11-10): voices "nítidas", decided by me. Every command is
  played as 8-bit PCM of the arcade's own sound: each recorded alone by MAME (`make sfx`:
  tools/mamesound.lua, $05-$30, $3B and $3E-$4F, 4 s each), cut at its start and at 40 dB under its
  peak, resampled to 7849.9 Hz and stored with all 8 bits (tools/msxsfx.py: blob from bank 64, 51
  banks; the ROM is 1 MiB). Its level is the SCC volume (sfx_tab), from MAME's: the loudest voice at
  15.
- **The player** (msx/sound.asm, bank 3Fh). One slot, on SCC channel 2 (0-4), the effects' own:
  the music never plays there (test37 had two slots on channels taken from the music while they
  played; test38 gave them up for the music's sake). The channel's
  32-byte waveform is a ring played at period 455 (a sample every 456 clocks: two display lines):
  the effect's start restarts it at position 0 (bit 5 of the deformation register: a frequency
  write restarts the channel; the real SCC's, openMSX's), and refills at fixed lines write the
  samples due by the next one, 5 ahead of the read point: the VBL, line interrupts at
  0, 50, 100, 150 (the R#19 of PCM_ISR, a routine of its own in RAM), and the split's (its refill
  near line 202). The music runs with interrupts on, so the line interrupts come through it (its
  banks in the shadows meanwhile). At 50 Hz (313 lines; no line can be aimed at between 254 and
  the next frame's 0) a sample every 3 lines, two of every three: the VBL, 250, 0, 66, 132, the
  split.
- **The requests.** The game calls `sfx` (msx/isr.asm: a ring of 8 commands) where the arcade
  sends each command (docs/ARCADE_ANALYSIS.md, "The sound requests"); the VBL reads them after its
  refill, and an effect starts at the next line interrupt. A command on one of the YM2203 voices the
  playing effect uses replaces it (the arcade's driver does); else it takes the slot when free or
  when its priority is not under the playing one's (the stage clear's voice $4C and jingle 3, voices 2, effects 1,
  his shots 1 since test38, the enemies' bullets 0). The stop commands ($1D, $2A...) silence the slot on their FM voice;
  $01 all.
- **The balance.** MAME's arcade mix has the effects some 15 dB over the music (stage 1's walk:
  music RMS 760, effects 4300). The music is 9 dB lower than test36's (tools/msxmusic.py MUSIC_DB:
  the SCC's waveforms at 45 instead of 127), the effects' loudest at the SCC's full. Measured
  2026-11-10 (openMSX's mix against MAME's: each effect's loudest 50 ms over the music's RMS): every
  effect is still 17.7 dB under its arcade balance (his shot $07: -1 dB against +17.5): one SCC
  channel at full is an effect's ceiling, and the music cannot go 18 dB lower without losing its
  resolution (the SCC's waveforms at +-16, the PSG's envelopes on their floor). test38, at the
  user's word: his shots by weapon ($07, $18, $09, $0A; weapon 3's in row $04, since $0A is also
  the enemies' projectiles') at volume 15, weapon 0's also soft-clipped (tanh, drive 2: +2.3 dB):
  $07 +10 dB over the music, weapons 1-3 within 1 dB of the arcade's balance; the stage-clear
  jingle $3B, the YM3812's music, at the music's level (17.7 dB up: volume 15; -2.3 dB against the
  stage's music, the arcade's -1.6), whole (5.7 s: test37 cut it at 4 s) and above every effect, as the clear's voice $4C (a thug's
  cry cut it: the port's thugs still come after ED-209 leaves).
- **Checked** (openMSX, the shooting walk to the stage's clear, channel 2 recorded alone, every
  effect's start logged): the SCC's output equals the PCM sample for sample (its 8 bits x volume >> 4)
  but for the first 6 samples of each effect: test38 (its ROM, 822d8144) on the Expert (MSX2) 210
  effects of 21 commands, 521661 samples, the stage clear's voice and jingle whole among them; at
  50 Hz (the Expert's VDP set to PAL) 213, 335554; on the FS-A1GT's R800 268, 544059: none differs.
  The pictures: 43 dumps each on the Expert, the HB-F1XDJ and the FS-A1GT, 129 exact.
- **The cost**: on the Z80 the effects take some 13 % of the CPU while they play (the shooting
  walk's ticks from 10 to 90 s: test38 1068, test37 with two slots 1014, test36 1217); the R800
  keeps 29-30 ticks a second.
- **test40** (2026-11-10):
  - the MSX Pico+ (the user's SX-2: the game does not start; the Hotbit: sound and picture
    glitches). While 3Fh is at 9000h (the SCC on) the Pico+ answers B800h-BFFFh with the SCC's
    registers too (robocop2's docs/PICO_CACHE.md 3.5, its rule: data read then stays below
    B800h). The tunes (test36 on) and the effects (test37 on) read their data up to BFFFh with the
    SCC on: on the Pico+ the music player read the SCC's bytes as its streams from the stage's
    tune on. Both now use only A000h-B7FFh of each bank (tools/msxmusic.py PAGE, tools/msxsfx.py
    PAGE: BANK_NEW 6080, the players' bank steps at B7C0h and B800h). An openMSX watch on such
    reads (read_mem B800h-BFFFh while romblocks shows 3Fh at 9000h): test39 22347 in 30 s,
    test40 none in its whole walk. To keep 1 MiB the blob holds the 31 sounds stage 1 asks for
    (tools/msxsfx.py STAGE_CMDS, 30 s in 40 banks); the other stages' come back with them;
  - the ED-209 fight's glitch (RoboCop and the enemies gone, the scenery broken, a frame or many):
    test38's single slot left pcm_sync testing ps_slot's flags after `ld a,(pcm_s+PS_ON)` (test37's
    `or (hl)` had set them): an effect ending at the split's refill left R#19 on line 0 with the
    split's routine in ISR_RAM, so the split's writes came at the top of every frame till the next
    effect. An `or a` fixes it; a log of the interrupts (isr_vbl, the split's FH path, PCM_ISR's)
    found 83 such frames in 50 s of test39's fight, none in 5907 frames of test40;
  - the Pico+'s page cache (robocop2's model, a replay of the walk's bank selects): 75 banks in
    play, 59 pages loaded in 94 s (test36: 45 banks, 28), one within the 4 lines before the
    split.
- Not yet: the other stages' calls; the bike's engine and other sounds of objects not ported.
- **test59** (2026-11-11):
  - the attract's tune $31 (the MSX's tune 5: tools/msxmusic.py; build/mame/tune31 for 100 s,
    tune31v each YM3812 voice alone): SCC opl0 (the ostinato), opl3, opl1 and opl5 (the pads, one
    waveform); PSG opl2, opl7 (test59 also the YM2203's FM 1 as noise: a hiss the user disliked,
    left out in test60; `calibrate` passes over voices without a masked run); echoes opl4 and opl6 and opl1's double opl8 left out; gains toward
    the median, then +3 dB (openMSX's recording 3.5 dB under MAME's mix); pitch classes 0.955;
  - the attract's effects $2E, $41, $2F, $24, $46 join the set (tools/msxsfx.py ATTRACT_CMDS: 36
    sounds, 39.8 s, 52 banks): the ROM is 2 MiB;
  - the front plays effects (msx/sound.asm pcm_front, x_pcm_front): its own routine takes the line
    interrupts, R#23 0 (pcm_schf: lines 2, 50, 100, 150, 198; pcm_schfp at 50 Hz: 250, 2, 66, 132,
    198), ISR_RAM never patched (pcm_fr, the second slot's last byte: the motorcycle's BKT holds
    its first 13; the flag at its first byte broke the game's line interrupts, the PCM at a quarter
    of its rate);
  - the one slot: two sounds the arcade plays together wait (the shutter's $30 after the jingle,
    PRIME DIRECTIVES' $2F after the voice $41); the film's second shot $07 is cut by $24 after 8
    frames, as before (the newer plays).
- **His punch's pairs** (2026-11-14; the user, playing the arcade: his punch on the enemies was not
  heard):
  - the arcade sends the punch's $3F (obj_step4) and the cry of the thug it kills ($48 from
    obj_damage, or from obj_step6's first step for a $01: $48 on the street, $49 off it) in one
    frame, 70-660 us apart, and the OKI plays both: the sound CPU's stop byte before a sample is
    (~status & 0Fh) << 3 | its voice, so a voice still playing keeps playing. The port asked for both
    in one tick; the cry, of the same priority, took the one slot before $3F had started;
  - MAME records each pair as the arcade sends it (tools/mamesound.lua "3f+48/70", "3f+49/453", the
    last items of `make sfx`), converted as every other sound (tools/msxsfx.py PAIRS: 0.28 and
    0.33 s, volume 15, rows 50h and 51h, after every other sound in the blob: 53 banks);
  - pcm_req: a cry while the slot holds $3F (or a pair) asked in the same VBL batch and not started
    (state 3) plays the pair, its row the cry's + 8. Every other request takes its old path (26
    T-states more for the test). The SCC's channel recorded at the punch is the pair's PCM, -0.07 dB
    against MAME's own mix (build/archive/m2/punch/punch.md);
  - a VBL between the two requests (0.2-0.3 ms apart for the street thug, 1.0-1.7 ms for a $01:
    about 1-2 % and 6-10 % of the kills) put them in two batches, and the cry cut $3F after a frame.
    pv_hold (the main thread's decision): when a batch's last request is $3F and it waits in the slot
    (state 3), it is held one VBL (PS_HOLD), not started, the channel silent; in the next batch a cry
    makes the pair, anything else is asked against it as before, and after that batch it starts (or
    what took its place), a VBL (16.7 ms) late. A punch that does not kill plays $3F a VBL later than
    before; nothing else is held. Lab (a VBL forced between the requests, Expert and HB-F1XDJ): before,
    0 pairs in 8 splits (the cry cut $3F); after, 7 pairs of 7, each to its end;
  - left as they were: the cry before the punch, and a third sound of the same frame (map 2's walks:
    $0B, $10 or the freed hostage's $4F, one frame each in eleven runs).
