; msx/magvdp.asm (included by msx/far14.asm after msx/magnet.asm, run from FAR14 at A000h; F7t1f, 2026-11-22): map 4's
; magnets drawn into the play field by the VDP, behind RoboCop as the arcade's (his sprites lie over the scenery).
; F7t3b's press model (msx/pressvdp.asm): no cache of the page. Each band (one map row, 16 lines) is composed in the
; presses' scratch (msx/equ.inc PM_SX, PM_SY; one VDP job at a time) from the map's tiles under it (HMMM from the tile
; cache, msx/tiles.asm tc_get: the map's words, so a roller's frame now), the chain's cell at its phase over them (LMMM
; TIMP, one or two parts: a line L's cell row is (L - y - 1) mod 16), the magnet over that (LMMM TIMP); then the band
; goes onto the V9938's page being built (bp_skip's rule) and onto the page shown (gn_copy, assembled here).
; The arcade's frame (tools/msxmagnet.py, magnetpic.inc): the magnet 32 x 16 at (x - 15, y - 15), the chain's 14 cells
; of 16 x 16 above it at x - 7, tile-aligned (the map's column C = (x - 263) / 16), its pixels within x 4-11 of the
; column. The map's x and lines are the arcade's less 256.
; A band is a row of the magnet's (the picture drawn's or the new one's): its x - 15 to x + 16 (column C - 1's x 8 to
; column C + 1's x 7), cut to the columns the page holds whole; else the chain's 8 px alone (x 4-11 of column C). Each magnet's state: MG_DY, MG_DC (msx/magnet.asm) and
; MGR (its rows drawn): those rows by those columns hold the picture at that y (the chain, the magnet, the tiles
; elsewhere). Each tick the state is cut to the page's columns (msx/liftvdp.asm lv_page) and the view's rows (the
; scroll's row and column jobs draw the tiles alone), then the magnet that lags most (moved, came in, or gone: its
; rows back to the tiles) takes the job, unless the region meets another VDP picture (lv_obst) or the scroll's work
; comes first (bksc_h, F7t3c's pm_sch rule: a picture MG_LAG px off counts as old at once). The job draws the rows
; of the old picture and the new one in view, top to bottom.
; Its turn (F7t3c's pm_early rule): x_mg_tick's end (before the grenades' and the presses' ticks) when a magnet lags
; MG_LAG px or more (a tick missed, or none drawn); else after the presses' (msx/drumvdp.asm bk_tick_d), when no job
; runs. So the grenades and the presses go first while the magnets' pictures keep up, and a magnet never misses two
; ticks in a row for them.
MGR:       equ LF_RAM+51       ; C133h: each magnet's last row drawn (a map row), after r_gh (C132h, map 4's: msx/equ.inc);
                               ; MG_DC holds the columns drawn (bits 5-7: C - 1, C, C + 1) and the first row (bits 0-4:
                               ; map 4's map is 512 lines, rows 0-31)
MGJ:       equ PMB             ; the job (the presses' band: theirs only while their job runs, scratch otherwise): +0
                               ;   the magnet, +1 the y drawn before it (MG_DY's), +2 the row, +3 the last row, +4 the
                               ;   step, +5 its counter, +6 the page's columns (MG_DC's bits), +7 the row's band: bits
                               ;   0-1 its first column, 2-3 its last, bit 7 the chain's 8 px alone (FFh: none)
MV_PX:     equ PM_OX           ; the pictures (mv_load): the magnet x 160-191 of 880-895, the chain's cell x 192-207
MV_PY:     equ PM_OY+16        ;   (msx/equ.inc: the magnets' share of page 3, beside the presses' pictures)
MV_CX:     equ MV_PX+32
MG_LAG:    equ 16              ; px off its y: the job before the grenades', and old at once for bksc_h
VM_DUE:    equ 6               ; (msx/bikevdp.asm's, FAR5: VBLs a picture stands before its job runs inside a build)
        if (MGR+3 > MGS) | (r_gh+1-MGR)
        error "msx/magvdp.asm: MGR is not the 3 bytes after r_gh before the magnets' slots"
        endif

; --- the tick's want
mv_early:                       ; (x_mg_tick's end) the magnets' job now when one lags MG_LAG px or more
        call mv_scan
        ret z
        ld a,c
        cp MG_LAG
        ret c
        jp mv_go
x_mv_tick:                      ; (msx/drumvdp.asm bk_tick_d through FAR5's mg_late5) after the presses' (IX, IY kept)
        push ix
        push iy
        call mv_scan
        call nz,mv_go
        pop iy
        pop ix
        ret

mv_scan:                        ; NZ when a magnet wants a job: B = the one lagging most, C = its lag (255: none
        ld a,(st_map)           ; drawn, or gone); first each one's state cut to the page and the view
        cp 4
        jr nz,mvs_no
        ld a,(ed_job)
        or a
        jr nz,mvs_no
        ld a,FAR5_BANK          ; the page's map x (msx/liftvdp.asm lv_page): DE its first, BC past its last
        ld hl,lv_page5
        call fx_far             ; (FAR5's mg_lvp5: past its last in HL)
        ld (MGJ),de
        ld (MGJ+2),hl
        ld hl,(v_eby)           ; the view's rows (msx/press16.asm pm_rows' lines less 256: the map's)
        ld de,7-256
        add hl,de
        push hl
        call mv_row16
        ld (MGJ+4),a
        pop hl
        ld de,PLAY_H-1
        add hl,de
        call mv_row16
        ld (MGJ+5),a
        ld a,0FFh               ; +6 the magnet chosen (FFh none), +7 its lag
        ld (MGJ+6),a
        xor a
        ld (MGJ+7),a
        ld ix,MGS
        ld iy,MGR
        ld b,0
mvs1:
        push bc
        call mv_want
        jr z,mvs2
        ld a,(MGJ+7)
        cp c
        jr nc,mvs2              ; (the first of equals)
        pop af
        push af
        ld (MGJ+6),a
        ld a,c
        ld (MGJ+7),a
mvs2:
        ld de,MG_LEN
        add ix,de
        inc iy
        pop bc
        inc b
        ld a,b
        cp 3
        jr c,mvs1
        ld a,(MGJ+7)
        ld c,a
        ld a,(MGJ+6)
        ld b,a
        inc a                   ; (FFh: Z, none)
        ret
mvs_no:
        xor a
        ret

mv_want:                        ; IX -> a slot, IY -> its MGR: its state cut; D = the page's columns of its three, E =
        ld l,(ix+MG_X)          ; its picture's y wanted (less 480; 0: none in view); NZ when it wants a job, C = its
        ld h,(ix+MG_X+1)        ; lag (1-255). MGJ+0-5: the page's map x and the view's rows (mv_scan's)
        ld de,-279
        add hl,de               ; (column C - 1's map x)
        ld bc,3*256
mvw1:
        push hl
        ld de,(MGJ)
        or a
        sbc hl,de               ; (left of the page: not held)
        jr c,mvw2
        pop hl
        push hl
        ld de,16
        add hl,de
        ex de,hl
        ld hl,(MGJ+2)
        or a
        sbc hl,de               ; (past its last: not held)
        ccf
mvw2:
        rr c                    ; (C: held; bits 7, 6, 5 after three: columns 2, 1, 0)
        pop hl
        ld de,16
        add hl,de
        djnz mvw1
        ld a,c
        rlca
        rlca
        rlca
        and 7
        ld d,a                  ; D = the page's columns
        ld a,(ix+MG_DC)         ; the cut: the columns drawn the page still holds, the rows drawn in view
        rlca
        rlca
        rlca
        and 7
        and d
        jr z,mvw_clr
        rrca
        rrca
        rrca
        ld c,a                  ; (the columns, bits 5-7)
        ld a,(ix+MG_DC)
        and 1Fh
        ld b,a                  ; (the first row)
        ld a,(MGJ+4)
        cp b
        jr c,mvw3
        ld b,a
mvw3:
        ld a,b
        or c
        ld (ix+MG_DC),a
        ld a,(MGJ+5)
        cp (iy+0)
        jr nc,mvw4
        ld (iy+0),a
mvw4:
        ld a,(iy+0)
        cp b
        jr nc,mvw5
mvw_clr:
        xor a
        ld (ix+MG_DY),a
        ld (ix+MG_DC),a
mvw5:
        ld e,0                  ; the y wanted: alive (states 1-2) and some of it in view
        ld a,(ix+MG_ST)
        dec a
        cp 2
        jr nc,mvw6
        ld a,d
        or a
        jr z,mvw6
        ld l,(ix+MG_Y)
        ld h,(ix+MG_Y+1)
        ld bc,-480
        add hl,bc
        ld a,l
        push af
        push de
        ld de,-15
        call mv_rw              ; (its chain's first row past the view's last: not in view)
        pop de
        ld b,a
        ld a,(MGJ+5)
        cp b
        jr c,mvw5x
        pop af
        push af
        push de
        ld de,224
        call mv_rw              ; (its last row before the view's first)
        pop de
        ld c,a
        ld a,(MGJ+4)
        ld b,a
        ld a,c
        cp b
        jr c,mvw5x
        pop af
        ld e,a
        jr mvw6
mvw5x:
        pop af
mvw6:
        ld a,(ix+MG_DY)
        cp e
        jr nz,mvw_yes
        or a
        ret z                   ; (none, none drawn)
        ld a,(ix+MG_DC)         ; (the same y: columns the page holds now not drawn)
        rlca
        rlca
        rlca
        and 7
        cpl
        and d
        ret z
        ld c,1
        ret
mvw_yes:
        ld c,255
        or a
        jr z,mvw_lag            ; (none drawn)
        ld b,a
        ld a,e
        or a
        jr z,mvw_lag            ; (gone, or out of view)
        sub b
        jr nc,mvw7
        neg
mvw7:
        ld c,a
mvw_lag:
        or 1
        ret

mv_go:                          ; B = the magnet (mv_scan's): its job, unless something stands over its region
        ld a,b
        ld (MGJ+6),a
        call mv_ixb
        call mv_want            ; (D, E again; C its lag)
        ld a,c
        ld (MGJ+7),a
        ld hl,00FFh             ; H = the last row, L = the first: the new picture's rows and the old one's in view
        ld a,e
        call mv_rr
        ld a,(ix+MG_DY)
        call mv_rr
        ld a,h
        cp l
        ret c                   ; (none)
        push de
        push hl
        ld l,(ix+MG_X)          ; the lift's job box on the region (lv_obst's): column C - 1, 48 px, the rows
        ld h,(ix+MG_X+1)
        ld de,-279
        add hl,de
        ld (LVD+13),hl
        pop hl
        push hl
        ld a,l
        rlca
        rlca
        rlca
        rlca
        and 0F0h
        ld (LVD+15),a
        ld a,48
        ld (LVD+16),a
        ld a,h
        sub l
        inc a
        rlca
        rlca
        rlca
        rlca
        ld (LVD+17),a
        ld a,FAR5_BANK
        ld hl,lv_obst5
        call fx_far
        ld a,(LVD+16)
        or a
        jr z,mvg_no
        ld a,(MGJ+7)            ; the scroll's work first (msx/bikevdp.asm bksc_h), the picture old at once when it
        cp MG_LAG               ; lags MG_LAG px (F7t3c's pm_sch: other objects' jobs keep vm_tj young)
        ld a,(vm_tj)
        ld b,a
        jr c,mvg1
        ld a,(vbl_count)
        sub VM_DUE
        ld (vm_tj),a
mvg1:
        push bc
        ld a,FAR5_BANK
        ld hl,bksc_h5
        call fx_far
        pop bc
        ld a,b
        ld (vm_tj),a
        jr nz,mvg_no
        pop hl
        pop de
        ld a,(MGJ+6)            ; the job: the magnet, the y drawn before, the rows, the page's columns
        ld (MGJ+0),a
        ld a,(ix+MG_DY)
        ld (MGJ+1),a
        ld a,l
        ld (MGJ+2),a
        ld a,h
        ld (MGJ+3),a
        ld (iy+0),a
        ld a,d
        ld (MGJ+6),a
        ld (ix+MG_DY),e         ; (its state: the picture at the y wanted once the job ends)
        ld a,e
        or a
        jr z,mvg2
        ld a,d
        rrca
        rrca
        rrca
mvg2:
        or l                    ; (the columns in bits 5-7, the first row in 0-4)
        ld (ix+MG_DC),a
        xor a
        ld (MGJ+4),a
        ld (MGJ+5),a
        ld a,MG_JOB
        ld (ed_job),a
        jp mv_rowset
mvg_no:
        pop hl
        pop de
        ret

mv_rr:                          ; A = a y drawn (0: none): L = the lesser of L and its first row in view, H = the
        or a                    ; greater of H and its last (its chain's top to its bottom, cut to the view)
        ret z
        push de
        push hl
        push af
        ld de,-15
        call mv_rw
        ld b,a
        ld a,(MGJ+4)
        cp b
        jr nc,mvr0
        ld a,b
mvr0:
        ld c,a                  ; C = its first row in view
        pop af
        ld de,224
        call mv_rw
        ld b,a
        ld a,(MGJ+5)
        cp b
        jr c,mvr1
        ld a,b
mvr1:
        pop hl
        pop de
        cp h
        jr c,mvr2
        ld h,a
mvr2:
        ld a,c
        cp l
        ret nc
        ld l,a
        ret

mv_rw:                          ; A = a y drawn (less 480), DE = an offset: A = (A + DE) / 16, a map row (DE -15: the
        ld l,a                  ; chain's top line, y - 239 less 256; 209 the magnet's, y - 15; 224 its last, y)
        ld h,0
        add hl,de
mv_row16:                       ; A = HL / 16 (HL under 4096)
        srl h
        rr l
        srl h
        rr l
        srl h
        rr l
        srl h
        rr l
        ld a,l
        ret

mv_ix:                          ; IX -> the job's magnet's slot, IY -> its MGR
        ld a,(MGJ)
        ld b,a
mv_ixb:                         ; B = a magnet: IX -> its slot, IY -> its MGR
        ld ix,MGS
        ld iy,MGR
        ld a,b
        or a
        ret z
        ld de,MG_LEN
mvx1:
        add ix,de
        inc iy
        djnz mvx1
        ret

mv_rowset:                      ; MGJ+7 for the row MGJ+2: the band's columns, or the chain's 8 px alone, or none
        call mv_ix
        ld a,(MGJ+2)
        ld c,a
        ld a,(ix+MG_DY)
        call mv_inm
        jr z,mvr_w
        ld a,(MGJ+1)
        call mv_inm
        jr z,mvr_w
        ld a,(MGJ+6)            ; (a chain's row: column C's 8 px, if the page holds it)
        and 2
        ld a,0FFh
        jr z,mvr_s
        ld a,85h
mvr_s:
        ld (MGJ+7),a
        ret
mvr_w:
        ld a,(MGJ+6)            ; (a magnet's row: the page's columns, the first to the last)
        or a
        ld a,0FFh
        jr z,mvr_s
        ld a,(MGJ+6)
        ld b,0
        rrca
        jr c,mvw_k1
        inc b
        rrca
        jr c,mvw_k1
        inc b
mvw_k1:
        ld a,(MGJ+6)
        ld e,2
        bit 2,a
        jr nz,mvw_k2
        dec e
        bit 1,a
        jr nz,mvw_k2
        dec e
mvw_k2:
        ld a,e
        rlca
        rlca
        or b
        jr mvr_s
mv_inm:                         ; A = a y drawn (0: none), C = a row: Z when the row meets the magnet's lines
        or a
        jr z,mvi_no
        ld b,a
        push bc
        ld de,209
        call mv_rw
        pop bc
        cp c
        jr z,mvi_yes
        jr nc,mvi_no            ; (its first row past this one)
        ld a,b
        push bc
        ld de,224
        call mv_rw
        pop bc
        cp c
        jr c,mvi_no             ; (its last before this one)
mvi_yes:
        xor a
        ret
mvi_no:
        or 1
        ret

; --- its job (FAR5's lv_step for ed_job MG_JOB, through mg_step5): a command a call; a step that issues none goes on
x_mv_step:                      ; (IX and IY kept: the feeder runs from pump, inside other objects' slot loops)
        push ix
        push iy
        ld b,40                 ; (at most so many steps without a command)
mvp1:
        push bc
        call mv_one
        ld a,(ed_job)
        or a
        jr z,mvp2p
        ld b,24                 ; (its commands are short: a few polls of the VDP, then the next one now rather than at
mvp3:                           ; the next pump; a longer one at the next)
        push bc
        call vdp_busy
        pop bc
        rrca
        jr nc,mvp4
        djnz mvp3
mvp2p:
        pop bc
        jr mvp2
mvp4:
        pop bc
        djnz mvp1
mvp2:
        pop iy
        pop ix
        ret
mv_one:
        ld a,(MGJ+7)
        inc a
        jr z,mv_nrow            ; (a row with no band)
        call mv_ix
        ld a,(MGJ+4)
        or a
        jp z,mv_bg
        dec a
        jp z,mv_ch1
        dec a
        jp z,mv_ch2
        dec a
        jp z,mv_mag
        dec a
        jp z,mv_cp1
        dec a
        jp z,mv_cp0
mv_nrow:                        ; 6: the next row, or the job's end
        ld hl,MGJ+2
        ld a,(hl)
        inc a
        ld (hl),a
        inc hl
        cp (hl)
        jr z,mvn1
        jr nc,mv_end
mvn1:
        xor a
        ld (MGJ+4),a
        ld (MGJ+5),a
        jp mv_rowset
mv_end:
        xor a
        ld (ed_job),a
        ld a,FAR5_BANK          ; (a page build it ran inside goes on: msx/bikevdp.asm bp_out)
        ld hl,bp_out5
        jp fx_far
mv_next2:                       ; (no chain on the row) to the magnet's step
        ld a,3
        ld (MGJ+4),a
        xor a
        ld (MGJ+5),a
        ret
mv_next:                        ; the next step
        ld hl,MGJ+4
        inc (hl)
        xor a
        ld (MGJ+5),a
        ret

mv_bg:                          ; 0: the tiles, a column a command (MGJ+5: the next column + 1; 0 the first), each
        ld a,(MGJ+7)            ; cut to the band's x (mv_se)
        and 3
        ld c,a
        ld a,(MGJ+5)
        or a
        jr z,mvb1
        dec a
        ld c,a                  ; C = the column (0-2)
mvb1:
        ld a,(MGJ+7)
        rrca
        rrca
        and 3
        cp c
        jp c,mv_next            ; (past the last)
        ld a,c
        add a,2
        ld (MGJ+5),a
        push bc
        ld l,(ix+MG_X)          ; the map's column (x - 279) / 16 + the column, x 2
        ld h,(ix+MG_X+1)
        ld de,-279
        add hl,de
        call mv_row16
        add a,c
        add a,a
        ld c,a
        ld b,0
        ld a,(MGJ+2)
        call map_word           ; DE = the cell's word (A = the map's row, BC = its column x 2)
        ld a,d
        and 1
        ld d,a
        call tc_get             ; A = its slot
        pop bc
        ld l,a
        and 0F0h                ; SY = 512 + 16 (slot / 16)
        ld (cmd_p+2),a
        ld a,2
        ld (cmd_p+3),a
        push hl
        call mv_se              ; D, E: the band's x
        ld a,c                  ; B = the column's first x in the band (16 k), its part: the greater of it and D to
        rlca                    ; the lesser of 16 k + 16 and E
        rlca
        rlca
        rlca
        ld b,a
        cp d
        jr nc,mvb2
        ld a,d
mvb2:
        ld c,a                  ; C = the part's first x
        ld a,b
        add a,16
        cp e
        jr c,mvb3
        ld a,e
mvb3:
        sub c
        ld (cmd_p+8),a          ; NX
        ld a,c
        add a,PM_SX
        ld (cmd_p+4),a          ; DX
        pop hl
        ld a,l
        and 15                  ; SX = 16 (slot mod 16) + the part's x in the tile
        rlca
        rlca
        rlca
        rlca
        add a,c
        sub b
        ld (cmd_p),a
        ld a,16
        ld (cmd_p+10),a
        ld a,PM_SY&255
        ld (cmd_p+6),a
        ld a,0D0h               ; (HMMM)
        jp mv_iss
mv_se:                          ; the row's band (MGJ+7): D = its first x, E = past its last, from column C - 1's x 0:
        ld a,(MGJ+7)            ; the chain's 8 px x 20-27; else the magnet's x 8-39 cut to the page's columns
        bit 7,a
        jr z,mse1
        ld de,20*256+28
        ret
mse1:
        ld b,a
        and 3
        ld d,8
        jr z,mse2
        rlca
        rlca
        rlca
        rlca
        ld d,a
mse2:
        ld a,b
        rrca
        rrca
        and 3
        ld e,40
        cp 2
        ret z
        inc a
        rlca
        rlca
        rlca
        rlca
        ld e,a
        ret

mv_d:                           ; HL = d, the y drawn's map line less the row's first (FF00h: none drawn)
        ld a,(ix+MG_DY)
        or a
        ld hl,0FF00h
        ret z
        ld l,a
        ld h,0
        ld de,224
        add hl,de
        push hl
        ld a,(MGJ+2)
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ex de,hl
        pop hl
        or a
        sbc hl,de
        ret
mv_dch:                         ; C when the chain meets the row (its lines d - 239 to d - 16): E = its first line in
        call mv_d               ; the band, B = its lines, D = the cell's row there
        ld a,h
        or a
        jr nz,mvd_no
        ld a,l
        cp 16
        jr c,mvd_no
        cp 255
        jr nc,mvd_no
        ld c,a
        sub 239
        jr nc,mvd1
        xor a
mvd1:
        ld e,a
        ld a,c
        sub 16
        cp 15
        jr c,mvd2
        ld a,15
mvd2:
        sub e
        inc a
        ld b,a
        ld a,e
        sub c
        dec a
        and 15
        ld d,a
        scf
        ret
mvd_no:
        or a
        ret
mv_ch1:                         ; 1: the chain's first part (the cell from its row D on)
        call mv_dch
        jp nc,mv_next2
        ld a,16
        sub d
        cp b
        jr c,mvc1
        ld a,b
mvc1:
        ld c,a
        ld a,d
        ld h,e
        jr mv_chc
mv_ch2:                         ; 2: its second part (the cell's row 0 on), when the first reached the cell's end
        call mv_dch
        jp nc,mv_next
        ld a,16
        sub d
        cp b
        jp nc,mv_next
        ld c,a
        ld a,e
        add a,c
        ld h,a
        ld a,b
        sub c
        ld c,a
        xor a
mv_chc:                         ; A = the cell's row, H = the band's line, C = lines: the chain's 8 px LMMM TIMP
        add a,MV_PY&255
        ld (cmd_p+2),a
        ld a,MV_PY/256
        ld (cmd_p+3),a
        ld a,MV_CX+4
        ld (cmd_p),a
        ld a,PM_SX+16+4
        ld (cmd_p+4),a
        ld a,h
        add a,PM_SY&255
        ld (cmd_p+6),a
        ld a,8
        ld (cmd_p+8),a
        ld a,c
        ld (cmd_p+10),a
        call mv_next
        ld a,98h                ; (LMMM TIMP)
        jp mv_iss
mv_mag:                         ; 3: the magnet (its lines d - 15 to d)
        call mv_d
        ld a,h
        or a
        jp nz,mv_next
        ld a,l
        cp 31
        jp nc,mv_next
        ld c,a
        sub 15
        jr nc,mvm1
        xor a
mvm1:
        ld e,a
        ld a,c
        cp 15
        jr c,mvm2
        ld a,15
mvm2:
        sub e
        inc a
        ld (cmd_p+10),a
        ld a,e
        sub c
        add a,15+(MV_PY&255)
        ld (cmd_p+2),a
        ld a,MV_PY/256
        ld (cmd_p+3),a
        ld a,MV_PX
        ld (cmd_p),a
        ld a,PM_SX+8
        ld (cmd_p+4),a
        ld a,e
        add a,PM_SY&255
        ld (cmd_p+6),a
        ld a,32
        ld (cmd_p+8),a
        call mv_next
        ld a,98h
        jp mv_iss
mv_iss:                         ; A = the command: cmd_p's other bytes (SY's set), then issued
        ld (cmd_p+14),a
        xor a
        ld (cmd_p+1),a
        ld (cmd_p+5),a
        ld (cmd_p+9),a
        ld (cmd_p+11),a
        ld (cmd_p+12),a
        ld (cmd_p+13),a
        ld a,PM_SY/256
        ld (cmd_p+7),a
        ld hl,cmd_p
        jp vdp_cmd_go

mv_cp1:                         ; 4: onto the V9938's page being built (none when its build is parked before the row:
        ld a,(MGJ+5)            ; its bands to come copy it; msx/bikevdp.asm bp_skip's rule; none on the V9958)
        or a
        jr nz,mvq1
        ld a,(is9958)
        or a
        jr nz,mvq_nx
        inc a
        ld (MGJ+5),a
        ld a,(bp_pk)
        or a
        jr z,mvq0
        call mv_line
        ld e,a
        add a,16
        jr nc,mvk1
        jr nz,mvq0
mvk1:
        ld a,(bp_sv+6)          ; (the build's last band: DY's line + NY, the next band's first line)
        ld hl,bp_sv+10
        add a,(hl)
        ld b,a
        ld a,e
        cp b
        jr nc,mvq_nx
mvq0:
        ld c,1
        call mv_gc
mvq1:
        call gn_copy            ; (done: back to x_mv_step's loop, which waits for the VDP before the next copy: F7t3d's
        ret nc                  ; fix, one issued over the other while it ran lost the rest of the first on the V9938)
        jp mv_next
mvq_nx:
        call mv_next
        jp mv_one
mv_cp0:                         ; 5: onto the page shown
        ld a,(MGJ+5)
        or a
        jr nz,mvq1
        inc a
        ld (MGJ+5),a
        ld c,0
        call mv_gc
        jr mvq1
mv_line:                        ; A = the row's page line
        ld a,(MGJ+2)
        rlca
        rlca
        rlca
        rlca
        and 0F0h
        ret
mv_gc:                          ; C = the page: gc_* for the row's band (the scratch's x D to E onto it: mv_se)
        xor a
        ld (gc_dir),a
        ld (gn_part),a
        ld (vm_vp),a
        ld a,c
        ld (gc_pg),a
        call mv_se
        ld l,(ix+MG_X)
        ld h,(ix+MG_X+1)
        ld bc,-279
        add hl,bc
        ld c,d
        ld b,0
        add hl,bc
        ld (gc_x),hl
        ld a,d
        add a,PM_SX
        ld (gc_ox),a
        ld a,e
        sub d
        ld (gc_w),a
        call mv_line
        ld (gc_y),a
        ld a,16
        ld (gc_h),a
        ld hl,PM_SY
        ld (gc_oy),hl
        ret

; --- the pictures into page 3 at the map's start (msx/pvload_far.asm x_w2pv19 through fx_far: the screen off, the
; VDP idle): tools/msxmagnet.py's magnetpic.inc at MV_PX, MV_PY (the magnet's 16 rows of 16 bytes, then the chain's
; cell's 16 rows of 8)
x_mv_load:
        ld a,(st_map)
        cp 4
        ret nz
        ld hl,mgp_mag
        ld de,MV_PY*128+MV_PX/2
        ld bc,16*256+16
        call mvl_rect
        ld de,MV_PY*128+MV_CX/2
        ld bc,16*256+8
mvl_rect:                       ; HL -> rows of C bytes, B rows, DE = the VRAM address less its top bit (page 3: blocks
        push bc                 ;   6-7): row by row, 128 bytes apart (msx/far16.asm pml_rect's)
        push de
        ld a,d
        rlca
        rlca
        and 3
        add a,4
        ld b,a
        ld a,d
        and 03Fh
        ld d,a
        ex de,hl
        ld a,b
        call vram_ati
        ex de,hl
        pop de
        pop bc
        push bc
        ld b,c
        ld c,VDP_DATA
        otir
        pop bc
        push hl
        ld hl,128
        add hl,de
        ex de,hl
        pop hl
        djnz mvl_rect
        ret
        include "magnetpic.inc"
        if mgp_end-mgp_mag-(16*16+16*8)
        error "msx/magvdp.asm: magnetpic.inc's size is not 16 x 16 + 16 x 8 bytes"
        endif
        if MGP_LEFT+15
        error "msx/magvdp.asm: magnetpic.inc's magnet does not start at x - 15 (tools/msxmagnet.py)"
        endif
        if (MV_PY/128-(MV_PY+15)/128) | (MV_PX+48 > PM_OX+56)
        error "msx/magvdp.asm: the magnets' pictures leave their share of page 3"
        endif

; --- (sd_meet, msx/far10.asm, through fx_far) a solid's cell (cr_strip's map x, cr_row its map row, 16 x 16) under a
; magnet's picture drawn or its job's band region: NZ, the cell waits (this job draws the map's word there)
x_mv_meet:
        ld a,(st_map)
        cp 4
        ret nz
        push ix
        push iy
        ld b,0
mvm_l:
        push bc
        call mv_ixb
        pop bc
        push bc
        call mvm_one
        pop bc
        jr nz,mvm_x
        inc b
        ld a,b
        cp 3
        jr c,mvm_l
        xor a
mvm_x:
        pop iy
        pop ix
        ret
mvm_one:                        ; IX -> a slot: NZ when the cell meets column C - 1 to C + 1 over the rows drawn (or
        ld a,(ix+MG_DC)         ; the job's, while it runs on this one)
        and 0E0h
        jr nz,mvo1
        ld a,(ed_job)
        cp MG_JOB
        jr nz,mvo_no
        ld a,(MGJ)
        cp b
        jr nz,mvo_no
mvo1:
        ld l,(ix+MG_X)
        ld h,(ix+MG_X+1)
        ld de,-279
        add hl,de
        ex de,hl
        ld hl,(cr_strip)        ; (the cell's map x - column C - 1's: within 0-47, or the cell's within 16 left)
        or a
        sbc hl,de
        ld de,15
        add hl,de
        ld a,h
        or a
        jr nz,mvo_no
        ld a,l
        cp 48+15
        jr nc,mvo_no
        ld a,(ix+MG_DC)         ; (its map row within the rows drawn)
        and 1Fh
        ld c,a
        ld a,(cr_row)
        cp c
        jr c,mvo_no
        ld c,a
        ld a,(iy+0)
        cp c
        jr c,mvo_no
        or 1
        ret
mvo_no:
        xor a
        ret
