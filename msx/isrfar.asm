; msx/isrfar.asm (included by msx/far2.asm since test70, msx/far.asm before): the interrupt routines'
; sources, in a far bank since test46 (the fixed code's room went to msx/vdp.asm's command rules):
; x_isr_copy puts the CPU's into RAM at boot (msx/isr.asm isr_install), where it runs (no cartridge
; read between a line match and the writes timed from it).
x_isr_copy:                     ; (init, this bank at A000h) the Z80's routine at ISR_RAM, or the R800's
        ld a,(cpu_r8)           ; at ISR8_AT with ISR_RAM a jump to it
        or a
        jr nz,xic_r8
        ld hl,isr_rom
        ld de,ISR_RAM
        ld bc,ISR_LEN
        ldir
        ld a,(is9958)
        or a
        ret nz
        ld hl,ISR_RAM+is_gapx-isr_rom   ; V9938: the gap is cmd_stopg's, its copy right after the
        ld (hl),a                       ; routine (test48: the split's timed part all in RAM, no
        inc hl                          ; cartridge read, whatever wait states a cartridge adds)
        ld (hl),0CDh
        inc hl
        ld (hl),(ISR_RAM+ISR_LEN)&255
        inc hl
        ld (hl),(ISR_RAM+ISR_LEN)/256
        ld hl,cmd_stopg
        ld de,ISR_RAM+ISR_LEN
        ld bc,cmd_stop_end-cmd_stopg
        ldir
        ret
xic_r8:
        ld hl,isr8_rom
        ld de,ISR8_AT
        ld bc,ISR8_LEN
        ldir
        ld a,0C3h
        ld (ISR_RAM),a
        ld hl,ISR8_AT
        ld (ISR_RAM+1),hl
        ret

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
is_gapx:                        ; (4 bytes, the gap after that read: no VDP write right after it. On
        ld b,SPLIT_GAP          ; the V9938 x_isr_copy puts "nop / call cmd_stopg" here: a running
is_gap:                         ; command stopped before the strip's R#18 0 (msx/vdp.asm) in a constant
        djnz is_gap             ; time, its first VDP write 32 us after the read and its register byte
        ld a,022h               ; 37; robocop2 saw this Hotbit lose writes closer than 21/29)
        out (VDP_CTRL),a
        ld a,080h+1
        out (VDP_CTRL),a        ; R#1: display off from line 200 (written mid-line 199)
        ld a,02Ah
        out (VDP_CTRL),a
        ld a,080h+8
        out (VDP_CTRL),a        ; R#8: sprites off (TP kept)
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
        xor a
        ld (r18_now),a          ; (V9938: the strip's R#18 written; the V9958's stays 0)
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

; The R800's interrupt routine, run from ISR8_AT (relative jumps; its absolute calls computed for
; there). On the R800 the S1990 holds any two accesses to ports 98h-9Bh at least 62 cycles (186 VDP
; ticks) apart (H5): the split's 24 writes take 4,464 ticks, nearly all of the 4,448 from line 199's
; last pixel to line 203's first. So the split is timed from its match, whatever the main program
; was doing: FH first comes at the end of display line 195 (R#19 SPLIT_R19E); the routine sets R#19
; for line 198 and waits for that match with the interrupts on and ISR_RAM's first bytes "pop hl /
; ret" (robocop2's sp_irq), which brings it back from the match's interrupt at once. Then its own
; delays (R800 cycles from RAM, inside one 256-byte page): R#8 (sprites off) past line 199's latch
; and before line 200's, the strip's scroll past line 199's last pixel, the colours before line
; 203's first pixel (measured in openMSX: docs/PORT_PLAN.md).
isr8_rom:
        push af
        push bc
        push de
        push hl
        ld c,VDP_CTRL
        ld a,1
        out (c),a
        ld a,08Fh
        out (c),a               ; R#15 = 1
        in a,(c)                ; S#1 (the read acknowledges FH)
        rrca
        jr nc,i8_s0
        ld a,SPLIT_R19
        out (c),a
        ld a,080h+19
        out (c),a               ; R#19: the split's line, 198
        call ISR8_AT+i8_wait-isr8_rom
        push af
        ld hl,0C3h+256*(ISR8_AT&0FFh)
        ld (ISR_RAM),hl         ; ("jp ISR8_AT" again)
        pop af
        jr nc,i8_late           ; (no match: the writes at once)
        ld b,DLY8A
i8d1:
        djnz i8d1
i8_late:
        ld a,02Ah
        out (c),a
        ld a,080h+8
        out (c),a               ; R#8: sprites off (from line 200)
        ld b,DLY8B
i8d2:
        djnz i8d2
        ld hl,split_list
        outi
        outi
        outi
        outi
        outi
        outi                    ; R#26, R#27, R#25 (the list's R#16 left out: the VBL leaves the
        inc hl                  ; palette's pointer at 8 on the R800, two accesses less)
        inc hl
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
        ld c,VDP_CTRL
        in a,(c)                ; S#1: the split's match acknowledged (R#15 still 1)
        call pcm_split_go       ; R#19: the effects' next line, else the next frame's first match
        ld c,VDP_CTRL
i8_s0:
        xor a
        out (c),a
        ld a,08Fh
        out (c),a               ; R#15 = 0
        in a,(c)                ; S#0 (acknowledges VBLANK)
        rlca
        call c,isr_vbl
        pop hl
        pop de
        pop bc
        pop af
        ei
        reti
i8_wait:                        ; the interrupts on until the split's match, whose interrupt returns from
        ld hl,0C9E1h            ; here with carry (ISR_RAM "pop hl / ret" meanwhile; the interrupt
        ld (ISR_RAM),hl         ; drops this loop's address); NC after ~5 lines without it
        ld b,0
        ld e,3
        scf
        ei
i8w1:
        djnz i8w1
        dec e
        jr nz,i8w1
        di
        or a
        ret
ISR8_LEN:  equ $-isr8_rom
