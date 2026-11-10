; msx/lab.asm: VRAM LAB 5 (tools/mklab.py, make lab), a test ROM for the user's MSX2 Hotbit (a real
; V9938, Ademir Carchano's kit, with the MSX Pico+), where test45 draws dots in the scenery that
; openMSX never shows (docs/PORT_PLAN.md, "Real machines").
;
; LAB 4 on the Hotbit (the user's photo, 2026-11-10, 10 runs): of everything the game's interrupt
; routine does, only one thing corrupts a running HMMM: R#18 changed (572 wrong bytes in the copies,
; 212 stray in the shown page). R#18 written with its value, the sprites toggled, the palette, R#2,
; R#5, R#6, the blank, the line interrupts themselves: 0. The game changes R#18 at the split (the
; strip's 0) and at the VBL (the fine scroll) while its copies run.
; LAB 5 checks the fix before the game gets it: R#18 changed only with no command running. With
; PROT the interrupt routine stops the running command (R#46 = 0) before it changes R#18, the split
; closes a gate that the VBL opens after its R#18 (no command starts between them), and the main
; program issues the stopped command again (every command goes through cmd_go, which keeps its 15
; bytes; vdp_busy issues them again). With IDLE R#18 changes only when no command runs, else it is
; left as it is. The copies are made of bands of 240 x 16 (the game's page copy will be: a whole
; 150-ms one would be stopped every frame):
;   F    no interrupts (the control)
;   18   R#18 changed at the split (0) and the VBL (cycling), unprotected (LAB 4's 18: errors)
;   18I  R#18 changed only when no command runs
;   18P  R#18 changed after the running command is stopped (PROT)
;   ALP  the game's whole routine (the five line interrupts, R#18, the sprites, the palette, R#2,
;        R#5, R#6, the blank) with PROT
;   KP   ALP with the copies made of 16 x 16 tiles (the game's tiles)
;   LP   ALP with LMMM TIMP over a filled area (the motorcycle), in bands
; For each test: the wrong bytes in the last copy (COPY), the stray bytes in the shown page after it
; (PAGE0; the bands drawn again then), the commands stopped (PROT) or the R#18 changes put off
; (IDLE), the first wrong byte (its VRAM address, the byte expected > the byte read). The chains'
; source page is checked at the end of each run (S). It runs RUNS_N times (or until the space bar),
; then shows the counts and stays; the space bar runs RUNS_N more. Like the game it calls the BIOS
; only for ENASLT at the start. openMSX: all 0.
;
; VRAM: page 0 shown (bands of colours 1-13, the status line over lines 0-7); D2 page 1 lines 300-363
; (the results' page between runs); D1 page 2 lines 600-663; the source page 3 lines 768-831; the
; sprites' tables the game's set 0 (1F000h, 1F800h, 1FA00h). RAM: the variables from C800h, IM 2's
; table CD00h-CE00h (I = CDh, every vector CFCFh), the interrupt's routine at CFCFh, the stack under
; D800h.

ENASLT:     equ 0024h
RSLREG:     equ 0138h
CGTABL:     equ 0004h           ; (the main ROM, page 0: the font's address)
EXPTBL:     equ 0FCC1h
RG9SAV:     equ 0FFE8h
VDP_DATA:   equ 098h
VDP_CTRL:   equ 099h
VDP_PAL:    equ 09Ah
VDP_IND:    equ 09Bh
SPLIT_LINE: equ 197             ; the game's FH line (msx/isr.asm) and its gap
SPLIT_GAP:  equ 15
R2_P0:      equ 01Fh            ; page 0 shown
R5_SPR:     equ 0F7h            ; the game's sprite set 0 (with R#11 = 3): attributes 1FA00h,
R6_SPR:     equ 03Eh            ; colours 1F800h, patterns 1F000h
CHAIN_N:    equ 16              ; copies a chain (even: the last into D2), each of 4 bands of 16 lines
TILE_STEPS: equ 4               ; the tiles' chain: 4 copies of 60 tiles (the last into D2)
LMMM_N:     equ 6               ; LMMM TIMP copies over the filled D1, each of 4 bands
D1_LINE:    equ 600
D2_LINE:    equ 300
SRC_LINE:   equ 768
NTEST:      equ 7
RUNS_N:     equ 10              ; runs before the results stay

M_SCH:      equ 1               ; the interrupt routine's parts (isr_mask): the five line interrupts
M_R18:      equ 2               ; R#18 changed (the split 0, the VBL cycling)
M_SPD:      equ 4               ; the sprites toggled
M_PAL:      equ 8               ; the palette
M_TAB:      equ 16              ; R#2, R#5, R#6
M_BL:       equ 32              ; the display off and on
M_PROT:     equ 64              ; the running command stopped before R#18 changes, the gate
M_IDLE:     equ 128             ; R#18 changed only when no command runs
M_ALL:      equ M_SCH+M_R18+M_SPD+M_PAL+M_TAB+M_BL
F_IRQ:      equ 1               ; the test's flags: interrupts, S#2 polled, the copies' kind
F_POLL:     equ 16
T_HMMM:     equ 32
T_TILE:     equ 64
T_LMMM:     equ 96
T_MASK:     equ 96

V:          equ 0C800h
d_err:      equ V               ; NTEST words: the wrong bytes in the last copy
p_err:      equ V+16            ; NTEST words: the stray bytes in the shown page
a_cnt:      equ V+32            ; NTEST words: the commands stopped (PROT), the changes put off (IDLE)
firsts:     equ V+48            ; (NTEST + 1) x 5, the last the source page's: A16 (0FFh: none yet),
                                ; address lo, hi, expected, read
s_err:      equ V+88            ; word: the source page's wrong bytes
runs:       equ V+90            ; word: the runs done
n_fh:       equ V+92            ; word: line interrupts taken (this run)
n_vbl:      equ V+94            ; word: VBLs taken (this run)
goal:       equ V+96            ; word: the runs to reach before the results
t_idx:      equ V+98            ; the test under way (NTEST: the source page's check)
t_flags:    equ V+99
isr_mask:   equ V+100
irq_en:     equ V+101
i_next:     equ V+102
vdp_id:     equ V+103
v_r9:       equ V+104
tx_col:     equ V+105
tx_row:     equ V+106
bad_exp:    equ V+107
bad_got:    equ V+108
chain_k:    equ V+109
pg_bad:     equ V+110
stop_req:   equ V+111
dk_a16:     equ V+112
dk_mode:    equ V+113
gate:       equ V+114           ; 1: no command may start (from the split to the VBL's R#18)
redo:       equ V+115           ; 1: the interrupt stopped the running command (last_cmd)
r18_now:    equ V+116           ; R#18 as written last
band_y:     equ V+117           ; the band's first line in the 64
band_h:     equ V+126           ; the bands' height: 16 (HMMM), 2 (LMMM: slower, a band must fit
                                ; between a VBL and the next split)
dk_line:    equ V+118           ; word
dk_base:    equ V+120           ; word
tx_base:    equ V+122           ; word: the text's first line (0 the status, 256 the results)
e_where:    equ V+124           ; word: the count a wrong byte goes to
cmd_h:      equ V+128           ; 15 bytes: a command being made
last_cmd:   equ V+144           ; 15 bytes: the command issued last (cmd_go)
pal8:       equ V+160           ; 16 bytes: the bands' colours 8-15
VLEN:       equ 176
IM2_TAB:    equ 0CD00h
ISR_AT:     equ 0CFCFh
STACK:      equ 0D800h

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
        ld hl,firsts            ; (no first wrong byte yet)
        ld de,firsts+1
        ld bc,(NTEST+1)*5-1
        ld (hl),0FFh
        ldir
        call page2_rom          ; the cartridge at 8000h-BFFFh too (the BIOS's only call)
        di
        ld hl,IM2_TAB
        ld de,IM2_TAB+1
        ld bc,256
        ld (hl),ISR_AT/256
        ldir
        ld hl,isr_rom
        ld de,ISR_AT
        ld bc,ISR_LEN
        ldir
        ld hl,pal_all+16
        ld de,pal8
        ld bc,16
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
        call scr_setup
        call run_tests
        jr z,lab_stop           ; (the space bar)
        ld hl,s_code
        call status
        ld hl,s_err             ; the source page
        ld (e_where),hl
        ld a,NTEST
        ld (t_idx),a
        xor a
        ld (dk_mode),a
        ld hl,SRC_LINE
        call dst_check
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

; --- the screen the tests run on: SCREEN 5 by the game's registers (msx/scrinit_far.asm's regtab),
; the palette, pages 0-1 cleared, page 0 in bands, 8 sprites, the source page, the display on
scr_setup:
        di
        xor a
        ld (gate),a
        ld (redo),a
        ld (r18_now),a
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
        call draw_bands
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
draw_bands:                     ; page 0: 14 bands of 16 lines, colours 1-13 (HMMV; interrupts off)
        ld c,0
db1:    push bc
        ld hl,hmmv_b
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
        jr c,db1
        jp vdp_wait
hmmv_b: db 0,0, 0,0, 0,0, 0,0, 0,1, 16,0, 0, 0, 0C0h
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
pal_hud:                        ; the strip's colours 8-15 (the split's)
        db 007h,000h, 070h,000h, 000h,007h, 077h,000h, 007h,007h, 070h,007h, 044h,004h, 077h,007h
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

; --- the tests (the table: rounds, isr_mask, flags, the code, the description; 0 ends it)
tests:
        db 2, 0, F_POLL+T_HMMM
        dw c_f, l_f
        db 2, M_SCH+M_R18, F_POLL+F_IRQ+T_HMMM
        dw c_18, l_18
        db 4, M_SCH+M_R18+M_IDLE, F_POLL+F_IRQ+T_HMMM
        dw c_18i, l_18i
        db 4, M_SCH+M_R18+M_PROT, F_POLL+F_IRQ+T_HMMM
        dw c_18p, l_18p
        db 4, M_ALL+M_PROT, F_POLL+F_IRQ+T_HMMM
        dw c_alp, l_alp
        db 4, M_ALL+M_PROT, F_POLL+F_IRQ+T_TILE
        dw c_kp, l_kp
        db 3, M_ALL+M_PROT, F_POLL+F_IRQ+T_LMMM
        dw c_lp, l_lp
        db 0

run_tests:                      ; Z: stopped by the space bar (looked at between two tests)
        ld ix,tests
        xor a
        ld (t_idx),a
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
        ld hl,t_idx
        inc (hl)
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
cnt_ptr:                        ; HL = the word for t_idx in the array at DE (A lost)
        ld a,(t_idx)
        add a,a
        ld l,a
        ld h,0
        add hl,de
        ret
run_one:                        ; IX -> the test's entry
        ld l,(ix+3)
        ld h,(ix+4)
        call status
        ld a,(ix+1)
        ld (isr_mask),a
        ld a,(ix+2)
        ld (t_flags),a
        ld de,d_err             ; its wrong bytes in the copies: d_err[t_idx]
        call cnt_ptr
        ld (e_where),hl
        ld a,(t_flags)
        and F_IRQ
        call nz,irq_on
        ld b,(ix+0)
ro1:    push bc
        ld a,(t_flags)
        and T_MASK
        cp T_TILE
        jr z,ro_t
        cp T_LMMM
        jr z,ro_l
        call chain_round
        jr ro2
ro_t:   call tile_round
        jr ro2
ro_l:   call lmmm_round
ro2:    pop bc
        djnz ro1
        call vdp_wait
        ld a,(t_flags)
        and F_IRQ
        call nz,irq_off
        ld de,p_err             ; the shown page's stray bytes: p_err[t_idx]
        call cnt_ptr
        ld (e_where),hl
        call pg_check
        ld a,(pg_bad)
        or a
        ret z
        jp draw_bands           ; (hit: the bands again for the next test)

; the HMMM chains: CHAIN_N copies of 240 x 64 (each 4 bands of 16 lines), the source to D1, then D1
; to D2, D2 to D1, ...; the last (in D2) checked with the interrupts off
chain_round:
        xor a
        ld (dk_mode),a
        ld (chain_k),a
        ld a,16
        ld (band_h),a
chr1:   xor a
        ld (band_y),a
chr2:   call chain_cmd          ; the step's whole copy
        call band_cmd           ; its band
        call vdp_wait
        ld hl,cmd_h
        call cmd_go
        call band_next
        jr c,chr2
        ld hl,chain_k
        inc (hl)
        ld a,(hl)
        cp CHAIN_N
        jr c,chr1
        call vdp_wait
        ld hl,D2_LINE
        call dst_check
        jp ei_if
chain_cmd:                      ; cmd_h: the HMMM of step chain_k (the whole 240 x 64)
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
band_cmd:                       ; cmd_h cut to the band: band_h lines from band_y
        ld a,(band_y)
        ld e,a
        ld d,0
        ld hl,(cmd_h+2)
        add hl,de
        ld (cmd_h+2),hl
        ld hl,(cmd_h+6)
        add hl,de
        ld (cmd_h+6),hl
        ld a,(band_h)
        ld (cmd_h+10),a
        ret
band_next:                      ; band_y += band_h: C while within the 64 lines
        ld a,(band_h)
        ld hl,band_y
        add a,(hl)
        ld (hl),a
        cp 64
        ret
hmmm_t: db 0,0, SRC_LINE&255,SRC_LINE/256, 0,0, D1_LINE&255,D1_LINE/256, 240,0, 64,0, 0, 0, 0D0h
hmmv_t: db 0,0, 0,0, 0,0, D1_LINE&255,D1_LINE/256, 240,0, 64,0, 099h, 0, 0C0h
lmmm_t: db 0,0, SRC_LINE&255,SRC_LINE/256, 0,0, D1_LINE&255,D1_LINE/256, 240,0, 64,0, 0, 0, 098h

; the tiles' chains: TILE_STEPS copies of the area in 60 HMMMs of 16 x 16
tile_round:
        xor a
        ld (dk_mode),a
        ld (chain_k),a
tr1:    ld c,0
tr2:    ld b,0
tr3:    push bc
        call chain_cmd
        pop bc
        push bc
        call tile_cut
        call vdp_wait
        ld hl,cmd_h
        call cmd_go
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
        call dst_check
        jp ei_if
tile_cut:                       ; B = tx, C = ty: cmd_h cut to that 16 x 16 tile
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

; LMMM TIMP: D1 filled with 99h (in bands of 16 lines), then LMMM_N transparent copies of the source
; over it, in bands of 2 lines
lmmm_round:
        ld a,1
        ld (dk_mode),a
        ld a,16
        ld (band_h),a
        xor a
        ld (band_y),a
lr0:    ld hl,hmmv_t
        ld de,cmd_h
        ld bc,15
        ldir
        call band_cmd
        call vdp_wait
        ld hl,cmd_h
        call cmd_go
        call band_next
        jr c,lr0
        ld a,2
        ld (band_h),a
        xor a
        ld (chain_k),a
lr1:    xor a
        ld (band_y),a
lr2:    ld hl,lmmm_t
        ld de,cmd_h
        ld bc,15
        ldir
        call band_cmd
        call vdp_wait
        ld hl,cmd_h
        call cmd_go
        call band_next
        jr c,lr2
        ld hl,chain_k
        inc (hl)
        ld a,(hl)
        cp LMMM_N
        jr c,lr1
        call vdp_wait
        ld hl,D1_LINE
        call dst_check
        jp ei_if

; HL = the first line of a 240 x 64 area: against g (dk_mode 0) or the LMMM's result over 99h (1),
; the wrong bytes counted at (e_where) (the interrupts off)
dst_check:
        ld (dk_base),hl
        di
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
        call vaddr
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
        call err_add
        pop bc
        push bc
        ld hl,(dk_line)
        ld a,l
        add a,b
        ld l,a
        ld a,(dk_a16)
        ld e,a
        call rec_first
        pop bc
        ret

pg_check:                       ; page 0's bands, lines 8-211 (0-7 hold the status line; interrupts
        di                      ; off): pg_bad 1 when one was wrong
        xor a
        ld (pg_bad),a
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
        ld a,1
        ld (pg_bad),a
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
        call rec_first
        pop de
        pop bc
        ret

err_add:                        ; the count at (e_where) + 1 (kept at FFFFh); DE, HL lost
        ld hl,(e_where)
inc_w:                          ; (HL) word + 1, kept at FFFFh; DE lost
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
rec_first:                      ; E:HL = the address, bad_exp, bad_got: the test's first wrong byte
        push hl
        ld a,(t_idx)
        ld c,a
        add a,a
        add a,a
        add a,c
        ld c,a
        ld b,0
        ld hl,firsts
        add hl,bc
        ld a,(hl)
        inc a
        jr nz,rf_x              ; (one already)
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
rf_x:   pop hl
        ret

; --- the interrupts: IM 2; isr_mask says what the routine does besides acknowledging (S#1, S#0)
irq_on:
        di
        ld a,1
        ld (irq_en),a
        xor a
        ld (i_next),a
        ld (gate),a
        ld (redo),a
        ld bc,00013h            ; R#19 = 0: line 0 first (the five a frame)
        call wrreg
        ld bc,01600h            ; R#0: G4 + IE1
        call wrreg
        ei
        ret
irq_off:                        ; (and the VBL's state back: the sprites on, R#18 0, the display
        di                      ; on, colours 8-15 the bands'; a stopped command issued again)
        xor a
        ld (irq_en),a
        ld (gate),a
        ld bc,00600h
        call wrreg
        ld a,1
        call rd_status          ; (FH acknowledged)
        ld bc,00808h
        call wrreg
        call vdp_wait           ; (a stopped command done first, then R#18 0)
        xor a
        ld (r18_now),a
        ld bc,00012h
        call wrreg
        ld bc,06201h
        call wrreg
        ld bc,00810h
        call wrreg
        ld hl,pal8
        ld bc,01000h+VDP_PAL
        otir
        ret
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
        call isr_split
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

isr_cnt:
        ld hl,(n_fh)
        inc hl
        ld (n_fh),hl
        ret
isr_pcm:                        ; a line of the effects' (0, 50, 100, 150): ~130 us of work, then
        call isr_cnt            ; R#19 the next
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
isr_split:                      ; the split's writes isr_mask asks for (the game's order), then line 0
        call isr_cnt            ; next
        ld a,(isr_mask)
        bit 6,a                 ; M_PROT: no command starts till the VBL's R#18
        jr z,isp0
        ld a,1
        ld (gate),a
isp0:   ld a,(isr_mask)
        ld c,a
        bit 5,c                 ; M_BL: the display off
        jr z,isp1
        ld a,022h
        out (VDP_CTRL),a
        ld a,080h+1
        out (VDP_CTRL),a
isp1:   bit 2,c                 ; M_SPD: the sprites off
        jr z,isp3
        ld a,00Ah
        out (VDP_CTRL),a
        ld a,080h+8
        out (VDP_CTRL),a
isp3:   bit 1,c                 ; M_R18: the strip's R#18 0
        jr z,isp4
        xor a
        call set_r18
        ld a,(isr_mask)
        ld c,a
isp4:   bit 3,c                 ; M_PAL: R#16 8, the strip's colours 8-15
        jr z,isp5
        ld a,8
        out (VDP_CTRL),a
        ld a,080h+16
        out (VDP_CTRL),a
        ld hl,pal_hud
        ld bc,01000h+VDP_PAL
        otir
        ld a,(isr_mask)
        ld c,a
isp5:   bit 5,c                 ; M_BL: the display on
        jr z,isp6
        ld a,062h
        out (VDP_CTRL),a
        ld a,080h+1
        out (VDP_CTRL),a
isp6:   xor a
        ld (i_next),a
        out (VDP_CTRL),a
        ld a,080h+19
        out (VDP_CTRL),a        ; R#19 = 0: line 0 next
        ret
isr_vbl:                        ; the VBL's writes isr_mask asks for
        ld hl,(n_vbl)
        inc hl
        ld (n_vbl),hl
        ld a,(isr_mask)
        ld c,a
        bit 4,c                 ; M_TAB: R#5, R#6, R#2 (the same values)
        jr z,ivb1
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
ivb1:   bit 1,c                 ; M_R18: R#18 the fine scroll's (cycling)
        jr z,ivb3
        ld a,l
        and 00Fh
        call set_r18
        ld a,(isr_mask)
        ld c,a
ivb3:   xor a                   ; (the gate open: commands may start again)
        ld (gate),a
        bit 2,c                 ; M_SPD: R#8, the sprites on
        jr z,ivb4
        ld a,008h
        out (VDP_CTRL),a
        ld a,080h+8
        out (VDP_CTRL),a
ivb4:   bit 3,c                 ; M_PAL: colours 8-15 the bands'
        ret z
        ld a,8
        out (VDP_CTRL),a
        ld a,080h+16
        out (VDP_CTRL),a
        ld hl,pal8
        ld bc,01000h+VDP_PAL
        otir
        ret
set_r18:                        ; A = R#18's new value: a change waits for no command running
        ld e,a                  ; (M_PROT: the running one stopped; M_IDLE: else put off)
        ld a,(r18_now)
        cp e
        ret z                   ; (no change: nothing to write)
        ld a,(isr_mask)
        and M_PROT+M_IDLE
        jr z,sr_w
        call ce_read
        jr nc,sr_w              ; (no command running)
        ld a,(isr_mask)
        and M_IDLE
        jr nz,sr_off
        xor a                   ; M_PROT: R#46 = 0, the command stops; the main program issues it
        out (VDP_CTRL),a        ; again (vdp_busy)
        ld a,080h+46
        out (VDP_CTRL),a
        ld a,1
        ld (redo),a
        push de
        ld de,a_cnt
        call cnt_ptr
        call inc_w
        pop de
        call ce_read            ; (stopped: CE down before R#18 is written)
        jr sr_w
sr_off: push de                 ; M_IDLE: put off
        ld de,a_cnt
        call cnt_ptr
        call inc_w
        pop de
        ret
sr_w:   ld a,e
        ld (r18_now),a
        out (VDP_CTRL),a
        ld a,080h+18
        out (VDP_CTRL),a
        ret
ce_read:                        ; CF = CE (S#2 bit 0), R#15 back to 0 (E kept, D lost)
        ld a,2
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a
        in a,(VDP_CTRL)
        ld d,a
        xor a
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a
        ld a,d
        rrca
        ret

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
vdp_busy:                       ; A bit 0 = busy: a command running (CE, S#2), the gate shut (from the
        di                      ; split to the VBL's R#18), or a stopped command just issued again;
        ld a,(gate)             ; the interrupts off from the checks to the read
        or a
        jr nz,vb_shut
        ld a,(redo)
        or a
        jr nz,vb_redo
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
vb_shut:
        call ei_if
        ld a,1
        ret
vb_redo:
        xor a
        ld (redo),a
        ld hl,last_cmd
        call cmd_issue
        ld a,1
        ret
vdp_wait:
        call vdp_busy
        rrca
        jr c,vdp_wait
        ret
cmd_go:                         ; HL -> 15 bytes for R#32-R#46 (the VDP idle): kept in last_cmd (to be
        ld de,last_cmd          ; issued again if the interrupt stops it), then issued from there
        ld bc,15
        ldir
        ld hl,last_cmd
cmd_issue:                      ; R#17 with the interrupts off, the 15 writes with them as the test has
        di                      ; them (msx/vdp.asm's)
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
status:                         ; HL -> the test's code: "LAB 5  RUN 003/010  TEST 18P  ERRORS 00000"
        push hl                 ; (interrupts off)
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
        pop hl
        call puts
        ld hl,s_errs
        call puts
        call err_sum
        jp dec5
err_sum:                        ; HL = all the wrong bytes (FFFFh at most)
        ld hl,0
        ld de,d_err
        ld b,NTEST
        call es_add
        ld de,p_err
        ld b,NTEST
        call es_add
        ld de,(s_err)
        add hl,de
        ret nc
        ld hl,0FFFFh
        ret
es_add:                         ; HL += the B words at DE (FFFFh at most)
        ld a,(de)
        inc de
        add a,l
        ld l,a
        ld a,(de)
        inc de
        adc a,h
        ld h,a
        jr c,es_max
        djnz es_add
        ret
es_max: ld hl,0FFFFh
        ret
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
        ld ix,tests
        ld iy,firsts
        xor a
        ld (t_idx),a
sht:    ld a,(ix+0)
        or a
        jr z,sh_s
        call crlf
        ld l,(ix+3)
        ld h,(ix+4)
        call puts               ; the code
        ld a,5
        ld (tx_col),a
        ld l,(ix+5)
        ld h,(ix+6)
        call puts               ; the description
        call crlf
        ld a,4
        ld (tx_col),a
        ld de,d_err
        call sh_cnt
        ld de,p_err
        call sh_cnt
        ld de,a_cnt
        call sh_cnt
        call sh_first
        ld bc,5
        add iy,bc
        ld bc,7
        add ix,bc
        ld hl,t_idx
        inc (hl)
        jr sht
sh_s:   call crlf
        call crlf
        ld hl,s_src
        call puts
        ld hl,(s_err)
        call dec5
        ld a,' '
        call putc
        call sh_first           ; (IY: the source page's record, after the tests')
        ld a,25                 ; the last line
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
sh_cnt:                         ; DE = an array: its count for t_idx, 5 digits and a space
        call cnt_ptr
        ld e,(hl)
        inc hl
        ld d,(hl)
        ex de,hl
        call dec5
        ld a,' '
        jp putc
sh_first:                       ; IY -> a first wrong byte's record: "1A2C4 EE>RR", or "-"
        ld a,(iy+0)
        cp 0FFh
        jr z,shf_n
        call hex1
        ld l,(iy+1)
        ld h,(iy+2)
        call hex4
        ld a,' '
        call putc
        ld a,(iy+3)
        call hex2
        ld a,'>'
        call putc
        ld a,(iy+4)
        jp hex2
shf_n:  ld a,'-'
        jp putc
clr1_t: db 0,0, 0,0, 0,0, 0,1, 0,1, 212,0, 0, 0, 0C0h
s_stat:     db "LAB 5  RUN ",0
s_test:     db "  TEST ",0
s_errs:     db "  ERRORS ",0
s_code:     db "S",0
s_title:    db "VRAM LAB 5 (ROBOCOP ARCADE)  VDP ",0
s_runs:     db 13,10,"RUNS ",0
s_irq:      db "  LAST RUN IRQ ",0
s_vbl:      db " VBL ",0
s_head:     db 13,10,"WRONG BYTES IN THE COPIES / IN PAGE 0,"
            db 13,10,"COMMANDS STOPPED OR R#18 CHANGES PUT OFF:"
            db 13,10,"    COPY  PAGE0 STOPS FIRST WRONG",0
s_src:      db "SOURCE PAGE (S): ",0
s_done:     db "DONE. SPACE BAR: 10 MORE RUNS",0
c_f:        db "F",0
c_18:       db "18",0
c_18i:      db "18I",0
c_18p:      db "18P",0
c_alp:      db "ALP",0
c_kp:       db "KP",0
c_lp:       db "LP",0
l_f:        db "NO INTERRUPTS (CONTROL)",0
l_18:       db "R#18 CHANGED, UNPROTECTED (LAB 4)",0
l_18i:      db "R#18 CHANGED ONLY WITH THE VDP IDLE",0
l_18p:      db "R#18 CHANGED, RUNNING COPY STOPPED",0
l_alp:      db "THE GAME'S IRQ, COPY STOPPED",0
l_kp:       db "TILES, THE GAME'S IRQ, STOPPED",0
l_lp:       db "LMMM TIMP, THE GAME'S IRQ, STOPPED",0

        if $ > 08000h
        error "msx/lab.asm: over 16 KiB"
        endif
        ds 08000h-$, 0FFh
