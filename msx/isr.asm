; msx/isr.asm (included by msx/game.asm): the interrupts (IM 2 from RAM): the HUD's split and the
; VBL.

isr_install:                    ; IM 2: the split's line interrupt and the VBL, both ours (the BIOS's
        ld hl,IM2_TAB           ; interrupt routine no longer runs: no H.TIMI, NEWKEY, JIFFY)
        ld de,IM2_TAB+1
        ld bc,256
        ld (hl),IM2_VEC
        ldir
        ld a,(cpu_r8)
        or a
        jr nz,isi_r8
        ld hl,isr_rom           ; the Z80's routine at ISR_RAM
        ld de,ISR_RAM
        ld bc,ISR_LEN
        ldir
        jr isi_list
isi_r8:
        ld hl,isr8_rom          ; the R800's at ISR8_AT, ISR_RAM a jump to it
        ld de,ISR8_AT
        ld bc,ISR8_LEN
        ldir
        ld a,0C3h
        ld (ISR_RAM),a
        ld hl,ISR8_AT
        ld (ISR_RAM+1),hl
isi_list:
        ld hl,ISR_RAM           ; (the split's routine's first bytes: msx/sound.asm puts them back when
        ld de,isr_head          ; the line interrupt is the split's again)
        ld bc,3
        ldir
        ld a,(is9958)           ; the split's writes: the strip's scroll and mask, R#16 = 8, then the
        or a                    ; HUD's colours 8-15 (tools/msxhud.py)
        ld hl,split_38
        jr z,isi1
        ld hl,split_58
isi1:
        ld de,split_list
        ld bc,8
        ldir
        ld hl,hud_pal
        ld bc,16
        ldir
        di
        ld a,IM2_TAB/256
        ld i,a
        im 2
        ld a,(cpu_r8)
        or a
        ld a,SPLIT_R19Z
        jr z,isi2
        ld a,SPLIT_R19E
isi2:
        out (VDP_CTRL),a
        ld a,080h+19
        out (VDP_CTRL),a        ; R#19: FH at the end of display line 197 (the R800's: 195)
        ld a,016h
        out (VDP_CTRL),a
        ld a,080h+0
        out (VDP_CTRL),a        ; R#0: G4, IE1 (the line interrupt)
        ei
        ret
split_38:                       ; V9938: R#18 0 (three times, the V9958's list being longer), R#16 = 8
        db 0,080h+18, 0,080h+18, 0,080h+18, 8,080h+16
split_58:                       ; V9958: R#26 0, R#27 0 (page 0 from x 0), R#25 SP2 without MSK, R#16 = 8
        db 0,080h+26, 0,080h+27, 1,080h+25, 8,080h+16

; The interrupt routine, run from ISR_RAM (relative jumps only; calls into the fixed code banks).
; The split, robocop2's way on the user's MSX2 Hotbit (a real V9938 with the MSX Pico+; test44 showed
; a line flashing above the HUD while the scenery scrolled, and strokes in the scenery): FH at the
; end of display line 197 (R#19 SPLIT_R19Z against the line + R#23); SPLIT_GAP turns before any VDP
; write (that Hotbit lost writes made right after the read of S#1 that acknowledged FH, robocop2's
; SP_GAP); then the display off, written mid-line 199 (R#1 is taken near a line's start: blueMSX
; 186, openMSX 230, the ESE-VDP 344 VDP cycles after the line before's match), so that lines 200 on
; are blank; the sprites off, the strip's scroll (V9938 R#18; V9958 R#26, R#27 and no border mask)
; and its colours 8-15, all inside the blank; the display on again for line 202 or 203 (the strip's
; black lines 200-202, the glyphs from 203). Measured in openMSX (the Expert, VDP cycles after FH:
; line 199's R#1 latch at 1598, line 200's 2966, line 202's 5702, line 203's 7070): the display off
; 2238-2760, the sprites off 2478-3000, the colours done 5232-5754, the display on 5472-5994. The
; main program keeps interrupts off only around port 99h sequences (vdp_cmd_go's 15 indirect writes
; run with them on). The interrupt is taken, never polled: a real V9938 loses FH to some polls of S#1
; (robocop2, 2026-10-24).
isr_rom:
        push af
        ld a,1
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a        ; R#15 = 1
        in a,(VDP_CTRL)         ; S#1 (the read acknowledges FH)
        rrca
        jr nc,is_nofh
        push bc
        push hl
        ld b,SPLIT_GAP          ; (no VDP write right after the read that acknowledged FH)
is_gap:
        djnz is_gap
        ld a,022h
        out (VDP_CTRL),a
        ld a,080h+1
        out (VDP_CTRL),a        ; R#1: display off from line 200 (written mid-line 199)
        ld a,00Ah
        out (VDP_CTRL),a
        ld a,080h+8
        out (VDP_CTRL),a        ; R#8: sprites off
        ld hl,split_list
        ld c,VDP_CTRL
        outi
        outi
        outi
        outi
        outi
        outi
        outi
        outi
        ld c,VDP_PAL
        outi
        outi
        outi
        outi
        outi
        outi
        outi
        outi
        outi
        outi
        outi
        outi
        outi
        outi
        outi
        outi
        ld a,062h
        out (VDP_CTRL),a
        ld a,080h+1
        out (VDP_CTRL),a        ; R#1: display on (the blank lines 200-201 or 202, the strip's black)
        call pcm_split_go       ; (the effects' refill, R#19 for their next line)
        jr is_s0
is_nofh:
        push bc
        push hl
is_s0:
        xor a
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a        ; R#15 = 0
        in a,(VDP_CTRL)         ; S#0 (acknowledges VBLANK)
        rlca
        call c,isr_vbl
        pop hl
        pop bc
        pop af
        ei
        reti
ISR_LEN:   equ $-isr_rom

isr_vbl:                        ; the VBL (interrupts off): the effects' refill first, then the play
        call pcm_vbl_go         ; field's registers and colours back for the next frame (the split
        push de                 ; set the strip's), a tick's display
        ld hl,vbl_count         ; when one waits, the HUD's clock
        inc (hl)
        ld a,(show_pending)
        or a
        jr z,iv_regs
        ld a,(nx_a)
        ld (cur_a),a
        ld a,(nx_b)
        ld (cur_b),a
        ld a,(nx_r5)
        out (VDP_CTRL),a
        ld a,080h+5
        out (VDP_CTRL),a
        ld a,(nx_r6)
        out (VDP_CTRL),a
        ld a,080h+6
        out (VDP_CTRL),a
        ld a,(pal_pending)      ; a new colour grade (a test build's keys 1-3) shows with this display
        or a
        jr z,iv_regs
        xor a
        ld (pal_pending),a
        out (VDP_CTRL),a        ; R#16 = 0: the palette from colour 0
        ld a,080h+16
        out (VDP_CTRL),a
        call pal_of
        ld bc,02000h+VDP_PAL
        otir
iv_regs:
        ld a,(is9958)
        or a
        jr z,iv38
        ld a,(cur_a)
        out (VDP_CTRL),a
        ld a,080h+26
        out (VDP_CTRL),a
        ld a,(cur_b)
        out (VDP_CTRL),a
        ld a,080h+27
        out (VDP_CTRL),a
        ld a,3
        out (VDP_CTRL),a
        ld a,080h+25
        out (VDP_CTRL),a        ; SP2 + MSK
        jr iv_spr
iv38:
        ld a,(cur_a)
        out (VDP_CTRL),a
        ld a,080h+2
        out (VDP_CTRL),a        ; R#2: the page
        ld a,(cur_b)
        out (VDP_CTRL),a
        ld a,080h+18
        out (VDP_CTRL),a
iv_spr:
        ld a,008h
        out (VDP_CTRL),a
        ld a,080h+8
        out (VDP_CTRL),a        ; sprites on
        ld a,8
        out (VDP_CTRL),a
        ld a,080h+16
        out (VDP_CTRL),a        ; R#16 = 8: the stage's colours 8-15 back
        call pal_of
        push hl
        ld de,16
        add hl,de
        ld bc,01000h+VDP_PAL
        otir
        pop hl
        ld a,(cpu_r8)           ; the R800: colours 0-7 again too, the palette's pointer left at 8 for
        or a                    ; the split (isr8_rom, which then writes no R#16)
        jr z,iv_shpal
        ld b,16
        otir
iv_shpal:
        ld a,(show_pending)
        or a
        jr z,iv_clock
vh_applied:                     ; (the checks' breakpoint: a tick's display is now set, RAM matches it)
        xor a
        ld (show_pending),a
        ld (flip_wait),a
iv_clock:
        call hud_clock
        pop de
snd_isr:                        ; the music (msx/sound.asm in bank SND_BANK at 8000h, the SCC's
        ld hl,(sh_8)            ; registers at 9800h with it), then the main program's banks back.
        push hl                 ; It runs with interrupts on (up to 90 lines at a tune's notes): the
        ld a,SND_BANK           ; effects' line interrupts come through, and map back the shadows,
        ld (sh_8),a             ; the music's own meanwhile (msx/sound.asm map_sa); the main
        ld (BANK_8000),a        ; program's on the stack
        ei
        call snd_tick
        di
        pop hl
        ld (sh_8),hl
        ld a,h
        ld (BANK_A000),a
        ld a,l
        ld (BANK_8000),a
        ret

pcm_vbl_go:                     ; (isr_vbl) the effects' requests and the VBL's refill (msx/sound.asm)
        ld a,SND_BANK
        ld (BANK_8000),a
        call pcm_vbl
        jr pcm_back
pcm_split_go:                   ; (after the split's writes, both CPUs) their refill, R#19 for the next
        ld a,SND_BANK
        ld (BANK_8000),a
        call pcm_split
pcm_back:
        ld a,(sh_a)
        ld (BANK_A000),a
        ld a,(sh_8)
        ld (BANK_8000),a
        ret


en_sfx:                         ; A = an event of the working slot's enemy: its sound (msx/sound.asm)
        ld hl,en_snd
snd_far:                        ; HL = an entry of msx/sound.asm, A its argument: run with bank 3Fh at
        ex af,af'               ; 8000h (map8), the main program's bank back after (AF' not kept)
        ld a,(sh_8)
        push af
        ld a,SND_BANK
        call map8
        ex af,af'
        call jp_hl
        pop af
        jp map8
jp_hl:
        jp (hl)

sfx:                            ; A = an arcade sound command (msx/sound.asm's sfx_tab): queued for the
        push af                 ; VBL (a full ring drops it); all registers kept
        push bc
        push hl
        ld c,a
        ld a,(sfx_qt)
        ld l,a
        inc a
        and 7
        ld b,a
        ld a,(sfx_qh)
        cp b
        jr z,sfx_x
        ld h,0
        push de
        ld de,sfx_qb
        add hl,de
        pop de
        ld (hl),c
        ld a,b
        ld (sfx_qt),a           ; (after its byte: the VBL reads only what is written)
sfx_x:
        pop hl
        pop bc
        pop af
        ret

pump:                           ; (in the tick's long loops) the motorcycle's job (msx/bikevdp.asm): its
        push af                 ; next command when the VDP is idle and no column is being drawn, every
        push bc                 ; register but IX and the caller's banks kept. The feeder runs between the
        ld a,(ED_PH+6)          ; tick's stages only: the VDP waited for it up to 17 ms at a time (test42).
        cp 48                   ; Its steps issue VDP commands only (no VRAM address changed): safe within
        jr c,pmp_x              ; a stream of VRAM writes
        ld a,(cj_row)
        cp CJ_END
        jr c,pmp_x
        call vdp_busy
        rrca
        jr c,pmp_x
        push de
        push hl
        push iy
        ld hl,(sh_8)            ; (sh_8, sh_a)
        push hl
        ld a,FAR_BANK
        call mapa
        call ed_feed
        pop hl
        ld a,l
        call map8
        ld a,h
        call mapa
        pop iy
        pop hl
        pop de
pmp_x:
        pop bc
        pop af
        ret

map8:                           ; A at 8000h-9FFFh, A000h-BFFFh: every bank switch of the main program
        ld (sh_8),a             ; goes through these (the VBL's sound maps its own banks, then these
        ld (BANK_8000),a        ; back; the shadow first: an interrupt in between finds it right)
        ret
mapa:
        ld (sh_a),a
        ld (BANK_A000),a
        ret

pal_of:                         ; HL -> the shown grade's 32 palette bytes
        ld a,(grade)
        rrca
        rrca
        rrca                    ; x 32 (the grade < 8)
        ld l,a
        ld h,0
        ld de,pal_grades
        add hl,de
        ret

