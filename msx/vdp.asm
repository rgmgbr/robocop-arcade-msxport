; msx/vdp.asm (included by msx/game.asm): the display registers a tick leaves, the cartridge's page
; 2, VDP basics, the tile cache.

show_set:                       ; the tick's display: scroll registers and the sprite set just written
        ld a,(spr_set)
        xor 1
        ld (spr_set),a
        ld bc,0F73Eh            ; set 0: R#5 F7h (attributes 1FA00h), R#6 3Eh (patterns 1F000h)
        jr z,ss1
        ld bc,0D73Ch            ; set 1: R#5 D7h (1EA00h), R#6 3Ch (1E000h)
ss1:
        ld a,b
        ld (nx_r5),a
        ld a,c
        ld (nx_r6),a
        ld a,(is9958)
        or a
        jr z,ss38
        call v58_regs
        jr ss_go
ss38:
        call v38_regs
ss_go:
        ld a,b
        ld (nx_a),a
        ld a,c
        ld (nx_b),a
        ld a,1
        ld (show_pending),a
        ret

; --- the cartridge's slot in page 2 (8000h-BFFFh)
page2_rom:
        call RSLREG
        rrca
        rrca
        and 3
        ld c,a
        ld b,0
        ld hl,EXPTBL
        add hl,bc
        ld a,(hl)
        and 080h
        or c
        ld c,a
        inc hl
        inc hl
        inc hl
        inc hl
        ld a,(hl)
        and 00Ch
        or c
        ld h,080h
        jp ENASLT

; --- VDP basics
vdp_detect:
        ld a,1
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a
        in a,(VDP_CTRL)
        rrca
        and 01Fh
        ld (is9958),a
        xor a
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a
        ret

wrreg:                          ; B = value, C = register
        di
        ld a,b
        out (VDP_CTRL),a
        ld a,c
        or 080h
        out (VDP_CTRL),a
        ei
        ret

