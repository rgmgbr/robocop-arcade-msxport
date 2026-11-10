; msx/sound.asm: the music at the VBL (docs/SOUND_PLAN.md), run from ROM bank 3Fh mapped at 8000h:
; the Konami SCC mapper shows the SCC's registers at 9800h whenever 3Fh is written to 9000h, the
; bank's first 6 KB at 8000h-97FFh with them, so the player and the SCC share the window.
; tools/mkrom.py --snd assembles it after msx/game.asm with that build's labels and puts it in bank
; 3Fh (SND_BANK, the ROM's last of 64). msx/isr.asm's snd_isr maps it and calls snd_tick from the
; VBL, interrupts off, then maps the main program's banks back (sh_8, sh_a: map8, mapa).
;
; The tunes: tools/msxmusic.py's blob MUS (music_tab.inc: mus_tab), the arcade's YM3812 voices on the
; SCC's 5 and the PSG's 3: a header (the voices' kinds, channels, streams' and loops' offsets in
; the blob: bank MUS_BANK + offset / 8192, address A000h + offset % 8192), the waveforms (32 bytes
; each, in the header's bank), then a stream a voice: records of a duration in ticks (1-255) and a
; ctl byte (bits 0-3 the volume; bit 4 a period word follows; bit 5 a waveform's number follows),
; 0 the stream's end (on from its loop). A tick a VBL at 60 Hz (the arcade's 17.5 ms tick is
; 16.7 ms here: the rhythm exact, 5 % quicker); at 50 Hz the tune's step adds a tick to some VBLs
; (the arcade's tempo). The SCC's voices 3 and 4 share one waveform (the original SCC's): the
; tables give voice 4 voice 3's.
;
; The main program asks through mus_q (msx/ram.inc): 1-MUS_TUNES a tune from its start, MQ_FADE
; the arcade's fade (its 15 volume steps, FADE_T VBLs each, then silence), MQ_STOP silence.

        include "main_labels.inc"

        org SND_AT
j_snd_tick:  jp x_snd_tick
j_snd_init:  jp x_snd_init

SCC_WAVE:   equ 09800h          ; 32 bytes a channel (channels 0-3; 4 plays 3's)
SCC_FREQ:   equ 09880h          ; 2 bytes a channel: the period's low 8 bits, its high 4
SCC_VOL:    equ 0988Ah          ; a byte a channel (0-15)
SCC_ON:     equ 0988Fh          ; bits 0-4: the channels on
PSG_A:      equ 0A0h
PSG_W:      equ 0A1h
FADE_T:     equ 3               ; VBLs a fade step (the arcade's $C2-$DE: 15 steps in 0.7 s)

MV_PTR:     equ 0               ; a voice (MV_SIZE bytes from mus_v): word, its next record
MV_BANK:    equ 2               ;   its bank
MV_LEFT:    equ 3               ;   ticks left of the record in effect (0: none)
MV_LPTR:    equ 4               ;   word: its loop's first record
MV_LBANK:   equ 6               ;   its bank
MV_VOL:     equ 7               ;   the volume
MV_PER:     equ 8               ;   word: the period (SCC 12 bits, PSG tone 12, noise 5)
MV_WAVE:    equ 10              ;   the waveform's number (SCC)
MV_CHG:     equ 11              ;   to write: bit 0 the volume, 1 the period, 2 the waveform
MV_KIND:    equ 12              ;   0 SCC, 1 PSG tone, 2 PSG noise
MV_CH:      equ 13              ;   its channel (SCC 0-4, PSG 0-2)
MV_SIZE:    equ 16

x_snd_init:                       ; (init, before the interrupt routine) no tune, the chips silent
        ld hl,mus_q
        ld b,SNDR_END-mus_q
si_clr:
        ld (hl),0
        inc hl
        djnz si_clr
        ld a,01Fh
        ld (SCC_ON),a
snd_quiet:                      ; the SCC's and the PSG's volumes 0, the PSG's tones and noise off
        xor a
        ld hl,SCC_VOL
        ld b,5
sqv1:
        ld (hl),a
        inc hl
        djnz sqv1
        ld e,0
        ld a,8
        call psg_w
        ld a,9
        call psg_w
        ld a,10
        call psg_w
        ld e,0BFh               ; (bit 7 set, 6 clear: the joystick's port A in, port B out)
        ld a,7
psg_w:                          ; PSG register A = E
        out (PSG_A),a
        ld a,e
        out (PSG_W),a
        ret

x_snd_tick:                       ; (snd_isr, every VBL, interrupts off; bank 3Fh at 8000h) uses all
        push ix                 ; but the alternate registers; A000h left on a music bank
        push de
        ld a,(mus_q)
        or a
        call nz,mus_cmd
        ld a,(mus_on)
        or a
        jr z,stk_x
        call mus_adv
        ld a,(mus_pal)
        or a
        jr z,stk_o
        ld hl,mus_acc
        add a,(hl)
        ld (hl),a
        call c,mus_adv
stk_o:
        call mus_fd
        call mus_out
stk_x:
        ld a,14                 ; (the PSG's address left on the joysticks' register)
        out (PSG_A),a
        pop de
        pop ix
        ret

; --- a request (mus_q): A = 1-MUS_TUNES a tune from its start, MQ_FADE the fade, MQ_STOP silence
mus_cmd:
        ld hl,mus_q
        ld (hl),0
        cp MQ_FADE
        jp z,mc_fade
        jp nc,mus_stop
        dec a
        cp MUS_TUNES
        ret nc
        ld e,a
        add a,a
        add a,e
        ld e,a
        ld d,0
        ld hl,mus_tab
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld c,(hl)
        call mus_at
        ld (mus_wb),a
        ld (BANK_A000),a
        inc hl                  ; (the voices' number: 8)
        ld a,(RG9SAV)           ; the 50 Hz step (bit 1: a PAL VDP; 0 at 60 Hz)
        and 2
        jr z,mc1
        ld a,(hl)
mc1:
        ld (mus_pal),a
        inc hl
        inc hl                  ; (the waveforms' number)
        inc hl
        push hl
        ld de,8*8
        add hl,de
        ld (mus_wp),hl          ; the waveforms after the voices' 8 bytes each
        pop hl
        ld ix,mus_v
        ld b,8
        ld c,0BFh               ; the mixer: all off, port B out (built from the voices' kinds)
mc_v:
        ld a,(hl)
        ld (ix+MV_KIND),a
        inc hl
        ld e,(hl)
        ld (ix+MV_CH),e
        inc hl
        dec a
        jr z,mc_tone
        dec a
        jr nz,mc_s
        ld a,e                  ; noise on: bit 3 + channel clear
        add a,3
        jr mc_bit
mc_tone:
        ld a,e                  ; tone on: bit channel clear
mc_bit:
        push bc
        ld b,a
        inc b
        ld a,080h
mc_r:
        rlca
        djnz mc_r
        cpl
        pop bc
        and c
        ld c,a
mc_s:
        push bc
        call mc_ofs             ; the stream's start
        ld (ix+MV_BANK),a
        ld (ix+MV_PTR),e
        ld (ix+MV_PTR+1),d
        call mc_ofs             ; its loop
        ld (ix+MV_LBANK),a
        ld (ix+MV_LPTR),e
        ld (ix+MV_LPTR+1),d
        pop bc
        ld (ix+MV_LEFT),1
        xor a
        ld (ix+MV_VOL),a
        ld (ix+MV_CHG),a
        dec a
        ld (ix+MV_WAVE),a       ; (none written yet: the first one is)
        ld de,MV_SIZE
        add ix,de
        djnz mc_v
        ld a,c
        ld (psg_mix),a
        call snd_quiet
        ld e,c
        ld a,7
        call psg_w
        xor a
        ld (mus_fade),a
        ld (mus_fdt),a
        ld (mus_acc),a
        inc a
        ld (mus_on),a
        ret
mc_ofs:                         ; HL -> a 3-byte offset: A = its bank, DE = its address; HL past it
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld c,(hl)
        inc hl
        push hl
        call mus_at
        ex de,hl
        pop hl
        ret
mus_at:                         ; C:DE = an offset in the blob: A = its bank, HL = its address
        ld a,d
        and 01Fh
        or 0A0h
        ld h,a
        ld l,e
        ld a,d
        rlca
        rlca
        rlca
        and 7
        ld d,a
        ld a,c
        add a,a
        add a,a
        add a,a
        or d
        add a,MUS_BANK
        ret
mc_fade:
        ld a,(mus_on)
        or a
        ret z
        ld a,FADE_T
        ld (mus_fdt),a
        ret
mus_stop:
        xor a
        ld (mus_on),a
        ld (mus_fdt),a
        jp snd_quiet

; --- a tick: each voice's record ends, the next one read (its fields to write)
mus_adv:
        ld ix,mus_v
        ld b,8
ma1:
        ld a,(ix+MV_LEFT)
        or a
        jr z,ma2
        dec a
        ld (ix+MV_LEFT),a
        call z,mv_rec
ma2:
        ld de,MV_SIZE
        add ix,de
        djnz ma1
        ret
mv_rec:                         ; (B kept)
        push bc
        ld a,(ix+MV_BANK)
        ld (BANK_A000),a
        ld l,(ix+MV_PTR)
        ld h,(ix+MV_PTR+1)
        call rd
        or a
        jr nz,mr1
        ld a,(ix+MV_LBANK)      ; the stream's end: on from its loop
        ld (ix+MV_BANK),a
        ld (BANK_A000),a
        ld l,(ix+MV_LPTR)
        ld h,(ix+MV_LPTR+1)
        call rd
mr1:
        ld (ix+MV_LEFT),a
        call rd
        ld c,a
        and 00Fh
        cp (ix+MV_VOL)
        jr z,mr2
        ld (ix+MV_VOL),a
        set 0,(ix+MV_CHG)
mr2:
        bit 4,c
        jr z,mr3
        call rd
        ld (ix+MV_PER),a
        call rd
        ld (ix+MV_PER+1),a
        set 1,(ix+MV_CHG)
mr3:
        bit 5,c
        jr z,mr4
        call rd
        cp (ix+MV_WAVE)
        jr z,mr4
        ld (ix+MV_WAVE),a
        set 2,(ix+MV_CHG)
mr4:
        ld (ix+MV_PTR),l
        ld (ix+MV_PTR+1),h
        pop bc
        ret
rd:                             ; A = (HL), HL on (past BFFFh: A000h of the next bank)
        ld a,(hl)
        inc hl
        bit 6,h
        ret z
        ld h,0A0h
        push af
        inc (ix+MV_BANK)
        ld a,(ix+MV_BANK)
        ld (BANK_A000),a
        pop af
        ret

; --- the fade: every FADE_T VBLs a step (the volumes 1 lower), silent after 15
mus_fd:
        ld a,(mus_fdt)
        or a
        ret z
        dec a
        ld (mus_fdt),a
        ret nz
        ld a,FADE_T
        ld (mus_fdt),a
        ld hl,mus_fade
        inc (hl)
        ld a,(hl)
        cp 15
        jp nc,mus_stop
        ld ix,mus_v
        ld b,8
        ld de,MV_SIZE
mf1:
        set 0,(ix+MV_CHG)
        add ix,de
        djnz mf1
        ret

; --- the chips: each voice's changes
mus_out:
        ld ix,mus_v
        ld b,8
mout1:
        ld a,(ix+MV_CHG)
        or a
        call nz,mo_voice
        ld de,MV_SIZE
        add ix,de
        djnz mout1
        ret
mo_voice:                       ; A = its changes (B kept)
        push bc
        ld c,a
        ld (ix+MV_CHG),0
        ld e,(ix+MV_CH)
        ld d,0
        ld a,(ix+MV_KIND)
        or a
        jr nz,mo_psg
        bit 2,c                 ; the SCC
        call nz,mo_wave
        bit 1,c
        jr z,mos1
        ld hl,SCC_FREQ
        add hl,de
        add hl,de
        ld a,(ix+MV_PER)
        ld (hl),a
        inc hl
        ld a,(ix+MV_PER+1)
        ld (hl),a
mos1:
        bit 0,c
        jr z,mo_x
        ld hl,SCC_VOL
        add hl,de
        call mo_vol
        ld (hl),a
mo_x:
        pop bc
        ret
mo_vol:                         ; A = the voice's volume less the fade's steps (0 at least)
        ld a,(mus_fade)
        neg
        add a,(ix+MV_VOL)
        ret p
        xor a
        ret
mo_wave:                        ; its waveform into SCC channel E's (channel 4 plays 3's: none)
        ld a,e
        cp 4
        ret z
        push bc
        push de
        ld a,(mus_wb)
        ld (BANK_A000),a
        ld l,(ix+MV_WAVE)
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld bc,(mus_wp)
        add hl,bc
        ex de,hl                ; DE = the waveform, L = the channel
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld bc,SCC_WAVE
        add hl,bc
        ex de,hl
        ld bc,32
        ldir
        pop de
        pop bc
        ret
mo_psg:                         ; the PSG: E = its channel; A = 1 a tone, 2 the noise
        dec a
        jr nz,mop_n
        bit 1,c
        jr z,mop_v
        ld a,e
        add a,a
        out (PSG_A),a
        ld a,(ix+MV_PER)
        out (PSG_W),a
        ld a,e
        add a,a
        inc a
        out (PSG_A),a
        ld a,(ix+MV_PER+1)
        out (PSG_W),a
        jr mop_v
mop_n:
        bit 1,c
        jr z,mop_v
        ld a,6
        out (PSG_A),a
        ld a,(ix+MV_PER)
        out (PSG_W),a
mop_v:
        bit 0,c
        jr z,mo_x
        ld a,e
        add a,8
        out (PSG_A),a
        call mo_vol
        out (PSG_W),a
        jr mo_x

        include "music_tab.inc"  ; (mus_tab: here, after the code; before the org it came first)

SND_END:
        if SND_END > 09800h
        error "msx/sound.asm: over 97FFh (the SCC's registers from 9800h)"
        endif
