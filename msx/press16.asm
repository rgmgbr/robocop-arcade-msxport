; msx/press16.asm (included by msx/far16.asm, run from FAR16 at A000h through msx/isr.asm fx_far; F7t3c, for FAR5's
; room): map 4's presses' wants and bands, moved whole from msx/pressvdp.asm (its header says what they do). FAR5's
; pm_need sets PMJ (the press) and PMB, PMB+2 (msx/liftvdp.asm lv_page: the map x the page holds) and calls
; pm_need16 here: NZ when the press wants a job (PMJ set, the lift's job box LVD+13-17 on its region); FAR5 then
; checks what stands over it (lv_obst) and the scroll (bksc_h), and takes the first band through pm_band16. The
; job's steps (FAR5) take each next band through pm_band16. Nothing here maps a bank or calls FAR5.
x_pm_need16:                    ; PMJ = a press, PMB, PMB+2 its page's map x: NZ when it wants a job (IX, IY: its
                                ; logic and state)
        call pm_ixy
        ld l,(ix+PR_Y)
        ld h,(ix+PR_Y+1)
        ld (PMJ+1),hl
        ld a,(ix+0)
        dec a
        cp 4
        jr c,pn_live
        ld a,(iy+2)             ; (not spawned, or gone: every cell drawn back to the tiles alone; F7t3f: the gantry's
        or a                    ; rows too, from its "with" tiles, msx/press.asm sps_gone: its cells' job copies only
        ret z                   ; the cells whose tile changes, and the platform in the open middle stayed)
        ld b,a
        ld l,(iy+3)
        ld h,(iy+4)
        ld a,l
        or h
        jr z,pn_none
        ld (PMJ+7),hl
        ld a,b
        call pm_hull
        ld l,(iy+0)
        ld h,(iy+1)
        ld (PMJ+1),hl
        xor a
        ld (PMJ+3),a            ; (neither part)
        ld (PMJ+9),a
        ld (PMJ+10),a
        ld (PMJ+11),a
        jp pm_k0
pn_none:
        xor a
        ld (iy+2),a
        ld (iy+3),a
        ld (iy+4),a
        ret
pn_live:
        call pm_cols            ; B = the columns wanted
        push bc
        call pm_rows            ; HL = the rows wanted
        pop bc
        ld a,(iy+2)             ; the cells drawn, still wanted
        and b
        ld (iy+2),a
        ld a,(iy+3)
        and l
        ld (iy+3),a
        ld a,(iy+4)
        and h
        ld (iy+4),a
        or (iy+3)
        jr z,pnl0
        ld a,(iy+2)
        or a
        jr nz,pnl1
pnl0:
        call pn_none
