; msx/lab.asm: VRAM LAB 3 (tools/mklab.py, make lab), a test ROM for the user's MSX2 Hotbit (a real
; V9938, Ademir Carchano's kit, with the MSX Pico+), where test44 drew strokes and test45 dots in the
; scenery that openMSX never shows (docs/PORT_PLAN.md, "Real machines"). openMSX showed that the game
; never leaves a port 99h pair, a status read or a palette write that its interrupt could split
; (2026-11-10, a watch on the ports through the whole check walk). So the lab measures what only the
; machine can tell: it makes the game's kinds of VRAM traffic under the game's conditions (SCREEN 5
; set by the game's registers, 8 sprites shown from the game's tables, its interrupts: the split
; with the display off and on, the effects' line interrupts, the VBL's registers), reads everything
; back and counts the bytes that came out wrong. It runs RUNS_N times (or until the space bar is
; down between two tests), then shows the counts in page 1 and stays there; the space bar then
; runs RUNS_N more, the counts adding up. A line at the top of the screen names the run, the test
; under way and the wrong bytes so far, so that a photo of a stuck lab tells where.
; Like the game, it calls the BIOS only for ENASLT at the start. LAB 1 set SCREEN 5 with CHGMOD and
; wrote with CHPUT: the user's SX-2 with the Pico+ showed a blue screen and nothing else. LAB 2
; showed its counts for 8 s after every run and went on: the user wants them to stay.
;   V  all 128 KiB of VRAM, a pattern and its complement (a cell or chip fault), by 16 KiB block,
;      with the bits seen wrong in each
;   A  the CPU: 2 KiB from the cartridge to VRAM by unrolled OUTIs (the game's sprite uploads)
;   C  the same from RAM, with the game's interrupts (the split blanks lines: test45's)
;   c  C without the blank (the split's other writes kept)
;   D  chains of 16 HMMMs of 240 x 64 (the scroll's page copies): the source to D1, then D1 and D2
;      in turn, so an error made by any copy is carried to the last, which is checked; no polls
;   E  D with the CPU writing (from RAM) and polling S#2 while the VDP copies
;   F  D with S#2 polled (the game's waits)
;   G  F with the game's interrupts
;   g  G without the blank
;   H  everything: the chains, the CPU from the cartridge, the polls, the interrupts
;   h  H without the blank
;   K  H with the copies made of 16 x 16 tiles (the game's tiles), the CPU's blocks between them
;   L  H with LMMM TIMP (the motorcycle's transparent copies) over a filled area
;   S  the chains' source at the end of the run; P the shown page's bands (a stray write)
; Two counts for a test: the CPU's area / the VDP's (decimal). The first four wrong bytes: the test,
; the VRAM address, the byte expected > the byte read (hex). openMSX: all 0.
;
; VRAM: page 0 shown (bands of colours 1-13, the status line over lines 0-7); D2 page 1 lines 300-363
; (the results' page between runs); the CPU's area 10000h-107FFh; D1 page 2 lines 600-663; the source
; page 3 lines 768-831; the sprites' tables the game's set 0 (1F000h, 1F800h, 1FA00h). RAM: the
; pattern's copy C000h-C7FFh, the variables from C800h, IM 2's table CD00h-CE00h (I = CDh, every
; vector CFCFh), the interrupt's routine at CFCFh, the stack under D800h.

ENASLT:     equ 0024h
RSLREG:     equ 0138h
CGTABL:     equ 0004h           ; (the main ROM, page 0: the font's address)
EXPTBL:     equ 0FCC1h
RG9SAV:     equ 0FFE8h
VDP_DATA:   equ 098h
VDP_CTRL:   equ 099h
VDP_PAL:    equ 09Ah
VDP_IND:    equ 09Bh
BANK_8000:  equ 09000h
DATA_BANK:  equ 2               ; f(i) = (i_lo + 3 i_hi) xor 55h, 8 KiB (tools/mklab.py)
SPLIT_LINE: equ 197             ; the game's FH line (msx/isr.asm) and its gap
SPLIT_GAP:  equ 15
R2_P0:      equ 01Fh            ; page 0 shown
R5_SPR:     equ 0F7h            ; the game's sprite set 0 (with R#11 = 3): attributes 1FA00h,
R6_SPR:     equ 03Eh            ; colours 1F800h, patterns 1F000h
CPU_N:      equ 2048            ; the CPU's area: 2 KiB at VRAM 10000h
CHAIN_N:    equ 16              ; HMMMs a chain (even: the last into D2)
TILE_STEPS: equ 4               ; the tiles' chain: 4 copies of 60 tiles (the last into D2)
LMMM_N:     equ 8
WAIT_N:     equ 14300           ; D's wait before a command: ~120 ms of 30 T-state turns
D1_LINE:    equ 600
D2_LINE:    equ 300
SRC_LINE:   equ 768
NREC:       equ 4
NOE:        equ 31              ; (no count)
NCOUNT:     equ 27              ; the counts: 0-7 V's blocks, 8-24 the tests', 25 S, 26 P
RUNS_N:     equ 10              ; runs before the results stay (~12 min on the Expert)

RAMPAT:     equ 0C000h
V:          equ 0C800h
errs:       equ V               ; 32 words by index: 0-7 V's blocks, then the tests' (the table)
vt_bits:    equ V+64            ; 8 bytes
recs:       equ V+72            ; NREC x 6: test, A16, address lo, hi, expected, read
n_rec:      equ V+96
runs:       equ V+98            ; word: the runs done
n_fh:       equ V+100           ; word: line interrupts taken (this run)
n_vbl:      equ V+102           ; word: VBLs taken (this run)
goal:       equ V+104           ; word: the runs to reach before the results
seed:       equ V+106
cur_t:      equ V+107
e_cpu:      equ V+108
e_cmd:      equ V+109
t_flags:    equ V+110
irq_en:     equ V+111
bl_mode:    equ V+112
i_next:     equ V+113
vdp_id:     equ V+114
v_r9:       equ V+115
tx_col:     equ V+116
tx_row:     equ V+117
bad_exp:    equ V+118
bad_got:    equ V+119
vt_pass:    equ V+120
dk_mode:    equ V+121
dk_a16:     equ V+122
chain_k:    equ V+123
cb_src:     equ V+124           ; word
cb_off:     equ V+126           ; word
dk_line:    equ V+128           ; word
dk_base:    equ V+130           ; word
tx_base:    equ V+132           ; word: the text's first line (0 the status, 256 the results)
stop_req:   equ V+134           ; 1: the space bar seen down in a test's waits (vdp_busy)
cmd_h:      equ V+136           ; 15 bytes
spl_ram:    equ V+152           ; the split's list (8) and the strip's colours 8-15 (16)
pal8:       equ V+176           ; 16 bytes: the bands' colours 8-15
VLEN:       equ 192
IM2_TAB:    equ 0CD00h
ISR_AT:     equ 0CFCFh
STACK:      equ 0D800h

F_IRQ:      equ 1
F_BLANK:    equ 2
F_CPU:      equ 4
F_ROM:      equ 8
F_POLL:     equ 16
T_HMMM:     equ 32
T_TILE:     equ 64
T_LMMM:     equ 96
T_MASK:     equ 96

        org 04000h
        db "AB"
        dw lab
        ds 12, 0
        db "ROM_KON5"           ; (4010h: the mapper's tag, as the game's, for the MSX Pico+)

lab:
        di
        ld sp,STACK
        ld hl,V
        ld de,V+1
        ld bc,VLEN-1
        ld (hl),0
        ldir
        call page2_rom          ; the cartridge at 8000h-BFFFh too (the BIOS's only call)
        di
        ld a,DATA_BANK
        ld (BANK_8000),a
        ld hl,08000h            ; the pattern's first 2 KiB into RAM
        ld de,RAMPAT
        ld bc,CPU_N
        ldir
        ld hl,IM2_TAB
        ld de,IM2_TAB+1
        ld bc,256
        ld (hl),ISR_AT/256
        ldir
        ld hl,isr_rom
        ld de,ISR_AT
        ld bc,ISR_LEN
        ldir
        ld hl,split_rom
        ld de,spl_ram
        ld bc,40
        ldir
        ld a,IM2_TAB/256        ; IM 2 for good (the interrupts on only in the tests that have them)
        ld i,a
        im 2
        ld a,(RG9SAV)           ; 212 lines, the machine's own 50/60 Hz (the game's R#9)
        or 080h
        ld (v_r9),a
        ld a,1                  ; the VDP's id: S#1 bits 1-5 (0 V9938, 2 V9958)
        call rd_status
        rrca
        and 01Fh
        ld (vdp_id),a
        ld hl,RUNS_N
        ld (goal),hl
lab_run:
        ld hl,0
        ld (n_fh),hl
        ld (n_vbl),hl
        call scr_setup          ; (SCREEN 5 for the VRAM test, the game's mode)
        ld a,'V'
        call status
        call vram_test
        call stop_chk
        jr z,lab_stop
        call scr_setup
        call run_tests
        jr z,lab_stop           ; (the space bar)
        ld a,'S'
        call status
        ld a,'S'
        ld (cur_t),a
        ld a,25
        ld (e_cmd),a
        ld hl,SRC_LINE
        call dst_check
        ld a,'P'
        ld (cur_t),a
        call pg_check
        ld hl,(runs)
        inc hl
        ld (runs),hl
        ld de,(goal)
        or a
        sbc hl,de
        jr c,lab_run
lab_stop:
        call show               ; the results, until the space bar: then RUNS_N runs more
        xor a
        ld (stop_req),a
        ld hl,(runs)
        ld de,RUNS_N
        add hl,de
        ld (goal),hl
        jr lab_run

page2_rom:                      ; (msx/vdp.asm's)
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

; --- V: the whole VRAM, a pattern and its complement (interrupts off). Block b (256 bytes), byte j:
; d(b) + j, then 255 - d(b) - j; d(b) = 7 b_lo + 13 b_hi + seed, the seed new every run.
vram_test:
        di
        ld a,'V'
        ld (cur_t),a
        ld a,(seed)
        add a,03Bh
        ld (seed),a
        xor a
        ld (vt_pass),a
vt_p:   ld hl,0
        ld e,0
vtw_b:  ld c,040h
        call vaddr
        call vt_d
        ld b,0
        ld c,a
        ld a,(vt_pass)
        or a
        ld a,c
        jr nz,vtw_n
vtw_1:  out (VDP_DATA),a
        inc a
        djnz vtw_1
        jr vtw_e
vtw_n:  cpl
vtw_2:  out (VDP_DATA),a
        dec a
        djnz vtw_2
vtw_e:  inc h
        jr nz,vtw_b
        inc e
        ld a,e
        cp 2
        jr c,vtw_b
        ld hl,0
        ld e,0
vtr_b:  ld c,0
        call vaddr
        call vt_d
        ld c,a
        ld b,0
        ld a,(vt_pass)
        or a
        jr nz,vtr_n
vtr_1:  in a,(VDP_DATA)
        cp c
        call nz,vt_bad
        inc c
        djnz vtr_1
        jr vtr_e
vtr_n:  ld a,c
        cpl
        ld c,a
vtr_2:  in a,(VDP_DATA)
        cp c
        call nz,vt_bad
        dec c
        djnz vtr_2
vtr_e:  inc h
        jr nz,vtr_b
        inc e
        ld a,e
        cp 2
        jr c,vtr_b
        ld a,(vt_pass)
        inc a
        ld (vt_pass),a
        cp 2
        jr c,vt_p
        ret
vt_d:                           ; A = d(b): E = b_hi, H = b_lo (C kept)
        ld a,h
        add a,a
        add a,a
        add a,a
        sub h
        ld d,a
        ld a,e
        or a
        ld a,d
        jr z,vtd1
        add a,13
vtd1:   ld d,a
        ld a,(seed)
        add a,d
        ret
vt_bad:                         ; A = read, C = expected; E:H = the block, j = -B
        push hl
        push de
        push bc
        ld (bad_got),a
        ld a,c
        ld (bad_exp),a
        ld a,b
        neg
        ld l,a
        push hl
        push de
        ld a,h                  ; the 16 KiB block: A16 A15 A14
        rlca
        rlca
        and 3
        ld c,a
        ld a,e
        add a,a
        add a,a
        or c
        push af
        call err_add
        pop af
        ld e,a
        ld d,0
        ld hl,vt_bits
        add hl,de
        ld a,(bad_exp)
        ld c,a
        ld a,(bad_got)
        xor c
        or (hl)
        ld (hl),a
        pop de
        pop hl
        call rec_add
        pop bc
        pop de
        pop hl
        ret

; --- the screen the tests run on: SCREEN 5 by the game's registers (msx/scrinit_far.asm's regtab),
; the palette, pages 0-1 cleared, page 0 in bands, 8 sprites, the source page, the display on
scr_setup:
        di
        ld hl,regtab
ss1:    ld a,(hl)
        cp 0FFh
        jr z,ss2
        ld c,a
        inc hl
        ld b,(hl)
        inc hl
        call wrreg
        jr ss1
ss2:    ld a,(v_r9)
        ld b,a
        ld c,9
        call wrreg
        ld a,(vdp_id)
        or a
        jr z,ss3
        ld bc,00019h            ; the V9958: R#25-27 0 (no YJK, no mask, no scroll)
        call wrreg
        ld bc,0001Ah
        call wrreg
        ld bc,0001Bh
        call wrreg
ss3:    ld hl,pal_all
        call set_pal
        call vdp_wait
        ld hl,clr_t             ; pages 0-1 cleared (HMMV, colour 0)
        call cmd_go
        ld c,0                  ; page 0: 14 bands of 16 lines, colours 1-13 (HMMV)
sb1:    push bc
        ld hl,hmmv_t
        ld de,cmd_h
        ld bc,15
        ldir
        pop bc
        push bc
        ld a,c
        add a,a
        add a,a
        add a,a
        add a,a
        ld (cmd_h+6),a          ; DY
        xor a
        ld (cmd_h+7),a
        ld (cmd_h+8),a          ; NX 256
        inc a
        ld (cmd_h+9),a
        ld a,16
        ld (cmd_h+10),a         ; NY 16
        ld a,c
        call band_byte
        ld (cmd_h+12),a
        call vdp_wait
        ld hl,cmd_h
        call cmd_go
        pop bc
        inc c
        ld a,c
        cp 14
        jr c,sb1
        call vdp_wait
        ld e,1                  ; 8 sprites (the game's tables): pattern 0 a block, their colour
        ld hl,0F000h            ; rows 15, a row at y 100
        ld c,040h
        call vaddr
        ld b,32
        ld a,0FFh
sp1:    out (VDP_DATA),a
        djnz sp1
        ld hl,0F800h
        call vaddr
        ld b,128
        ld a,15
sp2:    out (VDP_DATA),a
        djnz sp2
        ld hl,0FA00h
        call vaddr
        ld b,8
        ld d,24
sp3:    ld a,100                ; (VRAM writes 27 T-states apart at least: the CPU's slots with the
        out (VDP_DATA),a        ; sprites on; openMSX loses closer ones here)
        ld a,d
        nop
        nop
        out (VDP_DATA),a
        add a,28
        ld d,a
        xor a
        out (VDP_DATA),a
        nop
        nop
        nop
        out (VDP_DATA),a
        djnz sp3
        ld a,216
        out (VDP_DATA),a
        ld c,0                  ; the source: page 3 lines 768-831, g(xb, y) = (13 xb + 7 y) xor 3Ch
srl:    push bc
        ld hl,SRC_LINE
        ld b,0
        add hl,bc
        call line_addr
        ld c,040h
        call vaddr
        pop bc
        ld b,0
srx:    call g_val
        out (VDP_DATA),a
        inc b
        ld a,b
        cp 120
        jr c,srx
        inc c
        ld a,c
        cp 64
        jr c,srl
        ld bc,06201h            ; R#1: the display on (the VBL interrupt, 16 x 16 sprites)
        jp wrreg
regtab:
        db 1,022h               ; the display off, the VBL interrupt, 16 x 16 sprites
        db 0,006h               ; G4 (SCREEN 5)
        db 2,R2_P0              ; page 0
        db 5,R5_SPR, 11,003h    ; the game's sprite set 0
        db 6,R6_SPR
        db 7,000h               ; the border colour 0
        db 8,008h               ; 64K-chip VRAM, the sprites on
        db 12,000h, 13,000h     ; no blinking (no page flipping)
        db 15,000h
        db 18,000h
        db 19,000h
        db 23,000h
        db 0FFh
clr_t:  db 0,0, 0,0, 0,0, 0,0, 0,1, 0,2, 0, 0, 0C0h
set_pal:                        ; HL -> 32 bytes: colours 0-15
        ld bc,00010h
        call wrreg
        ld bc,02000h+VDP_PAL
        otir
        ret
pal_all:                        ; the MSX2's colours (1 dark grey: its band shows)
        db 000h,0, 022h,2, 011h,6, 033h,7, 017h,1, 027h,3, 051h,1, 027h,6
        db 071h,1, 073h,3, 061h,6, 064h,6, 011h,4, 065h,2, 055h,5, 077h,7
band_byte:                      ; A = the band (0-13): its colour byte, both pixels (B lost)
        or a
        jr nz,bb1
        inc a
bb1:    ld b,a
        add a,a
        add a,a
        add a,a
        add a,a
        or b
        ret

g_val:                          ; B = xb, C = y: A = (13 xb + 7 y) xor 3Ch (BC, DE, HL kept)
        push de
        ld a,b
        add a,a
        add a,b
        add a,a
        add a,a
        add a,b
        ld d,a
        ld a,c
        add a,a
        add a,c
        add a,a
        add a,c
        add a,d
        xor 03Ch
        pop de
        ret

line_addr:                      ; HL = a line (0-1023): E:HL = its VRAM address (x 128), D lost
        ld a,h
        ld e,l
        srl a
        ld d,a
        ld a,e
        rra
        ld h,a
        ld a,0
        rra
        ld l,a
        ld e,d
        ret

; --- the tests (the table: code, e_cpu, e_cmd, flags, rounds, the label)
tests:
        db 'A', 8, NOE, F_CPU+F_ROM, 24
        dw l_a
        db 'C', 9, NOE, F_CPU+F_IRQ+F_BLANK, 48
        dw l_c
        db 'c', 10, NOE, F_CPU+F_IRQ, 48
        dw l_c2
        db 'D', NOE, 11, T_HMMM, 1
        dw l_d
        db 'E', 12, 13, T_HMMM+F_CPU+F_POLL, 3
        dw l_e
        db 'F', NOE, 14, T_HMMM+F_POLL, 3
        dw l_f
        db 'G', NOE, 15, T_HMMM+F_POLL+F_IRQ+F_BLANK, 6
        dw l_g
        db 'g', NOE, 16, T_HMMM+F_POLL+F_IRQ, 6
        dw l_g2
        db 'H', 17, 18, T_HMMM+F_POLL+F_IRQ+F_BLANK+F_CPU+F_ROM, 3
        dw l_h
        db 'h', 19, 20, T_HMMM+F_POLL+F_IRQ+F_CPU+F_ROM, 3
        dw l_h2
        db 'K', 21, 22, T_TILE+F_POLL+F_IRQ+F_BLANK+F_CPU+F_ROM, 4
        dw l_k
        db 'L', 23, 24, T_LMMM+F_POLL+F_IRQ+F_BLANK+F_CPU+F_ROM, 2
        dw l_l
        db 0

run_tests:                      ; Z: stopped by the space bar (looked at between two tests)
        ld ix,tests
rt1:    ld a,(ix+0)
        or a
        jr z,rt_end
        push ix
        call run_one
        pop ix
        call stop_chk
        ret z
        ld de,7
        add ix,de
        jr rt1
rt_end: or 1
        ret
stop_chk:                       ; Z: stop (the space bar down now, or seen down in the waits)
        call space_down
        ret z
        ld a,(stop_req)
        xor 1
        ret
space_down:                     ; Z: the space bar is down (the keyboard's row 8 through the PPI)
        in a,(0AAh)
        and 0F0h
        or 8
        out (0AAh),a
        in a,(0A9h)
        and 1
        ret
run_one:
        ld a,(ix+0)
        call status
        ld a,(ix+0)
        ld (cur_t),a
        ld a,(ix+1)
        ld (e_cpu),a
        ld a,(ix+2)
        ld (e_cmd),a
        ld a,(ix+3)
        ld (t_flags),a
        and F_BLANK
        ld (bl_mode),a
        ld b,(ix+4)
        ld a,(t_flags)
        and F_IRQ
        push bc
        call nz,irq_on
        pop bc
ro1:    push bc
        ld a,(t_flags)
        and T_MASK
        jr nz,ro2
        call cpu_round
        jr ro4
ro2:    cp T_HMMM
        jr nz,ro3
        call chain_round
        jr ro4
ro3:    cp T_TILE
        jr nz,ro3b
        call tile_round
        jr ro4
ro3b:   call lmmm_round
ro4:    pop bc
        djnz ro1
        call vdp_wait
        ld a,(t_flags)
        and F_IRQ
        ret z
        jp irq_off

; the CPU: 2 KiB to 10000h by 32-byte blocks, each address set with the interrupts off, its OUTIs
; with them as the test has them (the game's way); then read back
cpu_round:
        call cpu_src
        call cpu_fill2
        jp cpu_check
cpu_src:
        ld hl,RAMPAT
        ld a,(t_flags)
        and F_ROM
        jr z,cs1
        ld hl,08000h
cs1:    ld (cb_src),hl
        ld hl,0
        ld (cb_off),hl
        ret
cpu_fill2:
        call cpu_block
        ld a,(cb_off+1)
        cp CPU_N/256
        jr c,cpu_fill2
        ret
cpu_block:
        ld hl,(cb_off)
        ld e,1
        ld c,040h
        di
        call vaddr
        call ei_if
        ld hl,(cb_src)
        ld c,VDP_DATA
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
        ld (cb_src),hl
        ld hl,(cb_off)
        ld de,32
        add hl,de
        ld (cb_off),hl
        ret
cpu_check:                      ; the CPU's area against f(i) (the interrupts as the test has them: their
        di                      ; exposure goes on; a read error would count too)
        ld e,1
        ld hl,0
        ld c,0
        call vaddr
        call ei_if
        ld hl,0
cc1:    in a,(VDP_DATA)
        ld b,a
        ld a,h
        add a,a
        add a,h
        add a,l
        xor 055h
        cp b
        call nz,cc_bad
        inc hl
        ld a,h
        cp CPU_N/256
        jr c,cc1
        ret
cc_bad:                         ; HL = i, A = expected, B = read
        push hl
        ld (bad_exp),a
        ld a,b
        ld (bad_got),a
        ld a,(e_cpu)
        call err_add
        pop hl
        push hl
        ld e,1
        call rec_add
        pop hl
        ret

; the HMMM chains: CHAIN_N copies of 240 x 64, the source to D1, then D1 to D2, D2 to D1, ...; with
; F_CPU a CPU round while each copies
chain_round:
        xor a
        ld (chain_k),a
chr1:   call chain_cmd
        call cmd_wait
        ld hl,cmd_h
        call cmd_go
        ld a,(t_flags)
        and F_CPU
        call nz,cpu_round
        ld hl,chain_k
        inc (hl)
        ld a,(hl)
        cp CHAIN_N
        jr c,chr1
        call vdp_wait
        ld hl,D2_LINE
        jp dst_check
chain_cmd:                      ; cmd_h: the HMMM of step chain_k
        ld hl,hmmm_t
        ld de,cmd_h
        ld bc,15
        ldir
        ld a,(chain_k)
        or a
        ret z
        rrca
        jr nc,chc_e
        ld hl,D1_LINE
        ld de,D2_LINE
        jr chc_s
chc_e:  ld hl,D2_LINE
        ld de,D1_LINE
chc_s:  ld (cmd_h+2),hl
        ld (cmd_h+6),de
        ret
hmmm_t: db 0,0, SRC_LINE&255,SRC_LINE/256, 0,0, D1_LINE&255,D1_LINE/256, 240,0, 64,0, 0, 0, 0D0h
hmmv_t: db 0,0, 0,0, 0,0, D1_LINE&255,D1_LINE/256, 240,0, 64,0, 099h, 0, 0C0h
lmmm_t: db 0,0, SRC_LINE&255,SRC_LINE/256, 0,0, D1_LINE&255,D1_LINE/256, 240,0, 64,0, 0, 0, 098h

; the tiles' chains: TILE_STEPS copies of the area in 60 HMMMs of 16 x 16, a CPU block after each
tile_round:
        xor a
        ld (chain_k),a
        call cpu_src
tr1:    ld c,0
tr2:    ld b,0
tr3:    push bc
        call tile_cmd
        call cmd_wait
        ld hl,cmd_h
        call cmd_go
        ld a,(t_flags)
        and F_CPU
        call nz,tile_cpu
        pop bc
        inc b
        ld a,b
        cp 15
        jr c,tr3
        inc c
        ld a,c
        cp 4
        jr c,tr2
        ld hl,chain_k
        inc (hl)
        ld a,(hl)
        cp TILE_STEPS
        jr c,tr1
        call vdp_wait
        ld hl,D2_LINE
        jp dst_check
tile_cmd:                       ; B = tx, C = ty: cmd_h, that tile of step chain_k
        push bc
        call chain_cmd
        pop bc
        ld a,b
        add a,a
        add a,a
        add a,a
        add a,a
        ld (cmd_h+0),a
        ld (cmd_h+4),a
        ld a,c
        add a,a
        add a,a
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,(cmd_h+2)
        add hl,de
        ld (cmd_h+2),hl
        ld hl,(cmd_h+6)
        add hl,de
        ld (cmd_h+6),hl
        ld a,16
        ld (cmd_h+8),a
        ld (cmd_h+10),a
        ret
tile_cpu:                       ; one CPU block; after the 64th, the check and a new fill
        call cpu_block
        ld a,(cb_off+1)
        cp CPU_N/256
        ret c
        call cpu_check
        jp cpu_src

; LMMM TIMP: D1 filled with 99h, then LMMM_N transparent copies of the source over it
lmmm_round:
        call vdp_wait
        ld hl,hmmv_t
        call cmd_go
        xor a
        ld (chain_k),a
lr1:    call cmd_wait
        ld hl,lmmm_t
        call cmd_go
        ld a,(t_flags)
        and F_CPU
        call nz,cpu_round
        ld hl,chain_k
        inc (hl)
        ld a,(hl)
        cp LMMM_N
        jr c,lr1
        call vdp_wait
        ld a,1
        ld (dk_mode),a
        ld hl,D1_LINE
        call dst_check
        xor a
        ld (dk_mode),a
        ret

cmd_wait:                       ; the VDP idle: polled (F_POLL), or first ~120 ms, then polled
        ld a,(t_flags)
        and F_POLL
        jp nz,vdp_wait
        ld bc,WAIT_N
cw1:    dec bc
        ld a,b
        or c
        jr nz,cw1
        jp vdp_wait

; HL = the first line of a 240 x 64 area: against g (dk_mode 0) or the LMMM's result over 99h (1),
; the wrong bytes counted at e_cmd (the interrupts as the test has them)
dst_check:
        ld (dk_base),hl
        ld c,0
dk1:    push bc
        ld hl,(dk_base)
        ld b,0
        add hl,bc
        call line_addr
        ld (dk_line),hl
        ld a,e
        ld (dk_a16),a
        ld c,0
        di
        call vaddr
        call ei_if
        pop bc
        ld b,0
dk2:    in a,(VDP_DATA)
        ld (bad_got),a
        call g_val
        ld e,a
        ld a,(dk_mode)
        or a
        call nz,timp
        ld a,(bad_got)
        cp e
        call nz,dk_bad
        inc b
        ld a,b
        cp 120
        jr c,dk2
        inc c
        ld a,c
        cp 64
        jr c,dk1
        ret
timp:                           ; E = g: each nibble 0 (transparent) -> 9 (the fill)
        ld a,e
        and 0F0h
        jr nz,tp1
        ld a,090h
tp1:    ld d,a
        ld a,e
        and 00Fh
        jr nz,tp2
        ld a,009h
tp2:    or d
        ld e,a
        ret
dk_bad:                         ; B = xb, C = y, E = expected
        push bc
        ld a,e
        ld (bad_exp),a
        ld a,(e_cmd)
        call err_add
        pop bc
        push bc
        ld hl,(dk_line)
        ld a,l
        add a,b
        ld l,a
        ld a,(dk_a16)
        ld e,a
        call rec_add
        pop bc
        ret

pg_check:                       ; page 0's bands, lines 8-211 (0-7 hold the status line; interrupts
        di                      ; off)
        ld e,0
        ld hl,8*128
        ld c,0
        call vaddr
        ld c,8
pk1:    ld a,c
        rrca
        rrca
        rrca
        rrca
        and 00Fh
        call band_byte
        ld d,a
        ld b,128
pk2:    in a,(VDP_DATA)
        cp d
        call nz,pk_bad
        djnz pk2
        inc c
        ld a,c
        cp 212
        jr c,pk1
        ret
pk_bad:                         ; A = read, C = the line, D = expected, the byte 128 - B
        push bc
        push de
        ld (bad_got),a
        ld a,d
        ld (bad_exp),a
        ld a,26
        call err_add
        pop de
        pop bc
        push bc
        push de
        ld l,c
        ld h,0
        call line_addr
        ld a,128
        sub b
        or l
        ld l,a
        call rec_add
        pop de
        pop bc
        ret

err_add:                        ; A = the index: its count + 1 (kept at FFFFh); DE, HL lost
        add a,a
        ld e,a
        ld d,0
        ld hl,errs
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc de
        ld a,d
        or e
        ret z
        ld (hl),d
        dec hl
        ld (hl),e
        ret
rec_add:                        ; E:HL = the address, bad_exp, bad_got: kept if among the first NREC
        ld a,(n_rec)
        cp NREC
        ret nc
        inc a
        ld (n_rec),a
        dec a
        ld c,a
        add a,a
        add a,c
        add a,a
        push hl
        ld c,a
        ld b,0
        ld hl,recs
        add hl,bc
        ld a,(cur_t)
        ld (hl),a
        inc hl
        ld (hl),e
        inc hl
        pop bc
        ld (hl),c
        inc hl
        ld (hl),b
        inc hl
        ld a,(bad_exp)
        ld (hl),a
        inc hl
        ld a,(bad_got)
        ld (hl),a
        ret

; --- the interrupts, the game's: IM 2, line interrupts at 0, 50, 100, 150 (the effects' refills:
; S#1, ~130 us, R#19), the split at SPLIT_LINE (msx/isr.asm's: the gap, the display off (with the
; blank), the sprites off, R#18 0 three times, R#16 8, colours 8-15, the display on), the VBL (the
; sprites' tables, the page, R#18 cycling as the fine scroll does, the sprites on, colours 8-15)
irq_on:
        di
        ld a,1
        ld (irq_en),a
        xor a
        ld (i_next),a
        ld bc,00013h            ; R#19 = 0: line 0 first
        call wrreg
        ld bc,01600h            ; R#0: G4 + IE1
        call wrreg
        ei
        ret
irq_off:                        ; (and the VBL's registers back: the next test's sprites on)
        di
        xor a
        ld (irq_en),a
        ld bc,00600h
        call wrreg
        ld a,1
        call rd_status          ; (FH acknowledged)
        xor a
        jp vbl_regs
ei_if:                          ; the interrupts on again in the tests that have them
        ld a,(irq_en)
        or a
        ret z
        ei
        ret

isr_rom:                        ; (copied to ISR_AT: relative jumps inside it only)
        push af
        push bc
        push de
        push hl
        ld a,1
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a        ; R#15 = 1
        in a,(VDP_CTRL)         ; S#1 (acknowledges FH)
        rrca
        jr nc,ir_s0
        ld a,(i_next)
        cp 4
        jr nz,ir_pcm
        ld b,SPLIT_GAP          ; (no VDP write right after that read)
ir_gap: djnz ir_gap
        ld a,(bl_mode)
        or a
        jr z,ir_1
        ld a,022h
        out (VDP_CTRL),a
        ld a,080h+1
        out (VDP_CTRL),a        ; R#1: the display off
ir_1:   ld a,00Ah
        out (VDP_CTRL),a
        ld a,080h+8
        out (VDP_CTRL),a        ; R#8: the sprites off
        ld hl,spl_ram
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
        ld a,(bl_mode)
        or a
        jr z,ir_2
        ld a,062h
        out (VDP_CTRL),a
        ld a,080h+1
        out (VDP_CTRL),a        ; R#1: the display on
ir_2:   call isr_split_end
        jr ir_s0
ir_pcm: call isr_pcm
ir_s0:  xor a
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a        ; R#15 = 0
        in a,(VDP_CTRL)         ; S#0 (acknowledges the VBL)
        rlca
        call c,isr_vbl
        pop hl
        pop de
        pop bc
        pop af
        ei
        reti
ISR_LEN:    equ $-isr_rom

isr_split_end:                  ; after the split: line 0 next
        ld hl,(n_fh)
        inc hl
        ld (n_fh),hl
        xor a
        ld (i_next),a
        out (VDP_CTRL),a
        ld a,080h+19
        out (VDP_CTRL),a
        ret
isr_pcm:                        ; a line of the effects': ~130 us of work, then R#19 the next
        ld hl,(n_fh)
        inc hl
        ld (n_fh),hl
        ld a,(i_next)
        inc a
        ld (i_next),a
        ld b,33
ip1:    djnz ip1
        ld e,a
        ld d,0
        ld hl,line_tab-1
        add hl,de
        ld a,(hl)
        out (VDP_CTRL),a
        ld a,080h+19
        out (VDP_CTRL),a
        ret
line_tab:   db 50,100,150,SPLIT_LINE
isr_vbl:
        ld hl,(n_vbl)
        inc hl
        ld (n_vbl),hl
        ld a,l
        and 00Fh                ; (R#18: the fine scroll's, cycling)
vbl_regs:                       ; A = R#18: the VBL's registers (interrupts off)
        push af
        ld a,R5_SPR
        out (VDP_CTRL),a
        ld a,080h+5
        out (VDP_CTRL),a
        ld a,R6_SPR
        out (VDP_CTRL),a
        ld a,080h+6
        out (VDP_CTRL),a
        ld a,R2_P0
        out (VDP_CTRL),a
        ld a,080h+2
        out (VDP_CTRL),a
        pop af
        out (VDP_CTRL),a
        ld a,080h+18
        out (VDP_CTRL),a
        ld a,008h
        out (VDP_CTRL),a
        ld a,080h+8
        out (VDP_CTRL),a        ; the sprites on
        ld a,8
        out (VDP_CTRL),a
        ld a,080h+16
        out (VDP_CTRL),a
        ld hl,pal8
        ld bc,01000h+VDP_PAL
        otir
        ret
split_rom:                      ; (to spl_ram) the game's split_38, the strip's colours 8-15, the bands'
        db 0,080h+18, 0,080h+18, 0,080h+18, 8,080h+16
        db 007h,000h, 070h,000h, 000h,007h, 077h,000h, 007h,007h, 070h,007h, 044h,004h, 077h,007h
        db 071h,1, 073h,3, 061h,6, 064h,6, 011h,4, 065h,2, 055h,5, 077h,7

; --- the VDP
wrreg:                          ; B = value, C = register (interrupts off, the caller's)
        ld a,b
        out (VDP_CTRL),a
        ld a,c
        or 080h
        out (VDP_CTRL),a
        ret
rd_status:                      ; A = the status register: its value (R#15 back to 0; interrupts off)
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a
        in a,(VDP_CTRL)
        push af
        xor a
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a
        pop af
        ret
vdp_busy:                       ; A bit 0 = CE (S#2), the interrupts off only around it (msx/vdp.asm's)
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
        call ei_if
        call space_down         ; (the space bar latched: a short press stops after the test)
        jr nz,vb_k
        ld a,1
        ld (stop_req),a
vb_k:   ld a,b
        ret
vdp_wait:
        call vdp_busy
        rrca
        jr c,vdp_wait
        ret
cmd_go:                         ; HL -> 15 bytes for R#32-R#46 (the VDP idle): R#17 with the interrupts
        di                      ; off, the 15 writes with them as the test has them (msx/vdp.asm's)
        ld a,32
        out (VDP_CTRL),a
        ld a,080h+17
        out (VDP_CTRL),a
        call ei_if
        ld bc,0F00h+VDP_IND
        otir
        ret
vaddr:                          ; E bit 0 = A16, HL = A15-A0, C = 40h write / 0 read (interrupts off,
        push bc                 ; the caller's); BC, DE, HL kept
        ld a,h
        rlca
        rlca
        and 3
        ld b,a
        ld a,e
        and 1
        add a,a
        add a,a
        or b
        out (VDP_CTRL),a
        ld a,08Eh
        out (VDP_CTRL),a
        ld a,l
        out (VDP_CTRL),a
        ld a,h
        and 03Fh
        or c
        out (VDP_CTRL),a
        pop bc
        ret

; --- text, without the BIOS: its font (CGTABL, in the main ROM at page 0), the left six pixels of a
; glyph, colour 15 on 0, 42 columns; tx_base the first line (0: the status line in page 0, 256: the
; results in page 1)
status:                         ; A = the test's letter: "LAB 3  RUN 003/010  TEST x  ERRORS 00000"
        push af                 ; (interrupts off)
        di
        ld hl,0
        ld (tx_base),hl
        xor a
        ld (tx_col),a
        ld (tx_row),a
        ld hl,s_stat
        call puts
        ld hl,(runs)
        inc hl
        call dec3
        ld a,'/'
        call putc
        ld hl,(goal)
        call dec3
        ld hl,s_test
        call puts
        pop af
        call putc
        ld hl,s_err
        call puts
        call err_sum
        jp dec5
err_sum:                        ; HL = all the counts added (FFFFh at most)
        ld hl,0
        ld de,errs
        ld b,NCOUNT
es1:    ld a,(de)
        inc de
        add a,l
        ld l,a
        ld a,(de)
        inc de
        adc a,h
        ld h,a
        jr c,es_max
        djnz es1
        ret
es_max: ld hl,0FFFFh
        ret
dec5:                           ; HL = a number: 5 decimal digits (BC kept)
        ld de,10000
        call dec_d
        ld de,1000
        call dec_d
dec3:                           ; HL < 1000: 3 decimal digits (BC kept)
        ld de,100
        call dec_d
        ld de,10
        call dec_d
        ld a,l
        add a,'0'
        jp putc
dec_d:                          ; HL = a number, DE = a power of ten: its digit, HL = the rest
        ld a,'0'-1
dd1:    inc a
        or a
        sbc hl,de
        jr nc,dd1
        add hl,de
        jp putc
puts:                           ; HL -> a string ending in 0 (BC, DE kept)
        ld a,(hl)
        inc hl
        or a
        ret z
        call putc
        jr puts
putc:                           ; A = a character (13 the line's start, 10 the next line); every
        push af                 ; register kept (interrupts off)
        push bc
        push de
        push hl
        cp 13
        jr nz,pc1
        xor a
        ld (tx_col),a
        jr pc_x
pc1:    cp 10
        jr nz,pc2
        ld hl,tx_row
        inc (hl)
        jr pc_x
pc2:    call draw_char
        ld hl,tx_col
        inc (hl)
        ld a,(hl)
        cp 42
        jr c,pc_x
        ld (hl),0
        ld hl,tx_row
        inc (hl)
pc_x:   pop hl
        pop de
        pop bc
        pop af
        ret
draw_char:                      ; A = a character at (tx_col, tx_row)
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,(CGTABL)
        add hl,de
        ex de,hl                ; DE -> the glyph's 8 rows
        ld a,(tx_row)
        add a,a
        add a,a
        add a,a
        ld c,a                  ; C = its first line in the text's area
        ld b,8
dc1:    push bc
        push de
        ld hl,(tx_base)
        ld b,0
        add hl,bc
        call line_addr
        ld a,(tx_col)
        ld b,a
        add a,a
        add a,b
        add a,l                 ; + 3 x the column (the line's address ends in 00h or 80h)
        ld l,a
        ld c,040h
        call vaddr
        pop de
        ld a,(de)
        inc de
        push de
        ld c,a
        ld b,3
dc2:    ld a,c                  ; two pixels a byte
        rlca
        rlca
        and 3
        ld e,a
        ld d,0
        ld hl,pair_t
        add hl,de
        ld a,(hl)
        out (VDP_DATA),a
        sla c
        sla c
        djnz dc2
        pop de
        pop bc
        inc c
        djnz dc1
        ret
pair_t: db 000h,00Fh,0F0h,0FFh
hex4:   ld a,h
        call hex2
        ld a,l
hex2:   push af
        rrca
        rrca
        rrca
        rrca
        call hex1
        pop af
hex1:   push af
        and 15
        add a,'0'
        cp '9'+1
        jr c,hx1
        add a,7
hx1:    call putc
        pop af
        ret
crlf:   ld a,13
        call putc
        ld a,10
        jp putc

; --- the results in page 1, until the space bar (the interrupts off)
show:
        di
        call vdp_wait
        ld hl,clr1_t
        call cmd_go
        call vdp_wait
        ld hl,pal_all
        call set_pal
        ld bc,00A08h            ; the sprites off
        call wrreg
        ld bc,00012h            ; R#18 0
        call wrreg
        ld bc,03F02h            ; page 1 shown
        call wrreg
        ld bc,06201h            ; the display on
        call wrreg
        ld hl,256
        ld (tx_base),hl
        xor a
        ld (tx_col),a
        ld (tx_row),a
        ld hl,s_title
        call puts
        ld a,(vdp_id)
        call hex2
        ld hl,s_runs
        call puts
        ld hl,(runs)
        call dec3
        ld hl,s_irq
        call puts
        ld hl,(n_fh)
        call dec5
        ld hl,s_vbl
        call puts
        ld hl,(n_vbl)
        call dec5
        ld hl,s_head
        call puts
        call err_sum
        call dec5
        call crlf
        ld hl,s_v0
        call puts
        ld c,0
        call sh_vrow
        ld hl,s_v1
        call puts
        ld c,4
        call sh_vrow
        ld hl,s_bits
        call puts
        ld hl,vt_bits
        ld b,8
shb:    ld a,' '
        call putc
        ld a,(hl)
        call hex2
        inc hl
        djnz shb
        call crlf
        ld ix,tests
sht:    ld a,(ix+0)
        or a
        jr z,sh_s
        ld l,(ix+5)
        ld h,(ix+6)
        call puts
        ld a,(ix+1)
        call sh_cnt
        ld a,' '
        call putc
        ld a,(ix+2)
        call sh_cnt
        call crlf
        ld de,7
        add ix,de
        jr sht
sh_s:   ld hl,s_s
        call puts
        ld a,25
        call sh_cnt
        ld hl,s_p
        call puts
        ld a,26
        call sh_cnt
        call crlf
        ld hl,s_first
        call puts
        ld a,(n_rec)
        or a
        jr nz,sh_r
        ld hl,s_none
        call puts
        jr sh_w
sh_r:   ld hl,s_rech
        call puts
        ld a,(n_rec)
        ld b,a
        ld hl,recs
shr1:   call crlf
        ld a,' '
        call putc
        call putc
        ld a,(hl)
        call putc
        inc hl
        ld a,' '
        call putc
        ld a,(hl)
        call hex1
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        ex de,hl
        call hex4
        pop hl
        ld a,' '
        call putc
        ld a,(hl)
        call hex2
        inc hl
        ld a,'>'
        call putc
        ld a,(hl)
        call hex2
        inc hl
        djnz shr1
sh_w:   ld a,25                 ; the last line
        ld (tx_row),a
        xor a
        ld (tx_col),a
        ld hl,s_done
        call puts
sw1:    call space_down         ; the results stay: the space bar up, down, up again
        jr z,sw1
sw2:    call space_down
        jr nz,sw2
sw3:    call space_down
        jr z,sw3
        ret
clr1_t: db 0,0, 0,0, 0,0, 0,1, 0,1, 212,0, 0, 0, 0C0h
sh_vrow:                        ; C = the first of 4 blocks: their counts
        ld b,4
svr1:   ld a,' '
        call putc
        ld a,c
        call sh_cnt
        inc c
        djnz svr1
        jp crlf
sh_cnt:                         ; A = an index: its count (5 decimal digits), or 5 spaces (NOE)
        cp NOE
        jr z,shc_n
        push hl
        push de
        add a,a
        ld e,a
        ld d,0
        ld hl,errs
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ex de,hl
        call dec5
        pop de
        pop hl
        ret
shc_n:  ld a,' '
        call putc
        call putc
        call putc
        call putc
        jp putc
s_stat:     db "LAB 3  RUN ",0
s_test:     db "  TEST ",0
s_err:      db "  ERRORS ",0
s_title:    db "VRAM LAB 3 (ROBOCOP ARCADE)  VDP ",0
s_runs:     db 13,10,"RUNS ",0
s_irq:      db "  LAST RUN IRQ ",0
s_vbl:      db " VBL ",0
s_head:     db 13,10,"WRONG BYTES, ALL RUNS: TOTAL ",0
s_v0:       db "VRAM 00000-0FFFF",0
s_v1:       db "VRAM 10000-1FFFF",0
s_bits:     db "VRAM BITS",0
s_s:        db "S SOURCE PAGE ",0
s_p:        db "  P SHOWN PAGE ",0
s_first:    db "FIRST WRONG:",0
s_none:     db " NONE",0
s_rech:     db " TEST ADDRESS EXPECTED>READ",0
s_done:     db "DONE. SPACE BAR: 10 MORE RUNS",0
l_a:        db "A CPU ROM>VRAM        ",0
l_c:        db "C CPU +IRQ            ",0
l_c2:       db "c CPU +IRQ NO BLANK   ",0
l_d:        db "D HMMM                ",0
l_e:        db "E HMMM +CPU           ",0
l_f:        db "F HMMM +POLLS         ",0
l_g:        db "G HMMM +IRQ           ",0
l_g2:       db "g HMMM +IRQ NO BLANK  ",0
l_h:        db "H ALL                 ",0
l_h2:       db "h ALL NO BLANK        ",0
l_k:        db "K TILES ALL           ",0
l_l:        db "L LMMM TIMP ALL       ",0

        if $ > 08000h
        error "msx/lab.asm: over 16 KiB"
        endif
        ds 08000h-$, 0FFh
