; msx/turbor.asm (included by msx/game.asm): the MSX turbo R, the game on its R800.

; --- the MSX turbo R (docs/PORT_PLAN.md, "The turbo R's R800"; robocop2's docs/TURBO_R.md: H1-H20
; there are the hardware facts used here)
cpu_detect:                     ; at the start (the BIOS in page 0, its work area intact): on a turbo R
        xor a                   ; (002Dh = 3, CHGCPU at 0180h) this code goes into the internal RAM
        ld (cpu_r8),a           ; (code_to_ram), then the game runs on the R800 if a measure confirms
        ld a,(MSXVER)           ; it (some Z80 turbo kits answer CHGCPU too); the Z80 otherwise
        cp 3
        ret c
        ld a,(CHGCPU)
        cp 0C3h
        ret nz
        call code_to_ram
        ld a,081h               ; the R800, ROM mode (the BIOS from its ROM), the turbo LED on: the Z80
        call CHGCPU             ; parks inside CHGCPU, the R800 comes back here (I kept, not IM 2:
        di                      ; isr_install sets it on the CPU that runs the game)
        out (0E6h),a            ; the turbo R's timer from 0 (a count 3.911 us)
        ld b,0
cd1:
        djnz cd1                ; 256 turns: ~30 counts on an R800 from RAM, ~240 on a 3.58 MHz Z80,
        in a,(0E6h)             ; ~120 at 7.16 MHz
        cp 64
        jr nc,cd_z80
        ld a,1
        ld (cpu_r8),a
        ret
cd_z80:
        ld a,080h               ; no R800: the Z80 again, the LED off
        call CHGCPU
        di
        ret

code_to_ram:                    ; banks 0-1 (this code, 4000h-7FFFh) copied into the RAM's segment 4 and
        di                      ; shown in page 1 from now on: the R800 fetches the cartridge at ~4-5
        in a,(0A8h)             ; cycles a byte, its RAM at ~1 (H2, H4). The RAM is page 3's slot (3-0
        push af                 ; on a turbo R, expanded); the copy goes through page 2, whose
        ld b,a                  ; cartridge comes back. Nothing writes 4000h-7FFFh afterwards (the
        ld a,(0FFFFh)           ; Konami mapper's 5000h and 7000h never are: banks 0-1 stay)
        cpl
        push af                 ; (the RAM slot's secondary register as it was)
        ld c,a
        ld a,4
        out (0FEh),a            ; the RAM's page 2 on segment 4
        ld a,b
        and 0C0h
        rrca
        rrca
        ld e,a
        ld a,b
        and 0CFh
        or e
        out (0A8h),a            ; page 2: the RAM's slot
        ld a,c
        and 0C0h
        rrca
        rrca
        ld e,a
        ld a,c
        and 0CFh
        or e
        ld (0FFFFh),a           ;   its subslot
        ld hl,04000h
        ld de,08000h
        ld bc,04000h
        ldir
        pop af
        ld c,a                  ; C = the secondary register as it was
        pop af
        ld b,a                  ; B = A8h as it was
        ld a,1
        out (0FEh),a            ; (the RAM's page 2 on its own segment again)
        ld a,c
        ld (0FFFFh),a
        ld a,b
        out (0A8h),a            ; page 2: the cartridge again
        ld a,4
        out (0FDh),a            ; the RAM's page 1 on segment 4
        ld a,c
        and 0C0h
        rrca
        rrca
        rrca
        rrca
        ld e,a
        ld a,c
        and 0F3h
        or e
        ld (0FFFFh),a           ; (the RAM slot's page 1: its subslot)
        ld (SLTTBL+3),a
        ld a,b
        and 0C0h
        rrca
        rrca
        rrca
        rrca
        ld e,a
        ld a,b
        and 0F3h
        or e
        out (0A8h),a            ; page 1: the RAM copy from here on (the same bytes at the same place)
        ret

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
        ld a,00Ah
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
        ld a,SPLIT_R19E
        out (c),a
        ld a,080h+19
        out (c),a               ; R#19: the next frame's first match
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
