; msx/lab6.asm: LAB 6 (make lab6: tools/mklab.py OUT msx/lab6.asm), a test ROM for the user's real
; machines: a second sprite attribute table switched at a line, R#5 written by a line interrupt
; (docs/CHARACTERS_FIRST.md, the user's decision 2026-11-16; build/archive/m2/cf/cf3b.md item 8;
; docs/PORT_PLAN.md "LAB 6"). openMSX models the sprite fetch only by line: the answers come from
; the real machines.
;
; The design under test: table A holds the sprite rows on lines above S+2, table B those from S-2;
; the rows within 2 lines of S are in both tables (the same entries, order and colours). A line
; interrupt at S-2 writes R#5 (B), the VBL writes it back (A). R#11 stays 3: both tables in page 3.
;
; A frame's sprites (every colour byte has IC = 1 but the probe's pair):
;   0-1   the probe's pair, place 0: in B only, two sprites whose only line (pattern row 0) overlaps on
;         line S+k, k -6..+6 (a new k every display of two frames); in A parked under the display
;   30-31 the same pair at the table's end, place 1 (the next 13 displays)
;   2     V, the visual probe: lines S-8..S+7, red in A, green in B (the switch's line shows)
;   3-7   five barcodes crossing S (their rows 14, 1, 5, 9 and 13 on line S), in both tables: row r in
;         colour (r mod 15) + 1, the left 8 pixels; the same barcode in the bitmap just right of each
;   8     a barcode in A only, ending on line S-3 (it must end whole)
;   9     a barcode in B only, starting on line S+2 (it must start whole)
;   10-29 parked
; Lines S-1..S+1 hold 8 sprites when the pair shows there.
; The probe: S#0's C bit, read at the VBL (the read acknowledges it), is set when the pair showed, so
; B was in force on line S+k. Over many frames each k's share gives the landing line and its jitter.
;
; Commands run throughout (LAB 5's chains: 16 HMMMs of 240 x 64 in bands of 16 lines, the last copy
; checked, and the shown page's bands after each setting). The main program holds the interrupts off
; for 10-60 T at random places (the game's worst, idelay, is 64 T).
; The interrupt routine (IM 2 from RAM, as the game's): at S-2 (+ R#23) S#1 and its FH, the R#5 write
; 32 us after that read (the Hotbit loses writes within 21/29 us), R#19 for the HUD's split
; (SPLIT_LINE, the game's writes: the display off and on, R#16, the sprites off, colours 8-15). A
; split whose FH comes while the switch's routine runs is counted late; one whose FH never comes (R#19
; written past its line), missed. The VBL: S#0, the sample, the sets flipped every two frames (the
; game's show_set: set 0 R#5 DFh R#6 3Eh, set 1 D7h 3Ch), R#23, R#19, the other set's tables written
; (A in one VBL, B in the next).
;
; Settings (sets): the kind (NO: R#5 written with A's own value at S-2, no flip, the control; FL: the
; game today, the sets flipped at the VBL, R#5 written with A's value at S-2; SW: the switch; RI: no
; interrupt at S-2, the split's routine writes B first), S, a delay added before the R#5 write (0, 1
; or 2 lines), R#23 (0, or scrolling 7 lines a display past the values that would put a row's Y at
; 216, the table's end). A run is the 16 settings, 300 frames each; after RUNS_N runs the results
; stay; the space bar runs RUNS_N more (the counts add up).
;
; VRAM: page 0 shown (bands of colours 1-13 on x 160-255, checked; the scene on x 0-159: the ruler,
; every line in its colour, S-2 and S+2 yellow, S white; the barcodes' references); D2 page 1 lines
; 300-363; D1 page 2 lines 600-663; the source page 3 lines 768-831; the sprites: set 0 A 1EC00h
; (attributes 1EE00h), set 1 A 1E800h (1EA00h), set 0 B 1F800h (1FA00h, R#5 F7h), set 1 B 1FC00h
; (1FE00h, R#5 FFh), patterns 1F000h (set 0) and 1E000h (set 1). RAM: C000h-F37Fh zeroed at the
; start; the variables from C800h, IM 2's table CD00h-CE00h (I = CDh, every vector CFCFh), the
; interrupt's routine at CFCFh, the stack under D800h, the probe's counts from E000h (16 x 104 bytes:
; place 0 then 1, k -6..+6, a word of frames and a word of hits), the settings' counters from E800h
; (8 bytes each: wrong bytes in the copies, in the shown page, splits late, splits missed), a table
; being built at E900h. T-states below count the MSX's M1 wait.

CGTABL:     equ 0004h           ; (the main ROM, page 0: the font's address)
MSXVER:     equ 002Dh
CHGCPU:     equ 0180h
RG9SAV:     equ 0FFE8h
VDP_DATA:   equ 098h
VDP_CTRL:   equ 099h
VDP_PAL:    equ 09Ah
VDP_IND:    equ 09Bh
SPLIT_LINE: equ 197             ; the game's HUD split (its FH on the Z80: msx/equ.inc SPLIT_R19Z)
SPLIT_GAP:  equ 11              ; the split's turns before its display off (the game's 13, less this
SPLIT_DLY:  equ 4               ; routine's own checks), then before the sprites off
S1_GAP:     equ 6               ; turns after a read of S#1 that may take FH (the game's: 29 us)
R2_P0:      equ 01Fh
R5_A0:      equ 0DFh            ; the game's set 0: attributes 1EE00h, colours 1EC00h
R5_A1:      equ 0D7h            ; set 1: 1EA00h, 1E800h
R5_B0:      equ 0F7h            ; set 0's table B: 1FA00h, 1F800h
R5_B1:      equ 0FFh            ; set 1's table B: 1FE00h, 1FC00h
R6_P0:      equ 03Eh            ; patterns 1F000h
R6_P1:      equ 03Ch            ; patterns 1E000h
CHAIN_N:    equ 16
D1_LINE:    equ 600
D2_LINE:    equ 300
SRC_LINE:   equ 768
NSET:       equ 16
RUNS_N:     equ 2
FRAMES_N:   equ 300             ; a setting's frames (at least: whole chain rounds)
X_PROBE:    equ 168
K_NONE:     equ 0
K_FLIP:     equ 1
K_SW:       equ 2
K_RIDE:     equ 3

V:          equ 0C800h
runs:       equ V+0             ; word: the runs done
goal:       equ V+2             ; word: the runs to reach before the results
set_i:      equ V+4             ; the setting under way
kind:       equ V+5
s_line:     equ V+6             ; S
dly:        equ V+7             ; the added delay (lines)
rmode:      equ V+8             ; R#23: 0 fixed, 1 scrolling
vdp_id:     equ V+9
v_r9:       equ V+10
tx_col:     equ V+11
tx_row:     equ V+12
tx_base:    equ V+13            ; word
stop_req:   equ V+15
cur_set:    equ V+16            ; the set shown
phase:      equ V+17            ; 0: the VBL that starts a display of two frames
fh_n:       equ V+18            ; the next FH: 0 the switch's (S-2), 1 the split's
sw_done:    equ V+19            ; this frame: the switch's R#5 written
split_done: equ V+20            ; this frame: the split done
sw_tail:    equ V+21            ; 1 in the switch's tail (a split taken there is late)
late_n:     equ V+22
skip_n:     equ V+23            ; frames whose sample and counts are dropped
k_cur:      equ V+24            ; the shown set's probe: k + 6
pos_cur:    equ V+25            ;   its place (0: entries 0-1, 1: entries 30-31)
r_cur:      equ V+26            ;   its R#23
k_of:       equ V+27            ; 2 bytes: each set's
pos_of:     equ V+29            ; 2
r_of:       equ V+31            ; 2
k_nx:       equ V+33            ; the probe's cycle: the next set's
pos_nx:     equ V+34
r_nx:       equ V+35
r5_fh:      equ V+36            ; R#5 at the first FH: B (SW), A (NO, FL)
r19_sw:     equ V+37            ; R#19 for the frame's first FH: S-2 (RI: SPLIT_LINE), + R#23
r19_sp:     equ V+38            ; R#19 for the split: SPLIT_LINE + R#23
r5_ride:    equ V+39            ; RI: B's R#5 (the split writes it first), else 0
n_vbl:      equ V+40            ; word: this setting's frames
irq_en:     equ V+42
t_idx:      equ V+43            ; the first wrong byte's record: 0 NO, 1 FL, 2 SW and RI, 3 the source
chain_k:    equ V+44
band_y:     equ V+45
band_h:     equ V+46
dk_a16:     equ V+47
dk_line:    equ V+48            ; word
dk_base:    equ V+50            ; word
e_where:    equ V+52            ; word: the count a wrong byte goes to
bad_exp:    equ V+54
bad_got:    equ V+55
pg_bad:     equ V+56
res_shown:  equ V+57            ; 1: the results page shows (openMSX's checks wait for it)
rnd:        equ V+58            ; word: the DI windows' LFSR
tot_fr:     equ V+60            ; word: frames this run
s_err:      equ V+62            ; word: the source page's wrong bytes
cmd_h:      equ V+64            ; 15 bytes: a command being made
last_cmd:   equ V+80            ; 15 bytes: the command issued last
pal8:       equ V+96            ; 16 bytes: colours 8-15 (the bands')
firsts:     equ V+112           ; 4 x 5: A16 (0FFh: none yet), address lo, hi, expected, read
r5_a:       equ V+132           ; the shown set's R#5 (A), R#5 (B), R#6
r5_b:       equ V+133
r6_v:       equ V+134
bk:         equ V+135           ; the set being built: k + 6, place, R#23
bpos:       equ V+136
br:         equ V+137
n_samp:     equ V+138           ; word: the probe's samples (all runs)
IM2_TAB:    equ 0CD00h
ISR_AT:     equ 0CFCFh
STACK:      equ 0D800h
STATS:      equ 0E000h
CNT:        equ 0E800h
TABR:       equ 0E900h

        org 04000h
        db "AB"
        dw lab
        ds 12, 0
        db "ROM_KON5"           ; (4010h: the mapper's tag, as the game's, for the MSX Pico+)

lab:
        di
        ld sp,STACK
        ld hl,0C000h            ; the RAM zeroed (a real machine powers on with anything in it)
        ld de,0C001h
        ld bc,0F37Fh-0C000h
        ld (hl),0
        ldir
        ld a,(MSXVER)           ; the turbo R: the Z80 (the BIOS's CHGCPU; this lab is timed on it)
        cp 3
        jr c,lb1
        xor a
        call CHGCPU
        di
lb1:    ld hl,firsts            ; (no first wrong byte yet)
        ld de,firsts+1
        ld bc,4*5-1
        ld (hl),0FFh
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
        ld hl,pal_all+16
        ld de,pal8
        ld bc,16
        ldir
        ld a,IM2_TAB/256        ; IM 2 for good (the interrupts on only while a setting runs)
        ld i,a
        im 2
        ld a,(RG9SAV)           ; 212 lines, the machine's own 50/60 Hz
        or 080h
        ld (v_r9),a
        ld a,1                  ; the VDP's id: S#1 bits 1-5 (0 V9938, 2 V9958)
        call rd_status
        rrca
        and 01Fh
        ld (vdp_id),a
        ld hl,RUNS_N
        ld (goal),hl
        ld hl,0ACE1h
        ld (rnd),hl
lab_run:
        ld hl,0
        ld (tot_fr),hl
        call scr_setup
        call run_sets
        jr z,lab_stop           ; (the space bar)
        ld hl,s_err             ; the source page
        ld (e_where),hl
        ld a,3
        ld (t_idx),a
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
        ld (res_shown),a
        ld hl,(runs)
        ld de,RUNS_N
        add hl,de
        ld (goal),hl
        jr lab_run

; --- the screen: SCREEN 5 by the game's registers, the palette, pages 0-1 cleared, the sprites'
; colour tables and patterns, the source page, the display on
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
        call vdp_wait
        call wr_cols
        call wr_pats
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
        db 0,006h               ; G4 (SCREEN 5), no line interrupt
        db 2,R2_P0              ; page 0
        db 5,R5_A0, 11,003h     ; set 0's table A
        db 6,R6_P0
        db 7,000h               ; the border colour 0
        db 8,008h               ; 64K-chip VRAM, the sprites on
        db 12,000h, 13,000h     ; no blinking
        db 15,002h              ; S#2 for the main program's polls (the interrupt routine leaves it so)
        db 18,000h
        db 19,000h
        db 23,000h
        db 0FFh
clr_t:  db 0,0, 0,0, 0,0, 0,0, 0,1, 0,2, 0, 0, 0C0h
scn_clr: db 0,0, 0,0, 0,0, 8,0, 160,0, 248,0, 0, 0, 0C0h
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

wr_cols:                        ; the four colour tables (sets 0 and 1, A and B; 32 entries x 16 rows)
        ld ix,col_t
        ld d,4
wc0:    push de
        ld l,(ix+0)
        ld h,(ix+1)
        ld e,1
        ld c,040h
        call vaddr
        ld c,0                  ; C = the entry
wc1:    ld b,0                  ; B = the row
wc2:    call col_of
        out (VDP_DATA),a
        inc b
        ld a,b
        cp 16
        jr c,wc2
        inc c
        ld a,c
        cp 32
        jr c,wc1
        ld de,3
        add ix,de
        pop de
        dec d
        jr nz,wc0
        ret
col_t:  dw 0EC00h               ; (A16 1) set 0 A: V red
        db 028h
        dw 0E800h               ; set 1 A
        db 028h
        dw 0F800h               ; set 0 B: V green
        db 022h
        dw 0FC00h               ; set 1 B
        db 022h
col_of:                         ; C = the entry, B = the row, (IX+2) V's colour: A = the colour byte
        ld a,c
        cp 2
        jr z,co_v
        jr c,co_p               ; 0-1: the probe
        cp 30
        jr nc,co_p              ; 30-31: the probe
        cp 10
        jr nc,co_k              ; 10-29: parked
        ld a,b                  ; 3-9: the barcodes, row r in (r mod 15) + 1, IC
        cp 15
        jr c,co1
        sub 15
co1:    inc a
        or 020h
        ret
co_v:   ld a,(ix+2)
        ret
co_p:   ld a,00Fh               ; white, IC 0: the only sprites whose collision counts
        ret
co_k:   ld a,02Fh
        ret
wr_pats:                        ; patterns 0-15 into both sets' tables
        ld hl,0F000h
        call wp1
        ld hl,0E000h
wp1:    ld e,1
        ld c,040h
        call vaddr
        ld hl,pat_t
        ld b,128
wp2:    ld a,(hl)
        out (VDP_DATA),a
        inc hl
        nop
        nop
        djnz wp2
        ret
pat_t:  ds 32,0                 ; 0: blank (the parked entries)
        db 0FFh                 ; 4: the probe's, row 0 only (16 pixels)
        ds 15,0
        db 0FFh
        ds 15,0
        ds 32,0FFh              ; 8: a block (V)
        ds 16,0FFh              ; 12: the left 8 pixels (the barcodes)
        ds 16,0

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

; --- the scene (page 0, x 0-159 from line 8): black, the ruler on x 0-15, the barcodes' references
scene:
        call vdp_wait
        ld hl,scn_clr
        call cmd_go
        call vdp_wait
        ld c,8
sn1:    push bc
        ld l,c
        ld h,0
        call line_addr
        ld c,040h
        call vaddr
        pop bc
        call ruler_b
        ld b,8
sn2:    out (VDP_DATA),a        ; (36 T a write: the CPU's slots with the sprites on)
        nop
        nop
        djnz sn2
        inc c
        jr nz,sn1
        ld ix,ref_t
        ld d,7
sn3:    ld b,0
sn4:    push bc
        push de
        ld a,(s_line)
        add a,(ix+0)
        add a,b
        ld l,a
        ld h,0
        call line_addr
        ld a,l
        add a,(ix+1)
        ld l,a
        ld c,040h
        call vaddr
        pop de
        pop bc
        ld a,b                  ; row B's colour, both pixels
        cp 15
        jr c,sn5
        sub 15
sn5:    inc a
        ld e,a
        add a,a
        add a,a
        add a,a
        add a,a
        or e
        ld e,4
sn6:    out (VDP_DATA),a
        nop
        nop
        dec e
        jr nz,sn6
        inc b
        ld a,b
        cp 16
        jr c,sn4
        inc ix
        inc ix
        dec d
        jr nz,sn3
        ret
ref_t:  db 256-14,24, 256-1,32, 256-5,40, 256-9,48, 256-13,56, 256-18,64, 2,72  ; (top - S, byte column)
ruler_b:                        ; C = a line: the ruler's byte (S white, S-2 and S+2 yellow, else grey and
        ld a,(s_line)           ; dark grey by turns)
        cp c
        ld a,0FFh
        ret z
        ld a,(s_line)
        sub 2
        cp c
        jr z,rb1
        add a,4
        cp c
        jr z,rb1
        bit 0,c
        ld a,0EEh
        ret z
        ld a,011h
        ret
rb1:    ld a,0BBh
        ret

; --- the settings (kind, S, the added delay in lines, R#23 0 or scrolling)
sets:   db K_NONE,176,0,0
        db K_FLIP,176,0,0
        db K_SW,176,0,0
        db K_SW,176,1,0
        db K_SW,176,2,0
        db K_SW,176,0,1
        db K_SW,176,1,1
        db K_SW,176,2,1
        db K_SW,128,0,0
        db K_SW,152,0,0
        db K_SW,191,0,0
        db K_SW,196,0,0
        db K_SW,197,0,0
        db K_SW,198,0,0
        db K_RIDE,199,0,0
        db K_RIDE,207,0,0
        db 0FFh
dly_t:  db 1,17,33              ; the delay loop's turns: 9 T, 233 T (a line ~ 228), 457 T

run_sets:                       ; Z: stopped by the space bar (looked at between two settings)
        ld ix,sets
        xor a
        ld (set_i),a
rs1:    ld a,(ix+0)
        cp 0FFh
        jr z,rs_end
        push ix
        call run_set
        pop ix
        call stop_chk
        ret z
        ld de,4
        add ix,de
        ld hl,set_i
        inc (hl)
        jr rs1
rs_end: or 1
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

run_set:                        ; IX -> the setting (the interrupts off)
        ld a,(ix+0)
        ld (kind),a
        cp K_SW
        jr c,rn1
        ld a,2
rn1:    ld (t_idx),a
        ld a,(ix+1)
        ld (s_line),a
        ld a,(ix+2)
        ld (dly),a
        ld a,(ix+3)
        ld (rmode),a
        call draw_bands
        call scene
        call status
        ld a,(dly)              ; the added delay: the switch's loop (P_DLY)
        ld e,a
        ld d,0
        ld hl,dly_t
        add hl,de
        ld a,(hl)
        ld (P_DLY),a
        xor a                   ; both sets' tables for the first displays: the probe from k -6, place 0
        ld (k_nx),a
        ld (pos_nx),a
        ld (r_nx),a
        inc a
        ld (cur_set),a
        call new_set            ; set 0's
        xor a
        ld (cur_set),a
        call new_set            ; set 1's
        ld a,1
        ld (cur_set),a          ; (the first VBL shows set 0; NO keeps set 1)
        ld (phase),a
        call load_cur
        ld hl,0
        ld (n_vbl),hl
        call irq_on
rn2:    call chain_round
        ld a,(stop_req)
        or a
        jr nz,rn3
        ld hl,(n_vbl)
        ld de,FRAMES_N
        or a
        sbc hl,de
        jr c,rn2
rn3:    call irq_off
        ld de,2                 ; the shown page's stray bytes: the setting's second word
        call cnt_ptr
        ld (e_where),hl
        call pg_check
        ld a,(pg_bad)
        or a
        ret z
        jp draw_bands
new_set:                        ; the other set's probe and R#23, its tables A and B built and written
        call next_params
        call build_A
        call put_A
        call build_B
        jp put_B

; --- the tables of a set
load_cur:                       ; the shown set's probe and registers
        ld a,(cur_set)
        ld e,a
        ld d,0
        ld hl,k_of
        add hl,de
        ld a,(hl)
        ld (k_cur),a
        ld hl,pos_of
        add hl,de
        ld a,(hl)
        ld (pos_cur),a
        ld hl,r_of
        add hl,de
        ld a,(hl)
        ld (r_cur),a
        ld hl,r5a_t
        add hl,de
        ld a,(hl)
        ld (r5_a),a
        ld hl,r5b_t
        add hl,de
        ld a,(hl)
        ld (r5_b),a
        ld hl,r6_t
        add hl,de
        ld a,(hl)
        ld (r6_v),a
        ld a,(kind)             ; the first FH's R#5: B (SW), A (NO, FL)
        cp K_SW
        ld a,(r5_a)
        jr c,lc1
        ld a,(r5_b)
lc1:    ld (r5_fh),a
        ld b,0                  ; RI: the split writes B
        ld a,(kind)
        cp K_RIDE
        jr nz,lc2
        ld a,(r5_b)
        ld b,a
lc2:    ld a,b
        ld (r5_ride),a
        ld a,(r_cur)            ; R#19s (R#23 added, as the game's iv_vert): the split's, the first FH's
        ld b,a
        add a,SPLIT_LINE
        ld (r19_sp),a
        ld c,a
        ld a,(kind)
        cp K_RIDE
        ld a,c
        jr z,lc3
        ld a,(s_line)
        sub 2
        add a,b
lc3:    ld (r19_sw),a
        ret
r5a_t:  db R5_A0,R5_A1
r5b_t:  db R5_B0,R5_B1
r6_t:   db R6_P0,R6_P1
regs_frame:                     ; R#19 (the first FH's) before R#23, R#5 (A), R#6
        ld a,(r19_sw)
        out (VDP_CTRL),a
        ld a,080h+19
        out (VDP_CTRL),a
        ld a,(r_cur)
        out (VDP_CTRL),a
        ld a,080h+23
        out (VDP_CTRL),a
        ld a,(r5_a)
        out (VDP_CTRL),a
        ld a,080h+5
        out (VDP_CTRL),a
        ld a,(r6_v)
        out (VDP_CTRL),a
        ld a,080h+6
        out (VDP_CTRL),a
        ret
next_params:                    ; the other set's probe (k, place) and R#23, kept for it and for build_A/B;
        ld a,(cur_set)          ; then the cycle moves on (k -6..+6, then the other place; R#23 + 7)
        xor 1
        ld e,a
        ld d,0
        ld a,(k_nx)
        ld (bk),a
        ld hl,k_of
        add hl,de
        ld (hl),a
        ld a,(pos_nx)
        ld (bpos),a
        ld hl,pos_of
        add hl,de
        ld (hl),a
        ld a,(r_nx)
        ld (br),a
        ld hl,r_of
        add hl,de
        ld (hl),a
        ld a,(k_nx)
        inc a
        cp 13
        jr c,np1
        ld a,(pos_nx)
        xor 1
        ld (pos_nx),a
        xor a
np1:    ld (k_nx),a
        ld a,(rmode)
        or a
        ret z
        ld a,(s_line)           ; R#23 scrolling: past the 40 values from 196 - S, where a row's Y could be
        ld b,a                  ; 216 (the table's end)
        ld a,196
        sub b
        ld b,a
        ld a,(r_nx)
        add a,7
        ld c,a
        sub b
        cp 40
        ld a,c
        jr nc,np2
        ld a,b
        add a,40
np2:    ld (r_nx),a
        ret
build_c:                        ; TABR: the entries both tables share (the rest parked under the display)
        ld a,(br)
        add a,214               ; (parked: lines 215-230, Y never 216)
        cp 216
        jr nz,bc1
        add a,8
bc1:    ld e,a
        ld hl,TABR
        ld b,32
bc2:    ld (hl),e
        inc hl
        ld (hl),0
        inc hl
        ld (hl),0
        inc hl
        ld (hl),0
        inc hl
        djnz bc2
        ld a,256-9              ; V: entry 2, lines S-8..S+7
        ld hl,TABR+8
        ld bc,16*256+8
        call put_ent
        ld de,bar_t             ; the barcodes: entries 3-7
        ld b,5
bc3:    push bc
        ld a,(de)
        inc de
        ld c,a
        ld a,(de)
        inc de
        ld b,a
        ld a,c
        ld c,12
        call put_ent
        pop bc
        djnz bc3
        ret
bar_t:  db 256-15,40, 256-2,56, 256-6,72, 256-10,88, 256-14,104  ; (Y - S, X): rows 14, 1, 5, 9, 13 on S
build_A:
        call build_c
        ld a,256-19             ; the barcode in A only: entry 8, lines S-18..S-3
        ld bc,120*256+12
        ld hl,TABR+32
        jp put_ent
build_B:
        call build_c
        ld a,1                  ; the barcode in B only: entry 9, lines S+2..S+17
        ld bc,136*256+12
        ld hl,TABR+36
        call put_ent
        ld hl,TABR              ; the probe's pair: entries 0-1 (place 0) or 30-31 (place 1)
        ld a,(bpos)
        or a
        jr z,bb2
        ld hl,TABR+120
bb2:    ld a,(bk)
        sub 7                   ; (Y - S = k - 1: pattern row 0 on line S+k)
        ld bc,X_PROBE*256+4
        push af
        call put_ent
        pop af
        jp put_ent
put_ent:                        ; HL -> an entry, A = Y - S, B = X, C = the pattern: Y + R#23; HL + 4
        push de
        ld e,a
        ld a,(s_line)
        add a,e
        ld e,a
        ld a,(br)
        add a,e
        ld (hl),a
        inc hl
        ld (hl),b
        inc hl
        ld (hl),c
        inc hl
        ld (hl),0
        inc hl
        pop de
        ret
put_A:  ld hl,a_attr
        jr put_t
put_B:  ld hl,b_attr
put_t:                          ; TABR into the other set's attribute table (31 T a byte)
        ld a,(cur_set)
        xor 1
        add a,a
        ld e,a
        ld d,0
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld e,1
        ld c,040h
        call vaddr
        ld hl,TABR
        ld bc,08000h+VDP_DATA
pt1:    outi
        jr nz,pt1
        ret
a_attr: dw 0EE00h,0EA00h
b_attr: dw 0FA00h,0FE00h

; --- the interrupts
irq_on:                         ; the line interrupts and the VBL (the first frames' samples dropped)
        di
        ld a,1
        ld (irq_en),a
        ld a,3
        ld (skip_n),a
        xor a
        ld (sw_done),a
        ld (split_done),a
        ld (sw_tail),a
        ld (late_n),a
        call fh_first
        call regs_frame
        ld bc,01600h            ; R#0: G4 + IE1
        call wrreg
        call fh_ack
        ei
        ret
fh_first:                       ; fh_n: the frame's first FH is the switch's (RI: the split's)
        ld a,(kind)
        cp K_RIDE
        ld a,0
        jr nz,ff1
        inc a
ff1:    ld (fh_n),a
        ret
fh_ack:                         ; S#1 read (an FH latched meanwhile acknowledged), S1_GAP turns before the
        ld a,1                  ; next write (the Hotbit's 21/29 us), R#15 2 (the main program's polls)
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a
        in a,(VDP_CTRL)
        ld b,S1_GAP
fa1:    djnz fa1
        ld a,2
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a
        ret
irq_off:                        ; no line interrupts; the VBL's state back (the sprites on, R#23 0, set 0's
        di                      ; table A, colours 8-15)
        xor a
        ld (irq_en),a
        ld bc,00600h
        call wrreg
        call fh_ack
        xor a                   ; S#0 read (the VBL acknowledged), R#15 2 again
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a
        in a,(VDP_CTRL)
        ld a,2
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a
        ld bc,00808h
        call wrreg
        ld bc,00017h
        call wrreg
        ld bc,R5_A0*256+5
        call wrreg
        ld bc,R6_P0*256+6
        call wrreg
        ld bc,00810h
        call wrreg
        ld hl,pal8
        ld bc,01000h+VDP_PAL
        otir
        ret

isr_rom:                        ; (copied to ISR_AT: relative jumps inside it only)
        push af
        ld a,1
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a        ; R#15 = 1
        in a,(VDP_CTRL)         ; S#1 (the read acknowledges FH)
        rrca
        jr c,ir_fh
        push bc                 ; the VBL: S1_GAP turns after that read, then S#0
        ld b,S1_GAP
ir_n:   djnz ir_n
        xor a
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a        ; R#15 = 0
        in a,(VDP_CTRL)         ; S#0: acknowledges the VBL (F) and the collision (C)
        bit 7,a
        jr z,ir_out
        push de
        push hl
        call vbl_work
        pop hl
        pop de
ir_out: ld a,2
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a        ; R#15 = 2: the main program's polls of S#2
        pop bc
        pop af
        ei
        reti
ir_fh:  push bc
        ld a,(fh_n)
        or a
        jr nz,ir_split
        ld b,1                  ; the switch: its first write 115 T (32 us) after the S#1 read
ir_g:   djnz ir_g
ir_dly: ld b,1                  ; (P_DLY: the added delay's turns)
ir_d:   djnz ir_d
        ld a,(r5_fh)
        out (VDP_CTRL),a
        ld a,080h+5
        out (VDP_CTRL),a        ; R#5: table B from here (NO, FL: A again)
        ld a,(r19_sp)
        out (VDP_CTRL),a
        ld a,080h+19
        out (VDP_CTRL),a        ; R#19: the split's line next
        ld a,1
        ld (fh_n),a
        ld (sw_done),a
        ld (sw_tail),a          ; the split's FH if it came meanwhile: taken here (nested), counted late
        ei
        nop
        di
        xor a
        ld (sw_tail),a
        jr ir_out
ir_split:                       ; the HUD's split (SPLIT_LINE): the game's writes
        push hl
        ld a,(r5_ride)          ; RI: R#5 = B first, 32 us after the S#1 read
        or a
        jr z,ir_s0
        nop
        out (VDP_CTRL),a
        ld a,080h+5
        out (VDP_CTRL),a
        ld a,1
        ld (sw_done),a
ir_s0:  ld a,(sw_tail)
        or a
        jr z,ir_s1
        ld hl,late_n
        inc (hl)
ir_s1:  ld b,SPLIT_GAP
ir_s2:  djnz ir_s2
        ld a,022h
        out (VDP_CTRL),a
        ld a,080h+1
        out (VDP_CTRL),a        ; R#1: the display off
        ld a,8
        out (VDP_CTRL),a
        ld a,080h+16
        out (VDP_CTRL),a        ; R#16 = 8
        ld b,SPLIT_DLY
ir_s3:  djnz ir_s3
        ld a,00Ah
        out (VDP_CTRL),a
        ld a,080h+8
        out (VDP_CTRL),a        ; R#8: the sprites off
        ld hl,pal_hud
        ld bc,01000h+VDP_PAL
        otir                    ; the strip's colours 8-15
        ld a,062h
        out (VDP_CTRL),a
        ld a,080h+1
        out (VDP_CTRL),a        ; R#1: the display on
        ld a,(r19_sw)
        out (VDP_CTRL),a
        ld a,080h+19
        out (VDP_CTRL),a        ; R#19: the next frame's first FH (the VBL writes it again)
        xor a
        ld (fh_n),a
        inc a
        ld (split_done),a
        pop hl
        ld a,2
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a        ; R#15 = 2
        pop bc
        pop af
        ei
        reti
ISR_LEN:    equ $-isr_rom
P_DLY:      equ ISR_AT+ir_dly-isr_rom+1

vbl_work:                       ; A = S#0 (the interrupts off): the frame's sample and counts, then the next
        and 020h                ; frame's registers and the other set's tables
        ld c,a                  ; C: the collision (the probe's pair showed)
        ld hl,(n_vbl)
        inc hl
        ld (n_vbl),hl
        ld hl,(tot_fr)
        inc hl
        ld (tot_fr),hl
        ld a,(skip_n)
        or a
        jr z,vw1
        dec a
        ld (skip_n),a
        jr vw3
vw1:    ld a,(kind)
        cp K_SW
        jr c,vw2
        ld a,(sw_done)
        or a
        call nz,rec_probe
vw2:    ld a,(split_done)       ; the split: missed (no FH at its line)
        or a
        jr nz,vw2a
        ld de,6
        call cnt_inc
vw2a:   ld a,(late_n)           ; late (its FH came while the switch's routine ran)
        or a
        jr z,vw3
        ld de,4
        call cnt_inc
vw3:    xor a
        ld (sw_done),a
        ld (split_done),a
        ld (late_n),a
        ld hl,phase
        ld a,(hl)
        xor 1
        ld (hl),a
        jr nz,vw5
        ld a,(kind)             ; phase 0: the next set shows (NO keeps its set)
        or a
        jr z,vw4
        ld a,(cur_set)
        xor 1
        ld (cur_set),a
vw4:    call load_cur
        call regs_frame
        call next_params
        call build_A
        call put_A
        jr vw6
vw5:    call regs_frame         ; phase 1: the same set, R#5 back to A
        call build_B
        call put_B
vw6:    ld a,008h
        out (VDP_CTRL),a
        ld a,080h+8
        out (VDP_CTRL),a        ; R#8: the sprites on (the split put them off)
        ld a,8
        out (VDP_CTRL),a
        ld a,080h+16
        out (VDP_CTRL),a
        ld hl,pal8
        ld bc,01000h+VDP_PAL
        otir                    ; colours 8-15 back
        call fh_first
        ld a,1                  ; an FH latched by the R#19/R#23 changes acknowledged: S#1, then S1_GAP
        out (VDP_CTRL),a        ; turns before the next write (the routine's R#15)
        ld a,08Fh
        out (VDP_CTRL),a
        in a,(VDP_CTRL)
        ld b,S1_GAP
vw7:    djnz vw7
        ret
rec_probe:                      ; C = the collision bit: the frame's sample (frames + 1, hits + C)
        ld a,(set_i)
        call st_ptr
        ld a,(pos_cur)
        or a
        jr z,rp1
        ld de,52
        add hl,de
rp1:    ld a,(k_cur)
        add a,a
        add a,a
        ld e,a
        ld d,0
        add hl,de
        push hl
        call inc_w
        pop hl
        inc hl
        inc hl
        ld a,c
        or a
        call nz,inc_w
        ld hl,n_samp
        jp inc_w
st_ptr:                         ; A = a setting: HL = its probe counts (STATS + 104 x A)
        ld hl,STATS
        or a
        ret z
        ld de,104
        ld b,a
stp1:   add hl,de
        djnz stp1
        ret
cnt_ptr:                        ; HL = the setting's counter at offset DE (CNT + 8 x set_i + DE)
        ld a,(set_i)
        add a,a
        add a,a
        add a,a
        ld l,a
        ld h,CNT/256
        add hl,de
        ret
cnt_inc:
        call cnt_ptr
        jp inc_w

; --- the commands: the chains (LAB 5's), with the DI windows
chain_round:                    ; CHAIN_N copies of 240 x 64 (each 4 bands of 16 lines): the source to D1,
        xor a                   ; D1 to D2, D2 to D1, ...; the last (into D2) checked
        ld (chain_k),a
        ld a,16
        ld (band_h),a
chr1:   xor a
        ld (band_y),a
chr2:   call chain_cmd
        call band_cmd
        call cw_wait
        ld hl,cmd_h
        call cmd_go
        call band_next
        jr c,chr2
        ld hl,chain_k
        inc (hl)
        ld a,(hl)
        cp CHAIN_N
        jr c,chr1
        call cw_wait
        ld de,0                 ; its wrong bytes: the setting's first word
        call cnt_ptr
        ld (e_where),hl
        di
        ld a,3                  ; (the check holds the interrupts off: the next frames' samples dropped;
        ld (skip_n),a           ; table A shown meanwhile)
        ld a,(r5_a)
        out (VDP_CTRL),a
        ld a,080h+5
        out (VDP_CTRL),a
        ld hl,D2_LINE
        call dst_check
        ld a,3
        ld (skip_n),a
        ei
        ret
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

cw_wait:                        ; the command's end (S#2's CE: R#15 is 2 outside the interrupt routine),
        call jitter             ; with the DI windows; the space bar latched
        in a,(VDP_CTRL)
        rrca
        jr c,cw_wait
        call space_down
        ret nz
        ld a,1
        ld (stop_req),a
        ret
vdp_wait:                       ; (the interrupts off)
        in a,(VDP_CTRL)
        rrca
        jr c,vdp_wait
        ret
jitter:                         ; the interrupts off for 10-60 T (0-10 nops) at a random place
        ld hl,(rnd)
        add hl,hl
        jr nc,jt1
        ld a,l
        xor 02Dh
        ld l,a
jt1:    ld (rnd),hl
        ld a,h
        and 7
        ld e,a
        ld a,h
        rrca
        rrca
        rrca
        rrca
        and 3
        add a,e
        ld e,a
        ld d,0
        ld hl,jt_end
        or a
        sbc hl,de
        di
        jp (hl)
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
jt_end: ei
        ret
cmd_go:                         ; HL -> 15 bytes for R#32-R#46 (the VDP idle), kept in last_cmd; R#17 with
        ld de,last_cmd          ; the interrupts off, the 15 writes with them as the setting has them
        ld bc,15
        ldir
        ld hl,last_cmd
        di
        ld a,32
        out (VDP_CTRL),a
        ld a,080h+17
        out (VDP_CTRL),a
        ld a,(irq_en)
        or a
        jr z,cg1
        ei
cg1:    ld bc,0F00h+VDP_IND
        otir
        ret

; HL = the first line of a 240 x 64 area: against g, the wrong bytes counted at (e_where) (the
; interrupts off)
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
pg_check:                       ; page 0's bands on x 160-255, lines 8-211 (interrupts off): pg_bad 1 when
        di                      ; one was wrong
        xor a
        ld (pg_bad),a
        ld c,8
pk1:    push bc
        ld l,c
        ld h,0
        call line_addr
        ld a,l
        or 80
        ld l,a
        ld c,0
        call vaddr
        pop bc
        ld a,c
        rrca
        rrca
        rrca
        rrca
        and 00Fh
        call band_byte
        ld d,a
        ld b,48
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
inc_w:                          ; (HL) word + 1, kept at FFFFh; DE, A lost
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
rec_first:                      ; E:HL = the address, bad_exp, bad_got: the group's first wrong byte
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

; --- the VDP
wrreg:                          ; B = value, C = register (interrupts off, the caller's)
        ld a,b
        out (VDP_CTRL),a
        ld a,c
        or 080h
        out (VDP_CTRL),a
        ret
rd_status:                      ; A = a status register: its value (S1_GAP turns, then R#15 0; interrupts
        out (VDP_CTRL),a        ; off)
        ld a,08Fh
        out (VDP_CTRL),a
        in a,(VDP_CTRL)
        push af
        ld b,S1_GAP
rd1:    djnz rd1
        xor a
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a
        pop af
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

; --- text, without the BIOS: its font (CGTABL), the left six pixels of a glyph, colour 15 on 0, 42
; columns; tx_base the first line (0: the status line in page 0, 256: the results in page 1)
status:                         ; "LAB6 V9938 R001/002 T05 S176 D1 RS SW" (interrupts off)
        di
        ld hl,0
        ld (tx_base),hl
        xor a
        call row0
        ld hl,s_stat
        call puts
        ld hl,s_v38
        ld a,(vdp_id)
        or a
        jr z,st0
        ld hl,s_v58
st0:    call puts
        ld hl,s_run
        call puts
        ld hl,(runs)
        inc hl
        call dec3
        ld a,'/'
        call putc
        ld hl,(goal)
        call dec3
        ld hl,s_set
        call puts
        ld a,(set_i)
        inc a
        ld l,a
        ld h,0
        call dec2
        ld hl,s_s
        call puts
        ld a,(s_line)
        ld l,a
        ld h,0
        call dec3
        ld hl,s_d
        call puts
        ld a,(dly)
        add a,'0'
        call putc
        ld hl,s_r
        call puts
        ld a,(rmode)
        or a
        ld a,'0'
        jr z,st1
        ld a,'S'
st1:    call putc
        ld a,' '
        call putc
        ld a,(kind)
        add a,a
        ld e,a
        ld d,0
        ld hl,kind_s
        add hl,de
        ld a,(hl)
        call putc
        inc hl
        ld a,(hl)
        jp putc
row0:   ld (tx_row),a           ; A = a row: the text there, column 0
        xor a
        ld (tx_col),a
        ret
puts:                           ; HL -> a string ending in 0 (BC, DE kept)
        ld a,(hl)
        inc hl
        or a
        ret z
        call putc
        jr puts
putc:                           ; A = a character; every register kept (interrupts off)
        push af
        push bc
        push de
        push hl
        call draw_char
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
dec3:   ld de,100               ; HL < 1000: 3 digits
        call dec_d
dec2:   ld de,10                ; HL < 100: 2 digits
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
        ld bc,00017h            ; R#23 0
        call wrreg
        ld bc,03F02h            ; page 1 shown
        call wrreg
        ld bc,06201h            ; the display on
        call wrreg
        ld hl,256
        ld (tx_base),hl
        xor a
        call row0
        ld hl,s_title
        call puts
        ld a,(vdp_id)
        call hex2
        ld hl,s_runs
        call puts
        ld hl,(runs)
        call dec3
        ld a,1
        call row0
        ld hl,s_head
        call puts
        ld ix,sets
        xor a
        ld (set_i),a
sh1:    ld a,(ix+0)
        cp 0FFh
        jr z,sh2
        call set_line
        ld de,4
        add ix,de
        ld hl,set_i
        inc (hl)
        jr sh1
sh2:    ld a,2+NSET
        call row0
        ld hl,s_q3
        call puts
        ld iy,firsts
        ld c,0
sh3:    ld a,c
        add a,3+NSET
        call row0
        push bc
        ld a,c
        add a,a
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,s_grp
        add hl,de
        call puts
        pop bc
        push bc
        ld e,0
        call grp_sum
        call dec5
        ld a,' '
        call putc
        pop bc
        push bc
        ld e,2
        call grp_sum
        call dec5
        ld a,' '
        call putc
        call sh_first
        ld de,5
        add iy,de
        pop bc
        inc c
        ld a,c
        cp 3
        jr c,sh3
        ld a,6+NSET
        call row0
        ld hl,s_src
        call puts
        ld hl,(s_err)
        call dec5
        ld a,' '
        call putc
        call sh_first           ; (IY: the source page's record)
        ld a,7+NSET
        call row0
        ld hl,s_fr
        call puts
        ld hl,(tot_fr)
        call dec5
        ld hl,s_samp
        call puts
        ld hl,(n_samp)
        call dec5
        ld a,25
        call row0
        ld hl,s_done
        call puts
        ld a,1
        ld (res_shown),a
sw1:    call space_down         ; the results stay: the space bar up, down, up again
        jr z,sw1
sw2:    call space_down
        jr nz,sw2
sw3:    call space_down
        jr z,sw3
        ret
set_line:                       ; IX -> the setting (set_i): "NN SSS DRK" and the shares, place 0 and 1,
        ld a,(set_i)            ; k -6..+6 ('-' no sample, '0' never, '1'-'9' ninths, '*' always), then
        add a,2                 ; E (wrong bytes: C the copies, P the page, B both, . none), L (splits
        call row0               ; late), M (missed): 0-9, + over 9
        ld a,(set_i)
        inc a
        ld l,a
        ld h,0
        call dec2
        ld a,' '
        call putc
        ld l,(ix+1)
        ld h,0
        call dec3
        ld a,' '
        call putc
        ld a,(ix+2)
        add a,'0'
        call putc
        ld a,(ix+3)
        or a
        ld a,'0'
        jr z,sl1
        ld a,'S'
sl1:    call putc
        ld e,(ix+0)
        ld d,0
        ld hl,kind_c
        add hl,de
        ld a,(hl)
        call putc
        ld a,(set_i)
        call st_ptr
        ld b,2
sl2:    push bc
        ld a,' '
        call putc
        ld b,13
sl3:    push bc
        push hl
        call share_ch
        call putc
        pop hl
        ld de,4
        add hl,de
        pop bc
        djnz sl3
        pop bc
        djnz sl2
        ld a,' '
        call putc
        ld de,0
        call cnt_ptr
        ld a,(hl)
        inc hl
        or (hl)
        inc hl
        ld c,a
        ld a,(hl)
        inc hl
        or (hl)
        ld b,a
        ld a,c
        or a
        ld a,'.'
        jr z,sl4
        ld a,'C'
sl4:    ld c,a
        ld a,b
        or a
        ld a,c
        jr z,sl5
        cp '.'
        ld a,'P'
        jr z,sl5
        ld a,'B'
sl5:    call putc
        ld de,4
        call cnt_ptr
        call digit_w
        ld de,6
        call cnt_ptr
        jp digit_w
share_ch:                       ; HL -> (frames, hits): A = the share's character
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld a,d
        or e
        ld a,'-'
        ret z
        ld a,h
        or l
        ld a,'0'
        ret z
        push hl
        or a
        sbc hl,de
        pop hl
        ld a,'*'
        ret z
        ld c,0                  ; C:HL = 9 x hits
        push de
        ld d,h
        ld e,l
        add hl,hl
        rl c
        add hl,hl
        rl c
        add hl,hl
        rl c
        add hl,de
        jr nc,sc1
        inc c
sc1:    pop de
        ld b,'1'
sc2:    or a                    ; '1' + floor(9 x hits / frames)
        sbc hl,de
        ld a,c
        sbc a,0
        ld c,a
        jr c,sc3
        inc b
        jr sc2
sc3:    ld a,b
        ret
digit_w:                        ; HL -> a word: '0'-'9', '+' over 9
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld a,h
        or a
        ld a,'+'
        jp nz,putc
        ld a,l
        cp 10
        ld a,'+'
        jp nc,putc
        ld a,l
        add a,'0'
        jp putc
grp_sum:                        ; C = a group (0 NO, 1 FL, 2 SW and RI), E = a counter's offset (0 the copies,
        ld hl,0                 ; 2 the page): HL = its sum over the group's settings (FFFFh at most)
        ld ix,sets
        ld b,0
gs1:    ld a,(ix+0)
        cp 0FFh
        ret z
        cp K_SW
        jr c,gs2
        ld a,2
gs2:    cp c
        jr nz,gs3
        push de
        push hl
        ld a,b
        add a,a
        add a,a
        add a,a
        add a,e
        ld l,a
        ld h,CNT/256
        ld e,(hl)
        inc hl
        ld d,(hl)
        pop hl
        add hl,de
        pop de
        jr nc,gs3
        ld hl,0FFFFh
gs3:    inc ix
        inc ix
        inc ix
        inc ix
        inc b
        jr gs1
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
s_stat:     db "LAB6 ",0
s_v38:      db "V9938",0
s_v58:      db "V9958",0
s_run:      db " R",0
s_set:      db " T",0
s_s:        db " S",0
s_d:        db " D",0
s_r:        db " R",0
kind_s:     db "NOFLSWRI"
kind_c:     db "NFSR"
s_title:    db "LAB 6 (ROBOCOP ARCADE)  VDP ",0
s_runs:     db "  RUNS ",0
s_head:     db "NO   S DRK -6    0    +6 -6    0    +6 ELM",0
s_q3:       db "       COPY  PAGE0 FIRST WRONG",0
s_grp:      db "NONE   ",0
            db "FLIP   ",0
            db "SWITCH ",0
s_src:      db "SOURCE ",0
s_fr:       db "FRAMES (LAST RUN) ",0
s_samp:     db "  SAMPLES ",0
s_done:     db "DONE. SPACE BAR: 2 MORE RUNS",0

        if $ > 08000h
        error "msx/lab6.asm: over 16 KiB"
        endif
        ds 08000h-$, 0FFh