vdp_busy:                       ; A bit 0 = CE (S#2), interrupts kept short
        di
        ld a,2
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a
        in a,(VDP_CTRL)
        ld b,a
        xor a
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a
        ei
        ld a,b
        ret

vdp_wait:
        call vdp_busy
        rrca
        jr c,vdp_wait
        ret

vdp_cmd:                        ; HL -> 15 bytes for R#32-R#46, after the VDP is idle
        push hl
        call vdp_wait
        pop hl
vdp_cmd_go:                     ; the same, the caller having seen the VDP idle (interrupts off only for
        di                      ; R#17: the split's interrupt must not wait for the 15 writes)
        ld a,32
        out (VDP_CTRL),a
        ld a,080h+17
        out (VDP_CTRL),a
        ei
        ld bc,0F00h+VDP_IND
        otir
        ret

; Unrolled OUTIs (robocop2's outi32): 18 T-states a byte with the M1 wait, against OTIR's 23, still
; within the V9938's VRAM slot (robocop2 measured it with openMSX's too_fast_vram_access, none lost on
; the Expert; tools/openmsx_game.tcl rg_too_fast counts them here). C = the port, HL -> the bytes.
; outi_b: B bytes (1-132) through a jump into the chain's tail.
outi_b:                         ; (DE kept)
        push de
        push hl
        ld a,132
        sub b
        ld l,a
        ld h,0
        add hl,hl               ; 2 bytes an OUTI
        ld de,outi132
        add hl,de               ; HL = the entry
        pop de                  ; DE = the bytes
        ex de,hl
        ex (sp),hl              ; (sp) = the bytes, HL = the caller's DE
        ex de,hl                ; DE = the caller's DE, HL = the entry
        ex (sp),hl              ; HL = the bytes, (sp) = the entry
        ret                     ; into the chain; its RET goes back to the caller
outi132:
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
        outi
        outi
        outi
        outi
outi32:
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
outi16:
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
        ret

vram_at:                        ; A = A16-A14, HL = A13-A0: VRAM writes from there (interrupts off)
        out (VDP_CTRL),a
        ld a,08Eh
        out (VDP_CTRL),a
        ld a,l
        out (VDP_CTRL),a
        ld a,h
        and 03Fh
        or 040h
        out (VDP_CTRL),a
        ret

screen_init:
        ld hl,regtab
si_loop:
        ld a,(hl)
        cp 0FFh
        jr z,si_r9
        ld c,a
        inc hl
        ld b,(hl)
        inc hl
        push hl
        call wrreg
        pop hl
        jr si_loop
si_r9:
        ld a,(RG9SAV)
        or 080h                 ; 212 lines, the machine's own 50/60 Hz
        ld b,a
        ld c,9
        call wrreg
        ld bc,00010h            ; R#16 = 0: the palette from colour 0
        call wrreg
        di
        ld hl,palette
        ld bc,02000h+VDP_PAL
        otir
        ei
        ld hl,cmd_clear
        call vdp_cmd
        jp vdp_wait
regtab:
        db 1,022h               ; display off, VBL interrupt, 16x16 sprites
        db 0,006h               ; G4 = SCREEN 5
        db 2,01Fh               ; page 0
        db 5,0F7h,11,003h       ; sprite set 0: colours 1F800h, attributes 1FA00h (mode 2),
        db 6,03Eh               ;  patterns 1F000h
        db 7,000h               ; border colour 0
        db 8,008h               ; 64K-chip VRAM, sprites on
        db 18,000h
        db 23,VIEW_Y
        db 0FFh
cmd_clear:                      ; HMMV of pages 0-1 with colour 0
        db 0,0,0,0, 0,0,0,0, 0,1, 0,2, 0, 0, 0C0h
cmd_tile0:                      ; HMMM 16x16 (SX, SY, DX, DY filled in)
        db 0,0,0,0, 0,0,0,0, 16,0, 16,0, 0, 0, 0D0h

; --- the tile cache: TILE_BYTES from bank TILE_BANK on, into VRAM 10000h (page 2) on
tiles_upload:
        di
        ld a,4
        out (VDP_CTRL),a
        ld a,08Eh               ; R#14 = 4: A16-A14 of 10000h
        out (VDP_CTRL),a
        xor a
        out (VDP_CTRL),a
        ld a,040h               ; write from 10000h
        out (VDP_CTRL),a
        ld a,TILE_BANK
        ld (tu_bank),a
        ld hl,TILE_BYTES
        ld (tu_left),hl
tu_loop:
        ld a,(tu_bank)
        ld (BANK_8000),a
        inc a
        ld (BANK_A000),a
        inc a
        ld (tu_bank),a
        ld hl,(tu_left)
        ld de,16384
        or a
        sbc hl,de
        jr c,tu_last
        ld (tu_left),hl
        ld de,16384
        call tu_send
        ld hl,(tu_left)
        ld a,h
        or l
        jr nz,tu_loop
        jr tu_done
tu_last:
        ld de,(tu_left)
        call tu_send
tu_done:
        ei
        ret
tu_send:                        ; DE bytes from 8000h to VRAM
        ld hl,08000h
tus1:
        ld a,(hl)
        out (VDP_DATA),a
        inc hl
        dec de
        ld a,d
        or e
        jr nz,tus1
        ret

map_load:
        ld a,MAP_BANK
        ld (BANK_8000),a
        inc a
        ld (BANK_A000),a
        ld hl,08000h
        ld de,MAPRAM
        ld bc,MAP_COLS*32
        ldir
        ld a,(is9958)           ; the V9958's own cells (tools/msxlevel.py's .v58: stage 1's police car 8
        or a                    ; pixels on, its light clear of the 8 masked pixels)
        ret z
        ld hl,map58
        ld b,(hl)
        inc hl
        ld a,b
        or a
        ret z
ml1:
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        ld hl,MAPRAM
        add hl,de
        ex de,hl                ; DE -> the cell in MAPRAM
        pop hl
        ld a,(hl)
        ld (de),a
        inc hl
        inc de
        ld a,(hl)
        ld (de),a
        inc hl
        djnz ml1
        ret

