; msx/pressvdp.asm (included by msx/far5.asm, run from FAR5 at A000h beside the other movers; F7t3b, 2026-11-22): map 4's
; two presses' moving parts (the platform and its two capped rods; msx/press.asm's logic) drawn into the play field by
; the VDP, behind their gantries, which lie in the map's tiles (tools/levelprops.py: the solids' cells). No cache of
; the page: each band of lines is composed in page 3's scratch (msx/equ.inc PM_*; build/archive/m2/f7/f7t3a.md's
; design that fits) from the map's tiles under it (HMMM from the tile cache, msx/tiles.asm tc_get: the scenery with
; the gantry), the moving part at the press's y over them (LMMM TIMP: the cap and rod column pm_capc at each rod, the
; platform pm_plat in two halves), the posts' cells over that (LMMM TIMP, pm_ovl: the gantry stays in front); then the
; band goes onto the V9938's page being built (msx/bikevdp.asm bp_skip) and onto the page shown (vm_copy), as
; msx/liftvdp.asm's job does. A band is made from the tiles and the y alone, so nothing drawn before is trusted.
; The moving part is 80 x 128 from (x - 39, y - 127) (tools/msxpress.py press.npz; the arcade's x and y: the map's
; are 256 less, the page's line the low byte of either): its caps (rows 9-15) and rods
; (x 4-11 and 68-75) over the scenery above the gantry (map rows 34-39), seen through the posts' windows and under
; the open middle in the gantry's rows (41-46); the gantry's top row (40, lines 640-655) hides it whole.
; Its state (PMS; x_lift_init clears it at the map's start), each press 5 bytes: +0 the y drawn (word), +2 the tile
; columns drawn (bits 0-4 of its five; 0: none), +3 the map rows drawn (word: bit k for row 34 + k): the cells drawn
; are those columns by those rows, all at that y. Each tick with no VDP job (bk_tick_d, after the lift's), pm_tick
; finds what a press wants: the columns the page holds whole (lv_page: the V9938's page shown, the V9958's columns
; drawn) by the rows the view's lines meet, at its y now, while it lives (states 1-4). Then one job: the y changed
; (kind 1: the platform's band over the old and the new y, then each cap's), or columns or rows came in (kind 0: a
; sweep of two-row bands over them), or a press gone (state 5) leaves its caps' rows (kind 0 with neither part: the
; tiles alone; its gantry's rows go with its cells, msx/solids.asm sd_show). No job while the press's region meets
; another VDP picture (msx/liftvdp.asm lv_obst: the mover's, a grenade's, the crates' explosion's, the drum's). The
; rows drawn are cut to the rows in view each tick, so a ring row a row job takes (outside the view's lines) is never
; trusted when it comes back into view: it is drawn again.
PMS:       equ LF_RAM+80       ; C150h: the presses' state (5 bytes each) in the lifts' slots 5-6, free in map 4
PMB:       equ LF_RAM+90       ; C15Ah: the band: +0 its first line (word), +2 its lines (1-32), +3 its first and +4
                               ;   its last tile column (0-4), +5 the step's phase, +6 and +7 the phase's counters
PMJ:       equ LF_RAM+14       ; C10Eh (lift slot 1; map 4 has one lift): the job: +0 the press (0, 1), +1 the y
                               ;   (word), +3 its parts (bit 0 the moving part, bit 1 the posts' cells), +4 its kind,
                               ;   +5 and +6 its first and last columns, +7 the rows to sweep (word), +9 the columns
                               ;   and +10 the rows (word) drawn at its end, +12 its cursor
        if (LVD-PMB-8) | (PRS-PMJ-14) | (PMS-LF_RAM-56-24)
        error "msx/pressvdp.asm: its RAM meets the magnets', the lift's picture's or the presses'"
        endif

pm_tick:                        ; (bk_tick_d) map 4: the presses' next job, if any (IX, IY kept: the callers'
        ld a,(st_map)           ; loops hold their slots in them)
        cp 4
        ret nz
        ld a,(ed_job)
        or a
        ret nz
        ld a,(PRS+PR_ON)
        or a
        ret z
        push ix
        push iy
        xor a
        call pm_need
        ld a,1
        call z,pm_need
        pop iy
        pop ix
        ret
pm_need:                        ; A = a press: NZ when its job started
        ld (PMJ),a
        call pm_ixy
        ld l,(ix+PR_Y)
        ld h,(ix+PR_Y+1)
        ld (PMJ+1),hl
        ld a,(ix+0)
        dec a
        cp 4
        jr c,pn_live
        ld a,(iy+2)             ; (not spawned, or gone: its caps' rows drawn back to the tiles alone)
        or a
        ret z
        and 11h
        jr z,pn_none
        ld b,a
        ld a,(iy+3)
        and 03Fh
        jr z,pn_none
        ld l,a
        ld h,0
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
pm_start:                       ; A = the kind: the job, when nothing stands over the press's region
        ld (PMJ+4),a
        xor a
        ld (PMJ+12),a
        ld l,(ix+PR_X)          ; (lv_obst on the press's region, x - 39, 80 px, lines 544-751, through the lift's
        ld h,(ix+PR_X+1)        ; job box, which lv_tick makes again before it reads it)
        ld de,-39-256           ; (the map x: the arcade's x - 256)
        add hl,de
        ld (LVD+13),hl
        ld a,544&255
        ld (LVD+15),a
        ld a,80
        ld (LVD+16),a
        ld a,208
        ld (LVD+17),a
        call lv_obst
        ld a,(LVD+16)
        or a
        ret z
        call bksc_h             ; (the scroll's work first, as the lift's)
        jr z,pms1
        xor a
        ret
pms1:
        call pm_band            ; its first band (none: the state set at once)
        jp nc,pm_end0
        ld a,PM_JOB
        ld (ed_job),a
        or a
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

pm_cols:                        ; IX -> a press: B = its tile columns the page holds whole (PMB spent)
        call lv_page            ; DE = the first map x held, BC = past the last
        ld (PMB),de
        ld (PMB+2),bc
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
        ld hl,(v_eby)           ; (PMB spent)
        ld de,7
        add hl,de
        ld (PMB),hl             ; the view's first line
        ld de,PLAY_H-1
        add hl,de
        ld (PMB+2),hl           ; its last
        ld a,13
        ld (PMB+4),a
        ld hl,16*46
        ld de,0
prw1:
        ex de,hl
        add hl,hl
        ex de,hl
        push de
        push hl
        ld de,15
        add hl,de
        ld de,(PMB)
        or a
        sbc hl,de               ; (the row's last line before the view's first: C)
        pop hl
        jr c,prw2
        push hl
        ex de,hl
        ld hl,(PMB+2)
        or a
        sbc hl,de               ; (the view's last before the row's first: C)
        pop hl
        jr c,prw2
        pop de
        inc e
        push de
prw2:
        pop de
        ld bc,-16
        add hl,bc
        ld a,(PMB+4)
        dec a
        ld (PMB+4),a
        jr nz,prw1
        ex de,hl
        res 6,l                 ; (row 40)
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
        ld a,(PMJ+3)            ; (the tiles alone: the gantry's rows are its cells')
        or a
        jp z,pk_end
        jr pk2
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
        jr z,pk_skip
        ld a,d                  ; (a cap's rows: from the cap's row down)
        cp 0FFh
        jr z,pk3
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
        jp c,prp_no
        jp z,prp_no
        ld a,l
        ld (PMB+2),a
        scf
        ret

; --- its job (A = ed_job - PM_JOB, from lv_step): a band's commands, a command a call (one that issues none goes
; on to the next at once), then the next band; the job's end sets the press's state
pm_step:                        ; (IX and IY kept: the feeder runs from pump, inside other objects' slot loops)
        push ix
        push iy
        ld b,40                 ; (at most so many steps without a command)
pst1:
        push bc
        call pm_one
        pop bc
        ld a,(ed_job)
        or a
        jr z,pst2
        call vdp_busy
        rrca
        jr c,pst2
        djnz pst1
pst2:
        pop iy
        pop ix
        ret
pm_one:
        ld a,(PMB+5)
        or a
        jp z,pm_bg
        dec a
        jp z,pm_rod
        dec a
        jp z,pm_plt
        dec a
        jp z,pm_ovl
        dec a
        jp z,pm_cp1
        dec a
        jp z,pm_cp0
        call pm_band            ; (6: the band done)
        ret c
pm_end:                         ; the job's end: the press's state
        xor a
        ld (ed_job),a
        call pm_end0
        jp bp_out
pm_end0:
        call pm_ixy
        ld hl,(PMJ+1)
        ld (iy+0),l
        ld (iy+1),h
        ld a,(PMJ+9)
        ld (iy+2),a
        ld hl,(PMJ+10)
        ld (iy+3),l
        ld (iy+4),h
        xor a
        ret

pm_next:                        ; the next phase
        ld hl,PMB+5
        inc (hl)
        xor a
        ld (PMB+6),a
        ld (PMB+7),a
        ret

pm_rpart:                       ; PMB+6 = a row of the band (0, 1, 2): C when it is one, with B = its map row, C = its
        ld hl,(PMB)             ; first line in the tile (0-15), D = its lines, E = its line in the scratch
        ld a,(PMB+6)            ; (from the band's first)
        or a
        jr z,prp1
        ld a,l                  ; (the band's first line, up to the next tile's)
        and 0F0h
        ld l,a
        ld a,(PMB+6)
        add a,a
        add a,a
        add a,a
        add a,a
        add a,l
        ld l,a
        jr nc,prp1
        inc h
prp1:                           ; HL = this part's first line
        push hl
        ld de,(PMB)
        or a
        sbc hl,de
        ld a,l                  ; (its line in the scratch)
        ld e,a
        ld a,(PMB+2)
        sub l
        pop hl
        jr c,prp_no
        jr z,prp_no             ; (past the band's end: NC)
        ld d,a                  ; D = the band's lines left
        ld a,l
        and 15
        ld c,a
        neg
        add a,16                ; (to the tile's end)
        cp d
        jr nc,prp2
        ld d,a
prp2:
        add hl,hl               ; B = the map row: line / 16
        add hl,hl
        add hl,hl
        add hl,hl
        ld b,h
        scf
        ret
prp_no:
        or a
        ret

pm_bg:                          ; 0: the tiles: PMB+6 the band's row, +7 the column
        call pm_rpart
        jp nc,pm_next
        ld a,(PMB+7)            ; (the first column at a row's start)
        or a
        jr nz,pbg1
        ld a,(PMB+3)
        ld (PMB+7),a
pbg1:
        push bc
        push de
        call pm_ixy
        ld a,(PMB+7)            ; the map column x 2: ((x - 39) / 16 + the column) x 2
        ld l,(ix+PR_X)
        ld h,(ix+PR_X+1)
        ld de,-39-256           ; (the map x: the arcade's x - 256)
        add hl,de
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl               ; H = (x - 39) / 16
        add a,h
        add a,a
        ld c,a
        ld b,0
        pop de
        pop hl                  ; H = the map row, L = its first line in the tile
        push de
        push hl
        ld a,h
        sub 16                  ; (the map's row: the arcade's y - 256, / 16)
        call map_word           ; DE = the cell's word
        ld a,d
        and 1
        ld d,a
        call tc_get             ; A = its slot
        pop hl
        pop de
        ld c,a
        and 15                  ; SX = 16 (slot mod 16)
        rlca
        rlca
        rlca
        rlca
        ld (cmd_p),a
        ld a,c                  ; SY = 512 + 16 (slot / 16) + the first line
        and 0F0h
        add a,l
        ld (cmd_p+2),a
        ld a,2
        ld (cmd_p+3),a
        ld a,(PMB+7)            ; DX = the scratch's x for the column
        call pm_cx
        ld (cmd_p+4),a
        ld a,e                  ; DY = the scratch's line
        ld b,16
        ld c,d
        call pm_dy
        ld a,(PMB+7)            ; (the next column; past the last, the next row)
        inc a
        ld hl,PMB+4
        cp (hl)
        jr z,pbg2
        jr c,pbg2
        ld hl,PMB+6
        inc (hl)
        xor a
pbg2:
        ld (PMB+7),a
        ld a,0D0h               ; (HMMM)
        jp pm_go

pm_cx:                          ; A = a column (0-4): A = its x in the scratch
        add a,a
        add a,a
        add a,a
        add a,a
        add a,PM_SX
        ret
pm_dy:                          ; A = a line of the scratch, B = NX, C = NY: DY, NX, NY into cmd_p
        add a,PM_SY&255
        ld (cmd_p+6),a
        ld a,PM_SY/256
        ld (cmd_p+7),a
        ld a,b
        ld (cmd_p+8),a
        ld a,c
        ld (cmd_p+10),a
        ret
pm_go:                          ; A = the command: cmd_p's other bytes, then issued
        ld (cmd_p+14),a
        xor a
        ld (cmd_p+1),a
        ld (cmd_p+5),a
        ld (cmd_p+9),a
        ld (cmd_p+11),a
        ld (cmd_p+12),a
        ld (cmd_p+13),a
        ld hl,cmd_p
        jp vdp_cmd_go

pm_mrow:                        ; HL = the band's first row of the moving part: its first line - (y - 127)
        ld hl,(PMJ+1)
        ld de,-127
        add hl,de
        ex de,hl
        ld hl,(PMB)
        or a
        sbc hl,de
        ret

pm_rod:                         ; 1: the caps and rods, rows 9-111 (PMB+6: the chunk's line in the band, +7 the rod)
        ld a,(PMJ+3)
        rrca
        jp nc,pm_skip2          ; (no moving part: the posts' cells next)
        ld a,(PMB+6)            ; (the band done: the platform next)
        ld e,a
        ld a,(PMB+2)
        cp e
        jp z,pm_nx1
        jp c,pm_nx1
        call pm_mrow            ; HL = the band's first row (DE spent)
        ld a,(PMB+6)
        ld e,a
        ld d,0
        add hl,de               ; HL = the chunk's row
        ld a,h                  ; (rows under 9: from 9)
        or a
        jp m,prd0
        jp nz,pm_nx1            ; (256 on: none)
        ld a,l
        cp 9
        jr nc,prd1
prd0:
        ld a,l                  ; (the band's line of row 9)
        neg
        add a,9
        add a,e
        ld (PMB+6),a
        ld e,a
        ld hl,PMB+2
        cp (hl)
        jr nc,pm_nx1
        ld l,9
prd1:
        ld a,l
        cp 112
        jr nc,pm_nx1            ; (the rods end at row 111)
        ld c,a                  ; C = the chunk's row
        ld b,a
        ld a,(PMB+2)            ; the band's rows left from here
        sub e
        ld d,a
        ld a,c
        cp 32
        jr nc,prd2
        ld a,32                 ; (rows 9-31: the column's own rows, to row 31)
        sub c
        ld e,a
        ld a,c
        sub 9                   ; (its row in pm_capc)
        jr prd3
prd2:
        ld e,16                 ; (rows 32-111: the rod's 16 rows)
        ld a,7
prd3:
        ld b,a                  ; B = the row in pm_capc
        ld a,112                ; (and never past row 111)
        sub c
        cp e
        jr nc,prd4
        ld e,a
prd4:
        ld a,d
        cp e
        jr nc,prd5
        ld e,a
prd5:                           ; E = the chunk's rows
        ld a,(PMB+7)            ; the rod: 0 column 0's, 1 column 4's, each when in the band's
        ld c,0
        or a
        jr z,prd6
        ld c,4
prd6:
        ld hl,PMB+3
        call pm_in
        jr nc,prd8
prd7:
        call prd_adv
        jp pm_one
prd8:
        ld a,PM_CX
        ld (cmd_p),a
        ld a,b
        add a,PM_CY&255
        ld (cmd_p+2),a
        ld a,PM_CY/256
        ld (cmd_p+3),a
        ld a,c
        call pm_cx
        ld (cmd_p+4),a
        ld a,(PMB+6)
        ld b,16
        ld c,e
        call pm_dy
        call prd_adv
        ld a,098h               ; (LMMM TIMP)
        jp pm_go
prd_adv:                        ; the next rod, or the next chunk (E = this one's rows)
        ld a,(PMB+7)
        xor 1
        ld (PMB+7),a
        ret nz
        ld a,(PMB+6)
        add a,e
        ld (PMB+6),a
        ret
pm_nx1:
        call pm_next
        jp pm_one
pm_skip2:
        ld a,3
        ld (PMB+5),a
        xor a
        ld (PMB+6),a
        ld (PMB+7),a
        jp pm_one

pm_plt:                         ; 2: the platform, rows 112-127, in two halves (PMB+7)
        call pm_mrow            ; HL = the band's first row
        ld de,-112
        add hl,de               ; (its row in pm_plat)
        ld a,(PMB+2)
        ld c,a                  ; C = the lines
        ld e,0                  ; E = the scratch's line
        bit 7,h
        jr z,ppl1
        ld a,l                  ; (rows before 112: the band's line of row 112)
        neg
        ld e,a
        ld a,c
        sub e
        jr c,pm_nx1
        jr z,pm_nx1
        ld c,a
        ld hl,0
ppl1:
        ld a,h
        or a
        jr nz,pm_nx1
        ld a,l
        cp 16
        jr nc,pm_nx1
        ld b,a                  ; B = the first row in pm_plat
        neg
        add a,16                ; (to row 127)
        cp c
        jr nc,ppl2
        ld c,a
ppl2:
        ld a,(PMB+7)
        or a
        ld a,PM_PX
        ld (cmd_p),a
        ld a,b
        jr z,ppl3
        add a,16                ; (the right half: 16 lines under the left)
ppl3:
        add a,PM_PY&255
        ld (cmd_p+2),a
        ld a,PM_PY/256
        ld (cmd_p+3),a
        ld a,(PMB+7)
        or a
        ld a,PM_SX
        jr z,ppl4
        ld a,PM_SX+40
ppl4:
        ld (cmd_p+4),a
        ld a,e
        ld b,40
        call pm_dy
        ld a,(PMB+7)
        inc a
        ld (PMB+7),a
        cp 2
        call nc,pm_next
        ld a,098h
        jp pm_go

pm_ovl:                         ; 3: the posts' cells over rows 41-46 (PMB+6 the band's row, +7 the post)
        ld a,(PMJ+3)
        and 2
        jp z,pm_nx1
        call pm_rpart
        jp nc,pm_nx1
        ld a,b                  ; (map rows 41-46 only)
        sub 41
        jr c,pov_adv
        cp 6
        jr nc,pov_adv
        sub 3                   ; the cell: rows 41-44 the first, 45 the second, 46 the third
        jr nc,pov1
        xor a
pov1:
        add a,a
        add a,a
        add a,a
        add a,a
        add a,PM_OX
        ld (cmd_p),a
        ld a,c
        add a,PM_OY&255
        ld (cmd_p+2),a
        ld a,PM_OY/256
        ld (cmd_p+3),a
        ld a,(PMB+7)            ; the post: 0 column 0, 1 column 4, each when in the band's
        ld c,0
        or a
        jr z,pov2
        ld c,4
pov2:
        ld hl,PMB+3
        call pm_in
        jr c,pov_adv
        ld a,c
        call pm_cx
        ld (cmd_p+4),a
        push de
        call pov_nx
        pop de
        ld a,e
        ld b,16
        ld c,d
        call pm_dy
        ld a,098h
        jp pm_go
pov_adv:
        call pov_nx
        jp pm_one
pov_nx:
        ld a,(PMB+7)
        xor 1
        ld (PMB+7),a
        ret nz
        ld hl,PMB+6
        inc (hl)
        ret

pm_cp1:                         ; 4: the scratch onto the V9938's page being built (none when its build is parked
        ld a,(PMB+6)            ; before the band's lines: its bands to come copy them from the page shown)
        or a
        jr nz,pcp1x
        inc a
        ld (PMB+6),a
        ld a,(PMB+2)
        ld c,a
        ld a,(PMB)
        call bp_skip
        jr c,pm_nx2
        ld c,1
        call pm_gc
pcp1x:
        call vm_copy
        ret nc
pm_nx2:
        call pm_next
        jp pm_one
pm_cp0:                         ; 5: onto the page shown
        ld a,(PMB+6)
        or a
        jr nz,pcp0x
        inc a
        ld (PMB+6),a
        ld c,0
        call pm_gc
pcp0x:
        call vm_copy
        ret nc
        jr pm_nx2
pm_gc:                          ; gc_* for the band (C = the page): the scratch's columns of the band onto it
        xor a
        ld (gc_dir),a
        ld (gn_part),a
        ld (vm_vp),a
        ld a,c
        ld (gc_pg),a
        call pm_ixy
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
        ld de,-39-256           ; (the map x: the arcade's x - 256)
        add hl,de
        ld (gc_x),hl
        ld a,(PMB)
        ld (gc_y),a
        ld a,(PMB+3)
        ld b,a
        ld a,(PMB+4)
        sub b
        inc a
        add a,a
        add a,a
        add a,a
        add a,a
        ld (gc_w),a
        ld a,(PMB+2)
        ld (gc_h),a
        ld a,b
        call pm_cx
        ld (gc_ox),a
        ld hl,PM_SY
        ld (gc_oy),hl
        ret