pnl1:
        ld a,3
        ld (PMJ+3),a            ; (both parts)
        ld a,(iy+2)
        or a
        jr z,pn_new
        ld (PMJ+9),a
        push hl
        ld e,(iy+0)             ; the y changed?
        ld d,(iy+1)
        ld hl,(PMJ+1)
        or a
        sbc hl,de
        jr z,pnl3
        ld a,(iy+2)             ; (SPAWN5b) columns wanted, not drawn, while the y changed: one sweep over every
        cpl                     ; column wanted at the new y. Kind 1 covers the columns drawn only, so a press that
        and b                   ; moved as its columns scrolled in (LIFT1: spawned off the right edge) kept them
        jr z,pnl2               ; undrawn until it stopped (SPAWN5's map 4 runs: press 1 at 00001 for 13 s)
        pop hl                  ; (the rows wanted)
        ld a,b
        push hl
        call pm_hull
        pop hl
        ld (PMJ+7),hl
        ld (PMJ+10),hl
        call pm_hmask
        ld (PMJ+9),a
        jr pm_k0
pnl2:
        ld de,16                ; (by 16 px at most: the platform's band and the caps'; more: a sweep)
        add hl,de
        ld de,33
        or a
        sbc hl,de
        pop hl
        sbc a,a                 ; (FFh: within 16 px)
        push af
        ld a,(iy+2)
        call pm_hull
        ld l,(iy+3)
        ld h,(iy+4)
        ld (PMJ+10),hl
        pop af
        or a
        jr nz,pn_k1
        ld (PMJ+7),hl
        jr pm_k0
pnl3:
        pop hl
pn_new:                         ; columns wanted, not drawn: swept over the rows wanted
        ld a,(iy+2)
        cpl
        and b
        jr z,pn_rows
        push hl
        call pm_hull
        pop hl
        ld (PMJ+7),hl
        ld a,(iy+2)
        or a
        jr z,pnn1
        ld l,(iy+3)             ; (some drawn: their rows kept)
        ld h,(iy+4)
pnn1:
        ld (PMJ+10),hl
        call pm_hmask
        or (iy+2)
        ld (PMJ+9),a
        jr pm_k0
pn_rows:                        ; rows wanted, not drawn: swept over the columns drawn
        ld a,(iy+2)
        or a
        ret z
        ld a,(iy+3)
        cpl
        and l
        ld e,a
        ld a,(iy+4)
        cpl
        and h
        ld d,a
        or e
        ret z
        ld (PMJ+7),de
        ld a,(iy+3)
        or l
        ld (PMJ+10),a
        ld a,(iy+4)
        or h
        ld (PMJ+11),a
        ld a,(iy+2)
        ld (PMJ+9),a
        call pm_hull
pm_k0:
        xor a
        jr pm_start
pn_k1:
        ld a,1
pm_start:                       ; A = the kind: PMJ set, the lift's job box on the press's region (lv_obst's)
        ld (PMJ+4),a
        xor a
        ld (PMJ+12),a
        ld l,(ix+PR_X)
        ld h,(ix+PR_X+1)
        ld de,-39-256           ; (the map x: the arcade's x - 256)
        add hl,de
        ld (LVD+13),hl
        ld a,544&255
        ld (LVD+15),a
        ld a,80
        ld (LVD+16),a
        ld a,208
        ld (LVD+17),a
        or a                    ; (A = 208: NZ, a job wanted)
        ret

pm_ixy:                         ; IX -> PMJ's press's logic, IY -> its state
        ld a,(PMJ)
        ld ix,PRS
        ld iy,PMS
        or a
        ret z
        ld ix,PRS+PR_LEN
        ld iy,PMS+5
        ret


pm_hull:                        ; A = columns (bits 0-4, some set): PMJ+5 and +6 = the first's and the last's
        ld c,a
        ld b,0
        ld e,0FFh
phl1:
        srl c
        jr nc,phl2
        ld d,b
        ld a,e
        inc a
        jr nz,phl2
        ld e,b
phl2:
        inc b
        ld a,c
        or a
        jr nz,phl1
        ld a,e
        ld (PMJ+5),a
        ld a,d
        ld (PMJ+6),a
        ret
pm_hmask:                       ; A = the bits of columns PMJ+5 to PMJ+6
        ld a,(PMJ+5)
        ld b,a
        ld a,(PMJ+6)
        sub b
        inc a
        ld c,a
        xor a
phm1:
        scf
        rla
        dec c
        jr nz,phm1
        inc b
phm2:
        dec b
        ret z
        add a,a
        jr phm2

pm_cols:                        ; IX -> a press: B = its tile columns the page holds whole (PMB = the first map x
                                ; held, PMB+2 past the last: lv_page's, set by FAR5; PMB spent)
        ld l,(ix+PR_X)
        ld h,(ix+PR_X+1)
        ld de,-39-256           ; (the map x: the arcade's x - 256)
        add hl,de               ; HL = column 0's map x
        ld bc,0105h             ; B = its bit, C = the columns
        xor a
        ld (PMB+4),a
pcl1:
        ld de,(PMB)
        or a
        sbc hl,de
        add hl,de
        jr c,pcl2               ; (left of the first)
        push hl
        ld de,16
        add hl,de
        ld de,(PMB+2)
        or a
        sbc hl,de
        pop hl
        jr z,pcl1a
        jr nc,pcl2              ; (its right past the last)
pcl1a:
        ld a,(PMB+4)
        or b
        ld (PMB+4),a
pcl2:
        ld de,16
        add hl,de
        sla b
        dec c
        jr nz,pcl1
        ld a,(PMB+4)
        ld b,a
        ret

pm_rows:                        ; HL = the map rows 34-46 the view's lines meet (bit k: row 34 + k), row 40 never
        ld hl,(v_eby)           ; (F7t3d, the cost: the rows of the view's first and last lines, not a test of
        ld de,7                 ; each row; it was 0.9 % of the Expert's CPU on the presses' stretch)
        add hl,de               ; the view's first line
        push hl
        ld de,PLAY_H-1
        add hl,de               ; its last
        call prw_r
        ld c,a                  ; C = the last's row index
        pop hl
        call prw_r
        ld b,a                  ; B = the first's
        ld hl,0
        bit 7,c
        ret nz                  ; (the view above row 34: none)
        ld a,c
        cp 13
        jr c,prr1
        ld c,12
prr1:
        bit 7,b
        jr z,prr2
        ld b,0
prr2:
        ld a,c
        sub b
        ret c                   ; (the view below row 46: none)
        inc a
        ld e,a                  ; E = the rows
        inc b
        ld hl,1
prr3:
        dec b
        jr z,prr4
        add hl,hl
        jr prr3
prr4:                           ; HL = the first's bit
        ld bc,0
prr5:
        ld a,c
        or l
        ld c,a
        ld a,b
        or h
        ld b,a
        add hl,hl
        dec e
        jr nz,prr5
        ld h,b
        ld l,c
        res 6,l                 ; (row 40)
        ret
prw_r:                          ; HL = a map line: A = its row - 34 (FFh above row 34, 13 under row 46)
        srl h
        rr l
        srl h
        rr l
        srl h
        rr l
        srl h
        rr l
        ld a,h
        or a
        jr nz,prw_big
        ld a,l
        sub 34
        jr c,prw_up
        cp 13
        ret c
prw_big:
        ld a,13
        ret
prw_up:
        ld a,0FFh
        ret

pm_in:                          ; C = a column, HL -> a first and a last column: C when outside them
        ld a,c
        cp (hl)
        ret c
        inc hl
        ld a,(hl)
        cp c
        ret
pm_bit:                         ; A = a row index (0-15), HL = rows: NZ when HL holds it (A, B spent)
        push hl
        or a
        jr z,pbt2
        ld b,a
pbt1:
        srl h
        rr l
        djnz pbt1
pbt2:
        bit 0,l
        pop hl
        ret

; --- the bands
pm_band:                        ; the job's next band (PMB): C when one; NC when none is left
        call pm_ixy
        xor a
        ld (PMB+5),a
        ld (PMB+6),a
        ld (PMB+7),a
        ld a,(PMJ+4)
        or a
        jr z,pb_k0
pb_k1:                          ; kind 1 (cursor 0: the platform's band, 1 and 2: column 0's and column 4's cap)
        ld a,(PMJ+12)
        cp 3
        ret nc
        inc a
        ld (PMJ+12),a
        dec a
        jr nz,pb_cap
        ld de,-15               ; (the platform's rows 112-127: y - 15 to y)
        ld bc,1
        call pb_span
        ld a,(PMJ+5)
        ld (PMB+3),a
        ld a,(PMJ+6)
        ld (PMB+4),a
        ld de,7*256+12          ; (rows 41-46)
        call pb_clip
        jr nc,pb_k1
        ret
pb_cap:
        ld c,0
        dec a
        jr z,pbc1
        ld c,4
pbc1:
        ld hl,PMJ+5             ; (that column in the job's?)
        call pm_in
        jr c,pb_k1
        ld a,c
        ld (PMB+3),a
        ld (PMB+4),a
        ld de,-118              ; (the caps' rows 9-15: y - 118 to y - 112)
        ld bc,-111
        call pb_span
        ld de,0*256+5           ; (rows 34-39)
        call pb_clip
        jr nc,pb_k1
        ret
pb_k0:                          ; kind 0, the sweep. Its cursor: 0-5 column 0's rows 34-39, 6-11 column 4's,
        ld a,(PMJ+12)           ; 12-17 rows 41-46 over the job's columns, 18 the end
        cp 18
        ret nc
        ld c,a
        ld b,0                  ; B = the group's first cursor, E = its first row index, D = its column (FFh: the
        ld e,0                  ; job's)
        ld d,0
        cp 6
        jr c,pk1
        ld b,6
        ld d,4
        cp 12
        jr c,pk1
        ld b,12
        ld e,7
        ld d,0FFh
        jr pk2                  ; (F7t3f: the tiles alone too, a gone press's)
pk1:
        push bc
        ld c,d                  ; (a cap's column in the job's?)
        ld hl,PMJ+5
        call pm_in
        pop bc
        jp c,pk_next
pk2:
        ld a,c                  ; the row index: cursor - B + E
        sub b
        add a,e
        ld hl,(PMJ+7)
        push bc
        call pm_bit
        pop bc
        jp z,pk_skip
        ld a,d                  ; (a cap's rows: from the cap's row down)
        cp 0FFh
        jr z,pk2c
        push de
        call pm_ixy             ; (the higher of the y drawn, if any, and the job's: the old cap's rows too)
        ld hl,(PMJ+1)
        ld e,l
        ld d,h
        ld a,(iy+2)
        or a
        jr z,pk2b
        ld e,(iy+0)
        ld d,(iy+1)
pk2b:
        or a
        sbc hl,de
        add hl,de
        jr c,pk2a
        ex de,hl
pk2a:
        ld de,-118
        add hl,de
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        pop de
        ld a,c
        sub b
        add a,34                ; (this row)
        cp h                    ; (the cap's: (y - 118) / 16)
        jr c,pk_skip
        jr pk3
pk2c:                           ; (F7t3d) rows 41-46: none under the press's bottom (its y, and the y drawn if any):
        push bc                 ; no part of it lies there, the tiles shown are its picture (the first sweep of a
        push de                 ; press just spawned at its top, y 671, drew rows 42-46 for nothing: the lag after
        ld a,c                  ; it first appears)
        sub b
        add a,e
        call pk_low
        pop de
        pop bc
        jp c,pk_end
pk3:
        ld a,c                  ; the band: this row, and the next if swept and in the group
        sub b
        add a,e
        add a,34
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld (PMB),hl
        ld a,16
        ld (PMB+2),a
        ld a,d
        cp 0FFh
        jr nz,pk4
        ld a,(PMJ+5)
        ld (PMB+3),a
        ld a,(PMJ+6)
        jr pk5
pk4:
        ld (PMB+3),a
pk5:
        ld (PMB+4),a
        inc c
        ld a,c
        sub b
        cp 6
        jr nc,pk6
        add a,e
        ld hl,(PMJ+7)
        push bc
        call pm_bit
        pop bc
        jr z,pk6
        inc c
        ld a,32
        ld (PMB+2),a
pk6:
        ld a,c
        ld (PMJ+12),a
        scf
        ret
pk_skip:
        inc c
        ld a,c
        ld (PMJ+12),a
        jp pb_k0
pk_next:
        ld a,b
        add a,6
        ld (PMJ+12),a
        jp pb_k0
pk_end:
        ld a,18
        ld (PMJ+12),a
        or a
        ret

pk_low:                         ; (F7t3d) A = a row index (row 34 + A): C when its first line lies under the press's
        add a,34                ; bottom (the larger of PMJ's y and the y drawn, if any; IY: its state)
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        push hl
        ld hl,(PMJ+1)
        ld a,(iy+2)
        or a
        jr z,pkl1
        ld e,(iy+0)
        ld d,(iy+1)
        or a
        sbc hl,de
        add hl,de
        jr nc,pkl1
        ex de,hl
pkl1:
        pop de
        or a
        sbc hl,de               ; (C: the bottom above the row's first line)
        ret

pb_span:                        ; DE, BC = a part's first line and past its last from y: PMB = the lines from the
        push bc                 ; smaller of the y drawn and the job's to the larger
        ld l,(iy+0)
        ld h,(iy+1)
        ld bc,(PMJ+1)
        or a
        sbc hl,bc
        add hl,bc
        jr c,pbs1               ; (HL = the y drawn, the smaller)
        push hl
        ld h,b
        ld l,c
        pop bc                  ; (HL = the job's, BC = the y drawn)
pbs1:
        add hl,de
        ld (PMB),hl
        ex de,hl                ; DE = the first line
        pop hl
        add hl,bc               ; past the last
        or a
        sbc hl,de
        ld a,l
        ld (PMB+2),a
        ret
pb_clip:                        ; D, E = a zone's first and last row index: the band cut to the rows drawn there
        ld hl,(PMJ+10)          ; (PMJ+10); C when some line is left
        ld c,0FFh               ; C = the first drawn, B' the last
        ld a,d
pcp1:
        push af
        push bc
        call pm_bit
        pop bc
        jr z,pcp2
        pop af
        push af
        ld b,a                  ; (the last so far)
        inc c
        jr nz,pcp1b
        ld c,a                  ; (the first)
        jr pcp2
pcp1b:
        dec c
pcp2:
        pop af
        inc a
        cp e
        jr z,pcp1
        jr c,pcp1
        ld a,c
        inc a
        ret z                   ; (none: NC, Z)
        ld a,c                  ; the drawn rows' lines: from 16 x (34 + first) to 16 x (35 + last)
        add a,34
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ex de,hl                ; DE = their first line
        ld a,b
        add a,35
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        push hl                 ; (SP) = past their last
        ld hl,(PMB)             ; the band's first: the later of the two
        or a
        sbc hl,de
        add hl,de
        jr nc,pcp3
        ex de,hl
pcp3:
        ex de,hl                ; DE = the first line
        ld a,(PMB+2)            ; the band's past-last: the sooner
        ld hl,(PMB)
        add a,l
        ld l,a
        jr nc,pcp4
        inc h
pcp4:
        pop bc
        or a
        sbc hl,bc
        add hl,bc
        jr c,pcp5
        ld h,b
        ld l,c
pcp5:
        ld (PMB),de
        or a
        sbc hl,de               ; the lines
        jr c,pcp_no
        jr z,pcp_no
        ld a,l
        ld (PMB+2),a
        scf
        ret
pcp_no:
        or a                    ; (NC: no lines left)
        ret

x_pm_bmc16:                     ; (F7t3e, from msx/pressvdp.asm pm_bmc) the band into the crates' explosion's cache where it
        ld a,(ED_PH+2)          ; meets its box (msx/boom.asm: the cache at BM_CX of BM_Y, the box at bm_x, bm_y), so
        or a                    ; that its pictures over the cache, and the cache put back at its end, hold the press:
        ret z                   ; C with cmd_p's LMMM set but its command (NC: none)
        call pm_bmbox
        ret nc
        ld hl,PM_BMS
        set 7,(hl)
        scf
        ret
x_pm_bmo16:                     ; (F7t3h, from msx/pressvdp.asm pm_bmo) the explosion's picture on the pages (bm_df 1-6)
        ld a,(ED_PH+2)          ; over the band in the scratch where they meet, after the band went into its cache
        cp 2                    ; (pm_bmc) and before the band goes onto the pages: a press's job no longer takes the
        jp nz,pbc_no            ; explosion off the pages until its end (F7t3g's 293 px: press 0's gone job, 5 ticks
        ld a,(ED_PH+9)          ; over the kill's explosion on the HB-F1XDJ). C with cmd_p's LMMM set but its command
        dec a                   ; (TIMP): from the picture's part to the scratch
        cp 6
        jp nc,pbc_no
        push af
        call pm_bmbox
        pop bc                  ; (B = bm_df - 1; F as pm_bmbox left it)
        ret nc
        ld a,(cmd_p+4)          ; (the cache's x: BM_CX + the box's column; the picture's: (bm_df - 1) * BM_W + it)
        sub BM_CX
        ld c,a
        ld a,b
        or a
        ld a,0
        jr z,pbo2
pbo1:
        add a,BM_W
        djnz pbo1
pbo2:
        add a,c
        ld b,a
        ld a,(cmd_p)            ; (DX: the scratch's x)
        ld (cmd_p+4),a
        ld a,b
        ld (cmd_p),a
        ld hl,(cmd_p+2)         ; (SY <-> DY: the picture and the cache share BM_Y's lines)
        ld de,(cmd_p+6)
        ld (cmd_p+2),de
        ld (cmd_p+6),hl
        scf
        ret
pm_bmbox:                       ; (F7t3h: x_pm_bmc16's) C when the band meets the explosion's box: cmd_p's SX, SY (the
        ld a,(PMB)              ; scratch), DX, DY (the cache), NX, NY. The lines: the band's first page line -
        ld hl,ED_PH+5           ; the box's
        sub (hl)
        ld c,a
        ld a,(PMB+2)
        ld d,a
        ld e,BM_H
        call pm_ov
        ret nc
        ld (cmd_p+10),a         ; NY
        ld a,h
        add a,PM_SY&255
        ld (cmd_p+2),a
        ld a,PM_SY/256
        ld (cmd_p+3),a
        ld a,l
        ld bc,BM_Y
        add a,c
        ld (cmd_p+6),a
        ld a,b
        adc a,0
        ld (cmd_p+7),a
        call pm_ixy             ; the columns: the band's first map x - the box's (within -128..127, else apart)
        ld a,(PMB+3)
        add a,a
        add a,a
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld l,(ix+PR_X)
        ld h,(ix+PR_X+1)
        add hl,de
        ld de,-39-256
        add hl,de
        ld de,(ED_PH+3)
        or a
        sbc hl,de
        ld a,l
        add a,128
        ld a,h
        adc a,0
        jp nz,pbc_no
        ld c,l
        ld a,(PMB+3)
        ld b,a
        ld a,(PMB+4)
        sub b
        inc a
        add a,a
        add a,a
        add a,a
        add a,a
        ld d,a
        ld e,BM_W
        call pm_ov
        ret nc
        ld (cmd_p+8),a          ; NX
        ld a,BM_CX
        add a,l
        ld (cmd_p+4),a          ; DX
        ld a,(PMB+3)
        add a,a
        add a,a
        add a,a
        add a,a
        add a,PM_SX
        add a,h
        ld (cmd_p),a            ; SX
        scf
        ret
pbc_no:
        or a
        ret
pm_ov:                          ; (F7t3e) C = A's start - B's start (mod 256), D = A's length, E = B's (both under 128):
        ld a,c                  ; C when they meet, with H = the first place met in A, L = in B, A = the length met
        cp e
        jr nc,pmo1
        ld h,0                  ; (A starts inside B)
        ld l,c
        ld a,e
        sub c
        cp d
        ret c
        ld a,d
        scf
        ret
pmo1:
        neg                     ; (B starts inside A, or none)
        cp d
        ret nc
        ld h,a
        ld l,0
        ld a,d
        sub h
        cp e
        ret c
        ld a,e
        scf
        ret
x_pm_bmr16:                     ; (F7t3e, from msx/pressvdp.asm pm_end) the crates' explosion's job step back (PM_BMS); when a band went into its cache,
        ld hl,PM_BMS            ; its picture made again over it: from the cache into the scratch (17) while shown, or
        ld a,(hl)               ; the cache back onto the pages (24) while being taken off
        ld (hl),0
        bit 7,a
        jr z,pbr_set
        and 7Fh
        ld b,a
        cp 32
        jr c,pbr_bm
        ld a,(ED_PH+2)          ; (a grenade's step: the explosion's own tick makes its picture again, bm_df 0)
        cp 2
        jr nz,pbr_g
        xor a
        ld (ED_PH+9),a
pbr_g:
        ld a,b
        jr pbr_set
pbr_bm:
        ld a,(ED_PH+2)          ; (bm_on: 2 shown, 3 being taken off)
        cp 3
        ld a,24
        jr z,pbr_set
        ld a,b
        or a
        jr z,pbr_new
        cp 18                   ; (16, the capture, and 17 as they were; 18-21: from 17 again)
        jr c,pbr_set
        ld a,17
        jr pbr_set
pbr_new:
        ld a,(ED_PH+7)          ; (no step was under way: bm_f, its picture now, unless over: its end comes next)
        cp 7
        ret nc
        ld (ED_PH+10),a         ; (bm_jf)
        ld a,17
pbr_set:
        ld (ED_PH+6),a          ; (ed_job)
        ret
